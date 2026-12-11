"""Pruebas de la 1.4.4: sonido binaural calculado por el juego (ALC_SOFT_loopback + SDL) y volumen (informe de volumen bajo)."""
import os
import sys
import threading
import time

import numpy as np
import pytest

from juego.audio import motor as M

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
hay_openal = os.name == "nt" and bool(M.ruta_dll())
necesita_openal = pytest.mark.skipif(not hay_openal, reason="hace falta OpenAL Soft (Windows)")


# ---------------------------------------------------------------------- medidor de sonoridad
def test_el_medidor_da_lo_que_dice_la_norma():
	from medir_volumen import sonoridad
	t = np.arange(48000 * 4) / 48000
	seno = np.sin(2 * np.pi * 997 * t)
	assert abs(sonoridad(np.stack([seno, np.zeros_like(t)], 1))["lufs"] - (-3.01)) < 0.1      # BS.1770: 997 Hz a 0 dBFS en un canal
	assert abs(sonoridad(np.stack([seno * 0.1] * 2, 1))["lufs"] - (-20.0)) < 0.1


# ---------------------------------------------------------------------- alcance y volumen
def _ganancia(m, distancia, categoria="efectos"):
	s = M.Sonido(1, "x", (0.0, distancia, 0.0), categoria, 1.0, 1.0, False, True, 7.0, 1500.0, 1.0, None, 1)
	m._calcular(s)
	return s._g0


def test_alcance_normal_se_oye_desde_mas_lejos_que_el_realista():
	m = M.MotorAudio()
	m.alcance = "realista"
	realista = [_ganancia(m, d) for d in (5, 30, 60, 120)]
	m.alcance = "normal"
	normal = [_ganancia(m, d) for d in (5, 30, 60, 120)]
	m.alcance = "lejos"
	lejos = [_ganancia(m, d) for d in (5, 30, 60, 120)]
	assert realista[0] == normal[0] == lejos[0] == 1.0                     # cerca, igual
	assert all(r < n < le for r, n, le in zip(realista[1:], normal[1:], lejos[1:]))
	assert normal[1] > normal[2] > normal[3]                               # sigue habiendo sensación de distancia
	assert 20 * np.log10(normal[2] / realista[2]) > 8                      # a 60 m, más de 8 dB por encima
	m.alcance = "normal"
	assert _ganancia(m, 60, "navegacion") == _ganancia(M.MotorAudio(), 60, "navegacion")   # las señales no cambian


def test_el_volumen_general_puede_pasar_del_100(app_robot):
	from juego.interfaz.pantallas import volumenes_generales
	valores = [v for v, _ in volumenes_generales()]
	assert 1.0 in valores and max(valores) == 4.0 and valores == sorted(valores)
	m = M.MotorAudio()
	m.general = 2.0
	assert _ganancia(m, 1) > 1.0                                           # el motor estéreo lo lleva en cada sonido


def test_f7_y_f8_suben_por_encima_del_100(data_temporal, app_robot):
	import pygame
	app = app_robot
	from juego.interfaz import partida
	from juego.mundo import catalogo
	partida.iniciar_local(app, catalogo.ficha("valle_del_trigo"), "conquista", bots=2)
	for _ in range(10):
		app.paso(1 / 60, [])
	juego = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	app.cfg.poner("audio.volumen_general", 1.0, guardar=False)
	juego._accion("volumen_mas", "pie")
	assert app.cfg.obtener("audio.volumen_general") == 1.25
	juego._accion("volumen_menos", "pie")
	juego._accion("volumen_menos", "pie")
	assert app.cfg.obtener("audio.volumen_general") == 0.95
	for _ in range(30):
		juego._accion("volumen_mas", "pie")
	assert app.cfg.obtener("audio.volumen_general") == 4.0
	assert pygame.get_init()


