const PROGRESS_KEY = "studytoon_reading_progress_v2";
const SETTINGS_KEY = "studytoon_reader_settings_v1";

// Views
const libraryView = document.getElementById("library-view");
const detailView = document.getElementById("detail-view");
const readerView = document.getElementById("reader-view");

// Library DOM
const searchInput = document.getElementById("search-input");
const refreshBtn = document.getElementById("refresh-btn");
const continueSection = document.getElementById("continue-section");
const continueGrid = document.getElementById("continue-grid");
const libraryGrid = document.getElementById("library-grid");
const libraryCount = document.getElementById("library-count");
const emptyState = document.getElementById("empty-state");

// Detail DOM
const detailBackBtn = document.getElementById("detail-back-btn");
const detailHeaderTitle = document.getElementById("detail-header-title");
const detailBackdrop = document.getElementById("detail-backdrop");
const detailCover = document.getElementById("detail-cover");
const detailStatus = document.getElementById("detail-status");
const detailGenre = document.getElementById("detail-genre");
const detailTitle = document.getElementById("detail-title");
const detailDesc = document.getElementById("detail-desc");
const detailStats = document.getElementById("detail-stats");
const detailPrimaryCta = document.getElementById("detail-primary-cta");
const detailFirstCta = document.getElementById("detail-first-cta");
const detailAllCta = document.getElementById("detail-all-cta");
const detailEpCount = document.getElementById("detail-ep-count");
const detailSortBtn = document.getElementById("detail-sort-btn");
const detailEpisodeList = document.getElementById("detail-episode-list");

// Reader DOM
const readerTopBar = document.getElementById("reader-top-bar");
const readerBottomBar = document.getElementById("reader-bottom-bar");
const readerBackBtn = document.getElementById("reader-back-btn");
const readerSeriesTitle = document.getElementById("reader-series-title");
const readerEpisodeTitle = document.getElementById("reader-episode-title");
const settingsToggleBtn = document.getElementById("settings-toggle-btn");
const settingsPanel = document.getElementById("settings-panel");
const readerCanvas = document.getElementById("reader-canvas");
const progressWrap = document.getElementById("progress-wrap");
const progressFill = document.getElementById("progress-fill");
const readerProgressText = document.getElementById("reader-progress-text");
const prevEpBtn = document.getElementById("prev-ep-btn");
const drawerOpenBtn = document.getElementById("drawer-open-btn");
const nextEpBtn = document.getElementById("next-ep-btn");
const autoscrollQuickBtn = document.getElementById("autoscroll-quick-btn");
const scrollTopBtn = document.getElementById("scroll-top-btn");

// Drawer & Toast DOM
const drawerBackdrop = document.getElementById("drawer-backdrop");
const episodeDrawer = document.getElementById("episode-drawer");
const drawerSeriesTitle = document.getElementById("drawer-series-title");
const drawerEpCount = document.getElementById("drawer-ep-count");
const drawerCloseBtn = document.getElementById("drawer-close-btn");
const drawerList = document.getElementById("drawer-list");
const drawerDetailBtn = document.getElementById("drawer-detail-btn");
const toastEl = document.getElementById("toast");

// State
let allProjects = [];
let currentManifest = null;
let currentEpisodeIdx = 0; // 0-based index into normalizedEpisodes
let normalizedEpisodes = [];
let detailSortAsc = true;
let uiVisible = true;
let saveTimer = null;
let toastTimer = null;
let autoScrollRaf = null;
let autoScrollLastTs = 0;

let settings = loadSettings();

function loadSettings() {
  const defaults = { mode: "episode", width: "800", theme: "dark", autoScrollSpeed: 0 };
  try {
    return { ...defaults, ...JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}") };
  } catch {
    return defaults;
  }
}

function saveSettings() {
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
}

function loadProgressMap() {
  try {
    return JSON.parse(localStorage.getItem(PROGRESS_KEY) || "{}");
  } catch {
    return {};
  }
}

function saveProjectProgress(projectId, epId, epTitle, scrollY, percent) {
  const map = loadProgressMap();
  const prev = map[projectId] || { episodes: {} };
  const epMap = prev.episodes || {};
  const clampedPct = Math.min(100, Math.max(0, Math.round(percent)));
  const prevEp = epMap[epId] || {};
  epMap[epId] = {
    scrollY: Math.max(0, Math.round(scrollY)),
    percent: clampedPct,
    completed: Boolean(prevEp.completed || clampedPct >= 92),
    updatedAt: Date.now(),
  };
  map[projectId] = {
    lastEpisodeId: epId,
    lastEpisodeTitle: epTitle,
    scrollY: Math.max(0, Math.round(scrollY)),
    percent: clampedPct,
    updatedAt: Date.now(),
    episodes: epMap,
  };
  localStorage.setItem(PROGRESS_KEY, JSON.stringify(map));
}

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.remove("hidden");
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.add("hidden"), 1800);
}

