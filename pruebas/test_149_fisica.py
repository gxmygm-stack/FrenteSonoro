"""1.4.8: física realista sin motor externo. Balística de las balas (tiempo de vuelo, caída, resistencia G1, viento),
punto de máximo acercamiento con chasquido supersónico, penetración de materiales blandos, blindaje por caras con
rebotes, granadas que rebotan según la superficie, onda expansiva, pendiente y choques con masa de los vehículos,
cráteres deterministas y el viento en la instantánea."""
import math
from types import SimpleNamespace

import pytest


# ------------------------------------------------------------------ ayudas
def _sim(semilla=5, **opciones):
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	op = {"tickets": 100, "viento": [0.0, 0.0]}
	op.update(opciones)
	return Simulacion(m, modos.crear("conquista"), op, semilla=semilla)


def _soldado(sim, nombre, equipo, pos, humano=False):
	s = sim.añadir_soldado(nombre, equipo, not humano, "asalto")
	sim.aparecer(s, "", "asalto")
	s.pos = [pos[0], pos[1], sim.mapa.altura(pos[0], pos[1])]
	s.postura = "pie"
	s.vida = 100.0
	return s


def _campo_libre(sim, largo, lado=0.0):
	"""Dos puntos a «largo» metros en línea este-oeste con vista despejada (y sin nada a «lado» metros al sur)."""
	m = sim.mapa
	for x in range(150, int(m.tamano) - 150 - int(largo), 37):
		for y in range(150, int(m.tamano) - 150, 41):
			a = (float(x), float(y))
			b = (float(x + largo), float(y))
			if m.es_agua(*a) or m.es_agua(*b) or m.edificio_en(*a) or m.edificio_en(*b):
				continue
			pa = (a[0], a[1], m.altura(*a) + 1.6)
			pb = (b[0], b[1], m.altura(*b) + 1.25)
			if abs(pa[2] - pb[2]) > 3:
				continue
			if m.rayo(pa, pb, paso=1.0) is None and (not lado or m.rayo(pa, (b[0], b[1] - lado, pb[2] + 0.4), paso=1.0) is None):
				return a, b
	pytest.skip("no hay campo despejado")


def _pasos(sim, n):
	evs = []
	for _ in range(n):
		sim.paso()
		evs.extend(sim.sacar_eventos())
	return evs


# ------------------------------------------------------------------ balística pura
def test_tiempo_de_vuelo_caida_y_frenado_del_kar98k():
	from juego.simulacion import balistica, datos
	d = datos.arma("kar98k")
	v0, cb, pen = balistica.parametros(d)
	assert v0 == 760 and 0.4 < cb < 0.7 and pen > 5
	t = balistica.tiempo_vuelo(v0, cb, 300)
	assert 0.40 < t < 0.48                                     # ~0,44 s a 300 m (tablas de tiro: 0,43-0,45)
	assert 0.7 < balistica.caida(v0, cb, 300) < 1.1            # cae casi un metro a 300 m
	v = balistica.velocidad_a(v0, cb, 300)
	assert 560 < v < 640 and v > balistica.VELOCIDAD_SONIDO     # sigue supersónica
	# La integración por pasos coincide con la fórmula cerrada.
	p, vel = [0.0, 0.0, 0.0], [0.0, v0, 0.0]
	tt = 0.0
	while p[1] < 300:
		balistica.integrar(p, vel, cb, (0.0, 0.0), 1 / 30)
		tt += 1 / 30
	assert abs(tt - t) < 1 / 30 + 0.01
	assert -1.2 < p[2] < -0.7


def test_las_pistolas_y_subfusiles_van_lentos_y_caen_mas():
	from juego.simulacion import balistica, datos
	pist = balistica.parametros(datos.arma("colt_m1911"))
	mp40 = balistica.parametros(datos.arma("mp40"))
	garand = balistica.parametros(datos.arma("m1_garand"))
	assert pist[0] == 253 and pist[0] < balistica.VELOCIDAD_SONIDO      # .45 ACP: subsónica
	assert mp40[0] == 400 and garand[0] == 853
	assert balistica.caida(*pist[:2], 50) > balistica.caida(*garand[:2], 50) * 5
	# Las armas sin datos (mods) toman los de su arquetipo.
	assert balistica.parametros({"arquetipo": "subfusil"})[0] == balistica.VALORES_ARQUETIPO["subfusil"][0]


