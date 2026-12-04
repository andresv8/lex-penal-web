"""Suite Profesional de Calculadoras Penales Argentinas:
1. Plazos Procesales con Calendario Judicial Argentino (feriados fijos, móviles, puente y ferias de enero/julio).
2. Prescripción de la Acción Penal completa (arts. 62, 63, 67 CP — cadena interruptiva, suspensiones, tentativa y concurso).
3. Control de Prisión Preventiva (Ley 24.390, arts. 169/171 CPPBA, art. 183 CPPCABA, arts. 210/221/222 CPPF).
4. Cómputo de Pena y Ejecución Penal (Leyes 24.660 y 12.256 PBA — salidas, LC, LA, art. 14/56 bis y estímulo educativo art. 140).
5. Simulador de Escala Penal y Viabilidad (tentativa art. 44 Luna vs Villarino, art. 46, concurso art. 55, art. 26, probation Acosta, jurados).
6. Generador de Calendario .ics (RFC 5545) con recordatorios automáticos.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .config import DATA_DIR

CUSTOM_HOLIDAYS_PATH = DATA_DIR / "custom_holidays.json"

# Feriados nacionales fijos de Argentina
FIXED_HOLIDAYS_AR = {
    (1, 1),   # Año Nuevo
    (3, 24),  # Día Nacional de la Memoria
    (4, 2),   # Veteranos y Caídos en Malvinas
    (5, 1),   # Día del Trabajador
    (5, 25),  # Revolución de Mayo
    (6, 20),  # Paso a la Inmortalidad de Belgrano
    (7, 9),   # Día de la Independencia
    (12, 8),  # Inmaculada Concepción
    (12, 25), # Navidad
}

# Feriados móviles, Semana Santa, Carnaval y puentes (2025-2028)
MOVABLE_HOLIDAYS_AR: dict[int, set[tuple[int, int]]] = {
    2025: {
        (3, 3), (3, 4),       # Carnaval
        (4, 17), (4, 18),     # Jueves y Viernes Santo
        (5, 2),               # Puente turístico
        (6, 16),              # Güemes (trasladado)
        (8, 15), (8, 17),     # San Martín + puente
        (10, 10), (10, 12),   # Diversidad Cultural
        (11, 21), (11, 24),   # Soberanía Nacional + puente
    },
    2026: {
        (2, 16), (2, 17),     # Carnaval
        (3, 23),              # Puente
        (4, 2), (4, 3),       # Jueves y Viernes Santo
        (6, 15),              # Güemes
        (7, 10),              # Puente
        (8, 17),              # San Martín
        (10, 12),             # Diversidad Cultural
        (11, 23),             # Soberanía Nacional
        (12, 7),              # Puente
    },
    2027: {
        (2, 8), (2, 9),       # Carnaval
        (3, 25), (3, 26),     # Jueves y Viernes Santo
        (6, 17), (6, 21),     # Güemes
        (8, 16),              # San Martín
        (10, 11),             # Diversidad Cultural
        (11, 22),             # Soberanía Nacional
    },
    2028: {
        (2, 28), (2, 29),     # Carnaval
        (4, 13), (4, 14),     # Jueves y Viernes Santo
        (6, 17), (6, 19),     # Güemes
        (8, 17), (8, 21),     # San Martín
        (10, 12),             # Diversidad Cultural
        (11, 20),             # Soberanía Nacional
    },
}

# Ferias judiciales invernales habituales por año (orientativas; editables en custom_holidays.json)
WINTER_FERIA_BY_YEAR: dict[int, tuple[tuple[int, int], tuple[int, int]]] = {
    2025: ((7, 21), (8, 1)),
    2026: ((7, 20), (7, 31)),
    2027: ((7, 19), (7, 30)),
    2028: ((7, 17), (7, 28)),
}


def load_custom_holidays() -> dict[str, Any]:
    if CUSTOM_HOLIDAYS_PATH.exists():
        try:
            return json.loads(CUSTOM_HOLIDAYS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"extra_non_working_dates": [], "notes": "Fechas YYYY-MM-DD de asuetos locales/departamentales"}


def save_custom_holidays(dates_list: list[str], notes: str = "") -> dict[str, Any]:
    clean = sorted({d.strip()[:10] for d in dates_list if _parse_iso_date(d)})
    payload = {"extra_non_working_dates": clean, "notes": notes}
    CUSTOM_HOLIDAYS_PATH.parent.mkdir(parents=True, exist_ok=True)
    CUSTOM_HOLIDAYS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _parse_iso_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(str(val).strip()[:10])
    except Exception:
        return None


def _is_judicial_feria(d: date) -> bool:
    # Feria de enero (1 al 31 de enero)
    if d.month == 1:
        return True
    # Feria invernal (2 semanas de julio)
    start_md, end_md = WINTER_FERIA_BY_YEAR.get(d.year, ((7, 20), (7, 31)))
    f_start = date(d.year, start_md[0], start_md[1])
    f_end = date(d.year, end_md[0], end_md[1])
    return f_start <= d <= f_end


def is_non_working_judicial_day(
    d: date,
    exclude_feria: bool = True,
    extra_dates: set[str] | None = None,
) -> tuple[bool, str]:
    if d.weekday() >= 5:
        return True, "Fin de semana"
    if (d.month, d.day) in FIXED_HOLIDAYS_AR:
        return True, "Feriado nacional fijo"
    if (d.month, d.day) in MOVABLE_HOLIDAYS_AR.get(d.year, set()):
        return True, "Feriado móvil / puente"
    if extra_dates and d.isoformat() in extra_dates:
        return True, "Asueto / feriado personalizado"
    if exclude_feria and _is_judicial_feria(d):
        return True, "Feria judicial (enero/julio)"
    return False, ""


def add_business_days_ar(
    start: date,
    days: int,
    exclude_feria: bool = True,
    extra_dates: set[str] | None = None,
) -> tuple[date, list[dict[str, str]]]:
    cur = start
    added = 0
    skipped: list[dict[str, str]] = []
    while added < days:
        cur += timedelta(days=1)
        non_work, reason = is_non_working_judicial_day(cur, exclude_feria=exclude_feria, extra_dates=extra_dates)
        if non_work:
            if reason != "Fin de semana":
                skipped.append({"date": cur.isoformat(), "reason": reason})
        else:
            added += 1
    return cur, skipped


def calculate_deadline(
    start_date_str: str,
    days: int,
    mode: str = "habiles",
    jurisdiction: str = "PBA",
    exclude_feria: bool = True,
    habilitacion_feria: bool = False,
) -> dict[str, Any]:
    start = _parse_iso_date(start_date_str)
    if not start:
        return {"error": "Fecha de inicio inválida (formato esperado YYYY-MM-DD)."}

    eff_exclude_feria = exclude_feria and (not habilitacion_feria)
    extra = set(load_custom_holidays().get("extra_non_working_dates", []))
    skipped_events: list[dict[str, str]] = []

    if mode == "corridos":
        due = start + timedelta(days=days)
        while True:
            non_work, reason = is_non_working_judicial_day(due, exclude_feria=eff_exclude_feria, extra_dates=extra)
            if not non_work:
                break
            if reason != "Fin de semana":
                skipped_events.append({"date": due.isoformat(), "reason": reason})
            due += timedelta(days=1)
    else:
        due, skipped_events = add_business_days_ar(start, days, exclude_feria=eff_exclude_feria, extra_dates=extra)

    grace_day, _ = add_business_days_ar(due, 1, exclude_feria=eff_exclude_feria, extra_dates=extra)
    today = date.today()
    remaining = (due - today).days

    grace_rule = {
        "NACIONAL_CPPN": "Plazo de gracia: 2 primeras horas hábiles del día siguiente (art. 124 CPCCN / práctica judicial).",
        "FEDERAL_CPPF": "Plazo de gracia según Oficina Judicial / 2 primeras horas hábiles (salvo plazos por hora en audiencia).",
        "PBA": "Plazo de gracia: 4 primeras horas hábiles del día siguiente en PBA (art. 139 CPPBA / art. 124 CPCCBA).",
        "CABA": "Plazo de gracia: 2 primeras horas hábiles del día siguiente (art. 66 CPPCABA).",
    }.get(jurisdiction, "Verificar plazo de gracia local (2 o 4 primeras horas).")

    return {
        "start_date": start.isoformat(),
        "days": days,
        "mode": mode,
        "jurisdiction": jurisdiction,
        "exclude_feria": eff_exclude_feria,
        "due_date": due.isoformat(),
        "grace_date": grace_day.isoformat(),
        "grace_rule": grace_rule,
        "skipped_holidays_or_feria": skipped_events[:15],
        "calendar_days_remaining": remaining,
        "status": "vencido" if remaining < 0 else ("urgente" if remaining <= 3 else "vigente"),
        "warning": (
            "Incluye feriados fijos, móviles/puente 2025-2028"
            + (" y ferias judiciales enero/julio." if eff_exclude_feria else " (con feria habilitada / sin descontar feria).")
            + " Verificá siempre asuetos departamentales excepcionales (podés cargarlos en Configuración)."
        ),
    }


def calculate_prescription(
    fecha_inicio_str: str,
    escala_max_meses: int,
    pena_perpetua: bool = False,
    ultimo_acto_interruptivo_str: str | None = None,
    acto_descripcion: str = "",
    actos_interruptivos: list[dict[str, str]] | None = None,
    suspension_meses: int = 0,
    es_tentativa: bool = False,
    delito_contra_menor_ley_27206: bool = False,
) -> dict[str, Any]:
    """Calcula prescripción de la acción penal conforme arts. 62, 63 y 67 CP (con cadena de actos y suspensiones)."""
    fecha_hecho = _parse_iso_date(fecha_inicio_str)
    if not fecha_hecho and not ultimo_acto_interruptivo_str and not actos_interruptivos:
        return {"error": "Debe indicar fecha del hecho o del último acto interruptivo (YYYY-MM-DD)."}

    eff_max_meses = max(escala_max_meses, 1)
    if es_tentativa and not pena_perpetua:
        # Art. 44 CP: tope máximo para prescripción según tesis mayoritaria (se reduce 1/3 del máximo)
        eff_max_meses = max(int(round(eff_max_meses * (2.0 / 3.0))), 1)

    if pena_perpetua:
        presc_years = 15.0
        rule_used = "Art. 62 inc. 1 CP: 15 años para delitos con pena de reclusión o prisión perpetua."
    else:
        max_years = eff_max_meses / 12.0
        if max_years < 2.0:
            presc_years = 2.0
            rule_used = "Art. 62 inc. 2 CP (piso mínimo legal): nunca inferior a 2 años."
        elif max_years > 12.0:
            presc_years = 12.0
            rule_used = "Art. 62 inc. 2 CP (tope máximo legal): nunca excederá de 12 años para penas temporales."
        else:
            presc_years = round(max_years, 2)
            rule_used = f"Art. 62 inc. 2 CP: igual al máximo de la pena ({presc_years} años)."
    if es_tentativa:
        rule_used += " (Con reducción por tentativa art. 44 CP sobre el máximo — verificar criterio de Cámara)."

    presc_days = int(round(presc_years * 365.25)) + int(round(max(suspension_meses, 0) * 30.4375))

    # Build chronological chain of acts (fecha del hecho -> actos interruptivos art. 67)
    chain: list[dict[str, Any]] = []
    if fecha_hecho:
        chain.append({"date": fecha_hecho, "label": "Fecha del hecho (art. 63 CP)"})

    if actos_interruptivos:
        for item in actos_interruptivos:
            d = _parse_iso_date(item.get("date") or item.get("fecha"))
            if d:
                chain.append({"date": d, "label": item.get("label") or item.get("tipo") or "Acto interruptivo art. 67 CP"})
    elif ultimo_acto_interruptivo_str:
        d = _parse_iso_date(ultimo_acto_interruptivo_str)
        if d:
            chain.append({"date": d, "label": acto_descripcion or "Último acto interruptivo (art. 67 CP)"})

    chain.sort(key=lambda x: x["date"])

    # Check if prescription ALREADY occurred between two consecutive acts in the chain!
    interval_analysis: list[dict[str, Any]] = []
    extinguished_in_gap = None
    for i in range(len(chain) - 1):
        d1 = chain[i]["date"]
        d2 = chain[i + 1]["date"]
        gap_days = (d2 - d1).days
        prescribed_between = gap_days >= presc_days
        interval_analysis.append(
            {
                "from_date": d1.isoformat(),
                "from_label": chain[i]["label"],
                "to_date": d2.isoformat(),
                "to_label": chain[i + 1]["label"],
                "elapsed_years": round(gap_days / 365.25, 2),
                "prescribed_in_gap": prescribed_between,
            }
        )
        if prescribed_between and extinguished_in_gap is None:
            extinguished_in_gap = interval_analysis[-1]

    last_event = chain[-1]
    base_date = last_event["date"]
    expiry = base_date + timedelta(days=presc_days)
    today = date.today()
    days_left = (expiry - today).days

    prescribed = bool(extinguished_in_gap) or (days_left <= 0)
    warnings: list[str] = [
        "En concurso real de delitos rige la tesis del paralelismo (cada hecho prescribe independientemente según su propia escala — CSJN).",
        "Verificar posibles causas de suspensión art. 67 párr. 1°-3° (cuestiones previas, desempeño de cargo público) y comisión de nuevo delito.",
    ]
    if delito_contra_menor_ley_27206:
        warnings.insert(
            0,
            "ALERTA LEYES 26.705 / 27.206 (delitos contra la integridad sexual de menores): el curso de la prescripción queda SUSPENDIDO mientras la víctima sea menor de edad y hasta que habiendo cumplido la mayoría de edad formule denuncia (verificar fecha del hecho por art. 2 CP — irretroactividad / CSJN 'Farina').",
        )

    return {
        "base_date": base_date.isoformat(),
        "base_source": last_event["label"],
        "prescription_years": presc_years,
        "suspension_meses": suspension_meses,
        "rule_used": rule_used,
        "expiry_date": expiry.isoformat(),
        "days_remaining": days_left,
        "prescribed": prescribed,
        "is_prescribed": prescribed,
        "extinguished_in_gap": extinguished_in_gap,
        "interval_analysis": interval_analysis,
        "status": "PRESCRIPTA (plantear extinción de la acción — art. 59 inc. 3 CP)" if prescribed else "VIGENTE",
        "warnings": warnings,
        "notes": warnings[0],
    }


def calculate_preventive_detention(
    fecha_detencion_str: str,
    jurisdiction: str = "NACIONAL_CPPN",
    prorroga_otorgada: bool = False,
) -> dict[str, Any]:
    """Controla plazos de Prisión Preventiva conforme Ley 24.390, CPPCABA, CPPBA y CPPF."""
    start = _parse_iso_date(fecha_detencion_str)
    if not start:
        return {"error": "Debe indicar fecha de detención (YYYY-MM-DD)."}

    today = date.today()
    elapsed_days = (today - start).days
    elapsed_months = round(elapsed_days / 30.4375, 1)

    base_limit_days = 730  # 2 años Ley 24.390
    ext_limit_days = 1095  # +1 año prórroga fundada

    alerts: list[str] = []
    if jurisdiction == "PBA":
        alerts.append("PBA art. 158 CPPBA: plazo para dictar prisión preventiva = 15 días corridos prorrogables por otros 15 días (máx. 30 días desde detención).")
        if 15 <= elapsed_days <= 35:
            alerts.append("ALERTA CRÍTICA: Verificar si la PP fue dictada dentro del plazo fatal del art. 158 CPPBA; de lo contrario plantear cese inmediato / hábeas corpus.")
        alerts.append("PBA art. 169 inc. 11 / Ley 24.390: tope general 2 años (prorrogable 1 año por resolución fundada).")
    elif jurisdiction == "CABA":
        alerts.append("CABA art. 183 CPPCABA: tope máximo 2 años (+ 1 año prórroga excepcional) + revisión periódica obligatoria.")
        if elapsed_days <= 3:
            alerts.append("ALERTA 24/48 HS: Controlar audiencia de intimación / prisión preventiva inmediata (arts. 168-174 CPPCABA).")
    elif jurisdiction == "FEDERAL_CPPF":
        alerts.append("CPPF arts. 210, 221, 222 y 225: la prisión preventiva es ÚLTIMA RATIO; el juez debe descartar fundadamente las 10 medidas menos gravosas del art. 210.")
        alerts.append("CPPF art. 225: revisión obligatoria periódica; no puede exceder el plazo máximo de duración del proceso (art. 119 CPPF).")
    else:
        alerts.append("CPPN / Ley 24.390 + arts. 210, 221, 222 CPPF vigentes en todo el país (Res. 2/2019 Comisión Bicameral): tope 2 años (+ 1 prórroga fundada, control CSJN 'Acosta' / Corte IDH 'Bayarri').")

    limit_date = start + timedelta(days=ext_limit_days if prorroga_otorgada else base_limit_days)
    days_to_limit = (limit_date - today).days

    if days_to_limit <= 0:
        status = "EXCEDIDO — PLANTEAR CESE INMEDIATO DE PRISIÓN PREVENTIVA (Ley 24.390 / art. 7.5 CADH)"
    elif days_to_limit <= 90:
        status = "PRÓXIMO AL TOPE — PREPARAR PLANTEO DE CESE / REVISIÓN"
    else:
        status = "EN CURSO — MONITOREAR PROPORCIONALIDAD Y MEDIDAS ART. 210 CPPF"

    return {
        "detention_date": start.isoformat(),
        "elapsed_days": elapsed_days,
        "elapsed_months": elapsed_months,
        "limit_date": limit_date.isoformat(),
        "limit_2_years_date": limit_date.isoformat(),
        "days_to_limit": days_to_limit,
        "days_to_2_years": days_to_limit,
        "jurisdiction": jurisdiction,
        "status": status,
        "alerts": alerts,
    }


def calculate_execution_penal(
    fecha_detencion_str: str,
    pena_anios: int = 3,
    pena_meses: int = 0,
    pena_dias: int = 0,
    dias_pp_previos: int = 0,
    estimulo_educativo_meses: int = 0,
    jurisdiction: str = "NACIONAL",
    delito_excluido: bool = False,
    reincidente: bool = False,
) -> dict[str, Any]:
    """Calculadora de Cómputo de Pena y Ejecución Penal (Leyes 24.660 y 12.256 PBA + art. 13/24 CP)."""
    start = _parse_iso_date(fecha_detencion_str)
    if not start:
        return {"error": "Fecha de detención/cómputo inválida (YYYY-MM-DD)."}

    total_days = max(int(round(pena_anios * 365.25 + pena_meses * 30.4375 + pena_dias)), 1)
    effective_start = start - timedelta(days=max(dias_pp_previos, 0))
    estimulo_clamped = max(0, min(int(estimulo_educativo_meses), 20))  # tope 20 meses art. 140 Ley 24.660
    estimulo_days = int(round(estimulo_clamped * 30.4375))

    vencimiento_pena = effective_start + timedelta(days=total_days)

    # 1. Salidas transitorias / Semilibertad: mitad de pena (art. 17 Ley 24.660 / art. 146 Ley 12.256)
    mitad_days = total_days // 2
    salidas_base = effective_start + timedelta(days=mitad_days)
    salidas_estimulo = effective_start + timedelta(days=max(mitad_days - estimulo_days, 1))

    # 2. Libertad condicional (art. 13 CP):
    # Penas > 3 años: 2/3 de la condena; Penas <= 3 años de prisión: 8 meses (reclusión: 1 año)
    if total_days > int(3 * 365.25):
        lc_days = int(round(total_days * (2.0 / 3.0)))
        lc_rule = "2/3 de la condena (art. 13 CP — pena superior a 3 años)."
    else:
        lc_days = min(int(round(8 * 30.4375)), total_days)
        lc_rule = "8 meses de prisión (art. 13 CP — pena de 3 años o menos)."
    lc_base = effective_start + timedelta(days=lc_days)
    lc_estimulo = effective_start + timedelta(days=max(lc_days - estimulo_days, 1))

    # 3. Libertad asistida: 3 meses antes en Nación (art. 54 Ley 24.660 modif. 27.375) / 6 meses antes en PBA (art. 104 Ley 12.256)
    la_before_months = 6 if jurisdiction == "PBA" else 3
    la_before_days = int(round(la_before_months * 30.4375))
    la_base = vencimiento_pena - timedelta(days=la_before_days)
    la_estimulo = la_base - timedelta(days=estimulo_days)

    today = date.today()
    milestones = [
        {
            "id": "salidas_transitorias",
            "name": "Salidas Transitorias / Semilibertad (1/2 de pena)",
            "rule": "Art. 17 Ley 24.660 / Art. 146 Ley 12.256 PBA",
            "date_base": salidas_base.isoformat(),
            "date_with_estimulo": salidas_estimulo.isoformat(),
            "days_remaining": (salidas_estimulo - today).days,
            "blocked": delito_excluido,
        },
        {
            "id": "libertad_condicional",
            "name": "Libertad Condicional (art. 13 CP)",
            "rule": lc_rule,
            "date_base": lc_base.isoformat(),
            "date_with_estimulo": lc_estimulo.isoformat(),
            "days_remaining": (lc_estimulo - today).days,
            "blocked": delito_excluido or reincidente,
        },
        {
            "id": "libertad_asistida",
            "name": f"Libertad Asistida ({la_before_months} meses antes del agotamiento)",
            "rule": "Art. 104 Ley 12.256 PBA" if jurisdiction == "PBA" else "Art. 54 Ley 24.660 (t.o. Ley 27.375)",
            "date_base": la_base.isoformat(),
            "date_with_estimulo": la_estimulo.isoformat(),
            "days_remaining": (la_estimulo - today).days,
            "blocked": delito_excluido,
        },
        {
            "id": "agotamiento_pena",
            "name": "Agotamiento / Vencimiento Total de la Pena",
            "rule": "Art. 24 CP (descontando prisión preventiva 1x1)",
            "date_base": vencimiento_pena.isoformat(),
            "date_with_estimulo": vencimiento_pena.isoformat(),
            "days_remaining": (vencimiento_pena - today).days,
            "blocked": False,
        },
    ]

    alerts: list[str] = []
    if delito_excluido:
        alerts.append(
            "ALERTA EXCLUSIÓN LEGAL (art. 14 CP / art. 56 bis Ley 24.660 / art. 100 Ley 12.256): los egresos anticipados ordinarios figuran vedados por el tipo penal. Estrategia defensiva: 1) verificar fecha del hecho (si es anterior al 28/07/2017 NO aplica Ley 27.375 por art. 2 CP); 2) plantear inconstitucionalidad del art. 56 bis / 14 CP por violación al principio de resocialización (art. 5.6 CADH / CSJN 'Romero Cacharane'); 3) régimen preparatorio para la liberación (art. 56 quater) o adecuación de domiciliaria por salud."
        )
    if reincidente:
        alerts.append("ALERTA REINCIDENCIA (art. 14 CP): impide la libertad condicional, pero NO impide necesariamente libertad asistida (verificar exclusión del delito) ni salidas transitorias en supuestos no vedados.")
    if estimulo_clamped > 0:
        alerts.append(f"Estímulo Educativo aplicado (art. 140 Ley 24.660): adelanta {estimulo_clamped} meses el avance en fases/períodos y egresos anticipados (NO reduce el agotamiento total de la pena).")

    return {
        "jurisdiction": jurisdiction,
        "effective_start_date": effective_start.isoformat(),
        "total_sentence_days": total_days,
        "estimulo_educativo_meses": estimulo_clamped,
        "milestones": milestones,
        "alerts": alerts,
    }


def calculate_penal_scale(
    min_meses: int,
    max_meses: int,
    tentativa: bool = False,
    participacion_secundaria: bool = False,
    concurso_real_delitos: list[dict[str, Any]] | None = None,
    antecedentes_condenatorios: bool = False,
    jurisdiction: str = "PBA",
) -> dict[str, Any]:
    """Simulador de Escala Penal (arts. 44, 46, 54, 55 CP) y Viabilidad de Institutos (art. 26, 76 bis, excarcelación, jurados)."""
    base_min = max(int(min_meses), 1)
    base_max = max(int(max_meses), base_min)

    # Concurso real (art. 55 CP): mínimo = mínimo mayor; máximo = suma aritmética con tope 50 años (600 meses)
    if concurso_real_delitos:
        mins = [base_min] + [max(int(d.get("min_meses", 1)), 1) for d in concurso_real_delitos]
        maxs = [base_max] + [max(int(d.get("max_meses", 1)), 1) for d in concurso_real_delitos]
        base_min = max(mins)
        base_max = min(sum(maxs), 600)

    def _apply_reduction(mn: float, mx: float, tesis_luna: bool) -> tuple[float, float]:
        # Art. 44 CP / Art. 46 CP: "se disminuirá de un tercio a la mitad"
        if tesis_luna:
            # Tesis minoritaria / Zaffaroni / fallo Luna: resta 1/2 al mínimo y 1/3 al máximo
            return mn * 0.5, mx * (2.0 / 3.0)
        # Tesis mayoritaria / Plenario Villarino (CNCP): resta 1/3 al mínimo (queda 2/3) y 1/2 al máximo (queda 1/2)
        return mn * (2.0 / 3.0), mx * 0.5

    min_vill, max_vill = float(base_min), float(base_max)
    min_luna, max_luna = float(base_min), float(base_max)

    if tentativa:
        min_vill, max_vill = _apply_reduction(min_vill, max_vill, tesis_luna=False)
        min_luna, max_luna = _apply_reduction(min_luna, max_luna, tesis_luna=True)
    if participacion_secundaria:
        min_vill, max_vill = _apply_reduction(min_vill, max_vill, tesis_luna=False)
        min_luna, max_luna = _apply_reduction(min_luna, max_luna, tesis_luna=True)

    eff_min = round(min_vill, 1)
    eff_max = round(max_vill, 1)

    condicional_ok = (eff_min <= 36) and (not antecedentes_condenatorios)
    probation_estricta = eff_max <= 36
    probation_acosta = condicional_ok  # Tesis amplia CSJN "Acosta" (Fallos 331:858)
    excarcelacion_ord = (eff_max <= 96) or condicional_ok  # tope clásico 8 años o condena condicional posible
    jurados_pba = (jurisdiction == "PBA") and (eff_max >= 180)  # Ley 14.543 PBA: delitos cuya pena máxima exceda 15 años

    def _fmt_months(m: float) -> str:
        y = int(m // 12)
        rem = round(m - y * 12, 1)
        if y and rem:
            return f"{y} año(s) y {rem:g} mes(es)"
        if y:
            return f"{y} año(s)"
        return f"{rem:g} mes(es)"

    return {
        "escala_base": {"min_meses": base_min, "max_meses": base_max, "texto": f"{_fmt_months(base_min)} a {_fmt_months(base_max)}"},
        "tesis_mayoritaria_villarino": {
            "min_meses": eff_min,
            "max_meses": eff_max,
            "texto": f"{_fmt_months(eff_min)} a {_fmt_months(eff_max)}",
            "nota": "Plenario 'Villarino' (CNCP): reduce 1/3 del mínimo (queda 2/3) y 1/2 del máximo (queda 1/2).",
        },
        "tesis_defensiva_luna_zaffaroni": {
            "min_meses": round(min_luna, 1),
            "max_meses": round(max_luna, 1),
            "texto": f"{_fmt_months(round(min_luna, 1))} a {_fmt_months(round(max_luna, 1))}",
            "nota": "Tesis favorable al imputado (Zaffaroni / 'Luna'): reduce 1/2 del mínimo y 1/3 del máximo (baja más el mínimo para art. 26 / probation).",
        },
        "viabilidad": [
            {
                "instituto": "Condena de Ejecución Condicional (art. 26 CP)",
                "viable": condicional_ok,
                "detalle": "VIABLE (mínimo ≤ 3 años y sin condena anterior)." if condicional_ok else "NO VIABLE en principio (mínimo > 3 años o registra antecedentes condenatorios).",
            },
            {
                "instituto": "Suspensión del Juicio a Prueba / Probation (art. 76 bis CP)",
                "viable": probation_acosta,
                "detalle": (
                    "VIABLE incluso por tesis estricta (máx. ≤ 3 años)."
                    if probation_estricta
                    else ("VIABLE por tesis amplia CSJN 'Acosta' (Fallos 331:858) si procede condena condicional (salvo violencia de género CSJN 'Góngora')." if probation_acosta else "NO VIABLE (no habilita condena condicional en abstracto).")
                ),
            },
            {
                "instituto": "Excarcelación Ordinaria / Medidas Alternativas",
                "viable": excarcelacion_ord,
                "detalle": (
                    "VIABLE en abstracto (máx. ≤ 8 años o condena condicional posible) + aplicar estándares de riesgos procesales arts. 210/221/222 CPPF / 'Díaz Bessone'."
                    if excarcelacion_ord
                    else "Escala > 8 años: NO impide excarcelación automática (CSJN 'Loyo Fraire' / Plenario 'Díaz Bessone'); exigir demostración concreta de riesgo de fuga o entorpecimiento + medidas art. 210 CPPF."
                ),
            },
            {
                "instituto": "Juicio por Jurados (PBA Ley 14.543)",
                "viable": jurados_pba,
                "detalle": "CORRESPONDE JUICIO POR JURADOS OBLIGATORIO (pena máxima ≥ 15 años en PBA; renunciable por el imputado)." if jurados_pba else "No supera el umbral de 15 años (o jurisdicción distinta de PBA).",
            },
        ],
    }


def generate_ics_calendar(events: list[dict[str, str]], calendar_name: str = "LEX PENAL AR - Vencimientos") -> str:
    """Genera un archivo estándar .ics (RFC 5545) importable en Google Calendar, Outlook y Apple Calendar."""
    now_stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//LEX PENAL AR//Vencimientos Penales//ES",
        f"X-WR-CALNAME:{calendar_name}",
        "CALSCALE:GREGORIAN",
    ]
    for idx, ev in enumerate(events, start=1):
        d = _parse_iso_date(ev.get("date"))
        if not d:
            continue
        dt_start = d.strftime("%Y%m%d")
        dt_end = (d + timedelta(days=1)).strftime("%Y%m%d")
        summary = (ev.get("summary") or "Vencimiento Procesal Penal").replace("\n", " ").replace(",", "\\,")
        desc = (ev.get("description") or "").replace("\n", "\\n").replace(",", "\\,")
        uid = f"lexpenal-{dt_start}-{idx}@local"
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{now_stamp}",
            f"DTSTART;VALUE=DATE:{dt_start}",
            f"DTEND;VALUE=DATE:{dt_end}",
            f"SUMMARY:{summary}",
            f"DESCRIPTION:{desc}",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-P2D",
            f"DESCRIPTION:Faltan 48 hs: {summary}",
            "END:VALARM",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-P1D",
            f"DESCRIPTION:Mañana vence: {summary}",
            "END:VALARM",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
