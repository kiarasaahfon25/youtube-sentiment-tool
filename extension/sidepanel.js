const API_BASE = "http://127.0.0.1:8000";
// Set to a number (e.g. 50) for faster testing; null fetches all comments
const MAX_COMMENTS = null;

const COLORS = {
  positive: "#22c55e",
  neutral: "#6b7280",
  negative: "#ef4444",
};

const ICONS = {
  positive: `<svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3H14z"></path><path d="M7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"></path></svg>`,
  negative: `<svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3H10z"></path><path d="M17 2h2.67A2.31 2.31 0 0 1 22 4v7a2.31 2.31 0 0 1-2.33 2H17"></path></svg>`,
  neutral: `<svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line></svg>`,
};

let collapsed = false;
let lastReportData = null;
let analyzeDebounceTimer = null;

const els = {
  panelBody: document.getElementById("panelBody"),
  statusView: document.getElementById("statusView"),
  statusMessage: document.getElementById("statusMessage"),
  retryBtn: document.getElementById("retryBtn"),
  resultsView: document.getElementById("resultsView"),
  refreshBtn: document.getElementById("refreshBtn"),
  collapseBtn: document.getElementById("collapseBtn"),
  collapseIcon: document.getElementById("collapseIcon"),
  videoTitle: document.getElementById("videoTitle"),
  commentCount: document.getElementById("commentCount"),
  analyzedAt: document.getElementById("analyzedAt"),
  overallScore: document.getElementById("overallScore"),
  scoreArc: document.getElementById("scoreArc"),
  overallTag: document.getElementById("overallTag"),
  overallLabel: document.getElementById("overallLabel"),
  overallSummary: document.getElementById("overallSummary"),
  breakdownBars: document.getElementById("breakdownBars"),
  distributionLegend: document.getElementById("distributionLegend"),
  distributionBar: document.getElementById("distributionBar"),
  topicsList: document.getElementById("topicsList"),
  fullReportBtn: document.getElementById("fullReportBtn"),
};

function showStatus(message, showRetry = false) {
  els.statusView.classList.remove("hidden");
  els.resultsView.classList.add("hidden");
  els.statusMessage.textContent = message;
  els.retryBtn.classList.toggle("hidden", !showRetry);
}

function showResults() {
  els.statusView.classList.add("hidden");
  els.resultsView.classList.remove("hidden");
}

function setLoading(isLoading) {
  els.refreshBtn.classList.toggle("spinning", isLoading);
  els.refreshBtn.disabled = isLoading;
}

//hm is this rlly needed in background.js + here?
function isYouTubeWatchUrl(url) {
  return (
    url &&
    (url.includes("youtube.com/watch") ||
      url.includes("youtu.be/") ||
      url.includes("youtube.com/shorts/") ||
      url.includes("youtube.com/live/"))
  );
}

//Change so that when neutral it reflects neutral and 2nd best
function getOverallLabel(positive, negative) {
  if (positive >= 55) return { label: "Mostly Positive", tag: "positive", summary: "Majority of viewers reacted positively to content and delivery." };
  if (negative >= 40) return { label: "Mostly Negative", tag: "negative", summary: "Viewers expressed significant criticism or disappointment." };
  return { label: "Mixed Sentiment", tag: "neutral", summary: "Comments reflect a mix of positive, neutral, and negative reactions." };
}

function updateScoreRing(score) {
  const arcLength = 235.6;
  const filled = (score / 100) * arcLength;
  els.scoreArc.setAttribute("stroke-dasharray", `${filled} 314.2`);

  const grad = document.getElementById("sentGrad");
  if (score >= 55) {
    grad.innerHTML = `<stop offset="0%" stop-color="#22c55e" /><stop offset="100%" stop-color="#4ade80" />`;
  } else if (score <= 35) {
    grad.innerHTML = `<stop offset="0%" stop-color="#ef4444" /><stop offset="100%" stop-color="#f87171" />`;
  } else {
    grad.innerHTML = `<stop offset="0%" stop-color="#6b7280" /><stop offset="100%" stop-color="#9ca3af" />`;
  }
}

function renderBreakdown(breakdown) {
  els.breakdownBars.innerHTML = breakdown
    .map(
      (b) => `
    <div class="bar-row" data-color="${b.color}">
      <span class="bar-icon" style="background:${b.color}20;color:${b.color}">${ICONS[b.key]}</span>
      <span class="bar-label">${b.label}</span>
      <div class="bar-track">
        <div class="bar-fill" style="width:${b.value}%;background:${b.color}"></div>
      </div>
      <span class="bar-value" style="color:#888">${b.value}%</span>
    </div>`
    )
    .join("");

  els.breakdownBars.querySelectorAll(".bar-row").forEach((row) => {
    const color = row.dataset.color;
    const valueEl = row.querySelector(".bar-value");
    row.addEventListener("mouseenter", () => { valueEl.style.color = color; });
    row.addEventListener("mouseleave", () => { valueEl.style.color = "#888"; });
  });
}

