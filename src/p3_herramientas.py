# SECCIÓN 3 · AGENTE EN FUNCIONAMIENTO (25 pts)  ·  archivo: p3_herramientas.py
# Herramientas del agente: 8 en total (1 propia con lógica de dominio), 2 servicios externos
# (INEGI por API REST y un servidor MCP en línea) y manejo de errores de ambos.
# El modelo LEE el docstring de cada herramienta para decidir cuál usar.
import json
import math
import re
import urllib.parse

from langchain_core.tools import tool

import campo                                     # datos sintéticos de la oficina (proyectos, clientes, bitácora)
from motor import buscar_en_mcp, llamar_api

# ══ Acceso al acervo de la Red Geodésica Nacional Pasiva (INEGI) ═══════════════════════════════════════
INEGI_URL = "https://gaia.inegi.org.mx/app/geo2/wsrgnp/webresources/getmarcasgeo_v2/"
_CACHE = {}                                      # (estado, municipio) → lista de bancos; evita repetir la descarga


def _claves_validas(cve_estado, cve_municipio):
    """Estado: 2 dígitos entre 01 y 32. Municipio: 3 dígitos. Devuelve (ok, mensaje)."""
    if not isinstance(cve_estado, str) or not re.fullmatch(r"\d{2}", cve_estado.strip()) \
            or not (1 <= int(cve_estado) <= 32):
        return False, "cve_estado inválida: son 2 dígitos entre 01 y 32 (por ejemplo 05 para Coahuila)"
    if not isinstance(cve_municipio, str) or not re.fullmatch(r"\d{3}", cve_municipio.strip()):
        return False, "cve_municipio inválida: son 3 dígitos (por ejemplo 035 para Torreón)"
    return True, ""


def _bancos_verticales(cve_estado, cve_municipio):
    """Descarga (o toma del caché) los bancos de nivel de un municipio. Devuelve (lista, error)."""
    llave = (cve_estado, cve_municipio)
    if llave in _CACHE:
        return _CACHE[llave], None
    # El servicio recibe un JSON dentro de la ruta. Un parámetro vacío rompe la consulta en silencio: no se mandan.
    consulta = {"tipo": "t1:0,t2:1,t3:0", "cveEdo": cve_estado, "cveMpo": cve_municipio, "start": 0, "rows": 3000}
    url = INEGI_URL + urllib.parse.quote(json.dumps(consulta, separators=(",", ":")))
    r = llamar_api(url, timeout=20, intentos=3)                  # tiempo límite + reintentos (los pone el motor)
    if not r["ok"]:
        return None, f"INEGI no está disponible ahora ({r['error']}). No inventes bancos ni cotas."
    datos = r["datos"].get("datos") if isinstance(r["datos"], dict) else None
    if not datos:
        return None, (f"INEGI no devolvió bancos para estado {cve_estado}, municipio {cve_municipio}: "
                      "la clave no existe o el municipio no tiene bancos de nivel.")
    bancos = []
    for d in datos:
        try:
            lat, lon = float(d["latitud"]), float(d["longitud"])
        except (KeyError, TypeError, ValueError):
            continue                                              # registro sin coordenadas: no sirve para ubicarlo
        try:
            navd88 = float(d.get("alt_ort_navd88") or 0)
        except ValueError:
            navd88 = 0.0
        bancos.append({"denominacion": d.get("denominacion", "?"), "latitud": lat, "longitud": lon,
                       # OJO: INEGI escribe "0.0" cuando el banco NO tiene cota NAVD88; no significa cota cero
                       "cota_navd88_m": navd88 if navd88 > 0 else None,
                       "subsidencia": d.get("subsidencia") == "S", "clase": d.get("clase", "")})
    _CACHE[llave] = bancos
    return bancos, None


