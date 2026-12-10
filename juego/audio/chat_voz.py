"""Chat de texto leído con una voz distinta por canal (todos, equipo, escuadra) y con prioridad sobre el juego.

- Con la opción red.chat_lectura en «voces», cada mensaje se sintetiza con una voz de Windows (SAPI 5) en memoria y
  suena por el motor de audio: el canal de escuadra con el filtro de radio de las voces grabadas, los otros limpios.
  Mientras suena, los efectos bajan (el mismo «ducking» que la voz del juego).
- Cada canal tiene su voz (Opciones, Red y comunidad) y un tono distinto, para saber de un vistazo de oído de dónde
  viene el mensaje. Si no hay SAPI o la opción está en «lector», se lee con el lector de pantalla como antes.
- El texto va siempre al historial de mensajes y a la línea braille.
"""
from __future__ import annotations

import queue
import threading
from xml.sax.saxutils import escape

import numpy as np

from ..nucleo import i18n, registro

log = registro.log("chat_voz")
CANALES = ("todos", "equipo", "escuadra")
TONO = {"todos": 0, "equipo": -3, "escuadra": 3}
SR_SAPI = 16000
_voces_cache: dict = {}


def voces_windows() -> list[str]:
	"""Las voces de SAPI instaladas (descripciones). Lista vacía si no hay SAPI."""
	if "lista" in _voces_cache:
		return _voces_cache["lista"]
	lista = []
	try:
		import pythoncom
		import win32com.client
		pythoncom.CoInitialize()
		v = win32com.client.Dispatch("SAPI.SpVoice")
		vs = v.GetVoices()
		lista = [vs.Item(i).GetDescription() for i in range(vs.Count)]
	except Exception:
		log.info("Sin voces de SAPI", exc_info=True)
	_voces_cache["lista"] = lista
	return lista


def voz_automatica(canal: str) -> str:
	"""Una voz del idioma del juego para cada canal (distinta si hay varias)."""
	todas = voces_windows()
	clave = {"es": ("spanish", "español"), "en": ("english", "inglés")}.get(i18n.actual(), ("spanish",))
	propias = [v for v in todas if any(k in v.lower() for k in clave)] or todas
	if not propias:
		return ""
	return propias[CANALES.index(canal) % len(propias)] if canal in CANALES else propias[0]


class LectorChat:
	def __init__(self, app):
		self.app = app
		self.cfg = app.cfg
		self.motor = app.motor
		self._cola: queue.Queue = queue.Queue(maxsize=20)
		self._listos: queue.Queue = queue.Queue()
		self._n = 0
		self._hilo = None
		self.ultimos: list[str] = []              # los últimos mensajes recibidos (para el registro y las pruebas)
		self.sapi_ok = None

	def _usar_voces(self) -> bool:
		return self.cfg.obtener("red.chat_lectura", "voces") == "voces" and not getattr(self.app, "pruebas", False)

	def leer(self, canal: str, quien: str, texto: str) -> None:
		"""Dice un mensaje del chat por su canal."""
		pre = {"todos": i18n.tr("Todos"), "equipo": i18n.tr("Equipo"), "escuadra": i18n.tr("Escuadra")}.get(canal, "")
		completo = f"{pre}, {quien}: {texto}"
		self.ultimos = (self.ultimos + [completo])[-50:]
		voz = self.app.voz
		if not self._usar_voces() or self.sapi_ok is False:
			voz.aviso(completo, 2, 12)
			return
		try:
			voz.historial.append(completo)
		except Exception:
			pass
		if getattr(voz, "mostrar", None):
			try:
				voz.mostrar(completo)
			except Exception:
				pass
		if self._hilo is None:
			self._hilo = threading.Thread(target=self._sintetizar, name="chat_voz", daemon=True)
			self._hilo.start()
		try:
			self._cola.put_nowait((canal, f"{quien}: {texto}", completo))
		except queue.Full:
			voz.aviso(completo, 2, 12)

	def _sintetizar(self) -> None:
		try:
			import pythoncom
			import win32com.client
			pythoncom.CoInitialize()
			sp = win32com.client.Dispatch("SAPI.SpVoice")
			todas = sp.GetVoices()
			self.sapi_ok = True
		except Exception:
			log.info("SAPI no disponible: el chat se leerá con el lector", exc_info=True)
			self.sapi_ok = False
			while True:
				canal, _t, completo = self._cola.get()
				self._listos.put((canal, None, completo))
		while True:
			canal, texto, completo = self._cola.get()
			try:
				nombre = self.cfg.obtener(f"red.voz_chat_{canal}", "") or voz_automatica(canal)
				for i in range(todas.Count):
					if todas.Item(i).GetDescription() == nombre:
						sp.Voice = todas.Item(i)
						break
				ms = win32com.client.Dispatch("SAPI.SpMemoryStream")
				fmt = win32com.client.Dispatch("SAPI.SpAudioFormat")
				fmt.Type = 18                                  # 16 kHz, 16 bits, mono
				ms.Format = fmt
				sp.AudioOutputStream = ms
				sp.Rate = int(self.cfg.obtener("general.velocidad_sapi", 0) or 0)
				sp.Speak(f'<pitch absmiddle="{TONO.get(canal, 0)}"/>' + escape(texto), 8)   # 8: el texto es XML de SAPI
				datos = np.frombuffer(bytes(ms.GetData()), dtype=np.int16).copy()
				self._listos.put((canal, datos, completo))
			except Exception:
				log.warning("No se pudo sintetizar un mensaje del chat", exc_info=True)
				self._listos.put((canal, None, completo))

	def actualizar(self) -> None:
		while True:
			try:
				canal, datos, completo = self._listos.get_nowait()
			except queue.Empty:
				return
			if datos is None or len(datos) == 0:
				self.app.voz.aviso(completo, 2, 12)
				continue
			if canal == "escuadra":
				from .voces import _radio
				datos = _radio(datos, SR_SAPI, self._n)
			self._n += 1
			clave = f"chatvoz/{self._n % 4}"
			self.motor.registrar(clave, datos, SR_SAPI)
			self.motor.reproducir(clave, None, "interfaz", float(self.cfg.obtener("audio.volumen_chat_texto", 0.9)))
			self.motor.al_hablar(len(datos) / SR_SAPI)
