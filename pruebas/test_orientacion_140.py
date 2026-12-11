"""Pruebas de la 1.4.0: orientación, avisos de combate, narración de la muerte y heridas."""
import math

import pygame

from juego.mundo import catalogo
from juego.simulacion import heridas, modos
from juego.simulacion.simulacion import PASO, Simulacion


def tecla(app, k, mod=0, u=""):
	app.paso(1 / 60, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode=u, scancode=0),
					  pygame.event.Event(pygame.KEYUP, key=k, mod=mod, unicode=u, scancode=0)])


def frames(app, n, dt=1 / 60):
	for _ in range(n):
		app.paso(dt, [])


def _partida(app):
	from juego.interfaz import partida
	partida.iniciar_local(app, catalogo.ficha("valle_del_trigo"), "conquista", bots=4)
	frames(app, 10)
	juego = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	juego.aparecer("base", "asalto")
	frames(app, 30)
	while type(app.pila[-1]).__name__ != "PantallaJuego":
		app.quitar(app.pila[-1])
	return juego


def test_acciones_de_orientacion_sin_fallos(app_robot):
	app = app_robot
	fallos = []
	app.fallo = lambda que: fallos.append(que)
	juego = _partida(app)
	assert juego.yo.get("vivo")
	for aid in ("donde", "describir_zona", "girar_cardinal", "baston", "radar_enemigos", "radar_objetos", "contactos", "estado", "ultima_muerte", "vendar"):
		n = len(app.voz.registro)
		juego._accion(aid, "pie")
		frames(app, 30)
		assert not fallos, (aid, fallos)
		if aid not in ("baston", "vendar"):
			assert len(app.voz.registro) > n, aid
	# Giro cardinal: queda mirando a un punto cardinal.
	r = juego.rumbo_local % 90
	assert min(r, 90 - r) < 1.0
	# Escáner direccional: se abre, apunta y se cierra.
	juego._accion("escaner_direccional", "pie")
	assert type(app.pila[-1]).__name__ == "EscanerDireccional"
	tecla(app, pygame.K_RIGHT)
	assert "derecha" in app.voz.registro[-1] or "delante" in app.voz.registro[-1]
	tecla(app, pygame.K_ESCAPE)
	assert type(app.pila[-1]).__name__ == "PantallaJuego"
	assert not fallos


def test_narracion_de_la_muerte(app_robot):
	app = app_robot
	juego = _partida(app)
	p = juego.yo["pos"]
	e = {"tipo": "muerte", "victima": juego.jid, "asesino": 999, "asesino_nombre": "Cabo Pérez", "arma": "kar98k", "clase_asesino": "reconocimiento",
		 "desde": [p[0] + 100, p[1], p[2]], "pos": list(p)}
	texto = juego.orient.narrar_muerte(e)
	assert "Cabo Pérez" in texto and "100" in texto and "este" in texto


def test_hemorragia_vendaje_y_herido_grave():
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	sim = Simulacion(m, modos.crear("conquista"), {"tickets": 100, "heridas": True}, semilla=1)
	a = sim.añadir_soldado("Uno", "A", False, "asalto")
	b = sim.añadir_soldado("Dos", "B", True, "asalto")
	medico = sim.añadir_soldado("Tres", "A", True, "medico")
	for s in (a, b, medico):
		sim.aparecer(s, "", "")
	sim.dañar_soldado(a, 20, b, "kar98k", b.pos)
	assert a.sangrado > 0
	vida = a.vida
	for _ in range(int(1 / PASO)):
		sim.paso(PASO)
	assert a.vida < vida                         # sangra
	heridas.vendar(sim, a)
	for _ in range(int(3.5 / PASO)):
		sim.paso(PASO)
	assert a.sangrado == 0                       # vendado
	sim.dañar_soldado(a, a.vida + 5, b, "kar98k", b.pos)
	assert a.vivo and a.incapacitado            # herido grave, no muerto
	# Un compañero lo agarra y lo arrastra.
	medico.pos = [a.pos[0] + 1.0, a.pos[1], a.pos[2]]
	medico.agarrar_a = a.id                      # un bot agarra al herido que ha decidido rescatar (1.4.5)
	assert heridas.usar(sim, medico)
	assert a.arrastrado_por == medico.id
	heridas.curar(sim, a)
	assert not a.incapacitado and a.vida >= 30
	# Sin nadie que lo levante, muere al acabarse el tiempo.
	sim.dañar_soldado(a, a.vida + 5, b, "kar98k", b.pos)
	assert a.incapacitado
	for _ in range(int(30 / PASO)):
		sim.paso(PASO)
		if not a.vivo:
			break
	assert not a.vivo


def test_sin_heridas_se_muere_al_momento():
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	sim = Simulacion(m, modos.crear("conquista"), {"tickets": 100, "heridas": False}, semilla=1)
	a = sim.añadir_soldado("Uno", "A", False, "asalto")
	b = sim.añadir_soldado("Dos", "B", True, "asalto")
	for s in (a, b):
		sim.aparecer(s, "", "")
	sim.dañar_soldado(a, 200, b, "kar98k", b.pos)
	assert not a.vivo


def test_te_apuntan_y_te_han_visto():
	from juego.mundo import geometria as geo
	from juego.simulacion import avisos_jugador
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	sim = Simulacion(m, modos.crear("conquista"), {"tickets": 100}, semilla=1)
	a = sim.añadir_soldado("Uno", "A", False, "asalto")
	b = sim.añadir_soldado("Dos", "B", True, "reconocimiento")
	for s in (a, b):
		sim.aparecer(s, "", "")
	# Los dos en campo abierto, a 200 metros, el tirador mirando al jugador.
	x, y = m.tamano / 2, m.tamano / 2
	for _ in range(30):
		z = m.altura(x, y)
		if not m.es_agua(x, y) and m.edificio_en(x, y) is None and abs(m.altura(x + 200, y) - z) < 3:
			break
		x += 37
	a.pos = [x, y, m.altura(x, y)]
	b.pos = [x + 200, y, m.altura(x + 200, y)]
	b.rumbo = geo.rumbo_hacia(b.pos[0], b.pos[1], a.pos[0], a.pos[1])
	b.arma_actual = next(i for i, r in enumerate(b.ranuras) if (r.datos.get("arquetipo") == "precision" or "precision" in r.arma))
	r = avisos_jugador.calcular(sim, a)
	if m.vision(b.ojos, a.pecho):
		assert r["apuntado_desde"] is not None
	assert set(r) == {"visto", "visto_desde", "apuntado_desde"}
	assert math.isclose(len(r), 3)
