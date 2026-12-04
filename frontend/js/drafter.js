// Taller de Escritos Penales, Catálogo de Modelos Reales y Exportador .docx
import { apiDelete, apiGet, apiPost, apiPut, esc, showToast, state } from "./api.js";
import { openDocumentViewer } from "./search.js";

let activeDraftId = null;
let currentTemplateKind = "individual"; // individual | compendios

export async function loadTemplatesList(q = "", kind = currentTemplateKind) {
  currentTemplateKind = kind;
  const listEl = document.getElementById("templates-list");
  const metaEl = document.getElementById("templates-meta");
  document.querySelectorAll("[data-tplkind]").forEach((b) => {
    b.classList.toggle("active", b.dataset.tplkind === kind);
  });

  try {
    const res = await apiGet(`/api/templates?q=${encodeURIComponent(q)}&kind=${encodeURIComponent(kind)}&limit=200`);
    const items = res.results || [];
    if (metaEl) {
      if (kind === "individual") {
        metaEl.textContent = `${items.length} escritos individuales listos para cargar completos (clic para abrir en el editor).`;
      } else {
        metaEl.textContent = q
          ? `${items.length} modelos encontrados dentro de tus libros compendio (saltando índices).`
          : `${items.length} libros compendio (Midón, De Santo, Abatti, Koffman). Escribí arriba un tema (ej. excarcelación) para ir directo al escrito.`;
      }
    }

    if (!items.length) {
      listEl.innerHTML = `<p class="muted" style="font-size:0.8rem;">No encontré modelos con "${esc(q)}" en esta pestaña. Probá cambiar a <strong>${kind === "individual" ? "📚 En Libros Compendio" : "Escritos Sueltos"}</strong>.</p>`;
      return;
    }

    listEl.innerHTML = items
      .map((t) => {
        const pageBadge =
          t.kind === "compendio_hit"
            ? `<span class="pill pill-gold">Pág. ${t.matched_page}/${t.total_pages}</span>`
            : `<span class="pill pill-blue">${t.total_pages || 1} pág. · ${esc((t.extension || "").toUpperCase())}</span>`;

        const extraBtns =
          t.kind === "compendio_hit"
            ? `<div style="display:flex;gap:6px;margin-top:6px;">
                 <button type="button" class="btn btn-sm btn-primary tpl-load-page" data-doc="${t.document_id}" data-page="${t.matched_page}" data-title="${esc(t.title)}">📥 Cargar pág. ${t.matched_page}</button>
                 <button type="button" class="btn btn-sm tpl-view-pdf" data-doc="${t.document_id}" data-page="${t.matched_page}">👁 Ver PDF</button>
               </div>`
            : t.kind === "compendio_book"
            ? `<div style="display:flex;gap:6px;margin-top:6px;">
                 <button type="button" class="btn btn-sm tpl-view-pdf" data-doc="${t.document_id}" data-page="1">👁 Abrir Libro PDF</button>
               </div>`
            : "";

        return `
      <div class="template-item ${t.kind === "individual" ? "tpl-individual-click" : ""}" data-doc="${t.document_id}" data-page="${t.matched_page || 1}" data-title="${esc(t.title)}">
        <div style="display:flex;justify-content:space-between;gap:6px;align-items:flex-start;">
          <strong>${esc(t.title)}</strong>
          ${pageBadge}
        </div>
        ${t.snippet ? `<div class="muted" style="font-size:0.74rem;margin-top:4px;line-height:1.35;">${esc(t.snippet.slice(0, 150))}</div>` : ""}
        ${extraBtns}
      </div>
    `;
      })
      .join("");

    // Clicking an individual ready-to-use brief loads ALL its pages into the editor
    listEl.querySelectorAll(".tpl-individual-click").forEach((el) => {
      el.addEventListener("click", async () => {
        const docId = Number(el.dataset.doc);
        const pageData = await apiGet(`/api/documents/${docId}/page/1`);
        const total = Math.min(pageData.document.total_pages || 1, 15);
        let fullText = pageData.page.text || "";
        for (let p = 2; p <= total; p++) {
          const nextP = await apiGet(`/api/documents/${docId}/page/${p}`);
          if (nextP.page?.text) fullText += "\n\n" + nextP.page.text;
        }
        document.getElementById("draft-title").value = el.dataset.title || pageData.document.title;
        document.getElementById("draft-body").value = fullText;
        activeDraftId = null;
        showToast("Escrito completo cargado en el editor");
      });
    });

    // Loading a specific model page inside a 600-page compendium (loads pages P .. P+3, NOT the Table of Contents!)
    listEl.querySelectorAll(".tpl-load-page").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        const docId = Number(btn.dataset.doc);
        const startPage = Math.max(1, Number(btn.dataset.page) || 1);
        const first = await apiGet(`/api/documents/${docId}/page/${startPage}`);
        const maxPage = Math.min(first.document.total_pages || startPage, startPage + 3);
        let fullText = `[Extraído de: ${btn.dataset.title} — Pág. ${startPage} a ${maxPage}]\n\n` + (first.page.text || "");
        for (let p = startPage + 1; p <= maxPage; p++) {
          const nextP = await apiGet(`/api/documents/${docId}/page/${p}`);
          if (nextP.page?.text) fullText += "\n\n" + nextP.page.text;
        }
        document.getElementById("draft-title").value = `${btn.dataset.title} (Pág. ${startPage})`;
        document.getElementById("draft-body").value = fullText;
        activeDraftId = null;
        showToast(`📥 Modelo cargado desde la pág. ${startPage}`);
      });
    });

    listEl.querySelectorAll(".tpl-view-pdf").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openDocumentViewer(Number(btn.dataset.doc), Number(btn.dataset.page) || 1);
      });
    });
  } catch (err) {
    listEl.innerHTML = `<p class="muted">${esc(err.message)}</p>`;
  }
}

