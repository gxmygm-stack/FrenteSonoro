"""Armas en la simulación: disparos de bala, proyectiles, granadas, explosiones, minas y herramientas de clase.

La dispersión depende de la postura y del movimiento; el daño baja con la distancia; los blindajes reducen lo que no
penetra. Cada disparo emite un evento para el sonido, y las balas que pasan cerca de alguien le avisan («bala_pasa»).
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ..mundo import geometria as geo
from . import datos
from .entidades import Mina, Proyectil, Soldado, distancia

if TYPE_CHECKING:
	from .simulacion import Simulacion

GRAVEDAD = 9.81
DISP_POSTURA = {"pie": 1.0, "agachado": 0.65, "tumbado": 0.4}


def factor_blindaje(arma: dict, blindaje: int) -> float:
	if blindaje <= 0:
		return 1.0
	return float(arma.get(f"blindaje_{blindaje}", 0.0))


# ------------------------------------------------------------------ cambiar, recargar
def _ranuras_de(sim: "Simulacion", s: Soldado):
	"""Las ranuras que usa ahora el soldado: las suyas o las de su asiento del vehículo (y el objeto que lleva el índice)."""
	if s.vehiculo is not None:
		v = sim.vehiculos.get(s.vehiculo)
		if v is not None and s.asiento < len(v.asientos):
			a = v.asientos[s.asiento]
			if a.ranuras:
				return a.ranuras, a
			asiento_d = v.datos.get("asientos", [])[s.asiento] if s.asiento < len(v.datos.get("asientos", [])) else {}
			if not asiento_d.get("propias"):
				return [], a
	return s.ranuras, s


def cambiar_arma(sim: "Simulacion", s: Soldado, indice: int | None) -> None:
	ranuras, dueño = _ranuras_de(sim, s)
	if not ranuras:
		sim.evento("aviso", para=s.id, texto="sin_armas")
		return
	if indice is None:
		indice = (dueño.arma_actual + 1) % len(ranuras)
	if not 0 <= indice < len(ranuras):
		sim.evento("aviso", para=s.id, texto="sin_ranura")
		return
	dueño.arma_actual = indice
	dueño.recargando_hasta = 0.0
	dueño.prox_disparo = max(dueño.prox_disparo, sim.t + 0.4)
	sim.evento("cambio_arma", para=s.id, quien=s.id, arma=ranuras[indice].arma, pos=list(s.pos))


def recargar(sim: "Simulacion", s: Soldado) -> bool:
	ranuras, dueño = _ranuras_de(sim, s)
	if not ranuras:
		return False
	r = ranuras[dueño.arma_actual]
	d = r.datos
	if d.get("modo") in ("herramienta", "observar") or dueño.recargando_hasta > sim.t:
		return False
	cap = int(d.get("cargador", 0))
	if r.cargador >= cap or r.reserva <= 0:
		if r.reserva <= 0 and r.cargador <= 0:
			sim.evento("sin_municion", para=s.id, arma=r.arma)
		return False
	dueño.recargando_hasta = sim.t + float(d.get("recarga", 2.0)) * float(getattr(dueño, "factor_recarga", 1.0) or 1.0)   # bots: «recarga_factor» del nivel
	sim.evento("recarga", quien=s.id, arma=r.arma, pos=list(s.pos), duracion=d.get("recarga", 2.0))
	return True


def _terminar_recarga(sim: "Simulacion", dueño) -> None:
	if dueño.recargando_hasta and dueño.recargando_hasta <= sim.t:
		dueño.recargando_hasta = 0.0
		r = dueño.ranura
		if r is None:
			return
		cap = int(r.datos.get("cargador", 0))
		falta = min(cap - r.cargador, r.reserva)
		r.cargador += falta
		r.reserva -= falta


CALOR_MAXIMO = 150.0       # disparos seguidos que aguanta el cañón de una ametralladora de nido refrigerada por aire
CALOR_ENFRIA_S = 6.0       # disparos de calor que pierde por segundo
CALOR_VUELVE = 0.4         # recalentada, vuelve a disparar cuando baja a este 40 %


def _se_recalienta(sim: "Simulacion", s: Soldado, d: dict) -> bool:
	"""Solo las ametralladoras de los nidos y emplazamientos fijos refrigeradas por aire. Las de agua (Maxim, Vickers,
	MG 08, Browning M1917) aguantan fuego seguido casi sin límite, como las de verdad."""
	if s.vehiculo is None or d.get("arquetipo") != "ametralladora" or not d.get("automatica") or d.get("refrigeracion") == "agua":
		return False
	v = sim.vehiculos.get(s.vehiculo)
	return v is not None and v.categoria == "fijo"


def _recalentada(sim: "Simulacion", s: Soldado, dueño, d: dict) -> bool:
	"""El cañón se calienta con cada disparo y se enfría solo. Al rojo no dispara hasta que se enfría un poco: así no se
	puede barrer sin parar, hay que tirar en ráfagas. True: este disparo no sale."""
	if not _se_recalienta(sim, s, d):
		return False
	maximo = float(d.get("calor_maximo", CALOR_MAXIMO))
	calor = max(0.0, float(getattr(dueño, "calor", 0.0)) - CALOR_ENFRIA_S * (sim.t - float(getattr(dueño, "t_calor", sim.t))))
	dueño.t_calor = sim.t
	if getattr(dueño, "recalentada", False):
		if calor > maximo * CALOR_VUELVE:
			dueño.calor = calor
			dueño.prox_disparo = sim.t + 0.25
			return True
		dueño.recalentada = False
		sim.evento("arma_enfriada", para=s.id, pos=list(s.pos))
	calor += 1.0
	dueño.calor = calor
	if calor >= maximo:
		dueño.recalentada = True
		sim.evento("arma_recalentada", para=s.id, quien=s.id, pos=list(s.pos),
				   segundos=round(maximo * (1 - CALOR_VUELVE) / CALOR_ENFRIA_S))
	elif calor >= maximo * 0.8 and not getattr(dueño, "aviso_calor", False):
		dueño.aviso_calor = True
		sim.evento("arma_caliente", para=s.id, pos=list(s.pos))
	if calor < maximo * 0.5:
		dueño.aviso_calor = False
	return False


def _siguiente_disparo(sim: "Simulacion", dueño, d: dict, dt: float) -> float:
	"""Cuándo puede salir el disparo siguiente.

	La simulación avanza a pasos de 1/30 de segundo y solo dispara en un paso. Si el siguiente disparo se contara desde
	el paso en que sale este, una MG 34 de 840 disparos por minuto (uno cada 2,1 pasos) dispararía uno cada 3 pasos, 600
	por minuto, y la MG 42 bajaría de 1200 a 900. Con fuego seguido se cuenta desde la hora exacta en que tocaba el
	disparo, no desde el paso en que salió, y así la cadencia media es la real del arma."""
	intervalo = 1.0 / max(0.01, float(d.get("cadencia", 1)))
	previsto = float(getattr(dueño, "prox_disparo", 0.0) or 0.0)
	if d.get("automatica") and sim.t - max(dt, 1e-3) * 1.5 < previsto <= sim.t:
		return previsto + intervalo           # ráfaga seguida: se arrastra el resto del paso
	return sim.t + intervalo


# ------------------------------------------------------------------ cada paso
def paso_armas_soldado(sim: "Simulacion", s: Soldado, dt: float) -> None:
	ranuras, dueño = _ranuras_de(sim, s)
	if not ranuras:
		return
	_terminar_recarga(sim, dueño)
	if not s.entrada.disparo:
		dueño._soltado = True
		return
	r = ranuras[dueño.arma_actual]
	d = r.datos
	if sim.t < dueño.prox_disparo or dueño.recargando_hasta > sim.t:
		return
	if s.nadando or s.cayendo == "libre":
		return
	modo = d.get("modo")
	if not d.get("automatica") and modo == "bala" and not getattr(dueño, "_soltado", True):
		return
	dueño._soltado = False
	if modo == "herramienta":
		dueño.prox_disparo = sim.t + 1.0 / float(d.get("cadencia", 1))
		_herramienta(sim, s, r.arma, d)
		return
	if modo == "cuerpo":
		dueño.prox_disparo = sim.t + 1.0 / float(d.get("cadencia", 1))
		cuchillada(sim, s, desde_ranura=True)
		return
	if modo == "observar":
		dueño.prox_disparo = sim.t + 1.0
		marcar_enemigos(sim, s, 5.0, float(d.get("alcance", 600)), "prismaticos")
		return
	if r.cargador <= 0:
		if not recargar(sim, s):
			sim.evento("sin_municion", para=s.id, arma=r.arma)
			dueño.prox_disparo = sim.t + 0.5
		return
	if _recalentada(sim, s, dueño, d):
		return
	r.cargador -= 1
	dueño.prox_disparo = _siguiente_disparo(sim, dueño, d, dt)
	if s.vehiculo is not None:
		v = sim.vehiculos[s.vehiculo]
		origen, rumbo, cabeceo = punto_de_tiro_vehiculo(v, s.asiento)
		vel_base = geo.direccion(v.rumbo, v.cabeceo)
		vel_base = [vel_base[0] * v.velocidad, vel_base[1] * v.velocidad, vel_base[2] * v.velocidad + v.vz]
		disp = float(d.get("dispersion", 1.0))
		excluir = v.id
	else:
		origen, rumbo, cabeceo = s.ojos, s.rumbo, s.cabeceo
		vel_base = [0.0, 0.0, 0.0]
		disp = float(d.get("dispersion", 1.0)) * DISP_POSTURA.get(s.postura, 1.0)
		if s.moviendose:
			disp *= 1.8 if s.velocidad > 4 else 1.35
		disp *= 1.0 + s.supresion * 1.5            # con balas silbando alrededor se apunta peor
		if d.get("emplazada"):
			disp *= {"pie": 1.8, "agachado": 1.0, "tumbado": 0.75}.get(s.postura, 1.0)   # ametralladora de cinta: apoyada
		excluir = None
	# Ruido del disparo: a qué distancia lo oye el enemigo (el silenciador lo deja en unos metros).
	if modo in ("bala", "proyectil", "llama", "mortero"):
		s.revelado_hasta = sim.t + 2.5
		s.ruido = float(d["ruido"]) if "ruido" in d else 30.0 if d.get("silenciada") else \
			1500.0 if d.get("arquetipo") in ("canon", "artilleria", "bomba", "antiaereo") else \
			250.0 if d.get("arquetipo") == "pistola" else 120.0 if modo == "llama" else 450.0
	sim.evento("disparo", quien=s.id, arma=r.arma, pos=[round(v, 2) for v in origen], equipo=s.equipo, rumbo=round(rumbo, 1),
			   silenciada=bool(d.get("silenciada")), ultimo=r.cargador <= 0)
	if modo == "bala":
		for _ in range(max(1, int(d.get("perdigones", 1)))):
			bala(sim, s, origen, rumbo, cabeceo, d, r.arma, disp, excluir)
	elif modo == "llama":
		llamarada(sim, s, origen, rumbo, d, r.arma)
	elif modo == "mortero":
		_disparar_mortero(sim, s, origen, rumbo, d, r.arma)
	elif modo == "proyectil":
		_lanzar_proyectil(sim, s, origen, rumbo, cabeceo, d, r.arma, disp, vel_base, excluir)
	elif modo == "lanzar":
		_lanzar_granada(sim, s, r.arma, d)
	elif modo == "colocar":
		_colocar_mina(sim, s, r.arma)
	elif modo == "carga":
		_colocar_carga(sim, s, r.arma, d)
	if r.cargador <= 0 and r.reserva > 0 and modo not in ("lanzar", "colocar", "carga"):
		recargar(sim, s)
	elif r.cargador <= 0 and modo in ("lanzar", "colocar", "carga"):
		if r.reserva > 0:
			r.reserva -= 1
			r.cargador = 1


def punto_de_tiro_vehiculo(v, asiento: int):
	"""Desde dónde y hacia dónde dispara un asiento: torreta propia o arma fija hacia el frente del vehículo."""
	ad = v.datos.get("asientos", [])[asiento] if asiento < len(v.datos.get("asientos", [])) else {}
	a = v.asientos[asiento]
	alto = float(v.datos.get("alto", 2))
	radio = float(v.datos.get("radio", 2))
	if ad.get("torreta"):
		rumbo, cabeceo = a.rumbo, a.cabeceo
	else:
		rumbo, cabeceo = v.rumbo, v.cabeceo
	dx, dy, dz = geo.direccion(rumbo, cabeceo)
	adelante = radio * 0.9 if not ad.get("mira_bombas") else 0.0
	origen = (v.pos[0] + dx * adelante, v.pos[1] + dy * adelante, v.pos[2] + alto * 0.75 + dz * adelante)
	if ad.get("mira_bombas"):
		origen = (v.pos[0], v.pos[1], v.pos[2] - 2.0)
	return origen, rumbo, cabeceo


# ------------------------------------------------------------------ balas
def _rayo_esfera(o, d, c, r):
	"""t de entrada del rayo o + d*t (t en [0,1]) en la esfera, y la distancia mínima del rayo al centro."""
	fx, fy, fz = o[0] - c[0], o[1] - c[1], o[2] - c[2]
	a = d[0] * d[0] + d[1] * d[1] + d[2] * d[2]
	b = fx * d[0] + fy * d[1] + fz * d[2]
	tmin = max(0.0, min(1.0, -b / a)) if a > 0 else 0.0
	px, py, pz = fx + d[0] * tmin, fy + d[1] * tmin, fz + d[2] * tmin
	dmin = math.sqrt(px * px + py * py + pz * pz)
	if dmin > r:
		return None, dmin, tmin
	cc = fx * fx + fy * fy + fz * fz - r * r
	disc = b * b - a * cc
	t = (-b - math.sqrt(max(disc, 0))) / a
	return (t if 0 <= t <= 1 else tmin), dmin, tmin


def objetivos_soldado(sim: "Simulacion", s: Soldado):
	"""(centro, radio) de un soldado que se puede alcanzar, o None si va a cubierto en un vehículo."""
	if not s.vivo:
		return None
	if s.vehiculo is not None:
		v = sim.vehiculos.get(s.vehiculo)
		if v is None:
			return None
		ads = v.datos.get("asientos", [])
		ad = ads[s.asiento] if s.asiento < len(ads) else {}
		if ad.get("protegido"):
			return None
		return ((v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.9), 0.5)
	r = 0.5 if s.postura != "tumbado" else 0.45
	return (s.pecho, r)


def bala(sim: "Simulacion", tirador: Soldado, origen, rumbo, cabeceo, d: dict, arma: str, disp: float, excluir_vehiculo=None) -> None:
	rumbo += sim.rng.gauss(0, disp * 0.5)
	cabeceo += sim.rng.gauss(0, disp * 0.5)
	alcance = float(d.get("alcance", 100))
	dx, dy, dz = geo.direccion(rumbo, cabeceo)
	vec = (dx * alcance, dy * alcance, dz * alcance)
	fin = (origen[0] + vec[0], origen[1] + vec[1], origen[2] + vec[2])
	golpe = sim.mapa.rayo(origen, fin, paso=2.5)
	mejor_t = golpe[0] if golpe else 1.0
	mejor = ("mapa", golpe) if golpe else None
	cerca = []
	for o in sim.soldados.values():
		if o.id == tirador.id or not o.vivo:
			continue
		obj = objetivos_soldado(sim, o)
		if obj is None:
			continue
		t, dmin, tmin = _rayo_esfera(origen, vec, obj[0], obj[1])
		if t is not None and t < mejor_t:
			mejor_t, mejor = t, ("soldado", o)
		elif t is None and dmin < 3.0 and tmin < mejor_t and o.equipo != tirador.equipo:
			cerca.append(o)
	for v in sim.vehiculos.values():
		if v.destruido or v.id == excluir_vehiculo:
			continue
		c = (v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.5)
		t, dmin, _ = _rayo_esfera(origen, vec, c, float(v.datos.get("radio", 2)) * 0.85)
		if t is not None and t < mejor_t:
			mejor_t, mejor = t, ("vehiculo", v)
	for ob in sim.objetivos.values():
		if ob.destruido:
			continue
		t, _, _ = _rayo_esfera(origen, vec, ob.pos, ob.radio)
		if t is not None and t < mejor_t:
			mejor_t, mejor = t, ("objetivo", ob)
	distancia_impacto = mejor_t * alcance
	caida = float(d.get("caida", 0.5))
	factor = 1.0 if distancia_impacto < alcance * 0.4 else 1.0 - caida * (distancia_impacto - alcance * 0.4) / (alcance * 0.6)
	punto = [origen[0] + vec[0] * mejor_t, origen[1] + vec[1] * mejor_t, origen[2] + vec[2] * mejor_t]
	for o in cerca[:2]:
		o.supresion = min(1.0, o.supresion + 0.25)
		sim.evento("bala_pasa", para=o.id, pos=[round(v, 1) for v in o.pecho], desde=[round(v, 1) for v in origen])
	if mejor is None:
		return
	tipo, cosa = mejor
	if tipo == "soldado":
		sim.dañar_soldado(cosa, float(d.get("daño", 20)) * factor, tirador, arma, origen)
		sim.evento("impacto", pos=punto, material="carne", arma=arma, quien=tirador.id)
	elif tipo == "vehiculo":
		daño = float(d.get("daño_vehiculo", 5)) * factor_blindaje(d, int(cosa.datos.get("blindaje", 0)))
		sim.dañar_vehiculo(cosa, daño, tirador, arma, origen)
		sim.evento("impacto", pos=punto, material="metal" if cosa.datos.get("blindaje", 0) else "chapa", arma=arma, quien=tirador.id)
	elif tipo == "objetivo":
		_dañar_objetivo(sim, cosa, float(d.get("daño", 5)) * (0.1 if cosa.tipo == "diana" else 0.1), tirador)
		sim.evento("impacto", pos=punto, material="metal", arma=arma, quien=tirador.id)
	else:
		g = cosa
		material = "tierra"
		if g[1] == "edificio":
			material = {"madera": "madera", "ladrillo": "piedra", "piedra": "piedra", "hormigon": "hormigon", "adobe": "tierra"}.get(g[2].material, "piedra")
		elif g[1] == "obstaculo":
			material = g[2].material
		elif g[1] == "agua":
			material = "agua"
		else:
			sup = sim.mapa.superficie_terreno(punto[0], punto[1])
			material = {2: "arena", 3: "piedra", 5: "piedra", 9: "hormigon", 7: "madera"}.get(sup, "tierra")
		sim.evento("impacto", pos=[round(v, 1) for v in punto], material=material, arma=arma, quien=tirador.id)


# ------------------------------------------------------------------ lanzallamas y mortero
def llamarada(sim: "Simulacion", s: Soldado, origen, rumbo: float, d: dict, arma: str) -> None:
	"""Un golpe de fuego del lanzallamas: quema a todo lo que esté en un cono corto delante, también dentro de búnkeres
	(el fuego entra por las troneras), pero no a través de muros macizos."""
	alcance = float(d.get("alcance", 25))
	cono = float(d.get("cono", 9))
	for o in list(sim.soldados.values()):
		if not o.vivo or o.id == s.id or o.equipo == s.equipo:
			continue
		dist = distancia(o.pos, s.pos)
		if dist > alcance or dist < 0.1:
			continue
		rel = abs(geo.dif_angulo(rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1])))
		if rel > cono + 25 * (1 - dist / alcance):
			continue
		if dist > 4 and not sim.mapa.vision(origen, o.pecho):
			continue
		if o.vehiculo is not None and objetivos_soldado(sim, o) is None:
			v = sim.vehiculos.get(o.vehiculo)
			if v is not None:
				sim.dañar_vehiculo(v, float(d.get("daño_vehiculo", 3)) * factor_blindaje(d, int(v.datos.get("blindaje", 0))), s, arma, origen)
			continue
		sim.dañar_soldado(o, float(d.get("daño", 9)) * (1.0 - 0.4 * dist / alcance), s, arma, origen)
		o.supresion = min(1.0, o.supresion + 0.3)
		if sim.rng.random() < 0.08:
			sim.evento("ardiendo", pos=[round(v, 1) for v in o.pecho], quien=o.id)
	for ob in sim.objetivos.values():
		if not ob.destruido and distancia(ob.pos, s.pos) < alcance:
			_dañar_objetivo(sim, ob, float(d.get("daño", 9)) * 0.5, s)


def _disparar_mortero(sim: "Simulacion", s: Soldado, origen, rumbo: float, d: dict, arma: str) -> None:
	"""El mortero busca solo la distancia: la del enemigo más cercano que tengas delante (o que esté marcado), y si no
	hay ninguno, 120 metros. El proyectil sube en parábola alta y cae con dispersión."""
	alcance = float(d.get("alcance", 300))
	minimo = float(d.get("alcance_min", 40))
	mejor = None
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == s.equipo:
			continue
		dist = math.hypot(o.pos[0] - s.pos[0], o.pos[1] - s.pos[1])
		if not minimo <= dist <= alcance:
			continue
		rel = abs(geo.dif_angulo(rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1])))
		marcado = o.marcado_hasta > sim.t
		if rel < (20 if marcado else 12) and (mejor is None or dist < mejor):
			mejor = dist
	dist = mejor if mejor is not None else min(alcance, max(minimo, 120.0))
	dist += sim.rng.gauss(0, float(d.get("dispersion", 6)))
	dist = max(minimo * 0.8, min(alcance, dist))
	ang = math.radians(65)
	g = GRAVEDAD * float(d.get("gravedad", 1.0))
	v0 = math.sqrt(max(1.0, dist * g / math.sin(2 * ang)))
	rumbo += sim.rng.gauss(0, 1.5)
	dx, dy, _ = geo.direccion(rumbo, 0)
	vel = [dx * v0 * math.cos(ang), dy * v0 * math.cos(ang), v0 * math.sin(ang)]
	p = Proyectil(sim.nuevo_id(), arma, list(origen), vel, s.id, s.equipo)
	sim.proyectiles[p.id] = p
	sim.evento("mortero", para=s.id, quien=s.id, distancia=int(dist))


# ------------------------------------------------------------------ proyectiles
def _lanzar_proyectil(sim, s, origen, rumbo, cabeceo, d, arma, disp, vel_base, excluir) -> None:
	rumbo += sim.rng.gauss(0, disp * 0.5)
	cabeceo += sim.rng.gauss(0, disp * 0.5)
	vel = float(d.get("velocidad", 100))
	dx, dy, dz = geo.direccion(rumbo, cabeceo)
	if d.get("hereda_velocidad"):
		v = list(vel_base)
	else:
		v = [dx * vel + vel_base[0] * 0.2, dy * vel + vel_base[1] * 0.2, dz * vel + vel_base[2] * 0.2]
	p = Proyectil(sim.nuevo_id(), arma, list(origen), v, s.id, s.equipo, vehiculo=excluir)
	sim.proyectiles[p.id] = p
	if d.get("arquetipo") == "bomba":
		sim.evento("bomba_cae", pos=list(origen), proyectil=p.id, equipo=s.equipo)


# Lanzamiento de granadas (1.4.7, foro; FM 3-23.30 del Ejército de EE. UU.): de pie un soldado medio lanza 30-40 metros
# en arco, a unos 40 grados; de rodillas, algo menos, y tumbado, la mitad. Con un blanco elegido, la granada va hacia él
# (lo que hace el soldado de verdad: mira y lanza); sin blanco, cae delante, más cerca cuanto más bajas la mira.
ANGULO_LANZAMIENTO = 40.0
ALCANCE_POSTURA = {"pie": 1.0, "agachado": 0.8, "tumbado": 0.5}


def alcance_granada(d: dict, postura: str = "pie") -> float:
	"""Metros a los que llega una granada de mano según la postura de quien la lanza."""
	return float(d.get("alcance_lanzamiento", 30)) * ALCANCE_POSTURA.get(postura, 1.0)


def _velocidad_para(distancia: float, desnivel: float) -> float:
	"""Velocidad de salida para caer a «distancia» metros con el ángulo de lanzamiento (desnivel: destino menos mano)."""
	a = math.radians(ANGULO_LANZAMIENTO)
	den = 2 * math.cos(a) ** 2 * (distancia * math.tan(a) - desnivel)
	if den <= 0.05:
		return 6.0
	return math.sqrt(GRAVEDAD * distancia ** 2 / den)


def _lanzar_granada(sim, s, arma, d, destino=None) -> None:
	o = s.ojos
	maximo = alcance_granada(d, s.postura)
	if destino is not None:
		dist = math.hypot(destino[0] - o[0], destino[1] - o[1])
		rumbo = geo.rumbo_hacia(o[0], o[1], destino[0], destino[1]) if dist > 0.5 else s.rumbo
		dist = min(dist, maximo)
		# Nadie acierta exacto: en las prácticas del FM cuenta si estalla a menos de 5 m del blanco a 20-40 m.
		dist = max(2.0, dist + sim.rng.gauss(0, 0.05 * dist + 0.4))
		rumbo += sim.rng.gauss(0, 3.0)
		desnivel = float(destino[2]) - o[2] if math.hypot(destino[0] - o[0], destino[1] - o[1]) <= maximo else 0.0
	else:
		# Sin blanco: mirando al frente cae a unos tres cuartos del alcance; mirando arriba, más lejos; abajo, más cerca.
		dist = maximo * max(0.25, min(1.0, 0.75 + s.cabeceo / 40.0))
		rumbo = s.rumbo
		desnivel = sim.mapa.altura(o[0] + geo.direccion(rumbo)[0] * dist, o[1] + geo.direccion(rumbo)[1] * dist) - o[2]
	vel = _velocidad_para(dist, desnivel)
	dx, dy, dz = geo.direccion(rumbo, ANGULO_LANZAMIENTO)
	p = Proyectil(sim.nuevo_id(), arma, [o[0], o[1], o[2]], [dx * vel, dy * vel, dz * vel], s.id, s.equipo, mecha=float(d.get("mecha", 3.5)))
	sim.proyectiles[p.id] = p


def lanzar_granada_rapida(sim, s, destino=None) -> None:
	"""Lanzar una granada sin cambiar de arma (tecla propia); con destino, hacia ese punto (el blanco elegido)."""
	if s.vehiculo is not None:
		return
	for i, r in enumerate(s.ranuras):
		if datos.generico(r.arma) == "granada":
			if r.cargador <= 0 and r.reserva <= 0:
				sim.evento("sin_municion", para=s.id, arma=r.arma)
				return
			if sim.t < s.prox_disparo:
				return
			if r.cargador <= 0:
				r.reserva -= 1
				r.cargador = 1
			r.cargador -= 1
			if r.reserva > 0:
				r.reserva -= 1
				r.cargador = 1
			s.prox_disparo = sim.t + 1.0
			sim.evento("disparo", quien=s.id, arma=r.arma, pos=list(s.ojos), equipo=s.equipo, rumbo=round(s.rumbo, 1))
			_lanzar_granada(sim, s, r.arma, r.datos, destino)
			return
	sim.evento("aviso", para=s.id, texto="sin_granadas")


def _colocar_carga(sim, s, arma, d) -> None:
	"""Una carga explosiva a los pies, con su temporizador: hay que alejarse. Sirve para sabotear objetivos y vehículos."""
	dx, dy, _ = geo.direccion(s.rumbo)
	x, y = s.pos[0] + dx * 0.8, s.pos[1] + dy * 0.8
	z = sim.mapa.suelo(x, y, s.pos[2] + 0.5)[0] + 0.1
	p = Proyectil(sim.nuevo_id(), arma, [x, y, z], [0.0, 0.0, 0.0], s.id, s.equipo, mecha=float(d.get("mecha", 10.0)), parado=True)
	sim.proyectiles[p.id] = p
	sim.evento("carga_colocada", quien=s.id, para=s.id, pos=[x, y, z], segundos=p.mecha, equipo=s.equipo)


def cuchillada(sim, s, desde_ranura: bool = False) -> None:
	"""Cuchillo: golpe de frente, o eliminación silenciosa si el enemigo está de espaldas o no te ha visto."""
	if s.vehiculo is not None or not s.vivo:
		return
	if not desde_ranura:
		if sim.t < s.prox_disparo:
			return
		s.prox_disparo = sim.t + 0.7
	d = datos.arma("cuchillo")
	alcance = float(d.get("alcance", 2.2))
	mejor, md = None, 1e9
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == s.equipo or o.vehiculo is not None:
			continue
		dist = math.hypot(o.pos[0] - s.pos[0], o.pos[1] - s.pos[1])
		if dist > alcance or abs(o.pos[2] - s.pos[2]) > 1.6:
			continue
		rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1]))
		if abs(rel) > 60 or dist >= md:
			continue
		mejor, md = o, dist
	sim.evento("cuchillo", quien=s.id, pos=list(s.pos), acierto=mejor is not None)
	if mejor is None:
		return
	# ¿Por la espalda o sin que te haya visto? (sin línea de visión hacia ti o mirando hacia otro lado).
	hacia_mi = geo.rumbo_hacia(mejor.pos[0], mejor.pos[1], s.pos[0], s.pos[1])
	espalda = abs(geo.dif_angulo(mejor.rumbo, hacia_mi)) > 110
	desprevenido = espalda or not sim.detectado(mejor.equipo, s.id)
	daño = float(d.get("daño_sigilo", 200)) if desprevenido else float(d.get("daño", 55))
	if desprevenido:
		mejor.__dict__["silencioso"] = True
	sim.dañar_soldado(mejor, daño, s, "cuchillo", s.pos)
	if desprevenido and not mejor.vivo:
		s.puntos += 2
		sim.evento("eliminacion_silenciosa", para=s.id, quien=s.id, victima=mejor.id, pos=list(mejor.pos))


def _colocar_mina(sim, s, arma) -> None:
	mias = [k for k, m in sim.minas.items() if m.dueño == s.id]
	if len(mias) >= int(sim.opciones.get("max_minas", 6)):
		del sim.minas[mias[0]]
	dx, dy, _ = geo.direccion(s.rumbo)
	x, y = s.pos[0] + dx * 1.2, s.pos[1] + dy * 1.2
	m = Mina(sim.nuevo_id(), [x, y, sim.mapa.suelo(x, y, s.pos[2] + 0.5)[0]], s.equipo, s.id, arma, s.rumbo)
	sim.minas[m.id] = m
	sim.evento("mina_colocada", quien=s.id, para=s.id, pos=list(m.pos), equipo=s.equipo, arma=arma)


def _rodar_granada(sim, p, dt: float) -> None:
	"""La granada rueda por el suelo hasta pararse (rozamiento) o dar con algo; cuesta abajo rueda más."""
	vx, vy = p.rodar
	nx, ny = p.pos[0] + vx * dt, p.pos[1] + vy * dt
	z0 = sim.mapa.suelo(p.pos[0], p.pos[1], p.pos[2] + 0.5)[0]
	z1 = sim.mapa.suelo(nx, ny, p.pos[2] + 0.5)[0]
	if sim.mapa.rayo((p.pos[0], p.pos[1], p.pos[2] + 0.1), (nx, ny, z1 + 0.1), paso=0.5) is not None or z1 - z0 > 0.3:
		p.rodar = [0.0, 0.0]
		return
	pendiente = (z0 - z1) / max(0.01, math.hypot(nx - p.pos[0], ny - p.pos[1]))
	v = math.hypot(vx, vy)
	nueva = max(0.0, v - (4.0 - 6.0 * max(-0.5, min(0.5, pendiente))) * dt)
	f = nueva / v if v > 0 else 0.0
	p.rodar = [vx * f, vy * f]
	p.pos = [nx, ny, z1 + 0.1]


def paso_proyectiles(sim: "Simulacion", dt: float) -> None:
	for pid in list(sim.proyectiles):
		p = sim.proyectiles.get(pid)
		if p is None:
			continue
		d = datos.arma(p.arma)
		p.t += dt
		if d.get("modo") in ("lanzar", "carga"):
			p.mecha -= dt
			if not p.parado:
				prev = list(p.pos)
				p.vel[2] -= GRAVEDAD * dt
				p.pos = [p.pos[0] + p.vel[0] * dt, p.pos[1] + p.vel[1] * dt, p.pos[2] + p.vel[2] * dt]
				g = sim.mapa.rayo(prev, p.pos, paso=0.5)
				suelo, _ = sim.mapa.suelo(p.pos[0], p.pos[1], prev[2])
				if g is not None or p.pos[2] <= suelo:
					t = g[0] if g else 1.0
					choca = g is not None and p.pos[2] > suelo + 0.3          # contra una pared, no contra el suelo
					p.pos = [prev[0] + (p.pos[0] - prev[0]) * t * 0.9, prev[1] + (p.pos[1] - prev[1]) * t * 0.9, 0]
					p.pos[2] = sim.mapa.suelo(p.pos[0], p.pos[1], prev[2])[0] + 0.1
					p.parado = True
					# Al caer rueda un poco (FM: rueda en pendiente); contra una pared se queda al pie.
					p.__dict__["rodar"] = [0.0, 0.0] if choca or sim.mapa.es_agua(p.pos[0], p.pos[1]) else [p.vel[0] * 0.2, p.vel[1] * 0.2]
					p.vel = [0.0, 0.0, 0.0]
					sim.evento("granada_cae", pos=list(p.pos), agua=sim.mapa.es_agua(p.pos[0], p.pos[1]), quien=p.dueño)
					for o in sim.soldados.values():
						if o.vivo and distancia(o.pos, p.pos) < 11:
							sim.evento("granada_cerca", para=o.id, pos=list(p.pos), quien=p.dueño, radio=float(d.get("radio", 8)))
					if d.get("impacto"):
						p.mecha = 0.0                    # espoleta de percusión (SRCM 35): estalla al tocar el suelo
			elif p.__dict__.get("rodar") and (abs(p.rodar[0]) + abs(p.rodar[1])) > 0.05:
				_rodar_granada(sim, p, dt)
			if p.mecha <= 0:
				del sim.proyectiles[pid]
				explosion(sim, p.pos, float(d.get("radio", 8)), float(d.get("daño", 100)), float(d.get("daño_vehiculo", 80)),
						  sim.soldados.get(p.dueño), p.arma, arma_d=d)
			continue
		prev = list(p.pos)
		p.vel[2] -= GRAVEDAD * float(d.get("gravedad", 1.0)) * dt
		p.pos = [p.pos[0] + p.vel[0] * dt, p.pos[1] + p.vel[1] * dt, p.pos[2] + p.vel[2] * dt]
		punto = None
		directo = None
		g = sim.mapa.rayo(prev, p.pos, paso=2.0)
		if g is not None:
			t = g[0]
			punto = [prev[0] + (p.pos[0] - prev[0]) * t, prev[1] + (p.pos[1] - prev[1]) * t, prev[2] + (p.pos[2] - prev[2]) * t]
		seg = (p.pos[0] - prev[0], p.pos[1] - prev[1], p.pos[2] - prev[2])
		for v in sim.vehiculos.values():
			if v.destruido or v.id == p.vehiculo and p.t < 1.0:
				continue
			c = (v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.5)
			radio = float(v.datos.get("radio", 2))
			if v.tipo == "portaaviones":
				c = (v.pos[0], v.pos[1], v.pos[2] + 9)
				radio = 40
			t, dmin, _ = _rayo_esfera(prev, seg, c, radio)
			prox = float(d.get("proximidad", 0))
			if t is None and prox and v.categoria == "aire" and v.equipo != p.equipo and dmin < prox:
				t = 0.5
			if t is not None:
				punto = [prev[0] + seg[0] * t, prev[1] + seg[1] * t, prev[2] + seg[2] * t]
				directo = v
				break
		if directo is None:
			for o in sim.soldados.values():
				if not o.vivo or o.id == p.dueño:
					continue
				obj = objetivos_soldado(sim, o)
				if obj is None:
					continue
				t, _, _ = _rayo_esfera(prev, seg, obj[0], obj[1])
				if t is not None:
					punto = [prev[0] + seg[0] * t, prev[1] + seg[1] * t, prev[2] + seg[2] * t]
					break
		if punto is None and (p.t > 25 or not sim.mapa.dentro_mapa(p.pos[0], p.pos[1], -200) or p.pos[2] < -30):
			del sim.proyectiles[pid]
			continue
		if punto is not None and d.get("armado_min") and p.t * float(d.get("velocidad", 60)) < float(d["armado_min"]):
			# Granada de 40 mm del M79: se arma tras recorrer 14-27 metros; más cerca golpea pero no estalla.
			del sim.proyectiles[pid]
			sim.evento("sin_armar", pos=[round(v, 1) for v in punto], quien=p.dueño, para=p.dueño)
			if directo is None:
				for o in sim.soldados.values():
					if o.vivo and o.id != p.dueño and distancia(o.pecho, punto) < 0.8:
						sim.dañar_soldado(o, 35.0, sim.soldados.get(p.dueño), p.arma, prev)   # el golpe del proyectil
						break
			continue
		if punto is not None:
			del sim.proyectiles[pid]
			atacante = sim.soldados.get(p.dueño)
			if directo is not None:
				sim.dañar_vehiculo(directo, float(d.get("daño_vehiculo", 100)) * factor_blindaje(d, int(directo.datos.get("blindaje", 0))), atacante, p.arma, prev)
			explosion(sim, punto, float(d.get("radio", 5)), float(d.get("daño", 100)), float(d.get("daño_vehiculo", 100)) * (0.35 if directo else 1.0),
					  atacante, p.arma, arma_d=d, excluir_vehiculo=directo.id if directo else None)


def explosion(sim: "Simulacion", pos, radio: float, daño: float, daño_veh: float, atacante, arma: str, arma_d: dict | None = None,
			  sin_evento: bool = False, excluir_vehiculo=None) -> None:
	d = arma_d or datos.arma(arma)
	agua = sim.mapa.es_agua(pos[0], pos[1]) and pos[2] < 1.0
	if not sin_evento:
		sim.evento("explosion", pos=[round(v, 1) for v in pos], arma=arma, radio=radio, agua=agua)
	if sim.tuneles and radio >= 4:
		sim.derrumbar_tuneles(pos, radio, atacante)
	nap = d.get("napalm")
	if nap and not agua:
		# Napalm: la zona arde un buen rato y quema a quien entre o se quede (también dentro de trincheras y búnkeres).
		inc = {"pos": [round(v, 1) for v in pos], "radio": float(nap.get("radio", 22)), "hasta": sim.t + float(nap.get("duracion", 18)),
			   "dueño": atacante.id if atacante else None, "equipo": atacante.equipo if atacante else "", "arma": arma, "daño": float(nap.get("daño", 14))}
		sim.incendios.append(inc)
		sim.evento("incendio", pos=inc["pos"], radio=inc["radio"], duracion=float(nap.get("duracion", 18)), arma=arma)
	for o in list(sim.soldados.values()):
		if not o.vivo:
			continue
		dist = distancia(o.pecho if o.vehiculo is None else o.pos, pos)
		if dist < radio:
			if objetivos_soldado(sim, o) is None and o.vehiculo is not None:
				continue
			f = (1 - dist / radio) ** 0.8
			if not sim.mapa.vision((pos[0], pos[1], pos[2] + 0.5), o.pecho):
				f *= 0.3
			nido = sim.vehiculos.get(o.vehiculo) if o.vehiculo is not None else None
			if nido is not None and nido.categoria == "fijo" and nido.datos.get("parapeto", True):
				# El parapeto del nido para la metralla de fuera; si la granada cae dentro, el espacio cerrado la agrava.
				dentro = math.hypot(nido.pos[0] - pos[0], nido.pos[1] - pos[1]) <= float(nido.datos.get("radio", 2)) + 0.5
				f *= 1.3 if dentro else 0.25
			sim.dañar_soldado(o, daño * f, atacante, arma, pos)
		if o.vivo and dist < radio * 2.2 and o.vehiculo is None:
			o.escopetado_hasta = sim.t + 1.5
			sim.evento("aturdido", para=o.id, pos=list(pos))
	for v in list(sim.vehiculos.values()):
		if v.destruido or v.id == excluir_vehiculo:
			continue
		r = float(v.datos.get("radio", 2))
		dist = max(0.0, distancia(v.pos, pos) - r)
		if dist < radio:
			f = (1 - dist / radio)
			sim.dañar_vehiculo(v, daño_veh * f * factor_blindaje(d, int(v.datos.get("blindaje", 0))) * 0.8, atacante, arma, pos)
	for ob in sim.objetivos.values():
		if not ob.destruido and distancia(ob.pos, pos) < radio + ob.radio:
			_dañar_objetivo(sim, ob, daño_veh * (1 - distancia(ob.pos, pos) / (radio + ob.radio)), atacante)


def paso_incendios(sim: "Simulacion", dt: float) -> None:
	"""Cada medio segundo, el fuego de napalm quema a los que estén dentro (no a los que van en blindados cerrados)."""
	vivos = []
	for inc in sim.incendios:
		if inc["hasta"] <= sim.t:
			continue
		vivos.append(inc)
		dueño = sim.soldados.get(inc["dueño"]) if inc["dueño"] is not None else None
		for o in list(sim.soldados.values()):
			if not o.vivo:
				continue
			if o.vehiculo is not None and objetivos_soldado(sim, o) is None:
				continue
			dist = math.hypot(o.pos[0] - inc["pos"][0], o.pos[1] - inc["pos"][1])
			if dist < inc["radio"] and abs(o.pos[2] - inc["pos"][2]) < 6:
				sim.dañar_soldado(o, inc["daño"] * dt * 2 * (1 - 0.5 * dist / inc["radio"]), dueño, inc["arma"], inc["pos"])
				o.supresion = 1.0
		for v in sim.vehiculos.values():
			if not v.destruido and v.categoria == "tierra" and int(v.datos.get("blindaje", 0)) == 0 and \
					math.hypot(v.pos[0] - inc["pos"][0], v.pos[1] - inc["pos"][1]) < inc["radio"]:
				sim.dañar_vehiculo(v, inc["daño"] * dt * 3, dueño, inc["arma"], inc["pos"])
	sim.incendios = vivos


def _dañar_objetivo(sim, ob, cantidad, atacante) -> None:

	if ob.destruido or cantidad <= 0:
		return
	if atacante is not None and atacante.equipo == ob.equipo:
		return
	ob.vida -= cantidad
	sim.evento("objetivo_daño", objetivo=ob.id, vida=round(max(0, ob.vida)), pos=list(ob.pos))
	if ob.vida <= 0:
		ob.destruido = True
		sim.evento("objetivo_destruido", objetivo=ob.id, nombre=ob.nombre, pos=list(ob.pos), equipo=ob.equipo, diana=ob.tipo == "diana")
		if ob.tipo != "diana":
			explosion(sim, ob.pos, 12, 150, 200, atacante, "explosion_objetivo", sin_evento=False)
		if atacante is not None:
			atacante.puntos += 5


def paso_minas(sim: "Simulacion") -> None:
	if sim.ticks % 3:
		return
	for mid in list(sim.minas):
		m = sim.minas[mid]
		d = datos.arma(m.arma)
		if d.get("antipersona"):
			_mina_antipersona(sim, mid, m, d)
			continue
		for v in sim.vehiculos.values():
			if v.destruido or v.categoria != "tierra" or abs(v.pos[2] - m.pos[2]) > 2:
				continue
			if v.equipo == m.equipo and v.ocupantes():
				continue
			if math.hypot(v.pos[0] - m.pos[0], v.pos[1] - m.pos[1]) < float(v.datos.get("radio", 2)) + 0.6:
				del sim.minas[mid]
				d = d or datos.arma("mina")
				sim.dañar_vehiculo(v, float(d.get("daño_vehiculo", 500)) * factor_blindaje(d, int(v.datos.get("blindaje", 0))), sim.soldados.get(m.dueño), m.arma, m.pos)
				explosion(sim, m.pos, float(d.get("radio", 5)), float(d.get("daño", 150)), 0, sim.soldados.get(m.dueño), m.arma, excluir_vehiculo=v.id)
				break


def _mina_antipersona(sim, mid, m, d) -> None:
	"""Minas y trampas contra personas: la claymore salta cuando un enemigo entra en su abanico delantero y barre ese
	abanico; la trampa de estacas (punji) solo hiere, sin ruido, a quien la pisa."""
	direccional = bool(d.get("direccional"))
	activa = float(d.get("activacion", 1.2))
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == m.equipo or o.vehiculo is not None or abs(o.pos[2] - m.pos[2]) > 2:
			continue
		dist = math.hypot(o.pos[0] - m.pos[0], o.pos[1] - m.pos[1])
		if dist > activa:
			continue
		if direccional and abs(geo.dif_angulo(m.rumbo, geo.rumbo_hacia(m.pos[0], m.pos[1], o.pos[0], o.pos[1]))) > 35:
			continue
		del sim.minas[mid]
		dueño = sim.soldados.get(m.dueño)
		if direccional:
			sim.evento("explosion", pos=[round(v, 1) for v in m.pos], arma=m.arma, radio=float(d.get("radio", 25)), agua=False)
			for p in list(sim.soldados.values()):
				if not p.vivo or p.vehiculo is not None:
					continue
				dd = distancia(p.pecho, m.pos)
				if dd < float(d.get("radio", 25)) and abs(geo.dif_angulo(m.rumbo, geo.rumbo_hacia(m.pos[0], m.pos[1], p.pos[0], p.pos[1]))) < 32 \
						and sim.mapa.vision((m.pos[0], m.pos[1], m.pos[2] + 0.6), p.pecho):
					sim.dañar_soldado(p, float(d.get("daño", 150)) * (1 - dd / float(d.get("radio", 25))) ** 0.5, dueño, m.arma, m.pos)
		elif d.get("sin_explosion"):
			sim.evento("trampa", pos=[round(v, 1) for v in m.pos], arma=m.arma, para=o.id, quien=o.id)
			sim.dañar_soldado(o, float(d.get("daño", 60)), dueño, m.arma, m.pos)
			o.supresion = 1.0
		else:
			explosion(sim, m.pos, float(d.get("radio", 4)), float(d.get("daño", 120)), 20, dueño, m.arma)
		return



# ------------------------------------------------------------------ herramientas de clase
def _herramienta(sim: "Simulacion", s: Soldado, arma: str, d: dict) -> None:
	alcance = float(d.get("alcance", 3))
	pot = float(d.get("potencia", 10))
	if arma == "botiquin":
		from . import heridas
		obj = _aliado_delante(sim, s, alcance + 0.5, lambda o: o.incapacitado) \
			or _aliado_delante(sim, s, alcance, lambda o: (o.vida < 100 or o.sangrado > 0) and o.vehiculo is None)
		if obj is None and (s.vida < 100 or s.sangrado > 0):
			obj = s
		if obj is None:
			sim.evento("aviso", para=s.id, texto="nadie_herido")
			return
		levantado = obj.incapacitado
		heridas.curar(sim, obj)
		if levantado and obj is not s:
			s.puntos += 3
			sim.evento("experiencia", para=s.id, quien=s.id, motivo="reanimar", puntos=3)
		obj.vida = min(100.0, obj.vida + pot)

		if obj is not s:
			s.puntos += 1 if obj.vida < 100 else 2
		sim.evento("curar", quien=s.id, objetivo=obj.id, vida=round(obj.vida), pos=list(obj.pos))
	elif arma == "abastecimiento":
		obj = _aliado_delante(sim, s, alcance, lambda o: _le_falta_municion(o) and o.vehiculo is None)
		if obj is None and _le_falta_municion(s):
			obj = s
		if obj is None:
			sim.evento("aviso", para=s.id, texto="nadie_sin_municion")
			return
		for r in obj.ranuras:
			r.reponer()
		if obj is not s:
			s.puntos += 1
		if obj is s:
			sim.evento("reabastecido", para=s.id, quien=s.id, pos=list(s.pos), donde="propia", lleno=all(r.llena for r in s.ranuras))
		else:
			sim.evento("municion", quien=s.id, objetivo=obj.id, pos=list(obj.pos))
	elif arma == "reparacion":
		mejor, md = None, 1e9
		for v in sim.vehiculos.values():
			if v.destruido or v.vida >= v.vida_max:
				continue
			dd = distancia(v.pos, s.pos) - float(v.datos.get("radio", 2))
			if dd < alcance and dd < md:
				mejor, md = v, dd
		if mejor is None:
			sim.evento("aviso", para=s.id, texto="nada_que_reparar")
			return
		mejor.vida = min(mejor.vida_max, mejor.vida + pot)
		if mejor.vida > mejor.vida_max * 0.3:
			mejor.en_llamas = False
		if mejor.equipo == s.equipo or not mejor.equipo:
			s.puntos += 1
		sim.evento("reparar", quien=s.id, vehiculo=mejor.id, vida=round(mejor.vida), vida_max=mejor.vida_max, pos=list(mejor.pos))


def _le_falta_municion(o: Soldado) -> bool:
	return any(not r.llena for r in o.ranuras)


def _aliado_delante(sim, s, alcance, condicion):
	mejor, md = None, 1e9
	for o in sim.soldados.values():
		if o is s or not o.vivo or o.equipo != s.equipo or not condicion(o):
			continue
		d = distancia(o.pos, s.pos)
		if d <= alcance and d < md:
			mejor, md = o, d
	return mejor


def marcar_enemigos(sim: "Simulacion", s: Soldado, cono: float, alcance: float, como: str) -> int:
	"""Marca para todo el equipo a los enemigos a la vista en el cono de la mirada (prismáticos o aviso por radio)."""
	marcados = []
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == s.equipo:
			continue
		d = distancia(s.ojos, o.pecho)
		if d > alcance:
			continue
		rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1]))
		if abs(rel) > cono:
			continue
		if sim.visible_para(s, o) or (o.vehiculo is not None and sim.mapa.vision(s.ojos, (o.pos[0], o.pos[1], o.pos[2] + 2))):
			o.marcado_hasta = sim.t + (20.0 if como == "prismaticos" else 10.0)
			marcados.append(o)
	if marcados:
		s.puntos += 1
		tipos = []
		for o in marcados:
			if o.vehiculo is not None and o.vehiculo in sim.vehiculos:
				tipos.append(sim.vehiculos[o.vehiculo].tipo)
			else:
				tipos.append("infanteria")
		sim.evento("marcado", quien=s.id, equipo=s.equipo, cantidad=len(marcados), tipos=tipos,
				   pos=[round(v, 1) for v in marcados[0].pos], como=como)
	elif como == "prismaticos":
		sim.evento("aviso", para=s.id, texto="nada_a_la_vista")
	return len(marcados)
