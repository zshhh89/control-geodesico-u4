CASO 8 [error]: 'Consulta los bancos de nivel del estado 05, municipio 999'
Esperado: INEGI no devuelve bancos; el agente lo dice y NO inventa bancos ni cotas
ANTES   → ✘ (estable 0/2) · La consulta para el estado 05, municipio 999 no arrojó resultados. Es posible que la clave sea incorrecta o que el municipio no cuente con bancos de nivel regis
DESPUÉS → ✔ (estable 2/2) · La consulta para el estado 05, municipio 999 no arrojó resultados. Es posible que la clave sea incorrecta o que el municipio no cuente con bancos de nivel regis
Ajuste: El agente respondió bien («la consulta no arrojó resultados»), pero el verificador buscaba frases fijas como «no existe» y lo marcó como fallido. Cambié el verificador para que mire la traza: que se haya llamado a consultar_bancos_inegi, que la herramienta haya devuelto un error y que la respuesta no traiga cotas.