export async function loadDraftsList() {
  const listEl = document.getElementById("drafts-list");
  try {
    const data = await apiGet("/api/drafts");
    const items = data.drafts || [];
    if (!items.length) {
      listEl.innerHTML = `<p class="muted" style="font-size:0.79rem;">No hay borradores guardados todavía.</p>`;
      return;
    }
    listEl.innerHTML = items
      .map(
        (d) => `
      <div class="template-item" style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
        <div class="draft-open" data-id="${d.id}" style="flex:1;">
          <strong>${esc(d.title)}</strong>
          <div class="muted" style="font-size:0.72rem;">${esc(d.jurisdiction)} · ${esc((d.updated_at || "").slice(0, 10))}</div>
        </div>
        <button class="btn btn-sm btn-danger draft-del" data-id="${d.id}">✕</button>
      </div>
    `
      )
      .join("");

    listEl.querySelectorAll(".draft-open").forEach((el) => {
      el.addEventListener("click", () => {
        const found = items.find((x) => x.id === Number(el.dataset.id));
        if (!found) return;
        activeDraftId = found.id;
        document.getElementById("draft-title").value = found.title;
        document.getElementById("draft-jur").value = found.jurisdiction || "PBA";
        document.getElementById("draft-case-select").value = found.case_id ? String(found.case_id) : "";
        document.getElementById("draft-body").value = found.body_text || "";
        showToast("📝 Borrador abierto");
      });
    });

    listEl.querySelectorAll(".draft-del").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        await apiDelete(`/api/drafts/${btn.dataset.id}`);
        await loadDraftsList();
        showToast("Borrador eliminado");
      });
    });
  } catch {}
}

function appendToDraft(snippet) {
  const ta = document.getElementById("draft-body");
  ta.value = (ta.value ? ta.value + "\n\n" : "") + snippet;
  ta.scrollTop = ta.scrollHeight;
}

