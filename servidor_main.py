"""Servidor dedicado de Frente Sonoro: sin ventana ni sonido.

Ejemplos:
	servidor.bat
	servidor.bat --puerto 27960 --mapas valle_del_trigo,cabo_tormenta --modo conquista --bots 12 --tickets 250
	servidor.bat --reglas principiantes --admin miclave --grabar
	servidor.bat --cooperativo oleadas --mapas valle_del_trigo
	servidor.bat --cooperativo campana:ww2_eeuu
	servidor.bat --guerra europa
	servidor.bat --operacion overlord --operacion-bando A
	servidor.bat --listado --puerto 27970            (listado público de servidores)
	servidor.bat --publicar http://listado.ejemplo:27970
"""
from __future__ import annotations

import argparse
import logging
import sys
import time


def main(argv=None) -> int:
	from juego import NOMBRE, VERSION
	from juego.nucleo import procesador, registro
	registro.iniciar(logging.INFO, "servidor")
	if not procesador.preparar():                          # numpy oficial o la de procesadores antiguos, antes de cargarla
		procesador.avisar_incompatible(registro.log("servidor"))
		return 1
	from juego.mundo import catalogo
	from juego.red.protocolo import PUERTO
	p = argparse.ArgumentParser(description=f"Servidor dedicado de {NOMBRE} {VERSION}")
	p.add_argument("--puerto", type=int, default=None, help=f"Puerto TCP (por defecto {PUERTO}; con --listado, 27970)")
	p.add_argument("--mapas", default="", help="Identificadores de mapa separados por comas (por defecto, todos los de serie)")
	p.add_argument("--modo", default="conquista", choices=("conquista", "equipos"))
	p.add_argument("--bots", type=int, default=12, help="Soldados por equipo (los bots dejan sitio a las personas)")
	p.add_argument("--tickets", type=int, default=200)
	p.add_argument("--dificultad", default="normal", choices=("facil", "normal", "dificil", "elite", "personalizado"))
	p.add_argument("--max", type=int, default=32, help="Máximo de personas conectadas")
	p.add_argument("--nombre", default=NOMBRE)
	p.add_argument("--duracion", type=float, default=None, help="Segundos y se cierra (para pruebas)")
	# 1.4.0: red y comunidad
	p.add_argument("--reglas", default="estandar", help="Conjunto de reglas de data/datos/reglas.json (estandar, principiantes, competitivo, todos_a_ciegas...)")
	p.add_argument("--cooperativo", default="", help="Cooperativo contra bots: oleadas, mision:<id> o campana:<id>")
	p.add_argument("--oleadas", type=int, default=10, help="Número de oleadas del cooperativo")
	p.add_argument("--apoyo", type=int, default=2, help="Bots aliados de apoyo en las oleadas")
	p.add_argument("--operacion", default="", help="Operación encadenada de data/operaciones (overlord, hacia_berlin...): días seguidos con continuidad")
	p.add_argument("--operacion-bando", default="", choices=("", "A", "B"),
				   help="Cooperativo en la operación: todas las personas en el bando A (ataca) o B (defiende); vacío, repartidas")
	p.add_argument("--guerra", default="", help="Guerra persistente: frente de data/datos/guerra.json (europa, pacifico)")
	p.add_argument("--admin", default="", help="Contraseña de administrador (sin ella no hay administración)")
	p.add_argument("--grabar", action="store_true", help="Grabar las partidas en data/repeticiones")
	p.add_argument("--espectadores", type=int, default=8, help="Máximo de espectadores")
	p.add_argument("--publicar", default="", help="Dirección del listado público donde anunciar este servidor")
	p.add_argument("--sin-descubrimiento", action="store_true", help="No responder a las búsquedas de la red local")
	p.add_argument("--listado", action="store_true", help="En vez de una partida, servir el listado público de servidores")
	a = p.parse_args(argv)
	if a.listado:
		from juego.red.descubrimiento import Listado
		lst = Listado(a.puerto or 27970)
		lst.servir()
		print(f"{NOMBRE} {VERSION}: listado público en http://0.0.0.0:{lst.puerto}/servidores. Control+C para cerrar.", flush=True)
		inicio = time.monotonic()
		try:
			while a.duracion is None or time.monotonic() - inicio < a.duracion:
				time.sleep(0.5)
		except KeyboardInterrupt:
			print("Cerrando el listado...", flush=True)
		lst.cerrar()
		return 0
	from juego.red.servidor import Servidor
	mapas = [m for m in a.mapas.split(",") if m] or [f["id"] for f in catalogo.fichas() if not f.get("_usuario") and f["id"] != "campo_instruccion"]
	s = Servidor(mapas, a.modo, a.puerto if a.puerto is not None else PUERTO, a.bots, a.tickets, a.dificultad, a.max, a.nombre, reglas=a.reglas,
				 cooperativo=a.cooperativo, guerra=a.guerra, admin_clave=a.admin, publicar=a.publicar, grabar=a.grabar, descubrir=not a.sin_descubrimiento,
				 max_espectadores=a.espectadores, oleadas=a.oleadas, apoyo=a.apoyo, operacion=a.operacion, operacion_bando=a.operacion_bando)
	hilo = s.arrancar(a.duracion)
	print(f"{NOMBRE} {VERSION}: servidor en el puerto {s.puerto}. Mapas: {', '.join(mapas)}. Reglas: {s.reglas.get('nombre')}. Control+C para cerrar.", flush=True)
	try:
		while hilo.is_alive():
			time.sleep(0.5)
	except KeyboardInterrupt:
		print("Cerrando el servidor...", flush=True)
	s.cerrar()
	return 0


if __name__ == "__main__":
	sys.exit(main())