def test_el_viento_desvia_la_bala_segun_didion():
	from juego.simulacion import balistica
	v0, cb = 853.0, 0.41
	sin, con = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
	vs, vc = [0.0, v0, 0.0], [0.0, v0, 0.0]
	while sin[1] < 300:
		balistica.integrar(sin, vs, cb, (0.0, 0.0), 1 / 30)
		balistica.integrar(con, vc, cb, (10.0, 0.0), 1 / 30)     # viento de 10 m/s hacia el este, de través
	deriva = con[0] - sin[0]
	esperada = 10.0 * (balistica.tiempo_vuelo(v0, cb, sin[1]) - sin[1] / v0)
	assert 0.25 < deriva < 1.2 and deriva > 0                    # hacia donde sopla, unos 40-60 cm
	assert abs(deriva - esperada) < 0.25


def test_la_mira_balistica_acierta_con_caida_viento_y_blanco_en_movimiento():
	from juego.simulacion import balistica, datos
	d = datos.arma("m1_garand")
	v0, cb, _ = balistica.parametros(d)
	o = (0.0, 0.0, 1.6)
	blanco = (0.0, 280.0, 1.25)
	vb = (4.0, 0.0, 0.0)                                         # corre de través a 4 m/s
	viento = (-6.0, 2.0)
	mira, t = balistica.punto_de_mira(d, o, blanco, vb, viento)
	dx, dy, dz = mira[0] - o[0], mira[1] - o[1], mira[2] - o[2]
	n = math.sqrt(dx * dx + dy * dy + dz * dz)
	p, vel = list(o), [dx / n * v0, dy / n * v0, dz / n * v0]
	tt, mejor = 0.0, 1e9
	while tt < 1.5:
		ant = list(p)
		balistica.integrar(p, vel, cb, viento, 1 / 120, 1)
		tt += 1 / 120
		b = (blanco[0] + vb[0] * tt, blanco[1], blanco[2])
		seg = [p[i] - ant[i] for i in range(3)]
		k = max(0.0, min(1.0, sum((b[i] - ant[i]) * seg[i] for i in range(3)) / max(1e-9, sum(c * c for c in seg))))
		mejor = min(mejor, math.dist([ant[i] + seg[i] * k for i in range(3)], b))
	assert mejor < 0.4, mejor                                    # dentro del pecho (radio 0,5)


# ------------------------------------------------------------------ balas en la simulación
def test_la_bala_tarda_en_llegar_y_mata_de_lejos():
	from juego.simulacion import armas_sim, balistica, datos
	sim = _sim()
	a, b = _campo_libre(sim, 250)
	tirador = _soldado(sim, "Tirador", "A", a)
	blanco = _soldado(sim, "Blanco", "B", b)
	d = datos.arma("kar98k")
	mira, t = balistica.punto_de_mira(d, tirador.ojos, blanco.pecho)
	rumbo = __import__("juego.mundo.geometria", fromlist=["x"]).rumbo_hacia(tirador.ojos[0], tirador.ojos[1], mira[0], mira[1])
	cab = __import__("juego.mundo.geometria", fromlist=["x"]).cabeceo_hacia(tirador.ojos, mira)
	sim.sacar_eventos()
	armas_sim.bala(sim, tirador, tirador.ojos, rumbo, cab, d, "kar98k", 0.0)
	tick_daño = None
	for i in range(40):
		sim.paso()
		for e in sim.sacar_eventos():
			if e["tipo"] == "daño" and e.get("quien") == blanco.id and tick_daño is None:
				tick_daño = i + 1
	assert tick_daño is not None, "la bala no llegó"
	assert abs(tick_daño - t * 30) <= 2                          # llega cuando debe (~0,35 s: 10-11 pasos), no al instante
	assert tick_daño >= 9
	assert not sim.balas


