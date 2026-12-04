// Funcionalidades v2 de LEX PENAL AR:
// Códigos art. x art., Bóveda de PDFs por Causa, Calculadoras Pro, Abogado del Diablo,
// Cuaderno de Audiencia Oral, Perfil del Abogado, Backup .zip y Paleta Universal Ctrl+K.
import { addCitationToTray, apiDelete, apiGet, apiPost, esc, showToast, state } from "./api.js";
import { openDirectPdfUrl, openDocumentViewer, runLibrarySearch } from "./search.js";

// =============================================================================
// SUB-PESTAÑAS DENTRO DE LAS 5 ÁREAS HUMANAS
// =============================================================================
export function switchSubTab(areaView, subTabId) {
  const section = document.getElementById(`view-${areaView}`);
  if (!section) return;
  section.querySelectorAll(".subtab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.subtab === subTabId);
  });
  section.querySelectorAll(".subtab-pane").forEach((p) => {
    p.classList.toggle("active", p.id === `subpane-${subTabId}`);
  });
  if (subTabId === "codes-explorer") loadCodesCatalog();
  if (subTabId === "precedents-pane") window.loadPrecedentsViewProxy?.();
  if (subTabId === "sys-online") window.loadOnlinePortalsProxy?.();
  if (subTabId === "sys-audit") window.loadAuditDashboardProxy?.();
  if (subTabId === "sys-profile") loadProfileAndHolidays();
}

window.switchSubTab = switchSubTab;

function initSubTabs() {
  document.querySelectorAll(".subtab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      switchSubTab(btn.dataset.area, btn.dataset.subtab);
    });
  });
}

// =============================================================================
// 1. EXPLORADOR DE CÓDIGOS ARTÍCULO POR ARTÍCULO + CRUCE CON BIBLIOTECA
// =============================================================================
let _codesLoaded = false;

export async function loadCodesCatalog() {
  const sel = document.getElementById("codes-select");
  const chips = document.getElementById("codes-quick-chips");
  if (!sel) return;
  try {
    const data = await apiGet("/api/codes");
    const list = data.codes || [];
    if (!_codesLoaded) {
      sel.innerHTML = `<option value="ALL">Todos los Códigos y Leyes (${list.length})</option>`;
      for (const c of list) {
        const opt = document.createElement("option");
        opt.value = c.code_id;
        opt.textContent = `${c.code_id} — ${c.name} (${c.article_count} arts.)`;
        sel.appendChild(opt);
      }
      if (chips) {
        chips.innerHTML = list
          .slice(0, 8)
          .map((c) => `<button type="button" class="chip-btn code-chip" data-cid="${esc(c.code_id)}">${esc(c.code_id)} (${c.article_count})</button>`)
          .join("");
        chips.querySelectorAll(".code-chip").forEach((b) => {
          b.addEventListener("click", () => {
            sel.value = b.dataset.cid;
            runCodesSearch();
          });
        });
      }
      _codesLoaded = true;
      await runCodesSearch();
    }
  } catch (err) {
    const listEl = document.getElementById("codes-results-list");
    if (listEl) listEl.innerHTML = `<p class="muted">No se pudieron cargar los códigos: ${esc(err.message)}</p>`;
  }
}

export async function runCodesSearch(overrideQ = null, overrideCode = null) {
  const inp = document.getElementById("codes-search-input");
  const sel = document.getElementById("codes-select");
  const listEl = document.getElementById("codes-results-list");
  if (!listEl) return;
  if (overrideQ !== null && inp) inp.value = overrideQ;
  if (overrideCode !== null && sel) sel.value = overrideCode;

  const q = inp?.value.trim() || "";
  const codeId = sel?.value || "ALL";
  listEl.innerHTML = `<p class="muted" style="padding:12px;">Buscando artículos…</p>`;
  try {
    const res = await apiGet(`/api/codes/search?q=${encodeURIComponent(q)}&code_id=${encodeURIComponent(codeId)}&limit=30`);
    if (!res.results?.length) {
      listEl.innerHTML = `<div class="empty-state"><p>Sin coincidencias para "${esc(q)}". Probá ej: <code>art 210 cppf</code>, <code>art 67 cp</code> o <code>prisión preventiva</code>.</p></div>`;
      return;
    }
    listEl.innerHTML = res.results
      .map(
        (a) => `
      <div class="code-art-item" data-cid="${esc(a.code_id)}" data-num="${esc(a.number)}">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
          <strong>Art. ${esc(a.number)} <span class="pill pill-gold">${esc(a.code_id)}</span></strong>
          ${a.exact ? '<span class="pill pill-green">Exacto</span>' : ""}
        </div>
        <div class="muted" style="font-size:0.78rem;margin-top:4px;line-height:1.35;">${esc((a.text || "").slice(0, 175))}…</div>
      </div>
    `
      )
      .join("");

    listEl.querySelectorAll(".code-art-item").forEach((el) => {
      el.addEventListener("click", () => {
        listEl.querySelectorAll(".code-art-item").forEach((x) => x.classList.remove("active"));
        el.classList.add("active");
        openCodeArticleDetail(el.dataset.cid, el.dataset.num);
      });
    });

    // Auto-open first exact match
    if (res.results[0]) {
      openCodeArticleDetail(res.results[0].code_id, res.results[0].number);
    }
  } catch (err) {
    listEl.innerHTML = `<p class="muted">Error: ${esc(err.message)}</p>`;
  }
}

