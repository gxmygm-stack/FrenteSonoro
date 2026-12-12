"""1.4.5, segunda tanda del foro: cadencia real de las ametralladoras, recalentamiento de los nidos, flechas con JAWS,
armas con su nombre en los tutoriales, misiones sin banderas, enemigos heridos graves y el grito de «¡contacto!»."""
import json
from types import SimpleNamespace

import pygame
import pytest


def _soldado_lejos(sim, clase="asalto"):
	s = sim.añadir_soldado("Jugador", "A", False, clase)
	sim.aparecer(s, "", clase)
	b = sim.mapa.bases["A"]["pos"]
	s.pos = [b[0] + 400, b[1], sim.mapa.altura(b[0] + 400, b[1])]
	sim.banderas.clear()
	return s


@pytest.mark.parametrize("arma, por_minuto", [("mg34_montada", 840), ("mg42_ligera", 1200), ("ppsh_41", 900), ("thompson", 660)])
def test_la_cadencia_es_la_real_del_arma(sim_valle, arma, por_minuto):
	"""Antes el disparo siguiente contaba desde el paso de 1/30 en que salía: la MG 34 hacía 600 por minuto y la MG 42, 900."""
	from juego.simulacion.entidades import Entrada, Ranura
	sim = sim_valle
	s = _soldado_lejos(sim)
	s.ranuras[0] = Ranura(arma, 2000, 0)
	s.arma_actual = 0
	sim.sacar_eventos()
	for _ in range(3 * 30):
		sim.entrada(s.id, Entrada(disparo=True))
		sim.paso()
	disparos = [e for e in sim.sacar_eventos() if e.get("tipo") == "disparo" and e.get("quien") == s.id]
	esperados = por_minuto / 60 * 3
	assert abs(len(disparos) - esperados) <= 2, (arma, len(disparos), esperados)


def test_las_cadencias_corregidas_son_las_historicas():
	from juego.simulacion import datos
	por_minuto = {k: round(float(datos.arma(k)["cadencia"]) * 60) for k in ("mg42_ligera", "mg42_apoyo", "type_99_lmg", "m2_carbine", "dshk")}
	assert por_minuto == {"mg42_ligera": 1200, "mg42_apoyo": 1200, "type_99_lmg": 810, "m2_carbine": 750, "dshk": 600}
	assert datos.arma("breda_37")["cargador"] == 20 and datos.arma("mac50")["cargador"] == 9


def test_cada_nido_lleva_su_ametralladora():
	from juego.simulacion import datos
	esperada = {"nido_m1919": "browning_m1919", "nido_vickers": "vickers", "nido_maxim": "maxim_1910", "nido_breda": "breda_37",
				"nido_m60": "m60", "nido_aus": "m60_aus"}
	for nido, arma in esperada.items():
		armas = [a for asiento in datos.vehiculos()[nido]["asientos"] for a in asiento.get("armas", [])]
		assert armas == [arma], nido                       # antes el Vickers llevaba una Besa de tanque y el Maxim una DT


# ---------------------------------------------------------------------- recalentamiento
def _nido(categoria="fijo"):
	eventos = []
	sim = SimpleNamespace(t=0.0, vehiculos={1: SimpleNamespace(categoria=categoria)},
						  evento=lambda tipo, **k: eventos.append(dict(k, tipo=tipo)))
	s = SimpleNamespace(id=7, vehiculo=1, pos=[0.0, 0.0, 0.0])
	return sim, s, SimpleNamespace(prox_disparo=0.0), eventos


def test_la_ametralladora_de_aire_del_nido_se_recalienta_y_se_enfria():
	from juego.simulacion import armas_sim, datos
	sim, s, puesto, eventos = _nido()
	d = datos.arma("mg42_apoyo")
	salidos = 0
	for i in range(400):
		sim.t = i * 0.05
		if not armas_sim._recalentada(sim, s, puesto, d):
			salidos += 1
	assert any(e["tipo"] == "arma_caliente" for e in eventos)
	assert any(e["tipo"] == "arma_recalentada" for e in eventos)
	assert salidos < 300                                  # no se puede barrer sin parar
	sim.t += 30                                           # media minuto sin disparar
	assert not armas_sim._recalentada(sim, s, puesto, d)
	assert any(e["tipo"] == "arma_enfriada" for e in eventos)