function statusLabel(status) {
  const labels = {
    INITIALIZED: "준비 중",
    SOURCE_ANALYZED: "분석 완료",
    STORY_PLANNED: "스토리 완성",
    ART_READY: "아트 준비",
    PRODUCING: "제작 중",
    REVIEWING: "검수 중",
    COMPLETED: "완결",
    BLOCKED: "중단됨",
  };
  return labels[status] || status;
}

function normalizeEpisodes(manifest) {
  const pages = manifest.pages || [];
  const raw = manifest.episodes || [];
  if (raw.length > 0 && pages.length > 0) {
    return raw.map((ep, idx) => {
      const start = Math.max(0, Math.min(ep.start_page_index ?? 0, pages.length - 1));
      const nextStart =
        idx + 1 < raw.length
          ? Math.max(start + 1, Math.min(raw[idx + 1].start_page_index ?? pages.length, pages.length))
          : pages.length;
      const end = ep.end_page_index != null ? ep.end_page_index : Math.max(start, nextStart - 1);
      return {
        id: ep.id || `ep${String(idx + 1).padStart(2, "0")}`,
        title: ep.title || `${idx + 1}화`,
        start_page_index: start,
        end_page_index: end,
        page_count: end - start + 1,
        thumbnail_url: ep.thumbnail_url || (pages[start] ? pages[start].url : null),
        scene_titles: ep.scene_titles || [],
      };
    });
  }
  if (pages.length === 0) return [];
  return [
    {
      id: "full",
      title: "전체 보기 (단편)",
      start_page_index: 0,
      end_page_index: pages.length - 1,
      page_count: pages.length,
      thumbnail_url: pages[0].url,
      scene_titles: [],
    },
  ];
}

function applyReaderSettingsUI() {
  document.body.dataset.theme = settings.theme;
  readerCanvas.className = `reader-canvas width-${settings.width}`;

  document.querySelectorAll("#mode-group .seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.mode === settings.mode);
  });
  document.querySelectorAll("#width-group .seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.width === settings.width);
  });
  document.querySelectorAll("#theme-group .seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.theme === settings.theme);
  });
  document.querySelectorAll("#autoscroll-group .seg-btn").forEach((b) => {
    b.classList.toggle("active", Number(b.dataset.speed) === Number(settings.autoScrollSpeed));
  });
  autoscrollQuickBtn.classList.toggle("active", settings.autoScrollSpeed > 0);
  autoscrollQuickBtn.textContent = settings.autoScrollSpeed > 0 ? `⏸ ${settings.autoScrollSpeed}x` : "▶ 자동";
}

function stopAutoScroll() {
  if (autoScrollRaf) {
    cancelAnimationFrame(autoScrollRaf);
    autoScrollRaf = null;
  }
  autoScrollLastTs = 0;
}

function startAutoScroll() {
  stopAutoScroll();
  if (!currentManifest || settings.autoScrollSpeed <= 0) return;
  const pxPerSecMap = { 1: 70, 2: 145, 3: 240 };
  const speedPx = pxPerSecMap[settings.autoScrollSpeed] || 70;

  function step(ts) {
    if (!currentManifest || settings.autoScrollSpeed <= 0) return;
    if (!autoScrollLastTs) autoScrollLastTs = ts;
    const dt = Math.min(0.1, (ts - autoScrollLastTs) / 1000);
    autoScrollLastTs = ts;

    const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
    if (window.scrollY >= maxScroll - 2) {
      settings.autoScrollSpeed = 0;
      applyReaderSettingsUI();
      stopAutoScroll();
      return;
    }
    window.scrollBy(0, speedPx * dt);
    autoScrollRaf = requestAnimationFrame(step);
  }
  autoScrollRaf = requestAnimationFrame(step);
}

function setBarsVisible(visible) {
  uiVisible = visible;
  readerTopBar.classList.toggle("ui-hidden", !visible);
  readerBottomBar.classList.toggle("ui-hidden", !visible);
  if (!visible) settingsPanel.classList.add("hidden");
}

function openDrawer() {
  if (!currentManifest) return;
  drawerSeriesTitle.textContent = currentManifest.title;
  drawerEpCount.textContent = `총 ${normalizedEpisodes.length}화`;
  renderEpisodeListInto(drawerList, currentManifest, normalizedEpisodes, true, true);
  drawerBackdrop.classList.remove("hidden");
  episodeDrawer.classList.remove("hidden");
  settingsPanel.classList.add("hidden");
}

