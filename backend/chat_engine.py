"""Motor Conversacional Jurídico Penal de LEX PENAL AR (Memoria Multi-Turno + Razonamiento Fáctico-Jurídico + RAG Diversificado + LLM opcional)."""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, timedelta
from typing import Any

import httpx

from .calculators import (
    calculate_deadline,
    calculate_prescription,
    calculate_preventive_detention,
)
from .database import db_session, deserialize_case_row, deserialize_doc_row, utc_now
from .legal_ner import extract_legal_entities
from .procedural_knowledge import PROCEDURAL_MAPS, get_jurisdiction_map
from .real_cases_db import REAL_LEADING_CASES, get_leading_cases_by_ids
from .semantic_index import VECTORS_FILE, hybrid_search

# Stopwords ampliadas (incluye muletillas conversacionales argentinas que antes ensuciaban la búsqueda)
_STOPWORDS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "a", "en",
    "por", "para", "con", "sin", "sobre", "entre", "hasta", "desde", "hacia", "que", "quien",
    "como", "donde", "cuando", "cual", "cuales", "mi", "mis", "tu", "tus", "su", "sus",
    "me", "te", "se", "le", "les", "lo", "nos", "yo", "vos", "usted", "ellos", "tengo",
    "tiene", "tene", "tené", "tener", "cuenta", "encuentra", "enmarque", "enmarca", "lleva",
    "llevo", "hace", "esta", "está", "estan", "están", "este", "esta", "esto", "ese", "esa",
    "eso", "fue", "son", "ser", "es", "era", "muy", "mas", "más", "pero", "porque", "si",
    "no", "ya", "todavia", "todavía", "tambien", "también", "todo", "toda", "todos", "todas",
    "algo", "nada", "caso", "causa", "expediente", "biblioteca", "libros", "libro", "doctrina",
    "jurisprudencia", "fallos", "decime", "buscame", "buscar", "armame", "redactame", "haceme",
    "dame", "quiero", "necesito", "puedo", "hacer", "hago", "hay", "puede", "pueden", "debo",
    "favor", "hola", "buenas", "buen", "dia", "día", "tardes", "noches", "che", "escucha",
    "mira", "mirá", "aca", "acá", "ahi", "ahí", "cliente", "imputado", "tema", "cuestion",
    "cuestión", "respecto", "acerca", "puntual", "concreto", "concreta", "favor", "podes",
    "podés", "ayudame", "ayuda", "ver", "fijate", "decirme", "sobre", "tras", "luego",
}

_NON_PENAL_NOISE_PATTERNS = (
    "sicam", "afip", "anses", "monotributo", "jubilaci", "sucesiones", "belluscio",
    "concursos y quiebras", "derecho comercial", "derecho laboral", "ley de contrato de trabajo",
)

_PBA_CITIES = (
    "lomas de zamora", "la plata", "san isidro", "quilmes", "moron", "morón",
    "la matanza", "san martin", "san martín", "avellaneda", "lanus", "lanús", "tigre",
    "mar del plata", "bahia blanca", "bahía blanca", "mercedes", "zarate", "zárate",
    "campana", "junin", "junín", "pergamino", "dolores", "azul", "necochea", "tandil",
    "trenque lauquen", "moreno", "general rodriguez", "pilar", "escobar", "florencio varela",
    "berazategui", "almirante brown", "esteban echeverria", "ezeiza", "vicente lopez",
    "provincia de buenos aires", "provincia", "pba", "cppba", "11.922", "11922", "ufi", "ipp",
    "art. 336", "art 336", "art. 308", "art 308", "garantías", "garantias",
)

_CABA_HINTS = (
    "caba", "ciudad de buenos aires", "ciudad autónoma", "ciudad autonoma", "capital federal",
    "porteño", "porteña", "cppcaba", "ley 2303", "2303", "pcyf", "contravencional",
    "tsj caba", "mpf caba",
)

_FEDERAL_CPPF_HINTS = (
    "cppf", "federal acusatorio", "ley 27.063", "27063", "27.482", "audiencia de formalización",
    "formalizacion", "control de la acusación", "control de la acusacion", "rosario", "salta",
    "jujuy", "mendoza", "comodoro rivadavia",
)

_NACIONAL_CPPN_HINTS = (
    "cppn", "ley 23.984", "23984", "comodoro py", "nacional en lo criminal", "correccional",
    "justicia nacional", "procesamiento", "auto de procesamiento", "indagatoria 294", "art. 294",
    "federal mixto", "cámara nacional", "camara nacional", "ccc ", "cfp ",
)

