"""Chat de voz en red: pulsar para hablar, voz que sale del soldado en 3D y canal de radio de escuadra.

- Captura del micrófono con sounddevice (opcional: sin él no se puede hablar, pero sí oír a los demás).
- Tramas de 20 ms a 16 kHz, comprimidas con Opus (o IMA-ADPCM si no hay Opus; ver juego/red/voz_codec.py). Se mandan
  de tres en tres (60 ms) por la conexión del juego; el servidor autoritativo decide quién las recibe.
- Dos canales: «cerca» (sale del soldado que habla, con HRTF, distancia y oclusión; la oyen los que están cerca, también
  el enemigo si las reglas lo permiten) y «escuadra» (radio con filtro de banda, saturación y estática; la oye toda la
  escuadra estés donde estés, en el centro de la cabeza).
- Cada hablante tiene un búfer contra el jitter (empieza a sonar con 60 ms guardados, rellena huecos con la ocultación de
  pérdidas del códec y se cierra tras 400 ms sin paquetes) y un flujo del motor de audio.
- Silenciar por jugador (por nombre, se guarda en red.silenciados) y volumen propio (audio.volumen_voz_chat).
"""
from __future__ import annotations

import base64
import collections
import threading
import time

import numpy as np

from ..nucleo import registro
from ..red import voz_codec
from ..red.voz_codec import MUESTRAS_TRAMA, SR_VOZ

log = registro.log("voz_red")
TRAMAS_POR_PAQUETE = 3
INICIO_S = 0.06              # audio guardado antes de empezar a sonar
SILENCIO_FIN_S = 0.4         # sin paquetes este tiempo: el hablante ha terminado
CANALES = ("cerca", "escuadra")


def sounddevice_disponible() -> bool:
	try:
		import importlib
		importlib.import_module("sounddevice")
		return True
	except Exception:
		return False


# ====================================================================== filtro de radio por trozos
def _fir_banda(sr: int = SR_VOZ, bajo: float = 300.0, alto: float = 3000.0, n: int = 63) -> np.ndarray:
	m = np.arange(n) - (n - 1) / 2
	def lp(fc):
		h = np.sinc(2 * fc / sr * m) * 2 * fc / sr
		return h
	h = (lp(alto) - lp(bajo)) * np.hamming(n)
	return h / max(1e-9, np.abs(np.fft.rfft(h, 1024))[int(1000 / sr * 1024)])


class FiltroRadio:
	"""El mismo efecto que las voces de radio grabadas (paso banda 300-3000 Hz, saturación y estática), pero continuo:
	guarda la cola de cada trozo para que no haya chasquidos entre trozos."""

	def __init__(self, semilla: int = 1):
		self.h = _fir_banda()
		self.cola = np.zeros(len(self.h) - 1)
		self.rng = np.random.default_rng(semilla)

	def __call__(self, x: np.ndarray) -> np.ndarray:
		f = x.astype(np.float64) / 32768.0
		ent = np.concatenate([self.cola, f])
		y = np.convolve(ent, self.h, mode="valid")
		self.cola = ent[-(len(self.h) - 1):]
		y = np.tanh(y * 3.0) / np.tanh(3.0)
		y = y * 0.8 + self.rng.standard_normal(len(y)) * 0.02
		return np.clip(y * 32767, -32768, 32767).astype(np.int16)


def chasquido_radio(n: int = 640, semilla: int = 3) -> np.ndarray:
	"""El ruido corto de apretar el botón de la radio."""
	rng = np.random.default_rng(semilla)
	return (rng.standard_normal(n) * 6000 * np.linspace(1, 0, n)).astype(np.int16)