def test_las_de_agua_y_las_que_no_son_de_nido_no_se_recalientan():
	from juego.simulacion import armas_sim, datos
	for arma, categoria in (("vickers", "fijo"), ("maxim_1910", "fijo"), ("mg42_apoyo", "tierra"), ("kar98k", "fijo")):
		sim, s, puesto, eventos = _nido(categoria)
		for i in range(600):
			sim.t = i * 0.05
			assert not armas_sim._recalentada(sim, s, puesto, datos.arma(arma)), arma
		assert not eventos


# ---------------------------------------------------------------------- JAWS
def test_las_flechas_que_reenvia_jaws_cuentan_como_mantenidas():
	from juego.interfaz.teclado import EstadoTeclas, RetencionLector
	r = RetencionLector()
	r.registrar(pygame.KEYDOWN, pygame.K_LEFT, 10.0)
	r.registrar(pygame.KEYUP, pygame.K_LEFT, 10.01)       # pulsada y soltada casi a la vez: la manda el lector
	assert r.retenida(pygame.K_LEFT, 10.3)                # mientras Windows empieza a repetir
	t = 10.5
	for _ in range(10):                                   # repeticiones de JAWS
		r.registrar(pygame.KEYDOWN, pygame.K_LEFT, t)
		r.registrar(pygame.KEYUP, pygame.K_LEFT, t + 0.01)
		assert r.retenida(pygame.K_LEFT, t + 0.08)
		t += 0.04
	assert not r.retenida(pygame.K_LEFT, t + 0.3)         # al soltarla de verdad, para enseguida
	r.registrar(pygame.KEYDOWN, pygame.K_UP, 20.0)
	r.registrar(pygame.KEYUP, pygame.K_UP, 20.2)          # una pulsación de persona no se alarga
	assert not r.retenida(pygame.K_UP, 20.25)
	estado = EstadoTeclas({pygame.K_LEFT: False}, r, 10.3)
	assert estado[pygame.K_LEFT]


def test_sin_jaws_no_cambia_nada(app_robot, monkeypatch):
	original = app_robot.cfg.obtener
	monkeypatch.setattr(app_robot.cfg, "obtener", lambda clave, *a: False if clave == "controles.flechas_lector" else original(clave, *a))
	app_robot._jaws_cache = None
	assert not app_robot.lector_reenvia_teclas()
	monkeypatch.setattr(app_robot.cfg, "obtener", lambda clave, *a: True if clave == "controles.flechas_lector" else original(clave, *a))
	app_robot._jaws_cache = None
	assert app_robot.lector_reenvia_teclas()     # la casilla lo activa con cualquier lector (sin guardar nada)


# ---------------------------------------------------------------------- tutoriales con armas de verdad
def test_el_campo_de_instruccion_tiene_ejercitos_y_armas_con_nombre():
	from juego.simulacion import datos
	from juego.simulacion.entidades import ranuras_de_clase
	m = json.load(open("data/mapas/campo_instruccion.json", encoding="utf-8"))
	assert m["equipos"]["A"]["nacion"] == "eeuu" and m["equipos"]["B"]["nacion"] == "alemania"
	genericas = {"fusil", "subfusil", "ametralladora", "precision", "pistola", "carabina", "escopeta"}
	for clase in datos.clases():
		for r in ranuras_de_clase(clase, "", "eeuu"):
			assert r.arma not in genericas, (clase, r.arma)


