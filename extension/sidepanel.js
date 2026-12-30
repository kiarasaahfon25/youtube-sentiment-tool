const API_BASE = "http://127.0.0.1:8000";
// Use a smaller number (e.g. 50) for faster testing. The backend allows 1000 at most
const MAX_COMMENTS = 1000;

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
let currentVideoId = null; // video being analyzed or shown
let currentRequest = null; // AbortController for the request in progress

const els = {
  panelBody: document.getElementById("panelBody"),
  statusView: document.getElementById("statusView"),
  statusSpinner: document.getElementById("statusSpinner"),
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

function showStatus(message, { showRetry = false, loading = false } = {}) {
  els.statusView.classList.remove("hidden");
  els.resultsView.classList.add("hidden");
  els.statusMessage.textContent = message;
  els.statusSpinner.classList.toggle("hidden", !loading);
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

// Returns the video ID from a YouTube watch, shorts, live or youtu.be URL, otherwise null
function getVideoId(url) {
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return null;
  }

  const host = parsed.hostname.replace(/^(www|m)\./, "");
  const [, first, second] = parsed.pathname.split("/");
  let id = null;

  if (host === "youtu.be") {
    id = first;
  } else if (host === "youtube.com") {
    if (first === "watch") id = parsed.searchParams.get("v");
    else if (first === "shorts" || first === "live") id = second;
  }

  return /^[\w-]{11}$/.test(id || "") ? id : null;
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
  // At the limit there may be more comments, and YouTube sends the most relevant first
  const hitLimit = data.comments_fetched >= data.max_comments;
  els.commentCount.textContent = `${hitLimit ? "Top " : ""}${data.comments_analyzed.toLocaleString()} comments analyzed`;
  els.analyzedAt.textContent = `at ${new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}`;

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

async function requestAnalysis(url, signal) {
  const body = { url, max_comments: MAX_COMMENTS };

  let response;
  try {
    response = await fetch(`${API_BASE}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Can't reach the SentimentLens backend. Make sure it's running, then try again.");
  }

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    const detail = err.detail;
    const message = Array.isArray(detail)
      ? detail.map((e) => e.msg).join(", ")
      : detail || `Analysis failed (${response.status})`;
    throw new Error(message);
  }

  return response.json();
}

// Cancels any request in progress so an old video can't replace the current one
function cancelCurrentRequest() {
  currentRequest?.abort();
  currentRequest = null;
  setLoading(false);
}

// force: analyze again even if this video is already loading or shown (Refresh and Try again)
async function analyzeCurrentVideo({ force = false } = {}) {
  const url = await getActiveTabUrl();
  const videoId = getVideoId(url);

  if (!videoId) {
    cancelCurrentRequest();
    currentVideoId = null;
    showStatus("Open a YouTube video to see its comment analysis.", { showRetry: true });
    return;
  }

  if (videoId === currentVideoId && !force) return;

  cancelCurrentRequest();
  currentVideoId = videoId;
  const request = new AbortController();
  currentRequest = request;

  setLoading(true);
  showStatus("Analyzing comments… This can take a few minutes for videos with a lot of comments.", { loading: true });

  try {
    const data = await requestAnalysis(url, request.signal);
    if (request === currentRequest) renderAnalysis(data);
  } catch (error) {
    if (request === currentRequest) {
      showStatus(error.message || "Something went wrong. Try again.", { showRetry: true });
    }
  } finally {
    if (request === currentRequest) {
      currentRequest = null;
      setLoading(false);
    }
  }
}

els.refreshBtn.addEventListener("click", () => analyzeCurrentVideo({ force: true }));
els.retryBtn.addEventListener("click", () => analyzeCurrentVideo({ force: true }));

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
  analyzeDebounceTimer = setTimeout(() => analyzeCurrentVideo(), delay);
}

document.addEventListener("DOMContentLoaded", () => analyzeCurrentVideo());

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") {
    scheduleAnalyze();
  }
});

chrome.runtime.onMessage.addListener((message) => {
  // Each tab has its own panel. Hidden ones catch up through visibilitychange when shown again
  if (message.type === "YOUTUBE_NAVIGATED" && document.visibilityState === "visible") {
    scheduleAnalyze();
  }
});
