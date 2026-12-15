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

from ..nucleo import registro, rutas
from ..nucleo.i18n import tr
from . import seguimiento_cabeza
from .mezcla import ESCUCHA, PERFILES, Mezcla

log = registro.log("audio")
ALCANCES = {"realista": (1.0, 1.0), "normal": (2.0, 0.7), "lejos": (3.0, 0.5)}   # alcance: (multiplica la distancia de referencia, caída)
GANANCIA_MAX = 4.0           # una fuente puede pasar de 1 (realce de agudos y ganancia por oído); el limitador protege
SR = 44100
CATEGORIAS = ("efectos", "vehiculos", "ambiente", "navegacion", "interfaz")
PRIORIDAD = {"navegacion": 4, "interfaz": 3, "efectos": 2, "vehiculos": 1, "ambiente": 0}
MAX_FUENTES = 56
RESERVADAS_NAV = 8
# 1.4.9: absorción del aire. Unos 28 dB por kilómetro en los agudos (zona de 4 a 5 kHz, ISO 9613-1 a 20 °C y 70 % de
# humedad): un fusil a 20 metros suena seco y cortante; a 200, sin brillo; a un kilómetro, un golpe grave.
ABSORCION_DB_M = 0.028
# Absorción según el tiempo (multiplica la de arriba): la niebla y la nieve se comen más agudos.
AIRE_CLIMA = {"despejado": 1.0, "viento": 1.0, "lluvia": 1.25, "tormenta": 1.35, "niebla": 1.5, "nieve": 1.7}


def factor_cono(direccion, pos, oyente, cono) -> tuple[float, float]:
	"""(volumen, agudos) de una fuente que apunta hacia ``direccion`` (vector del mundo) oída desde ``oyente``: dentro
	del cono interior suena entera; fuera del exterior, con la ganancia y los agudos de fuera; entre medias, una mezcla.
	Es la cuenta de AL_CONE_* de OpenAL, hecha aquí para que valga igual con fuentes relativas y con el motor estéreo."""
	dx, dy, dz = oyente[0] - pos[0], oyente[1] - pos[1], oyente[2] - pos[2]
	n1 = math.sqrt(dx * dx + dy * dy + dz * dz)
	n2 = math.sqrt(direccion[0] ** 2 + direccion[1] ** 2 + direccion[2] ** 2)
	if n1 < 1e-6 or n2 < 1e-6:
		return 1.0, 1.0
	c = (dx * direccion[0] + dy * direccion[1] + dz * direccion[2]) / (n1 * n2)
	ang = math.degrees(math.acos(max(-1.0, min(1.0, c)))) * 2.0       # ángulo completo, como AL_CONE_*_ANGLE
	interior, exterior, g_fuera, hf_fuera = cono
	if ang <= interior:
		return 1.0, 1.0
	if ang >= exterior:
		return g_fuera, hf_fuera
	k = (ang - interior) / max(1e-6, exterior - interior)
	return 1.0 + (g_fuera - 1.0) * k, 1.0 + (hf_fuera - 1.0) * k


CONO_ARMA = (70.0, 260.0, 0.55, 0.35)      # boca de un arma: de frente, agresivo; por detrás, más apagado
CONO_VOZ = (100.0, 300.0, 0.7, 0.45)       # quien grita o habla: de espaldas suena más apagado


class Sonido:
	"""Un sonido en marcha."""
	__slots__ = ("id", "clave", "pos", "categoria", "volumen", "tono", "bucle", "relativo", "ref", "maximo", "fuente", "t0", "duracion",
				 "oclusion", "vivo", "prioridad", "_g", "_rel", "seguir", "bus", "_g0", "_fin", "robado", "_hf", "_lf", "_ge", "_te",
				 # 1.4.9: Doppler, absorción del aire, fuentes grandes, directividad, recintos, cabina, perfiles y escucha
				 "vel", "_vel_fija", "_tpv", "_vrel", "radio", "direccion", "cono", "recinto", "exento", "sin_aislar", "realzable",
				 "estereo", "_anclas", "retardo", "_aire", "_hf_ocl", "_g_ocl", "_envio", "_puesto", "_propagado", "_aislado", "hf_fijo")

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
		# 1.4.9
		self.vel = None           # velocidad en el mundo (m/s, X este, Y norte, Z arriba): Doppler
		self._vel_fija = False    # la dio quien lo reproduce (si no, se estima con los cambios de posición)
		self._tpv = 0.0           # cuándo cambió la posición por última vez (estimación de la velocidad)
		self._vrel = (0.0, 0.0, 0.0)   # velocidad respecto al oyente, en sus ejes (derecha, delante, arriba)
		self.radio = 0.0          # radio de la fuente en metros (fuentes grandes: incendios, motores, costa)
		self.direccion = None     # hacia dónde apunta la fuente en el mundo (boca del arma, quien habla): conos
		self.cono = None          # (ángulo interior, ángulo exterior, ganancia fuera, agudos fuera)
		self.recinto = None       # «interior» o «exterior» a la fuerza; None: lo dice el mundo por su posición
		self.exento = False       # no lo aparta el HDR del perfil realista (la explosión que lo provoca)
		self.sin_aislar = False   # dentro de la cabina (lluvia en el blindaje): el aislamiento no le afecta
		self.realzable = False    # en modo escucha sube si está cerca (pasos, recargas, roces)
		self.estereo = False      # cama estéreo de ambiente: sus canales se anclan a puntos cardinales
		self._anclas = None       # rumbos del mundo de los canales izquierdo y derecho
		self.retardo = 0.0        # empieza este tiempo después (disparos automáticos a su cadencia exacta)
		self._aire = 1.0          # agudos que deja el aire por la distancia
		self._hf_ocl = 1.0        # agudos que deja lo que tapa
		self._g_ocl = 1.0         # volumen que deja lo que tapa
		self._envio = None        # ranura de eco a la que va
		self._puesto = {}         # lo último que se mandó a OpenAL (para no repetir llamadas)
		self._propagado = False   # llega por una ruta (puerta, esquina): sin Doppler
		self._aislado = False     # lo apaga el blindaje de la cabina
		self.hf_fijo = 1.0        # agudos propios del sonido (el eco de una pared de madera llega apagado)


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


