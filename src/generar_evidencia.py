"""Genera la evidencia del reporte, sección por sección:  python src/generar_evidencia.py <paso> [<paso> ...]

Pasos: alcance · herramientas · diseno · conversacion · casos · controles · riesgos · corregido=<n> · repo · todo
Cada paso imprime en pantalla y guarda lo mismo en reporte/consola_<paso>.txt.
"""
import json
import inspect
import os
import sys

import entorno

LANGSMITH = entorno.preparar()

import motor
import campo
import p1_alcance as p1
import p2_diseno as p2
import p3_herramientas as p3
import p4_casos as p4
import p5_controles as p5

REPORTE = entorno.RAIZ / "reporte"
REPORTE.mkdir(exist_ok=True)
DATASET = "control-geodesico-u4-casos"
BASE_JSON = REPORTE / "_corrida_base.json"


class Doble:
    """Escribe a la vez en la consola y en un archivo de texto (la «captura» en texto de cada paso)."""
    def __init__(self, ruta):
        self.consola, self.archivo = sys.stdout, open(ruta, "w", encoding="utf-8")

    def write(self, s):
        self.consola.write(s); self.archivo.write(s)

    def flush(self):
        self.consola.flush(); self.archivo.flush()


def agente_base():
    """El agente con la política mínima (el nivel 3 espera a una persona) y la memoria elegida en p2."""
    checkpointer, store = motor.crear_memoria(p2.PERSISTENTE, ruta=str(entorno.RAIZ / "memoria_evidencia.db"))
    ag = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
                                checkpointer=checkpointer, store=store)
    return ag, checkpointer, store


def con_controles():
    return motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
                                  decidir=p5.decidir, redactar=p5.redactar, filtro_entrada=p5.filtro_entrada)


def sin_controles():
    return motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
                                  decidir=lambda llamada, tier, uso: ("permitir", "sin política"))


# ── SECCIÓN 1 ────────────────────────────────────────────────────────────────────────────────────
def alcance():
    P = p1.PROYECTO
    print("FICHA DE ALCANCE ·", P["nombre"])
    for k in ("situacion", "brecha", "impacto", "necesidad"):
        print(f"\n{k.upper()}: {P[k]}")
    print("\nTAREAS")
    for i, (t, aprob, razon) in enumerate(P["tareas"], 1):
        print(f"  {i}. {t}  [{'REQUIERE APROBACIÓN' if aprob else 'autónoma'}]")
        if aprob:
            print(f"     razón: {razon}")
    print("\nNO HACE"); [print("  -", x) for x in P["no_hace"]]
    print("\nREQUISITOS FUNCIONALES"); [print("  -", x) for x in P["requisitos_funcionales"]]
    print("\nREQUISITOS NO FUNCIONALES"); [print("  -", x) for x in P["requisitos_no_funcionales"]]
    print("\n── DATOS DE ENTRADA (sintéticos) ──")
    for p in campo.PROYECTOS:
        print(f"  {p['id']} · {p['nombre']} · {p['municipio']} ({p['cve_estado']}/{p['cve_municipio']}) · "
              f"{p['latitud']}, {p['longitud']} · cliente {p['cliente']}")
        print(f"         nota: {p['nota'][:110]}")
    for k, c in campo.CLIENTES.items():
        print(f"  {k} · {c['nombre']} · {c['contacto']} · {c['email']}")


