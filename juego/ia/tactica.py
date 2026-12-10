"""Táctica de los bots: percepción creíble, memoria, puntería que se afina, reglas justas, moral y coberturas.

Todo lo que se puede ajustar está en data/datos/ia.json (ver datos.perfil_ia): cada nivel de dificultad dice cuánto
tarda un bot en reaccionar y en darse cuenta de que hay alguien, cuánto ve, cuánto recuerda, cómo apunta y cuánto aguanta
antes de retirarse; cada ejército añade su doctrina (la MG como eje alemana, la carga banzai japonesa, el golpe y
retirada del Viet Cong...). Lo diseñado sale de adjuntos/investigacion_ia_enemiga.md.

Principios:
- Nadie ve por la espalda: campo de visión según la dificultad, más ancho de cerca.
- Ver no es darse cuenta: la detección se acumula según la distancia, la postura, el movimiento, la luz y si el otro acaba
  de disparar. El oído gira al bot hacia el ruido.
- Lo perdido de vista se recuerda: última posición conocida durante «memoria_s»; se busca allí y se suprime.
- La puntería empieza abierta y se cierra con el tiempo («foco»); se abre al moverse o bajo fuego.
- Justicia con quien juega por el oído: gracia al reaparecer, primer disparo de aviso que pasa silbando y un número
  limitado de tiradores a la vez contra cada persona.
- Moral: las bajas cercanas, la supresión y las heridas la bajan; por debajo del umbral, retirada (o carga banzai).
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from ..simulacion import datos
from ..simulacion.entidades import distancia

FACTOR_POSTURA = {"pie": 1.0, "agachado": 1.35, "tumbado": 1.9}


def campo_vision(p: dict, d: float, en_vehiculo: bool) -> float:
	"""Medio ángulo del campo de visión, en grados: de cerca se nota todo (visión periférica)."""
	if en_vehiculo:
		return 180.0
	base = float(p.get("campo_vision_grados", 140)) / 2
	if d < 8:
		return 160.0
	if d < 25:
		return max(base, 100.0)
	return base


def en_campo(s, o, p: dict) -> bool:
	d = math.hypot(o.pos[0] - s.pos[0], o.pos[1] - s.pos[1])
	rel = abs(geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1])))
	return rel <= campo_vision(p, d, s.vehiculo is not None)


def ritmo_deteccion(sim, s, o, p: dict, avisado: bool | None = None) -> float:
	"""Cuánto sube la detección por segundo (1 = detectado). Ver no es darse cuenta. «avisado»: si un compañero ya ha
	dado el aviso por radio (por defecto, si su equipo lo tiene detectado)."""
	d = distancia(s.ojos, o.pecho)
	t_det = float(p.get("tiempo_deteccion_s", 1.2)) * (1 + d / 140.0)
	if o.vehiculo is None:
		t_det *= FACTOR_POSTURA.get(o.postura, 1.0)
		if not o.moviendose:
			t_det *= 1.4
	else:
		t_det *= 0.4                                    # un vehículo se ve y se oye
	t_det /= max(0.25, sim.factor_vista())
	if o.revelado_hasta > sim.t:
		t_det *= 0.25                                   # acaba de disparar: el fogonazo y el estampido delatan
	if sim.detectado(s.equipo, o.id) if avisado is None else avisado:
		t_det *= 0.5                                    # un compañero ya ha avisado
	return float(p.get("vista", 1.0)) / max(0.08, t_det)


def ruido_de(sim, o) -> float:
	"""A cuántos metros se oye ahora a este soldado."""
	from ..simulacion.simulacion import RUIDO_POSTURA
	if o.vehiculo is not None:
		return 300.0
	if o.revelado_hasta > sim.t:
		return float(o.ruido)
	if not o.moviendose:
		return 0.0
	return RUIDO_POSTURA.get(o.postura, 15.0) * (2.3 if o.velocidad > 4 else 1.0)


def foco_inicial(p: dict) -> float:
	return float(p.get("error_inicial_grados", 4.5))


def afinar_foco(c, p: dict, dt: float, moviendo: bool, blanco_moviendo: bool, supresion: float) -> float:
	"""La puntería se cierra con el tiempo hacia el mínimo; se abre si el bot se mueve, si el blanco se mueve o bajo fuego."""
	minimo = float(p.get("error_minimo_grados", 1.0))
	factor = float(p.get("correccion_por_s", 0.55)) ** dt
	c.foco = max(minimo, c.foco * factor)
	if moviendo:
		c.foco = min(foco_inicial(p) * 1.5, c.foco + 3.0 * dt)
	if blanco_moviendo:
		c.foco = min(foco_inicial(p) * 1.5, c.foco + float(p.get("seguimiento", 0.5)) * 2.0 * dt)
	return c.foco * (1.0 + supresion)


def puntos_cobertura(sim, s, enemigo_pos, rng, n: int = 10, centro=None, distancia_ideal: float = 60.0, minimo: float = 0.0):
	"""Busca alrededor un sitio donde el enemigo no vea al bot agachado (con algo en medio), y mejor si al ponerse de pie
	puede asomarse a disparar. Devuelve (x, y) o None. Unos 10 rayos: se llama cada pocos segundos, no cada paso.
	«centro»: buscar alrededor de otro punto (el siguiente salto hacia el enemigo); «distancia_ideal»: a qué distancia
	del enemigo prefiere quedarse; «minimo»: a cuántos metros como poco de donde está (para cambiar de posición)."""
	m = sim.mapa
	ojo_e = (enemigo_pos[0], enemigo_pos[1], enemigo_pos[2] + 1.5)
	cx, cy = (centro[0], centro[1]) if centro is not None else (s.pos[0], s.pos[1])
	mejor, mv = None, -1e9
	for k in range(n):
		a = rng.uniform(0, math.tau)
		r = rng.uniform(3, 14)
		x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
		if minimo and math.hypot(x - s.pos[0], y - s.pos[1]) < minimo:
			continue
		if not m.dentro_mapa(x, y, 5) or m.es_agua(x, y) or m.edificio_en(x, y) is not None or m.choque_obstaculo(x, y, m.altura(x, y)) is not None:
			continue
		z = m.suelo(x, y, s.pos[2] + 0.5)[0]
		if abs(z - s.pos[2]) > 2.5:
			continue
		oculto = not m.vision(ojo_e, (x, y, z + 1.0))
		if not oculto:
			continue
		asoma = m.vision(ojo_e, (x, y, z + 1.65))
		valor = 3.0 + (1.5 if asoma else 0.0) - math.hypot(x - s.pos[0], y - s.pos[1]) * 0.15
		de = math.hypot(enemigo_pos[0] - x, enemigo_pos[1] - y)
		valor -= abs(de - distancia_ideal) * 0.01
		if valor > mv:
			mejor, mv = (x, y), valor
	return mejor


def bajas_cercanas(sim, s, radio: float = 35.0) -> int:
	"""Compañeros caídos cerca en el último medio segundo."""
	n = 0
	for o in sim.soldados.values():
		if o.equipo == s.equipo and o is not s and not o.vivo and 0 <= sim.t - o.t_muerte < 0.5 and distancia(o.pos, s.pos) < radio:
			n += 1
	return n


def puede_tirar_al_jugador(comandante, s, o, p: dict) -> bool:
	"""Reglas de justicia contra personas (no bots): gracia al reaparecer y un número máximo de tiradores a la vez."""
	if o.es_bot:
		return True
	sim = comandante.sim
	just = p.get("_justicia", {})
	if sim.t - o.t_aparicion < float(just.get("gracia_reaparicion_s", 6)):
		return False
	fichas = comandante.fichas.setdefault(o.id, {})
	for k in [k for k, hasta in fichas.items() if hasta < sim.t]:
		del fichas[k]
	if s.id in fichas or sim.t - s.ultimo_daño < 3:
		fichas[s.id] = sim.t + float(p.get("intervalo_impacto_s", 1.1)) * 2.5
		return True
	if len(fichas) >= int(p.get("tiradores_con_ficha", 1)):
		return False
	fichas[s.id] = sim.t + float(p.get("intervalo_impacto_s", 1.1)) * 2.5
	return True


def es_familia(arma: str, familia: str) -> bool:
	return arma == familia or datos.generico(arma) == familia