def longitud_rapida(n: int) -> int:
	"""La longitud más corta, igual o mayor que n, cuyos únicos factores son 2, 3 y 5 (número «5-smooth»): la FFT de
	numpy (pocketfft) es rapidísima con ellas y lentísima con un primo grande. Es lo que hace scipy.fft.next_fast_len
	para las FFT reales; aquí no hace falta scipy."""
	n = int(n)
	if n <= 6:
		return max(1, n)
	mejor = 1 << (n - 1).bit_length()                # la potencia de 2 siempre vale
	p5 = 1
	while p5 < mejor:
		p35 = p5
		while p35 < mejor:
			q = -(-n // p35)                           # techo de n / p35
			c = p35 * (1 << (q - 1).bit_length())
			if c == n:
				return n
			if c < mejor:
				mejor = c
			p35 *= 3
		p5 *= 5
	return mejor


def curva_ecualizacion(f: np.ndarray, modo: str, db: float) -> np.ndarray:
	"""La ganancia, en decibelios, de la ecualización para cada frecuencia f (Hz): sube de 1,5 a 3 kHz, se queda
	hasta 7 kHz y vuelve a bajar hasta 11 kHz."""
	ganancia_db = db if modo == "realzar_agudos" else -db
	curva = np.clip((f - 1500.0) / 1500.0, 0.0, 1.0)
	curva *= np.clip(1.0 - (f - 7000.0) / 4000.0, 0.0, 1.0)
	return ganancia_db * curva


def ecualizar(muestras: np.ndarray, sr: int, modo: str, db: float) -> np.ndarray:
	"""Realza o suaviza la zona de 2 a 6 kHz (pérdida de audición en los agudos, o agudos molestos). Se aplica al cargar
	cada sonido, así que no gasta nada durante la partida.

	1.4.9: la FFT se hace con una longitud rápida (relleno con silencio hasta un número 5-smooth, y se recorta después).
	Antes se hacía con la longitud exacta del sonido y, si era un número primo grande, una sola FFT tardaba cientos de
	milisegundos: cambiar la ecualización con 877 sonidos tardaba 25 s. La curva es la misma (las pruebas lo miden)."""
	x = np.asarray(muestras)
	if x.ndim == 1:
		x = x[:, None]
	n = len(x)
	if n < 64 or not db:
		return muestras
	largo = longitud_rapida(n)
	f = np.fft.rfftfreq(largo, 1.0 / sr)
	factor = 10 ** (curva_ecualizacion(f, modo, db) / 20.0)
	y = np.fft.irfft(np.fft.rfft(x.astype(np.float64), largo, axis=0) * factor[:, None], largo, axis=0)[:n]
	pico = np.abs(y).max() or 1.0
	if pico > 32000:
		y *= 32000.0 / pico
	y = y.astype(np.int16)
	return y if np.asarray(muestras).ndim > 1 else y[:, 0]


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
		# 1.4.9: realismo 3D (opciones de Opciones, Sonido y música, Realismo del sonido 3D; las pone configurar()).
		self.oyente_cabeceo = 0.0           # mirando arriba (+) o abajo (-), grados
		self.oyente_alabeo = 0.0            # inclinado a la derecha (+), grados (aviones)
		self.cabeza = (0.0, 0.0, 0.0)       # seguimiento de cabeza (OpenTrack): guiñada, cabeceo y alabeo que se suman al oído
		self.oyente_vel = (0.0, 0.0, 0.0)   # velocidad del oyente en el mundo (Doppler)
		self._ov = None                     # (posición, momento) del último cambio de posición del oyente
		self._rot = (1.0, 0.0, 1.0, 0.0, 1.0, 0.0)   # senos y cosenos de guiñada, cabeceo y alabeo
		self.orientacion_3d = True          # audio.orientacion_3d: el oído sigue el cabeceo y el alabeo
		self.doppler = True                 # audio.doppler
		self.absorcion = True               # audio.absorcion_aire
		self.clima_aire = 1.0               # la lluvia, la niebla y la nieve se comen más agudos con la distancia
		self.fuentes_grandes = True         # audio.fuentes_grandes: radio de las fuentes y conos de las bocas de fuego
		self.cabina = None                  # (volumen, agudos) que dejan pasar el blindaje o la cabina cerrada; None: fuera
		self.recinto_de = None              # función(pos) -> «interior» o «exterior»; la pone el sonido del mundo
		self.recinto_oyente = "exterior"    # dónde está quien escucha: exterior, interior o cabina
		self.reverb_realista = True         # audio.reverb_realista: varias ranuras de eco con fundido
		self.convolucion = True             # audio.convolucion: eco grabado en sitios reales si hay respuestas al impulso
		self.conv_actual = (None, None)     # (ranura que sustituye, tipo de respuesta al impulso) en uso
		self._diferidos: list = []          # sonidos que empiezan un poco después (sin el retardo nativo de OpenAL)
		self._retardo_nativo = False

	# ------------------------------------------------------------------ registro de sonidos
	# 1.4.9: registrar un sonido se hace en tres pasos para poder cargar en segundo plano (Banco.recargar):
	#   forma(): las muestras tal como se guardan sin ecualizar (el banco las conserva: cambiar la ecualización no
	#            vuelve a leer el disco); preparar(): ecualizar y lo demás que es pesado. Los dos son puros (no tocan
	#            el motor) y pueden ir en un hilo de trabajo; numpy y libsndfile sueltan el GIL.
	#   instalar(): lo pone en el motor de golpe. Solo en el hilo principal, y es rápido.
	conservar_formas = True             # el banco guarda las formas (ver arriba); el motor estéreo no (memoria)

	def ajustes_carga(self) -> tuple:
		"""Lo que cambia cómo se preparan los sonidos: la ecualización y, en el motor estéreo, el ajuste de agudos de
		cada oído. Dos cargas con los mismos ajustes dan los mismos sonidos."""
		modo = getattr(self, "eq_modo", "plana") or "plana"
		db = float(getattr(self, "eq_db", 6.0) or 0.0)
		eq = ("plana", 0.0) if modo == "plana" or not db else (str(modo), db)
		oido = tuple(float(x) for x in self.eq_en_carga) if self.eq_en_carga is not None else None
		return (eq, oido)

	def forma(self, clave: str, muestras: np.ndarray, sr: int) -> np.ndarray:
		"""Las muestras sin ecualizar como las guarda el banco: int16, con forma (n, canales)."""
		muestras = np.asarray(muestras)
		if muestras.ndim == 1:
			muestras = muestras[:, None]
		return muestras if muestras.dtype == np.int16 else muestras.astype(np.int16)

	def preparar(self, clave: str, forma: np.ndarray, sr: int, ajustes: tuple | None = None) -> tuple:
		"""Lo pesado de registrar un sonido, sin tocar el motor. Devuelve lo que necesita instalar()."""
		(modo, db), _oido = self.ajustes_carga() if ajustes is None else ajustes
		if modo != "plana" and not clave.startswith(("voz/", "radio/")):
			forma = ecualizar(forma, sr, modo, db)
		return (np.ascontiguousarray(forma, dtype=np.int16), sr, len(forma) / float(sr))

	def instalar(self, clave: str, preparado: tuple) -> None:
		"""Pone en el motor un sonido preparado; sustituye de golpe al que hubiera con esa clave."""
		datos, sr, duracion = preparado
		self.duraciones[clave] = duracion
		self._registrar(clave, datos, sr)

	def registrar(self, clave: str, muestras: np.ndarray, sr: int = SR) -> None:
		self.instalar(clave, self.preparar(clave, self.forma(clave, muestras, sr), sr))

	def quitar(self, clave: str) -> None:
		"""Olvida un sonido (por ejemplo, una toma que el pack nuevo ya no trae)."""
		self.buffers.pop(clave, None)
		self.duraciones.pop(clave, None)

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
	EXTRAS = ("vel", "radio", "direccion", "cono", "recinto", "exento", "sin_aislar", "realzable", "estereo", "retardo", "hf_fijo")

	def reproducir(self, clave: str, pos=None, categoria: str = "efectos", volumen: float = 1.0, tono: float = 1.0, bucle: bool = False,
				   relativo: bool = False, ref: float = 6.0, maximo: float = 600.0, bus: str | None = None, **extra) -> int | None:
		"""Extras de la 1.4.9 (todos opcionales): vel (m/s en el mundo, Doppler), radio (m), direccion (vector del mundo
		hacia donde apunta la fuente) y cono (interior, exterior, ganancia fuera, agudos fuera), recinto («interior» o
		«exterior»), exento (del HDR), sin_aislar (de la cabina), realzable (modo escucha), estereo (cama de ambiente
		anclada) y retardo (segundos: empieza después, con precisión de muestra si OpenAL lo permite)."""
		if clave not in self.buffers:
			return None
		retardo = float(extra.get("retardo", 0.0) or 0.0)
		if retardo > 0.004 and not self._retardo_nativo and not bucle:
			# Sin el retardo nativo: se guarda y sale en el fotograma que toca (precisión de un fotograma).
			if len(self._diferidos) < 64:
				extra = dict(extra, retardo=0.0)
				self._diferidos.append((time.monotonic() + retardo, (clave, pos, categoria, volumen, tono, bucle, relativo, ref, maximo, bus), extra))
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
		for k in self.EXTRAS:
			if k in extra and extra[k] is not None:
				setattr(s, k, extra[k])
		if s.vel is not None:
			s.vel = (float(s.vel[0]), float(s.vel[1]), float(s.vel[2]))
			s._vel_fija = True
		s._tpv = s.t0
		if retardo > 0:
			s.t0 += retardo                         # su duración empieza a contar cuando suene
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
		mismos = [o for o in list(self.sonidos.values()) if o.bus == s.bus and o is not s and o._fin is None and not o.robado]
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

	def mover(self, sid: int | None, pos, vel=None) -> None:
		"""Mueve un sonido. Con vel (m/s en el mundo) el Doppler usa esa velocidad; si no, se estima con los cambios de
		posición (la instantánea llega a 30 por segundo y los fotogramas pueden repetirla: solo cuentan los cambios)."""
		s = self.sonidos.get(sid) if sid is not None else None
		if s is None:
			return
		if vel is not None:
			s.vel = (float(vel[0]), float(vel[1]), float(vel[2]))
			s._vel_fija = True
		elif not s.relativo and pos is not None and s.pos is not None and len(pos) == 3 and tuple(pos) != tuple(s.pos):
			ahora = time.monotonic()
			dt = ahora - s._tpv
			if 0.004 < dt < 0.35:
				v = ((pos[0] - s.pos[0]) / dt, (pos[1] - s.pos[1]) / dt, (pos[2] - s.pos[2]) / dt)
				if v[0] * v[0] + v[1] * v[1] + v[2] * v[2] < 400.0 ** 2:     # más rápido: un salto, no un movimiento
					o = s.vel if s.vel is not None and not s._vel_fija else v
					s.vel = ((o[0] + v[0]) * 0.5, (o[1] + v[1]) * 0.5, (o[2] + v[2]) * 0.5)
				else:
					s.vel = None
			s._tpv = ahora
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
			s = self.sonidos.get(sid)                # otro hilo puede haberlo quitado entre medias
			if s is not None and s.categoria not in salvo:
				self.parar(sid)

	def sonando(self, sid: int | None) -> bool:
		return sid is not None and sid in self.sonidos

	def oyente(self, pos, rumbo: float, cabeceo: float = 0.0, alabeo: float = 0.0, vel=None) -> None:
		"""Dónde está y hacia dónde mira quien escucha. cabeceo y alabeo (1.4.9) giran el oído en 3D (mirar arriba a un
		avión, alabear un caza); el seguimiento de cabeza se suma aquí. vel: m/s en el mundo (si no, se estima)."""
		pos = tuple(pos)
		ahora = time.monotonic()
		if vel is not None:
			self.oyente_vel = (float(vel[0]), float(vel[1]), float(vel[2]))
		elif self._ov is None:
			self._ov = (pos, ahora)
		elif pos != self._ov[0]:
			p0, t0 = self._ov
			dt = ahora - t0
			if 0.004 < dt < 0.35:
				v = ((pos[0] - p0[0]) / dt, (pos[1] - p0[1]) / dt, (pos[2] - p0[2]) / dt)
				if v[0] * v[0] + v[1] * v[1] + v[2] * v[2] < 300.0 ** 2:
					o = self.oyente_vel
					self.oyente_vel = ((o[0] + v[0]) * 0.5, (o[1] + v[1]) * 0.5, (o[2] + v[2]) * 0.5)
				else:
					self.oyente_vel = (0.0, 0.0, 0.0)          # teletransporte o aparición
			else:
				self.oyente_vel = (0.0, 0.0, 0.0)
			self._ov = (pos, ahora)
		elif ahora - self._ov[1] > 0.4:
			self.oyente_vel = (0.0, 0.0, 0.0)                  # quieto
		self.oyente_pos = pos
		self.oyente_rumbo = rumbo
		try:
			seg = seguimiento_cabeza.seguidor()
			self.cabeza = seg.angulos() if seg is not None else (0.0, 0.0, 0.0)
		except Exception:
			self.cabeza = (0.0, 0.0, 0.0)
		cab = alabeo_ = 0.0
		if self.orientacion_3d:
			cab, alabeo_ = float(cabeceo or 0.0), float(alabeo or 0.0)
		self.oyente_cabeceo, self.oyente_alabeo = cab, alabeo_
		yaw = math.radians(rumbo + self.cabeza[0])
		pit = math.radians(max(-89.0, min(89.0, cab + self.cabeza[1])))
		rol = math.radians(max(-180.0, min(180.0, alabeo_ + self.cabeza[2])))
		self._rot = (math.cos(yaw), math.sin(yaw), math.cos(pit), math.sin(pit), math.cos(rol), math.sin(rol))

	def _girar(self, dx: float, dy: float, dz: float, plano: bool = False) -> tuple[float, float, float]:
		"""Un vector del mundo (X este, Y norte, Z arriba) a los ejes del oído (derecha, delante, arriba): guiñada (rumbo
		y cabeza), luego cabeceo y luego alabeo. ``plano``: solo la guiñada (las señales de orientación)."""
		cy, sy, cp, sp, cr, sr = self._rot
		x = dx * cy - dy * sy
		y = dx * sy + dy * cy
		if (sp or sr) and not plano:
			y, z = y * cp + dz * sp, -y * sp + dz * cp
			x, z = x * cr - z * sr, x * sr + z * cr
			return (x, y, z)
		return (x, y, dz)

	def a_oyente(self, p, plano: bool = False) -> tuple[float, float, float]:
		"""Coordenadas de un punto del mundo respecto al oído (derecha, delante, arriba), con la orientación 3D.
		``plano``: sin cabeceo ni alabeo (la baliza y el radar guían en horizontal aunque apuntes arriba)."""
		o = self.oyente_pos
		return self._girar(p[0] - o[0], p[1] - o[1], p[2] - o[2], plano)

	def al_hablar(self, segundos: float) -> None:
		self._t_voz = time.monotonic() + min(segundos, 30.0)   # todo lo que dura el mensaje (antes, solo 4 s)

	# ------------------------------------------------------------------ cálculo común
	def _tapa(self, pos) -> tuple[float, float, float]:
		"""(oclusión 0..1, volumen que deja, agudos que deja). La función del mundo puede dar solo la oclusión (lo de
		siempre: una pared quita el 55 % del volumen y el 85 % de los agudos) o, desde la 1.4.9, los tres valores según
		el material (un seto deja pasar casi todo; el hormigón, solo los graves)."""
		try:
			r = self.ocluir(pos)
		except Exception:
			log.debug("Fallo al calcular la oclusión", exc_info=True)
			return 0.0, 1.0, 1.0
		if isinstance(r, tuple):
			return float(r[0]), float(r[1]), float(r[2])
		r = float(r or 0.0)
		return r, 1.0 - 0.55 * r, 1.0 - 0.85 * r

	def _calcular(self, s: Sonido) -> None:
		s._propagado = False
		if s.relativo:
			rel = s.pos
			d = math.sqrt(rel[0] ** 2 + rel[1] ** 2 + rel[2] ** 2)
		else:
			rel = self.a_oyente(s.pos, s.categoria in ("navegacion", "interfaz"))
			d = math.sqrt(rel[0] ** 2 + rel[1] ** 2 + rel[2] ** 2)
		ocl, g_ocl, hf_ocl = 0.0, 1.0, 1.0
		if not s.relativo and self.ocluir is not None and s.categoria in ("efectos", "vehiculos") and d > 2:
			ocl, g_ocl, hf_ocl = self._tapa(s.pos)
			prop = self.propagador
			if ocl >= 0.5 and prop is not None and self.propagacion and d < prop.alcance:
				r = prop.calcular(s.pos, self.oyente_pos)
				if r is not None:
					# Llega por la puerta o la esquina: la dirección es la de ese punto y la distancia, la del camino.
					pv, largo, ocl = r
					g_ocl, hf_ocl = 1.0 - 0.55 * ocl, 1.0 - 0.85 * ocl
					rv = self.a_oyente(pv)
					dv = math.sqrt(rv[0] ** 2 + rv[1] ** 2 + rv[2] ** 2) or 1.0
					rel = (rv[0] * largo / dv, rv[1] * largo / dv, rv[2] * largo / dv)
					d = largo
					s._propagado = True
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
		s._g_ocl, s._hf_ocl = g_ocl, hf_ocl
		duck = 1.0                                     # (bajar al hablar la voz: ahora lo hace el bus de la mezcla)
		if s.clave.split("#")[0] in ALERTAS:
			duck *= getattr(self, "volumen_alertas", 1.0)
		if getattr(self, "simplificar", False) and getattr(self, "en_combate", False) and s.categoria == "ambiente":
			duck *= 0.35                                # simplificar la mezcla: en combate, el ambiente se aparta
		g = s.volumen * self.volumenes.get(s.categoria, 1.0) * self._general_por_fuente() * aten * g_ocl * duck
		if rango == "reducido":
			g = min(0.85, g ** 0.8)                    # compresión suave: menos diferencia entre lo fuerte y lo flojo
		elif rango == "nocturno":
			g = min(0.65, g ** 0.65)                   # para jugar de noche: nada muy fuerte
		elif rango == "completo":
			g = g * 1.1
		mz = self.mezcla
		if s.bus is None:
			s.bus = mz.bus_de(s.clave, s.categoria)
		g = mz.curva_perfil(g, s.bus)                  # 1.4.9: cintas de guerra sin EFX
		# 1.4.9: absorción del aire (los agudos se pierden con los metros, más con lluvia, niebla o nieve), conos de las
		# bocas de fuego y aislamiento de la cabina o el blindaje.
		aire = 1.0
		if self.absorcion and not s.relativo and s.categoria in ("efectos", "vehiculos") and d > 15.0:
			aire = max(0.05, 10 ** (-ABSORCION_DB_M * self.clima_aire * (d - 15.0) / 20.0))
		s._aire = aire
		hf_extra = aire
		if s.cono is not None and s.direccion is not None and self.fuentes_grandes and not s.relativo:
			cg, ch = factor_cono(s.direccion, s.pos, self.oyente_pos, s.cono)
			g *= cg
			hf_extra *= ch
		s._aislado = False
		cab = self.cabina
		if cab is not None and not s.sin_aislar and (s.categoria == "ambiente" or (not s.relativo and s.categoria in ("efectos", "vehiculos"))):
			g *= cab[0]
			hf_extra *= cab[1]
			s._aislado = True
		esc = mz.escucha
		lf_extra = 1.0
		if esc > 0:
			if s.categoria == "ambiente":
				g *= 1.0 - ESCUCHA["ambiente"] * esc
			elif s.realzable and d < ESCUCHA["distancia_cerca"]:
				g *= 1.0 + (ESCUCHA["realce_cerca"] - 1.0) * esc
				lf_extra = 1.0 - ESCUCHA["graves_cerca"] * esc         # menos graves: más presencia entre 1 y 5 kHz
			elif s.categoria == "efectos" and d > ESCUCHA["distancia_cerca"]:
				g *= 1.0 - (1.0 - ESCUCHA["combate_lejano"]) * esc
		g = max(0.0, min(GANANCIA_MAX, g))           # el volumen general puede pasar del 100 %: el limitador evita saturar
		s._rel = rel
		# Velocidad respecto al oído, para el Doppler (sin él si llega rodeando por una puerta: la dirección es otra).
		if self.doppler and not s.relativo and not s._propagado and s.vel is not None:
			if not s._vel_fija and s.seguir is None and time.monotonic() - s._tpv > 0.35:
				s.vel = None                            # lleva rato sin moverse
				s._vrel = (0.0, 0.0, 0.0)
			else:
				ov = self.oyente_vel
				s._vrel = self._girar(s.vel[0] - ov[0], s.vel[1] - ov[1], s.vel[2] - ov[2])
		else:
			s._vrel = (0.0, 0.0, 0.0)
		# Bus de prioridades: ducking, limitador, supresión, ajuste por oído y tope de voces.
		s._g0 = g
		f = mz.factor(s.bus)
		if not s.exento:
			f *= mz.factor_hdr(s.bus)
		ge, db = mz.por_oido(rel[0], rel[1], rel[2]) if not self.eq_en_carga else (1.0, 0.0)
		hf = mz.agudos_supresion(s.bus)
		lf = mk = 1.0
		if db > 0:
			lf = 10 ** (-db / 20.0)                     # realzar agudos = bajar graves y subir el conjunto
			mk = 1.0 / lf
		elif db < 0:
			hf *= 10 ** (db / 20.0)
		lf *= lf_extra
		hf *= hf_extra * s.hf_fijo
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

	def _sacar_diferidos(self, ahora: float) -> None:
		"""Los sonidos con retardo que ya tocan (sin el retardo nativo de OpenAL)."""
		if not self._diferidos:
			return
		listos = [d for d in self._diferidos if d[0] <= ahora]
		if not listos:
			return
		self._diferidos = [d for d in self._diferidos if d[0] > ahora]
		for _t, args, extra in sorted(listos, key=lambda d: d[0]):
			clave, pos, categoria, volumen, tono, bucle, relativo, ref, maximo, bus = args
			self.reproducir(clave, pos, categoria, volumen, tono, bucle, relativo, ref, maximo, bus, **extra)

	def _antes_de_actualizar(self, ahora: float) -> None:
		"""Una vez por fotograma: cierra la mezcla del fotograma anterior, devuelve su plaza a los bucles callados por el
		tope de voces si ya cabe, ajusta la música y los sonidos de la supresión."""
		self._sacar_diferidos(ahora)
		mz = self.mezcla
		mz.atenuacion_habla = self.atenuacion_voz
		mz.fotograma(ahora < self._t_voz, ahora)
		if self.propagador is not None:
			self.propagador.nuevo_fotograma()
		por_bus: dict = {}
		robados: dict = {}
		for s in list(self.sonidos.values()):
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

	def poner_recintos(self, oyente: str, interior: str = "piedra", cabina: str = "blindado") -> None:
		"""1.4.9: dónde está quien escucha (exterior, interior o cabina), qué interior suena (material o tipo del
		edificio) y qué cabina (blindado o avión). Las ranuras de eco se funden solas hacia lo nuevo."""
		self.recinto_oyente = oyente if oyente in ("exterior", "interior", "cabina") else "exterior"
		self.tipo_interior = interior
		self.tipo_cabina = cabina

	def poner_reflejos(self, pan) -> None:
		"""1.4.9: hacia dónde llegan las primeras reflexiones (vector en los ejes del oído, largo hasta 1): la pared
		cercana. Solo con EAX."""
		self.reflejos = pan

	def ranura_de(self, s: Sonido) -> str | None:
		"""A qué ranura de eco va un sonido: la del sitio donde está la fuente (un disparo dentro de una iglesia excita
		el eco de dentro aunque tú estés fuera). Lo tuyo y lo pegado a ti, la del sitio donde estás tú."""
		if s.categoria not in ("efectos", "vehiculos") or s.recinto == "ninguno":
			return None                                  # «ninguno»: los ecos de las paredes no llevan eco encima
		if not self.reverb_realista:
			return None if s.relativo else "exterior"
		if s.relativo:
			return self.recinto_oyente
		if s.recinto in ("interior", "exterior"):
			return s.recinto
		f = self.recinto_de
		if f is not None:
			try:
				return "interior" if f(s.pos) == "interior" else "exterior"
			except Exception:
				log.debug("Fallo al saber el recinto de un sonido", exc_info=True)
		return "exterior"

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
		ocl, g_ocl = 0.0, 1.0
		if f["pos"] is not None and self.ocluir is not None:
			ocl, g_ocl, _hf = self._tapa(f["pos"])
		return s._g * g_ocl, s._rel, ocl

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
		self._sacar_diferidos(ahora)
		# 1.4.9: sobre una copia: hay sonidos que empiezan desde otro hilo (la carga de un pack, la voz) y recorrer el
		# diccionario mientras cambia tumbaba el juego («dictionary changed size during iteration»).
		for sid in [k for k, s in list(self.sonidos.items()) if not s.bucle and ahora - s.t0 > s.duracion + 0.25]:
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


# 1.4.9: constantes de extensiones (valores de AL/efx.h y AL/alext.h de OpenAL Soft; se comprueban con alGetEnumValue).
AL_VELOCITY, AL_DIRECTION, AL_SOURCE_RADIUS, AL_STEREO_ANGLES = 0x1006, 0x1005, 0x1031, 0x1030
AL_DIRECT_CHANNELS_SOFT, AL_EFFECT_EAXREVERB, AL_EFFECT_COMPRESSOR, AL_EFFECT_DISTORTION = 0x1033, 0x8000, 0x000B, 0x0003
ALC_MAX_AUXILIARY_SENDS, ALC_DEVICE_CLOCK_SOFT, AL_EFFECTSLOT_NULL = 0x20003, 0x1600, 0
AL_DISTORTION_EDGE, AL_DISTORTION_GAIN, AL_DISTORTION_LOWPASS_CUTOFF, AL_DISTORTION_EQCENTER, AL_DISTORTION_EQBANDWIDTH = 1, 2, 3, 4, 5
AL_COMPRESSOR_ONOFF = 1
# Parámetros de AL_EFFECT_EAXREVERB en el orden de EFXEAXREVERBPROPERTIES (AL/efx-presets.h): (enum, valores).
EAX_PARAMETROS = ((0x01, 1), (0x02, 1), (0x03, 1), (0x04, 1), (0x05, 1), (0x06, 1), (0x07, 1), (0x08, 1), (0x09, 1), (0x0A, 1), (0x0B, 3),
				  (0x0C, 1), (0x0D, 1), (0x0E, 3), (0x0F, 1), (0x10, 1), (0x11, 1), (0x12, 1), (0x13, 1), (0x14, 1), (0x15, 1), (0x16, 1),
				  (0x17, 0))
# Preajustes de OpenAL Soft (AL/efx-presets.h), los 25 valores de cada uno.
EAX_PRESETS = {
	"plain": (1.0, 0.21, 0.3162, 0.1, 1.0, 1.49, 0.5, 1.0, 0.0585, 0.179, 0, 0, 0, 0.1089, 0.1, 0, 0, 0, 0.25, 1.0, 0.25, 0.0, 0.9943, 5000.0, 250.0, 0.0, 1),
	"llanura": (1.0, 0.0, 0.3162, 0.0112, 0.631, 2.13, 0.21, 0.46, 0.1778, 0.3, 0, 0, 0, 0.4467, 0.019, 0, 0, 0, 0.25, 1.0, 0.25, 0.0, 0.9943, 4399.1, 242.9, 0.0, 0),
	"bosque": (1.0, 0.3, 0.3162, 0.0224, 1.0, 1.49, 0.54, 1.0, 0.0525, 0.162, 0, 0, 0, 0.7682, 0.088, 0, 0, 0, 0.125, 1.0, 0.25, 0.0, 0.9943, 5000.0, 250.0, 0.0, 1),
	"ciudad": (1.0, 0.5, 0.3162, 0.3981, 1.0, 1.49, 0.67, 1.0, 0.073, 0.007, 0, 0, 0, 0.1427, 0.011, 0, 0, 0, 0.25, 0.0, 0.25, 0.0, 0.9943, 5000.0, 250.0, 0.0, 1),
	"callejon": (1.0, 0.3, 0.3162, 0.7328, 1.0, 1.49, 0.86, 1.0, 0.25, 0.007, 0, 0, 0, 0.9954, 0.011, 0, 0, 0, 0.125, 0.95, 0.25, 0.0, 0.9943, 5000.0, 250.0, 0.0, 1),
	"montanas": (1.0, 0.27, 0.3162, 0.0562, 1.0, 1.49, 0.21, 1.0, 0.0407, 0.3, 0, 0, 0, 0.1919, 0.1, 0, 0, 0, 0.25, 1.0, 0.25, 0.0, 0.9943, 5000.0, 250.0, 0.0, 0),
	"canon": (1.0, 0.74, 0.3162, 0.1778, 0.631, 3.89, 0.21, 0.46, 0.3162, 0.223, 0, 0, 0, 0.3548, 0.019, 0, 0, 0, 0.25, 1.0, 0.25, 0.0, 0.9943, 4399.1, 242.9, 0.0, 0),
	"piedra": (1.0, 1.0, 0.3162, 0.7079, 1.0, 2.31, 0.64, 1.0, 0.4411, 0.012, 0, 0, 0, 1.1003, 0.017, 0, 0, 0, 0.25, 0.0, 0.25, 0.0, 0.9943, 5000.0, 250.0, 0.0, 1),
	"madera": (1.0, 1.0, 0.3162, 0.1122, 0.3162, 0.79, 0.32, 0.87, 1.0, 0.032, 0, 0, 0, 0.8913, 0.029, 0, 0, 0, 0.25, 0.0, 0.25, 0.0, 0.9943, 4705.0, 99.6, 0.0, 1),
	"hormigon": (0.3645, 0.82, 0.3162, 0.7943, 0.5012, 1.72, 0.65, 1.31, 0.7079, 0.01, 0, 0, 0, 1.7783, 0.024, 0, 0, 0, 0.119, 0.07, 0.25, 0.0, 0.9943, 3762.6, 362.5, 0.0, 1),
	"capilla": (1.0, 0.84, 0.3162, 0.5623, 1.0, 4.62, 0.64, 1.23, 0.4467, 0.032, 0, 0, 0, 0.7943, 0.049, 0, 0, 0, 0.25, 0.0, 0.25, 0.11, 0.9943, 5000.0, 250.0, 0.0, 1),
	"tunel": (0.3071, 0.8, 0.3162, 0.3162, 1.0, 2.81, 0.14, 1.0, 1.6387, 0.014, 0, 0, 0, 3.2471, 0.021, 0, 0, 0, 0.25, 0.0, 0.25, 0.0, 0.9943, 5000.0, 250.0, 0.0, 1),
	"metal": (0.2109, 0.7, 0.3162, 0.7079, 0.8913, 1.72, 0.82, 0.55, 0.7943, 0.007, 0, 0, 0, 1.4125, 0.013, 0, 0, 0, 0.188, 0.26, 0.25, 0.0, 0.9943, 3316.1, 458.2, 0.0, 1),
	"cabina_avion": (0.0832, 0.8, 0.3162, 1.0, 0.7943, 0.17, 2.0, 0.41, 1.7783, 0.007, 0, 0, 0, 0.7079, 0.015, 0, 0, 0, 0.25, 0.0, 0.25, 0.0, 0.9943, 10268.2, 251.0, 0.0, 1),
}
# Cada ambiente del exterior: (preajuste, ganancia del eco, tiempo de cola o None). La ganancia sigue la de ENTORNOS
# (el juego siempre ha tenido un eco discreto: los sonidos de serie ya traen algo de sala).
EAX_EXTERIOR = {
	"campo": ("llanura", 0.06, None), "desierto": ("plain", 0.04, 1.0), "costa": ("plain", 0.05, None), "mar": ("plain", 0.04, None),
	"playa": ("plain", 0.05, None), "bosque": ("bosque", 0.16, None), "selva": ("bosque", 0.18, 1.7), "pueblo": ("ciudad", 0.24, 1.3),
	"puerto": ("ciudad", 0.28, 1.8), "base": ("ciudad", 0.16, 1.2), "aerodromo": ("plain", 0.08, 1.0), "nieve": ("llanura", 0.05, 0.9),
	"ruinas": ("callejon", 0.3, 1.9), "montana": ("montanas", 0.22, 2.6), "volcan": ("canon", 0.08, None),
}
# Interiores según el material o el tipo del edificio, y cabinas: (preajuste, ganancia, cola).
EAX_INTERIOR = {"piedra": ("piedra", 0.42, 1.5), "ladrillo": ("piedra", 0.42, 1.3), "adobe": ("piedra", 0.38, 1.0), "madera": ("madera", 0.4, 0.8),
				"hormigon": ("hormigon", 0.45, 1.4), "metal": ("metal", 0.4, 1.1), "iglesia": ("capilla", 0.45, 3.6), "tunel": ("tunel", 0.4, 2.0)}
EAX_CABINA = {"blindado": ("metal", 0.28, 0.45), "avion": ("cabina_avion", 0.2, 0.17)}
FUNDIDO_RANURAS_S = 0.15        # constante de tiempo del fundido entre ranuras de eco (llega al 95 % en unos 0,45 s)


def ganancias_ranuras(recinto_oyente: str) -> dict:
	"""Cuánto suena cada ranura de eco según dónde está quien escucha. Dentro, el eco de fuera llega apagado por la
	puerta; fuera, el de una casa donde disparan se oye salir; en la cabina manda la cabina."""
	return {"exterior": {"exterior": 1.0, "interior": 0.4, "cabina": 0.3}.get(recinto_oyente, 1.0),
			"interior": {"exterior": 0.55, "interior": 1.0, "cabina": 0.2}.get(recinto_oyente, 0.55),
			"cabina": 1.0 if recinto_oyente == "cabina" else 0.0}


# 1.4.9: reverberación por convolución (AL_SOFTX_convolution_effect) con respuestas al impulso grabadas en sitios reales.
# Van en data/sonidos/ir/ir_<tipo>.wav (o .flac u .ogg), mono o estéreo, con su CREDITOS.md. Si falta el archivo o la
# extensión, ese sitio sigue con el eco EAX.
AL_EFFECT_CONVOLUTION_SOFT = 0xA000
AL_FORMAT_MONO_FLOAT32, AL_FORMAT_STEREO_FLOAT32 = 0x10010, 0x10011
TIPOS_IR = ("iglesia", "hormigon", "tunel", "bosque", "metal")
# Nivel del eco grabado: ganancia de la ranura = GANANCIA_IR x FACTOR_IR[tipo] x FACTOR_RANURA_IR[ranura] (como mucho
# 1, el máximo de OpenAL). Calibrado con el motor OpenAL real en modo medición y las grabaciones de serie: un chasquido
# a 5 m en el sitio del oyente; se compara la energía del eco entre 0,1 y 0,5 s con la del eco EAX de ese mismo sitio.
# Diferencia con el EAX (dB)       cabina blindado  metal  búnker  iglesia  bosque  túnel
#   antes (con directo, 0,3/0,3)        +31,0       +18,6  +15,7   +10,5    +3,4   -3,5
#   sin directo, factores a 1           +31,7       +19,3  +16,2   +13,1    +9,6   -1,4
#   ahora (estos factores)               -0,1        0,0    +0,8    0,0     -0,1   -2,9
# Antes el eco grabado llegaba a sonar más fuerte que el propio sonido directo (búnker y metal). Ahora el pico del eco
# queda entre 7 y 30 dB por debajo del pico directo, y entre 0,1 y 0,5 s el eco nunca pasa de la energía del sonido
# directo (el túnel se queda 3 dB por debajo de su EAX, que sí la pasaba). Con otras grabaciones hay que volver a medir.
GANANCIA_IR = 1.0                 # la cola, sin el directo, se normaliza a energía 1
FACTOR_IR = {"iglesia": 0.22, "hormigon": 0.155, "tunel": 0.84, "bosque": 0.33, "metal": 0.108}
FACTOR_RANURA_IR = {"interior": 1.0, "exterior": 1.0, "cabina": 0.24}   # el eco EAX de la cabina es 12 dB más bajo
MAX_IR_S = 3.0
IR_SIN_DIRECTO_S = 0.003          # se descarta el sonido directo: hasta 3 ms después del pico (ya suena el sonido seco)
IR_FUNDIDO_S = 0.001              # fundido de entrada de la cola que queda


def carpeta_ir():
	return rutas.sonidos() / "ir"


def buscar_irs(carpeta=None) -> dict:
	"""{tipo: ruta} de las respuestas al impulso que hay en data/sonidos/ir."""
	carpeta = carpeta_ir() if carpeta is None else carpeta
	out = {}
	try:
		for tipo in TIPOS_IR:
			for ext in (".wav", ".flac", ".ogg"):
				r = carpeta / f"ir_{tipo}{ext}"
				if r.exists():
					out[tipo] = r
					break
	except OSError:
		pass
	return out


def preparar_ir(muestras: np.ndarray, sr: int = 48000, quitar_directo: bool = True) -> np.ndarray:
	"""Respuesta al impulso en float32 para la ranura de convolución. Como el juego ya hace sonar el sonido seco, se
	quita el sonido directo de la grabación: todo hasta IR_SIN_DIRECTO_S después del pico más fuerte, con un fundido de
	entrada corto. Lo que queda (las reflexiones y la cola) dura como mucho MAX_IR_S segundos y tiene energía 1 por
	canal, así que el nivel lo deciden solo GANANCIA_IR y sus factores, sea cual sea la grabación."""
	x = np.asarray(muestras, dtype=np.float32)
	if x.ndim == 1:
		x = x[:, None]
	x = x[:, :2]
	sr = max(1, int(sr))
	if quitar_directo and len(x):
		pico = int(np.argmax(np.abs(x).max(axis=1)))
		x = x[min(len(x), pico + int(round(IR_SIN_DIRECTO_S * sr))):].copy()
		f = min(len(x), int(round(IR_FUNDIDO_S * sr)))
		if f > 0:
			x[:f] *= (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, f, dtype=np.float32)))[:, None]
	x = x[: int(MAX_IR_S * sr)]
	e = np.sqrt((x.astype(np.float64) ** 2).sum(axis=0))
	e[e < 1e-9] = 1.0
	return np.ascontiguousarray((x / e).astype(np.float32))