function closeDrawer() {
  drawerBackdrop.classList.add("hidden");
  episodeDrawer.classList.add("hidden");
}

/* ==================== 1. LIBRARY VIEW ==================== */
function createProjectCard(project, progress) {
  const card = document.createElement("article");
  card.className = "card";
  card.addEventListener("click", () => {
    window.location.hash = `#detail/${encodeURIComponent(project.project_id)}`;
  });

  const coverWrap = document.createElement("div");
  coverWrap.className = "card-cover-wrap";

  if (project.cover) {
    const img = document.createElement("img");
    img.className = "card-cover";
    img.src = project.cover;
    img.alt = project.title;
    img.loading = "lazy";
    coverWrap.appendChild(img);
  } else {
    const ph = document.createElement("div");
    ph.className = "card-placeholder";
    ph.textContent = "표지 준비 중";
    coverWrap.appendChild(ph);
  }

  if (project.status && project.status !== "COMPLETED") {
    const badge = document.createElement("span");
    badge.className = "status-badge";
    badge.textContent = statusLabel(project.status);
    coverWrap.appendChild(badge);
  }

  const epCount = project.episode_count || 0;
  const countBadge = document.createElement("span");
  countBadge.className = "ep-count-badge";
  countBadge.textContent = epCount > 1 ? `총 ${epCount}화` : `${project.page_count || 0}컷`;
  coverWrap.appendChild(countBadge);

  if (progress && progress.lastEpisodeId) {
    const contBtn = document.createElement("button");
    contBtn.type = "button";
    contBtn.className = "continue-badge";
    const shortEp = progress.lastEpisodeTitle
      ? progress.lastEpisodeTitle.split(".")[0]
      : `${progress.percent || 0}%`;
    contBtn.textContent = `이어 읽기 · ${shortEp}`;
    contBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      window.location.hash = `#read/${encodeURIComponent(project.project_id)}/${encodeURIComponent(progress.lastEpisodeId)}`;
    });
    coverWrap.appendChild(contBtn);

    const pBar = document.createElement("div");
    pBar.className = "card-progress-bar";
    const pFill = document.createElement("div");
    pFill.className = "card-progress-fill";
    pFill.style.width = `${progress.percent || 0}%`;
    pBar.appendChild(pFill);
    coverWrap.appendChild(pBar);
  }

  const body = document.createElement("div");
  body.className = "card-body";

  if (project.genre) {
    const genre = document.createElement("div");
    genre.className = "card-genre";
    genre.textContent = project.genre;
    body.appendChild(genre);
  }

  const title = document.createElement("h3");
  title.className = "card-title";
  title.textContent = project.title;
  body.appendChild(title);

  const desc = document.createElement("p");
  desc.className = "card-desc";
  desc.textContent = project.description || "";
  body.appendChild(desc);

  card.appendChild(coverWrap);
  card.appendChild(body);
  return card;
}

function renderFilteredLibrary() {
  const q = (searchInput.value || "").trim().toLowerCase();
  const progressMap = loadProgressMap();

  const filtered = q
    ? allProjects.filter(
        (p) =>
          (p.title || "").toLowerCase().includes(q) ||
          (p.genre || "").toLowerCase().includes(q) ||
          (p.description || "").toLowerCase().includes(q)
      )
    : allProjects;

  libraryGrid.innerHTML = "";
  continueGrid.innerHTML = "";
  libraryCount.textContent = `${filtered.length}작품`;

  if (allProjects.length === 0) {
    emptyState.classList.remove("hidden");
    continueSection.classList.add("hidden");
    return;
  }
  emptyState.classList.add("hidden");

  const inProgress = filtered
    .filter((p) => progressMap[p.project_id] && progressMap[p.project_id].lastEpisodeId && p.page_count > 0)
    .sort((a, b) => (progressMap[b.project_id].updatedAt || 0) - (progressMap[a.project_id].updatedAt || 0));

  if (inProgress.length > 0 && !q) {
    continueSection.classList.remove("hidden");
    for (const p of inProgress) {
      continueGrid.appendChild(createProjectCard(p, progressMap[p.project_id]));
    }
  } else {
    continueSection.classList.add("hidden");
  }

  for (const p of filtered) {
    libraryGrid.appendChild(createProjectCard(p, progressMap[p.project_id]));
  }
}

async function openLibrary() {
  stopAutoScroll();
  closeDrawer();
  currentManifest = null;
  detailView.classList.add("hidden");
  readerView.classList.add("hidden");
  libraryView.classList.remove("hidden");
  document.title = "Studytoon — 내 웹툰 보관함";

  const res = await fetch("/api/projects", { cache: "no-store" });
  const data = await res.json();
  allProjects = data.projects || [];
  renderFilteredLibrary();
}

