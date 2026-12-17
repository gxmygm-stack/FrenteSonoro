"""Submarinos, torpedos, sonar y cargas de profundidad (1.4.11, foro, tyrion-lannister).

- Un submarino es un barco («categoria»: «agua») con «locomocion»: «submarino». Su profundidad va en ``v.prof`` (metros
  bajo la superficie, 0 en superficie). El conductor la cambia con las flechas arriba y abajo (``Entrada.cabeceo``: arriba
  sube), a 1,5 metros por segundo, hasta su «profundidad_max» o hasta 2 metros sobre el fondo del mapa (se mide hasta la quilla).
- En superficie navega a su «velocidad_max»; por debajo de 3 metros, a su «velocidad_sumergido». A cota periscópica
  (12 metros o menos) lanza torpedos; más hondo, no. Sumergido (más de 3 metros) no le alcanzan las balas, los
  cañones ni las bombas: solo los torpedos y las cargas de profundidad (Simulacion.dañar_vehiculo). El cañón de
  cubierta no dispara sumergido.
- El enemigo no ve un submarino sumergido (red/instantanea.py), salvo con el sonar: los destructores con tripulación
  lo detectan a menos de 600 metros cada 8 segundos y su equipo lo «oye» 12 segundos. Al submarino se le avisa de que
  lo han localizado.
- Las cargas de profundidad caen por la popa del destructor y estallan a los 2,5 segundos, bajo el agua: dañan al
  submarino que haya a menos de 30 metros, más cuanto más cerca. Un bot que capitanea un destructor con un contacto a
  menos de 40 metros las lanza solo.
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from ..mundo.mapa import NIVEL_MAR
from . import datos
from .entidades import Proyectil

PERISCOPIO = 12.0          # metros: a esta profundidad o menos se lanzan torpedos
SUMERGIDO = 3.0            # metros: por debajo, no le alcanzan balas ni cañones, y va más despacio
VEL_INMERSION = 1.5        # metros por segundo
MARGEN_FONDO = 2.0         # metros que deja con el fondo
SONAR_ALCANCE = 600.0
SONAR_PERIODO = 8.0
SONAR_DURA = 12.0
CARGA_RETARDO = 2.5
BOT_CARGA_M = 40.0
BOT_CARGA_CADA = 6.0
AVISOS_PROF = (10, 20, 30, 40, 50, 60)


def es_submarino(v) -> bool:
	return v is not None and v.datos.get("locomocion") == "submarino"


def profundidad(v) -> float:
	return float(v.__dict__.get("prof", 0.0))


def sumergido(v) -> bool:
	return es_submarino(v) and profundidad(v) > SUMERGIDO


def lleva_cargas(v) -> bool:
	ads = v.datos.get("asientos") or []
	return bool(ads) and "carga_profundidad" in (ads[0].get("armas") or [])


def profundidad_maxima(sim, v) -> float:
	fondo = sim.mapa.profundidad(v.pos[0], v.pos[1]) - MARGEN_FONDO       # la profundidad se mide hasta la quilla
	return max(0.0, min(float(v.datos.get("profundidad_max", 60)), fondo))


def paso_profundidad(sim, v, e, dt: float, conductor=None) -> float:
	"""Sube o baja el submarino y devuelve la velocidad máxima que tiene a esa profundidad."""
	d = v.datos
	prof = profundidad(v)
	pmax = profundidad_maxima(sim, v)
	nueva = prof - geo.limitar(e.cabeceo, -1.0, 1.0) * VEL_INMERSION * dt
	if prof > pmax:
		nueva = min(nueva, pmax)                     # el fondo sube: el submarino sube con él
	nueva = max(0.0, min(pmax, nueva))
	quien = conductor.id if conductor is not None else None
	if prof <= 0.05 < nueva:
		sim.evento("inmersion", vehiculo=v.id, pos=[round(c, 1) for c in v.pos], para=quien)
	elif nueva <= 0.05 < prof:
		sim.evento("emersion", vehiculo=v.id, pos=[round(c, 1) for c in v.pos], para=quien)
	if quien is not None:
		if (prof > PERISCOPIO) != (nueva > PERISCOPIO):
			sim.evento("profundidad", para=quien, vehiculo=v.id, metros=int(round(nueva)), periscopio=nueva <= PERISCOPIO, cruza=True)
		else:
			for m in AVISOS_PROF:
				if (prof < m) != (nueva < m) and m != PERISCOPIO:
					sim.evento("profundidad", para=quien, vehiculo=v.id, metros=m, periscopio=False)
					break
		if e.cabeceo < -0.2 and nueva >= pmax - 0.05 and pmax < float(d.get("profundidad_max", 60)) - 0.5 \
				and sim.t - v.__dict__.get("t_aviso_fondo", -99.0) > 4.0:
			v.__dict__["t_aviso_fondo"] = sim.t
			sim.evento("aviso", para=quien, texto="fondo_cerca")
	v.__dict__["prof"] = nueva
	v.pos[2] = NIVEL_MAR - nueva if nueva > 0.05 else NIVEL_MAR + 0.1 * math.sin(sim.t * 1.3 + v.id)
	return float(d.get("velocidad_sumergido", 4.0)) if nueva > SUMERGIDO else float(d.get("velocidad_max", 8.0))


def puede_disparar(sim, s, v, modo: str) -> bool:
	"""El torpedo solo a cota periscópica; el cañón de cubierta solo en superficie."""
	if not es_submarino(v):
		return True
	if modo == "torpedo" and profundidad(v) > PERISCOPIO:
		sim.evento("aviso", para=s.id, texto="torpedo_hondo")
		return False
	if modo != "torpedo" and profundidad(v) > SUMERGIDO:
		sim.evento("aviso", para=s.id, texto="sumergido_no_dispara")
		return False
	return True


def lanzar_torpedo(sim, s, v, rumbo: float, d: dict, arma: str) -> None:
	radio = float(v.datos.get("radio", 8)) if v is not None else 1.0
	base = v.pos if v is not None else s.pos
	dx, dy, _ = geo.direccion(rumbo, 0)
	origen = [base[0] + dx * (radio + 1.0), base[1] + dy * (radio + 1.0), NIVEL_MAR + 0.3]
	vel = float(d.get("velocidad", 18))
	rumbo += sim.rng.gauss(0, float(d.get("dispersion", 0.3)))
	dx, dy, _ = geo.direccion(rumbo, 0)
	p = Proyectil(sim.nuevo_id(), arma, origen, [dx * vel, dy * vel, 0.0], s.id, s.equipo, vehiculo=v.id if v is not None else None)
	sim.proyectiles[p.id] = p
	sim.evento("torpedo", quien=s.id, equipo=s.equipo, pos=[round(c, 1) for c in origen], rumbo=round(rumbo, 1))


def lanzar_carga(sim, s, v, arma: str = "carga_profundidad") -> None:
	"""La carga cae por la popa y estalla bajo el agua a los 2,5 segundos."""
	radio = float(v.datos.get("radio", 10))
	dx, dy, _ = geo.direccion(v.rumbo, 0)
	pos = [v.pos[0] - dx * (radio + 2.0), v.pos[1] - dy * (radio + 2.0)]
	sim.__dict__.setdefault("cargas_prof", []).append({"pos": pos, "t": sim.t + CARGA_RETARDO, "quien": s.id, "arma": arma})
	sim.evento("carga_lanzada", quien=s.id, equipo=s.equipo, pos=[round(pos[0], 1), round(pos[1], 1), NIVEL_MAR])


def _estallar(sim, c: dict) -> None:
	d = datos.arma(c["arma"])
	radio = float(d.get("radio", 30))
	daño = float(d.get("daño_vehiculo", 700))
	atacante = sim.soldados.get(c["quien"])
	sim.evento("explosion_submarina", pos=[round(c["pos"][0], 1), round(c["pos"][1], 1), NIVEL_MAR], quien=c["quien"])
	for v in list(sim.vehiculos.values()):
		if v.destruido or not es_submarino(v):
			continue
		dist = math.hypot(v.pos[0] - c["pos"][0], v.pos[1] - c["pos"][1])
		if dist < radio:
			sim.dañar_vehiculo(v, daño * (1.0 - dist / radio), atacante, c["arma"])


def _sonar(sim) -> None:
	contactos = sim.__dict__.setdefault("sonar", {})
	subs = [v for v in sim.vehiculos.values() if es_submarino(v) and not v.destruido and v.equipo]
	if not subs:
		return
	for dv in sim.vehiculos.values():
		if dv.destruido or not lleva_cargas(dv) or not dv.ocupantes():
			continue
		for sub in subs:
			equipo_dv = next((sim.soldados[o].equipo for o in dv.ocupantes() if o in sim.soldados), dv.equipo)
			if sub.equipo == equipo_dv:
				continue
			dist = math.hypot(sub.pos[0] - dv.pos[0], sub.pos[1] - dv.pos[1])
			if dist > SONAR_ALCANCE:
				continue
			contactos.setdefault(equipo_dv, {})[sub.id] = sim.t + SONAR_DURA
			for o in dv.ocupantes():
				sim.evento("sonar", para=o, vehiculo=sub.id, pos=[round(c, 1) for c in sub.pos], prof=int(round(profundidad(sub))),
						   distancia=int(dist))
			for o in sub.ocupantes():
				sim.evento("sonar_enemigo", para=o, pos=[round(c, 1) for c in dv.pos], distancia=int(dist))


def detectado_por_sonar(sim, equipo: str, v) -> bool:
	return sim.__dict__.get("sonar", {}).get(equipo, {}).get(v.id, 0.0) > sim.t


def _bots_capitanes(sim) -> None:
	"""El bot que capitanea un destructor lanza cargas sobre el submarino que el sonar tiene a menos de 40 metros."""
	for dv in sim.vehiculos.values():
		if dv.destruido or not lleva_cargas(dv) or not dv.asientos or dv.asientos[0].ocupante is None:
			continue
		cap = sim.soldados.get(dv.asientos[0].ocupante)
		if cap is None or not cap.es_bot or sim.t - dv.__dict__.get("t_carga_bot", -99.0) < BOT_CARGA_CADA:
			continue
		for sub in sim.vehiculos.values():
			if es_submarino(sub) and not sub.destruido and sub.equipo != cap.equipo and detectado_por_sonar(sim, cap.equipo, sub) \
					and math.hypot(sub.pos[0] - dv.pos[0], sub.pos[1] - dv.pos[1]) < BOT_CARGA_M:
				dv.__dict__["t_carga_bot"] = sim.t
				lanzar_carga(sim, cap, dv)
				break


def paso(sim) -> None:
	"""Cada 0,5 segundos (Simulacion.paso): las cargas que estallan, el sonar y los capitanes bots."""
	cargas = sim.__dict__.get("cargas_prof")
	if cargas:
		for c in [c for c in cargas if c["t"] <= sim.t]:
			cargas.remove(c)
			_estallar(sim, c)
	if sim.t - sim.__dict__.get("t_sonar", -99.0) >= SONAR_PERIODO:
		sim.__dict__["t_sonar"] = sim.t
		_sonar(sim)
	_bots_capitanes(sim)
