"""1.4.9: los ajustes de sonido se aplican al momento, sin congelar el juego.

- La ecualización usa una FFT de longitud rápida y da la misma curva que antes (menos de 0,5 dB de diferencia).
- El banco guarda las muestras sin ecualizar: cambiar la ecualización no vuelve a leer el disco.
- El pack, la ecualización y su fuerza se preparan en hilos de trabajo; el hilo principal pone las claves poco a poco,
  cada una con todas sus tomas de golpe. Se puede cancelar, avisa del progreso y ninguna clave se queda sin sonido.
- OpenAL no deja borrar un búfer que suena: se borra cuando su fuente lo suelta.
"""
import time

import numpy as np
import pytest

from juego.audio import motor as M
from juego.audio import sonidos

FOTOGRAMA_MAX = 0.025          # lo más que puede tardar un fotograma poniendo sonidos (el presupuesto es de 4 ms)


# ---------------------------------------------------------------------- ecualización
def _ecualizar_anterior(muestras, sr, modo, db):
	"""La ecualización de la 1.4.8, tal cual (FFT con la longitud exacta del sonido)."""
	x = muestras.astype(np.float64)
	n = len(x)
	if n < 64:
		return muestras
	f = np.fft.rfftfreq(n, 1.0 / sr)
	ganancia_db = db if modo == "realzar_agudos" else -db
	curva = np.clip((f - 1500.0) / 1500.0, 0.0, 1.0)
	curva *= np.clip(1.0 - (f - 7000.0) / 4000.0, 0.0, 1.0)
	factor = 10 ** (ganancia_db * curva / 20.0)
	y = np.fft.irfft(np.fft.rfft(x, axis=0) * factor[:, None], n, axis=0)
	pico = np.abs(y).max() or 1.0
	if pico > 32000:
		y *= 32000.0 / pico
	return y.astype(np.int16)


def _bandas(x, y, sr):
	"""Ganancia de y respecto a x por tercios de octava, en dB."""
	X = np.abs(np.fft.rfft(x[:, 0].astype(float))) ** 2
	Y = np.abs(np.fft.rfft(y[:, 0].astype(float))) ** 2
	f = np.fft.rfftfreq(len(x), 1 / sr)
	out = []
	for fc in 1000 * 2 ** (np.arange(-15, 13) / 3):
		m = (f >= fc / 2 ** (1 / 6)) & (f < fc * 2 ** (1 / 6))
		if fc < sr / 2 * 0.95 and m.sum() > 3:
			out.append((fc, 10 * np.log10(Y[m].sum() / X[m].sum())))
	return out


def test_longitud_rapida_es_la_menor_5_smooth():
	def es_5_smooth(n):
		for p in (2, 3, 5):
			while n % p == 0:
				n //= p
		return n == 1
	for n in list(range(1, 3000)) + [480007, 1587601, 44100 * 37 + 1]:
		r = M.longitud_rapida(n)
		assert r >= n and es_5_smooth(r), n
		if n < 3000:
			assert all(not es_5_smooth(k) for k in range(n, r)), n


@pytest.mark.parametrize("n,sr", [(144007, 48000), (100003, 44100), (88201, 44100), (480007, 48000)])
@pytest.mark.parametrize("modo,db", [("realzar_agudos", 6.0), ("suavizar_agudos", 12.0), ("realzar_agudos", 12.0)])
def test_la_ecualizacion_equivale_a_la_anterior(n, sr, modo, db):
	rng = np.random.default_rng(n)
	x = (rng.standard_normal((n, 1)) * 3000).astype(np.int16)
	antes = _ecualizar_anterior(x, sr, modo, db)
	ahora = M.ecualizar(x, sr, modo, db)
	assert ahora.shape == x.shape and ahora.dtype == np.int16
	for (fc, a), (_, b) in zip(_bandas(x, antes, sr), _bandas(x, ahora, sr)):
		assert abs(a - b) < 0.5, (fc, a, b)
	# Y la curva es la que se quiere: de 3 a 7 kHz, los decibelios pedidos.
	for fc, g in _bandas(x, ahora, sr):
		if 3500 < fc < 6000:
			assert abs(g - (db if modo == "realzar_agudos" else -db)) < 0.5, (fc, g)


