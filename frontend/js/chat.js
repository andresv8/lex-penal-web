// Módulo de Consulta Editorial v3 (Estilo Claude + Split PDF + Adjuntar PDF directo + SSE + Voz)
import { addCitationToTray, apiDelete, apiGet, apiPost, esc, showToast, state } from "./api.js";
import { openDirectPdfUrl, openDocumentViewer, openSidePreview } from "./search.js";

let _heroTemplateHtml = "";
let _attachedFile = null;

function renderMarkdownLite(raw) {
  const safe = esc(raw || "");
  let html = safe.replace(/```(?:text)?\n([\s\S]*?)```/g, (_, code) => `<pre class="chat-code-block">${code}</pre>`);
  html = html.replace(/^### (.+)$/gm, "<h3>$1</h3>");
  html = html.replace(/^&gt; (.+)$/gm, "<blockquote>$1</blockquote>");
  html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/\*([^*\n]+)\*/g, "<em>$1</em>");
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  html = html.replace(/^- (.+)$/gm, "<li>$1</li>");
  html = html.replace(/(<li>[\s\S]*?<\/li>)(?=\n(?!<li>)|$)/g, "<ul>$1</ul>");
  html = html.replace(/\n{2,}/g, "<br><br>").replace(/\n/g, "<br>");
  html = html.replace(/<br>(<\/?(?:h3|ul|li|pre|blockquote)>)/g, "$1").replace(/(<\/(?:h3|ul|pre|blockquote)>)<br>/g, "$1");
  return html;
}

function renderMessageBubble(msg) {
  const isUser = msg.role === "user";
  const meta = msg.metadata || {};
  const sources = meta.sources || [];
  const actions = meta.actions || [];
  const timeStr = (msg.created_at || "").slice(11, 16);

  let extras = "";

  if (!isUser && actions.length) {
    extras += `
      <div class="chat-actions-row">
        ${actions
          .map((a, idx) => {
            const payload = esc(JSON.stringify(a));
            const cls = a.type === "export_docx" || a.type === "open_direct_pdf" ? "btn-primary" : "";
            return `<button type="button" class="btn btn-sm ${cls} chat-action-btn" data-action='${payload}' data-idx="${idx}">${esc(a.label)}</button>`;
          })
          .join("")}
      </div>
    `;
  }

  if (!isUser && sources.length) {
    extras += `
      <div class="chat-sources-wrap">
        <div class="chat-sources-title">Fuentes consultadas (${sources.length})</div>
        <div class="chat-sources-grid">
          ${sources
            .map(
              (s) => `
            <div class="chat-source-card">
              <div class="chat-source-head">
                <strong class="chat-source-link" data-doc="${s.document_id}" data-page="${s.page_number}" data-snippet="${esc((s.snippet || '').slice(0, 60))}">${esc(s.title)}</strong>
                <span class="pill pill-blue">p. ${s.page_number}</span>
              </div>
              <div class="chat-source-snippet">"${esc((s.snippet || "").slice(0, 170))}"</div>
              <div class="chat-source-btns">
                <button type="button" class="btn btn-sm btn-primary chat-open-side" data-doc="${s.document_id}" data-page="${s.page_number}" data-snippet="${esc((s.snippet || '').slice(0, 60))}">Ver al lado</button>
                <button type="button" class="btn btn-sm btn-ghost chat-open-pdf" data-doc="${s.document_id}" data-page="${s.page_number}">PDF completo</button>
                <button type="button" class="btn btn-sm btn-gold chat-cite-btn"
                  data-title="${esc(s.title)}"
                  data-page="${s.page_number}"
                  data-path="${esc(s.file_path || "")}"
                  data-excerpt="${esc(s.snippet || "")}">Citar</button>
              </div>
            </div>
          `
            )
            .join("")}
        </div>
      </div>
    `;
  }

  return `
    <div class="chat-row ${isUser ? "chat-row-user" : "chat-row-assistant"}">
      <div class="chat-avatar" aria-hidden="true">LP</div>
      <div class="chat-bubble">
        ${
          !isUser
            ? `<div class="chat-bubble-meta">
                <strong>Lex Penal</strong>
                ${meta.llm_provider && meta.llm_provider !== "offline" ? `<span class="pill">${esc(meta.llm_provider)}</span>` : ""}
                <span>${esc(timeStr)}</span>
              </div>`
            : ""
        }
        <div class="chat-bubble-body">${isUser ? esc(msg.content).replace(/\n/g, "<br>") : renderMarkdownLite(msg.content)}</div>
        ${extras}
      </div>
    </div>
  `;
}

