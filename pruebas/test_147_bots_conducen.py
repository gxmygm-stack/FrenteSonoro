"""1.4.7: los bots conducen y pilotan sin estrellarse (foro: «los bots chocan los vehículos constantemente»).

Miran por delante y frenan o rodean lo que haya (casas, árboles, los demás vehículos), no recortan esquinas, guardan
distancia con el de delante, se desatascan sin embestir otra vez y el helicóptero despega en vertical, vuela por encima
de lo que tiene delante y se posa en un sitio llano y despejado. Un roce suave del helicóptero ya no lo destruye.
"""
import math
import random

from juego.mundo import catalogo
from juego.mundo.mapa import Obstaculo
from juego.simulacion import datos, modos
from juego.simulacion.entidades import Entrada
from juego.simulacion.simulacion import PASO, Simulacion


def _sim(mapa="valle_del_trigo", naciones=None):
	f = dict(catalogo.ficha(mapa))
	if naciones:
		from juego.interfaz.partida import poner_naciones
		f = poner_naciones(f, naciones)
	sim = Simulacion(catalogo.construir(f), None, {"tickets": 200}, semilla=3)
	sim.poner_modo(modos.crear("conquista"))
	return sim


def _subir(sim, v, asiento=0, nombre="Conductor"):
	"""Un soldado que no es bot (nadie lo maneja solo) sentado en ese asiento: la prueba le da la Entrada de un cerebro."""
	s = sim.añadir_soldado(nombre, v.equipo or "A", False, "asalto")
	sim.aparecer(s, "base", "asalto")
	s.pos = list(v.pos)
	v.asientos[asiento].ocupante = s.id
	s.vehiculo = v.id
	s.asiento = asiento
	return s


def _cerebro(ia, s, destino):
	from juego.ia.bots import Cerebro
	c = Cerebro(s, random.Random(1))
	c.tarea = ("defender", 0)
	c.destino = destino
	return c


def _conducir(sim, ia, pilotos, segundos, hasta=None):
	"""Cada paso, el cerebro de cada conductor decide su Entrada, como hace Comandante.paso con los bots."""
	eventos = []
	for _ in range(int(segundos / PASO)):
		ia._campos_en_paso = 0
		for s, c in pilotos:
			v = sim.vehiculos[s.vehiculo] if s.vehiculo is not None else None
			if v is not None:
				sim.entrada(s.id, ia._actuar_vehiculo(s, c, v, PASO))
		sim.paso(PASO)
		eventos += sim.sacar_eventos()
		if hasta is not None and hasta():
			break
	return eventos


def _poner(v, sim, x, y, rumbo):
	v.pos = [x, y, sim.mapa.suelo(x, y)[0]]
	v.rumbo = rumbo
	v.velocidad = 0.0


def _choques(eventos, vid=None):
	return [e for e in eventos if e["tipo"] == "vehiculo_choque" and (vid is None or e.get("vehiculo") == vid)]


# ---------------------------------------------------------------------- helicóptero: roce suave
def test_el_roce_suave_del_helicoptero_con_un_arbol_no_lo_destruye():
	sim = _sim(naciones={"A": "eeuu_vietnam", "B": "vietnam_norte"})
	huey = next(v for v in sim.vehiculos.values() if v.tipo == "uh1_huey")
	x, y = huey.pos[0] + 30, huey.pos[1] + 30
	suelo = sim.mapa.altura(x, y)
	sim.mapa.poner_obstaculo(Obstaculo(x, y, 0.6, 9.0, "arbol", z=suelo))
	piloto = _subir(sim, huey, 0, "Piloto")
	huey.en_suelo = False
	huey.pos = [x - 6, y, suelo + 6]                     # a la altura de la copa, al lado del árbol
	huey.rumbo = 90.0
	huey.vz = 0.0
	eventos = []
	for _ in range(int(5 / PASO)):                       # empuja despacio contra el árbol y baja un poco
		sim.entrada(piloto.id, Entrada(adelante=0.12, cabeceo=-0.2))
		sim.paso(PASO)
		eventos += sim.sacar_eventos()
	assert not huey.destruido
	assert huey.vida == huey.vida_max
	assert not _choques(eventos, huey.id)
	roces = [e for e in eventos if e["tipo"] == "vehiculo_roce" and e.get("vehiculo") == huey.id]
	assert 1 <= len(roces) <= 6                            # se avisa del roce, pero no en cada paso


