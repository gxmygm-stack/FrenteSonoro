"""La interfaz con un robot: menús, partida, teclas de información, voz con prioridades y teclado sin choques."""
import time

import pygame

from juego.interfaz.teclado import Teclado
from juego.interfaz.voz import Voz


def tecla(app, k, mod=0, u=""):
	app.paso(1 / 60, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode=u, scancode=0),
					  pygame.event.Event(pygame.KEYUP, key=k, mod=mod, unicode=u, scancode=0)])


def frames(app, n, dt=1 / 60):
	for _ in range(n):
		app.paso(dt, [])


def test_teclas_sin_choques():
	tk = Teclado()
	vistos = {}
	for a in tk.acciones.values():
		for combo in a.combos:
			for ctx in ({"general", "pie", "vehiculo", "avion"} if a.contexto == "general" else {a.contexto}):
				clave = (ctx, combo)
				assert clave not in vistos or vistos[clave] == a.id, f"{a.id} choca con {vistos.get(clave)}"
				vistos[clave] = a.id


def test_voz_prioridad_y_caducidad():
	v = Voz(muda=True)
	v.decir("primero", True)
	v.aviso("viejo", 1, caduca=0.0)
	v.aviso("importante", 2, caduca=10)
	v.ocupada_hasta = 0
	time.sleep(0.01)
	v.actualizar()
	assert v.registro[-1] == "importante"
	v.decir("emergencia", False, 4)
	assert v.registro[-1] == "emergencia"


def test_menu_principal_y_partida(app_robot):
	from juego.interfaz.pantallas import MenuPrincipal
	app = app_robot
	app.poner(MenuPrincipal(app))
	frames(app, 2)
	assert "Jugar" in app.voz.registro[-1]
	tecla(app, pygame.K_RETURN)
	assert "Campañas" in app.voz.registro[-1]
	tecla(app, pygame.K_DOWN)
	assert "Batallas históricas" in app.voz.registro[-1]
	tecla(app, pygame.K_DOWN)
	assert "Partida rápida" in app.voz.registro[-1]
	tecla(app, pygame.K_RETURN)
	tecla(app, pygame.K_END)
	assert "Volver" in app.voz.registro[-1]
	tecla(app, pygame.K_UP)
	tecla(app, pygame.K_RETURN)
	frames(app, 10)
	nombres = [type(p).__name__ for p in app.pila]
	assert "PantallaJuego" in nombres and nombres[-1] == "MenuAparicion"
	tecla(app, pygame.K_DOWN)
	tecla(app, pygame.K_DOWN)
	assert "Arma principal" in app.voz.registro[-1]
	tecla(app, pygame.K_RIGHT)                  # otra arma principal
	tecla(app, pygame.K_DOWN)
	tecla(app, pygame.K_RETURN)
	frames(app, 20)
	juego = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	assert juego.yo.get("vivo")
	for k in (pygame.K_l, pygame.K_h, pygame.K_o, pygame.K_m, pygame.K_q):
		n = len(app.voz.registro)
		tecla(app, k)
		frames(app, 2)
		assert len(app.voz.registro) > n
	frames(app, 300, 1 / 30)
	assert juego.f.sim.t > 9


def test_generador_de_mapas_robot(app_robot):
	from juego.interfaz.pantallas_generadores import GeneradorMapas, describir_mapa
	from juego.mundo import catalogo
	app = app_robot
	g = GeneradorMapas(app)
	app.poner(g)
	m = g._construir()
	assert m is not None
	lineas = describir_mapa(m)
	assert any("Bandera" in l for l in lineas)


def test_tutoriales_definidos():
	from juego.interfaz.tutoriales import TUTORIALES
	from juego.mundo import catalogo
	assert len(TUTORIALES) >= 7
	for t in TUTORIALES:
		assert catalogo.ficha(t["mapa"]) is not None
		assert len(t["pasos"]) >= 3


def test_volver_en_todos_los_menus_salvo_principal(app_robot):
	from juego.interfaz.menus import Menu, Opcion, confirmar
	from juego.interfaz.pantallas import MenuPrincipal, menu_opciones
	app = app_robot
	principal = MenuPrincipal(app)
	assert not any(getattr(o, "es_volver", False) for o in principal.opciones)
	app.poner(principal)
	menu_opciones(app)
	opciones = app.pila[-1]
	assert getattr(opciones.opciones[-1], "es_volver", False)
	# Entrar en una subcategoría y salir con «Volver».
	tecla(app, pygame.K_RETURN)
	sub = app.pila[-1]
	assert sub is not opciones and getattr(sub.opciones[-1], "es_volver", False)
	tecla(app, pygame.K_END)
	tecla(app, pygame.K_RETURN)
	assert app.pila[-1] is opciones
	m = confirmar(app, "¿Seguro?", lambda: None)
	assert not any(getattr(o, "es_volver", False) for o in m.opciones)


