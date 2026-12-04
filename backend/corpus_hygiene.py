"""Higiene del Corpus Jurídico: clasificación de authority_tier (1/2/3), extracción de pub_year y limpieza de ruido no penal."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .config import DATA_DIR
from .database import db_session, init_db

NON_PENAL_TITLE_RX = re.compile(
    r"anarquismo|juda[ií]smo|masoner[ií]a|antropolog[ií]a|archivo_americano|sicam|afip|anses|"
    r"monotributo|jubilaci[oó]n|previsional|sucesiones|belluscio|concursos\s+y\s+quiebras|"
    r"derecho\s+comercial|contrato\s+de\s+trabajo|derecho\s+laboral|derecho\s+de\s+familia|"
    r"alimentos\s+hijos|divorcio|propiedad\s+horizontal|locaciones\s+urbanas|sociedades\s+comerciales|"
    r"derecho\s+tributario\s+provincial|impuesto\s+a\s+las\s+ganancias|novela|poes[ií]a|cocina|recetas",
    re.I,
)

TIER1_RX = re.compile(
    r"c[oó]digo\s+penal|c[oó]digo\s+procesal\s+penal|cppf|cppn|cppba|cppcaba|ley\s+24\.?660|ley\s+12\.?256|"
    r"ley\s+23\.?737|ley\s+24\.?390|ley\s+27\.?372|ley\s+26\.?485|ley\s+14\.?543|constituci[oó]n|"
    r"csjn|corte\s+suprema|corte\s*idh|corte\s+interamericana|cfcp|cnccc|tcpba|scba|tsj\s+caba|"
    r"zaffaroni|maier|binder|roxin|jakobs|ferrajoli|cafferata|pastor|donna|bacigalupo|sancinetti|"
    r"rusconi|ledesma|bertolino|jauchen|clari[aá]\s+olmedo|alagia|slokar|soler|creus|font[aá]n\s+balestra|"
    r"plenario|jurisprudencia\s+y\s+fuentes\s+oficiales|pensamiento\s+penal|procuvin|resoluci[oó]n\s+pgn",
    re.I,
)

YEAR_RX = re.compile(r"\b(19[6-9]\d|20[0-2]\d)\b")


def classify_document(title: str, file_name: str, folder_label: str, category: str) -> tuple[int, int | None]:
    """Retorna (authority_tier, pub_year). Tier 1 = máxima autoridad; 2 = estándar; 3 = no jurídico / cuarentena."""
    blob = f"{title} {file_name} {folder_label}"
    years = [int(y) for y in YEAR_RX.findall(blob) if 1970 <= int(y) <= 2027]
    pub_year = max(years) if years else None

    if NON_PENAL_TITLE_RX.search(blob):
        return 3, pub_year

    if category in ("legislacion", "jurisprudencia") or TIER1_RX.search(blob):
        return 1, pub_year

    # Si está en 00_Revisar y no menciona nada penal/jurídico en el título, revisar si es ruido
    if "00_revisar" in (folder_label or "").lower():
        legal_hint = re.search(
            r"penal|procesal|derecho|ley|c[oó]digo|delito|juicio|prueba|garant|constituc|fallo|sentencia|"
            r"c[aá]mara|juez|fiscal|defensa|imputad|criminolog|pericia|forense|jur[ií]dic|recurso|casaci[oó]n|"
            r"prisi[oó]n|libertad|nulidad|habeas|h[aá]beas|ejecuc|estupefac|v[ií]ctima|homicidio|robo|dolo",
            blob,
            re.I,
        )
        if not legal_hint:
            return 3, pub_year

    return 2, pub_year


def run_corpus_hygiene() -> dict[str, Any]:
    """Aplica clasificación de authority_tier, pub_year y source_url desde harvest_manifest sobre toda la DB."""
    init_db()
    manifest_items: dict[str, Any] = {}
    manifest_file = DATA_DIR / "harvest_manifest.json"
    if manifest_file.exists():
        try:
            manifest_items = json.loads(manifest_file.read_text(encoding="utf-8")).get("items", {})
        except Exception:
            manifest_items = {}

    counts = {1: 0, 2: 0, 3: 0}
    years_found = 0

    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, file_path, file_name, folder_label, title, category FROM documents WHERE status = 'done'"
        ).fetchall()
        updates: list[tuple[int, int | None, str, int]] = []
        for r in rows:
            tier, yr = classify_document(r["title"], r["file_name"], r["folder_label"], r["category"])
            rel = (r["file_path"] or "").replace("\\", "/")
            meta = manifest_items.get(rel, {})
            if meta.get("authority_tier") in (1, 2, 3):
                tier = int(meta["authority_tier"])
            src_url = str(meta.get("article_url") or meta.get("url") or "")
            counts[tier] = counts.get(tier, 0) + 1
            if yr:
                years_found += 1
            updates.append((tier, yr, src_url, int(r["id"])))

        conn.executemany(
            "UPDATE documents SET authority_tier = ?, pub_year = ?, source_url = ? WHERE id = ?",
            updates,
        )

    return {
        "total_classified": sum(counts.values()),
        "tier_1_alta_autoridad": counts[1],
        "tier_2_doctrina_y_modelos": counts[2],
        "tier_3_cuarentena_no_juridica": counts[3],
        "docs_with_pub_year": years_found,
    }