# ---------------------------------------------------------------------- vehículos de tierra
def _casa_con_sitio(m):
	"""Una casa con terreno llano y seco 35 metros a cada lado (este y oeste)."""
	for e in m.edificios:
		cy = (e.y0 + e.y1) / 2
		xa, xb = e.x0 - 35, e.x1 + 35
		if not (m.dentro_mapa(xa, cy, 40) and m.dentro_mapa(xb, cy, 40)):
			continue
		if any(m.es_agua(x, cy + dy) or m.pendiente(x, cy + dy) > 10 for x in range(int(xa), int(xb), 3) for dy in (-20, 0, 20)):
			continue
		if any(o is not e and o.y0 - 25 < cy < o.y1 + 25 and xa - 5 < o.centro()[0] < xb + 5 for o in m.edificios):
			continue
		return e, (xa, cy), (xb, cy)
	raise AssertionError("no hay casa de prueba")


def test_el_jeep_del_bot_rodea_la_casa_y_los_arboles_sin_chocar():
	from juego.ia.bots import Comandante
	sim = _sim()
	ia = Comandante(sim, "normal")
	m = sim.mapa
	e, a, b = _casa_con_sitio(m)
	cy = a[1]
	# Unos árboles en el camino, delante de la casa.
	for k, dy in enumerate((-3.0, 2.0, 6.0)):
		m.poner_obstaculo(Obstaculo(e.x0 - 14 - k * 2, cy + dy, 0.5, 8.0, "arbol", z=m.altura(e.x0 - 14, cy + dy)))
	jeep = next(v for v in sim.vehiculos.values() if datos.tipo_base(v.tipo) == "jeep")
	_poner(jeep, sim, a[0], a[1], 90.0)                  # mirando al este, a la casa
	s = _subir(sim, jeep)
	c = _cerebro(ia, s, b)
	eventos = _conducir(sim, ia, [(s, c)], 60, hasta=lambda: math.dist(jeep.pos[:2], b) < 12)
	assert not _choques(eventos, jeep.id), _choques(eventos, jeep.id)
	assert not jeep.destruido and jeep.vida == jeep.vida_max
	assert math.dist(jeep.pos[:2], b) < 12                 # y llega al otro lado


def test_dos_jeeps_al_mismo_sitio_no_se_embisten():
	from juego.ia.bots import Comandante
	sim = _sim()
	ia = Comandante(sim, "normal")
	e, a, b = _casa_con_sitio(sim.mapa)
	# El mismo destino, 50 metros al sur de la casa, para que el camino sea recto y llano.
	jeeps = [v for v in sim.vehiculos.values() if datos.tipo_base(v.tipo) == "jeep"][:2]
	assert len(jeeps) == 2
	y = a[1] - 30
	destino = (b[0], y)
	_poner(jeeps[0], sim, a[0] + 10, y, 90.0)              # el de delante
	_poner(jeeps[1], sim, a[0] - 2, y, 90.0)               # el de detrás, pegado
	pilotos = []
	for v in jeeps:
		s = _subir(sim, v)
		pilotos.append((s, _cerebro(ia, s, destino)))
	eventos = _conducir(sim, ia, pilotos, 40)
	assert not [x for x in _choques(eventos) if x.get("contra") == "vehiculo"]
	assert all(not v.destruido and v.vida == v.vida_max for v in jeeps)
	assert all(math.dist(v.pos[:2], destino) < 30 for v in jeeps)


def test_atascado_cuenta_lo_que_se_aleja_no_la_velocidad():
	"""Ir y venir marcha atrás contra el mismo árbol ya no pone a cero el reloj del atasco."""
	from types import SimpleNamespace

	from juego.ia.bots import Comandante
	ia = SimpleNamespace(sim=SimpleNamespace(t=0.0), ATASCO_S=Comandante.ATASCO_S)
	c = SimpleNamespace(llegado=False)
	v = SimpleNamespace(velocidad=4.0, id=3, pos=[100.0, 100.0, 0.0])
	atascado = False
	for i in range(int(25 * 30)):
		ia.sim.t = i / 30
		v.pos[0] = 100.0 + 2.0 * math.sin(i / 20)          # adelante y atrás, sin alejarse
		v.velocidad = 4.0 * math.cos(i / 20)
		atascado = atascado or Comandante._atascado(ia, c, v)
	assert atascado