def test_bala_pasa_en_el_punto_de_maximo_acercamiento_y_chasquido_o_silbido():
	from juego.mundo import geometria as geo
	from juego.simulacion import armas_sim, datos
	for arma, super_ in (("kar98k", True), ("colt_m1911", False)):
		sim = _sim()
		a, b = _campo_libre(sim, 40, lado=2.0)
		tirador = _soldado(sim, "Tirador", "A", a)
		oye = _soldado(sim, "Jugador", "B", (b[0], b[1] - 2.0), humano=True)
		o = tirador.ojos
		apunta = (b[0], b[1], oye.ojos[2])                        # pasa a 2 m de su cabeza, a la izquierda
		sim.sacar_eventos()
		armas_sim.bala(sim, tirador, o, geo.rumbo_hacia(o[0], o[1], apunta[0], apunta[1]), geo.cabeceo_hacia(o, apunta), datos.arma(arma), arma, 0.0)
		evs = [e for e in _pasos(sim, 20) if e["tipo"] == "bala_pasa"]
		assert len(evs) == 1, evs
		e = evs[0]
		assert e["para"] == oye.id and e["supersonica"] is super_
		assert 1.6 < e["distancia"] < 2.4
		assert math.dist(e["pos"][:2], (oye.pos[0], oye.pos[1])) > 1.5       # no en el pecho: en la trayectoria
		assert abs(e["pos"][0] - oye.pos[0]) < 1.0                            # a su altura a lo largo del tiro
		assert e["desde"] and len(e["dir"]) == 3 and e["quien"] == tirador.id


def test_las_balas_atraviesan_setos_y_madera_pero_no_sacos_ni_piedra():
	from juego.mundo import geometria as geo
	from juego.mundo.mapa import Obstaculo
	from juego.simulacion import armas_sim, datos
	resultados = {}
	for tipo, material, arma in (("seto", "madera", "kar98k"), ("cerca", "madera", "kar98k"), ("sacos", "tierra", "kar98k"),
								 ("muro", "piedra", "kar98k"), ("seto", "madera", "colt_m1911")):
		sim = _sim()
		a, b = _campo_libre(sim, 30)
		tirador = _soldado(sim, "Tirador", "A", a)
		blanco = _soldado(sim, "Blanco", "B", b)
		mx = (a[0] + b[0]) / 2
		ident = f"prueba_{tipo}"
		sim.mapa.poner_obstaculo(Obstaculo(mx, a[1], 0.8, 3.0, tipo, sim.mapa.altura(mx, a[1]) - 0.5, material, ident))
		try:
			o = tirador.ojos
			sim.sacar_eventos()
			armas_sim.bala(sim, tirador, o, geo.rumbo_hacia(o[0], o[1], blanco.pecho[0], blanco.pecho[1]), geo.cabeceo_hacia(o, blanco.pecho),
						   datos.arma(arma), arma, 0.0)
			evs = _pasos(sim, 10)
		finally:
			sim.mapa.quitar_obstaculo(ident)
		daño = sum(e["cantidad"] for e in evs if e["tipo"] == "daño" and e.get("quien") == blanco.id)
		atraviesa = any(e["tipo"] == "impacto" and e.get("atraviesa") for e in evs)
		resultados[(tipo, arma)] = (daño, atraviesa)
	assert resultados[("seto", "kar98k")][0] > 0 and resultados[("seto", "kar98k")][1]
	assert resultados[("cerca", "kar98k")][0] > 0
	assert resultados[("seto", "kar98k")][0] < datos.arma("kar98k")["daño"]          # sale con menos energía
	assert resultados[("sacos", "kar98k")] == (0, False)
	assert resultados[("muro", "kar98k")] == (0, False)
	assert resultados[("seto", "colt_m1911")][0] == 0                                  # la .45 se queda en el seto


# ------------------------------------------------------------------ blindaje
def _vehiculo_falso(tipo, rumbo=0.0):
	from juego.simulacion import datos
	return SimpleNamespace(datos=datos.vehiculos()[tipo], rumbo=rumbo, categoria="tierra", tipo=tipo, asientos=[], id=1, pos=[0, 0, 0])


