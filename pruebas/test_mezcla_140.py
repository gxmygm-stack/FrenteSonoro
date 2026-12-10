"""1.4.0, mezcla y audio técnico: bus de prioridades, ducking, tope de voces, limitador, supresión, ajuste por oído,
propagación por rutas y HRTF (juego/audio/mezcla.py, propagacion.py y motor.py)."""
import math
import os
import struct
import sys

import numpy as np
import pytest

from juego.audio import mezcla as mezcla_mod
from juego.audio import motor as motor_mod
from juego.audio.mezcla import Mezcla
from juego.audio.propagacion import Propagador


def _motor():
	m = motor_mod.MotorAudio()
	tono = (np.sin(np.arange(4410) * 0.1) * 8000).astype(np.int16)
	for clave in ("disparo_fusil", "amb_campo", "granada_cae", "motor_jeep", "respiracion", "latido", "radar_bandera", "radio/a/b", "voz/narrador/actual"):
		m.registrar(clave, tono)
	return m


def _pasar(mz, segundos, hablando=False, anotar=()):
	t = mz._t
	for i in range(int(segundos * 60)):
		for bus, g in anotar:
			mz.anotar(bus, g, g)
		t += 1 / 60
		mz.fotograma(hablando, t)


# ---------------------------------------------------------------------- bus de prioridades
def test_cada_sonido_va_a_su_bus():
	mz = Mezcla()
	assert mz.bus_de("granada_cae#2", "efectos") == "critico"
	assert mz.bus_de("disparo_fusil", "efectos") == "combate"
	assert mz.bus_de("radio/voz1/bandera_perdida", "interfaz") == "radio"
	assert mz.bus_de("voz/narrador/actual", "interfaz") == "voz"
	assert mz.bus_de("amb_campo", "ambiente") == "ambiente"
	assert mz.bus_de("nav_baliza", "navegacion") == "orientacion"
	assert mz.bus_de("latido", "efectos") == "cuerpo"
	# El orden pedido: voz y avisos > radio > combate > vehículos > ambiente.
	n = mz.nivel
	assert n["voz"] >= n["critico"] > n["radio"] > n["combate"] > n["vehiculos"] > n["ambiente"]


def test_ducking_baja_lo_menos_importante_y_no_lo_protegido():
	mz = Mezcla()
	mz.intensidad = 1.0
	_pasar(mz, 1.0, anotar=[("critico", 0.8)])
	assert mz.factores["ambiente"] < 0.6
	assert mz.factores["combate"] < 0.6
	assert mz.factores["critico"] == 1.0 and mz.factores["orientacion"] == 1.0 and mz.factores["voz"] == 1.0
	assert mz.factor_musica < 0.7                      # la música también se aparta
	# Cuando deja de sonar, vuelve (suelta lenta, pero vuelve).
	_pasar(mz, 3.0)
	assert mz.factores["ambiente"] > 0.97 and mz.factor_musica > 0.95
	# Sin ducking (intensidad 0) no baja nada.
	mz.intensidad = 0.0
	_pasar(mz, 1.0, anotar=[("critico", 0.8)])
	assert mz.factores["ambiente"] > 0.97


def test_un_disparo_lejano_no_aparta_el_ambiente():
	mz = Mezcla()
	_pasar(mz, 1.0, anotar=[("combate", 0.05)])        # por debajo del umbral del bus de combate
	assert mz.factores["ambiente"] > 0.99


def test_la_voz_del_juego_baja_lo_demas_como_antes():
	mz = Mezcla()
	mz.atenuacion_habla = 0.5
	_pasar(mz, 1.0, hablando=True)
	assert abs(mz.factores["combate"] - 0.5) < 0.05
	assert mz.factores["orientacion"] == 1.0            # las señales nunca bajan
	assert mz.factor_musica > 0.99                      # la música no «bombea» con cada frase de los menús