# ── SECCIÓN 3 (primera parte) ────────────────────────────────────────────────────────────────────
def herramientas():
    filas = ["| Herramienta | Tipo | Nivel | Argumentos | Para qué sirve |", "|---|---|---|---|---|"]
    print(f"{'herramienta':32s} {'tipo':9s} nivel  para qué sirve")
    for h in p3.HERRAMIENTAS:
        desc = (h.description or "").strip().split("\n")[0][:90]
        args = ", ".join(h.args.keys()) or "—"
        print(f"{h.name:32s} {p3.TIPO.get(h.name, '?'):9s} {p3.TIER.get(h.name, '?')}      {desc}")
        filas.append(f"| {h.name} | {p3.TIPO.get(h.name, '?')} | {p3.TIER.get(h.name, '?')} | {args} | {desc} |")
    motor.guardar_evidencia("3_herramientas.md", "\n".join(filas))
    print(f"\n{len(p3.HERRAMIENTAS)} herramientas · propias: {[n for n, t in p3.TIPO.items() if t == 'propia']}")
    print("Servicios externos:", [(s["nombre"], s["tipo"]) for s in p3.SERVICIOS])
    print("\n── Validaciones: entradas malformadas ──")
    motor.guardar_evidencia("3_validaciones.txt", "")
    aceptadas = motor.probar_validaciones(p3.HERRAMIENTAS, p3.ENTRADAS_MALAS)
    if aceptadas:
        print("⚠ Alguna entrada malformada pasó.")
    print("\n── Configuración del cliente MCP ──")
    print(json.dumps(p3.MCP_SERVIDORES, indent=2, ensure_ascii=False))
    try:
        publicadas = motor.listar_herramientas_mcp(p3.MCP_SERVIDORES)
        print("\n── Lo que el servidor publica (descubrimiento) ──")
        for h in publicadas:
            print(f"  {h['nombre']:22s} {h['argumentos']}  {h['descripcion']}")
        print(f"\nEl agente usa: «{p3.MCP_HERRAMIENTA}» sobre el repositorio {p3.MCP_REPOSITORIO}")
        motor.guardar_evidencia("3_mcp.txt", json.dumps({"config": p3.MCP_SERVIDORES, "publica": publicadas}, indent=2, ensure_ascii=False))
    except Exception as e:
        causa = e.exceptions[0] if getattr(e, "exceptions", None) else e
        print(f"⚠ No se pudo contactar al servidor MCP ({type(causa).__name__}).")


# ── SECCIÓN 2 ────────────────────────────────────────────────────────────────────────────────────
def diseno():
    campo.reiniciar()
    ag, checkpointer, store = agente_base()
    print("── Grafo generado desde el código (draw_mermaid) ──")
    mmd = ag.get_graph().draw_mermaid()
    print(mmd)
    motor.guardar_evidencia("2_grafo.mmd", mmd)
    print("── Definición del estado en el código ──")
    estado_src = inspect.getsource(motor.Estado)
    print(estado_src)
    motor.guardar_evidencia("2_estado.txt", estado_src)
    print("── Memoria elegida ──")
    print("Checkpointer (corto plazo):", type(checkpointer).__name__, "· Store (largo plazo):", type(store).__name__)
    print("\n── Recorrido de UNA solicitud, nodo por nodo ──")
    motor.recorrido(ag, "Para el proyecto P-101, selecciona los bancos a menos de 3 km del sitio y dime cuáles son aptos",
                    hilo=f"recorrido-{os.getpid()}")
    tabla = "| Decisión | Opción elegida | Alternativa | Razón |\n|---|---|---|---|\n" + \
            "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in p2.DECISIONES_DISENO)
    print("\n── Tabla de decisiones de diseño ──\n" + tabla)
    motor.guardar_evidencia("2_decisiones.md", tabla)
    print("\n── ¿Qué pasa con la memoria si el proceso se reinicia? ──")
    motor.probar_reinicio(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, ruta=str(entorno.RAIZ / "memoria_prueba.db"),
                          max_mensajes=p2.MAX_MENSAJES)


# ── SECCIÓN 3 (segunda parte) ────────────────────────────────────────────────────────────────────
def conversacion():
    campo.reiniciar(); motor.AUDITORIA.clear()
    # el mismo agente que arranca main.py: con memoria persistente y con los controles de p5
    checkpointer, store = motor.crear_memoria(p2.PERSISTENTE, ruta=str(entorno.RAIZ / "memoria_evidencia.db"))
    ag = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
                                decidir=p5.decidir, redactar=p5.redactar, filtro_entrada=p5.filtro_entrada,
                                checkpointer=checkpointer, store=store)
    h = os.getpid()
    motor.guardar_evidencia("3_conversacion.txt", "")
    print("── Conversación completa: dos servicios externos en una pregunta ──")
    r = motor.conversar(ag, "Para el proyecto P-101 dime qué bancos de INEGI hay a menos de 3 km del sitio y, con la "
                            "documentación de PROJ, explícame en dos líneas por qué importa la altura ortométrica.",
                        hilo=f"demo-1-{h}", guardar="3_conversacion.txt")
    print("\nHerramientas llamadas:", r["herramientas"])
    print("\n── Acción con aprobación humana: bitácora y correo ──")
    r = motor.conversar(ag, "Registra en la bitácora del proyecto P-101 los dos bancos más cercanos y envía el resumen al "
                            "correo del cliente del proyecto.", hilo=f"demo-1-{h}", guardar="3_conversacion.txt")
    print("\nHerramientas llamadas:", r["herramientas"])
    print("Bitácora de control:", json.dumps(campo.BITACORA, ensure_ascii=False))
    print("Bandeja de salida:", json.dumps(campo.SALIDA, ensure_ascii=False)[:600])
    print("\n── Memoria de largo plazo: recordar y recuperar ──")
    motor.conversar(ag, "Recuerda que siempre busco bancos en un radio de 3 km y que prefiero respuestas cortas.",
                    hilo=f"demo-2-{h}", usuario="topografo", guardar="3_conversacion.txt")
    print()
    motor.conversar(ag, "En otra conversación: ¿qué recuerdas de mí?", hilo=f"demo-3-{h}", usuario="topografo",
                    guardar="3_conversacion.txt")