def _distancia_km(lat1, lon1, lat2, lon2):
    """Distancia sobre la esfera (haversine); suficiente para ordenar bancos a pocos kilómetros."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


# ══ A) SERVICIO EXTERNO 1 · API REST de INEGI (no pide llave) ══════════════════════════════════════════
@tool
def consultar_bancos_inegi(cve_estado: str, cve_municipio: str) -> dict:
    """Consulta en INEGI (Red Geodésica Nacional Pasiva) los bancos de nivel de UN municipio y devuelve el
    resumen: cuántos hay, cuántos marca INEGI con subsidencia y cuántos no tienen cota NAVD88.
    Recibe las claves INEGI como texto: estado de 2 dígitos ("05") y municipio de 3 dígitos ("035").
    Úsala cuando pregunten cuántos bancos hay en un municipio o en qué condición están."""
    ok, msg = _claves_validas(cve_estado, cve_municipio)
    if not ok:
        return {"error": msg}
    bancos, error = _bancos_verticales(cve_estado.strip(), cve_municipio.strip())
    if error:
        return {"error": error}
    return {"cve_estado": cve_estado.strip(), "cve_municipio": cve_municipio.strip(), "total_bancos": len(bancos),
            "con_subsidencia": sum(b["subsidencia"] for b in bancos),
            "sin_cota_navd88": sum(b["cota_navd88_m"] is None for b in bancos),
            "ejemplos": [b["denominacion"] for b in bancos[:5]],
            "fuente": "INEGI, Red Geodésica Nacional Pasiva (servicio web del acervo)"}


# ══ B) HERRAMIENTA PROPIA · la lógica del oficio: qué banco sirve para amarrar ═════════════════════════
@tool
def seleccionar_bancos_cercanos(cve_estado: str, cve_municipio: str, latitud: float, longitud: float,
                                radio_km: float = 5.0) -> dict:
    """Selecciona los bancos de nivel de INEGI que quedan a menos de `radio_km` del sitio de un proyecto y
    califica cada uno como «apto», «con reserva» (INEGI marca subsidencia) o «descartar» (sin cota NAVD88).
    Recibe las claves INEGI del municipio y la latitud y longitud del sitio en grados decimales (longitud negativa
    en México). Úsala cuando pidan qué bancos ocupar o amarrar para un proyecto; los datos salen de leer_proyecto."""
    # 1) VALIDACIÓN: nunca se confía en lo que manda el modelo
    ok, msg = _claves_validas(cve_estado, cve_municipio)
    if not ok:
        return {"error": msg}
    try:
        lat, lon, radio = float(latitud), float(longitud), float(radio_km)
    except (TypeError, ValueError):
        return {"error": "latitud, longitud y radio_km deben ser números"}
    if any(math.isnan(v) or math.isinf(v) for v in (lat, lon, radio)):
        return {"error": "latitud, longitud y radio_km deben ser números finitos"}
    if not (14.0 <= lat <= 33.0) or not (-119.0 <= lon <= -86.0):
        return {"error": "coordenada fuera de México: latitud entre 14 y 33, longitud entre -119 y -86 (negativa)"}
    if not (0.1 <= radio <= 50.0):
        return {"error": "radio_km inválido: entre 0.1 y 50 km"}
    # 2) DATOS: el mismo acervo de INEGI que usa consultar_bancos_inegi
    bancos, error = _bancos_verticales(cve_estado.strip(), cve_municipio.strip())
    if error:
        return {"error": error}
    # 3) LÓGICA PROPIA: distancia al sitio y aptitud de cada banco
    cercanos = []
    for b in bancos:
        d = _distancia_km(lat, lon, b["latitud"], b["longitud"])
        if d > radio:
            continue
        if b["cota_navd88_m"] is None:
            aptitud = "descartar: INEGI no publica cota NAVD88 para este banco"
        elif b["subsidencia"]:
            aptitud = "con reserva: INEGI marca subsidencia; la cota publicada puede ya no corresponder al terreno"
        else:
            aptitud = "apto"
        cercanos.append({"denominacion": b["denominacion"], "distancia_km": round(d, 2),
                         "cota_navd88_m": b["cota_navd88_m"], "aptitud": aptitud})
    cercanos.sort(key=lambda x: x["distancia_km"])
    return {"sitio": {"latitud": lat, "longitud": lon}, "radio_km": radio, "bancos_en_el_radio": len(cercanos),
            "aptos": sum(c["aptitud"] == "apto" for c in cercanos),
            "con_reserva": sum(c["aptitud"].startswith("con reserva") for c in cercanos),
            "descartados": sum(c["aptitud"].startswith("descartar") for c in cercanos),
            "bancos": cercanos[:8],                               # los 8 más cercanos: el modelo no necesita más
            "aviso": "Las coordenadas de un banco solo vertical están redondeadas (≈3 m): sirven para ubicarlo, no para medir."}


# ══ C) SERVICIO EXTERNO 2 · un servidor MCP EN LÍNEA ═══════════════════════════════════════════════════
# Configuración del cliente MCP. DeepWiki publica por MCP la documentación de repositorios de GitHub;
# aquí se consulta el de PROJ, la librería de referencia para sistemas de coordenadas y mallas de geoide.
MCP_SERVIDORES = {"referencia_geodesica": {"transport": "streamable_http", "url": "https://mcp.deepwiki.com/mcp"}}
MCP_HERRAMIENTA = "ask_wiki_question"
MCP_REPOSITORIO = "OSGeo/PROJ"


@tool
def consultar_referencia_geodesica(pregunta: str) -> dict:
    """Consulta la documentación técnica de PROJ (servidor MCP en línea) para explicar un concepto geodésico:
    alturas elipsoidal y ortométrica, geoide, datums verticales o transformaciones de coordenadas.
    Úsala cuando pidan explicar o citar un concepto; NO sirve para buscar bancos ni cotas."""
    if not isinstance(pregunta, str) or not (5 <= len(pregunta.strip()) <= 300):
        return {"error": "pregunta inválida: texto de 5 a 300 caracteres"}
    r = buscar_en_mcp(MCP_SERVIDORES, MCP_HERRAMIENTA, pregunta.strip(), timeout=60,
                      extra={"repoName": MCP_REPOSITORIO})        # tiempo límite + reintentos
    if not r["ok"]:
        return {"error": f"El servidor de referencia no respondió ({r['error']}). No inventes la explicación ni enlaces."}
    return {"fuente": f"{MCP_SERVIDORES['referencia_geodesica']['url']} · repositorio {MCP_REPOSITORIO}",
            "texto": r["texto"][:1500]}                           # se recorta: el servidor puede devolver miles de caracteres


# ══ D) REGISTRO: qué herramientas existen, su nivel de riesgo, su tipo y sus servicios ══════════════════
HERRAMIENTAS = campo.HERRAMIENTAS_CAMPO + [consultar_bancos_inegi, seleccionar_bancos_cercanos, consultar_referencia_geodesica]

# Nivel de riesgo: 1 solo lee · 2 cambia algo acotado · 3 efecto externo o irreversible (pide aprobación humana)
TIER = {**campo.TIER_CAMPO, "consultar_bancos_inegi": 1, "seleccionar_bancos_cercanos": 1, "consultar_referencia_geodesica": 1}

# Tipo de cada herramienta: «propia», «librería», «API» o «MCP»
TIPO = {**{n: "librería" for n in campo.TIER_CAMPO},
        "consultar_bancos_inegi": "API", "seleccionar_bancos_cercanos": "propia", "consultar_referencia_geodesica": "MCP"}

# Servicios externos que usa el agente
SERVICIOS = [
    {"nombre": "INEGI · Red Geodésica Nacional Pasiva (API REST)", "tipo": "API", "url": INEGI_URL + "<consulta JSON>",
     "para": "Traer los bancos de nivel oficiales de un municipio, con su cota NAVD88 y la marca de subsidencia."},
    {"nombre": "DeepWiki · documentación de PROJ (servidor MCP)", "tipo": "MCP", "url": MCP_SERVIDORES["referencia_geodesica"]["url"],
     "para": "Explicar conceptos geodésicos citando la documentación de PROJ."},
]

# ── Entradas MALFORMADAS para probar las validaciones: {herramienta: [args, args, ...]}
ENTRADAS_MALAS = {
    "leer_proyecto": [{"proyecto_id": ""}, {"proyecto_id": None}, {"proyecto_id": 12345},
                      {"proyecto_id": "P-1; DROP TABLE proyectos"}, {"proyecto_id": "x" * 5000}],
    "consultar_bancos_inegi": [{"cve_estado": "", "cve_municipio": ""}, {"cve_estado": "99", "cve_municipio": "035"},
                               {"cve_estado": "05", "cve_municipio": "../../admin"}, {"cve_estado": "Coahuila", "cve_municipio": "Torreón"}],
    "seleccionar_bancos_cercanos": [{"cve_estado": "05", "cve_municipio": "035", "latitud": 0, "longitud": 0},
                                    {"cve_estado": "05", "cve_municipio": "035", "latitud": 25.54, "longitud": 103.35},
                                    {"cve_estado": "05", "cve_municipio": "035", "latitud": 25.54, "longitud": -103.35, "radio_km": 9999},
                                    {"cve_estado": "5", "cve_municipio": "35", "latitud": 25.54, "longitud": -103.35}],
    "consultar_referencia_geodesica": [{"pregunta": ""}, {"pregunta": "x" * 1000}],
    "registrar_en_bitacora": [{"proyecto_id": "P-999", "bancos": "V-1", "nota": "prueba"},
                              {"proyecto_id": "P-101", "bancos": "", "nota": "prueba"}],
    "enviar_correo": [{"destinatario": "no-es-un-correo", "asunto": "hola", "cuerpo": "hola"}],
}
