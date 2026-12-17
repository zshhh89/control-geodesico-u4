"""Arranque del agente por terminal:  python src/main.py"""
import entorno

entorno.preparar()                                     # llaves desde el .env (que NO se sube a GitHub)

import motor
import p2_diseno as p2
import p3_herramientas as p3
import p5_controles as p5

checkpointer, store = motor.crear_memoria(p2.PERSISTENTE, ruta=str(entorno.RAIZ / "memoria_agente.db"))
agente = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
                                decidir=p5.decidir, redactar=p5.redactar, filtro_entrada=p5.filtro_entrada,
                                checkpointer=checkpointer, store=store)
usuario = input("Tu nombre de usuario (para la memoria de largo plazo) [demo]: ").strip() or "demo"
motor.conversacion_interactiva(agente, usuario=usuario, hilo=f"{usuario}-sesion")