def test_los_tanques_aplastan_abetos_y_bambu():
	from juego.simulacion.vehiculos_fisica import APLASTA_ORUGA
	assert {"arbol", "abeto", "bambu", "palmera"} <= set(APLASTA_ORUGA)


def test_los_arboles_encarecen_las_rutas_de_vehiculo():
	from juego.mundo.navegacion import Navegacion
	sim = _sim()
	m = sim.mapa
	e, a, b = _casa_con_sitio(m)
	nav = Navegacion(m)
	costes = nav._coste_celda("rueda")
	i = nav.celda(a[0], a[1])
	i = next((i[0] + dx, i[1] + dy) for dx in range(-6, 7) for dy in range(-6, 7)
			 if costes[(i[1] + dy) * nav.n + i[0] + dx] < 2.5)      # una celda abierta y sin nada cerca
	antes = costes[i[1] * nav.n + i[0]]
	a_pie = nav._coste_celda("pie")[i[1] * nav.n + i[0]]
	m.poner_obstaculo(Obstaculo(i[0] * nav.c, i[1] * nav.c, 0.5, 8.0, "arbol", z=0.0))
	nav = Navegacion(m)
	costes = nav._coste_celda("rueda")
	assert antes < costes[i[1] * nav.n + i[0]] < float("inf")   # más caro, pero no cerrado
	assert nav._coste_celda("pie")[i[1] * nav.n + i[0]] == a_pie            # a pie, un árbol no estorba


# ---------------------------------------------------------------------- helicóptero de los bots
def test_el_huey_del_bot_despega_vuela_y_se_posa_cerca_de_la_bandera():
	from juego.ia.bots import Comandante
	sim = _sim(naciones={"A": "eeuu_vietnam", "B": "vietnam_norte"})
	ia = Comandante(sim, "normal")
	huey = next(v for v in sim.vehiculos.values() if v.tipo == "uh1_huey")
	piloto = _subir(sim, huey, 0, "Piloto")
	for k in (3, 4):                                       # dos pasajeros que saltarán en la bandera
		_subir(sim, huey, k, f"Pasajero {k}")
	bandera = min((b for b in sim.banderas if b["dueño"] != huey.equipo),
				  key=lambda b: math.dist(b["pos"][:2], huey.pos[:2]))
	destino = (bandera["pos"][0], bandera["pos"][1])
	c = _cerebro(ia, piloto, destino)
	c.t_posado = 10.0                                       # listo para despegar
	aterrizajes = []

	def posado_cerca():
		return huey.en_suelo and math.dist(huey.pos[:2], destino) < 180 and sim.t > 5

	eventos = _conducir(sim, ia, [(piloto, c)], 150, hasta=posado_cerca)
	aterrizajes = [e for e in eventos if e["tipo"] == "aterrizaje"]
	assert any(e["tipo"] == "despegue" for e in eventos)
	assert not huey.destruido and not _choques(eventos, huey.id)
	assert aterrizajes and huey.en_suelo
	assert math.dist(huey.pos[:2], destino) < 180
	assert sim.mapa.pendiente(huey.pos[0], huey.pos[1]) < 10 and not sim.mapa.es_agua(huey.pos[0], huey.pos[1])


def test_partida_de_bots_con_pocos_choques():
	"""Una partida corta con bots en un mapa con jeeps, blindados, tanques y helicópteros: casi ningún choque de los
	vehículos de tierra y ningún helicóptero estrellado con su piloto a los mandos (antes, unos 80 choques en 15 minutos)."""
	from juego.ia.bots import Comandante
	sim = _sim("v_ia_drang")
	ia = Comandante(sim, "normal", semilla=13)
	ia.crear_bots("A", 12)
	ia.crear_bots("B", 12)
	en_tierra, helicopteros = [], []
	pilotado = {}
	for _ in range(int(240 / PASO)):
		sim.paso(PASO)
		for e in sim.sacar_eventos():
			v = sim.vehiculos.get(e.get("vehiculo"))
			if e["tipo"] != "vehiculo_choque" or v is None:
				continue
			if v.categoria in ("tierra", "agua"):
				en_tierra.append((v.tipo, e.get("contra")))
			elif v.datos.get("locomocion") == "helicoptero" and pilotado.get(v.id):
				helicopteros.append((v.tipo, e.get("contra")))
		pilotado = {v.id: v.asientos[0].ocupante is not None for v in sim.vehiculos.values() if v.asientos}
	assert len(en_tierra) <= 4, en_tierra
	assert not helicopteros, helicopteros