export async function openCodeArticleDetail(codeId, articleNum) {
  const detail = document.getElementById("codes-article-detail");
  if (!detail) return;
  detail.innerHTML = `<p class="muted">Cargando Art. ${esc(articleNum)} (${esc(codeId)}) y cruzando con tu biblioteca…</p>`;
  try {
    const data = await apiGet(`/api/codes/${encodeURIComponent(codeId)}/article/${encodeURIComponent(articleNum)}`);
    const art = data.article;
    const refs = data.library_references || [];
    detail.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
        <div>
          <span class="pill pill-gold">${esc(data.code_name)}</span>
          <h2 style="margin-top:6px;font-size:1.25rem;">Artículo ${esc(art.number)}</h2>
        </div>
        <div style="display:flex;gap:6px;">
          <button class="btn btn-sm btn-gold" id="btn-cite-code-art">Citar artículo</button>
          <button class="btn btn-sm btn-primary" id="btn-ask-code-art">Consultar</button>
        </div>
      </div>
      <div class="code-article-text">${esc(art.text)}</div>
      <div style="margin-top:16px;">
        <h3 style="font-size:0.95rem;color:var(--gold);margin-bottom:8px;">Referencias en tu biblioteca y fallos sobre el Art. ${esc(art.number)} (${esc(codeId)}) (${refs.length})</h3>
        ${
          refs.length
            ? refs
                .map(
                  (r) => `
              <div class="lib-mini-card">
                <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;">
                  <strong>${esc(r.title)}</strong>
                  <span class="pill pill-blue">Pág. ${r.page_number}</span>
                </div>
                <div class="muted" style="font-size:0.8rem;margin:4px 0;">${r.snippet}</div>
                <div style="display:flex;gap:6px;margin-top:6px;">
                  <button class="btn btn-sm btn-primary btn-code-open-doc" data-doc="${r.document_id}" data-page="${r.page_number}">Abrir PDF</button>
                  <button class="btn btn-sm btn-gold btn-code-cite-doc" data-title="${esc(r.title)}" data-page="${r.page_number}" data-excerpt="${esc((r.snippet || '').replace(/<[^>]+>/g, ''))}">Citar</button>
                </div>
              </div>
            `
                )
                .join("")
            : `<p class="muted">No encontré menciones literales exactas a "Art. ${esc(art.number)} ${esc(codeId)}". Probá buscar el tema en el Buscador de Biblioteca.</p>`
        }
      </div>
    `;

    document.getElementById("btn-cite-code-art")?.addEventListener("click", () => {
      addCitationToTray({
        title: `${data.code_name} — Art. ${art.number}`,
        citation: `Art. ${art.number} ${codeId}`,
        excerpt: art.text.slice(0, 500),
      });
    });
    document.getElementById("btn-ask-code-art")?.addEventListener("click", () => {
      window.sendToChat?.(`Explicame cómo aplicar estratégicamente el Art. ${art.number} del ${data.code_name} y qué doctrina/jurisprudencia tengo en mi biblioteca.`);
    });
    detail.querySelectorAll(".btn-code-open-doc").forEach((b) => {
      b.addEventListener("click", () => openDocumentViewer(Number(b.dataset.doc), Number(b.dataset.page), `art. ${art.number}`));
    });
    detail.querySelectorAll(".btn-code-cite-doc").forEach((b) => {
      b.addEventListener("click", () => {
        addCitationToTray({ title: b.dataset.title, page_number: Number(b.dataset.page), excerpt: b.dataset.excerpt });
      });
    });
  } catch (err) {
    detail.innerHTML = `<p class="muted">Error: ${esc(err.message)}</p>`;
  }
}

// =============================================================================
// 2. BÓVEDA DE PDFs POR CAUSA (HARVEY VAULT LOCAL)
// =============================================================================
export async function mountCaseVault(caseId, container) {
  if (!container) return;
  container.innerHTML = `<p class="muted">Cargando Bóveda local del expediente…</p>`;
  try {
    const v = await apiGet(`/api/cases/${caseId}/vault`);
    const docs = v.documents || [];
    const flags = v.nullity_flags || [];
    const timeline = v.timeline || [];

    container.innerHTML = `
      <div class="vault-upload-zone" id="vault-drop-${caseId}">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
          <div>
            <strong>Adjuntar PDF, acta o resolución a esta causa</strong>
            <div class="muted" style="font-size:0.78rem;">Se lee con OCR local aislado (nunca se mezcla con la biblioteca general), detecta fechas clave y posibles nulidades.</div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;">
            <select id="vault-doctype-${caseId}" style="width:auto;padding:5px 8px;font-size:0.8rem;">
              <option value="acta_procedimiento">Acta de Procedimiento / Requisa</option>
              <option value="resolucion">Auto de Procesamiento / Prisión Preventiva</option>
              <option value="requerimiento">Requerimiento de Elevación / Acusación</option>
              <option value="declaracion">Declaración / Testimonio</option>
              <option value="pericia">Pericia / Informe</option>
              <option value="expediente">Expediente / IPP Completo</option>
            </select>
            <label class="btn btn-sm btn-primary" style="cursor:pointer;margin:0;">
              Subir archivo
              <input type="file" id="vault-file-${caseId}" accept=".pdf,.docx,.txt,.doc,.rtf" style="display:none;" />
            </label>
          </div>
        </div>
        <div id="vault-upload-status-${caseId}" class="muted" style="font-size:0.78rem;margin-top:6px;"></div>
      </div>

      ${
        docs.length
          ? `
        <div style="margin-top:12px;">
          <div style="display:flex;gap:8px;margin-bottom:8px;">
            <input type="text" id="vault-search-inp-${caseId}" placeholder="Buscar solo dentro de los PDFs de esta causa (ej. testigo, horario, celular, acta)…" />
            <button class="btn btn-sm btn-primary" id="vault-search-btn-${caseId}">Buscar en Causa</button>
          </div>
          <div id="vault-search-hits-${caseId}"></div>

          <div class="vault-docs-list">
            ${docs
              .map(
                (d) => `
              <div class="vault-doc-row">
                <div>
                  <strong>${esc(d.file_name)}</strong>
                  <div class="muted" style="font-size:0.75rem;">
                    ${esc(d.doc_type)} · ${d.total_pages} págs. ${d.pages_ocr ? `(${d.pages_ocr} OCR)` : ""} · ${d.nullity_flags_count} alerta(s) · ${d.timeline_count} fecha(s)
                  </div>
                </div>
                <div style="display:flex;gap:6px;">
                  <button class="btn btn-sm btn-primary vault-open-pdf" data-vid="${d.id}" data-name="${esc(d.file_name)}">Abrir PDF</button>
                  <button class="btn btn-sm btn-danger vault-del-doc" data-vid="${d.id}">✕</button>
                </div>
              </div>
            `
              )
              .join("")}
          </div>
        </div>
      `
          : `<p class="muted" style="margin-top:8px;font-size:0.82rem;">Todavía no subiste PDFs a esta causa. Subí un acta de requisa o resolución para correr la auditoría automática de nulidades y línea de tiempo.</p>`
      }

      ${
        flags.length
          ? `
        <div style="margin-top:14px;">
          <strong style="color:#f87171;font-size:0.88rem;">Posibles nulidades y vicios detectados (${flags.length})</strong>
          <div style="display:grid;gap:8px;margin-top:8px;">
            ${flags
              .map(
                (f) => `
              <div class="alert-box ${f.severity === "alta" ? "alert-danger" : "alert-warn"}">
                <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;">
                  <strong>${esc(f.title)}</strong>
                  <span class="pill">Págs: ${(f.pages || []).join(", ")}</span>
                </div>
                <div class="muted" style="font-size:0.78rem;margin:4px 0;"><em>"${esc(f.excerpt)}"</em></div>
                <div style="font-size:0.82rem;margin-top:4px;"><strong>Planteo sugerido:</strong> ${esc(f.planteo)}</div>
                <div style="display:flex;gap:6px;margin-top:6px;">
                  <button class="btn btn-sm btn-primary vault-flag-search" data-q="${esc(f.search_query)}">Ver doctrina</button>
                  <button class="btn btn-sm btn-gold vault-flag-chat" data-prompt="${esc(`En mi expediente detecté: ${f.title} (en ${f.file_name}, pág. ${(f.pages||[1])[0]}). Extracto: "${f.excerpt}". Armame estrategia de nulidad con citas de mi biblioteca.`)}">Analizar estrategia</button>
                </div>
              </div>
            `
              )
              .join("")}
          </div>
        </div>
      `
          : ""
      }

      ${
        timeline.length
          ? `
        <details style="margin-top:12px;">
          <summary style="cursor:pointer;font-weight:700;font-size:0.85rem;color:var(--gold);">Línea de tiempo fáctica del expediente (${timeline.length} hitos con foja)</summary>
          <div style="display:grid;gap:6px;margin-top:8px;max-height:240px;overflow-y:auto;">
            ${timeline
              .slice(0, 20)
              .map(
                (ev) => `
              <div class="lib-mini-card">
                <strong>${esc(ev.date_text)}</strong> <span class="pill pill-blue">${esc(ev.file_name)} · Pág. ${ev.page_number}</span>
                <div class="muted" style="font-size:0.78rem;margin-top:3px;">${esc(ev.excerpt)}</div>
              </div>
            `
              )
              .join("")}
          </div>
        </details>
      `
          : ""
      }
    `;

    // Upload handler
    const fileInp = document.getElementById(`vault-file-${caseId}`);
    fileInp?.addEventListener("change", async () => {
      const f = fileInp.files?.[0];
      if (!f) return;
      const st = document.getElementById(`vault-upload-status-${caseId}`);
      if (st) st.textContent = `Procesando "${f.name}" (extracción de texto + OCR + auditoría de nulidades)…`;
      try {
        const fd = new FormData();
        fd.append("file", f);
        fd.append("doc_type", document.getElementById(`vault-doctype-${caseId}`)?.value || "expediente");
        const r = await fetch(`/api/cases/${caseId}/vault/upload`, { method: "POST", body: fd });
        if (!r.ok) {
          const e = await r.json().catch(() => ({ detail: r.statusText }));
          throw new Error(e.detail || "Error subiendo archivo");
        }
        showToast(`"${f.name}" analizado en la Bóveda`);
        await mountCaseVault(caseId, container);
      } catch (err) {
        if (st) st.textContent = `Error: ${err.message}`;
        showToast(`Error: ${err.message}`);
      }
    });

    // Open PDF in Big Viewer
    container.querySelectorAll(".vault-open-pdf").forEach((b) => {
      b.addEventListener("click", () => {
        openDirectPdfUrl(`/api/cases/${caseId}/vault/${b.dataset.vid}/file`, b.dataset.name, 1);
      });
    });

    // Delete vault doc
    container.querySelectorAll(".vault-del-doc").forEach((b) => {
      b.addEventListener("click", async () => {
        if (!confirm("¿Eliminar este archivo de la Bóveda de la causa?")) return;
        await apiDelete(`/api/cases/${caseId}/vault/${b.dataset.vid}`);
        await mountCaseVault(caseId, container);
      });
    });

    // Search within vault
    const doVaultSearch = async () => {
      const q = document.getElementById(`vault-search-inp-${caseId}`)?.value.trim() || "";
      const out = document.getElementById(`vault-search-hits-${caseId}`);
      if (!out || !q) return;
      const res = await apiGet(`/api/cases/${caseId}/vault/search?q=${encodeURIComponent(q)}`);
      if (!res.hits?.length) {
        out.innerHTML = `<p class="muted" style="margin-bottom:8px;">Sin coincidencias para "${esc(q)}" dentro de esta causa.</p>`;
        return;
      }
      out.innerHTML = `
        <div style="margin-bottom:10px;display:grid;gap:6px;">
          ${res.hits
            .slice(0, 8)
            .map(
              (h) => `
            <div class="lib-mini-card" style="cursor:pointer;" data-vid="${h.vault_doc_id}" data-name="${esc(h.file_name)}" data-page="${h.page_number}">
              <strong>${esc(h.file_name)} <span class="pill pill-blue">Pág. ${h.page_number}</span></strong>
              <div class="muted" style="font-size:0.78rem;margin-top:3px;">${esc(h.snippet)}</div>
            </div>
          `
            )
            .join("")}
        </div>
      `;
      out.querySelectorAll("[data-vid]").forEach((el) => {
        el.addEventListener("click", () => {
          openDirectPdfUrl(`/api/cases/${caseId}/vault/${el.dataset.vid}/file`, el.dataset.name, Number(el.dataset.page));
        });
      });
    };
    document.getElementById(`vault-search-btn-${caseId}`)?.addEventListener("click", doVaultSearch);
    document.getElementById(`vault-search-inp-${caseId}`)?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") doVaultSearch();
    });

    // Nullity flags shortcuts
    container.querySelectorAll(".vault-flag-search").forEach((b) => {
      b.addEventListener("click", () => {
        window.switchAppView("search");
        switchSubTab("search", "lib-search");
        runLibrarySearch(b.dataset.q);
      });
    });
    container.querySelectorAll(".vault-flag-chat").forEach((b) => {
      b.addEventListener("click", () => window.sendToChat?.(b.dataset.prompt));
    });
  } catch (err) {
    container.innerHTML = `<p class="muted">Error cargando Bóveda: ${esc(err.message)}</p>`;
  }
}

window.mountCaseVault = mountCaseVault;

// =============================================================================
// 3. CUADERNO DE AUDIENCIA ORAL (MODO SALA / IMPRIMIBLE)
// =============================================================================
export async function openHearingNotebook(caseId) {
  const modal = document.getElementById("hearing-modal");
  const body = document.getElementById("hearing-modal-body");
  if (!modal || !body) return;
  modal.classList.remove("hidden");
  body.innerHTML = `<p class="muted">Generando Cuaderno de Audiencia Oral…</p>`;
  try {
    const nb = await apiGet(`/api/cases/${caseId}/hearing_notebook`);
    const c = nb.case;
    body.innerHTML = `
      <div class="hearing-sheet" id="hearing-printable-sheet">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;border-bottom:2px solid var(--gold);padding-bottom:10px;margin-bottom:14px;">
          <div>
            <span class="pill pill-gold">CUADERNO DE AUDIENCIA ORAL · ${esc(c.jurisdiction)}</span>
            <h2 style="margin-top:6px;">${esc(c.caratula)}</h2>
            <div class="muted" style="font-size:0.84rem;">Exp: ${esc(c.expediente_num || "—")} · ${esc(c.juzgado_fiscalia || "—")} · Etapa: <strong>${esc(nb.stage_title)}</strong></div>
          </div>
          <div class="muted" style="font-size:0.78rem;">Generado ${esc(nb.generated_at)}</div>
        </div>

        <div class="hearing-block">
          <h3>1. Teoría del Caso (Lectura rápida)</h3>
          <p>${esc(nb.theory_of_case)}</p>
        </div>

        <div class="hearing-block">
          <h3>2. Argumentos Núcleo para Exponer en Audiencia</h3>
          <ul>${(nb.core_arguments || []).map((a) => `<li>${esc(a)}</li>`).join("") || "<li>Ajustar según etapa procesal</li>"}</ul>
        </div>

        ${
          nb.vault_nullity_flags?.length
            ? `<div class="hearing-block">
                <h3>3. Vicios / Nulidades Detectados en el Expediente</h3>
                <ul>${nb.vault_nullity_flags.map((f) => `<li><strong>${esc(f.title)}</strong> (${esc(f.file_name)} págs. ${(f.pages||[]).join(", ")}): ${esc(f.planteo)}</li>`).join("")}</ul>
              </div>`
            : ""
        }

        <div class="hearing-block">
          <h3>4. Citas Cortas Verificadas (Listas para Leer en Voz Alta)</h3>
          ${(nb.courtroom_quotes || [])
            .map((q) => `<div class="lib-mini-card"><strong>${esc(q.source)}</strong><div class="muted" style="font-size:0.82rem;margin-top:3px;">"${esc(q.one_liner)}"</div></div>`)
            .join("")}
        </div>

        <div class="hearing-block">
          <h3>5. Abogado del Diablo (Si la Fiscalía dice X → Respondé Y)</h3>
          ${(nb.devils_advocate || [])
            .map(
              (d) => `
            <div class="alert-box alert-warn" style="margin-bottom:8px;">
              <div><strong>Objeción probable:</strong> ${esc(d.likely_objection)}</div>
              <div style="margin-top:5px;"><strong>Respuesta sugerida:</strong> ${esc(d.how_to_shield)}</div>
            </div>
          `
            )
            .join("")}
        </div>

        <div class="hearing-block">
          <h3>6. Petitorio Exacto en Audiencia</h3>
          <pre style="white-space:pre-wrap;font-family:inherit;font-size:0.88rem;">${esc(nb.petitorio_sugerido)}</pre>
        </div>
      </div>
    `;
  } catch (err) {
    body.innerHTML = `<p class="muted">Error: ${esc(err.message)}</p>`;
  }
}

window.openHearingNotebook = openHearingNotebook;

// =============================================================================
// 4. VERIFICADOR 'ABOGADO DEL DIABLO' EN EL TALLER DE ESCRITOS
// =============================================================================
function initBriefAuditor() {
  document.getElementById("btn-audit-brief")?.addEventListener("click", async () => {
    const title = document.getElementById("draft-title")?.value.trim() || "";
    const bodyText = document.getElementById("draft-body")?.value.trim() || "";
    const jur = document.getElementById("draft-jur")?.value || "PBA";
    const caseId = Number(document.getElementById("draft-case-select")?.value || 0) || null;
    if (!bodyText) {
      showToast("Escribí o cargá un borrador antes de auditarlo");
      return;
    }
    const panel = document.getElementById("drafter-audit-panel");
    if (!panel) return;
    panel.classList.remove("hidden");
    panel.innerHTML = `<div class="muted">Revisando estructura, citas y posibles objeciones…</div>`;
    try {
      const res = await apiPost("/api/drafter/audit", { title, body_text: bodyText, jurisdiction: jur, case_id: caseId });
      panel.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <strong>Revisión forense — Puntaje: <span class="pill ${res.score >= 80 ? "pill-green" : "pill-gold"}">${res.score}/100</span> (${res.word_count} palabras)</strong>
          <button class="btn btn-sm btn-ghost" id="btn-close-audit-panel">✕</button>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;">
          <div>
            <strong style="font-size:0.83rem;color:var(--gold);">Checklist Formal del Escrito</strong>
            <ul style="list-style:none;margin-top:6px;font-size:0.82rem;display:grid;gap:4px;">
              ${(res.structural_checks || []).map((c) => `<li>${c.ok ? "✅" : "⚠️"} ${esc(c.item)}</li>`).join("")}
            </ul>
            ${
              res.verified_citations?.length
                ? `<div style="margin-top:10px;"><strong style="font-size:0.83rem;color:#34d399;">Citas Verificadas (${res.verified_citations.length}):</strong>
                    <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px;">
                      ${res.verified_citations.map((vc) => `<span class="pill pill-green" title="${esc(vc.detail)}">✓ ${esc(vc.label)}</span>`).join("")}
                    </div></div>`
                : ""
            }
            ${
              res.unverified_warnings?.length
                ? `<div class="alert-box alert-danger" style="margin-top:8px;font-size:0.8rem;">
                    <strong>Atención: Revisar antes de presentar:</strong>
                    ${res.unverified_warnings.map((w) => `<div>• ${esc(w)}</div>`).join("")}
                  </div>`
                : ""
            }
          </div>
          <div>
            <strong style="font-size:0.83rem;color:#f87171;">Posibles objeciones de Fiscalía o Tribunal y cómo responderlas</strong>
            <div style="display:grid;gap:8px;margin-top:6px;">
              ${(res.devils_advocate || [])
                .map(
                  (d) => `
                <div class="alert-box alert-warn" style="font-size:0.8rem;">
                  <div><strong>Objeción probable:</strong> ${esc(d.likely_objection)}</div>
                  <div style="margin-top:4px;"><strong>Respuesta sugerida:</strong> ${esc(d.how_to_shield)}</div>
                </div>
              `
                )
                .join("")}
            </div>
          </div>
        </div>
      `;
      document.getElementById("btn-close-audit-panel")?.addEventListener("click", () => panel.classList.add("hidden"));
    } catch (err) {
      panel.innerHTML = `<p class="muted">Error en auditoría: ${esc(err.message)}</p>`;
    }
  });
}