def ganancia_ir(tipo: str | None, ranura: str | None) -> float:
	"""Ganancia de la ranura de convolución para ese tipo de grabación en esa ranura (sin contar el fundido de ranuras)."""
	return GANANCIA_IR * FACTOR_IR.get(tipo or "", 1.0) * FACTOR_RANURA_IR.get(ranura or "", 1.0)


def elegir_ir(recinto_oyente: str, tipo_interior: str, tipo_cabina: str, entorno: str, disponibles) -> tuple[str | None, str | None]:
	"""(ranura que sustituye, tipo de respuesta al impulso) para donde estás, o (None, None) si sigue el EAX. Solo cabe
	una a la vez: la del sitio donde estás (dentro, en la cabina o en el bosque)."""
	if recinto_oyente == "cabina":
		tipo, ranura = ("metal" if tipo_cabina == "blindado" else None), "cabina"
	elif recinto_oyente == "interior":
		tipo, ranura = (tipo_interior if tipo_interior in ("iglesia", "hormigon", "tunel", "metal") else None), "interior"
	else:
		tipo, ranura = ("bosque" if entorno in ("bosque", "selva") else None), "exterior"
	if tipo is None or tipo not in disponibles:
		return None, None
	return ranura, tipo


def valores_eax(preset: str, ganancia: float | None = None, cola: float | None = None, pan=None, brillo: float | None = None) -> list:
	"""Los 27 valores de un preajuste EAX con la ganancia, la cola, el reparto de las primeras reflexiones y el brillo
	cambiados (floats, salvo el último, que es un sí o no)."""
	v = [float(x) for x in EAX_PRESETS.get(preset, EAX_PRESETS["plain"])]
	v[-1] = int(v[-1])
	if ganancia is not None:
		v[2] = float(ganancia)
	if cola is not None:
		v[5] = max(0.1, float(cola))
	if brillo is not None:
		v[3] = float(brillo)
	if pan is not None:
		v[10:13] = [float(pan[0]), float(pan[1]), float(pan[2])]
	return v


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
	# 1.4.9: comprobar extensiones, Doppler, vectores y el reloj del dispositivo (retardo exacto de los disparos).
	al.con_149 = True
	for n, (res, args) in {"alIsExtensionPresent": (ctypes.c_char, [ctypes.c_char_p]), "alGetEnumValue": (ci, [ctypes.c_char_p]),
						   "alcIsExtensionPresent": (ctypes.c_char, [vp, ctypes.c_char_p]), "alDopplerFactor": (None, [cf]),
						   "alSpeedOfSound": (None, [cf]), "alSourcefv": (None, [cu, ci, ctypes.POINTER(cf)]),
						   "alEffectfv": (None, [cu, ci, ctypes.POINTER(cf)]), "alGetProcAddress": (vp, [ctypes.c_char_p]),
						   "alcGetInteger64vSOFT": (None, [vp, ci, ci, ctypes.POINTER(ctypes.c_int64)])}.items():
		try:
			f = getattr(al, n)
			f.restype, f.argtypes = res, args
		except AttributeError:
			al.con_149 = False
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
		lista += [ALC_OUTPUT_LIMITER_SOFT, 1 if self._limitador else 0]
		lista += [ALC_MAX_AUXILIARY_SENDS, 4, 0]          # 1.4.9: eco del recinto, y saturación y compresión de las cintas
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
		self._extensiones()
		self._ranuras: dict = {}          # nombre -> (ranura, efecto, tipo de efecto)
		self._g_ranuras: dict = {}
		self._eax_actual: dict = {}       # nombre -> lista de valores del efecto EAX puesto (para los fundidos)
		self._eax_objetivo: dict = {}
		self._t_ranuras = time.monotonic()
		if al.con_efx:
			try:
				for nombre in ("exterior", "interior", "cabina"):
					self._crear_ranura(nombre, AL_EFFECT_EAXREVERB if self.ext.get("eax") else AL_EFFECT_REVERB)
				if self.ext.get("distorsion"):
					self._crear_ranura("saturacion", AL_EFFECT_DISTORTION)
				if self.ext.get("compresor"):
					self._crear_ranura("compresor", AL_EFFECT_COMPRESSOR)
				self._irs = buscar_irs() if self.ext.get("convolucion") else {}
				self._buf_ir: dict = {}
				if self._irs:
					self._crear_ranura("convolucion", AL_EFFECT_CONVOLUTION_SOFT, adjuntar=False)
				if "exterior" in self._ranuras:
					self._slot, self._efecto = self._ranuras["exterior"][0], self._ranuras["exterior"][1]
				self._preparar_cintas()
				self.poner_entorno("campo")
				self.poner_recintos("exterior", "piedra", "blindado")
			except Exception:
				log.debug("Sin eco EFX", exc_info=True)
		if self.ext.get("doppler"):
			al.alDopplerFactor(1.0)
			al.alSpeedOfSound(343.3)
			al.alGetError()
		log.info("OpenAL listo: binaural=%s fuentes=%d eco=%s (%s, ranuras %s) salida=%s extensiones=%s", self.binaural, self.total_fuentes, bool(self._slot),
				 "EAX" if self.ext.get("eax") else "básico", ",".join(self._ranuras), f"por el juego ({self.motivo_salida})" if self.por_el_juego else "directa",
				 ",".join(k for k, v in self.ext.items() if v))

	# ------------------------------------------------------------------ 1.4.9: extensiones, ranuras de eco y cintas
	def _extensiones(self) -> None:
		"""Qué ofrece de verdad esta OpenAL Soft (se pregunta a la DLL; si algo falta, se hace sin ello)."""
		al = self.al
		ext = {"eax": False, "radio": False, "angulos": False, "canales_directos": False, "retardo": False, "doppler": False,
			   "distorsion": False, "compresor": False, "convolucion": False}
		self.ext = ext
		self._jugar_en = None
		if not getattr(al, "con_149", False):
			return
		try:
			hay = lambda n: bool(ord(al.alIsExtensionPresent(n)))
			ext["doppler"] = True
			ext["radio"] = hay(b"AL_EXT_SOURCE_RADIUS") or hay(b"AL_SOFT_source_radius")
			ext["angulos"] = hay(b"AL_EXT_STEREO_ANGLES")
			ext["canales_directos"] = hay(b"AL_SOFT_direct_channels")
			if al.con_efx:
				ext["eax"] = al.alGetEnumValue(b"AL_EFFECT_EAXREVERB") == AL_EFFECT_EAXREVERB and self._probar_efecto(AL_EFFECT_EAXREVERB)
				ext["distorsion"] = self._probar_efecto(AL_EFFECT_DISTORTION)
				ext["compresor"] = self._probar_efecto(AL_EFFECT_COMPRESSOR)
			ext["convolucion"] = al.con_efx and (hay(b"AL_SOFTX_convolution_effect") or hay(b"AL_SOFT_convolution_effect")) \
				and self._probar_efecto(AL_EFFECT_CONVOLUTION_SOFT)
			if hay(b"AL_SOFT_source_start_delay") and bool(ord(al.alcIsExtensionPresent(self.dev, b"ALC_SOFT_device_clock"))):
				fp = al.alGetProcAddress(b"alSourcePlayAtTimeSOFT")
				if fp:
					self._jugar_en = ctypes.CFUNCTYPE(None, ctypes.c_uint, ctypes.c_int64)(fp)
					ext["retardo"] = True
		except Exception:
			log.debug("No se pudieron comprobar las extensiones de OpenAL", exc_info=True)
		al.alGetError()
		self._retardo_nativo = ext["retardo"]

	def _probar_efecto(self, tipo: int) -> bool:
		al = self.al
		e = ctypes.c_uint()
		al.alGetError()
		al.alGenEffects(1, ctypes.byref(e))
		if not e.value or al.alGetError() != 0:
			return False
		al.alEffecti(e.value, AL_EFFECT_TYPE, tipo)
		ok = al.alGetError() == 0
		al.alDeleteEffects(1, ctypes.byref(e))
		al.alGetError()
		return ok

	def _crear_ranura(self, nombre: str, tipo: int, adjuntar: bool = True) -> None:
		al = self.al
		e, sl = ctypes.c_uint(), ctypes.c_uint()
		al.alGenEffects(1, ctypes.byref(e))
		al.alGenAuxiliaryEffectSlots(1, ctypes.byref(sl))
		if not (e.value and sl.value) or al.alGetError() != 0:
			return
		al.alEffecti(e.value, AL_EFFECT_TYPE, tipo)
		if al.alGetError() != 0 and tipo == AL_EFFECT_EAXREVERB:
			tipo = AL_EFFECT_REVERB
			al.alEffecti(e.value, AL_EFFECT_TYPE, tipo)
		if adjuntar:                                     # la convolución se adjunta cuando tiene su respuesta al impulso
			al.alAuxiliaryEffectSloti(sl.value, AL_EFFECTSLOT_EFFECT, e.value)
		al.alAuxiliaryEffectSlotf(sl.value, AL_EFFECTSLOT_GAIN, 0.0 if nombre != "exterior" else 1.0)
		al.alGetError()
		self._ranuras[nombre] = (sl.value, e.value, tipo)
		self._g_ranuras[nombre] = 0.0 if nombre != "exterior" else 1.0

	def _preparar_cintas(self) -> None:
		"""Cintas de guerra: saturación suave (distorsión) y compresión en paralelo, por envíos auxiliares."""
		al = self.al
		if "saturacion" in self._ranuras:
			_sl, e, _t = self._ranuras["saturacion"]
			for k, v in ((AL_DISTORTION_EDGE, 0.35), (AL_DISTORTION_GAIN, 0.3), (AL_DISTORTION_LOWPASS_CUTOFF, 6500.0),
						 (AL_DISTORTION_EQCENTER, 1800.0), (AL_DISTORTION_EQBANDWIDTH, 2600.0)):
				al.alEffectf(e, k, v)
			al.alAuxiliaryEffectSloti(_sl, AL_EFFECTSLOT_EFFECT, e)
		if "compresor" in self._ranuras:
			_sl, e, _t = self._ranuras["compresor"]
			al.alEffecti(e, AL_COMPRESSOR_ONOFF, 1)
			al.alAuxiliaryEffectSloti(_sl, AL_EFFECTSLOT_EFFECT, e)
		al.alGetError()

	def _poner_eax(self, nombre: str, valores) -> None:
		"""Pone los 27 valores de un EAX en el efecto de la ranura y lo vuelve a cargar en ella."""
		r = self._ranuras.get(nombre)
		if r is None:
			return
		sl, e, tipo = r
		al = self.al
		if tipo == AL_EFFECT_EAXREVERB:
			i = 0
			for enum, n in EAX_PARAMETROS:
				if n == 0:
					al.alEffecti(e, enum, int(valores[i]))
					i += 1
				elif n == 1:
					al.alEffectf(e, enum, float(valores[i]))
					i += 1
				else:
					al.alEffectfv(e, enum, (ctypes.c_float * 3)(*valores[i:i + 3]))
					i += 3
		else:
			# Sin EAX: la reverberación básica con los cinco parámetros de siempre.
			al.alEffectf(e, AL_REVERB_GAIN, float(valores[2]))
			al.alEffectf(e, AL_REVERB_DECAY_TIME, max(0.1, float(valores[5])))
			al.alEffectf(e, AL_REVERB_GAINHF, float(valores[3]))
			al.alEffectf(e, AL_REVERB_REFLECTIONS_GAIN, min(3.16, float(valores[8])))
			al.alEffectf(e, AL_REVERB_LATE_REVERB_GAIN, min(10.0, float(valores[13])))
		al.alAuxiliaryEffectSloti(sl, AL_EFFECTSLOT_EFFECT, e)
		al.alGetError()

	def _fijar_eax(self, nombre: str, valores, fundido: bool = True) -> None:
		valores = list(valores)
		self._eax_objetivo[nombre] = valores
		if not fundido or nombre not in self._eax_actual:
			self._eax_actual[nombre] = list(valores)
			self._poner_eax(nombre, valores)

	def _poner_ir(self, tipo: str | None) -> bool:
		"""Carga (la primera vez) y pone en la ranura de convolución la respuesta al impulso de ese tipo."""
		r = self._ranuras.get("convolucion")
		if r is None:
			return False
		sl, e, _t = r
		al = self.al
		al.alAuxiliaryEffectSloti(sl, AL_EFFECTSLOT_EFFECT, 0)
		if tipo is None:
			al.alAuxiliaryEffectSloti(sl, AL_BUFFER, 0)
			al.alGetError()
			return True
		b = self._buf_ir.get(tipo)
		if b is None:
			try:
				import soundfile as sf
				datos, sr = sf.read(str(self._irs[tipo]), dtype="float32", always_2d=True)
				x = preparar_ir(datos, int(sr))
				bb = ctypes.c_uint()
				al.alGetError()
				al.alGenBuffers(1, ctypes.byref(bb))
				al.alBufferData(bb.value, AL_FORMAT_STEREO_FLOAT32 if x.shape[1] == 2 else AL_FORMAT_MONO_FLOAT32, x.ctypes.data, x.nbytes, int(sr))
				if al.alGetError() != 0:
					raise OSError("OpenAL no acepta la respuesta al impulso")
				b = (bb.value, x)
				self._buf_ir[tipo] = b
			except Exception:
				log.warning("No se pudo cargar la respuesta al impulso %s; sigue el eco EAX", tipo, exc_info=True)
				self._irs.pop(tipo, None)
				return False
		al.alAuxiliaryEffectSloti(sl, AL_BUFFER, b[0])
		al.alAuxiliaryEffectSloti(sl, AL_EFFECTSLOT_EFFECT, e)
		ok = al.alGetError() == 0
		if not ok:
			log.warning("La convolución no ha aceptado la respuesta al impulso %s; sigue el eco EAX", tipo)
			self._irs.pop(tipo, None)
		return ok

	def _paso_convolucion(self) -> None:
		if "convolucion" not in self._ranuras:
			return
		quiero = (None, None)
		if self.convolucion and self.reverb_realista:
			quiero = elegir_ir(self.recinto_oyente, getattr(self, "tipo_interior", "piedra"), getattr(self, "tipo_cabina", "blindado"),
							   self.entorno, self._irs)
		if quiero != self.conv_actual:
			if quiero[1] is not None and not self._poner_ir(quiero[1]):
				quiero = (None, None)
			elif quiero[1] is None:
				self._poner_ir(None)
			self.conv_actual = quiero
			self._g_ranuras["convolucion"] = 0.0

	def _paso_ranuras(self) -> None:
		"""Una vez por fotograma: fundido de las ganancias de las ranuras y de los parámetros del eco de fuera."""
		if not self._ranuras:
			return
		self._paso_convolucion()
		ahora = time.monotonic()
		dt = max(0.0, min(0.25, ahora - self._t_ranuras))
		self._t_ranuras = ahora
		k = 1.0 - math.exp(-dt / FUNDIDO_RANURAS_S)
		al = self.al
		if self.reverb_realista:
			objetivo = ganancias_ranuras(self.recinto_oyente)
		else:
			objetivo = {"exterior": 1.0, "interior": 0.0, "cabina": 0.0}
		perfil = self.mezcla.perfil
		objetivo["saturacion"] = PERFILES["cintas"]["envio_saturacion"] if perfil == "cintas" else 0.0
		objetivo["compresor"] = PERFILES["cintas"]["envio_compresor"] if perfil == "cintas" else 0.0
		ranura_conv = self.conv_actual[0]
		objetivo["convolucion"] = 0.0
		if ranura_conv is not None:
			objetivo["convolucion"] = objetivo.get(ranura_conv, 0.0) * ganancia_ir(self.conv_actual[1], ranura_conv)
			objetivo[ranura_conv] = 0.0                  # esa ranura la sustituye el eco grabado
		for nombre, (sl, _e, _t) in self._ranuras.items():
			g = self._g_ranuras.get(nombre, 0.0)
			o = objetivo.get(nombre, 0.0)
			if abs(o - g) > 0.002:
				g = g + (o - g) * k
				if abs(o - g) < 0.004:
					g = o
				self._g_ranuras[nombre] = g
				al.alAuxiliaryEffectSlotf(sl, AL_EFFECTSLOT_GAIN, g)
		for nombre, obj in self._eax_objetivo.items():
			act = self._eax_actual.get(nombre)
			if act is None or act == obj:
				continue
			nuevo = [a + (b - a) * k if isinstance(b, float) else b for a, b in zip(act, obj)]
			if max(abs(a - b) for a, b in zip(nuevo, obj)) < 1e-3:
				nuevo = list(obj)
			self._eax_actual[nombre] = nuevo
			self._poner_eax(nombre, nuevo)
		al.alGetError()

	def _en_estereo(self, clave: str) -> bool:
		"""1.4.9: las camas de ambiente estéreo se quedan en estéreo (sus canales se anclan a puntos del mundo con
		AL_EXT_STEREO_ANGLES); todo lo demás se pasa a mono para poder situarlo en 3D."""
		return clave.split("#")[0] in getattr(self, "claves_estereo", ()) and bool(self.ext.get("angulos"))

	def forma(self, clave: str, muestras: np.ndarray, sr: int) -> np.ndarray:
		"""En OpenAL la forma ya va en mono (salvo las camas estéreo): es lo que se sube, y ocupa la mitad."""
		muestras = super().forma(clave, muestras, sr)
		if muestras.shape[1] > 1 and not self._en_estereo(clave):
			muestras = (muestras.astype(np.int32).mean(axis=1)).astype(np.int16)[:, None]
		elif muestras.shape[1] > 2:
			muestras = np.ascontiguousarray(muestras[:, :2])
		return muestras

	def _registrar(self, clave, muestras, sr) -> None:
		al = self.al
		estereo = muestras.ndim > 1 and muestras.shape[1] > 1 and self._en_estereo(clave)
		if estereo:
			datos = np.ascontiguousarray(muestras[:, :2])
			formato = AL_FORMAT_STEREO16
		else:
			if muestras.ndim > 1 and muestras.shape[1] > 1:
				muestras = (muestras.astype(np.int32).mean(axis=1)).astype(np.int16)[:, None]   # mono: se puede situar en 3D
			datos = np.ascontiguousarray(muestras[:, 0] if muestras.ndim > 1 else muestras)
			formato = AL_FORMAT_MONO16
		b = ctypes.c_uint()
		al.alGetError()                                  # que un error viejo no se tome por uno de este sonido
		al.alGenBuffers(1, ctypes.byref(b))
		al.alBufferData(b.value, formato, datos.ctypes.data, datos.nbytes, int(sr))
		if al.alGetError() != 0:
			log.warning("OpenAL no ha aceptado el sonido %s", clave)
			return
		viejo = self.buffers.get(clave)
		self.__dict__.setdefault("canales", {})[clave] = 2 if estereo else 1
		# alBufferData copia los datos (OpenAL Soft, LoadData): no hace falta guardar otra copia aquí. Antes se
		# guardaba y eran unos 270 MB repetidos; ahora el banco guarda las muestras sin ecualizar (Banco._formas).
		self.buffers[clave] = (b.value, None)
		if viejo:
			self._borrar_buffer(viejo[0])

	def _borrar_buffer(self, b: int) -> None:
		"""Borra un búfer. Si una fuente lo está tocando (un bucle de motor, un ambiente), OpenAL no deja borrarlo
		(AL_INVALID_OPERATION, «Deleting in-use buffer») y no borra nada: se queda apuntado y se vuelve a intentar
		cuando la fuente lo suelte (actualizar). Así cambiar de pack nunca corta lo que suena ni pierde búferes."""
		al = self.al
		al.alGetError()
		al.alDeleteBuffers(1, ctypes.byref(ctypes.c_uint(b)))
		if al.alGetError() != 0:
			self.__dict__.setdefault("_por_borrar", []).append(b)

	def _borrar_pendientes(self) -> None:
		pendientes = self.__dict__.get("_por_borrar")
		if not pendientes:
			return
		self._por_borrar = []
		for b in pendientes:
			self._borrar_buffer(b)

	def quitar(self, clave: str) -> None:
		viejo = self.buffers.get(clave)
		super().quitar(clave)
		self.__dict__.get("canales", {}).pop(clave, None)
		if viejo:
			self._borrar_buffer(viejo[0])

	def _tomar_fuente(self, s: Sonido) -> int | None:
		reservar = RESERVADAS_NAV if s.categoria != "navegacion" else 0
		if len(self.libres) > reservar:
			return self.libres.pop()
		# Sin fuentes: quitar el sonido menos importante y más bajo que tenga una (nunca uno de navegación).
		peor = None
		for o in list(self.sonidos.values()):
			if o.fuente is None or o is s or o.categoria == "navegacion":
				continue
			if o.prioridad <= s.prioridad and (peor is None or (o.prioridad, o._g) < (peor.prioridad, peor._g)):
				peor = o
		if peor is None or (peor.prioridad == s.prioridad and peor._g > s._g):
			return None
		self._soltar(peor)
		return self.libres.pop() if self.libres else None

	def _soltar(self, s: Sonido) -> None:
		# 1.4.11: la fuente se coge y se marca como soltada antes de tocarla. Si otro hilo suelta el mismo sonido a la vez,
		# antes podía dejar s.fuente en None a mitad (fallo de ctypes en las pruebas de GitHub) o devolver la misma
		# fuente dos veces a «libres», y dos sonidos acababan compartiéndola.
		fuente = s.fuente
		if fuente is None:
			return
		s.fuente = None
		al = self.al
		al.alSourceStop(fuente)
		al.alSourcei(fuente, AL_BUFFER, 0)
		# 1.4.9: la fuente vuelve limpia (la puede coger el chat de voz): sin envíos de las cintas, radio ni velocidad.
		p = s._puesto
		for i, nombre_c in ((1, "saturacion"), (2, "compresor")):
			if p.get(nombre_c):
				al.alSource3i(fuente, AL_AUXILIARY_SEND_FILTER, AL_EFFECTSLOT_NULL, i, 0)
		if p.get("radio"):
			al.alSourcef(fuente, AL_SOURCE_RADIUS, 0.0)
		if p.get("vel") and any(p["vel"]):
			al.alSource3f(fuente, AL_VELOCITY, 0.0, 0.0, 0.0)
		s._puesto = {}
		if fuente not in self.libres:
			self.libres.append(fuente)

	def _iniciar(self, s: Sonido) -> None:
		if s._g < 0.003 and not s.bucle:
			return
		f = self._tomar_fuente(s)
		if f is None:
			return
		al = self.al
		s.fuente = f
		s._puesto = {}
		al.alSourcei(f, AL_BUFFER, self.buffers[s.clave][0])
		al.alSourcei(f, AL_LOOPING, 1 if s.bucle else 0)
		# 1.4.9: la fuente puede venir de otro sonido: radio, velocidad y ángulos de vuelta a lo normal.
		if self.ext.get("radio"):
			al.alSourcef(f, AL_SOURCE_RADIUS, float(s.radio) if self.fuentes_grandes else 0.0)
			s._puesto["radio"] = float(s.radio) if self.fuentes_grandes else 0.0
		al.alSource3f(f, AL_VELOCITY, 0.0, 0.0, 0.0)
		s._puesto["vel"] = (0.0, 0.0, 0.0)
		if self.__dict__.get("canales", {}).get(s.clave, 1) == 2 and self.ext.get("angulos"):
			self._angulos_estereo(s, f, inicio=True)
		if self._ranuras:
			self._envios(s, f)
		elif self._slot:
			al.alSource3i(f, AL_AUXILIARY_SEND_FILTER, self._slot if s.categoria in ("efectos", "vehiculos") and not s.relativo else 0, 0, 0)
		self._aplicar(s)
		if s.retardo > 0 and self._jugar_en is not None:
			# Empieza en el instante exacto, con precisión de muestra (disparos automáticos a su cadencia real).
			reloj = ctypes.c_int64(0)
			al.alcGetInteger64vSOFT(self.dev, ALC_DEVICE_CLOCK_SOFT, 1, ctypes.byref(reloj))
			self._jugar_en(f, int(reloj.value + s.retardo * 1e9))
			if al.alGetError() != 0:
				al.alSourcePlay(f)
		else:
			al.alSourcePlay(f)

	def _envios(self, s: Sonido, f: int) -> None:
		"""Envíos auxiliares: 0, el eco del recinto donde está la fuente; 1 y 2, la saturación y la compresión de las
		cintas de guerra. El filtro de la fuente (oclusión, aire, cabina) se aplica también al envío del eco: lo que
		suena tapado no tiene un eco brillante."""
		al = self.al
		nombre = self.ranura_de(s)
		r = self._ranuras.get(nombre) if nombre else None
		if nombre is not None and nombre == self.conv_actual[0]:
			r = self._ranuras.get("convolucion") or r        # el eco grabado del sitio en vez del EAX
		fl = self.filtros.get(f, 0)
		quiero = (r[0] if r else AL_EFFECTSLOT_NULL, fl if r else 0)
		if s._puesto.get("envio") != quiero or (r and fl):
			al.alSource3i(f, AL_AUXILIARY_SEND_FILTER, quiero[0], 0, quiero[1])
			s._puesto["envio"] = quiero
		s._envio = nombre
		cintas = self.mezcla.perfil == "cintas" and s.categoria in ("efectos", "vehiculos") and s.bus not in ("voz", "critico", "orientacion", "interfaz")
		for i, nombre_c in ((1, "saturacion"), (2, "compresor")):
			rc = self._ranuras.get(nombre_c) if cintas else None
			q = rc[0] if rc else AL_EFFECTSLOT_NULL
			if s._puesto.get(nombre_c) != q:
				al.alSource3i(f, AL_AUXILIARY_SEND_FILTER, q, i, 0)
				s._puesto[nombre_c] = q

	def _angulos_estereo(self, s: Sonido, f: int, inicio: bool = False) -> None:
		"""Cama estéreo de ambiente: con ``s.estereo`` sus canales se quedan anclados a dos rumbos del mundo (los que
		tenían a tu izquierda y a tu derecha al empezar), así que al girarte el bosque o la playa no giran contigo. Sin
		anclar, se abren a los lados (90 grados) en vez de los 30 de serie."""
		yaw = self.oyente_rumbo + self.cabeza[0]
		if inicio:
			s._anclas = (yaw - 90.0, yaw + 90.0)
		if s.estereo and s._anclas is not None:
			izq = -((s._anclas[0] - yaw + 180.0) % 360.0 - 180.0)
			der = -((s._anclas[1] - yaw + 180.0) % 360.0 - 180.0)
		else:
			izq, der = 90.0, -90.0
		quiero = (round(izq), round(der))
		if s._puesto.get("angulos") != quiero:
			self.al.alSourcefv(f, AL_STEREO_ANGLES, (ctypes.c_float * 2)(math.radians(izq), math.radians(der)))
			s._puesto["angulos"] = quiero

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
			hf = max(0.02, min(1.0, s._hf_ocl * s._hf))
			if self._filtro_lowpass:
				al.alFilterf(fl, AL_LOWPASS_GAIN, 1.0)
				al.alFilterf(fl, AL_LOWPASS_GAINHF, hf)
			else:
				al.alFilterf(fl, AL_BANDPASS_GAIN, 1.0)
				al.alFilterf(fl, AL_BANDPASS_GAINLF, max(0.02, min(1.0, s._lf)))
				al.alFilterf(fl, AL_BANDPASS_GAINHF, hf)
			al.alSourcei(f, AL_DIRECT_FILTER, fl)
		# 1.4.9: Doppler (velocidad en los ejes de OpenAL), radio de la fuente, envíos y ángulos de la cama estéreo.
		v = s._vrel
		pv = s._puesto.get("vel")
		if pv is None or abs(v[0] - pv[0]) + abs(v[1] - pv[1]) + abs(v[2] - pv[2]) > 0.3:
			al.alSource3f(f, AL_VELOCITY, v[0], v[2], -v[1])
			s._puesto["vel"] = v
		if self.ext.get("radio"):
			r = float(s.radio) if self.fuentes_grandes else 0.0
			if s._puesto.get("radio") != r:
				al.alSourcef(f, AL_SOURCE_RADIUS, r)
				s._puesto["radio"] = r
		if self._ranuras:
			self._envios(s, f)
		if s._anclas is not None and self.ext.get("angulos"):
			self._angulos_estereo(s, f)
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
		self._paso_ranuras()
		super().actualizar()
		self.al.alGetError()                             # 1.4.9: los errores sueltos del fotograma, fuera
		# Los sonidos de una vez que ya han acabado devuelven su fuente antes de tiempo.
		estado = ctypes.c_int()
		for s in list(self.sonidos.values()):
			if s.fuente is not None and not s.bucle:
				self.al.alGetSourcei(s.fuente, AL_SOURCE_STATE, ctypes.byref(estado))
				if estado.value != AL_PLAYING and time.monotonic() - s.t0 > 0.05:
					self.parar(s.id)
		if self.__dict__.get("_por_borrar"):
			self._t_borrar = getattr(self, "_t_borrar", 0) + 1
			if self._t_borrar % 30 == 0:                 # cada medio segundo: los búferes viejos que ya nadie toca
				self._borrar_pendientes()

	def poner_entorno(self, entorno: str) -> None:
		"""El eco del exterior (o, sin el eco realista, el único eco, que sigue al ambiente donde estás, como antes)."""
		if entorno == self.entorno and self._eax_objetivo.get("exterior") is not None and getattr(self, "_realista_puesto", None) == self.reverb_realista:
			return
		self.entorno = entorno
		self._realista_puesto = self.reverb_realista
		if not self._efecto:
			return
		if self.reverb_realista and entorno in ("interior", "cabina"):
			return                                       # dentro manda la ranura de interior; la de fuera se queda como estaba
		self._fijar_eax("exterior", self._valores_entorno(entorno))

	def _valores_entorno(self, entorno: str) -> list:
		if self.ext.get("eax") and self.reverb_realista and entorno in EAX_EXTERIOR:
			preset, g, cola = EAX_EXTERIOR[entorno]
			return valores_eax(preset, g, cola, getattr(self, "reflejos", None), 0.006 if entorno == "nieve" else None)
		# Sin EAX o sin el eco realista: los valores de siempre (ENTORNOS) en el orden de EAX.
		g, cola, brillo, refl, tarde = ENTORNOS.get(entorno, ENTORNOS["campo"])
		v = valores_eax("plain", g, cola, None, brillo)
		v[8], v[13] = refl, tarde
		return v

	def poner_recintos(self, oyente: str, interior: str = "piedra", cabina: str = "blindado") -> None:
		super().poner_recintos(oyente, interior, cabina)
		if not self._ranuras:
			return
		clave = (interior, cabina, self.ext.get("eax"))
		if getattr(self, "_recintos_puestos", None) == clave:
			return
		self._recintos_puestos = clave
		if self.ext.get("eax"):
			p, g, cola = EAX_INTERIOR.get(interior, EAX_INTERIOR["piedra"])
			self._fijar_eax("interior", valores_eax(p, g, cola), fundido=False)
			p, g, cola = EAX_CABINA.get(cabina, EAX_CABINA["blindado"])
			self._fijar_eax("cabina", valores_eax(p, g, cola), fundido=False)
		else:
			self._fijar_eax("interior", self._valores_entorno("interior"), fundido=False)
			self._fijar_eax("cabina", self._valores_entorno("cabina"), fundido=False)

	def poner_reflejos(self, pan) -> None:
		"""Las primeras reflexiones del exterior llegan del lado de la pared cercana (AL_EAXREVERB_REFLECTIONS_PAN)."""
		super().poner_reflejos(pan)
		if not self.ext.get("eax") or not self.reverb_realista or "exterior" not in self._eax_objetivo:
			return
		x, y, z = pan if pan is not None else (0.0, 0.0, 0.0)
		v = list(self._eax_objetivo["exterior"])
		v[10:13] = [float(x), float(z), float(-y)]          # ejes de OpenAL
		self._eax_objetivo["exterior"] = v

	def cerrar(self) -> None:
		try:
			super().cerrar()
			al = self.al
			for f in list(self.libres):
				al.alDeleteSources(1, ctypes.byref(ctypes.c_uint(f)))
			for fl in self.filtros.values():
				al.alDeleteFilters(1, ctypes.byref(ctypes.c_uint(fl)))
			for b in [v[0] for v in self.buffers.values()] + list(self.__dict__.get("_por_borrar", [])):
				al.alDeleteBuffers(1, ctypes.byref(ctypes.c_uint(b)))
			for sl, e, _t in getattr(self, "_ranuras", {}).values():
				al.alDeleteAuxiliaryEffectSlots(1, ctypes.byref(ctypes.c_uint(sl)))
				al.alDeleteEffects(1, ctypes.byref(ctypes.c_uint(e)))
			for b, _x in getattr(self, "_buf_ir", {}).values():
				al.alDeleteBuffers(1, ctypes.byref(ctypes.c_uint(b)))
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

	# Aquí el banco no guarda las formas: los sonidos de pygame ya ocupan el doble (estéreo a 48 kHz) y guardar además
	# las muestras sin ecualizar serían unos 350 MB más. Cambiar la ecualización vuelve a leer el disco, pero en
	# segundo plano, sin congelar el juego.
	conservar_formas = False

	def preparar(self, clave: str, forma: np.ndarray, sr: int, ajustes: tuple | None = None) -> tuple:
		"""La ecualización general, el paso a 48 kHz y a estéreo y el ajuste de agudos de cada oído (exacto aquí, canal
		por canal). Puede ir en un hilo de trabajo."""
		ajustes = self.ajustes_carga() if ajustes is None else ajustes
		datos, sr, duracion = super().preparar(clave, forma, sr, ajustes)
		muestras = datos if datos.ndim > 1 else datos[:, None]
		if sr != SR:
			n = int(len(muestras) * SR / sr)
			idx = np.linspace(0, len(muestras) - 1, n).astype(int)
			muestras = muestras[idx]
		if muestras.shape[1] == 1:
			muestras = np.repeat(muestras, 2, axis=1)
		muestras = muestras[:, :2]
		oido = ajustes[1] or (0.0, 0.0)
		if any(oido):
			muestras = muestras.copy()
		for canal, db in enumerate(oido):
			if db:
				muestras[:, canal:canal + 1] = ecualizar(muestras[:, canal:canal + 1], SR, "realzar_agudos" if db > 0 else "suavizar_agudos", abs(db))
		return (np.ascontiguousarray(muestras), SR, duracion)

	def _registrar(self, clave, muestras, sr) -> None:
		if sr != SR or muestras.ndim == 1 or muestras.shape[1] != 2:
			muestras, sr, _ = self.preparar(clave, self.forma(clave, muestras, sr), sr, (("plana", 0.0), self.ajustes_carga()[1]))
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
		canal, s.fuente = s.fuente, None          # 1.4.11: igual que en OpenAL, sin carreras entre hilos
		if canal is not None:
			try:
				canal.stop()
			except Exception:
				log.debug("Canal ya parado", exc_info=True)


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
				 "audio.ganancia_izquierda_db", "audio.ganancia_derecha_db", "audio.propagacion", "audio.hrtf_nombre",
				 # 1.4.9: realismo del sonido 3D y seguimiento de cabeza
				 "audio.doppler", "audio.absorcion_aire", "audio.orientacion_3d", "audio.reverb_realista", "audio.fuentes_grandes",
				 "audio.perfil_mezcla", "audio.seguimiento_cabeza", "audio.cabeza_puerto", "audio.cabeza_invertir", "audio.convolucion")