def test_blindaje_por_caras_angulo_y_rebote():
	from juego.simulacion import blindaje
	t34 = _vehiculo_falso("t34_76")                              # mira al norte (+y)
	assert blindaje.tiene_zonas(t34)
	de_frente = (0.0, -1.0, 0.0)                                 # el disparo viaja hacia el sur: le da de frente
	r = blindaje.resolver(t34, de_frente, 80.0)
	assert r["zona"] == "frontal" and abs(r["angulo"] - 60) < 0.5 and abs(r["efectivo"] - 90) < 0.5
	assert not r["penetra"] and r["rebota"]                      # 45 mm a 60° = 90 mm: 80 no entra y rebota
	r = blindaje.resolver(t34, (1.0, 0.0, 0.0), 80.0)            # de costado
	assert r["zona"] == "lateral" and r["penetra"] and r["angulo"] < 1
	r = blindaje.resolver(t34, (0.0, 1.0, 0.0), 50.0)            # por detrás
	assert r["zona"] == "trasero" and r["penetra"]
	r = blindaje.resolver(t34, (0.0, 0.0, -1.0), 25.0)           # desde arriba
	assert r["zona"] == "techo" and r["penetra"]
	# Muy rasante (de frente y desde abajo, contra el glacis de 60°): rebota aunque la penetración sobre.
	a15 = math.radians(15)
	r = blindaje.resolver(t34, (0.0, -math.cos(a15), math.sin(a15)), 500.0)
	assert r["zona"] == "frontal" and r["angulo"] > 68 and r["rebota"] and not r["penetra"]
	tiger = _vehiculo_falso("tiger_i")
	assert not blindaje.resolver(tiger, de_frente, 90.0)["penetra"]           # bazuca de frente a un Tiger: no
	assert blindaje.resolver(tiger, de_frente, 200.0, carga_hueca=True)["penetra"]   # Panzerschreck: sí
	# El efectivo nunca pasa de cuatro veces el grosor (cos θ ≥ 0,25).
	assert blindaje.resolver(t34, (math.cos(math.radians(20)), math.sin(math.radians(20)), 0.0), 1.0)["efectivo"] <= 45 * 4 + 0.1


def test_la_penetracion_baja_con_la_distancia_salvo_las_cargas_huecas():
	from juego.simulacion import blindaje, datos
	c88 = datos.arma("canon_88")
	assert blindaje.penetracion_proyectil(c88, 1000) < blindaje.penetracion_proyectil(c88, 100)
	pf = datos.arma("panzerfaust")
	assert blindaje.penetracion_proyectil(pf, 1000) == blindaje.penetracion_proyectil(pf, 10)
	assert blindaje.penetracion_bala(30.0, 600.0, 1000.0) < 30.0 * 0.5


def test_rebote_en_un_tanque_emite_evento_y_bala_desviada():
	from juego.mundo import geometria as geo
	from juego.simulacion import armas_sim, datos
	sim = _sim()
	a, b = _campo_libre(sim, 60)
	tirador = _soldado(sim, "Tirador", "A", a)
	v = sim.crear_vehiculo({"tipo": "tiger_i", "equipo": "B", "pos": [b[0], b[1]], "rumbo": 270.0})   # de frente al tirador
	assert v is not None
	o = tirador.ojos
	c = (v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.5)
	sim.sacar_eventos()
	vida = v.vida
	armas_sim.bala(sim, tirador, o, geo.rumbo_hacia(o[0], o[1], c[0], c[1]), geo.cabeceo_hacia(o, c), datos.arma("kar98k"), "kar98k", 0.0)
	evs = _pasos(sim, 6)
	reb = [e for e in evs if e["tipo"] == "rebote_blindaje"]
	assert reb and reb[0]["vehiculo"] == v.id and reb[0]["quien"] == tirador.id and reb[0]["zona"] == "frontal"
	assert "tripulacion" in reb[0] and v.vida == vida
	assert not any(e["tipo"] == "penetracion_blindaje" for e in evs)


def test_mina_rompe_orugas_y_el_ingeniero_las_arregla():
	from juego.simulacion import armas_sim, blindaje
	sim = _sim()
	a, _ = _campo_libre(sim, 30)
	v = sim.crear_vehiculo({"tipo": "panzer_iv", "equipo": "B", "pos": [a[0], a[1]], "rumbo": 0.0})
	assert blindaje.romper(sim, v, "orugas", "mina")
	assert blindaje.factor_velocidad(v) == 0.0
	evs = sim.sacar_eventos()
	assert any(e["tipo"] == "subsistema_dañado" and e["parte"] == "orugas" for e in evs)
	ing = _soldado(sim, "Ingeniero", "B", (a[0] + 3.5, a[1]))
	armas_sim._herramienta(sim, ing, "reparacion", {"alcance": 3, "potencia": 10})
	assert blindaje.factor_velocidad(v) == 1.0
	assert any(e["tipo"] == "subsistema_reparado" for e in sim.sacar_eventos())
	# Y sin ingeniero, la tripulación lo apaña sola con el tiempo.
	blindaje.romper(sim, v, "motor")
	assert blindaje.factor_velocidad(v) == blindaje.MOTOR_DAÑADO
	sim.t += blindaje.REPARA_SOLO_S["motor"] + 1
	blindaje.paso(sim, v)
	assert blindaje.factor_velocidad(v) == 1.0