function wireMessageInteractions(container) {
  container.querySelectorAll(".chat-open-side, .chat-source-link").forEach((el) => {
    el.addEventListener("click", () => {
      openSidePreview(Number(el.dataset.doc), Number(el.dataset.page), el.dataset.snippet || "");
    });
  });

  container.querySelectorAll(".chat-open-pdf").forEach((el) => {
    el.addEventListener("click", () => {
      openDocumentViewer(Number(el.dataset.doc), Number(el.dataset.page));
    });
  });

  container.querySelectorAll(".chat-cite-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      addCitationToTray({
        title: btn.dataset.title,
        page_number: Number(btn.dataset.page),
        file_path: btn.dataset.path,
        excerpt: btn.dataset.excerpt,
      });
    });
  });

  container.querySelectorAll(".chat-action-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      let action = {};
      try {
        action = JSON.parse(btn.dataset.action || "{}");
      } catch {
        return;
      }
      if (action.type === "open_direct_pdf" && action.url) {
        openDirectPdfUrl(action.url, action.title || "Expediente PDF", 1);
      } else if (action.type === "switch_view") {
        window.switchAppView(action.view);
      } else if (action.type === "open_case") {
        state.activeCaseId = action.case_id;
        window.switchAppView("cases");
      } else if (action.type === "open_map") {
        if (action.jurisdiction) state.currentJurisdiction = action.jurisdiction;
        window.switchAppView("map");
      } else if (action.type === "open_draft") {
        window.switchAppView("drafter");
        setTimeout(async () => {
          try {
            const data = await apiGet("/api/drafts");
            const found = (data.drafts || []).find((d) => d.id === Number(action.draft_id));
            if (found) {
              document.getElementById("draft-title").value = found.title;
              document.getElementById("draft-jur").value = found.jurisdiction || "PBA";
              document.getElementById("draft-body").value = found.body_text || "";
              showToast("Borrador cargado en Escritos");
            }
          } catch {}
        }, 200);
      } else if (action.type === "export_docx") {
        try {
          const data = await apiGet("/api/drafts");
          const found = (data.drafts || []).find((d) => d.id === Number(action.draft_id));
          if (!found) {
            showToast("No se encontró el borrador guardado");
            return;
          }
          let cites = [];
          try { cites = JSON.parse(found.citations_json || "[]"); } catch {}
          const res = await fetch("/api/drafts/export-docx", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ title: found.title, body_text: found.body_text, case_id: found.case_id || null, citations: cites }),
          });
          if (!res.ok) throw new Error("Error exportando .docx");
          const blob = await res.blob();
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `${found.title.replace(/[^\w\s-]/g, "").slice(0, 60)}.docx`;
          document.body.appendChild(a);
          a.click();
          a.remove();
          URL.revokeObjectURL(url);
          showToast("Escrito exportado a Word (.docx)");
        } catch (err) {
          showToast(`Error: ${err.message}`);
        }
      } else if (action.type === "prompt" && action.text) {
        await sendChatPrompt(action.text);
      }
    });
  });
}

