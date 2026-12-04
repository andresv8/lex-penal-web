"""Mapas Procesales Penales Minuciosos — CABA (Ley 2303), PBA (Ley 11.922), Federal (CPPF) y Nacional/Federal (CPPN)."""
from __future__ import annotations

from typing import Any

PROCEDURAL_MAPS: dict[str, dict[str, Any]] = {
    # =========================================================================
    # 1. CIUDAD AUTÓNOMA DE BUENOS AIRES — CPPCABA (LEY 2303)
    # =========================================================================
    "CABA": {
        "id": "CABA",
        "name": "Ciudad Autónoma de Buenos Aires (CABA)",
        "code": "CPPCABA — Ley 2303 (y modif.)",
        "system": "Acusatorio Adversarial",
        "courts": "MPF CABA · Juzgados PCyF · Cámara de Apelaciones PCyF · TSJ CABA · CSJN",
        "summary": "Investigación a cargo del Ministerio Público Fiscal (sin juez de instrucción). Fuerte oralidad en audiencias multipropósito, salidas alternativas amplias y plazos breves.",
        "nodes": [
            {
                "id": "caba_inicio",
                "title": "1. Denuncia / Prevención / Flagrancia",
                "phase": "inicio",
                "x": 60, "y": 140,
                "articles": ["Arts. 80-95 CPPCABA", "Arts. 78-79 (Flagrancia)"],
                "deadlines": "Prevención policial: aviso inmediato al Fiscal. Consulta inicial inmediata.",
                "description": "Inicio de la investigación penal preparatoria ante el MPF CABA por denuncia, querella o prevención policial.",
                "defense_tactics": [
                    "Controlar legalidad de la detención o requisa inicial (flagrancia real vs. presunta, doctrina CSJN 'Daray' / Corte IDH 'Fernández Prieto y Tumbeiro').",
                    "Verificar competencia material de CABA (convenios de transferencia de competencias penales; plantear declinatoria si corresponde a Justicia Nacional o Federal).",
                    "Designar abogado defensor de inmediato y solicitar vista digital completa del legajo fiscal."
                ],
                "querella_tactics": [
                    "Solicitar constitución en parte querellante desde el inicio (arts. 10-12 CPPCABA) para impulsar medidas urgentes.",
                    "Pedir medidas de resguardo probatorio inmediato (cámaras de seguridad CABA, registros telefónicos, pericias médicas)."
                ],
                "institutes": ["requisa_allanamiento", "querella_victima", "garantias_constitucionales"],
                "search_terms": "CPPCABA ley 2303 inicio investigacion flagrancia competencia querellante",
                "leading_cases": ["daray", "fernandez_prieto_cidh", "fiorentino"]
            },
            {
                "id": "caba_detencion",
                "title": "2. Aprehensión y Control de Detención",
                "phase": "coercion",
                "x": 340, "y": 40,
                "articles": ["Arts. 152-160 CPPCABA", "Arts. 173-185 (Medidas Cautelares)"],
                "deadlines": "24 hs desde la aprehensión para intimar hechos y resolver libertad o solicitar audiencia de prisión preventiva ante Juez PCyF (prorrogable excepcionalmente 24 hs).",
                "description": "Si hay aprehendido, el Fiscal debe intimarlo y decidir su soltura o pedir cautelar en audiencia oral ante el Juez PCyF.",
                "defense_tactics": [
                    "Exigir la libertad inmediata por ausencia de riesgos procesales concretos (peligro de fuga o entorpecimiento — arts. 173 y 175 CPPCABA).",
                    "Acreditar arraigo documentado en la misma audiencia (domicilio, trabajo, familia, red de contención) y proponer medidas menos gravosas del art. 174 (promesa, presentaciones, tobillera, prohibición de acercamiento).",
                    "Plantear nulidad de la aprehensión/requisa y exclusión probatoria en la audiencia oral."
                ],
                "querella_tactics": [
                    "Acreditar riesgos para la víctima (violencia de género, amenazas, proximidad) para fundamentar medidas restrictivas o prisión preventiva.",
                    "Solicitar prohibición de acercamiento y botón antipánico cuando corresponda."
                ],
                "institutes": ["prision_preventiva", "excarcelacion_eximicion", "requisa_allanamiento"],
                "search_terms": "prision preventiva CABA art 173 174 175 riesgos procesales audiencia cautelar",
                "leading_cases": ["diaz_bessone", "loyo_fraire", "merlini", "bayarri"]
            },
            {
                "id": "caba_intimacion",
                "title": "3. Audiencia de Intimación de Hechos",
                "phase": "investigacion",
                "x": 340, "y": 240,
                "articles": ["Arts. 161-166 CPPCABA"],
                "deadlines": "Previo a requerir medidas gravosas o juicio. Derecho a guardar silencio sin presunción en contra.",
                "description": "Acto formal de defensa material ante el Fiscal donde se describe el hecho imputado, calificación provisoria y prueba de cargo existente.",
                "defense_tactics": [
                    "Verificar descripción clara, precisa y circunstanciada del hecho (principio de congruencia y defensa en juicio); objetar intimaciones genéricas o vagas.",
                    "Evaluar estratégicamente si conviene guardar silencio hasta compulsar toda la prueba o brindar descargo documentado.",
                    "Proponer diligencias probatorias útiles al Fiscal (art. 104 CPPCABA) y recurrir al Juez si son denegadas arbitrariamente."
                ],
                "querella_tactics": [
                    "Controlar que la intimación incluya todos los hechos denunciados y agravantes relevantes.",
                    "Proponer prueba de cargo complementaria y pericias."
                ],
                "institutes": ["indagatoria_308", "garantias_constitucionales", "nulidades"],
                "search_terms": "intimacion de los hechos art 161 CPPCABA congruencia defensa material",
                "leading_cases": ["mattei", "quiroga"]
            },
            {
                "id": "caba_ipp",
                "title": "4. Investigación Penal Preparatoria (IPP)",
                "phase": "investigacion",
                "x": 620, "y": 140,
                "articles": ["Arts. 91-151 CPPCABA", "Art. 104 (Plazo 90 días)"],
                "deadlines": "Plazo ordinario: 90 días desde la intimación (prorrogable por el Juez en casos complejos). Vencido el plazo sin requerimiento, corresponde archivo/sobreseimiento.",
                "description": "Etapa de recolección probatoria desformalizada en legajo fiscal, con control judicial de garantías para medidas invasivas (allanamientos, intervenciones, secuestro de celulares).",
                "defense_tactics": [
                    "Vigilar estrictamente el cómputo del plazo de 90 días del art. 104 CPPCABA e intimar vencimiento para pedir archivo o sobreseimiento.",
                    "Impugnar cadena de custodia de prueba digital (celulares, chats, cámaras) y solicitar peritos de parte.",
                    "Plantear nulidades absolutas y exclusiones probatorias ante el Juez PCyF (arts. 71-75 CPPCABA)."
                ],
                "querella_tactics": [
                    "Impulsar activamente la IPP evitando el vencimiento del plazo de 90 días.",
                    "Solicitar prórroga fundada antes del vencimiento si restan pericias esenciales."
                ],
                "institutes": ["nulidades", "exclusion_probatoria", "prueba_digital", "pericias_medicina_legal"],
                "search_terms": "investigacion penal preparatoria CABA plazo 90 dias art 104 nulidades exclusión probatoria",
                "leading_cases": ["rayford", "montenegro", "fiorentino", "mattei"]
            },
            {
                "id": "caba_salidas",
                "title": "5. Salidas Alternativas (Mediación / Probation / Avenimiento)",
                "phase": "salidas",
                "x": 900, "y": 30,
                "articles": ["Art. 199 (Archivo)", "Art. 204 (Mediación)", "Art. 205 (Suspensión Proceso a Prueba)", "Art. 266 (Avenimiento)"],
                "deadlines": "Pueden plantearse durante la IPP y hasta antes del inicio del debate (o según oportunidad procesal).",
                "description": "Vías no punitivas o abreviadas para resolver el conflicto sin juicio oral: mediación, reparación integral (art. 59 inc. 6 CP), probation y avenimiento.",
                "defense_tactics": [
                    "Explorar primero archivo (art. 199), mediación o reparación integral (extingue la acción penal sin antecedentes).",
                    "Para Probation (art. 205 CPPCABA + art. 76 bis CP): invocar doctrina amplia CSJN 'Acosta' y controlar razonabilidad de la oposición fiscal (vinculante solo si está debidamente fundada).",
                    "En Avenimiento (art. 266): negociar calificación más benigna, pena en suspenso o mínimo legal antes de aceptar."
                ],
                "querella_tactics": [
                    "Exigir reparación económica real y concreta en mediación o probation.",
                    "En casos de violencia de género, invocar doctrina CSJN 'Góngora' y estándares TSJ CABA sobre improcedencia o requisitos reforzados de salidas alternativas."
                ],
                "institutes": ["probation_sjp", "juicio_abreviado", "reparacion_mediacion", "violencia_genero"],
                "search_terms": "probation suspension proceso a prueba avenimiento mediacion art 205 266 CPPCABA",
                "leading_cases": ["acosta", "gongora"]
            },
            {
                "id": "caba_sobreseimiento",
                "title": "6. Archivo / Sobreseimiento / Excepciones",
                "phase": "salidas",
                "x": 900, "y": 270,
                "articles": ["Arts. 195-199 CPPCABA", "Arts. 195 inc. a-f (Causales)"],
                "deadlines": "En cualquier estado del proceso si surge causal extintiva, atipicidad o certeza negativa. Apelable en 5 días.",
                "description": "Cierre definitivo con fuerza de cosa juzgada (sobreseimiento) o archivo fiscal por falta de pruebas, atipicidad, justificación o prescripción.",
                "defense_tactics": [
                    "Plantear excepción de falta de acción, prescripción (arts. 62/67 CP) o atipicidad manifiesta solicitando sobreseimiento definitivo (evitar mero archivo que puede reabrirse).",
                    "Sostener insubsistencia de la acción penal por violación al plazo razonable."
                ],
                "querella_tactics": [
                    "Solicitar revisión del archivo fiscal ante el Fiscal de Cámara (art. 200 CPPCABA) y apelar el sobreseimiento judicial dentro de los 5 días."
                ],
                "institutes": ["sobreseimiento", "prescripcion", "teoria_delito"],
                "search_terms": "sobreseimiento archivo excepciones art 195 199 CPPCABA prescripcion",
                "leading_cases": ["mattei", "price", "farina"]
            },
            {
                "id": "caba_req_juicio",
                "title": "7. Requerimiento de Juicio y Audiencia Art. 210",
                "phase": "juicio",
                "x": 1180, "y": 140,
                "articles": ["Arts. 206-214 CPPCABA"],
                "deadlines": "Traslado a la defensa por 5 días (prorrogable por igual término) para plantear excepciones, nulidades y ofrecer prueba previo a la audiencia del art. 210.",
                "description": "Filtro intermedio: el Fiscal (y/o Querella) requiere juicio y en la audiencia oral del art. 210 se depura la prueba admisible y las convenciones probatorias.",
                "defense_tactics": [
                    "Atacar defectos formales del requerimiento de juicio (falta de congruencia con la intimación del art. 161).",
                    "Solicitar exclusión de prueba ilícita, impertinente o sobreabundante en la audiencia art. 210.",
                    "Ofrecer toda la prueba de descargo (testigos, peritos, informativa) y proponer convenciones probatorias útiles."
                ],
                "querella_tactics": [
                    "Presentar requerimiento de juicio autónomo dentro del plazo legal (doctrina 'Santillán') para sostener la acusación.",
                    "Oponerse a prueba defensiva dilatoria o revictimizante."
                ],
                "institutes": ["elevacion_juicio", "nulidades", "exclusion_probatoria"],
                "search_terms": "requerimiento de juicio audiencia art 210 CPPCABA admisibilidad prueba",
                "leading_cases": ["santillan", "benitez"]
            },
            {
                "id": "caba_debate",
                "title": "8. Juicio Oral y Público + Sentencia",
                "phase": "juicio",
                "x": 1460, "y": 140,
                "articles": ["Arts. 215-252 CPPCABA"],
                "deadlines": "Lectura de veredicto al finalizar debate; fundamentos dentro de los 5 días hábiles siguientes.",
                "description": "Debate oral, público, continuo y contradictorio ante Juez PCyF. Alegatos de apertura, producción de prueba, contraexamen, alegatos de clausura y sentencia.",
                "defense_tactics": [
                    "Estructurar teoría del caso coherente desde el alegato de apertura; contrainterrogatorio cerrado para desacreditar contradicciones.",
                    "Oponerse a la incorporación por lectura de declaraciones testimoniales no controladas (CSJN 'Benítez').",
                    "Si el Fiscal pide absolución (y no hay querella autónoma), exigir absolución obligatoria (principio acusatorio: 'Tarifeño', 'Mostaccio').",
                    "Dejar expresa reserva de inconstitucionalidad (TSJ) y de Caso Federal (Ley 48)."
                ],
                "querella_tactics": [
                    "Acreditar dolo/culpa y cada elemento del tipo con prueba directa e indiciaria concordante.",
                    "Fundamentar mensuración de pena (arts. 40 y 41 CP) en el alegato de clausura."
                ],
                "institutes": ["debate_oral", "mensuracion_pena", "garantias_constitucionales"],
                "search_terms": "juicio oral debate sentencia CPPCABA contraexamen incorporacion por lectura",
                "leading_cases": ["benitez", "tarifeno", "mostaccio", "amodio"]
            },
            {
                "id": "caba_apelacion",
                "title": "9. Recurso de Apelación (Cámara PCyF)",
                "phase": "recursos",
                "x": 1740, "y": 70,
                "articles": ["Arts. 279-290 CPPCABA"],
                "deadlines": "Interlocutorios: 5 días. Sentencia definitiva: 10 días desde la notificación de fundamentos.",
                "description": "Revisión amplia de hechos, prueba y derecho ante la Cámara de Apelaciones PCyF (garantía del doble conforme, doctrina CSJN 'Casal').",
                "defense_tactics": [
                    "Exigir revisión integral del mérito probatorio (arts. 8.2.h CADH y 14.5 PIDCP; CSJN 'Casal').",
                    "Solicitar audiencia oral ante la Cámara para exponer agravios y refutar arbitrariedad en la valoración de la prueba o en el monto de pena.",
                    "Mantener reserva de cuestión constitucional (TSJ CABA) y cuestión federal (CSJN)."
                ],
                "querella_tactics": [
                    "Demostrar arbitrariedad manifiesta en la absolución o apartamiento de constancias comprobadas de la causa."
                ],
                "institutes": ["recurso_apelacion", "recurso_casacion"],
                "search_terms": "recurso apelacion camara PCyF CPPCABA art 279 doble conforme",
                "leading_cases": ["casal", "herrera_ulloa", "mohamed", "duarte"]
            },
            {
                "id": "caba_tsj_csjn",
                "title": "10. TSJ CABA (Inconstitucionalidad / Queja) y REF (CSJN)",
                "phase": "recursos",
                "x": 2020, "y": 70,
                "articles": ["Ley 402 CABA (arts. 27-33)", "Art. 14 Ley 48", "Acordada 4/2007 CSJN"],
                "deadlines": "Inconstitucionalidad ante Cámara: 10 días. Queja ante TSJ: 5 días. REF ante TSJ: 10 días (Ac. 4/2007: máx. 40 págs, 26 renglones). Queja CSJN: 5 días.",
                "description": "Control constitucional local ante el Tribunal Superior de Justicia de CABA (paso obligatorio previo a CSJN) y Recurso Extraordinario Federal.",
                "defense_tactics": [
                    "Articular caso constitucional concreto (violación de debido proceso, defensa en juicio, doble conforme, arbitrariedad de sentencia).",
                    "Cumplir estrictamente todos los requisitos formales de la Acordada 4/2007 CSJN (carátula, límite de 40 páginas, 26 renglones, autosuficiencia, introducción oportuna)."
                ],
                "querella_tactics": [
                    "Demostrar cuestión constitucional/federal directa y gravedad institucional."
                ],
                "institutes": ["recurso_extraordinario_federal", "recurso_queja", "garantias_constitucionales"],
                "search_terms": "recurso inconstitucionalidad TSJ CABA ley 402 recurso extraordinario federal acordada 4/2007",
                "leading_cases": ["di_nunzio", "casal", "giroldi"]
            },
            {
                "id": "caba_ejecucion",
                "title": "11. Ejecución Penal (CABA / Ley 24.660)",
                "phase": "ejecucion",
                "x": 1740, "y": 250,
                "articles": ["Arts. 295-315 CPPCABA", "Ley 24.660 (y ref. Ley 27.375)"],
                "deadlines": "Control de cómputo de pena (impugnable en 5 días). Seguimiento progresivo de salidas transitorias, libertad condicional/asistida y prisión domiciliaria.",
                "description": "Control judicial de cumplimiento de penas efectivas, condenas en suspenso, reglas de conducta y beneficios de progresividad.",
                "defense_tactics": [
                    "Controlar minuciosamente el cómputo de prisión preventiva (descuento día por día) y plantear estímulo educativo (art. 140 Ley 24.660).",
                    "Plantear inconstitucionalidad del art. 56 bis Ley 24.660 (reforma Ley 27.375) cuando veda progresividad en delitos excluidos.",
                    "Solicitar prisión domiciliaria (art. 32 Ley 24.660: salud, madre de menor de 5 años, mayor de 70)."
                ],
                "querella_tactics": [
                    "Ejercer derecho de la víctima a ser oída antes de egresos anticipados (Ley 27.372)."
                ],
                "institutes": ["ejecucion_penal", "habeas_corpus"],
                "search_terms": "ejecucion penal computo pena libertad condicional salidas transitorias ley 24660",
                "leading_cases": ["verbitsky", "gramajo"]
            }
        ],
        "edges": [
            {"from": "caba_inicio", "to": "caba_detencion", "label": "Con detenido / Flagrancia"},
            {"from": "caba_inicio", "to": "caba_intimacion", "label": "En libertad"},
            {"from": "caba_detencion", "to": "caba_intimacion", "label": "Dentro de 24 hs"},
            {"from": "caba_detencion", "to": "caba_ipp", "label": "Cautelar resuelta"},
            {"from": "caba_intimacion", "to": "caba_ipp", "label": "Continúa IPP"},
            {"from": "caba_ipp", "to": "caba_salidas", "label": "Salida alternativa"},
            {"from": "caba_ipp", "to": "caba_sobreseimiento", "label": "Archivo / Sobreseimiento"},
            {"from": "caba_ipp", "to": "caba_req_juicio", "label": "Requerimiento de juicio"},
            {"from": "caba_req_juicio", "to": "caba_salidas", "label": "Avenimiento / SJP"},
            {"from": "caba_req_juicio", "to": "caba_debate", "label": "Auto de elevación"},
            {"from": "caba_debate", "to": "caba_apelacion", "label": "Recurso (10 días)"},
            {"from": "caba_debate", "to": "caba_ejecucion", "label": "Condena firme"},
            {"from": "caba_apelacion", "to": "caba_tsj_csjn", "label": "Inconst. TSJ / REF"},
            {"from": "caba_apelacion", "to": "caba_ejecucion", "label": "Confirmación firme"}
        ]
    },

    # =========================================================================
    # 2. PROVINCIA DE BUENOS AIRES — CPPBA (LEY 11.922)
    # =========================================================================
    "PBA": {
        "id": "PBA",
        "name": "Provincia de Buenos Aires (PBA)",
        "code": "CPPBA — Ley 11.922 (y modif.)",
        "system": "Acusatorio con Juez de Garantías y Juicio por Jurados",
        "courts": "UFIJ · Juzgado de Garantías · Cámara de Apelación y Garantías · Correccional / TOC / Jurados · TCPBA · SCBA · CSJN",
        "summary": "Investigación a cargo de la UFI con control del Juez de Garantías. Incluye procedimiento especial de Flagrancia (Ley 13.183), Juicio por Jurados obligatorio para delitos graves (>15 años, Ley 14.543) y doble instancia extraordinaria local (TCPBA + SCBA).",
        "nodes": [
            {
                "id": "pba_inicio",
                "title": "1. Noticia Criminis / Prevención / IPP",
                "phase": "inicio",
                "x": 60, "y": 170,
                "articles": ["Arts. 266-297 CPPBA", "Arts. 284 bis-284 sexies (Flagrancia)"],
                "deadlines": "Prevención policial: comunicación inmediata a la UFIJ. Flagrancia: declaración en 24 hs y audiencia de excarcelación/finalización en plazos ultra breves.",
                "description": "Inicio de la Investigación Penal Preparatoria (IPP) ante la Unidad Funcional de Instrucción (UFIJ) del Departamento Judicial correspondiente.",
                "defense_tactics": [
                    "Tomar vista inmediata de la IPP (art. 280 CPPBA), verificar actas policiales, testigos de actuación (art. 117 CPPBA) y validez de requisas/allanamientos (arts. 219-225).",
                    "Controlar si se aplicó indebidamente el procedimiento de Flagrancia (art. 284 bis) y oponerse si el caso requiere investigación compleja.",
                    "Proponer diligencias urgentes al Fiscal (art. 273) y acudir al Juez de Garantías si las rechaza."
                ],
                "querella_tactics": [
                    "Presentar pedido de constitución como Particular Damnificado (arts. 77-82 CPPBA) con patrocinio letrado para acceder a la IPP, ofrecer prueba y recurrir.",
                    "Solicitar medidas cautelares reales (embargo/inhibición) y protección a la víctima."
                ],
                "institutes": ["requisa_allanamiento", "querella_victima", "nulidades"],
                "search_terms": "CPPBA ley 11922 IPP prevencion flagrancia particular damnificado art 266",
                "leading_cases": ["daray", "fiorentino", "fernandez_prieto_cidh"]
            },
            {
                "id": "pba_308",
                "title": "2. Aprehensión, Detención y Audiencia Art. 308",
                "phase": "coercion",
                "x": 340, "y": 50,
                "articles": ["Arts. 151-156 CPPBA", "Art. 308-317 (Declaración del Imputado)"],
                "deadlines": "Detención: conversión de aprehensión en detención por Garantías en 48 hs. Declaración art. 308: dentro de 24 hs (prorrogable 24 hs más).",
                "description": "Acto central de defensa material ante el Agente Fiscal (art. 308 CPPBA), previo informe detallado del hecho, pruebas y derechos con entrevista privada previa con defensor.",
                "defense_tactics": [
                    "Exigir entrevista previa confidencial con el imputado y acceso previo a la totalidad de la IPP (nulidad si se ocultan constancias esenciales).",
                    "Solicitar en forma simultánea Eximición de Prisión (art. 185, si está en libertad) o Excarcelación ordinaria/extraordinaria (arts. 169-170) o alternativa/morigeración (art. 159/163).",
                    "Evaluar declarar o hacer uso del derecho a negarse (sin que implique presunción en contra, art. 310)."
                ],
                "querella_tactics": [
                    "Aportar elementos de cargo antes del 308 para sostener la imputación y calificación legal."
                ],
                "institutes": ["indagatoria_308", "excarcelacion_eximicion", "garantias_constitucionales"],
                "search_terms": "art 308 CPPBA declaracion imputado detencion aprehension excarcelacion art 169",
                "leading_cases": ["bayarri", "bulacio", "diaz_bessone"]
            },
            {
                "id": "pba_pp",
                "title": "3. Prisión Preventiva / Excarcelación / Morigeración",
                "phase": "coercion",
                "x": 620, "y": 50,
                "articles": ["Arts. 146-148 (Peligros Procesales)", "Arts. 157-163 (PP y Alternativas)", "Arts. 169-189 (Excarcelación/Eximición)", "Art. 168 bis (Audiencia Oral)"],
                "deadlines": "Fiscal debe pedir PP dentro de 15 días desde detención (prorrogable 15 días más, art. 158). Garantías resuelve en 5 días. Apelable ante Cámara en 5 días.",
                "description": "Decisión del Juez de Garantías sobre la prisión preventiva, excarcelación, morigeración (arresto domiciliario / pulsera) o medidas alternativas.",
                "defense_tactics": [
                    "Pedir audiencia oral del art. 168 bis CPPBA ante el Juez de Garantías para litigar cara a cara la libertad o morigeración.",
                    "Demostrar inexistencia de peligro de fuga o entorpecimiento (art. 148) atacando el uso automático de la escala penal en abstracto (CSJN 'Loyo Fraire' y 'Verbitsky').",
                    "Si el Juez deniega libertad, apelar en 5 días ante la Cámara de Apelación y Garantías y evaluar Hábeas Corpus (arts. 405-417 CPPBA) ante ilegalidad manifiesta o agravamiento."
                ],
                "querella_tactics": [
                    "Acreditar peligros procesales concretos, antecedentes condenatorios o riesgo real para testigos/víctima."
                ],
                "institutes": ["prision_preventiva", "excarcelacion_eximicion", "habeas_corpus"],
                "search_terms": "prision preventiva CPPBA art 157 158 148 morigeracion art 159 163 excarcelacion",
                "leading_cases": ["verbitsky", "loyo_fraire", "diaz_bessone", "merlini"]
            },
            {
                "id": "pba_ipp_control",
                "title": "4. Desarrollo de IPP y Control de Garantías",
                "phase": "investigacion",
                "x": 620, "y": 240,
                "articles": ["Art. 282 (Plazo IPP: 4 meses + 2)", "Arts. 201-208 (Nulidades)", "Art. 211 (Exclusión Probatoria)"],
                "deadlines": "Plazo IPP: 4 meses desde detención o art. 308 (prorrogable 2 meses; hasta 6 meses adicionales en casos complejos).",
                "description": "Producción de pericias, testimoniales, reconocimientos en rueda, Cámara Gesell, pericias informáticas y planteo de nulidades/exclusiones ante Garantías.",
                "defense_tactics": [
                    "Exigir notificación previa de actos definitivos e irreproducibles (art. 276 CPPBA: pericias, autopsias, ruedas de reconocimiento, apertura de celulares) bajo pena de nulidad.",
                    "Plantear exclusión probatoria (art. 211 CPPBA) contra allanamientos sin orden válida, requisas infundadas o declaraciones policiales espontáneas incriminatorias.",
                    "Controlar el vencimiento de los plazos del art. 282 para exigir sobreseimiento."
                ],
                "querella_tactics": [
                    "Controlar que las pericias se realicen con puntos de pericia relevantes y controlar plazos de IPP."
                ],
                "institutes": ["nulidades", "exclusion_probatoria", "prueba_digital", "pericias_medicina_legal"],
                "search_terms": "CPPBA art 282 plazo IPP nulidades art 201 211 exclusion probatoria actos irreproducibles",
                "leading_cases": ["rayford", "montenegro", "fiorentino", "daray"]
            },
            {
                "id": "pba_salidas",
                "title": "5. Salidas Alternativas (SJP / Abreviado / Mediación)",
                "phase": "salidas",
                "x": 920, "y": 40,
                "articles": ["Art. 404 CPPBA (Probation)", "Arts. 395-403 (Juicio Abreviado)", "Ley 13.433 (Mediación Penal PBA)"],
                "deadlines": "Abreviado: hasta 30 días antes del debate (en penas pactadas hasta 15 años). SJP: hasta el inicio del debate.",
                "description": "Mecanismos de resolución alternativa propios de PBA: mediación penal (Ley 13.433), suspensión de juicio a prueba (art. 404) y juicio abreviado (art. 395).",
                "defense_tactics": [
                    "En Probation PBA (art. 404): invocar doctrina amplia CSJN 'Acosta' y SCBA sobre el control de legalidad/razonabilidad del dictamen fiscal.",
                    "En Juicio Abreviado (art. 395): recordar que el Tribunal NO puede imponer pena superior a la pactada ni cambiar la calificación en perjuicio, y SÍ puede absolver si no hay prueba suficiente.",
                    "Evaluar extinción por reparación integral del perjuicio (art. 59 inc. 6 CP)."
                ],
                "querella_tactics": [
                    "Opinar sobre el acuerdo abreviado (art. 396) y exigir reparación civil o condena adecuada; el Particular Damnificado no bloquea el abreviado pero puede recurrir si hay agravio."
                ],
                "institutes": ["probation_sjp", "juicio_abreviado", "reparacion_mediacion"],
                "search_terms": "juicio abreviado art 395 CPPBA probation art 404 mediacion ley 13433 PBA",
                "leading_cases": ["acosta", "gongora"]
            },
            {
                "id": "pba_sobreseimiento",
                "title": "6. Sobreseimiento / Excepciones / Archivo",
                "phase": "salidas",
                "x": 920, "y": 300,
                "articles": ["Arts. 321-327 CPPBA", "Arts. 328-333 (Excepciones)", "Art. 268 (Archivo)"],
                "deadlines": "Sobreseimiento apelable en 5 días ante Cámara de Apelación y Garantías.",
                "description": "Clausura definitiva por atipicidad, inexistencia del hecho, falta de autoría, causal de justificación/inimputabilidad o extinción de la acción.",
                "defense_tactics": [
                    "Pedir sobreseimiento (art. 323) al oponerse a la elevación a juicio o por vía incidental apenas surja certeza negativa o prescripción.",
                    "Solicitar cambio de calificación legal para habilitar salidas alternativas o excarcelación."
                ],
                "querella_tactics": [
                    "Impugnar archivo fiscal ante el Fiscal General y apelar sobreseimiento en 5 días."
                ],
                "institutes": ["sobreseimiento", "prescripcion", "teoria_delito"],
                "search_terms": "sobreseimiento art 323 CPPBA excepciones archivo prescripcion PBA",
                "leading_cases": ["mattei", "price", "farina"]
            },
            {
                "id": "pba_elevacion",
                "title": "7. Requisitoria de Elevación y Oposición (Art. 336)",
                "phase": "juicio",
                "x": 1200, "y": 170,
                "articles": ["Arts. 334-337 CPPBA"],
                "deadlines": "Traslado a la Defensa por 15 días corridos (art. 336) para oponerse, plantear excepciones, pedir sobreseimiento o cambio de calificación.",
                "description": "Etapa crítica de control de la acusación ante el Juez de Garantías antes de remitir la causa a Juzgado Correccional, TOC o Juicio por Jurados.",
                "defense_tactics": [
                    "Aprovechar el plazo de 15 días del art. 336 para presentar una oposición sólida: atacar deficiencias probatorias, nulidades de la IPP, atipicidad o exceso de calificación legal.",
                    "Si el delito supera los 15 años de pena máxima, analizar cuidadosamente si conviene **Juicio por Jurados** (es un derecho del imputado; puede renunciarse solo con asesoramiento fundado, art. 22 bis CPPBA).",
                    "Apelar el auto de elevación a juicio (5 días) cuando rechace excepciones, sobreseimiento o cambio de calificación."
                ],
                "querella_tactics": [
                    "Adherir a la requisitoria fiscal o formular requisitoria autónoma del Particular Damnificado (art. 334 bis CPPBA)."
                ],
                "institutes": ["elevacion_juicio", "juicio_jurados", "nulidades"],
                "search_terms": "requisitoria elevacion a juicio oposicion art 334 336 CPPBA cambio calificacion",
                "leading_cases": ["quiroga", "santillan", "canales"]
            },
            {
                "id": "pba_338",
                "title": "8. Ofrecimiento de Prueba y Audiencia Art. 338",
                "phase": "juicio",
                "x": 1480, "y": 170,
                "articles": ["Art. 338 CPPBA", "Art. 338 quater (Audiencia Preliminar Jurados)"],
                "deadlines": "10 días desde notificación de radicación ante Correccional / TOC para ofrecer prueba y plantear nulidades/recusaciones.",
                "description": "Preparación del debate: ofrecimiento de prueba, estipulaciones probatorias, admisibilidad y (en Jurados) definición de instrucciones iniciales y exclusión de prueba prejuiciosa.",
                "defense_tactics": [
                    "Ofrecer toda la prueba testimonial, pericial e informativa indicando pertinencia y utilidad concreta.",
                    "En Juicio por Jurados (art. 338 quater): litigar ferozmente la exclusión de antecedentes penales, fotos morbosas o prueba de referencia que contamine al jurado.",
                    "Proponer acuerdos probatorios que acorten el debate en puntos indiscutidos para centrar la atención en la controversia real."
                ],
                "querella_tactics": [
                    "Asegurar citación de testigos clave y oposición a estipulaciones que debiliten la narración probatoria."
                ],
                "institutes": ["debate_oral", "juicio_jurados", "exclusion_probatoria"],
                "search_terms": "audiencia art 338 CPPBA ofrecimiento prueba juicio por jurados estipulaciones",
                "leading_cases": ["canales", "benitez", "llerena"]
            },
            {
                "id": "pba_debate",
                "title": "9. Debate Oral (Correccional / TOC / Jurados)",
                "phase": "juicio",
                "x": 1760, "y": 170,
                "articles": ["Arts. 342-375 CPPBA", "Arts. 342 bis-371 quater (Jurados, Ley 14.543)"],
                "deadlines": "Veredicto y sentencia: plazo máximo 5 días tras cierre del debate (en Jurados el veredicto es inmediato tras deliberación; no culpable es irrecurrible).",
                "description": "Juicio oral y público ante Juez Correccional (penas hasta 6 años), TOC (tribunal técnico) o Jurado Popular de 12 ciudadanos (requiere 10 votos para condena, unanimidad para perpetua).",
                "defense_tactics": [
                    "En Jurados: preparar exhaustivamente el *voir dire* (recusaciones con y sin causa), teoría del caso simple y potente, y litigar cada palabra de las **instrucciones finales al jurado** (arts. 371 bis/ter).",
                    "Recordar: el veredicto de NO CULPABILIDAD del jurado es **definitivo e irrecurrible** para la acusación (art. 452 inc. 1 CPPBA; CSJN 'Canales').",
                    "Si el Fiscal desiste de acusar en el alegato (y sin particular damnificado autónomo), exigir absolución (art. 368)."
                ],
                "querella_tactics": [
                    "Construir un relato cronológico probado más allá de toda duda razonable; en audiencia de cesura (art. 372), litigar agravantes y pena."
                ],
                "institutes": ["debate_oral", "juicio_jurados", "mensuracion_pena"],
                "search_terms": "debate oral TOC juicio por jurados ley 14543 voir dire instrucciones veredicto CPPBA",
                "leading_cases": ["canales", "benitez", "tarifeno", "mostaccio"]
            },
            {
                "id": "pba_casacion",
                "title": "10. Apelación (Cámara) / Casación (TCPBA)",
                "phase": "recursos",
                "x": 2040, "y": 70,
                "articles": ["Arts. 439-447 (Apelación)", "Arts. 448-466 (Casación TCPBA)", "Art. 451 (Reserva 7 días / Interposición 20 días)"],
                "deadlines": "Apelación (Correccional/Interlocutorios): 5 días (sentencia correccional 20 días según criterio/ley). Casación ante TCPBA: **reserva en 7 días** e interposición fundada en **20 días corridos**.",
                "description": "Control amplio ante la Cámara de Apelación y Garantías (correccional/garantías) o el Tribunal de Casación Penal de la PBA (criminal/jurados).",
                "defense_tactics": [
                    "CRÍTICO EN PBA: No olvidar la **manifestación de voluntad de recurrir (reserva) dentro de los 7 días** del art. 451 CPPBA antes del plazo de 20 días para interponer el recurso de casación!",
                    "Fundamentar revisión amplia de hechos y prueba (art. 448 + CSJN 'Casal'); en Jurados, atacar instrucciones defectuosas o veredicto manifiestamente contrario a la prueba (art. 448 bis).",
                    "Solicitar audiencia de informes ante la Sala del TCPBA y mantener reserva de recursos ante SCBA y CSJN."
                ],
                "querella_tactics": [
                    "Respetar los límites recursivos del art. 452/453 CPPBA (particular damnificado puede recurrir absoluciones técnicas, pero NO veredicto absolutorio de jurados)."
                ],
                "institutes": ["recurso_casacion", "recurso_apelacion", "recurso_queja"],
                "search_terms": "recurso casacion TCPBA art 448 451 reserva 7 dias 20 dias doble conforme",
                "leading_cases": ["casal", "duarte", "mohamed", "canales"]
            },
            {
                "id": "pba_scba_csjn",
                "title": "11. Recursos Extraordinarios SCBA y REF (CSJN)",
                "phase": "recursos",
                "x": 2320, "y": 70,
                "articles": ["Arts. 479-496 CPPBA (Inaplicabilidad, Nulidad, Inconstitucionalidad)", "Art. 486 bis (Queja SCBA)", "Art. 14 Ley 48 / Ac. 4/2007 CSJN"],
                "deadlines": "Recursos ante SCBA: **10 días hábiles** ante el TCPBA/Cámara. Queja ante SCBA (art. 486 bis): **5 días hábiles**. REF ante SCBA: **10 días hábiles**.",
                "description": "Superior Tribunal Provincial obligatorio (SCBA — doctrina CSJN 'Strada' y 'Di Mascio') previo al Recurso Extraordinario Federal ante la CSJN.",
                "defense_tactics": [
                    "Si la pena es inferior a 10 años (límite art. 494 CPPBA), invocar expresamente **cuestión federal suficiente / arbitrariedad** para franquear la admisibilidad ante SCBA (doctrina CSJN 'Di Mascio').",
                    "Ante denegatoria del TCPBA, interponer **Queja del art. 486 bis** en 5 días acompañando copias completas certificadas/electrónicas.",
                    "Para el REF ante CSJN, cumplir Acordada 4/2007 al milímetro."
                ],
                "querella_tactics": [
                    "Rebatir la existencia de cuestión federal o acreditar arbitrariedad manifiesta en el pronunciamiento."
                ],
                "institutes": ["recurso_inaplicabilidad", "recurso_extraordinario_federal", "recurso_queja"],
                "search_terms": "inaplicabilidad de ley SCBA art 494 486 bis Di Mascio recurso extraordinario federal",
                "leading_cases": ["di_nunzio", "casal", "giroldi"]
            },
            {
                "id": "pba_ejecucion",
                "title": "12. Ejecución Penal Bonaerense (Ley 12.256)",
                "phase": "ejecucion",
                "x": 2040, "y": 270,
                "articles": ["Arts. 497-520 CPPBA", "Ley 12.256 PBA (y modif.)", "Art. 100 Ley 12.256"],
                "deadlines": "Control permanente ante Juzgado de Ejecución Penal PBA. Apelación de incidencias en 5 días ante Cámara.",
                "description": "Régimen progresivo bonaerense: salidas transitorias, régimen abierto, libertad asistida (6 meses antes), libertad condicional, arresto domiciliario y estímulo educativo.",
                "defense_tactics": [
                    "Litigar la inconstitucionalidad de las restricciones del art. 100 Ley 12.256 cuando impiden salidas transitorias o libertad asistida por el tipo de delito.",
                    "Controlar informes del Servicio Penitenciario Bonaerense (DTC) y pedir audiencias orales ante el Juez de Ejecución para refutar informes criminológicos dogmáticos.",
                    "Interponer Hábeas Corpus colectivo o individual ante hacinamiento o falta de atención médica (doctrina 'Verbitsky')."
                ],
                "querella_tactics": [
                    "Solicitar notificación previa de beneficios liberatorios (Ley 15.232 de Víctimas PBA)."
                ],
                "institutes": ["ejecucion_penal", "habeas_corpus"],
                "search_terms": "ejecucion penal PBA ley 12256 art 100 salidas transitorias libertad asistida condicional",
                "leading_cases": ["verbitsky", "gramajo"]
            }
        ],
        "edges": [
            {"from": "pba_inicio", "to": "pba_308", "label": "Aprehensión / Citación 308"},
            {"from": "pba_308", "to": "pba_pp", "label": "Con detenido (15+15 días)"},
            {"from": "pba_308", "to": "pba_ipp_control", "label": "En libertad / IPP"},
            {"from": "pba_pp", "to": "pba_ipp_control", "label": "Cautelar resuelta"},
            {"from": "pba_ipp_control", "to": "pba_salidas", "label": "SJP / Abreviado / Mediación"},
            {"from": "pba_ipp_control", "to": "pba_sobreseimiento", "label": "Sobreseimiento / Archivo"},
            {"from": "pba_ipp_control", "to": "pba_elevacion", "label": "Requisitoria elevación"},
            {"from": "pba_elevacion", "to": "pba_338", "label": "Auto elevación firme"},
            {"from": "pba_elevacion", "to": "pba_sobreseimiento", "label": "Oposición acogida"},
            {"from": "pba_338", "to": "pba_salidas", "label": "Abreviado / SJP"},
            {"from": "pba_338", "to": "pba_debate", "label": "Fijación de debate"},
            {"from": "pba_debate", "to": "pba_casacion", "label": "Reserva 7d / Casación 20d"},
            {"from": "pba_debate", "to": "pba_ejecucion", "label": "Condena firme"},
            {"from": "pba_casacion", "to": "pba_scba_csjn", "label": "Inaplicabilidad SCBA (10d)"},
            {"from": "pba_casacion", "to": "pba_ejecucion", "label": "Sentencia firme"}
        ]
    },

    # =========================================================================
    # 3. JUSTICIA FEDERAL — SISTEMA ACUSATORIO (CPPF — LEY 27.063 / 27.482)
    # =========================================================================
    "FEDERAL_CPPF": {
        "id": "FEDERAL_CPPF",
        "name": "Justicia Federal — Sistema Acusatorio (CPPF)",
        "code": "CPPF — Ley 27.063 / T.O. Dec. 118/2019",
        "system": "Acusatorio Adversarial Oral Puro",
        "courts": "MPF Federal · Oficina Judicial · Jueces con Funciones de Garantías · Juicio · Revisión · CFCP · CSJN",
        "summary": "Sistema acusatorio federal en implementación progresiva (y con arts. 210, 221, 222 sobre medidas de coerción ya vigentes en TODO el país por Res. 2/2019 Comisión Bicameral). Toda decisión relevante se litiga en audiencias orales multipropósito.",
        "nodes": [
            {
                "id": "cppf_inicio",
                "title": "1. Inicio / Valoración Inicial / Oportunidad",
                "phase": "inicio",
                "x": 60, "y": 150,
                "articles": ["Arts. 30-35 CPPF (Disponibilidad y Oportunidad)", "Arts. 248-253 (Valoración Inicial)"],
                "deadlines": "Valoración inicial del Fiscal dentro de 15 días de recibida la denuncia/prevención.",
                "description": "El Fiscal Federal decide desestimar, archivar, aplicar criterio de oportunidad (art. 31), derivar a conciliación/reparación o iniciar investigación preliminar.",
                "defense_tactics": [
                    "Promover tempranamente criterios de oportunidad (insignificancia, pena natural, art. 31) o reparación integral (art. 59 inc. 6 CP + art. 34 CPPF).",
                    "Controlar legalidad federal de la prevención (Gendarmería, Prefectura, PSA, PFA) en controles vehiculares y requisas (art. 138 CPPF)."
                ],
                "querella_tactics": [
                    "Constituirse en querellante (arts. 83-87 CPPF) y pedir revisión ante el Fiscal Superior en 5 días si se desestima o archiva (art. 252)."
                ],
                "institutes": ["requisa_allanamiento", "reparacion_mediacion", "querella_victima"],
                "search_terms": "CPPF ley 27063 valoracion inicial criterio oportunidad art 31 conciliacion",
                "leading_cases": ["daray", "arriola", "fernandez_prieto_cidh"]
            },
            {
                "id": "cppf_formalizacion",
                "title": "2. Audiencia de Formalización de la Investigación",
                "phase": "investigacion",
                "x": 350, "y": 150,
                "articles": ["Arts. 254-260 CPPF"],
                "deadlines": "Con detenido: audiencia inmediata dentro de las 72 hs de la aprehensión (control de legalidad + formalización + cautelares en una sola audiencia multipropósito).",
                "description": "Acto oral ante el Juez de Garantías donde el Fiscal comunica al imputado el hecho preciso, calificación y prueba, fijando el plazo de la investigación preparatoria.",
                "defense_tactics": [
                    "Exigir precisión fáctica absoluta (fecha, lugar, conducta atribuida) ya que la formalización fija el objeto procesal y habilita la defensa.",
                    "Discutir el plazo razonable de investigación (proponer plazos breves menores al año según la sencillez probatoria).",
                    "Plantear ilegalidad de la detención y exclusión de evidencia obtenida en violación de garantías (art. 129 CPPF)."
                ],
                "querella_tactics": [
                    "Coadyuvar en la descripción de los hechos y solicitar medidas de aseguramiento de bienes."
                ],
                "institutes": ["indagatoria_308", "garantias_constitucionales", "nulidades"],
                "search_terms": "formalizacion investigacion preparatoria CPPF art 254 258 audiencia oral",
                "leading_cases": ["quiroga", "mattei"]
            },
            {
                "id": "cppf_coercion",
                "title": "3. Medidas de Coerción (Art. 210 — Catálogo Progresivo)",
                "phase": "coercion",
                "x": 640, "y": 40,
                "articles": ["Art. 210 CPPF (incisos a-k)", "Arts. 221-222 (Peligro de Fuga y Entorpecimiento)", "Art. 223 (Revisión)"],
                "deadlines": "Resolución inmediata en audiencia oral. Impugnación ante Juez de Revisión en 3 días (audiencia en 72 hs). Revisión periódica obligatoria.",
                "description": "Catálogo gradual y taxativo de 11 medidas (inc. 'a' promesa hasta inc. 'k' prisión preventiva como última ratio). Vigente en TODO el fuero Federal y Nacional del país.",
                "defense_tactics": [
                    "Exigir aplicación escalonada del art. 210: el Fiscal TIENE la carga de demostrar por qué resultan insuficientes las medidas de los incisos 'a' a 'j' (promesa, presentaciones, prohibición de salida, caución, pulsera electrónica, arresto domiciliario) antes de pedir prisión preventiva ('k').",
                    "Atacar fundamentaciones basadas solo en la gravedad del delito (art. 221 exige análisis integral de arraigo, comportamiento y circunstancias concretas).",
                    "Recordar: el Juez NO puede imponer prisión preventiva de oficio ni medida más grave que la pedida por el Fiscal (art. 210 último párrafo)."
                ],
                "querella_tactics": [
                    "Demostrar riesgo concreto de fuga o entorpecimiento (arts. 221-222) con evidencia objetiva para fundar cautelares intensas."
                ],
                "institutes": ["prision_preventiva", "excarcelacion_eximicion"],
                "search_terms": "art 210 CPPF medidas coercion 221 222 prision preventiva ultima ratio",
                "leading_cases": ["diaz_bessone", "loyo_fraire", "merlini", "bayarri"]
            },
            {
                "id": "cppf_investigacion",
                "title": "4. Investigación Preparatoria y Control Judicial",
                "phase": "investigacion",
                "x": 640, "y": 250,
                "articles": ["Arts. 265-268 CPPF (Plazo 1 año)", "Arts. 129-133 (Actividad Procesal Defectuosa)"],
                "deadlines": "Plazo máximo: 1 año desde la formalización (prorrogable hasta 1 año en asuntos complejos, art. 334). Vencido el plazo sin acusación: sobreseimiento.",
                "description": "Legajo de investigación desformalizado sin valor probatorio por sí mismo en juicio. La defensa puede llevar su propio legajo paralelo de investigación.",
                "defense_tactics": [
                    "Realizar investigación defensiva autónoma (entrevistas, pericias privadas, preservación digital) y solicitar auxilio judicial si un organismo niega información.",
                    "Plantear invalidez de actos defectuosos (arts. 129-133) y exclusión de prueba ilícita antes del control de acusación.",
                    "En delitos federales (Ley 23.737, tributario, lavado, contrabando), auditar cadena de custodia, pesaje/pericia química y legalidad de escuchas (art. 150)."
                ],
                "querella_tactics": [
                    "Impulsar medidas técnicas (pericias contables, informes bancarios/UIF, pericias forenses) dentro del plazo anual."
                ],
                "institutes": ["exclusion_probatoria", "estupefacientes", "penal_tributario_economico", "prueba_digital"],
                "search_terms": "CPPF investigacion preparatoria plazo 1 ano art 265 actividad procesal defectuosa",
                "leading_cases": ["arriola", "rayford", "montenegro", "daray"]
            },
            {
                "id": "cppf_salidas",
                "title": "5. Salidas Alternativas y Acuerdos (CPPF)",
                "phase": "salidas",
                "x": 940, "y": 40,
                "articles": ["Art. 34 (Conciliación)", "Art. 35 (Suspensión Proceso a Prueba)", "Arts. 323-325 (Acuerdo Pleno / Parcial)", "Art. 326 (Acuerdo de Colaboración)"],
                "deadlines": "Hasta la audiencia de control de acusación (o antes del debate según el instituto).",
                "description": "Amplia gama de soluciones tempranas: conciliación, reparación integral, probation, juicio abreviado pleno/parcial y acuerdo de juicio directo.",
                "defense_tactics": [
                    "Evaluar conciliación (art. 34) en delitos patrimoniales sin violencia grave o culposos: extingue la acción penal.",
                    "Negociar acuerdo abreviado pleno (penas hasta 6 años, art. 323) o acuerdo parcial sobre hechos para litigar solo la pena.",
                    "En Probation (art. 35): articular doctrina 'Acosta' y controlar fundamentación fiscal."
                ],
                "querella_tactics": [
                    "Participar activamente en la conciliación o acuerdo para asegurar reparación integral a la víctima."
                ],
                "institutes": ["probation_sjp", "juicio_abreviado", "reparacion_mediacion"],
                "search_terms": "CPPF art 34 conciliacion art 35 probation art 323 procedimiento abreviado",
                "leading_cases": ["acosta", "gongora"]
            },
            {
                "id": "cppf_sobreseimiento",
                "title": "6. Sobreseimiento",
                "phase": "salidas",
                "x": 940, "y": 280,
                "articles": ["Arts. 269-273 CPPF"],
                "deadlines": "Impugnable en 5 días por querella/fiscal ante Juez de Revisión.",
                "description": "Cierre definitivo con autoridad de cosa juzgada ante certeza negativa, atipicidad, justificación, prescripción o vencimiento del plazo de investigación.",
                "defense_tactics": [
                    "Exigir sobreseimiento al vencerse el plazo del art. 265 o al configurarse atipicidad/prescripción.",
                    "Oponerse a cualquier intento fiscal de reabrir investigaciones cerradas sin hechos nuevos válidos."
                ],
                "querella_tactics": [
                    "Impugnar sobreseimiento demostrando que existen medidas pendientes conducentes o errónea valoración jurídica."
                ],
                "institutes": ["sobreseimiento", "prescripcion"],
                "search_terms": "sobreseimiento CPPF art 269 273 cierre investigacion",
                "leading_cases": ["mattei", "price"]
            },
            {
                "id": "cppf_control_acusacion",
                "title": "7. Acusación y Audiencia de Control (Arts. 274-280)",
                "phase": "juicio",
                "x": 1240, "y": 150,
                "articles": ["Arts. 274-280 CPPF"],
                "deadlines": "Traslado a Defensa por 10 días para objetar la acusación, oponer excepciones y ofrecer prueba. Audiencia oral de control dentro de los 10 días.",
                "description": "Saneamiento oral obligatorio antes del juicio: se discuten vicios de la acusación, excepciones, convenciones probatorias y admisibilidad estricta de la prueba para el debate.",
                "defense_tactics": [
                    "Depurar toda evidencia ilícita, impertinente o prueba de oídas para que jamás llegue a conocimiento del Tribunal de Juicio (contaminación evitada por separación funcional).",
                    "Exigir descubrimiento probatorio completo (*discovery*, art. 274): prueba no ofrecida/exhibida oportunamente no puede usarse en juicio.",
                    "Solicitar exclusión de declaraciones previas y fijar convenciones probatorias estratégicas."
                ],
                "querella_tactics": [
                    "Presentar acusación autónoma dentro de los 5 días de notificada la acusación fiscal (art. 275)."
                ],
                "institutes": ["elevacion_juicio", "exclusion_probatoria", "nulidades"],
                "search_terms": "audiencia control acusacion CPPF art 274 279 280 descubrimiento prueba",
                "leading_cases": ["quiroga", "santillan", "benitez"]
            },
            {
                "id": "cppf_juicio",
                "title": "8. Juicio Oral, Cesura y Sentencia",
                "phase": "juicio",
                "x": 1540, "y": 150,
                "articles": ["Arts. 281-309 CPPF", "Art. 304 (Cesura: Responsabilidad vs. Pena)"],
                "deadlines": "Deliberación inmediata al cierre. Sentencia de responsabilidad y, si es condenatoria, audiencia separada de cesura de pena dentro de 5 días.",
                "description": "Debate adversarial puro sin expediente escrito en manos del tribunal. Separación obligatoria entre discusión de culpabilidad y determinación de la pena (cesura).",
                "defense_tactics": [
                    "Litigar con técnicas modernas de litigación oral: examen directo, contraexamen con control de testigos, impugnación de credibilidad con declaraciones previas (art. 295) y objeciones oportunas.",
                    "En la audiencia de **cesura de pena (art. 304)**, producir prueba específica sobre circunstancias atenuantes, historia de vida, vulnerabilidad y proporcionalidad (arts. 40 y 41 CP).",
                    "Recordar: el tribunal NO puede condenar por hechos distintos ni imponer pena superior a la solicitada por el Fiscal (art. 307)."
                ],
                "querella_tactics": [
                    "Presentar alegato de apertura claro, acreditar hechos con prueba producida en sala y fundamentar mensuración de pena en cesura."
                ],
                "institutes": ["debate_oral", "mensuracion_pena", "garantias_constitucionales"],
                "search_terms": "juicio oral CPPF cesura pena art 304 307 contraexamen objeciones",
                "leading_cases": ["benitez", "amodio", "tarifeno", "mostaccio"]
            },
            {
                "id": "cppf_impugnacion",
                "title": "9. Impugnación / Revisión (Arts. 352-366)",
                "phase": "recursos",
                "x": 1840, "y": 70,
                "articles": ["Arts. 352-366 CPPF"],
                "deadlines": "Sentencia definitiva: **10 días**. Autos interlocutorios: **3 días**. Audiencia oral de impugnación y decisión en 10/20 días.",
                "description": "Sistema unificado de impugnación oral amplia (sin las rigideces formales de la vieja casación), asegurando el doble conforme amplio del imputado.",
                "defense_tactics": [
                    "Solicitar producción de prueba en instancia de impugnación cuando sea pertinente para demostrar el error judicial (art. 361).",
                    "Si la condena se dicta por primera vez en instancia revisora (revocando absolución), exigir **revisión horizontal amplia** (doctrina CSJN 'Duarte' y Corte IDH 'Mohamed')."
                ],
                "querella_tactics": [
                    "Impugnar absoluciones dentro de los límites estrictos del art. 358 CPPF."
                ],
                "institutes": ["recurso_casacion", "recurso_apelacion"],
                "search_terms": "impugnacion CPPF art 352 358 362 revision horizontal doble conforme",
                "leading_cases": ["casal", "duarte", "mohamed", "herrera_ulloa"]
            },
            {
                "id": "cppf_cfcp_csjn",
                "title": "10. Control Extraordinario CFCP y REF (CSJN)",
                "phase": "recursos",
                "x": 2140, "y": 70,
                "articles": ["Art. 366 CPPF (Revisión Sentencia Firme)", "Art. 14 Ley 48", "Acordada 4/2007 CSJN"],
                "deadlines": "REF: 10 días hábiles ante el tribunal superior de la causa (CFCP). Queja CSJN: 5 días.",
                "description": "Instancia extraordinaria federal ante CFCP (como tribunal intermedio, doctrina 'Di Nunzio') y CSJN por cuestión federal o arbitrariedad.",
                "defense_tactics": [
                    "Asegurar agotamiento del tribunal intermedio federal (CFCP) cuando corresponda antes de ir a CSJN ('Di Nunzio').",
                    "Evaluar también acción de **Revisión de sentencia firme** (art. 366 CPPF) ante hechos nuevos, ley penal más benigna o sentencia de la Corte IDH."
                ],
                "querella_tactics": [
                    "Contestar traslado del REF demostrando ausencia de cuestión federal o fundamentación suficiente del fallo."
                ],
                "institutes": ["recurso_extraordinario_federal", "recurso_queja"],
                "search_terms": "CFCP Di Nunzio recurso extraordinario federal acordada 4/2007 revision art 366 CPPF",
                "leading_cases": ["di_nunzio", "giroldi", "casal"]
            },
            {
                "id": "cppf_ejecucion",
                "title": "11. Ejecución Penal Federal (Ley 24.660)",
                "phase": "ejecucion",
                "x": 1840, "y": 260,
                "articles": ["Arts. 374-390 CPPF", "Ley 24.660 (y ref. Ley 27.375)"],
                "deadlines": "Audiencias orales ante Juez de Ejecución para cómputo, beneficios y sanciones disciplinarias.",
                "description": "Control judicial oral y contradictorio de la pena privativa de libertad, estímulo educativo, domiciliaria y egresos anticipados.",
                "defense_tactics": [
                    "Atacar inconstitucionalidad de exclusiones automáticas del art. 56 bis Ley 24.660 (resocialización art. 5.6 CADH).",
                    "Controlar cómputo de pena, unificaciones (art. 58 CP) y reducciones por estímulo educativo (art. 140)."
                ],
                "querella_tactics": [
                    "Intervención de la víctima en audiencias de ejecución (Ley 27.372)."
                ],
                "institutes": ["ejecucion_penal", "habeas_corpus"],
                "search_terms": "ejecucion penal federal ley 24660 art 56 bis estimulo educativo domiciliaria",
                "leading_cases": ["verbitsky", "gramajo"]
            }
        ],
        "edges": [
            {"from": "cppf_inicio", "to": "cppf_formalizacion", "label": "Formalización (72 hs si detenido)"},
            {"from": "cppf_inicio", "to": "cppf_salidas", "label": "Oportunidad / Conciliación"},
            {"from": "cppf_formalizacion", "to": "cppf_coercion", "label": "Audiencia art. 210"},
            {"from": "cppf_formalizacion", "to": "cppf_investigacion", "label": "Plazo IPP (hasta 1 año)"},
            {"from": "cppf_coercion", "to": "cppf_investigacion", "label": "Cautelar resuelta"},
            {"from": "cppf_investigacion", "to": "cppf_salidas", "label": "Acuerdo / SJP"},
            {"from": "cppf_investigacion", "to": "cppf_sobreseimiento", "label": "Sobreseimiento"},
            {"from": "cppf_investigacion", "to": "cppf_control_acusacion", "label": "Acusación Fiscal"},
            {"from": "cppf_control_acusacion", "to": "cppf_juicio", "label": "Auto apertura a juicio"},
            {"from": "cppf_juicio", "to": "cppf_impugnacion", "label": "Impugnación (10 días)"},
            {"from": "cppf_juicio", "to": "cppf_ejecucion", "label": "Condena firme"},
            {"from": "cppf_impugnacion", "to": "cppf_cfcp_csjn", "label": "CFCP / REF CSJN"},
            {"from": "cppf_impugnacion", "to": "cppf_ejecucion", "label": "Confirmación firme"}
        ]
    },

    # =========================================================================
    # 4. JUSTICIA NACIONAL Y FEDERAL — SISTEMA MIXTO (CPPN — LEY 23.984)
    # =========================================================================
    "NACIONAL_CPPN": {
        "id": "NACIONAL_CPPN",
        "name": "Justicia Nacional y Federal — Sistema Mixto (CPPN)",
        "code": "CPPN — Ley 23.984 (+ Arts. 210/221/222 CPPF)",
        "system": "Mixto (Instrucción Escrita + Debate Oral) — Vigente en CABA Nacional y Comodoro Py",
        "courts": "Juzgados Nacionales Crim. y Corr. / Federales Comodoro Py · CCC / CFP · TOC / TOF · CNCCC / CFCP · CSJN",
        "summary": "Régimen operativo diario en la Justicia Nacional en lo Criminal y Correccional de CABA y en los Juzgados Federales de Comodoro Py. OJO con los plazos ultracortos de apelación (3 días) y con la aplicación obligatoria de los arts. 210, 221 y 222 del CPPF en materia de libertad!",
        "nodes": [
            {
                "id": "cppn_inicio",
                "title": "1. Denuncia / Prevención / Delegación (Art. 196)",
                "phase": "inicio",
                "x": 60, "y": 170,
                "articles": ["Arts. 174-196 CPPN", "Arts. 353 bis-353 septies (Flagrancia Ley 27.272)"],
                "deadlines": "Flagrancia (Ley 27.272): audiencia inicial dentro de 24 hs (prorrogable 24 hs); cierre en 10 a 20 días. Causas ordinarias: instrucción 4 meses (art. 207).",
                "description": "Inicio por denuncia, prevención policial o requerimiento fiscal de instrucción (art. 188). El Juez puede delegar la investigación en el Fiscal (art. 196).",
                "defense_tactics": [
                    "Presentar designación de defensor y pedir acceso al sistema LEX 100 de inmediato; verificar si existe secreto de sumario (art. 204, máx. 10 días).",
                    "Si el imputado está en libertad y teme detención, presentar de inmediato **Exención de Prisión** (art. 316 CPPN + art. 210 CPPF).",
                    "Controlar legalidad de la detención/requisa policial (art. 230 bis CPPN) y del procedimiento de Flagrancia (Ley 27.272)."
                ],
                "querella_tactics": [
                    "Solicitar ser tenido por parte querellante (arts. 82-86 CPPN) desde el inicio; la denegatoria es apelable en 3 días."
                ],
                "institutes": ["requisa_allanamiento", "excarcelacion_eximicion", "querella_victima"],
                "search_terms": "CPPN ley 23984 instruccion art 196 flagrancia ley 27272 exencion prision",
                "leading_cases": ["daray", "fiorentino", "fernandez_prieto_cidh"]
            },
            {
                "id": "cppn_indagatoria",
                "title": "2. Detención y Declaración Indagatoria (Art. 294)",
                "phase": "coercion",
                "x": 340, "y": 50,
                "articles": ["Arts. 282-286 (Detención)", "Arts. 294-305 (Indagatoria)"],
                "deadlines": "Si está detenido: indagatoria dentro de las **24 hs** (prorrogable otras 24 hs a pedido del imputado/defensor, art. 294).",
                "description": "Acto de defensa material ante el Juez (art. 294 CPPN) donde se intima el hecho y se exhiben las pruebas reunidas. Marca el inicio del plazo de 10 días para resolver situación procesal.",
                "defense_tactics": [
                    "Exigir descripción precisa del hecho y compulsa íntegra de las pruebas antes de declarar (art. 298 CPPN).",
                    "Presentar simultáneamente pedido de **Excarcelación** (arts. 317-319 CPPN + **arts. 210, 221 y 222 CPPF** + Plenario 'Díaz Bessone').",
                    "Evaluar presentar escrito aclaratorio o negarse a declarar (art. 298) y ofrecer pruebas de descargo obligatorias de evacuar (art. 304)."
                ],
                "querella_tactics": [
                    "Solicitar ampliación de indagatoria si omitieron hechos relevantes o agravantes."
                ],
                "institutes": ["indagatoria_308", "excarcelacion_eximicion", "prision_preventiva"],
                "search_terms": "declaracion indagatoria art 294 CPPN excarcelacion art 317 319 Diaz Bessone",
                "leading_cases": ["diaz_bessone", "loyo_fraire", "merlini"]
            },
            {
                "id": "cppn_situacion",
                "title": "3. Situación Procesal (306 / 309 / 336) y PP",
                "phase": "coercion",
                "x": 630, "y": 50,
                "articles": ["Art. 306 (Procesamiento)", "Art. 309 (Falta de Mérito)", "Art. 312 (Prisión Preventiva)", "Art. 336 (Sobreseimiento)", "Ley 24.390 (Plazo PP: 2 años + 1)"],
                "deadlines": "El Juez debe resolver en **10 días** desde la indagatoria. El auto de procesamiento (con o sin PP) y el embargo son **apelables en 3 días** (art. 311)!",
                "description": "Definición provisoria del mérito incriminatorio: Procesamiento (con o sin prisión preventiva y embargo art. 518), Falta de Mérito o Sobreseimiento.",
                "defense_tactics": [
                    "ALERTA DE PLAZO FATAL: Solo tenés **3 días hábiles** (art. 311 / art. 450 CPPN) para apelar el procesamiento, la prisión preventiva o el embargo! Si es denegada la excarcelación, también **3 días** (art. 332).",
                    "Cuestionar la prisión preventiva exigiendo aplicación del art. 210 CPPF (medidas alternativas menos lesivas) y control estricto de los 2 años de la Ley 24.390.",
                    "Impugnar embargos desproporcionados (art. 518) y calificaciones infladas."
                ],
                "querella_tactics": [
                    "Apelar en 3 días la falta de mérito o el sobreseimiento, y pedir embargo suficiente para garantizar costas y eventual indemnización."
                ],
                "institutes": ["procesamiento_merito", "prision_preventiva", "recurso_apelacion"],
                "search_terms": "procesamiento art 306 falta de merito art 309 prision preventiva art 312 ley 24390 CPPN",
                "leading_cases": ["diaz_bessone", "loyo_fraire", "bayarri"]
            },
            {
                "id": "cppn_nulidades_camara",
                "title": "4. Nulidades, Excepciones y Cámara (CCC / CFP)",
                "phase": "investigacion",
                "x": 630, "y": 250,
                "articles": ["Arts. 166-172 (Nulidades)", "Arts. 339-345 (Excepciones)", "Arts. 449-455 (Apelación y Audiencia Art. 454)"],
                "deadlines": "Apelación: **3 días** (por escrito). En Cámara: audiencia oral del art. 454 CPPN (o memorial escrito). Casación contra resoluciones equiparables a definitiva (ej. PP/excarcelación/prescripción): **10 días**.",
                "description": "Litigio incidental durante la instrucción y revisión ante la Cámara Nacional de Apelaciones (CCC) o Cámara Federal (CFP - Comodoro Py).",
                "defense_tactics": [
                    "Plantear nulidades absolutas (art. 167/168: afectación de garantías constitucionales) y excepciones de previo y especial pronunciamiento (falta de acción, prescripción, cosa juzgada, art. 339).",
                    "Preparar exposición oral contundente para la **audiencia del art. 454 CPPN** ante la Sala de Cámara (ir directo al agravio central y fallos propios de esa Sala).",
                    "Si la Cámara confirma prisión preventiva o rechaza prescripción/probation, recurrir en **Casación (10 días)** ante CNCCC o CFCP (doctrina 'Di Nunzio')."
                ],
                "querella_tactics": [
                    "Replicar agravios defensivos en la audiencia art. 454 y sostener el procesamiento o revocar sobreseimientos."
                ],
                "institutes": ["nulidades", "exclusion_probatoria", "recurso_apelacion", "prescripcion"],
                "search_terms": "nulidades art 166 168 excepciones art 339 audiencia art 454 CCC CFP CPPN",
                "leading_cases": ["rayford", "montenegro", "di_nunzio", "mattei"]
            },
            {
                "id": "cppn_salidas",
                "title": "5. Salidas Alternativas (Probation / Abreviado / Reparación)",
                "phase": "salidas",
                "x": 930, "y": 40,
                "articles": ["Art. 76 bis CP y Art. 293 CPPN (Probation)", "Art. 431 bis CPPN (Juicio Abreviado)", "Art. 59 inc. 6 CP (Reparación Integral)"],
                "deadlines": "Probation: desde requerimiento de elevación hasta antes del debate. Abreviado: hasta la fijación de audiencia de debate (penas pactadas hasta 6 años).",
                "description": "Vías alternativas para evitar el debate oral o extinguir la acción penal en Justicia Nacional y Federal.",
                "defense_tactics": [
                    "Invocar **reparación integral del perjuicio (art. 59 inc. 6 CP)** en delitos patrimoniales/disponibles: jurisprudencia consolidada de CNCCC y CFCP lo admite aun sin reforma local del CPPN.",
                    "En Probation (art. 76 bis CP): invocar doctrina CSJN 'Acosta' (tesis amplia) y atacar oposiciones fiscales dogmáticas sin sustento en razones de política criminal.",
                    "En Juicio Abreviado (art. 431 bis): tope de 6 años de pena solicitada por el Fiscal; controlar cómputo de reincidencia y unificaciones."
                ],
                "querella_tactics": [
                    "En violencia de género, oponer CSJN 'Góngora' contra la probation; en abreviado, la opinión de la querella no es vinculante pero debe ser oída."
                ],
                "institutes": ["probation_sjp", "juicio_abreviado", "reparacion_mediacion"],
                "search_terms": "probation art 76 bis juicio abreviado art 431 bis reparacion integral art 59 inc 6 CNCCC CFCP",
                "leading_cases": ["acosta", "gongora"]
            },
            {
                "id": "cppn_clausura",
                "title": "6. Clausura de Instrucción y Elevación (Art. 349)",
                "phase": "juicio",
                "x": 930, "y": 250,
                "articles": ["Arts. 346-353 CPPN"],
                "deadlines": "Vista al Fiscal/Querella (6 días). Traslado a la Defensa por **6 días** (art. 349) para oponer excepciones o instar sobreseimiento. Auto de elevación (art. 351): irrecurrible por regla (art. 352), salvo excepciones/nulidades.",
                "description": "Cierre de la instrucción escrita. Si el Fiscal pide sobreseimiento y no hay querella, rige doctrina CSJN 'Quiroga' (inconstitucionalidad del art. 348 consulta forzada).",
                "defense_tactics": [
                    "Si el Fiscal pidió sobreseimiento (sin querella autónoma), invocar **CSJN 'Quiroga'** para exigir sobreseimiento obligatorio sin consulta a Cámara.",
                    "Presentar oposición fundada dentro de los **6 días** del art. 349 (pedir sobreseimiento, oponer excepciones y denunciar nulidades de la requisitoria).",
                    "Recordar que si la Defensa NO se opone en 6 días, la causa se eleva por decreto simple."
                ],
                "querella_tactics": [
                    "Formular requerimiento de elevación a juicio autónomo (doctrina CSJN 'Santillán') para habilitar el debate aunque el Fiscal solicite sobreseimiento."
                ],
                "institutes": ["elevacion_juicio", "sobreseimiento", "garantias_constitucionales"],
                "search_terms": "clausura instruccion art 346 349 elevacion a juicio CPPN Quiroga Santillan",
                "leading_cases": ["quiroga", "santillan"]
            },
            {
                "id": "cppn_citacion",
                "title": "7. Citación a Juicio y Ofrecimiento de Prueba (Art. 354)",
                "phase": "juicio",
                "x": 1220, "y": 150,
                "articles": ["Arts. 354-359 CPPN"],
                "deadlines": "**10 días** desde la citación a juicio ante el TOC o TOF para examinar actuaciones, ofrecer prueba, plantear nulidades de instrucción y recusaciones.",
                "description": "Etapa preliminar ante el Tribunal Oral (Criminal Nacional o Federal). Oportunidad clave para ofrecer prueba de descargo, solicitar instrucción suplementaria (art. 357) y depurar prueba ilícita.",
                "defense_tactics": [
                    "Ofrecer prueba completa dentro de los 10 días (testigos con indicación de hechos sobre los que depondrán, peritos de parte, oficios, instrucción suplementaria art. 357).",
                    "Oponerse a la incorporación por lectura de testimonios de instrucción que no fueron controlados por la defensa (CSJN 'Benítez').",
                    "Evaluar planteo de recusación por temor objetivo de parcialidad si algún juez intervino previamente (CSJN 'Llerena' / 'Dieser y Fraticelli')."
                ],
                "querella_tactics": [
                    "Ofrecer toda la prueba testimonial y documental de cargo dentro de los 10 días perentorios del art. 354."
                ],
                "institutes": ["debate_oral", "exclusion_probatoria", "garantias_constitucionales"],
                "search_terms": "citacion a juicio art 354 CPPN ofrecimiento prueba instruccion suplementaria art 357 TOC TOF",
                "leading_cases": ["benitez", "llerena", "dieser_fraticelli"]
            },
            {
                "id": "cppn_debate",
                "title": "8. Debate Oral y Sentencia (TOC / TOF)",
                "phase": "juicio",
                "x": 1510, "y": 150,
                "articles": ["Arts. 363-404 CPPN"],
                "deadlines": "Lectura del veredicto al finalizar el debate; lectura de fundamentos dentro de los **5 días hábiles** (ampliable en debates complejos).",
                "description": "Juicio oral y público ante Tribunal Oral Criminal (TOC) o Tribunal Oral Federal (TOF). Producción probatoria, alegatos (art. 393), últimas palabras del imputado y sentencia.",
                "defense_tactics": [
                    "Si el Fiscal solicita la absolución en el alegato del art. 393 (y sin acusación de querella), el Tribunal **no puede condenar** (CSJN 'Tarifeño', 'Mostaccio').",
                    "Vigilar la congruencia entre el requerimiento de elevación, el alegato y la sentencia (y prohibición de imponer pena mayor a la pedida por el acusador — CSJN 'Amodio').",
                    "Dejar planteada formal reserva de Casación y de Caso Federal."
                ],
                "querella_tactics": [
                    "Formular alegato acusatorio completo (art. 393) precisando calificación, participación y pedido de pena fundado en arts. 40 y 41 CP."
                ],
                "institutes": ["debate_oral", "mensuracion_pena", "garantias_constitucionales"],
                "search_terms": "debate oral TOC TOF art 393 sentencia CPPN Tarifeno Mostaccio Amodio",
                "leading_cases": ["tarifeno", "mostaccio", "amodio", "benitez"]
            },
            {
                "id": "cppn_casacion",
                "title": "9. Recurso de Casación (CNCCC / CFCP)",
                "phase": "recursos",
                "x": 1800, "y": 60,
                "articles": ["Arts. 456-473 CPPN", "Art. 463 (Plazo 10 días)", "Art. 476 (Queja 3 días)"],
                "deadlines": "Interposición fundada ante el TOC/TOF: **10 días hábiles** desde lectura de fundamentos. Si se deniega: **Queja en 3 días** ante CNCCC o CFCP.",
                "description": "Instancia revisora amplia y obligatoria ante la Cámara Nacional de Casación (CNCCC) o la Cámara Federal de Casación Penal (CFCP) bajo estándar CSJN 'Casal'.",
                "defense_tactics": [
                    "Exigir revisión del máximo rendimiento probatorio y jurídico sin limitar el análisis a cuestiones de puro derecho (CSJN 'Casal', art. 8.2.h CADH).",
                    "Presentar breves notas / participar en la audiencia de trámite (arts. 465 y 468 CPPN) ampliando fundamentos.",
                    "Si Casación revoca absolución y condena por primera vez, exigir **casación horizontal** ante otra Sala ('Duarte')."
                ],
                "querella_tactics": [
                    "Demostrar arbitrariedad manifiesta o errónea aplicación de la ley sustantiva (art. 456 inc. 1 y 2) dentro de los límites del art. 458/460."
                ],
                "institutes": ["recurso_casacion", "recurso_queja"],
                "search_terms": "recurso casacion CNCCC CFCP art 456 463 Casal Duarte queja art 476 CPPN",
                "leading_cases": ["casal", "duarte", "di_nunzio", "giroldi"]
            },
            {
                "id": "cppn_ref",
                "title": "10. Recurso Extraordinario Federal y Queja (CSJN)",
                "phase": "recursos",
                "x": 2100, "y": 60,
                "articles": ["Art. 14 Ley 48", "Art. 257 CPCCN", "Acordada 4/2007 CSJN"],
                "deadlines": "REF ante CNCCC/CFCP: **10 días hábiles**. Queja directa ante CSJN: **5 días hábiles** (exento de depósito previo en defensa penal en causas criminales).",
                "description": "Instancia máxima ante la Corte Suprema de Justicia de la Nación por cuestión federal, arbitrariedad de sentencia o gravedad institucional.",
                "defense_tactics": [
                    "Cumplir rigurosamente la Acordada 4/2007 CSJN (carátula obligatoria, máx. 40 páginas, 26 renglones, letra ≥12, refutación de todos y cada uno de los fundamentos autónomos del fallo).",
                    "Acreditar introducción oportuna y mantenimiento ininterrumpido de la cuestión federal desde la primera oportunidad."
                ],
                "querella_tactics": [
                    "Responder el traslado del art. 257 demostrando incumplimiento de la Acordada 4/2007 o ausencia de cuestión federal directa."
                ],
                "institutes": ["recurso_extraordinario_federal", "recurso_queja"],
                "search_terms": "recurso extraordinario federal ley 48 acordada 4/2007 CSJN queja arbitrariedad",
                "leading_cases": ["di_nunzio", "giroldi", "casal"]
            },
            {
                "id": "cppn_ejecucion",
                "title": "11. Ejecución Penal Nacional/Federal (Ley 24.660)",
                "phase": "ejecucion",
                "x": 1800, "y": 260,
                "articles": ["Arts. 490-515 CPPN", "Ley 24.660 (y ref. Ley 27.375)"],
                "deadlines": "Impugnación del cómputo de pena: 3 días (art. 493). Recursos contra resoluciones del Juez de Ejecución: Casación en 10 días (art. 491).",
                "description": "Control judicial de la ejecución de pena ante Juzgados Nacionales de Ejecución Penal o Juez de Ejecución del TOF.",
                "defense_tactics": [
                    "Verificar cómputo de detención y unificación de penas/condenas (art. 58 CP).",
                    "Plantear estímulo educativo (art. 140), arresto domiciliario (art. 32), salidas transitorias, libertad condicional/asistida e inconstitucionalidad del art. 56 bis Ley 24.660."
                ],
                "querella_tactics": [
                    "Participación de la víctima conforme Ley 27.372 en incidencias liberatorias."
                ],
                "institutes": ["ejecucion_penal", "habeas_corpus"],
                "search_terms": "ejecucion penal art 491 493 CPPN ley 24660 computo libertad condicional domiciliaria",
                "leading_cases": ["verbitsky", "gramajo"]
            }
        ],
        "edges": [
            {"from": "cppn_inicio", "to": "cppn_indagatoria", "label": "Citación / Detención (24 hs)"},
            {"from": "cppn_indagatoria", "to": "cppn_situacion", "label": "Plazo 10 días"},
            {"from": "cppn_situacion", "to": "cppn_nulidades_camara", "label": "Apelación (3 días!)"},
            {"from": "cppn_situacion", "to": "cppn_clausura", "label": "Procesamiento firme"},
            {"from": "cppn_nulidades_camara", "to": "cppn_clausura", "label": "Instrucción confirmada"},
            {"from": "cppn_clausura", "to": "cppn_salidas", "label": "Probation / Abreviado / Rep."},
            {"from": "cppn_clausura", "to": "cppn_citacion", "label": "Elevación a TOC/TOF"},
            {"from": "cppn_citacion", "to": "cppn_salidas", "label": "Acuerdo previo debate"},
            {"from": "cppn_citacion", "to": "cppn_debate", "label": "Fijación de debate"},
            {"from": "cppn_debate", "to": "cppn_casacion", "label": "Casación (10 días)"},
            {"from": "cppn_debate", "to": "cppn_ejecucion", "label": "Condena firme"},
            {"from": "cppn_casacion", "to": "cppn_ref", "label": "REF CSJN (10 días)"},
            {"from": "cppn_casacion", "to": "cppn_ejecucion", "label": "Confirmación firme"}
        ]
    }
}


def list_jurisdictions_summary() -> list[dict[str, Any]]:
    out = []
    for jid, data in PROCEDURAL_MAPS.items():
        out.append(
            {
                "id": jid,
                "name": data["name"],
                "code": data["code"],
                "system": data["system"],
                "courts": data["courts"],
                "summary": data["summary"],
                "node_count": len(data["nodes"]),
            }
        )
    return out


def get_jurisdiction_map(jurisdiction_id: str) -> dict[str, Any] | None:
    return PROCEDURAL_MAPS.get(jurisdiction_id)


def get_stage_node(jurisdiction_id: str, stage_id: str) -> dict[str, Any] | None:
    jmap = PROCEDURAL_MAPS.get(jurisdiction_id)
    if not jmap:
        return None
    for n in jmap["nodes"]:
        if n["id"] == stage_id:
            return n
    return None