# =============================================================================
# ESCENARIOS JURÍDICO-PENALES REALES (Mapeo de hechos -> doctrina + fallos + estrategia)
# =============================================================================
LEGAL_SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "ejecucion_domiciliaria_salud",
        "title": "Ejecución Penal, Prisión Domiciliaria y Derecho a la Salud (Adecuación de Condiciones)",
        "patterns": [
            r"ejecuci[oó]n\s+penal", r"prisi[oó]n\s+domiciliaria", r"detenci[oó]n\s+domiciliaria",
            r"caminata\w*", r"tobillera", r"monitoreo\s+electr[oó]nico", r"derecho\s+a\s+la\s+salud",
            r"reglas\s+mandela", r"romero\s+cacharane", r"personas\s+mayores", r"27\.?360",
            r"12\.?256", r"24\.?660", r"adecuaci[oó]n\s+de\s+(?:las\s+)?condiciones",
        ],
        "fts_query": '("prision domiciliaria" OR "ejecucion penal" OR "derecho a la salud" OR "Romero Cacharane") AND (salud OR domiciliaria OR ejecucion OR Mandela OR proporcionalidad)',
        "fts_fallback": '"prision domiciliaria" OR "Romero Cacharane" OR "ejecucion penal"',
        "leading_cases": ["verbitsky", "gramajo"],
        "analysis_by_jur": {
            "PBA": (
                "En **Ejecución Penal de PBA (Ley 12.256 y control judicial pleno según CSJN *Romero Cacharane*, Fallos 327:388)**, cuando la vía de salidas transitorias está vedada (art. 100 Ley 12.256 / art. 56 bis Ley 24.660), el encuadre correcto es la **adecuación de las condiciones de cumplimiento de la prisión domiciliaria por razones de salud** basada en prueba médica sobreviniente y control proporcional.\n"
                "- **Ejes clave:** Derecho a la salud de personas mayores privadas de libertad (arts. 18 y 75 inc. 22 CN; art. 12 PIDESC; Convención Interamericana de Personas Mayores — Ley 27.360, art. 13 sobre personas mayores privadas de libertad y art. 19 sobre derecho a la salud), Regla 23 de las Reglas Mandela por analogía, y control médico oficial subsidiario."
            ),
            "DEFAULT": (
                "En **Ejecución Penal y Prisión Domiciliaria**, las condiciones de cumplimiento pueden adecuarse por el juez de ejecución frente a **hechos y prueba médica sobreviniente** (CSJN *Romero Cacharane*, Fallos 327:388; derecho a la salud arts. 18 y 75 inc. 22 CN; Reglas Mandela)."
            ),
        },
        "followup_question": "Para redactar un escrito forense extenso y a medida siguiendo todas tus instrucciones punto por punto, asegurate de tener conectado un motor IA en **⚙️ Motor** (Gemini API, OpenAI u Ollama local).",
    },
    {
        "id": "plazo_razonable_inactividad",
        "title": "Plazo Razonable, Insubsistencia de la Acción Penal e Inactividad Procesal",
        "patterns": [
            r"inactiv\w*", r"paraliz\w*", r"parado\b", r"parada\b", r"sin\s+movimiento",
            r"cajonead\w*", r"demor\w*", r"dilaci[oó]n", r"plazo\s+razonable",
            r"duraci[oó]n\s+razonable", r"insubsistencia", r"exceso\s+de\s+duraci[oó]n",
            r"(?:dos|2|tres|3|cuatro|4|cinco|5|varios)\s+a[ñn]os\s+(?:sin|inactiv|paraliz|demor|esperando|parado)",
            r"prescrip\w*", r"prescrib\w*", r"art\.?\s*67\b", r"art\.?\s*282\b",
        ],
        "fts_query": '("plazo razonable" OR "duracion razonable" OR "insubsistencia" OR Mattei) AND (prescripcion OR proceso OR inactividad OR sobreseimiento OR elevacion)',
        "fts_fallback": '"plazo razonable" OR "duracion razonable" OR "insubsistencia"',
        "leading_cases": ["mattei", "price", "farina", "bayarri", "bulacio"],
        "analysis_by_jur": {
            "PBA": (
                "En **Provincia de Buenos Aires (CPPBA)**, cuando una IPP ya tiene **requerimiento de elevación a juicio** y lleva **años inactiva sin avance estatal**, el encuadre doctrinario y táctico se apoya en **tres pilares acumulables**:\n"
                "1. **Insubsistencia de la acción penal por violación al Plazo Razonable (arts. 18 y 75 inc. 22 CN; art. 8.1 CADH; art. 14.3.c PIDCP; art. 15 Const. PBA; art. 2 CPPBA):** La doctrina procesal penal (Daniel Pastor, Julio Maier, Ángela Ledesma, Pedro Bertolino) y la CSJN desde *Mattei* (Fallos 272:188) y *Price* sostienen que la garantía a ser juzgado sin dilaciones indebidas es **autónoma de la prescripción** y habilita el **sobreseimiento por extinción/insubsistencia de la acción penal** (art. 323 inc. 1 CPPBA) cuando la parálisis es atribuible exclusivamente al Estado (juzgado/fiscalía) y no a maniobras dilatorias de la defensa.\n"
                "2. **Control estricto de Prescripción tras el Requerimiento de Elevación (arts. 62 y 67 inc. 'c' CP y CSJN *Farina*, Fallos 342:2344):** El requerimiento acusatorio de elevación a juicio interrumpió el curso de la prescripción en la fecha de su presentación, pero **desde ese día volvió a correr íntegramente el plazo** (art. 67 CP). Si en estos 2 años **no se dictó auto de citación a juicio (inc. 'd')** ni hubo otro acto interruptivo taxativo:\n"
                "   - Para delitos cuya pena máxima sea **≤ 2 años**, la acción penal **YA PRESCRIBIÓ** (piso mínimo del art. 62 inc. 2 CP).\n"
                "   - Si la pena máxima es mayor, igual esos 2 años de inactividad absoluta (\"tiempos muertos\" procesales) son prueba directa de **dilación indebida injustificada** bajo los 4 criterios de Corte IDH (*Suárez Rosero*, *Valle Jaramillo*, *Bayarri*): complejidad del asunto, actividad del interesado, conducta de las autoridades judiciales y afectación a la situación jurídica del imputado.\n"
                "3. **Caducidad / Vencimiento de plazos de la IPP y del control jurisdiccional (arts. 282, 283 y 337 CPPBA):** La IPP tiene plazo legal de 4 meses (+ prórroga fundada). Además, tras la oposición o vencido el traslado del art. 336, el Juez de Garantías debe resolver la elevación en **5 días** (art. 337 CPPBA). Una paralización de 2 años en esa instancia constituye una mora judicial grave que habilita plantear **sobreseimiento por violación al plazo razonable** (y eventualmente pronto despacho / queja por retardo de justicia si conviene destrabar, aunque **estratégicamente para la Defensa** suele convenir plantear directamente la **extinción/insubsistencia** y no \"despertar\" un expediente si está cerca de prescribir)."
            ),
            "DEFAULT": (
                "Cuando una causa penal ya tiene requerimiento acusatorio / elevación a juicio y acumula **años de inactividad estatal absoluta**, el encuadre central combina:\n"
                "1. **Violación al derecho a ser juzgado en un Plazo Razonable / Insubsistencia de la acción penal (art. 8.1 CADH, art. 14.3.c PIDCP, art. 18 CN; CSJN *Mattei*, *Price*):** Garantía autónoma que permite exigir el **sobreseimiento** cuando existieron períodos prolongados de inactividad injustificada atribuible únicamente al órgano judicial o fiscal.\n"
                "2. **Cómputo de Prescripción desde el Requerimiento (arts. 62 y 67 inc. 'c' CP; CSJN *Farina*):** El requerimiento de elevación es acto interruptivo taxativo; desde su fecha corre de cero el plazo legal hasta el próximo acto interruptivo válido (auto de citación a juicio). Verificar primero si la escala penal ya alcanzó la prescripción antes de activar el expediente.\n"
                "3. **Criterios de ponderación (Corte IDH *Bayarri*, *Bulacio*):** Demostrar baja complejidad probatoria, conducta procesal leal de la defensa (sin planteos dilatorios), parálisis total imputable al Estado y afectación concreta al proyecto de vida del imputado."
            ),
        },
        "followup_question": "Para afinar el planteo exacto (y ver si **ya prescribió** o conviene plantear **insubsistencia por plazo razonable** sin despertar la causa): ¿qué **delito / calificación legal** le imputan, en qué **fecha exacta** presentaron el requerimiento de elevación y si **ya hubo auto de elevación / citación a juicio** o quedó trabado en Garantías?",
    },
    {
        "id": "requisa_exclusion_probatoria",
        "title": "Nulidad de Requisa / Allanamiento sin Orden y Regla de Exclusión Probatoria",
        "patterns": [
            r"requisa", r"allanamiento", r"sin\s+orden", r"olfato\s+policial", r"actitud\s+sospechosa",
            r"exclusi[oó]n\s+probatoria", r"fruto\s+del\s+[aá]rbol", r"cadena\s+de\s+custodia",
            r"secuestro\s+ilegal", r"testigos?\s+de\s+actuaci[oó]n",
        ],
        "fts_query": '("exclusion probatoria" OR "requisa" OR "allanamiento sin orden" OR "fruto del arbol") AND (nulidad OR "causa probable" OR policia OR Daray OR Fiorentino)',
        "fts_fallback": 'requisa OR "exclusion probatoria" OR allanamiento',
        "leading_cases": ["daray", "fernandez_prieto_cidh", "fiorentino", "rayford", "montenegro"],
        "analysis_by_jur": {
            "DEFAULT": (
                "El eje doctrinario y jurisprudencial frente a una **requisa o allanamiento sin orden judicial** es la **nulidad absoluta del acto inicial y la regla de exclusión probatoria** (extensiva a toda prueba derivada — *fruto del árbol envenenado*):\n"
                "1. **Ausencia de circunstancias previas y concomitantes objetivas (CSJN *Daray*, Fallos 317:1985; Corte IDH *Fernández Prieto y Tumbeiro*, 2020):** El mero \"nerviosismo\" o \"actitud sospechosa\" invocado ex post por la policía NO legitima interceptar ni requisar sin orden judicial.\n"
                "2. **Consentimiento viciado en allanamientos (CSJN *Fiorentino*, Fallos 306:1752; *Rayford*, Fallos 308:733):** La mera falta de oposición frente a la autoridad policial armada no equivale a consentimiento libre e informado.\n"
                "3. **Extensión invalidante (CSJN *Montenegro* y *Rayford*):** Si no existe un cauce independiente de investigación previo y lícito, corresponde excluir todo el secuestro y solicitar el **sobreseimiento** por orfandad probatoria."
            ),
        },
        "followup_question": "¿Cómo fue exactamente la interceptación o el ingreso (vía pública, vehículo, domicilio), si hubo **testigos de actuación** desde el inicio y qué se secuestró?",
    },
    {
        "id": "prision_preventiva_libertad",
        "title": "Prisión Preventiva, Excarcelación, Riesgos Procesales y Morigeración",
        "patterns": [
            r"prisi[oó]n\s+preventiva", r"excarcelaci[oó]n", r"eximici[oó]n", r"morige\w*",
            r"domiciliaria", r"peligro\s+de\s+fuga", r"entorpecimiento", r"riesgo\w*\s+procesal",
            r"detenido", r"aprehendido", r"24\.?390", r"art\.?\s*158\b", r"art\.?\s*210\b",
        ],
        "fts_query": '("prision preventiva" OR excarcelacion OR "peligro de fuga" OR "riesgos procesales") AND (arraigo OR cautelar OR "Diaz Bessone" OR morigeracion)',
        "fts_fallback": '"prision preventiva" OR excarcelacion',
        "leading_cases": ["diaz_bessone", "loyo_fraire", "merlini", "bayarri", "verbitsky"],
        "analysis_by_jur": {
            "DEFAULT": (
                "En materia de **libertad ambulatoria / prisión preventiva**, la doctrina constitucional y la jurisprudencia fijan que el encarcelamiento cautelar es **excepcional, proporcional y ultima ratio**:\n"
                "1. **Prohibición de fundar la cautelar solo en la escala penal (CFCP Plenario *Díaz Bessone* N° 13; CSJN *Loyo Fraire*, Fallos 337:194):** La gravedad del delito o la imposibilidad de condena condicional NO alcanzan; la acusación debe probar **indicadores concretos y actuales** de peligro de fuga o entorpecimiento.\n"
                "2. **Medidas alternativas menos gravosas (arts. 159/163 CPPBA; art. 174 CPPCABA; art. 210 CPPF):** Acreditar arraigo documentado (domicilio constatado, trabajo, familia, referente) y ofrecer subsidiariamente presentaciones periódicas, caución, prohibición de salida o arresto domiciliario con monitoreo.\n"
                "3. **Control estricto de plazos:** En PBA controlar el plazo de **15 días (+15 prorrogables)** del art. 158 CPPBA para pedir prisión preventiva; a nivel general, el tope de **2 años** de la Ley 24.390 (y doctrina *Bayarri* / *Verbitsky*)."
            ),
        },
        "followup_question": "¿Desde qué fecha está detenido, qué arraigo podés documentar y si ya dictaron el auto de prisión preventiva o todavía está en plazo fiscal?",
    },
    {
        "id": "dolo_tipicidad_autoria",
        "title": "Teoría del Delito: Dolo Eventual, Culpa, Imputación Objetiva, Autoría y Participación",
        "patterns": [
            r"dolo\s+eventual", r"culpa\s+consciente", r"imputaci[oó]n\s+objetiva", r"autor[ií]a",
            r"coautor[ií]a", r"part[ií]cipe", r"dominio\s+del\s+hecho", r"tentativa",
            r"leg[ií]tima\s+defensa", r"imputabilidad", r"error\s+de\s+tipo", r"error\s+de\s+prohibici[oó]n",
            r"antijuridicidad", r"culpabilidad", r"tipicidad", r"roxin", r"zaffaroni", r"jakobs", r"bacigalupo",
        ],
        "fts_query": '("dolo eventual" OR "dominio del hecho" OR "imputacion objetiva" OR "autoria" OR "culpabilidad" OR "tipicidad") AND (penal OR delito OR conducta OR resultado)',
        "fts_fallback": '"dolo eventual" OR autoria OR tipicidad OR culpabilidad',
        "leading_cases": ["gramajo", "arriola"],
        "analysis_by_jur": {
            "DEFAULT": (
                "En el plano de la **Teoría del Delito (Derecho Penal Parte General)**, tenés en tu propia biblioteca los tratados completos de **Roxin, Zaffaroni, Jakobs, Mir Puig, Bacigalupo, Righi, Donna y Gustavo Vitale**.\n"
                "El abordaje dogmático exige desagregar ordenadamente: **conducta -> tipicidad objetiva (riesgo permitido, imputación objetiva) -> tipicidad subjetiva (dolo directo/eventual vs. culpa consciente, error de tipo) -> antijuridicidad (causas de justificación) -> culpabilidad (imputabilidad, error de prohibición)**, para atacar el eslabón más débil de la imputación fiscal."
            ),
        },
        "followup_question": "¿Qué elemento concreto del tipo o de la participación querés atacar (por ejemplo, bajar de dolo eventual a culpa, discutir coautoría funcional o plantear atipicidad)?",
    },
    {
        "id": "elevacion_juicio_oposicion",
        "title": "Oposición al Requerimiento de Elevación a Juicio y Control de la Acusación",
        "patterns": [
            r"requerimiento\s+de\s+elevaci[oó]n", r"elevaci[oó]n\s+a\s+juicio", r"requisitoria",
            r"oposici[oó]n\s+a\s+la\s+elevaci[oó]n", r"art\.?\s*336\b", r"art\.?\s*334\b",
            r"art\.?\s*349\b", r"control\s+de\s+la\s+acusaci[oó]n", r"sobreseimiento",
        ],
        "fts_query": '("requerimiento de elevacion" OR "elevacion a juicio" OR "oposicion a la elevacion" OR sobreseimiento) AND (acusacion OR defensa OR nulidad OR "art. 336" OR "art. 334")',
        "fts_fallback": '"elevacion a juicio" OR requisitoria OR sobreseimiento',
        "leading_cases": ["quiroga", "santillan", "mattei", "farina"],
        "analysis_by_jur": {
            "PBA": (
                "En **PBA (arts. 334 a 337 CPPBA)**, frente al **requerimiento de elevación a juicio** la defensa dispone de **15 días corridos** (art. 336) para oponerse instando: **(a)** nulidades de la requisitoria (falta de descripción clara, precisa y circunstanciada del hecho — art. 335 / afectación del derecho de defensa), **(b)** excepciones perentorias o dilatorias (prescripción, falta de acción, insubsistencia por plazo razonable), **(c)** sobreseimiento (art. 323 CPPBA) o **(d)** cambio de calificación legal."
            ),
            "DEFAULT": (
                "En la **etapa intermedia / crítica de la acusación**, el objetivo central es el filtro jurisdiccional: atacar vicios formales de la requisitoria (indeterminación del hecho o violación de congruencia respecto de la indagatoria), plantear excepciones (prescripción / plazo razonable), instar el sobreseimiento o discutir la calificación legal y la admisibilidad probatoria."
            ),
        },
        "followup_question": "¿Todavía estás dentro del plazo de oposición o el requerimiento ya fue presentado hace tiempo?",
    },
    {
        "id": "recursos_casacion",
        "title": "Recursos, Casación, Doble Conforme y Revisión Amplia",
        "patterns": [
            r"casaci[oó]n", r"apelaci[oó]n", r"doble\s+conforme", r"recurso\s+extraordinario",
            r"arbitrariedad", r"in\s+dubio\s+pro\s+reo", r"reformatio\s+in\s+pejus", r"queja",
        ],
        "fts_query": '(casacion OR "doble conforme" OR "maximo rendimiento" OR arbitrariedad) AND (recurso OR sentencia OR prueba OR Casal)',
        "fts_fallback": 'casacion OR "doble conforme" OR apelacion',
        "leading_cases": ["casal", "duarte", "herrera_ulloa", "di_nunzio", "giroldi"],
        "analysis_by_jur": {
            "PBA": (
                "**Plazos clave en Provincia de Buenos Aires (CPPBA):**\n"
                "- **Recurso de Casación ante el TCPBA (art. 451 CPPBA):**\n"
                "  1. **Reserva / manifestación de intención de recurrir:** dentro de los **7 días corridos** desde la notificación de la sentencia/resolución (ante el mismo tribunal que la dictó).\n"
                "  2. **Interposición fundada del recurso de casación:** dentro de los **20 días corridos** desde la notificación (con plazo de gracia de las 4 primeras horas hábiles del día siguiente hábil, art. 139 CPPBA).\n"
                "- **Recurso de Apelación ante Cámara de Apelación y Garantías (art. 441 CPPBA):** **5 días** (autos interlocutorios y resoluciones de Garantías; sentencia correccional 20 días).\n"
                "- **Recursos Extraordinarios ante la SCBA (art. 483 CPPBA):** **10 días hábiles** (Queja art. 486 bis: **5 días hábiles**).\n\n"
                "En cuanto al alcance de la revisión rige la **teoría del máximo rendimiento** (CSJN *Casal*, Fallos 328:3399; Corte IDH *Herrera Ulloa*) y el **doble conforme amplio** (CSJN *Duarte* y *Mohamed*)."
            ),
            "CABA": (
                "**Plazos recursivos en CABA (CPPCABA Ley 2303 y Ley 402):**\n"
                "- **Apelación ante Cámara PCyF (art. 280 CPPCABA):** **5 días** para interlocutorios y **10 días** contra sentencia definitiva (desde notificación de fundamentos).\n"
                "- **Recurso de Inconstitucionalidad ante TSJ CABA (Ley 402):** **10 días** (Queja ante TSJ: **5 días**).\n\n"
                "Rige la **revisión integral** (CSJN *Casal*, Fallos 328:3399; Corte IDH *Herrera Ulloa*)."
            ),
            "NACIONAL_CPPN": (
                "**Plazos en Justicia Nacional / Federal Mixto (CPPN Ley 23.984):**\n"
                "- **Recurso de Casación ante CNCCC / CFCP (art. 463 CPPN):** **10 días hábiles** desde la notificación / lectura de fundamentos (Queja por denegación art. 476: **3 días**).\n"
                "- **Apelación en instrucción (art. 450 CPPN):** **3 días**.\n"
                "- **Recurso Extraordinario Federal ante CSJN (art. 257 CPCCN):** **10 días hábiles** (Queja: **5 días hábiles**).\n\n"
                "Rige la **teoría del máximo rendimiento** (CSJN *Casal*, Fallos 328:3399; *Di Nunzio*, Fallos 328:1108)."
            ),
            "FEDERAL_CPPF": (
                "**Plazos en Justicia Federal Acusatorio (CPPF Ley 27.063):**\n"
                "- **Impugnación ordinaria (arts. 352-360 CPPF):** **10 días** contra sentencia definitiva y **3 días** contra autos interlocutorios.\n"
                "- **Recurso Extraordinario Federal (CSJN):** **10 días hábiles** (Queja: **5 días hábiles**).\n\n"
                "Rige la **revisión integral** (CSJN *Casal*, Fallos 328:3399; Corte IDH *Herrera Ulloa*)."
            ),
            "DEFAULT": (
                "En instancia recursiva penal rige la **revisión integral** (teoría del máximo rendimiento — CSJN *Casal*, Fallos 328:3399; Corte IDH *Herrera Ulloa*) y el **doble conforme amplio** (CSJN *Duarte* y *Mohamed*)."
            ),
        },
        "followup_question": "¿Contra qué resolución puntual recurrís (prisión preventiva, elevación a juicio, sentencia condenatoria) y cuándo te notificaron?",
    },
    {
        "id": "prueba_digital_informatica",
        "title": "Prueba Digital, Celulares, WhatsApp y Delitos Informáticos",
        "patterns": [
            r"whatsapp", r"celular", r"tel[eé]fono", r"pericia\s+inform[aá]tica", r"prueba\s+digital",
            r"prueba\s+electr[oó]nica", r"estafa\s+virtual", r"phishing", r"ciberdelito", r"hash",
            r"ip\b", r"captura\s+de\s+pantalla", r"ufed", r"cellebrite",
        ],
        "fts_query": '("prueba digital" OR "prueba electronica" OR "cadena de custodia" OR "delitos informaticos" OR whatsapp) AND (pericia OR celular OR hash OR autenticidad)',
        "fts_fallback": '"prueba digital" OR "prueba electronica" OR informatico',
        "leading_cases": ["daray", "rayford", "fiorentino"],
        "analysis_by_jur": {
            "DEFAULT": (
                "En **prueba digital y delitos informáticos**, el eje impugnatorio o probatorio gira en torno a: **(1) orden judicial específica y proporcional** para la apertura/extracción de dispositivos (derecho a la intimidad, art. 18 CN), **(2) cadena de custodia informática verificable** (aislamiento de red / bolsa Faraday, adquisición forense con cálculo de **hash SHA-256**), y **(3) insuficiencia de meras capturas de pantalla (screenshots)** sin pericia informática ni constatación notarial/judicial."
            ),
        },
        "followup_question": "¿Querés impugnar una extracción/captura de WhatsApp por falta de cadena de custodia o necesitás fundar la producción de una pericia informática?",
    },
    {
        "id": "salidas_alternativas",
        "title": "Salidas Alternativas: Probation, Juicio Abreviado, Conciliación y Reparación Integral",
        "patterns": [
            r"probation", r"suspensi[oó]n\s+del\s+juicio", r"abreviado", r"mediaci[oó]n",
            r"conciliaci[oó]n", r"reparaci[oó]n\s+integral", r"art\.?\s*59\s*inc\.?\s*6",
            r"76\s*bis", r"criterio\s+de\s+oportunidad",
        ],
        "fts_query": '("suspension del juicio a prueba" OR probation OR "reparacion integral" OR "juicio abreviado" OR conciliacion) AND (penal OR Acosta OR "76 bis" OR fiscal)',
        "fts_fallback": 'probation OR "reparacion integral" OR "juicio abreviado"',
        "leading_cases": ["acosta", "gongora"],
        "analysis_by_jur": {
            "DEFAULT": (
                "En **salidas alternativas al juicio oral**: para la **Suspensión del Juicio a Prueba (art. 76 bis CP)** rige la tesis amplia de **CSJN *Acosta* (Fallos 331:858)** (procede cuando en concreto podría corresponder condena de ejecución condicional, aun si el máximo supera 3 años), salvo el límite discutido en violencia de género (**CSJN *Góngora***). Además, evaluar **reparación integral / conciliación (art. 59 inc. 6 CP)** que extingue la acción penal."
            ),
        },
        "followup_question": "¿Cuál es el delito imputado, si el imputado tiene antecedentes condenatorios y si hay oposición fiscal?",
    },
]


