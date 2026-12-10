"""Reglas de la partida: aparición, clases, munición, daño, banderas, tickets, vehículos, asientos, aviones y bots."""
import math

from juego.simulacion import datos, modos
from juego.simulacion.entidades import Entrada
from juego.simulacion.simulacion import PASO, Simulacion


def pasos(sim, n, sid=None, e=None):
	for _ in range(n):
		if sid is not None and e is not None:
			sim.entrada(sid, Entrada(**e))
		sim.paso(PASO)


def aparecer(sim, s, punto="base", clase="asalto"):
	s.t_muerte = -99
	assert sim.aparecer(s, punto, clase)


def test_cinco_clases_y_diez_arquetipos():
	clases = datos.clases()
	assert set(datos.ORDEN_CLASES) <= set(clases)
	arquetipos = {datos.arma(a).get("arquetipo") for c in clases.values() for a in c["armas"]}
	for a in ("fusil", "subfusil", "ametralladora", "precision", "pistola", "granada", "antitanque", "mina", "reparacion", "botiquin"):
		assert a in arquetipos, a


def test_vehiculos_obligatorios():
	v = datos.vehiculos()
	for t in ("jeep", "blindado", "tanque", "caza", "bombardero", "lancha", "destructor", "portaaviones", "antiaereo", "artilleria"):
		assert t in v


def test_aparecer_y_clase(sim_valle):
	s = sim_valle.añadir_soldado("Prueba", "A", False)
	aparecer(sim_valle, s, "base", "medico")
	assert s.vivo and s.clase == "medico"
	assert any(r.arma == "botiquin" for r in s.ranuras)


def test_disparo_gasta_municion_y_recarga(sim_valle):
	s = sim_valle.añadir_soldado("Prueba", "A", False)
	aparecer(sim_valle, s)
	r = s.ranuras[0]
	antes = r.cargador
	sim_valle.entrada(s.id, Entrada(disparo=True))
	pasos(sim_valle, 1)
	assert r.cargador == antes - 1
	sim_valle.entrada(s.id, Entrada(acciones=["recargar"]))
	pasos(sim_valle, int(4 / PASO))
	assert r.cargador == int(datos.arma(r.arma)["cargador"])


def test_daño_muerte_y_ticket(sim_valle):
	a = sim_valle.añadir_soldado("A1", "A", False)
	b = sim_valle.añadir_soldado("B1", "B", False)
	aparecer(sim_valle, a)
	aparecer(sim_valle, b)
	tickets = sim_valle.tickets["B"]
	sim_valle.dañar_soldado(b, 150, a, "fusil", a.pos)
	assert not b.vivo and a.bajas == 1
	assert sim_valle.tickets["B"] == tickets - 1


def test_sin_fuego_amigo(sim_valle):
	a = sim_valle.añadir_soldado("A1", "A", False)
	c = sim_valle.añadir_soldado("A2", "A", False)
	aparecer(sim_valle, a)
	aparecer(sim_valle, c)
	sim_valle.dañar_soldado(c, 50, a, "fusil", a.pos)
	assert c.vida == 100


def test_captura_de_bandera(sim_valle):
	s = sim_valle.añadir_soldado("A1", "A", False)
	aparecer(sim_valle, s)
	i = next(i for i, b in enumerate(sim_valle.banderas) if b["dueño"] != "A")
	b = sim_valle.banderas[i]
	s.pos = [b["pos"][0], b["pos"][1], sim_valle.mapa.altura(*b["pos"])]
	pasos(sim_valle, int(40 / PASO))
	assert sim_valle.banderas[i]["dueño"] == "A"
	assert s.capturas == 1


def test_asiento_no_se_comparte(sim_valle):
	jeep = next(v for v in sim_valle.vehiculos.values() if datos.tipo_base(v.tipo) == "jeep")
	a = sim_valle.añadir_soldado("A1", "A", False)
	b = sim_valle.añadir_soldado("A2", "A", False)
	for s in (a, b):
		aparecer(sim_valle, s)
		s.pos = [jeep.pos[0] + 1, jeep.pos[1], jeep.pos[2]]
	sim_valle.entrada(a.id, Entrada(acciones=["usar"]))
	sim_valle.entrada(b.id, Entrada(acciones=["usar"]))
	pasos(sim_valle, 1)
	assert a.vehiculo == jeep.id and b.vehiculo == jeep.id
	assert a.asiento != b.asiento
	ocupantes = jeep.ocupantes()
	assert len(ocupantes) == len(set(ocupantes)) == 2
	sim_valle.entrada(a.id, Entrada(acciones=["usar"]))
	pasos(sim_valle, 1)
	assert a.vehiculo is None
	assert sim_valle.mapa.edificio_en(a.pos[0], a.pos[1]) is None


def test_jeep_avanza(sim_valle):
	jeep = next(v for v in sim_valle.vehiculos.values() if datos.tipo_base(v.tipo) == "jeep")
	a = sim_valle.añadir_soldado("A1", "A", False)
	aparecer(sim_valle, a)
	a.pos = list(jeep.pos)
	sim_valle.entrada(a.id, Entrada(acciones=["usar"]))
	pasos(sim_valle, 1)
	p0 = list(jeep.pos)
	pasos(sim_valle, int(3 / PASO), a.id, {"adelante": 1.0})
	assert math.dist(p0[:2], jeep.pos[:2]) > 5


