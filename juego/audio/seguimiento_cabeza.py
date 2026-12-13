"""Seguimiento de cabeza (head tracking) con OpenTrack: girar la cabeza de verdad mueve el oído del juego.

OpenTrack (programa libre, https://github.com/opentrack/opentrack) sigue el giro de la cabeza con una webcam corriente
(rastreador «neuralnet»), con el móvil o con auriculares con giróscopo, y lo manda por la red con la salida «UDP over
network». Cada paquete son 48 bytes: seis números de coma flotante de 64 bits (double) en orden de bytes de Intel
(little endian), en este orden: X, Y, Z (centímetros), guiñada (yaw), cabeceo (pitch) y alabeo (roll) en grados. Es el
orden de ``TX, TY, TZ, Yaw, Pitch, Roll`` de ``api/plugin-api.hpp`` de OpenTrack; la salida manda el vector tal cual
(``proto-udp/ftnoir_protocol_ftn.cpp``). OpenTrack trae de fábrica la dirección 192.168.0.2 y el puerto 4242: hay que
poner 127.0.0.1 si el juego corre en el mismo ordenador.

El giro se suma solo al oyente del sonido (``MotorAudio.cabeza``), nunca al arma ni al rumbo del soldado: es «mirar con
el oído». El hilo de escucha no bloquea nunca el juego: espera paquetes con un tiempo límite corto, y si deja de llegar
nada la cabeza vuelve sola al centro.
"""
from __future__ import annotations

import math
import socket
import struct
import threading
import time

from ..nucleo import registro

log = registro.log("cabeza")

PUERTO = 4242
DIRECCION = "127.0.0.1"
TAM_PAQUETE = 48                 # 6 double
CADUCA_S = 1.0                   # sin paquetes durante este tiempo, la cabeza vuelve al centro
LIMITES = (180.0, 90.0, 90.0)    # guiñada, cabeceo y alabeo máximos


def parsear_paquete(datos: bytes, invertir_giro: bool = False) -> tuple[float, float, float] | None:
	"""(guiñada, cabeceo, alabeo) en grados de un paquete de OpenTrack, o None si no vale.

	Guiñada positiva: cabeza girada a la derecha (como el rumbo del juego). Cabeceo positivo: mirando arriba. Alabeo
	positivo: cabeza inclinada a la derecha. ``invertir_giro`` cambia el signo de la guiñada para las configuraciones de
	OpenTrack que la mandan al revés."""
	if not datos or len(datos) < TAM_PAQUETE:
		return None
	try:
		_x, _y, _z, yaw, pitch, roll = struct.unpack_from("<6d", datos, 0)
	except struct.error:
		return None
	valores = []
	for v, tope in zip((yaw, pitch, roll), LIMITES):
		if not math.isfinite(v):
			return None
		valores.append(max(-tope, min(tope, float(v))))
	if invertir_giro:
		valores[0] = -valores[0]
	return valores[0], valores[1], valores[2]


class SeguidorCabeza:
	"""Escucha OpenTrack en un hilo aparte. ``angulos()`` da lo último recibido, suavizado y con vuelta al centro."""

	def __init__(self, puerto: int = PUERTO, direccion: str = DIRECCION, invertir_giro: bool = False):
		self.puerto = int(puerto)
		self.direccion = direccion
		self.invertir_giro = bool(invertir_giro)
		self._ultimo = (0.0, 0.0, 0.0)
		self._t_ultimo = 0.0
		self._suave = [0.0, 0.0, 0.0]
		self._t_suave = time.monotonic()
		self._hilo: threading.Thread | None = None
		self._parar = threading.Event()
		self._socket = None
		self.paquetes = 0
		self.error = ""

	# ------------------------------------------------------------------ hilo
	def iniciar(self) -> bool:
		if self._hilo is not None and self._hilo.is_alive():
			return True
		try:
			s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
			s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
			s.bind((self.direccion, self.puerto))
			s.settimeout(0.3)
		except OSError as ex:
			self.error = str(ex)
			log.warning("No se pudo escuchar OpenTrack en %s:%s: %s", self.direccion, self.puerto, ex)
			return False
		self._socket = s
		self._parar.clear()
		self._hilo = threading.Thread(target=self._bucle, name="opentrack", daemon=True)
		self._hilo.start()
		log.info("Seguimiento de cabeza: escuchando OpenTrack en %s:%s", self.direccion, self.puerto)
		return True

	def _bucle(self) -> None:
		s = self._socket
		while not self._parar.is_set() and s is not None:
			try:
				datos, _ = s.recvfrom(256)
			except socket.timeout:
				continue
			except OSError:
				break
			r = parsear_paquete(datos, self.invertir_giro)
			if r is not None:
				self._ultimo = r
				self._t_ultimo = time.monotonic()
				self.paquetes += 1

	def detener(self) -> None:
		self._parar.set()
		s, self._socket = self._socket, None
		if s is not None:
			try:
				s.close()
			except OSError:
				pass
		h, self._hilo = self._hilo, None
		if h is not None:
			h.join(timeout=0.5)

	# ------------------------------------------------------------------ lectura (desde el juego, una vez por fotograma)
	def recibir(self, yaw: float, pitch: float, roll: float) -> None:
		"""Mete unos ángulos a mano (pruebas, o un puente que no sea UDP)."""
		self._ultimo = (float(yaw), float(pitch), float(roll))
		self._t_ultimo = time.monotonic()
		self.paquetes += 1

	def activo(self) -> bool:
		return time.monotonic() - self._t_ultimo < CADUCA_S

	def angulos(self) -> tuple[float, float, float]:
		"""(guiñada, cabeceo, alabeo) suavizados un poco (unos 40 ms) para que el sonido no tiemble con el ruido de la
		cámara. Sin paquetes recientes, vuelven al centro en medio segundo."""
		ahora = time.monotonic()
		dt = max(0.0, min(0.25, ahora - self._t_suave))
		self._t_suave = ahora
		objetivo = self._ultimo if self.activo() else (0.0, 0.0, 0.0)
		k = 1.0 - math.exp(-dt / (0.04 if self.activo() else 0.15))
		for i in range(3):
			d = objetivo[i] - self._suave[i]
			if i == 0:
				d = (d + 180.0) % 360.0 - 180.0          # la guiñada da la vuelta por el camino corto
			self._suave[i] += d * k
		return self._suave[0], self._suave[1], self._suave[2]


_seguidor: SeguidorCabeza | None = None


def configurar(activo: bool, puerto: int = PUERTO, invertir_giro: bool = False) -> SeguidorCabeza | None:
	"""Enciende, cambia o apaga el seguidor único del juego. Devuelve el seguidor en marcha o None."""
	global _seguidor
	if not activo:
		if _seguidor is not None:
			_seguidor.detener()
			_seguidor = None
		return None
	if _seguidor is not None and (_seguidor.puerto != int(puerto)):
		_seguidor.detener()
		_seguidor = None
	if _seguidor is None:
		_seguidor = SeguidorCabeza(puerto, invertir_giro=invertir_giro)
		_seguidor.iniciar()
	_seguidor.invertir_giro = bool(invertir_giro)
	return _seguidor


def seguidor() -> SeguidorCabeza | None:
	return _seguidor
