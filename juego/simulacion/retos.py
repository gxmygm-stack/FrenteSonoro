"""Campo de tiro y retos de oído: la lógica, sin sonido ni teclado (la interfaz está en juego/interfaz/pantallas_aprender.py).

Los datos están en data/datos/retos.json: los retos («¿de dónde viene el disparo?», «¿qué arma es?», «¿a qué
distancia?», «¿qué vehículo se acerca?»), los niveles del campo de tiro, los puntos y las medallas. Las medallas se
guardan en el perfil (``perfil.medallas_retos``): la mejor de cada reto y su puntuación.

Posiciones relativas a quien escucha: x a la derecha, y delante, z arriba, en metros (las mismas que el motor de audio
con ``relativo=True``). Los rumbos, en grados como en una brújula: 0 delante, 90 a la derecha.
"""
from __future__ import annotations

import math
import random

from ..nucleo import registro
from ..nucleo.i18n import actual

log = registro.log("retos")
ORDEN_MEDALLAS = ("", "bronce", "plata", "oro")


def texto(d, campo: str | None = None) -> str:
	"""El texto de un dato por idioma ({"es": ..., "en": ...}); lo que falte, en español."""
	if campo is not None:
		d = (d or {}).get(campo, "")
	if isinstance(d, str):
		return d
	if not isinstance(d, dict):
		return str(d or "")
	return str(d.get(actual()) or d.get("es") or next(iter(d.values()), ""))


def datos() -> dict:
	try:
		from . import datos as _datos                     # 1.4.0: los mods pueden añadir retos (datos/retos.json)
		d = _datos._leer("retos")
		return d if isinstance(d, dict) else {}
	except Exception:
		log.warning("No se pudo leer retos.json", exc_info=True)
		return {}


def retos() -> list[dict]:
	return list(datos().get("retos", []))


def reto(ident: str) -> dict | None:
	return next((r for r in retos() if r.get("id") == ident), None)


def niveles_campo() -> list[dict]:
	return list(datos().get("campo_tiro", {}).get("niveles", []))


def nivel_campo(ident: str) -> dict | None:
	return next((n for n in niveles_campo() if n.get("id") == ident), None)


def relativa(rumbo: float, distancia: float, altura: float = 0.0) -> tuple[float, float, float]:
	r = math.radians(rumbo)
	return (math.sin(r) * distancia, math.cos(r) * distancia, altura)


def dif_angulo(a: float, b: float) -> float:
	"""De a hacia b, entre -180 y 180."""
	return (b - a + 180.0) % 360.0 - 180.0


# ------------------------------------------------------------------ puntos y medallas
def puntos_ronda(acierto: bool, segundos: float, d: dict | None = None) -> int:
	d = d or datos()
	if not acierto:
		return 0
	base = int(d.get("puntos_acierto", 100))
	extra = int(d.get("bonificacion_rapidez", 50))
	rapido, lento = float(d.get("segundos_rapido", 2.0)), float(d.get("segundos_lento", 8.0))
	if segundos <= rapido:
		return base + extra
	if segundos >= lento:
		return base
	return base + int(round(extra * (lento - segundos) / (lento - rapido)))


def medalla(puntos: int, maximo: int, d: dict | None = None) -> str:
	"""«oro», «plata», «bronce» o «» según la fracción de la puntuación máxima."""
	d = d or datos()
	if maximo <= 0:
		return ""
	f = puntos / maximo
	umbrales = d.get("medallas", {"bronce": 0.5, "plata": 0.75, "oro": 0.92})
	for m in ("oro", "plata", "bronce"):
		if f >= float(umbrales.get(m, 2)):
			return m
	return ""


def nombre_medalla(m: str) -> str:
	return texto(datos().get("nombres_medalla", {}).get(m, m)) if m else ""


def guardar_medalla(cfg, ident: str, m: str, puntos: int) -> bool:
	"""Guarda la medalla en el perfil si mejora la anterior. Devuelve True si es nueva o mejor."""
	p = cfg.obtener("perfil", {}) or {}
	todas = dict(p.get("medallas_retos", {}) or {})
	antes = todas.get(ident) or {}
	mejor = ORDEN_MEDALLAS.index(m if m in ORDEN_MEDALLAS else "") > ORDEN_MEDALLAS.index(antes.get("medalla", "") if antes.get("medalla", "") in ORDEN_MEDALLAS else "")
	if mejor or puntos > int(antes.get("puntos", 0)):
		todas[ident] = {"medalla": m if mejor else antes.get("medalla", ""), "puntos": max(puntos, int(antes.get("puntos", 0)))}
		p["medallas_retos"] = todas
		cfg.poner("perfil", p)
	return mejor