def test_limitador_baja_la_suma_y_se_puede_quitar():
	mz = Mezcla()
	_pasar(mz, 0.5, anotar=[("combate", 0.9)] * 12)
	assert mz.limite < 0.6
	assert mz.factor("critico") == 1.0                  # lo protegido no se limita
	mz2 = Mezcla()
	mz2.limitador = False
	_pasar(mz2, 0.5, anotar=[("combate", 0.9)] * 12)
	assert mz2.limite == 1.0


def test_tope_de_voces_roba_la_menos_importante():
	m = _motor()
	m.mezcla.buses["combate"]["tope"] = 3
	ids = [m.reproducir("disparo_fusil", None, "efectos", v) for v in (0.9, 0.3, 0.8)]
	assert all(ids)
	nuevo = m.reproducir("disparo_fusil", None, "efectos", 0.7)
	assert nuevo is not None
	saliendo = [s for s in m.sonidos.values() if s._fin is not None]
	assert len(saliendo) == 1 and saliendo[0].id == ids[1]          # la más baja se apaga (en 40 ms, sin chasquido)
	assert m.reproducir("disparo_fusil", None, "efectos", 0.1) is None   # una más baja que todas no entra
	# Un bucle robado se calla y vuelve cuando hay plaza.
	m.mezcla.buses["ambiente"]["tope"] = 1
	a = m.reproducir("amb_campo", None, "ambiente", 0.9, bucle=True)
	b = m.reproducir("amb_campo", None, "ambiente", 0.2, bucle=True)
	assert m.sonidos[b].robado and not m.sonidos[a].robado
	m.parar(a)
	m.actualizar()
	assert not m.sonidos[b].robado


def test_las_senales_de_orientacion_no_tienen_tope():
	m = _motor()
	for _ in range(40):
		assert m.reproducir("radar_bandera", None, "navegacion", 1.0) is not None


def test_supresion_cierra_el_sonido_y_baja_sola():
	m = _motor()
	m.mezcla.supresion_intensidad = 1.0
	mz = m.mezcla
	m.poner_supresion(1.0)
	_pasar(mz, 0.5)
	assert mz.supresion > 0.6
	assert mz.agudos_supresion("combate") < 0.6
	assert mz.agudos_supresion("critico") == 1.0 and mz.agudos_supresion("voz") == 1.0
	m.actualizar()
	cuerpo = [s for s in m.sonidos.values() if s.bus == "cuerpo"]
	assert {s.clave for s in cuerpo} == {"respiracion", "latido"}
	_pasar(mz, 8.0)                                       # nadie la renueva: baja sola
	assert mz.supresion == 0.0
	m.actualizar()
	assert not [s for s in m.sonidos.values() if s.bus == "cuerpo"]
	# Desactivada (perfiles de baja audición): no hace nada.
	mz.supresion_intensidad = 0.0
	m.poner_supresion(1.0)
	_pasar(mz, 0.5)
	assert mz.supresion == 0.0


def test_ajuste_por_oido():
	mz = Mezcla()
	mz.eq_oido = (6.0, -6.0)
	mz.ganancia_oido = (1.0, 0.5)
	g, db = mz.por_oido(10.0, 0.0, 0.0)                   # a la derecha
	assert abs(g - 0.5) < 1e-6 and abs(db + 6.0) < 1e-6
	g, db = mz.por_oido(-10.0, 0.0, 0.0)                  # a la izquierda
	assert abs(g - 1.0) < 1e-6 and abs(db - 6.0) < 1e-6
	g, db = mz.por_oido(0.0, 10.0, 0.0)                   # de frente: la media
	assert abs(g - 0.75) < 1e-6 and abs(db) < 1e-6
	m = _motor()
	m.mezcla.eq_oido = (9.0, 0.0)
	s = m.sonidos[m.reproducir("disparo_fusil", (-5.0, 0.0, 0.0), "efectos", 0.5, relativo=True)]
	assert s._lf < 0.5 and s._g > s._g0                   # realce de agudos a la izquierda: menos graves y más volumen


def test_volumenes_accesibles_y_datos():
	v = mezcla_mod.volumenes_accesibles()
	assert v["audio.volumen_navegacion"] == 1.0 and v["audio.volumen_musica"] < 0.5 and v["audio.mezcla_limitador"] is True
	from juego.nucleo.config import POR_DEFECTO
	for clave in list(v) + list(motor_mod.CLAVES_MEZCLA):
		sec, k = clave.split(".")
		assert k in POR_DEFECTO[sec], clave


