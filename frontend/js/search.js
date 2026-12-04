// Buscador Híbrido Profundo + Visor PDF Grande (PDF.js 100% Offline) + Panel Lateral Vivo tipo NotebookLM
import { addCitationToTray, apiGet, esc, showToast, state } from "./api.js";

// =============================================================================
// CONFIGURACIÓN PDF.JS LOCAL 100% OFFLINE
// =============================================================================
let _pdfjsReady = false;
let _loadedPdfDoc = null;
let _loadedPdfUrl = "";
let _renderTask = null;

function ensurePdfJs() {
  if (_pdfjsReady) return Boolean(window.pdfjsLib);
  if (window.pdfjsLib) {
    window.pdfjsLib.GlobalWorkerOptions.workerSrc = "/static/vendor/pdfjs/pdf.worker.min.js";
    _pdfjsReady = true;
    return true;
  }
  return false;
}

async function getPdfDoc(url) {
  if (!ensurePdfJs()) return null;
  if (_loadedPdfDoc && _loadedPdfUrl === url) return _loadedPdfDoc;
  if (_loadedPdfDoc) {
    try { await _loadedPdfDoc.destroy(); } catch {}
    _loadedPdfDoc = null;
  }
  const loadingTask = window.pdfjsLib.getDocument({
    url,
    rangeChunkSize: 65536 * 4,
    disableAutoFetch: true,
    disableStream: false,
  });
  _loadedPdfDoc = await loadingTask.promise;
  _loadedPdfUrl = url;
  return _loadedPdfDoc;
}

// =============================================================================
// FACETAS Y BUSCADOR DE BIBLIOTECA
// =============================================================================
export async function loadSearchFacets() {
  try {
    const f = await apiGet("/api/facets");
    fillSelect("filter-jur", "Jurisdicción: Todas", f.jurisdictions);
    fillSelect("filter-cat", "Tipo de Fuente: Todas", f.categories);
    fillSelect("filter-inst", "Instituto: Todos", f.institutes);
    fillSelect("filter-author", "Autor: Todos", f.authors);
    fillSelect("filter-folder", "Carpeta: Todas", f.folders);
  } catch {}
}

function fillSelect(id, allLabel, items) {
  const el = document.getElementById(id);
  if (!el) return;
  const prev = el.value;
  el.innerHTML = `<option value="ALL">${esc(allLabel)}</option>`;
  for (const it of items || []) {
    const opt = document.createElement("option");
    opt.value = it.value;
    opt.textContent = `${it.value} (${it.count})`;
    el.appendChild(opt);
  }
  if (prev && [...el.options].some((o) => o.value === prev)) el.value = prev;
}

