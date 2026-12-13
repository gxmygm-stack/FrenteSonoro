"""La mezcla: bus de prioridades, ducking, tope de voces por bus, limitador, supresión y ajuste por oído.

Cada sonido va a un **bus** (voz, avisos críticos, orientación, interfaz, cuerpo, radio, combate, vehículos y
ambiente; ver ``data/datos/mezcla.json``). Una vez por fotograma, ``Mezcla.fotograma`` mira qué buses están sonando de
verdad (por encima de su umbral) y calcula cuánto hay que bajar cada bus de menos nivel (**ducking**), con ataque
rápido y suelta lenta para que no «bombee». El motor multiplica la ganancia de cada sonido por ``factor(bus)``.

- **Tope de voces**: cada bus admite un número de sonidos audibles a la vez. Uno nuevo roba la plaza al menos
  importante y más bajo del bus: si es un sonido suelto se apaga en 40 ms (sin chasquido); si es un bucle se queda en
  silencio y vuelve cuando haya plaza.
- **Limitador**: si la suma de lo que suena (raíz de la suma de cuadrados de las ganancias) pasa del umbral, baja
  los buses no protegidos lo justo, con ataque de 20 ms y suelta lenta. Además, el motor OpenAL enciende el limitador
  de picos de la salida de OpenAL Soft (``ALC_OUTPUT_LIMITER_SOFT``), que trabaja muestra a muestra.
- **Supresión**: ``nivel`` de 0 a 1 que pone la partida; cierra los agudos (paso bajo) y baja un poco los buses no
  protegidos, y sube la respiración y el latido. Se suaviza aquí y baja sola si nadie la renueva.
- **Ajuste por oído**: agudos (dB, positivo realza, negativo suaviza) y ganancia (dB) de cada oído. Con OpenAL y HRTF
  no hay acceso a cada canal de salida, así que se reparte por sonido según su lado (un sonido a la derecha toma el
  ajuste del oído derecho; uno de frente, la media). En el motor estéreo es exacto.

Nada de esto depende de OpenAL: se prueba con el motor base.

Desde la 1.4.9, además:

- **Perfil de mezcla** (``perfil``): «tactico» (el de siempre, máxima inteligibilidad), «realista» (HDR dinámico: una
  explosión grande cercana empuja un instante todo lo demás hacia abajo, ``empujar``) y «cintas» (cintas de guerra:
  compresión paralela y saturación suave; el motor OpenAL las hace con los efectos EFX de compresor y distorsión y, sin
  ellos, con una curva de ganancia).
- **Modo escucha** (``escucha``, 0 a 1): quieto y agachado o tumbado, el ambiente y el combate lejano bajan y los
  sonidos de cerca (pasos, recargas, roces) suben y ganan presencia.
- **Conmoción** (``conmocion``): tras una explosión grande muy cerca, paso bajo profundo de 2 a 4 segundos en lo que no
  está protegido. La voz, los avisos y las señales de orientación nunca se tocan.
"""
from __future__ import annotations

import math
import time

from ..nucleo import cifrado, registro, rutas

log = registro.log("mezcla")

