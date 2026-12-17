"""Movimiento de los vehículos: terrestres de ruedas y de cadenas, barcos, aviones y emplazamientos fijos.

Física de juego, coherente y aprendible de oído, no un simulador: los aviones vuelan de verdad (sustentación por
velocidad, pérdida, alabeo que hace girar, despegue y aterrizaje con condiciones), los barcos solo van por agua con
su calado y la lancha puede varar en la playa, y los terrestres respetan pendientes, agua, edificios y obstáculos.

Física realista de los vehículos de tierra (1.4.8), siempre «segura para el oído» (nunca vuelcan ni trompean):
- Masa real («masa» en kg en vehiculos.json; si falta, una según el blindaje, MASA_POR_BLINDAJE).
- La pendiente pesa: cuesta arriba se acelera menos y cuesta abajo se embala (G·sen(pendiente), atenuado), pero con el
  acelerador pisado nunca se cala del todo: avanza al paso con la reductora (ARRASTRE_MINIMO).
- Agarre por superficie y por el barro del tiempo (AGARRE): en barro, nieve o arena se acelera y se frena peor (más
  distancia de frenado) y, deprisa y girando, se derrapa un poco (unos grados, se corrige solo: «vehiculo_derrape»).
  Las cadenas agarran mucho más que las ruedas fuera del camino.
- Choques entre vehículos con conservación del momento (restitución 0,2): el pesado empuja al ligero en vez de pararse
  los dos en seco; daño repartido según las masas. «vehiculo_choque» lleva masa, masa_otro, fuerza e impulso.
- Empujones (de un choque o de una onda expansiva) que se frenan por rozamiento y nunca meten al vehículo en una pared.
- Baches y cráteres a velocidad: «vehiculo_bache» (fuerza 0..1) para el sonido de la suspensión.
- Averías de blindaje.py: orugas o ruedas rotas (inmovilizado), motor tocado (menos velocidad), torreta tocada (gira
  más despacio).
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ..mundo import geometria as geo
from ..mundo.mapa import NIVEL_MAR
from . import blindaje, clima, datos, pistas, submarinos
from .entidades import Entrada, Vehiculo, distancia

if TYPE_CHECKING:
	from .simulacion import Simulacion

G = 9.81
VEL_TORRETA = {"tanque": 40, "jeep": 140, "blindado": 120, "destructor": 30, "lancha": 120, "antiaereo": 90, "artilleria": 25,
			   "ametralladora_fija": 120, "bombardero": 90, "caza": 0}
LIMITES_ELEVACION = {"canon": (-8, 22), "ametralladora": (-15, 50), "antiaereo": (-5, 85), "artilleria": (3, 65), "bomba": (-90, 0)}
# Lo que un vehículo de cadenas tumba al pasar por encima (1.4.7: también abetos y bambú, que antes lo paraban en seco).
APLASTA_ORUGA = ("arbol", "abeto", "bambu", "palmera", "sacos", "alambrada")
# 1.4.8: física realista de los vehículos de tierra.
MASA_POR_BLINDAJE = {0: 2000.0, 1: 9000.0, 2: 30000.0, 3: 50000.0}
INFINITA = 1e9
# Agarre (0..1) por superficie del suelo (códigos de mapa.SUPERFICIES): lo que se puede acelerar, frenar y girar.
AGARRE = {0: 0.75, 1: 0.7, 2: 0.45, 3: 0.8, 4: 0.85, 5: 1.0, 6: 0.3, 7: 0.85, 8: 0.85, 9: 1.0, 10: 0.4, 11: 0.35, 12: 0.6, 13: 0.5}
BLANDO = (0, 1, 2, 4, 10, 11, 13)
PENDIENTE_REAL = 0.55        # fracción de G·sen(pendiente) que se aplica (aprendible de oído, sin calarse)
RESTITUCION_CHOQUE = 0.2
FRENO_EMPUJE = 5.0           # m/s² con los que se frena un vehículo empujado (rozamiento de las ruedas o cadenas)
DERRAPE_MAX = 8.0            # grados como mucho entre hacia dónde mira y hacia dónde va


def masa(v) -> float:
	"""Masa en kg. Los barcos, aviones y emplazamientos fijos cuentan como inamovibles en los choques de tierra."""
	if v.categoria != "tierra" or v.tipo == "portaaviones":
		return INFINITA
	m = v.datos.get("masa")
	if isinstance(m, (int, float)) and m > 0:
		return float(m)
	return MASA_POR_BLINDAJE.get(int(v.datos.get("blindaje", 0) or 0), 9000.0)


def agarre(sim, v, sup: int) -> float:
	"""Agarre del vehículo en esa superficie con el barro del tiempo; las cadenas pierden mucho menos fuera del camino."""
	a = AGARRE.get(sup, 0.75)
	fr = getattr(sim, "frente", None)
	barro = float(getattr(getattr(fr, "clima", None), "barro", 0.0) or 0.0) if fr is not None else 0.0
	if sup in BLANDO and barro > 0:
		a *= 1.0 - 0.4 * barro
	if v.datos.get("locomocion") == "oruga":
		a = a + (1.0 - a) * 0.6
	return max(0.3, min(1.0, a))


def apuntar(sim: "Simulacion", v: Vehiculo, s, e: Entrada, dt: float) -> None:
	"""Mueve la torreta del asiento con las flechas (giro_delta y cabeceo_delta), con su velocidad máxima."""
	ads = v.datos.get("asientos", [])
	if s.asiento >= len(ads):
		return
	ad = ads[s.asiento]
	a = v.asientos[s.asiento]
	if not ad.get("torreta"):
		a.rumbo, a.cabeceo = v.rumbo, v.cabeceo
		return
	limite = VEL_TORRETA.get(v.tipo, VEL_TORRETA.get(datos.tipo_base(v.tipo), 60)) * max(dt, 1 / 30) * 1.5 * blindaje.factor_torreta(v)
	a.rumbo = geo.norm_rumbo(a.rumbo + geo.limitar(e.giro_delta, -limite, limite))
	r = a.ranura
	arq = r.datos.get("arquetipo", "ametralladora") if r else "ametralladora"
	lo, hi = LIMITES_ELEVACION.get(arq, (-15, 50))
	a.cabeceo = geo.limitar(a.cabeceo + geo.limitar(e.cabeceo_delta, -limite, limite), lo, hi)


def _conductor(sim, v: Vehiculo):
	if not v.asientos:
		return None
	sid = v.asientos[0].ocupante
	return sim.soldados.get(sid) if sid is not None else None


def paso(sim: "Simulacion", v: Vehiculo, dt: float) -> None:
	if v.destruido:
		_reaparecer_si_toca(sim, v)
		return
	cat = v.categoria
	if cat == "fijo":
		if v.tipo == "portaaviones" and v.vida <= 0:
			sim.destruir_vehiculo(v)
		return
	ocupado = bool(v.ocupantes())
	if not ocupado:
		lejos = math.hypot(v.pos[0] - v.origen["pos"][0], v.pos[1] - v.origen["pos"][1]) > 40
		v.t_abandonado = v.t_abandonado + dt if lejos else 0.0
		if v.t_abandonado > 150 or (cat == "aire" and not v.en_suelo):
			if cat == "aire" and not v.en_suelo:
				(_paso_helicoptero if v.datos.get("locomocion") == "helicoptero" else _paso_aire)(sim, v, Entrada(), dt)   # sin piloto, cae
				return
			sim.evento("vehiculo_recogido", vehiculo=v.id, pos=list(v.pos))
			_reiniciar(sim, v)
			return
	c = _conductor(sim, v)
	e = c.entrada if c is not None else Entrada()
	if v.en_llamas and sim.ticks % 30 == 0:
		v.vida -= v.vida_max * 0.015
		if v.vida <= 0:
			sim.destruir_vehiculo(v, sim.soldados.get(v.ultimo_atacante) if v.ultimo_atacante else None)
			return
	if cat == "tierra":
		blindaje.paso(sim, v)
		_paso_tierra(sim, v, e, dt)
	elif cat == "agua":
		_paso_agua(sim, v, e, dt)
	elif cat == "aire" and v.datos.get("locomocion") == "helicoptero":
		_paso_helicoptero(sim, v, e, dt)
	elif cat == "aire":
		_paso_aire(sim, v, e, dt)


def _volante(v: Vehiculo, e: Entrada) -> float:
	ads = v.datos.get("asientos", [{}])
	if ads and ads[0].get("torreta"):
		return e.lateral
	return e.lateral if abs(e.lateral) > 0.05 else e.giro


def _acelerar(v: Vehiculo, objetivo: float, acel: float, dt: float) -> None:
	if objetivo > v.velocidad:
		v.velocidad = min(objetivo, v.velocidad + acel * (2.0 if v.velocidad < 0 else 1.0) * dt)
	else:
		v.velocidad = max(objetivo, v.velocidad - acel * (2.0 if v.velocidad > 0 else 1.0) * dt)


def _choque(sim, v: Vehiculo, fuerza: float, contra: str) -> None:
	if fuerza > 6:
		sim.evento("vehiculo_choque", vehiculo=v.id, pos=list(v.pos), fuerza=round(fuerza, 1), contra=contra, masa=round(masa(v)) if v.categoria == "tierra" else None)
		sim.dañar_vehiculo(v, (fuerza - 5) * 9, None, "choque")
	elif fuerza > 1.5:
		sim.evento("vehiculo_roce", vehiculo=v.id, pos=list(v.pos), contra=contra)
	v.velocidad = 0.0


def _otro_vehiculo(sim, v: Vehiculo, x: float, y: float):
	r = float(v.datos.get("radio", 2))
	for o in sim.vehiculos.values():
		if o is v or o.destruido or o.categoria == "aire" and not o.en_suelo:
			continue
		ro = float(o.datos.get("radio", 2))
		if o.tipo == "portaaviones":
			if v.categoria == "agua" and abs(x - o.pos[0]) < 15 + r and abs(y - o.pos[1]) < 100 + r:
				return o
			continue
		if abs(o.pos[2] - v.pos[2]) < 4 and math.hypot(o.pos[0] - x, o.pos[1] - y) < (r + ro) * 0.75:
			return o
	return None


def _atropellos(sim, v: Vehiculo) -> None:
	if abs(v.velocidad) < 2.5:
		return
	r = float(v.datos.get("radio", 2))
	ocupantes = set(v.ocupantes())
	c = _conductor(sim, v)
	for s in list(sim.soldados.values()):
		if not s.vivo or s.id in ocupantes or s.vehiculo is not None:
			continue
		if abs(s.pos[2] - v.pos[2]) < 2 and math.hypot(s.pos[0] - v.pos[0], s.pos[1] - v.pos[1]) < r * 0.8:
			sim.dañar_soldado(s, 110 * min(1.0, abs(v.velocidad) / 8), c, "atropello", v.pos)


def _libre_para(sim, v: Vehiculo, nx: float, ny: float) -> bool:
	"""¿Puede estar el vehículo en (nx, ny)? Sin paredes, obstáculos, otros vehículos, agua honda ni salirse del mapa."""
	m = sim.mapa
	if not m.dentro_mapa(nx, ny, 6):
		return False
	if m.profundidad(nx, ny) > 1.0 and m.plataforma_en(nx, ny, v.pos[2]) is None:
		return False
	if m.cruza_pared(v.pos[0], v.pos[1], nx, ny, v.pos[2] + 1) or m.edificio_en(nx, ny):
		return False
	if m.choque_obstaculo(nx, ny, v.pos[2], float(v.datos.get("radio", 2)) * 0.6) is not None:
		return False
	suelo = m.suelo(nx, ny, v.pos[2] + 1.5)[0]
	if suelo - v.pos[2] > 0.8:
		return False
	o = _otro_vehiculo(sim, v, nx, ny)
	# Contra otro vehículo solo se para si se le acerca (si el empujón lo aleja del que empuja, puede seguir).
	return o is None or math.hypot(o.pos[0] - nx, o.pos[1] - ny) > math.hypot(o.pos[0] - v.pos[0], o.pos[1] - v.pos[1])


def _empuje(sim, v: Vehiculo, dt: float) -> None:
	"""Un vehículo empujado (por un choque o una onda expansiva) se desliza y se frena; lo que no le deja pasar lo para."""
	emp = v.__dict__.get("empuje")
	if not emp:
		return
	vel = math.hypot(emp[0], emp[1])
	if vel < 0.1:
		v.__dict__.pop("empuje", None)
		return
	nx, ny = v.pos[0] + emp[0] * dt, v.pos[1] + emp[1] * dt
	if _libre_para(sim, v, nx, ny):
		v.pos = [nx, ny, sim.mapa.suelo(nx, ny, v.pos[2] + 1.5)[0]]
		nueva = max(0.0, vel - FRENO_EMPUJE * dt)
		f = nueva / vel
		v.__dict__["empuje"] = [emp[0] * f, emp[1] * f]
	else:
		v.__dict__.pop("empuje", None)
		v.__dict__["t_bloqueado"] = sim.t                  # contra algo: en un choque, cuenta como inamovible


def _choque_vehiculos(sim, v: Vehiculo, o: Vehiculo) -> None:
	"""Choque con conservación del momento a lo largo de la marcha de v (restitución 0,2): el pesado empuja al ligero y
	el ligero rebota. El daño se reparte según las masas (el ligero se lleva casi todo)."""
	m1 = masa(v)
	m2 = masa(o)
	if sim.t - o.__dict__.get("t_bloqueado", -9.0) < 0.5:
		m2 = INFINITA                                      # atrapado contra una pared: no se puede mover
	dx, dy, _ = geo.direccion(v.rumbo)
	v1 = v.velocidad
	ox, oy, _ = geo.direccion(o.rumbo)
	emp = o.__dict__.get("empuje") or (0.0, 0.0)
	ovx, ovy = ox * o.velocidad + emp[0], oy * o.velocidad + emp[1]
	u2 = ovx * dx + ovy * dy if o.categoria == "tierra" else 0.0
	rel = (v1 - u2) if v1 >= 0 else (u2 - v1)
	if rel <= 0.05:
		v.velocidad = u2 if abs(u2) < abs(v1) else v1 * 0.5   # no se acercan: va detrás, a su paso
		return
	e = RESTITUCION_CHOQUE
	if m2 >= INFINITA:
		v1n = u2 - e * (v1 - u2)
		u2n = u2
	else:
		v1n = (m1 * v1 + m2 * u2 + m2 * e * (u2 - v1)) / (m1 + m2)
		u2n = (m1 * v1 + m2 * u2 + m1 * e * (v1 - u2)) / (m1 + m2)
	atras = float(v.datos.get("marcha_atras", 4))
	v.velocidad = max(-atras, min(float(v.datos.get("velocidad_max", 10)), v1n))
	if m2 < INFINITA and abs(u2n - u2) > 0.01:
		du = u2n - u2
		# Lo que cae a lo largo de su marcha cambia su velocidad; lo de través, como empujón que se frena solo.
		a_lo_largo = du * (ox * dx + oy * dy)
		o.velocidad += a_lo_largo
		px, py = dx * du - ox * a_lo_largo, dy * du - oy * a_lo_largo
		e0 = o.__dict__.get("empuje") or [0.0, 0.0]
		o.__dict__["empuje"] = [e0[0] + px, e0[1] + py]
	# Eventos y daño, una vez por pareja cada medio segundo (empujar despacio no repite el golpe en cada paso).
	ultimo = v.__dict__.setdefault("t_choques", {})
	if sim.t - ultimo.get(o.id, -9.0) < 0.5:
		return
	ultimo[o.id] = sim.t
	fuerza = rel
	m2r = None if m2 >= INFINITA else round(m2)
	if fuerza > 6:
		sim.evento("vehiculo_choque", vehiculo=v.id, otro=o.id, pos=[round(c, 2) for c in v.pos], fuerza=round(fuerza, 1), contra="vehiculo",
				   masa=round(m1), masa_otro=m2r, impulso=round(m1 * abs(v.velocidad - v1)))
		base = (fuerza - 5) * 9
		if m2 >= INFINITA:
			sim.dañar_vehiculo(v, base, None, "choque")
			sim.dañar_vehiculo(o, base, None, "choque")
		else:
			sim.dañar_vehiculo(v, base * 2 * m2 / (m1 + m2), None, "choque")
			sim.dañar_vehiculo(o, base * 2 * m1 / (m1 + m2), None, "choque")
	elif fuerza > 1.5:
		sim.evento("vehiculo_roce", vehiculo=v.id, otro=o.id, pos=[round(c, 2) for c in v.pos], contra="vehiculo", masa=round(m1), masa_otro=m2r)


def _paso_tierra(sim, v: Vehiculo, e: Entrada, dt: float) -> None:
	d = v.datos
	m = sim.mapa
	_empuje(sim, v, dt)
	vmax = float(d.get("velocidad_max", 10)) * blindaje.factor_velocidad(v)
	atras = float(d.get("marcha_atras", 4)) * min(1.0, blindaje.factor_velocidad(v) * 2)
	acel = float(d.get("aceleracion", 3))
	sup = m.superficie_terreno(v.pos[0], v.pos[1])
	agarre_ = agarre(sim, v, sup)
	objetivo = e.adelante * (vmax if e.adelante >= 0 else atras)
	_acelerar(v, objetivo, acel * agarre_, dt)               # en barro, nieve o arena se acelera y se frena peor
	# Pendiente a lo largo de la marcha: cuesta arriba frena, cuesta abajo embala (G·sen, atenuado).
	dx, dy, _ = geo.direccion(v.rumbo)
	pend = (m.altura(v.pos[0] + dx * 2, v.pos[1] + dy * 2) - m.altura(v.pos[0] - dx * 2, v.pos[1] - dy * 2)) / 4.0
	seno = pend / math.sqrt(1.0 + pend * pend)
	if abs(v.velocidad) > 0.05 or objetivo != 0.0:
		antes = v.velocidad
		v.velocidad -= G * seno * PENDIENTE_REAL * dt
		# Con el acelerador pisado la cuesta no lo cala: como mucho lo deja al paso con la reductora.
		arrastre = min(abs(objetivo), 0.8 + 0.35 * acel)
		if objetivo > 0 and v.velocidad < antes:
			v.velocidad = max(v.velocidad, min(antes, arrastre))
		elif objetivo < 0 and v.velocidad > antes:
			v.velocidad = min(v.velocidad, max(antes, -arrastre))
		v.velocidad = max(-atras * 1.2, min(v.velocidad, max(vmax, 0.0) * 1.15))
		if vmax <= 0.0 and atras <= 0.0:
			v.velocidad = 0.0
	oruga = d.get("locomocion") == "oruga"
	giro = float(d.get("giro", 40))
	factor = min(1.0, abs(v.velocidad) / 4.0) + (0.5 if oruga else 0.0)
	sentido = -1 if v.velocidad < -0.2 else 1
	if blindaje.factor_velocidad(v) <= 0.0:
		factor = 0.0                                         # orugas o ruedas rotas: tampoco gira
	giro_paso = _volante(v, e) * giro * min(1.0, factor) * sentido * dt
	v.rumbo = geo.norm_rumbo(v.rumbo + giro_paso)
	# Derrape suave: con poco agarre, deprisa y girando, la marcha se queda unos grados detrás del morro y se corrige sola.
	deriva = float(v.__dict__.get("deriva", 0.0))
	quiere = 0.0
	if abs(v.velocidad) > 6 and agarre_ < 0.8 and dt > 0:
		quiere = max(-DERRAPE_MAX, min(DERRAPE_MAX, (giro_paso / dt) * abs(v.velocidad) * (1.0 - agarre_) * 0.02))
	deriva += (quiere - deriva) * min(1.0, 4.0 * agarre_ * dt)
	v.__dict__["deriva"] = deriva
	if abs(deriva) > 4 and sim.t - v.__dict__.get("t_derrape", -9.0) > 1.5:
		v.__dict__["t_derrape"] = sim.t
		sim.evento("vehiculo_derrape", vehiculo=v.id, pos=[round(c, 2) for c in v.pos], fuerza=round(min(1.0, abs(deriva) / DERRAPE_MAX), 2),
				   superficie=sup)
	if abs(v.velocidad) < 0.01:
		v.pos[2] = m.suelo(v.pos[0], v.pos[1], v.pos[2] + 1)[0]
		v.__dict__.pop("pend_antes", None)
		return
	dx, dy, _ = geo.direccion(v.rumbo - deriva)
	nx, ny = v.pos[0] + dx * v.velocidad * dt, v.pos[1] + dy * v.velocidad * dt
	if not m.dentro_mapa(nx, ny, 6):
		_choque(sim, v, abs(v.velocidad), "limite")
		sim.evento("aviso", para=_conductor(sim, v).id if _conductor(sim, v) else None, texto="limite_mapa")
		return
	r = float(d.get("radio", 2))
	if m.profundidad(nx, ny) > 1.0 and m.plataforma_en(nx, ny, v.pos[2]) is None:
		_choque(sim, v, 0, "agua")
		c = _conductor(sim, v)
		if c is not None:
			sim.evento("aviso", para=c.id, texto="agua_profunda")
		return
	suelo, _ = m.suelo(nx, ny, v.pos[2] + 1.5)
	avance = math.hypot(nx - v.pos[0], ny - v.pos[1])
	if avance > 0 and (suelo - v.pos[2]) / avance > math.tan(math.radians(float(d.get("pendiente_max", 30)))):
		c = _conductor(sim, v)
		if c is not None and sim.ticks % 20 == 0:
			sim.evento("aviso", para=c.id, texto="pendiente")
		v.velocidad = 0.0
		return
	ed = m.cruza_pared(v.pos[0], v.pos[1], nx, ny, v.pos[2] + 1) or m.edificio_en(nx, ny)
	if ed is not None:
		_choque(sim, v, abs(v.velocidad), "edificio")
		return
	ob = m.choque_obstaculo(nx, ny, v.pos[2], r * 0.6)
	if ob is not None:
		if oruga and ob.tipo in APLASTA_ORUGA or ob.tipo in ("sacos", "alambrada") and abs(v.velocidad) > 4:
			m.obstaculos.remove(ob)
			m.indexar()
			sim.evento("aplastar", vehiculo=v.id, pos=[ob.x, ob.y, ob.z], que=ob.tipo)
		else:
			_choque(sim, v, abs(v.velocidad), ob.tipo)
			return
	otro = _otro_vehiculo(sim, v, nx, ny)
	if otro is not None:
		_choque_vehiculos(sim, v, otro)
		return
	pend_ahora = (suelo - v.pos[2]) / max(avance, 1e-3)
	v.cabeceo = math.degrees(math.atan2(suelo - v.pos[2], max(avance, 1e-3))) if avance > 0.05 else v.cabeceo
	# Baches: un cambio brusco de pendiente a velocidad (cráteres, zanjas, el borde de un camino) hace trabajar la
	# suspensión. Se avisa como mucho cada medio segundo.
	antes = v.__dict__.get("pend_antes")
	v.__dict__["pend_antes"] = pend_ahora
	if antes is not None and abs(v.velocidad) > 5 and avance > 0.05:
		golpe = abs(pend_ahora - antes)
		if golpe > 0.12 and sim.t - v.__dict__.get("t_bache", -9.0) > 0.5:
			v.__dict__["t_bache"] = sim.t
			sim.evento("vehiculo_bache", vehiculo=v.id, pos=[round(nx, 2), round(ny, 2), round(suelo, 2)],
					   fuerza=round(min(1.0, golpe * abs(v.velocidad) / 6.0), 2), superficie=sup)
	v.pos = [nx, ny, suelo]
	_atropellos(sim, v)


def _paso_agua(sim, v: Vehiculo, e: Entrada, dt: float) -> None:
	d = v.datos
	m = sim.mapa
	vmax = float(d.get("velocidad_max", 10))
	sub = submarinos.es_submarino(v)
	if sub:
		vmax = submarinos.paso_profundidad(sim, v, e, dt, _conductor(sim, v))     # 1.4.11: sube y baja
	atras = float(d.get("marcha_atras", 3))
	acel = float(d.get("aceleracion", 2))
	calado = float(d.get("calado", 1))
	objetivo = e.adelante * (vmax if e.adelante >= 0 else atras)
	if v.varado and objetivo > 0:
		objetivo = 0.0
	_acelerar(v, objetivo, acel, dt)
	giro = float(d.get("giro", 20))
	v.rumbo = geo.norm_rumbo(v.rumbo + _volante(v, e) * giro * min(1.0, abs(v.velocidad) / 3 + 0.15) * (-1 if v.velocidad < 0 else 1) * dt)
	if not sub:
		v.pos[2] = NIVEL_MAR + 0.15 * math.sin(sim.t * 1.3 + v.id)
	if abs(v.velocidad) < 0.01:
		return
	dx, dy, _ = geo.direccion(v.rumbo)
	nx, ny = v.pos[0] + dx * v.velocidad * dt, v.pos[1] + dy * v.velocidad * dt
	if not m.dentro_mapa(nx, ny, 10):
		_choque(sim, v, abs(v.velocidad), "limite")
		return
	r = float(d.get("radio", 4))
	ax, ay = nx + dx * r * 0.8 * (1 if v.velocidad > 0 else -1), ny + dy * r * 0.8 * (1 if v.velocidad > 0 else -1)
	prof = m.profundidad(ax, ay)
	if m.plataforma_en(ax, ay, 1.0) is not None:
		_choque(sim, v, abs(v.velocidad), "muelle")
		return
	if sub:
		calado = max(calado, submarinos.profundidad(v) + submarinos.MARGEN_FONDO)   # sumergido necesita más fondo
	if prof < calado:
		if d.get("varar") and v.velocidad > 0 and m.altura(ax, ay) > -1.6:
			# Solo se vara en una orilla de verdad; en un bajío en mitad del mar, el barco simplemente se para.
			v.varado = True
			v.velocidad = 0.0
			sim.evento("varado", vehiculo=v.id, pos=list(v.pos), lugar=m.nombre_lugar(ax, ay))
		else:
			_choque(sim, v, abs(v.velocidad), "fondo")
			c = _conductor(sim, v)
			if c is not None:
				sim.evento("aviso", para=c.id, texto="poco_fondo")
		return
	if v.varado and v.velocidad < 0:
		v.varado = False
	otro = _otro_vehiculo(sim, v, nx, ny)
	if otro is not None:
		_choque(sim, v, abs(v.velocidad), "barco")
		return
	v.pos[0], v.pos[1] = nx, ny
	_atropellos(sim, v)


def _paso_aire(sim, v: Vehiculo, e: Entrada, dt: float) -> None:
	d = v.datos
	m = sim.mapa
	vmax = float(d.get("velocidad_max", 120))
	vmin = float(d.get("velocidad_min", 38))
	despegue = float(d.get("despegue", 42))
	acel = float(d.get("aceleracion", 12))
	c = _conductor(sim, v)
	piloto = c is not None
	if piloto:
		v.acelerador = geo.limitar(v.acelerador + e.adelante * 0.6 * dt, 0.0, 1.0)
	k = acel / (vmax * vmax)
	if v.en_suelo:
		freno = 13.0 if (e.adelante < 0 and v.acelerador <= 0.01) else 0.6
		if freno > 1 and v.__dict__.get("t_aterrizaje", -99) > sim.t - 6:
			cub = m.plataforma_en(v.pos[0], v.pos[1], v.pos[2] + 1)
			if cub is not None and cub.superficie == 8:
				freno = 28.0                             # 1.4.11: los cables de frenado del portaaviones (cubierta corta)
		a = v.acelerador * acel - (freno if v.velocidad > 0 else 0) - k * v.velocidad ** 2
		v.velocidad = max(0.0, v.velocidad + a * dt)
		pistas.limitar_rodaje(sim, v)                  # 1.4.10: entre cráteres no se coge velocidad de despegue
		if v.velocidad < 25:
			v.rumbo = geo.norm_rumbo(v.rumbo + (e.lateral or e.giro) * 35 * dt)
		dx, dy, _ = geo.direccion(v.rumbo)
		nx, ny = v.pos[0] + dx * v.velocidad * dt, v.pos[1] + dy * v.velocidad * dt
		if not m.dentro_mapa(nx, ny, 5):
			_choque(sim, v, v.velocidad, "limite")
			return
		suelo, _ = m.suelo(nx, ny, v.pos[2] + 0.5)
		ed = m.edificio_en(nx, ny)
		ob = m.choque_obstaculo(nx, ny, suelo, float(d.get("radio", 5)) * 0.4)
		if ed is not None or ob is not None or _otro_vehiculo(sim, v, nx, ny) is not None:
			if v.velocidad > 12:
				sim.evento("vehiculo_choque", vehiculo=v.id, pos=list(v.pos), fuerza=v.velocidad, contra="suelo")
				sim.destruir_vehiculo(v, None)
			else:
				_choque(sim, v, v.velocidad, "obstaculo")
			return
		if m.es_agua(nx, ny) and m.plataforma_en(nx, ny, v.pos[2]) is None and v.pos[2] - suelo < 3:
			if v.velocidad > 5:
				sim.evento("vehiculo_choque", vehiculo=v.id, pos=list(v.pos), fuerza=v.velocidad, contra="agua")
				sim.destruir_vehiculo(v, None)
			else:
				v.velocidad = 0.0
			return
		cae = v.pos[2] - suelo > 2.0                     # se ha acabado la cubierta o la pista sobre un barranco
		v.pos = [nx, ny, v.pos[2] if cae else suelo]
		if piloto and v.velocidad >= despegue and e.cabeceo > 0.2 or cae:
			v.en_suelo = False
			v.cabeceo = 6.0 if not cae else 0.0
			v.alabeo = 0.0
			v.__dict__["t_despegue"] = sim.t
			sim.evento("despegue", vehiculo=v.id, pos=list(v.pos), sin_velocidad=v.velocidad < vmin)
		return
	# En vuelo.
	eff = geo.limitar(v.velocidad / max(vmin, 1), 0.25, 1.2)
	giro_max = float(d.get("giro", 50))
	if piloto:
		v.alabeo = geo.limitar(v.alabeo + e.giro * 90 * eff * dt, -80, 80)
		if abs(e.giro) < 0.05:
			v.alabeo *= max(0.0, 1 - 0.9 * dt)          # vuelve solo a nivel, poco a poco
		v.cabeceo = geo.limitar(v.cabeceo + e.cabeceo * giro_max * 0.8 * eff * dt * math.cos(math.radians(v.alabeo)), -80, 80)
		v.rumbo = geo.norm_rumbo(v.rumbo + e.lateral * 14 * eff * dt)
	else:
		v.cabeceo = max(-60.0, v.cabeceo - 8 * dt)
		v.acelerador = max(0.0, v.acelerador - 0.5 * dt)
	if abs(v.alabeo) > 1:
		viraje = math.degrees(G * math.tan(math.radians(v.alabeo)) / max(v.velocidad, 15.0))
		v.rumbo = geo.norm_rumbo(v.rumbo + viraje * dt)
	techo = float(d.get("techo", 900))
	empuje = v.acelerador * acel * (0.3 if v.pos[2] > techo else 1.0)
	a = empuje - k * v.velocidad ** 2 - G * math.sin(math.radians(v.cabeceo))
	v.velocidad = max(0.0, v.velocidad + a * dt)
	en_perdida = v.velocidad < vmin
	if en_perdida:
		if not getattr(v, "_perdida", False):
			v._perdida = True
			for o in v.ocupantes():
				sim.evento("perdida", para=o, vehiculo=v.id, pos=list(v.pos))
		v.cabeceo = max(-70.0, v.cabeceo - 22 * dt)
	else:
		v._perdida = False
	dx, dy, dz = geo.direccion(v.rumbo, v.cabeceo)
	prev = list(v.pos)
	hund = (vmin - v.velocidad) * 0.9 if en_perdida else 0.0
	v.pos = [v.pos[0] + dx * v.velocidad * dt, v.pos[1] + dy * v.velocidad * dt, v.pos[2] + (dz * v.velocidad - hund) * dt]
	v.vz = dz * v.velocidad - hund
	_aire_y_viento(sim, v, dt, 0.3)
	# Límites del mapa: avisar y llevar de vuelta.
	T = m.tamano
	fuera = not (0 <= v.pos[0] <= T and 0 <= v.pos[1] <= T)
	if fuera:
		v.fuera_zona += dt
		if int(v.fuera_zona * 10) % 40 == 1 and c is not None:
			sim.evento("aviso", para=c.id, texto="fuera_zona")
		if v.fuera_zona > 6:
			deseado = geo.rumbo_hacia(v.pos[0], v.pos[1], T / 2, T / 2)
			v.rumbo = geo.norm_rumbo(v.rumbo + geo.limitar(geo.dif_angulo(v.rumbo, deseado), -35 * dt, 35 * dt))
	else:
		v.fuera_zona = 0.0
	# Choques con el mundo y aterrizaje.
	suelo, sup = m.suelo(v.pos[0], v.pos[1], v.pos[2] + 1.0)
	g = m.rayo(prev, v.pos, paso=4.0)
	if g is not None and g[1] in ("edificio", "obstaculo"):
		sim.evento("vehiculo_choque", vehiculo=v.id, pos=list(v.pos), fuerza=v.velocidad, contra=g[1])
		sim.destruir_vehiculo(v, sim.soldados.get(v.ultimo_atacante) if v.ultimo_atacante else None)
		return
	if v.pos[2] <= suelo + 1.2 and sim.t - v.__dict__.get("t_despegue", -99) < 2.0 and not (suelo <= NIVEL_MAR + 0.5 and m.es_agua(v.pos[0], v.pos[1])):
		v.pos[2] = suelo + 1.2                          # recién despegado: rozando la pista, todavía no cuenta como aterrizaje
	elif v.pos[2] <= suelo + 1.2:
		plano = m.plataforma_en(v.pos[0], v.pos[1], v.pos[2] + 1) is not None or (sup in (9, 4, 0, 1, 2) and m.pendiente(v.pos[0], v.pos[1]) < 7)
		agua = sup == 6 and m.plataforma_en(v.pos[0], v.pos[1], v.pos[2] + 1) is None
		suave = v.velocidad < vmax * 0.62 and abs(v.alabeo) < 22 and -12 < v.cabeceo < 16 and v.vz > -7.5
		if plano and suave and not agua and piloto:
			v.en_suelo = True
			v.pos[2] = suelo
			v.cabeceo = 0.0
			v.alabeo = 0.0
			v.vz = 0.0
			v.__dict__["t_aterrizaje"] = sim.t
			sim.evento("aterrizaje", vehiculo=v.id, pos=list(v.pos), lugar=m.nombre_lugar(v.pos[0], v.pos[1]))
		else:
			sim.evento("vehiculo_choque", vehiculo=v.id, pos=list(v.pos), fuerza=v.velocidad, contra="agua" if agua else "suelo")
			sim.destruir_vehiculo(v, sim.soldados.get(v.ultimo_atacante) if v.ultimo_atacante else None)


def _aire_y_viento(sim, v: Vehiculo, dt: float, deriva: float) -> None:
	"""1.4.8: el viento arrastra un poco al avión o al helicóptero (la masa de aire se mueve) y la tormenta lo zarandea
	con una turbulencia suave (determinista: depende de la hora y del vehículo), nunca tanto como para tirarlo."""
	wx, wy = clima.vector_viento(sim)
	if wx or wy:
		v.pos[0] += wx * deriva * dt
		v.pos[1] += wy * deriva * dt
	tb = clima.turbulencia(sim)
	if tb > 0.0:
		f = math.sin(sim.t * 1.9 + v.id * 1.7) * math.sin(sim.t * 0.53 + v.id)
		v.pos[2] += f * 1.2 * tb * dt
		v.rumbo = geo.norm_rumbo(v.rumbo + math.sin(sim.t * 1.1 + v.id * 0.7) * 1.5 * tb * dt)
		if abs(f) > 0.85 and sim.t - v.__dict__.get("t_turbulencia", -9.0) > 3.0:
			v.__dict__["t_turbulencia"] = sim.t
			for o in v.ocupantes():
				sim.evento("turbulencia", para=o, vehiculo=v.id, pos=[round(c, 1) for c in v.pos], fuerza=round(tb * abs(f), 2))


def _paso_helicoptero(sim, v: Vehiculo, e: Entrada, dt: float) -> None:
	"""Helicóptero: se queda quieto en el aire sin piloto automático de velocidad mínima. W y S avanzan y retroceden,
	A y D (o las flechas izquierda y derecha) giran, flechas arriba y abajo suben y bajan (el colectivo). Aterriza en
	cualquier sitio llano si baja despacio; sin piloto cae en autorrotación."""
	d = v.datos
	m = sim.mapa
	vmax = float(d.get("velocidad_max", 55))
	subida = float(d.get("subida", 8))
	acel = float(d.get("aceleracion", 7))
	giro = float(d.get("giro", 60))
	c = _conductor(sim, v)
	piloto = c is not None
	if v.en_suelo:
		v.velocidad = 0.0
		v.vz = 0.0
		v.acelerador = 0.0
		if piloto and e.cabeceo > 0.2:
			v.en_suelo = False
			v.vz = 2.0
			v.pos[2] += 0.5
			v.__dict__["t_despegue"] = sim.t
			sim.evento("despegue", vehiculo=v.id, pos=list(v.pos), sin_velocidad=False)
		elif piloto:
			v.rumbo = geo.norm_rumbo(v.rumbo + (e.lateral or e.giro) * giro * 0.4 * dt)
		return
	if piloto:
		_acelerar(v, geo.limitar(e.adelante, -0.3, 1.0) * vmax, acel, dt)
		v.rumbo = geo.norm_rumbo(v.rumbo + geo.limitar((e.lateral or 0.0) + (e.giro or 0.0), -1, 1) * giro * dt)
		objetivo_vz = geo.limitar(e.cabeceo, -1, 1) * subida
		v.alabeo = geo.limitar((e.lateral or e.giro) * 18, -25, 25)
		if objetivo_vz < -3.0 and v.pos[2] - m.altura(v.pos[0], v.pos[1]) < 12.0:
			# Cerca del suelo el piloto tira del colectivo y baja despacio: mantener «bajar» ya no estrella el helicóptero
			# (antes bajaba a 8 m/s y se posaba solo por debajo de 5,5: había que dar toques, 1.4.7).
			objetivo_vz = -3.0
	else:
		_acelerar(v, 0.0, acel * 0.5, dt)
		objetivo_vz = -9.0                              # autorrotación: cae, cada vez más deprisa
	v.vz += geo.limitar(objetivo_vz - v.vz, -7 * dt, 7 * dt)
	v.cabeceo = -12.0 * v.velocidad / max(vmax, 1)      # el morro baja al avanzar
	v.acelerador = abs(v.velocidad) / max(vmax, 1)
	dx, dy, _ = geo.direccion(v.rumbo)
	prev = list(v.pos)
	v.pos = [v.pos[0] + dx * v.velocidad * dt, v.pos[1] + dy * v.velocidad * dt, v.pos[2] + v.vz * dt]
	_aire_y_viento(sim, v, dt, 0.2)
	techo = float(d.get("techo", 500))
	if v.pos[2] > techo:
		v.pos[2] = techo
		v.vz = min(v.vz, 0.0)
	T = m.tamano
	if not (0 <= v.pos[0] <= T and 0 <= v.pos[1] <= T):
		v.fuera_zona += dt
		if int(v.fuera_zona * 10) % 40 == 1 and c is not None:
			sim.evento("aviso", para=c.id, texto="fuera_zona")
		if v.fuera_zona > 6:
			v.rumbo = geo.norm_rumbo(v.rumbo + geo.limitar(geo.dif_angulo(v.rumbo, geo.rumbo_hacia(v.pos[0], v.pos[1], T / 2, T / 2)), -40 * dt, 40 * dt))
	else:
		v.fuera_zona = 0.0
	g = m.rayo(prev, v.pos, paso=2.0)
	if g is not None and g[1] in ("edificio", "obstaculo"):
		if abs(v.velocidad) > 9 or v.vz < -5:
			sim.evento("vehiculo_choque", vehiculo=v.id, pos=list(v.pos), fuerza=abs(v.velocidad), contra=g[1])
			sim.destruir_vehiculo(v, sim.soldados.get(v.ultimo_atacante) if v.ultimo_atacante else None)
			return
		# Roce suave con un árbol o un tejado: se para y el rotor lo levanta un poco, sin daño. Antes contaba como un choque
		# de fuerza 7 en cada paso y sin parar de bajar: un Huey que rozaba un árbol al posarse se destruía en un segundo (1.4.7).
		v.pos = prev
		v.velocidad = 0.0
		v.vz = max(v.vz, 1.5)
		if sim.t - v.__dict__.get("t_roce", -99.0) > 1.0:
			v.__dict__["t_roce"] = sim.t
			sim.evento("vehiculo_roce", vehiculo=v.id, pos=list(v.pos), contra=g[1])
		return
	suelo, sup = m.suelo(v.pos[0], v.pos[1], v.pos[2] + 1.0)
	if v.pos[2] <= suelo + 0.3:
		agua = sup == 6 and m.plataforma_en(v.pos[0], v.pos[1], v.pos[2] + 1) is None
		if agua and v.vz > -4 and piloto:
			v.pos[2] = suelo + 0.4                      # sobre el agua no se posa: se queda rozándola
			v.vz = max(v.vz, 0.0)
			return
		suave = v.vz > -5.5 and abs(v.velocidad) < 12 and m.pendiente(v.pos[0], v.pos[1]) < 14
		if suave and not agua:
			v.en_suelo = True
			v.pos[2] = suelo
			v.vz = 0.0
			v.velocidad = 0.0
			v.cabeceo = v.alabeo = 0.0
			sim.evento("aterrizaje", vehiculo=v.id, pos=list(v.pos), lugar=m.nombre_lugar(v.pos[0], v.pos[1]))
		else:
			sim.evento("vehiculo_choque", vehiculo=v.id, pos=list(v.pos), fuerza=abs(v.velocidad) + abs(v.vz), contra="agua" if agua else "suelo")
			sim.destruir_vehiculo(v, sim.soldados.get(v.ultimo_atacante) if v.ultimo_atacante else None)


def _reiniciar(sim, v: Vehiculo) -> None:

	"""Vuelve a poner el vehículo en su sitio de salida, como nuevo."""
	o = v.origen
	eq = o.get("equipo", "")
	if eq == "bandera":
		eq = _dueño_bandera_cercana(sim, o["pos"])
		if not eq:
			return
	v.equipo = eq
	v.pos = list(o["pos"]) if len(o["pos"]) > 2 else [o["pos"][0], o["pos"][1], sim.mapa.suelo(o["pos"][0], o["pos"][1])[0]]
	v.rumbo = float(o.get("rumbo", 0))
	v.cabeceo = v.alabeo = v.velocidad = v.vz = v.acelerador = 0.0
	v.vida = v.vida_max
	v.destruido = False
	v.en_suelo = True
	v.varado = False
	v.en_llamas = False
	v.t_abandonado = 0.0
	v.fuera_zona = 0.0
	blindaje.limpiar(v)
	for k in ("empuje", "deriva", "pend_antes", "t_choques"):
		v.__dict__.pop(k, None)
	for a in v.asientos:
		a.ocupante = None
		a.rumbo = v.rumbo
		for r in a.ranuras:
			dd = r.datos
			r.cargador = int(dd.get("cargador", 0))
			r.reserva = int(dd.get("reserva", 0))
	sim.evento("vehiculo_reaparece", vehiculo=v.id, tipo_vehiculo=v.tipo, pos=list(v.pos), equipo=v.equipo)


def _dueño_bandera_cercana(sim, pos) -> str:
	if not sim.banderas:
		return ""
	b = min(sim.banderas, key=lambda b: math.hypot(b["pos"][0] - pos[0], b["pos"][1] - pos[1]))
	return b["dueño"] if b["dueño"] in ("A", "B") else ""


def _reaparecer_si_toca(sim, v: Vehiculo) -> None:
	espera = float(v.datos.get("reaparicion", 60))
	if espera <= 0 or not sim.opciones.get("vehiculos", True):
		return
	if sim.t - v.t_destruido >= espera and not pistas.bloquea_reaparicion(sim, v):
		_reiniciar(sim, v)


def reabastecer(v: Vehiculo) -> None:
	for a in v.asientos:
		for r in a.ranuras:
			dd = r.datos
			r.reserva = int(dd.get("reserva", 0))