def configurar_149(m, c) -> None:
	"""Las opciones del realismo 3D de la 1.4.9 en el motor (las demás, como la cabina o la fauna, las mira el sonido
	del mundo en cada momento)."""
	m.doppler = bool(c.obtener("audio.doppler", True))
	m.absorcion = bool(c.obtener("audio.absorcion_aire", True))
	m.orientacion_3d = bool(c.obtener("audio.orientacion_3d", True))
	m.fuentes_grandes = bool(c.obtener("audio.fuentes_grandes", True))
	realista = bool(c.obtener("audio.reverb_realista", True))
	if realista != m.reverb_realista:
		m.reverb_realista = realista
		entorno, m.entorno = m.entorno, ""
		m.poner_entorno(entorno or "campo")
	m.mezcla.poner_perfil(str(c.obtener("audio.perfil_mezcla", "tactico")))
	m.convolucion = bool(c.obtener("audio.convolucion", True))
	try:
		seguimiento_cabeza.configurar(bool(c.obtener("audio.seguimiento_cabeza", False)), int(c.obtener("audio.cabeza_puerto", 4242)),
									  bool(c.obtener("audio.cabeza_invertir", False)))
	except Exception:
		log.warning("No se pudo poner en marcha el seguimiento de cabeza", exc_info=True)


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
	configurar_149(m, c)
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
				banco.recargar(motivo="oido")     # 1.4.9: en segundo plano, sin congelar el juego
			except Exception:
				log.exception("No se pudieron recargar los sonidos")
	if not getattr(app, "_oyente_mezcla", False) and hasattr(c, "oyentes"):
		app._oyente_mezcla = True
		c.oyentes.append(lambda clave, valor: configurar(app) if clave in CLAVES_MEZCLA else None)