# ------------------------------------------------------------------ granadas
@pytest.mark.parametrize("superficie, minimo, maximo", [("hormigon", 3, 6), ("madera", 2, 4), ("barro", 0, 1)])
def test_la_granada_rebota_segun_la_superficie(monkeypatch, superficie, minimo, maximo):
	from juego.simulacion import armas_sim
	from juego.simulacion.entidades import Proyectil
	monkeypatch.setattr(armas_sim, "SUPERFICIE_SUELO", {k: superficie for k in range(20)})
	sim = _sim()
	a, _ = _campo_libre(sim, 30)
	s = _soldado(sim, "Lanzador", "A", a)
	z = sim.mapa.altura(a[0] + 5, a[1]) + 2.0
	p = Proyectil(sim.nuevo_id(), "mk2", [a[0] + 5, a[1], z], [3.0, 0.0, -12.0], s.id, s.equipo, mecha=4.5)
	sim.proyectiles[p.id] = p
	sim.sacar_eventos()
	evs = _pasos(sim, 30 * 3)
	botes = [e for e in evs if e["tipo"] == "granada_rebota"]
	assert minimo <= len(botes) <= maximo, [b["fuerza"] for b in botes]
	assert all(b["superficie"] == superficie for b in botes)
	if len(botes) >= 2:
		assert botes[1]["fuerza"] < botes[0]["fuerza"]           # cada bote, más flojo
	assert sum(1 for e in evs if e["tipo"] == "granada_cae") == 1
	assert p.id in sim.proyectiles and sim.proyectiles[p.id].parado      # sigue en el suelo con su espoleta
	evs = _pasos(sim, 30 * 2)
	assert any(e["tipo"] == "explosion" for e in evs)


# ------------------------------------------------------------------ onda expansiva
def test_la_onda_expansiva_tumba_y_empuja_sin_sacar_del_mapa():
	from juego.simulacion import armas_sim, datos
	sim = _sim()
	a, b = _campo_libre(sim, 22)
	s = _soldado(sim, "Soldado", "A", b)
	antes = list(s.pos)
	sim.sacar_eventos()
	d = datos.arma("obus_artilleria")
	armas_sim.explosion(sim, [a[0], a[1], sim.mapa.altura(*a) + 0.2], 15.0, 0.0, 0.0, None, "obus_artilleria", arma_d=d)
	evs = sim.sacar_eventos()
	onda = [e for e in evs if e["tipo"] == "onda_expansiva"]
	assert onda and s.id in onda[0]["afectados"] and s.id in onda[0]["derribados"]
	assert s.postura == "tumbado" and s.vivo
	movido = math.dist(antes[:2], s.pos[:2])
	assert 0.25 <= movido <= 2.0 + 1e-6
	assert s.pos[0] > antes[0]                                   # hacia fuera de la explosión
	# Al borde del mapa no sale.
	m = sim.mapa
	s.pos = [5.5, b[1], m.altura(5.5, b[1])]
	s.postura = "pie"
	armas_sim.onda_expansiva(sim, [14.0, b[1], m.altura(14.0, b[1])], 15.0, 1.0, "bombas")
	assert s.pos[0] >= 5.0
	# Una granada no empuja a nadie fuera de su radio.
	assert armas_sim.potencia_onda("mk2", datos.arma("mk2")) < armas_sim.ONDA_MINIMA


def test_la_onda_no_mete_a_nadie_en_una_pared():
	from juego.simulacion import armas_sim
	sim = _sim()
	m = sim.mapa
	e = next(x for x in m.edificios if x.plantas >= 1 and not m.es_agua(x.x0 - 3, (x.y0 + x.y1) / 2))
	y = (e.y0 + e.y1) / 2
	if any(abs(p[1] - y) < 2.5 and abs(p[0] - e.x0) < 2 for p in e.puertas):
		y = e.y0 + 1.5
	s = _soldado(sim, "Pegado", "A", (e.x0 - 0.6, y))
	armas_sim.onda_expansiva(sim, [e.x0 - 12.0, y, m.altura(e.x0 - 12.0, y) + 0.3], 15.0, 1.0, "bombas")
	assert m.edificio_en(s.pos[0], s.pos[1]) is None


