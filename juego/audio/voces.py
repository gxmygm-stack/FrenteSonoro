"""Voces grabadas de los soldados y del mando: mensajes de radio, órdenes, gritos de combate y avisos del cuartel.

- Frases en data/voces/frases.json; grabaciones en data/voces/<idioma>/<voz>/<clave>.ogg (si falta el idioma, español).
- Voces de un ejército en su idioma, sea cual sea el del juego: data/voces/nacionales/<nación>_<n>/<clave>.ogg.
- Voces: aliado_1..3 y eje_1..3 (cada soldado tiene siempre la misma, según su número) y mando (el cuartel general).
- Cada grabación se carga dos veces: tal cual, para los gritos que suenan en 3D desde quien grita, y «por radio»
  (filtro de banda, saturación suave y estática) para la radio y el mando.
- Si falta una grabación, quien llama lo dice con el lector de pantalla: nunca se pierde un mensaje.
"""
from __future__ import annotations

import numpy as np

from ..nucleo import i18n, registro, rutas
from ..nucleo.cifrado import leer_json
from .motor import SR, MotorAudio, cargar_archivo, leer_en_paralelo

log = registro.log("voces")
VOCES_EQUIPO = {"A": ("aliado_1", "aliado_2", "aliado_3"), "B": ("eje_1", "eje_2", "eje_3")}


def _radio(muestras: np.ndarray, sr: int, seed: int) -> np.ndarray:
	"""Efecto de radio de campaña: paso banda 300-3000 Hz, saturación y un poco de estática."""
	x = muestras.astype(np.float64)
	if x.ndim > 1:
		x = x.mean(axis=1)
	x /= 32768.0
	n = len(x)
	espectro = np.fft.rfft(x)
	f = np.fft.rfftfreq(n, 1.0 / sr)
	espectro[(f < 300) | (f > 3000)] *= 0.05
	y = np.fft.irfft(espectro, n)
	y = np.tanh(y * 3.0) / np.tanh(3.0)
	rng = np.random.default_rng(seed)
	clic = int(0.04 * sr)
	estatica = rng.standard_normal(n + 2 * clic) * 0.025
	out = estatica.copy()
	out[clic:clic + n] += y * 0.85
	out[:clic] += rng.standard_normal(clic) * 0.15 * np.linspace(1, 0, clic)
	out /= max(1e-9, np.abs(out).max()) / 0.9
	return (out * 32767).astype(np.int16)


