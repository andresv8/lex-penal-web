"""Banco verificado de Casos Reales Señeros y Matriz Comparada de Jurisprudencia Penal Argentina."""
from __future__ import annotations

from typing import Any

REAL_LEADING_CASES: dict[str, dict[str, Any]] = {
    "casal": {
        "id": "casal",
        "name": "Casal, Matías Eugenio y otro",
        "court": "CSJN",
        "citation": "Fallos 328:3399 (20/09/2005)",
        "topic": "Recurso de Casación y Doble Conforme",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Consagra la teoría del 'máximo rendimiento' (Agotamiento de la capacidad de revisión): el recurso de casación debe revisar toda cuestión de hecho, prueba y derecho que no dependa estrictamente de la inmediación directa del debate.",
        "defense_use": "Exigir revisión integral de valoración probatoria, credibilidad de testigos y calificación legal en Casación (CNCCC, CFCP, TCPBA) o Cámara PCyF (CABA). Rechazar rechazos formalistas por 'cuestiones de hecho y prueba'.",
        "querella_use": "Citar para señalar los límites estrictos de la inmediación en valoraciones sensoriales directas del tribunal oral.",
        "search_query": "Casal 328:3399 maximo rendimiento casacion doble conforme"
    },
    "diaz_bessone": {
        "id": "diaz_bessone",
        "name": "Díaz Bessone, Ramón Genaro (Plenario N° 13)",
        "court": "CFCP (Plenario)",
        "citation": "CFCP Plenario N° 13 (30/10/2008)",
        "topic": "Prisión Preventiva y Excarcelación",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA"],
        "holding": "No basta en materia de excarcelación o eximición de prisión para su denegación la imposibilidad de futura condena de ejecución condicional o que pudiere corresponder pena privativa de libertad superior a 8 años; deben acreditarse pautas objetivas de peligro de fuga o entorpecimiento.",
        "defense_use": "Base obligatoria contra denegatorias automáticas de excarcelación fundadas solo en la escala penal en abstracto (reforzado hoy por arts. 210, 221 y 222 CPPF).",
        "querella_use": "Acreditar indicadores objetivos y concretos de riesgo procesal (arraigo inexistente, maniobras obstructivas, amenazas) más allá de la escala penal.",
        "search_query": "Diaz Bessone plenario 13 excarcelacion peligro de fuga escala penal"
    },
    "loyo_fraire": {
        "id": "loyo_fraire",
        "name": "Loyo Fraire, Gabriel Eduardo",
        "court": "CSJN",
        "citation": "Fallos 337:194 (06/03/2014)",
        "topic": "Prisión Preventiva y Peligros Procesales",
        "jurisdictions": ["PBA", "CABA", "NACIONAL_CPPN", "FEDERAL_CPPF", "CSJN"],
        "holding": "Descalifica por arbitrarias las prisiones preventivas fundadas exclusivamente en la gravedad del delito o la pena en expectativa sin demostrar riesgos procesales concretos en el caso particular.",
        "defense_use": "Esencial para impugnar autos de prisión preventiva estereotipados en PBA (art. 148 CPPBA), CABA (art. 173) y Nación/Federal.",
        "querella_use": "Recordar la necesidad de aportar evidencia concreta de entorpecimiento o fuga al solicitar cautelares.",
        "search_query": "Loyo Fraire prision preventiva peligros procesales arbitrariedad"
    },
    "merlini": {
        "id": "merlini",
        "name": "Merlini, Ariel Osvaldo",
        "court": "CSJN",
        "citation": "Fallos 336:292 (2013)",
        "topic": "Prisión Preventiva y Principio de Inocencia",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Reafirma que el encarcelamiento cautelar es excepcional y su denegatoria debe basarse en presunciones razonables y concretas de peligro procesal, nunca en fines punitivos anticipados.",
        "defense_use": "Refuerzo CSJN en apelaciones y casaciones contra denegatorias de excarcelación y morigeraciones.",
        "querella_use": "Fundar la excepcionalidad sobre riesgos reales verificables.",
        "search_query": "Merlini prision preventiva excarcelacion principio de inocencia"
    },
    "daray": {
        "id": "daray",
        "name": "Daray, Carlos Ángel",
        "court": "CSJN",
        "citation": "Fallos 317:1985 (22/12/1994)",
        "topic": "Detención sin orden y Exclusión Probatoria",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "La detención policial sin orden judicial exige indicios objetivos previos que justifiquen la medida; la ilegalidad inicial contamina las pruebas derivadas (regla de exclusión) si no existe cauce independiente.",
        "defense_use": "Planteo clásico de nulidad de actas policiales de interceptación, identificación compulsiva y secuestros derivados sin causa probable previa.",
        "querella_use": "Demostrar la existencia de indicios objetivos previos documentados o un cauce de investigación independiente.",
        "search_query": "Daray 317:1985 detencion sin orden exclusion probatoria cauce independiente"
    },
    "fernandez_prieto_cidh": {
        "id": "fernandez_prieto_cidh",
        "name": "Fernández Prieto y Tumbeiro vs. Argentina",
        "court": "Corte IDH",
        "citation": "Corte IDH, Sentencia 01/09/2020 (Serie C N° 411)",
        "topic": "Requisa y Detención sin Orden Judicial",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CORTE_IDH"],
        "holding": "Condenó a la Argentina por detenciones y requisas policiales fundadas en 'actitud sospechosa' o 'nerviosismo' sin hechos objetivos previos verificables ni control judicial estricto.",
        "defense_use": "Arma letal y actualísima contra requisas de rutina, 'olfato policial', 'actitud esquiva' o 'nerviosismo' en controles callejeros y vehiculares en CABA, PBA y Federal.",
        "querella_use": "Distinguir cuando existió denuncia previa precisa, flagrancia real o elementos objetivos externos verificables.",
        "search_query": "Fernandez Prieto Tumbeiro Corte IDH requisa actitud sospechosa"
    },
    "fiorentino": {
        "id": "fiorentino",
        "name": "Fiorentino, Diego Enrique",
        "court": "CSJN",
        "citation": "Fallos 306:1752 (27/11/1984)",
        "topic": "Allanamiento sin Orden y Consentimiento Inválido",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "La inviolabilidad del domicilio (art. 18 CN) no se supera con un presunto 'consentimiento' tácito o prestado bajo presión policial al hallarse aprehendido; lo secuestrado en allanamiento nulo debe excluirse.",
        "defense_use": "Atacar allanamientos domiciliarios sin orden escrita y fundada donde la policía alega 'franqueo voluntario' del imputado o familiares intimidados.",
        "querella_use": "Acreditar autorización judicial previa o hipótesis estricta de estado de necesidad/flagrancia prevista por la ley procesal.",
        "search_query": "Fiorentino 306:1752 allanamiento consentimiento inviolabilidad domicilio"
    },
    "rayford": {
        "id": "rayford",
        "name": "Rayford, Reginald y otros",
        "court": "CSJN",
        "citation": "Fallos 308:733 (13/05/1986)",
        "topic": "Teoría del Fruto del Árbol Envenenado",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Si el acto inicial (allanamiento/detención) viola garantías constitucionales, la nulidad se proyecta sobre toda la cadena probatoria que sea su consecuencia necesaria e inmediata.",
        "defense_use": "Pedir no solo la nulidad del acto viciado sino también de todas las declaraciones, pericias y secuestros ulteriores derivados de él, culminando en sobreseimiento.",
        "querella_use": "Acreditar fuente independiente o descubrimiento inevitable no contaminado por el acto objetado.",
        "search_query": "Rayford 308:733 fruto del arbol envenenado exclusion probatoria"
    },
    "montenegro": {
        "id": "montenegro",
        "name": "Montenegro, Luciano Bernardino",
        "court": "CSJN",
        "citation": "Fallos 303:1938 (10/12/1981)",
        "topic": "Prohibición de Autoincriminación y Prueba Ilícita",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "El Estado no puede valerse de prueba obtenida mediante apremios ilegales o violación de garantías constitucionales, aunque dicha prueba conduzca al hallazgo de efectos del delito.",
        "defense_use": "Excluir confesiones policiales espontáneas, interrogatorios encubiertos sin defensor y secuestros guiados por dichos del detenido.",
        "querella_use": "Separar prueba autónoma obtenida legítimamente de cualquier manifestación policial informal.",
        "search_query": "Montenegro 303:1938 prueba ilicita autoincriminacion apremios"
    },
    "quiroga": {
        "id": "quiroga",
        "name": "Quiroga, Edgardo Oscar",
        "court": "CSJN",
        "citation": "Fallos 327:5863 (23/12/2004)",
        "topic": "Principio Acusatorio e Imparcialidad",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Declaró inconstitucional el art. 348 segundo párrafo del CPPN: el juez no puede obligar al Ministerio Público Fiscal a acusar cuando este solicita el sobreseimiento, por afectación del principio acusatorio e imparcialidad.",
        "defense_use": "Exigir sobreseimiento inmediato cuando el Fiscal desiste de impulsar la acción (y no hay querella autónoma), impidiendo que el Juez asuma rol acusador.",
        "querella_use": "Articular junto con 'Santillán' para sostener la acusación de forma autónoma si el Fiscal pide sobreseimiento.",
        "search_query": "Quiroga 327:5863 principio acusatorio art 348 sobreseimiento fiscal"
    },
    "santillan": {
        "id": "santillan",
        "name": "Santillán, Francisco Agustín",
        "court": "CSJN",
        "citation": "Fallos 321:2021 (13/08/1998)",
        "topic": "Autonomía de la Querella / Particular Damnificado",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "La acusación formulada exclusivamente por el querellante particular (aun frente al pedido de absolución o sobreseimiento fiscal) es suficiente para habilitar el juicio y una eventual sentencia condenatoria.",
        "defense_use": "Controlar rigurosamente la legitimación, plazos perentorios y cumplimiento de cargas técnicas de la querella autónoma.",
        "querella_use": "Pilar fundamental de la querella y del Particular Damnificado para mantener viva la acción penal si el Fiscal no acompaña.",
        "search_query": "Santillan 321:2021 querellante acusacion autonoma"
    },
    "tarifeno": {
        "id": "tarifeno",
        "name": "Tarifeño, Francisco",
        "court": "CSJN",
        "citation": "Fallos 325:2019 (28/12/1989)",
        "topic": "Necesidad de Acusación en Debate",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Sin acusación válida en el alegato de clausura del debate oral (si el Fiscal solicita absolución y no acusa querella), el Tribunal carece de jurisdicción para condenar.",
        "defense_use": "Exigir absolución directa ante pedido absolutorio fiscal sin querella acusadora, bajo pena de nulidad absoluta.",
        "querella_use": "Refuerza la importancia de que la querella asista y formule acusación fundada en el alegato final.",
        "search_query": "Tarifeno 325:2019 pedido absolucion fiscal principio acusatorio"
    },
    "mostaccio": {
        "id": "mostaccio",
        "name": "Mostaccio, Julio Gabriel",
        "court": "CSJN",
        "citation": "Fallos 327:120 (17/02/2004)",
        "topic": "Principio Acusatorio — Ratificación de Tarifeño",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Retoma definitivamente la doctrina 'Tarifeño': la condena dictada sin acusación fiscal en el debate (ausente querella) viola la garantía de defensa en juicio y debido proceso (art. 18 CN).",
        "defense_use": "Citar junto a 'Tarifeño' y 'Quiroga' ante cualquier exceso jurisdiccional sin acusación fiscal vigente.",
        "querella_use": "Justificar la necesidad de acusación autónoma fundada de la víctima querellante.",
        "search_query": "Mostaccio 327:120 acusacion fiscal debate nulidad condena"
    },
    "amodio": {
        "id": "amodio",
        "name": "Amodio, Héctor Luis",
        "court": "CSJN",
        "citation": "Fallos 330:2658 (12/06/2007)",
        "topic": "Límite de Pena por Pedido Acusatorio",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Por voto de los Dres. Lorenzetti y Zaffaroni (adoptado mayoritariamente por CNCCC, CFCP, TSJ CABA y hoy art. 307 CPPF), el Tribunal no puede imponer una pena superior a la solicitada por el Ministerio Público Fiscal.",
        "defense_use": "Impugnar sentencias que superan el monto de pena pedido por el fiscal en el alegato (violación al acusatorio y defensa en juicio).",
        "querella_use": "Fundar un pedido de pena autónomo y proporcional como querella si se discrepa con el fiscal.",
        "search_query": "Amodio 330:2658 pena superior pedido fiscal limite acusatorio"
    },
    "llerena": {
        "id": "llerena",
        "name": "Llerena, Horacio Luis",
        "court": "CSJN",
        "citation": "Fallos 328:1491 (17/05/2005)",
        "topic": "Garantía de Imparcialidad Objetiva",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "El juez que instruyó o adoptó decisiones de mérito incriminatorio durante la investigación no puede luego juzgar en el debate oral (temor objetivo de parcialidad).",
        "defense_use": "Recusar a jueces o camaristas que ya emitieron opinión sobre el mérito o intervinieron en etapas previas comprometiendo su imparcialidad objetiva.",
        "querella_use": "Verificar que la recusación se apoye en temor objetivo fundado y no en meras discrepancias procesales.",
        "search_query": "Llerena 328:1491 imparcialidad objetiva recusacion temor parcialidad"
    },
    "dieser_fraticelli": {
        "id": "dieser_fraticelli",
        "name": "Dieser, María Graciela y Fraticelli, Carlos Andrés",
        "court": "CSJN",
        "citation": "Fallos 329:3034 (08/08/2006)",
        "topic": "Imparcialidad en Tribunales Revisores",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Extiende la doctrina 'Llerena' a las Cámaras y tribunales revisores: los jueces que confirmaron el procesamiento/prisión preventiva no pueden integrar el tribunal que revisa la sentencia definitiva.",
        "defense_use": "Plantear recusación inmediata ante Salas de Cámara o Casación que ya intervinieron confirmando el mérito en la etapa preparatoria.",
        "querella_use": "Asegurar integración imparcial del tribunal revisor para evitar nulidades tardías.",
        "search_query": "Dieser Fraticelli 329:3034 imparcialidad camara revisora recusacion"
    },
    "acosta": {
        "id": "acosta",
        "name": "Acosta, Alejandro Esteban",
        "court": "CSJN",
        "citation": "Fallos 331:858 (23/04/2008)",
        "topic": "Suspensión de Juicio a Prueba (Tesis Amplia)",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Consagra la interpretación amplia del art. 76 bis del Código Penal (principio pro homine y ultima ratio): la probation procede aun cuando el máximo de la escala penal supere los 3 años si en el caso concreto resultaría procedente la condena de ejecución condicional.",
        "defense_use": "Clave absoluta para obtener probation en delitos cuya escala supera los 3 años de máximo pero cuyo mínimo es ≤3 años (ej. robo simple, lesiones graves, estafas, etc.).",
        "querella_use": "Verificar restricciones legales expresas (funcionarios públicos, pena de inhabilitación, violencia de género 'Góngora') o suficiencia de la reparación ofrecida.",
        "search_query": "Acosta 331:858 suspension juicio a prueba probation tesis amplia"
    },
    "gongora": {
        "id": "gongora",
        "name": "Góngora, Gabriel Arnaldo",
        "court": "CSJN",
        "citation": "Fallos 336:392 (23/04/2013)",
        "topic": "Violencia de Género y Probation",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Interpreta el art. 7 inc. 'f' de la Convención de Belém do Pará estableciendo que en hechos calificados como violencia contra la mujer corresponde sustanciar el juicio oral, obstando a la suspensión del juicio a prueba.",
        "defense_use": "Distinguir cuidadosamente si el hecho concreto configura realmente un contexto estructural de violencia de género o un conflicto interpersonal ajeno; citar matices recientes de CNCCC/TCPBA/TSJ CABA sobre voluntad libre de la mujer víctima.",
        "querella_use": "Invocar para oponerse a pedidos de probation en causas de violencia de género y exigir realización de debate oral.",
        "search_query": "Gongora 336:392 violencia de genero Belem do Para probation"
    },
    "arriola": {
        "id": "arriola",
        "name": "Arriola, Sebastián y otros",
        "court": "CSJN",
        "citation": "Fallos 332:1963 (25/08/2009)",
        "topic": "Estupefacientes — Tenencia para Consumo Personal",
        "jurisdictions": ["FEDERAL_CPPF", "NACIONAL_CPPN", "PBA", "CABA", "CSJN"],
        "holding": "Declara la inconstitucionalidad del art. 14 segundo párrafo de la Ley 23.737 en cuanto incrimina la tenencia de estupefacientes para consumo personal realizada en condiciones que no traigan aparejado un peligro concreto o daño a bienes o derechos de terceros (art. 19 CN).",
        "defense_use": "Pedir sobreseimiento inmediato por atipicidad/inconstitucionalidad en causas por tenencia simple o consumo personal (art. 14 2° párr. Ley 23.737) y cuestionar imputaciones de tenencia con fines de comercialización sin prueba real de tráfico.",
        "querella_use": "Acreditar elementos objetivos de comercialización (fraccionamiento, balanzas, conversaciones, pasamanos) que excluyen el ámbito de reserva del art. 19 CN.",
        "search_query": "Arriola 332:1963 ley 23737 estupefacientes consumo personal art 19"
    },
    "benitez": {
        "id": "benitez",
        "name": "Benítez, Aníbal Leonel",
        "court": "CSJN",
        "citation": "Fallos 329:5556 (12/12/2006)",
        "topic": "Derecho a Confrontar Testigos e Incorporación por Lectura",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Viola la garantía de defensa en juicio (arts. 8.2.f CADH y 14.3.e PIDCP) basar una condena de modo decisivo en declaraciones testimoniales de instrucción incorporadas por lectura cuando la defensa nunca tuvo oportunidad útil de controlarlas e interrogar al testigo.",
        "defense_use": "Oponerse férreamente a incorporaciones por lectura en la audiencia preliminar/art. 354/338 y durante el debate oral; atacar condenas apoyadas en testigos no comparecidos.",
        "querella_use": "Asegurar la comparecencia efectiva de los testigos esenciales al debate o gestionar anticipo jurisdiccional de prueba con control de la defensa.",
        "search_query": "Benitez 329:5556 incorporacion por lectura derecho confrontar testigo"
    },
    "mattei": {
        "id": "mattei",
        "name": "Mattei, Ángel",
        "court": "CSJN",
        "citation": "Fallos 272:188 (29/11/1968)",
        "topic": "Plazo Razonable, Progresividad y Preclusión",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "El imputado tiene derecho constitucional a obtener un pronunciamiento rápido que ponga fin a la situación de incertidumbre y restricción de libertad; rigen los principios de progresividad y preclusión que impiden retrotraer el proceso indefinidamente.",
        "defense_use": "Base fundacional para plantear prescripción por plazo razonable, nulidad de reenvíos reiterados y clausura definitiva ante demoras imputables al Estado.",
        "querella_use": "Demostrar complejidad del caso y actividad procesal dilatoria de la defensa para descartar afectación del plazo razonable.",
        "search_query": "Mattei 272:188 plazo razonable progresividad preclusion"
    },
    "price": {
        "id": "price",
        "name": "Price, Brian Alan y otros",
        "court": "CSJN",
        "citation": "Fallos 344:1952 (12/08/2021)",
        "topic": "Plazo Razonable vs. Plazos Procesales Locales",
        "jurisdictions": ["PBA", "CABA", "FEDERAL_CPPF", "NACIONAL_CPPN", "CSJN"],
        "holding": "Las provincias y CABA no pueden extinguir la acción penal por vencimiento automático de plazos procesales locales de investigación de modo incompatible con el régimen de prescripción del Código Penal (facultad delegada al Congreso, art. 75 inc. 12 CN), salvo efectiva afectación del plazo razonable.",
        "defense_use": "Cuando se plantee vencimiento de plazos de IPP (CABA art. 104 / PBA art. 282), reforzar siempre con demostración concreta de violación al **plazo razonable constitucional** (arts. 8.1 CADH, 'Mattei', 'Mozzatti'), no solo el plazo procesal aislado.",
        "querella_use": "Invocar 'Price' para rechazar pedidos automáticos de sobreseimiento fundados únicamente en el vencimiento formal de plazos ordenatorios de IPP.",
        "search_query": "Price 344:1952 plazo razonable prescripcion plazos locales IPP"
    },
    "farina": {
        "id": "farina",
        "name": "Farina, Haydée Susana",
        "court": "CSJN",
        "citation": "Fallos 342:2344 (26/12/2019)",
        "topic": "Prescripción de la Acción Penal — Actos Interruptivos (Art. 67 CP)",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Reafirma el carácter taxativo y de interpretación restrictiva de las causales de interrupción de la prescripción enumeradas en el art. 67 CP (Ley 25.990): las provincias y tribunales no pueden crear ni asimilar actos no previstos expresamente por el Congreso.",
        "defense_use": "Crucial para calcular prescripción en PBA/CABA/Federal y rechazar que actos preparatorios no taxativos (ej. audiencia art. 308 o intimación fiscal simple) interrumpan el curso de la prescripción si no encuadran estrictamente en el art. 67 inc. 'b'.",
        "querella_use": "Acreditar oportunamente cada acto interruptivo taxativo del art. 67 CP (primer llamado a indagatoria, requerimiento acusatorio de elevación, auto de citación a juicio, sentencia condenatoria no firme).",
        "search_query": "Farina 342:2344 prescripcion art 67 actos interruptivos taxativos"
    },
    "di_nunzio": {
        "id": "di_nunzio",
        "name": "Di Nunzio, Beatriz Herminia",
        "court": "CSJN",
        "citation": "Fallos 328:1108 (03/05/2005)",
        "topic": "Tribunal Intermedio Obligatorio (Casación antes de CSJN)",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "CSJN"],
        "holding": "En el ámbito nacional y federal, la Cámara de Casación (CFCP / CNCCC) es el tribunal intermedio ante el cual debe plantearse obligatoriamente toda cuestión federal antes de acudir a la CSJN por Recurso Extraordinario Federal.",
        "defense_use": "Abrir la vía casatoria contra resoluciones equiparables a definitiva (excarcelación, prisión preventiva, probation, prescripción, nulidades) aun cuando el código parezca restringir el recurso.",
        "querella_use": "Sostener la necesidad de demostrar agravio federal suficiente y resolución equiparable a definitiva.",
        "search_query": "Di Nunzio 328:1108 tribunal intermedio casacion cuestion federal"
    },
    "giroldi": {
        "id": "giroldi",
        "name": "Giroldi, Horacio David",
        "court": "CSJN",
        "citation": "Fallos 318:514 (07/04/1995)",
        "topic": "Jerarquía Constitucional del Derecho al Recurso",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Declaró inconstitucionales los límites cuantitativos de pena que impedían recurrir en casación (art. 459 inc. 2 CPPN), asegurando el derecho a recurrir el fallo ante un juez o tribunal superior (art. 8.2.h CADH).",
        "defense_use": "Derribar cualquier límite legal por monto de pena en recursos del imputado (incluso en PBA art. 494 o correccional).",
        "querella_use": "Recordar que la garantía del art. 8.2.h CADH asiste constitucionalmente al imputado y no al Estado acusador.",
        "search_query": "Giroldi 318:514 derecho al recurso doble instancia 8.2.h"
    },
    "duarte": {
        "id": "duarte",
        "name": "Duarte, Felicia",
        "court": "CSJN",
        "citation": "Fallos 337:901 (05/08/2014)",
        "topic": "Casación Horizontal ante Primera Condena en Alzada",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Cuando un tribunal revisor revoca una absolución y dicta por primera vez una condena, debe garantizarse al condenado un recurso ordinario amplio ante otra Sala del mismo tribunal ('casación horizontal'), no bastando el REF.",
        "defense_use": "Si Cámara o Casación revoca absolución y condena, interponer inmediatamente recurso ordinario de revisión horizontal invocando 'Duarte' y Corte IDH 'Mohamed'.",
        "querella_use": "Prever la instancia de revisión horizontal cuando se obtiene condena revocando absolución en alzada.",
        "search_query": "Duarte 337:901 casacion horizontal primera condena doble conforme"
    },
    "mohamed": {
        "id": "mohamed",
        "name": "Mohamed vs. Argentina",
        "court": "Corte IDH",
        "citation": "Corte IDH, Sentencia 23/11/2012 (Serie C N° 255)",
        "topic": "Doble Conforme ante Condena en Segunda Instancia",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CORTE_IDH"],
        "holding": "El derecho a recurrir el fallo (art. 8.2.h CADH) exige un recurso amplio, accesible y eficaz cuando la condena penal se dicta por primera vez en segunda instancia revocando una absolución.",
        "defense_use": "Citar junto a 'Duarte' y 'Casal' para exigir revisión integral de hechos y prueba.",
        "querella_use": "Asegurar que el trámite recursivo respete el estándar convencional para evitar revocaciones posteriores.",
        "search_query": "Mohamed Argentina Corte IDH doble conforme segunda instancia"
    },
    "herrera_ulloa": {
        "id": "herrera_ulloa",
        "name": "Herrera Ulloa vs. Costa Rica",
        "court": "Corte IDH",
        "citation": "Corte IDH, Sentencia 02/07/2004",
        "topic": "Estándar Convencional de Revisión Amplia",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CORTE_IDH"],
        "holding": "El recurso garantizado por el art. 8.2.h CADH debe ser un recurso ordinario eficaz que permita un examen integral de la decisión recurrida sin ritualismos excesivos.",
        "defense_use": "Fundamento convencional directo del derecho al recurso amplio en todos los fueros.",
        "querella_use": "Estándar de motivación suficiente de sentencias.",
        "search_query": "Herrera Ulloa Corte IDH recurso ordinario eficaz 8.2.h"
    },
    "canales": {
        "id": "canales",
        "name": "Canales, Mariano Eduardo y otro",
        "court": "CSJN",
        "citation": "Fallos 342:697 (02/05/2019)",
        "topic": "Juicio por Jurados y Veredicto Popular",
        "jurisdictions": ["PBA", "CSJN"],
        "holding": "Convalidó plenamente la constitucionalidad del Juicio por Jurados provincial (Neuquén / aplicable a PBA Ley 14.543), el veredicto inmotivado por íntima convicción (controlable por instrucciones y prueba del debate) y la competencia provincial para regularlo.",
        "defense_use": "Fundamental en PBA para defender la validez y definitividad del veredicto absolutorio del jurado popular y litigar rigurosamente las instrucciones.",
        "querella_use": "Refuerza la importancia crítica de preparar las instrucciones al jurado y la prueba del debate.",
        "search_query": "Canales 342:697 juicio por jurados constitucionalidad veredicto"
    },
    "verbitsky": {
        "id": "verbitsky",
        "name": "Verbitsky, Horacio s/ Hábeas Corpus",
        "court": "CSJN",
        "citation": "Fallos 328:1146 (03/05/2005)",
        "topic": "Hábeas Corpus Correctivo y Condiciones de Detención (PBA)",
        "jurisdictions": ["PBA", "CABA", "NACIONAL_CPPN", "FEDERAL_CPPF", "CSJN"],
        "holding": "Fijó estándares mínimos constitucionales (Reglas Mínimas ONU) para condiciones de detención, prohibió alojar menores y enfermos en comisarías bonaerenses y ordenó controlar el uso abusivo de la prisión preventiva.",
        "defense_use": "Pilar para Hábeas Corpus correctivos (hacinamiento, comisarías, falta de salud) y pedidos de arresto domiciliario o morigeración en PBA y Nación.",
        "querella_use": "Diferenciar condiciones de alojamiento (tutelables por cupo/traslado) de la subsistencia de riesgos procesales.",
        "search_query": "Verbitsky 328:1146 habeas corpus condiciones detencion comisarias"
    },
    "gramajo": {
        "id": "gramajo",
        "name": "Gramajo, Marcelo Eduardo",
        "court": "CSJN",
        "citation": "Fallos 329:3680 (05/09/2006)",
        "topic": "Culpabilidad por el Acto y Prohibición de Derecho Penal de Autor",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CSJN"],
        "holding": "Declaró inconstitucional la reclusión por tiempo indeterminado del art. 52 CP por violar los principios de culpabilidad por el acto, proporcionalidad y ne bis in idem (derecho penal de autor).",
        "defense_use": "Citar contra agravantes de pena basadas en peligrosidad, antecedentes genéricos o derecho penal de autor, y en planteos de inconstitucionalidad de reincidencia/art. 56 bis.",
        "querella_use": "Fundar la mensuración de la pena estrictamente en la gravedad del hecho y el reproche de culpabilidad por el acto (arts. 40 y 41 CP).",
        "search_query": "Gramajo 329:3680 culpabilidad derecho penal de autor art 52 proporcionalidad"
    },
    "bayarri": {
        "id": "bayarri",
        "name": "Bayarri vs. Argentina",
        "court": "Corte IDH",
        "citation": "Corte IDH, Sentencia 30/10/2008 (Serie C N° 187)",
        "topic": "Duración Razonable de la Prisión Preventiva y Control Judicial",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CORTE_IDH"],
        "holding": "La prisión preventiva no puede prolongarse cuando cesan los motivos que la justificaron; exige revisión periódica estricta y las características personales o gravedad del delito no bastan por sí solas.",
        "defense_use": "Solicitar cese de prisión preventiva por plazo irrazonable o prórrogas infundadas (Ley 24.390 / art. 141 CPPBA).",
        "querella_use": "Demostrar diligencia estatal y subsistencia concreta de riesgos procesales ante pedidos de prórroga.",
        "search_query": "Bayarri Argentina Corte IDH prision preventiva plazo razonable"
    },
    "bulacio": {
        "id": "bulacio",
        "name": "Bulacio vs. Argentina",
        "court": "Corte IDH",
        "citation": "Corte IDH, Sentencia 18/09/2003 (Serie C N° 100)",
        "topic": "Detenciones Policiales Arbitrarias y Deber de Investigar",
        "jurisdictions": ["NACIONAL_CPPN", "FEDERAL_CPPF", "PBA", "CABA", "CORTE_IDH"],
        "holding": "Condenó detenciones policiales por averiguación de antecedentes/razzias sin control judicial inmediato y fijó estándares sobre el deber estatal de investigar graves violaciones a derechos humanos sin maniobras dilatorias.",
        "defense_use": "Atacar detenciones policiales por averiguación de identidad o sin aviso inmediato al juez/fiscal.",
        "querella_use": "Invocar en causas de violencia institucional o graves violaciones de DDHH frente a demoras o planteos extintivos.",
        "search_query": "Bulacio Argentina Corte IDH detencion policial averiguacion identidad"
    }
}