def test_perfiles_de_baja_audicion_quitan_la_supresion():
	import json
	from pathlib import Path
	d = json.loads((Path(__file__).resolve().parent.parent / "data" / "datos" / "perfiles.json").read_text(encoding="utf-8"))
	p = {x["id"]: x["valores"] for x in d["perfiles"]}
	assert p["audicion_reducida"]["audio.supresion_intensidad"] == 0.0
	assert p["un_oido"]["audio.supresion_intensidad"] <= 0.25


# ---------------------------------------------------------------------- propagación
def _mapa_con_casa(puerta):
	from juego.mundo.mapa import Edificio, Mapa
	n = int(200 / 8) + 1
	m = Mapa({"id": "prueba"}, 200.0, 8.0, [1.0] * (n * n), [0] * (n * n))
	m.edificios.append(Edificio(1, "casa", 40.0, 40.0, 50.0, 50.0, 1.0, 1, "piedra", [puerta]))
	m.indexar()
	return m


def test_desde_dentro_el_disparo_llega_por_la_puerta():
	m = _mapa_con_casa((50.0, 45.0))                      # puerta en la pared este
	p = Propagador(m)
	oyente, fuente = (45.0, 45.0, 2.6), (58.0, 62.0, 1.0)
	assert not m.vision(oyente, (fuente[0], fuente[1], fuente[2] + 1.0))
	r = p.ruta(fuente, oyente)
	assert r is not None
	pv, largo, ocl = r
	assert abs(pv[0] - 49.1) < 0.2 and abs(pv[1] - 45.0) < 0.2   # la fuente virtual, en la puerta
	assert largo > math.dist(oyente, fuente) - 1 and ocl < 0.5
	# En el motor: suena a la derecha (por la puerta), no delante a la derecha (a través de la pared).
	mo = _motor()
	mo.ocluir = lambda pos: 0.0 if m.vision(oyente, (pos[0], pos[1], pos[2] + 1.0)) else 1.0
	mo.propagador = p
	mo.oyente(oyente, 0.0)
	s = mo.sonidos[mo.reproducir("disparo_fusil", fuente, "efectos", 1.0)]
	assert s._rel[0] > 0 and abs(s._rel[1]) < 0.2 * s._rel[0] and s.oclusion < 0.5
	mo.propagacion = False                                # sin la opción: en línea recta y tapado
	mo._calcular(s)
	assert s.oclusion == 1.0 and s._rel[1] > 0.5 * s._rel[0]


def test_detras_de_una_casa_el_sonido_rodea_la_esquina():
	m = _mapa_con_casa((45.0, 40.0))
	p = Propagador(m)
	r = p.ruta((45.0, 60.0, 1.0), (45.0, 30.0, 2.6))
	assert r is not None
	pv, largo, ocl = r
	assert abs(abs(pv[0] - 45.0) - 5.9) < 0.3 and pv[1] < 40   # una esquina del lado de quien escucha
	assert 30 < largo < 40


def test_si_el_rodeo_es_muy_largo_suena_la_pared():
	m = _mapa_con_casa((45.0, 40.0))                      # puerta al sur, el disparo al norte
	r = Propagador(m).ruta((45.0, 60.0, 1.0), (45.0, 45.0, 2.6))
	assert r is None


def test_la_propagacion_tiene_presupuesto_y_cache():
	m = _mapa_con_casa((50.0, 45.0))
	p = Propagador(m, presupuesto=1)
	p.nuevo_fotograma()
	a = p.calcular((58.0, 62.0, 1.0), (45.0, 45.0, 2.6))
	b = p.calcular((30.0, 62.0, 1.0), (45.0, 45.0, 2.6))   # sin presupuesto en este fotograma
	assert a is not None and b is None and p.calculadas == 1
	assert p.calcular((58.0, 62.0, 1.0), (45.0, 45.0, 2.6)) == a and p.calculadas == 1   # de la caché