# ---------------------------------------------------------------------- misiones sin banderas
def test_en_un_rescate_no_hay_banderas_y_en_un_asalto_si():
	from juego.simulacion import modos
	assert not modos.Mision({"objetivos": [{"tipo": "sigilo", "bandera": 3}, {"tipo": "rescatar", "bandera": 5}]}).usa_banderas
	assert not modos.Mision({"objetivos": [{"tipo": "llegar", "bandera": 4}, {"tipo": "destruir", "bandera": 5}]}).usa_banderas
	assert modos.Mision({"objetivos": [{"tipo": "capturar", "bandera": 1}]}).usa_banderas


# ---------------------------------------------------------------------- herido grave: no es una baja
def test_dejar_a_un_enemigo_herido_grave_no_suena_a_baja(sim_valle):
	sim = sim_valle
	yo = _soldado_lejos(sim)
	enemigo = sim.añadir_soldado("Bot", "B", True, "asalto")
	sim.aparecer(enemigo, "", "asalto")
	enemigo.pos = [yo.pos[0] + 20, yo.pos[1], yo.pos[2]]
	sim.sacar_eventos()
	enemigo.vida = 10.0
	sim.dañar_soldado(enemigo, 15.0, yo, yo.ranuras[0].arma, yo.pos)   # un balazo que mataría: queda herido grave
	aciertos = [e for e in sim.sacar_eventos() if e.get("tipo") == "acierto"]
	assert enemigo.vivo and enemigo.incapacitado
	assert aciertos and aciertos[-1].get("derriba") and not aciertos[-1].get("mata")


# ---------------------------------------------------------------------- vehículos atascados
def test_el_conductor_de_un_vehiculo_atascado_se_baja():
	"""Los camiones de suministro se atascaban camino del puesto y el conductor no se bajaba nunca: si era jefe de
	escuadra, sus hombres lo esperaban toda la partida sin ir a por la bandera."""
	from juego.ia.bots import Comandante
	ia = SimpleNamespace(sim=SimpleNamespace(t=0.0), ATASCO_S=Comandante.ATASCO_S)
	c = SimpleNamespace(llegado=False)
	parado = SimpleNamespace(velocidad=0.0, id=3)
	marcha = SimpleNamespace(velocidad=5.0, id=3)
	vistos = []
	for i in range(int(25 * 30)):                      # la IA decide muchas veces por segundo: cuenta el reloj
		ia.sim.t = i / 30
		vistos.append((ia.sim.t, Comandante._atascado(ia, c, parado)))
	primero = next(t for t, a in vistos if a)
	assert 19.9 <= primero <= 20.1
	assert not Comandante._atascado(ia, c, marcha)
	c.llegado = True
	assert not any(Comandante._atascado(ia, c, parado) for _ in range(200))


def test_el_gancho_de_jaws_solo_cuenta_las_flechas_de_verdad():
	from juego.interfaz.gancho_jaws import LLKHF_INJECTED, WM_KEYDOWN, WM_KEYUP, EstadoFlechas
	from juego.interfaz.teclado import EstadoTeclas
	f = EstadoFlechas()
	f.tecla(0x25, WM_KEYDOWN, 0)                       # flecha izquierda del teclado
	f.tecla(0x25, WM_KEYUP, LLKHF_INJECTED)            # la suelta que reenvía JAWS: no cuenta
	assert f.pulsada(pygame.K_LEFT)
	assert EstadoTeclas({pygame.K_LEFT: False}, None, 0.0, f)[pygame.K_LEFT]
	f.tecla(0x25, WM_KEYUP, 0)                         # soltada de verdad
	assert not f.pulsada(pygame.K_LEFT)
	f.tecla(0x41, WM_KEYDOWN, 0)                       # la A no le interesa
	assert not f.abajo


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="gancho de Windows")
def test_el_gancho_se_pone_y_se_quita():
	from juego.interfaz.gancho_jaws import GanchoFlechas
	g = GanchoFlechas()
	assert g.iniciar()
	g.parar()
	assert not g.activo