// =============================================================================
// 5. SUITE DE CALCULADORAS PENALES PRO (PLAZOS, PRESCRIPCIÓN, EJECUCIÓN, ESCALA)
// =============================================================================
let _lastDeadlineResult = null;
let _lastExecResult = null;

function initProCalculators() {
  const todayIso = new Date().toISOString().slice(0, 10);
  ["calc2-dl-date", "calc2-presc-hecho", "calc2-exec-det"].forEach((id) => {
    const el = document.getElementById(id);
    if (el && !el.value) el.value = todayIso;
  });

  // A) Plazos con Calendario Judicial Argentino 2025-2028
  document.getElementById("btn-calc2-dl")?.addEventListener("click", async () => {
    const out = document.getElementById("calc2-dl-out");
    try {
      const res = await apiPost("/api/calc/deadline_v2", {
        start_date: document.getElementById("calc2-dl-date").value,
        days: Number(document.getElementById("calc2-dl-days").value) || 5,
        mode: document.getElementById("calc2-dl-mode").value,
        jurisdiction: document.getElementById("calc2-dl-jur").value,
        exclude_feria: Boolean(document.getElementById("calc2-dl-feria")?.checked),
      });
      if (res.error) { out.innerHTML = `<div class="alert-box alert-danger">${esc(res.error)}</div>`; return; }
      _lastDeadlineResult = res;
      out.innerHTML = `
        <div class="alert-box ${res.status === "vencido" ? "alert-danger" : res.status === "urgente" ? "alert-warn" : "alert-ok"}">
          <div><strong>Vence:</strong> ${esc(res.due_date)} (${res.calendar_days_remaining >= 0 ? `en ${res.calendar_days_remaining} días corridos` : `hace ${Math.abs(res.calendar_days_remaining)} días`})</div>
          <div style="margin-top:4px;"><strong>Plazo de gracia:</strong> ${esc(res.grace_date)} — ${esc(res.grace_rule)}</div>
          ${
            res.skipped_holidays_or_feria?.length
              ? `<div class="muted" style="font-size:0.78rem;margin-top:5px;">Días inhábiles descontados: ${res.skipped_holidays_or_feria.slice(0, 6).map((s) => `${s.date} (${s.reason})`).join(", ")}</div>`
              : ""
          }
          <div class="muted" style="font-size:0.76rem;margin-top:4px;">${esc(res.warning)}</div>
          <button type="button" class="btn btn-sm btn-gold" id="btn-dl-ics" style="margin-top:8px;">Exportar a calendario (.ics)</button>
        </div>
      `;
      document.getElementById("btn-dl-ics")?.addEventListener("click", () => downloadIcsEvents([
        { date: res.due_date, summary: `Vencimiento plazo (${res.days}d ${res.jurisdiction})`, description: res.grace_rule },
        { date: res.grace_date, summary: `Plazo de Gracia (${res.jurisdiction})`, description: res.grace_rule },
      ]));
    } catch (err) {
      out.innerHTML = `<div class="alert-box alert-danger">${esc(err.message)}</div>`;
    }
  });

  // B) Prescripción completa art. 67 CP
  document.getElementById("btn-calc2-presc")?.addEventListener("click", async () => {
    const out = document.getElementById("calc2-presc-out");
    const actsRaw = document.getElementById("calc2-presc-acts")?.value.trim() || "";
    const acts = actsRaw
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const [dt, ...rest] = line.split(/\s+/);
        return { date: dt, label: rest.join(" ") || "Acto interruptivo art. 67 CP" };
      });
    try {
      const res = await apiPost("/api/calc/prescription_v2", {
        fecha_inicio: document.getElementById("calc2-presc-hecho").value,
        escala_max_meses: Number(document.getElementById("calc2-presc-max").value) || 72,
        pena_perpetua: Boolean(document.getElementById("calc2-presc-perp")?.checked),
        actos_interruptivos: acts.length ? acts : null,
        suspension_meses: Number(document.getElementById("calc2-presc-susp")?.value) || 0,
        es_tentativa: Boolean(document.getElementById("calc2-presc-tent")?.checked),
        delito_contra_menor_ley_27206: Boolean(document.getElementById("calc2-presc-menor")?.checked),
      });
      if (res.error) { out.innerHTML = `<div class="alert-box alert-danger">${esc(res.error)}</div>`; return; }
      out.innerHTML = `
        <div class="alert-box ${res.prescribed ? "alert-danger" : "alert-ok"}">
          <div><strong>Estado:</strong> ${esc(res.status)}</div>
          <div><strong>Regla aplicada:</strong> ${esc(res.rule_used)}</div>
          <div><strong>Base:</strong> ${esc(res.base_source)} (${esc(res.base_date)}) → <strong>Prescribe: ${esc(res.expiry_date)}</strong></div>
          ${res.extinguished_in_gap ? `<div style="margin-top:6px;font-weight:700;">Prescribió entre actos: entre ${esc(res.extinguished_in_gap.from_label)} (${esc(res.extinguished_in_gap.from_date)}) y ${esc(res.extinguished_in_gap.to_label)} (${esc(res.extinguished_in_gap.to_date)}) pasaron ${res.extinguished_in_gap.elapsed_years} años!</div>` : ""}
          ${(res.warnings || []).map((w) => `<div class="muted" style="font-size:0.78rem;margin-top:4px;">• ${esc(w)}</div>`).join("")}
        </div>
      `;
    } catch (err) {
      out.innerHTML = `<div class="alert-box alert-danger">${esc(err.message)}</div>`;
    }
  });

  // C) Ejecución Penal (Leyes 24.660 y 12.256 PBA)
  document.getElementById("btn-calc2-exec")?.addEventListener("click", async () => {
    const out = document.getElementById("calc2-exec-out");
    try {
      const res = await apiPost("/api/calc/execution", {
        fecha_detencion: document.getElementById("calc2-exec-det").value,
        pena_anios: Number(document.getElementById("calc2-exec-anios").value) || 0,
        pena_meses: Number(document.getElementById("calc2-exec-meses").value) || 0,
        dias_pp_previos: Number(document.getElementById("calc2-exec-pp").value) || 0,
        estimulo_educativo_meses: Number(document.getElementById("calc2-exec-est").value) || 0,
        jurisdiction: document.getElementById("calc2-exec-jur").value,
        delito_excluido: Boolean(document.getElementById("calc2-exec-excl")?.checked),
        reincidente: Boolean(document.getElementById("calc2-exec-reinc")?.checked),
      });
      if (res.error) { out.innerHTML = `<div class="alert-box alert-danger">${esc(res.error)}</div>`; return; }
      _lastExecResult = res;
      out.innerHTML = `
        <div style="display:grid;gap:8px;margin-top:8px;">
          ${(res.milestones || [])
            .map(
              (m) => `
            <div class="alert-box ${m.blocked ? "alert-danger" : m.days_remaining <= 0 ? "alert-ok" : "alert-warn"}">
              <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
                <strong>${esc(m.name)}</strong>
                <span class="pill ${m.blocked ? "pill-red" : "pill-blue"}">${m.blocked ? "VEDADO (evaluar inconstit.)" : m.date_with_estimulo}</span>
              </div>
              <div class="muted" style="font-size:0.78rem;margin-top:3px;">${esc(m.rule)} · Base: ${esc(m.date_base)} ${m.date_with_estimulo !== m.date_base ? `→ Con estímulo: <strong>${esc(m.date_with_estimulo)}</strong>` : ""} (${m.days_remaining <= 0 ? "YA CUMPLIDO" : `faltan ${m.days_remaining} días`})</div>
            </div>
          `
            )
            .join("")}
          ${(res.alerts || []).map((a) => `<div class="alert-box alert-warn" style="font-size:0.8rem;">${esc(a)}</div>`).join("")}
          <button type="button" class="btn btn-sm btn-gold" id="btn-exec-ics">Exportar fechas (.ics)</button>
        </div>
      `;
      document.getElementById("btn-exec-ics")?.addEventListener("click", () => {
        downloadIcsEvents((res.milestones || []).map((m) => ({
          date: m.date_with_estimulo,
          summary: `[Ejecución Penal] ${m.name}`,
          description: m.rule,
        })));
      });
    } catch (err) {
      out.innerHTML = `<div class="alert-box alert-danger">${esc(err.message)}</div>`;
    }
  });

  // D) Simulador de Escala Penal y Viabilidad
  document.getElementById("btn-calc2-scale")?.addEventListener("click", async () => {
    const out = document.getElementById("calc2-scale-out");
    try {
      const res = await apiPost("/api/calc/scale", {
        min_meses: Number(document.getElementById("calc2-sc-min").value) || 6,
        max_meses: Number(document.getElementById("calc2-sc-max").value) || 72,
        tentativa: Boolean(document.getElementById("calc2-sc-tent")?.checked),
        participacion_secundaria: Boolean(document.getElementById("calc2-sc-part")?.checked),
        antecedentes_condenatorios: Boolean(document.getElementById("calc2-sc-ant")?.checked),
        jurisdiction: document.getElementById("calc2-sc-jur").value,
      });
      out.innerHTML = `
        <div class="alert-box alert-warn" style="margin-top:8px;">
          <div><strong>Escala Base:</strong> ${esc(res.escala_base.texto)}</div>
          <div style="margin-top:4px;"><strong>Tesis Mayoritaria (Plenario Villarino):</strong> ${esc(res.tesis_mayoritaria_villarino.texto)} <span class="muted" style="font-size:0.78rem;">— ${esc(res.tesis_mayoritaria_villarino.nota)}</span></div>
          <div style="margin-top:4px;"><strong>Tesis Defensiva (Luna / Zaffaroni):</strong> ${esc(res.tesis_defensiva_luna_zaffaroni.texto)} <span class="muted" style="font-size:0.78rem;">— ${esc(res.tesis_defensiva_luna_zaffaroni.nota)}</span></div>
        </div>
        <div style="display:grid;gap:6px;margin-top:8px;">
          ${(res.viabilidad || [])
            .map(
              (v) => `
            <div class="alert-box ${v.viable ? "alert-ok" : "alert-danger"}" style="font-size:0.83rem;">
              <strong>${v.viable ? "✅" : "⚠"} ${esc(v.instituto)}:</strong> ${esc(v.detalle)}
            </div>
          `
            )
            .join("")}
        </div>
      `;
    } catch (err) {
      out.innerHTML = `<div class="alert-box alert-danger">${esc(err.message)}</div>`;
    }
  });
}