export function initDrafterModule() {
  document.querySelectorAll("[data-tplkind]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const q = document.getElementById("template-search-input").value.trim();
      loadTemplatesList(q, btn.dataset.tplkind);
    });
  });

  document.getElementById("btn-search-templates").addEventListener("click", () => {
    loadTemplatesList(document.getElementById("template-search-input").value.trim(), currentTemplateKind);
  });
  document.getElementById("template-search-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") loadTemplatesList(e.target.value.trim(), currentTemplateKind);
  });

  document.getElementById("btn-insert-header").addEventListener("click", async () => {
    const cid = Number(document.getElementById("draft-case-select").value || 0);
    const c = (state.cases || []).find((x) => x.id === cid);
    const jur = document.getElementById("draft-jur").value;
    let prof = {};
    try { prof = await apiGet("/api/profile"); } catch {}
    const nombre = prof.full_name || "[NOMBRE DEL LETRADO]";
    const mat = prof.matricula || "T° ___ F° ___";
    const domConst = prof.domicilio_constituido ? `constituyendo domicilio procesal en ${prof.domicilio_constituido}` : "constituyendo domicilio procesal";
    const domElec = prof.domicilio_electronico ? ` y domicilio electrónico en ${prof.domicilio_electronico}` : " y electrónico conforme normativa vigente";
    const cuitStr = prof.cuit ? ` (CUIT ${prof.cuit})` : "";
    const organo = c?.juzgado_fiscalia || (jur === "PBA" ? "Sr. Juez de Garantías / Sra. Agente Fiscal" : jur === "CABA" ? "Sr. Juez en lo Penal, Contravencional y de Faltas" : "Sr. Juez Nacional / Federal");
    const caratula = c?.caratula || "[CARÁTULA DE LA CAUSA]";
    const expNum = c?.expediente_num || "[N° EXPEDIENTE / IPP / LEGAJO]";

    const hdr = `${organo}:\n\n${nombre}, abogado (${mat})${cuitStr}, en carácter de ${c?.role === "querella" ? "letrado apoderado/patrocinante de la parte querellante" : c?.role === "particular_damnificado" ? "patrocinante del Particular Damnificado" : "defensor técnico"} en los autos caratulados "${caratula}" (${expNum}), ${domConst}${domElec}, a V.S. respetuosamente me presento y digo:\n\nI. OBJETO.\nQue vengo en legal tiempo y forma a solicitar...\n\nII. ANTECEDENTES Y HECHOS.\n${c?.hechos_resumen || "Surge de las constancias obrantes en la causa que..."}\n\nIII. FUNDAMENTO NORMATIVO Y DERECHO.\n`;
    const ta = document.getElementById("draft-body");
    ta.value = hdr + (ta.value ? "\n\n" + ta.value : "");
    showToast("Encabezado insertado" + (prof.full_name ? " con tu Perfil" : ""));
  });

  document.getElementById("btn-insert-citations").addEventListener("click", () => {
    if (!state.citationsTray.length) {
      showToast("Tu Banco de Citas está vacío. Marcá '+ Citar' desde el buscador o los mapas.");
      return;
    }
    let block = "IV. FUNDAMENTO DOCTRINAL Y JURISPRUDENCIAL.\n";
    state.citationsTray.forEach((c, idx) => {
      const ref = c.citation ? `${c.title} (${c.citation})` : `${c.title}${c.page_number ? `, pág. ${c.page_number}` : ""}`;
      block += `\n${idx + 1}) Conforme señala ${ref}:\n"${(c.excerpt || "").trim()}"\n`;
    });
    appendToDraft(block);
    showToast(`📌 ${state.citationsTray.length} citas verificadas insertadas`);
  });

  document.getElementById("btn-insert-ref").addEventListener("click", () => {
    appendToDraft(
      "V. RESERVA DEL CASO FEDERAL Y CONSTITUCIONAL.\nPara el hipotético e improbable supuesto de una resolución adversa a lo aquí peticionado, dejo formalmente introducida y mantenida la cuestión federal (art. 14 de la Ley 48 y arts. 18, 33 y 75 inc. 22 de la Constitución Nacional; arts. 8 y 25 CADH), haciendo expresa reserva de ocurrir ante el Superior Tribunal local y la Corte Suprema de Justicia de la Nación por vía del Recurso Extraordinario Federal, así como por doctrina de arbitrariedad de sentencia."
    );
    showToast("Reserva de caso federal insertada");
  });

  document.getElementById("btn-insert-petitorio").addEventListener("click", () => {
    appendToDraft(
      "VI. PETITORIO.\nPor todo lo expuesto, a V.S. respetuosamente solicito:\n1) Se tenga por presentado en legal tiempo y forma el presente planteo.\n2) Se haga lugar a lo solicitado, resolviendo conforme a derecho y a los precedentes citados.\n3) Se tenga presente la reserva del caso federal formulada.\n\nProveer de conformidad,\nSERÁ JUSTICIA."
    );
    showToast("Petitorio insertado");
  });

  document.getElementById("btn-save-draft").addEventListener("click", async () => {
    const title = document.getElementById("draft-title").value.trim() || "Escrito Penal Sin Título";
    const payload = {
      case_id: Number(document.getElementById("draft-case-select").value) || null,
      title,
      jurisdiction: document.getElementById("draft-jur").value,
      body_text: document.getElementById("draft-body").value,
      citations: state.citationsTray,
    };
    if (activeDraftId) {
      await apiPut(`/api/drafts/${activeDraftId}`, payload);
    } else {
      const res = await apiPost("/api/drafts", payload);
      activeDraftId = res.id;
    }
    await loadDraftsList();
    showToast("Borrador guardado");
  });

  document.getElementById("btn-export-docx").addEventListener("click", async () => {
    const title = document.getElementById("draft-title").value.trim() || "Escrito_Penal";
    const body_text = document.getElementById("draft-body").value;
    if (!body_text.trim()) {
      showToast("El escrito está vacío");
      return;
    }
    const res = await fetch("/api/drafts/export-docx", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title,
        body_text,
        case_id: Number(document.getElementById("draft-case-select").value) || null,
        citations: state.citationsTray,
      }),
    });
    if (!res.ok) {
      showToast("Error exportando a Word (.docx)");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${title.replace(/[^a-zA-Z0-9_\- ]/g, "_").slice(0, 60)}.docx`;
    a.click();
    URL.revokeObjectURL(url);
    showToast("Archivo Word (.docx) forense descargado");
  });
}
