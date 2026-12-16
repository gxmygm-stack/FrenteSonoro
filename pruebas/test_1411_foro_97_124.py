"""1.4.11: lo del foro, mensajes 97 a 124."""
from types import SimpleNamespace

from juego.interfaz import tutoriales


def test_en_la_intercepcion_del_303_despegan_los_dos_bandos():
	"""Def-Leppard: en «Los del 303» no había enemigos; no despegaba ningún avión, de ningún bando."""
	from juego.ia.bots import Comandante
	from juego.mundo import catalogo
	from juego.simulacion import campanas, modos
	from juego.simulacion.simulacion import PASO, Simulacion
	c = next(x for x in campanas.listar() if x["id"] == "pl_303")
	mision = c["misiones"][0]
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
	while sim.t < 60:
		sim.paso(PASO)
	en_el_aire = {e: sum(1 for v in sim.vehiculos.values() if v.equipo == e and v.categoria == "aire" and not v.en_suelo and not v.destruido)
				  for e in ("A", "B")}
	assert en_el_aire[otro] >= 2 and en_el_aire[eq] >= 1, en_el_aire


def test_el_ultimo_paso_del_tutorial_de_armas_acaba_al_pulsar_r():
	"""jere25: con el cargador lleno o la granada en la mano, la R no recarga y el paso no acababa nunca."""
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == "armas")
	cumple = d["pasos"][-1][-1]
	t = SimpleNamespace(cuenta={}, veces_paso={})
	assert not cumple(None, t)
	t.veces_paso["recargar"] = 1
	assert cumple(None, t)