def test_la_ecualizacion_vale_para_estereo_y_mono():
	rng = np.random.default_rng(3)
	x = (rng.standard_normal((50021, 2)) * 3000).astype(np.int16)
	y = M.ecualizar(x, 44100, "realzar_agudos", 6.0)
	assert y.shape == x.shape
	antes = _ecualizar_anterior(x, 44100, "realzar_agudos", 6.0).astype(float)
	dif = np.sqrt(np.mean((antes - y) ** 2)) / np.sqrt(np.mean(antes ** 2))
	assert dif < 0.01, dif                                 # menos del 1 %: solo cambian los bordes (la FFT antigua era circular)
	uno = M.ecualizar(x[:, 0], 44100, "realzar_agudos", 6.0)
	assert uno.ndim == 1 and np.array_equal(uno, y[:, 0])


def test_la_ecualizacion_con_longitudes_primas_es_rapida():
	x = (np.random.default_rng(5).standard_normal((1587607, 1)) * 3000).astype(np.int16)   # 1587607 es primo
	t = time.perf_counter()
	M.ecualizar(x, 44100, "realzar_agudos", 6.0)
	assert time.perf_counter() - t < 1.0                   # antes, más de un segundo con un solo sonido así


# ---------------------------------------------------------------------- el banco
def _banco(pack="real_cc0", motor=None):
	return sonidos.Banco(motor or M.MotorNulo(), pack)


def _sin_huecos(banco):
	"""Cada clave con tomas tiene todas sus tomas en el motor."""
	for clave, n in banco.variantes.items():
		for i in range(n):
			assert banco.motor.tiene(banco._toma(clave, i)), (clave, i)


def _bombear(banco, comprobar=True):
	"""Pasa fotogramas hasta que acabe la carga. Devuelve el fotograma más largo (s)."""
	peor = 0.0
	t0 = time.perf_counter()
	while banco.cargando():
		a = time.perf_counter()
		banco.actualizar()
		peor = max(peor, time.perf_counter() - a)
		if comprobar:
			_sin_huecos(banco)
		time.sleep(0.002)
		assert time.perf_counter() - t0 < 120, "la carga no acaba"
	return peor


def test_cambiar_la_ecualizacion_no_vuelve_a_leer_el_disco(monkeypatch):
	b = _banco()
	plano = {k: v[0].copy() for k, v in b.motor.buffers.items()}
	lecturas = []
	original = sonidos.cargar_archivo
	monkeypatch.setattr(sonidos, "cargar_archivo", lambda r: (lecturas.append(r), original(r))[1])
	b.motor.eq_modo, b.motor.eq_db = "realzar_agudos", 6.0
	assert b.recargar(motivo="ecualizacion")
	_bombear(b)
	assert lecturas == []
	# Los sonidos llevan la ecualización, calculada sobre las muestras guardadas sin ecualizar.
	clave = "disparo_fusil"
	assert not np.array_equal(b.motor.buffers[clave][0], plano[clave])
	assert np.array_equal(b.motor.buffers[clave][0], M.ecualizar(plano[clave], b.motor.buffers[clave][1], "realzar_agudos", 6.0))
	# La fuerza también, y volver a plana deja los sonidos como estaban.
	b.motor.eq_db = 12.0
	assert b.recargar(motivo="ecualizacion")
	_bombear(b)
	b.motor.eq_modo = "plana"
	assert b.recargar(motivo="ecualizacion")
	_bombear(b)
	assert lecturas == []
	assert all(np.array_equal(b.motor.buffers[k][0], v) for k, v in plano.items())
	# Sin nada que cambiar no hay carga.
	assert not b.recargar(motivo="ecualizacion")


def test_la_fuerza_sin_ecualizacion_no_recarga():
	b = _banco("serie")
	b.motor.eq_db = 12.0                                   # con la ecualización plana, la fuerza no cambia nada
	assert not b.recargar(motivo="ecualizacion")
	assert not b.cargando()


def test_la_carga_en_segundo_plano_no_bloquea_y_no_deja_claves_mudas():
	b = _banco("serie")
	t = time.perf_counter()
	assert b.recargar("real_cc0")
	assert time.perf_counter() - t < 0.05                  # la llamada vuelve enseguida: el trabajo va en hilos
	peor = _bombear(b)
	assert peor < FOTOGRAMA_MAX, peor
	nuevo = _banco("real_cc0")
	assert b.rutas == nuevo.rutas and b.variantes == nuevo.variantes
	assert not b.faltan
	_sin_huecos(b)
	for e in sonidos.catalogo():
		if not e.get("opcional"):
			assert b.variantes.get(e["clave"], 0) >= 1, e["clave"]