async function downloadIcsEvents(events) {
  try {
    const resp = await fetch("/api/calc/export_ics", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ events }),
    });
    const blob = await resp.blob();
    const u = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = u;
    a.download = "LEX_PENAL_AR_vencimientos.ics";
    a.click();
    URL.revokeObjectURL(u);
    showToast("Calendario .ics descargado");
  } catch (err) {
    showToast(`Error: ${err.message}`);
  }
}

// =============================================================================
// 6. PERFIL DEL ABOGADO + FERIADOS CUSTOM + BACKUP .ZIP
// =============================================================================
export async function loadProfileAndHolidays() {
  try {
    const p = await apiGet("/api/profile");
    const map = {
      "prof-name": p.full_name,
      "prof-mat": p.matricula,
      "prof-cuit": p.cuit,
      "prof-dom-const": p.domicilio_constituido,
      "prof-dom-elec": p.domicilio_electronico,
      "prof-estudio": p.estudio,
      "prof-jur": p.default_jurisdiction || "PBA",
      "prof-phone": p.phone,
      "prof-email": p.email,
    };
    for (const [id, val] of Object.entries(map)) {
      const el = document.getElementById(id);
      if (el) el.value = val || "";
    }
  } catch {}
  try {
    const h = await apiGet("/api/calc/holidays");
    const ta = document.getElementById("custom-holidays-input");
    if (ta) ta.value = (h.extra_non_working_dates || []).join("\n");
  } catch {}
}

