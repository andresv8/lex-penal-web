"""Rutas API v2 de LEX PENAL AR:
- Códigos artículo por artículo + cruce con biblioteca
- Bóveda de PDFs por Causa (upload, OCR, línea de tiempo, auditoría de nulidades, búsqueda aislada)
- Calculadoras Penales Pro (Calendario Judicial, Prescripción cadena art. 67, Ejecución Penal, Escala Penal, .ics)
- Verificador 'Abogado del Diablo' + Cuaderno de Audiencia Oral
- Perfil del Abogado, Backup .zip, Paleta Ctrl+K, Autodetección Ollama y Chat Streaming SSE
"""
from __future__ import annotations

import asyncio
import json
import mimetypes
import urllib.parse
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel

from .brief_auditor import audit_legal_brief, build_hearing_notebook, export_study_backup_zip
from .calculators import (
    calculate_deadline,
    calculate_execution_penal,
    calculate_penal_scale,
    calculate_prescription,
    calculate_preventive_detention,
    generate_ics_calendar,
    load_custom_holidays,
    save_custom_holidays,
)
from .case_vault import (
    _extract_timeline_from_pages,
    _scan_nullity_flags,
    delete_case_vault_file,
    get_case_vault_overview,
    ingest_case_vault_file,
    search_within_case_vault,
)
from .chat_engine import process_chat_message
from .extractors import extract_file_pages
from .codes_service import (
    get_article_with_library_crossref,
    list_available_codes,
    parse_article_shortcut,
    search_codes,
)
from .config import PROJECT_ROOT
from .corpus_hygiene import run_corpus_hygiene
from .database import db_session, deserialize_case_row, utc_now
from .real_cases_db import REAL_LEADING_CASES
from .semantic_index import hybrid_search


class DeadlineV2Req(BaseModel):
    start_date: str
    days: int = 5
    mode: str = "habiles"
    jurisdiction: str = "PBA"
    exclude_feria: bool = True
    habilitacion_feria: bool = False


class PrescriptionV2Req(BaseModel):
    fecha_inicio: str
    escala_max_meses: int = 72
    pena_perpetua: bool = False
    ultimo_acto_interruptivo: str | None = None
    acto_descripcion: str = ""
    actos_interruptivos: list[dict[str, str]] | None = None
    suspension_meses: int = 0
    es_tentativa: bool = False
    delito_contra_menor_ley_27206: bool = False


class ExecutionPenalReq(BaseModel):
    fecha_detencion: str
    pena_anios: int = 3
    pena_meses: int = 0
    pena_dias: int = 0
    dias_pp_previos: int = 0
    estimulo_educativo_meses: int = 0
    jurisdiction: str = "NACIONAL"
    delito_excluido: bool = False
    reincidente: bool = False


class PenalScaleReq(BaseModel):
    min_meses: int = 12
    max_meses: int = 72
    tentativa: bool = False
    participacion_secundaria: bool = False
    concurso_real_delitos: list[dict[str, Any]] | None = None
    antecedentes_condenatorios: bool = False
    jurisdiction: str = "PBA"


class HolidaysReq(BaseModel):
    extra_non_working_dates: list[str] = []
    notes: str = ""


class ExportIcsReq(BaseModel):
    events: list[dict[str, str]]
    calendar_name: str = "LEX PENAL AR - Vencimientos"


class BriefAuditReq(BaseModel):
    title: str = ""
    body_text: str = ""
    jurisdiction: str = "PBA"
    case_id: int | None = None


class LawyerProfileReq(BaseModel):
    full_name: str = ""
    matricula: str = ""
    cuit: str = ""
    domicilio_constituido: str = ""
    domicilio_electronico: str = ""
    estudio: str = ""
    default_jurisdiction: str = "PBA"
    phone: str = ""
    email: str = ""


class ChatStreamReq(BaseModel):
    message: str
    case_id: int | None = None


