"""Explorador de Códigos y Leyes Penales Artículo por Artículo (100% Offline) + Cruce en vivo con la Biblioteca."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .config import DATA_DIR
from .database import db_session, deserialize_doc_row

CODES_JSON_PATH = DATA_DIR / "codes_structured.json"
_CODES_CACHE: dict[str, Any] | None = None
_CODES_MTIME: float = 0.0

CODE_ALIASES: dict[str, str] = {
    "cp": "CP",
    "codigo penal": "CP",
    "código penal": "CP",
    "11179": "CP",
    "11.179": "CP",
    "cppn": "CPPN",
    "23984": "CPPN",
    "23.984": "CPPN",
    "cppf": "CPPF",
    "27063": "CPPF",
    "27.063": "CPPF",
    "cppba": "CPPBA",
    "cpp pba": "CPPBA",
    "11922": "CPPBA",
    "11.922": "CPPBA",
    "cppcaba": "CPPCABA",
    "cpp caba": "CPPCABA",
    "2303": "CPPCABA",
    "ley 2303": "CPPCABA",
    "24660": "LEY_24660",
    "24.660": "LEY_24660",
    "ley 24660": "LEY_24660",
    "ley 24.660": "LEY_24660",
    "12256": "LEY_12256",
    "12.256": "LEY_12256",
    "ley 12256": "LEY_12256",
    "ley 12.256": "LEY_12256",
    "23737": "LEY_23737",
    "23.737": "LEY_23737",
    "estupefacientes": "LEY_23737",
    "24390": "LEY_24390",
    "24.390": "LEY_24390",
    "27372": "LEY_27372",
    "27.372": "LEY_27372",
    "26485": "LEY_26485",
    "26.485": "LEY_26485",
    "27401": "LEY_27401",
    "27.401": "LEY_27401",
}


def _parse_articles_local(full_text: str) -> list[dict[str, str]]:
    text = re.sub(r"\r\n?", "\n", full_text)
    text = re.sub(r"[ \t]+", " ", text)
    pattern = re.compile(
        r"(?im)^(?:ART[IÍ]CULO|ART\.?)\s+(\d+(?:\s*(?:bis|ter|quater|quinquies|sexies|septies|octies|°|º))?)\s*[\.\-°º:\u2014]*\s*(.*)$"
    )
    matches = list(pattern.finditer(text))
    if len(matches) < 10:
        return []
    articles: list[dict[str, str]] = []
    seen: set[str] = set()
    for idx, m in enumerate(matches):
        raw_num = re.sub(r"[°º]", "", m.group(1)).strip()
        raw_num = re.sub(r"\s+", " ", raw_num)
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if len(body) > 10000:
            body = body[:10000].rstrip() + "…"
        key = raw_num.lower()
        if key in seen and len(body) < 120:
            continue
        seen.add(key)
        articles.append({"number": raw_num, "heading": m.group(2).strip()[:140], "text": body})
    return articles


def backfill_missing_codes_from_local_db() -> dict[str, int]:
    """Si algún código provincial (CPPBA, CPPCABA, Ley 12.256) no pudo bajarse online, lo extrae desde los libros locales indexados."""
    data = _load_codes_raw()
    targets = [
        ("CPPBA", "Código Procesal Penal de la Provincia de Buenos Aires (Ley 11.922)", "PBA", "%11.922%", "%procesal penal%buenos aires%"),
        ("LEY_12256", "Ley 12.256 — Ejecución Penal PBA", "PBA", "%12.256%", "%12256%"),
        ("CPPCABA", "Código Procesal Penal de CABA (Ley 2303)", "CABA", "%2303%", "%procesal penal%ciudad%"),
    ]
    filled: dict[str, int] = {}
    changed = False
    with db_session() as conn:
        for cid, name, jur, pat1, pat2 in targets:
            existing = data.get(cid)
            if existing and existing.get("article_count", 0) >= 30:
                continue
            rows = conn.execute(
                """
                SELECT id, title FROM documents
                WHERE status = 'done'
                  AND (LOWER(title) LIKE LOWER(?) OR LOWER(title) LIKE LOWER(?) OR LOWER(file_name) LIKE LOWER(?))
                ORDER BY CASE WHEN category = 'legislacion' THEN 0 ELSE 1 END, total_pages ASC
                LIMIT 6
                """,
                (pat1, pat2, pat1),
            ).fetchall()
            best_arts: list[dict[str, str]] = []
            best_title = ""
            for r in rows:
                pages = conn.execute(
                    "SELECT text FROM pages WHERE document_id = ? ORDER BY page_number ASC",
                    (r["id"],),
                ).fetchall()
                full = "\n".join(p["text"] for p in pages if p["text"])
                arts = _parse_articles_local(full)
                if len(arts) > len(best_arts):
                    best_arts = arts
                    best_title = r["title"]
            if len(best_arts) >= 20:
                data[cid] = {
                    "code_id": cid,
                    "name": name,
                    "jurisdiction": jur,
                    "source_url": f"Biblioteca local: {best_title}",
                    "updated_at": "local",
                    "article_count": len(best_arts),
                    "articles": best_arts,
                }
                filled[cid] = len(best_arts)
                changed = True

    if changed:
        CODES_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        CODES_JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        global _CODES_CACHE, _CODES_MTIME
        _CODES_CACHE = data
        _CODES_MTIME = CODES_JSON_PATH.stat().st_mtime
    return filled


def _load_codes_raw() -> dict[str, Any]:
    global _CODES_CACHE, _CODES_MTIME
    if not CODES_JSON_PATH.exists():
        return {}
    mt = CODES_JSON_PATH.stat().st_mtime
    if _CODES_CACHE is None or mt != _CODES_MTIME:
        try:
            _CODES_CACHE = json.loads(CODES_JSON_PATH.read_text(encoding="utf-8"))
            _CODES_MTIME = mt
        except Exception:
            _CODES_CACHE = {}
    return _CODES_CACHE or {}


def list_available_codes() -> list[dict[str, Any]]:
    data = _load_codes_raw()
    out: list[dict[str, Any]] = []
    for cid, c in data.items():
        if c.get("article_count", 0) <= 0:
            continue
        out.append(
            {
                "code_id": cid,
                "name": c.get("name", cid),
                "jurisdiction": c.get("jurisdiction", "NACIONAL"),
                "article_count": c.get("article_count", 0),
                "updated_at": c.get("updated_at", ""),
                "source_url": c.get("source_url", ""),
            }
        )
    order = {"CP": 0, "CPPF": 1, "CPPN": 2, "CPPBA": 3, "CPPCABA": 4, "LEY_24660": 5, "LEY_12256": 6, "LEY_23737": 7}
    out.sort(key=lambda x: (order.get(x["code_id"], 50), x["code_id"]))
    return out


def parse_article_shortcut(query: str) -> tuple[str | None, str | None]:
    """Detecta atajos humanos como 'art 210 cppf', '166 cp', 'art. 67', '336 cppba'."""
    q = (query or "").strip().lower()
    if not q:
        return None, None
    detected_code = None
    for alias, cid in sorted(CODE_ALIASES.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"\b{re.escape(alias)}\b", q):
            detected_code = cid
            break
    m_num = re.search(r"(?:art(?:[ií]culo)?\.?\s*)?(\d+(?:\s*(?:bis|ter|quater|quinquies))?)\b", q)
    art_num = re.sub(r"\s+", " ", m_num.group(1)).strip() if m_num else None
    return detected_code, art_num


def search_codes(query: str = "", code_id: str = "ALL", limit: int = 25) -> dict[str, Any]:
    data = _load_codes_raw()
    q = (query or "").strip()
    target_code = code_id if code_id and code_id != "ALL" else None
    shortcut_code, shortcut_art = parse_article_shortcut(q)
    if not target_code and shortcut_code:
        target_code = shortcut_code

    codes_to_scan = [target_code] if (target_code and target_code in data) else list(data.keys())
    results: list[dict[str, Any]] = []

    q_lower = q.lower()
    # 1. Exact article match first
    if shortcut_art:
        for cid in codes_to_scan:
            c = data.get(cid, {})
            for art in c.get("articles", []):
                if art["number"].lower() == shortcut_art.lower():
                    results.append(
                        {
                            "code_id": cid,
                            "code_name": c.get("name", cid),
                            "jurisdiction": c.get("jurisdiction", ""),
                            "number": art["number"],
                            "heading": art["heading"],
                            "text": art["text"],
                            "exact": True,
                        }
                    )

    # 2. Browse first articles if empty query
    if not q:
        for cid in codes_to_scan[:1] if target_code else codes_to_scan[:3]:
            c = data.get(cid, {})
            for art in c.get("articles", [])[:limit]:
                results.append(
                    {
                        "code_id": cid,
                        "code_name": c.get("name", cid),
                        "jurisdiction": c.get("jurisdiction", ""),
                        "number": art["number"],
                        "heading": art["heading"],
                        "text": art["text"],
                        "exact": False,
                    }
                )
        return {"query": q, "code_id": target_code or "ALL", "total": len(results[:limit]), "results": results[:limit]}

    # 3. Full-text match inside articles
    # Remove code alias words so "art 210 cppf" doesn't fail text matching
    clean_terms = [
        t for t in re.findall(r"[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9]+", q_lower)
        if len(t) >= 3 and t not in ("art", "articulo", "artículo", "ley", "codigo", "código", "cppf", "cppn", "cppba", "cppcaba")
    ]
    if clean_terms and len(results) < limit:
        seen_keys = {(r["code_id"], r["number"]) for r in results}
        scored: list[tuple[int, dict[str, Any]]] = []
        for cid in codes_to_scan:
            c = data.get(cid, {})
            for art in c.get("articles", []):
                key = (cid, art["number"])
                if key in seen_keys:
                    continue
                hay = (art["number"] + " " + art["heading"] + " " + art["text"]).lower()
                hits = sum(1 for t in clean_terms if t in hay)
                if hits == len(clean_terms) or (len(clean_terms) >= 3 and hits >= len(clean_terms) - 1):
                    score = hits * 10 + (5 if q_lower in hay else 0)
                    scored.append(
                        (
                            score,
                            {
                                "code_id": cid,
                                "code_name": c.get("name", cid),
                                "jurisdiction": c.get("jurisdiction", ""),
                                "number": art["number"],
                                "heading": art["heading"],
                                "text": art["text"],
                                "exact": False,
                            },
                        )
                    )
        scored.sort(key=lambda x: -x[0])
        for _, item in scored[: max(limit - len(results), 0)]:
            results.append(item)

    return {"query": q, "code_id": target_code or "ALL", "total": len(results[:limit]), "results": results[:limit]}


def get_article_with_library_crossref(code_id: str, article_num: str, limit: int = 10) -> dict[str, Any] | None:
    """Devuelve un artículo exacto + todas las páginas de la biblioteca/jurisprudencia que lo comentan o citan."""
    data = _load_codes_raw()
    c = data.get(code_id)
    if not c:
        return None
    target = None
    for art in c.get("articles", []):
        if art["number"].lower() == article_num.strip().lower():
            target = art
            break
    if not target:
        return None

    # Cross-reference with user's indexed books & harvested jurisprudence via FTS5
    code_hint = {
        "CP": '"código penal" OR "CP"',
        "CPPN": '"CPPN" OR "23.984"',
        "CPPF": '"CPPF" OR "27.063"',
        "CPPBA": '"CPPBA" OR "11.922"',
        "CPPCABA": '"CPPCABA" OR "2303"',
        "LEY_24660": '"24.660" OR "24660"',
        "LEY_12256": '"12.256" OR "12256"',
        "LEY_23737": '"23.737" OR "23737"',
        "LEY_24390": '"24.390" OR "24390"',
    }.get(code_id, f'"{code_id}"')

    num_clean = target["number"]
    fts_expr = f'("art. {num_clean}" OR "art {num_clean}" OR "artículo {num_clean}" OR "articulo {num_clean}") AND ({code_hint})'

    refs: list[dict[str, Any]] = []
    with db_session() as conn:
        try:
            rows = conn.execute(
                """
                SELECT f.document_id, f.page_number,
                       snippet(pages_fts, 7, '<mark>', '</mark>', ' … ', 34) AS snippet,
                       d.title, d.category, d.authors, d.folder_label, d.total_pages, d.authority_tier
                FROM pages_fts f
                JOIN documents d ON d.id = f.document_id
                WHERE pages_fts MATCH ? AND d.status = 'done' AND COALESCE(d.authority_tier, 2) <= 2
                ORDER BY COALESCE(d.authority_tier, 2) ASC, bm25(pages_fts) ASC
                LIMIT ?
                """,
                (fts_expr, limit * 2),
            ).fetchall()
            per_doc: dict[int, int] = {}
            for r in rows:
                did = int(r["document_id"])
                if per_doc.get(did, 0) >= 2:
                    continue
                per_doc[did] = per_doc.get(did, 0) + 1
                doc = deserialize_doc_row(r)
                refs.append(
                    {
                        "document_id": did,
                        "page_number": int(r["page_number"]),
                        "title": doc["title"],
                        "category": doc["category"],
                        "authors": doc.get("authors", []),
                        "folder_label": doc["folder_label"],
                        "total_pages": doc["total_pages"],
                        "snippet": r["snippet"],
                    }
                )
                if len(refs) >= limit:
                    break
        except Exception:
            pass

    return {
        "code_id": code_id,
        "code_name": c.get("name", code_id),
        "jurisdiction": c.get("jurisdiction", ""),
        "source_url": c.get("source_url", ""),
        "article": target,
        "library_references": refs,
    }
