// Encausador de Causas Reales (Expedientes) + Calculadoras + Hoja de Ruta Estratégica
import { addCitationToTray, apiDelete, apiGet, apiPost, apiPut, esc, showToast, state } from "./api.js";
import { loadJurisdictionMap } from "./flowchart.js";
import { openDocumentViewer } from "./search.js";

const STAGE_CACHE = {};

async function getStagesForJur(jur) {
  if (!STAGE_CACHE[jur]) {
    const data = await apiGet(`/api/map/${encodeURIComponent(jur)}`);
    STAGE_CACHE[jur] = data.nodes || [];
  }
  return STAGE_CACHE[jur];
}

export async function loadCasesList(selectCaseId = null) {
  const data = await apiGet("/api/cases");
  state.cases = data.cases || [];

  const badge = document.getElementById("badge-cases");
  if (badge) badge.textContent = String(state.cases.length);

  // Sync Drafter case selector
  const draftSel = document.getElementById("draft-case-select");
  if (draftSel) {
    const prev = draftSel.value;
    draftSel.innerHTML = '<option value="">(Sin causa vinculada)</option>';
    for (const c of state.cases) {
      const opt = document.createElement("option");
      opt.value = String(c.id);
      opt.textContent = `${c.caratula} [${c.jurisdiction}]`;
      draftSel.appendChild(opt);
    }
    if (prev) draftSel.value = prev;
  }

  const listEl = document.getElementById("cases-list");
  if (!state.cases.length) {
    listEl.innerHTML = `<p class="muted" style="font-size:0.84rem;">Aún no cargaste causas reales. Hacé clic en <strong>+ Nueva Causa / Expediente</strong> para encausar un proceso.</p>`;
    return;
  }

  listEl.innerHTML = state.cases
    .map(
      (c) => `
    <div class="case-card-item ${c.id === state.activeCaseId ? "active" : ""}" data-id="${c.id}">
      <h4>${esc(c.caratula)}</h4>
      <div class="muted" style="font-size:0.78rem;">${esc(c.expediente_num || "Sin N°")} · ${esc(c.juzgado_fiscalia || "")}</div>
      <div class="case-meta-pills">
        <span class="pill pill-gold">${esc(c.jurisdiction)}</span>
        <span class="pill pill-blue">${esc(c.role.toUpperCase())}</span>
        ${c.detenido ? '<span class="pill pill-red">🔒 DETENIDO</span>' : '<span class="pill pill-green">En libertad</span>'}
      </div>
    </div>
  `
    )
    .join("");

  listEl.querySelectorAll(".case-card-item").forEach((el) => {
    el.addEventListener("click", () => openCaseRoadmap(Number(el.dataset.id)));
  });

  if (selectCaseId) {
    await openCaseRoadmap(selectCaseId);
  }
}

