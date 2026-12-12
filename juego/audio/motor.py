"""Motor de audio espacial.

Tres implementaciones con la misma interfaz (``MotorAudio``):

- ``MotorOpenAL``: OpenAL Soft (soft_oal.dll, LGPL) con HRTF binaural. Delante y detrás, arriba y abajo se distinguen
  con auriculares. La mezcla es nativa: Python solo manda posiciones y volúmenes una vez por fotograma.
- ``MotorEstereo``: pygame.mixer con paneo de potencia constante y atenuación detrás. Respaldo si OpenAL no arranca.
- ``MotorNulo``: no suena; para las pruebas y el servidor.

Convención: el juego pasa posiciones del mundo (X este, Y norte, Z arriba, metros). El motor las convierte al
oyente (derecha, delante, arriba) y, para OpenAL, a sus ejes (X derecha, Y arriba, -Z delante) con fuentes relativas
al oyente. La atenuación por distancia y la oclusión las calcula el juego, no OpenAL: así hay un único sitio que
decide cuánto suena cada cosa y no se aplica dos veces.

Categorías con volumen propio: efectos, vehiculos, ambiente, navegacion, interfaz. Las señales de
navegación tienen fuentes reservadas, no se atenúan al hablar y nunca se quitan por falta de fuentes.

Desde la 1.4.0, encima de las categorías está el bus de prioridades de ``mezcla.py`` (ducking, tope de voces por bus,
limitador, supresión y ajuste por oído), la propagación por rutas de ``propagacion.py`` (fuente virtual en la puerta o
la esquina por donde llega el sonido) y, con OpenAL, la elección del HRTF y el limitador de picos de la salida. La API
para el resto del juego:

- ``reproducir(..., bus=None)``: ``bus`` fuerza el bus («critico», «radio», «cuerpo»...); si no, sale de la clave y la
  categoría.
- ``poner_supresion(nivel)``: de 0 a 1; paso bajo general, algo menos de volumen y respiración y latido. Baja sola.
- ``hrtfs()``, ``hrtf_actual()``, ``elegir_hrtf(nombre)``, ``poner_limitador(activo)``: solo hacen algo con OpenAL.
- ``propagador``: lo pone el sonido del mundo con el mapa de la partida; ``propagacion`` lo activa o desactiva.
- ``configurar(app)`` (función del módulo): lleva las opciones de la configuración al motor y a la mezcla.
"""
from __future__ import annotations

import ctypes
import math
import os
import sys
import threading
import time

import numpy as np

from ..mundo import geometria as geo
from ..nucleo import registro, rutas
from ..nucleo.i18n import tr
from .mezcla import Mezcla

log = registro.log("audio")
ALCANCES = {"realista": (1.0, 1.0), "normal": (2.0, 0.7), "lejos": (3.0, 0.5)}   # alcance: (multiplica la distancia de referencia, caída)
GANANCIA_MAX = 4.0           # una fuente puede pasar de 1 (realce de agudos y ganancia por oído); el limitador protege
SR = 44100
CATEGORIAS = ("efectos", "vehiculos", "ambiente", "navegacion", "interfaz")
PRIORIDAD = {"navegacion": 4, "interfaz": 3, "efectos": 2, "vehiculos": 1, "ambiente": 0}
MAX_FUENTES = 56
RESERVADAS_NAV = 8


class Sonido:
	"""Un sonido en marcha."""
	__slots__ = ("id", "clave", "pos", "categoria", "volumen", "tono", "bucle", "relativo", "ref", "maximo", "fuente", "t0", "duracion",
				 "oclusion", "vivo", "prioridad", "_g", "_rel", "seguir", "bus", "_g0", "_fin", "robado", "_hf", "_lf", "_ge", "_te")

	def __init__(self, sid, clave, pos, categoria, volumen, tono, bucle, relativo, ref, maximo, duracion, bus=None, prioridad=None):
		self.id = sid
		self.clave = clave
		self.pos = pos
		self.categoria = categoria
		self.volumen = volumen
		self.tono = tono
		self.bucle = bucle
		self.relativo = relativo          # pos ya es (derecha, delante, arriba) respecto al oyente
		self.ref = ref
		self.maximo = maximo
		self.fuente = None
		self.t0 = time.monotonic()
		self.duracion = duracion
		self.oclusion = 0.0
		self.vivo = True
		self.prioridad = PRIORIDAD.get(categoria, 1) if prioridad is None else prioridad
		self._g = 0.0
		self._rel = (0.0, 1.0, 0.0)
		self._te = 1.0            # factor de tono por la altura (realce de arriba y abajo)
		self.seguir = None
		self.bus = bus
		self._g0 = 0.0            # ganancia antes del bus (para saber qué suena y para el tope de voces)
		self._fin = None          # momento en que empezó a apagarse (robado por el tope de voces)
		self.robado = False       # bucle callado por el tope de voces hasta que haya plaza
		self._hf = 1.0            # agudos (filtro): supresión y ajuste por oído
		self._lf = 1.0            # graves (filtro): realce de agudos por oído
		self._ge = 1.0            # parte de la ganancia que viene del ajuste por oído


def cargar_archivo(ruta: str) -> tuple[np.ndarray, int] | None:
	"""Muestras int16 (mono o estéreo) y frecuencia. Acepta wav, ogg, flac (soundfile) y mp3 si libsndfile lo admite."""
	try:
		import soundfile as sf
		datos, sr = sf.read(ruta, dtype="int16", always_2d=True)
		return datos, sr
	except Exception:
		log.warning("No se pudo leer el sonido %s", ruta, exc_info=True)
		return None


def leer_en_paralelo(rutas: list) -> list:
	"""Decodifica muchos archivos a la vez (en hilos: libsndfile suelta el GIL). Devuelve los resultados en el mismo orden."""
	import os
	from concurrent.futures import ThreadPoolExecutor
	if len(rutas) < 8:
		return [cargar_archivo(r) for r in rutas]
	with ThreadPoolExecutor(max_workers=min(16, (os.cpu_count() or 4))) as hilos:
		return list(hilos.map(cargar_archivo, rutas))


ALERTAS = {
"granada_cae", "bala_pasa", "alarma_daño", "metralla", "latido", "sin_municion", "trampa_punji", "explosion_granada"}


def ecualizar(muestras: np.ndarray, sr: int, modo: str, db: float) -> np.ndarray:
	"""Realza o suaviza la zona de 2 a 6 kHz (pérdida de audición en los agudos, o agudos molestos). Se aplica al cargar
	cada sonido, así que no gasta nada durante la partida."""
	x = muestras.astype(np.float64)
	n = len(x)
	if n < 64:
		return muestras
	f = np.fft.rfftfreq(n, 1.0 / sr)
	ganancia_db = db if modo == "realzar_agudos" else -db
	curva = np.clip((f - 1500.0) / 1500.0, 0.0, 1.0)                   # sube de 1,5 a 3 kHz y se queda
	curva *= np.clip(1.0 - (f - 7000.0) / 4000.0, 0.0, 1.0)            # y vuelve a bajar a partir de 7 kHz
	factor = 10 ** (ganancia_db * curva / 20.0)
	y = np.fft.irfft(np.fft.rfft(x, axis=0) * factor[:, None], n, axis=0)
	pico = np.abs(y).max() or 1.0
	if pico > 32000:
		y *= 32000.0 / pico
	return y.astype(np.int16)


