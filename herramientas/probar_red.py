r"""Prueba de red con varios clientes a la vez contra un servidor dedicado en este equipo.

Cuatro clientes entran, aparecen, se mueven, disparan, mandan radio y chat; uno se desconecta de golpe y vuelve a entrar
con su ficha (debe recuperar el mismo soldado); se mandan mensajes basura y demasiados mensajes por segundo. Al final se
comprueba que el servidor sigue vivo y sin errores, y se mide cada cuánto llegan las instantáneas.

	.venv\Scripts\python.exe herramientas\probar_red.py [--segundos 60]

Chat de voz (1.4.0): con --voz arranca el servidor dedicado como programa aparte (el ejecutable compilado
dist\FrenteSonoro\FrenteSonoroServidor.exe si existe, el de --exe, o servidor_main.py con este Python), conecta cuatro
clientes (dos de la misma escuadra, uno de otra escuadra y un enemigo), manda voz sintética y comprueba que la oye y la
reproduce quien debe: la radio de escuadra solo la escuadra, y la voz de cerca los que están cerca.

	.venv\Scripts\python.exe herramientas\probar_red.py --voz [--exe ruta\FrenteSonoroServidor.exe | --exe python]
"""
from __future__ import annotations

import argparse
import logging
import random
import socket
import statistics
import sys
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


def main() -> int:
	logging.basicConfig(level=logging.WARNING)
	errores = []

	class Captura(logging.Handler):
		def emit(self, r):
			if r.levelno >= logging.ERROR:
				errores.append(r.getMessage())
	logging.getLogger().addHandler(Captura())
	a = argparse.ArgumentParser()
	a.add_argument("--segundos", type=float, default=60)
	a.add_argument("--voz", action="store_true", help="Probar el chat de voz con el servidor dedicado como programa aparte")
	a.add_argument("--exe", default="", help="Servidor que arrancar con --voz: ruta del ejecutable, o «python» para servidor_main.py")
	args = a.parse_args()
	if args.voz:
		return probar_voz_con_programa(args.exe)
	from juego.red.fuente import FuenteRemota
	from juego.red.servidor import Servidor
	from juego.simulacion.entidades import Entrada
	s = Servidor(["valle_del_trigo"], "conquista", 0, 6, 300, "normal", host="127.0.0.1")
	s.arrancar(args.segundos + 30)
	clientes = [FuenteRemota("127.0.0.1", s.puerto, f"Jugador{i}", "1.0.0") for i in range(4)]
	print("Conectados:", [c.jugador_id for c in clientes], "equipos:", [c.info.get("equipo") for c in clientes])
	llegadas = {i: [] for i in range(4)}
	ultimo_t = {i: None for i in range(4)}
	rng = random.Random(3)
	t0 = time.monotonic()
	reconectado = None
	while time.monotonic() - t0 < args.segundos:
		ahora = time.monotonic() - t0
		for i, c in enumerate(clientes):
			e = c.estado
			if e.get("t") != ultimo_t[i]:
				llegadas[i].append(time.monotonic())
				ultimo_t[i] = e.get("t")
			yo = e.get("yo") or {}
			ent = Entrada(acciones=[])
			if not yo.get("vivo"):
				ent.acciones.append("aparecer:base:" + rng.choice(["asalto", "medico", "ingeniero", "antitanque", "reconocimiento"]))
			else:
				ent.adelante = 1.0
				ent.giro_delta = rng.uniform(-8, 8)
				ent.disparo = rng.random() < 0.3
				if rng.random() < 0.01:
					ent.acciones.append(rng.choice(["recargar", "agachar", "radio:recibido", "radio:enemigo_localizado", "granada", "usar"]))
			c.enviar(ent)
			c.actualizar(0.034)
			c.eventos()
		if rng.random() < 0.005:
			clientes[rng.randrange(4)].chat("hola desde la prueba", rng.random() < 0.5)
		if reconectado is None and ahora > args.segundos / 3:
			# Corte brusco del cliente 1: se cierra el socket sin despedirse y vuelve con su ficha.
			viejo = clientes[1]
			sid, ficha = viejo.jugador_id, viejo.token
			viejo.cerrada = True
			viejo.sock.close()
			time.sleep(1.0)
			nuevo = _reconectar(FuenteRemota, s.puerto, ficha)
			reconectado = (sid, nuevo.jugador_id)
			clientes[1] = nuevo
			print("Reconexión: soldado", sid, "->", nuevo.jugador_id, "(igual)" if sid == nuevo.jugador_id else "(DISTINTO)")
		if reconectado is not None and ahora > args.segundos / 2 and not getattr(main, "_basura", False):
			main._basura = True
			x = socket.create_connection(("127.0.0.1", s.puerto))
			try:
				x.sendall(b'{"tipo":"hola","protocolo":1,"nombre":"Malo"}\n')
				time.sleep(0.2)
				for _ in range(500):
					x.sendall(b'{"tipo":"entrada","e":{"adelante":1e99,"acciones":["suicidio"]}}\n')
				x.sendall(b"basura que no es json\n" * 5)
				x.sendall(b"x" * 600000 + b"\n")
			except ConnectionError:
				print("El servidor ha echado al cliente que mandaba basura (bien)")
			x.close()
		time.sleep(0.034)
	vivo = any(c.conectado for c in clientes)
	intervalos = []
	for ls in llegadas.values():
		intervalos += [b - a for a, b in zip(ls, ls[1:])]
	print(f"Instantáneas: {sum(len(v) for v in llegadas.values())}; intervalo medio {statistics.mean(intervalos) * 1000:.0f} ms, "
		  f"p95 {sorted(intervalos)[int(len(intervalos) * 0.95)] * 1000:.0f} ms")
	print("Servidor vivo y clientes conectados:", vivo, "; soldados en la partida:", len(s.sim.soldados), "; t de la partida:", round(s.sim.t))
	print("Errores en el registro:", len(errores))
	for e in errores[:5]:
		print("  ", e[:300])
	for c in clientes:
		c.cerrar()
	s.cerrar()
	ok = vivo and not errores and reconectado and reconectado[0] == reconectado[1]
	print("RESULTADO:", "BIEN" if ok else "MAL")
	return 0 if ok else 1