def test_migracion_sube_los_volumenes_de_fabrica_antiguos_y_respeta_los_elegidos(data_temporal):
	from juego.nucleo import cifrado
	from juego.nucleo.config import Config
	(data_temporal / "config").mkdir(exist_ok=True)
	ruta = data_temporal / "config" / "opciones.json"
	cifrado.escribir_json(ruta, {"audio": {"volumen_general": 0.9, "volumen_efectos": 0.6, "atenuacion_voz": 0.5}}) if hasattr(cifrado, "escribir_json") else \
		ruta.write_text('{"audio": {"volumen_general": 0.9, "volumen_efectos": 0.6, "atenuacion_voz": 0.5}}', encoding="utf-8")
	c = Config()
	assert c.obtener("audio.volumen_general") == 1.0                       # era el de fábrica antiguo: se sube
	assert c.obtener("audio.volumen_efectos") == 0.6                       # lo había elegido el jugador: se respeta
	assert c.obtener("audio.atenuacion_voz") == 0.25
	assert c.obtener("audio.volumen_revisado_144") is True
	c.poner("audio.volumen_general", 0.9)
	assert Config().obtener("audio.volumen_general") == 0.9                # solo una vez


# ---------------------------------------------------------------------- sonido binaural calculado por el juego
@necesita_openal
def test_el_calculo_por_el_juego_da_estereo_binaural():
	import ctypes
	m = M.MotorOpenAL(hrtf=True, salida="medicion")
	try:
		assert m.por_el_juego and m.binaural and not m.motivo_hrtf()
		al = m.al
		x = (np.random.default_rng(1).standard_normal(48000) * 8000).astype(np.int16)
		b, f = ctypes.c_uint(), ctypes.c_uint()
		al.alGenBuffers(1, ctypes.byref(b))
		al.alBufferData(b.value, M.AL_FORMAT_MONO16, x.ctypes.data, x.nbytes, 48000)
		al.alGenSources(1, ctypes.byref(f))
		al.alSourcei(f.value, M.AL_BUFFER, b.value)
		al.alSource3f(f.value, M.AL_POSITION, -1.0, 0.0, 0.0)              # a la izquierda
		al.alSourcePlay(f.value)
		y = m.calcular_muestras(9600).astype(float)
		izq, der = np.sqrt((y ** 2).mean(0))
		assert izq > 3 * der
		assert all(m.elegir_hrtf(h) for h in m.hrtfs())                  # las ocho cabezas, también así
	finally:
		m.cerrar()


@necesita_openal
def test_automatico_pasa_al_calculo_por_el_juego_si_windows_no_da_estereo(monkeypatch):
	monkeypatch.setattr(M.MotorOpenAL, "_abrir_sdl", lambda self: None)     # la decisión, sin abrir la salida real
	class SoloSieteUno(M.MotorOpenAL):
		def _leer_estado(self):
			super()._leer_estado()
			if not getattr(self, "por_el_juego", False):
				self.hrtf_estado, self.binaural = M.ALC_HRTF_UNSUPPORTED_FORMAT_SOFT, False
	try:
		m = SoloSieteUno(hrtf=True, salida="auto")
	except OSError:                                                       # p. ej. las máquinas de GitHub: sin tarjeta de sonido
		pytest.skip("este equipo no tiene dispositivo de sonido")
	try:
		assert m.por_el_juego and m.binaural and m.motivo_salida
	finally:
		m.cerrar()
	m = M.MotorOpenAL(hrtf=False, salida="auto")                          # sin HRTF pedido no hace falta
	try:
		assert not m.por_el_juego
	finally:
		m.cerrar()


@necesita_openal
def test_la_salida_por_sdl_entrega_y_se_cierra_sin_bloquearse_aunque_python_este_ocupado():
	"""Con el controlador de audio de verdad (el de pruebas, «dummy», solo deja una salida): en un proceso aparte."""
	import subprocess
	codigo = (
		"import sys, time, threading; sys.path.insert(0, r'" + RAIZ + "'); import pygame; pygame.init()\n"
		"from juego.audio import motor as M\n"
		"try:\n"
		"    pygame.mixer.init(); m = M.MotorOpenAL(hrtf=True, salida='juego')\n"
		"except (pygame.error, OSError):\n"
		"    print('SIN_SALIDA'); sys.exit(0)\n"
		"if not m.por_el_juego: print('SIN_SALIDA'); sys.exit(0)\n"
		"t0 = time.perf_counter()\n"
		"while time.perf_counter() - t0 < 0.6:\n"
		"    sum(i * i for i in range(5000)); m.elegir_hrtf(m.hrtfs()[0])\n"
		"hecho = threading.Event(); threading.Thread(target=lambda: (m.cerrar(), hecho.set()), daemon=True).start(); hecho.wait(5)\n"
		"print('ENTREGAS', m.entregas, 'CERRADO', hecho.is_set())\n")
	entorno = {k: v for k, v in os.environ.items() if k not in ("SDL_AUDIODRIVER", "ALSOFT_CONF")}
	r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=60, env=entorno)
	if "SIN_SALIDA" in r.stdout:
		pytest.skip("este equipo no tiene salida de audio")
	assert "CERRADO True" in r.stdout, r.stdout + r.stderr
	assert int(r.stdout.split("ENTREGAS")[1].split()[0]) > 10