function wirePlaybookCards(root) {
  root.querySelectorAll(".playbook-card").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (btn.id === "playbook-attach-pdf") {
        document.getElementById("chat-file-input")?.click();
        return;
      }
      if (btn.dataset.actionView) {
        window.switchAppView(btn.dataset.actionView);
        if (btn.dataset.subtab) window.switchSubTab?.(btn.dataset.actionView, btn.dataset.subtab);
        return;
      }
      if (btn.dataset.prompt) sendChatPrompt(btn.dataset.prompt);
    });
  });
}

export function syncChatCaseSelector() {
  const sel = document.getElementById("chat-case-select");
  if (!sel) return;
  const prev = sel.value;
  sel.innerHTML = `<option value="">Sin causa vinculada</option>`;
  for (const c of state.cases || []) {
    const opt = document.createElement("option");
    opt.value = String(c.id);
    opt.textContent = `${c.caratula} (${c.jurisdiction})`;
    sel.appendChild(opt);
  }
  if (prev && [...sel.options].some((o) => o.value === prev)) sel.value = prev;
}

function updateProviderBadge(settings) {
  const badge = document.getElementById("chat-provider-badge");
  if (!badge) return;
  const map = { offline: "Local", gemini: "Gemini", openai: "OpenAI", ollama: "Ollama local" };
  badge.textContent = map[settings?.provider || "offline"] || "Local";
}

export async function loadChatHistory() {
  syncChatCaseSelector();
  const box = document.getElementById("chat-messages");
  if (!box) return;
  if (!_heroTemplateHtml) {
    const hero = document.getElementById("chat-hero-welcome");
    if (hero) _heroTemplateHtml = hero.outerHTML;
  }
  try {
    const data = await apiGet("/api/chat/history");
    updateProviderBadge(data.settings);
    const msgs = data.messages || [];
    if (!msgs.length) {
      if (_heroTemplateHtml) {
        box.innerHTML = _heroTemplateHtml;
        wirePlaybookCards(box);
      }
      return;
    }
    box.innerHTML = msgs.map(renderMessageBubble).join("");
    wireMessageInteractions(box);
    box.scrollTop = box.scrollHeight;
  } catch (err) {
    box.innerHTML = `<p class="muted">Error cargando historial: ${esc(err.message)}</p>`;
  }
}

function clearAttachedFile() {
  _attachedFile = null;
  const inp = document.getElementById("chat-file-input");
  if (inp) inp.value = "";
  document.getElementById("chat-attached-file-pill")?.classList.add("hidden");
}

