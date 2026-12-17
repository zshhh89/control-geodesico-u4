| Decisión | Opción elegida | Alternativa | Razón |
|---|---|---|---|
| Framework | LangGraph | LangChain create_agent | Necesito la pausa humana antes del correo y control de las aristas. |
| Memoria de corto plazo | Checkpointer SQLite con thread_id | Reenviar todo el historial a mano | Se guarda solo y permite reanudar tras un reinicio. |
| Memoria de largo plazo | Store por usuario | Un archivo JSON suelto | Se consulta por namespace y es parte del mismo ciclo. |
| Modelo | Gemini 3.1 Flash-Lite (nivel gratuito) | Un modelo de pago más capaz | Costo cero; a cambio elige peor entre herramientas parecidas. |
| Fuente de bancos | Servicio web del acervo de INEGI | Leer las fichas PDF banco por banco | Trae la marca de subsidencia y la cota NAVD88 de todo el municipio en una llamada. |
| Regla de aptitud | En código, dentro de la herramienta propia | Pedirle al modelo que juzgue cada banco | La regla es determinista y auditable; el modelo solo la comunica. |
| Estado del grafo | Solo la lista de mensajes | Guardar también los bancos descargados | Los bancos se vuelven a pedir a INEGI; guardarlos inflaría cada checkpoint. |