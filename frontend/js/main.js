// Orquestador principal de Lex Penal v3 (Claude Desktop Editorial UX)
import {
  apiGet,
  clearTray,
  esc,
  fmtNum,
  removeCitationFromTray,
  state,
  updateTrayBadge,
} from "./api.js";
import { initAuditModule, loadAuditDashboard } from "./audit.js";
import { initCasesModule, loadCasesList } from "./cases.js";
import { initChatModule, loadChatHistory, syncChatCaseSelector } from "./chat.js";
import { initDrafterModule, loadDraftsList, loadTemplatesList } from "./drafter.js";
import { initFlowchartModule, loadJurisdictionMap } from "./flowchart.js";
import { initOnlineModule, loadOnlinePortals } from "./online.js";
import { initPrecedentsModule, loadPrecedentsView } from "./precedents.js";
import { initSearchAndViewer, loadSearchFacets, runLibrarySearch } from "./search.js";
import { initV2Features, loadCodesCatalog, loadProfileAndHolidays, switchSubTab } from "./v2_features.js";

window.loadPrecedentsViewProxy = loadPrecedentsView;
window.loadOnlinePortalsProxy = loadOnlinePortals;
window.loadAuditDashboardProxy = loadAuditDashboard;

function switchView(viewId) {
  if (viewId === "precedents") {
    switchView("search");
    switchSubTab("search", "precedents-pane");
    return;
  }
  if (viewId === "online") {
    switchView("system");
    switchSubTab("system", "sys-online");
    return;
  }
  if (viewId === "audit") {
    switchView("system");
    switchSubTab("system", "sys-audit");
    return;
  }

  state.currentView = viewId;
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${viewId}`));
  document.querySelectorAll(".nav-item[data-view]").forEach((b) => b.classList.toggle("active", b.dataset.view === viewId));

  if (viewId === "chat") {
    loadChatHistory();
  } else if (viewId === "map") {
    loadJurisdictionMap(state.currentJurisdiction);
  } else if (viewId === "cases") {
    loadCasesList(state.activeCaseId);
  } else if (viewId === "search") {
    loadSearchFacets();
    loadCodesCatalog();
    runLibrarySearch();
  } else if (viewId === "drafter") {
    loadTemplatesList();
    loadDraftsList();
  } else if (viewId === "system") {
    loadProfileAndHolidays();
    loadAuditDashboard();
    loadOnlinePortals();
  }
}

window.switchAppView = switchView;

async function refreshSidebarStats() {
  try {
    const h = await apiGet("/api/health");
    const uniqueTotal = (h.docs_done || 0) + (h.docs_pending || 0);
    const pill = document.getElementById("sidebar-compact-status");
    if (pill) {
      pill.textContent = `${fmtNum(h.docs_done)} fuentes · ${fmtNum(h.total_pages)} págs.`;
    }
    const statDocs = document.getElementById("stat-docs");
    if (statDocs) statDocs.textContent = `${fmtNum(h.docs_done)} / ${fmtNum(uniqueTotal || h.docs_total)}`;
    const statPages = document.getElementById("stat-pages");
    if (statPages) statPages.textContent = `${fmtNum(h.total_pages)} (${fmtNum(h.pages_ocr)} OCR)`;
    const statWords = document.getElementById("stat-words");
    if (statWords) statWords.textContent = fmtNum(h.total_words);
    const statSem = document.getElementById("stat-sem");
    if (statSem) statSem.textContent = h.semantic_available ? "Activa" : "Pendiente";
    const badge = document.getElementById("badge-cases");
    if (badge) badge.textContent = String(h.cases_count || 0);
  } catch {}
}

async function updateHumanGreeting() {
  const el = document.getElementById("chat-greeting-title");
  if (!el) return;
  const hr = new Date().getHours();
  const base = hr < 12 ? "Buenos días" : hr < 20 ? "Buenas tardes" : "Buenas noches";
  let firstName = "";
  try {
    const p = await apiGet("/api/profile");
    if (p?.full_name) {
      firstName = p.full_name.replace(/^(?:Dr\.?|Dra\.?)\s+/i, "").trim().split(/\s+/)[0] || "";
    }
  } catch {}
  el.textContent = firstName ? `${base}, ${firstName}` : `${base}. ¿En qué trabajamos?`;
}

function renderTrayModal() {
  const list = document.getElementById("tray-list");
  if (!state.citationsTray.length) {
    list.innerHTML = `<p class="muted">Todavía no guardaste citas. Tocá <strong>Citar</strong> en cualquier libro, código o fallo.</p>`;
    return;
  }
  list.innerHTML = state.citationsTray
    .map(
      (c, idx) => `
    <div class="lib-mini-card" style="display:flex;justify-content:space-between;gap:10px;align-items:flex-start;">
      <div>
        <strong>${esc(c.title)} ${c.page_number ? `<span class="pill pill-blue">Pág. ${c.page_number}</span>` : ""} ${c.citation ? `<span class="pill pill-gold">${esc(c.citation)}</span>` : ""}</strong>
        <div class="muted" style="font-size:0.78rem;margin-top:4px;">"${esc((c.excerpt || "").slice(0, 260))}"</div>
      </div>
      <button class="btn btn-sm btn-danger tray-del" data-idx="${idx}">✕</button>
    </div>
  `
    )
    .join("");

  list.querySelectorAll(".tray-del").forEach((btn) => {
    btn.addEventListener("click", () => {
      removeCitationFromTray(Number(btn.dataset.idx));
      renderTrayModal();
    });
  });
}

async function bootstrap() {
  document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  // Sidebar colapsable estilo Claude Desktop
  const shell = document.getElementById("app-shell");
  const reopenBtn = document.getElementById("btn-reopen-sidebar");
  const setCollapsed = (collapsed) => {
    shell?.classList.toggle("sidebar-collapsed", collapsed);
    reopenBtn?.classList.toggle("hidden", !collapsed);
  };
  document.getElementById("btn-toggle-sidebar")?.addEventListener("click", () => setCollapsed(true));
  reopenBtn?.addEventListener("click", () => setCollapsed(false));

  // Filtros avanzados colapsables en Biblioteca
  document.getElementById("btn-toggle-adv-filters")?.addEventListener("click", (e) => {
    const box = document.getElementById("search-adv-filters");
    if (!box) return;
    const isHidden = box.classList.toggle("hidden");
    e.currentTarget.textContent = isHidden ? "Filtros ▾" : "Filtros ▴";
  });

  // Tema Editorial Claro por defecto en v3 (respetando cambio manual del usuario)
  const savedTheme = localStorage.getItem("lex_penal_theme_v3") || "light";
  document.documentElement.dataset.theme = savedTheme;
  document.getElementById("btn-toggle-theme")?.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("lex_penal_theme_v3", next);
  });

  updateTrayBadge();
  document.getElementById("btn-open-tray")?.addEventListener("click", () => {
    renderTrayModal();
    document.getElementById("tray-modal").classList.remove("hidden");
  });
  document.getElementById("tray-close")?.addEventListener("click", () => {
    document.getElementById("tray-modal").classList.add("hidden");
  });
  document.getElementById("tray-clear")?.addEventListener("click", () => {
    clearTray();
    renderTrayModal();
  });
  document.getElementById("tray-go-drafter")?.addEventListener("click", () => {
    document.getElementById("tray-modal").classList.add("hidden");
    switchView("drafter");
  });

  initChatModule();
  initFlowchartModule();
  initCasesModule();
  initSearchAndViewer();
  initDrafterModule();
  initPrecedentsModule();
  initOnlineModule();
  initAuditModule();
  initV2Features();

  try {
    const authSt = await apiGet("/api/auth/status");
    if (authSt.auth_enabled) {
      const logoutBtn = document.getElementById("btn-logout");
      logoutBtn?.classList.remove("hidden");
      logoutBtn?.addEventListener("click", async () => {
        await fetch("/api/auth/logout", { method: "POST" });
        window.location.href = "/login";
      });
    }
  } catch {}

  await updateHumanGreeting();
  await refreshSidebarStats();
  await loadCasesList();
  syncChatCaseSelector();
  await loadChatHistory();
  await loadJurisdictionMap("CABA");

  setInterval(refreshSidebarStats, 20000);
}

bootstrap();
