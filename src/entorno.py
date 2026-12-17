"""Preparación común del entorno: llaves desde el .env, certificados del sistema y carpeta de evidencia.

Lo importan main.py y generar_evidencia.py ANTES que motor.py, porque el motor lee estas variables al cargarse.
"""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent          # carpeta del repositorio
SRC = RAIZ / "src"


def preparar(exigir_llave=True):
    """Carga el .env y deja listo el proceso. Devuelve True si LangSmith quedó activo."""
    # 1) Consola en UTF-8 (Windows usa cp1252 por defecto y truena con acentos y símbolos)
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    # 2) Llaves: SOLO desde el .env (que no se sube: está en .gitignore)
    from dotenv import load_dotenv
    load_dotenv(RAIZ / ".env")
    if exigir_llave and not os.environ.get("GEMINI_API_KEY"):
        sys.exit("Falta GEMINI_API_KEY: copia env_example a .env y pega TU llave de Gemini.")
    # 3) Certificados del sistema operativo. Sin esto, un antivirus que inspecciona HTTPS
    #    hace fallar las llamadas a INEGI y al servidor MCP con un error de certificado.
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:
        pass
    # 4) Dónde se guarda la evidencia del reporte y dónde se buscan los módulos
    os.environ.setdefault("LAB_REPORTE_DIR", str(RAIZ / "reporte"))
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    # 5) LangSmith: activo solo si hay llave
    activo = bool(os.environ.get("LANGSMITH_API_KEY", "").strip())
    os.environ["LANGSMITH_TRACING"] = "true" if activo else "false"
    os.environ.setdefault("LANGSMITH_PROJECT", "control-geodesico-u4")
    return activo