/* ==================== 2. SERIES DETAIL VIEW ==================== */
function renderEpisodeListInto(container, manifest, episodes, asc = true, isDrawer = false) {
  container.innerHTML = "";
  const prog = loadProgressMap()[manifest.project_id] || { episodes: {} };
  const epProgMap = prog.episodes || {};
  const list = asc ? [...episodes] : [...episodes].reverse();

  list.forEach((ep) => {
    const epIdx = episodes.findIndex((x) => x.id === ep.id);
    const epState = epProgMap[ep.id];
    const isCurrent = isDrawer && settings.mode === "episode" && epIdx === currentEpisodeIdx;

    const row = document.createElement("div");
    row.className = "ep-item";
    if (epState && epState.completed) row.classList.add("is-read");
    if (isCurrent) row.classList.add("is-current");

    row.addEventListener("click", () => {
      closeDrawer();
      if (settings.mode === "all" && isDrawer) {
        const targetImg = readerCanvas.querySelector(`img[data-page-index="${ep.start_page_index}"]`);
        if (targetImg) targetImg.scrollIntoView({ behavior: "smooth", block: "start" });
        return;
      }
      window.location.hash = `#read/${encodeURIComponent(manifest.project_id)}/${encodeURIComponent(ep.id)}`;
    });

    const thumbWrap = document.createElement("div");
    thumbWrap.className = "ep-thumb-wrap";
    if (ep.thumbnail_url) {
      const img = document.createElement("img");
      img.className = "ep-thumb";
      img.src = ep.thumbnail_url;
      img.alt = ep.title;
      img.loading = "lazy";
      thumbWrap.appendChild(img);
    }

    const info = document.createElement("div");
    info.className = "ep-info";

    const titleEl = document.createElement("div");
    titleEl.className = "ep-title";
    titleEl.textContent = ep.title;
    info.appendChild(titleEl);

    if (ep.scene_titles && ep.scene_titles.length > 0 && !isDrawer) {
      const scEl = document.createElement("div");
      scEl.className = "ep-scenes";
      scEl.textContent = ep.scene_titles.join(" · ");
      info.appendChild(scEl);
    }

    const metaLine = document.createElement("div");
    metaLine.className = "ep-meta-line";
    metaLine.innerHTML = `<span>${ep.page_count}컷</span>`;

    if (isCurrent) {
      const pill = document.createElement("span");
      pill.className = "ep-status-pill reading";
      pill.textContent = "현재 감상 중";
      metaLine.appendChild(pill);
    } else if (epState && epState.completed) {
      const pill = document.createElement("span");
      pill.className = "ep-status-pill read";
      pill.textContent = "읽음";
      metaLine.appendChild(pill);
    } else if (epState && epState.percent > 0) {
      const pill = document.createElement("span");
      pill.className = "ep-status-pill reading";
      pill.textContent = `읽는 중 ${epState.percent}%`;
      metaLine.appendChild(pill);
    }

    info.appendChild(metaLine);

    const arrow = document.createElement("div");
    arrow.className = "ep-arrow";
    arrow.textContent = "›";

    row.appendChild(thumbWrap);
    row.appendChild(info);
    row.appendChild(arrow);
    container.appendChild(row);
  });
}

