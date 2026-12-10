"""Avisos de combate que solo puede saber la simulación (1.4.0): si el enemigo te ha visto y si alguien te está apuntando.

Se calculan cuatro veces por segundo y van en la instantánea del jugador (juego/red/instantanea.py), así funcionan igual
sin conexión y en red. Nunca dan la posición exacta de un enemigo oculto: solo la dirección de quien te ve o te apunta,
que es lo que un soldado notaría (el brillo de una mira, una voz que grita al verte).
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from . import datos

# Armas cuyo apuntado se nota: miras telescópicas, cañones y antiaéreos.
QUE_APUNTAN = {"precision", "canon", "antiaereo", "antitanque", "artilleria"}


def _arma_de(sim, o) -> str:
	if o.vehiculo is None:
		return o.ranura.arma if o.ranura else ""
	v = sim.vehiculos.get(o.vehiculo)
	if v is None or o.asiento >= len(v.asientos):
		return ""
	r = v.asientos[o.asiento].ranura
	return r.arma if r else ""


def _rumbo_de(sim, o) -> tuple[float, float]:
	if o.vehiculo is not None:
		v = sim.vehiculos.get(o.vehiculo)
		if v is not None and o.asiento < len(v.asientos):
			a = v.asientos[o.asiento]
			return a.rumbo, a.cabeceo
	return o.rumbo, o.cabeceo


def calcular(sim, yo) -> dict:
	cache = getattr(yo, "_avisos_cache", None)
	if cache is not None and sim.t - cache[0] < 0.25:
		return cache[1]
	out = {"visto": False, "visto_desde": None, "apuntado_desde": None}
	if yo.vivo and not yo.incapacitado:
		otro = "B" if yo.equipo == "A" else "A"
		if sim.detectado(otro, yo.id):
			out["visto"] = True
			mejor, md = None, 1e9
			for o in sim.soldados.values():
				if o.equipo == yo.equipo or not o.vivo or o.incapacitado:
					continue
				d = math.dist(o.pos, yo.pos)
				if d < md and d < 600:
					mejor, md = o, d
			if mejor is not None:
				out["visto_desde"] = [round(v, 1) for v in mejor.pos]
		candidatos = []
		for o in sim.soldados.values():
			if o.equipo == yo.equipo or not o.vivo or o.incapacitado:
				continue
			d = math.dist(o.pos, yo.pos)
			if not 35 < d < 1800:
				continue
			arma = _arma_de(sim, o)
			fam = datos.generico(arma) or arma
			if fam not in QUE_APUNTAN and not str(arma).startswith(("canon", "antiaereo")):
				continue
			r, c = _rumbo_de(sim, o)
			rel = abs(geo.dif_angulo(r, geo.rumbo_hacia(o.pos[0], o.pos[1], yo.pos[0], yo.pos[1])))
			if rel > 3.0:
				continue
			candidatos.append((d, o))
		for d, o in sorted(candidatos, key=lambda x: x[0])[:3]:
			if sim.mapa.vision(o.ojos, yo.pecho):
				out["apuntado_desde"] = [round(v, 1) for v in o.pos]
				break
	yo._avisos_cache = (sim.t, out)
	return out
