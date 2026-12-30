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

// Rounds percentages so they always add up to 100 (plain rounding can give 99 or 101)
function roundToHundred(values) {
  const rounded = values.map(Math.floor);
  const total = values.reduce((sum, v) => sum + v, 0);
  let missing = Math.round(total) - rounded.reduce((sum, v) => sum + v, 0);

  // Give the leftover points to the values that lost the most when rounded down
  const order = values.map((_, i) => i).sort((a, b) => (values[b] - rounded[b]) - (values[a] - rounded[a]));
  for (const i of order) {
    if (missing <= 0) break;
    rounded[i] += 1;
    missing -= 1;
  }
  return rounded;
}

// Positive and negative must differ by at least this many points to say which way comments lean
const LEAN_MARGIN = 10;

// Uses the same rounded percentages the panel shows, so the label always matches the numbers
function getOverallLabel(positive, negative, neutral) {
  if (positive + negative + neutral === 0) {
    return { label: "Nothing to Analyze", tag: "neutral", summary: "None of the comments contain text that can be analyzed." };
  }
  if (positive > 50) return { label: "Mostly Positive", tag: "positive", summary: "More than half of the comments are positive." };
  if (negative > 50) return { label: "Mostly Negative", tag: "negative", summary: "More than half of the comments are negative." };

  const difference = positive - negative;
  const lean = Math.abs(difference) < LEAN_MARGIN ? null : difference > 0 ? "positive" : "negative";

  if (neutral > 50) {
    if (!lean) return { label: "Mostly Neutral", tag: "neutral", summary: "More than half of the comments are neutral." };
    return {
      label: lean === "positive" ? "Mostly Neutral, Leaning Positive" : "Mostly Neutral, Leaning Negative",
      tag: "neutral",
      summary: `More than half of the comments are neutral. The rest are more ${lean} overall.`,
    };
  }

  if (lean === "positive") return { label: "Leaning Positive", tag: "positive", summary: "More comments are positive than negative, but not a majority." };
  if (lean === "negative") return { label: "Leaning Negative", tag: "negative", summary: "More comments are negative than positive, but not a majority." };
  return { label: "Mixed Sentiment", tag: "neutral", summary: "Positive and negative comments are close to even." };
}

const RING_COLORS = {
  positive: ["#22c55e", "#4ade80"],
  neutral: ["#6b7280", "#9ca3af"],
  negative: ["#ef4444", "#f87171"],
};

// The ring fills to the positive percentage and takes its colour from the overall label
function updateScoreRing(positive, tag) {
  const arcLength = 235.6;
  const filled = (positive / 100) * arcLength;
  els.scoreArc.setAttribute("stroke-dasharray", `${filled} 314.2`);

  const [start, end] = RING_COLORS[tag];
  document.getElementById("sentGrad").innerHTML =
    `<stop offset="0%" stop-color="${start}" /><stop offset="100%" stop-color="${end}" />`;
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

// Saved results can be from yesterday, so include the date when it isn't today
function formatAnalyzedAt(isoTime) {
  const date = new Date(isoTime);
  const time = date.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  if (date.toDateString() === new Date().toDateString()) return `at ${time}`;
  return `${date.toLocaleDateString([], { month: "short", day: "numeric" })} at ${time}`;
}

function renderAnalysis(data) {
  lastReportData = data;

  const [positive, negative, neutral] = roundToHundred([
    data.positive_percentage,
    data.negative_percentage,
    data.neutral_percentage,
  ]);
  const { label, tag, summary } = getOverallLabel(positive, negative, neutral);

  els.videoTitle.textContent = data.video.title;
  // At the limit there may be more comments, and YouTube sends the most relevant first
  const hitLimit = data.comments_fetched >= data.max_comments;
  els.commentCount.textContent = `${hitLimit ? "Top " : ""}${data.comments_analyzed.toLocaleString()} comments analyzed`;
  els.analyzedAt.textContent = formatAnalyzedAt(data.analyzed_at);

  els.overallScore.textContent = `${positive}%`;
  updateScoreRing(positive, tag);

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

async function requestAnalysis(url, refresh, signal) {
  const body = { url, max_comments: MAX_COMMENTS, refresh };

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

// force: send a request even if this video is already loading or shown (Refresh and Try again)
// refresh: ignore the backend's saved result and analyze from scratch (Refresh only)
async function analyzeCurrentVideo({ force = false, refresh = false } = {}) {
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
    const data = await requestAnalysis(url, refresh, request.signal);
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

els.refreshBtn.addEventListener("click", () => analyzeCurrentVideo({ force: true, refresh: true }));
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