async function openDetail(projectId) {
  stopAutoScroll();
  closeDrawer();
  const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}`, { cache: "no-store" });
  if (!res.ok) {
    window.location.hash = "";
    return;
  }
  const manifest = await res.json();
  currentManifest = manifest;
  normalizedEpisodes = normalizeEpisodes(manifest);

  libraryView.classList.add("hidden");
  readerView.classList.add("hidden");
  detailView.classList.remove("hidden");
  document.title = `${manifest.title} — Studytoon`;
  window.scrollTo(0, 0);

  detailHeaderTitle.textContent = manifest.title;
  detailTitle.textContent = manifest.title;
  detailDesc.textContent = manifest.description || "";
  detailStatus.textContent = statusLabel(manifest.status || "COMPLETED");
  detailGenre.textContent = manifest.genre || "웹툰";
  detailGenre.classList.toggle("hidden", !manifest.genre);

  const coverUrl = manifest.cover_url || (manifest.pages && manifest.pages[0] ? manifest.pages[0].url : "");
  detailCover.src = coverUrl;
  detailCover.alt = manifest.title;
  detailBackdrop.style.backgroundImage = coverUrl ? `url("${coverUrl}")` : "none";

  const totalPages = (manifest.pages || []).length;
  detailStats.textContent = `총 ${normalizedEpisodes.length}화 · 전체 ${totalPages}페이지`;
  detailEpCount.textContent = `(${normalizedEpisodes.length}화)`;

  const prog = loadProgressMap()[manifest.project_id];
  const firstEp = normalizedEpisodes[0];

  if (!firstEp) {
    detailPrimaryCta.disabled = true;
    detailPrimaryCta.textContent = "원고 준비 중";
    detailFirstCta.classList.add("hidden");
    detailAllCta.classList.add("hidden");
  } else {
    detailPrimaryCta.disabled = false;
    if (prog && prog.lastEpisodeId && normalizedEpisodes.some((e) => e.id === prog.lastEpisodeId)) {
      const epObj = normalizedEpisodes.find((e) => e.id === prog.lastEpisodeId);
      detailPrimaryCta.textContent = `이어서 보기 · ${epObj.title.split(".")[0]} (${prog.percent || 0}%)`;
      detailPrimaryCta.onclick = () => {
        settings.mode = "episode";
        saveSettings();
        window.location.hash = `#read/${encodeURIComponent(manifest.project_id)}/${encodeURIComponent(epObj.id)}`;
      };
      detailFirstCta.classList.remove("hidden");
      detailFirstCta.onclick = () => {
        settings.mode = "episode";
        saveSettings();
        window.location.hash = `#read/${encodeURIComponent(manifest.project_id)}/${encodeURIComponent(firstEp.id)}`;
      };
    } else {
      detailPrimaryCta.textContent = normalizedEpisodes.length > 1 ? "1화부터 보기" : "감상하기";
      detailPrimaryCta.onclick = () => {
        settings.mode = "episode";
        saveSettings();
        window.location.hash = `#read/${encodeURIComponent(manifest.project_id)}/${encodeURIComponent(firstEp.id)}`;
      };
      detailFirstCta.classList.add("hidden");
    }

    if (normalizedEpisodes.length > 1) {
      detailAllCta.classList.remove("hidden");
      detailAllCta.onclick = () => {
        settings.mode = "all";
        saveSettings();
        window.location.hash = `#read/${encodeURIComponent(manifest.project_id)}/all`;
      };
    } else {
      detailAllCta.classList.add("hidden");
    }
  }

  detailSortBtn.textContent = detailSortAsc ? "1화부터 ▾" : "최신화부터 ▾";
  renderEpisodeListInto(detailEpisodeList, manifest, normalizedEpisodes, detailSortAsc, false);
}

/* ==================== 3. READER VIEW ==================== */
function updateNavButtons() {
  const isAll = settings.mode === "all" || normalizedEpisodes.length <= 1;
  prevEpBtn.disabled = isAll || currentEpisodeIdx <= 0;
  nextEpBtn.disabled = isAll || currentEpisodeIdx >= normalizedEpisodes.length - 1;
  drawerOpenBtn.disabled = normalizedEpisodes.length === 0;
}

function goToEpisodeByIndex(idx) {
  if (!currentManifest || idx < 0 || idx >= normalizedEpisodes.length) return;
  const targetEp = normalizedEpisodes[idx];
  settings.mode = "episode";
  saveSettings();
  window.location.hash = `#read/${encodeURIComponent(currentManifest.project_id)}/${encodeURIComponent(targetEp.id)}`;
}

function updateScrollProgress() {
  if (!currentManifest || readerView.classList.contains("hidden")) return;
  const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
  const pct = Math.min(100, Math.max(0, (window.scrollY / maxScroll) * 100));
  progressFill.style.width = `${pct.toFixed(1)}%`;
  readerProgressText.textContent = `${Math.round(pct)}%`;

  // In "all" mode, dynamically reflect which episode is currently in viewport
  let activeEp = normalizedEpisodes[currentEpisodeIdx];
  if (settings.mode === "all" && normalizedEpisodes.length > 1) {
    const viewMid = window.scrollY + window.innerHeight * 0.35;
    for (let i = normalizedEpisodes.length - 1; i >= 0; i--) {
      const marker = readerCanvas.querySelector(`[data-ep-start="${normalizedEpisodes[i].id}"]`);
      if (marker && marker.offsetTop <= viewMid) {
        activeEp = normalizedEpisodes[i];
        currentEpisodeIdx = i;
        readerEpisodeTitle.textContent = `전체 정주행 · ${activeEp.title}`;
        break;
      }
    }
  }

  if (saveTimer) clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    if (!currentManifest || !activeEp) return;
    const epId = settings.mode === "all" ? "all" : activeEp.id;
    const epTitle = settings.mode === "all" ? `전체 정주행` : activeEp.title;
    saveProjectProgress(currentManifest.project_id, epId, epTitle, window.scrollY, pct);
  }, 160);
}

