"""1.4.11 (foro, Def-Leppard): Control+K se queda con la obra que te dijo, aunque al acercarte otra quede más cerca, y
la baliza te lleva; y el M16 con cargador de 30 en las batallas desde 1970."""
import math

from pruebas.test_frente_140 import _accion, _pasos, _sim, _soldado


def _avisos(ev, motivo):
	return [e for e in ev if e["tipo"] == "logistica_aviso" and e["motivo"] == motivo]


def test_la_obra_indicada_no_cambia_al_acercarse_a_otra():
	sim = _sim()
	lg = sim.frente.logistica
	ing = _soldado(sim, "A", "ingeniero")
	_accion(sim, ing, "construir")
	ev = _pasos(sim, 0.2)
	(primera,) = _avisos(ev, "obra_lejos")[:1]
	elegida = next(o for o in lg.obras if o["nombre"] == primera["nombre"] and o["pos"][:2] == primera["pos"][:2])
	# Otra obra pendiente cualquiera: me pongo a 10 metros de ella, más cerca que de la elegida.
	otra = next(o for o in lg.obras if o is not elegida and not o["hecha"] and math.dist(o["pos"][:2], elegida["pos"][:2]) > 20)
	ing.pos = [otra["pos"][0] + 10, otra["pos"][1], sim.mapa.suelo(otra["pos"][0] + 10, otra["pos"][1])[0]]
	_accion(sim, ing, "construir")
	ev = _pasos(sim, 0.2)
	(seg,) = _avisos(ev, "obra_lejos")[:1]
	assert seg["nombre"] == elegida["nombre"] and seg["pos"][:2] == elegida["pos"][:2]
	# Junto a ella, construye esa.
	x, y = elegida["pos"][0] + 1.0, elegida["pos"][1]
	ing.pos = [x, y, sim.mapa.suelo(x, y)[0]]
	_accion(sim, ing, "construir")
	ev = _pasos(sim, 60)
	assert elegida["hecha"], [(e["tipo"], e.get("motivo"), e.get("nombre")) for e in ev if e["tipo"].startswith(("obra", "logistica"))][:8]
	assert any(e["tipo"] == "obra_terminada" and e["id"] == elegida["id"] for e in ev)


def test_si_estas_junto_a_otra_obra_construyes_esa():
	sim = _sim()
	lg = sim.frente.logistica
	ing = _soldado(sim, "A", "ingeniero")
	_accion(sim, ing, "construir")
	_pasos(sim, 0.2)
	elegida = next(o for o in lg.obras if o["id"] == ing.__dict__["obra_elegida"])
	otra = next(o for o in lg.obras if o is not elegida and not o["hecha"])
	ing.pos = [otra["pos"][0] + 1.0, otra["pos"][1], sim.mapa.suelo(otra["pos"][0] + 1.0, otra["pos"][1])[0]]
	_accion(sim, ing, "construir")
	ev = _pasos(sim, 0.3)
	assert any(e["tipo"] == "obra_empieza" and e["nombre"] == otra["nombre"] for e in ev)


# ---------------------------------------------------------------------- M16 con cargador de 30 (Def-Leppard)
def _sim_vietnam(mapa):
	from juego.interfaz.partida import poner_naciones
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion
	f = poner_naciones(dict(catalogo.ficha(mapa)), {"A": "eeuu_vietnam", "B": "vietnam_norte"})
	sim = Simulacion(catalogo.construir(f), None, {"tickets": 100}, semilla=3)
	sim.poner_modo(modos.crear("conquista"))
	return sim


def _fusil(sim):
	s = sim.añadir_soldado("P", "A", False, "asalto")
	sim.aparecer(s, "base", "asalto")
	return next((r for r in s.ranuras if r.arma.startswith("m16")), None)


def _ranura(sim, clase, prefijo, equipo="A"):
	s = sim.añadir_soldado("P", equipo, False, clase)
	sim.aparecer(s, "base", clase)
	return next((r for r in s.ranuras if r.arma.startswith(prefijo)), None)


def test_el_m16_del_fusilero_sigue_con_20_y_el_comando_lleva_30_desde_1970():
	"""Investigado (adjuntos/investigacion_vietnam_1411.md): el cargador de 30 lo llevaron en Vietnam casi solo las fuerzas
	especiales; el de 20 fue el normal toda la guerra."""
	from juego.simulacion import datos
	antes, despues = _sim_vietnam("v_hamburger_hill"), _sim_vietnam("v_an_loc")       # mayo de 1969 y abril de 1972
	assert _ranura(antes, "asalto", "m16").cargador == 20 and _ranura(despues, "asalto", "m16").cargador == 20
	assert _ranura(antes, "comando", "xm177").arma == "xm177"
	x = _ranura(despues, "comando", "xm177")
	assert x.arma == "xm177_30" and x.cargador == 30
	assert datos.arma_de_fecha("xm177", "1969-12-31") == "xm177" and datos.arma_de_fecha("xm177", "") == "xm177"


def test_los_marines_llevan_el_m14_hasta_la_primavera_de_1967():
	from juego.interfaz.partida import poner_naciones
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion

	def sim(mapa):
		f = poner_naciones(dict(catalogo.ficha(mapa)), {"A": "usmc_vietnam", "B": "viet_cong"})
		s = Simulacion(catalogo.construir(f), None, {"tickets": 100}, semilla=3)
		s.poner_modo(modos.crear("conquista"))
		return s
	starlite = _ranura(sim("v_starlite"), "asalto", "m1")          # agosto de 1965
	dai_do = _ranura(sim("v_dai_do"), "asalto", "m1")              # abril de 1968
	assert starlite.arma == "m14" and dai_do.arma == "m16a1_usmc" and dai_do.cargador == 20
