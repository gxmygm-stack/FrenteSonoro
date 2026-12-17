"""Las entidades de la simulación: soldados, vehículos, proyectiles, minas, equipos caídos y objetivos de misión.

Solo estado y cálculos pequeños; las reglas están en simulacion.py. Todo se puede convertir en un diccionario simple
(``a_dict``) para mandarlo por la red: nunca se usa pickle.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import datos

ALTURA_OJOS = {"pie": 1.65, "agachado": 1.05, "tumbado": 0.35}
ALTURA_PECHO = {"pie": 1.25, "agachado": 0.8, "tumbado": 0.25}


@dataclass
class Entrada:
	"""Lo que quiere hacer quien controla un soldado en este paso. El servidor lo valida todo."""
	adelante: float = 0.0        # -1..1: andar, acelerador del vehículo o del avión
	lateral: float = 0.0         # -1..1: paso lateral, dirección del vehículo, timón del avión
	giro: float = 0.0            # -1..1: alabeo del avión (en tierra no se usa)
	cabeceo: float = 0.0         # -1..1: cabeceo del avión
	giro_delta: float = 0.0      # grados: girar el cuerpo o la torreta
	cabeceo_delta: float = 0.0   # grados: subir o bajar la mira
	disparo: bool = False
	correr: bool = False
	acciones: list = field(default_factory=list)   # "recargar", "saltar", "agachar", "tumbar", "usar", "asiento", ...

	@staticmethod
	def desde_dict(d: dict) -> "Entrada":
		def f(k, lim=1.0):
			try:
				v = float(d.get(k, 0.0))
			except (TypeError, ValueError):
				return 0.0
			if v != v:
				return 0.0
			return max(-lim, min(lim, v))
		acc = d.get("acciones") or []
		acc = [str(a)[:40] for a in acc[:12]] if isinstance(acc, list) else []
		return Entrada(f("adelante"), f("lateral"), f("giro"), f("cabeceo"), f("giro_delta", 180), f("cabeceo_delta", 90),
					   bool(d.get("disparo")), bool(d.get("correr")), acc)

	def a_dict(self) -> dict:
		return {"adelante": round(self.adelante, 3), "lateral": round(self.lateral, 3), "giro": round(self.giro, 3), "cabeceo": round(self.cabeceo, 3),
				"giro_delta": round(self.giro_delta, 2), "cabeceo_delta": round(self.cabeceo_delta, 2), "disparo": self.disparo, "correr": self.correr,
				"acciones": list(self.acciones)}


@dataclass
class Ranura:
	arma: str
	cargador: int = 0
	reserva: int = 0
	tope: int = -1          # reserva máxima propia (las granadas: las de la clase); -1 = la del arma

	@property
	def datos(self) -> dict:
		return datos.arma(self.arma)

	@property
	def maximo(self) -> int:
		"""La reserva máxima: la que se repone en las cajas, con el médico o recogiendo el equipo de un caído."""
		return self.tope if self.tope >= 0 else int(self.datos.get("reserva", 0))

	@property
	def de_un_uso(self) -> bool:
		"""Granadas, minas y cargas: «cargador» es la que tienes en la mano."""
		return self.datos.get("modo") in ("lanzar", "colocar", "carga")

	def reponer(self, cuanto: int | None = None) -> bool:
		"""Suma munición a la reserva sin pasar del máximo. Devuelve True si ha repuesto algo."""
		if self.datos.get("modo") in ("herramienta", "observar", "cuerpo"):
			return False
		if self.de_un_uso and self.cargador <= 0 and self.reserva > 0:
			self.reserva -= 1
			self.cargador = 1
		maximo = self.maximo
		if self.reserva >= maximo:
			if self.de_un_uso and self.cargador <= 0:      # sin ninguna en la mano y la reserva llena: una a la mano
				self.cargador = 1
				return True
			return False
		paso = max(1, int(self.datos.get("cargador", 1))) if cuanto is None else max(1, int(cuanto))
		self.reserva = min(maximo, self.reserva + paso)
		if self.de_un_uso and self.cargador <= 0 and self.reserva > 0:
			self.reserva -= 1
			self.cargador = 1
		return True

	@property
	def llena(self) -> bool:
		if self.datos.get("modo") in ("herramienta", "observar", "cuerpo"):
			return True
		return self.reserva >= self.maximo and (self.cargador > 0 or not self.de_un_uso)


def ranuras_de_clase(clase: str, principal: str = "", nacion: str = "", fecha: str = "") -> list[Ranura]:
	"""Las ranuras de una clase con las armas de su nación. «principal» cambia el arma de la ranura 1 por otra de las que
	permite la clase."""
	c = datos.clases().get(clase, {})
	out = []
	armas = [datos.arma_de_fecha(a, fecha) for a in datos.armas_de_clase(clase, nacion, principal)]
	for a in armas:
		d = datos.arma(a)
		if datos.generico(a) == "granada":
			n = int(c.get("granadas", 2))
			out.append(Ranura(a, 1, n - 1, tope=max(0, n - 1)))
		else:
			out.append(Ranura(a, int(d.get("cargador", 0)), int(d.get("reserva", 0))))
	return out


@dataclass
class Soldado:
	id: int
	nombre: str
	equipo: str
	clase: str = "asalto"
	es_bot: bool = True
	pos: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
	vz: float = 0.0
	rumbo: float = 0.0
	cabeceo: float = 0.0
	vida: float = 100.0
	vivo: bool = False
	postura: str = "pie"
	nadando: bool = False
	cayendo: str = ""                  # "", "libre" o "paracaidas"
	vehiculo: int | None = None
	asiento: int = 0
	ranuras: list = field(default_factory=list)
	arma_actual: int = 0
	recargando_hasta: float = 0.0
	prox_disparo: float = 0.0
	t_muerte: float = -999.0
	t_aparicion: float = 0.0
	ultimo_atacante: int | None = None
	ultimo_daño: float = -999.0
	dir_daño: float | None = None
	puntos: int = 0
	bajas: int = 0
	muertes: int = 0
	capturas: int = 0
	escuadra: int = 0
	orden: dict | None = None          # orden de radio para bots de la escuadra
	velocidad: float = 0.0             # m/s horizontal en el último paso
	vel_xy: tuple = (0.0, 0.0)         # 1.4.8: (vx, vy) a pie en el último paso, para adelantar el tiro
	moviendose: bool = False
	planta: int = 0
	escopetado_hasta: float = 0.0      # aturdido / desorientado tras explosión cercana
	minas: list = field(default_factory=list)
	entrada: Entrada = field(default_factory=Entrada)
	marcado_hasta: float = 0.0         # visible para el equipo enemigo por los prismáticos o la radio
	revelado_hasta: float = 0.0        # oído al disparar
	quiere_clase: str = ""
	quiere_aparicion: str = ""
	principal: str = ""
	ruido: float = 0.0                 # metros a los que se le oye ahora (pasos, disparos)
	no_reaparece: bool = False         # personajes de misión: el oficial, el prisionero
	papel: str = ""                    # "oficial", "prisionero", "guardia"...
	supresion: float = 0.0             # 0..1: balas silbando cerca; empeora la puntería y empuja a cubrirse
	# 1.4.0, heridas (juego/simulacion/heridas.py)
	sangrado: float = 0.0              # vida que pierde por segundo hasta vendarse
	incapacitado_hasta: float = 0.0    # herido grave: caído y sin poder actuar hasta entonces (o hasta que le curen)
	vendando_hasta: float = 0.0
	arrastrando: int | None = None     # id del herido al que arrastra
	arrastrado_por: int | None = None
	# 1.4.8: la nación del soldado si no es la de su equipo (una escuadra polaca con los británicos en Monte Cassino)
	nacion: str = ""

	@property
	def incapacitado(self) -> bool:
		return self.vivo and self.incapacitado_hasta > 0.0

	@property
	def ojos(self) -> tuple[float, float, float]:

		return (self.pos[0], self.pos[1], self.pos[2] + ALTURA_OJOS.get(self.postura, 1.65))

	@property
	def pecho(self) -> tuple[float, float, float]:
		return (self.pos[0], self.pos[1], self.pos[2] + ALTURA_PECHO.get(self.postura, 1.25))

	@property
	def ranura(self) -> Ranura | None:
		if 0 <= self.arma_actual < len(self.ranuras):
			return self.ranuras[self.arma_actual]
		return None

	def a_dict(self, completo: bool = False) -> dict:
		d = {"id": self.id, "nombre": self.nombre, "equipo": self.equipo, "clase": self.clase, "bot": self.es_bot,
			 "pos": [round(v, 2) for v in self.pos], "rumbo": round(self.rumbo, 1), "cabeceo": round(self.cabeceo, 1), "vivo": self.vivo,
			 "postura": self.postura, "vehiculo": self.vehiculo, "asiento": self.asiento, "nadando": self.nadando, "cayendo": self.cayendo,
			 "vel": round(self.velocidad, 2), "mov": self.moviendose, "arma": self.ranura.arma if self.ranura else "", "escuadra": self.escuadra}
		if self.incapacitado:
			d["herido"] = True
		if self.__dict__.get("rendido") is not None:
			d["rendido"] = True                      # 1.4.11: con las manos en alto
		if self.nacion:
			d["nac"] = self.nacion
		if completo:
			d.update({"supresion": round(self.supresion, 2), "sangrado": round(self.sangrado, 2), "incapacitado_hasta": round(self.incapacitado_hasta, 1), "vendando_hasta": round(self.vendando_hasta, 1),
					  "arrastrando": self.arrastrando, "arrastrado_por": self.arrastrado_por})

			d.update({"vida": round(self.vida, 1), "ranuras": [[r.arma, r.cargador, r.reserva] for r in self.ranuras], "arma_actual": self.arma_actual,
					  "recargando_hasta": self.recargando_hasta, "puntos": self.puntos, "bajas": self.bajas, "muertes": self.muertes,
					  "capturas": self.capturas, "t_muerte": self.t_muerte, "planta": self.planta, "escuadra": self.escuadra,
					  "dir_daño": self.dir_daño, "ultimo_daño": self.ultimo_daño})
		return d


@dataclass
class EstadoAsiento:
	ocupante: int | None = None
	rumbo: float = 0.0           # rumbo absoluto del arma (torreta)
	cabeceo: float = 0.0
	ranuras: list = field(default_factory=list)
	arma_actual: int = 0
	prox_disparo: float = 0.0
	recargando_hasta: float = 0.0

	@property
	def ranura(self) -> Ranura | None:
		if 0 <= self.arma_actual < len(self.ranuras):
			return self.ranuras[self.arma_actual]
		return None


@dataclass
class Vehiculo:
	id: int
	tipo: str
	equipo: str                    # "A", "B" o "" si nadie lo tiene
	pos: list
	rumbo: float = 0.0
	cabeceo: float = 0.0
	alabeo: float = 0.0
	velocidad: float = 0.0         # m/s hacia delante (aire: velocidad aérea)
	vz: float = 0.0
	acelerador: float = 0.0        # 0..1 (aviones)
	vida: float = 100.0
	destruido: bool = False
	en_suelo: bool = True
	varado: bool = False
	asientos: list = field(default_factory=list)
	origen: dict = field(default_factory=dict)
	t_destruido: float = 0.0
	t_abandonado: float = 0.0
	ultimo_atacante: int | None = None
	en_llamas: bool = False
	fuera_zona: float = 0.0

	@property
	def datos(self) -> dict:
		d = self.__dict__.get("_datos")
		if d is None:
			d = datos.vehiculos().get(self.tipo, {})
			self.__dict__["_datos"] = d
		return d

	@property
	def categoria(self) -> str:
		return self.datos.get("categoria", "tierra")

	@property
	def vida_max(self) -> float:
		return float(self.datos.get("vida", 100))

	def ocupantes(self) -> list[int]:
		return [a.ocupante for a in self.asientos if a.ocupante is not None]

	def libre(self) -> int | None:
		for i, a in enumerate(self.asientos):
			if a.ocupante is None:
				return i
		return None

	def a_dict(self) -> dict:
		return {"id": self.id, "tipo": self.tipo, "equipo": self.equipo, "pos": [round(v, 2) for v in self.pos], "rumbo": round(self.rumbo, 1),
				"cabeceo": round(self.cabeceo, 1), "alabeo": round(self.alabeo, 1), "vel": round(self.velocidad, 2), "vz": round(self.vz, 2),
				"acel": round(self.acelerador, 2), "vida": round(self.vida, 1), "destruido": self.destruido, "en_suelo": self.en_suelo, "varado": self.varado,
				"asientos": [[a.ocupante, round(a.rumbo, 1), round(a.cabeceo, 1), a.arma_actual, [[r.arma, r.cargador, r.reserva] for r in a.ranuras],
							  a.recargando_hasta] for a in self.asientos],
				"llamas": self.en_llamas} | ({"prof": round(self.__dict__.get("prof", 0.0), 1)} if self.__dict__.get("prof") else {})


@dataclass
class Proyectil:
	id: int
	arma: str
	pos: list
	vel: list
	dueño: int
	equipo: str
	t: float = 0.0
	mecha: float = 0.0
	parado: bool = False
	vehiculo: int | None = None

	def a_dict(self) -> dict:
		return {"id": self.id, "arma": self.arma, "pos": [round(v, 1) for v in self.pos], "vel": [round(v, 1) for v in self.vel], "equipo": self.equipo,
				"parado": self.parado, "mecha": round(self.mecha, 1)}


@dataclass
class Mina:
	id: int
	pos: list
	equipo: str
	dueño: int
	arma: str = "mina"
	rumbo: float = 0.0



@dataclass
class Kit:
	"""El equipo que deja un soldado al caer: otro lo puede recoger con Usar y cambiar de clase."""
	id: int
	clase: str
	pos: list
	t: float


@dataclass
class Objetivo:
	"""Algo que destruir o proteger en una misión: un depósito, un radar, un puente..."""
	id: int
	nombre: str
	tipo: str
	pos: list
	vida: float
	vida_max: float
	equipo: str
	radio: float = 4.0
	destruido: bool = False

	def a_dict(self) -> dict:
		return {"id": self.id, "nombre": self.nombre, "tipo": self.tipo, "pos": self.pos, "vida": round(self.vida), "vida_max": self.vida_max,
				"equipo": self.equipo, "destruido": self.destruido}


def distancia(a, b) -> float:
	return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)