POR_DEFECTO = {
	"buses": {
		"voz": {"nivel": 5, "atenua": 0.55, "protegido": True, "tope": 4, "umbral": 0.02},
		"critico": {"nivel": 4, "atenua": 0.5, "protegido": True, "tope": 8, "umbral": 0.05},
		"orientacion": {"nivel": 4, "atenua": 0.0, "protegido": True, "tope": 0, "umbral": 1.0},
		"interfaz": {"nivel": 4, "atenua": 0.0, "protegido": True, "tope": 8, "umbral": 1.0},
		"cuerpo": {"nivel": 3, "atenua": 0.0, "protegido": True, "tope": 4, "umbral": 1.0},
		"radio": {"nivel": 3, "atenua": 0.4, "protegido": False, "tope": 4, "umbral": 0.05},
		"combate": {"nivel": 2, "atenua": 0.3, "protegido": False, "tope": 24, "umbral": 0.35},
		"vehiculos": {"nivel": 1, "atenua": 0.0, "protegido": False, "tope": 12, "umbral": 1.0},
		"ambiente": {"nivel": 0, "atenua": 0.0, "protegido": False, "tope": 8, "umbral": 1.0},
	},
	"categoria_a_bus": {"efectos": "combate", "vehiculos": "vehiculos", "ambiente": "ambiente", "navegacion": "orientacion", "interfaz": "interfaz",
						"radio": "radio", "chat_voz": "radio", "voz": "voz", "critico": "critico", "cuerpo": "cuerpo"},
	"prefijos": [["voz/narrador", "voz"], ["radio/", "radio"], ["voz/", "radio"]],
	"criticos": ["granada_cae", "granada_aviso", "bala_pasa", "alarma_daño", "metralla", "sin_municion", "trampa_punji", "explosion_granada"],
	"cuerpo": ["latido", "respiracion"],
	"musica_en_bus": "ambiente",
	"suelo_ducking": 0.12,
	"ataque_s": 0.06,
	"suelta_s": 0.45,
	"limitador": {"umbral": 1.25, "suelo": 0.3, "ataque_s": 0.02, "suelta_s": 0.35},
	"supresion": {"paso_bajo": 0.85, "baja_volumen": 0.3, "subida_s": 0.12, "bajada_por_segundo": 0.35, "suavizado_s": 0.6,
				  "respiracion": {"clave": "respiracion", "volumen": 0.55}, "latido": {"clave": "latido", "volumen": 0.6, "tono_extra": 0.3}},
	"volumenes_accesibles": {"audio.volumen_general": 0.9, "audio.volumen_efectos": 0.75, "audio.volumen_vehiculos": 0.65, "audio.volumen_ambiente": 0.4,
							 "audio.volumen_navegacion": 1.0, "audio.volumen_interfaz": 0.8, "audio.volumen_musica": 0.25, "audio.volumen_alertas": 1.0,
							 "audio.mezcla_ducking": 0.75, "audio.mezcla_limitador": True},
}


# 1.4.9: perfiles de mezcla (opción audio.perfil_mezcla).
PERFILES = {
	"tactico": {},
	"realista": {"hdr_baja": 0.6},                              # cuánto baja lo demás en el pico de una explosión cercana
	"cintas": {"exponente": 0.78, "realce": 1.12, "envio_saturacion": 0.22, "envio_compresor": 0.45, "cola_reverb": 1.3},
}
# Modo escucha: cuánto baja el ambiente y el combate lejano, y cuánto suben los sonidos de cerca.
ESCUCHA = {"ambiente": 0.4, "combate_lejano": 0.65, "realce_cerca": 1.8, "graves_cerca": 0.5, "musica": 0.5, "distancia_cerca": 35.0}
# Conmoción: cuánto se cierran los agudos y cuánto baja el volumen en el pico.
CONMOCION = {"paso_bajo": 0.93, "baja_volumen": 0.35}


def cargar_datos() -> dict:
	"""data/datos/mezcla.json encima de los valores de serie (lo que falte o esté mal se toma de aquí)."""
	datos = {k: (dict(v) if isinstance(v, dict) else v) for k, v in POR_DEFECTO.items()}
	try:
		r = cifrado.ruta(rutas.datos() / "mezcla.json")
		leido = cifrado.leer_json(r) if r is not None and cifrado.existe(r) else None
	except Exception:
		log.warning("No se pudo leer mezcla.json; se usan los valores de serie", exc_info=True)
		leido = None
	if isinstance(leido, dict):
		for k, v in leido.items():
			if k.startswith("_") or k not in POR_DEFECTO:
				continue
			if isinstance(POR_DEFECTO[k], dict) and isinstance(v, dict):
				datos[k] = dict(POR_DEFECTO[k], **v)
			elif type(v) is type(POR_DEFECTO[k]) or (isinstance(v, (int, float)) and isinstance(POR_DEFECTO[k], (int, float))):
				datos[k] = v
	return datos