# ====================================================================== micrófono
class Microfono:
	"""Captura a 16 kHz en tramas de 20 ms. Si el dispositivo no acepta 16 kHz, captura a su frecuencia y se remuestrea."""

	def __init__(self, dispositivo=None):
		import sounddevice as sd
		self.tramas: collections.deque = collections.deque(maxlen=150)
		self._resto = np.zeros(0, np.float32)
		self.sr = SR_VOZ
		try:
			self.stream = sd.InputStream(samplerate=SR_VOZ, channels=1, dtype="int16", blocksize=MUESTRAS_TRAMA, callback=self._cb, device=dispositivo)
		except Exception:
			info = sd.query_devices(dispositivo, "input")
			self.sr = int(info.get("default_samplerate") or 48000)
			self.stream = sd.InputStream(samplerate=self.sr, channels=1, dtype="int16", callback=self._cb, device=dispositivo)
		self.stream.start()
		log.info("Micrófono abierto a %d Hz", self.sr)

	def _cb(self, datos, frames, tiempo, estado) -> None:
		x = datos[:, 0].astype(np.float32)
		if self.sr != SR_VOZ:
			n = int(len(x) * SR_VOZ / self.sr)
			x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
		x = np.concatenate([self._resto, x])
		while len(x) >= MUESTRAS_TRAMA:
			self.tramas.append(x[:MUESTRAS_TRAMA].astype(np.int16))
			x = x[MUESTRAS_TRAMA:]
		self._resto = x

	def leer(self) -> list:
		out = []
		while self.tramas:
			out.append(self.tramas.popleft())
		return out

	def cerrar(self) -> None:
		try:
			self.stream.stop()
			self.stream.close()
		except Exception:
			log.debug("Micrófono ya cerrado", exc_info=True)


# ====================================================================== quien habla
class Hablante:
	def __init__(self, motor, sid: int, nombre: str, canal: str, codec: str):
		self.motor = motor
		self.sid, self.nombre, self.canal, self.codec = sid, nombre, canal, codec
		self.dec = voz_codec.decodificador(codec)
		self.paquetes: dict[int, bytes] = {}
		self.siguiente: int | None = None
		self.t_ultimo = time.monotonic()
		self.t_primero = self.t_ultimo
		self.sonando = False
		self.perdidas = 0
		self.fid = motor.abrir_flujo(SR_VOZ)
		self.radio = FiltroRadio(sid) if canal == "escuadra" else None
		self.pos = None
		self.recibidas = 0
		self.reproducidas = 0
		self.energia = 0.0
		if self.radio is not None:
			motor.encolar_flujo(self.fid, chasquido_radio())

	def llega(self, seq: int, tramas: list[bytes], pos) -> None:
		self.t_ultimo = time.monotonic()
		if pos is not None:
			self.pos = pos
		for i, t in enumerate(tramas):
			s = seq + i
			if self.siguiente is not None and s < self.siguiente:
				continue                       # llega tarde: ya se rellenó
			self.paquetes[s] = t
			self.recibidas += 1
		if self.siguiente is None:
			self.siguiente = min(self.paquetes) if self.paquetes else None

	def actualizar(self, volumen: float) -> None:
		if self.dec is None:
			self.paquetes.clear()
			return
		ahora = time.monotonic()
		if not self.sonando:
			guardado = len(self.paquetes) * MUESTRAS_TRAMA / SR_VOZ
			if guardado >= INICIO_S or (self.paquetes and ahora - self.t_primero > 0.12):
				self.sonando = True
			else:
				return
		# Mantener unos 80 ms por delante en el motor.
		while self.motor.pendiente_flujo(self.fid) < 0.08 and self.siguiente is not None:
			s = self.siguiente
			if s in self.paquetes:
				x = self.dec.decodificar(self.paquetes.pop(s))
				self.perdidas = 0
			elif self.paquetes and self.perdidas < 3:
				x = self.dec.decodificar(None)     # hueco: ocultación de pérdidas
				self.perdidas += 1
			elif self.paquetes:
				self.siguiente = min(self.paquetes)
				self.perdidas = 0
				continue
			else:
				break
			self.siguiente = s + 1
			if self.radio is not None:
				x = self.radio(x)
			self.motor.encolar_flujo(self.fid, x)
			self.reproducidas += 1
			self.energia += float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))
		if self.radio is not None:
			self.motor.colocar_flujo(self.fid, None, volumen * 0.9)
		else:
			self.motor.colocar_flujo(self.fid, self.pos, volumen, ref=3.0, maximo=60.0)

	def terminado(self) -> bool:
		return not self.paquetes and time.monotonic() - self.t_ultimo > SILENCIO_FIN_S and self.motor.pendiente_flujo(self.fid) <= 0.0

	def cerrar(self) -> None:
		self.motor.cerrar_flujo(self.fid)