class MotorAudio:

	nombre = "base"
	binaural = False

	def __init__(self):
		self.buffers: dict = {}             # clave -> datos del motor
		self.duraciones: dict = {}
		self.sonidos: dict[int, Sonido] = {}
		self._id = 0
		self.oyente_pos = (0.0, 0.0, 0.0)
		self.oyente_rumbo = 0.0
		self.volumenes = {c: 1.0 for c in CATEGORIAS}
		self.general = 1.0
		self.atenuacion_voz = 1.0           # baja al hablar (ducking)
		self._t_voz = 0.0
		self.mono = False
		self.ocluir = None                  # función(pos) -> 0..1 (cuánto tapa el mundo); la pone el juego
		self.entorno = "campo"
		self.mezcla = Mezcla()              # bus de prioridades, ducking, limitador, supresión y ajuste por oído
		self.propagador = None              # propagacion.Propagador del mapa de la partida; lo pone el sonido del mundo
		self.propagacion = True             # opción audio.propagacion
		self.alcance = "normal"             # 1.4.4: realista, normal o lejos (audio.alcance)
		self.realce_detras = 0.5            # 1.4.3: lo de detrás suena más apagado (0 nada, 0.8 mucho); ayuda a distinguir delante y detrás
		self.realce_altura = 0.03           # 1.4.3: lo de arriba algo más agudo y lo de abajo más grave (variación del tono)
		self.eq_en_carga = None             # motor estéreo: el ajuste de agudos por oído que llevan los sonidos cargados
		self._app = None                    # para bajar la música con el ducking (lo pone configurar)
		self._sup_sid: dict = {}
		self._musica_puesta = -1.0
		self._t_musica = 0.0

	# ------------------------------------------------------------------ registro de sonidos
	def registrar(self, clave: str, muestras: np.ndarray, sr: int = SR) -> None:
		if muestras.ndim == 1:
			muestras = muestras[:, None]
		if getattr(self, "eq_modo", "plana") != "plana" and not clave.startswith(("voz/", "radio/")):
			muestras = ecualizar(muestras, sr, self.eq_modo, getattr(self, "eq_db", 6.0))
		self.duraciones[clave] = len(muestras) / float(sr)
		self._registrar(clave, np.ascontiguousarray(muestras.astype(np.int16)), sr)

	def _registrar(self, clave, muestras, sr) -> None:
		self.buffers[clave] = (muestras, sr)

	def cargar(self, clave: str, ruta: str) -> bool:
		r = cargar_archivo(ruta)
		if r is None:
			return False
		self.registrar(clave, r[0], r[1])
		return True

	def tiene(self, clave: str) -> bool:
		return clave in self.buffers

	# ------------------------------------------------------------------ reproducir
	def reproducir(self, clave: str, pos=None, categoria: str = "efectos", volumen: float = 1.0, tono: float = 1.0, bucle: bool = False,
				   relativo: bool = False, ref: float = 6.0, maximo: float = 600.0, bus: str | None = None) -> int | None:
		if clave not in self.buffers:
			return None
		if categoria == "navegacion":
			tono *= getattr(self, "tono_senales", 1.0)     # señales más graves para quien pierde los agudos
		self._id += 1
		mz = self.mezcla
		bus = bus if bus in mz.buses else mz.bus_de(clave, categoria)
		s = Sonido(self._id, clave, pos, categoria, volumen, tono, bucle, relativo or pos is None, ref, maximo, self.duraciones.get(clave, 1.0),
				   bus, mz.nivel.get(bus, 1))
		if pos is None:
			s.pos = (0.0, 1.0, 0.0)
		self.sonidos[s.id] = s
		self._calcular(s)
		if not self._hacer_sitio(s):
			self.sonidos.pop(s.id, None)
			return None
		self._iniciar(s)
		return s.id

	def _hacer_sitio(self, s: Sonido) -> bool:
		"""Tope de voces por bus: si el bus está lleno, el menos importante y más bajo (puede ser el nuevo) deja su
		plaza. Un sonido suelto se apaga en 40 ms; un bucle se calla hasta que haya plaza. False: el nuevo no suena."""
		tope = self.mezcla.tope(s.bus)
		if tope <= 0:
			return True
		mismos = [o for o in self.sonidos.values() if o.bus == s.bus and o is not s and o._fin is None and not o.robado]
		if len(mismos) < tope:
			return True
		victima = min(mismos + [s], key=lambda o: (o.prioridad, o._g0, o.t0))
		if victima is s:
			if s.bucle:
				s.robado = True
				return True
			return False
		self._robar(victima)
		return True

	def _robar(self, o: Sonido) -> None:
		if o.bucle:
			o.robado = True
		else:
			o._fin = time.monotonic()

	def poner_supresion(self, nivel: float) -> None:
		"""Supresión que siente el jugador (0 a 1), p. ej. cuando le pasan balas cerca. Cierra los agudos de todo lo que no
		es voz, aviso ni orientación, lo baja un poco y sube la respiración y el latido. Baja sola si no se renueva; se
		puede llamar en cada paso con el valor de supresión del soldado o solo cuando pase una bala."""
		self.mezcla.poner_supresion(max(self.mezcla.supresion_objetivo, float(nivel)) if nivel > 0 else 0.0)

	def _supresion_cuerpo(self) -> None:
		"""La respiración y el latido de la supresión: bucles relativos que suben con el nivel aplicado."""
		k = self.mezcla.supresion
		conf = self.mezcla.datos["supresion"]
		for nombre in ("respiracion", "latido"):
			c = conf.get(nombre) or {}
			sid = self._sup_sid.get(nombre)
			vol = float(c.get("volumen", 0.5)) * k
			if k > 0.03 and self.tiene(c.get("clave", nombre)):
				tono = 1.0 + float(c.get("tono_extra", 0.0)) * k
				if not self.sonando(sid):
					self._sup_sid[nombre] = self.reproducir(c.get("clave", nombre), None, "efectos", vol, tono, bucle=True, bus="cuerpo")
				else:
					self.ajustar(sid, vol, tono)
			elif sid is not None:
				self.parar(sid)
				self._sup_sid[nombre] = None

	def mover(self, sid: int | None, pos) -> None:
		s = self.sonidos.get(sid) if sid is not None else None
		if s is not None:
			s.pos = pos

	def ajustar(self, sid: int | None, volumen: float | None = None, tono: float | None = None) -> None:
		s = self.sonidos.get(sid) if sid is not None else None
		if s is None:
			return
		if volumen is not None:
			s.volumen = volumen
		if tono is not None:
			s.tono = tono

	def parar(self, sid: int | None) -> None:
		s = self.sonidos.pop(sid, None) if sid is not None else None
		if s is not None:
			s.vivo = False
			self._detener(s)

	def parar_todo(self, salvo: tuple = ()) -> None:
		for sid in list(self.sonidos):
			if self.sonidos[sid].categoria not in salvo:
				self.parar(sid)

	def sonando(self, sid: int | None) -> bool:
		return sid is not None and sid in self.sonidos

	def oyente(self, pos, rumbo: float) -> None:
		self.oyente_pos = tuple(pos)
		self.oyente_rumbo = rumbo

	def al_hablar(self, segundos: float) -> None:
		self._t_voz = time.monotonic() + min(segundos, 30.0)   # todo lo que dura el mensaje (antes, solo 4 s)

	# ------------------------------------------------------------------ cálculo común
	def _calcular(self, s: Sonido) -> None:
		if s.relativo:
			rel = s.pos
			d = math.sqrt(rel[0] ** 2 + rel[1] ** 2 + rel[2] ** 2)
		else:
			rel = geo.a_relativo(self.oyente_pos, self.oyente_rumbo, s.pos)
			d = math.sqrt(rel[0] ** 2 + rel[1] ** 2 + rel[2] ** 2)
		ocl = 0.0
		if not s.relativo and self.ocluir is not None and s.categoria in ("efectos", "vehiculos") and d > 2:
			ocl = self.ocluir(s.pos)
			prop = self.propagador
			if ocl >= 0.5 and prop is not None and self.propagacion and d < prop.alcance:
				r = prop.calcular(s.pos, self.oyente_pos)
				if r is not None:
					# Llega por la puerta o la esquina: la dirección es la de ese punto y la distancia, la del camino.
					pv, largo, ocl = r
					rv = geo.a_relativo(self.oyente_pos, self.oyente_rumbo, pv)
					dv = math.sqrt(rv[0] ** 2 + rv[1] ** 2 + rv[2] ** 2) or 1.0
					rel = (rv[0] * largo / dv, rv[1] * largo / dv, rv[2] * largo / dv)
					d = largo
		balance = getattr(self, "balance", 0.0)
		if balance and not s.relativo:
			# Equilibrio: la mezcla se desplaza hacia un oído (para quien oye peor por uno de los dos).
			rel = (rel[0] + balance * max(1.0, d * 0.5), rel[1], rel[2])
		# Alcance del sonido (1.4.4): con «normal» las armas, explosiones y vehículos se oyen desde más lejos y caen más
		# despacio; «realista» es la caída física de antes, que dejaba casi todo el combate muy bajo.
		ref, caida = s.ref, 1.0
		if s.categoria in ("efectos", "vehiculos"):
			mult, caida = ALCANCES.get(getattr(self, "alcance", "normal"), ALCANCES["normal"])
			ref *= mult
		if d <= ref:
			aten = 1.0
		else:
			aten = ref / (ref + caida * (d - ref))
			if d > s.maximo:
				aten *= max(0.0, 1 - (d - s.maximo) / (s.maximo * 0.25 + 1))
		rango = getattr(self, "rango", "normal")
		if rango in ("reducido", "nocturno"):
			aten = aten ** (0.7 if rango == "reducido" else 0.55)      # lo lejano y lo flojo se oye más
		s.oclusion = ocl
		duck = 1.0                                     # (bajar al hablar la voz: ahora lo hace el bus de la mezcla)
		if s.clave.split("#")[0] in ALERTAS:
			duck *= getattr(self, "volumen_alertas", 1.0)
		if getattr(self, "simplificar", False) and getattr(self, "en_combate", False) and s.categoria == "ambiente":
			duck *= 0.35                                # simplificar la mezcla: en combate, el ambiente se aparta
		g = s.volumen * self.volumenes.get(s.categoria, 1.0) * self._general_por_fuente() * aten * (1 - 0.55 * ocl) * duck
		if rango == "reducido":
			g = min(0.85, g ** 0.8)                    # compresión suave: menos diferencia entre lo fuerte y lo flojo
		elif rango == "nocturno":
			g = min(0.65, g ** 0.65)                   # para jugar de noche: nada muy fuerte
		elif rango == "completo":
			g = g * 1.1
		g = max(0.0, min(GANANCIA_MAX, g))           # el volumen general puede pasar del 100 %: el limitador evita saturar
		s._rel = rel
		# Bus de prioridades: ducking, limitador, supresión, ajuste por oído y tope de voces.
		mz = self.mezcla
		if s.bus is None:
			s.bus = mz.bus_de(s.clave, s.categoria)
		s._g0 = g
		f = mz.factor(s.bus)
		ge, db = mz.por_oido(rel[0], rel[1], rel[2]) if not self.eq_en_carga else (1.0, 0.0)
		hf = mz.agudos_supresion(s.bus)
		lf = mk = 1.0
		if db > 0:
			lf = 10 ** (-db / 20.0)                     # realzar agudos = bajar graves y subir el conjunto
			mk = 1.0 / lf
		elif db < 0:
			hf *= 10 ** (db / 20.0)
		# Realces de dirección: con un HRTF genérico delante y detrás se confunden y arriba y abajo apenas se notan.
		dd = math.sqrt(rel[0] ** 2 + rel[1] ** 2 + rel[2] ** 2)
		s._te = 1.0
		if dd > 0.3 and s.pos is not None:
			detras = max(0.0, -rel[1] / dd)                # 0 delante o al lado, 1 justo detrás
			if detras and self.realce_detras:
				hf *= 1.0 - self.realce_detras * detras    # como la oreja: de atrás llegan menos agudos
				g *= 1.0 - 0.2 * self.realce_detras * detras
			if self.realce_altura:
				s._te = 1.0 + self.realce_altura * (rel[2] / dd)
		if s._fin is not None:
			f *= max(0.0, 1.0 - (time.monotonic() - s._fin) / 0.04)
		if s.robado:
			f = 0.0
		s._ge = ge
		s._hf, s._lf = hf, lf
		s._g = max(0.0, min(GANANCIA_MAX, g * f * ge * mk))
		mz.anotar(s.bus, g, s._g)

	def _antes_de_actualizar(self, ahora: float) -> None:
		"""Una vez por fotograma: cierra la mezcla del fotograma anterior, devuelve su plaza a los bucles callados por el
		tope de voces si ya cabe, ajusta la música y los sonidos de la supresión."""
		mz = self.mezcla
		mz.atenuacion_habla = self.atenuacion_voz
		mz.fotograma(ahora < self._t_voz, ahora)
		if self.propagador is not None:
			self.propagador.nuevo_fotograma()
		por_bus: dict = {}
		robados: dict = {}
		for s in self.sonidos.values():
			if s.robado:
				robados.setdefault(s.bus, []).append(s)
			elif s._fin is None:
				por_bus[s.bus] = por_bus.get(s.bus, 0) + 1
		for bus, lista in robados.items():
			libres = mz.tope(bus) - por_bus.get(bus, 0)
			for s in sorted(lista, key=lambda o: -o._g0)[:max(0, libres)]:
				s.robado = False
		if self._sup_sid or mz.supresion > 0:
			self._supresion_cuerpo()
		self._bajar_musica(ahora)

	def _bajar_musica(self, ahora: float) -> None:
		musica = getattr(self._app, "musica", None)
		pg = getattr(musica, "pg", None)
		if pg is None:
			return
		objetivo = float(musica.volumen) * self.mezcla.factor_musica
		if abs(objetivo - self._musica_puesta) > 0.01 or (self.mezcla.factor_musica < 0.99 and ahora - self._t_musica > 0.5):
			try:
				pg.mixer.music.set_volume(objetivo)
			except Exception:
				log.debug("No se pudo bajar la música", exc_info=True)
			self._musica_puesta = objetivo
			self._t_musica = ahora

	def _general_por_fuente(self) -> float:
		"""El volumen general entra en cada sonido; el motor OpenAL lo aplica al final, en el oyente (1.4.4)."""
		return self.general

	def estadisticas_propagacion(self) -> dict:
		return self.propagador.estadisticas() if self.propagador is not None else {}

	# HRTF y limitador de la salida: solo el motor OpenAL los tiene; los demás dicen que no.
	def hrtfs(self) -> list[str]:
		return []

	def hrtf_actual(self) -> str:
		return ""

	def elegir_hrtf(self, nombre: str) -> bool:
		return False

	def motivo_hrtf(self) -> str:
		"""Por qué no hay HRTF (para decírselo al jugador), o «» si lo hay."""
		return tr("hace falta el motor envolvente con OpenAL (Opciones, Sonido y música, Motor de sonido)")

	def poner_limitador(self, activo: bool) -> bool:
		return False

	def actualizar(self) -> None:
		ahora = time.monotonic()
		self._antes_de_actualizar(ahora)
		for sid in list(self.sonidos):
			s = self.sonidos.get(sid)
			if s is None:
				continue
			if not s.bucle and ahora - s.t0 > s.duracion / max(s.tono, 0.05) + 0.25:
				self.parar(sid)
				continue
			if s._fin is not None and ahora - s._fin > 0.05:
				self.parar(sid)                          # robado por el tope de voces: ya se ha apagado
				continue
			if s.seguir is not None:
				try:
					p = s.seguir()
					if p is None:
						self.parar(sid)
						continue
					s.pos = p
				except Exception:
					log.debug("Fallo al seguir un sonido", exc_info=True)
			self._calcular(s)
			self._aplicar(s)

	# ------------------------------------------------------------------ a implementar
	def _iniciar(self, s: Sonido) -> None:
		pass

	def _aplicar(self, s: Sonido) -> None:
		pass

	def _detener(self, s: Sonido) -> None:
		pass

	def poner_entorno(self, entorno: str) -> None:
		self.entorno = entorno

	def cerrar(self) -> None:
		self.parar_todo()


	# ------------------------------------------------------------------ flujos (1.4.0: chat de voz y voces sintetizadas)
	# Un flujo es una fuente que recibe audio a trozos mientras suena (la voz de otro jugador). Se añadió al final de
	# la clase para no tocar lo anterior. Uso: fid = abrir_flujo(16000); encolar_flujo(fid, int16); colocar_flujo(fid,
	# pos); actualizar_flujos() en cada fotograma; cerrar_flujo(fid). pos None: suena en el centro (radio).
	def abrir_flujo(self, sr: int = 16000) -> int:
		fl = self.__dict__.setdefault("flujos", {})
		self._id += 1
		fl[self._id] = {"sr": int(sr), "cola": [], "pendiente": 0, "reproducido": 0, "energia": 0.0, "pos": None, "volumen": 1.0, "ref": 4.0,
						"maximo": 120.0, "t": time.monotonic(), "fuente": None, "buffers": [], "canal": None}
		return self._id

	def encolar_flujo(self, fid: int, muestras) -> None:
		f = self.__dict__.get("flujos", {}).get(fid)
		if f is None or muestras is None or len(muestras) == 0:
			return
		x = np.ascontiguousarray(np.asarray(muestras, dtype=np.int16).reshape(-1))
		f["energia"] += float(np.abs(x.astype(np.float32)).sum())
		f["cola"].append(x)
		f["pendiente"] += len(x)

	def colocar_flujo(self, fid: int, pos=None, volumen: float = 1.0, ref: float = 4.0, maximo: float = 120.0) -> None:
		f = self.__dict__.get("flujos", {}).get(fid)
		if f is not None:
			f.update(pos=None if pos is None else tuple(pos), volumen=float(volumen), ref=float(ref), maximo=float(maximo))

	def pendiente_flujo(self, fid: int) -> float:
		"""Segundos de audio que quedan por sonar en el flujo."""
		f = self.__dict__.get("flujos", {}).get(fid)
		return f["pendiente"] / float(f["sr"]) if f else 0.0

	def datos_flujo(self, fid: int) -> dict:
		"""Cuánto ha sonado (muestras) y la energía total recibida: para las pruebas y el registro."""
		f = self.__dict__.get("flujos", {}).get(fid)
		return {"reproducido": f["reproducido"], "energia": f["energia"], "pendiente": f["pendiente"]} if f else {}

	def _ganancia_flujo(self, f: dict):
		"""La ganancia y la posición relativa de un flujo, con la misma cuenta que los demás sonidos."""
		s = Sonido(0, "flujo", f["pos"] if f["pos"] is not None else (0.0, 1.0, 0.0), "voz", f["volumen"], 1.0, True, f["pos"] is None, f["ref"],
				   f["maximo"], 1.0)
		self._calcular(s)
		ocl = 0.0
		if f["pos"] is not None and self.ocluir is not None:
			try:
				ocl = float(self.ocluir(f["pos"]))
			except Exception:
				ocl = 0.0
		return s._g * (1 - 0.55 * ocl), s._rel, ocl

	def actualizar_flujos(self) -> None:
		"""Sin tarjeta de sonido: el audio «suena» al ritmo del reloj."""
		ahora = time.monotonic()
		for f in self.__dict__.get("flujos", {}).values():
			n = int((ahora - f["t"]) * f["sr"])
			f["t"] = ahora
			while n > 0 and f["cola"]:
				x = f["cola"][0]
				if len(x) <= n:
					f["cola"].pop(0)
					n -= len(x)
					f["reproducido"] += len(x)
					f["pendiente"] -= len(x)
				else:
					f["cola"][0] = x[n:]
					f["reproducido"] += n
					f["pendiente"] -= n
					n = 0

	def cerrar_flujo(self, fid: int) -> None:
		self.__dict__.get("flujos", {}).pop(fid, None)