async function openReader(projectId, requestedEpId) {
  stopAutoScroll();
  closeDrawer();
  settingsPanel.classList.add("hidden");

  if (!currentManifest || currentManifest.project_id !== projectId) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}`, { cache: "no-store" });
    if (!res.ok) {
      window.location.hash = "";
      return;
    }
    currentManifest = await res.json();
  }

  normalizedEpisodes = normalizeEpisodes(currentManifest);
  const pages = currentManifest.pages || [];

  if (requestedEpId === "all") {
    settings.mode = "all";
  } else if (requestedEpId) {
    settings.mode = "episode";
  }

  // Resolve episode index
  let epIdx = 0;
  if (requestedEpId && requestedEpId !== "all") {
    const found = normalizedEpisodes.findIndex((e) => e.id === requestedEpId);
    epIdx = found >= 0 ? found : 0;
  } else {
    const saved = loadProgressMap()[currentManifest.project_id];
    if (saved && saved.lastEpisodeId && saved.lastEpisodeId !== "all") {
      const found = normalizedEpisodes.findIndex((e) => e.id === saved.lastEpisodeId);
      if (found >= 0) epIdx = found;
    }
  }
  currentEpisodeIdx = epIdx;

  libraryView.classList.add("hidden");
  detailView.classList.add("hidden");
  readerView.classList.remove("hidden");
  setBarsVisible(true);
  applyReaderSettingsUI();
  updateNavButtons();

  const activeEp = normalizedEpisodes[currentEpisodeIdx];
  readerSeriesTitle.textContent = currentManifest.title;
  readerEpisodeTitle.textContent =
    settings.mode === "all" && normalizedEpisodes.length > 1
      ? `전체 정주행 (${normalizedEpisodes.length}화)`
      : activeEp
      ? activeEp.title
      : currentManifest.title;
  document.title = `${activeEp ? activeEp.title + " · " : ""}${currentManifest.title} — Studytoon`;

  readerCanvas.innerHTML = "";

  if (pages.length === 0) {
    const empty = document.createElement("div");
    empty.className = "reader-end";
    empty.textContent = "아직 퍼블리시된 원고 이미지가 없습니다.";
    readerCanvas.appendChild(empty);
    return;
  }

  const isAllMode = settings.mode === "all" || normalizedEpisodes.length <= 1;

  if (isAllMode) {
    const epStartLookup = new Map();
    normalizedEpisodes.forEach((ep) => epStartLookup.set(ep.start_page_index, ep));

    pages.forEach((page, idx) => {
      if (normalizedEpisodes.length > 1 && epStartLookup.has(idx)) {
        const ep = epStartLookup.get(idx);
        const div = document.createElement("div");
        div.className = idx === 0 ? "reader-ep-banner" : "reader-ep-divider";
        div.dataset.epStart = ep.id;
        div.innerHTML =
          idx === 0
            ? `<div class="reader-ep-banner-kicker">${currentManifest.title}</div><h2 class="reader-ep-banner-title">${ep.title}</h2>`
            : ep.title;
        readerCanvas.appendChild(div);
      }
      readerCanvas.appendChild(createPageImg(page, idx, currentManifest.title));
    });
  } else {
    const banner = document.createElement("div");
    banner.className = "reader-ep-banner";
    banner.innerHTML = `<div class="reader-ep-banner-kicker">${currentManifest.title} · ${currentEpisodeIdx + 1} / ${normalizedEpisodes.length}화</div><h2 class="reader-ep-banner-title">${activeEp.title}</h2>`;
    readerCanvas.appendChild(banner);

    for (let idx = activeEp.start_page_index; idx <= activeEp.end_page_index; idx++) {
      if (pages[idx]) {
        readerCanvas.appendChild(createPageImg(pages[idx], idx, currentManifest.title, idx - activeEp.start_page_index));
      }
    }
  }

  // Episode / Series End Card
  const endBlock = document.createElement("div");
  endBlock.className = "reader-end";
  endBlock.addEventListener("click", (e) => e.stopPropagation());

  const hasPrev = !isAllMode && currentEpisodeIdx > 0;
  const hasNext = !isAllMode && currentEpisodeIdx < normalizedEpisodes.length - 1;
  const nextEp = hasNext ? normalizedEpisodes[currentEpisodeIdx + 1] : null;

  const labelEl = document.createElement("div");
  labelEl.className = "reader-end-label";
  labelEl.textContent = hasNext
    ? `${activeEp.title} 끝`
    : "작품의 마지막 화까지 모두 감상했습니다.";
  endBlock.appendChild(labelEl);

  const titleEl = document.createElement("div");
  titleEl.className = "reader-end-title";
  titleEl.textContent = hasNext ? `다음 화: ${nextEp.title}` : currentManifest.title;
  endBlock.appendChild(titleEl);

  const actions = document.createElement("div");
  actions.className = "reader-end-actions";

  if (hasPrev) {
    const prevBtn = document.createElement("button");
    prevBtn.type = "button";
    prevBtn.className = "secondary-btn";
    prevBtn.textContent = "◀ 이전 화";
    prevBtn.addEventListener("click", () => goToEpisodeByIndex(currentEpisodeIdx - 1));
    actions.appendChild(prevBtn);
  }

  const listBtn = document.createElement("button");
  listBtn.type = "button";
  listBtn.className = "secondary-btn";
  listBtn.textContent = "☰ 회차 목록";
  listBtn.addEventListener("click", () => {
    window.location.hash = `#detail/${encodeURIComponent(currentManifest.project_id)}`;
  });
  actions.appendChild(listBtn);

  if (hasNext) {
    const nextBtn = document.createElement("button");
    nextBtn.type = "button";
    nextBtn.className = "primary-btn";
    nextBtn.textContent = "다음 화 보기 ▶";
    nextBtn.addEventListener("click", () => goToEpisodeByIndex(currentEpisodeIdx + 1));
    actions.appendChild(nextBtn);
  } else {
    if (normalizedEpisodes.length > 1) {
      const restartBtn = document.createElement("button");
      restartBtn.type = "button";
      restartBtn.className = "secondary-btn";
      restartBtn.textContent = "1화부터 다시 보기";
      restartBtn.addEventListener("click", () => goToEpisodeByIndex(0));
      actions.appendChild(restartBtn);
    }
    const libBtn = document.createElement("button");
    libBtn.type = "button";
    libBtn.className = "primary-btn";
    libBtn.textContent = "보관함으로 돌아가기";
    libBtn.addEventListener("click", () => {
      window.location.hash = "";
    });
    actions.appendChild(libBtn);
  }

  endBlock.appendChild(actions);
  readerCanvas.appendChild(endBlock);

  // Restore scroll position for this episode (unless completed >= 95%, then start at top)
  const prog = loadProgressMap()[currentManifest.project_id];
  const epKey = isAllMode ? "all" : activeEp.id;
  const savedEp = prog && prog.episodes ? prog.episodes[epKey] : null;
  const targetY = savedEp && savedEp.percent < 95 ? savedEp.scrollY || 0 : 0;

  requestAnimationFrame(() => {
    window.scrollTo(0, targetY);
    updateScrollProgress();
    if (settings.autoScrollSpeed > 0) startAutoScroll();
  });
}

