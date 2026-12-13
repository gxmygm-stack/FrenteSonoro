"""Clima que cambia durante la partida (1.4.0), con parte meteorológico por radio.

Como en Foxhole, el tiempo afecta a la movilidad y a la visibilidad y puede frenar los vehículos; y como sus estaciones
meteorológicas, un parte por radio avisa antes del cambio («Tormenta en 2 minutos»): el jugador ciego tiene la información
de antemano. La lluvia y la tormenta tapan los pasos y bajan el oído de bots y jugador, la niebla les quita vista y el
barro (que deja la lluvia) y la nieve bajan la velocidad máxima de los vehículos de tierra.

Se activa con la opción «Clima cambiante» (frente.clima_dinamico: mapa, siempre o nunca), con el tiempo «cambiante» al
crear la partida o con «clima»: {"dinamico": true} en la ficha del mapa. Los datos están en data/datos/clima.json.

Viento (1.4.8, física realista): un vector de viento global por partida, ``sim.viento = [rumbo, m/s]``, con el rumbo en
la convención meteorológica (de dónde VIENE: 0 = viento del norte, 90 = del este). Su fuerza depende del tiempo («viento»
en cada estado de clima.json, o VIENTO_ESTADO), cambia poco a poco y rola al cambiar el tiempo, con rachas en tormenta y
en los días de viento. Mueve a los paracaidistas, las cortinas de humo, las balas (deriva), los proyectiles de mortero,
artillería y bombas, y a los aviones y helicópteros (con turbulencia en tormenta). Una partida puede fijarlo con la
opción «viento»: [rumbo, m/s]. Se manda en la instantánea («viento») y con el evento «viento» cuando rola o cambia de
fuerza. El azar sale de ``sim.rng_fisica`` (con semilla, aparte del azar del resto del juego).
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from .frente import ajustes

SERIE = ("despejado", "viento", "niebla", "lluvia", "tormenta", "nieve")
# m/s (mínimo, máximo) del viento con cada tiempo de serie; un estado de clima.json puede traer «viento»: [min, max].
VIENTO_ESTADO = {"despejado": (0.5, 4.0), "viento": (7.0, 13.0), "niebla": (0.0, 2.0), "lluvia": (2.0, 7.0), "tormenta": (10.0, 18.0),
				 "nieve": (2.0, 8.0)}
VIENTO_HUMO = 0.6            # el humo se desplaza a esta fracción del viento


# 1.4.0, para los mods: un estado nuevo en «estados» de clima.json (por ejemplo «ventisca», «monzon» o «ceniza») dice
# «como»: el estado de serie al que se parece (sus sonidos de lluvia o viento y sus avisos), y puede traer «vista» y
# «oido» (multiplican lo que ven y oyen bots y jugador), «barro», «frena», «nombre» y «aviso» (lo que se dice al llegar).
def estado(c: str) -> dict:
	e = ajustes("clima").get("estados", {}).get(c or "despejado")
	return e if isinstance(e, dict) else {}


def base(c: str) -> str:
	"""El estado de serie que hace de un estado de un mod (para los sonidos del tiempo y lo que tapa los pasos)."""
	if not c or c in SERIE:
		return c or "despejado"
	b = str(estado(c).get("como") or "despejado")
	return b if b in SERIE else "despejado"


def factor(c: str, campo: str, tabla: dict) -> float:
	"""Lo que multiplica la vista («vista») o el oído («oido») un estado: el suyo, o el de su estado de serie."""
	if c in tabla:
		return tabla[c]
	v = estado(c).get(campo)
	return float(v) if isinstance(v, (int, float)) else tabla.get(base(c), 1.0)


def rango_viento(c: str) -> tuple[float, float]:
	v = estado(c).get("viento")
	if isinstance(v, (list, tuple)) and len(v) == 2:
		try:
			return float(v[0]), float(v[1])
		except (TypeError, ValueError):
			pass
	return VIENTO_ESTADO.get(base(c), (0.5, 4.0))


def viento_inicial(sim) -> list:
	"""[rumbo de donde viene, m/s] al empezar la partida: el de la opción «viento» o uno al azar según el tiempo."""
	fijo = sim.opciones.get("viento")
	if isinstance(fijo, (list, tuple)) and len(fijo) == 2:
		return [float(fijo[0]) % 360.0, max(0.0, float(fijo[1]))]
	c = str(sim.opciones.get("clima", "despejado"))
	if c == "cambiante":
		c = "despejado"
	lo, hi = rango_viento(c)
	rng = sim.rng_fisica
	return [round(rng.uniform(0.0, 360.0), 1), round(rng.uniform(lo, hi), 2)]


def vector_viento(sim) -> tuple[float, float]:
	"""(wx, wy) en m/s: hacia dónde empuja el viento (al revés de su rumbo meteorológico)."""
	v = getattr(sim, "viento", None)
	if not v or v[1] <= 0.0:
		return (0.0, 0.0)
	dx, dy, _ = geo.direccion(v[0] + 180.0)
	return (dx * v[1], dy * v[1])


def turbulencia(sim) -> float:
	"""0..1: lo que zarandea el aire a los aviones (tormenta y viento fuerte)."""
	b = base(str(sim.opciones.get("clima", "despejado")))
	m = (getattr(sim, "viento", None) or [0, 0])[1]
	return max(0.0, min(1.0, (m - 8.0) / 10.0)) if b in ("tormenta", "viento") else 0.0


class Clima:
	def __init__(self, frente):
		self.f = frente
		self.sim = frente.sim
		self.c = ajustes("clima")
		self.dinamico = False
		self.siguiente = None
		self.t_cambio = 0.0
		self.avisado = False
		self.barro = 0.0
		self._cambiante = str(self.sim.opciones.get("clima", "despejado")) == "cambiante"
		self.viento_fijo = isinstance(self.sim.opciones.get("viento"), (list, tuple))
		v = getattr(self.sim, "viento", None) or [0.0, 0.0]
		self.viento_base = [float(v[0]), float(v[1])]       # el viento sin rachas, que va hacia el objetivo
		self.viento_objetivo = list(self.viento_base)

	@property
	def actual(self) -> str:
		return str(self.sim.opciones.get("clima", "despejado"))

	def _ficha(self) -> dict:
		c = (getattr(self.sim.mapa, "ficha", {}) or {}).get("clima")
		return c if isinstance(c, dict) else {}

	def configurar(self) -> None:
		modo = self.f.op.get("clima_dinamico", "mapa")
		if modo is True:
			modo = "siempre"
		elif modo is False:
			modo = "nunca"
		fm = self._ficha()
		especial = self.f.modo_id in ("mision", "entrenamiento")
		if self._cambiante:
			self.dinamico = True
		elif modo == "nunca":
			self.dinamico = False
		elif modo == "siempre":
			self.dinamico = not especial or bool(fm.get("dinamico"))
		else:
			self.dinamico = bool(fm.get("dinamico")) and not especial
		if self.dinamico and self.t_cambio <= self.sim.t:
			self._programar()

	def iniciar(self) -> None:
		if self._cambiante:
			self.sim.opciones["clima"] = self._ficha().get("inicial") or "despejado"
		self.configurar()

	def _programar(self) -> None:
		rng = self.sim.rng
		self.t_cambio = self.sim.t + rng.uniform(float(self.c.get("cambio_min_s", 180)), float(self.c.get("cambio_max_s", 360)))
		self.siguiente = None
		self.avisado = False

	def _pesos(self) -> dict:
		fm = self._ficha()
		if isinstance(fm.get("estados"), dict) and fm["estados"]:
			return fm["estados"]
		m = self.sim.mapa
		paisaje = getattr(m, "paisaje", "") or ("desierto" if getattr(m, "bioma", "") == "desierto" else "")
		tabla = self.c.get("por_paisaje", {})
		return tabla.get(paisaje) or tabla.get("", {"despejado": 1, "lluvia": 1})

	def _elegir(self) -> str:
		pesos = {k: float(v) for k, v in self._pesos().items() if k != self.actual and float(v) > 0}
		if not pesos:
			return self.actual
		total = sum(pesos.values())
		r = self.sim.rng.uniform(0, total)
		for k, v in pesos.items():
			r -= v
			if r <= 0:
				return k
		return next(iter(pesos))

	def paso(self, dt: float) -> None:
		sim = self.sim
		est = self.c.get("estados", {})
		self.barro = max(0.0, min(1.0, self.barro + float(est.get(self.actual, {}).get("barro", 0.0)) * dt / 60.0))
		if self.dinamico:
			if not self.avisado and sim.t >= self.t_cambio - float(self.c.get("aviso_s", 120)):
				self.avisado = True
				self.siguiente = self._elegir()
				if self.siguiente != self.actual:
					self.f.a_todos("parte_meteo", actual=self.actual, siguiente=self.siguiente, en_s=max(0, math.ceil(self.t_cambio - sim.t)),
								   barro=round(self.barro, 2), aviso=True)
			if sim.t >= self.t_cambio:
				antes = self.actual
				nuevo = self.siguiente or self._elegir()
				sim.opciones["clima"] = nuevo
				if nuevo != antes:
					self.f.a_todos("clima_cambio", antes=antes, clima=nuevo, barro=round(self.barro, 2))
					self._rolar(nuevo)
				self._programar()
		# Barro y nieve: los vehículos de tierra no pasan de una velocidad máxima menor.
		frena = self.barro * float(self.c.get("barro_frena", 0.35)) + float(est.get(self.actual, {}).get("frena", 0.0))
		if frena > 0.01:
			factor = max(0.3, 1.0 - frena)
			for v in sim.vehiculos.values():
				if v.destruido or v.categoria != "tierra":
					continue
				tope = float(v.datos.get("velocidad_max", 20)) * factor
				if abs(v.velocidad) > tope:
					v.velocidad = math.copysign(tope, v.velocidad)

		self._paso_viento(dt)

	# ------------------------------------------------------------------ viento (1.4.8)
	def _rolar(self, clima: str) -> None:
		"""Con el cambio de tiempo el viento rola (hasta 50 grados) y cambia de fuerza, poco a poco."""
		if self.viento_fijo:
			return
		rng = self.sim.rng_fisica
		lo, hi = rango_viento(clima)
		self.viento_objetivo = [(self.viento_base[0] + rng.uniform(-50.0, 50.0)) % 360.0, rng.uniform(lo, hi)]
		self.sim.evento("viento", rumbo=round(self.viento_objetivo[0]), mps=round(self.viento_objetivo[1], 1), antes=[round(self.viento_base[0]),
						round(self.viento_base[1], 1)], clima=clima, cambiando=True)

	def _paso_viento(self, dt: float) -> None:
		sim = self.sim
		if self.viento_fijo or sim.ticks % 10:
			return
		paso = dt * 10
		b, o = self.viento_base, self.viento_objetivo
		b[1] += max(-0.15 * paso, min(0.15 * paso, o[1] - b[1]))                    # 0,15 m/s por segundo
		b[0] = (b[0] + max(-3.0 * paso, min(3.0 * paso, geo.dif_angulo(b[0], o[0])))) % 360.0   # 3 grados por segundo
		# Rachas: en tormenta y con viento, la fuerza sube y baja (determinista: depende solo de la hora de la partida).
		r = 1.0
		if base(self.actual) in ("tormenta", "viento"):
			r = 1.0 + 0.22 * math.sin(sim.t * 0.9) * math.sin(sim.t * 0.31 + 1.3)
		sim.viento = [round(b[0], 1), round(max(0.0, b[1] * r), 2)]
		# El humo se va con el viento (las cortinas del comandante y de los botes de humo).
		if sim.ticks % 30 == 0 and sim.mapa.humos:
			wx, wy = vector_viento(sim)
			k = VIENTO_HUMO * 1.0
			sim.mapa.humos = [(x + wx * k, y + wy * k, r_, hasta) for (x, y, r_, hasta) in sim.mapa.humos]

	def resumen(self) -> dict:
		quedan = max(0, math.ceil(self.t_cambio - self.sim.t)) if self.dinamico else None
		return {"actual": self.actual, "siguiente": self.siguiente if self.avisado else None, "en_s": quedan if self.avisado else None,
				"dinamico": self.dinamico, "barro": round(self.barro, 2)}

	def parte(self, s) -> None:
		r = self.resumen()
		self.sim.evento("parte_meteo", para=s.id, actual=r["actual"], siguiente=r["siguiente"], en_s=r["en_s"], barro=r["barro"],
						dinamico=r["dinamico"], aviso=False)
