"""Protocolo de red: mensajes JSON de una línea sobre TCP, con versión, tamaño máximo y validación.

Nunca se usa pickle ni nada que ejecute código: solo JSON, y cada campo se comprueba antes de usarlo.
"""
from __future__ import annotations

import json
import socket

PROTOCOLO = 1
PUERTO = 27960
MAX_LINEA = 512 * 1024        # una instantánea grande cabe de sobra; más es un abuso
MAX_ENTRADAS_POR_SEGUNDO = 90
MAX_CHAT = 200


class ErrorProtocolo(Exception):
	pass


def codificar(msg: dict) -> bytes:
	return (json.dumps(msg, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def decodificar(linea: bytes) -> dict:
	if len(linea) > MAX_LINEA:
		raise ErrorProtocolo("mensaje demasiado grande")
	try:
		m = json.loads(linea.decode("utf-8"))
	except (UnicodeDecodeError, ValueError) as e:
		raise ErrorProtocolo(f"mensaje no válido: {e}") from e
	if not isinstance(m, dict) or not isinstance(m.get("tipo"), str):
		raise ErrorProtocolo("mensaje sin tipo")
	return m


class Lector:
	"""Lee líneas completas de un socket bloqueante, con tope de tamaño."""

	def __init__(self, sock: socket.socket):
		self.sock = sock
		self.buf = bytearray()

	def leer(self) -> dict | None:
		"""El siguiente mensaje, o None si se cerró la conexión."""
		while True:
			i = self.buf.find(b"\n")
			if i >= 0:
				linea = bytes(self.buf[:i])
				del self.buf[:i + 1]
				if linea.strip():
					return decodificar(linea)
				continue
			if len(self.buf) > MAX_LINEA:
				raise ErrorProtocolo("línea demasiado larga")
			datos = self.sock.recv(65536)
			if not datos:
				return None
			self.buf.extend(datos)


def texto_seguro(v, maximo: int = MAX_CHAT) -> str:
	s = str(v or "")
	s = "".join(c for c in s if c.isprintable())
	return s[:maximo].strip()
