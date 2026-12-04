"""Conector controlado a Fuentes Jurídicas Oficiales Online de Argentina + Importador local auditable."""
from __future__ import annotations

import hashlib
import re
import urllib.parse
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from .config import ONLINE_SOURCES_DIR, ensure_data_dirs
from .database import db_session, insert_document_pages_and_entities, utc_now
from .extractors import compute_sha256, extract_file_pages
from .legal_ner import clean_title_from_filename, extract_legal_entities

OFFICIAL_PORTALS: list[dict[str, Any]] = [
    {
        "id": "saij",
        "name": "SAIJ — Sistema Argentino de Información Jurídica",
        "scope": "Legislación Nacional/Provincial, Jurisprudencia y Doctrina Oficial",
        "base_url": "http://www.saij.gob.ar",
        "search_template": "http://www.saij.gob.ar/buscador?r=tema:{q}",
    },
    {
        "id": "infoleg",
        "name": "InfoLEG — Información Legislativa Oficial",
        "scope": "Textos actualizados de Código Penal, CPPN, CPPF, Ley 23.737, Ley 24.660",
        "base_url": "https://servicios.infoleg.gob.ar",
        "search_template": "https://servicios.infoleg.gob.ar/infolegInternet/buscarNormas.do?texto={q}",
    },
    {
        "id": "csjn",
        "name": "CSJN — Buscador de Jurisprudencia Corte Suprema",
        "scope": "Fallos completos y sumarios de la Corte Suprema de Justicia de la Nación",
        "base_url": "https://sjconsulta.csjn.gov.ar/sjconsulta/consultaSumarios/buscar.html",
        "search_template": "https://sjconsulta.csjn.gov.ar/sjconsulta/consultaSumarios/buscar.html",
    },
    {
        "id": "juba",
        "name": "JUBA — Jurisprudencia SCBA y TCPBA (Provincia de Buenos Aires)",
        "scope": "Fallos de Suprema Corte PBA, Tribunal de Casación Penal PBA y Cámaras",
        "base_url": "https://juba.scba.gov.ar/Busquedas.aspx",
        "search_template": "https://juba.scba.gov.ar/Busquedas.aspx",
    },
    {
        "id": "tsj_caba",
        "name": "TSJ CABA / iJuscaba — Jurisprudencia Ciudad de Buenos Aires",
        "scope": "Fallos del Tribunal Superior de Justicia y Cámara PCyF de CABA",
        "base_url": "https://jurisprudencia.tsjbaires.gov.ar/",
        "search_template": "https://jurisprudencia.tsjbaires.gov.ar/",
    },
    {
        "id": "mpf_cij",
        "name": "MPF / Boletines de Jurisprudencia Penal Federal y Nacional",
        "scope": "Dictámenes PGN, boletines CNCCC, CFCP y análisis CPPF",
        "base_url": "https://www.mpf.gob.ar/jurisprudencia/",
        "search_template": "https://www.mpf.gob.ar/?s={q}",
    },
]