# ---------------------------------------------------------------------- HRTF
def test_hrtf_sintetico_valido():
	sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "herramientas"))
	import crear_hrtf
	datos = crear_hrtf.crear(0.0875, 0.9)
	assert datos[:8] == b"MinPHR03"
	sr, canal, taps, campos = struct.unpack("<IBBB", datos[8:15])
	assert (sr, canal, taps, campos) == (44100, 0, crear_hrtf.TAPS, 1)
	dist, nev = struct.unpack("<HB", datos[15:18])
	azs = list(datos[18:18 + nev])
	total = sum(azs)
	assert 5 <= nev <= 128 and all(1 <= a <= 128 for a in azs)
	assert len(datos) == 18 + nev + total * taps * 3 + total
	# El oído izquierdo oye más lo que viene de la izquierda y antes.
	izq, ri = crear_hrtf.respuesta_oido_izquierdo(270.0, 0.0, 0.0875, 0.9)
	der, rd = crear_hrtf.respuesta_oido_izquierdo(90.0, 0.0, 0.0875, 0.9)
	assert np.sum(izq ** 2) > 1.5 * np.sum(der ** 2) and ri < rd
	# Delante y detrás no suenan igual (pabellón y sombra de la oreja).
	dl, _ = crear_hrtf.respuesta_oido_izquierdo(0.0, 0.0, 0.0875, 0.9)
	dt, _ = crear_hrtf.respuesta_oido_izquierdo(180.0, 0.0, 0.0875, 0.9)
	assert np.abs(np.fft.rfft(dl, 256)).max() != pytest.approx(np.abs(np.fft.rfft(dt, 256)).max(), rel=0.02)


def test_hrtf_de_serie_en_data():
	from juego.nucleo import rutas
	archivos = sorted(p.name for p in (rutas.data() / "hrtf").glob("*.mhr"))
	assert len(archivos) >= 3


@pytest.mark.skipif(os.name != "nt" or not motor_mod.ruta_dll(), reason="OpenAL Soft solo en Windows")
def test_openal_lista_y_elige_hrtf():
	try:
		m = motor_mod.MotorOpenAL(True)
	except OSError:
		pytest.skip("Sin dispositivo de sonido")
	try:
		lista = m.hrtfs()
		assert motor_mod.HRTF_DE_SERIE in lista
		assert m.hrtf_actual() == motor_mod.HRTF_DE_SERIE      # aunque haya más, arranca con el de serie
		otro = next((h for h in lista if h != motor_mod.HRTF_DE_SERIE), None)
		if otro:
			assert m.elegir_hrtf(otro) and m.hrtf_actual() == otro
			assert m.elegir_hrtf("") and m.hrtf_actual() == motor_mod.HRTF_DE_SERIE
		assert m.limitador_salida()
		assert m.poner_limitador(False) and not m.limitador_salida()
	finally:
		m.cerrar()


# ---------------------------------------------------------------------- opciones
def test_opciones_de_mezcla_con_ayuda_y_volumenes_accesibles(data_temporal, app_robot):
	from juego.interfaz import pantallas
	app = app_robot
	ops = pantallas._opciones_mezcla(app)
	assert len(ops) >= 9 and all(o.ayuda for o in ops)
	app.cfg.poner("audio.volumen_ambiente", 0.9)
	app.cfg.poner("audio.mezcla_ducking", 0.0)
	pantallas._volumenes_accesibles(app)
	assert app.cfg.obtener("audio.volumen_ambiente") == 0.4
	assert app.motor.mezcla.intensidad == 0.75             # el motor se entera al momento
	app.cfg.poner("audio.supresion_intensidad", 0.0)
	assert app.motor.mezcla.supresion_intensidad == 0.0
	app.cfg.poner("audio.ganancia_derecha_db", -6.0)
	assert abs(app.motor.mezcla.ganancia_oido[1] - 0.501) < 0.01
	h = pantallas.MenuHRTF(app)
	assert h.opciones and all(o.ayuda for o in h.opciones)  # sin OpenAL: dice que no está disponible