def test_sin_posicion_en_menus(app_robot):
	from juego.interfaz.menus import Menu, Opcion
	app = app_robot
	app.cfg.poner("general.posicion_menus", False, guardar=False)
	app.poner(Menu(app, "Prueba", [Opcion("Uno", lambda: None), Opcion("Dos", lambda: None)]))
	assert app.voz.registro[-1] == "Prueba. Uno"
	tecla(app, pygame.K_DOWN)
	assert app.voz.registro[-1] == "Dos"
	app.cfg.poner("general.posicion_menus", True, guardar=False)
	tecla(app, pygame.K_DOWN)
	assert app.voz.registro[-1] == "Volver, 3 de 3"


def test_abandonar_desde_pausa_sobre_aparicion(app_robot):
	"""Fallo encontrado jugando: abandonar desde la pausa abierta encima del menú de aparición dejaba ese menú arriba."""
	from juego.interfaz import partida
	from juego.interfaz.pantallas import MenuPrincipal
	from juego.mundo import catalogo
	app = app_robot
	app.poner(MenuPrincipal(app))
	# Entrenamiento libre (los tutoriales ya no abren este menú al empezar: el soldado aparece solo, 1.4.7)
	partida.iniciar_local(app, catalogo.ficha("campo_instruccion"), "entrenamiento", bots=0)
	frames(app, 20)
	assert type(app.pila[-1]).__name__ == "MenuAparicion"
	assert not any(getattr(o, "es_volver", False) for o in app.pila[-1].opciones)
	tecla(app, pygame.K_ESCAPE)                # pausa encima de la aparición
	assert not any(getattr(o, "es_volver", False) for o in app.pila[-1].opciones)
	tecla(app, pygame.K_END)                   # «Abandonar la partida» es la última
	tecla(app, pygame.K_RETURN)
	tecla(app, pygame.K_RETURN)                # Sí
	frames(app, 5)
	assert [type(p).__name__ for p in app.pila] == ["MenuPrincipal"]


def test_menus_ciclicos(app_robot):
	from juego.interfaz.menus import Menu, Opcion
	app = app_robot
	app.cfg.poner("general.menus_ciclicos", True, guardar=False)
	app.cfg.poner("general.posicion_menus", False, guardar=False)
	app.poner(Menu(app, "Prueba", [Opcion("Uno", lambda: None), Opcion("Dos", lambda: None)], con_volver=False))
	tecla(app, pygame.K_UP)
	assert app.voz.registro[-1] == "Dos"
	tecla(app, pygame.K_DOWN)
	assert app.voz.registro[-1] == "Uno"
	app.cfg.poner("general.menus_ciclicos", False, guardar=False)
	app.cfg.poner("general.posicion_menus", True, guardar=False)


def test_todo_lo_del_teclado_se_puede_hacer_con_mando(app_robot):
	app = app_robot
	"""Paridad: cada acción del teclado está en un botón del mando, en las palancas o en el menú «Todas las acciones»."""
	from juego.interfaz import mando as md
	from juego.interfaz.pantallas_partida import CONTEXTO_ACCIONES, MOVIMIENTO_MANDO
	tk = app.teclado
	accesible_menu = {"acciones"} | {b for v in md.POR_DEFECTO.values() for b in v.values()}
	assert "acciones" in md.POR_DEFECTO["segunda"].values()
	for a in tk.acciones.values():
		if a.mantener:
			assert a.id in MOVIMIENTO_MANDO, a.id
		else:
			ctxs = [c for c, cs in CONTEXTO_ACCIONES.items() if a.contexto in cs]
			assert ctxs or a.id in accesible_menu, a.id


def test_escribir_con_el_mando(app_robot):
	app = app_robot
	from juego.interfaz.menus import EntradaTexto
	recibido = []
	e = EntradaTexto(app, "Prueba", recibido.append)
	app.poner(e)
	ev = lambda k: pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0, mando=True)
	e.tecla(ev(pygame.K_DOWN))          # a
	e.tecla(ev(pygame.K_RIGHT))
	e.tecla(ev(pygame.K_DOWN))          # b
	e.tecla(ev(pygame.K_RIGHT))
	e.tecla(ev(pygame.K_LEFT))          # borra la b
	e.tecla(ev(pygame.K_RETURN))
	assert recibido == ["a"]