def medalla_guardada(cfg, ident: str) -> dict:
	return dict((cfg.obtener("perfil", {}) or {}).get("medallas_retos", {}).get(ident) or {})


# ------------------------------------------------------------------ retos de oído
class Reto:
	"""Una partida de un reto: rondas con un sonido, sus opciones y la respuesta correcta."""

	def __init__(self, definicion: dict, semilla: int | None = None):
		self.d = definicion
		self.rng = random.Random(semilla)
		self.tipo = definicion.get("tipo", "direccion")
		self.total = int(definicion.get("rondas", 10))
		self.ronda = 0
		self.aciertos = 0
		self.puntos = 0
		self.actual: dict | None = None
		self.tiempos: list[float] = []
		self.cfg_puntos = datos()

	@property
	def maximo(self) -> int:
		return self.total * (int(self.cfg_puntos.get("puntos_acierto", 100)) + int(self.cfg_puntos.get("bonificacion_rapidez", 50)))

	@property
	def terminado(self) -> bool:
		return self.ronda >= self.total and self.actual is None

	def nueva_ronda(self) -> dict | None:
		if self.ronda >= self.total:
			self.actual = None
			return None
		self.ronda += 1
		d, rng = self.d, self.rng
		ops = list(d.get("opciones", []))
		if self.tipo == "direccion":
			buena = rng.choice(ops)
			r = {"sonido": rng.choice(d.get("sonidos", ["disparo_fusil"])), "pos": relativa(float(buena["id"]), float(d.get("distancia_m", 30))),
				 "respuesta": buena["id"], "opciones": ops}
		elif self.tipo == "distancia":
			buena = rng.choice(ops)
			metros = rng.uniform(*[float(x) for x in buena.get("metros", [10, 20])])
			rumbo = rng.uniform(-20, 20)
			r = {"sonido": buena.get("sonido") or rng.choice(d.get("sonidos", ["disparo_fusil"])), "pos": relativa(rumbo, metros), "metros": metros,
				 "respuesta": buena["id"], "opciones": ops}
		else:                                            # arma o vehiculo: elegir entre unas pocas
			n = max(2, min(len(ops), int(d.get("por_ronda", 4))))
			elegidas = rng.sample(ops, n)
			buena = rng.choice(elegidas)
			r = {"sonido": buena.get("sonido", ""), "respuesta": buena["id"], "opciones": elegidas}
			if self.tipo == "vehiculo":
				rumbo = rng.choice([0, 45, 90, 135, 180, 225, 270, 315]) + rng.uniform(-15, 15)
				r.update(rumbo=rumbo, desde=float(d.get("desde_m", 140)), hasta=float(d.get("hasta_m", 20)), segundos=float(d.get("segundos", 4.5)),
						 pos=relativa(rumbo, float(d.get("desde_m", 140))))
			else:
				r["pos"] = relativa(rng.uniform(-30, 30), float(d.get("distancia_m", 12)))
		self.actual = r
		return r

	def responder(self, respuesta, segundos: float) -> tuple[bool, int, dict]:
		"""Devuelve (acierto, puntos de la ronda, la opción correcta)."""
		r = self.actual or {}
		bien = respuesta == r.get("respuesta")
		pts = puntos_ronda(bien, segundos, self.cfg_puntos)
		self.aciertos += bien
		self.puntos += pts
		self.tiempos.append(segundos)
		correcta = next((o for o in r.get("opciones", []) if o.get("id") == r.get("respuesta")), {})
		self.actual = None
		return bien, pts, correcta

	def medalla(self) -> str:
		return medalla(self.puntos, self.maximo, self.cfg_puntos)