def register_v2_routes(app: FastAPI) -> None:
    # =========================================================================
    # 1. CÓDIGOS ARTÍCULO POR ARTÍCULO + CRUCE CON BIBLIOTECA
    # =========================================================================
    @app.get("/api/codes")
    def api_list_codes() -> dict[str, Any]:
        return {"codes": list_available_codes()}

    @app.get("/api/codes/search")
    def api_search_codes(
        q: str = Query(default=""),
        code_id: str = Query(default="ALL"),
        limit: int = Query(default=25, ge=1, le=80),
    ) -> dict[str, Any]:
        return search_codes(query=q, code_id=code_id, limit=limit)

    @app.get("/api/codes/{code_id}/article/{article_num}")
    def api_get_code_article(code_id: str, article_num: str, limit: int = Query(default=10, ge=1, le=30)) -> dict[str, Any]:
        res = get_article_with_library_crossref(code_id=code_id.upper(), article_num=article_num, limit=limit)
        if not res:
            raise HTTPException(status_code=404, detail=f"Artículo {article_num} no encontrado en {code_id}")
        return res

    # =========================================================================
    # 2. BÓVEDA DE DOCUMENTOS POR CAUSA (HARVEY VAULT LOCAL)
    # =========================================================================
    @app.get("/api/cases/{case_id}/vault")
    def api_case_vault(case_id: int) -> dict[str, Any]:
        return get_case_vault_overview(case_id)

    @app.post("/api/cases/{case_id}/vault/upload")
    async def api_case_vault_upload(
        case_id: int,
        file: UploadFile = File(...),
        doc_type: str = Form(default="expediente"),
    ) -> dict[str, Any]:
        raw = await file.read()
        if not raw:
            raise HTTPException(status_code=400, detail="Archivo vacío.")
        if len(raw) > 80 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="El archivo supera el límite de 80 MB.")
        return await asyncio.to_thread(
            ingest_case_vault_file,
            case_id,
            file.filename or "documento.pdf",
            raw,
            doc_type,
        )

    @app.get("/api/cases/{case_id}/vault/search")
    def api_case_vault_search(case_id: int, q: str = Query(default="")) -> dict[str, Any]:
        hits = search_within_case_vault(case_id, q)
        return {"case_id": case_id, "query": q, "total": len(hits), "hits": hits}

    @app.api_route("/api/cases/{case_id}/vault/{vault_doc_id}/file", methods=["GET", "HEAD"])
    def api_case_vault_file(case_id: int, vault_doc_id: int) -> FileResponse:
        with db_session() as conn:
            row = conn.execute(
                "SELECT file_path, file_name FROM case_documents WHERE id = ? AND case_id = ?",
                (vault_doc_id, case_id),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Documento de causa no encontrado")
        fpath = (PROJECT_ROOT / row["file_path"]).resolve()
        if not fpath.exists():
            raise HTTPException(status_code=404, detail="Archivo no disponible en disco")
        media_type, _ = mimetypes.guess_type(str(fpath))
        encoded = urllib.parse.quote(row["file_name"])
        return FileResponse(
            path=str(fpath),
            media_type=media_type or "application/octet-stream",
            headers={
                "Content-Disposition": f"inline; filename*=UTF-8''{encoded}",
                "Accept-Ranges": "bytes",
            },
        )

    @app.delete("/api/cases/{case_id}/vault/{vault_doc_id}")
    def api_case_vault_delete(case_id: int, vault_doc_id: int) -> dict[str, Any]:
        ok = delete_case_vault_file(case_id, vault_doc_id)
        if not ok:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        return {"deleted": True}

    # =========================================================================
    # 3. CALCULADORAS PENALES PRO + CALENDARIO .ICS
    # =========================================================================
    @app.post("/api/calc/deadline_v2")
    def api_calc_deadline_v2(req: DeadlineV2Req) -> dict[str, Any]:
        return calculate_deadline(
            start_date_str=req.start_date,
            days=req.days,
            mode=req.mode,
            jurisdiction=req.jurisdiction,
            exclude_feria=req.exclude_feria,
            habilitacion_feria=req.habilitacion_feria,
        )

    @app.post("/api/calc/prescription_v2")
    def api_calc_prescription_v2(req: PrescriptionV2Req) -> dict[str, Any]:
        return calculate_prescription(
            fecha_inicio_str=req.fecha_inicio,
            escala_max_meses=req.escala_max_meses,
            pena_perpetua=req.pena_perpetua,
            ultimo_acto_interruptivo_str=req.ultimo_acto_interruptivo,
            acto_descripcion=req.acto_descripcion,
            actos_interruptivos=req.actos_interruptivos,
            suspension_meses=req.suspension_meses,
            es_tentativa=req.es_tentativa,
            delito_contra_menor_ley_27206=req.delito_contra_menor_ley_27206,
        )

    @app.post("/api/calc/execution")
    def api_calc_execution(req: ExecutionPenalReq) -> dict[str, Any]:
        return calculate_execution_penal(
            fecha_detencion_str=req.fecha_detencion,
            pena_anios=req.pena_anios,
            pena_meses=req.pena_meses,
            pena_dias=req.pena_dias,
            dias_pp_previos=req.dias_pp_previos,
            estimulo_educativo_meses=req.estimulo_educativo_meses,
            jurisdiction=req.jurisdiction,
            delito_excluido=req.delito_excluido,
            reincidente=req.reincidente,
        )

    @app.post("/api/calc/scale")
    def api_calc_scale(req: PenalScaleReq) -> dict[str, Any]:
        return calculate_penal_scale(
            min_meses=req.min_meses,
            max_meses=req.max_meses,
            tentativa=req.tentativa,
            participacion_secundaria=req.participacion_secundaria,
            concurso_real_delitos=req.concurso_real_delitos,
            antecedentes_condenatorios=req.antecedentes_condenatorios,
            jurisdiction=req.jurisdiction,
        )

    @app.get("/api/calc/holidays")
    def api_get_holidays() -> dict[str, Any]:
        return load_custom_holidays()

    @app.post("/api/calc/holidays")
    def api_save_holidays(req: HolidaysReq) -> dict[str, Any]:
        return save_custom_holidays(req.extra_non_working_dates, req.notes)

    @app.post("/api/calc/export_ics")
    def api_export_ics(req: ExportIcsReq) -> Response:
        ics = generate_ics_calendar(req.events, req.calendar_name)
        return Response(
            content=ics.encode("utf-8"),
            media_type="text/calendar; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="LEX_PENAL_AR_vencimientos.ics"'},
        )

    @app.get("/api/cases/{case_id}/export_ics")
    def api_case_export_ics(case_id: int) -> Response:
        with db_session() as conn:
            row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Causa no encontrada")
        c = deserialize_case_row(row)
        events: list[dict[str, str]] = []
        if c.get("detenido") and c.get("fecha_detencion"):
            pp = calculate_preventive_detention(c["fecha_detencion"], c["jurisdiction"])
            if pp.get("limit_date"):
                events.append(
                    {
                        "date": pp["limit_date"],
                        "summary": f"[PP TOPE] {c['caratula']}",
                        "description": f"Vencimiento tope Prisión Preventiva ({c['jurisdiction']}). {pp.get('status', '')}",
                    }
                )
        if c.get("fecha_hecho"):
            pr = calculate_prescription(c["fecha_hecho"], c.get("escala_max_meses", 72))
            if pr.get("expiry_date"):
                events.append(
                    {
                        "date": pr["expiry_date"],
                        "summary": f"[PRESCRIPCIÓN] {c['caratula']}",
                        "description": f"Fecha estimada de prescripción acción penal ({pr.get('rule_used', '')}).",
                    }
                )
        for p in c.get("plazos", []):
            if isinstance(p, dict) and p.get("due_date"):
                events.append(
                    {
                        "date": p["due_date"],
                        "summary": f"[PLAZO] {p.get('label', 'Vencimiento')} — {c['caratula']}",
                        "description": p.get("notes", ""),
                    }
                )
        ics = generate_ics_calendar(events, f"LEX PENAL AR - {c['caratula']}")
        return Response(
            content=ics.encode("utf-8"),
            media_type="text/calendar; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="causa_{case_id}_vencimientos.ics"'},
        )

    # =========================================================================
    # 4. VERIFICADOR 'ABOGADO DEL DIABLO' & CUADERNO DE AUDIENCIA ORAL
    # =========================================================================
    @app.post("/api/drafter/audit")
    def api_audit_brief(req: BriefAuditReq) -> dict[str, Any]:
        return audit_legal_brief(
            title=req.title,
            body_text=req.body_text,
            jurisdiction=req.jurisdiction,
            case_id=req.case_id,
        )

    @app.get("/api/cases/{case_id}/hearing_notebook")
    def api_hearing_notebook(case_id: int) -> dict[str, Any]:
        nb = build_hearing_notebook(case_id)
        if not nb:
            raise HTTPException(status_code=404, detail="Causa no encontrada")
        return nb

    # =========================================================================
    # 5. PERFIL DEL ABOGADO, BACKUP .ZIP, CTRL+K, OLLAMA LOCAL Y CHAT SSE
    # =========================================================================
    @app.get("/api/profile")
    def api_get_profile() -> dict[str, Any]:
        with db_session() as conn:
            row = conn.execute("SELECT * FROM lawyer_profile WHERE id = 1").fetchone()
        if not row:
            return {
                "full_name": "",
                "matricula": "",
                "cuit": "",
                "domicilio_constituido": "",
                "domicilio_electronico": "",
                "estudio": "",
                "default_jurisdiction": "PBA",
                "phone": "",
                "email": "",
            }
        return dict(row)

    @app.post("/api/profile")
    def api_save_profile(req: LawyerProfileReq) -> dict[str, Any]:
        now = utc_now()
        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO lawyer_profile (
                    id, full_name, matricula, cuit, domicilio_constituido, domicilio_electronico,
                    estudio, default_jurisdiction, phone, email, updated_at
                ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    full_name=excluded.full_name,
                    matricula=excluded.matricula,
                    cuit=excluded.cuit,
                    domicilio_constituido=excluded.domicilio_constituido,
                    domicilio_electronico=excluded.domicilio_electronico,
                    estudio=excluded.estudio,
                    default_jurisdiction=excluded.default_jurisdiction,
                    phone=excluded.phone,
                    email=excluded.email,
                    updated_at=excluded.updated_at
                """,
                (
                    req.full_name.strip(),
                    req.matricula.strip(),
                    req.cuit.strip(),
                    req.domicilio_constituido.strip(),
                    req.domicilio_electronico.strip(),
                    req.estudio.strip(),
                    req.default_jurisdiction.strip() or "PBA",
                    req.phone.strip(),
                    req.email.strip(),
                    now,
                ),
            )
        return {"saved": True, **req.model_dump()}

    @app.get("/api/backup/export")
    def api_export_backup() -> Response:
        data = export_study_backup_zip()
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        return Response(
            content=data,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="LEX_PENAL_AR_backup_{stamp}.zip"'},
        )

    @app.post("/api/corpus/hygiene")
    def api_run_hygiene() -> dict[str, Any]:
        return run_corpus_hygiene()

    @app.get("/api/ollama/models")
    async def api_ollama_models(url: str = Query(default="http://127.0.0.1:11434")) -> dict[str, Any]:
        """Autodetecta modelos locales de Ollama corriendo en 127.0.0.1 (100% offline)."""
        base = url.rstrip("/")
        if not base.startswith(("http://127.0.0.1", "http://localhost")):
            return {"available": False, "models": [], "reason": "Solo se inspecciona Ollama local (127.0.0.1)."}
        try:
            async with httpx.AsyncClient(timeout=1.2) as client:
                r = await client.get(f"{base}/api/tags")
                if r.status_code == 200:
                    models = [m.get("name", "") for m in r.json().get("models", []) if m.get("name")]
                    return {"available": True, "models": models}
        except Exception:
            pass
        return {"available": False, "models": []}

    @app.get("/api/quick_jump")
    def api_quick_jump(q: str = Query(default="")) -> dict[str, Any]:
        """Paleta universal Ctrl+K: devuelve saltos rápidos a artículos, causas, fallos señeros y libros."""
        query = (q or "").strip()
        ql = query.lower()
        items: list[dict[str, Any]] = []

        # 1. Shortcut de artículo exacto (ej. "art 210 cppf")
        sc_code, sc_art = parse_article_shortcut(query)
        if sc_art:
            c_res = search_codes(query=query, code_id=sc_code or "ALL", limit=4)
            for a in c_res.get("results", []):
                items.append(
                    {
                        "kind": "code",
                        "title": f"Art. {a['number']} — {a['code_id']}",
                        "subtitle": a["code_name"] + (f" · {a['heading']}" if a["heading"] else ""),
                        "code_id": a["code_id"],
                        "article_num": a["number"],
                    }
                )

        # 2. Causas activas
        with db_session() as conn:
            if query:
                crows = conn.execute(
                    "SELECT id, caratula, jurisdiction, delito, detenido FROM cases WHERE LOWER(caratula) LIKE ? OR LOWER(delito) LIKE ? ORDER BY updated_at DESC LIMIT 4",
                    (f"%{ql}%", f"%{ql}%"),
                ).fetchall()
            else:
                crows = conn.execute(
                    "SELECT id, caratula, jurisdiction, delito, detenido FROM cases ORDER BY updated_at DESC LIMIT 4"
                ).fetchall()
            for r in crows:
                items.append(
                    {
                        "kind": "case",
                        "title": r["caratula"],
                        "subtitle": f"Causa {r['jurisdiction']} · {r['delito'] or 'Expediente'}" + (" · DETENIDO" if r["detenido"] else ""),
                        "case_id": r["id"],
                    }
                )

        # 3. Fallos señeros
        lc_iter = REAL_LEADING_CASES.values() if isinstance(REAL_LEADING_CASES, dict) else REAL_LEADING_CASES
        for lc in lc_iter:
            blob = f"{lc['name']} {lc.get('topic', '')} {lc.get('summary', '')}".lower()
            if not query or ql in blob:
                items.append(
                    {
                        "kind": "precedent",
                        "title": lc["name"],
                        "subtitle": f"{lc.get('court', '')} ({lc.get('year', '')}) · {lc.get('topic', '')}",
                        "query": lc["name"].split("(")[0].strip(),
                    }
                )
                if len([x for x in items if x["kind"] == "precedent"]) >= 4:
                    break

        # 4. Libros / Fallos de la biblioteca (FTS rápido)
        if len(query) >= 3:
            s_res = hybrid_search(query=query, mode="lexical", limit=5)
            for h in s_res.get("results", []):
                items.append(
                    {
                        "kind": "document",
                        "title": h["title"],
                        "subtitle": f"{h['folder_label']} · Pág. {h['page_number']}",
                        "document_id": h["document_id"],
                        "page_number": h["page_number"],
                    }
                )

        return {"query": query, "items": items[:18]}

    @app.post("/api/chat/stream")
    async def api_chat_stream(req: ChatStreamReq) -> StreamingResponse:
        """Streaming SSE con transparencia en vivo de los pasos jurídicos y entrega final del chat."""
        async def _gen():
            def _sse(event: str, payload: dict[str, Any]) -> str:
                return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

            yield _sse("status", {"step": "Analizando encuadre procesal, jurisdicción y hechos del caso…"})
            await asyncio.sleep(0.05)
            yield _sse("status", {"step": "Buscando en tu biblioteca penal, códigos vigentes y fallos cosechados…"})
            try:
                result = await process_chat_message(req.message, case_id=req.case_id)
                yield _sse("status", {"step": "Verificando citas exactas de página y jurisprudencia…"})
                await asyncio.sleep(0.03)
                yield _sse("done", result)
            except Exception as exc:
                yield _sse("error", {"detail": str(exc)})

        return StreamingResponse(
            _gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/chat/analyze_pdf")
    async def api_chat_analyze_pdf(
        file: UploadFile = File(...),
        prompt: str = Form(default=""),
        case_id: int | None = Form(default=None),
    ) -> dict[str, Any]:
        """Permite adjuntar un PDF/DOCX/TXT directo en el Chat: extrae texto+OCR, audita nulidades y cruza con la biblioteca."""
        import tempfile

        raw = await file.read()
        if not raw:
            raise HTTPException(status_code=400, detail="Archivo vacío.")
        if len(raw) > 80 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Archivo demasiado grande (máx. 80 MB).")

        fname = file.filename or "expediente.pdf"
        vault_url = None
        if case_id:
            v_res = await asyncio.to_thread(ingest_case_vault_file, case_id, fname, raw, "expediente")
            timeline = v_res.get("timeline", [])
            flags = v_res.get("nullity_flags", [])
            total_pages = v_res.get("total_pages", 0)
            ocr_pages = v_res.get("pages_ocr", 0)
            vault_url = f"/api/cases/{case_id}/vault/{v_res['id']}/file"
        else:
            # Save in data/chat_uploads/ so user can open it in Big PDF Viewer too!
            chat_up_dir = PROJECT_ROOT / "data" / "chat_uploads"
            chat_up_dir.mkdir(parents=True, exist_ok=True)
            safe_fn = f"{int(datetime.now().timestamp())}_{fname.replace('/', '_').replace('\\', '_')}"
            dest = chat_up_dir / safe_fn
            dest.write_bytes(raw)
            pages = await asyncio.to_thread(extract_file_pages, dest, True, 150, 40)
            compact = [
                {"page_number": p.get("page_number", i + 1), "text": p.get("text", ""), "method": p.get("method", "text")}
                for i, p in enumerate(pages)
            ]
            timeline = _extract_timeline_from_pages(compact, fname)
            flags = _scan_nullity_flags(compact, fname)
            total_pages = len(pages)
            ocr_pages = sum(1 for p in pages if p.get("method") == "ocr")
            vault_url = f"/api/chat/uploads/{urllib.parse.quote(safe_fn)}"

        # Search library for matching doctrine/jurisprudence
        if flags:
            search_q = " ".join(f["search_query"] for f in flags[:2])
        elif prompt.strip():
            search_q = prompt.strip()
        else:
            search_q = "nulidad procedimiento penal prueba garantias"
        lib_hits = hybrid_search(query=search_q, mode="hybrid", limit=5)["results"]

        lines: list[str] = [
            f"### Análisis completo de **{fname}**",
            f"Leí **{total_pages} página(s)** ({ocr_pages} con reconocimiento óptico local) de forma 100% privada en tu equipo.",
        ]
        if prompt.strip():
            lines.append(f"> Consulta indicada: *{prompt.strip()}*")

        if flags:
            lines.append(f"\n### Posibles vicios procesales o nulidades detectados ({len(flags)})")
            for f in flags:
                p_list = ", ".join(str(x) for x in (f.get("pages") or []))
                lines.append(f"- **{f['title']}** *(págs. {p_list})*: {f['planteo']}")
                if f.get("excerpt"):
                    lines.append(f'  > *"{f["excerpt"][:200]}…"*')
        else:
            lines.append("\nNo detecté patrones automáticos de nulidad flagrante en el texto; conviene revisar manualmente fundamentación y plazos.")

        if timeline:
            lines.append(f"\n### Fechas y hitos detectados en el documento ({min(len(timeline), 8)} principales)")
            for ev in timeline[:8]:
                lines.append(f"- **{ev['date_text']}** *(pág. {ev['page_number']})*: {ev['excerpt'][:170]}")

        lines.append("\nDebajo te dejé las fuentes de tu biblioteca penal relacionadas con estos puntos — tocá cualquiera para leer el PDF al lado.")
        reply_text = "\n".join(lines)
        now = utc_now()
        user_text = f"📎 Adjunté **{fname}** ({total_pages} págs.)" + (f" — {prompt.strip()}" if prompt.strip() else " para análisis integral de nulidades y doctrina.")
        meta = {
            "sources": lib_hits,
            "uploaded_pdf_url": vault_url,
            "uploaded_pdf_name": fname,
            "actions": [
                {"type": "open_direct_pdf", "label": f"Abrir {fname[:32]} en Visor Grande", "url": vault_url, "title": fname},
                {"type": "switch_view", "view": "drafter", "label": "Pasar al Taller de Escritos"},
            ],
            "llm_provider": "offline",
        }
        with db_session() as conn:
            u_cur = conn.execute(
                "INSERT INTO chat_messages (role, content, metadata_json, created_at) VALUES ('user', ?, '{}', ?)",
                (user_text, now),
            )
            a_cur = conn.execute(
                "INSERT INTO chat_messages (role, content, metadata_json, created_at) VALUES ('assistant', ?, ?, ?)",
                (reply_text, json.dumps(meta, ensure_ascii=False), now),
            )
            uid, aid = u_cur.lastrowid, a_cur.lastrowid

        return {
            "user_message": {"id": uid, "role": "user", "content": user_text, "metadata": {}, "created_at": now},
            "assistant_message": {"id": aid, "role": "assistant", "content": reply_text, "metadata": meta, "created_at": now},
        }

    @app.api_route("/api/chat/uploads/{filename:path}", methods=["GET", "HEAD"])
    def api_get_chat_upload(filename: str) -> FileResponse:
        base_dir = (PROJECT_ROOT / "data" / "chat_uploads").resolve()
        fpath = (base_dir / Path(filename).name).resolve()
        if not fpath.exists() or base_dir not in fpath.parents:
            raise HTTPException(status_code=404, detail="Archivo no encontrado")
        media_type, _ = mimetypes.guess_type(str(fpath))
        encoded = urllib.parse.quote(fpath.name)
        return FileResponse(
            path=str(fpath),
            media_type=media_type or "application/octet-stream",
            headers={"Content-Disposition": f"inline; filename*=UTF-8''{encoded}", "Accept-Ranges": "bytes"},
        )