function createPageImg(page, globalIdx, title, localIdx = globalIdx) {
  const img = document.createElement("img");
  img.className = "reader-page";
  img.src = page.url;
  img.alt = `${title} - ${globalIdx + 1}`;
  img.width = page.width;
  img.height = page.height;
  img.style.aspectRatio = `${page.width} / ${page.height}`;
  img.loading = localIdx < 3 ? "eager" : "lazy";
  img.decoding = "async";
  img.dataset.pageIndex = String(globalIdx);
  return img;
}

/* ==================== ROUTER & EVENTS ==================== */
function handleRoute() {
  const hash = window.location.hash || "";
  if (hash.startsWith("#detail/")) {
    const pid = decodeURIComponent(hash.slice("#detail/".length));
    openDetail(pid);
  } else if (hash.startsWith("#read/")) {
    const rest = hash.slice("#read/".length);
    const parts = rest.split("/");
    const pid = decodeURIComponent(parts[0] || "");
    const epId = parts[1] ? decodeURIComponent(parts[1]) : null;
    openReader(pid, epId);
  } else {
    openLibrary();
  }
}

// Library events
searchInput.addEventListener("input", renderFilteredLibrary);
refreshBtn.addEventListener("click", openLibrary);

// Detail events
detailBackBtn.addEventListener("click", () => {
  window.location.hash = "";
});

detailSortBtn.addEventListener("click", () => {
  detailSortAsc = !detailSortAsc;
  detailSortBtn.textContent = detailSortAsc ? "1화부터 ▾" : "최신화부터 ▾";
  if (currentManifest) {
    renderEpisodeListInto(detailEpisodeList, currentManifest, normalizedEpisodes, detailSortAsc, false);
  }
});

// Reader events
readerCanvas.addEventListener("click", () => {
  if (!settingsPanel.classList.contains("hidden")) {
    settingsPanel.classList.add("hidden");
    return;
  }
  setBarsVisible(!uiVisible);
});