class MotorNulo(MotorAudio):
	nombre = "nulo"

	def actualizar(self) -> None:
		ahora = time.monotonic()
		for sid in [k for k, s in self.sonidos.items() if not s.bucle and ahora - s.t0 > s.duracion + 0.25]:
			self.parar(sid)


# ====================================================================== OpenAL Soft
AL_POSITION, AL_GAIN, AL_PITCH, AL_LOOPING, AL_BUFFER, AL_SOURCE_STATE = 0x1004, 0x100A, 0x1003, 0x1007, 0x1009, 0x1010
AL_PLAYING, AL_SOURCE_RELATIVE, AL_FORMAT_MONO16, AL_FORMAT_STEREO16, AL_NONE = 0x1012, 0x202, 0x1101, 0x1103, 0
ALC_HRTF_SOFT, ALC_HRTF_STATUS_SOFT, ALC_FREQUENCY = 0x1992, 0x1993, 0x1007
AL_DIRECT_FILTER, AL_FILTER_TYPE, AL_FILTER_LOWPASS, AL_LOWPASS_GAIN, AL_LOWPASS_GAINHF = 0x20005, 0x8001, 0x0001, 0x0001, 0x0002
AL_EFFECT_TYPE, AL_EFFECT_REVERB, AL_EFFECTSLOT_EFFECT, AL_EFFECTSLOT_GAIN, AL_AUXILIARY_SEND_FILTER = 0x8001, 0x0001, 0x0001, 0x0002, 0x20006
AL_REVERB_GAIN, AL_REVERB_GAINHF, AL_REVERB_DECAY_TIME, AL_REVERB_REFLECTIONS_GAIN, AL_REVERB_LATE_REVERB_GAIN = 0x0003, 0x0004, 0x0005, 0x0007, 0x0009
AL_SOURCE_SPATIALIZE_SOFT = 0x1214
AL_FILTER_BANDPASS, AL_BANDPASS_GAIN, AL_BANDPASS_GAINLF, AL_BANDPASS_GAINHF, AL_MAX_GAIN = 0x0003, 0x0001, 0x0002, 0x0003, 0x100E
ALC_NUM_HRTF_SPECIFIERS_SOFT, ALC_HRTF_SPECIFIER_SOFT, ALC_HRTF_ID_SOFT, ALC_OUTPUT_LIMITER_SOFT = 0x1994, 0x1995, 0x1996, 0x199A
# ALC_SOFT_loopback (1.4.4): OpenAL calcula el sonido con HRTF en estéreo y el juego lo saca por SDL, que lo convierte
# al formato del dispositivo. Así el sonido binaural funciona aunque Windows solo deje abrir el dispositivo en 7.1.
ALC_FORMAT_CHANNELS_SOFT, ALC_FORMAT_TYPE_SOFT, ALC_STEREO_SOFT, ALC_SHORT_SOFT = 0x1990, 0x1991, 0x1501, 0x1402
ALC_HRTF_UNSUPPORTED_FORMAT_SOFT = 5
AUDIO_S16LSB = 0x8010
_LlamadaSDL = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int)