def test_la_carga_se_puede_cancelar_sin_mezclar_packs():
	b = _banco("real_cc0")
	assert b.recargar("serie")
	for _ in range(5):
		b.actualizar()
		time.sleep(0.01)
	vieja = b._carga
	assert b.recargar("ejemplo")                           # otro cambio mientras carga: se cancela el anterior
	assert vieja.cancelada.is_set() and b._carga is not vieja
	_bombear(b)
	assert b.pack == "ejemplo"
	limpio = _banco("ejemplo")
	assert b.rutas == limpio.rutas and b.variantes == limpio.variantes
	assert not any("real_cc0" in r for r in b.rutas.values())     # nada del pack anterior
	assert set(b.motor.buffers) == set(limpio.motor.buffers)
	# Y cancelar sin más deja los sonidos que hubiera, sin huecos.
	assert b.recargar("serie")
	b.actualizar()
	b.cancelar()
	assert not b.cargando()
	_sin_huecos(b)


def test_los_avisos_de_progreso(monkeypatch):
	monkeypatch.setattr(sonidos.Banco, "AVISO_PROGRESO_TRAS", 0.0)
	b = _banco("serie")
	avisos = []
	b.al_avisar = lambda evento, motivo, p: avisos.append((evento, motivo, p))
	b.recargar("real_cc0")
	_bombear(b, comprobar=False)
	assert avisos[0] == ("inicio", "pack", 0) and avisos[-1] == ("fin", "pack", 100)
	assert [a[2] for a in avisos if a[0] == "progreso"] == [25, 50, 75]
	# Una carga rápida no llena la voz de porcentajes: solo el principio y el final.
	monkeypatch.setattr(sonidos.Banco, "AVISO_PROGRESO_TRAS", 60.0)
	avisos.clear()
	b.motor.eq_modo = "suavizar_agudos"
	b.recargar(motivo="ecualizacion")
	_bombear(b, comprobar=False)
	assert [a[0] for a in avisos] == ["inicio", "fin"] and avisos[0][1] == "ecualizacion"


def test_la_carga_al_abrir_el_juego_no_echa_nada_en_falta():
	for pack in ("real_cc0", "serie"):
		b = _banco(pack)
		assert not b.cargando() and not b.faltan
		_sin_huecos(b)


def test_las_formas_ocupan_lo_mismo_que_la_copia_que_guardaba_openal():
	"""El banco guarda las muestras en la forma del motor: en OpenAL, en mono salvo las camas estéreo. Es lo que antes
	guardaba OpenAL por su cuenta (y ya no guarda): la memoria no sube."""
	m = object.__new__(M.MotorOpenAL)
	M.MotorAudio.__init__(m)
	m.ext = {"angulos": True}
	m.claves_estereo = {"amb_costa"}
	est = np.zeros((1000, 2), dtype=np.int16)
	assert m.forma("amb_costa", est, 44100).shape == (1000, 2)
	assert m.forma("disparo_fusil", est, 44100).shape == (1000, 1)
	b = _banco()
	assert b._formas
	usadas = {f[0] for f in b._puesto.values()}
	assert set(b._formas) <= usadas                        # nada guardado que no se use


# ---------------------------------------------------------------------- OpenAL: no se borra lo que suena
class _ALBorrar:
	"""OpenAL simulada: no deja borrar un búfer en uso (como OpenAL Soft: «Deleting in-use buffer»)."""

	def __init__(self):
		self.en_uso: set = set()
		self.borrados: list = []
		self.error = 0
		self.siguiente = 100

	def alGetError(self):
		e, self.error = self.error, 0
		return e

	def alGenBuffers(self, n, ref):
		self.siguiente += 1
		ref._obj.value = self.siguiente

	def alBufferData(self, *a):
		pass

	def alDeleteBuffers(self, n, ref):
		b = ref._obj.value
		if b in self.en_uso:
			self.error = 0xA004                            # AL_INVALID_OPERATION: no se borra nada
		else:
			self.borrados.append(b)