function initProfileAndSystem() {
  document.getElementById("profile-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiPost("/api/profile", {
        full_name: document.getElementById("prof-name").value,
        matricula: document.getElementById("prof-mat").value,
        cuit: document.getElementById("prof-cuit").value,
        domicilio_constituido: document.getElementById("prof-dom-const").value,
        domicilio_electronico: document.getElementById("prof-dom-elec").value,
        estudio: document.getElementById("prof-estudio").value,
        default_jurisdiction: document.getElementById("prof-jur").value,
        phone: document.getElementById("prof-phone").value,
        email: document.getElementById("prof-email").value,
      });
      showToast("Perfil profesional guardado (se autocompletará en tus escritos)");
    } catch (err) {
      showToast(`Error: ${err.message}`);
    }
  });

  document.getElementById("btn-save-holidays")?.addEventListener("click", async () => {
    const raw = document.getElementById("custom-holidays-input")?.value || "";
    const dates = raw.split(/[\n,;]+/).map((s) => s.trim()).filter(Boolean);
    await apiPost("/api/calc/holidays", { extra_non_working_dates: dates, notes: "Asuetos personalizados" });
    showToast(`📅 ${dates.length} asueto(s) guardados en el Calendario Judicial`);
  });

  document.getElementById("btn-export-backup")?.addEventListener("click", () => {
    window.open("/api/backup/export", "_blank");
    showToast("Descargando respaldo (.zip)");
  });

  document.getElementById("btn-run-hygiene")?.addEventListener("click", async () => {
    showToast("Reclasificando jerarquía de fuentes y limpiando ruido…");
    const r = await apiPost("/api/corpus/hygiene", {});
    showToast(`Clasificados ${r.total_classified} docs (Nivel 1: ${r.tier_1_alta_autoridad} · Nivel 3 cuarentena: ${r.tier_3_cuarentena_no_juridica})`);
  });
}