# ------------------------------------------------------------------ vehículos
class _MapaPlano:
	"""Un mapa de prueba: un plano inclinado (pendiente en y), sin nada encima."""

	def __init__(self, pendiente=0.0, superficie=1):
		self.p = pendiente
		self.sup = superficie
		self.tamano = 2000.0

	def altura(self, x, y):
		return 50.0 + y * self.p

	def suelo(self, x, y, z=None):
		return self.altura(x, y), self.sup

	def superficie_terreno(self, x, y):
		return self.sup

	def dentro_mapa(self, x, y, margen=0.0):
		return margen <= x <= self.tamano - margen and margen <= y <= self.tamano - margen

	def profundidad(self, x, y):
		return 0.0

	def plataforma_en(self, x, y, z=None):
		return None

	def cruza_pared(self, *a):
		return None

	def edificio_en(self, x, y):
		return None

	def choque_obstaculo(self, *a, **k):
		return None


def _sim_plano(pendiente=0.0, superficie=1):
	eventos = []
	sim = SimpleNamespace(mapa=_MapaPlano(pendiente, superficie), vehiculos={}, soldados={}, t=0.0, ticks=0, frente=None, viento=[0.0, 0.0],
						  opciones={"clima": "despejado"}, evento=lambda tipo, **d: eventos.append(dict(d, tipo=tipo)),
						  dañar_vehiculo=lambda v, c, *a, **k: setattr(v, "vida", v.vida - c))
	sim.eventos = eventos
	return sim


def _veh(sim, tipo, pos, rumbo=0.0, vid=None):
	from juego.simulacion import datos
	from juego.simulacion.entidades import Vehiculo
	vid = vid or len(sim.vehiculos) + 1
	v = Vehiculo(vid, tipo, "A", [pos[0], pos[1], sim.mapa.altura(pos[0], pos[1])], rumbo=rumbo)
	v.vida = float(datos.vehiculos()[tipo].get("vida", 100))
	sim.vehiculos[vid] = v
	return v


def _conducir(sim, v, adelante, segundos):
	from juego.simulacion import vehiculos_fisica
	from juego.simulacion.entidades import Entrada
	for _ in range(int(segundos * 30)):
		sim.t += 1 / 30
		sim.ticks += 1
		vehiculos_fisica._paso_tierra(sim, v, Entrada(adelante=adelante), 1 / 30)


def test_la_pendiente_frena_subiendo_y_embala_bajando():
	llano, sube, baja = _sim_plano(0.0), _sim_plano(0.3), _sim_plano(-0.3)
	vl = _veh(llano, "panzer_iv", (1000, 500))
	vs = _veh(sube, "panzer_iv", (1000, 500))
	vb = _veh(baja, "panzer_iv", (1000, 500))
	for sim, v in ((llano, vl), (sube, vs), (baja, vb)):
		_conducir(sim, v, 1.0, 3.0)
	assert vs.velocidad < vl.velocidad <= vb.velocidad
	assert vs.velocidad > 1.0                                    # cuesta arriba no se cala: sube al paso
	# Sin acelerador, parado en la cuesta, no se va rodando (frenos echados).
	quieto = _veh(sube, "panzer_iv", (500, 500), vid=9)
	_conducir(sube, quieto, 0.0, 2.0)
	assert abs(quieto.velocidad) < 0.05


def test_barro_y_ruedas_frenan_peor_que_cadenas_en_carretera():
	from juego.simulacion import vehiculos_fisica
	def frenada(superficie, tipo):
		sim = _sim_plano(0.0, superficie)
		v = _veh(sim, tipo, (1000, 300))
		v.velocidad = 12.0
		y0 = v.pos[1]
		_conducir(sim, v, 0.0, 4.0)
		return v.pos[1] - y0
	assert frenada(11, "willys_mb") > frenada(9, "willys_mb") * 1.5          # barro contra hormigón
	assert vehiculos_fisica.agarre(_sim_plano(), SimpleNamespace(datos={"locomocion": "oruga"}), 11) > \
		vehiculos_fisica.agarre(_sim_plano(), SimpleNamespace(datos={"locomocion": "rueda"}), 11)


