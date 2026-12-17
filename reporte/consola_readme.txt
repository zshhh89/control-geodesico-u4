> uv venv --python 3.12 .venv

> uv pip install --system-certs --python .venv -r requirements.txt
Resolved 68 packages in 2.36s
Installed 68 packages in 1.54s

> copy env_example .env      (y se pega la llave de Gemini en .env)

> .venv\Scripts\python src\main.py
Tu nombre de usuario (para la memoria de largo plazo) [demo]: Escribe tu solicitud. «salir» termina.
Tú: 🔧 consultar_bancos_inegi({"cve_estado": "05", "cve_municipio": "033"})
Agente: En el municipio de San Pedro, Coahuila (clave 05/033), el INEGI tiene registrados 129 bancos de nivel. De estos, 10 presentan subsidencia y 27 no cuentan con cota NAVD88.
Tú: 