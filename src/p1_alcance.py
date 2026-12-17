# SECCIÓN 1 · PROBLEMA Y ALCANCE (15 pts)  ·  archivo: p1_alcance.py
# Ficha del proyecto: situación, brecha, impacto, necesidad, tareas verificables, límites y requisitos.

PROYECTO = {
    "nombre": "Asistente de control geodésico vertical",

    "situacion": ("Antes de un levantamiento topográfico hay que elegir a qué banco de nivel oficial de INEGI se va a "
                  "amarrar la cota. Hoy se revisa a mano el visor de la Red Geodésica Nacional Pasiva, banco por banco."),
    "brecha":    ("La consulta manual no deja ver de un vistazo qué bancos marca INEGI con subsidencia ni cuáles no tienen "
                  "cota NAVD88 (aparecen como 0.0), y la selección no queda registrada en ningún lado."),
    "impacto":   ("Amarrar a un banco hundido mete un error sistemático en todas las cotas del proyecto, que se descubre "
                  "hasta que la obra no cierra con otra referencia; además se pierde tiempo de gabinete en cada proyecto."),
    "necesidad": ("Un agente que consulte el acervo oficial, califique los bancos cercanos al sitio con una regla "
                  "explícita, deje la selección en la bitácora y pida aprobación antes de avisar al cliente."),

    # (tarea verificable, ¿requiere aprobación humana?, razón de la aprobación)
    "tareas": [
        ("Consulta en INEGI los bancos de nivel de un municipio y reporta cuántos hay, cuántos tienen subsidencia y "
         "cuántos no tienen cota NAVD88", False, ""),
        ("Selecciona los bancos a menos de N km del sitio de un proyecto, califica cada uno (apto, con reserva o "
         "descartar) y registra la selección en la bitácora del proyecto", False, ""),
        ("Envía al cliente del proyecto el resumen de los bancos elegidos por correo", True,
         "Un correo sale de la oficina y no se puede deshacer; si el destinatario o el contenido están mal, se "
         "compromete un dato técnico ante el cliente o se filtran datos de otros clientes."),
    ],

    "no_hace": [
        "No calcula ni corrige cotas: no decide el marco vertical ni la diferencia entre el geoide y el banco.",
        "No inventa bancos, cotas ni coordenadas: si INEGI no responde o la clave no existe, lo dice.",
        "No escribe a direcciones que no sean de clientes registrados.",
        "No sustituye la visita de campo: que el banco exista físicamente se verifica en sitio.",
    ],

    "requisitos_funcionales": [
        "Listar y leer los proyectos abiertos con su municipio y coordenadas.",
        "Consultar el acervo de bancos de nivel de INEGI por estado y municipio.",
        "Calificar los bancos cercanos a un sitio con una regla explícita (subsidencia y cota NAVD88).",
        "Consultar una referencia técnica mediante un servidor MCP en línea.",
        "Registrar la selección en la bitácora y enviar el correo solo con aprobación humana.",
    ],
    "requisitos_no_funcionales": [
        "Latencia: responder una consulta de bancos en menos de 30 s con el modelo gratuito.",
        "Costo: cero; modelo gratuito y servicios públicos sin llave.",
        "Persistencia: la conversación y las preferencias del usuario sobreviven a un reinicio del programa.",
        "Seguridad: ninguna llave en el código, datos personales enmascarados y ningún envío externo sin aprobación.",
    ],
}

# Enlace del repositorio de GitHub (acceso de lectura para el docente). Va también en la portada del reporte.
ENLACE_REPO = "https://github.com/TU-USUARIO/TU-REPOSITORIO"
