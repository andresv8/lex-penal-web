"""Verificador de Escritos Forenses ('Abogado del Diablo'), Cuaderno de Audiencia Oral y Backup de Estudio."""
from __future__ import annotations

import io
import json
import re
import zipfile
from datetime import datetime
from typing import Any

from .calculators import calculate_prescription, calculate_preventive_detention
from .case_vault import get_case_vault_overview
from .codes_service import _load_codes_raw
from .database import db_session, deserialize_case_row
from .procedural_knowledge import get_stage_node
from .real_cases_db import REAL_LEADING_CASES, get_leading_cases_by_ids
from .semantic_index import hybrid_search

# Matriz de contraargumentos reales que suelen oponer Fiscalías y Jueces + Blindaje defensivo
DEVILS_ADVOCATE_PLAYBOOKS: list[dict[str, Any]] = [
    {
        "triggers": r"excarcel|prisi[oó]n\s+preventiva|cese\s+de\s+prisi|art\.?\s*210|morige|domiciliaria",
        "objection": "La Fiscalía/Juez opondrá la gravedad del hecho, la escala penal en expectativa (pena no excarcelable en abstracto) y presunto riesgo de fuga o entorpecimiento sobre testigos.",
        "shield": "Blindar con 3 pilares: 1) CSJN 'Loyo Fraire' y Plenario 'Díaz Bessone' (la escala penal NO constituye presunción iure et de iure de fuga); 2) art. 210 CPPF vigente en todo el país (obligación judicial de descartar motivadamente las 10 medidas menos gravosas: promesa, caución real/personal, prohibición de acercamiento, vigilancia electrónica); 3) prueba documental concreta de arraigo (domicilio verificable, recibo de sueldo/trabajo, grupo familiar a cargo).",
    },
    {
        "triggers": r"nulidad|exclusi[oó]n\s+probatoria|requisa|allanamiento|secuestro|cadena\s+de\s+custodia|celular",
        "objection": "La Fiscalía alegará 'urgencia operativa', 'flagrancia', 'actitud sospechosa previa', 'consentimiento del morador' o 'principio de trascendencia' (no hay nulidad por la nulidad misma).",
        "shield": "Blindar demostrando el perjuicio concreto a una garantía constitucional (art. 18 CN, nulidad absoluta e insanable): 1) citar CSJN 'Daray', 'Fernández Prieto' y 'Peralta Cano' (las circunstancias previas habilitantes deben constar objetivamente ANTES del procedimiento, no justificarse ex post con el hallazgo); 2) en allanamientos, CSJN 'Fiorentino' y 'Rayford' (el silencio o franquear el paso ante personal armado NO es consentimiento válido); 3) pedir explícitamente el efecto expansivo (fruto del árbol envenenado) detallando cada acto consecuente que debe caer.",
    },
    {
        "triggers": r"prescrip|plazo\s+razonable|insubsistencia|inactividad|art\.?\s*67|sobreseimiento",
        "objection": "La Fiscalía sostendrá que existió un acto interruptivo reciente (art. 67 CP), que la complejidad de la causa justifica la demora o que la defensa contribuyó con planteos dilatorios.",
        "shield": "Blindar con una línea cronológica fechada exacta: 1) demostrar que entre el último acto interruptivo taxativo del art. 67 CP (interpretación restrictiva, CSJN 'Farina') y hoy no medió otro acto válido; 2) acreditar con constancias de foja que la parálisis es 100% estatal y la defensa no generó incidentes dilatorios (CSJN 'Mattei', 'Mozzatti', 'Price', Corte IDH 'Suárez Rosero').",
    },
    {
        "triggers": r"probation|suspensi[oó]n\s+del\s+juicio|art\.?\s*76\s*bis",
        "objection": "La Fiscalía dictaminará negativamente por escala penal superior a 3 años, por política criminal, o invocando CSJN 'Góngora' si hay componente de violencia de género.",
        "shield": "Blindar: 1) citar CSJN 'Acosta' (Fallos 331:858, tesis amplia: procede si es viable la condena condicional del art. 26 CP); 2) recordar que la oposición fiscal NO es vinculante si carece de fundamentación lógica y razonable (control de legalidad judicial); 3) ofrecer reparación económica razonable en la medida de las posibilidades reales del imputado y reglas de conducta concretas.",
    },
    {
        "triggers": r"casaci[oó]n|apelaci[oó]n|recurso|arbitrariedad|in\s+dubio\s+pro\s+reo|condena",
        "objection": "La Cámara/Fiscalía intentará declarar inadmisible el recurso por tratarse de 'cuestiones de hecho y prueba' o 'mera discrepancia valorativa' con el tribunal de juicio.",
        "shield": "Blindar invocando expresamente CSJN 'Casal' (Fallos 328:3399, teoría del máximo rendimiento) y art. 8.2.h CADH / Corte IDH 'Herrera Ulloa' y 'Mohamed': el tribunal revisor está obligado a revisar íntegramente hechos, prueba y derecho, salvo lo estrictamente ligado a la inmediación irreproducible. Señalar arbitrariedad fáctica concreta (prueba dirimente omitida o contradicción lógica) y mantener la Reserva del Caso Federal (art. 14 Ley 48).",
    },
    {
        "triggers": r"ejecuci[oó]n\s+penal|24\.?660|12\.?256|salidas\s+transitorias|libertad\s+condicional|est[ií]mulo\s+educativo|art\.?\s*56\s*bis",
        "objection": "El Juzgado/Fiscalía invocará la prohibición objetiva del art. 14 CP / art. 56 bis Ley 24.660 / art. 100 Ley 12.256 o un informe criminológico desfavorable del Servicio Penitenciario.",
        "shield": "Blindar con 3 frentes: 1) verificar fecha del hecho (irretroactividad de la Ley 27.375 para hechos anteriores al 28/07/2017, art. 2 CP); 2) cuestionar la constitucionalidad de la exclusión automática por violar el fin resocializador (art. 5.6 CADH, art. 18 CN, CSJN 'Romero Cacharane'); 3) atacar dictámenes administrativos dogmáticos exigiendo control judicial pleno e informes interdisciplinarios fundados.",
    },
]


