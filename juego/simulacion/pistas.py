"""Pistas de aterrizaje que se pueden inutilizar (1.4.10, a petición del foro).

Bombardear la pista enemiga abre cráteres. Con bastantes cráteres la pista se cierra: los aviones de ese bando que estén
en ella no pueden coger velocidad de despegue (ruedan despacio entre los cráteres) y los que se destruyan no reaparecen
en ella hasta que sus zapadores la reparan, un cráter cada pocos segundos. Los helicópteros no necesitan pista.

Se anuncia todo: «La pista del Eje está cerrada: sus aviones no pueden despegar» y «La pista del Eje vuelve a estar
operativa». Los ajustes están en data/datos/logistica.json, sección «pistas». La cubierta del portaaviones no cuenta:
es un barco y se hunde o no por su cuenta.
"""
from __future__ import annotations

import math

from . import datos

_POR_DEFECTO = {"radio_minimo": 6.0, "radio_grande": 14.0, "ancho": 22.0, "crateres_para_cerrar": 2, "max_crateres": 6,
				"reparacion_s": 75.0, "velocidad_rodaje_max": 11.0, "armas": ["bomba", "artilleria", "explosivo", "canon_naval"]}


def ajustes() -> dict:
	try:
		from .frente import ajustes as leer       # noqa: PLC0415 (con los mods encima y en caché)
		c = leer("logistica").get("pistas", {}) or {}
	except Exception:
		c = {}
	return {**_POR_DEFECTO, **{k: v for k, v in c.items() if not k.startswith("_")}}


def _estado(sim) -> dict:
	"""nombre de la pista -> {"crateres": n, "t_reparar": t}. Vive en la simulación."""
	e = getattr(sim, "_pistas", None)
	if e is None:
		e = {}
		sim._pistas = e
	return e


def _de_tierra(p: dict) -> bool:
	return not p.get("cubierta")


def pista_en(sim, pos, margen: float = 0.0) -> dict | None:
	"""La pista de tierra que hay en esa posición (rectángulo de la pista, con un margen), o None."""
	ancho = float(ajustes()["ancho"]) / 2 + margen
	for p in getattr(sim.mapa, "pistas", []) or []:
		if not _de_tierra(p):
			continue
		x, y0, largo = float(p.get("x", p["inicio"][0])), float(p.get("y0", p["inicio"][1])), float(p.get("largo", 300))
		if abs(pos[0] - x) <= ancho and y0 - margen <= pos[1] <= y0 + largo + margen:
			return p
	return None


def cerrada(sim, p: dict | None) -> bool:
	if p is None:
		return False
	e = _estado(sim).get(p["nombre"])
	return bool(e) and e["crateres"] >= int(ajustes()["crateres_para_cerrar"])


def cerrada_en(sim, pos) -> bool:
	"""¿Está cerrada la pista que hay en esa posición?"""
	return cerrada(sim, pista_en(sim, pos, 4.0))


def _cuenta(arma: str) -> bool:
	d = datos.arma(arma) if arma else {}
	familias = set(ajustes()["armas"])
	return bool(familias & {arma, datos.generico(arma), str(d.get("arquetipo", ""))})


def explosion(sim, pos, radio: float, arma: str, atacante=None) -> None:
	"""Una explosión: si cae en una pista de tierra con un arma que abre cráteres, cuenta."""
	c = ajustes()
	if radio < float(c["radio_minimo"]) or not _cuenta(arma):
		return
	p = pista_en(sim, pos)
	if p is None or pos[2] - sim.mapa.altura(pos[0], pos[1]) > 4:
		return                                        # en el aire o sobre otra cosa: no abre cráter en la pista
	est = _estado(sim).setdefault(p["nombre"], {"crateres": 0, "t_reparar": 0.0})
	antes = cerrada(sim, p)
	nuevos = 2 if radio >= float(c["radio_grande"]) else 1
	est["crateres"] = min(int(c["max_crateres"]), est["crateres"] + nuevos)
	est["t_reparar"] = sim.t + float(c["reparacion_s"])
	if atacante is not None and getattr(atacante, "equipo", "") and atacante.equipo != p.get("equipo"):
		atacante.puntos += nuevos
	sim.evento("pista_crater", pista=p["nombre"], equipo=p.get("equipo", ""), crateres=est["crateres"], pos=list(pos))
	if not antes and cerrada(sim, p):
		sim.evento("pista_cerrada", pista=p["nombre"], equipo=p.get("equipo", ""), pos=list(p["inicio"]),
				   quien=atacante.id if atacante is not None else None)


def paso(sim) -> None:
	"""Los zapadores tapan un cráter cada «reparacion_s» segundos. Se llama unas veces por segundo."""
	est = getattr(sim, "_pistas", None)
	if not est:
		return
	c = ajustes()
	for nombre, e in list(est.items()):
		if e["crateres"] <= 0 or sim.t < e["t_reparar"]:
			continue
		p = next((q for q in sim.mapa.pistas if q["nombre"] == nombre), None)
		antes = cerrada(sim, p)
		e["crateres"] -= 1
		e["t_reparar"] = sim.t + float(c["reparacion_s"])
		if antes and not cerrada(sim, p):
			sim.evento("pista_abierta", pista=nombre, equipo=(p or {}).get("equipo", ""), pos=list((p or {}).get("inicio", [0, 0, 0])))
		if e["crateres"] <= 0:
			del est[nombre]


def limitar_rodaje(sim, v) -> None:
	"""Avión en tierra sobre una pista cerrada: no pasa de la velocidad de rodaje (no puede despegar)."""
	if v.datos.get("locomocion") == "helicoptero" or not cerrada_en(sim, v.pos):
		return
	tope = float(ajustes()["velocidad_rodaje_max"])
	if v.velocidad > tope:
		v.velocidad = tope
		if sim.t - v.__dict__.get("t_aviso_pista", -99) > 6:
			v.__dict__["t_aviso_pista"] = sim.t
			for a in v.asientos[:1]:
				if a.ocupante is not None:
					sim.evento("aviso", para=a.ocupante, texto="pista_crateres")


def bloquea_reaparicion(sim, v) -> bool:
	"""¿El avión destruido tiene que esperar porque su sitio de salida está en una pista cerrada?"""
	if v.categoria != "aire" or v.datos.get("locomocion") == "helicoptero":
		return False
	o = getattr(v, "origen", None) or {}
	pos = o.get("pos")
	return bool(pos) and cerrada_en(sim, pos)


def distancia_a(p: dict, pos) -> float:
	x, y0, largo = float(p.get("x", p["inicio"][0])), float(p.get("y0", p["inicio"][1])), float(p.get("largo", 300))
	return math.hypot(pos[0] - x, pos[1] - min(max(pos[1], y0), y0 + largo))
