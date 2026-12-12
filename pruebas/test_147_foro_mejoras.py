"""1.4.7 (foro): el menú que se movía solo con el mando, saber si tu blanco está a tiro, quién sube a tu vehículo y
dónde posar el helicóptero."""
import math

import pygame

from juego.interfaz import tutoriales
from pruebas.test_mando import eje, preparar


def _partida(app, tut="combate"):
	from juego.interfaz.pantallas import MenuPrincipal
	app.poner(MenuPrincipal(app))
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == tut)
	tutoriales.iniciar(app, d)
	j = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	for _ in range(300):
		app.paso(1 / 30, [])
		if j.yo.get("vivo"):
			break
	return j


def _menu(app):
	from juego.interfaz.menus import Menu, Opcion
	m = Menu(app, "prueba", [Opcion(str(i), lambda: None) for i in range(8)])
	app.poner(m)
	return m


def test_la_palanca_que_sigue_empujada_al_volver_al_menu_no_lo_mueve(app_robot, monkeypatch):
	app = app_robot
	preparar(app)
	m = _menu(app)
	monkeypatch.setattr(app.mando, "en_partida", lambda: True)
	app.paso(1 / 60, [])
	eje(app, 1, -1.0)                              # en partida: la palanca hacia delante
	monkeypatch.setattr(app.mando, "en_partida", lambda: False)
	m.pos = 4
	for _ in range(60):
		app.paso(1 / 60, [])
	assert m.pos == 4                           # vuelve al menú con la palanca empujada: no se mueve
	eje(app, 1, 0.0)
	app.paso(1 / 60, [])
	eje(app, 1, -1.0)                              # céntrala y vuelve a empujar: ahora sí
	app.paso(1 / 60, [])
	assert m.pos == 3


def test_la_palanca_desviada_se_para_sola(app_robot, monkeypatch):
	app = app_robot
	preparar(app)
	_menu(app)
	app.paso(1 / 60, [])
	eje(app, 1, 1.0)
	import time
	reloj = [time.monotonic() + 10]
	monkeypatch.setattr("juego.interfaz.mando.time.monotonic", lambda: reloj[0])
	enviadas = 0
	for _ in range(200):
		reloj[0] += 0.13
		enviadas += len(app.mando.actualizar(0.13))
	assert enviadas < 50                           # antes no paraba nunca
	assert "palanca izquierda" in app.voz.registro[-1]


def test_al_cambiar_de_ventana_se_olvida_lo_pulsado(app_robot):
	app = app_robot
	preparar(app)
	_menu(app)
	eje(app, 1, -1.0)
	assert app.mando.eje("ly") < -0.5
	app.paso(1 / 60, [pygame.event.Event(pygame.WINDOWFOCUSLOST)])
	assert app.mando.eje("ly") == 0.0


def test_desconectar_el_principal_no_deja_la_palanca_empujada(app_robot):
	from pruebas.test_mando import MandoFalso
	app = app_robot
	preparar(app)
	copiloto = MandoFalso()
	app.mando.extra = [copiloto]
	eje(app, 1, -1.0)
	app.paso(1 / 60, [pygame.event.Event(pygame.CONTROLLERDEVICEREMOVED, instance_id=None)])
	assert app.mando.eje("ly") == 0.0


def test_el_blanco_dice_si_esta_a_tiro(app_robot, monkeypatch):
	app = app_robot
	j = _partida(app)
	alcance = j._alcance_arma_actual()
	assert alcance and alcance > 50
	p = j.oyente()
	r = math.radians(j.rumbo_local)

	def poner(d):
		e = {"id": 9998, "equipo": "B", "vivo": True, "detectado": True, "clase": "asalto",
			 "pos": [p[0] + math.sin(r) * d, p[1] + math.cos(r) * d, p[2] - 1.2]}
		j.estado["soldados"] = [s for s in j.estado["soldados"] if s["id"] != 9998] + [e]
		j.estado["objetivos"] = []
		return e

	poner(alcance * 0.5)
	j.blanco = None
	j._elegir_blanco(1)
	assert "a tiro" in app.voz.registro[-1]
	poner(min(440, alcance * 1.4))
	j.blanco = None
	j._elegir_blanco(1)
	assert "fuera de alcance" in app.voz.registro[-1]

	dichos = []
	monkeypatch.setattr(app.voz, "aviso", lambda t, *a, **k: dichos.append(t))
	e = poner(alcance * 0.5)
	j._punteria_tono(0.03)
	assert "Blanco a tiro." in dichos              # se acerca: se avisa
	e["pos"] = [p[0] + math.sin(r) * min(440, alcance * 1.4), p[1] + math.cos(r) * min(440, alcance * 1.4), p[2] - 1.2]
	j._punteria_tono(0.03)
	assert "Blanco fuera de alcance." in dichos


def test_se_dice_quien_sube_a_tu_vehiculo(app_robot, monkeypatch):
	app = app_robot
	j = _partida(app)
	v = {"id": 77, "tipo": "uh1_huey", "pos": list(j.oyente()), "asientos": [[j.yo["id"], 0, 0, 0, []], [None, 0, 0, 0, []]], "vel": 0}
	j.estado["vehiculos"] = [x for x in j.estado.get("vehiculos", []) if x["id"] != 77] + [v]
	monkeypatch.setattr(j, "mi_vehiculo", lambda: v)
	otro = {"id": 4242, "equipo": j.yo["equipo"], "vivo": True, "nombre": "Cabo Ruiz", "pos": list(j.oyente()), "clase": "asalto"}
	j.estado["soldados"].append(otro)
	dichos = []
	monkeypatch.setattr(app.voz, "aviso", lambda t, *a, **k: dichos.append(t))
	assert j._ocupante_mio({"tipo": "vehiculo_entrar", "quien": otro["id"], "vehiculo": 77, "asiento": 1})
	assert dichos and otro["nombre"] in dichos[-1] and "sube contigo" in dichos[-1]
	assert j._ocupante_mio({"tipo": "vehiculo_salir", "quien": otro["id"], "vehiculo": 77, "salto": True})
	assert "salta" in dichos[-1]
	assert not j._ocupante_mio({"tipo": "vehiculo_entrar", "quien": otro["id"], "vehiculo": 5, "asiento": 1})


def test_el_helicoptero_dice_si_se_puede_posar(app_robot):
	app = app_robot
	j = _partida(app)
	x, y, z = j.oyente()
	v = {"pos": [x, y, z + 8], "vel": 0}
	t = j._texto_posarse(v)
	assert "posarte" in t or "pendiente" in t or "agua" in t
	v["vel"] = 20
	assert "deprisa" in j._texto_posarse(v) or "pendiente" in j._texto_posarse(v) or "agua" in j._texto_posarse(v)
