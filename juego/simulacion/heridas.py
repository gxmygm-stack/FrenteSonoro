"""Heridas (1.4.0): hemorragia y vendaje, heridos graves que se pueden curar o arrastrar a cubierto.

Inspirado en Rising Storm 2 (hemorragia que obliga a vendarse) y en Battlefield 6 (arrastrar al caído mientras se le
atiende). Pensado para jugarse de oído: el herido grave llama «¡Sanitario!», el vendaje es mantener una tecla quieto y el
arrastre es «usar» junto al herido. Se activa con la opción de partida «heridas» (sim.opciones), que la partida toma de
combate.heridas; los valores están en data/datos/heridas.json.
"""
from __future__ import annotations

import math

from . import datos

# Familias de arma cuyos impactos hacen sangrar y cuyo golpe mortal puede dejar al soldado herido grave (no las
# explosiones grandes ni los cañones, que matan en el acto).
BALAS = {"fusil", "subfusil", "ametralladora", "ametralladora_apoyo", "precision", "pistola", "escopeta", "fusil_asalto", "carabina",
		 "ametralladora_pesada", "semiauto", "revolver", "metralla", "granada", "cuchillo"}
NO_INCAPACITAN = {"caida", "suicidio", "vehiculo", "ahogado", "fuego", "napalm", "aplastado"}


def _conf(sim) -> dict:
	c = getattr(sim, "_conf_heridas", None)
	if c is None:
		try:
			c = datos._leer("heridas") or {}
		except Exception:
			c = {}
		c = {"sangrado_por_daño": 0.03, "sangrado_minimo_daño": 12, "sangrado_maximo": 3.0, "vendaje_s": 3.0, "segundos_herido": 25.0,
			 "daño_maximo_para_incapacitar": 90, "vida_al_curar": 30.0, "distancia_arrastre": 1.1, "distancia_agarrar": 2.2, **c}
		sim._conf_heridas = c
	return c


def activas(sim) -> bool:
	return bool(sim.opciones.get("heridas", True))


def familia(arma: str) -> str:
	return datos.generico(arma or "") or arma or ""


def al_herir(sim, s, cantidad: float, arma: str) -> None:
	"""Tras un impacto que no mata: los balazos hacen sangrar."""
	if not activas(sim) or s.vehiculo is not None or s.vida <= 0:
		return
	c = _conf(sim)
	if familia(arma) in BALAS and cantidad >= float(c["sangrado_minimo_daño"]):
		antes = s.sangrado
		s.sangrado = min(float(c["sangrado_maximo"]), s.sangrado + cantidad * float(c["sangrado_por_daño"]))
		if antes <= 0:
			sim.evento("sangrado", para=s.id, quien=s.id, pos=list(s.pos), ritmo=round(s.sangrado, 2))


def evitar_muerte(sim, s, cantidad: float, atacante, arma: str) -> bool:
	"""Un golpe mortal de bala deja al soldado herido grave en vez de muerto. Devuelve True si así ha sido."""
	if not activas(sim) or s.vehiculo is not None or s.cayendo or s.nadando or s.incapacitado or s.no_reaparece:
		return False
	c = _conf(sim)
	if arma in NO_INCAPACITAN or familia(arma) not in BALAS or cantidad > float(c["daño_maximo_para_incapacitar"]):
		return False
	segundos = float(sim.opciones.get("segundos_herido", c["segundos_herido"]))
	s.vida = 1.0
	s.sangrado = 0.0
	s.vendando_hasta = 0.0
	s.postura = "tumbado"
	s.incapacitado_hasta = sim.t + segundos
	if atacante is not None:
		s.ultimo_atacante = atacante.id
	soltar(sim, s)
	sim.evento("herido_grave", quien=s.id, equipo=s.equipo, pos=list(s.pos), segundos=round(segundos))
	return True


def curar(sim, s) -> None:
	"""Un botiquín (o una caja de suministros) levanta al herido grave y corta la hemorragia."""
	if s.incapacitado:
		s.incapacitado_hasta = 0.0
		s.vida = max(s.vida, float(_conf(sim)["vida_al_curar"]))
		s.postura = "agachado"
		if s.arrastrado_por is not None:
			a = sim.soldados.get(s.arrastrado_por)
			if a is not None:
				a.arrastrando = None
			s.arrastrado_por = None
		sim.evento("reanimado", quien=s.id, equipo=s.equipo, pos=list(s.pos))
	if s.sangrado > 0:
		s.sangrado = 0.0


def soltar(sim, s) -> None:
	"""Deja de arrastrar (o de ser arrastrado)."""
	if s.arrastrando is not None:
		h = sim.soldados.get(s.arrastrando)
		if h is not None:
			h.arrastrado_por = None
		s.arrastrando = None
	if s.arrastrado_por is not None:
		a = sim.soldados.get(s.arrastrado_por)
		if a is not None:
			a.arrastrando = None
		s.arrastrado_por = None