def get_chat_settings() -> dict[str, Any]:
    defaults = {
        "provider": "offline",
        "api_key": "",
        "model": "gemini-2.5-flash",
        "ollama_url": "http://127.0.0.1:11434",
        "ollama_model": "llama3.1:8b",
    }
    with db_session() as conn:
        rows = conn.execute("SELECT key, value FROM chat_settings").fetchall()
    for r in rows:
        defaults[r["key"]] = r["value"]
    return defaults


def save_chat_settings(payload: dict[str, Any]) -> dict[str, Any]:
    allowed = ("provider", "api_key", "model", "ollama_url", "ollama_model")
    with db_session() as conn:
        for k in allowed:
            if k in payload and payload[k] is not None:
                val = str(payload[k]).strip()
                if k == "api_key" and val.startswith("••••"):
                    continue
                conn.execute(
                    "INSERT INTO chat_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (k, val),
                )
    return get_chat_settings_public()


def get_chat_settings_public() -> dict[str, Any]:
    s = get_chat_settings()
    key = s.get("api_key", "")
    masked = f"••••{key[-4:]}" if len(key) >= 6 else ("••••" if key else "")
    return {
        "provider": s["provider"],
        "has_api_key": bool(key),
        "api_key_masked": masked,
        "model": s["model"],
        "ollama_url": s["ollama_url"],
        "ollama_model": s["ollama_model"],
    }


def list_chat_history(limit: int = 80) -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, role, content, metadata_json, created_at FROM chat_messages ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    out = []
    for r in reversed(rows):
        try:
            meta = json.loads(r["metadata_json"] or "{}")
        except Exception:
            meta = {}
        out.append(
            {
                "id": r["id"],
                "role": r["role"],
                "content": r["content"],
                "metadata": meta,
                "created_at": r["created_at"],
            }
        )
    return out


def clear_chat_history() -> None:
    with db_session() as conn:
        conn.execute("DELETE FROM chat_messages")


def _save_message(role: str, content: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    now = utc_now()
    meta_json = json.dumps(metadata or {}, ensure_ascii=False)
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO chat_messages (role, content, metadata_json, created_at) VALUES (?, ?, ?, ?)",
            (role, content, meta_json, now),
        )
        mid = cur.lastrowid
    return {"id": mid, "role": role, "content": content, "metadata": metadata or {}, "created_at": now}


def _fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower()) if unicodedata.category(c) != "Mn")


def _is_clean_snippet(text: str) -> bool:
    if not text or len(text.strip()) < 25:
        return False
    # Reject garbled PDF/OCR artifacts like "ÑEÌ) (LyËRÓ"
    weird = sum(1 for c in text if ord(c) > 127 and c not in "áéíóúÁÉÍÓÚñÑüÜ°ºª¿¡«»“”‘’—–…§")
    if weird / max(len(text), 1) > 0.06:
        return False
    alnum = sum(1 for c in text if c.isalnum())
    return (alnum / max(len(text), 1)) >= 0.45