// =============================================================================
// 7. PALETA UNIVERSAL CTRL+K (SALTO RELÁMPAGO A ARTÍCULOS, CAUSAS, FALLOS Y LIBROS)
// =============================================================================
function initQuickJumpPalette() {
  const modal = document.getElementById("quick-jump-modal");
  const inp = document.getElementById("quick-jump-input");
  const list = document.getElementById("quick-jump-results");
  if (!modal || !inp || !list) return;

  const openPalette = () => {
    modal.classList.remove("hidden");
    inp.value = "";
    inp.focus();
    runQuickJump("");
  };
  const closePalette = () => modal.classList.add("hidden");

  document.getElementById("btn-open-quick-jump")?.addEventListener("click", openPalette);
  document.getElementById("quick-jump-close")?.addEventListener("click", closePalette);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closePalette();
  });

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (modal.classList.contains("hidden")) openPalette();
      else closePalette();
    } else if (e.key === "Escape" && !modal.classList.contains("hidden")) {
      closePalette();
    }
  });

  let timer = null;
  inp.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => runQuickJump(inp.value.trim()), 140);
  });

  async function runQuickJump(q) {
    try {
      const data = await apiGet(`/api/quick_jump?q=${encodeURIComponent(q)}`);
      const items = data.items || [];
      if (!items.length) {
        list.innerHTML = `<p class="muted" style="padding:12px;">Sin resultados. Probá <code>art 210 cppf</code>, <code>art 67 cp</code>, <code>Casal</code> o el nombre de una causa.</p>`;
        return;
      }
      const icons = { code: "Art.", case: "Causa", precedent: "Fallo", document: "Libro" };
      list.innerHTML = items
        .map(
          (it, idx) => `
        <div class="qj-item" data-idx="${idx}">
          <span class="pill" style="min-width:54px;justify-content:center;">${icons[it.kind] || "•"}</span>
          <div>
            <strong>${esc(it.title)}</strong>
            <div class="muted" style="font-size:0.77rem;">${esc(it.subtitle)}</div>
          </div>
        </div>
      `
        )
        .join("");

      list.querySelectorAll(".qj-item").forEach((el) => {
        el.addEventListener("click", () => {
          const it = items[Number(el.dataset.idx)];
          closePalette();
          if (it.kind === "code") {
            window.switchAppView("search");
            switchSubTab("search", "codes-explorer");
            loadCodesCatalog().then(() => openCodeArticleDetail(it.code_id, it.article_num));
          } else if (it.kind === "case") {
            state.activeCaseId = it.case_id;
            window.switchAppView("cases");
          } else if (it.kind === "precedent") {
            window.switchAppView("search");
            switchSubTab("search", "precedents-pane");
            const pf = document.getElementById("precedent-filter");
            if (pf) { pf.value = it.query; pf.dispatchEvent(new Event("input")); }
          } else if (it.kind === "document") {
            openDocumentViewer(it.document_id, it.page_number, q);
          }
        });
      });
    } catch {}
  }
}

