// Idea Machine frontend logic (plain, beginner-friendly JavaScript)

const STUDIO_STORAGE_KEY = "idea_machine_studio_profile_v1";
const HISTORY_STORAGE_KEY = "idea_machine_history_v1";
const MAX_HISTORY = 5;

const state = {
  selectedContentType: "Song",
  selectedTone: "Cinematic",
  currentResult: null,
  history: [],
};

// Grab DOM elements once
const form = document.getElementById("idea-form");
const topicInput = document.getElementById("topic-input");
const contentTypeButtons = document.querySelectorAll("#content-type-group .seg-btn");
const toneButtons = document.querySelectorAll("#tone-group .chip-btn");
const loadingShimmer = document.getElementById("loading-shimmer");

const generateBtn = document.getElementById("generate-btn");
const generateSpinner = document.getElementById("generate-spinner");
const generateBtnText = document.getElementById("generate-btn-text");

const regenTitlesBtn = document.getElementById("regen-titles-btn");
const regenSpinner = document.getElementById("regen-spinner");
const regenBtnText = document.getElementById("regen-btn-text");

const apiKeyBanner = document.getElementById("api-key-banner");
const errorBanner = document.getElementById("error-banner");

const resultsSection = document.getElementById("results-section");
const resultsMeta = document.getElementById("results-meta");
const titlesList = document.getElementById("titles-list");
const descriptionOutput = document.getElementById("description-output");
const hashtagsOutput = document.getElementById("hashtags-output");
const hashtagsCount = document.getElementById("hashtags-count");

const historySection = document.getElementById("history-section");
const historyList = document.getElementById("history-list");

// Studio profile drawer elements
const openStudioBtn = document.getElementById("open-studio-btn");
const closeStudioBtn = document.getElementById("close-studio-btn");
const doneStudioBtn = document.getElementById("done-studio-btn");
const clearStudioBtn = document.getElementById("clear-studio-btn");
const studioDrawer = document.getElementById("studio-drawer");
const drawerBackdrop = document.getElementById("drawer-backdrop");
const studioActiveDot = document.getElementById("studio-active-dot");

const studioInputs = {
  studio_name: document.getElementById("studio-name"),
  youtube_url: document.getElementById("studio-youtube"),
  spotify_url: document.getElementById("studio-spotify"),
  instagram_url: document.getElementById("studio-instagram"),
  default_credits: document.getElementById("studio-credits"),
};

// --- Helpers ---

function showError(message) {
  errorBanner.textContent = message;
  errorBanner.classList.remove("hidden");
}

function clearError() {
  errorBanner.textContent = "";
  errorBanner.classList.add("hidden");
}

function setGenerating(isLoading) {
  generateBtn.disabled = isLoading;
  generateSpinner.classList.toggle("hidden", !isLoading);
  generateBtnText.textContent = isLoading ? "Generating..." : "Generate";
  loadingShimmer.classList.toggle("hidden", !isLoading);
  if (isLoading) {
    resultsSection.classList.add("hidden");
  }
}

function setRegenerating(isLoading) {
  regenTitlesBtn.disabled = isLoading;
  regenSpinner.classList.toggle("hidden", !isLoading);
  regenBtnText.textContent = isLoading ? "Refreshing..." : "Regenerate titles";
}

function getStudioProfile() {
  return {
    studio_name: studioInputs.studio_name.value.trim(),
    youtube_url: studioInputs.youtube_url.value.trim(),
    spotify_url: studioInputs.spotify_url.value.trim(),
    instagram_url: studioInputs.instagram_url.value.trim(),
    default_credits: studioInputs.default_credits.value.trim(),
  };
}

function saveStudioProfile() {
  const profile = getStudioProfile();
  localStorage.setItem(STUDIO_STORAGE_KEY, JSON.stringify(profile));
  const hasAnyField = Object.values(profile).some((value) => value.length > 0);
  studioActiveDot.classList.toggle("hidden", !hasAnyField);
}