async def search_saij_live(query: str, doc_type: str = "jurisprudencia", limit: int = 12) -> dict[str, Any]:
    """Consulta en vivo la API pública de búsqueda de SAIJ (solo lectura)."""
    q = (query or "").strip()
    if not q:
        return {"source": "SAIJ", "results": [], "portals": OFFICIAL_PORTALS}

    # SAIJ exposes a public JSON search endpoint used by saij.gob.ar
    saij_type_filter = {
        "jurisprudencia": "tipo-documento:jurisprudencia",
        "legislacion": "tipo-documento:legislacion",
        "doctrina": "tipo-documento:doctrina",
        "todos": "",
    }.get(doc_type, "")

    r_param = f"texto:{q}" if not saij_type_filter else f"{saij_type_filter} AND texto:{q}"
    url = "http://www.saij.gob.ar/busqueda"
    params = {"r": r_param, "o": 0, "p": limit, "f": "Total", "s": "", "v": "colapsada"}

    results: list[dict[str, Any]] = []
    live_error: str | None = None

    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers={"User-Agent": "LEX-PENAL-AR/1.0"}) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                ct = resp.headers.get("content-type", "")
                if "json" in ct:
                    data = resp.json()
                    docs = (
                        data.get("searchResults", {}).get("documentResultList", [])
                        if isinstance(data, dict)
                        else []
                    )
                    for item in docs[:limit]:
                        abstract = item.get("documentAbstract", "")
                        if isinstance(abstract, str) and abstract.startswith("{"):
                            try:
                                import json
                                parsed = json.loads(abstract)
                                doc_data = parsed.get("document", {}).get("metadata", {})
                                content_data = parsed.get("document", {}).get("content", {})
                                title = (
                                    content_data.get("titulo")
                                    or content_data.get("caratula")
                                    or doc_data.get("friendly-url-description")
                                    or item.get("uuid", "Documento SAIJ")
                                )
                                summary = (
                                    content_data.get("texto")
                                    or content_data.get("sintesis")
                                    or content_data.get("sumario")
                                    or ""
                                )
                                friendly = doc_data.get("friendly-url-description", "")
                                uuid = doc_data.get("uuid") or item.get("uuid", "")
                                doc_url = f"http://www.saij.gob.ar/{friendly}-{uuid}" if friendly and uuid else f"http://www.saij.gob.ar/docs-f/fallos/{uuid}"
                                results.append(
                                    {
                                        "title": str(title)[:240],
                                        "type": doc_data.get("document-content-type", doc_type),
                                        "date": content_data.get("fecha", ""),
                                        "court": content_data.get("tribunal", content_data.get("organismo", "SAIJ")),
                                        "summary": re.sub(r"<[^>]+>", " ", str(summary))[:450],
                                        "url": doc_url,
                                        "source": "SAIJ (Oficial Online)",
                                    }
                                )
                            except Exception:
                                continue
    except Exception as exc:
        live_error = f"No se pudo conectar en vivo con SAIJ ({type(exc).__name__}): podés abrir los portales oficiales directos abajo o pegar cualquier URL oficial para importarla."

    encoded_q = urllib.parse.quote(q)
    direct_links = [
        {
            "id": p["id"],
            "name": p["name"],
            "scope": p["scope"],
            "url": p["search_template"].format(q=encoded_q),
        }
        for p in OFFICIAL_PORTALS
    ]

    return {
        "query": q,
        "source": "SAIJ",
        "live_error": live_error,
        "results": results,
        "official_links": direct_links,
    }


async def import_official_url_to_local_db(url: str, custom_title: str = "", category: str = "jurisprudencia") -> dict[str, Any]:
    """Descarga un fallo/norma de una URL pública oficial, la guarda en fuentes_online y la indexa inmediatamente."""
    ensure_data_dirs()
    url = (url or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("La URL debe comenzar con http:// o https://")

    async with httpx.AsyncClient(timeout=25.0, follow_redirects=True, headers={"User-Agent": "LEX-PENAL-AR/1.0"}) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        content_bytes = resp.content
        ct = resp.headers.get("content-type", "").lower()

    is_pdf = "pdf" in ct or url.lower().endswith(".pdf")
    ext = ".pdf" if is_pdf else ".html"
    h = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    stamp = datetime.now().strftime("%Y%m%d")
    base_name = re.sub(r'[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ_\- ]+', "_", custom_title or f"fuente_online_{stamp}_{h}").strip()[:80]
    save_path = ONLINE_SOURCES_DIR / f"{base_name}_{h}{ext}"
    save_path.write_bytes(content_bytes)

    pages = extract_file_pages(save_path, ocr_enabled=False)
    full_text = "\n\n".join(p.get("text", "") for p in pages if p.get("text"))
    entities = extract_legal_entities(full_text, str(save_path), folder_default_category=category)
    title = custom_title.strip() or clean_title_from_filename(save_path.name)
    sha = compute_sha256(save_path)
    st = save_path.stat()

    with db_session() as conn:
        ex = conn.execute("SELECT id FROM documents WHERE file_path = ?", (str(save_path.resolve()),)).fetchone()
        if ex:
            doc_id = ex["id"]
        else:
            cur = conn.execute(
                """
                INSERT INTO documents (file_path, file_name, folder_label, source_origin, extension, size_bytes, sha256, mtime, title, category, status, created_at)
                VALUES (?, ?, 'Fuentes Oficiales Online Guardadas', 'online', ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    str(save_path.resolve()),
                    save_path.name,
                    ext,
                    st.st_size,
                    sha,
                    st.st_mtime,
                    title,
                    entities.get("category", category),
                    utc_now(),
                ),
            )
            doc_id = cur.lastrowid

        insert_document_pages_and_entities(
            conn=conn,
            doc_id=doc_id,
            title=title,
            category=entities.get("category", category),
            pages=pages,
            entities=entities,
        )

    return {
        "document_id": doc_id,
        "title": title,
        "saved_path": str(save_path),
        "pages": len(pages),
        "source_url": url,
        "origin": "online",
    }