def _is_noisy_non_penal_doc(title: str, folder_label: str) -> bool:
    blob = f"{title} {folder_label}".lower()
    return any(p in blob for p in _NON_PENAL_NOISE_PATTERNS)


def _detect_jurisdiction(text: str, active_case: dict[str, Any] | None = None, prev_jur: str | None = None) -> str:
    low = text.lower()
    if any(h in low for h in _PBA_CITIES):
        return "PBA"
    if any(h in low for h in _CABA_HINTS):
        return "CABA"
    if any(h in low for h in _FEDERAL_CPPF_HINTS):
        return "FEDERAL_CPPF"
    if any(h in low for h in _NACIONAL_CPPN_HINTS):
        return "NACIONAL_CPPN"
    if "federal" in low:
        return "FEDERAL_CPPF"
    if active_case and active_case.get("jurisdiction"):
        return active_case["jurisdiction"]
    if prev_jur:
        return prev_jur
    return "PBA"


def _detect_role(text: str, active_case: dict[str, Any] | None = None, prev_role: str | None = None) -> str:
    low = text.lower()
    if "particular damnificado" in low:
        return "particular_damnificado"
    if any(w in low for w in ("querella", "querellante", "víctima", "victima", "denunciante")):
        return "querella"
    if any(w in low for w in ("defensa", "defensor", "imputado", "detenido", "mi cliente", "mi asistido")):
        return "defensa"
    if active_case and active_case.get("role"):
        return active_case["role"]
    if prev_role:
        return prev_role
    return "defensa"


def _extract_date_iso(text: str) -> str | None:
    low = text.lower()
    if re.search(r"\bhoy\b", low):
        return date.today().isoformat()
    if re.search(r"\bayer\b", low):
        return (date.today() - timedelta(days=1)).isoformat()

    m_hace = re.search(r"hace\s+(\d{1,4})\s+(d[ií]as?|mes(?:es)?|a[ñn]os?)", low)
    if m_hace:
        val = int(m_hace.group(1))
        unit = m_hace.group(2)
        if unit.startswith("d"):
            return (date.today() - timedelta(days=val)).isoformat()
        if unit.startswith("m"):
            return (date.today() - timedelta(days=val * 30)).isoformat()
        if unit.startswith("a"):
            return (date.today() - timedelta(days=val * 365)).isoformat()

    m_iso = re.search(r"\b(20\d{2}|19\d{2})-(\d{1,2})-(\d{1,2})\b", text)
    if m_iso:
        try:
            return date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))).isoformat()
        except ValueError:
            pass

    m_ar = re.search(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})\b", text)
    if m_ar:
        dd, mm, yy = int(m_ar.group(1)), int(m_ar.group(2)), int(m_ar.group(3))
        if yy < 100:
            yy += 2000 if yy <= 35 else 1900
        try:
            return date(yy, mm, dd).isoformat()
        except ValueError:
            pass
    return None


def _is_followup_message(msg: str, history: list[dict[str, Any]]) -> bool:
    """Detecta si el usuario está continuando el hilo anterior (ej. 'tené en cuenta que...', 'y si...', 'además...')."""
    if not history:
        return False
    low = msg.lower().strip()
    followup_starters = (
        "tene en cuenta", "tené en cuenta", "tenga en cuenta", "y si ", "pero ", "ademas", "además",
        "en ese caso", "en este caso", "para ese caso", "para este caso", "para esto", "sobre eso",
        "sobre esto", "agregale", "sumale", "tambien", "también", "y que pasa", "y qué pasa",
        "que mas", "qué más", "amplia", "ampliá", "profundiza", "profundizá", "y respecto",
        "y en cuanto", "si lleva", "lleva ", "está hace", "esta hace",
    )
    if any(low.startswith(s) or f" {s}" in low[:45] for s in followup_starters):
        return True
    # Short message that references "este caso / esta causa / eso / esto"
    if len(low) < 120 and re.search(r"\b(este caso|esta causa|ese caso|esa causa|esto|eso|mismo caso)\b", low):
        return True
    return False


def _build_conversation_context(msg: str, history: list[dict[str, Any]]) -> dict[str, Any]:
    """Fusiona memoria de los últimos turnos cuando el usuario sigue hablando del mismo caso."""
    is_followup = _is_followup_message(msg, history)
    prev_user_msgs = [h["content"] for h in history if h["role"] == "user"][-3:]
    prev_assistant_meta = {}
    for h in reversed(history):
        if h["role"] == "assistant" and isinstance(h.get("metadata"), dict):
            prev_assistant_meta = h["metadata"]
            break

    if is_followup and prev_user_msgs:
        combined_text = " | ".join(prev_user_msgs[-2:] + [msg])
    else:
        combined_text = msg

    return {
        "is_followup": is_followup,
        "combined_text": combined_text,
        "prev_jur": prev_assistant_meta.get("jurisdiction") if is_followup else None,
        "prev_role": prev_assistant_meta.get("role") if is_followup else None,
        "prev_stage_id": prev_assistant_meta.get("stage_id") if is_followup else None,
        "prev_scenarios": prev_assistant_meta.get("scenarios", []) if is_followup else [],
    }


def _detect_scenarios(text: str) -> list[dict[str, Any]]:
    low = text.lower()
    matched: list[tuple[int, dict[str, Any]]] = []
    for sc in LEGAL_SCENARIOS:
        hits = 0
        for pat in sc["patterns"]:
            if re.search(pat, low):
                hits += 1
        if hits > 0:
            matched.append((hits, sc))
    matched.sort(key=lambda x: -x[0])
    return [m[1] for m in matched]


def _match_best_stage(jur_id: str, text: str, fallback_stage_id: str | None = None) -> dict[str, Any] | None:
    jmap = get_jurisdiction_map(jur_id)
    if not jmap:
        return None
    low = text.lower()
    tokens = {t for t in re.findall(r"[a-záéíóúñü0-9]{4,}", low) if t not in _STOPWORDS}

    best_node = None
    best_score = 0
    for node in jmap["nodes"]:
        haystack = " ".join(
            [
                node.get("title", ""),
                node.get("description", ""),
                node.get("search_terms", ""),
                " ".join(node.get("articles", [])),
                " ".join(node.get("institutes", [])),
            ]
        ).lower()
        score = 0
        for tok in tokens:
            if tok in haystack:
                score += 2 if tok in node.get("title", "").lower() else 1
        if ("308" in low or "indagatoria" in low) and ("308" in haystack or "indagatoria" in haystack):
            score += 7
        if ("prision preventiva" in low or "prisión preventiva" in low or "excarcelac" in low) and ("preventiva" in haystack or "libertad" in haystack):
            score += 7
        if ("flagrancia" in low or "aprehensi" in low) and ("flagrancia" in haystack or "detenci" in haystack):
            score += 6
        if ("elevaci" in low or "requerimiento" in low or "requisitoria" in low or "336" in low) and ("elevaci" in haystack or "requisitoria" in haystack or "intermedia" in haystack or "acusaci" in haystack):
            score += 8
        if ("debate oral" in low or "juicio oral" in low or "jurados" in low) and node.get("phase") == "juicio":
            score += 7
        if ("casacion" in low or "casación" in low) and ("casaci" in node.get("title", "").lower() or "casacion" in node.get("id", "").lower()):
            score += 12
        elif ("extraordinario" in low or "scba" in low or "tsj" in low or "csjn" in low) and ("extraordinar" in node.get("title", "").lower() or "scba" in node.get("id", "").lower() or "tsj" in node.get("id", "").lower()):
            score += 12
        elif ("apelacion" in low or "apelación" in low) and node.get("phase") == "recursos":
            score += 6
        if ("probation" in low or "suspension del juicio" in low or "abreviado" in low or "conciliacion" in low) and node.get("phase") == "salidas":
            score += 6
        if ("ejecucion penal" in low or "ejecución penal" in low or "libertad condicional" in low) and node.get("phase") == "ejecucion":
            score += 6

        if score > best_score:
            best_score = score
            best_node = node

    if best_score >= 3:
        return best_node
    if fallback_stage_id:
        for n in jmap["nodes"]:
            if n["id"] == fallback_stage_id:
                return n
    return None


def _extract_search_query(text: str) -> str:
    quoted = re.findall(r'"([^"]+)"', text)
    cleaned = re.sub(r'"[^"]+"', " ", text)
    words = re.findall(r"[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ0-9.]{3,}", cleaned)
    kept: list[str] = []
    seen: set[str] = set()
    for w in words:
        wl = w.lower().strip(".")
        if wl and wl not in _STOPWORDS and not wl.isdigit() and wl not in seen:
            seen.add(wl)
            kept.append(w)
    parts = [f'"{q}"' for q in quoted] + kept[:8]
    return " ".join(parts).strip()