export async function sendChatPrompt(textOverride = null) {
  const input = document.getElementById("chat-input");
  const msg = (textOverride !== null ? textOverride : input.value).trim();
  const attached = textOverride === null ? _attachedFile : null;
  if (!msg && !attached) return;

  if (textOverride === null) input.value = "";
  const box = document.getElementById("chat-messages");
  const sendBtn = document.getElementById("btn-chat-send");
  const caseVal = document.getElementById("chat-case-select")?.value;
  const caseId = caseVal ? Number(caseVal) : null;

  box.querySelector(".chat-hero")?.remove();

  const userDisplay = attached ? `Adjunto: ${attached.name}${msg ? ` — ${msg}` : ""}` : msg;
  const tempUserHtml = renderMessageBubble({ role: "user", content: userDisplay, created_at: new Date().toISOString() });
  const typingId = `typing-${Date.now()}`;
  box.insertAdjacentHTML(
    "beforeend",
    tempUserHtml +
      `<div class="chat-row chat-row-assistant" id="${typingId}"><div class="chat-avatar">LP</div><div class="chat-bubble"><div class="muted sse-pulse">${
        attached ? `Analizando ${esc(attached.name)} (extracción de texto, nulidades y cruce con biblioteca)…` : "Consultando normativa y biblioteca penal…"
      }</div></div></div>`
  );
  box.scrollTop = box.scrollHeight;
  sendBtn.disabled = true;

  try {
    let res = null;
    if (attached) {
      const fd = new FormData();
      fd.append("file", attached);
      fd.append("prompt", msg);
      if (caseId) fd.append("case_id", String(caseId));
      clearAttachedFile();
      const r = await fetch("/api/chat/analyze_pdf", { method: "POST", body: fd });
      if (r.status === 404) {
        throw new Error("Reiniciá ABRIR_LEX_PENAL.bat una vez para activar el análisis directo de PDF en el chat.");
      }
      if (!r.ok) {
        const e = await r.json().catch(() => ({ detail: r.statusText }));
        throw new Error(e.detail || "No se pudo analizar el archivo");
      }
      res = await r.json();
    } else {
      const statusNode = document.querySelector(`#${typingId} .chat-bubble`);
      try {
        const resp = await fetch("/api/chat/stream", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: msg, case_id: caseId }),
        });
        if (resp.ok && resp.body) {
          const reader = resp.body.getReader();
          const decoder = new TextDecoder();
          let buffer = "";
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const frames = buffer.split("\n\n");
            buffer = frames.pop() || "";
            for (const frame of frames) {
              const evMatch = frame.match(/^event:\s*(.+)$/m);
              const dataMatch = frame.match(/^data:\s*(.+)$/m);
              if (!dataMatch) continue;
              const evName = evMatch ? evMatch[1].trim() : "message";
              const payload = JSON.parse(dataMatch[1]);
              if (evName === "status" && statusNode) {
                statusNode.innerHTML = `<div class="muted sse-pulse">${esc(payload.step)}</div>`;
              } else if (evName === "done") {
                res = payload;
              } else if (evName === "error") {
                throw new Error(payload.detail || "Error en streaming");
              }
            }
          }
        }
      } catch {
        res = null;
      }
      if (!res) {
        res = await apiPost("/api/chat/send", { message: msg, case_id: caseId });
      }
    }

    document.getElementById(typingId)?.remove();
    const wrapper = document.createElement("div");
    wrapper.innerHTML = renderMessageBubble(res.assistant_message);
    const node = wrapper.firstElementChild;
    box.appendChild(node);
    wireMessageInteractions(node);
    box.scrollTop = box.scrollHeight;

    if (res.assistant_message?.metadata?.created_case_id) {
      const cdata = await apiGet("/api/cases");
      state.cases = cdata.cases || [];
      syncChatCaseSelector();
      const sel = document.getElementById("chat-case-select");
      if (sel) sel.value = String(res.assistant_message.metadata.created_case_id);
      const b = document.getElementById("badge-cases");
      if (b) b.textContent = String(state.cases.length);
    }
  } catch (err) {
    document.getElementById(typingId)?.remove();
    showToast(`Error: ${err.message}`);
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
}