def test_choque_con_masa_el_pesado_empuja_al_ligero():
	sim = _sim_plano()
	tiger = _veh(sim, "tiger_i", (1000, 500), 0.0)
	jeep = _veh(sim, "willys_mb", (1000, 505.5), 0.0)
	tiger.velocidad = 7.5
	from juego.simulacion import vehiculos_fisica
	from juego.simulacion.entidades import Entrada
	for _ in range(30):
		sim.t += 1 / 30
		vehiculos_fisica._paso_tierra(sim, tiger, Entrada(adelante=1.0), 1 / 30)
		vehiculos_fisica._paso_tierra(sim, jeep, Entrada(), 1 / 30)
	choques = [e for e in sim.eventos if e["tipo"] in ("vehiculo_choque", "vehiculo_roce") and e.get("contra") == "vehiculo"]
	assert choques and choques[0]["masa"] == 57000 and choques[0]["masa_otro"] == 1100
	assert tiger.velocidad > 3.0                                 # el Tiger sigue: no se para en seco por un jeep
	assert jeep.pos[1] > 506.0                                   # el jeep sale empujado
	# Y al revés: el jeep que embiste a un Tiger parado rebota.
	sim2 = _sim_plano()
	t2 = _veh(sim2, "tiger_i", (1000, 520), 0.0)
	j2 = _veh(sim2, "willys_mb", (1000, 513.0), 0.0)
	j2.velocidad = 20.0
	for _ in range(5):
		sim2.t += 1 / 30
		vehiculos_fisica._paso_tierra(sim2, j2, Entrada(adelante=1.0), 1 / 30)
	ch = [e for e in sim2.eventos if e["tipo"] == "vehiculo_choque"]
	assert ch and ch[0]["fuerza"] > 15 and ch[0]["impulso"] > 0
	assert j2.velocidad < 0.0                                    # rebota hacia atrás
	assert t2.vida > j2.vida                                     # el ligero se lleva el golpe
	assert abs(t2.pos[1] - 520) < 0.5


# ------------------------------------------------------------------ cráteres
def test_crater_hunde_tierra_blanda_de_forma_determinista():
	from juego.mundo.mapa import SUELO_BLANDO
	from juego.simulacion import armas_sim, datos
	resultados = []
	for _ in range(2):
		sim = _sim(semilla=21)
		m = sim.mapa
		a, _ = _campo_libre(sim, 30)
		x, y = a
		if m.superficie_terreno(x, y) not in SUELO_BLANDO:
			pytest.skip("suelo duro")
		h0 = m.altura(x, y)
		sim.sacar_eventos()
		armas_sim.explosion(sim, [x, y, h0 + 0.3], 15.0, 0.0, 0.0, None, "obus_artilleria", arma_d=datos.arma("obus_artilleria"))
		cr = [e for e in sim.sacar_eventos() if e["tipo"] == "crater"]
		assert len(cr) == 1
		e = cr[0]
		assert 3.0 <= e["radio"] <= 5.0 and 0.6 <= e["profundidad"] <= 1.4
		assert abs((h0 - m.altura(x, y)) - e["profundidad"]) < 0.02
		assert m.altura(x + e["radio"] * 2, y) == pytest.approx(sim.mapa.altura(x + e["radio"] * 2, y))
		resultados.append((e["radio"], e["profundidad"], e["id"]))
		# Un cliente en red con su propio mapa: el mismo hoyo con los números del evento (y una sola vez).
		otro = __import__("juego.mundo.mapa", fromlist=["Mapa"]).Mapa(m.ficha, m.tamano, m.celda, list(m.alturas), list(m.superficies))
		otro.añadir_crater(e["pos"][0], e["pos"][1], e["radio"], e["profundidad"], e["id"])
		otro.añadir_crater(e["pos"][0], e["pos"][1], e["radio"], e["profundidad"], e["id"])
		assert otro.altura(x, y) == pytest.approx(m.altura(x, y), abs=0.01)
		otro.sincronizar_crateres([])
		assert otro.altura(x, y) == pytest.approx(h0, abs=0.01)
	assert resultados[0] == resultados[1]                        # misma semilla, mismo cráter
	# La partida siguiente en el mismo mapa (en caché) empieza sin cráteres.
	sim = _sim()
	assert not sim.mapa.crateres


def test_sin_crater_en_edificios_agua_ni_con_granadas():
	from juego.simulacion import armas_sim, datos
	sim = _sim()
	m = sim.mapa
	e = m.edificios[0]
	cx, cy = e.centro()
	sim.sacar_eventos()
	armas_sim.explosion(sim, [cx, cy, e.z + 0.2], 15.0, 0.0, 0.0, None, "obus_artilleria", arma_d=datos.arma("obus_artilleria"))
	a, _ = _campo_libre(sim, 30)
	armas_sim.explosion(sim, [a[0], a[1], m.altura(*a) + 0.2], 8.0, 0.0, 0.0, None, "mk2", arma_d=datos.arma("mk2"))
	assert not [x for x in sim.sacar_eventos() if x["tipo"] == "crater"]