class Voces:
	def __init__(self, motor: MotorAudio):
		self.motor = motor
		self.frases: dict = {}
		self.disponibles: set[tuple[str, str]] = set()
		self.duraciones: dict = {}
		self.cargar()

	def cargar(self) -> None:
		self.disponibles.clear()
		from ..nucleo import mods
		try:
			self.frases = leer_json(rutas.data() / "voces" / "frases.json").get("frases", {})
		except (OSError, ValueError):
			self.frases = {}
			log.info("No hay frases de voces: se usará el lector de pantalla")
		for c in mods.carpetas("voces"):
			try:
				if (c / "frases.json").exists() or (c / "frases.fsd").exists():
					self.frases.update(leer_json(c / "frases.json").get("frases", {}))
			except (OSError, ValueError):
				log.exception("Frases de mod ilegibles: %s", c)
		idioma = i18n.actual()
		base = rutas.data() / "voces"
		carpeta = base / idioma if (base / idioma).is_dir() else base / "es"
		self._narradores = []
		self._carpeta_narrador = carpeta / "narrador" if (carpeta / "narrador").is_dir() else base / "es" / "narrador"
		carpetas_voz = [carpeta] if carpeta.is_dir() else []
		# 1.4.8: voces de un ejército en su propio idioma (data/voces/nacionales/<nación>_1...): un soldado polaco grita
		# en polaco aunque el juego esté en español o en inglés. Se usan con «voces_nacionales» (juego._voz_soldado).
		for c in [base] + list(mods.carpetas("voces")):
			if (c / "nacionales").is_dir():
				carpetas_voz.append(c / "nacionales")
		for c in mods.carpetas("voces"):
			cm = c / idioma if (c / idioma).is_dir() else c / "es"
			if cm.is_dir():
				carpetas_voz.append(cm)
				if (cm / "narrador").is_dir():
					self._narradores.append(cm / "narrador")
		# Se leen todas a la vez en varios hilos (libsndfile suelta el GIL al decodificar): el arranque pasa de decenas de
		# segundos a muy pocos. La versión «por radio» se prepara al oírla por primera vez (_radio_de).
		lista = []
		for d in sorted(x for cv in carpetas_voz for x in cv.iterdir()):
			if not d.is_dir() or d.name == "narrador":
				continue                         # la narración es larga: se carga al escucharla (narracion)
			for a in sorted(d.iterdir()):
				if a.suffix.lower() in (".ogg", ".wav", ".flac"):
					lista.append((d.name, a))
		self._rutas: dict = {}
		self._radios: set = set()
		n = 0
		for (voz, a), r in zip(lista, leer_en_paralelo([str(a) for _, a in lista])):
			if r is None:
				continue
			muestras, sr = r
			clave = a.stem
			self.motor.registrar(f"voz/{voz}/{clave}", muestras, sr)
			self._rutas[(voz, clave)] = a
			self.duraciones[(voz, clave)] = len(muestras) / float(sr)
			self.disponibles.add((voz, clave))
			n += 1
		log.info("Voces cargadas: %d grabaciones en %s", n, carpeta.name)

	def _radio_de(self, voz: str, clave: str) -> None:
		"""Prepara (una sola vez) la versión por radio de una frase: filtro, saturación y estática."""
		if (voz, clave) in self._radios:
			return
		self._radios.add((voz, clave))
		r = cargar_archivo(str(self._rutas[(voz, clave)]))
		if r is not None:
			semilla = sum(map(ord, voz + clave)) % 9973
			self.motor.registrar(f"radio/{voz}/{clave}", _radio(r[0], r[1], semilla), r[1])


	@staticmethod
	def voz_de(sid: int, equipo: str) -> str:
		lista = VOCES_EQUIPO.get(equipo, VOCES_EQUIPO["A"])
		return lista[int(sid) % len(lista)]

	def tiene(self, voz: str, clave: str) -> bool:
		if voz == "narrador":
			return self._archivo_narracion(clave) is not None
		return (voz, clave) in self.disponibles

	def _archivo_narracion(self, clave: str):
		d = getattr(self, "_carpeta_narrador", None)
		for carpeta in [d] + list(getattr(self, "_narradores", [])):
			if carpeta is None or not carpeta.is_dir():
				continue
			for ext in (".wav", ".ogg", ".flac"):       # una grabación propia en .wav tiene preferencia
				a = carpeta / f"{clave}{ext}"
				if a.exists():
					return a
		return None


	def narracion(self, clave: str) -> str | None:
		"""Carga (si hace falta) una narración larga y devuelve su nombre en el motor, o None si no hay grabación.
		Solo se guarda la última: así no se llena la memoria con media hora de audio."""
		a = self._archivo_narracion(clave)
		if a is None:
			return None
		nombre = "voz/narrador/actual"                  # siempre la misma clave: la nueva reemplaza (y libera) a la anterior
		if getattr(self, "_narracion_cargada", None) != clave:
			r = cargar_archivo(str(a))
			if r is None:
				return None
			self.motor.registrar(nombre, r[0], r[1])
			self._narracion_cargada = clave
		return nombre

	def decir(self, voz: str, clave: str, pos=None, radio: bool = False, volumen: float = 1.0) -> float:
		"""Reproduce una frase. Devuelve su duración en segundos, o 0 si no existe (entonces la dice el lector)."""
		if not self.tiene(voz, clave):
			return 0.0
		if radio:
			self._radio_de(voz, clave)
		nombre = f"{'radio' if radio else 'voz'}/{voz}/{clave}"

		if radio or pos is None:
			self.motor.reproducir(nombre, None, "interfaz", volumen)
		else:
			self.motor.reproducir(nombre, pos, "efectos", volumen, ref=4.0, maximo=120.0)
		return self.duraciones.get((voz, clave), 1.0) + (0.08 if radio else 0.0)

	def texto(self, clave: str) -> str:
		f = self.frases.get(clave, {})
		return i18n.de_dict(f, clave) if f else clave