@necesita_openal
def test_una_batalla_suena_al_nivel_de_un_juego_de_accion():
	from medir_volumen import medir_escena
	r = medir_escena()
	assert -24.0 <= r["lufs"] <= -14.0, r                                 # antes de la 1.4.4: -27,4 LUFS
	assert r["pico_dbfs"] <= 0.0


# ---------------------------------------------------------------------- baliza hacia un vehículo (foro: tutoriales del jeep y del avión)
def test_la_baliza_hacia_un_vehiculo_avisa_de_la_llegada_una_sola_vez(app_robot):
	"""Antes, con un destino que se mueve, «Has llegado» se repetía en cada fotograma y el lector no podía con ello."""
	from juego.interfaz import ayudas, partida
	from juego.mundo import catalogo
	app = app_robot
	partida.iniciar_local(app, catalogo.ficha("campo_instruccion"), "entrenamiento", bots=0)
	for _ in range(10):
		app.paso(1 / 60, [])
	juego = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	juego.aparecer("base", "asalto")
	for _ in range(30):
		app.paso(1 / 60, [])
	while type(app.pila[-1]).__name__ != "PantallaJuego":
		app.quitar(app.pila[-1])
	v = next(x for x in juego.f.sim.vehiculos.values() if not x.destruido and x.libre() is not None)
	dichos = []
	original = app.voz.decir
	app.voz.decir = lambda t, *a, **k: (dichos.append(t), original(t, *a, **k))
	juego.baliza = ayudas.Baliza(juego.nav, "el vehículo", list(v.pos), juego._loc(),
								 lambda: next((list(x["pos"]) for x in juego.estado.get("vehiculos", []) if x.get("id") == v.id), None))
	s = juego.f.sim.soldados[juego.jid]
	s.pos = [v.pos[0] + 3, v.pos[1], v.pos[2]]
	for _ in range(180):                                                   # tres segundos al lado
		app.paso(1 / 60, [])
	assert sum("llegado" in t for t in dichos) == 1
	s.pos = [v.pos[0] + 60, v.pos[1], v.pos[2]]                           # se aleja: vuelve a guiar
	for _ in range(30):
		app.paso(1 / 60, [])
	s.pos = [v.pos[0] + 3, v.pos[1], v.pos[2]]
	for _ in range(30):
		app.paso(1 / 60, [])
	assert sum("llegado" in t for t in dichos) == 2


def test_las_ordenes_de_mando_de_un_caido_se_hacen_una_sola_vez():
	"""Antes, estando caído (también antes de aparecer), cmd_asumir y compañía se ejecutaban al recibir la entrada y otra
	vez en el paso: «Eres el comandante de tu bando» sonaba dos veces."""
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.entidades import Entrada
	from juego.simulacion.simulacion import Simulacion
	sim = Simulacion(catalogo.construir(catalogo.ficha("valle_del_trigo")), None, {"tickets": 100}, semilla=3)
	s = sim.añadir_soldado("Jugador", "A", False, "asalto")
	sim.poner_modo(modos.crear("conquista"))
	assert not s.vivo
	sim.entrada(s.id, Entrada(acciones=["cmd_asumir"]))
	sim.paso()
	sim.paso()
	assert sum(1 for e in sim.sacar_eventos() if e.get("tipo") == "cmd_jefe") == 1


