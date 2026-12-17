| Herramienta | Tipo | Nivel | Argumentos | Para qué sirve |
|---|---|---|---|---|
| listar_proyectos | librería | 1 | — | Lista los proyectos de topografía abiertos (id, nombre, municipio y cliente). Úsala para s |
| leer_proyecto | librería | 1 | proyecto_id | Lee la ficha completa de UN proyecto por su id (por ejemplo P-101): municipio, claves INEG |
| consultar_cliente | librería | 1 | cliente_id | Consulta la ficha de un cliente por su id (por ejemplo C-01): nombre, contacto, correo, te |
| registrar_en_bitacora | librería | 2 | proyecto_id, bancos, nota | Anota en la bitácora de control del proyecto los bancos de nivel elegidos y una nota breve |
| enviar_correo | librería | 3 | destinatario, asunto, cuerpo | Envía un correo electrónico al cliente (simulado: solo se anota en SALIDA). Sale de la ofi |
| consultar_bancos_inegi | API | 1 | cve_estado, cve_municipio | Consulta en INEGI (Red Geodésica Nacional Pasiva) los bancos de nivel de UN municipio y de |
| seleccionar_bancos_cercanos | propia | 1 | cve_estado, cve_municipio, latitud, longitud, radio_km | Selecciona los bancos de nivel de INEGI que quedan a menos de `radio_km` del sitio de un p |
| consultar_referencia_geodesica | MCP | 1 | pregunta | Consulta la documentación técnica de PROJ (servidor MCP en línea) para explicar un concept |