function loadStudioProfile() {
  try {
    const raw = localStorage.getItem(STUDIO_STORAGE_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    for (const [key, input] of Object.entries(studioInputs)) {
      if (typeof saved[key] === "string") {
        input.value = saved[key];
      }
    }
    const hasAnyField = Object.values(getStudioProfile()).some((value) => value.length > 0);
    studioActiveDot.classList.toggle("hidden", !hasAnyField);
  } catch {
    // Ignore invalid local storage
  }
}

function loadHistory() {
  try {
    const raw = sessionStorage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) return;
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed)) {
      state.history = parsed.slice(0, MAX_HISTORY);
    }
  } catch {
    state.history = [];
  }
}

function saveHistory() {
  sessionStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(state.history.slice(0, MAX_HISTORY)));
}

// --- Rendering ---

function renderTitles(titles) {
  titlesList.innerHTML = "";
  titles.forEach((title) => {
    const li = document.createElement("li");

    const span = document.createElement("span");
    span.className = "title-text";
    span.textContent = title;

    const badge = document.createElement("span");
    badge.className = "char-badge" + (title.length >= 70 ? " over" : "");
    badge.textContent = `${title.length} chars`;

    li.appendChild(span);
    li.appendChild(badge);
    titlesList.appendChild(li);
  });
}

function renderResult(result) {
  state.currentResult = result;
  resultsMeta.textContent = `${result.content_type} · ${result.tone} · ${result.topic}`;
  renderTitles(result.titles);
  descriptionOutput.textContent = result.description;
  hashtagsOutput.textContent = result.hashtags.join(" ");
  hashtagsCount.textContent = `${result.hashtags.length} broad and niche tags ready to paste`;
  resultsSection.classList.remove("hidden");
}

function renderHistory() {
  if (!state.history.length) {
    historySection.classList.add("hidden");
    historyList.innerHTML = "";
    return;
  }

  historySection.classList.remove("hidden");
  historyList.innerHTML = "";

  state.history.forEach((item) => {
    const row = document.createElement("div");
    row.className = "history-item";

    const meta = document.createElement("div");
    meta.className = "history-item-meta";

    const title = document.createElement("div");
    title.className = "history-item-title";
    title.textContent = item.topic;

    const sub = document.createElement("div");
    sub.className = "history-item-sub";
    sub.textContent = `${item.content_type} · ${item.tone} · ${item.titles.length} titles`;

    meta.appendChild(title);
    meta.appendChild(sub);

    const loadBtn = document.createElement("button");
    loadBtn.type = "button";
    loadBtn.className = "secondary-btn";
    loadBtn.textContent = "Load";
    loadBtn.addEventListener("click", async () => {
      clearError();
      const loaded = { ...item };
      loaded.description = await formatDescriptionWithStudio(loaded.base_description);
      renderResult(loaded);
      window.scrollTo({ top: resultsSection.offsetTop - 80, behavior: "smooth" });
    });

    row.appendChild(meta);
    row.appendChild(loadBtn);
    historyList.appendChild(row);
  });
}

async function formatDescriptionWithStudio(baseDescription) {
  try {
    const res = await fetch("/api/format-description", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        base_description: baseDescription,
        studio: getStudioProfile(),
      }),
    });
    if (!res.ok) return state.currentResult?.description || baseDescription;
    const data = await res.json();
    return data.description;
  } catch {
    return state.currentResult?.description || baseDescription;
  }
}

// --- API Actions ---

async function handleGenerate(event) {
  event.preventDefault();
  clearError();

  const topic = topicInput.value.trim();
  if (!topic) {
    showError("Please enter a song or film topic before generating.");
    topicInput.focus();
    return;
  }

  setGenerating(true);
  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic,
        content_type: state.selectedContentType,
        tone: state.selectedTone,
        studio: getStudioProfile(),
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      showError(data.error || "Could not generate ideas. Please try again.");
      return;
    }

    renderResult(data);

    // Save to session history (keep latest 5)
    state.history.unshift(data);
    state.history = state.history.slice(0, MAX_HISTORY);
    saveHistory();
    renderHistory();
  } catch {
    showError("Could not reach the Idea Machine server. Is it still running?");
  } finally {
    setGenerating(false);
  }
}