def volumenes_accesibles() -> dict:
	"""Los volúmenes pensados para la accesibilidad (botón «Restablecer volúmenes accesibles» del mezclador)."""
	return dict(cargar_datos()["volumenes_accesibles"])


def _hacia(actual: float, objetivo: float, dt: float, ataque: float, suelta: float) -> float:
	"""Acerca actual a objetivo: rápido al bajar (ataque) y despacio al subir (suelta). Filtro de un polo."""
	tau = ataque if objetivo < actual else suelta
	if tau <= 0:
		return objetivo
	return objetivo + (actual - objetivo) * math.exp(-dt / tau)


class Mezcla:
	def __init__(self, datos: dict | None = None):
		self.datos = datos or cargar_datos()
		self.buses: dict = self.datos["buses"]
		self.nivel = {b: int(c.get("nivel", 0)) for b, c in self.buses.items()}
		self.cat_bus: dict = self.datos["categoria_a_bus"]
		self.prefijos = [tuple(p) for p in self.datos["prefijos"] if isinstance(p, (list, tuple)) and len(p) == 2]
		self.criticos = set(self.datos["criticos"])
		self.cuerpo = set(self.datos["cuerpo"])
		# Opciones (las pone configurar() desde la configuración).
		self.intensidad = 0.75             # cuánto ducking (0 nada, 1 el de mezcla.json)
		self.limitador = True
		self.atenuacion_habla = 0.5        # cuánto baja lo de menos nivel mientras habla la voz (la opción de siempre)
		self.supresion_intensidad = 0.6    # cuánto se nota la supresión (0 desactivada)
		self.eq_oido = (0.0, 0.0)          # dB de agudos (izquierdo, derecho): positivo realza, negativo suaviza
		self.ganancia_oido = (1.0, 1.0)    # factor lineal (izquierdo, derecho)
		# Estado.
		self.factores = {b: 1.0 for b in self.buses}
		self.objetivos = {b: 1.0 for b in self.buses}
		self.actividad = {b: 0.0 for b in self.buses}
		self._acum = {b: 0.0 for b in self.buses}
		self.limite = 1.0
		self.carga = 0.0
		self._carga_acum = 0.0
		self.supresion = 0.0               # nivel suavizado que se aplica
		self.supresion_objetivo = 0.0
		self.factor_musica = 1.0
		self._t = time.monotonic()
		self.hablando = False
		# 1.4.9: perfil de mezcla, HDR, modo escucha y conmoción.
		self.perfil = "tactico"
		self.hdr = 0.0                     # cuánto empuja ahora una explosión grande (perfil realista)
		self._hdr_hasta = 0.0
		self._hdr_pico = 0.0
		self._hdr_suelta = 1.2
		self.escucha_objetivo = 0.0
		self.escucha = 0.0                 # 0 normal, 1 escuchando del todo (suavizado)
		self.conmocion = 0.0
		self._conm_hasta = 0.0
		self._conm_dur = 1.0

	# ------------------------------------------------------------------ 1.4.9: perfiles, HDR, escucha y conmoción
	def poner_perfil(self, perfil: str) -> None:
		self.perfil = perfil if perfil in PERFILES else "tactico"

	def empujar(self, fuerza: float, segundos: float = 1.2) -> None:
		"""Perfil realista: una explosión grande o un cañonazo cercano sube el «techo» y baja lo demás un momento."""
		if self.perfil != "realista":
			return
		fuerza = max(0.0, min(1.0, float(fuerza)))
		if fuerza >= self.hdr:
			self._hdr_pico = fuerza
			self._hdr_hasta = time.monotonic()
			self._hdr_suelta = max(0.3, float(segundos))
			self.hdr = fuerza

	def factor_hdr(self, bus: str) -> float:
		"""Lo que baja un bus no protegido por el HDR (1 si no hay nada)."""
		if self.hdr <= 0 or self.protegido(bus):
			return 1.0
		return 1.0 - PERFILES["realista"]["hdr_baja"] * self.hdr

	def poner_conmocion(self, segundos: float) -> None:
		segundos = max(0.0, min(4.0, float(segundos)))
		ahora = time.monotonic()
		if ahora + segundos > self._conm_hasta:
			self._conm_hasta = ahora + segundos
			self._conm_dur = max(0.5, segundos)

	def curva_perfil(self, g: float, bus: str) -> float:
		"""Cintas de guerra sin EFX: compresión suave (lo flojo sube, lo fuerte casi igual)."""
		if self.perfil != "cintas" or self.protegido(bus) or g <= 0:
			return g
		return min(g * 1.6, g ** PERFILES["cintas"]["exponente"] * PERFILES["cintas"]["realce"])

	def _paso_149(self, dt: float, ahora: float) -> None:
		if self.hdr > 0:
			pasado = ahora - self._hdr_hasta
			self.hdr = max(0.0, self._hdr_pico * (1.0 - pasado / self._hdr_suelta)) if pasado > 0 else self._hdr_pico
		self.escucha = _hacia(self.escucha, self.escucha_objetivo, dt, 0.15, 0.35)   # entra despacio (contener la respiración), sale rápido
		if self.escucha < 0.003:
			self.escucha = 0.0
		resto = self._conm_hasta - ahora
		self.conmocion = max(0.0, min(1.0, resto / self._conm_dur)) if resto > 0 else 0.0

	# ------------------------------------------------------------------ clasificar
	def bus_de(self, clave: str, categoria: str) -> str:
		base = clave.split("#")[0]
		if base in self.criticos:
			return "critico"
		if base in self.cuerpo:
			return "cuerpo"
		for prefijo, bus in self.prefijos:
			if base.startswith(prefijo):
				return bus
		bus = self.cat_bus.get(categoria, "combate")
		return bus if bus in self.buses else "combate"

	def protegido(self, bus: str) -> bool:
		return bool(self.buses.get(bus, {}).get("protegido", False))

	def tope(self, bus: str) -> int:
		return int(self.buses.get(bus, {}).get("tope", 32))

	# ------------------------------------------------------------------ cada fotograma
	def anotar(self, bus: str, g0: float, g: float) -> None:
		"""Lo que suena en este fotograma: g0 es la ganancia antes del ducking (para saber qué buses suenan) y g, la final."""
		if g0 >= self.buses.get(bus, {}).get("umbral", 1.0) and g0 > self._acum.get(bus, 0.0):
			self._acum[bus] = g0
		self._carga_acum += g * g

	def fotograma(self, hablando: bool = False, ahora: float | None = None) -> None:
		"""Cierra el fotograma: actividad de cada bus, ducking que toca, limitador y supresión, suavizados."""
		ahora = time.monotonic() if ahora is None else ahora
		dt = max(0.0, min(0.25, ahora - self._t))
		self._t = ahora
		self.actividad = self._acum
		self._acum = {b: 0.0 for b in self.buses}
		self.carga = math.sqrt(self._carga_acum)
		self._carga_acum = 0.0
		self.hablando = hablando
		suelo = float(self.datos.get("suelo_ducking", 0.12))
		activos = [(self.nivel[b], b) for b, a in self.actividad.items() if a > 0 and self.buses[b].get("atenua", 0) > 0]
		musica = 1.0
		for b, conf in self.buses.items():
			f = 1.0
			if not conf.get("protegido"):
				n = self.nivel[b]
				for nv, h in activos:
					if nv > n:
						f *= 1.0 - self.intensidad * float(self.buses[h]["atenua"])
				f = max(suelo, f)
				if b == self.datos.get("musica_en_bus", "ambiente"):
					musica = f                     # la música no baja con la voz del juego (en los menús «bombearía»)
				if hablando and self.nivel.get("voz", 5) > n:
					f *= self.atenuacion_habla     # la voz del juego (lector o SAPI): la atenuación de siempre
			self.objetivos[b] = f
			self.factores[b] = _hacia(self.factores[b], f, dt, float(self.datos.get("ataque_s", 0.06)), float(self.datos.get("suelta_s", 0.45)))
		musica *= 1.0 - ESCUCHA["musica"] * self.escucha        # modo escucha: la música se aparta
		self.factor_musica = _hacia(self.factor_musica, musica, dt, 0.15, float(self.datos.get("suelta_s", 0.45)) * 2)
		# Limitador de la mezcla (por control): lo que pase del umbral se baja en los buses no protegidos.
		lim = self.datos["limitador"]
		objetivo = 1.0
		if self.limitador and self.carga > float(lim["umbral"]):
			objetivo = max(float(lim["suelo"]), float(lim["umbral"]) / self.carga * self.limite)
		self.limite = min(1.0, _hacia(self.limite, min(1.0, objetivo), dt, float(lim["ataque_s"]), float(lim["suelta_s"])))
		# Supresión: el objetivo baja solo; el nivel aplicado lo sigue suavizado.
		sup = self.datos["supresion"]
		self.supresion_objetivo = max(0.0, self.supresion_objetivo - float(sup["bajada_por_segundo"]) * dt)
		destino = self.supresion_objetivo * self.supresion_intensidad
		self.supresion = _hacia(self.supresion, destino, dt, float(sup["suavizado_s"]), float(sup["subida_s"]))   # sube rápido, baja despacio
		if self.supresion < 0.003:
			self.supresion = 0.0
		self._paso_149(dt, ahora)

	def factor(self, bus: str) -> float:
		"""Ganancia de un bus: ducking, limitador y la parte de volumen de la supresión."""
		f = self.factores.get(bus, 1.0)
		if not self.protegido(bus):
			f *= self.limite
			if self.supresion > 0:
				f *= 1.0 - float(self.datos["supresion"]["baja_volumen"]) * self.supresion
			if self.conmocion > 0:
				f *= 1.0 - CONMOCION["baja_volumen"] * self.conmocion
		return f

	def agudos_supresion(self, bus: str) -> float:
		"""Ganancia de agudos (0 a 1) que deja la supresión en este bus."""
		if (self.supresion <= 0 and self.conmocion <= 0) or self.protegido(bus):
			return 1.0
		hf = 1.0 - float(self.datos["supresion"]["paso_bajo"]) * self.supresion
		if self.conmocion > 0:
			hf *= 1.0 - CONMOCION["paso_bajo"] * self.conmocion
		return max(0.03, hf)

	def poner_supresion(self, nivel: float) -> None:
		self.supresion_objetivo = max(0.0, min(1.0, float(nivel)))

	# ------------------------------------------------------------------ por oído
	def por_oido(self, x: float, y: float, z: float) -> tuple[float, float]:
		"""(ganancia, dB de agudos) para un sonido en la posición relativa (derecha, delante, arriba)."""
		gi, gd = self.ganancia_oido
		ei, ed = self.eq_oido
		if gi == gd == 1.0 and ei == ed == 0.0:
			return 1.0, 0.0
		d = math.sqrt(x * x + y * y + z * z)
		lado = x / d if d > 1e-6 else 0.0
		derecha = (1.0 + lado) / 2.0
		return (1 - derecha) * gi + derecha * gd, (1 - derecha) * ei + derecha * ed

	def estado(self) -> dict:
		"""Resumen para el registro y las pruebas."""
		return {"factores": {b: round(f, 3) for b, f in self.factores.items()}, "limite": round(self.limite, 3), "carga": round(self.carga, 3),
				"supresion": round(self.supresion, 3), "musica": round(self.factor_musica, 3), "perfil": self.perfil, "hdr": round(self.hdr, 3),
				"escucha": round(self.escucha, 3), "conmocion": round(self.conmocion, 3)}