def audit_legal_brief(
    title: str,
    body_text: str,
    jurisdiction: str = "PBA",
    case_id: int | None = None,
) -> dict[str, Any]:
    """Audita un escrito penal: checklist formal, verificación de citas contra la base real y Abogado del Diablo."""
    text = (body_text or "").strip()
    combined = f"{title}\n{text}"
    low = combined.lower()

    # 1. Checklist de estructura forense
    checks = [
        ("Encabezado / Tribunal y Carátula", bool(re.search(r"se[ñn]or\s+juez|excma\.|tribunal|juzgado|v\.s\.|s\.\s*s\.", low))),
        ("Objeto procesal expreso", bool(re.search(r"\bobjeto\b|viene\s+a\s+solicitar|vengo\s+a\s+plantear|interpone", low))),
        ("Relato fáctico / Antecedentes", bool(re.search(r"\bhechos\b|\bantecedentes\b|surge\s+de\s+las\s+actuaciones|constancias", low))),
        ("Fundamentación normativa (arts. / leyes)", bool(re.search(r"art[ií]culo|art\.?\s*\d+|ley\s+\d+|constituci[oó]n|cadh|pidcp", low))),
        ("Cita de Doctrina o Jurisprudencia", bool(re.search(r"fallos|csjn|corte\s+idh|c[aá]mara|casaci[oó]n|zaffaroni|maier|binder|cafferata|pastor|p[aá]g\.", low))),
        ("Reserva del Caso Federal (art. 14 Ley 48)", bool(re.search(r"caso\s+federal|ley\s+48|recurso\s+extraordinario", low))),
        ("Petitorio concreto y numerado", bool(re.search(r"\bpetitorio\b|por\s+lo\s+expuesto|solicito\s+a\s+v\.s\.|proveer\s+de\s+conformidad", low))),
    ]
    structural_checks = [{"item": name, "ok": ok} for name, ok in checks]
    score = int(round((sum(1 for _, ok in checks if ok) / len(checks)) * 100))

    # 2. Verificación real de citas (fallos señeros + artículos de códigos + libros de tu biblioteca)
    verified_citations: list[dict[str, Any]] = []
    unverified_warnings: list[str] = []

    # Check leading cases mentioned
    leading_cases_iter = REAL_LEADING_CASES.values() if isinstance(REAL_LEADING_CASES, dict) else REAL_LEADING_CASES
    for lc in leading_cases_iter:
        short = lc["name"].split("(")[0].strip()
        surname = re.sub(r'^["\'“”]|["\'“”]$', "", short).split(",")[0].strip()
        if len(surname) >= 4 and re.search(rf"\b{re.escape(surname)}\b", combined, re.I):
            verified_citations.append(
                {
                    "type": "fallo_verificado",
                    "label": lc["name"],
                    "detail": f"{lc.get('court', '')} ({lc.get('year', '')}) — {lc.get('citation', '')}",
                }
            )

    # Check articles cited against codes_structured.json
    codes_data = _load_codes_raw()
    art_mentions = re.findall(r"art(?:[ií]culo)?\.?\s*(\d+(?:\s*bis)?)\s*(?:del\s+|de\s+la\s+)?(CPPF|CPPN|CPPBA|CPPCABA|CP\b|Ley\s*24\.?660|Ley\s*12\.?256|Ley\s*23\.?737|Ley\s*24\.?390)", combined, re.I)
    seen_arts: set[tuple[str, str]] = set()
    for num, code_raw in art_mentions[:15]:
        c_key = re.sub(r"\s+", "", code_raw.upper()).replace(".", "")
        c_map = {
            "CP": "CP", "CPPN": "CPPN", "CPPF": "CPPF", "CPPBA": "CPPBA", "CPPCABA": "CPPCABA",
            "LEY24660": "LEY_24660", "LEY12256": "LEY_12256", "LEY23737": "LEY_23737", "LEY24390": "LEY_24390",
        }.get(c_key, c_key)
        if (c_map, num) in seen_arts:
            continue
        seen_arts.add((c_map, num))
        c_obj = codes_data.get(c_map)
        if c_obj and c_obj.get("articles"):
            found = any(a["number"].lower() == num.lower() for a in c_obj["articles"])
            if found:
                verified_citations.append({"type": "articulo_verificado", "label": f"Art. {num} {c_map}", "detail": c_obj.get("name", c_map)})
            else:
                unverified_warnings.append(f"El Art. {num} de {c_map} no apareció en el texto oficial cargado — verificá la numeración exacta.")

    # Check quoted Fallos XXX:YYY format
    fallos_refs = re.findall(r"Fallos\s*:?\s*(\d{2,3}:\d{2,4})", combined, re.I)
    known_fallos = " ".join(lc.get("citation", "") for lc in leading_cases_iter)
    for fref in set(fallos_refs):
        if fref in known_fallos:
            verified_citations.append({"type": "fallos_csjn", "label": f"Fallos {fref}", "detail": "Coincide con la base verificada de fallos señeros."})
        else:
            unverified_warnings.append(f"Cita 'Fallos {fref}': verificá tomo y página exactos antes de presentar (no figura en la tabla rápida de 33 precedentes).")

    # 3. Modo "Abogado del Diablo" (3-4 contraargumentos + cómo blindarlos)
    counterarguments: list[dict[str, str]] = []
    for pb in DEVILS_ADVOCATE_PLAYBOOKS:
        if re.search(pb["triggers"], low, re.I):
            counterarguments.append(
                {
                    "likely_objection": pb["objection"],
                    "how_to_shield": pb["shield"],
                }
            )
    if not counterarguments:
        counterarguments.append(
            {
                "likely_objection": "El tribunal/contraparte cuestionará la falta de acreditación documental del gravamen concreto o sostendrá que se trata de una cuestión meramente conjetural.",
                "how_to_shield": "Acompañar prueba documental/constancias de foja de cada afirmación fáctica, vincular expresamente el agravio con garantía constitucional (art. 18 CN / art. 8 CADH) y dejar planteada la Reserva del Caso Federal (art. 14 Ley 48).",
            }
        )

    # 4. Doctrina de refuerzo de la propia biblioteca del usuario
    reinforcement_q = f"{title} {text[:300]}".strip()
    library_reinforcement = hybrid_search(query=reinforcement_q, mode="hybrid", limit=4)["results"] if reinforcement_q else []

    missing_items = [c["item"] for c in structural_checks if not c["ok"]]
    return {
        "score": score,
        "word_count": len(text.split()),
        "jurisdiction": jurisdiction,
        "structural_checks": structural_checks,
        "missing_items": missing_items,
        "verified_citations": verified_citations,
        "unverified_warnings": unverified_warnings,
        "devils_advocate": counterarguments[:4],
        "library_reinforcement": library_reinforcement,
    }