export function initChatModule() {
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const box = document.getElementById("chat-messages");

  if (box) {
    const hero = document.getElementById("chat-hero-welcome");
    if (hero) _heroTemplateHtml = hero.outerHTML;
    wirePlaybookCards(box);
  }

  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    sendChatPrompt();
  });

  input?.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendChatPrompt();
    }
  });

  // Adjuntar PDF / DOCX directo en el Chat
  document.getElementById("chat-file-input")?.addEventListener("change", (e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    _attachedFile = f;
    const pill = document.getElementById("chat-attached-file-pill");
    const nameEl = document.getElementById("chat-attached-file-name");
    if (nameEl) nameEl.textContent = `${f.name} (${Math.max(1, Math.round(f.size / 1024))} KB)`;
    pill?.classList.remove("hidden");
    input?.focus();
    showToast(`Archivo listo: ${f.name}. Presioná Enviar para analizarlo.`);
  });
  document.getElementById("chat-attached-file-clear")?.addEventListener("click", clearAttachedFile);

  // Dictado por voz nativo (es-AR)
  const voiceBtn = document.getElementById("btn-chat-voice");
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (voiceBtn && SpeechRec) {
    let rec = null;
    let listening = false;
    voiceBtn.addEventListener("click", () => {
      if (listening && rec) { rec.stop(); return; }
      rec = new SpeechRec();
      rec.lang = "es-AR";
      rec.interimResults = false;
      rec.onstart = () => {
        listening = true;
        voiceBtn.classList.add("btn-danger");
        voiceBtn.textContent = "Detener";
        showToast("Escuchando dictado…");
      };
      rec.onresult = (ev) => {
        const transcript = ev.results?.[0]?.[0]?.transcript || "";
        if (transcript && input) {
          input.value = (input.value ? input.value + " " : "") + transcript;
          input.focus();
        }
      };
      rec.onend = () => {
        listening = false;
        voiceBtn.classList.remove("btn-danger");
        voiceBtn.textContent = "Dictar";
      };
      rec.onerror = rec.onend;
      rec.start();
    });
  } else if (voiceBtn) {
    voiceBtn.classList.add("hidden");
  }

  document.getElementById("btn-chat-clear")?.addEventListener("click", async () => {
    await apiDelete("/api/chat/history");
    clearAttachedFile();
    await loadChatHistory();
    showToast("Nueva consulta iniciada");
  });

  const openSettings = async () => {
    try {
      const s = await apiGet("/api/chat/settings");
      document.getElementById("cs-provider").value = s.provider || "offline";
      document.getElementById("cs-model").value = s.model || "gemini-2.5-flash";
      document.getElementById("cs-apikey").value = s.api_key_masked || "";
      document.getElementById("cs-ollama-model").value = s.ollama_model || "llama3.1:8b";
    } catch {}
    const ollamaBox = document.getElementById("cs-ollama-status");
    if (ollamaBox) {
      ollamaBox.textContent = "Verificando Ollama local…";
      try {
        const ol = await apiGet("/api/ollama/models");
        if (ol.available && ol.models?.length) {
          ollamaBox.innerHTML = `Ollama local disponible: ${ol.models.map((m) => `<button type="button" class="pill pill-green cs-pick-ollama" data-m="${esc(m)}" style="cursor:pointer;">${esc(m)}</button>`).join(" ")}`;
          ollamaBox.querySelectorAll(".cs-pick-ollama").forEach((b) => {
            b.addEventListener("click", () => {
              document.getElementById("cs-provider").value = "ollama";
              document.getElementById("cs-ollama-model").value = b.dataset.m;
              showToast(`Modelo seleccionado: ${b.dataset.m}`);
            });
          });
        } else {
          ollamaBox.textContent = "Ollama local no detectado en 127.0.0.1:11434.";
        }
      } catch {
        ollamaBox.textContent = "";
      }
    }
    document.getElementById("chat-settings-modal").classList.remove("hidden");
  };

  document.getElementById("btn-chat-settings")?.addEventListener("click", openSettings);
  document.getElementById("chat-settings-close")?.addEventListener("click", () => document.getElementById("chat-settings-modal").classList.add("hidden"));
  document.getElementById("chat-settings-cancel")?.addEventListener("click", () => document.getElementById("chat-settings-modal").classList.add("hidden"));

  document.getElementById("chat-settings-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const saved = await apiPost("/api/chat/settings", {
        provider: document.getElementById("cs-provider").value,
        model: document.getElementById("cs-model").value.trim(),
        api_key: document.getElementById("cs-apikey").value.trim(),
        ollama_model: document.getElementById("cs-ollama-model").value.trim(),
      });
      updateProviderBadge(saved);
      document.getElementById("chat-settings-modal").classList.add("hidden");
      showToast("Configuración guardada");
    } catch (err) {
      showToast(`Error: ${err.message}`);
    }
  });

  window.sendToChat = (promptText) => {
    window.switchAppView("chat");
    const ta = document.getElementById("chat-input");
    if (ta) {
      ta.value = promptText;
      ta.focus();
    }
  };
}