class _EspecificacionSDL(ctypes.Structure):
	"""SDL_AudioSpec de SDL2."""
	_fields_ = [("freq", ctypes.c_int), ("format", ctypes.c_uint16), ("channels", ctypes.c_uint8), ("silence", ctypes.c_uint8),
				("samples", ctypes.c_uint16), ("padding", ctypes.c_uint16), ("size", ctypes.c_uint32), ("callback", _LlamadaSDL),
				("userdata", ctypes.c_void_p)]

FRECUENCIA_JUEGO = 48000             # la del cálculo propio (SDL convierte si el dispositivo usa otra)
BLOQUE_JUEGO = 1024                  # muestras por entrega a SDL: unos 21 ms
HRTF_DE_SERIE = "Built-In HRTF"     # el que trae OpenAL Soft dentro (SADIE II, sujeto D1)
# ambiente -> (eco, cola en s, brillo, primeras reflexiones, cola)
ENTORNOS = {
	"campo": (0.05, 0.8, 0.5, 0.02, 0.6), "desierto": (0.03, 0.6, 0.6, 0.01, 0.5), "costa": (0.05, 0.9, 0.5, 0.02, 0.6),
	"mar": (0.04, 0.7, 0.5, 0.01, 0.5), "bosque": (0.14, 1.4, 0.35, 0.05, 0.9), "pueblo": (0.22, 1.3, 0.7, 0.10, 1.0),
	"puerto": (0.26, 1.8, 0.7, 0.10, 1.1), "base": (0.15, 1.2, 0.6, 0.06, 0.9), "aerodromo": (0.08, 1.0, 0.6, 0.03, 0.7),
	"playa": (0.04, 0.8, 0.5, 0.02, 0.5), "interior": (0.42, 0.6, 0.6, 0.35, 0.9), "cabina": (0.10, 0.25, 0.5, 0.2, 0.4),
	"nieve": (0.06, 0.7, 0.3, 0.02, 0.5), "selva": (0.16, 1.2, 0.3, 0.06, 0.9), "ruinas": (0.30, 1.9, 0.6, 0.14, 1.2),
	"montana": (0.20, 2.6, 0.5, 0.08, 1.3), "volcan": (0.06, 1.0, 0.5, 0.03, 0.7),
}



def ruta_dll() -> str:
	cands = []
	if getattr(sys, "frozen", False):
		b = os.path.dirname(os.path.abspath(sys.executable))
		cands += [os.path.join(b, "lib", "soft_oal.dll"), os.path.join(b, "soft_oal.dll")]
	cands.append(str(rutas.terceros() / "openal_soft" / "soft_oal.dll"))
	return next((c for c in cands if os.path.exists(c)), "")


def carpeta_hrtf():
	"""data/hrtf: los HRTF de serie del juego (herramientas/crear_hrtf.py) y los que ponga el jugador (archivos .mhr)."""
	return rutas.data() / "hrtf"


AJUSTE_VOLUMEN_HRTF_DB = 3            # lo que baja el reparto binaural (volume-adjust de OpenAL Soft, solo con HRTF)
GANANCIA_SALIDA_DB = 6.0              # nivel de salida del juego (oyente); medido con herramientas/medir_volumen.py


def preparar_config_openal(estereo: bool = False) -> str:
	"""Escribe data/config/alsoft_frente.ini para que OpenAL Soft busque HRTF también en data/hrtf y lo señala con
	ALSOFT_CONF, que OpenAL Soft lee al cargarse (por eso va antes de cargar la DLL). Si el jugador ya tiene su propio
	ALSOFT_CONF, se respeta. Devuelve la ruta usada o «»."""
	if os.environ.get("ALSOFT_CONF"):
		return os.environ["ALSOFT_CONF"]
	try:
		carpeta = carpeta_hrtf()
		ini = rutas.config() / "alsoft_frente.ini"
		texto = ("# Lo escribe Frente Sonoro al arrancar (juego/audio/motor.py). No hace falta tocarlo.\n[general]\n"
				 f"hrtf-paths = {carpeta.as_posix()},\ndefault-hrtf = {HRTF_DE_SERIE}\n")
		if estereo:
			# Compensa lo que baja el nivel al repartir cada sonido con el HRTF (informe de volumen bajo, 1.4.4).
			if not os.environ.get("FRENTESONORO_SIN_AJUSTE_HRTF"):
				texto += f"volume-adjust = {AJUSTE_VOLUMEN_HRTF_DB}\n"
			# El HRTF solo funciona con salida estéreo: con auriculares USB «7.1» o Windows en 5.1, OpenAL Soft sacaría
			# sonido envolvente sin HRTF y delante y detrás sonarían casi igual. Se fuerza estéreo para auriculares.
			texto += "channels = stereo\nstereo-mode = headphones\n"
		if not ini.exists() or ini.read_text(encoding="utf-8") != texto:
			ini.write_text(texto, encoding="utf-8")
		os.environ["ALSOFT_CONF"] = str(ini)
		return str(ini)
	except Exception:
		log.debug("No se pudo preparar la configuración de OpenAL Soft", exc_info=True)
		return ""


