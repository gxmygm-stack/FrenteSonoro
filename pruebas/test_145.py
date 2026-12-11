"""1.4.5: el aviso de «Todo listo» antes de cerrar para actualizar se oye entero, y al volver a abrir se dice que se ha actualizado."""
import time

import pytest


def _instalacion_simulada(app, monkeypatch):
	from juego.interfaz import pantallas
	from juego.servicios import actualizador as act
	from juego.interfaz.menus import Menu, Opcion
	app.poner(Menu(app, "Menú principal de prueba", [Opcion("Jugar", lambda: None)]))   # en el juego siempre hay uno debajo
	lanzado = []
	monkeypatch.setattr(act, "descargar_y_preparar", lambda cfg, info, progreso=None, cancelado=None: "instalar.bat")
	monkeypatch.setattr(act, "puede_instalar", lambda cfg: True)
	monkeypatch.setattr(act, "lanzar_sustitucion", lambda bat: lanzado.append((bat, time.monotonic())))
	dichos = []
	original = app.voz.decir
	monkeypatch.setattr(app.voz, "decir", lambda t, *a, **k: (dichos.append((str(t), time.monotonic())), original(t, *a, **k)))
	info = act.InfoActualizacion("9.9.9", "x.zip", "https://ejemplo.invalid/x.zip", "0" * 64, 100 * 2 ** 20)
	pantallas._resultado_actualizacion(app, {"info": info, "url": "https://ejemplo.invalid/m.json"}, True)
	next(o for o in app.pila[-1].opciones if "Actualizar" in str(o.texto)).accion()
	espera = app.pila[-1]
	espera.hilo.join(3)
	return lanzado, dichos


def test_antes_de_cerrar_para_actualizar_deja_terminar_el_aviso(app_robot, monkeypatch):
	app = app_robot
	app.corriendo = True
	lanzado, dichos = _instalacion_simulada(app, monkeypatch)
	app.paso(1 / 60, [])                                     # acaba la descarga: dice «Todo listo...»
	todo = [(t, m) for t, m in dichos if t.startswith("Todo listo")]
	assert todo and "9.9.9" in todo[0][0] and "vuelve a abrirse solo" in todo[0][0]
	assert type(app.pila[-1]).__name__ == "EsperaCierre"
	assert not lanzado and app.corriendo                     # antes se cerraba en este mismo fotograma y el lector no lo decía
	app.voz.ocupada_hasta = time.monotonic() + 60            # el lector sigue hablando: no cierra
	segundos = 0.0
	while segundos < 5 and not lanzado:
		app.paso(1 / 10, [])
		segundos += 1 / 10
	assert not lanzado and app.corriendo
	app.voz.ocupada_hasta = 0.0                              # ha terminado de hablar: ahora sí
	app.paso(1 / 10, [])
	assert lanzado and lanzado[0][0] == "instalar.bat"
	assert not app.corriendo


def test_si_el_lector_no_avisa_de_que_termina_cierra_igual_al_cabo_de_un_rato(app_robot, monkeypatch):
	app = app_robot
	app.corriendo = True
	lanzado, _ = _instalacion_simulada(app, monkeypatch)
	app.paso(1 / 60, [])
	app.voz.ocupada_hasta = time.monotonic() + 3600
	for _ in range(130):
		app.paso(1 / 10, [])
	assert lanzado and not app.corriendo


def test_las_teclas_no_cortan_la_espera(app_robot, monkeypatch):
	import pygame
	app = app_robot
	app.corriendo = True
	lanzado, _ = _instalacion_simulada(app, monkeypatch)
	app.paso(1 / 60, [])
	espera = app.pila[-1]
	espera.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
	assert app.pila[-1] is espera and not lanzado


def test_al_volver_a_abrir_dice_que_se_ha_actualizado():
	from juego import VERSION
	from juego.servicios import actualizador as act
	cfg = act.configuracion_por_defecto(VERSION)
	m = act.mensaje_tras_actualizar(cfg, ["main.py", act.ARGUMENTO_TRAS_ACTUALIZAR])
	assert m.startswith(f"Juego actualizado a la versión {VERSION}.") and "Novedades de esta versión" in m
	assert act.mensaje_tras_actualizar(cfg, ["main.py"]) is None          # un arranque normal no lo dice