def _fts_diversified_search(
    fts_expr: str,
    categories: tuple[str, ...] | None = ("doctrina",),
    exclude_personal_cases: bool = True,
    limit: int = 8,
    max_per_doc: int = 1,
) -> list[dict[str, Any]]:
    """Consulta directa y diversificada a SQLite FTS5: máx 1 página por libro, sin texto corrupto ni archivos ajenos (SICAM/AFIP)."""
    if not fts_expr or not fts_expr.strip():
        return []

    where_clauses = ["d.status = 'done'"]
    params: list[Any] = [fts_expr]

    if categories:
        ph = ",".join("?" for _ in categories)
        where_clauses.append(f"d.category IN ({ph})")
        params.extend(categories)
    elif exclude_personal_cases:
        where_clauses.append("d.category != 'caso_real'")

    where_sql = " AND ".join(where_clauses)
    params.append(max(limit * 14, 90))

    try:
        with db_session() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    f.document_id,
                    f.page_number,
                    snippet(pages_fts, 7, '', '', ' … ', 34) AS snippet,
                    bm25(pages_fts, 0.0, 0.0, 4.0, 3.0, 1.0, 1.5, 2.0, 1.0) AS rank_score,
                    d.title, d.file_name, d.file_path, d.folder_label, d.source_origin,
                    d.extension, d.category, d.jurisdictions, d.institutes, d.authors,
                    d.total_pages
                FROM pages_fts f
                JOIN documents d ON d.id = f.document_id
                WHERE pages_fts MATCH ? AND {where_sql}
                ORDER BY
                    CASE
                        WHEN d.folder_label LIKE 'Derecho Procesal%' OR d.folder_label LIKE 'Penal%' OR d.folder_label LIKE 'Litigación%' THEN 0
                        WHEN d.folder_label LIKE 'Derecho Constitucional%' OR d.folder_label LIKE 'Delitos%' OR d.folder_label LIKE 'Tecnología%' THEN 1
                        WHEN d.folder_label LIKE 'Modelos%' THEN 2
                        ELSE 3
                    END ASC,
                    rank_score ASC
                LIMIT ?
                """,
                params,
            ).fetchall()
    except Exception:
        return []

    doc_counts: dict[int, int] = {}
    seen_title_keys: set[str] = set()
    seen_snip_keys: set[str] = set()
    results: list[dict[str, Any]] = []

    for r in rows:
        d = deserialize_doc_row(r)
        if _is_noisy_non_penal_doc(d["title"], d["folder_label"]):
            continue
        snip = (d.get("snippet") or "").replace("\n", " ").strip()
        snip = re.sub(r"\s{2,}", " ", snip)
        if not _is_clean_snippet(snip):
            continue

        doc_id = int(d["document_id"])
        if doc_counts.get(doc_id, 0) >= max_per_doc:
            continue

        # Deduplicate near-identical edition titles AND identical text snippets across duplicate PDF editions
        tkey = re.sub(r"[^a-z0-9]", "", _fold(d["title"]))[:28]
        skey = re.sub(r"[^a-z0-9]", "", _fold(snip))[:75]
        if tkey in seen_title_keys or (skey and skey in seen_snip_keys):
            continue

        doc_counts[doc_id] = doc_counts.get(doc_id, 0) + 1
        seen_title_keys.add(tkey)
        if skey:
            seen_snip_keys.add(skey)
        results.append(
            {
                "document_id": doc_id,
                "title": d["title"],
                "file_name": d["file_name"],
                "file_path": d["file_path"],
                "folder_label": d["folder_label"],
                "category": d["category"],
                "page_number": int(d["page_number"]),
                "total_pages": int(d.get("total_pages") or 1),
                "authors": d.get("authors") or [],
                "snippet": snip[:320],
                "source_origin": d.get("source_origin") or "local",
            }
        )
        if len(results) >= limit:
            break

    return results


def _search_library_smart(
    combined_text: str,
    scenarios: list[dict[str, Any]],
    want_only_doctrine: bool = False,
    want_models: bool = False,
    want_own_cases: bool = False,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Búsqueda inteligente y diversificada sobre la biblioteca real del usuario."""
    cards: list[dict[str, Any]] = []
    seen_docs: set[int] = set()

    def _add(items: list[dict[str, Any]]) -> None:
        for it in items:
            if it["document_id"] not in seen_docs:
                seen_docs.add(it["document_id"])
                cards.append(it)

    cats: tuple[str, ...] | None
    if want_models:
        cats = ("modelo_escrito",)
    elif want_only_doctrine:
        cats = ("doctrina",)
    elif want_own_cases:
        cats = ("caso_real", "modelo_escrito")
    else:
        cats = ("doctrina", "jurisprudencia", "legislacion", "pericia_forense")

    # 1. Scenario-targeted precision doctrine queries (highest precision!)
    for sc in scenarios[:2]:
        _add(_fts_diversified_search(sc["fts_query"], categories=cats, limit=limit, max_per_doc=1))
        if len(cards) < 4 and sc.get("fts_fallback"):
            _add(_fts_diversified_search(sc["fts_fallback"], categories=cats, limit=limit, max_per_doc=1))

    # 2. Clean user-token query (supplemental if scenarios didn't fill enough)
    if len(cards) < limit:
        raw_q = _extract_search_query(combined_text)
        tokens = [t for t in re.findall(r"[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ]{4,}", raw_q) if t.lower() not in _STOPWORDS]
        if tokens:
            # Try strict AND on top 3 legal words first, then OR
            if len(tokens) >= 2:
                and_expr = " AND ".join(f'"{t}"' for t in tokens[:3])
                _add(_fts_diversified_search(and_expr, categories=cats, limit=limit - len(cards), max_per_doc=1))
            if len(cards) < 4:
                or_expr = " OR ".join(f'"{t}"' for t in tokens[:6])
                _add(_fts_diversified_search(or_expr, categories=cats, limit=limit - len(cards), max_per_doc=1))

    # 3. Optional semantic boost if vector index is already built
    if len(cards) < 4 and VECTORS_FILE.exists():
        sem_res = hybrid_search(
            query=_extract_search_query(combined_text),
            mode="semantic",
            category="doctrina" if want_only_doctrine else None,
            limit=12,
        ).get("results", [])
        for r in sem_res:
            if _is_noisy_non_penal_doc(r["title"], r.get("folder_label", "")):
                continue
            if not want_own_cases and r.get("category") == "caso_real":
                continue
            snip = re.sub(r"<[^>]+>", "", r.get("snippet") or "").strip()
            if not _is_clean_snippet(snip):
                continue
            if r["document_id"] not in seen_docs:
                seen_docs.add(r["document_id"])
                cards.append(
                    {
                        "document_id": r["document_id"],
                        "title": r["title"],
                        "file_name": r.get("file_name", ""),
                        "file_path": r.get("file_path", ""),
                        "folder_label": r.get("folder_label", ""),
                        "category": r.get("category", "doctrina"),
                        "page_number": r["page_number"],
                        "total_pages": r.get("total_pages", 1),
                        "authors": r.get("authors", []),
                        "snippet": snip[:320],
                        "source_origin": r.get("source_origin", "local"),
                    }
                )
            if len(cards) >= limit:
                break

    return cards[:limit]


def _match_leading_cases(
    combined_text: str,
    jur_id: str,
    scenarios: list[dict[str, Any]],
    stage: dict[str, Any] | None = None,
    limit: int = 4,
) -> list[dict[str, Any]]:
    # 1. If a real legal scenario matched, prioritize ITS exact leading cases (never random ones!)
    ordered_ids: list[str] = []
    for sc in scenarios[:2]:
        for cid in sc.get("leading_cases", []):
            if cid not in ordered_ids and cid in REAL_LEADING_CASES:
                ordered_ids.append(cid)

    if ordered_ids:
        return get_leading_cases_by_ids(ordered_ids[:limit])

    # 2. Otherwise score by meaningful legal tokens (not generic stopwords!)
    low = combined_text.lower()
    tokens = {t for t in re.findall(r"[a-záéíóúñü]{4,}", low) if t not in _STOPWORDS}
    scored: list[tuple[int, dict[str, Any]]] = []
    stage_ids = set(stage.get("leading_cases", [])) if stage else set()

    for key, lc in REAL_LEADING_CASES.items():
        score = 0
        if key in stage_ids:
            score += 3
        blob = f"{lc.get('name', '')} {lc.get('topic', '')} {lc.get('holding', '')}".lower()
        for tok in tokens:
            if tok in blob:
                score += 3
        if score >= 5:
            scored.append((score, lc))

    scored.sort(key=lambda x: -x[0])
    return [x[1] for x in scored[:limit]]


def _get_live_library_audit() -> dict[str, Any]:
    with db_session() as conn:
        counts = {
            r["status"]: r["cnt"]
            for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM documents GROUP BY status").fetchall()
        }
        totals = dict(
            conn.execute(
                """
                SELECT
                    COUNT(*) AS total_files,
                    SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) AS docs_done,
                    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS docs_pending,
                    SUM(CASE WHEN status = 'duplicate' THEN 1 ELSE 0 END) AS docs_duplicate,
                    SUM(CASE WHEN status = 'error' THEN 1 ELSE 0 END) AS docs_error,
                    COALESCE(SUM(CASE WHEN status = 'done' THEN total_pages ELSE 0 END), 0) AS total_pages,
                    COALESCE(SUM(CASE WHEN status = 'done' THEN pages_text ELSE 0 END), 0) AS pages_text,
                    COALESCE(SUM(CASE WHEN status = 'done' THEN pages_ocr ELSE 0 END), 0) AS pages_ocr,
                    COALESCE(SUM(CASE WHEN status = 'done' THEN pages_needs_ocr ELSE 0 END), 0) AS pages_needs_ocr,
                    COALESCE(SUM(CASE WHEN status = 'done' THEN total_words ELSE 0 END), 0) AS total_words
                FROM documents
                """
            ).fetchone()
        )
        folders = [
            dict(r)
            for r in conn.execute(
                """
                SELECT folder_label,
                       SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) AS done,
                       SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) AS pending,
                       COALESCE(SUM(pages_needs_ocr), 0) AS needs_ocr
                FROM documents
                WHERE status NOT IN ('duplicate', 'skipped_non_legal')
                GROUP BY folder_label
                ORDER BY pending DESC, needs_ocr DESC
                """
            ).fetchall()
        ]
    unique_total = (totals["docs_done"] or 0) + (totals["docs_pending"] or 0) + (totals["docs_error"] or 0)
    totals["unique_total"] = unique_total
    totals["status_counts"] = counts
    totals["folders"] = folders
    totals["semantic_available"] = VECTORS_FILE.exists()
    return totals


def _handle_audit_intent() -> tuple[str, dict[str, Any]]:
    a = _get_live_library_audit()
    unique_total = max(a["unique_total"], 1)
    pct_files = round((a["docs_done"] / unique_total) * 100.0, 1)
    fully_done = (a["docs_pending"] == 0) and (a["pages_needs_ocr"] == 0)

    lines = []
    if fully_done and a["docs_done"] > 0:
        lines.append("### ✅ Confirmación: 100% de tu biblioteca penal fue leída letra por letra")
    else:
        lines.append("### 📊 Estado real de lectura de tu biblioteca penal")
        lines.append(
            f"Llevo indexados **{a['docs_done']:,} de {a['unique_total']:,} archivos jurídicos ({pct_files}%)** "
            f"(más {a['docs_duplicate']:,} duplicados exactos SHA-256 omitidos)."
        )

    lines.append("")
    lines.append(f"- **Páginas leídas y buscables:** **{a['pages_text'] + a['pages_ocr']:,}** de {a['total_pages']:,} ({a['pages_text']:,} texto nativo + {a['pages_ocr']:,} OCR)")
    lines.append(f"- **Palabras indexadas letra por letra:** **{a['total_words']:,}**")
    lines.append(f"- **Páginas escaneadas pendientes (Pasada 2 OCR):** **{a['pages_needs_ocr']:,}**")
    lines.append(f"- **Errores registrados:** **{a['docs_error']:,}**")
    lines.append(f"- **Búsqueda Semántica IA (vectores):** **{'Activa' if a['semantic_available'] else 'Pendiente'}**")

    pending_folders = [f for f in a["folders"] if (f["pending"] or 0) > 0 or (f["needs_ocr"] or 0) > 0]
    if pending_folders:
        lines.append("\n**Carpetas con páginas escaneadas pendientes de OCR:**")
        for f in pending_folders[:8]:
            lines.append(f"- **{f['folder_label']}:** {f['done']} libros leídos · {f['needs_ocr']:,} págs. OCR pendientes")

    return "\n".join(lines).replace(",", "."), {
        "intent": "audit",
        "actions": [{"type": "switch_view", "view": "audit", "label": "📊 Abrir Auditoría de Lectura"}],
    }