def usar(sim, s) -> bool:
	"""«Usar» junto a un compañero herido grave: agarrarlo y arrastrarlo, o soltarlo. True si se ha usado para esto."""
	if not activas(sim) or s.vehiculo is not None or s.incapacitado:
		return False
	if s.arrastrando is not None:
		h = sim.soldados.get(s.arrastrando)
		soltar(sim, s)
		sim.evento("arrastre", quien=s.id, herido=h.id if h else None, estado="suelta", pos=list(s.pos))
		return True
	# Un bot solo agarra al herido que ha decidido rescatar (doctrina: rescate o retirada). Antes, cualquier «usar» suyo
	# junto a un herido (para subir a un vehículo, por ejemplo) lo agarraba y el siguiente lo soltaba, una y otra vez:
	# «Te arrastran a cubierto», «Te sueltan»... sin parar (vigilar_voz, 1.4.5).
	objetivo = getattr(s, "agarrar_a", None) if s.es_bot else None
	if s.es_bot and objetivo is None:
		return False
	s.agarrar_a = None
	c = _conf(sim)
	mejor, md = None, float(c["distancia_agarrar"])
	for o in sim.soldados.values():
		if objetivo is not None and o.id != objetivo:
			continue
		if o.id != s.id and o.equipo == s.equipo and o.incapacitado and o.arrastrado_por is None:
			d = math.dist(o.pos[:2], s.pos[:2])
			if d < md and abs(o.pos[2] - s.pos[2]) < 1.5:
				mejor, md = o, d
	if mejor is None:
		return False
	s.arrastrando = mejor.id
	mejor.arrastrado_por = s.id
	s.postura = "agachado"                     # se arrastra agachado: más despacio
	sim.evento("arrastre", quien=s.id, herido=mejor.id, estado="agarra", pos=list(s.pos))
	return True


def vendar(sim, s) -> None:
	if not activas(sim) or not s.vivo or s.incapacitado or s.vehiculo is not None:
		return
	if s.sangrado <= 0:
		sim.evento("aviso", para=s.id, texto="no_sangras")
		return
	s.vendando_hasta = sim.t + float(_conf(sim)["vendaje_s"])
	s._pos_vendaje = list(s.pos)
	sim.evento("vendaje", para=s.id, quien=s.id, estado="empieza", pos=list(s.pos))


def paso(sim, s, dt: float) -> bool:
	"""Hemorragia, vendaje, arrastre y herido grave. Devuelve True si el soldado está herido grave (no actúa este paso)."""
	if not activas(sim):
		return False
	if s.incapacitado:
		s.entrada.acciones = []
		s.moviendose = False
		s.velocidad = 0.0
		if s.arrastrado_por is not None:
			a = sim.soldados.get(s.arrastrado_por)
			if a is None or not a.vivo or a.incapacitado or a.vehiculo is not None:
				soltar(sim, s)
			else:
				d = float(_conf(sim)["distancia_arrastre"])
				dx, dy = math.sin(math.radians(a.rumbo)), math.cos(math.radians(a.rumbo))
				s.pos[0], s.pos[1] = a.pos[0] - dx * d, a.pos[1] - dy * d
				s.pos[2] = sim.mapa.suelo(s.pos[0], s.pos[1], a.pos[2] + 0.5)[0]
				if a.moviendose and sim.ticks % 20 == 0:
					sim.evento("arrastre", quien=a.id, herido=s.id, estado="mueve", pos=list(s.pos))
		if sim.t >= s.incapacitado_hasta:
			s.incapacitado_hasta = 0.0
			soltar(sim, s)
			atacante = sim.soldados.get(s.ultimo_atacante) if s.ultimo_atacante is not None else None
			sim.matar(s, atacante, "desangrado")
		elif sim.ticks % 150 == 0:
			sim.evento("pide_sanitario", quien=s.id, equipo=s.equipo, pos=list(s.pos),
					   queda=round(s.incapacitado_hasta - sim.t))
		return True
	if s.vendando_hasta > 0:
		p0 = getattr(s, "_pos_vendaje", s.pos)
		if math.dist(p0[:2], s.pos[:2]) > 0.6 or s.vehiculo is not None:
			s.vendando_hasta = 0.0
			sim.evento("vendaje", para=s.id, quien=s.id, estado="interrumpido", pos=list(s.pos))
		elif sim.t >= s.vendando_hasta:
			s.vendando_hasta = 0.0
			s.sangrado = 0.0
			sim.evento("vendaje", para=s.id, quien=s.id, estado="hecho", pos=list(s.pos))
	if s.sangrado > 0 and s.vendando_hasta <= 0:
		s.vida -= s.sangrado * dt
		if s.vida <= 0:
			s.vida = 0.0
			atacante = sim.soldados.get(s.ultimo_atacante) if s.ultimo_atacante is not None else None
			if not evitar_muerte(sim, s, 1.0, atacante, "fusil"):
				sim.matar(s, atacante, "desangrado")
	if s.arrastrando is not None:
		h = sim.soldados.get(s.arrastrando)
		if h is None or not h.incapacitado:
			soltar(sim, s)
		elif s.postura == "pie":
			s.postura = "agachado"
	return False
