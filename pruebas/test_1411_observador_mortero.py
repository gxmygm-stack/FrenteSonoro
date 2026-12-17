"""1.4.11 (foro, Def-Leppard): un observador con prismáticos para el mortero. Quien marca enemigos con los prismáticos
deja un punto para los morteros de su equipo; el mortero tira a ese punto si mira más o menos hacia él, el observador
corrige cada impacto (largo, corto, a un lado) y el tiro se afina."""
import math

from juego.simulacion import armas_sim, datos
from juego.mundo import geometria as geo


def _sim():
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	return Simulacion(m, modos.crear("conquista"), {"tickets": 100, "viento": [0.0, 0.0]}, semilla=7)


def _soldado(sim, nombre, equipo, x, y):
	s = sim.añadir_soldado(nombre, equipo, True, "asalto")
	sim.aparecer(s, "", "asalto")
	s.pos = [x, y, sim.mapa.altura(x, y)]
	s.postura = "pie"
	return s


def _disparar_y_esperar(sim, s, rumbo):
	d = datos.arma("mortero")
	sim.eventos.clear()
	armas_sim._disparar_mortero(sim, s, [s.pos[0], s.pos[1], s.pos[2] + 1.0], rumbo, d, "mortero")
	for _ in range(30 * 20):
		armas_sim.paso_proyectiles(sim, 1 / 30)
		sim.t += 1 / 30
		if not sim.proyectiles:
			break
	return sim.sacar_eventos()


def test_los_prismaticos_dejan_un_punto_y_el_mortero_tira_a_el(monkeypatch):
	sim = _sim()
	cx, cy = sim.mapa.bases["A"]["pos"][:2]
	observador = _soldado(sim, "Kowalski", "A", cx, cy)
	mortero = _soldado(sim, "Nowak", "A", cx + 10, cy)
	enemigo = _soldado(sim, "Enemigo", "B", cx + 30, cy + 150)
	monkeypatch.setattr(sim, "visible_para", lambda a, b: True)
	observador.rumbo = geo.rumbo_hacia(cx, cy, enemigo.pos[0], enemigo.pos[1])
	assert armas_sim.marcar_enemigos(sim, observador, 30, 600, "prismaticos") == 1
	obs = armas_sim.observacion(sim, "A")
	assert obs is not None and math.dist(obs["pos"][:2], enemigo.pos[:2]) < 1

	# Mirando 25 grados a un lado del blanco: tira al punto del observador, no a 120 m delante.
	enemigo.vivo = False                         # que no cuente como «enemigo delante»
	rumbo_blanco = geo.rumbo_hacia(mortero.pos[0], mortero.pos[1], enemigo.pos[0], enemigo.pos[1])
	ev = _disparar_y_esperar(sim, mortero, rumbo_blanco + 25)
	disparo = next(e for e in ev if e["tipo"] == "mortero")
	assert disparo["observador"] == "Kowalski"
	assert abs(disparo["distancia"] - math.dist(mortero.pos[:2], enemigo.pos[:2])) < 2
	corr = next((e for e in ev if e["tipo"] == "observador"), None)
	assert corr is not None and corr["para"] == mortero.id and corr["nombre"] == "Kowalski"
	assert math.hypot(corr["largo"], corr["lado"]) < 40

	# Cada disparo al mismo punto se afina: los últimos caen más cerca que el error máximo del primero.
	errores = []
	for _ in range(6):
		ev = _disparar_y_esperar(sim, mortero, rumbo_blanco)
		c = next(e for e in ev if e["tipo"] == "observador")
		errores.append(math.hypot(c["largo"], c["lado"]))
	assert sum(errores[-3:]) / 3 < 15, errores


def test_sin_observador_o_mirando_a_otro_lado_tira_como_siempre():
	sim = _sim()
	cx, cy = sim.mapa.bases["A"]["pos"][:2]
	mortero = _soldado(sim, "Nowak", "A", cx, cy)
	ev = _disparar_y_esperar(sim, mortero, 0.0)
	disparo = next(e for e in ev if e["tipo"] == "mortero")
	assert "observador" not in disparo and not any(e["tipo"] == "observador" for e in ev)
	# Con observador pero mirando a 90 grados del punto: tampoco.
	sim.__dict__["observacion"] = {"A": {"pos": [cx, cy + 150, 0.0], "hasta": sim.t + 60, "quien": -1, "nombre": "X", "disparos": 0}}
	ev = _disparar_y_esperar(sim, mortero, 90.0)
	assert "observador" not in next(e for e in ev if e["tipo"] == "mortero")


def test_la_correccion_se_dice_desde_el_mortero():
	from juego.interfaz.juego import PantallaJuego
	assert PantallaJuego._correccion_observador({"largo": 22, "lado": -6, "nombre": "Kowalski"}) == "Kowalski: largo, 22 metros; 6 a la izquierda."
	assert PantallaJuego._correccion_observador({"largo": -12, "lado": 2, "nombre": ""}) == "Observador: corto, 12 metros."
	assert PantallaJuego._correccion_observador({"largo": 3, "lado": -2, "nombre": ""}) == "Observador: en el blanco."


def test_el_bot_con_prismaticos_hace_de_observador(monkeypatch):
	from juego.ia.bots import Cerebro, Comandante
	sim = _sim()
	cx, cy = sim.mapa.bases["A"]["pos"][:2]
	bot = sim.añadir_soldado("Explorador", "A", True, "reconocimiento")
	sim.aparecer(bot, "", "reconocimiento")
	bot.pos = [cx, cy, sim.mapa.altura(cx, cy)]
	enemigo = _soldado(sim, "Enemigo", "B", cx + 20, cy + 200)
	monkeypatch.setattr(sim, "visible_para", lambda a, b: True)
	com = Comandante(sim)
	c = Cerebro(bot, com.rng)
	c.enemigo = enemigo.id
	com._observar(bot, c)
	obs = armas_sim.observacion(sim, "A")
	assert obs is not None and obs["quien"] == bot.id
	sim.__dict__["observacion"].clear()
	com._observar(bot, c)                        # dentro de los 40 s no vuelve a marcar
	assert armas_sim.observacion(sim, "A") is None