export async function runLibrarySearch(overrideQuery = null) {
  const input = document.getElementById("search-input");
  if (!input) return;
  if (overrideQuery !== null) input.value = overrideQuery;

  const q = input.value.trim();
  const mode = document.getElementById("search-mode")?.value || "hybrid";
  const jur = document.getElementById("filter-jur")?.value || "ALL";
  const cat = document.getElementById("filter-cat")?.value || "ALL";
  const inst = document.getElementById("filter-inst")?.value || "ALL";
  const author = document.getElementById("filter-author")?.value || "ALL";
  const folder = document.getElementById("filter-folder")?.value || "ALL";
  const origin = document.getElementById("filter-origin")?.value || "ALL";
  const includeGeneral = Boolean(document.getElementById("filter-include-general")?.checked);

  const params = new URLSearchParams({
    q,
    mode,
    jurisdiction: jur,
    category: cat,
    institute: inst,
    author,
    folder,
    origin,
    include_general: includeGeneral ? "true" : "false",
    limit: "40",
  });

  const metaEl = document.getElementById("search-meta-line");
  const grid = document.getElementById("search-results");
  if (metaEl) metaEl.textContent = "Buscando en tu biblioteca penal y fuentes oficiales…";

  try {
    const res = await apiGet(`/api/search?${params.toString()}`);
    const modeLabel =
      res.mode_used === "hybrid"
        ? "Inteligente (exacta + concepto)"
        : res.mode_used === "semantic"
        ? "Por concepto"
        : res.mode_used === "lexical"
        ? "Frase exacta"
        : "Exploración";

    if (metaEl) {
      metaEl.innerHTML = `
        <strong>${res.total}</strong> resultados en <strong>${res.elapsed_ms} ms</strong>
        · Modo: <span class="pill pill-blue">${esc(modeLabel)}</span>
      `;
    }

    if (!res.results.length) {
      grid.innerHTML = `
        <div class="empty-state card">
          <h3>Sin resultados para esa consulta</h3>
          <p>Probá con términos más amplios, quitá filtros o activá "Incluir libros generales".</p>
        </div>
      `;
      return;
    }

    grid.innerHTML = res.results
      .map((r) => {
        const tierBadge =
          r.authority_tier === 1
            ? '<span class="pill pill-gold">Alta autoridad</span>'
            : "";
        const yearBadge = r.pub_year ? `<span class="pill">${r.pub_year}</span>` : "";
        const originBadge =
          r.source_origin === "online"
            ? '<span class="pill pill-purple">Fuente oficial</span>'
            : '<span class="pill pill-green">Biblioteca</span>';

        return `
        <article class="result-card">
          <div class="result-head">
            <div>
              <div class="result-title" data-doc="${r.document_id}" data-page="${r.page_number}">
                ${esc(r.title)}
              </div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:5px;">
                <span class="pill pill-blue">Pág. ${r.page_number} / ${r.total_pages || "?"}</span>
                ${tierBadge}
                ${yearBadge}
                <span class="pill">${esc(r.category)}</span>
                ${originBadge}
                ${(r.jurisdictions || []).slice(0, 3).map((j) => `<span class="pill">${esc(j)}</span>`).join("")}
                ${(r.authors || []).slice(0, 2).map((a) => `<span class="pill pill-purple">${esc(a)}</span>`).join("")}
              </div>
            </div>
            <div style="display:flex;gap:6px;flex-shrink:0;">
              <button class="btn btn-sm btn-primary btn-open-res" data-doc="${r.document_id}" data-page="${r.page_number}">Abrir PDF</button>
              <button class="btn btn-sm btn-gold btn-cite-res"
                data-title="${esc(r.title)}"
                data-page="${r.page_number}"
                data-path="${esc(r.file_path)}"
                data-excerpt="${esc((r.snippet || "").replace(/<[^>]+>/g, ""))}">Citar</button>
            </div>
          </div>

          <div class="result-snippet">${r.snippet || "(Sin vista previa de texto)"}</div>

          <div class="result-footer">
            <span>${esc(r.folder_label)}</span>
            <span>Relevancia ${r.score}</span>
          </div>
        </article>
      `;
      })
      .join("");

    grid.querySelectorAll(".result-title, .btn-open-res").forEach((el) => {
      el.addEventListener("click", () => openDocumentViewer(Number(el.dataset.doc), Number(el.dataset.page), q));
    });
    grid.querySelectorAll(".btn-cite-res").forEach((btn) => {
      btn.addEventListener("click", () => {
        addCitationToTray({
          title: btn.dataset.title,
          page_number: Number(btn.dataset.page),
          file_path: btn.dataset.path,
          excerpt: btn.dataset.excerpt,
        });
      });
    });
  } catch (err) {
    if (metaEl) metaEl.textContent = `Error: ${err.message}`;
  }
}

// =============================================================================
// VISOR PDF GRANDE (PDF.JS FIT-WIDTH POR DEFECTO + HIGHLIGHT + SELECCIÓN FLOTANTE)
// =============================================================================
let viewerMode = "pdf"; // pdf (grande por defecto!) | split | text
let viewerZoomScale = "fit"; // "fit" (ancho completo) o número (ej. 1.25)
let viewerFontSize = 1.02;
let viewerSearchTerm = "";
let viewerMatches = [];
let viewerMatchIndex = -1;
let viewerDirectUrl = null;
let viewerDirectTitle = "";