def _cargar_al(ruta: str, estereo: bool = False):
	preparar_config_openal(estereo)
	al = ctypes.CDLL(ruta)
	vp, ci, cu, cf = ctypes.c_void_p, ctypes.c_int, ctypes.c_uint, ctypes.c_float
	firmas = {
		"alcOpenDevice": (vp, [ctypes.c_char_p]), "alcCloseDevice": (ctypes.c_char, [vp]), "alcCreateContext": (vp, [vp, ctypes.POINTER(ci)]),
		"alcMakeContextCurrent": (ctypes.c_char, [vp]), "alcDestroyContext": (None, [vp]), "alcGetIntegerv": (None, [vp, ci, ci, ctypes.POINTER(ci)]),
		"alGetError": (ci, []), "alDistanceModel": (None, [ci]),
		"alGenSources": (None, [ci, ctypes.POINTER(cu)]), "alDeleteSources": (None, [ci, ctypes.POINTER(cu)]),
		"alGenBuffers": (None, [ci, ctypes.POINTER(cu)]), "alDeleteBuffers": (None, [ci, ctypes.POINTER(cu)]),
		"alBufferData": (None, [cu, ci, vp, ci, ci]), "alSourcei": (None, [cu, ci, ci]), "alSourcef": (None, [cu, ci, cf]),
		"alSource3f": (None, [cu, ci, cf, cf, cf]), "alListenerf": (None, [ci, cf]), "alGetSourcei": (None, [cu, ci, ctypes.POINTER(ci)]),
		"alSourcePlay": (None, [cu]), "alSourceStop": (None, [cu]), "alSourceRewind": (None, [cu]),
	}
	for n, (res, args) in firmas.items():
		f = getattr(al, n)
		f.restype, f.argtypes = res, args
	efx = {"alGenFilters": (None, [ci, ctypes.POINTER(cu)]), "alDeleteFilters": (None, [ci, ctypes.POINTER(cu)]), "alFilteri": (None, [cu, ci, ci]),
		   "alFilterf": (None, [cu, ci, cf]), "alGenEffects": (None, [ci, ctypes.POINTER(cu)]), "alDeleteEffects": (None, [ci, ctypes.POINTER(cu)]),
		   "alEffecti": (None, [cu, ci, ci]), "alEffectf": (None, [cu, ci, cf]), "alGenAuxiliaryEffectSlots": (None, [ci, ctypes.POINTER(cu)]),
		   "alDeleteAuxiliaryEffectSlots": (None, [ci, ctypes.POINTER(cu)]), "alAuxiliaryEffectSloti": (None, [cu, ci, ci]),
		   "alAuxiliaryEffectSlotf": (None, [cu, ci, cf]), "alSource3i": (None, [cu, ci, ci, ci, ci])}
	al.con_efx = True
	for n, (res, args) in efx.items():
		try:
			f = getattr(al, n)
			f.restype, f.argtypes = res, args
		except AttributeError:
			al.con_efx = False
	# ALC_SOFT_HRTF (lista y elección de HRTF) y ALC_SOFT_output_limiter: si la DLL no las tiene, no se ofrecen.
	al.con_loopback = True
	for n, (res, args) in {"alcLoopbackOpenDeviceSOFT": (vp, [ctypes.c_char_p]), "alcIsRenderFormatSupportedSOFT": (ctypes.c_char, [vp, ci, ci, ci]),
						   "alcRenderSamplesSOFT": (None, [vp, vp, ci])}.items():
		try:
			f = getattr(al, n)
			f.restype, f.argtypes = res, args
		except AttributeError:
			al.con_loopback = False
	al.con_hrtf = True
	for n, (res, args) in {"alcGetString": (ctypes.c_char_p, [vp, ci]), "alcGetStringiSOFT": (ctypes.c_char_p, [vp, ci, ci]),
						   "alcResetDeviceSOFT": (ctypes.c_char, [vp, ctypes.POINTER(ci)])}.items():
		try:
			f = getattr(al, n)
			f.restype, f.argtypes = res, args
		except AttributeError:
			al.con_hrtf = False
	return al