def test_avion_despega(sim_valle):
	caza = next(v for v in sim_valle.vehiculos.values() if datos.tipo_base(v.tipo) == "caza")
	p = sim_valle.añadir_soldado("P", caza.equipo, False)
	aparecer(sim_valle, p)
	p.pos = list(caza.pos)
	sim_valle.entrada(p.id, Entrada(acciones=["usar"]))
	pasos(sim_valle, 1)
	assert p.vehiculo == caza.id
	for _ in range(int(20 / PASO)):
		cab = 0.8 if caza.velocidad > 45 else 0.0
		sim_valle.entrada(p.id, Entrada(adelante=1.0, cabeceo=cab))
		sim_valle.paso(PASO)
		if not caza.en_suelo:
			break
	assert not caza.en_suelo and not caza.destruido
	suelo = sim_valle.mapa.altura(caza.pos[0], caza.pos[1])
	pasos(sim_valle, int(3 / PASO), p.id, {"adelante": 1.0, "cabeceo": 0.3})
	assert caza.pos[2] > suelo + 5


def test_salto_en_paracaidas(sim_valle):
	caza = next(v for v in sim_valle.vehiculos.values() if datos.tipo_base(v.tipo) == "caza")
	p = sim_valle.añadir_soldado("P", caza.equipo, False)
	aparecer(sim_valle, p)
	p.pos = list(caza.pos)
	sim_valle.entrada(p.id, Entrada(acciones=["usar"]))
	pasos(sim_valle, 1)
	caza.en_suelo = False
	caza.pos[2] += 300
	caza.velocidad = 80
	caza.acelerador = 1
	sim_valle.entrada(p.id, Entrada(acciones=["usar"]))
	pasos(sim_valle, 1)
	assert p.vehiculo is None and p.cayendo == "libre"
	pasos(sim_valle, int(60 / PASO))
	assert p.vivo and p.cayendo == ""


def test_partida_con_bots_termina():
	from juego.ia.bots import Comandante
	from juego.mundo import catalogo
	m = catalogo.construir(catalogo.ficha("campo_instruccion"))
	sim = Simulacion(m, modos.crear("conquista"), {"tickets": 12}, semilla=2)
	ia = Comandante(sim, "dificil")
	ia.crear_bots("A", 6)
	ia.crear_bots("B", 6)
	for _ in range(int(600 / PASO)):
		sim.paso(PASO)
		if sim.terminada:
			break
	assert sim.terminada and sim.ganador in ("A", "B")


def test_mision_objetivos_en_orden(sim_valle):
	from juego.simulacion.generador_misiones import generar
	from juego.mundo import catalogo
	f = catalogo.ficha("valle_del_trigo")
	mision = generar(f, "asalto", "A", "normal", 1)
	modo = modos.Mision(mision)
	sim = Simulacion(sim_valle.mapa, None, {"tickets": 100})
	s = sim.añadir_soldado("J", "A", False)
	sim.poner_modo(modo)
	modo.jugador_id = s.id
	primero = modo.objetivo_actual()
	assert primero["tipo"] == "capturar"
	sim.banderas[primero["bandera"]]["dueño"] = "A"
	sim.paso(PASO)
	assert modo.actual == 1


def _sim_mision(plantilla, semilla=3):
	from juego.ia.bots import Comandante
	from juego.mundo import catalogo
	from juego.simulacion.generador_misiones import generar
	f = catalogo.ficha("valle_del_trigo")
	mision = generar(f, plantilla, "A", "normal", semilla)
	m = catalogo.construir(f)
	modo = modos.Mision(mision)
	sim = Simulacion(m, None, {"tickets": 200}, semilla=semilla)
	ia = Comandante(sim, "normal")
	s = sim.añadir_soldado("J", "A", False)
	ia.crear_bots("B", 8)
	sim.poner_modo(modo)
	modo.jugador_id = s.id
	aparecer(sim, s, clase="reconocimiento")
	return sim, modo, s


def test_hay_campanarios():
	from juego.mundo import catalogo
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	assert any(e.tipo == "iglesia" and e.plantas == 4 for e in m.edificios)


def test_mision_francotirador_puesto_y_contener():
	sim, modo, s = _sim_mision("francotirador")
	assert modo.objetivo_actual()["tipo"] == "puesto_tirador"
	sim.paso(PASO)
	e = modo._edificio
	assert e is not None and e.plantas >= 2
	x, y = e.escalera
	s.pos = [x, y, e.suelo_planta(e.plantas - 1)]
	pasos(sim, 3)
	assert modo.objetivo_actual()["tipo"] == "contener"
	pasos(sim, int(10 / PASO))
	assert any(g.orden and g.orden.get("tipo") == "atacar_pos" for g in sim.soldados.values() if g.equipo == "B")
	modo._bajas_jugador = 99
	pasos(sim, 2)
	assert modo.actual >= 2


def test_mision_contrafrancotirador():
	sim, modo, s = _sim_mision("contrafrancotirador")
	sim.paso(PASO)
	assert modo.objetivo_actual()["tipo"] == "contrafrancotirador"
	tir = [sim.soldados[i] for i in modo._tiradores]
	assert len(tir) == 3 and all(t.papel == "francotirador" and t.equipo == "B" for t in tir)
	assert any(t.pos[2] > sim.mapa.altura(t.pos[0], t.pos[1]) + 3 for t in tir)   # alguno está en lo alto
	pasos(sim, int(5 / PASO))
	for t in tir:
		t.vivo = False
	pasos(sim, 2)
	assert modo.objetivo_actual()["tipo"] == "capturar"