def _reconectar(cls, puerto, ficha):
	c = cls.__new__(cls)
	import threading as _t
	from collections import deque
	c.host, c.puerto, c.nombre, c.version = "127.0.0.1", puerto, "Jugador1", "1.0.0"
	c.estado = {"yo": None}
	c._eventos = deque()
	from juego.simulacion.entidades import Entrada
	c._entrada = Entrada()
	c._candado = _t.Lock()
	c.sock = None
	c.conectado = False
	c.cerrada = False
	c.token = ficha
	c.mensaje_estado = ""
	c._marcador = {}
	c._t_envio = 0.0
	c.pausada = False
	b = c._conectar("", 6.0)
	c.jugador_id = b["id"]
	c.ficha_mapa = b["ficha_mapa"]
	c.info = b
	from juego.mundo import catalogo
	c.mapa = catalogo.construir(c.ficha_mapa)
	c._hilo = _t.Thread(target=c._leer, daemon=True)
	c._hilo.start()
	return c





# ====================================================================== chat de voz con el servidor como programa aparte
def orden_servidor(exe: str = "") -> list[str]:
	"""Cómo arrancar el servidor dedicado: el ejecutable pedido, el compilado si existe, o servidor_main.py."""
	if exe and exe != "python":
		return [exe]
	compilado = RAIZ / "dist" / "FrenteSonoro" / "FrenteSonoroServidor.exe"
	if not exe and compilado.exists():
		return [str(compilado)]
	return [sys.executable, str(RAIZ / "servidor_main.py")]