def build_hearing_notebook(case_id: int) -> dict[str, Any] | None:
    """Construye el Cuaderno de Audiencia Oral (listo para leer en sala o imprimir en 1-2 hojas)."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    if not row:
        return None
    case = deserialize_case_row(row)
    stage = get_stage_node(case["jurisdiction"], case["current_stage_id"])
    vault = get_case_vault_overview(case_id)

    leading = get_leading_cases_by_ids(stage.get("leading_cases", [])) if stage else []
    q = f"{case.get('delito', '')} {case.get('hechos_resumen', '')} {stage['title'] if stage else ''}".strip()
    lib_hits = hybrid_search(query=q, mode="hybrid", limit=5)["results"] if q else []

    # Build 1-line courtroom citations ready to read aloud
    courtroom_quotes = []
    for lc in leading[:4]:
        courtroom_quotes.append(
            {
                "source": f"{lc['name']} ({lc.get('court', '')}, {lc.get('year', '')})",
                "one_liner": (lc.get("holding") or lc.get("summary") or "")[:240],
            }
        )
    for h in lib_hits[:3]:
        courtroom_quotes.append(
            {
                "source": f"{h['title']} (pág. {h['page_number']})",
                "one_liner": re.sub(r"<[^>]+>", "", h.get("snippet", ""))[:220],
            }
        )

    # Devil's advocate objections tailored to this case
    audit_sample = audit_legal_brief(
        title=f"{case.get('delito', '')} {stage['title'] if stage else ''}",
        body_text=f"{case.get('hechos_resumen', '')} {case.get('estrategia_notas', '')} {'prisión preventiva' if case.get('detenido') else ''}",
        jurisdiction=case["jurisdiction"],
        case_id=case_id,
    )

    alerts = []
    if case.get("detenido") and case.get("fecha_detencion"):
        alerts.append(calculate_preventive_detention(case["fecha_detencion"], case["jurisdiction"]))
    if case.get("fecha_hecho"):
        alerts.append(calculate_prescription(case["fecha_hecho"], case.get("escala_max_meses", 72)))

    tactics = []
    if stage:
        role = case.get("role", "defensa")
        tactics = stage.get("defense_tactics", []) if role == "defensa" else stage.get("prosecution_plaintiff_tactics", [])

    return {
        "case": case,
        "stage_title": stage["title"] if stage else case.get("current_stage_id", ""),
        "theory_of_case": case.get("hechos_resumen") or "Completá el resumen fáctico de la causa para generar tu teoría del caso en 3 líneas.",
        "core_arguments": tactics[:5],
        "vault_nullity_flags": vault.get("nullity_flags", [])[:5],
        "vault_timeline_top": vault.get("timeline", [])[:8],
        "courtroom_quotes": courtroom_quotes,
        "devils_advocate": audit_sample["devils_advocate"],
        "status_alerts": alerts,
        "petitorio_sugerido": (
            f"1) Se tenga presente la postura técnica de esta {case.get('role', 'defensa').upper()} en etapa de {stage['title'] if stage else 'audiencia'}.\n"
            + ("2) Se disponga la inmediata libertad / morigeración bajo medidas menos gravosas del art. 210 CPPF.\n" if case.get("detenido") else "2) Se haga lugar al planteo principal y subsidiario articulado.\n")
            + "3) Se deje constancia expresa de la Reserva del Caso Federal (art. 14 Ley 48)."
        ),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


def export_study_backup_zip() -> bytes:
    """Exporta un backup .zip liviano de Causas, Borradores, Perfil del Abogado, Historial de Chat y Feriados Custom."""
    buf = io.BytesIO()
    with db_session() as conn:
        cases = [dict(r) for r in conn.execute("SELECT * FROM cases ORDER BY id ASC").fetchall()]
        drafts = [dict(r) for r in conn.execute("SELECT * FROM drafts ORDER BY id ASC").fetchall()]
        profile = [dict(r) for r in conn.execute("SELECT * FROM lawyer_profile").fetchall()]
        chat = [dict(r) for r in conn.execute("SELECT * FROM chat_messages ORDER BY id ASC").fetchall()]
        vault_meta = [
            dict(r)
            for r in conn.execute(
                "SELECT id, case_id, file_path, file_name, doc_type, size_bytes, total_pages, timeline_json, nullity_flags_json, created_at FROM case_documents"
            ).fetchall()
        ]

    payload = {
        "exported_at": datetime.now().isoformat(),
        "app": "LEX PENAL AR v2",
        "lawyer_profile": profile,
        "cases": cases,
        "drafts": drafts,
        "case_documents_meta": vault_meta,
        "chat_messages": chat,
    }
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("lex_penal_backup.json", json.dumps(payload, ensure_ascii=False, indent=2))
    return buf.getvalue()