function escapeRegex(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function applyViewerMode(mode) {
  viewerMode = mode;
  const split = document.getElementById("viewer-split");
  const textPane = document.getElementById("viewer-text-pane");
  const pdfPane = document.getElementById("viewer-pdf-pane");
  const canPdf = Boolean(viewerDirectUrl || state.viewerCurrentData?.can_embed_pdf);

  document.querySelectorAll(".viewer-mode-group button").forEach((b) => {
    b.classList.toggle("active", b.dataset.vmode === mode);
  });

  if (mode === "pdf" && canPdf) {
    if (textPane) textPane.style.display = "none";
    if (pdfPane) pdfPane.style.display = "flex";
    if (split) split.style.gridTemplateColumns = "1fr";
    setTimeout(() => renderPdfJsPage(), 30);
  } else if (mode === "text" || !canPdf) {
    if (textPane) textPane.style.display = "flex";
    if (pdfPane) pdfPane.style.display = "none";
    if (split) split.style.gridTemplateColumns = "1fr";
  } else {
    if (textPane) textPane.style.display = "flex";
    if (pdfPane) pdfPane.style.display = "flex";
    if (split) split.style.gridTemplateColumns = "36% 64%";
    setTimeout(() => renderPdfJsPage(), 30);
  }
}

function renderHighlightedText(rawText, term) {
  const txtEl = document.getElementById("viewer-text-content");
  if (!txtEl) return;
  txtEl.style.fontSize = `${viewerFontSize}rem`;
  if (!rawText) {
    txtEl.textContent = "(Página sin texto extraíble o escaneada sin OCR)";
    return;
  }
  if (!term) {
    txtEl.textContent = rawText;
    return;
  }
  const safe = esc(rawText);
  const re = new RegExp(`(${escapeRegex(esc(term))})`, "gi");
  txtEl.innerHTML = safe.replace(re, `<mark class="viewer-hl">$1</mark>`);
  const firstMark = txtEl.querySelector("mark.viewer-hl");
  if (firstMark) firstMark.scrollIntoView({ behavior: "smooth", block: "center" });
}

async function renderPdfJsPage() {
  const url = viewerDirectUrl || (state.viewerCurrentData?.can_embed_pdf ? `/api/documents/${state.viewerDocId}/file` : null);
  if (!url) return;

  const canvasWrap = document.getElementById("viewer-pdf-canvas-wrap");
  const canvas = document.getElementById("viewer-pdf-canvas");
  const textLayer = document.getElementById("viewer-pdf-text-layer");
  const fallbackFrame = document.getElementById("viewer-pdf-frame");
  const zoomLabel = document.getElementById("viewer-zoom-label");
  const loadingBadge = document.getElementById("viewer-pdf-loading");

  if (!ensurePdfJs() || !canvas || !canvasWrap) {
    // Fallback al visor nativo optimizado (FitH + navpanes=0)
    if (fallbackFrame) {
      fallbackFrame.classList.remove("hidden");
      if (canvasWrap) canvasWrap.classList.add("hidden");
      const z = viewerZoomScale === "fit" ? "page-width" : Math.round(Number(viewerZoomScale) * 100);
      fallbackFrame.src = `${url}?v=${state.viewerPage}_${z}#page=${state.viewerPage}&zoom=${z}&navpanes=0&view=FitH`;
    }
    return;
  }

  if (fallbackFrame) fallbackFrame.classList.add("hidden");
  canvasWrap.classList.remove("hidden");
  if (loadingBadge) loadingBadge.classList.remove("hidden");

  try {
    const pdf = await getPdfDoc(url);
    if (!pdf) return;
    if (viewerDirectUrl) {
      state.viewerTotalPages = pdf.numPages;
      const totEl = document.getElementById("viewer-total-pages");
      if (totEl) totEl.textContent = String(pdf.numPages);
    }
    const pageNum = Math.max(1, Math.min(state.viewerPage, pdf.numPages));
    state.viewerPage = pageNum;
    const page = await pdf.getPage(pageNum);

    const unscaled = page.getViewport({ scale: 1.0 });
    const availW = Math.max((canvasWrap.clientWidth || 900) - 36, 420);
    const fitScale = availW / unscaled.width;
    const scale = viewerZoomScale === "fit" ? Math.max(0.85, Math.min(fitScale, 2.4)) : Number(viewerZoomScale);

    if (zoomLabel) {
      zoomLabel.textContent = viewerZoomScale === "fit" ? `Ancho (${Math.round(scale * 100)}%)` : `${Math.round(scale * 100)}%`;
    }

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const viewport = page.getViewport({ scale });
    const renderViewport = page.getViewport({ scale: scale * dpr });

    const stage = document.getElementById("viewer-pdf-page-stage");
    if (stage) {
      stage.style.width = `${Math.floor(viewport.width)}px`;
      stage.style.height = `${Math.floor(viewport.height)}px`;
    }
    canvas.width = Math.floor(renderViewport.width);
    canvas.height = Math.floor(renderViewport.height);
    canvas.style.width = `${Math.floor(viewport.width)}px`;
    canvas.style.height = `${Math.floor(viewport.height)}px`;

    if (_renderTask) {
      try { _renderTask.cancel(); } catch {}
    }
    const ctx = canvas.getContext("2d", { alpha: false });
    _renderTask = page.render({ canvasContext: ctx, viewport: renderViewport });
    await _renderTask.promise;

    // Capa de texto seleccionable + resaltado amarillo directo sobre la página PDF
    if (textLayer) {
      textLayer.innerHTML = "";
      textLayer.style.width = `${Math.floor(viewport.width)}px`;
      textLayer.style.height = `${Math.floor(viewport.height)}px`;
      const textContent = await page.getTextContent();
      const termLower = (viewerSearchTerm || "").trim().toLowerCase();
      const termTokens = termLower ? termLower.split(/\s+/).filter((t) => t.length >= 3) : [];

      for (const item of textContent.items) {
        if (!item.str) continue;
        const tx = window.pdfjsLib.Util.transform(viewport.transform, item.transform);
        const fontHeight = Math.hypot(tx[2], tx[3]) || 12;
        const span = document.createElement("span");
        span.textContent = item.str;
        span.style.left = `${tx[4]}px`;
        span.style.top = `${tx[5] - fontHeight}px`;
        span.style.fontSize = `${fontHeight}px`;
        if (item.width > 0) {
          span.style.transformOrigin = "0% 0%";
        }
        const sLow = item.str.toLowerCase();
        if (termLower && (sLow.includes(termLower) || (termTokens.length && termTokens.some((tok) => sLow.includes(tok))))) {
          span.classList.add("pdf-hl-hit");
        }
        textLayer.appendChild(span);
      }
      const firstHl = textLayer.querySelector(".pdf-hl-hit");
      if (firstHl) firstHl.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    canvasWrap.scrollTop = 0;
  } catch (err) {
    if (err?.name !== "RenderingCancelledException") {
      console.warn("PDF.js fallback:", err);
      if (fallbackFrame) {
        fallbackFrame.classList.remove("hidden");
        canvasWrap.classList.add("hidden");
        fallbackFrame.src = `${url}#page=${state.viewerPage}&zoom=page-width&navpanes=0`;
      }
    }
  } finally {
    if (loadingBadge) loadingBadge.classList.add("hidden");
  }
}

function clearInDocSearch() {
  viewerSearchTerm = "";
  viewerMatches = [];
  viewerMatchIndex = -1;
  const inp = document.getElementById("viewer-in-doc-search");
  if (inp) inp.value = "";
  document.getElementById("viewer-in-doc-clear")?.classList.add("hidden");
  document.getElementById("viewer-search-nav")?.classList.add("hidden");
  document.getElementById("viewer-matches-drawer")?.classList.add("hidden");
  if (state.viewerCurrentData) {
    renderHighlightedText(state.viewerCurrentData.page?.text || "", "");
  }
  renderPdfJsPage();
}

async function runInDocSearch() {
  const q = document.getElementById("viewer-in-doc-search")?.value.trim() || "";
  if (!q || !state.viewerDocId || viewerDirectUrl) {
    viewerSearchTerm = q;
    renderPdfJsPage();
    return;
  }
  viewerSearchTerm = q;
  document.getElementById("viewer-in-doc-clear")?.classList.remove("hidden");
  const nav = document.getElementById("viewer-search-nav");
  const countEl = document.getElementById("viewer-search-count");
  nav?.classList.remove("hidden");
  if (countEl) countEl.textContent = "Buscando en todo el libro…";

  try {
    const res = await apiGet(`/api/documents/${state.viewerDocId}/search?q=${encodeURIComponent(q)}`);
    viewerMatches = res.matches || [];
    if (!viewerMatches.length) {
      if (countEl) countEl.textContent = "0 coincidencias";
      const ml = document.getElementById("viewer-matches-list");
      if (ml) ml.innerHTML = `<p class="muted" style="padding:12px;">No se encontró "${esc(q)}" en este documento.</p>`;
      renderHighlightedText(state.viewerCurrentData?.page?.text || "", q);
      return;
    }

    if (countEl) countEl.textContent = `${res.total_matches} en ${res.pages_matched} págs.`;
    renderMatchesDrawer();
    document.getElementById("viewer-matches-drawer")?.classList.remove("hidden");

    const idx = viewerMatches.findIndex((m) => m.page_number >= state.viewerPage);
    viewerMatchIndex = idx >= 0 ? idx : 0;
    await jumpToMatch(viewerMatchIndex);
  } catch (err) {
    if (countEl) countEl.textContent = `Error: ${err.message}`;
  }
}

function renderMatchesDrawer() {
  const listEl = document.getElementById("viewer-matches-list");
  if (!listEl) return;
  listEl.innerHTML = viewerMatches
    .map(
      (m, idx) => `
    <div class="viewer-match-item ${idx === viewerMatchIndex ? "active" : ""}" data-midx="${idx}">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
        <strong>Pág. ${m.page_number}</strong>
        <span class="pill pill-blue">${m.occurrences}×</span>
      </div>
      <div class="muted" style="font-size:0.75rem;line-height:1.35;">${esc(m.snippet)}</div>
    </div>
  `
    )
    .join("");

  listEl.querySelectorAll(".viewer-match-item").forEach((el) => {
    el.addEventListener("click", () => jumpToMatch(Number(el.dataset.midx)));
  });
}

async function jumpToMatch(idx) {
  if (!viewerMatches.length) return;
  viewerMatchIndex = (idx + viewerMatches.length) % viewerMatches.length;
  const m = viewerMatches[viewerMatchIndex];
  state.viewerPage = m.page_number;
  document.querySelectorAll(".viewer-match-item").forEach((el) => {
    el.classList.toggle("active", Number(el.dataset.midx) === viewerMatchIndex);
  });
  await renderViewerPage();
}

export async function openDocumentViewer(docId, pageNum = 1, highlightQuery = "") {
  viewerDirectUrl = null;
  viewerDirectTitle = "";
  state.viewerDocId = docId;
  state.viewerPage = pageNum || 1;
  viewerZoomScale = "fit";
  clearInDocSearch();
  if (highlightQuery) {
    viewerSearchTerm = highlightQuery;
    const inp = document.getElementById("viewer-in-doc-search");
    if (inp) inp.value = highlightQuery;
  }
  document.getElementById("viewer-modal").classList.remove("hidden");
  await renderViewerPage(true);
}

export async function openDirectPdfUrl(url, title = "Expediente PDF", pageNum = 1) {
  viewerDirectUrl = url;
  viewerDirectTitle = title;
  state.viewerDocId = null;
  state.viewerPage = pageNum || 1;
  state.viewerCurrentData = null;
  viewerZoomScale = "fit";
  clearInDocSearch();
  document.getElementById("viewer-modal").classList.remove("hidden");
  document.getElementById("viewer-title").textContent = title;
  document.getElementById("viewer-meta").textContent = "Documento de Causa (Bóveda Local)";
  document.getElementById("viewer-page-input").value = String(state.viewerPage);
  applyViewerMode("pdf");
  await renderPdfJsPage();
}

async function renderViewerPage(isInitialOpen = false) {
  if (viewerDirectUrl) {
    document.getElementById("viewer-page-input").value = String(state.viewerPage);
    await renderPdfJsPage();
    return;
  }
  const txtEl = document.getElementById("viewer-text-content");
  if (txtEl) txtEl.textContent = "Cargando página…";

  try {
    const data = await apiGet(`/api/documents/${state.viewerDocId}/page/${state.viewerPage}`);
    state.viewerCurrentData = data;
    const doc = data.document;
    const page = data.page;

    state.viewerPage = page.page_number;
    state.viewerTotalPages = doc.total_pages || 1;

    document.getElementById("viewer-title").textContent = doc.title;
    document.getElementById("viewer-meta").textContent = `${doc.folder_label} · ${doc.file_name}`;
    document.getElementById("viewer-page-input").value = String(state.viewerPage);
    document.getElementById("viewer-page-input").max = String(state.viewerTotalPages);
    document.getElementById("viewer-total-pages").textContent = String(state.viewerTotalPages);

    const badge = document.getElementById("viewer-method-badge");
    if (badge) {
      badge.textContent = page.extraction_method === "ocr" ? "Texto escaneado" : "Texto original";
    }

    renderHighlightedText(page.text || "", viewerSearchTerm);

    if (isInitialOpen) {
      // SIEMPRE abrir PDF grande a ancho completo si hay PDF disponible (chau PDF chiquito!)
      applyViewerMode(data.can_embed_pdf ? "pdf" : "text");
    } else if (data.can_embed_pdf && viewerMode !== "text") {
      await renderPdfJsPage();
    }
  } catch (err) {
    if (txtEl) txtEl.textContent = `Error al cargar documento: ${err.message}`;
  }
}

// =============================================================================
// PANEL LATERAL VIVO ESTILO NOTEBOOKLM (DERECHA DEL CHAT SIN TAPAR LA CONVERSACIÓN)
// =============================================================================
let _sideDocId = null;
let _sidePage = 1;
let _sideData = null;

export async function openSidePreview(docId, pageNum = 1, highlightQuery = "") {
  const panel = document.getElementById("chat-side-reader");
  const layout = document.getElementById("chat-split-workspace");
  if (!panel || !layout) {
    // Fallback al visor grande si el panel lateral no está montado
    return openDocumentViewer(docId, pageNum, highlightQuery);
  }
  _sideDocId = docId;
  _sidePage = pageNum || 1;
  layout.classList.add("side-open");
  panel.classList.remove("hidden");

  const titleEl = document.getElementById("side-reader-title");
  const metaEl = document.getElementById("side-reader-meta");
  const bodyEl = document.getElementById("side-reader-body");
  const canvas = document.getElementById("side-reader-canvas");
  if (titleEl) titleEl.textContent = "Cargando fuente verificada…";
  if (bodyEl) bodyEl.innerHTML = `<p class="muted">Abriendo página ${_sidePage}…</p>`;

  try {
    const data = await apiGet(`/api/documents/${docId}/page/${_sidePage}`);
    _sideData = data;
    const doc = data.document;
    const page = data.page;
    _sidePage = page.page_number;

    if (titleEl) titleEl.textContent = doc.title;
    if (metaEl) metaEl.textContent = `Pág. ${page.page_number} de ${doc.total_pages || "?"} · ${doc.folder_label}`;

    // Render crisp PDF preview in side panel via PDF.js if available
    if (data.can_embed_pdf && ensurePdfJs() && canvas) {
      canvas.classList.remove("hidden");
      try {
        const pdf = await getPdfDoc(`/api/documents/${doc.id}/file`);
        const p = await pdf.getPage(Math.max(1, Math.min(_sidePage, pdf.numPages)));
        const unscaled = p.getViewport({ scale: 1 });
        const targetW = Math.max((panel.clientWidth || 440) - 28, 300);
        const scale = targetW / unscaled.width;
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const vp = p.getViewport({ scale });
        const rvp = p.getViewport({ scale: scale * dpr });
        canvas.width = Math.floor(rvp.width);
        canvas.height = Math.floor(rvp.height);
        canvas.style.width = `${Math.floor(vp.width)}px`;
        canvas.style.height = `${Math.floor(vp.height)}px`;
        await p.render({ canvasContext: canvas.getContext("2d", { alpha: false }), viewport: rvp }).promise;
      } catch {
        canvas.classList.add("hidden");
      }
    } else if (canvas) {
      canvas.classList.add("hidden");
    }

    // Also render readable passage text below with highlight
    const raw = page.text || "(Página escaneada — tocá Ampliar PDF para ver la imagen completa)";
    let html = esc(raw);
    if (highlightQuery) {
      const tokens = highlightQuery.split(/\s+/).filter((t) => t.length >= 4).slice(0, 4);
      for (const t of tokens) {
        html = html.replace(new RegExp(`(${escapeRegex(esc(t))})`, "gi"), `<mark class="viewer-hl">$1</mark>`);
      }
    }
    if (bodyEl) bodyEl.innerHTML = `<div class="side-text-excerpt">${html}</div>`;
  } catch (err) {
    if (bodyEl) bodyEl.innerHTML = `<p class="muted">Error: ${esc(err.message)}</p>`;
  }
}

export function initSideReaderControls() {
  document.getElementById("side-reader-close")?.addEventListener("click", () => {
    document.getElementById("chat-side-reader")?.classList.add("hidden");
    document.getElementById("chat-split-workspace")?.classList.remove("side-open");
  });
  document.getElementById("side-reader-expand")?.addEventListener("click", () => {
    if (_sideDocId) openDocumentViewer(_sideDocId, _sidePage);
  });
  document.getElementById("side-reader-prev")?.addEventListener("click", () => {
    if (_sideDocId && _sidePage > 1) openSidePreview(_sideDocId, _sidePage - 1);
  });
  document.getElementById("side-reader-next")?.addEventListener("click", () => {
    const maxP = _sideData?.document?.total_pages || 9999;
    if (_sideDocId && _sidePage < maxP) openSidePreview(_sideDocId, _sidePage + 1);
  });
  document.getElementById("side-reader-cite")?.addEventListener("click", () => {
    if (!_sideData) return;
    addCitationToTray({
      title: _sideData.document.title,
      page_number: _sideData.page.page_number,
      file_path: _sideData.document.file_path,
      excerpt: (_sideData.page.text || "").slice(0, 400),
    });
  });
}

function toggleViewerFullscreen() {
  const panel = document.getElementById("viewer-modal-panel");
  if (!panel) return;
  if (!document.fullscreenElement) {
    panel.requestFullscreen?.().catch(() => {
      panel.classList.toggle("is-maximized");
      setTimeout(() => renderPdfJsPage(), 60);
    });
  } else {
    document.exitFullscreen?.();
  }
}

function getSelectedViewerText() {
  const sel = window.getSelection()?.toString().trim() || "";
  return sel.length >= 6 ? sel : "";
}

export function initSearchAndViewer() {
  document.getElementById("btn-run-search")?.addEventListener("click", () => runLibrarySearch());
  document.getElementById("search-input")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") runLibrarySearch();
  });
  ["search-mode", "filter-jur", "filter-cat", "filter-inst", "filter-author", "filter-folder", "filter-origin", "filter-include-general"].forEach((id) => {
    document.getElementById(id)?.addEventListener("change", () => runLibrarySearch());
  });

  // Mode switcher (Solo PDF Grande / Dividido / Solo Texto)
  document.querySelectorAll(".viewer-mode-group button").forEach((btn) => {
    btn.addEventListener("click", () => applyViewerMode(btn.dataset.vmode));
  });

  // Overflow menu toggle
  document.getElementById("viewer-more-btn")?.addEventListener("click", (e) => {
    e.stopPropagation();
    document.getElementById("viewer-more-menu")?.classList.toggle("hidden");
  });
  document.addEventListener("click", () => {
    document.getElementById("viewer-more-menu")?.classList.add("hidden");
  });

  // Fullscreen & Open in new tab
  document.getElementById("viewer-fullscreen")?.addEventListener("click", toggleViewerFullscreen);
  document.addEventListener("fullscreenchange", () => {
    const panel = document.getElementById("viewer-modal-panel");
    const btn = document.getElementById("viewer-fullscreen");
    const isFs = Boolean(document.fullscreenElement);
    panel?.classList.toggle("is-fullscreen", isFs);
    if (btn) btn.textContent = isFs ? "Salir" : "Pantalla completa";
    setTimeout(() => renderPdfJsPage(), 80);
  });

  document.getElementById("viewer-open-tab")?.addEventListener("click", () => {
    const u = viewerDirectUrl || (state.viewerDocId ? `/api/documents/${state.viewerDocId}/file` : null);
    if (u) window.open(`${u}#page=${state.viewerPage}&zoom=page-width&navpanes=0`, "_blank");
  });

  // Zoom controls (Ancho completo por defecto + +/- fluido)
  const stepZoom = (delta) => {
    const current = viewerZoomScale === "fit" ? 1.25 : Number(viewerZoomScale);
    viewerZoomScale = Math.max(0.65, Math.min(3.0, +(current + delta).toFixed(2)));
    renderPdfJsPage();
  };
  document.getElementById("viewer-zoom-in")?.addEventListener("click", () => stepZoom(0.2));
  document.getElementById("viewer-zoom-out")?.addEventListener("click", () => stepZoom(-0.2));
  document.getElementById("viewer-zoom-fit")?.addEventListener("click", () => {
    viewerZoomScale = "fit";
    renderPdfJsPage();
  });

  // Text font size
  document.getElementById("viewer-font-up")?.addEventListener("click", () => {
    viewerFontSize = Math.min(1.6, +(viewerFontSize + 0.1).toFixed(2));
    if (state.viewerCurrentData) renderHighlightedText(state.viewerCurrentData.page?.text || "", viewerSearchTerm);
  });
  document.getElementById("viewer-font-down")?.addEventListener("click", () => {
    viewerFontSize = Math.max(0.75, +(viewerFontSize - 0.1).toFixed(2));
    if (state.viewerCurrentData) renderHighlightedText(state.viewerCurrentData.page?.text || "", viewerSearchTerm);
  });

  // Floating selection toolbar on PDF/Text (Readwise/NotebookLM style!)
  const selBar = document.getElementById("viewer-selection-bar");
  const modalPanel = document.getElementById("viewer-modal-panel");
  modalPanel?.addEventListener("mouseup", () => {
    if (!selBar) return;
    const selText = getSelectedViewerText();
    if (selText) {
      selBar.classList.remove("hidden");
    } else {
      selBar.classList.add("hidden");
    }
  });
  document.getElementById("sel-bar-cite")?.addEventListener("click", () => {
    const selText = getSelectedViewerText();
    const doc = state.viewerCurrentData?.document;
    addCitationToTray({
      title: doc ? doc.title : viewerDirectTitle || "Documento",
      page_number: state.viewerPage,
      file_path: doc?.file_path || "",
      excerpt: selText || (state.viewerCurrentData?.page?.text || "").slice(0, 420),
    });
    selBar?.classList.add("hidden");
  });
  document.getElementById("sel-bar-chat")?.addEventListener("click", () => {
    const selText = getSelectedViewerText();
    const title = state.viewerCurrentData?.document?.title || viewerDirectTitle || "Documento";
    closeViewer();
    window.sendToChat?.(`Analizá y explicame cómo aplicar este pasaje de "${title}" (pág. ${state.viewerPage}): "${selText.slice(0, 500)}"`);
  });

  // In-document search
  document.getElementById("viewer-in-doc-btn")?.addEventListener("click", runInDocSearch);
  document.getElementById("viewer-in-doc-search")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      runInDocSearch();
    }
  });
  document.getElementById("viewer-in-doc-clear")?.addEventListener("click", clearInDocSearch);
  document.getElementById("viewer-match-prev")?.addEventListener("click", () => jumpToMatch(viewerMatchIndex - 1));
  document.getElementById("viewer-match-next")?.addEventListener("click", () => jumpToMatch(viewerMatchIndex + 1));
  document.getElementById("viewer-toggle-matches")?.addEventListener("click", () => {
    document.getElementById("viewer-matches-drawer")?.classList.toggle("hidden");
  });
  document.getElementById("viewer-close-matches")?.addEventListener("click", () => {
    document.getElementById("viewer-matches-drawer")?.classList.add("hidden");
  });

  // Send excerpt to Chat
  document.getElementById("viewer-ask-chat")?.addEventListener("click", () => {
    const selText = getSelectedViewerText();
    const doc = state.viewerCurrentData?.document;
    const page = state.viewerCurrentData?.page;
    const snippet = selText || (page?.text || "").slice(0, 400).replace(/\s+/g, " ");
    closeViewer();
    window.sendToChat?.(
      `Analizá y decime cómo aplicar en un escrito este pasaje de "${doc?.title || viewerDirectTitle}" (pág. ${state.viewerPage}): "${snippet}"`
    );
  });

  const closeViewer = () => {
    if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {});
    document.getElementById("viewer-modal").classList.add("hidden");
    const f = document.getElementById("viewer-pdf-frame");
    if (f) f.src = "about:blank";
    selBar?.classList.add("hidden");
  };

  document.getElementById("viewer-close")?.addEventListener("click", closeViewer);
  document.getElementById("viewer-prev-page")?.addEventListener("click", () => {
    if (state.viewerPage > 1) {
      state.viewerPage -= 1;
      renderViewerPage();
    }
  });
  document.getElementById("viewer-next-page")?.addEventListener("click", () => {
    if (state.viewerPage < state.viewerTotalPages) {
      state.viewerPage += 1;
      renderViewerPage();
    }
  });
  document.getElementById("viewer-page-input")?.addEventListener("change", (e) => {
    const p = Math.max(1, Math.min(state.viewerTotalPages, Number(e.target.value) || 1));
    state.viewerPage = p;
    renderViewerPage();
  });

  document.addEventListener("keydown", (e) => {
    const modal = document.getElementById("viewer-modal");
    if (!modal || modal.classList.contains("hidden")) return;
    if (e.key === "Escape") {
      closeViewer();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f") {
      e.preventDefault();
      const inp = document.getElementById("viewer-in-doc-search");
      inp?.focus();
      inp?.select();
    } else if (document.activeElement?.tagName !== "INPUT") {
      if (e.key === "ArrowLeft" && state.viewerPage > 1) {
        state.viewerPage -= 1;
        renderViewerPage();
      } else if (e.key === "ArrowRight" && state.viewerPage < state.viewerTotalPages) {
        state.viewerPage += 1;
        renderViewerPage();
      }
    }
  });

  document.getElementById("viewer-add-citation")?.addEventListener("click", () => {
    const selText = getSelectedViewerText();
    const doc = state.viewerCurrentData?.document;
    const page = state.viewerCurrentData?.page;
    addCitationToTray({
      title: doc ? doc.title : viewerDirectTitle || "Documento",
      page_number: state.viewerPage,
      file_path: doc?.file_path || "",
      excerpt: selText || (page?.text || "").slice(0, 420),
    });
  });

  document.getElementById("viewer-copy-citation")?.addEventListener("click", async () => {
    const doc = state.viewerCurrentData?.document;
    const page = state.viewerCurrentData?.page;
    const selText = getSelectedViewerText();
    const citation = `"${(selText || (page?.text || "").slice(0, 320)).replace(/\s+/g, " ")}" — ${doc?.title || viewerDirectTitle}, pág. ${state.viewerPage}.`;
    try {
      await navigator.clipboard.writeText(citation);
      showToast("Cita copiada");
    } catch {
      showToast("No se pudo copiar automáticamente");
    }
  });

  initSideReaderControls();
}

window.openDocumentViewer = openDocumentViewer;
window.openDirectPdfUrl = openDirectPdfUrl;
window.openSidePreview = openSidePreview;
