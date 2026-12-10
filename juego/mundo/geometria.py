"""Convenciones del mundo 3D y cálculos comunes.

Ejes: X hacia el este, Y hacia el norte, Z hacia arriba. Unidades: metros, segundos y grados.
Rumbo: 0 = norte, 90 = este, 180 = sur, 270 = oeste (como una brújula, en sentido horario).
Cabeceo: 0 = horizontal, positivo hacia arriba.
"""
from __future__ import annotations

import math

from ..nucleo.i18n import tr

PUNTOS = ("norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste")


def norm_rumbo(r: float) -> float:
	return r % 360.0


def dif_angulo(a: float, b: float) -> float:
	"""b - a en (-180, 180]: cuánto hay que girar desde a para mirar a b (positivo = a la derecha)."""
	d = (b - a) % 360.0
	return d - 360.0 if d > 180.0 else d


def direccion(rumbo: float, cabeceo: float = 0.0) -> tuple[float, float, float]:
	r, c = math.radians(rumbo), math.radians(cabeceo)
	cc = math.cos(c)
	return (math.sin(r) * cc, math.cos(r) * cc, math.sin(c))


def rumbo_hacia(x0: float, y0: float, x1: float, y1: float) -> float:
	return math.degrees(math.atan2(x1 - x0, y1 - y0)) % 360.0


def cabeceo_hacia(p0, p1) -> float:
	dh = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
	return math.degrees(math.atan2(p1[2] - p0[2], max(dh, 1e-6)))


def dist2d(a, b) -> float:
	return math.hypot(b[0] - a[0], b[1] - a[1])


def dist3d(a, b) -> float:
	return math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2)


def a_relativo(oyente, rumbo: float, p) -> tuple[float, float, float]:
	"""Coordenadas de p respecto al oyente: (derecha, delante, arriba) en metros."""
	dx, dy, dz = p[0] - oyente[0], p[1] - oyente[1], p[2] - oyente[2]
	r = math.radians(rumbo)
	s, c = math.sin(r), math.cos(r)
	return (dx * c - dy * s, dx * s + dy * c, dz)


def punto_cardinal(rumbo: float) -> str:
	i = int(((rumbo % 360) + 22.5) // 45) % 8
	return tr(PUNTOS[i])


def reloj(rel: float) -> int:
	"""Ángulo relativo (grados, + derecha) como hora de reloj: 12 delante, 3 derecha, 6 detrás."""
	h = round((rel % 360) / 30.0) % 12
	return 12 if h == 0 else h


def lado(rel: float) -> str:
	"""Frase corta de dirección relativa."""
	a = abs(rel)
	if a <= 15:
		return tr("delante")
	if a >= 160:
		return tr("detrás")
	if a <= 60:
		return tr("delante a la derecha") if rel > 0 else tr("delante a la izquierda")
	if a <= 120:
		return tr("a la derecha") if rel > 0 else tr("a la izquierda")
	return tr("detrás a la derecha") if rel > 0 else tr("detrás a la izquierda")


UNIDADES = {"unidades": "metros", "exactas": True}      # lo pone la interfaz según las opciones de avisos


def metros(d: float) -> str:
	"""Una distancia dicha como la quiere el jugador: en metros o en pasos (de unos 75 cm), exacta o aproximada."""
	if not UNIDADES.get("exactas", True):
		return tr("muy cerca") if d < 8 else tr("cerca") if d < 30 else tr("a media distancia") if d < 120 else tr("lejos") if d < 600 else tr("muy lejos")
	if UNIDADES.get("unidades") == "pasos" and d < 1000:
		p = d / 0.75
		return tr("{n} pasos").format(n=max(1, round(p)) if p < 20 else int(round(p / 5.0) * 5))
	if d < 10:

		return tr("{n} metros").format(n=max(1, round(d)))
	if d < 100:
		return tr("{n} metros").format(n=int(round(d / 5.0) * 5))
	if d < 1000:
		return tr("{n} metros").format(n=int(round(d / 10.0) * 10))
	return tr("{n} kilómetros").format(n=f"{d / 1000:.1f}".replace(".", ","))


def limitar(v: float, a: float, b: float) -> float:
	return a if v < a else b if v > b else v