export async function openCaseRoadmap(caseId) {
  state.activeCaseId = caseId;
  document.querySelectorAll(".case-card-item").forEach((el) => {
    el.classList.toggle("active", Number(el.dataset.id) === caseId);
  });

  const panel = document.getElementById("case-roadmap-panel");
  panel.innerHTML = `<div class="card empty-state"><p>Generando Hoja de Ruta Estratégica desde tu biblioteca...</p></div>`;

  try {
    const rm = await apiGet(`/api/cases/${caseId}/roadmap`);
    const c = rm.case;
    const node = rm.current_node;
    const presc = rm.prescription;
    const pp = rm.preventive_detention;
    const lib = rm.library_recommendations || {};

    const tactics = c.role === "defensa" ? node.defense_tactics : node.querella_tactics;
    const tacticsTitle = c.role === "defensa" ? "Estrategia de defensa técnica" : "Estrategia de querella / particular damnificado";

    panel.innerHTML = `
      <div class="roadmap-grid">
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;">
            <div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px;">
                <span class="pill pill-gold">${esc(rm.jurisdiction_info.name)}</span>
                <span class="pill pill-blue">${esc(c.role.toUpperCase())}</span>
                ${c.detenido ? '<span class="pill pill-red">Detenido</span>' : '<span class="pill pill-green">En libertad</span>'}
              </div>
              <h2 style="font-size:1.25rem;">${esc(c.caratula)}</h2>
              <div class="muted" style="font-size:0.84rem;margin-top:3px;">
                Exp/IPP: <strong>${esc(c.expediente_num || "—")}</strong> · Órgano: <strong>${esc(c.juzgado_fiscalia || "—")}</strong> · Delito: <strong>${esc(c.delito || "—")}</strong>
              </div>
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button class="btn btn-sm btn-primary" id="rm-show-on-map">Ver en mapa</button>
              <button class="btn btn-sm btn-gold" id="rm-draft-brief">Armar escrito</button>
              <button class="btn btn-sm btn-primary" id="rm-hearing-nb">Cuaderno de audiencia</button>
              <button class="btn btn-sm" id="rm-export-ics" title="Descargar vencimientos a Google Calendar / Outlook">Exportar .ics</button>
              <button class="btn btn-sm" id="rm-edit-case">Editar</button>
              <button class="btn btn-sm btn-danger" id="rm-delete-case">Eliminar</button>
            </div>
          </div>

          ${c.hechos_resumen ? `<div style="margin-top:10px;padding:10px;background:var(--bg-input);border-radius:8px;font-size:0.85rem;"><strong>Hechos / Puntos clave:</strong> ${esc(c.hechos_resumen)}</div>` : ""}

          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin-top:12px;">
            <div class="alert-box alert-warn">
              <strong>Etapa actual:</strong> ${esc(node.title)}<br/>
              <span class="muted" style="font-size:0.8rem;">${esc(node.deadlines)}</span>
            </div>

            ${
              presc && !presc.error
                ? `<div class="alert-box ${presc.is_prescribed ? "alert-danger" : "alert-ok"}">
                    <strong>Control de prescripción (arts. 62/67 CP):</strong><br/>
                    Plazo: <strong>${presc.prescription_years} años</strong> · Vence aprox.: <strong>${esc(presc.expiry_date)}</strong>
                    (${presc.is_prescribed ? "Atención: POSIBLEMENTE PRESCRIPTA — VERIFICAR ACTOS INTERRUPTIVOS" : `restan ${presc.days_remaining} días`})
                  </div>`
                : ""
            }

            ${
              pp && !pp.error
                ? `<div class="alert-box ${pp.days_to_2_years <= 60 ? "alert-danger" : "alert-warn"}">
                    <strong>Control de prisión preventiva (Ley 24.390):</strong><br/>
                    Lleva <strong>${pp.elapsed_days} días</strong> (${pp.elapsed_months} meses) · Tope 2 años: <strong>${esc(pp.limit_2_years_date)}</strong>
                    ${(pp.alerts || []).map((a) => `<div style="margin-top:4px;font-weight:700;">${esc(a)}</div>`).join("")}
                  </div>`
                : ""
            }
          </div>
        </div>

        <div class="card" id="case-vault-card">
          <div class="card-title">Bóveda del expediente</div>
          <div id="case-vault-container" class="muted" style="font-size:0.85rem;">Cargando bóveda local del expediente…</div>
        </div>

        <div class="card">
          <div class="card-title">Siguientes etapas desde "${esc(node.title)}"</div>
          <div class="next-steps-row">
            ${(rm.next_steps || [])
              .map(
                (ns) => `
              <div class="next-step-card">
                <span class="pill pill-blue">${esc(ns.branch_label)}</span>
                <strong style="display:block;margin:6px 0 4px;font-size:0.86rem;">${esc(ns.title)}</strong>
                <div class="muted" style="font-size:0.76rem;margin-bottom:8px;">${esc(ns.deadlines)}</div>
                <button class="btn btn-sm btn-primary btn-advance-stage" data-stage="${esc(ns.stage_id)}">Avanzar causa aquí →</button>
              </div>
            `
              )
              .join("")}
          </div>
        </div>

        <div class="card">
          <div class="card-title">${tacticsTitle}</div>
          <ul class="tactic-list">
            ${(tactics || []).map((t) => `<li>${esc(t)}</li>`).join("")}
          </ul>
          <div style="margin-top:12px;">
            <strong style="font-size:0.83rem;color:var(--gold);">Precedentes aplicables</strong>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:8px;margin-top:8px;">
              ${(rm.leading_cases || [])
                .map(
                  (lc) => `
                <div class="lib-mini-card">
                  <strong>${esc(lc.name)} (${esc(lc.citation)})</strong>
                  <div class="muted">${esc(lc.holding)}</div>
                  <div class="lib-mini-actions">
                    <button class="btn btn-sm btn-gold btn-rm-cite-lc" data-lc='${esc(JSON.stringify({ title: `${lc.court} - ${lc.name}`, citation: lc.citation, excerpt: lc.holding }))}'>Citar</button>
                  </div>
                </div>
              `
                )
                .join("")}
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-title">Fundamento en tu biblioteca</div>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;">
            <div>
              <h4 style="color:var(--gold);margin-bottom:8px;font-size:0.85rem;">Doctrina (${(lib.doctrina || []).length})</h4>
              ${renderCompactHits(lib.doctrina)}
            </div>
            <div>
              <h4 style="color:var(--gold);margin-bottom:8px;font-size:0.85rem;">Jurisprudencia (${(lib.jurisprudencia || []).length})</h4>
              ${renderCompactHits(lib.jurisprudencia)}
            </div>
            <div>
              <h4 style="color:var(--gold);margin-bottom:8px;font-size:0.85rem;">Modelos de Escritos (${(lib.modelos || []).length})</h4>
              ${renderCompactHits(lib.modelos)}
            </div>
          </div>
        </div>
      </div>
    `;

    // Bind buttons
    document.getElementById("rm-show-on-map").addEventListener("click", async () => {
      window.switchAppView("map");
      await loadJurisdictionMap(c.jurisdiction, c.current_stage_id);
    });

    document.getElementById("rm-draft-brief").addEventListener("click", () => {
      window.switchAppView("drafter");
      const sel = document.getElementById("draft-case-select");
      if (sel) sel.value = String(c.id);
      document.getElementById("draft-jur").value = c.jurisdiction;
      document.getElementById("draft-title").value = `${node.title.replace(/^\d+\.\s*/, "").toUpperCase()} — ${c.caratula}`;
    });

    document.getElementById("rm-hearing-nb")?.addEventListener("click", () => {
      window.openHearingNotebook?.(c.id);
    });
    document.getElementById("rm-export-ics")?.addEventListener("click", () => {
      window.open(`/api/cases/${c.id}/export_ics`, "_blank");
      showToast("Archivo .ics generado");
    });
    window.mountCaseVault?.(c.id, document.getElementById("case-vault-container"));

    document.getElementById("rm-edit-case").addEventListener("click", () => openCaseModal(c));
    document.getElementById("rm-delete-case").addEventListener("click", async () => {
      if (!confirm(`¿Eliminar el expediente "${c.caratula}"?`)) return;
      await apiDelete(`/api/cases/${c.id}`);
      state.activeCaseId = null;
      document.getElementById("case-roadmap-panel").innerHTML = `<div class="empty-state card"><p>Expediente eliminado.</p></div>`;
      await loadCasesList();
      showToast("Expediente eliminado");
    });

    panel.querySelectorAll(".btn-advance-stage").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const nextStage = btn.dataset.stage;
        const payload = {
          caratula: c.caratula,
          expediente_num: c.expediente_num,
          jurisdiction: c.jurisdiction,
          role: c.role,
          juzgado_fiscalia: c.juzgado_fiscalia,
          delito: c.delito,
          escala_min_meses: c.escala_min_meses,
          escala_max_meses: c.escala_max_meses,
          detenido: c.detenido,
          fecha_hecho: c.fecha_hecho,
          fecha_detencion: c.fecha_detencion,
          current_stage_id: nextStage,
          hechos_resumen: c.hechos_resumen,
          estrategia_notas: c.estrategia_notas,
          plazos: c.plazos || [],
          actos_procesales: c.actos_procesales || [],
          citas_guardadas: c.citas_guardadas || [],
        };
        await apiPut(`/api/cases/${c.id}`, payload);
        showToast("Etapa procesal actualizada");
        await loadCasesList(c.id);
      });
    });

    panel.querySelectorAll(".btn-rm-open").forEach((b) => {
      b.addEventListener("click", () => openDocumentViewer(Number(b.dataset.doc), Number(b.dataset.page)));
    });
    panel.querySelectorAll(".btn-rm-cite").forEach((b) => {
      b.addEventListener("click", () =>
        addCitationToTray({
          title: b.dataset.title,
          page_number: Number(b.dataset.page),
          file_path: b.dataset.path,
          excerpt: b.dataset.excerpt,
        })
      );
    });
    panel.querySelectorAll(".btn-rm-cite-lc").forEach((b) => {
      b.addEventListener("click", () => addCitationToTray(JSON.parse(b.dataset.lc)));
    });
  } catch (err) {
    panel.innerHTML = `<div class="alert-box alert-danger">Error: ${esc(err.message)}</div>`;
  }
}