# ------------------------------------------------------------------ viento y red
def test_viento_en_la_instantanea_y_paracaidas_a_la_deriva():
	from juego.red import instantanea
	sim = _sim(viento=[270.0, 8.0])                              # viene del oeste: empuja hacia el este (+x)
	s = _soldado(sim, "Jugador", "A", (1000.0, 1000.0), humano=True)
	est = instantanea.construir(sim, s.id)
	assert est["viento"] == [270, 8.0]
	s.pos = [1000.0, 1000.0, sim.mapa.altura(1000, 1000) + 200]
	s.cayendo = "paracaidas"
	x0 = s.pos[0]
	_pasos(sim, 60)
	assert s.pos[0] - x0 > 10.0                                  # 2 s a ~7 m/s hacia el este


def test_viento_al_azar_segun_el_tiempo_y_con_semilla():
	a, b = _sim(semilla=3, viento=None), _sim(semilla=3, viento=None)
	assert a.viento == b.viento and 0.0 <= a.viento[1] <= 4.0
	t = _sim(semilla=3, viento=None, clima="tormenta")
	assert t.viento[1] >= 10.0


def test_los_eventos_de_blindaje_llegan_a_quien_dispara_aunque_este_lejos():
	from juego.red import instantanea
	sim = _sim()
	yo = _soldado(sim, "Jugador", "A", (300.0, 300.0), humano=True)
	e = {"tipo": "rebote_blindaje", "pos": [1500.0, 1500.0, 0.0], "quien": yo.id, "tripulacion": [], "vehiculo": 3}
	assert instantanea.filtrar_eventos(sim, [e], yo.id)
	e2 = dict(e, quien=999)
	assert not instantanea.filtrar_eventos(sim, [e2], yo.id)
	crater = {"tipo": "crater", "pos": [1900.0, 1900.0, 0.0], "radio": 4.0, "profundidad": 1.0, "id": "c1"}
	assert instantanea.filtrar_eventos(sim, [crater], yo.id)        # el relieve cambia para todos


def test_cliente_en_red_recibe_los_crateres_y_el_viento():
	"""Un cliente remoto con su propio mapa: los cráteres que hunde el servidor llegan por evento (y en la bienvenida a
	quien entra después), y la instantánea trae el viento."""
	import time

	from juego.mundo import catalogo
	from juego.red.fuente import FuenteRemota
	from juego.red.servidor import Servidor
	s = Servidor(["campo_instruccion"], "conquista", 0, 1, 50, "facil", host="127.0.0.1")
	s.arrancar(30)
	clientes = []
	try:
		catalogo._generar_cache.cache_clear()                # el cliente construye su propio mapa, no el del servidor
		c = FuenteRemota("127.0.0.1", s.puerto, "Probador", "1.0.0")
		clientes.append(c)
		assert c.mapa is not s.sim.mapa
		m = s.sim.mapa
		x, y = m.tamano / 2, m.tamano / 2
		h0 = c.mapa.altura(x, y)
		ident = m.añadir_crater(x, y, 4.0, 1.0, "prueba_red")
		s.sim.evento("crater", pos=[x, y, m.altura(x, y)], radio=4.0, profundidad=1.0, id=ident, superficie=1, arma="obus_artilleria")
		fin = time.time() + 8
		while time.time() < fin and not c.mapa.crateres:
			time.sleep(0.1)
		assert c.mapa.crateres and c.mapa.altura(x, y) == pytest.approx(h0 - 1.0, abs=0.02)
		fin = time.time() + 8
		while time.time() < fin and "viento" not in (c.estado or {}):
			time.sleep(0.1)
		assert isinstance(c.estado.get("viento"), list) and len(c.estado["viento"]) == 2
		catalogo._generar_cache.cache_clear()
		tarde = FuenteRemota("127.0.0.1", s.puerto, "Tardon", "1.0.0")          # entra cuando el hoyo ya está
		clientes.append(tarde)
		assert tarde.mapa is not c.mapa and [k[0] for k in tarde.mapa.crateres] == ["prueba_red"]
	finally:
		for c in clientes:
			c.cerrar()
		s.cerrar()
		catalogo._generar_cache.cache_clear()