def test_openal_no_borra_un_buffer_que_suena():
	mo = object.__new__(M.MotorOpenAL)
	M.MotorAudio.__init__(mo)
	mo.al = _ALBorrar()
	mo.ext = {}
	mo.registrar("motor_tanque", np.zeros(4800, dtype=np.int16), 48000)
	viejo = mo.buffers["motor_tanque"][0]
	assert mo.buffers["motor_tanque"][1] is None           # no guarda otra copia de los datos: OpenAL Soft ya copia
	mo.al.en_uso.add(viejo)                                # un bucle de motor lo está tocando
	mo.registrar("motor_tanque", np.ones(4800, dtype=np.int16), 48000)
	assert mo.buffers["motor_tanque"][0] != viejo          # lo nuevo ya está puesto
	assert viejo not in mo.al.borrados and mo._por_borrar == [viejo]
	mo._borrar_pendientes()
	assert mo._por_borrar == [viejo]                       # sigue sonando: se espera
	mo.al.en_uso.clear()                                   # la fuente lo suelta
	mo._borrar_pendientes()
	assert viejo in mo.al.borrados and mo._por_borrar == []
	mo.quitar("motor_tanque")
	assert not mo.tiene("motor_tanque")


def test_openal_de_verdad_cambia_de_pack_con_un_bucle_sonando():
	try:
		m = M.MotorOpenAL(salida="medicion")
	except Exception:
		pytest.skip("OpenAL no disponible")
	try:
		b = sonidos.Banco(m, "serie")
		sid = m.reproducir("motor_tanque", (0.0, 5.0, 0.0), "vehiculos", 1.0, 1.0, True)
		m.actualizar()
		usado = m.buffers["motor_tanque"][0]
		b.recargar("real_cc0")
		peor = _bombear(b)
		assert peor < FOTOGRAMA_MAX * 2, peor
		assert m.buffers["motor_tanque"][0] != usado and usado in m._por_borrar
		assert m.sonando(sid)                              # el bucle sigue con su búfer, sin cortes
		m.parar(sid)
		for _ in range(31):
			m.actualizar()
		assert usado not in m.__dict__.get("_por_borrar", [])
		_sin_huecos(b)
	finally:
		m.cerrar()


# ---------------------------------------------------------------------- motor estéreo y la aplicación
def test_motor_estereo_ajuste_por_oido_en_segundo_plano():
	try:
		m = M.MotorEstereo()
	except Exception:
		pytest.skip("pygame mixer no disponible")
	b = sonidos.Banco(m, "serie")
	assert not m.conservar_formas and not b._formas        # el estéreo no guarda formas (memoria)
	antes = m.buffers["ui_aceptar"]
	m.eq_en_carga = (6.0, -6.0)
	assert b.recargar(motivo="oido")
	peor = _bombear(b)
	assert peor < FOTOGRAMA_MAX * 2, peor
	ahora = m.buffers["ui_aceptar"]
	assert ahora is not antes
	import pygame
	arr = pygame.sndarray.array(ahora)
	assert arr.shape[1] == 2 and not np.array_equal(arr[:, 0], arr[:, 1])   # cada oído con sus agudos


def test_la_app_aplica_la_ecualizacion_sin_congelarse(app_robot, monkeypatch):
	app = app_robot
	monkeypatch.setattr(app.cfg, "guardar", lambda: True)            # no se tocan las opciones de verdad
	dichos = []
	original = app.voz.decir
	monkeypatch.setattr(app.voz, "decir", lambda texto, *a, **k: (dichos.append(str(texto)), original(texto, *a, **k))[1])
	t = time.perf_counter()
	app.cfg.poner("audio.ecualizacion", "realzar_agudos", guardar=False)
	assert time.perf_counter() - t < 0.3
	assert app.banco.cargando()
	peor = 0.0
	t0 = time.perf_counter()
	while app.banco.cargando() and time.perf_counter() - t0 < 120:
		a = time.perf_counter()
		app.paso(1 / 60, [])
		peor = max(peor, time.perf_counter() - a)
		time.sleep(0.002)
	app.paso(1 / 60, [])
	assert peor < 0.1, peor
	assert "Aplicando la ecualización..." in dichos and "Ecualización aplicada." in dichos
	# El pack, igual: el menú no espera.
	dichos.clear()
	t = time.perf_counter()
	app.cfg.poner("audio.pack_sonidos", "serie", guardar=False)
	assert time.perf_counter() - t < 0.3 and app.banco.cargando()
	app.cfg.poner("audio.ecualizacion", "plana", guardar=False)        # y otro cambio encima, mientras carga
	while app.banco.cargando() and time.perf_counter() - t0 < 240:
		app.paso(1 / 60, [])
		time.sleep(0.002)
	app.paso(1 / 60, [])
	assert app.banco.pack == "serie" and app.motor.ajustes_carga()[0] == ("plana", 0.0)
	assert "Cargando el pack..." in dichos
	assert all(f[1][0] == ("plana", 0.0) for f in app.banco._puesto.values())