def prueba_voz(puerto: int, segundos_habla: float = 1.0) -> dict:
	"""Cuatro clientes (Ana y Beto en la escuadra 1 de A, Ciro en la 2 de A, Dani en B). Ana habla por la radio de
	escuadra y luego a los cercanos. Devuelve lo que ha oído cada uno y lanza AssertionError si algo no cuadra."""
	import numpy as np
	from juego.audio.motor import MotorNulo
	from juego.audio.voz_red import ChatVoz
	from juego.red.fuente import FuenteRemota
	from juego.red.voz_codec import SR_VOZ
	from juego.simulacion.entidades import Entrada

	class Cfg:
		def __init__(self):
			self.d = {}

		def obtener(self, k, defecto=None):
			return self.d.get(k, defecto)

		def poner(self, k, v):
			self.d[k] = v

	def esperar(cond, segundos, cada=None):
		t0 = time.monotonic()
		while time.monotonic() - t0 < segundos:
			if cada:
				cada()
			if cond():
				return True
			time.sleep(0.02)
		return False

	quienes = [("Ana", "A", 1), ("Beto", "A", 1), ("Ciro", "A", 2), ("Dani", "B", 1)]
	cs = [FuenteRemota("127.0.0.1", puerto, n, "1.4.0", equipo=e, escuadra=q, tiempo=15) for n, e, q in quienes]
	chats = []
	for c in cs:
		ch = ChatVoz(MotorNulo(), Cfg(), c.mandar, lambda sid: None)
		c.al_voz = ch.recibir
		chats.append(ch)
	try:
		if [c.info.get("escuadra") for c in cs] != [1, 1, 2, 1]:
			raise AssertionError("El servidor no conoce las escuadras: ¿es de una versión anterior a la 1.4.0?")
		for c in cs:
			c.enviar(Entrada(acciones=["aparecer:base:asalto"]))
			c.actualizar(0.05)
		if not esperar(lambda: all((c.estado.get("yo") or {}).get("vivo") for c in cs), 15):
			raise AssertionError("Los soldados no aparecen")
		t = np.arange(int(SR_VOZ * segundos_habla)) / SR_VOZ
		voz = (8000 * np.sin(2 * np.pi * 440 * t)).astype(np.int16)

		def hablar(canal):
			chats[0].empezar(canal, sintetica=True)
			chats[0].inyectar(voz)
			esperar(lambda: False, segundos_habla + 1.5, lambda: [ch.actualizar() for ch in chats])
			chats[0].parar()
		tramas = int(segundos_habla * 50)
		hablar("escuadra")
		esc = [ch.oido["escuadra"] for ch in chats]
		if not (esc[1]["tramas"] >= tramas * 0.8 and esc[1]["energia"] / max(1, esc[1]["tramas"]) > 1000):
			raise AssertionError(f"Beto no oye la radio de su escuadra: {esc[1]}")
		if esc[2]["tramas"] or esc[3]["tramas"] or esc[0]["tramas"]:
			raise AssertionError("La radio de escuadra llega a quien no es de la escuadra")
		pa, pb, pd = (cs[i].estado["yo"]["pos"] for i in (0, 1, 3))
		hablar("cerca")
		cerca = [ch.oido["cerca"] for ch in chats]
		dist_b = ((pa[0] - pb[0]) ** 2 + (pa[1] - pb[1]) ** 2) ** 0.5
		dist_d = ((pa[0] - pd[0]) ** 2 + (pa[1] - pd[1]) ** 2) ** 0.5
		if dist_b < 50 and cerca[1]["tramas"] < tramas * 0.8:
			raise AssertionError(f"Beto, a {dist_b:.0f} m, no oye la voz de cerca")
		if dist_d > 70 and cerca[3]["tramas"]:
			raise AssertionError(f"Dani, a {dist_d:.0f} m, oye la voz de cerca")
		return {"escuadra": [x["tramas"] for x in esc], "cerca": [x["tramas"] for x in cerca], "distancias": (round(dist_b), round(dist_d)),
				"enviadas": chats[0].enviadas, "codec": chats[0].cod.nombre if chats[0].cod else ""}
	finally:
		for c in cs:
			c.cerrar()


def probar_voz_con_programa(exe: str = "") -> int:
	import os
	import subprocess
	s = socket.socket()
	s.bind(("127.0.0.1", 0))
	puerto = s.getsockname()[1]
	s.close()
	orden = orden_servidor(exe) + ["--puerto", str(puerto), "--mapas", "campo_instruccion", "--bots", "1", "--duracion", "120", "--sin-descubrimiento"]
	print("Arrancando:", " ".join(orden))
	p = subprocess.Popen(orden, cwd=str(RAIZ), env=dict(os.environ, FRENTE_SIN_PAUSA="1"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
	ok = False
	try:
		t0 = time.monotonic()
		while time.monotonic() - t0 < 60:
			try:
				socket.create_connection(("127.0.0.1", puerto), timeout=0.5).close()
				break
			except OSError:
				if p.poll() is not None:
					break
				time.sleep(0.3)
		r = prueba_voz(puerto)
		print("Voz:", r)
		ok = True
	except Exception as e:
		print("Fallo:", e)
	finally:
		p.terminate()
		try:
			salida = p.communicate(timeout=10)[0].decode("utf-8", "replace")
		except subprocess.TimeoutExpired:
			p.kill()
			salida = ""
		if not ok and salida:
			print("Salida del servidor:", salida[-2000:])
	print("RESULTADO:", "BIEN" if ok else "MAL")
	return 0 if ok else 1


if __name__ == "__main__":
	sys.exit(main())