function renderCompactHits(items) {
  if (!items || !items.length) return `<p class="muted" style="font-size:0.8rem;">Sin resultados indexados aún.</p>`;
  return items
    .map(
      (it) => `
    <div class="lib-mini-card">
      <strong>${esc(it.title)} <span class="pill pill-blue">Pág. ${it.page_number}</span></strong>
      <div style="font-size:0.78rem;" class="muted">${it.snippet || ""}</div>
      <div class="lib-mini-actions">
        <button class="btn btn-sm btn-primary btn-rm-open" data-doc="${it.document_id}" data-page="${it.page_number}">👁 Abrir</button>
        <button class="btn btn-sm btn-gold btn-rm-cite" data-title="${esc(it.title)}" data-page="${it.page_number}" data-path="${esc(it.file_path)}" data-excerpt="${esc((it.snippet || "").replace(/<[^>]+>/g, ""))}">Citar</button>
      </div>
    </div>
  `
    )
    .join("");
}

async function populateStageSelect(jur, selectedStage = "") {
  const stages = await getStagesForJur(jur);
  const sel = document.getElementById("cf-stage");
  sel.innerHTML = "";
  for (const s of stages) {
    const opt = document.createElement("option");
    opt.value = s.id;
    opt.textContent = s.title;
    sel.appendChild(opt);
  }
  if (selectedStage && stages.some((s) => s.id === selectedStage)) {
    sel.value = selectedStage;
  }
}

