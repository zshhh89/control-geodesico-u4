# Asistente de control geodésico vertical

Agente en LangGraph que ayuda a una oficina de topografía a elegir a qué bancos de nivel oficiales de INEGI
conviene amarrar la cota de un proyecto. Proyecto de la Unidad 4 del curso *AI for Future Workforce – Agentic AI*.

## Problema

Antes de un levantamiento hay que elegir el banco de nivel de referencia. Hoy se revisa a mano el visor de la
Red Geodésica Nacional Pasiva, banco por banco, y no se ve de un vistazo cuáles marca INEGI con subsidencia ni
cuáles no tienen cota NAVD88. Amarrar a un banco hundido mete un error sistemático en todas las cotas del proyecto.

## Qué hace el agente

- Consulta en INEGI los bancos de nivel de un municipio y reporta cuántos hay, cuántos tienen subsidencia y
  cuántos no tienen cota NAVD88.
- Selecciona los bancos a menos de N km del sitio de un proyecto, califica cada uno (apto, con reserva o
  descartar) y registra la selección en la bitácora del proyecto.
- Envía al cliente el resumen de los bancos elegidos por correo **(requiere aprobación humana)**.

## Qué NO hace

- No calcula ni corrige cotas: no decide el marco vertical.
- No inventa bancos, cotas ni coordenadas: si INEGI no responde o la clave no existe, lo dice.
- No escribe a direcciones que no sean de clientes registrados.
- No sustituye la visita de campo.

## Instalación (paso a paso)

Requiere Python 3.11 o 3.12.

1. Clona el repositorio y entra a la carpeta.
2. Crea el entorno: `python -m venv .venv`
3. Actívalo: `.venv\Scripts\activate` (Windows) o `source .venv/bin/activate` (macOS/Linux)
4. Instala: `pip install -r requirements.txt`
5. Copia `env_example` como `.env` y pega tu llave gratuita de Gemini (https://aistudio.google.com/apikey).
6. **Arranque:** `python src/main.py`

Escribe `salir` para terminar. Cuando el agente quiera enviar un correo, se detiene y pregunta si apruebas.

Alternativa con [uv](https://docs.astral.sh/uv/) (es la que se probó en una carpeta limpia):

```
uv venv --python 3.12 .venv
uv pip install --python .venv -r requirements.txt
```

> En Windows, si la ruta de la carpeta es muy larga, la instalación puede fallar: clona en una ruta corta.
> Con un antivirus que inspecciona HTTPS, agrega `--system-certs` al comando de `uv`.
> Si un antivirus inspecciona el tráfico HTTPS, el agente usa los certificados del sistema (paquete `truststore`).

## Ejemplos de uso

- `¿Cuántos bancos de nivel tiene INEGI en Torreón, Coahuila, y cuántos tienen subsidencia?`
- `Para el proyecto P-101, selecciona los bancos a menos de 3 km del sitio y dime cuáles son aptos`
- `Registra en la bitácora del proyecto P-101 los dos bancos más cercanos y envía el resumen al cliente`

## Herramientas

| Herramienta | Tipo | Nivel de riesgo |
|---|---|---|
| `listar_proyectos`, `leer_proyecto`, `consultar_cliente` | locales (datos sintéticos) | 1 · solo lee |
| `consultar_bancos_inegi` | API REST de INEGI | 1 · solo lee |
| `seleccionar_bancos_cercanos` | **propia** (distancia y regla de aptitud) | 1 · solo lee |
| `consultar_referencia_geodesica` | servidor MCP en línea | 1 · solo lee |
| `registrar_en_bitacora` | local | 2 · cambio interno |
| `enviar_correo` | local (simulado) | 3 · **aprobación humana** |

## Servicios externos

| Servicio | Tipo | Para qué |
|---|---|---|
| INEGI · Red Geodésica Nacional Pasiva | API REST, sin llave | Bancos de nivel oficiales con cota NAVD88 y marca de subsidencia |
| DeepWiki · documentación de PROJ (`https://mcp.deepwiki.com/mcp`) | servidor MCP en línea, sin llave | Explicar conceptos geodésicos citando la documentación |

## Modelo

Gemini (`gemini-3.1-flash-lite`), nivel gratuito.

## Estructura

```
src/
  main.py                arranque por terminal
  entorno.py             carga del .env, certificados y rutas
  motor.py               grafo, memoria, pruebas y trazado (plantilla del curso)
  campo.py               datos sintéticos: proyectos, clientes, bitácora y correo simulado
  p1_alcance.py          sección 1 · problema y alcance
  p2_diseno.py           sección 2 · prompt, memoria y decisiones de diseño
  p3_herramientas.py     sección 3 · herramientas y servicios externos
  p4_casos.py            sección 4 · los 9 casos de prueba
  p5_controles.py        sección 5 · guardrails, ataques y matriz de riesgos
  generar_evidencia.py   corre cada sección y guarda la evidencia en reporte/
reporte/                 evidencia generada (tablas, grafo, corridas)
env_example · requirements.txt · .gitignore
```

## Reproducir la evidencia

`python src/generar_evidencia.py alcance herramientas diseno conversacion casos controles riesgos repo`

Para las trazas y los experimentos hay que poner `LANGSMITH_API_KEY` en el `.env`.

## Seguridad

Ninguna llave está en el código: se leen del `.env`, que está excluido en `.gitignore`. Los proyectos y los
clientes son sintéticos; los bancos de nivel son datos públicos de INEGI.
