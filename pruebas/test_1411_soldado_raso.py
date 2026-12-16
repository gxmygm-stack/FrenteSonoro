"""1.4.11 (GitHub, issue 18, MichalBrajer123): misiones de soldado raso. Manda un bot con nombre que va hacia cada
objetivo, da las órdenes y espera a quien juega; los objetivos se cumplen igual aunque el jefe caiga."""
import math

from juego.simulacion import modos


def _partida(mision):
	from juego.ia.bots import Comandante
	from juego.mundo import catalogo
	from juego.simulacion.simulacion import Simulacion
	sim = Simulacion(catalogo.construir(mision["ficha_mapa"]), None, {"tickets": 200, "dificultad": "facil"}, semilla=11)
	ia = Comandante(sim, "facil", semilla=13)
	eq = mision["equipo_jugador"]
	otro = "A" if eq == "B" else "B"
	j = sim.añadir_soldado("Jugador", eq, False, "asalto")
	j.escuadra = 1
	ia.crear_bots(eq, int(mision["bots"][eq]) - 1, escuadra_jugador=1, con_jugador=j.id)
	ia.crear_bots(otro, int(mision["bots"][otro]))
	m = modos.crear("mision", mision)
	sim.poner_modo(m)
	m.jugador_id = j.id
	sim.aparecer(j, "", "asalto")
	return sim, m, j


def test_felek_guia_hasta_la_puerta_de_gesiowka():
	from juego.simulacion import campanas
	from juego.simulacion.simulacion import PASO
	c = next((x for x in campanas.listar() if x["id"] == "res_63_dias"), None)
	if c is None:
		import pytest
		pytest.skip("el mod «La resistencia» no está activo")
	mision = c["misiones"][1]
	assert mision["soldado_raso"]["jefe"] == "«Felek»"
	sim, m, j = _partida(mision)
	eventos = []
	evento = sim.evento

	def anotar(t, **k):
		eventos.append(t)
		return evento(t, **k)
	sim.evento = anotar
	pasos = 0
	while sim.t < 420 and (m.actual == 0 or eventos.count("orden_jefe") < 2) and not sim.terminada:
		if pasos % 30 == 0 and m.jefe_id is not None and m.jefe_sigue():
			jf = sim.soldados[m.jefe_id]
			j.pos = [jf.pos[0] - 3, jf.pos[1] - 3, jf.pos[2]]      # quien juega sigue la baliza hasta el jefe
		sim.paso(PASO)
		pasos += 1
	assert "jefe" in eventos and eventos.count("orden_jefe") >= 2
	assert m.actual >= 1                                          # han llegado a la calle de la puerta
	assert sim.soldados[m.jefe_id].nombre == "«Felek»"


def test_si_el_jefe_cae_manda_otro():
	from juego.simulacion import campanas
	c = next((x for x in campanas.listar() if x["id"] == "res_63_dias"), None)
	if c is None:
		import pytest
		pytest.skip("el mod «La resistencia» no está activo")
	sim, m, j = _partida(c["misiones"][1])
	from juego.simulacion.simulacion import PASO
	for _ in range(int(3 / PASO)):
		sim.paso(PASO)
	primero = m.jefe_id
	sim.matar(sim.soldados[primero], None, "bala")
	for _ in range(int(3 / PASO)):
		sim.paso(PASO)
	assert m.jefe_id is not None and m.jefe_id != primero and sim.soldados[m.jefe_id].vivo