async function openCaseModal(existing = null) {
  document.getElementById("case-modal-title").textContent = existing ? "Editar Causa / Expediente" : "Nueva Causa / Expediente Penal";
  document.getElementById("cf-id").value = existing ? String(existing.id) : "";
  document.getElementById("cf-caratula").value = existing?.caratula || "";
  document.getElementById("cf-num").value = existing?.expediente_num || "";
  const jur = existing?.jurisdiction || "PBA";
  document.getElementById("cf-jur").value = jur;
  document.getElementById("cf-role").value = existing?.role || "defensa";
  document.getElementById("cf-court").value = existing?.juzgado_fiscalia || "";
  document.getElementById("cf-delito").value = existing?.delito || "";
  document.getElementById("cf-min").value = existing?.escala_min_meses ?? 6;
  document.getElementById("cf-max").value = existing?.escala_max_meses ?? 72;
  document.getElementById("cf-fecha-hecho").value = existing?.fecha_hecho || "";
  document.getElementById("cf-detenido").checked = Boolean(existing?.detenido);
  document.getElementById("cf-fecha-detencion").value = existing?.fecha_detencion || "";
  document.getElementById("cf-hechos").value = existing?.hechos_resumen || "";
  document.getElementById("cf-notas").value = existing?.estrategia_notas || "";

  await populateStageSelect(jur, existing?.current_stage_id || "");
  document.getElementById("case-modal").classList.remove("hidden");
}