COMPARATIVE_MATRIX: list[dict[str, Any]] = [
    {
        "issue": "Prisión Preventiva y Medidas Alternativas",
        "caba": "Arts. 173-185 CPPCABA. Audiencia oral obligatoria en 24 hs. Catálogo gradual (art. 174). Criterio estricto de riesgos concretos.",
        "pba": "Arts. 146-148 y 157-163 CPPBA. Fiscal pide en 15+15 días; Garantías resuelve (audiencia art. 168 bis). Excarcelación arts. 169-170 y morigeraciones art. 159/163.",
        "federal_cppf": "Art. 210 CPPF (11 medidas graduales, PP última ratio inc. 'k'), arts. 221-222. El juez NO puede imponer PP de oficio ni medida más grave que la pedida por Fiscal.",
        "nacional_cppn": "Arts. 312-319 CPPN + **Arts. 210, 221 y 222 CPPF vigentes en todo el país** (Res. 2/2019) + Plenario CFCP 'Díaz Bessone' + Ley 24.390 (2 años + 1).",
        "leading": ["diaz_bessone", "loyo_fraire", "merlini", "bayarri"]
    },
    {
        "issue": "Plazo para Apelar / Impugnar Resoluciones Interlocutorias",
        "caba": "5 días hábiles (art. 282 CPPCABA) ante Cámara PCyF.",
        "pba": "5 días corridos (art. 441 CPPBA) ante Cámara de Apelación y Garantías.",
        "federal_cppf": "3 días (impugnación rápida con audiencia en 72 hs para coerción, art. 358/223 CPPF).",
        "nacional_cppn": "**3 días hábiles** (art. 450 / 311 / 332 CPPN) — ¡plazo más corto y fatal del país! Audiencia oral art. 454 ante CCC / CFP.",
        "leading": ["di_nunzio", "giroldi"]
    },
    {
        "issue": "Recurso contra Sentencia Condenatoria (Doble Conforme)",
        "caba": "Apelación amplia ante Cámara PCyF en **10 días** (art. 282). Luego Inconstitucionalidad ante TSJ CABA (10 días) y REF CSJN.",
        "pba": "Casación ante TCPBA: **Reserva en 7 días** + interposición en **20 días corridos** (art. 451 CPPBA). Luego Recursos Extraordinarios ante SCBA (10 días hábiles) y REF CSJN.",
        "federal_cppf": "Impugnación oral amplia en **10 días** ante Jueces de Revisión (arts. 352-366 CPPF). Luego CFCP / REF CSJN.",
        "nacional_cppn": "Casación ante CNCCC (Nacional) o CFCP (Federal) en **10 días hábiles** (art. 463 CPPN). Queja en 3 días. Luego REF CSJN (10 días).",
        "leading": ["casal", "duarte", "mohamed", "herrera_ulloa"]
    },
    {
        "issue": "Plazo de Investigación Preparatoria / Instrucción",
        "caba": "90 días desde la intimación del art. 161 (art. 104 CPPCABA), prorrogable por el Juez en casos complejos.",
        "pba": "4 meses desde detención o art. 308 (art. 282 CPPBA), prorrogable 2 meses (+ hasta 6 en causas complejas).",
        "federal_cppf": "1 año desde la formalización (art. 265 CPPF), prorrogable hasta 1 año en casos complejos.",
        "nacional_cppn": "4 meses desde indagatoria (art. 207 CPPN, prorrogable 2 meses; en la práctica ordenatorio bajo estándar 'Price' / plazo razonable).",
        "leading": ["mattei", "price", "farina"]
    },
    {
        "issue": "Salidas Alternativas (Probation, Abreviado, Reparación)",
        "caba": "Mediación (art. 204), Reparación integral (art. 59 inc. 6 CP), Probation (art. 205), Avenimiento (art. 266 — sin tope estricto de 6 años como CPPN).",
        "pba": "Mediación Penal (Ley 13.433), Probation (art. 404), Juicio Abreviado (art. 395 — penas pactadas hasta 15 años!).",
        "federal_cppf": "Criterios de oportunidad (art. 31), Conciliación (art. 34), Probation (art. 35), Acuerdo pleno/parcial (arts. 323-325, hasta 6 años).",
        "nacional_cppn": "Probation (art. 76 bis CP + 'Acosta'), Juicio Abreviado (art. 431 bis — hasta 6 años), Reparación integral (art. 59 inc. 6 CP admitida por CNCCC/CFCP).",
        "leading": ["acosta", "gongora"]
    },
    {
        "issue": "Requisa Personal, Detención sin Orden y Allanamiento",
        "caba": "Arts. 108-115 CPPCABA. Control estricto de motivos previos objetivos y orden judicial.",
        "pba": "Arts. 219-225 CPPBA. Exige testigos de actuación (art. 117) y motivos urgentes objetivos verificables.",
        "federal_cppf": "Arts. 134-142 CPPF. Regulación detallada de requisa, allanamiento, secuestro digital y exclusión de prueba defectuosa (art. 129).",
        "nacional_cppn": "Arts. 224-230 bis CPPN. Fuerte control bajo Corte IDH 'Fernández Prieto y Tumbeiro' (2020) y CSJN 'Daray' / 'Fiorentino'.",
        "leading": ["daray", "fernandez_prieto_cidh", "fiorentino", "rayford", "montenegro"]
    },
    {
        "issue": "Ejecución Penal y Régimen Progresivo",
        "caba": "Arts. 295-315 CPPCABA + Ley Nacional 24.660 (y debate constitucional sobre art. 56 bis ref. Ley 27.375).",
        "pba": "Arts. 497-520 CPPBA + **Ley Provincial 12.256** (art. 100 restricciones; salidas transitorias, régimen abierto, libertad asistida 6 meses antes).",
        "federal_cppf": "Arts. 374-390 CPPF (oralidad plena en ejecución) + Ley 24.660.",
        "nacional_cppn": "Arts. 490-515 CPPN + Ley 24.660 (cómputo impugnable en 3 días; casación en 10 días).",
        "leading": ["verbitsky", "gramajo"]
    }
]


def list_all_leading_cases() -> list[dict[str, Any]]:
    return list(REAL_LEADING_CASES.values())


def get_leading_cases_by_ids(case_ids: list[str]) -> list[dict[str, Any]]:
    return [REAL_LEADING_CASES[cid] for cid in case_ids if cid in REAL_LEADING_CASES]