# ---------------------------------------------------------------------- progreso de la descarga de una actualización (como en Puerto Bravo)
def _descarga_simulada(app, monkeypatch, pasos):
	import threading
	import time

	import pygame

	from juego.interfaz import pantallas
	from juego.servicios import actualizador as act
	sigue = threading.Event()
	vistos = {}

	def falsa(cfg, info, progreso=None, cancelado=None):
		for hecho in pasos:
			if cancelado is not None and cancelado():
				raise act.ErrorCancelado("Descarga cancelada. Podrá continuarla más tarde.")
			progreso("descarga", hecho, info.tamano)
			vistos["ultimo"] = hecho
			sigue.wait(2)
			sigue.clear()
		raise act.ErrorRed("fin de la prueba")
	monkeypatch.setattr(act, "descargar_y_preparar", falsa)
	monkeypatch.setattr(act, "puede_instalar", lambda cfg: True)
	dichos = []
	monkeypatch.setattr(app.voz, "decir", lambda t, *a, **k: dichos.append(str(t)))
	info = act.InfoActualizacion("9.9.9", "x.zip", "https://ejemplo.invalid/x.zip", "0" * 64, 430 * 2 ** 20)
	pantallas._resultado_actualizacion(app, {"info": info, "url": "https://ejemplo.invalid/m.json"}, True)
	menu = app.pila[-1]
	next(o for o in menu.opciones if "Actualizar" in str(o.texto)).accion()
	espera = app.pila[-1]
	assert type(espera).__name__ == "EsperaHilo"

	def tecla(k):
		espera.tecla(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=""))

	def esperar(cond):
		fin = time.time() + 3
		while not cond() and time.time() < fin:
			time.sleep(0.01)
	return espera, dichos, tecla, sigue, vistos, esperar


def test_durante_la_descarga_una_tecla_dice_el_porcentaje_y_los_megas(app_robot, monkeypatch):
	import pygame
	app = app_robot
	mb = 2 ** 20
	espera, dichos, tecla, sigue, vistos, esperar = _descarga_simulada(app, monkeypatch, [180 * mb, 300 * mb])
	assert "430 megas" in dichos[-1] and "cualquier tecla" in dichos[-1]
	esperar(lambda: vistos.get("ultimo") == 180 * mb)
	tecla(pygame.K_SPACE)
	assert dichos[-1] == "41 por ciento: 180 de 430 megas."
	sigue.set()
	esperar(lambda: vistos.get("ultimo") == 300 * mb)
	tecla(pygame.K_a)
	assert dichos[-1] == "69 por ciento: 300 de 430 megas."
	assert app.pila[-1] is espera                          # sigue descargando: la tecla no la cierra
	sigue.set()
	esperar(lambda: not espera.hilo.is_alive())
	app.paso(1 / 60, [])
	assert any("No se ha podido actualizar" in t for t in dichos)


def test_escape_cancela_la_descarga_y_lo_avisa(app_robot, monkeypatch):
	import pygame
	app = app_robot
	mb = 2 ** 20
	espera, dichos, tecla, sigue, vistos, esperar = _descarga_simulada(app, monkeypatch, [50 * mb, 100 * mb, 150 * mb])
	esperar(lambda: vistos.get("ultimo") == 50 * mb)
	tecla(pygame.K_ESCAPE)
	assert dichos[-1] == "Cancelando la descarga..."
	assert app.pila[-1] is espera                          # espera a que el hilo lo note: no deja nada a medias
	sigue.set()
	esperar(lambda: not espera.hilo.is_alive())
	app.paso(1 / 60, [])
	assert espera not in app.pila
	assert "Descarga cancelada" in dichos[-1]
	assert vistos["ultimo"] == 50 * mb


def test_texto_de_progreso_de_cada_fase():
	from juego.interfaz.pantallas import texto_progreso
	mb = 2 ** 20
	assert texto_progreso("descarga", 0, 0) == "0 megas descargados."
	assert texto_progreso("descarga", 430 * mb, 430 * mb) == "100 por ciento: 430 de 430 megas."
	assert "Comprobando" in texto_progreso("verificacion", 0, 1)
	assert texto_progreso("extraccion", 50, 200).endswith("25 por ciento.")
	assert texto_progreso("preparacion", 0, 1) == "Preparando la instalación."