export function initCasesModule() {
  document.getElementById("btn-new-case").addEventListener("click", () => openCaseModal(null));
  document.getElementById("case-modal-close").addEventListener("click", () => document.getElementById("case-modal").classList.add("hidden"));
  document.getElementById("case-modal-cancel").addEventListener("click", () => document.getElementById("case-modal").classList.add("hidden"));
  document.getElementById("cf-jur").addEventListener("change", (e) => populateStageSelect(e.target.value));

  document.getElementById("case-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("cf-id").value;
    const payload = {
      caratula: document.getElementById("cf-caratula").value.trim(),
      expediente_num: document.getElementById("cf-num").value.trim(),
      jurisdiction: document.getElementById("cf-jur").value,
      role: document.getElementById("cf-role").value,
      juzgado_fiscalia: document.getElementById("cf-court").value.trim(),
      delito: document.getElementById("cf-delito").value.trim(),
      escala_min_meses: Number(document.getElementById("cf-min").value) || 6,
      escala_max_meses: Number(document.getElementById("cf-max").value) || 72,
      detenido: document.getElementById("cf-detenido").checked,
      fecha_hecho: document.getElementById("cf-fecha-hecho").value,
      fecha_detencion: document.getElementById("cf-fecha-detencion").value,
      current_stage_id: document.getElementById("cf-stage").value,
      hechos_resumen: document.getElementById("cf-hechos").value.trim(),
      estrategia_notas: document.getElementById("cf-notas").value.trim(),
    };
    const saved = id ? await apiPut(`/api/cases/${id}`, payload) : await apiPost("/api/cases", payload);
    document.getElementById("case-modal").classList.add("hidden");
    showToast("Causa guardada correctamente");
    await loadCasesList(saved.id);
  });

  // Deadline calculator
  document.getElementById("calc-dl-date").value = new Date().toISOString().slice(0, 10);
  document.getElementById("btn-calc-deadline").addEventListener("click", async () => {
    const res = await apiPost("/api/calc/deadline", {
      start_date: document.getElementById("calc-dl-date").value,
      days: Number(document.getElementById("calc-dl-days").value) || 5,
      mode: document.getElementById("calc-dl-mode").value,
      jurisdiction: document.getElementById("calc-dl-jur").value,
    });
    const out = document.getElementById("calc-dl-result");
    if (res.error) {
      out.innerHTML = `<div class="alert-box alert-danger">${esc(res.error)}</div>`;
      return;
    }
    const cls = res.status === "vencido" ? "alert-danger" : res.status === "urgente" ? "alert-warn" : "alert-ok";
    out.innerHTML = `
      <div class="alert-box ${cls}">
        <div><strong>Vencimiento:</strong> ${esc(res.due_date)} (${res.calendar_days_remaining >= 0 ? `en ${res.calendar_days_remaining} días corridos` : `VENCIDO hace ${Math.abs(res.calendar_days_remaining)} días`})</div>
        <div><strong>Cargo de Gracia:</strong> ${esc(res.grace_date)} — ${esc(res.grace_rule)}</div>
        <div class="muted" style="font-size:0.75rem;margin-top:4px;">${esc(res.warning)}</div>
      </div>
    `;
  });
}