def posicion_vehiculo(r: dict, t: float) -> tuple[float, float, float]:
	"""Dónde está el vehículo de una ronda a los t segundos: se acerca en línea recta de «desde» a «hasta» metros."""
	f = max(0.0, min(1.0, t / max(0.1, float(r.get("segundos", 4.5)))))
	dist = float(r.get("desde", 140)) + (float(r.get("hasta", 20)) - float(r.get("desde", 140))) * f
	return relativa(float(r.get("rumbo", 0)), dist)


# ------------------------------------------------------------------ campo de tiro
class CampoTiro:
	"""Blancos que suenan desde su sitio. Quien juega gira (``girar``) y dispara (``disparar``); acierta si el blanco está
	dentro del margen del nivel. Los puntos dependen de la rapidez; en élite los blancos se mueven de lado."""

	def __init__(self, nivel: dict, semilla: int | None = None):
		self.n = nivel
		self.rng = random.Random(semilla)
		self.rumbo = 0.0                 # hacia dónde mira quien juega
		self.total = int(nivel.get("blancos", 10))
		self.indice = 0
		self.blanco: dict | None = None
		self.aciertos = 0
		self.disparos = 0
		self.puntos = 0
		self.tiempos: list[float] = []
		self.escapados = 0
		self.t = 0.0
		self.puntos_blanco = int(datos().get("campo_tiro", {}).get("puntos_blanco", 100))

	@property
	def maximo(self) -> int:
		# Acertar cada blanco en la primera mitad de su tiempo es ya un 150 % o más: se toma un 160 % como referencia.
		return int(self.total * self.puntos_blanco * 1.6)

	@property
	def terminado(self) -> bool:
		return self.indice >= self.total and self.blanco is None

	def nuevo_blanco(self) -> dict | None:
		if self.indice >= self.total:
			self.blanco = None
			return None
		self.indice += 1
		a, b = [float(x) for x in self.n.get("distancia_m", [15, 40])]
		# Nunca justo delante: entre 30 y 180 grados a un lado u otro de donde mira.
		lado = self.rng.choice((-1, 1))
		rumbo = (self.rumbo + lado * self.rng.uniform(30, 180)) % 360
		vel = float(self.n.get("velocidad_grados_s", 0)) * self.rng.choice((-1, 1)) if self.n.get("movil") else 0.0
		self.blanco = {"rumbo": rumbo, "distancia": self.rng.uniform(a, b), "t": 0.0, "velocidad": vel}
		return self.blanco

	def avanzar(self, dt: float) -> str:
		"""Mueve el reloj. Devuelve «escapado» si el blanco se ha ido por tiempo, o «»."""
		self.t += dt
		b = self.blanco
		if b is None:
			return ""
		b["t"] += dt
		if b["velocidad"]:
			b["rumbo"] = (b["rumbo"] + b["velocidad"] * dt) % 360
		limite = float(self.n.get("tiempo_max_s", 0) or 0)
		if limite and b["t"] >= limite:
			self.escapados += 1
			self.blanco = None
			return "escapado"
		return ""

	def girar(self, grados: float) -> None:
		self.rumbo = (self.rumbo + grados) % 360

	def error(self) -> float:
		"""Grados del blanco respecto a donde mira (positivo: a la derecha)."""
		if self.blanco is None:
			return 0.0
		return dif_angulo(self.rumbo, self.blanco["rumbo"])

	def posicion(self) -> tuple[float, float, float] | None:
		if self.blanco is None:
			return None
		return relativa(self.error(), self.blanco["distancia"])

	def disparar(self) -> tuple[bool, int]:
		"""(acierto, puntos). Sin blanco no cuenta."""
		if self.blanco is None:
			return False, 0
		self.disparos += 1
		margen = float(self.n.get("margen_grados", 8))
		if abs(self.error()) > margen:
			return False, 0
		t = self.blanco["t"]
		limite = float(self.n.get("tiempo_max_s", 0) or 0) or 10.0
		extra = int(round(self.puntos_blanco * max(0.0, 1.0 - t / limite)))
		pts = self.puntos_blanco + extra
		self.aciertos += 1
		self.puntos += pts
		self.tiempos.append(t)
		self.blanco = None
		return True, pts

	def medalla(self) -> str:
		# Los disparos fallados restan algo de puntería: un 5 % del blanco por fallo.
		fallos = max(0, self.disparos - self.aciertos)
		return medalla(max(0, self.puntos - fallos * self.puntos_blanco // 20), self.maximo)
