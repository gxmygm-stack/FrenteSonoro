"""1.4.11 (foro, tyrion-lannister): reparación realista, opcional. Con la caja de herramientas cada pieza rota lleva su
trabajo (las orugas, 8 segundos manteniendo la llave) y suena distinta; el casco se repara a un tercio de la velocidad.
Sin la opción, todo sigue como antes."""
from juego.simulacion import armas_sim, blindaje, datos


def _sim(realista):
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	return Simulacion(m, modos.crear("conquista"), {"tickets": 100, "reparacion_realista": realista}, semilla=3)


def _ingeniero_y_carro(sim):
	carro = next(v for v in sim.vehiculos.values() if v.datos.get("locomocion") == "oruga" and not v.destruido)
	s = sim.añadir_soldado("Ingeniero", carro.equipo or "A", True, "ingeniero")
	sim.aparecer(s, "", "ingeniero")
	s.pos = [carro.pos[0] + float(carro.datos.get("radio", 2)) + 1.0, carro.pos[1], carro.pos[2]]
	return s, carro


def _reparar(sim, s, veces):
	d = datos.arma("reparacion")
	ev = []
	for _ in range(veces):
		sim.eventos.clear()
		armas_sim._herramienta(sim, s, "reparacion", d)
		ev += sim.sacar_eventos()
		sim.t += 1.0
	return ev


def test_las_orugas_llevan_su_trabajo_y_la_caja_se_abre():
	sim = _sim(True)
	s, carro = _ingeniero_y_carro(sim)
	assert blindaje.romper(sim, carro, "orugas")
	carro.vida = carro.vida_max * 0.5
	ev = _reparar(sim, s, 3)
	assert any(e["tipo"] == "caja_herramientas" for e in ev)
	assert "orugas" in carro.subsistemas                      # a los 3 segundos siguen rotas
	rep = [e for e in ev if e["tipo"] == "reparar"]
	assert rep[-1]["fase"] == "orugas" and 30 <= rep[-1]["progreso"] < 100
	ev = _reparar(sim, s, 5)
	assert "orugas" not in carro.subsistemas                  # a los 8, arregladas
	assert any(e["tipo"] == "reparar" and e["fase"] == "orugas" and e["progreso"] == 100 for e in ev)
	assert any(e["tipo"] == "subsistema_reparado" and e["parte"] == "orugas" for e in ev)
	# Sin piezas rotas, el casco a un tercio: 40 × 0,35 = 14 puntos por segundo.
	antes = carro.vida
	_reparar(sim, s, 1)
	assert abs(carro.vida - antes - 14.0) < 0.01


def test_sin_la_opcion_todo_como_antes():
	sim = _sim(False)
	s, carro = _ingeniero_y_carro(sim)
	assert blindaje.romper(sim, carro, "orugas")
	carro.vida = carro.vida_max * 0.5
	antes = carro.vida
	ev = _reparar(sim, s, 1)
	assert "orugas" not in carro.subsistemas                  # al momento
	assert abs(carro.vida - antes - 40.0) < 0.01
	assert not any(e["tipo"] == "caja_herramientas" for e in ev)


def test_cada_pieza_suena_distinta_y_se_dice():
	from juego.interfaz.juego import PIEZAS_REPARACION
	assert set(PIEZAS_REPARACION) == set(armas_sim.TRABAJO_PIEZA)