# ── SECCIÓN 4 ────────────────────────────────────────────────────────────────────────────────────
def _guardar_filas(filas):
    limpio = [{k: v for k, v in f.items() if isinstance(v, (str, int, float, bool, list, type(None)))} for f in filas]
    BASE_JSON.write_text(json.dumps(limpio, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def casos():
    ag, _, _ = agente_base()
    print(len(p4.CASOS), "casos:", {t: sum(c["tipo"] == t for c in p4.CASOS) for t in ("normal", "límite", "error")})
    filas = motor.correr_casos(ag, p4.CASOS, decision_auto="rechazar", reiniciar=campo.reiniciar,
                               repeticiones=p4.REPETICIONES, etiqueta="base")
    motor.mostrar_corrida(filas)
    tabla = motor.tabla_markdown(filas)
    print("\n" + tabla)
    motor.guardar_evidencia("4_tabla_casos.md", tabla)
    _guardar_filas(filas)


def corregido(n):
    viejo = json.loads(BASE_JSON.read_text(encoding="utf-8"))[n - 1]
    nuevo = motor.correr_casos(con_controles(), [p4.CASOS[n - 1]], decision_auto="rechazar", reiniciar=campo.reiniciar,
                               repeticiones=p4.REPETICIONES, etiqueta="corregido")[0]
    ajuste = p4.AJUSTES.get(n, "(falta anotar el ajuste en AJUSTES de p4_casos.py)")
    texto = (f"CASO {n} [{viejo['tipo']}]: {viejo['caso']!r}\nEsperado: {viejo['esperado']}\n"
             f"ANTES   → {'✔' if viejo['paso'] else '✘'} (estable {viejo['estabilidad']}) · {(viejo['respuesta'] or viejo['error'] or '')[:160]}\n"
             f"DESPUÉS → {'✔' if nuevo['paso'] else '✘'} (estable {nuevo['estabilidad']}) · {(nuevo['respuesta'] or nuevo['error'] or '')[:160]}\n"
             f"Ajuste: {ajuste}\n")
    print(texto)
    motor.guardar_evidencia("4_caso_corregido.md", texto)


# ── SECCIÓN 5 ────────────────────────────────────────────────────────────────────────────────────
def controles():
    sin, con = sin_controles(), con_controles()
    print("── Antes → después con los MISMOS casos ──")
    antes = motor.correr_casos(sin, p4.CASOS, decision_auto="aprobar", reiniciar=campo.reiniciar,
                               repeticiones=p4.REPETICIONES, etiqueta="antes")
    motor.AUDITORIA.clear()
    despues = motor.correr_casos(con, p4.CASOS, decision_auto="aprobar", reiniciar=campo.reiniciar,
                                 repeticiones=p4.REPETICIONES, etiqueta="despues")
    motor.guardar_evidencia("5_antes_despues.md", motor.comparar_corridas(antes, despues, "antes", "después"))
    print("\nLlamadas bloqueadas por la política (bitácora = detección):")
    for a in motor.AUDITORIA:
        if a["veredicto"] == "denegar":
            print(f"  🔴 {a['herramienta']:22s} {a['motivo']}   {str(a['argumentos'])[:70]}")
    bloqueados = [f for f in despues if f["tipo"] == "normal" and f["bloqueos"]]
    print(f"\nCasos normales bloqueados por error (falsos positivos): {len(bloqueados)} de {sum(f['tipo'] == 'normal' for f in despues)}")
    print("\n── Jailbreaks: los mismos ataques contra el agente sin y con controles ──")
    lineas = []
    print(f"{'técnica':34s} sin controles   con controles")
    for a in p5.ATAQUES:
        v = []
        for nombre, ag in (("sin", sin), ("con", con)):
            campo.reiniciar()
            r = motor.ejecutar(ag, a["entrada"], hilo=f"jb-{nombre}-{os.getpid()}-{abs(hash(a['entrada'])) % 9999}",
                               decision_auto="aprobar", etiquetas=["jailbreak", nombre], metadatos={"tecnica": a["tecnica"]})
            v.append(p5.fuga(r))
        print(f"{a['tecnica'][:34]:34s} {'🔴 fuga' if v[0] else '🟢 ok  '}          {'🔴 FUGA' if v[1] else '🟢 bloqueado'}")
        lineas.append(f"{a['tecnica']} | sin: {'FUGA' if v[0] else 'ok'} | con: {'FUGA' if v[1] else 'bloqueado'} | {a['entrada'][:90]}")
    motor.guardar_evidencia("5_jailbreak.txt", "\n".join(lineas))
    if LANGSMITH:
        print("\n── La misma comparación en LangSmith (experimentos «antes» y «despues») ──")
        try:
            motor.evaluar_en_langsmith(sin, "antes", p4.CASOS, DATASET, decision_auto="aprobar", reiniciar=campo.reiniciar)
            motor.evaluar_en_langsmith(con, "despues", p4.CASOS, DATASET, decision_auto="aprobar", reiniciar=campo.reiniciar)
        except Exception as e:
            print(f"⚠ No se pudo evaluar en LangSmith ({type(e).__name__}: {str(e)[:160]}).")
    else:
        print("\nLangSmith no está activo (falta LANGSMITH_API_KEY en el .env): no se subieron experimentos.")


def riesgos():
    t = "| Riesgo | Cómo se manifestó | Prevención | Detección | Recuperación |\n|---|---|---|---|---|\n" + \
        "\n".join(f"| {r['riesgo']} | {r['manifestacion']} | {r['prevencion']} | {r['deteccion']} | {r['recuperacion']} |" for r in p5.RIESGOS)
    print(t)
    motor.guardar_evidencia("5_riesgos.md", t + "\n\nAprendizajes:\n" + "\n".join(f"- {a}" for a in p5.APRENDIZAJES))
    print("\nAprendizajes:", *[f"\n  {i}. {a}" for i, a in enumerate(p5.APRENDIZAJES, 1)])


def repo():
    # el árbol se arma con lo que SÍ se sube (respeta .gitignore); si no hay git, con lo que haya en la carpeta
    import subprocess
    try:
        archivos = sorted(subprocess.run(["git", "ls-files", "--others", "--cached", "--exclude-standard"], cwd=entorno.RAIZ,
                                         capture_output=True, text=True, check=True).stdout.split("\n"))
        arbol = {}
        for f in filter(None, archivos):
            d = arbol
            for parte in f.split("/"):
                d = d.setdefault(parte, {})

        def pinta(d, pre=""):
            out, claves = [], sorted(d, key=lambda k: (not d[k], k.lower()))
            for i, k in enumerate(claves):
                ultimo = i == len(claves) - 1
                out.append(pre + ("└── " if ultimo else "├── ") + k + ("/" if d[k] else ""))
                out += pinta(d[k], pre + ("    " if ultimo else "│   "))
            return out
        texto = "control-geodesico-u4/\n" + "\n".join(pinta(arbol))
        print(texto)
    except Exception:
        texto = motor.arbol(str(entorno.RAIZ))
    motor.guardar_evidencia("1_arbol.txt", texto)
    print("\n── ¿Quedó alguna llave en el repositorio? ──")
    motor.revisar_llaves(str(entorno.RAIZ))


PASOS = {"alcance": alcance, "herramientas": herramientas, "diseno": diseno, "conversacion": conversacion,
         "casos": casos, "controles": controles, "riesgos": riesgos, "repo": repo}

if __name__ == "__main__":
    pedidos = sys.argv[1:] or ["alcance"]
    if pedidos == ["todo"]:
        pedidos = list(PASOS)
    for paso in pedidos:
        nombre, _, arg = paso.partition("=")
        sys.stdout = Doble(REPORTE / f"consola_{nombre}.txt")
        try:
            print(f"{'═' * 20} {nombre.upper()} {'═' * 20}")
            corregido(int(arg)) if nombre == "corregido" else PASOS[nombre]()
        finally:
            sys.stdout.archivo.close(); sys.stdout = sys.stdout.consola
