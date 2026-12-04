"""Servidor FastAPI principal de LEX PENAL AR."""
from __future__ import annotations

import json
import mimetypes
import re
import subprocess
import sys
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .auth import register_auth
from .v2_routes import register_v2_routes
from .calculators import (
    calculate_deadline,
    calculate_prescription,
    calculate_preventive_detention,
)
from .chat_engine import (
    clear_chat_history,
    get_chat_settings_public,
    list_chat_history,
    process_chat_message,
    save_chat_settings,
)
from .config import FRONTEND_DIR, PROJECT_ROOT, ensure_data_dirs, load_config, resolve_doc_path
from .database import db_session, deserialize_case_row, deserialize_doc_row, init_db, utc_now
from .docx_exporter import export_brief_to_docx
from .online_sources import OFFICIAL_PORTALS, import_official_url_to_local_db, search_saij_live
from .procedural_knowledge import get_jurisdiction_map, get_stage_node, list_jurisdictions_summary
from .real_cases_db import COMPARATIVE_MATRIX, REAL_LEADING_CASES, get_leading_cases_by_ids, list_all_leading_cases
from .semantic_index import META_FILE, VECTORS_FILE, hybrid_search

ensure_data_dirs()
init_db()

app = FastAPI(title="LEX PENAL AR", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_auth(app)
register_v2_routes(app)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

# Track optional background worker process launched from UI
_BG_PROCESS: dict[str, Any] = {"proc": None, "kind": None}


def _bg_status() -> dict[str, Any]:
    proc = _BG_PROCESS.get("proc")
    if proc is None:
        return {"running": False, "kind": None}
    poll = proc.poll()
    if poll is None:
        return {"running": True, "kind": _BG_PROCESS.get("kind"), "pid": proc.pid}
    return {"running": False, "kind": _BG_PROCESS.get("kind"), "exit_code": poll}


@app.get("/", response_class=HTMLResponse)
def root_index() -> HTMLResponse:
    idx = FRONTEND_DIR / "index.html"
    if not idx.exists():
        return HTMLResponse("<h1>LEX PENAL AR — Frontend no encontrado</h1>", status_code=404)
    return HTMLResponse(
        idx.read_text(encoding="utf-8"),
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_docs,
                SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) AS docs_done,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS docs_pending,
                SUM(CASE WHEN status = 'duplicate' THEN 1 ELSE 0 END) AS docs_duplicate,
                COALESCE(SUM(CASE WHEN status = 'done' THEN total_pages ELSE 0 END), 0) AS total_pages,
                COALESCE(SUM(CASE WHEN status = 'done' THEN pages_ocr ELSE 0 END), 0) AS pages_ocr,
                COALESCE(SUM(CASE WHEN status = 'done' THEN pages_needs_ocr ELSE 0 END), 0) AS pages_needs_ocr,
                COALESCE(SUM(CASE WHEN status = 'done' THEN total_words ELSE 0 END), 0) AS total_words,
                COALESCE(SUM(CASE WHEN status = 'done' THEN total_chars ELSE 0 END), 0) AS total_chars
            FROM documents
            """
        ).fetchone()
        cases_count = conn.execute("SELECT COUNT(*) FROM cases").fetchone()[0]
        drafts_count = conn.execute("SELECT COUNT(*) FROM drafts").fetchone()[0]

    sem_meta = {}
    if META_FILE.exists():
        try:
            sem_meta = json.loads(META_FILE.read_text(encoding="utf-8"))
        except Exception:
            sem_meta = {}

    return {
        "app": "LEX PENAL AR",
        "docs_total": row["total_docs"] or 0,
        "docs_done": row["docs_done"] or 0,
        "docs_pending": row["docs_pending"] or 0,
        "docs_duplicate": row["docs_duplicate"] or 0,
        "total_pages": row["total_pages"] or 0,
        "pages_ocr": row["pages_ocr"] or 0,
        "pages_needs_ocr": row["pages_needs_ocr"] or 0,
        "total_words": row["total_words"] or 0,
        "total_chars": row["total_chars"] or 0,
        "cases_count": cases_count,
        "drafts_count": drafts_count,
        "semantic_available": VECTORS_FILE.exists(),
        "semantic_meta": sem_meta,
        "background_job": _bg_status(),
    }


# =============================================================================
# MAPAS PROCESALES INTERACTIVOS
# =============================================================================
@app.get("/api/jurisdictions")
def api_jurisdictions() -> dict[str, Any]:
    return {"jurisdictions": list_jurisdictions_summary()}


@app.get("/api/map/{jurisdiction_id}")
def api_get_map(jurisdiction_id: str) -> dict[str, Any]:
    jmap = get_jurisdiction_map(jurisdiction_id)
    if not jmap:
        raise HTTPException(status_code=404, detail="Jurisdicción no encontrada")
    return jmap


@app.get("/api/map/{jurisdiction_id}/node/{node_id}")
def api_get_node_dossier(jurisdiction_id: str, node_id: str) -> dict[str, Any]:
    node = get_stage_node(jurisdiction_id, node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Etapa procesal no encontrada")

    leading = get_leading_cases_by_ids(node.get("leading_cases", []))
    search_q = node.get("search_terms", node["title"])

    # Query user's own indexed library dynamically for this exact procedural stage
    doctrina_hits = hybrid_search(
        query=search_q,
        mode="hybrid",
        category="doctrina",
        limit=8,
    )["results"]

    juris_hits = hybrid_search(
        query=search_q,
        mode="hybrid",
        category="jurisprudencia",
        limit=6,
    )["results"]

    modelos_hits = hybrid_search(
        query=search_q,
        mode="lexical",
        category="modelo_escrito",
        limit=6,
    )["results"]

    # If no specific modelo match on strict lexical, broaden by institute
    if not modelos_hits and node.get("institutes"):
        modelos_hits = hybrid_search(
            query="",
            category="modelo_escrito",
            institute=node["institutes"][0],
            limit=6,
        )["results"]

    return {
        "jurisdiction": jurisdiction_id,
        "node": node,
        "leading_cases": leading,
        "library": {
            "doctrina": doctrina_hits,
            "jurisprudencia": juris_hits,
            "modelos": modelos_hits,
        },
    }


# =============================================================================
# BUSCADOR PROFUNDO + FACETAS + VISOR EXACTO DE PÁGINA / PDF
# =============================================================================
@app.get("/api/search")
def api_search(
    q: str = Query(default=""),
    mode: str = Query(default="hybrid"),
    jurisdiction: str | None = Query(default=None),
    category: str | None = Query(default=None),
    institute: str | None = Query(default=None),
    author: str | None = Query(default=None),
    folder: str | None = Query(default=None),
    origin: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    include_general: bool = Query(default=False),
) -> dict[str, Any]:
    return hybrid_search(
        query=q,
        mode=mode,
        jurisdiction=jurisdiction,
        category=category,
        institute=institute,
        author=author,
        folder=folder,
        origin=origin,
        limit=limit,
        include_general_books=include_general,
    )


@app.get("/api/facets")
def api_facets() -> dict[str, Any]:
    with db_session() as conn:
        categories = [
            dict(r)
            for r in conn.execute(
                "SELECT category AS value, COUNT(*) AS count FROM documents WHERE status='done' GROUP BY category ORDER BY count DESC"
            ).fetchall()
        ]
        folders = [
            dict(r)
            for r in conn.execute(
                "SELECT folder_label AS value, COUNT(*) AS count FROM documents WHERE status='done' GROUP BY folder_label ORDER BY count DESC"
            ).fetchall()
        ]
        jurisdictions = [
            dict(r)
            for r in conn.execute(
                "SELECT entity_value AS value, COUNT(DISTINCT document_id) AS count FROM entity_index WHERE entity_type='jurisdiction' GROUP BY entity_value ORDER BY count DESC"
            ).fetchall()
        ]
        institutes = [
            dict(r)
            for r in conn.execute(
                "SELECT entity_value AS value, COUNT(DISTINCT document_id) AS count FROM entity_index WHERE entity_type='institute' GROUP BY entity_value ORDER BY count DESC"
            ).fetchall()
        ]
        authors = [
            dict(r)
            for r in conn.execute(
                "SELECT entity_value AS value, COUNT(DISTINCT document_id) AS count FROM entity_index WHERE entity_type='author' GROUP BY entity_value ORDER BY count DESC LIMIT 60"
            ).fetchall()
        ]
    return {
        "categories": categories,
        "folders": folders,
        "jurisdictions": jurisdictions,
        "institutes": institutes,
        "authors": authors,
    }


@app.get("/api/documents/{doc_id}")
def api_get_document(doc_id: int) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        doc = deserialize_doc_row(row)
    return doc



def _ensure_pdf_on_demand(rel_or_abs_path: str) -> Path:
    """Descarga PDFs individuales a demanda desde el dataset privado de HF con caché LRU liviano (<140 MB) para Render Free."""
    fpath = resolve_doc_path(rel_or_abs_path)
    if fpath.exists():
        return fpath
    import os
    repo_id = os.environ.get("HF_DATA_REPO", "").strip()
    token = os.environ.get("HF_TOKEN", "").strip()
    if repo_id and token and not Path(rel_or_abs_path).is_absolute():
        rel_clean = str(rel_or_abs_path).replace("\\", "/").lstrip("/")
        cache_root = PROJECT_ROOT / "data" / "pdf_cache"
        cache_root.mkdir(parents=True, exist_ok=True)
        cached = cache_root / rel_clean
        if cached.exists():
            return cached
        # Limpiar caché LRU si supera 140 MB
        try:
            all_f = sorted((f for f in cache_root.rglob("*") if f.is_file()), key=lambda x: x.stat().st_mtime)
            tot = sum(f.stat().st_size for f in all_f)
            while tot > 140 * 1024 * 1024 and all_f:
                old = all_f.pop(0)
                tot -= old.stat().st_size
                old.unlink(missing_ok=True)
        except Exception:
            pass
        try:
            from huggingface_hub import hf_hub_download
            hf_hub_download(
                repo_id=repo_id,
                filename=rel_clean,
                repo_type="dataset",
                token=token,
                local_dir=str(cache_root),
            )
            if cached.exists():
                return cached
        except Exception:
            pass
    return fpath


@app.get("/api/documents/{doc_id}/page/{page_num}")
def api_get_document_page(doc_id: int, page_num: int) -> dict[str, Any]:
    with db_session() as conn:
        doc_row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not doc_row:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        doc = deserialize_doc_row(doc_row)
        p_row = conn.execute(
            "SELECT * FROM pages WHERE document_id = ? AND page_number = ?",
            (doc_id, page_num),
        ).fetchone()
        if not p_row:
            # Fallback to first page if out of range
            p_row = conn.execute(
                "SELECT * FROM pages WHERE document_id = ? ORDER BY page_number ASC LIMIT 1",
                (doc_id,),
            ).fetchone()
        page_data = dict(p_row) if p_row else {"page_number": page_num, "text": "", "extraction_method": "empty", "ocr_confidence": None}

    return {
        "document": doc,
        "page": page_data,
        "can_embed_pdf": doc.get("extension", "").lower() == ".pdf" and (resolve_doc_path(doc["file_path"]).exists() or bool(__import__("os").environ.get("HF_DATA_REPO"))),
    }


@app.api_route("/api/documents/{doc_id}/file", methods=["GET", "HEAD"])
def api_stream_document_file(doc_id: int) -> FileResponse:
    with db_session() as conn:
        row = conn.execute("SELECT file_path, file_name, extension FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
    fpath = _ensure_pdf_on_demand(row["file_path"])
    if not fpath.exists():
        raise HTTPException(status_code=404, detail="El archivo original no se encuentra en la ruta registrada")
    media_type, _ = mimetypes.guess_type(str(fpath))
    encoded_name = urllib.parse.quote(row["file_name"])
    return FileResponse(
        path=str(fpath),
        media_type=media_type or "application/octet-stream",
        headers={
            "Content-Disposition": f"inline; filename*=UTF-8''{encoded_name}",
            "Accept-Ranges": "bytes",
            "Cache-Control": "private, max-age=3600",
        },
    )


def _fold_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


@app.get("/api/documents/{doc_id}/search")
def api_search_within_document(
    doc_id: int,
    q: str = Query(default=""),
    limit: int = Query(default=120, ge=1, le=500),
) -> dict[str, Any]:
    """Busca una palabra o frase en TODAS las páginas de un documento/PDF específico (incluyendo páginas OCR)."""
    query = q.strip()
    if not query:
        return {"doc_id": doc_id, "query": "", "total_matches": 0, "pages_matched": 0, "matches": []}

    q_fold = _fold_accents(query)
    with db_session() as conn:
        rows = conn.execute(
            "SELECT page_number, text, extraction_method FROM pages WHERE document_id = ? ORDER BY page_number ASC",
            (doc_id,),
        ).fetchall()

    matches: list[dict[str, Any]] = []
    total_occurrences = 0
    for r in rows:
        txt = r["text"] or ""
        if not txt:
            continue
        folded = _fold_accents(txt)
        start = 0
        page_occ = 0
        first_pos = -1
        while True:
            idx = folded.find(q_fold, start)
            if idx == -1:
                break
            if first_pos == -1:
                first_pos = idx
            page_occ += 1
            start = idx + max(len(q_fold), 1)
        if page_occ > 0:
            total_occurrences += page_occ
            if len(matches) < limit:
                s0 = max(0, first_pos - 90)
                s1 = min(len(txt), first_pos + len(query) + 150)
                snippet = ("…" if s0 > 0 else "") + txt[s0:s1].replace("\n", " ").strip() + ("…" if s1 < len(txt) else "")
                matches.append(
                    {
                        "page_number": r["page_number"],
                        "occurrences": page_occ,
                        "extraction_method": r["extraction_method"],
                        "snippet": snippet,
                    }
                )

    return {
        "doc_id": doc_id,
        "query": query,
        "total_matches": total_occurrences,
        "pages_matched": len(matches),
        "matches": matches,
    }


# =============================================================================
# CHAT JURÍDICO CONVERSACIONAL (SIN CASILLEROS)
# =============================================================================
class ChatSendReq(BaseModel):
    message: str
    case_id: int | None = None


class ChatSettingsReq(BaseModel):
    provider: str = "offline"
    api_key: str | None = None
    model: str | None = None
    ollama_url: str | None = None
    ollama_model: str | None = None


@app.get("/api/chat/history")
def api_chat_history(limit: int = Query(default=80, ge=1, le=200)) -> dict[str, Any]:
    return {
        "messages": list_chat_history(limit=limit),
        "settings": get_chat_settings_public(),
    }


@app.post("/api/chat/send")
async def api_chat_send(req: ChatSendReq) -> dict[str, Any]:
    try:
        return await process_chat_message(req.message, case_id=req.case_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/chat/history")
def api_chat_clear() -> dict[str, Any]:
    clear_chat_history()
    return {"cleared": True}


@app.get("/api/chat/settings")
def api_chat_get_settings() -> dict[str, Any]:
    return get_chat_settings_public()


@app.post("/api/chat/settings")
def api_chat_save_settings(req: ChatSettingsReq) -> dict[str, Any]:
    return save_chat_settings(req.model_dump())


# =============================================================================
# ENCAUSADOR DE CAUSAS REALES (EXPEDIENTES)
# =============================================================================
class CasePayload(BaseModel):
    caratula: str
    expediente_num: str = ""
    jurisdiction: str = "PBA"
    role: str = "defensa"
    juzgado_fiscalia: str = ""
    delito: str = ""
    escala_min_meses: int = 6
    escala_max_meses: int = 72
    detenido: bool = False
    fecha_hecho: str = ""
    fecha_detencion: str = ""
    current_stage_id: str = ""
    hechos_resumen: str = ""
    estrategia_notas: str = ""
    plazos: list[dict[str, Any]] = []
    actos_procesales: list[dict[str, Any]] = []
    citas_guardadas: list[dict[str, Any]] = []


@app.get("/api/cases")
def api_list_cases() -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM cases ORDER BY updated_at DESC").fetchall()
    return {"cases": [deserialize_case_row(r) for r in rows]}


@app.post("/api/cases")
def api_create_case(payload: CasePayload) -> dict[str, Any]:
    jmap = get_jurisdiction_map(payload.jurisdiction)
    stage_id = payload.current_stage_id
    if not stage_id and jmap and jmap["nodes"]:
        stage_id = jmap["nodes"][0]["id"]

    now = utc_now()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO cases (
                caratula, expediente_num, jurisdiction, role, juzgado_fiscalia, delito,
                escala_min_meses, escala_max_meses, detenido, fecha_hecho, fecha_detencion,
                current_stage_id, hechos_resumen, estrategia_notas,
                plazos_json, actos_procesales_json, citas_guardadas_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.caratula,
                payload.expediente_num,
                payload.jurisdiction,
                payload.role,
                payload.juzgado_fiscalia,
                payload.delito,
                payload.escala_min_meses,
                payload.escala_max_meses,
                1 if payload.detenido else 0,
                payload.fecha_hecho,
                payload.fecha_detencion,
                stage_id,
                payload.hechos_resumen,
                payload.estrategia_notas,
                json.dumps(payload.plazos, ensure_ascii=False),
                json.dumps(payload.actos_procesales, ensure_ascii=False),
                json.dumps(payload.citas_guardadas, ensure_ascii=False),
                now,
                now,
            ),
        )
        cid = cur.lastrowid
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (cid,)).fetchone()
    return deserialize_case_row(row)


@app.put("/api/cases/{case_id}")
def api_update_case(case_id: int, payload: CasePayload) -> dict[str, Any]:
    now = utc_now()
    with db_session() as conn:
        ex = conn.execute("SELECT id FROM cases WHERE id = ?", (case_id,)).fetchone()
        if not ex:
            raise HTTPException(status_code=404, detail="Causa no encontrada")
        conn.execute(
            """
            UPDATE cases
            SET caratula=?, expediente_num=?, jurisdiction=?, role=?, juzgado_fiscalia=?, delito=?,
                escala_min_meses=?, escala_max_meses=?, detenido=?, fecha_hecho=?, fecha_detencion=?,
                current_stage_id=?, hechos_resumen=?, estrategia_notas=?,
                plazos_json=?, actos_procesales_json=?, citas_guardadas_json=?, updated_at=?
            WHERE id=?
            """,
            (
                payload.caratula,
                payload.expediente_num,
                payload.jurisdiction,
                payload.role,
                payload.juzgado_fiscalia,
                payload.delito,
                payload.escala_min_meses,
                payload.escala_max_meses,
                1 if payload.detenido else 0,
                payload.fecha_hecho,
                payload.fecha_detencion,
                payload.current_stage_id,
                payload.hechos_resumen,
                payload.estrategia_notas,
                json.dumps(payload.plazos, ensure_ascii=False),
                json.dumps(payload.actos_procesales, ensure_ascii=False),
                json.dumps(payload.citas_guardadas, ensure_ascii=False),
                now,
                case_id,
            ),
        )
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    return deserialize_case_row(row)


@app.delete("/api/cases/{case_id}")
def api_delete_case(case_id: int) -> dict[str, Any]:
    with db_session() as conn:
        conn.execute("DELETE FROM cases WHERE id = ?", (case_id,))
    return {"deleted": case_id}


@app.get("/api/cases/{case_id}/roadmap")
def api_case_roadmap(case_id: int) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Causa no encontrada")
    case = deserialize_case_row(row)
    jmap = get_jurisdiction_map(case["jurisdiction"])
    if not jmap:
        raise HTTPException(status_code=400, detail="Jurisdicción inválida")

    current_node = get_stage_node(case["jurisdiction"], case["current_stage_id"]) or jmap["nodes"][0]

    # Next procedural steps directly reachable from current stage
    node_by_id = {n["id"]: n for n in jmap["nodes"]}
    next_steps = []
    for edge in jmap["edges"]:
        if edge["from"] == current_node["id"] and edge["to"] in node_by_id:
            target = node_by_id[edge["to"]]
            next_steps.append(
                {
                    "stage_id": target["id"],
                    "title": target["title"],
                    "phase": target["phase"],
                    "branch_label": edge["label"],
                    "deadlines": target["deadlines"],
                }
            )

    # Prescription & Preventive Detention checks
    prescription = None
    if case.get("fecha_hecho"):
        actos = case.get("actos_procesales") or []
        last_interrupt = None
        last_desc = ""
        for a in reversed(actos):
            if a.get("interruptivo") and a.get("fecha"):
                last_interrupt = a["fecha"]
                last_desc = a.get("descripcion", "")
                break
        prescription = calculate_prescription(
            fecha_inicio_str=case["fecha_hecho"],
            escala_max_meses=int(case.get("escala_max_meses") or 72),
            ultimo_acto_interruptivo_str=last_interrupt,
            acto_descripcion=last_desc,
        )

    pp_monitor = None
    if case.get("detenido") and case.get("fecha_detencion"):
        pp_monitor = calculate_preventive_detention(case["fecha_detencion"], case["jurisdiction"])

    # Combine case crime + facts + current stage terms to query YOUR library deeply
    query_parts = [case.get("delito", ""), current_node.get("search_terms", "")]
    if case.get("detenido"):
        query_parts.append("excarcelacion prision preventiva morigeracion")
    if case.get("hechos_resumen"):
        query_parts.append(case["hechos_resumen"][:180])
    combined_q = " ".join(p for p in query_parts if p).strip()

    doctrina = hybrid_search(query=combined_q, mode="hybrid", category="doctrina", limit=8)["results"]
    jurisprudencia = hybrid_search(query=combined_q, mode="hybrid", category="jurisprudencia", limit=6)["results"]
    modelos = hybrid_search(query=f"{case.get('delito', '')} {current_node['title']}", mode="lexical", category="modelo_escrito", limit=8)["results"]
    if not modelos:
        modelos = hybrid_search(query=current_node.get("search_terms", ""), mode="lexical", category="modelo_escrito", limit=6)["results"]

    leading_cases = get_leading_cases_by_ids(current_node.get("leading_cases", []))

    return {
        "case": case,
        "jurisdiction_info": {
            "id": jmap["id"],
            "name": jmap["name"],
            "code": jmap["code"],
            "courts": jmap["courts"],
        },
        "current_node": current_node,
        "next_steps": next_steps,
        "prescription": prescription,
        "preventive_detention": pp_monitor,
        "leading_cases": leading_cases,
        "library_recommendations": {
            "doctrina": doctrina,
            "jurisprudencia": jurisprudencia,
            "modelos": modelos,
        },
    }


# =============================================================================
# CALCULADORAS PENALES
# =============================================================================
class DeadlineCalcReq(BaseModel):
    start_date: str
    days: int
    mode: str = "habiles"
    jurisdiction: str = "PBA"


class PrescriptionCalcReq(BaseModel):
    fecha_inicio: str
    escala_max_meses: int
    pena_perpetua: bool = False
    ultimo_acto_interruptivo: str | None = None
    acto_descripcion: str = ""


class PreventiveCalcReq(BaseModel):
    fecha_detencion: str
    jurisdiction: str = "NACIONAL_CPPN"


@app.post("/api/calc/deadline")
def api_calc_deadline(req: DeadlineCalcReq) -> dict[str, Any]:
    return calculate_deadline(req.start_date, req.days, req.mode, req.jurisdiction)


@app.post("/api/calc/prescription")
def api_calc_prescription(req: PrescriptionCalcReq) -> dict[str, Any]:
    return calculate_prescription(
        req.fecha_inicio,
        req.escala_max_meses,
        req.pena_perpetua,
        req.ultimo_acto_interruptivo,
        req.acto_descripcion,
    )


@app.post("/api/calc/preventive-detention")
def api_calc_preventive(req: PreventiveCalcReq) -> dict[str, Any]:
    return calculate_preventive_detention(req.fecha_detencion, req.jurisdiction)


# =============================================================================
# TALLER DE ESCRITOS, MODELOS Y EXPORTADOR .DOCX
# =============================================================================
def _fix_cp850_title(s: str) -> str:
    if not s:
        return ""
    for old, new in (
        ("¢", "ó"), ("†", "á"), ("§", "ñ"), ("Ç", "é"), ("£", "ú"),
        ("¡", "í"), ("¤", "ñ"), ("‚", "é"), ("¥", "Ñ"), ("µ", "Á"),
    ):
        s = s.replace(old, new)
    return s.strip()


@app.get("/api/templates")
def api_list_templates(
    q: str = Query(default=""),
    kind: str = Query(default="individual"),
    limit: int = Query(default=200, ge=1, le=500),
) -> dict[str, Any]:
    """Lista modelos individuales listos para usar (kind=individual) o busca escritos exactos dentro de libros compendio (kind=compendios), evitando índices."""
    query = q.strip()
    q_fold = _fold_accents(query)
    q_tokens = [t for t in re.findall(r"[a-z0-9]{2,}", q_fold) if t not in {"de", "la", "el", "en", "por", "para", "del", "los", "las", "un", "una"}]

    with db_session() as conn:
        if kind == "compendios":
            comp_docs = conn.execute(
                """
                SELECT id, title, file_name, folder_label, extension, total_pages, total_words, pages_needs_ocr
                FROM documents
                WHERE status = 'done'
                  AND (category = 'modelo_escrito' OR folder_label LIKE '%Modelos%')
                  AND total_pages > 15
                  AND id NOT IN (44, 208)
                ORDER BY total_words DESC, total_pages DESC
                """
            ).fetchall()
            comp_ids = [r["id"] for r in comp_docs]

            if not query or not comp_ids:
                results = [
                    {
                        "document_id": r["id"],
                        "title": _fix_cp850_title(r["title"]),
                        "file_name": r["file_name"],
                        "folder_label": r["folder_label"],
                        "extension": r["extension"],
                        "total_pages": r["total_pages"],
                        "total_words": r["total_words"],
                        "pages_needs_ocr": r["pages_needs_ocr"],
                        "matched_page": 1,
                        "kind": "compendio_book",
                        "snippet": (
                            f"Libro compendio de {r['total_pages']} págs. "
                            + ("(pendiente de OCR en Pasada 2)" if (r["total_words"] or 0) == 0 else "— escribí arriba el escrito que buscás para saltar directo al modelo (sin índice).")
                        ),
                    }
                    for r in comp_docs
                ]
                return {"kind": "compendios", "query": query, "total": len(results), "results": results}

            # Search INSIDE every page of compendium books, ranking actual model pages ABOVE early Table of Contents pages!
            ph = ",".join("?" for _ in comp_ids)
            fts_q = " AND ".join(f'"{t}"' for t in q_tokens[:5]) if q_tokens else f'"{query}"'
            rows = []
            try:
                rows = conn.execute(
                    f"""
                    SELECT
                        f.document_id,
                        f.page_number,
                        snippet(pages_fts, 7, '', '', ' … ', 32) AS snippet,
                        bm25(pages_fts) AS rank_score,
                        d.title, d.file_name, d.folder_label, d.extension, d.total_pages
                    FROM pages_fts f
                    JOIN documents d ON d.id = f.document_id
                    WHERE pages_fts MATCH ? AND d.id IN ({ph})
                    ORDER BY
                        CASE
                            WHEN d.total_pages >= 40 AND f.page_number <= 14 THEN 1
                            ELSE 0
                        END ASC,
                        rank_score ASC
                    LIMIT ?
                    """,
                    (fts_q, *comp_ids, min(limit, 80)),
                ).fetchall()
            except Exception:
                rows = []

            results = []
            for r in rows:
                snip = re.sub(r"\s{2,}", " ", (r["snippet"] or "").replace("\n", " ")).strip()
                # Skip obvious dot-leader Table of Contents lines ("...... 234")
                is_toc = bool(re.search(r"\.{5,}", snip)) or ("índice" in snip.lower()[:80] or "indice" in snip.lower()[:80])
                results.append(
                    {
                        "document_id": r["document_id"],
                        "title": _fix_cp850_title(r["title"]),
                        "file_name": r["file_name"],
                        "folder_label": r["folder_label"],
                        "extension": r["extension"],
                        "total_pages": r["total_pages"],
                        "matched_page": int(r["page_number"]),
                        "is_toc": is_toc,
                        "kind": "compendio_hit",
                        "snippet": snip[:260],
                    }
                )
            # Push any detected TOC lines to the very end
            results.sort(key=lambda x: (1 if x["is_toc"] else 0))
            return {"kind": "compendios", "query": query, "total": len(results), "results": results[:limit]}

        # DEFAULT: kind == "individual" -> ALL ready-to-use individual brief templates (<= 15 pages)
        indiv_rows = conn.execute(
            """
            SELECT d.id, d.title, d.file_name, d.folder_label, d.extension, d.total_pages, d.total_words,
                   COALESCE((SELECT substr(text, 1, 240) FROM pages WHERE document_id = d.id AND page_number = 1), '') AS preview
            FROM documents d
            WHERE d.status = 'done'
              AND (d.category = 'modelo_escrito' OR d.folder_label LIKE '%Modelos%')
              AND d.total_pages <= 15
              AND d.id NOT IN (44, 208)
            ORDER BY d.extension ASC, d.title ASC
            """
        ).fetchall()

        fts_matched_ids: set[int] = set()
        if q_tokens:
            fts_q = " AND ".join(f'"{t}"' for t in q_tokens[:5])
            try:
                fts_matched_ids = {
                    int(r[0])
                    for r in conn.execute(
                        """
                        SELECT DISTINCT f.document_id
                        FROM pages_fts f
                        JOIN documents d ON d.id = f.document_id
                        WHERE pages_fts MATCH ? AND d.total_pages <= 15
                          AND (d.category = 'modelo_escrito' OR d.folder_label LIKE '%Modelos%')
                        LIMIT 200
                        """,
                        (fts_q,),
                    ).fetchall()
                }
            except Exception:
                fts_matched_ids = set()

        scored: list[tuple[int, str, dict[str, Any]]] = []
        for r in indiv_rows:
            clean_title = _fix_cp850_title(r["title"])
            preview = re.sub(r"\s{2,}", " ", (r["preview"] or "").replace("\n", " ")).strip()
            t_fold = _fold_accents(clean_title)
            p_fold = _fold_accents(preview)

            if q_tokens:
                title_hits = sum(1 for t in q_tokens if t in t_fold)
                prev_hits = sum(1 for t in q_tokens if t in p_fold)
                in_fts = r["id"] in fts_matched_ids
                if title_hits == 0 and prev_hits == 0 and not in_fts:
                    continue
                score = title_hits * 10 + prev_hits * 3 + (5 if in_fts else 0)
            else:
                score = 0

            scored.append(
                (
                    -score,
                    t_fold,
                    {
                        "document_id": r["id"],
                        "title": clean_title,
                        "file_name": r["file_name"],
                        "folder_label": r["folder_label"],
                        "extension": r["extension"],
                        "total_pages": r["total_pages"],
                        "total_words": r["total_words"],
                        "matched_page": 1,
                        "kind": "individual",
                        "snippet": preview[:200],
                    },
                )
            )

        scored.sort(key=lambda x: (x[0], x[1]))
        results = [x[2] for x in scored[:limit]]
        return {"kind": "individual", "query": query, "total": len(results), "results": results}


class DraftPayload(BaseModel):
    case_id: int | None = None
    title: str
    jurisdiction: str = "PBA"
    stage_id: str = ""
    template_doc_id: int | None = None
    body_text: str = ""
    citations: list[dict[str, Any]] = []


@app.get("/api/drafts")
def api_list_drafts() -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM drafts ORDER BY updated_at DESC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["citations"] = json.loads(d.get("citations_json") or "[]")
        except Exception:
            d["citations"] = []
        out.append(d)
    return {"drafts": out}


@app.post("/api/drafts")
def api_save_draft(payload: DraftPayload) -> dict[str, Any]:
    now = utc_now()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO drafts (case_id, title, jurisdiction, stage_id, template_doc_id, body_text, citations_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.case_id,
                payload.title,
                payload.jurisdiction,
                payload.stage_id,
                payload.template_doc_id,
                payload.body_text,
                json.dumps(payload.citations, ensure_ascii=False),
                now,
                now,
            ),
        )
        did = cur.lastrowid
    return {"id": did, "saved_at": now}


@app.put("/api/drafts/{draft_id}")
def api_update_draft(draft_id: int, payload: DraftPayload) -> dict[str, Any]:
    now = utc_now()
    with db_session() as conn:
        conn.execute(
            """
            UPDATE drafts SET case_id=?, title=?, jurisdiction=?, stage_id=?, template_doc_id=?, body_text=?, citations_json=?, updated_at=?
            WHERE id=?
            """,
            (
                payload.case_id,
                payload.title,
                payload.jurisdiction,
                payload.stage_id,
                payload.template_doc_id,
                payload.body_text,
                json.dumps(payload.citations, ensure_ascii=False),
                now,
                draft_id,
            ),
        )
    return {"id": draft_id, "updated_at": now}


@app.delete("/api/drafts/{draft_id}")
def api_delete_draft(draft_id: int) -> dict[str, Any]:
    with db_session() as conn:
        conn.execute("DELETE FROM drafts WHERE id = ?", (draft_id,))
    return {"deleted": draft_id}


class ExportDocxReq(BaseModel):
    title: str
    body_text: str
    case_id: int | None = None
    citations: list[dict[str, Any]] = []


@app.post("/api/drafts/export-docx")
def api_export_docx(req: ExportDocxReq) -> FileResponse:
    case_info = None
    if req.case_id:
        with db_session() as conn:
            row = conn.execute("SELECT * FROM cases WHERE id = ?", (req.case_id,)).fetchone()
            if row:
                case_info = deserialize_case_row(row)
    out_path = export_brief_to_docx(
        title=req.title,
        body_text=req.body_text,
        case_info=case_info,
        citations=req.citations,
    )
    return FileResponse(
        path=str(out_path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=out_path.name,
    )


# =============================================================================
# BANCO DE CASOS REALES Y MATRIZ JURISPRUDENCIAL COMPARADA
# =============================================================================
@app.get("/api/precedents")
def api_precedents() -> dict[str, Any]:
    return {
        "cases": list_all_leading_cases(),
        "comparative_matrix": COMPARATIVE_MATRIX,
    }


@app.get("/api/precedents/{case_key}/library-hits")
def api_precedent_library_hits(case_key: str) -> dict[str, Any]:
    item = REAL_LEADING_CASES.get(case_key)
    if not item:
        raise HTTPException(status_code=404, detail="Fallo señero no encontrado")
    hits = hybrid_search(query=item["search_query"], mode="hybrid", limit=15)
    return {"precedent": item, "library_hits": hits}


# =============================================================================
# FUENTES OFICIALES ONLINE (ARGENTINA)
# =============================================================================
@app.get("/api/online/search")
async def api_online_search(
    q: str = Query(default=""),
    doc_type: str = Query(default="jurisprudencia"),
) -> dict[str, Any]:
    return await search_saij_live(q, doc_type=doc_type)


@app.get("/api/online/portals")
def api_online_portals() -> dict[str, Any]:
    return {"portals": OFFICIAL_PORTALS}


class ImportUrlReq(BaseModel):
    url: str
    title: str = ""
    category: str = "jurisprudencia"


@app.post("/api/online/import")
async def api_online_import(req: ImportUrlReq) -> dict[str, Any]:
    try:
        return await import_official_url_to_local_db(req.url, custom_title=req.title, category=req.category)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"No se pudo importar la URL: {exc}") from exc


# =============================================================================
# AUDITORÍA DE LECTURA 100% Y CONTROL DEL MOTOR
# =============================================================================
@app.get("/api/audit")
def api_audit() -> dict[str, Any]:
    import psutil

    with db_session() as conn:
        status_counts = {
            r["status"]: r["cnt"]
            for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM documents GROUP BY status").fetchall()
        }
        totals = dict(
            conn.execute(
                """
                SELECT
                    COUNT(*) AS total_files,
                    COALESCE(SUM(size_bytes), 0) AS total_bytes,
                    COALESCE(SUM(CASE WHEN status='done' THEN total_pages ELSE 0 END), 0) AS total_pages,
                    COALESCE(SUM(CASE WHEN status='done' THEN pages_text ELSE 0 END), 0) AS pages_text,
                    COALESCE(SUM(CASE WHEN status='done' THEN pages_ocr ELSE 0 END), 0) AS pages_ocr,
                    COALESCE(SUM(CASE WHEN status='done' THEN pages_needs_ocr ELSE 0 END), 0) AS pages_needs_ocr,
                    COALESCE(SUM(CASE WHEN status='done' THEN total_words ELSE 0 END), 0) AS total_words,
                    COALESCE(SUM(CASE WHEN status='done' THEN total_chars ELSE 0 END), 0) AS total_chars,
                    ROUND(AVG(CASE WHEN avg_ocr_confidence IS NOT NULL THEN avg_ocr_confidence END), 2) AS global_ocr_conf
                FROM documents
                """
            ).fetchone()
        )
        by_folder = [
            dict(r)
            for r in conn.execute(
                """
                SELECT
                    folder_label,
                    COUNT(*) AS files,
                    SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) AS done,
                    SUM(CASE WHEN status='error' THEN 1 ELSE 0 END) AS errors,
                    SUM(CASE WHEN status='duplicate' THEN 1 ELSE 0 END) AS duplicates,
                    COALESCE(SUM(total_pages), 0) AS pages,
                    COALESCE(SUM(pages_ocr), 0) AS ocr_pages,
                    COALESCE(SUM(pages_needs_ocr), 0) AS needs_ocr_pages,
                    ROUND(COALESCE(SUM(size_bytes), 0) / 1073741824.0, 3) AS size_gb
                FROM documents
                GROUP BY folder_label
                ORDER BY size_gb DESC
                """
            ).fetchall()
        ]
        by_ext = [
            dict(r)
            for r in conn.execute(
                """
                SELECT extension, COUNT(*) AS files,
                       SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) AS done,
                       COALESCE(SUM(total_pages), 0) AS pages,
                       ROUND(COALESCE(SUM(size_bytes), 0) / 1048576.0, 1) AS size_mb
                FROM documents
                GROUP BY extension
                ORDER BY files DESC
                """
            ).fetchall()
        ]
        errors = [
            dict(r)
            for r in conn.execute(
                "SELECT id, file_name, folder_label, file_path, error_message FROM documents WHERE status='error' ORDER BY id DESC LIMIT 100"
            ).fetchall()
        ]
        runs = [
            dict(r)
            for r in conn.execute("SELECT * FROM ingestion_runs ORDER BY id DESC LIMIT 10").fetchall()
        ]
        sem_chunks = conn.execute("SELECT COUNT(*) FROM semantic_chunks").fetchone()[0]

    vm = psutil.virtual_memory()
    cfg = load_config()
    return {
        "status_counts": status_counts,
        "totals": totals,
        "by_folder": by_folder,
        "by_extension": by_ext,
        "errors": errors,
        "runs": runs,
        "semantic_chunks": sem_chunks,
        "semantic_available": VECTORS_FILE.exists(),
        "configured_folders": cfg.get("source_folders", []),
        "hardware_live": {
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "cpu_cores": psutil.cpu_count(logical=False),
            "cpu_threads": psutil.cpu_count(logical=True),
            "ram_total_gb": round(vm.total / (1024**3), 2),
            "ram_used_percent": vm.percent,
        },
        "background_job": _bg_status(),
    }


class StartIngestionReq(BaseModel):
    ocr_enabled: bool = True
    retry_errors: bool = False
    filter_revisar: bool = False
    build_vectors: bool = True


@app.post("/api/audit/start-ingestion")
def api_start_ingestion(req: StartIngestionReq) -> dict[str, Any]:
    st = _bg_status()
    if st.get("running"):
        raise HTTPException(status_code=409, detail=f"Ya hay un proceso en curso ({st['kind']}, PID {st['pid']}).")

    cmd = [sys.executable, "-m", "backend.ingestor"]
    if not req.ocr_enabled:
        cmd.append("--no-ocr")
    if req.retry_errors:
        cmd.append("--retry-errors")
    if req.filter_revisar:
        cmd.append("--filter-revisar")
    if req.build_vectors:
        cmd.append("--build-vectors")

    log_file = PROJECT_ROOT / "data" / "logs" / "ingestion_last.log"
    fh = log_file.open("w", encoding="utf-8")
    proc = subprocess.Popen(cmd, cwd=str(PROJECT_ROOT), stdout=fh, stderr=subprocess.STDOUT)
    _BG_PROCESS["proc"] = proc
    _BG_PROCESS["kind"] = "ingestion"
    return {"started": True, "pid": proc.pid, "log_file": str(log_file)}


@app.post("/api/audit/build-vectors")
def api_start_vectors() -> dict[str, Any]:
    st = _bg_status()
    if st.get("running"):
        raise HTTPException(status_code=409, detail=f"Ya hay un proceso en curso ({st['kind']}).")

    cmd = [sys.executable, "-c", "from backend.semantic_index import build_semantic_index; build_semantic_index()"]
    log_file = PROJECT_ROOT / "data" / "logs" / "vectors_last.log"
    fh = log_file.open("w", encoding="utf-8")
    proc = subprocess.Popen(cmd, cwd=str(PROJECT_ROOT), stdout=fh, stderr=subprocess.STDOUT)
    _BG_PROCESS["proc"] = proc
    _BG_PROCESS["kind"] = "vectors"
    return {"started": True, "pid": proc.pid, "log_file": str(log_file)}


@app.get("/api/audit/log")
def api_audit_log() -> dict[str, Any]:
    kind = _BG_PROCESS.get("kind") or "ingestion"
    fname = "vectors_last.log" if kind == "vectors" else "ingestion_last.log"
    log_path = PROJECT_ROOT / "data" / "logs" / fname
    if not log_path.exists():
        return {"lines": []}
    lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    return {"lines": lines[-80:]}
