// Panel de Auditoría de Lectura 100%, Cobertura y Control del Motor de Ingesta/Vectores
import { apiGet, apiPost, esc, fmtNum, showToast } from "./api.js";

let pollTimer = null;

export async function loadAuditDashboard() {
  try {
    const a = await apiGet("/api/audit");
    const t = a.totals || {};
    const sc = a.status_counts || {};
    const hw = a.hardware_live || {};
    const done = sc.done || 0;
    const pending = sc.pending || 0;
    const uniqueTotal = done + pending + (sc.error || 0);
    const total = t.total_files || 0;
    const totalGB = ((t.total_bytes || 0) / 1073741824).toFixed(2);
    const needsOcr = t.pages_needs_ocr || 0;

    document.getElementById("audit-kpis").innerHTML = `
      <div class="kpi-card">
        <div class="kpi-label">Archivos Únicos Leídos</div>
        <div class="kpi-val">${fmtNum(done)} / ${fmtNum(uniqueTotal)}</div>
        <div class="kpi-sub">${totalGB} GB · Pendientes: ${fmtNum(pending)} · Duplicados omitidos: ${fmtNum(sc.duplicate || 0)}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Páginas Totales / OCR</div>
        <div class="kpi-val">${fmtNum(t.total_pages || 0)}</div>
        <div class="kpi-sub">Nativo: ${fmtNum(t.pages_text || 0)} · OCR hecho: ${fmtNum(t.pages_ocr || 0)} · OCR pendiente: <strong>${fmtNum(needsOcr)}</strong></div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Palabras / Caracteres</div>
        <div class="kpi-val">${fmtNum(t.total_words || 0)}</div>
        <div class="kpi-sub">${fmtNum(t.total_chars || 0)} letras exactas indexadas</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Estado 100% / Semántica</div>
        <div class="kpi-val">${pending === 0 && needsOcr === 0 && done > 0 ? "100%" : `${Math.round((done / Math.max(uniqueTotal, 1)) * 100)}%`}</div>
        <div class="kpi-sub">Conf. OCR: ${t.global_ocr_conf != null ? `${t.global_ocr_conf}%` : "N/A"} · Vectores IA: ${fmtNum(a.semantic_chunks || 0)}</div>
      </div>
    `;

    const fBody = document.querySelector("#audit-folders-table tbody");
    if (a.by_folder && a.by_folder.length) {
      fBody.innerHTML = a.by_folder
        .map(
          (f) => `
        <tr>
          <td><strong>${esc(f.folder_label)}</strong></td>
          <td>${fmtNum(f.files)}</td>
          <td>${fmtNum(f.done)}</td>
          <td>${fmtNum(f.pages)}</td>
          <td>${fmtNum(f.ocr_pages)}</td>
          <td>${fmtNum(f.duplicates)}</td>
          <td>${f.errors > 0 ? `<span class="pill pill-red">${f.errors}</span>` : "0"}</td>
          <td>${f.size_gb}</td>
        </tr>
      `
        )
        .join("");
    } else {
      fBody.innerHTML = `<tr><td colspan="8" class="muted">Todavía no se ejecutó la ingesta. Hacé clic en <strong>▶ Escanear / Ingestar (Full + OCR)</strong> o corré <code>02_INGESTAR_BIBLIOTECA.bat</code>.</td></tr>`;
    }

    const eBody = document.querySelector("#audit-errors-table tbody");
    if (a.errors && a.errors.length) {
      eBody.innerHTML = a.errors
        .map(
          (e) => `
        <tr>
          <td><code>${esc(e.file_name)}</code></td>
          <td>${esc(e.folder_label)}</td>
          <td style="color:#fb7185;">${esc(e.error_message)}</td>
        </tr>
      `
        )
        .join("");
    } else {
      eBody.innerHTML = `<tr><td colspan="3" class="muted">0 errores registrados hasta el momento.</td></tr>`;
    }

    const job = a.background_job || {};
    document.getElementById("audit-hw-box").innerHTML = `
      <span><strong>CPU:</strong> ${hw.cpu_percent ?? 0}% (${hw.cpu_cores} núcleos / ${hw.cpu_threads} hilos)</span>
      <span><strong>RAM:</strong> ${hw.ram_used_percent ?? 0}% de ${hw.ram_total_gb ?? "?"} GB</span>
      <span><strong>Estado Motor:</strong> ${job.running ? `<span class="pill pill-gold">⚙ EJECUTANDO ${esc(job.kind)} (PID ${job.pid})</span>` : `<span class="pill pill-green">En espera</span>`}</span>
    `;

    const logRes = await apiGet("/api/audit/log");
    if (logRes.lines && logRes.lines.length) {
      const box = document.getElementById("audit-log-box");
      box.textContent = logRes.lines.join("\n");
      box.scrollTop = box.scrollHeight;
    }

    // Auto-poll every 5s while background ingestion/vector job is running
    clearTimeout(pollTimer);
    if (job.running) {
      pollTimer = setTimeout(() => {
        if (document.getElementById("view-audit").classList.contains("active")) {
          loadAuditDashboard();
        }
      }, 5000);
    }
  } catch {}
}

export function initAuditModule() {
  document.getElementById("btn-refresh-audit").addEventListener("click", loadAuditDashboard);

  document.getElementById("btn-launch-ingest").addEventListener("click", async () => {
    if (!confirm("Esto iniciará la lectura exhaustiva letra por letra (incluyendo OCR para PDFs escaneados y archivos .rar/.zip) en segundo plano. Puede demorar varias horas y es 100% resumible. ¿Iniciar?")) {
      return;
    }
    try {
      await apiPost("/api/audit/start-ingestion", {
        ocr_enabled: true,
        retry_errors: false,
        filter_revisar: false,
        build_vectors: true,
      });
      showToast("🚀 Ingesta exhaustiva iniciada en segundo plano");
      setTimeout(loadAuditDashboard, 1200);
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("btn-launch-vectors").addEventListener("click", async () => {
    try {
      await apiPost("/api/audit/build-vectors", {});
      showToast("🧠 Construcción de Índice Semántico IA iniciada");
      setTimeout(loadAuditDashboard, 1200);
    } catch (err) {
      showToast(err.message);
    }
  });
}