class MotorOpenAL(MotorAudio):
	nombre = "openal"
	_filtro_lowpass = False

	# ------------------------------------------------------------------ HRTF y limitador (ALC_SOFT_HRTF, ALC_SOFT_output_limiter)
	def _atributos(self):
		lista = []
		if getattr(self, "por_el_juego", False):
			lista += [ALC_FORMAT_CHANNELS_SOFT, ALC_STEREO_SOFT, ALC_FORMAT_TYPE_SOFT, ALC_SHORT_SOFT, ALC_FREQUENCY, FRECUENCIA_JUEGO]
		lista += [ALC_HRTF_SOFT, 1 if self._hrtf_pedido else 0]
		if self._hrtf_pedido and self._hrtf_id >= 0:
			lista += [ALC_HRTF_ID_SOFT, self._hrtf_id]
		lista += [ALC_OUTPUT_LIMITER_SOFT, 1 if self._limitador else 0, 0]
		return (ctypes.c_int * len(lista))(*lista)

	def _leer_estado(self) -> None:
		v = ctypes.c_int(0)
		self.al.alcGetIntegerv(self.dev, ALC_HRTF_STATUS_SOFT, 1, ctypes.byref(v))
		self.hrtf_estado = v.value
		self.binaural = v.value in (1, 3, 4)          # activado, obligado o auriculares detectados

	def hrtfs(self) -> list[str]:
		"""Los HRTF que ofrece OpenAL Soft: el de serie y los .mhr de data/hrtf (y de %AppData%\\openal\\hrtf)."""
		if not getattr(self.al, "con_hrtf", False):
			return []
		n = ctypes.c_int(0)
		self.al.alcGetIntegerv(self.dev, ALC_NUM_HRTF_SPECIFIERS_SOFT, 1, ctypes.byref(n))
		out = []
		for i in range(max(0, n.value)):
			b = self.al.alcGetStringiSOFT(self.dev, ALC_HRTF_SPECIFIER_SOFT, i)
			out.append(b.decode("utf-8", "replace") if b else f"HRTF {i + 1}")
		return out

	def _indice_hrtf(self, nombre: str) -> int:
		lista = self.hrtfs()
		return lista.index(nombre) if nombre in lista else (lista.index(HRTF_DE_SERIE) if HRTF_DE_SERIE in lista else -1)

	def motivo_hrtf(self) -> str:
		if self.binaural:
			return ""
		if not self._hrtf_pedido:
			return tr("está desactivado en Opciones, Sonido y música, HRTF binaural")
		return {2: tr("la configuración de OpenAL Soft del equipo lo impide (archivo alsoft.ini)"),
				5: tr("la salida de sonido de Windows no es estéreo. Elige «a través del juego» en Opciones, Sonido y música, Salida del sonido 3D, o pon tus auriculares como estéreo en Windows, y vuelve a abrir el juego")
				}.get(getattr(self, "hrtf_estado", 0), tr("OpenAL Soft no lo ha podido activar con este dispositivo de sonido"))

	def hrtf_actual(self) -> str:
		if not getattr(self.al, "con_hrtf", False) or not self.binaural:
			return ""
		b = self.al.alcGetString(self.dev, ALC_HRTF_SPECIFIER_SOFT)
		return b.decode("utf-8", "replace") if b else ""

	def _reiniciar(self) -> bool:
		"""alcResetDeviceSOFT: cambia HRTF o limitador sin cerrar el contexto (los sonidos siguen)."""
		if not getattr(self.al, "con_hrtf", False):
			return False
		with self._cerrojo:                      # que el hilo de audio no calcule mientras OpenAL se reinicia
			ok = bool(ord(self.al.alcResetDeviceSOFT(self.dev, self._atributos())))
		self._leer_estado()
		log.info("OpenAL reiniciado: %s, HRTF %s, limitador %s", "bien" if ok else "con fallo", self.hrtf_actual() or "no", self._limitador)
		return ok

	def elegir_hrtf(self, nombre: str) -> bool:
		"""Pone el HRTF de ese nombre («» o desconocido: el de serie). False si no se pudo o no hay HRTF."""
		if not self._hrtf_pedido:
			return False
		i = self._indice_hrtf(nombre or HRTF_DE_SERIE)
		if i < 0:
			return False
		self._hrtf_id = i
		return self._reiniciar() and self.binaural

	def poner_limitador(self, activo: bool) -> bool:
		activo = bool(activo)
		if activo == self._limitador:
			return True
		self._limitador = activo
		return self._reiniciar()

	def limitador_salida(self) -> bool:
		v = ctypes.c_int(0)
		self.al.alcGetIntegerv(self.dev, ALC_OUTPUT_LIMITER_SOFT, 1, ctypes.byref(v))
		return v.value == 1

	# ------------------------------------------------------------------ apertura: directa o con el cálculo por el juego
	def _abrir_directo(self) -> None:
		al = self.al
		self.por_el_juego = False
		self.dev = al.alcOpenDevice(None)
		if not self.dev:
			raise OSError("OpenAL no ha podido abrir el dispositivo de sonido")
		# Con HRTF de más en data/hrtf, OpenAL Soft cogería el primero de la lista: se pide el elegido (o el de serie).
		self._hrtf_id = self._indice_hrtf(self._hrtf_nombre or HRTF_DE_SERIE)
		self.ctx = al.alcCreateContext(self.dev, self._atributos())
		if not self.ctx or not al.alcMakeContextCurrent(self.ctx):
			al.alcCloseDevice(self.dev)
			raise OSError("OpenAL no ha podido crear el contexto")
		self._leer_estado()

	def _cerrar_dispositivo(self) -> None:
		al = self.al
		if self._sdl is not None:
			self._cerrando = True                # el hilo de audio deja de calcular y entrega silencio
			try:
				# Por ctypes: la llamada suelta el intérprete mientras SDL espera a que acabe la entrega en curso.
				# Con pygame._sdl2 se quedaba bloqueado: el hilo de audio esperaba al intérprete y este a SDL.
				self._sdl_lib.SDL_PauseAudioDevice(self._sdl, 1)
				self._sdl_lib.SDL_CloseAudioDevice(self._sdl)
			except Exception:
				log.debug("No se pudo cerrar la salida de SDL", exc_info=True)
			self._sdl = None
		al.alcMakeContextCurrent(None)
		if self.ctx:
			al.alcDestroyContext(self.ctx)
		if self.dev:
			al.alcCloseDevice(self.dev)
		self.ctx = self.dev = None

	def _abrir_por_el_juego(self, con_salida: bool = True) -> None:
		"""ALC_SOFT_loopback: OpenAL calcula el estéreo binaural y el juego lo entrega a SDL (o lo lee la medición)."""
		al = self.al
		if not getattr(al, "con_loopback", False):
			raise OSError("Esta OpenAL Soft no tiene ALC_SOFT_loopback")
		self.dev = al.alcLoopbackOpenDeviceSOFT(None)
		if not self.dev or not ord(al.alcIsRenderFormatSupportedSOFT(self.dev, FRECUENCIA_JUEGO, ALC_STEREO_SOFT, ALC_SHORT_SOFT)):
			raise OSError("OpenAL no puede calcular estéreo de 16 bits a 48 kHz")
		self.por_el_juego = True
		self._hrtf_id = self._indice_hrtf(self._hrtf_nombre or HRTF_DE_SERIE)
		self.ctx = al.alcCreateContext(self.dev, self._atributos())
		if not self.ctx or not al.alcMakeContextCurrent(self.ctx):
			al.alcCloseDevice(self.dev)
			raise OSError("OpenAL no ha podido crear el contexto del cálculo por el juego")
		self._leer_estado()
		if con_salida:
			self._abrir_sdl()

	def _abrir_sdl(self) -> None:
		"""Abre una salida de audio de SDL (la de pygame-ce) que pide el estéreo a OpenAL. SDL lo convierte al formato
		del dispositivo: en uno de 7.1 va a los canales delanteros izquierdo y derecho."""
		import pygame
		lib = ctypes.CDLL(os.path.join(os.path.dirname(pygame.__file__), "SDL2.dll"))
		lib.SDL_OpenAudioDevice.restype = ctypes.c_uint32
		lib.SDL_OpenAudioDevice.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.POINTER(_EspecificacionSDL), ctypes.POINTER(_EspecificacionSDL), ctypes.c_int]
		lib.SDL_PauseAudioDevice.argtypes = [ctypes.c_uint32, ctypes.c_int]
		lib.SDL_CloseAudioDevice.argtypes = [ctypes.c_uint32]
		lib.SDL_GetError.restype = ctypes.c_char_p
		if not pygame.get_init():
			pygame.init()
		self._llamada = _LlamadaSDL(self._entregar)          # se guarda: si se pierde, SDL llamaría a memoria liberada
		pedido, obtenido = _EspecificacionSDL(), _EspecificacionSDL()
		pedido.freq, pedido.format, pedido.channels, pedido.samples = FRECUENCIA_JUEGO, AUDIO_S16LSB, 2, BLOQUE_JUEGO
		pedido.callback = self._llamada
		ident = lib.SDL_OpenAudioDevice(None, 0, ctypes.byref(pedido), ctypes.byref(obtenido), 0)
		if not ident:
			raise OSError("SDL no ha podido abrir la salida de audio: " + (lib.SDL_GetError() or b"").decode("utf-8", "replace"))
		self._sdl_lib, self._sdl = lib, ident
		self._cerrando = False
		lib.SDL_PauseAudioDevice(ident, 0)

	def _entregar(self, _datos, flujo, largo) -> None:
		"""Lo llama SDL desde su hilo de audio: OpenAL escribe el siguiente trozo de estéreo directamente en su búfer."""
		try:
			if self._cerrando or not self._cerrojo.acquire(timeout=0.004):
				ctypes.memset(flujo, 0, largo)       # cerrando o reiniciando: silencio
				return
			try:
				self.al.alcRenderSamplesSOFT(self.dev, flujo, largo // 4)
			finally:
				self._cerrojo.release()
			self.entregas += 1
		except Exception:
			ctypes.memset(flujo, 0, largo)             # nunca un error en el hilo de audio: silencio

	def calcular_muestras(self, n: int) -> np.ndarray:
		"""Sin salida de SDL (medición del volumen): las siguientes n muestras estéreo de 16 bits, como (n, 2)."""
		buf = np.zeros((int(n), 2), dtype=np.int16)
		if n > 0:
			self.al.alcRenderSamplesSOFT(self.dev, buf.ctypes.data, int(n))
		return buf

	def __init__(self, hrtf: bool = True, hrtf_nombre: str = "", limitador: bool = True, salida: str = "auto"):
		"""salida: «auto» (directa; si con HRTF Windows no da estéreo, cálculo por el juego), «directa», «juego» o
		«medicion» (cálculo por el juego sin sonar: lo lee calcular_muestras)."""
		super().__init__()
		ruta = ruta_dll()
		if not ruta:
			raise OSError("No se encuentra soft_oal.dll")
		self.al = _cargar_al(ruta, estereo=bool(hrtf))
		al = self.al
		self._hrtf_pedido = bool(hrtf)
		self._limitador = bool(limitador)
		self._hrtf_nombre = hrtf_nombre
		self._sdl = None
		self._sdl_lib = None
		self._cerrando = False
		self._cerrojo = threading.Lock()
		self.ctx = self.dev = None
		self.entregas = 0
		self.por_el_juego = False
		self.motivo_salida = ""
		if salida in ("juego", "medicion") and getattr(al, "con_loopback", False):
			try:
				self._abrir_por_el_juego(con_salida=salida == "juego")
				self.motivo_salida = "elegido en Opciones" if salida == "juego" else "medición"
			except Exception:
				log.warning("No se pudo calcular el sonido por el juego; salida directa", exc_info=True)
				self._cerrar_dispositivo()
		if self.dev is None:
			self._abrir_directo()
			if salida == "auto" and hrtf and self.hrtf_estado == ALC_HRTF_UNSUPPORTED_FORMAT_SOFT and getattr(al, "con_loopback", False):
				# El dispositivo solo se abre en 5.1 o 7.1 (auriculares de juego, SteelSeries Sonar...): el HRTF lo calcula el juego.
				log.info("La salida de Windows no es estéreo: el sonido binaural se calcula en el juego y se entrega por SDL")
				self._cerrar_dispositivo()
				try:
					self._abrir_por_el_juego()
					self.motivo_salida = "la salida de Windows no es estéreo"
				except Exception:
					log.warning("No se pudo calcular el sonido por el juego; se queda la salida directa sin HRTF", exc_info=True)
					self._cerrar_dispositivo()
					self._abrir_directo()
		al.alDistanceModel(AL_NONE)
		self.libres: list[int] = []
		self.filtros: dict[int, int] = {}
		for _ in range(MAX_FUENTES):
			f = ctypes.c_uint()
			al.alGenSources(1, ctypes.byref(f))
			if al.alGetError() != 0 or not f.value:
				break
			al.alSourcei(f.value, AL_SOURCE_RELATIVE, 1)
			al.alSourcef(f.value, AL_MAX_GAIN, GANANCIA_MAX)
			al.alGetError()
			self.libres.append(f.value)
			if al.con_efx:
				# Pasa banda: agudos (oclusión, supresión, suavizar por oído) y graves (realzar agudos por oído).
				fl = ctypes.c_uint()
				al.alGenFilters(1, ctypes.byref(fl))
				if fl.value:
					al.alFilteri(fl.value, AL_FILTER_TYPE, AL_FILTER_BANDPASS)
					if al.alGetError() != 0:
						al.alFilteri(fl.value, AL_FILTER_TYPE, AL_FILTER_LOWPASS)
						self._filtro_lowpass = True
					self.filtros[f.value] = fl.value
				al.alGetError()
		self.total_fuentes = len(self.libres)
		self._slot = self._efecto = 0
		if al.con_efx:
			try:
				e, sl = ctypes.c_uint(), ctypes.c_uint()
				al.alGenEffects(1, ctypes.byref(e))
				al.alGenAuxiliaryEffectSlots(1, ctypes.byref(sl))
				if e.value and sl.value and al.alGetError() == 0:
					al.alEffecti(e.value, AL_EFFECT_TYPE, AL_EFFECT_REVERB)
					self._efecto, self._slot = e.value, sl.value
					self.poner_entorno("campo")
			except Exception:
				log.debug("Sin eco EFX", exc_info=True)
		log.info("OpenAL listo: binaural=%s fuentes=%d eco=%s salida=%s", self.binaural, self.total_fuentes, bool(self._slot),
				 f"por el juego ({self.motivo_salida})" if self.por_el_juego else "directa")

	def _registrar(self, clave, muestras, sr) -> None:
		al = self.al
		if muestras.shape[1] > 1:
			muestras = (muestras.astype(np.int32).mean(axis=1)).astype(np.int16)[:, None]   # mono: se puede situar en 3D
		datos = np.ascontiguousarray(muestras[:, 0])
		b = ctypes.c_uint()
		al.alGenBuffers(1, ctypes.byref(b))
		al.alBufferData(b.value, AL_FORMAT_MONO16, datos.ctypes.data, datos.nbytes, int(sr))
		if al.alGetError() != 0:
			log.warning("OpenAL no ha aceptado el sonido %s", clave)
			return
		viejo = self.buffers.get(clave)
		self.buffers[clave] = (b.value, datos)          # los datos se guardan: OpenAL Soft copia, pero así no hay dudas
		if viejo:
			al.alDeleteBuffers(1, ctypes.byref(ctypes.c_uint(viejo[0])))

	def _tomar_fuente(self, s: Sonido) -> int | None:
		reservar = RESERVADAS_NAV if s.categoria != "navegacion" else 0
		if len(self.libres) > reservar:
			return self.libres.pop()
		# Sin fuentes: quitar el sonido menos importante y más bajo que tenga una (nunca uno de navegación).
		peor = None
		for o in self.sonidos.values():
			if o.fuente is None or o is s or o.categoria == "navegacion":
				continue
			if o.prioridad <= s.prioridad and (peor is None or (o.prioridad, o._g) < (peor.prioridad, peor._g)):
				peor = o
		if peor is None or (peor.prioridad == s.prioridad and peor._g > s._g):
			return None
		self._soltar(peor)
		return self.libres.pop() if self.libres else None

	def _soltar(self, s: Sonido) -> None:
		if s.fuente is not None:
			self.al.alSourceStop(s.fuente)
			self.al.alSourcei(s.fuente, AL_BUFFER, 0)
			self.libres.append(s.fuente)
			s.fuente = None

	def _iniciar(self, s: Sonido) -> None:
		if s._g < 0.003 and not s.bucle:
			return
		f = self._tomar_fuente(s)
		if f is None:
			return
		al = self.al
		s.fuente = f
		al.alSourcei(f, AL_BUFFER, self.buffers[s.clave][0])
		al.alSourcei(f, AL_LOOPING, 1 if s.bucle else 0)
		if self._slot:
			al.alSource3i(f, AL_AUXILIARY_SEND_FILTER, self._slot if s.categoria in ("efectos", "vehiculos") and not s.relativo else 0, 0, 0)
		self._aplicar(s)
		al.alSourcePlay(f)

	def _aplicar(self, s: Sonido) -> None:
		f = s.fuente
		if f is None:
			if s.bucle and s._g > 0.01:
				self._iniciar(s)
			return
		al = self.al
		x, y, z = s._rel
		if self.mono:
			x = 0.0
		al.alSource3f(f, AL_POSITION, x, z, -y)
		al.alSourcef(f, AL_GAIN, s._g)
		al.alSourcef(f, AL_PITCH, max(0.25, min(4.0, s.tono * s._te)))
		fl = self.filtros.get(f)
		if fl:
			hf = max(0.02, min(1.0, (1.0 - 0.85 * s.oclusion) * s._hf))
			if self._filtro_lowpass:
				al.alFilterf(fl, AL_LOWPASS_GAIN, 1.0)
				al.alFilterf(fl, AL_LOWPASS_GAINHF, hf)
			else:
				al.alFilterf(fl, AL_BANDPASS_GAIN, 1.0)
				al.alFilterf(fl, AL_BANDPASS_GAINLF, max(0.02, min(1.0, s._lf)))
				al.alFilterf(fl, AL_BANDPASS_GAINHF, hf)
			al.alSourcei(f, AL_DIRECT_FILTER, fl)
		if s.bucle and s._g < 0.002:
			self._soltar(s)                              # bucle inaudible: libera la fuente hasta que vuelva a oírse

	def _detener(self, s: Sonido) -> None:
		self._soltar(s)

	def _general_por_fuente(self) -> float:
		# El volumen general va en el oyente, después del limitador de la mezcla: si fuera en cada sonido, ese
		# limitador lo compensaría y subir el volumen apenas se notaría. El límite final lo pone el de salida de OpenAL.
		return 1.0

	def ganancia_salida(self) -> float:
		"""Ganancia del oyente: el volumen general (hasta 400 %) por el nivel de salida del juego."""
		base = 0.0 if os.environ.get("FRENTESONORO_SIN_AJUSTE_HRTF") else GANANCIA_SALIDA_DB
		return max(0.0, float(self.general)) * 10 ** (base / 20.0)

	def actualizar(self) -> None:
		g = self.ganancia_salida()
		if abs(g - getattr(self, "_g_oyente", -1.0)) > 1e-4:
			self.al.alListenerf(AL_GAIN, g)
			self._g_oyente = g
		super().actualizar()
		# Los sonidos de una vez que ya han acabado devuelven su fuente antes de tiempo.
		estado = ctypes.c_int()
		for s in list(self.sonidos.values()):
			if s.fuente is not None and not s.bucle:
				self.al.alGetSourcei(s.fuente, AL_SOURCE_STATE, ctypes.byref(estado))
				if estado.value != AL_PLAYING and time.monotonic() - s.t0 > 0.05:
					self.parar(s.id)

	def poner_entorno(self, entorno: str) -> None:
		if entorno == self.entorno and self._slot:
			return
		self.entorno = entorno
		if not self._efecto:
			return
		al = self.al
		g, cola, brillo, refl, tarde = ENTORNOS.get(entorno, ENTORNOS["campo"])
		al.alEffectf(self._efecto, AL_REVERB_GAIN, g)
		al.alEffectf(self._efecto, AL_REVERB_DECAY_TIME, cola)
		al.alEffectf(self._efecto, AL_REVERB_GAINHF, brillo)
		al.alEffectf(self._efecto, AL_REVERB_REFLECTIONS_GAIN, refl)
		al.alEffectf(self._efecto, AL_REVERB_LATE_REVERB_GAIN, tarde)
		al.alAuxiliaryEffectSloti(self._slot, AL_EFFECTSLOT_EFFECT, self._efecto)
		al.alGetError()

	def cerrar(self) -> None:
		try:
			super().cerrar()
			al = self.al
			for f in list(self.libres):
				al.alDeleteSources(1, ctypes.byref(ctypes.c_uint(f)))
			for fl in self.filtros.values():
				al.alDeleteFilters(1, ctypes.byref(ctypes.c_uint(fl)))
			for b in self.buffers.values():
				al.alDeleteBuffers(1, ctypes.byref(ctypes.c_uint(b[0])))
			if self._slot:
				al.alDeleteAuxiliaryEffectSlots(1, ctypes.byref(ctypes.c_uint(self._slot)))
				al.alDeleteEffects(1, ctypes.byref(ctypes.c_uint(self._efecto)))
			self._cerrar_dispositivo()
		except Exception:
			log.exception("Fallo al cerrar OpenAL")


	# ------------------------------------------------------------------ flujos con colas de búferes (1.4.0)
	def _al_cola(self):
		al = self.al
		if not getattr(al, "con_cola", False):
			cu, ci = ctypes.c_uint, ctypes.c_int
			for n in ("alSourceQueueBuffers", "alSourceUnqueueBuffers"):
				fn = getattr(al, n)
				fn.restype, fn.argtypes = None, [cu, ci, ctypes.POINTER(cu)]
			al.con_cola = True
		return al

	def actualizar_flujos(self) -> None:
		al = self._al_cola()
		v = ctypes.c_int()
		for f in self.__dict__.get("flujos", {}).values():
			if f["fuente"] is None and f["cola"]:
				s = Sonido(0, "flujo", (0.0, 1.0, 0.0), "interfaz", 1.0, 1.0, False, True, 1.0, 1.0, 1.0)
				s.prioridad = 3
				fuente = self._tomar_fuente(s)
				if fuente is None:
					f["cola"].clear()
					f["pendiente"] = 0
					continue
				al.alSourceStop(fuente)
				al.alSourcei(fuente, AL_BUFFER, 0)
				al.alSourcei(fuente, AL_LOOPING, 0)
				if self._slot:
					al.alSource3i(fuente, AL_AUXILIARY_SEND_FILTER, 0, 0, 0)
				f["fuente"] = fuente
			fuente = f["fuente"]
			if fuente is None:
				continue
			# Búferes ya sonados: fuera.
			al.alGetSourcei(fuente, 0x1016, ctypes.byref(v))           # AL_BUFFERS_PROCESSED
			for _ in range(v.value):
				b = ctypes.c_uint()
				al.alSourceUnqueueBuffers(fuente, 1, ctypes.byref(b))
				if f["buffers"]:
					n = f["buffers"].pop(0)
					f["reproducido"] += n[1]
					f["pendiente"] -= n[1]
				al.alDeleteBuffers(1, ctypes.byref(b))
			while f["cola"]:
				x = f["cola"].pop(0)
				b = ctypes.c_uint()
				al.alGenBuffers(1, ctypes.byref(b))
				al.alBufferData(b.value, AL_FORMAT_MONO16, x.ctypes.data, x.nbytes, f["sr"])
				al.alSourceQueueBuffers(fuente, 1, ctypes.byref(b))
				f["buffers"].append((b.value, len(x), x))
			g, (x, y, z), ocl = self._ganancia_flujo(f)
			if self.mono:
				x = 0.0
			al.alSource3f(fuente, AL_POSITION, x, z, -y)
			al.alSourcef(fuente, AL_GAIN, max(0.0, min(1.0, g)))
			al.alSourcef(fuente, AL_PITCH, 1.0)
			fl = self.filtros.get(fuente)
			if fl:
				al.alFilterf(fl, AL_LOWPASS_GAIN, 1.0)
				al.alFilterf(fl, AL_LOWPASS_GAINHF, max(0.05, 1.0 - 0.85 * ocl))
				al.alSourcei(fuente, AL_DIRECT_FILTER, fl)
			if f["buffers"]:
				al.alGetSourcei(fuente, AL_SOURCE_STATE, ctypes.byref(v))
				if v.value != AL_PLAYING:
					al.alSourcePlay(fuente)
		al.alGetError()

	def cerrar_flujo(self, fid: int) -> None:
		f = self.__dict__.get("flujos", {}).pop(fid, None)
		if f is None or f["fuente"] is None:
			return
		al = self._al_cola()
		fuente = f["fuente"]
		al.alSourceStop(fuente)
		v = ctypes.c_int()
		al.alGetSourcei(fuente, 0x1016, ctypes.byref(v))
		for _ in range(v.value):
			b = ctypes.c_uint()
			al.alSourceUnqueueBuffers(fuente, 1, ctypes.byref(b))
		al.alSourcei(fuente, AL_BUFFER, 0)
		for b, _n, _x in f["buffers"]:
			al.alDeleteBuffers(1, ctypes.byref(ctypes.c_uint(b)))
		al.alGetError()
		self.libres.append(fuente)


# ====================================================================== estéreo con pygame
class MotorEstereo(MotorAudio):
	nombre = "estereo"

	def __init__(self):
		super().__init__()
		import pygame
		self.pg = pygame
		if not pygame.mixer.get_init():
			pygame.mixer.init(SR, -16, 2, 512)
		pygame.mixer.set_num_channels(48)
		self.eq_en_carga = (0.0, 0.0)       # aquí el ajuste de agudos por oído es exacto: se aplica a cada canal al cargar

	def _registrar(self, clave, muestras, sr) -> None:
		if sr != SR:
			n = int(len(muestras) * SR / sr)
			idx = np.linspace(0, len(muestras) - 1, n).astype(int)
			muestras = muestras[idx]
		if muestras.shape[1] == 1:
			muestras = np.repeat(muestras, 2, axis=1)
		muestras = muestras[:, :2]
		if any(self.eq_en_carga or ()):
			muestras = muestras.copy()
		for canal, db in enumerate(self.eq_en_carga or (0.0, 0.0)):
			if db:
				muestras[:, canal:canal + 1] = ecualizar(muestras[:, canal:canal + 1], SR, "realzar_agudos" if db > 0 else "suavizar_agudos", abs(db))
		self.buffers[clave] = self.pg.sndarray.make_sound(np.ascontiguousarray(muestras))

	def _iniciar(self, s: Sonido) -> None:
		canal = self.pg.mixer.find_channel(s.categoria in ("navegacion", "interfaz"))
		if canal is None:
			return
		canal.play(self.buffers[s.clave], loops=-1 if s.bucle else 0)
		s.fuente = canal
		self._aplicar(s)

	def _aplicar(self, s: Sonido) -> None:
		c = s.fuente
		if c is None:
			return
		x, y, _ = s._rel
		d = math.hypot(x, y) or 1.0
		pan = 0.0 if self.mono else max(-1.0, min(1.0, x / d))
		g = s._g * (1.0 - (0.28 + 0.3 * self.realce_detras) * min(1.0, -y / d) if y < 0 else 1.0)
		a = (pan + 1) * math.pi / 4
		gi, gd = self.mezcla.ganancia_oido               # ganancia de cada oído, exacta en estéreo
		c.set_volume(min(1.0, g * math.cos(a) * gi), min(1.0, g * math.sin(a) * gd))

	def _detener(self, s: Sonido) -> None:
		if s.fuente is not None:
			try:
				s.fuente.stop()
			except Exception:
				log.debug("Canal ya parado", exc_info=True)
			s.fuente = None


	# ------------------------------------------------------------------ flujos con la cola del canal (1.4.0)
	def actualizar_flujos(self) -> None:
		for f in self.__dict__.get("flujos", {}).values():
			c = f["canal"]
			if c is None and f["cola"]:
				c = self.pg.mixer.find_channel(True)
				f["canal"] = c
			if c is None:
				continue
			if f.get("sonando") is not None and not c.get_busy():
				f["reproducido"] += f["sonando"]
				f["pendiente"] -= f["sonando"]
				f["sonando"] = None
			if f["cola"] and (not c.get_busy() or c.get_queue() is None):
				x = np.concatenate(f["cola"])
				f["cola"].clear()
				n = int(len(x) * SR / f["sr"])
				idx = np.linspace(0, len(x) - 1, max(1, n)).astype(int)
				snd = self.pg.sndarray.make_sound(np.ascontiguousarray(np.repeat(x[idx][:, None], 2, axis=1)))
				if not c.get_busy():
					c.play(snd)
				else:
					c.queue(snd)
				if f.get("sonando"):
					f["reproducido"] += f["sonando"]
					f["pendiente"] -= f["sonando"]
				f["sonando"] = len(x)
			g, (x, y, _), _ocl = self._ganancia_flujo(f)
			d = math.hypot(x, y) or 1.0
			pan = 0.0 if self.mono or f["pos"] is None else max(-1.0, min(1.0, x / d))
			a = (pan + 1) * math.pi / 4
			c.set_volume(g * math.cos(a), g * math.sin(a))

	def cerrar_flujo(self, fid: int) -> None:
		f = self.__dict__.get("flujos", {}).pop(fid, None)
		if f is not None and f["canal"] is not None:
			try:
				f["canal"].stop()
			except Exception:
				pass


def crear(preferencia: str = "auto", hrtf: bool = True, nulo: bool = False, hrtf_nombre: str = "", limitador: bool = True,
		  salida: str = "auto") -> MotorAudio:
	"""El mejor motor posible. Nunca deja el juego sin sonido por un fallo de OpenAL: cae al estéreo."""
	if nulo:
		return MotorNulo()
	if preferencia in ("auto", "openal") and os.name == "nt":
		try:
			return MotorOpenAL(hrtf, hrtf_nombre, limitador, salida)
		except Exception:
			log.warning("OpenAL no disponible; se usa el motor estéreo", exc_info=True)
	try:
		return MotorEstereo()
	except Exception:
		log.exception("Tampoco arranca el motor estéreo: sin sonido")
		return MotorNulo()


# ====================================================================== opciones (1.4.0)
CLAVES_MEZCLA = ("audio.mezcla_ducking", "audio.mezcla_limitador", "audio.supresion_intensidad", "audio.eq_izquierdo_db", "audio.eq_derecho_db",
				 "audio.ganancia_izquierda_db", "audio.ganancia_derecha_db", "audio.propagacion", "audio.hrtf_nombre")


def configurar(app) -> None:
	"""Lleva al motor y a su mezcla las opciones de la 1.4.0 (ducking, limitador, supresión, ajuste por oído,
	propagación y HRTF). La llama App.aplicar_volumenes; la primera vez se apunta para oír los cambios de esas opciones."""
	m, c = app.motor, app.cfg
	mz = m.mezcla
	m._app = app
	mz.intensidad = max(0.0, min(1.0, float(c.obtener("audio.mezcla_ducking", 0.75))))
	limitador = bool(c.obtener("audio.mezcla_limitador", True))
	mz.limitador = limitador
	mz.supresion_intensidad = max(0.0, min(1.0, float(c.obtener("audio.supresion_intensidad", 0.6))))
	eq = (float(c.obtener("audio.eq_izquierdo_db", 0.0)), float(c.obtener("audio.eq_derecho_db", 0.0)))
	mz.eq_oido = eq
	mz.ganancia_oido = (10 ** (float(c.obtener("audio.ganancia_izquierda_db", 0.0)) / 20.0), 10 ** (float(c.obtener("audio.ganancia_derecha_db", 0.0)) / 20.0))
	m.propagacion = bool(c.obtener("audio.propagacion", True))
	try:
		m.poner_limitador(limitador)
		nombre = str(c.obtener("audio.hrtf_nombre", "") or "")
		lista = m.hrtfs()
		if nombre not in lista:
			nombre = ""                       # el archivo ya no está: el de serie
		if lista and m.binaural and m.hrtf_actual() != (nombre or HRTF_DE_SERIE):
			m.elegir_hrtf(nombre)
	except Exception:
		log.warning("No se pudo cambiar el HRTF o el limitador", exc_info=True)
	if m.eq_en_carga is not None and tuple(m.eq_en_carga) != eq:
		m.eq_en_carga = eq                    # motor estéreo: el ajuste por oído va en los sonidos; hay que recargarlos
		banco = getattr(app, "banco", None)
		if banco is not None:
			try:
				banco.cargar()
			except Exception:
				log.exception("No se pudieron recargar los sonidos")
	if not getattr(app, "_oyente_mezcla", False) and hasattr(c, "oyentes"):
		app._oyente_mezcla = True
		c.oyentes.append(lambda clave, valor: configurar(app) if clave in CLAVES_MEZCLA else None)