readerBackBtn.addEventListener("click", () => {
  if (currentManifest) {
    window.location.hash = `#detail/${encodeURIComponent(currentManifest.project_id)}`;
  } else {
    window.location.hash = "";
  }
});

prevEpBtn.addEventListener("click", () => goToEpisodeByIndex(currentEpisodeIdx - 1));
nextEpBtn.addEventListener("click", () => goToEpisodeByIndex(currentEpisodeIdx + 1));
drawerOpenBtn.addEventListener("click", openDrawer);
drawerCloseBtn.addEventListener("click", closeDrawer);
drawerBackdrop.addEventListener("click", closeDrawer);
drawerDetailBtn.addEventListener("click", () => {
  closeDrawer();
  if (currentManifest) {
    window.location.hash = `#detail/${encodeURIComponent(currentManifest.project_id)}`;
  }
});

scrollTopBtn.addEventListener("click", () => {
  window.scrollTo({ top: 0, behavior: "smooth" });
});

// Interactive progress bar scrubbing
progressWrap.addEventListener("click", (e) => {
  const rect = progressWrap.getBoundingClientRect();
  const ratio = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
  const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
  window.scrollTo({ top: Math.round(maxScroll * ratio), behavior: "smooth" });
});

// Settings panel controls
settingsToggleBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  settingsPanel.classList.toggle("hidden");
});

document.querySelectorAll("#mode-group .seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const newMode = btn.dataset.mode;
    if (settings.mode === newMode) return;
    settings.mode = newMode;
    saveSettings();
    applyReaderSettingsUI();
    if (currentManifest) {
      if (newMode === "all") {
        window.location.hash = `#read/${encodeURIComponent(currentManifest.project_id)}/all`;
      } else {
        const ep = normalizedEpisodes[currentEpisodeIdx] || normalizedEpisodes[0];
        window.location.hash = `#read/${encodeURIComponent(currentManifest.project_id)}/${encodeURIComponent(ep.id)}`;
      }
    }
  });
});

document.querySelectorAll("#width-group .seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    settings.width = btn.dataset.width;
    saveSettings();
    applyReaderSettingsUI();
  });
});

document.querySelectorAll("#theme-group .seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    settings.theme = btn.dataset.theme;
    saveSettings();
    applyReaderSettingsUI();
  });
});

document.querySelectorAll("#autoscroll-group .seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    settings.autoScrollSpeed = Number(btn.dataset.speed);
    saveSettings();
    applyReaderSettingsUI();
    if (settings.autoScrollSpeed > 0) {
      startAutoScroll();
      showToast(`자동 스크롤 ${settings.autoScrollSpeed}x 시작`);
    } else {
      stopAutoScroll();
      showToast("자동 스크롤 중지");
    }
  });
});

autoscrollQuickBtn.addEventListener("click", () => {
  settings.autoScrollSpeed = settings.autoScrollSpeed > 0 ? 0 : 1;
  saveSettings();
  applyReaderSettingsUI();
  if (settings.autoScrollSpeed > 0) {
    startAutoScroll();
    showToast("자동 스크롤 시작 (1x)");
  } else {
    stopAutoScroll();
    showToast("자동 스크롤 중지");
  }
});

// Keyboard shortcuts in Reader View
window.addEventListener("keydown", (e) => {
  if (readerView.classList.contains("hidden")) return;
  if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;

  if (e.key === "Escape") {
    if (!episodeDrawer.classList.contains("hidden")) {
      closeDrawer();
    } else if (!settingsPanel.classList.contains("hidden")) {
      settingsPanel.classList.add("hidden");
    }
    return;
  }

  if (e.key === "ArrowLeft" && !prevEpBtn.disabled) {
    goToEpisodeByIndex(currentEpisodeIdx - 1);
  } else if (e.key === "ArrowRight" && !nextEpBtn.disabled) {
    goToEpisodeByIndex(currentEpisodeIdx + 1);
  } else if (e.key === "m" || e.key === "M" || e.key === "l" || e.key === "L") {
    if (episodeDrawer.classList.contains("hidden")) openDrawer();
    else closeDrawer();
  } else if (e.key === "h" || e.key === "H") {
    setBarsVisible(!uiVisible);
  } else if (e.key === " ") {
    e.preventDefault();
    const delta = Math.round(window.innerHeight * 0.82) * (e.shiftKey ? -1 : 1);
    window.scrollBy({ top: delta, behavior: "smooth" });
  }
});

window.addEventListener("scroll", updateScrollProgress, { passive: true });
window.addEventListener("hashchange", handleRoute);
window.addEventListener("DOMContentLoaded", () => {
  applyReaderSettingsUI();
  handleRoute();
});