export function initV2Features() {
  initSubTabs();
  initBriefAuditor();
  initProCalculators();
  initProfileAndSystem();
  initQuickJumpPalette();

  document.getElementById("btn-codes-search")?.addEventListener("click", () => runCodesSearch());
  document.getElementById("codes-search-input")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") runCodesSearch();
  });
  document.getElementById("codes-select")?.addEventListener("change", () => runCodesSearch());

  document.getElementById("hearing-modal-close")?.addEventListener("click", () => {
    document.getElementById("hearing-modal")?.classList.add("hidden");
  });
  document.getElementById("btn-print-hearing")?.addEventListener("click", () => {
    const content = document.getElementById("hearing-printable-sheet")?.innerHTML || "";
    const w = window.open("", "_blank");
    if (!w) return;
    w.document.write(`<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Cuaderno de Audiencia — LEX PENAL AR</title><style>body{font-family:Georgia,serif;color:#111;max-width:800px;margin:24px auto;line-height:1.5;} h2,h3{margin:12px 0 6px;} .pill{display:inline-block;padding:2px 8px;border:1px solid #888;border-radius:12px;font-size:12px;font-family:sans-serif;} .alert-box,.lib-mini-card{border:1px solid #ccc;padding:8px 10px;border-radius:6px;margin:6px 0;} ul{padding-left:20px;}</style></head><body>${content}</body></html>`);
    w.document.close();
    w.focus();
    w.print();
  });
}
