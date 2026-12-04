"""Bóveda de Documentos por Causa (estilo Harvey Vault, 100% local y aislada por expediente).

Permite adjuntar PDFs, DOCX, TXT o imágenes del expediente real (IPP, actas de requisa,
indagatorias, resoluciones, pericias), extraer texto/OCR localmente, armar línea de tiempo
fáctica con cita a foja/página, detectar posibles vicios o nulidades procesales y cruzar
contra los 644+ libros de la biblioteca.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .config import DATA_DIR, PROJECT_ROOT
from .database import db_session, utc_now
from .extractors import extract_file_pages
from .legal_ner import extract_legal_entities
from .semantic_index import hybrid_search

VAULT_ROOT = DATA_DIR / "causas_docs"

# Reglas de auditoría automática de posibles vicios / nulidades en actas y resoluciones penales argentinas
NULLITY_RULES: list[dict[str, Any]] = [
    {
        "id": "requisa_sin_orden",
        "severity": "alta",
        "title": "Posible requisa personal / vehicular sin orden judicial",
        "pattern": r"requisa\s+(?:personal|vehicular|preventiva|de\s+urgencia)|sin\s+orden\s+(?:judicial|escrita)|actitud\s+sospechosa|nerviosismo|olfato\s+policial",
        "planteo": "Verificar presupuestos estrictos de urgencia y motivos previos objetivos (art. 230 bis CPPN / art. 225 CPPBA / art. 138 CPPF / CSJN 'Daray', 'Fernández Prieto', 'Tumbeiro', 'Peralta Cano'). Si se basó en mera 'actitud sospechosa', plantear nulidad absoluta y exclusión probatoria (fruto del árbol envenenado).",
        "search_query": "nulidad requisa sin orden judicial actitud sospechosa exclusion probatoria",
    },
    {
        "id": "allanamiento_viciado",
        "severity": "alta",
        "title": "Controlar legalidad del allanamiento / consentimiento",
        "pattern": r"allanamiento|registro\s+domiciliario|ingres[oó]\s+al\s+domicilio|franque[oó]\s+el\s+acceso|autoriz[oó]\s+el\s+ingreso",
        "planteo": "Controlar: 1) existencia de orden judicial fundada previa; 2) horario diurno (salvo habilitación expresa); 3) si alegan 'consentimiento', verificar estándares de CSJN 'Fiorentino' y 'Rayford' (consentimiento libre, expreso y previo, nunca viciado por presencia policial armada).",
        "search_query": "nulidad allanamiento sin orden consentimiento Fiorentino Rayford",
    },
    {
        "id": "testigos_actuacion",
        "severity": "alta",
        "title": "Ausencia o irregularidad de testigos de actuación",
        "pattern": r"sin\s+testigos|no\s+se\s+hallaron\s+testigos|no\s+pudo\s+convocarse\s+testigo|personal\s+policial\s+como\s+testigo|testigo\s+de\s+actuaci[oó]n",
        "planteo": "Revisar estricto cumplimiento de art. 138/139 CPPN, art. 117 CPPBA o art. 112 CPPCABA. La falta de testigos civiles hábiles en requisas/secuestros sin justificación real e imposible de suplir genera nulidad del acta de procedimiento.",
        "search_query": "nulidad acta procedimiento ausencia testigos actuacion art 138",
    },
    {
        "id": "cadena_custodia_digital",
        "severity": "alta",
        "title": "Secuestro de celular / evidencia digital — revisar cadena de custodia",
        "pattern": r"tel[eé]fono\s+celular|secuestro\s+de\s+celular|whatsapp|extracci[oó]n\s+forense|cadena\s+de\s+custodia|sin\s+clave|desbloque[oó]|capturas?\s+de\s+pantalla",
        "planteo": "Verificar: 1) orden judicial específica para peritar/abrir el dispositivo (derecho a la intimidad art. 18 CN); 2) sobre lacrado/bolsa Faraday; 3) cálculo de hash criptográfico (SHA-256) al momento de la adquisición; 4) prohibición de exigir clave/patrón contra la autoincriminación (nemo tenetur).",
        "search_query": "evidencia digital secuestro celular cadena de custodia hash intimidad",
    },
    {
        "id": "autoincriminacion_manifestacion",
        "severity": "alta",
        "title": "Posibles manifestaciones espontáneas policiales / autoincriminación",
        "pattern": r"manifest[oó]\s+espont[aá]neamente|refiri[oó]\s+al\s+personal|dijo\s+ser\s+el\s+autor|reconoci[oó]\s+en\s+el\s+lugar|sin\s+asistencia\s+letrada",
        "planteo": "Las supuestas 'manifestaciones espontáneas' ante la policía sin defensor carecen de todo valor probatorio de cargo (art. 18 CN; art. 184 inc. 10 CPPN; art. 294 inc. 8 CPPBA; CSJN 'Montenegro', 'Francomano'). Plantear exclusión inmediata.",
        "search_query": "manifestaciones espontaneas policia autoincriminacion Montenegro exclusion",
    },
    {
        "id": "prision_preventiva_aparente",
        "severity": "media",
        "title": "Fundamentación de prisión preventiva / riesgos procesales",
        "pattern": r"prisi[oó]n\s+preventiva|peligro\s+de\s+fuga|entorpecimiento\s+probatorio|escala\s+penal\s+en\s+abstracto|pena\s+en\s+expectativa",
        "planteo": "Verificar si el juez fundó la cautelar solo en la pena en expectativa o gravedad del hecho. Exigir aplicación estricta de arts. 210, 221 y 222 CPPF (vigentes en todo el país), Plenario 'Díaz Bessone' y CSJN 'Loyo Fraire': descarte motivado de medidas menos gravosas.",
        "search_query": "prision preventiva pena en expectativa art 210 CPPF Loyo Fraire Diaz Bessone",
    },
    {
        "id": "reconocimiento_viciado",
        "severity": "media",
        "title": "Reconocimiento fotográfico o en rueda — verificar reglas procesales",
        "pattern": r"reconocimiento\s+(?:en\s+rueda|fotogr[aá]fico|impropio|en\s+comisar[ií]a)|exhibici[oó]n\s+de\s+fotograf",
        "planteo": "Controlar si se notificó previamente a la defensa (acto definitivo e irreproducible), si hubo descripción previa del sospechoso y si existió exhibición previa informal en comisaría o redes sociales que contamine irremediablemente la rueda posterior.",
        "search_query": "nulidad reconocimiento en rueda fotografico notificacion defensa",
    },
    {
        "id": "cadena_estupefacientes",
        "severity": "media",
        "title": "Secuestro de estupefacientes — pesaje, test orientativo y contrapericia",
        "pattern": r"estupefaciente|clorhidrato\s+de\s+coca[ií]na|marihuana|cannabis|test\s+orientativo|narcotest|ley\s+23\.?737",
        "planteo": "Controlar: 1) cadena de custodia y lacrado con firma de testigos; 2) pericia química cuantitativa/cualitativa (principio de lesividad, CSJN 'Arriola' / 'Vega Giménez'); 3) congruencia entre peso bruto en comisaría y peso neto en laboratorio.",
        "search_query": "estupefacientes ley 23737 pericia quimica tenencia consumo Arriola",
    },
    {
        "id": "plazo_razonable_demora",
        "severity": "media",
        "title": "Indicios de dilación indebida / plazo razonable o prescripción",
        "pattern": r"elevaci[oó]n\s+a\s+juicio|prescripci[oó]n|inactividad|paralizado|dilaci[oó]n|plazo\s+razonable",
        "planteo": "Verificar fechas entre el hecho, primer llamado a indagatoria, requerimiento de elevación y citación a juicio (art. 67 CP + CSJN 'Mattei', 'Price', 'Farina').",
        "search_query": "plazo razonable prescripcion art 67 Mattei Farina",
    },
]

DATE_PATTERNS = [
    re.compile(r"\b(\d{1,2}[/\-]\d{1,2}[/\-](?:19|20)\d{2})\b"),
    re.compile(
        r"\b(\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)\s+de\s+(?:19|20)\d{2})\b",
        re.I,
    ),
]


def _extract_timeline_from_pages(pages: list[dict[str, Any]], file_name: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for p in pages:
        pnum = int(p.get("page_number", 1))
        text = p.get("text") or ""
        if not text:
            continue
        for pat in DATE_PATTERNS:
            for m in pat.finditer(text):
                dt_str = m.group(1)
                key = (dt_str.lower(), pnum)
                if key in seen:
                    continue
                seen.add(key)
                s = max(0, m.start() - 90)
                e = min(len(text), m.end() + 180)
                excerpt = re.sub(r"\s+", " ", text[s:e]).strip()
                events.append(
                    {
                        "date_text": dt_str,
                        "file_name": file_name,
                        "page_number": pnum,
                        "excerpt": excerpt,
                    }
                )
                if len(events) >= 40:
                    return events
    return events


def _scan_nullity_flags(pages: list[dict[str, Any]], file_name: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for rule in NULLITY_RULES:
        rx = re.compile(rule["pattern"], re.I)
        matched_pages: list[int] = []
        best_excerpt = ""
        for p in pages:
            pnum = int(p.get("page_number", 1))
            txt = p.get("text") or ""
            m = rx.search(txt)
            if m:
                matched_pages.append(pnum)
                if not best_excerpt:
                    s = max(0, m.start() - 90)
                    e = min(len(txt), m.end() + 170)
                    best_excerpt = re.sub(r"\s+", " ", txt[s:e]).strip()
        if matched_pages:
            findings.append(
                {
                    "id": rule["id"],
                    "severity": rule["severity"],
                    "title": rule["title"],
                    "file_name": file_name,
                    "pages": matched_pages[:10],
                    "excerpt": best_excerpt,
                    "planteo": rule["planteo"],
                    "search_query": rule["search_query"],
                }
            )
    return findings


def ingest_case_vault_file(
    case_id: int,
    file_name: str,
    file_bytes: bytes,
    doc_type: str = "expediente",
) -> dict[str, Any]:
    """Guarda un documento de expediente en data/causas_docs/{case_id}/, extrae texto+OCR y corre auditoría fáctica y de nulidades."""
    case_dir = VAULT_ROOT / str(case_id)
    case_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^\w\.\- áéíóúÁÉÍÓÚñÑ]", "_", Path(file_name).name).strip() or "documento.pdf"
    dest = case_dir / safe_name
    # Avoid overwriting different file with same name
    if dest.exists():
        stem, suf = dest.stem, dest.suffix
        dest = case_dir / f"{stem}_{int(len(file_bytes))}{suf}"
    dest.write_bytes(file_bytes)

    pages = extract_file_pages(dest, ocr_enabled=True, ocr_dpi=150, ocr_min_chars=40)
    full_text = "\n\n".join(p.get("text", "") for p in pages if p.get("text"))
    ocr_pages = sum(1 for p in pages if p.get("method") == "ocr")
    compact_pages = [
        {"page_number": p.get("page_number", i + 1), "text": p.get("text", ""), "method": p.get("method", "text")}
        for i, p in enumerate(pages)
    ]
    timeline = _extract_timeline_from_pages(compact_pages, dest.name)
    nullities = _scan_nullity_flags(compact_pages, dest.name)

    rel_path = str(dest.relative_to(PROJECT_ROOT)).replace("\\", "/")
    now = utc_now()

    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO case_documents (
                case_id, file_path, file_name, doc_type, size_bytes, total_pages, pages_ocr,
                extracted_text, pages_json, timeline_json, nullity_flags_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case_id,
                rel_path,
                dest.name,
                doc_type,
                len(file_bytes),
                len(pages),
                ocr_pages,
                full_text,
                json.dumps(compact_pages, ensure_ascii=False),
                json.dumps(timeline, ensure_ascii=False),
                json.dumps(nullities, ensure_ascii=False),
                now,
            ),
        )
        doc_id = cur.lastrowid

    return {
        "id": doc_id,
        "case_id": case_id,
        "file_name": dest.name,
        "file_path": rel_path,
        "doc_type": doc_type,
        "size_bytes": len(file_bytes),
        "total_pages": len(pages),
        "pages_ocr": ocr_pages,
        "timeline_count": len(timeline),
        "nullity_flags_count": len(nullities),
        "timeline": timeline,
        "nullity_flags": nullities,
        "created_at": now,
    }


def get_case_vault_overview(case_id: int) -> dict[str, Any]:
    """Devuelve documentos, línea de tiempo consolidada, alertas de nulidades y doctrina sugerida para una causa."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, case_id, file_path, file_name, doc_type, size_bytes, total_pages, pages_ocr,
                   timeline_json, nullity_flags_json, created_at,
                   substr(extracted_text, 1, 4000) AS sample_text
            FROM case_documents
            WHERE case_id = ?
            ORDER BY id DESC
            """,
            (case_id,),
        ).fetchall()

    docs: list[dict[str, Any]] = []
    all_timeline: list[dict[str, Any]] = []
    all_flags: list[dict[str, Any]] = []
    combined_sample: list[str] = []

    for r in rows:
        tl = json.loads(r["timeline_json"] or "[]")
        fl = json.loads(r["nullity_flags_json"] or "[]")
        docs.append(
            {
                "id": r["id"],
                "case_id": r["case_id"],
                "file_name": r["file_name"],
                "file_path": r["file_path"],
                "doc_type": r["doc_type"],
                "size_bytes": r["size_bytes"],
                "total_pages": r["total_pages"],
                "pages_ocr": r["pages_ocr"],
                "timeline_count": len(tl),
                "nullity_flags_count": len(fl),
                "created_at": r["created_at"],
            }
        )
        for ev in tl:
            all_timeline.append({**ev, "vault_doc_id": r["id"]})
        for f in fl:
            all_flags.append({**f, "vault_doc_id": r["id"]})
        if r["sample_text"]:
            combined_sample.append(r["sample_text"])

    # Deduplicate flags by id keeping all pages
    merged_flags: dict[str, dict[str, Any]] = {}
    for f in all_flags:
        fid = f["id"]
        if fid not in merged_flags:
            merged_flags[fid] = dict(f)
        else:
            existing_p = set(merged_flags[fid].get("pages", []))
            merged_flags[fid]["pages"] = sorted(existing_p | set(f.get("pages", [])))[:12]

    # Cross-reference vault issues with user's 644+ book library
    suggested_doctrine: list[dict[str, Any]] = []
    if merged_flags:
        top_queries = [f["search_query"] for f in list(merged_flags.values())[:2]]
        q = " ".join(top_queries)
        suggested_doctrine = hybrid_search(query=q, mode="hybrid", limit=6)["results"]
    elif combined_sample:
        ents = extract_legal_entities("\n".join(combined_sample)[:12000], "expediente.pdf")
        insts = ents.get("institutes", [])
        if insts:
            suggested_doctrine = hybrid_search(query=" ".join(insts[:4]), mode="hybrid", limit=6)["results"]

    return {
        "case_id": case_id,
        "documents": docs,
        "timeline": all_timeline[:60],
        "nullity_flags": list(merged_flags.values()),
        "suggested_doctrine": suggested_doctrine,
    }


def search_within_case_vault(case_id: int, query: str) -> list[dict[str, Any]]:
    """Busca exclusivamente dentro de los PDFs/documentos subidos a la bóveda de esta causa."""
    q = (query or "").strip()
    if not q:
        return []
    rx = re.compile(re.escape(q), re.I)
    hits: list[dict[str, Any]] = []
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, file_name, pages_json FROM case_documents WHERE case_id = ?",
            (case_id,),
        ).fetchall()
    for r in rows:
        pages = json.loads(r["pages_json"] or "[]")
        for p in pages:
            txt = p.get("text") or ""
            m = rx.search(txt)
            if m:
                s = max(0, m.start() - 100)
                e = min(len(txt), m.end() + 180)
                snippet = re.sub(r"\s+", " ", txt[s:e]).strip()
                hits.append(
                    {
                        "vault_doc_id": r["id"],
                        "file_name": r["file_name"],
                        "page_number": p.get("page_number", 1),
                        "snippet": snippet,
                    }
                )
    return hits[:40]


def delete_case_vault_file(case_id: int, vault_doc_id: int) -> bool:
    with db_session() as conn:
        row = conn.execute(
            "SELECT file_path FROM case_documents WHERE id = ? AND case_id = ?",
            (vault_doc_id, case_id),
        ).fetchone()
        if not row:
            return False
        fp = (PROJECT_ROOT / row["file_path"]).resolve()
        if fp.exists() and VAULT_ROOT.resolve() in fp.parents:
            try:
                fp.unlink()
            except Exception:
                pass
        conn.execute("DELETE FROM case_documents WHERE id = ? AND case_id = ?", (vault_doc_id, case_id))
    return True
