"""1.4.7 (foro, Def-Leppard): granadas con su alcance, su espoleta y su radio reales (FM 3-23.30 y fichas históricas),
lanzadas hacia el blanco elegido, que ruedan al caer, el parapeto de los nidos y la distancia de armado del M79."""
import math

import pytest


def _soldado(sim, postura="pie", granada="mk2"):
	from juego.simulacion.entidades import Ranura
	s = sim.añadir_soldado("Jugador", "A", False, "asalto")
	sim.aparecer(s, "", "asalto")
	b = sim.mapa.bases["A"]["pos"]
	x, y = b[0] + 300, b[1]
	s.pos = [x, y, sim.mapa.altura(x, y)]
	s.postura = postura
	s.ranuras = [Ranura(granada, 1, 5)]
	s.arma_actual = 0
	sim.banderas.clear()
	return s


def _caida(sim, s, destino=None):
	"""Lanza y devuelve dónde cae la granada (evento granada_cae) y si estalla."""
	from juego.simulacion import armas_sim
	sim.sacar_eventos()
	armas_sim.lanzar_granada_rapida(sim, s, destino)
	cae = None
	for _ in range(30 * 8):
		sim.paso()
		for e in sim.sacar_eventos():
			if e.get("tipo") == "granada_cae" and cae is None:
				cae = e["pos"]
	return cae


def test_datos_reales_de_las_granadas():
	from juego.simulacion import datos
	assert datos.arma("mk2")["alcance_lanzamiento"] == 30 and datos.arma("mk2")["mecha"] == 4.5
	assert datos.arma("m26_granada")["alcance_lanzamiento"] == 40
	assert datos.arma("stielhandgranate")["alcance_lanzamiento"] == 40       # la de mango llega más lejos
	assert datos.arma("srcm_35").get("impacto") is True                       # espoleta de percusión
	assert datos.arma("m79")["armado_min"] == 14


@pytest.mark.parametrize("distancia", [12, 20, 28])
def test_la_granada_cae_cerca_del_blanco(sim_valle, distancia):
	sim = sim_valle
	s = _soldado(sim)
	o = s.ojos
	destino = (o[0] + distancia, o[1], sim.mapa.altura(o[0] + distancia, o[1]))
	cae = _caida(sim, s, destino)
	assert cae is not None
	assert math.dist(cae[:2], destino[:2]) < 6.0, (distancia, cae, destino)   # FM: acierto si estalla a menos de 5 m


@pytest.mark.parametrize("postura, maximo", [("pie", 30), ("agachado", 24), ("tumbado", 15)])
def test_tumbado_llega_menos_lejos(sim_valle, postura, maximo):
	sim = sim_valle
	s = _soldado(sim, postura)
	o = s.ojos
	destino = (o[0] + 80, o[1], sim.mapa.altura(o[0] + 80, o[1]))               # muy lejos: llega a su máximo
	cae = _caida(sim, s, destino)
	d = math.dist(cae[:2], o[:2])
	assert maximo * 0.75 < d < maximo * 1.3, (postura, d)


def test_la_de_percusion_estalla_al_caer(sim_valle):
	from juego.simulacion import armas_sim
	sim = sim_valle
	s = _soldado(sim, granada="srcm_35")
	o = s.ojos
	sim.sacar_eventos()
	armas_sim.lanzar_granada_rapida(sim, s, (o[0] + 15, o[1], sim.mapa.altura(o[0] + 15, o[1])))
	t_cae = t_exp = None
	for i in range(30 * 6):
		sim.paso()
		for e in sim.sacar_eventos():
			if e.get("tipo") == "granada_cae" and t_cae is None:
				t_cae = i
			if e.get("tipo") == "explosion" and t_exp is None:
				t_exp = i
	assert t_cae is not None and t_exp is not None and t_exp - t_cae <= 2


def test_el_parapeto_del_nido_protege_salvo_si_cae_dentro():
	from types import SimpleNamespace

	from juego.simulacion import armas_sim
	daños = []
	nido = SimpleNamespace(pos=[0.0, 0.0, 0.0], categoria="fijo", datos={"radio": 1.5, "alto": 1.2, "asientos": [{}]}, destruido=True)
	tirador = SimpleNamespace(id=1, vivo=True, vehiculo=7, asiento=0, pos=[0.0, 0.0, 0.0], pecho=(0.0, 0.0, 1.2))
	sim = SimpleNamespace(
		soldados={1: tirador}, vehiculos={7: nido}, objetivos={}, tuneles=None, t=0.0,
		mapa=SimpleNamespace(es_agua=lambda x, y: False, vision=lambda a, b: True),
		evento=lambda *a, **k: None, dañar_soldado=lambda o, d, *a: daños.append(d))
	armas_sim.explosion(sim, [3.0, 0.0, 0.2], 8.0, 100.0, 0.0, None, "mk2", arma_d={})     # fuera, a 3 m
	armas_sim.explosion(sim, [0.5, 0.0, 0.2], 8.0, 100.0, 0.0, None, "mk2", arma_d={})     # dentro del nido
	assert daños[0] < daños[1] / 3


def test_el_m79_no_estalla_a_quemarropa(sim_valle):
	from juego.simulacion.entidades import Proyectil
	from juego.simulacion import armas_sim
	sim = sim_valle
	s = _soldado(sim)
	o = s.ojos
	# Un proyectil de M79 que choca contra el suelo a pocos metros.
	p = Proyectil(sim.nuevo_id(), "m79", [o[0], o[1], o[2]], [76.0 * 0.6, 0.0, -76.0 * 0.8], s.id, s.equipo)
	sim.proyectiles[p.id] = p
	sim.sacar_eventos()
	for _ in range(10):
		armas_sim.paso_proyectiles(sim, 1 / 30)
	tipos = [e["tipo"] for e in sim.sacar_eventos()]
	assert "sin_armar" in tipos and "explosion" not in tipos