def _handle_create_case_intent(message: str, ctx: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    full_txt = ctx["combined_text"]
    jur = _detect_jurisdiction(full_txt, prev_jur=ctx["prev_jur"])
    role = _detect_role(full_txt, prev_role=ctx["prev_role"])
    low = full_txt.lower()

    detenido = any(w in low for w in ("detenido", "preso", "aprehendido", "prisión preventiva", "prision preventiva", "privado de libertad"))
    fecha_iso = _extract_date_iso(message) or ""

    m_exp = re.search(r"\b((?:IPP|CCC|CFP|CPE|FSM|FRO|MPF|EXP|CAUSA|LEGAJO)\s*[N°º#]?\s*[\d./-]+)", full_txt, re.IGNORECASE)
    exp_num = m_exp.group(1).strip() if m_exp else ""

    m_court = re.search(r"\b((?:UFI|Fiscal[ií]a|Juzgado(?:\s+de\s+Garant[ií]as|\s+Federal|\s+Nacional|\s+en\s+lo\s+Penal)?|Tribunal\s+Oral|TOC|TOF)[^,.;\n]{0,55})", full_txt, re.IGNORECASE)
    court = m_court.group(1).strip() if m_court else ""

    m_del = re.search(r"(?:por|delito(?:\s+de)?|imputado\s+por|acusado\s+por|s/)\s+([^,.;\n]{4,70})", full_txt, re.IGNORECASE)
    delito = m_del.group(1).strip() if m_del else "Delito a calificar"

    m_car = re.search(r"(?:car[aá]tula(?:da)?|causa(?:\s+de)?|expediente(?:\s+de)?|cliente)\s*[:\-]?\s*([^,.;\n]{3,75})", message, re.IGNORECASE)
    if m_car:
        caratula = re.sub(r"^(?:nueva|una|un|el|la)\s+", "", m_car.group(1).strip(), flags=re.IGNORECASE).strip()
    else:
        caratula = f"Causa {jur} s/ {delito[:45]}"

    escala_min, escala_max = 6, 72
    m_pena = re.search(r"(\d{1,2})\s*a\s*(\d{1,2})\s*a[ñn]os", low)
    if m_pena:
        escala_min = int(m_pena.group(1)) * 12
        escala_max = int(m_pena.group(2)) * 12
    elif "homicidio" in low:
        escala_min, escala_max = 96, 300
    elif "robo agravado" in low or "arma" in low:
        escala_min, escala_max = 60, 180
    elif "estupefaciente" in low or "23.737" in low:
        escala_min, escala_max = 48, 180
    elif "abuso sexual" in low:
        escala_min, escala_max = 72, 180
    elif "hurto" in low or "lesiones leves" in low:
        escala_min, escala_max = 1, 24

    stage = _match_best_stage(jur, full_txt, fallback_stage_id=ctx["prev_stage_id"])
    stage_id = stage["id"] if stage else ""
    fecha_det = fecha_iso if detenido else ""
    fecha_hecho = "" if detenido else fecha_iso

    now = utc_now()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO cases (
                caratula, expediente_num, jurisdiction, role, juzgado_fiscalia, delito,
                escala_min_meses, escala_max_meses, detenido, fecha_hecho, fecha_detencion,
                current_stage_id, hechos_resumen, estrategia_notas,
                plazos_json, actos_procesales_json, citas_guardadas_json, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', '[]', '[]', '[]', ?, ?)
            """,
            (
                caratula, exp_num, jur, role, court, delito,
                escala_min, escala_max, 1 if detenido else 0, fecha_hecho, fecha_det,
                stage_id, full_txt, now, now,
            ),
        )
        case_id = cur.lastrowid

    lines = [
        f"### ✅ Causa guardada automáticamente",
        f"- **Carátula:** {caratula}",
        f"- **Jurisdicción:** {PROCEDURAL_MAPS.get(jur, {}).get('name', jur)} · **Rol:** {role.replace('_', ' ').title()}",
        f"- **Delito:** {delito} · **Etapa:** {stage['title'] if stage else 'Inicio'}",
        f"- **Detenido:** {'Sí' + (f' (desde {fecha_det})' if fecha_det else '') if detenido else 'No / en libertad'}",
    ]
    if exp_num:
        lines.append(f"- **Expediente / IPP:** {exp_num}")
    if detenido and fecha_det:
        pp = calculate_preventive_detention(fecha_det, jur)
        if not pp.get("error"):
            alert_txt = f" — {pp['alerts'][0]}" if pp.get("alerts") else ""
            lines.append(f"\n**⏱ Prisión Preventiva:** {pp['elapsed_days']} días ({pp['elapsed_months']} meses) | Límite 2 años: {pp['limit_2_years_date']}{alert_txt}")

    return "\n".join(lines), {
        "intent": "create_case",
        "created_case_id": case_id,
        "jurisdiction": jur,
        "role": role,
        "stage_id": stage_id,
        "actions": [
            {"type": "open_case", "case_id": case_id, "label": f"📁 Abrir Expediente #{case_id}"},
            {"type": "open_map", "jurisdiction": jur, "stage_id": stage_id, "label": f"🗺 Ver en Mapa ({jur})"},
        ],
    }


def _handle_calculator_intent(message: str, active_case: dict[str, Any] | None, ctx: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    low = message.lower()
    jur = _detect_jurisdiction(ctx["combined_text"], active_case, ctx["prev_jur"])

    # Only trigger prescription calculator when the user explicitly asks to CALCULATE with a date or asks "prescribió?"
    if re.search(r"\b(calcul\w*\s+.*prescrip|prescribi[oó]\b|cuando\s+prescrib|cu[aá]ndo\s+prescrib)", low):
        fecha = _extract_date_iso(message) or (active_case.get("fecha_hecho") if active_case else None)
        m_years = re.search(r"(\d{1,2})\s*a[ñn]os", low)
        m_months = re.search(r"(\d{1,3})\s*meses", low)
        max_months = (
            int(m_years.group(1)) * 12
            if m_years
            else (int(m_months.group(1)) if m_months else (int(active_case["escala_max_meses"]) if active_case else 72))
        )
        if not fecha:
            return (
                "Para calcular la **prescripción (arts. 62 y 67 CP)** pasame la **fecha del hecho** (o del último acto interruptivo, ej. fecha del requerimiento de elevación) y la **pena máxima del delito**. Ej: *\"¿Prescribió un delito con pena máxima de 6 años cometido el 10/03/2018?\"*",
                {"intent": "calculator_need_data", "jurisdiction": jur},
            )
        res = calculate_prescription(fecha, max_months)
        if res.get("error"):
            return f"No pude calcular la prescripción: {res['error']}", {"intent": "calculator_error"}
        notes_md = "\n".join(f"- {n}" for n in res.get("legal_notes", [])[:2])
        txt = (
            f"### ⏳ Cálculo de Prescripción de la Acción Penal (arts. 62 y 67 CP)\n"
            f"- **Fecha base ({res['base_source']}):** {res['base_date']} | **Pena máxima:** {max_months // 12} años ({max_months} meses)\n"
            f"- **Regla aplicada:** {res['rule_used']}\n"
            f"- **Fecha de prescripción:** **{res['expiry_date']}**\n"
            f"- **Estado actual:** **{'🔴 PRESCRIPTO' if res['is_prescribed'] else '🟢 VIGENTE'}** "
            f"({abs(res['days_remaining'])} días {'transcurridos desde el vencimiento' if res['is_prescribed'] else 'restantes'})\n\n"
            f"{notes_md}"
        )
        return txt, {"intent": "calculator_prescription", "calc": res, "jurisdiction": jur}

    if any(w in low for w in ("prisión preventiva", "prision preventiva", "24.390", "24390")) and any(
        w in low for w in ("venc", "calcul", "detenido desde", "cuanto lleva", "cuánto lleva")
    ):
        fecha_det = _extract_date_iso(message) or (active_case.get("fecha_detencion") if active_case else None)
        if not fecha_det:
            return (
                "Para controlar el **plazo de prisión preventiva** decime la **fecha de detención** (ej: *detenido desde el 15/05/2024 en PBA*).",
                {"intent": "calculator_need_data", "jurisdiction": jur},
            )
        res = calculate_preventive_detention(fecha_det, jur)
        if res.get("error"):
            return f"Error al calcular prisión preventiva: {res['error']}", {"intent": "calculator_error"}
        alerts_md = "\n".join(f"- ⚠️ {a}" for a in res.get("alerts", [])) or "- 🟢 Dentro del plazo ordinario de Ley 24.390."
        txt = (
            f"### ⛓ Control de Prisión Preventiva ({jur})\n"
            f"- **Detenido desde:** {res['fecha_detencion']} (**{res['elapsed_days']} días** / **{res['elapsed_months']} meses**)\n"
            f"- **Límite ordinario (2 años):** {res['limit_2_years_date']} | **Con prórroga (3 años):** {res['limit_3_years_max_date']}\n"
            f"- **Días hasta cumplir 2 años:** {res['days_to_2_years']}\n\n{alerts_md}"
        )
        return txt, {"intent": "calculator_pp", "calc": res, "jurisdiction": jur}

    if any(w in low for w in ("venc", "plazo", "días hábiles", "dias habiles", "días corridos", "dias corridos", "notificaron", "notificó", "notifico", "cargo de gracia")):
        m_days = re.search(r"(\d{1,3})\s*d[ií]as?", low)
        if m_days:
            days = int(m_days.group(1))
            mode = "corridos" if "corrido" in low else "habiles"
            start_iso = _extract_date_iso(message) or date.today().isoformat()
            res = calculate_deadline(start_iso, days, mode, jur)
            if res.get("error"):
                return f"No pude calcular el plazo: {res['error']}", {"intent": "calculator_error"}
            txt = (
                f"### 📅 Cálculo de Plazo Procesal ({jur})\n"
                f"- **Fecha de notificación:** {res['start_date']}\n"
                f"- **Plazo:** {res['days']} días **{res['mode']}**\n"
                f"- **Vencimiento ordinario:** **{res['due_date']}** ({res['status'].upper()})\n"
                f"- **Cargo de gracia:** **{res['grace_date']}** — {res['grace_rule']}\n"
                f"- **Días corridos restantes:** **{res['calendar_days_remaining']}**\n\n*{res['warning']}*"
            )
            return txt, {"intent": "calculator_deadline", "calc": res, "jurisdiction": jur}

    return None


def _handle_draft_intent(message: str, active_case: dict[str, Any] | None, ctx: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    full_txt = ctx["combined_text"]
    jur = _detect_jurisdiction(full_txt, active_case, ctx["prev_jur"])
    role = _detect_role(full_txt, active_case, ctx["prev_role"])
    scenarios = _detect_scenarios(full_txt)
    stage = _match_best_stage(jur, full_txt, fallback_stage_id=ctx["prev_stage_id"])

    doc_hits = _search_library_smart(full_txt, scenarios, want_only_doctrine=True, limit=5)
    tpl_hits = _search_library_smart(full_txt, scenarios, want_models=True, limit=3)
    leading = _match_leading_cases(full_txt, jur, scenarios, stage, limit=4)

    m_sub = re.search(
        r"(excarcelaci[oó]n|eximici[oó]n\s+de\s+prisi[oó]n|nulidad(?:\s+de\s+[\w\s]{3,35})?|sobreseimiento(?:\s+por\s+[\w\s]{3,35})?|insubsistencia(?:\s+de\s+la\s+acci[oó]n)?|plazo\s+razonable|prescripci[oó]n|apelaci[oó]n|casaci[oó]n|habeas\s+corpus|probation|suspensi[oó]n\s+del\s+juicio|oposici[oó]n\s+a\s+la\s+elevaci[oó]n|cese\s+de\s+prisi[oó]n\s+preventiva|prisi[oó]n\s+domiciliaria|querella|recusaci[oó]n|exclusi[oó]n\s+probatoria|escrito)",
        full_txt,
        re.IGNORECASE,
    )
    if m_sub:
        subject = m_sub.group(1).strip().upper()
    elif scenarios and scenarios[0]["id"] == "plazo_razonable_inactividad":
        subject = "SOBRESEIMIENTO POR INSUBSISTENCIA DE LA ACCIÓN PENAL — VIOLACIÓN AL PLAZO RAZONABLE"
    else:
        subject = "PRESENTACIÓN PROCESAL PENAL"

    organo = (
        active_case.get("juzgado_fiscalia")
        if active_case and active_case.get("juzgado_fiscalia")
        else (
            "Sr. Juez de Garantías / Tribunal en lo Criminal"
            if jur == "PBA"
            else "Sr. Juez en lo Penal, Contravencional y de Faltas"
            if jur == "CABA"
            else "Sr. Juez Federal / Nacional"
        )
    )
    caratula = active_case["caratula"] if active_case else "[CARÁTULA DE LA CAUSA]"
    exp_num = active_case["expediente_num"] if active_case and active_case.get("expediente_num") else "[N° EXPEDIENTE / IPP]"
    role_txt = (
        "letrado apoderado/patrocinante de la parte querellante"
        if role == "querella"
        else "patrocinante del Particular Damnificado"
        if role == "particular_damnificado"
        else "defensor técnico"
    )

    citations_list: list[dict[str, Any]] = []
    fund_lines: list[str] = []

    if scenarios:
        sc = scenarios[0]
        analysis = sc["analysis_by_jur"].get(jur) or sc["analysis_by_jur"].get("DEFAULT", "")
        fund_lines.append(re.sub(r"\*\*", "", analysis))
    elif stage:
        fund_lines.append(f"En el marco de {stage['title']} ({PROCEDURAL_MAPS.get(jur, {}).get('name', jur)}), resultan aplicables: {', '.join(stage.get('articles', []))}.")

    if doc_hits:
        fund_lines.append("\nDOCTRINA VERIFICADA APLICABLE:")
        for h in doc_hits[:4]:
            auth = ", ".join(h.get("authors") or [])
            ref = f"{auth + ' — ' if auth else ''}\"{h['title']}\", pág. {h['page_number']}"
            fund_lines.append(f"- Con sustento en {ref}: \"{h['snippet'][:280]}\".")
            citations_list.append(
                {"title": h["title"], "page_number": h["page_number"], "file_path": h["file_path"], "excerpt": h["snippet"][:300]}
            )

    if leading:
        fund_lines.append("\nJURISPRUDENCIA SEÑERA APLICABLE:")
        for lc in leading:
            fund_lines.append(f"- \"{lc['name']}\" ({lc['court']}, {lc['citation']}): {lc['holding']}")
            citations_list.append(
                {"title": lc["name"], "citation": f"{lc['court']} — {lc['citation']}", "excerpt": lc["holding"]}
            )

    body_text = (
        f"SOLICITA {subject}\n\n"
        f"{organo}:\n\n"
        f"[NOMBRE DEL LETRADO], abogado (T° ___ F° ___), en carácter de {role_txt} en los autos caratulados "
        f"\"{caratula}\" ({exp_num}), manteniendo domicilio procesal y electrónico constituido, a V.S. respetuosamente me presento y digo:\n\n"
        f"I. OBJETO.\n"
        f"Que vengo en legal tiempo y forma a solicitar {subject}, con fundamento en las constancias de autos, la doctrina especializada y la jurisprudencia de la CSJN que seguidamente se exponen.\n\n"
        f"II. ANTECEDENTES RELEVANTES.\n"
        f"{active_case['hechos_resumen'] if active_case and active_case.get('hechos_resumen') else full_txt}\n\n"
        f"III. FUNDAMENTACIÓN JURÍDICA, DOCTRINARIA Y JURISPRUDENCIAL.\n"
        + "\n".join(fund_lines)
        + "\n\nIV. RESERVA DEL CASO FEDERAL.\n"
        f"Para el hipotético supuesto de una resolución adversa, formulo expresa reserva del caso federal (art. 14 Ley 48) por afectación directa de las garantías constitucionales de debido proceso, defensa en juicio y derecho a ser juzgado en un plazo razonable (arts. 18 y 75 inc. 22 CN; art. 8.1 CADH; art. 14.3.c PIDCP).\n\n"
        f"V. PETITORIO.\n"
        f"Por todo lo expuesto, a V.S. solicito:\n"
        f"1) Se tenga por presentado en legal tiempo y forma el presente planteo.\n"
        f"2) Se haga lugar a lo solicitado conforme la doctrina y precedentes invocados.\n"
        f"3) Se tenga presente la reserva del caso federal.\n\n"
        f"Proveer de conformidad,\nSERÁ JUSTICIA."
    )

    draft_title = f"{subject.title()[:55]} — {caratula[:35]}"
    now = utc_now()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO drafts (case_id, title, jurisdiction, stage_id, template_doc_id, body_text, citations_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                active_case["id"] if active_case else None,
                draft_title,
                jur,
                stage["id"] if stage else "",
                tpl_hits[0]["document_id"] if tpl_hits else None,
                body_text,
                json.dumps(citations_list, ensure_ascii=False),
                now,
                now,
            ),
        )
        draft_id = cur.lastrowid

    reply = (
        f"### ✍ Borrador Armado y Guardado: *{draft_title}*\n"
        f"Lo redacté para **{PROCEDURAL_MAPS.get(jur, {}).get('name', jur)}** integrando **{len(doc_hits)} libros distintos de doctrina de tu PC** y **{len(leading)} fallos señeros exactos**.\n\n"
        f"```text\n{body_text[:1600]}{'...' if len(body_text) > 1600 else ''}\n```"
    )
    return reply, {
        "intent": "draft",
        "draft_id": draft_id,
        "draft_title": draft_title,
        "jurisdiction": jur,
        "role": role,
        "stage_id": stage["id"] if stage else "",
        "scenarios": [s["id"] for s in scenarios],
        "sources": doc_hits + tpl_hits,
        "leading_cases": leading,
        "actions": [
            {"type": "open_draft", "draft_id": draft_id, "label": "✍ Abrir Borrador en Taller"},
            {"type": "export_docx", "draft_id": draft_id, "label": "📄 Descargar Word (.docx) ahora"},
        ],
    }


async def _call_optional_llm(
    settings: dict[str, Any],
    user_message: str,
    context_block: str,
    history: list[dict[str, Any]],
) -> str | None:
    provider = (settings.get("provider") or "offline").lower()
    if provider == "offline":
        return None

    sys_prompt = (
        "Sos un abogado penalista argentino senior conversando con un colega dentro de LEX PENAL AR "
        "(CABA Ley 2303, PBA Ley 11.922, Federal CPPF y Nacional CPPN). "
        "REGLAS ESTRICTAS: "
        "1) Dialogá de manera natural, directa, precisa y estratégica, recordando el hilo de la conversación. NO suenes robótico ni pegues bloques irrelevantes. "
        "2) CERO ALUCINACIONES: citá ÚNICAMENTE libros, páginas y fallos provistos en el BLOQUE DE FUENTES VERIFICADAS. "
        "3) Cuando cites un libro de la biblioteca del colega, mencioná Título y Página exacta."
    )

    recent_turns = history[-8:]
    try:
        if provider == "gemini" and settings.get("api_key"):
            model = settings.get("model") or "gemini-2.5-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={settings['api_key']}"
            contents = [
                {"role": "user" if h["role"] == "user" else "model", "parts": [{"text": h["content"][:1800]}]}
                for h in recent_turns
            ]
            contents.append(
                {
                    "role": "user",
                    "parts": [{"text": f"MENSAJE ACTUAL DEL COLEGA:\n{user_message}\n\nFUENTES VERIFICADAS DE SU BIBLIOTECA Y NORMATIVA:\n{context_block}"}],
                }
            )
            payload = {
                "system_instruction": {"parts": [{"text": sys_prompt}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.25, "maxOutputTokens": 8192},
            }
            async with httpx.AsyncClient(timeout=120.0) as client:
                r = await client.post(url, json=payload)
                r.raise_for_status()
                data = r.json()
            cands = data.get("candidates") or []
            if cands:
                text = "".join(p.get("text", "") for p in (cands[0].get("content", {}).get("parts") or [])).strip()
                if text:
                    return text

        elif provider == "openai" and settings.get("api_key"):
            model = settings.get("model") or "gpt-4o-mini"
            messages = [{"role": "system", "content": sys_prompt}]
            for h in recent_turns:
                messages.append({"role": "user" if h["role"] == "user" else "assistant", "content": h["content"][:1800]})
            messages.append({"role": "user", "content": f"MENSAJE ACTUAL:\n{user_message}\n\nFUENTES VERIFICADAS:\n{context_block}"})
            async with httpx.AsyncClient(timeout=45.0) as client:
                r = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings['api_key']}"},
                    json={"model": model, "messages": messages, "temperature": 0.25},
                )
                r.raise_for_status()
                data = r.json()
            text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
            if text:
                return text

        elif provider == "ollama":
            base = (settings.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")
            model = settings.get("ollama_model") or "llama3.1:8b"
            messages = [{"role": "system", "content": sys_prompt}]
            for h in recent_turns:
                messages.append({"role": "user" if h["role"] == "user" else "assistant", "content": h["content"][:1500]})
            messages.append({"role": "user", "content": f"MENSAJE ACTUAL:\n{user_message}\n\nFUENTES VERIFICADAS:\n{context_block}"})
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(f"{base}/api/chat", json={"model": model, "messages": messages, "stream": False})
                r.raise_for_status()
                data = r.json()
            text = (data.get("message") or {}).get("content", "").strip()
            if text:
                return text
    except Exception:
        return None
    return None


async def process_chat_message(message: str, case_id: int | None = None) -> dict[str, Any]:
    """Punto de entrada principal del Chat Penal con memoria conversacional y recuperación doctrinal diversificada."""
    msg = (message or "").strip()
    if not msg:
        raise ValueError("El mensaje no puede estar vacío.")

    active_case = None
    if case_id:
        with db_session() as conn:
            row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
            if row:
                active_case = deserialize_case_row(row)

    history = list_chat_history(limit=12)
    ctx = _build_conversation_context(msg, history)
    user_saved = _save_message("user", msg, {"case_id": case_id})
    low = msg.lower()

    is_complex_prompt = len(msg) > 280
    settings = get_chat_settings()
    has_llm = (settings.get("provider") or "offline").lower() != "offline"

    # 1. Library read status / audit (only on short direct questions)
    if not is_complex_prompt and any(
        k in low
        for k in (
            "leíste todo", "leiste todo", "hayas leido", "hayas leído", "cuánto leíste", "cuanto leiste",
            "cuantos libros", "cuántos libros", "estado de lectura", "terminó la ingesta", "termino la ingesta",
            "cuánto falta", "cuanto falta", "ya indexaste", "auditoría de lectura", "auditoria de lectura",
        )
    ):
        reply_text, meta = _handle_audit_intent()
        assistant_saved = _save_message("assistant", reply_text, meta)
        return {"user_message": user_saved, "assistant_message": assistant_saved}

    # 2. Create case from natural text (only on short direct commands)
    if not is_complex_prompt and re.search(r"\b(crea(?:me)?|carga(?:me)?|agrega(?:me)?|nueva|nuevo|abr[ií](?:me)?|registra(?:me)?)\s+(?:una\s+|un\s+)?(causa|expediente|ipp|legajo)\b", low):
        reply_text, meta = _handle_create_case_intent(msg, ctx)
        assistant_saved = _save_message("assistant", reply_text, meta)
        return {"user_message": user_saved, "assistant_message": assistant_saved}

    # 3. Calculators (NEVER hijack long drafting/strategy prompts!)
    if not is_complex_prompt:
        calc_res = _handle_calculator_intent(msg, active_case, ctx)
        if calc_res is not None:
            reply_text, meta = calc_res
            assistant_saved = _save_message("assistant", reply_text, meta)
            return {"user_message": user_saved, "assistant_message": assistant_saved}

    # 4. Template-based quick draft (only for short offline draft requests; if LLM is connected or prompt is a detailed brief spec, route to RAG + LLM!)
    if not has_llm and not is_complex_prompt and re.search(r"\b(arma(?:me)?|redacta(?:me)?|hace(?:me)?|prepara(?:me)?|genera(?:me)?|escrib[ií](?:me)?)\s+(?:un\s+|una\s+|el\s+)?(escrito|borrador|pedido|planteo|recurso|excarcelaci[oó]n|nulidad|sobreseimiento|insubsistencia|apelaci[oó]n|casaci[oó]n|habeas|probation|querella|descargo)", low):
        reply_text, meta = _handle_draft_intent(msg, active_case, ctx)
        assistant_saved = _save_message("assistant", reply_text, meta)
        return {"user_message": user_saved, "assistant_message": assistant_saved}

    # 5. Conversational Legal Analysis + Diversified Doctrine Retrieval + Optional Grounded LLM
    full_txt = ctx["combined_text"]
    jur = _detect_jurisdiction(full_txt, active_case, ctx["prev_jur"])
    role = _detect_role(full_txt, active_case, ctx["prev_role"])
    scenarios = _detect_scenarios(full_txt)
    stage = _match_best_stage(jur, full_txt, fallback_stage_id=ctx["prev_stage_id"])

    want_only_doctrine = any(w in full_txt.lower() for w in ("doctrina", "autor", "autores", "libro", "libros", "manual", "tratado"))
    want_models = any(w in low for w in ("modelo", "modelos", "escrito tipo", "plantilla"))
    want_own_cases = any(w in low for w in ("mis causas", "mis escritos", "estudio", "expediente mio", "expediente mío"))

    source_cards = _search_library_smart(
        combined_text=full_txt,
        scenarios=scenarios,
        want_only_doctrine=want_only_doctrine,
        want_models=want_models,
        want_own_cases=want_own_cases,
        limit=7,
    )
    leading = _match_leading_cases(full_txt, jur, scenarios, stage, limit=4)
    ner = extract_legal_entities(full_txt, "", "doctrina")

    # Build clean context block for optional LLM
    j_name = PROCEDURAL_MAPS.get(jur, {}).get("name", jur)
    ctx_parts = [f"Jurisdicción: {j_name} | Rol: {role} | Hilo acumulado: {full_txt}"]
    if active_case:
        ctx_parts.append(f"Expediente vinculado: {active_case['caratula']} ({active_case['delito']})")
    if scenarios:
        primary = scenarios[0]
        ctx_parts.append(f"Encuadre central: {primary['title']}\n" + (primary["analysis_by_jur"].get(jur) or primary["analysis_by_jur"].get("DEFAULT", "")))
    if stage:
        ctx_parts.append(f"Etapa procesal vinculada: {stage['title']} ({', '.join(stage.get('articles', []))}) — {stage.get('deadlines', '')}")
    if source_cards:
        ctx_parts.append("LIBROS Y FUENTES VERIFICADAS DE LA BIBLIOTECA DEL USUARIO (1 POR LIBRO):")
        for sc in source_cards:
            ctx_parts.append(f"- [{sc['title']} | {sc['folder_label']} | Pág. {sc['page_number']}]: \"{sc['snippet']}\"")
    if leading:
        ctx_parts.append("FALLOS SEÑEROS VERIFICADOS:")
        for lc in leading:
            ctx_parts.append(f"- {lc['name']} ({lc['court']} — {lc['citation']}): {lc['holding']}")

    settings = get_chat_settings()
    llm_reply = await _call_optional_llm(settings, msg, "\n".join(ctx_parts), history)

    if llm_reply:
        reply_text = llm_reply
        used_llm = settings.get("provider", "offline")
    else:
        used_llm = "offline"
        lines: list[str] = []

        if is_complex_prompt:
            lines.append(
                "> ⚠️ **Aviso importante — Estás en modo `Local Offline` (sin IA generativa conectada):**\n"
                "> Acabo de cruzar tu consulta con tu biblioteca y normativa para traerte las fuentes exactas de abajo, pero **para redactar un escrito a medida y complejo siguiendo todas las reglas de un prompt largo como este**, necesitás conectar un motor IA en el botón **⚙️ Motor** (arriba a la derecha): por ejemplo una **API Key de Google Gemini** (tiene nivel gratuito en `aistudio.google.com/apikey`), **OpenAI** u **Ollama local**. Una vez conectado, volvé a pegar el mismo prompt y el chat va a redactarte todos los entregables usando tu biblioteca verificada.\n"
            )

        if scenarios:
            primary = scenarios[0]
            lines.append(f"### ⚖ {primary['title']} ({j_name})")
            if ctx["is_followup"]:
                lines.append("> *Siguiendo el mismo caso que venimos analizando:*")
            analysis = primary["analysis_by_jur"].get(jur) or primary["analysis_by_jur"].get("DEFAULT", "")
            lines.append(analysis)
            if stage and stage.get("deadlines") and not primary["analysis_by_jur"].get(jur):
                lines.append(f"\n**📍 Etapa y plazos aplicables ({stage['title']}):** {', '.join(stage.get('articles', []))} — {stage['deadlines']}")
        else:
            lines.append(f"### ⚖ Encuadre Jurídico ({j_name} · {role.replace('_', ' ').title()})")
            if stage:
                lines.append(f"**Etapa procesal:** **{stage['title']}** ({', '.join(stage.get('articles', []))})")
                if stage.get("deadlines"):
                    lines.append(f"- **Plazo clave:** {stage['deadlines']}")
                tactics = stage.get("defense_tactics") if role == "defensa" else stage.get("querella_tactics")
                if tactics:
                    lines.append("\n**Puntos tácticos clave:**")
                    for t in tactics[:3]:
                        lines.append(f"- {t}")

        if source_cards:
            lines.append(f"\n**📚 Doctrina exacta encontrada en tu biblioteca ({len(source_cards)} libros distintos — hacé clic abajo para abrir cada PDF en su página):**")
            for sc in source_cards[:5]:
                lines.append(f"- **{sc['title']}** *(Pág. {sc['page_number']} — {sc['folder_label']})*: \"{sc['snippet'][:220]}...\"")
        else:
            lines.append("\n**📚 Biblioteca local:** no aparecieron coincidencias textuales exactas con esos términos; probá indicarme el delito o el instituto técnico puntual.")

        if leading:
            lines.append("\n**🏛 Jurisprudencia aplicable al punto:**")
            for lc in leading[:4]:
                lines.append(f"- **{lc['name']}** ({lc['court']} — `{lc['citation']}`): {lc['holding']}")

        if scenarios and scenarios[0].get("followup_question"):
            lines.append(f"\n**Siguiente paso:** {scenarios[0]['followup_question']}")

        reply_text = "\n".join(lines)

    actions = []
    if stage:
        actions.append({"type": "open_map", "jurisdiction": jur, "stage_id": stage["id"], "label": f"🗺 Ver {stage['title'][:30]} en Mapa"})
    if scenarios and scenarios[0]["id"] == "plazo_razonable_inactividad":
        actions.append(
            {
                "type": "prompt",
                "text": f"Armame un borrador de sobreseimiento por insubsistencia de la acción penal y violación al plazo razonable en {jur} para este caso",
                "label": "✍ Armar Escrito de Sobreseimiento / Plazo Razonable",
            }
        )
    else:
        actions.append({"type": "prompt", "text": f"Armame un borrador de escrito en {jur} para este caso", "label": "✍ Armar Borrador de Escrito"})
    actions.append({"type": "prompt", "text": f"Cargame una causa en {jur} con estos datos", "label": "📁 Guardar como Causa Real"})

    meta = {
        "intent": "qa_strategy",
        "jurisdiction": jur,
        "role": role,
        "stage_id": stage["id"] if stage else "",
        "scenarios": [s["id"] for s in scenarios],
        "llm_provider": used_llm,
        "sources": source_cards,
        "leading_cases": leading,
        "actions": actions,
    }
    assistant_saved = _save_message("assistant", reply_text, meta)
    return {"user_message": user_saved, "assistant_message": assistant_saved}
