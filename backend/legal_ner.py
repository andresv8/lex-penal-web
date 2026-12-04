"""Extractor de entidades jurídicas penales y procesales penales argentinas."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any


def strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn"
    )


def normalize_for_match(text: str) -> str:
    return strip_accents(text).lower()


JURISDICTION_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "CABA": [
        re.compile(r"\bcpp\s*caba\b|\bcppcaba\b|\bley\s*2\.?303\b|\bley\s*1\.?472\b", re.I),
        re.compile(r"\btsj\s*caba\b|\btribunal\s+superior\s+de\s+justicia\s+de\s+la\s+ciudad\b", re.I),
        re.compile(r"\bciudad\s+autonoma\s+de\s+buenos\s+aires\b|\bfuero\s+penal.*contravencional\b|\bpcyf\b", re.I),
        re.compile(r"\bcamara\s+de\s+apelaciones\s+en\s+lo\s+penal.*contravencional\b|\bmpf\s*caba\b", re.I),
    ],
    "PBA": [
        re.compile(r"\bcpp\s*ba\b|\bcppba\b|\bcpp\s*pba\b|\bley\s*11\.?922\b|\bley\s*12\.?256\b", re.I),
        re.compile(r"\btcpba\b|\btribunal\s+de\s+casacion\s+penal\s+de\s+(?:la\s+)?provincia\b", re.I),
        re.compile(r"\bscba\b|\bsuprema\s+corte\s+de\s+justicia\s+de\s+(?:la\s+)?provincia\s+de\s+buenos\s+aires\b", re.I),
        re.compile(r"\bjuzgado\s+de\s+garantias\b|\bufi(?:j)?\s*n[°º]?\s*\d+|\bdepartamento\s+judicial\b|\bipp\s*n[°º]?\b", re.I),
        re.compile(r"\bcamara\s+de\s+apelacion\s+y\s+garantias\b|\bjuicio\s+por\s+jurados\b.*\bley\s*14\.?543\b", re.I),
    ],
    "FEDERAL_CPPF": [
        re.compile(r"\bcppf\b|\bley\s*27\.?063\b|\bley\s*27\.?482\b|\bcodigo\s+procesal\s+penal\s+federal\b", re.I),
        re.compile(r"\bformalizacion\s+de\s+la\s+investigacion\s+preparatoria\b|\boficina\s+judicial\b.*\bfederal\b", re.I),
        re.compile(r"\bart\.?\s*210\s*(?:del\s+)?cppf\b|\bcontrol\s+de\s+la\s+acusacion\b.*\bcppf\b", re.I),
    ],
    "NACIONAL_CPPN": [
        re.compile(r"\bcppn\b|\bley\s*23\.?984\b|\bcodigo\s+procesal\s+penal\s+de\s+la\s+nacion\b", re.I),
        re.compile(r"\bcnccc\b|\bcfcp\b|\bcamara\s+federal\s+de\s+casacion\s+penal\b|\bcamara\s+nacional\s+de\s+casacion\b", re.I),
        re.compile(r"\bcomodoro\s+py\b|\bjusticia\s+nacional\s+en\s+lo\s+criminal\s+y\s+correccional\b", re.I),
        re.compile(r"\bjuzgado\s+nacional\s+en\s+lo\s+criminal\b|\bcamara\s+nacional\s+de\s+apelaciones\s+en\s+lo\s+criminal\b", re.I),
        re.compile(r"\bauto\s+de\s+procesamiento\b|\bfalta\s+de\s+merito\b|\bart\.?\s*(?:294|306|309|336|349)\s*(?:del\s+)?cppn\b", re.I),
    ],
    "CSJN": [
        re.compile(r"\bcsjn\b|\bcorte\s+suprema\s+de\s+justicia\s+de\s+la\s+nacion\b|\bfallos:\s*\d+:\d+\b", re.I),
        re.compile(r"\brecurso\s+extraordinario\s+federal\b|\bley\s*48\b|\bacordada\s*4/2007\b", re.I),
    ],
    "CORTE_IDH": [
        re.compile(r"\bcorte\s+idh\b|\bcorte\s+interamericana\s+de\s+derechos\s+humanos\b|\bconvencion\s+americana\b|\bcadh\b", re.I),
    ],
}

INSTITUTE_PATTERNS: dict[str, re.Pattern[str]] = {
    "prision_preventiva": re.compile(r"\bprision\s+preventiva\b|\bpeligro\s+de\s+fuga\b|\bentorpecimiento\s+de\s+la\s+investigacion\b|\bley\s*24\.?390\b", re.I),
    "excarcelacion_eximicion": re.compile(r"\bexcarcelacion\b|\beximicion\s+de\s+prision\b|\bexencion\s+de\s+prision\b|\bcaucion\s+(?:juratoria|real|personal)\b", re.I),
    "nulidades": re.compile(r"\bnulidad(?:es)?\s+(?:absoluta|relativa|procesal|del\s+acta|del\s+allanamiento|de\s+la\s+requisa)\b|\bplanteo\s+de\s+nulidad\b", re.I),
    "exclusion_probatoria": re.compile(r"\bexclusion\s+probatoria\b|\bfruto\s+del\s+arbol\s+envenenado\b|\bprueba\s+ilicita\b|\bfuente\s+independiente\b", re.I),
    "requisa_allanamiento": re.compile(r"\brequisa\s+personal\b|\ballanamiento\s+sin\s+orden\b|\borden\s+de\s+allanamiento\b|\bflagrancia\b|\bdetencion\s+sin\s+orden\b", re.I),
    "indagatoria_308": re.compile(r"\bdeclaracion\s+indagatoria\b|\bart\.?\s*308\s*(?:del\s+)?cppba\b|\bintimacion\s+de\s+(?:los\s+)?hechos\b|\bformalizacion\b", re.I),
    "procesamiento_merito": re.compile(r"\bauto\s+de\s+procesamiento\b|\bfalta\s+de\s+merito\b|\bmerito\s+incriminatorio\b", re.I),
    "sobreseimiento": re.compile(r"\bsobreseimiento\b|\bdesestimacion\b|\barchivo\s+de\s+las\s+actuaciones\b", re.I),
    "elevacion_juicio": re.compile(r"\belevacion\s+a\s+juicio\b|\brequerimiento\s+de\s+elevacion\b|\boposicion\s+a\s+la\s+elevacion\b|\bcontrol\s+de\s+(?:la\s+)?acusacion\b", re.I),
    "probation_sjp": re.compile(r"\bsuspension\s+del\s+(?:juicio|proceso)\s+a\s+prueba\b|\bprobation\b|\bart\.?\s*76\s*bis\b", re.I),
    "juicio_abreviado": re.compile(r"\bjuicio\s+abreviado\b|\bprocedimiento\s+abreviado\b|\bavenimiento\b|\bart\.?\s*431\s*bis\b", re.I),
    "reparacion_mediacion": re.compile(r"\breparacion\s+integral\b|\bconciliacion\s+penal\b|\bmediacion\s+penal\b|\bart\.?\s*59\s*inc\.?\s*6\b", re.I),
    "juicio_jurados": re.compile(r"\bjuicio\s+por\s+jurados\b|\bvoir\s+dire\b|\binstrucciones\s+al\s+jurado\b|\bveredicto\b", re.I),
    "debate_oral": re.compile(r"\bdebate\s+oral\b|\balegato\s+de\s+(?:apertura|clausura)\b|\bcontraexamen\b|\binterrogatorio\b|\bprueba\s+testimonial\b", re.I),
    "prescripcion": re.compile(r"\bprescripcion\s+de\s+la\s+accion\s+penal\b|\bplazo\s+razonable\b|\bsecuela\s+de\s+juicio\b|\bart\.?\s*62\s*(?:y\s*67\s*)?(?:del\s+)?cp\b", re.I),
    "recurso_apelacion": re.compile(r"\brecurso\s+de\s+apelacion\b|\bmemorial\s+de\s+agravios\b|\bexpresion\s+de\s+agravios\b", re.I),
    "recurso_casacion": re.compile(r"\brecurso\s+de\s+casacion\b|\bdoble\s+conforme\b|\brevision\s+amplia\b|\bdoctrina\s+casal\b|\binobservancia\s+o\s+erronea\s+aplicacion\b", re.I),
    "recurso_inaplicabilidad": re.compile(r"\binaplicabilidad\s+de\s+ley\b|\brecurso\s+extraordinario\s+de\s+nulidad\b|\binconstitucionalidad\s+local\b", re.I),
    "recurso_queja": re.compile(r"\brecurso\s+de\s+queja\b|\bqueja\s+por\s+recurso\s+denegado\b|\brecurso\s+de\s+hecho\b", re.I),
    "recurso_extraordinario_federal": re.compile(r"\brecurso\s+extraordinario\s+federal\b|\bsentencia\s+arbitraria\b|\bcuestion\s+federal\b|\bgravedad\s+institucional\b|\bacordada\s*4/2007\b", re.I),
    "habeas_corpus": re.compile(r"\bhabeas\s+corpus\b|\bley\s*23\.?098\b|\bagravamiento\s+(?:ilegitimo\s+)?de\s+las\s+condiciones\s+de\s+detencion\b", re.I),
    "ejecucion_penal": re.compile(r"\bejecucion\s+penal\b|\blibertad\s+condicional\b|\blibertad\s+asistida\b|\bsalidas\s+transitorias\b|\bprision\s+domiciliaria\b|\bley\s*24\.?660\b|\bley\s*12\.?256\b", re.I),
    "prueba_digital": re.compile(r"\bprueba\s+(?:digital|electronica|informatica)\b|\bcadena\s+de\s+custodia\b|\bsecuestro\s+de\s+celular\b|\bwhatsapp\b|\bdelitos?\s+informaticos?\b|\bestafa\s+informatica\b|\bphishing\b", re.I),
    "pericias_medicina_legal": re.compile(r"\bpericia\s+(?:medica|psiquiatrica|psicologica|balistica|caligrafica|accidentologica)\b|\bautopsia\b|\bcamara\s+gesell\b|\binimputabilidad\b", re.I),
    "teoria_delito": re.compile(r"\bteoria\s+del\s+delito\b|\btipicidad\b|\bantijuridicidad\b|\bculpabilidad\b|\bimputacion\s+objetiva\b|\bdolo\s+eventual\b|\berror\s+de\s+(?:tipo|prohibicion)\b|\blegitima\s+defensa\b", re.I),
    "autoria_participacion": re.compile(r"\bautoria\s+y\s+participacion\b|\bcoautoria\b|\bparticipe\s+(?:necesario|secundario)\b|\bdominio\s+del\s+hecho\b|\btentativa\b|\bconcurso\s+(?:real|ideal)\b", re.I),
    "mensuracion_pena": re.compile(r"\bmensuracion\s+de\s+la\s+pena\b|\bindividualizacion\s+de\s+la\s+pena\b|\barts\.?\s*40\s*y\s*41\b|\breincidencia\b|\bpena\s+natural\b|\bcondena\s+de\s+ejecucion\s+condicional\b", re.I),
    "garantias_constitucionales": re.compile(r"\bdebido\s+proceso\b|\bdefensa\s+en\s+juicio\b|\bprincipio\s+de\s+inocencia\b|\bin\s+dubio\s+pro\s+reo\b|\bne\s+bis\s+in\s+idem\b|\bnon\s+bis\s+in\s+idem\b|\bprincipio\s+acusatorio\b|\bjuez\s+natural\b|\bimparcialidad\b|\bcongruencia\b", re.I),
    "querella_victima": re.compile(r"\bquerellante\b|\bparticular\s+damnificado\b|\bley\s*27\.?372\b|\bderechos\s+de\s+la\s+victima\b", re.I),
    "estupefacientes": re.compile(r"\bestupefacientes\b|\bley\s*23\.?737\b|\btenencia\s+para\s+consumo\b|\bcomercializacion\s+de\s+estupefacientes\b|\bnarcotrafico\b", re.I),
    "violencia_genero": re.compile(r"\bviolencia\s+de\s+genero\b|\bfemicidio\b|\bconvencion\s+de\s+belem\s+do\s+para\b|\bley\s*26\.?485\b|\babuso\s+sexual\b", re.I),
    "delitos_propiedad": re.compile(r"\brobo\s+agravado\b|\bhurto\b|\bestafa\b|\bdefraudacion\b|\badministracion\s+fraudulenta\b|\bextorsion\b|\busurpacion\b", re.I),
    "homicidio_lesiones": re.compile(r"\bhomicidio\s+(?:simple|agravado|culposo|en\s+ocasion)\b|\blesiones\s+(?:leves|graves|gravisimas|culposas)\b", re.I),
    "penal_tributario_economico": re.compile(r"\bregimen\s+penal\s+tributario\b|\bevasion\s+tributaria\b|\blavado\s+de\s+activos\b|\bcontrabando\b|\bdelitos?\s+economicos?\b", re.I),
}

KNOWN_AUTHORS: list[tuple[str, re.Pattern[str]]] = [
    ("Eugenio Raúl Zaffaroni", re.compile(r"\bzaffaroni\b", re.I)),
    ("Julio B. J. Maier", re.compile(r"\bmaier\b", re.I)),
    ("Alberto M. Binder", re.compile(r"\bbinder\b", re.I)),
    ("Claus Roxin", re.compile(r"\broxin\b", re.I)),
    ("Günther Jakobs", re.compile(r"\bjakobs\b", re.I)),
    ("José I. Cafferata Nores", re.compile(r"\bcafferata\s+nores\b", re.I)),
    ("Edgardo A. Donna", re.compile(r"\bedgardo\s+(?:alberto\s+)?donna\b|\bdonna,\s*edgardo\b", re.I)),
    ("Jorge A. Clariá Olmedo", re.compile(r"\bclaria\s+olmedo\b", re.I)),
    ("Francisco J. D'Albora", re.compile(r"\bd['’]albora\b|\bdalbora\b", re.I)),
    ("Eduardo M. Jauchen", re.compile(r"\bjauchen\b", re.I)),
    ("Maximiliano Rusconi", re.compile(r"\brusconi\b", re.I)),
    ("Marcelo A. Sancinetti", re.compile(r"\bsancinetti\b", re.I)),
    ("Enrique Bacigalupo", re.compile(r"\bbacigalupo\b", re.I)),
    ("Sebastián Soler", re.compile(r"\bsebastian\s+soler\b|\bsoler,\s*sebastian\b", re.I)),
    ("Ricardo C. Núñez", re.compile(r"\bricardo\s+(?:c\.?\s+)?nunez\b|\bnunez,\s*ricardo\b", re.I)),
    ("Carlos Creus", re.compile(r"\bcarlos\s+creus\b|\bcreus,\s*carlos\b", re.I)),
    ("Jorge E. Buompadre", re.compile(r"\bbuompadre\b", re.I)),
    ("Daniel R. Pastor", re.compile(r"\bdaniel\s+(?:r\.?\s+)?pastor\b|\bpastor,\s*daniel\b", re.I)),
    ("Alberto Bovino", re.compile(r"\bbovino\b", re.I)),
    ("Alejandro D. Carrió", re.compile(r"\bcarrio\b", re.I)),
    ("Pedro J. Bertolino", re.compile(r"\bbertolino\b", re.I)),
    ("Roberto A. Falcone", re.compile(r"\bfalcone\b", re.I)),
    ("Héctor Granillo Fernández", re.compile(r"\bgranillo\s+fernandez\b", re.I)),
    ("Gustavo A. Herbel", re.compile(r"\bherbel\b", re.I)),
    ("Maximiliano Hairabedián", re.compile(r"\bhairabedian\b", re.I)),
    ("Javier A. De Luca", re.compile(r"\bde\s+luca\b", re.I)),
    ("Esteban Righi", re.compile(r"\brighi\b", re.I)),
    ("Patricia S. Ziffer", re.compile(r"\bziffer\b", re.I)),
    ("Luigi Ferrajoli", re.compile(r"\bferrajoli\b", re.I)),
    ("Santiago Mir Puig", re.compile(r"\bmir\s+puig\b", re.I)),
    ("Alejandro Slokar", re.compile(r"\bslokar\b", re.I)),
    ("Alejandro Alagia", re.compile(r"\balagia\b", re.I)),
    ("Guillermo R. Navarro", re.compile(r"\bnavarro\s+y\s+daray\b|\bnavarro,\s*guillermo\b", re.I)),
    ("Roberto R. Daray", re.compile(r"\bdaray\b", re.I)),
    ("Lino E. Palacio", re.compile(r"\blino\s+(?:enrique\s+)?palacio\b", re.I)),
    ("Rubén A. Chaia", re.compile(r"\bchaia\b", re.I)),
    ("Leticia Lorenzo", re.compile(r"\bleticia\s+lorenzo\b", re.I)),
    ("Andrés Harfuch", re.compile(r"\bharfuch\b", re.I)),
    ("Nicolás Schiavo", re.compile(r"\bschiavo\b", re.I)),
    ("Marcos Salt", re.compile(r"\bmarcos\s+salt\b", re.I)),
    ("Marcelo Riquert", re.compile(r"\briquert\b", re.I)),
    ("David Baigún", re.compile(r"\bbaigun\b", re.I)),
    ("Carlos Chiara Díaz", re.compile(r"\bchiara\s+diaz\b", re.I)),
    ("Jesús-María Silva Sánchez", re.compile(r"\bsilva\s+sanchez\b", re.I)),
    ("Bernd Schünemann", re.compile(r"\bsch[uü]nemann\b", re.I)),
    ("Hans Welzel", re.compile(r"\bwelzel\b", re.I)),
    ("Eugenio C. Sarrabayrouse", re.compile(r"\bsarrabayrouse\b", re.I)),
    ("Gustavo Bruzzone", re.compile(r"\bbruzzone\b", re.I)),
    ("Ángela E. Ledesma", re.compile(r"\bangela\s+(?:e\.?\s+)?ledesma\b|\bledesma,\s*angela\b", re.I)),
]

LANDMARK_CASES: list[tuple[str, re.Pattern[str]]] = [
    ("CSJN - Casal (Fallos 328:3399)", re.compile(r"\bcasal\b.*(?:328:3399|casacion|doble\s+conforme|recurso)", re.I)),
    ("CSJN - Quiroga (Fallos 327:5863)", re.compile(r"\bquiroga\b.*(?:327:5863|acusatorio|art\.?\s*348)", re.I)),
    ("CSJN - Llerena (Fallos 328:1491)", re.compile(r"\bllerena\b.*(?:328:1491|imparcialidad)", re.I)),
    ("CSJN - Dieser y Fraticelli (Fallos 329:3034)", re.compile(r"\bdieser\b.*\bfraticelli\b|\b329:3034\b", re.I)),
    ("CSJN - Arriola (Fallos 332:1963)", re.compile(r"\barriola\b.*(?:332:1963|estupefacientes|consumo|art\.?\s*19)", re.I)),
    ("CSJN - Daray (Fallos 317:1985)", re.compile(r"\bdaray\b.*(?:317:1985|detencion|exclusion)", re.I)),
    ("CSJN - Fiorentino (Fallos 306:1752)", re.compile(r"\bfiorentino\b.*(?:306:1752|allanamiento|consentimiento)", re.I)),
    ("CSJN - Rayford (Fallos 308:733)", re.compile(r"\brayford\b.*(?:308:733|exclusion|fruto)", re.I)),
    ("CSJN - Montenegro (Fallos 303:1938)", re.compile(r"\bmontenegro\b.*(?:303:1938|apremios|exclusion)", re.I)),
    ("CSJN - Fernández Prieto (Fallos 321:2947)", re.compile(r"\bfernandez\s+prieto\b|\b321:2947\b", re.I)),
    ("CSJN - Tumbeiro (Fallos 325:2485)", re.compile(r"\btumbeiro\b|\b325:2485\b", re.I)),
    ("CSJN - Acosta (Fallos 331:858)", re.compile(r"\bacosta\b.*(?:331:858|probation|suspension\s+del\s+juicio)", re.I)),
    ("CSJN - Góngora (Fallos 336:392)", re.compile(r"\bgongora\b.*(?:336:392|genero|belem|suspension)", re.I)),
    ("CSJN - Gramajo (Fallos 329:3680)", re.compile(r"\bgramajo\b.*(?:329:3680|reclusion|art\.?\s*52)", re.I)),
    ("CSJN - Tarifeño (Fallos 325:2019)", re.compile(r"\btarifeno\b|\b325:2019\b", re.I)),
    ("CSJN - Mostaccio (Fallos 327:120)", re.compile(r"\bmostaccio\b|\b327:120\b", re.I)),
    ("CSJN - Santillán (Fallos 321:2021)", re.compile(r"\bsantillan\b.*(?:321:2021|querellante|acusacion)", re.I)),
    ("CSJN - Loyo Fraire (Fallos 337:194)", re.compile(r"\bloyo\s+fraire\b|\b337:194\b", re.I)),
    ("CFCP Plenario N° 13 - Díaz Bessone", re.compile(r"\bdiaz\s+bessone\b|\bplenario\s*(?:n[°º]?\s*)?13\b", re.I)),
    ("CSJN - Merlini (Fallos 336:292)", re.compile(r"\bmerlini\b.*(?:336:292|prision\s+preventiva|excarcelacion)", re.I)),
    ("CSJN - Amodio (Fallos 330:2658)", re.compile(r"\bamodio\b|\b330:2658\b", re.I)),
    ("CSJN - Mattei (Fallos 272:188)", re.compile(r"\bmattei\b.*(?:272:188|plazo\s+razonable|progresividad)", re.I)),
    ("CSJN - Mozzatti (Fallos 300:1102)", re.compile(r"\bmozzatti\b|\b300:1102\b", re.I)),
    ("CSJN - Kipperband (Fallos 322:360)", re.compile(r"\bkipperband\b|\b322:360\b", re.I)),
    ("CSJN - Verbitsky (Fallos 328:1146)", re.compile(r"\bverbitsky\b|\b328:1146\b", re.I)),
    ("CSJN - Di Nunzio (Fallos 328:1108)", re.compile(r"\bdi\s+nunzio\b|\b328:1108\b", re.I)),
    ("CSJN - Giroldi (Fallos 318:514)", re.compile(r"\bgiroldi\b|\b318:514\b", re.I)),
    ("CSJN - Benítez (Fallos 329:5556)", re.compile(r"\bbenitez\b.*(?:329:5556|controlar|testigo|lectura)", re.I)),
    ("CSJN - Canales (Fallos 342:697)", re.compile(r"\bcanales\b.*(?:342:697|jurados)", re.I)),
    ("CSJN - Price (Fallos 344:1952)", re.compile(r"\bprice\b.*(?:344:1952|plazo\s+razonable|prescripcion)", re.I)),
    ("CSJN - Farina (Fallos 342:2344)", re.compile(r"\bfarina\b.*(?:342:2344|prescripcion|secuela)", re.I)),
    ("CSJN - Duarte (Fallos 337:901)", re.compile(r"\bduarte\b.*(?:337:901|casacion\s+horizontal|doble\s+conforme)", re.I)),
    ("Corte IDH - Herrera Ulloa", re.compile(r"\bherrera\s+ulloa\b", re.I)),
    ("Corte IDH - Mohamed vs. Argentina", re.compile(r"\bmohamed\b.*(?:argentina|corte\s+idh|doble\s+conforme)", re.I)),
    ("Corte IDH - Bayarri vs. Argentina", re.compile(r"\bbayarri\b", re.I)),
    ("Corte IDH - Bulacio vs. Argentina", re.compile(r"\bbulacio\b", re.I)),
    ("Corte IDH - Fernández Prieto y Tumbeiro vs. Argentina", re.compile(r"\bfernandez\s+prieto\s+y\s+tumbeiro\b", re.I)),
]

ARTICLE_REGEX = re.compile(
    r"\barts?\.?\s*(\d+(?:\s*(?:bis|ter|quater))?(?:\s*(?:inc\.?|ap\.?)\s*[a-z0-9]+)?)\s*(?:del\s+|de\s+la\s+)?(cp\b|cppn\b|cppf\b|cppba\b|cppcaba\b|cn\b|cadh\b|pidcp\b|ley\s*23\.?737|ley\s*24\.?660|ley\s*12\.?256|ley\s*11\.?922|ley\s*2\.?303|ley\s*27\.?063|ley\s*48)",
    re.I,
)

FALLOS_CSJN_REGEX = re.compile(r"\bFallos[:\s]+(\d{2,3}:\d{1,4})\b", re.I)

PENAL_RELEVANCE_REGEX = re.compile(
    r"\b(penal|procesal\s+penal|delito|imputad|fiscalia|querell|casacion|garantias|prision\s+preventiva|excarcelacion|indagatoria|sobreseimiento|nulidad|allanamiento|requisa|probation|juicio\s+oral|juicio\s+por\s+jurados|habeas\s+corpus|prescripcion|codigo\s+penal|cppn|cppf|cppba|cppcaba|zaffaroni|maier|binder|roxin|cafferata|jauchen|estupefacientes|homicidio|hurto|robo|estafa|ejecucion\s+penal|constitucional|derechos\s+humanos|csjn|fallos|tribunal|juzgado|escrito|recurso|apelacion|camara|pericia|criminalistica|medicina\s+legal|prueba\s+digital|cibercrimen)\b",
    re.I,
)


def infer_category(
    file_path: str,
    folder_default: str,
    norm_text_sample: str,
) -> str:
    lp = normalize_for_match(file_path)

    if any(k in lp for k in ("modelo", "escritos\\penal", "escritos/penal", "plantilla")):
        return "modelo_escrito"
    if any(k in lp for k in ("jurisprudencia", "fallo", "plenario", "sentencia", "sumario")):
        return "jurisprudencia"
    if any(k in lp for k in ("legislacion", "codigo", "ley_", "ley ", "decreto", "acordada")):
        return "legislacion"
    if any(k in lp for k in ("pericia", "medicina legal", "forense", "autopsia", "balistica")):
        return "pericia_forense"

    # Content-based refinement
    head = norm_text_sample[:4500]
    if re.search(r"\bsr\.?\s*juez\b|\bexcma\.?\s*camara\b|\bsra\.?\s*jueza\b|\bagente\s+fiscal\b|\bpor\s+derecho\s+propio\b|\bconstituye\s+domicilio\b|\bpetitorio\b", head):
        if folder_default == "caso_real" or "estudio\\penal" in lp:
            return "caso_real"
        return "modelo_escrito"

    if re.search(r"\bv\s*i\s*s\s*t\s*o\s*s\s*:\s*|\by\s+c\s*o\s*n\s*s\s*i\s*d\s*e\s*r\s*a\s*n\s*d\s*o\b|\bautos\s+y\s+vistos\b|\bresuelve:\b", head):
        return "jurisprudencia"

    if re.search(r"\bel\s+senado\s+y\s+camara\s+de\s+diputados\b|\bsancionan\s+con\s+fuerza\s+de\s+ley\b|\blibro\s+primero\b.*\btitulo\s+i\b", head):
        return "legislacion"

    if folder_default and folder_default != "auto":
        return folder_default

    if re.search(r"\bindice\b|\bcapitulo\b|\bprologo\b|\beditorial\b|\bisbn\b", head):
        return "doctrina"
    return "doctrina"


def clean_title_from_filename(file_name: str) -> str:
    stem = Path(file_name).stem
    stem = re.sub(r"[_\-]+", " ", stem)
    stem = re.sub(r"\s+", " ", stem).strip()
    return stem[:220] if stem else file_name


def is_penal_or_legal_relevant(file_path: str, text_sample: str) -> bool:
    combined = normalize_for_match(file_path + "\n" + text_sample[:8000])
    matches = PENAL_RELEVANCE_REGEX.findall(combined)
    return len(matches) >= 2


def extract_legal_entities(
    full_text: str,
    file_path: str,
    folder_default_category: str = "doctrina",
) -> dict[str, Any]:
    """Analiza el texto completo (todas las páginas) y extrae taxonomía y citas."""
    norm_path = normalize_for_match(file_path)
    # For very large treatises (e.g. 1000+ pages), analyze full text in normalized form
    norm_text = normalize_for_match(full_text)
    combined_for_meta = norm_path + "\n" + norm_text

    category = infer_category(file_path, folder_default_category, norm_text[:6000])

    # Jurisdictions
    jurisdictions: list[str] = []
    for jur, patterns in JURISDICTION_PATTERNS.items():
        hits = 0
        for pat in patterns:
            hits += len(pat.findall(combined_for_meta))
            if hits >= 2:
                break
        if hits >= 1:
            jurisdictions.append(jur)
    if not jurisdictions:
        jurisdictions.append("TRANSVERSAL")

    # Procedural & substantive institutes
    institutes: list[str] = []
    for inst, pat in INSTITUTE_PATTERNS.items():
        if pat.search(combined_for_meta):
            institutes.append(inst)

    # Authors (prioritize path/filename + first 12,000 chars + frequent mentions across book)
    authors: list[str] = []
    head_and_path = norm_path + "\n" + norm_text[:15000]
    for author_name, pat in KNOWN_AUTHORS:
        if pat.search(head_and_path):
            authors.append(author_name)
        elif len(pat.findall(norm_text)) >= 5:
            authors.append(author_name)

    # Articles cited (counted across entire document)
    art_counter: Counter[str] = Counter()
    for m in ARTICLE_REGEX.finditer(norm_text):
        art_num = re.sub(r"\s+", " ", m.group(1).strip())
        code = re.sub(r"\s+", " ", m.group(2).strip().upper())
        key = f"Art. {art_num} {code}"
        art_counter[key] += 1

    # Landmark cases + Fallos CSJN
    case_counter: Counter[str] = Counter()
    for label, pat in LANDMARK_CASES:
        cnt = len(pat.findall(norm_text))
        if cnt > 0:
            case_counter[label] += cnt
    for m in FALLOS_CSJN_REGEX.finditer(full_text):
        case_counter[f"CSJN Fallos {m.group(1)}"] += 1

    top_articles = [k for k, _ in art_counter.most_common(60)]
    top_cases = [k for k, _ in case_counter.most_common(60)]

    return {
        "category": category,
        "jurisdictions": jurisdictions,
        "institutes": institutes,
        "authors": authors[:15],
        "articles_cited": top_articles,
        "cases_cited": top_cases,
        "article_counts": dict(art_counter.most_common(60)),
        "case_counts": dict(case_counter.most_common(60)),
    }