# ====================================================================== el chat de voz
class ChatVoz:
	"""Lo lleva la pantalla de la partida en red. ``enviar(msg)`` manda un mensaje al servidor."""

	def __init__(self, motor, cfg, enviar, posicion_de=None):
		self.motor = motor
		self.cfg = cfg
		self.enviar = enviar
		self.posicion_de = posicion_de or (lambda sid: None)
		self.microfono: Microfono | None = None
		self.error_microfono = ""
		self.canal: str | None = None            # canal por el que se habla ahora (None: no se habla)
		self.cod = None
		self.seq = 0
		self._pendientes: list[bytes] = []
		self._inyectadas: collections.deque = collections.deque()
		self.hablantes: dict[tuple, Hablante] = {}
		self.entrantes: collections.deque = collections.deque(maxlen=400)
		self._candado = threading.Lock()
		self.enviadas = 0
		self.al_empezar = None                   # función(nombre, canal) al empezar a oír a alguien
		# Lo oído por canal (tramas sonadas, energía media y de quién): para el registro y las pruebas automáticas.
		self.oido = {c: {"tramas": 0, "energia": 0.0, "de": set()} for c in CANALES}

	# ------------------------------------------------------------------ opciones
	@property
	def activo(self) -> bool:
		return bool(self.cfg.obtener("red.chat_voz", True))

	def silenciados(self) -> set:
		return {str(x).lower() for x in (self.cfg.obtener("red.silenciados", []) or [])}

	def silenciar(self, nombre: str) -> bool:
		"""Silencia o vuelve a oír a un jugador. Devuelve True si queda silenciado."""
		lista = [x for x in (self.cfg.obtener("red.silenciados", []) or []) if str(x).lower() != nombre.lower()]
		silenciado = len(lista) == len(self.cfg.obtener("red.silenciados", []) or [])
		if silenciado:
			lista.append(nombre)
		self.cfg.poner("red.silenciados", lista)
		return silenciado

	# ------------------------------------------------------------------ hablar
	def abrir_microfono(self) -> bool:
		if self.microfono is not None:
			return True
		if not sounddevice_disponible():
			self.error_microfono = "sin_sounddevice"
			return False
		try:
			disp = self.cfg.obtener("red.microfono", "") or None
			self.microfono = Microfono(disp)
			return True
		except Exception as e:
			log.warning("No se pudo abrir el micrófono", exc_info=True)
			self.error_microfono = str(e)
			return False

	def empezar(self, canal: str, sintetica: bool = False) -> bool:
		"""Empieza a hablar por un canal. Con sintetica no se abre el micrófono (pruebas)."""
		if canal not in CANALES or not self.activo:
			return False
		if not sintetica and not self.abrir_microfono():
			return False
		if self.microfono is not None:
			self.microfono.leer()                # tirar lo capturado antes de pulsar
		self.canal = canal
		if self.cod is None:
			self.cod = voz_codec.codificador(self.cfg.obtener("red.codec_voz", "auto"), int(self.cfg.obtener("red.calidad_voz", 20)))
		return True

	def parar(self) -> None:
		if self.canal is not None:
			self._mandar_pendientes(final=True)
		self.canal = None

	def inyectar(self, muestras: np.ndarray) -> None:
		"""Voz sintética en vez del micrófono (pruebas automáticas y prueba de red)."""
		x = np.asarray(muestras, dtype=np.int16)
		for i in range(0, len(x) - MUESTRAS_TRAMA + 1, MUESTRAS_TRAMA):
			self._inyectadas.append(x[i:i + MUESTRAS_TRAMA])

	def _mandar_pendientes(self, final: bool = False) -> None:
		if not self._pendientes or self.canal is None:
			return
		self.enviar({"tipo": "voz", "k": self.canal, "c": self.cod.nombre, "s": self.seq - len(self._pendientes),
					 "d": [base64.b64encode(t).decode("ascii") for t in self._pendientes], "fin": final})
		self.enviadas += len(self._pendientes)
		self._pendientes = []

	def _capturar(self) -> None:
		tramas = []
		if self.microfono is not None:
			tramas = self.microfono.leer()
		while self._inyectadas:
			tramas.append(self._inyectadas.popleft())
		if self.canal is None or self.cod is None:
			return
		ganancia = float(self.cfg.obtener("red.ganancia_microfono", 1.0))
		for t in tramas:
			if ganancia != 1.0:
				t = np.clip(t.astype(np.float32) * ganancia, -32768, 32767).astype(np.int16)
			try:
				self._pendientes.append(self.cod.codificar(t))
			except Exception:
				log.debug("Fallo al codificar voz", exc_info=True)
				continue
			self.seq += 1
			if len(self._pendientes) >= TRAMAS_POR_PAQUETE:
				self._mandar_pendientes()

	# ------------------------------------------------------------------ oír
	def recibir(self, m: dict) -> None:
		"""Un mensaje «voz» del servidor (desde el hilo de red)."""
		self.entrantes.append(m)

	def _tratar(self, m: dict) -> None:
		try:
			sid = int(m.get("de"))
			canal = m.get("k") if m.get("k") in CANALES else "cerca"
			seq = int(m.get("s", 0))
			tramas = [base64.b64decode(x) for x in (m.get("d") or [])[:10] if isinstance(x, str) and len(x) < 3000]
		except (TypeError, ValueError):
			return
		nombre = str(m.get("n", ""))
		if not self.activo or nombre.lower() in self.silenciados():
			return
		clave = (sid, canal)
		h = self.hablantes.get(clave)
		if h is None:
			h = Hablante(self.motor, sid, nombre, canal, str(m.get("c", "adpcm")))
			if h.dec is None:
				log.info("No se puede oír a %s: falta el códec %s", nombre, m.get("c"))
			self.hablantes[clave] = h
			if self.al_empezar is not None:
				try:
					self.al_empezar(nombre, canal)
				except Exception:
					log.debug("Fallo al anunciar quien habla", exc_info=True)
		p = m.get("p")
		pos = tuple(float(v) for v in p[:3]) if isinstance(p, list) and len(p) >= 3 else self.posicion_de(sid)
		h.llega(seq, tramas, pos)

	def actualizar(self, dt: float = 0.0) -> None:
		self._capturar()
		while self.entrantes:
			self._tratar(self.entrantes.popleft())
		vol = float(self.cfg.obtener("audio.volumen_voz_chat", 1.0))
		for clave, h in list(self.hablantes.items()):
			if h.canal == "cerca":
				p = self.posicion_de(h.sid)
				if p is not None:
					h.pos = p
			antes = h.reproducidas, h.energia
			h.actualizar(vol)
			o = self.oido[h.canal]
			o["tramas"] += h.reproducidas - antes[0]
			o["energia"] += h.energia - antes[1]
			if h.reproducidas > antes[0]:
				o["de"].add(h.nombre)
			if h.terminado():
				h.cerrar()
				del self.hablantes[clave]
		self.motor.actualizar_flujos()

	def quien_habla(self) -> list[str]:
		return [h.nombre for h in self.hablantes.values()]

	def cerrar(self) -> None:
		self.parar()
		if self.microfono is not None:
			self.microfono.cerrar()
			self.microfono = None
		for h in self.hablantes.values():
			h.cerrar()
		self.hablantes.clear()
