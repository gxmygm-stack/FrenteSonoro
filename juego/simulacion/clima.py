"""Clima que cambia durante la partida (1.4.0), con parte meteorológico por radio.

Como en Foxhole, el tiempo afecta a la movilidad y a la visibilidad y puede frenar los vehículos; y como sus estaciones
meteorológicas, un parte por radio avisa antes del cambio («Tormenta en 2 minutos»): el jugador ciego tiene la información
de antemano. La lluvia y la tormenta tapan los pasos y bajan el oído de bots y jugador, la niebla les quita vista y el
barro (que deja la lluvia) y la nieve bajan la velocidad máxima de los vehículos de tierra.

Se activa con la opción «Clima cambiante» (frente.clima_dinamico: mapa, siempre o nunca), con el tiempo «cambiante» al
crear la partida o con «clima»: {"dinamico": true} en la ficha del mapa. Los datos están en data/datos/clima.json.
"""
from __future__ import annotations

import math

from .frente import ajustes

SERIE = ("despejado", "viento", "niebla", "lluvia", "tormenta", "nieve")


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

	def resumen(self) -> dict:
		quedan = max(0, math.ceil(self.t_cambio - self.sim.t)) if self.dinamico else None
		return {"actual": self.actual, "siguiente": self.siguiente if self.avisado else None, "en_s": quedan if self.avisado else None,
				"dinamico": self.dinamico, "barro": round(self.barro, 2)}

	def parte(self, s) -> None:
		r = self.resumen()
		self.sim.evento("parte_meteo", para=s.id, actual=r["actual"], siguiente=r["siguiente"], en_s=r["en_s"], barro=r["barro"],
						dinamico=r["dinamico"], aviso=False)