function renderDistribution(breakdown) {
  els.distributionLegend.innerHTML = breakdown
    .map(
      (b) => `
    <span class="legend-item">
      <span class="legend-dot" style="background:${b.color}"></span>
      ${b.value}%
    </span>`
    )
    .join("");

  els.distributionBar.innerHTML = breakdown
    .map(
      (b) => `<div class="dist-segment" style="width:${b.value}%;background:${b.color}"></div>`
    )
    .join("");
}

function renderTopics(topics) {
  if (!topics || topics.length === 0) {
    els.topicsList.innerHTML = `<p class="topics-empty">No distinct topics found for this video.</p>`;
    return;
  }

  els.topicsList.innerHTML = topics
    .map(
      (topic, i) => `
    <div class="topic-row">
      <span class="topic-rank">${i + 1}</span>
      <div class="topic-info">
        <span class="topic-name">${escapeHtml(topic.label)}</span>
        <span class="topic-count">${topic.comment_count.toLocaleString()} comments</span>
      </div>
    </div>`
    )
    .join("");
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function renderAnalysis(data) {
  lastReportData = data;

  const positive = Math.round(data.positive_percentage);
  const negative = Math.round(data.negative_percentage);
  const neutral = Math.round(data.neutral_percentage);
  const overall = positive;

  const { label, tag, summary } = getOverallLabel(positive, negative);

  els.videoTitle.textContent = data.video.title;
  els.commentCount.textContent = `${data.comments_analyzed.toLocaleString()} comments analyzed`;
  els.analyzedAt.textContent = "just now";

  els.overallScore.textContent = overall;
  updateScoreRing(overall);

  els.overallTag.textContent = "Overall";
  els.overallTag.className = `section-tag ${tag}-tag`;
  els.overallLabel.textContent = label;
  els.overallSummary.textContent = summary;

  const breakdown = [
    { key: "positive", label: "Positive", value: positive, color: COLORS.positive },
    { key: "neutral", label: "Neutral", value: neutral, color: COLORS.neutral },
    { key: "negative", label: "Negative", value: negative, color: COLORS.negative },
  ];

  renderBreakdown(breakdown);
  renderDistribution(breakdown);
  renderTopics(data.top_topics || []);

  showResults();
}

async function getActiveTabUrl() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab?.url || "";
}

async function analyzeCurrentVideo() {
  setLoading(true);

  try {
    const url = await getActiveTabUrl();

    if (!isYouTubeWatchUrl(url)) {
      showStatus("Open a YouTube video page, then click the extension again.", true);
      return;
    }

    const health = await fetch(`${API_BASE}/health`);
    if (!health.ok) {
      showStatus("Backend is offline. Start it with: uvicorn app:app --reload", true);
      return;
    }

    const body = { url };
    if (MAX_COMMENTS !== null) {
      body.max_comments = MAX_COMMENTS;
    }

    const response = await fetch(`${API_BASE}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      const detail = err.detail;
      const message = Array.isArray(detail)
        ? detail.map((e) => e.msg).join(", ")
        : detail || `Analysis failed (${response.status})`;
      throw new Error(message);
    }

    const data = await response.json();
    renderAnalysis(data);
  } catch (error) {
    showStatus(error.message || "Something went wrong. Is the backend running?", true);
  } finally {
    setLoading(false);
  }
}

els.refreshBtn.addEventListener("click", analyzeCurrentVideo);
els.retryBtn.addEventListener("click", analyzeCurrentVideo);

els.collapseBtn.addEventListener("click", () => {
  collapsed = !collapsed;
  els.panelBody.classList.toggle("hidden", collapsed);
  els.collapseIcon.innerHTML = collapsed
    ? `<polyline points="6 9 12 15 18 9"></polyline>`
    : `<polyline points="18 15 12 9 6 15"></polyline>`;
});

els.fullReportBtn.addEventListener("click", () => {
  if (!lastReportData) return;
  const blob = new Blob([JSON.stringify(lastReportData, null, 2)], { type: "application/json" });
  const reportUrl = URL.createObjectURL(blob);
  chrome.tabs.create({ url: reportUrl });
});

function scheduleAnalyze(delay = 400) {
  clearTimeout(analyzeDebounceTimer);
  analyzeDebounceTimer = setTimeout(analyzeCurrentVideo, delay);
}

document.addEventListener("DOMContentLoaded", analyzeCurrentVideo);

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") {
    scheduleAnalyze();
  }
});

chrome.runtime.onMessage.addListener((message) => {
  if (message.type === "YOUTUBE_NAVIGATED") {
    scheduleAnalyze();
  }
});