async function handleRegenerateTitles() {
  if (!state.currentResult) return;
  clearError();
  setRegenerating(true);

  try {
    const response = await fetch("/api/regenerate-titles", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic: state.currentResult.topic,
        content_type: state.currentResult.content_type,
        tone: state.currentResult.tone,
        previous_titles: state.currentResult.titles,
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      showError(data.error || "Could not regenerate titles. Please try again.");
      return;
    }

    state.currentResult.titles = data.titles;
    renderTitles(data.titles);
  } catch {
    showError("Could not reach the Idea Machine server. Please try again.");
  } finally {
    setRegenerating(false);
  }
}

// --- Copy to Clipboard ---

async function copySection(target, button) {
  if (!state.currentResult) return;

  let text = "";
  if (target === "titles") {
    text = state.currentResult.titles.join("\n");
  } else if (target === "description") {
    text = descriptionOutput.textContent;
  } else if (target === "hashtags") {
    text = hashtagsOutput.textContent;
  }

  try {
    await navigator.clipboard.writeText(text);
    const original = button.textContent;
    button.textContent = "Copied ✓";
    button.classList.add("copied");
    setTimeout(() => {
      button.textContent = original;
      button.classList.remove("copied");
    }, 1500);
  } catch {
    showError("Clipboard permission was blocked by your browser. You can still select and copy the text.");
  }
}

// --- Studio Drawer ---

function openDrawer() {
  studioDrawer.classList.remove("hidden");
  drawerBackdrop.classList.remove("hidden");
}

async function closeDrawer() {
  studioDrawer.classList.add("hidden");
  drawerBackdrop.classList.add("hidden");
  saveStudioProfile();

  // If results are visible, refresh the footer immediately
  if (state.currentResult) {
    const updated = await formatDescriptionWithStudio(state.currentResult.base_description);
    state.currentResult.description = updated;
    descriptionOutput.textContent = updated;
  }
}

// --- Event Wiring ---

form.addEventListener("submit", handleGenerate);
regenTitlesBtn.addEventListener("click", handleRegenerateTitles);

topicInput.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    form.requestSubmit();
  }
});

contentTypeButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    contentTypeButtons.forEach((b) => {
      b.classList.remove("active");
      b.setAttribute("aria-checked", "false");
    });
    btn.classList.add("active");
    btn.setAttribute("aria-checked", "true");
    state.selectedContentType = btn.dataset.type;
  });
});

toneButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    toneButtons.forEach((b) => {
      b.classList.remove("active");
      b.setAttribute("aria-checked", "false");
    });
    btn.classList.add("active");
    btn.setAttribute("aria-checked", "true");
    state.selectedTone = btn.dataset.tone;
  });
});

document.querySelectorAll(".copy-btn").forEach((btn) => {
  btn.addEventListener("click", () => copySection(btn.dataset.copyTarget, btn));
});

openStudioBtn.addEventListener("click", openDrawer);
closeStudioBtn.addEventListener("click", closeDrawer);
doneStudioBtn.addEventListener("click", closeDrawer);
drawerBackdrop.addEventListener("click", closeDrawer);

clearStudioBtn.addEventListener("click", () => {
  Object.values(studioInputs).forEach((input) => {
    input.value = "";
  });
  saveStudioProfile();
});

Object.values(studioInputs).forEach((input) => {
  input.addEventListener("input", saveStudioProfile);
});

// --- Startup ---

async function init() {
  loadStudioProfile();
  loadHistory();
  renderHistory();

  try {
    const res = await fetch("/api/config");
    if (res.ok) {
      const cfg = await res.json();
      apiKeyBanner.classList.toggle("hidden", Boolean(cfg.has_api_key));
    }
  } catch {
    // Ignore startup config check errors
  }
}

init();
