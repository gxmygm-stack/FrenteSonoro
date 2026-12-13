"""Pruebas de la 1.4.9: realismo e inmersión del sonido 3D (con el motor base, el nulo y una OpenAL simulada)."""
import math
import struct
import time

import numpy as np
import pytest

from juego.audio import mezcla as MZ
from juego.audio import motor as M
from juego.audio import seguimiento_cabeza as SC
from juego.audio.ambiente_mundo import elegir_orilla, puntos_costa


def _motor():
	m = M.MotorAudio()
	m.registrar("x", np.zeros(4410, dtype=np.int16), 44100)
	m.registrar("paso_tierra", np.zeros(4410, dtype=np.int16), 44100)
	m.registrar("amb", np.zeros(4410, dtype=np.int16), 44100)
	m.oyente((0.0, 0.0, 0.0), 0.0)
	return m


# ---------------------------------------------------------------------- Doppler
def test_doppler_velocidad_relativa_al_oido():
	m = _motor()
	s = m.sonidos[m.reproducir("x", (0.0, 50.0, 0.0), "efectos", vel=(0.0, -100.0, 0.0))]
	assert s._vel_fija and s._vrel[1] < -99.0                 # se acerca de frente: velocidad hacia ti
	m.oyente((0.0, 0.0, 0.0), 90.0)                            # mirando al este: lo que viene del norte, por la izquierda
	m._calcular(s)
	assert s._vrel[0] > 99.0                                   # se mueve hacia tu derecha (de tu izquierda a tu derecha)
	m.doppler = False
	m._calcular(s)
	assert s._vrel == (0.0, 0.0, 0.0)


def test_doppler_se_estima_con_los_cambios_de_posicion(monkeypatch):
	m = _motor()
	reloj = [100.0]
	monkeypatch.setattr(M.time, "monotonic", lambda: reloj[0])
	sid = m.reproducir("x", (0.0, 100.0, 0.0), "efectos")
	for i in range(1, 6):
		reloj[0] += 0.1
		m.mover(sid, (0.0, 100.0 - 5.0 * i, 0.0))             # 50 m/s hacia el oyente
		m.mover(sid, (0.0, 100.0 - 5.0 * i, 0.0))             # el fotograma repite la instantánea: no cuenta
	s = m.sonidos[sid]
	assert s.vel is not None and abs(s.vel[1] + 50.0) < 1.0
	m._calcular(s)
	assert s._vrel[1] < -45.0
	m.mover(sid, (900.0, 0.0, 0.0))                            # un salto (aparición): no es una velocidad
	reloj[0] += 0.1
	m.mover(sid, (900.0, 0.0, 0.0))
	assert s.vel is None or math.hypot(*s.vel) < 400


def test_los_sonidos_pegados_a_ti_no_tienen_doppler():
	m = _motor()
	s = m.sonidos[m.reproducir("x", None, "efectos", vel=(0.0, -300.0, 0.0))]
	assert s._vrel == (0.0, 0.0, 0.0)


class _AL:
	"""OpenAL simulada: apunta las llamadas."""

	def __init__(self):
		self.llamadas = []

	def __getattr__(self, nombre):
		def f(*args):
			self.llamadas.append((nombre, args))
			return 0
		return f


def test_openal_recibe_la_velocidad_en_sus_ejes():
	mo = object.__new__(M.MotorOpenAL)
	M.MotorAudio.__init__(mo)
	mo.al = _AL()
	mo.filtros = {}
	mo.ext = {"radio": True, "angulos": False}
	mo._ranuras = {}
	mo._slot = 0
	mo.buffers["x"] = (1, None)
	mo.duraciones["x"] = 1.0
	mo.oyente((0.0, 0.0, 0.0), 0.0)
	s = M.Sonido(1, "x", (0.0, 30.0, 2.0), "vehiculos", 1.0, 1.0, True, False, 6.0, 900.0, 1.0, None, 1)
	s.vel, s._vel_fija, s.radio = (10.0, -80.0, 5.0), True, 3.0
	mo._calcular(s)
	s.fuente = 7
	mo._aplicar(s)
	vel = [a for n, a in mo.al.llamadas if n == "alSource3f" and a[1] == M.AL_VELOCITY]
	assert vel and vel[-1][2:] == pytest.approx((10.0, 5.0, 80.0))     # OpenAL: X derecha, Y arriba, -Z delante
	radio = [a for n, a in mo.al.llamadas if n == "alSourcef" and a[1] == M.AL_SOURCE_RADIUS]
	assert radio and radio[-1][2] == 3.0


# ---------------------------------------------------------------------- absorción del aire
def test_absorcion_del_aire_por_distancia_y_clima():
	m = _motor()
	cerca = m.sonidos[m.reproducir("x", (0.0, 20.0, 0.0), "efectos")]
	lejos = m.sonidos[m.reproducir("x", (0.0, 300.0, 0.0), "efectos")]
	muy = m.sonidos[m.reproducir("x", (0.0, 1500.0, 0.0), "efectos")]
	assert cerca._aire > 0.95 > lejos._aire > muy._aire >= 0.05
	assert lejos._hf < cerca._hf                               # los agudos de lo lejano bajan de forma continua
	m.clima_aire = M.AIRE_CLIMA["niebla"]
	m._calcular(lejos)
	niebla = lejos._aire
	m.clima_aire = 1.0
	m._calcular(lejos)
	assert niebla < lejos._aire
	m.absorcion = False
	m._calcular(lejos)
	assert lejos._aire == 1.0
	# Las señales de orientación y el ambiente nunca pierden agudos por la distancia.
	nav = m.sonidos[m.reproducir("x", (0.0, 300.0, 0.0), "navegacion")]
	assert nav._aire == 1.0


# ---------------------------------------------------------------------- orientación 3D
def test_mirar_arriba_pone_delante_lo_que_esta_encima():
	m = _motor()
	m.oyente((0.0, 0.0, 0.0), 0.0, cabeceo=90.0)
	x, y, z = m.a_oyente((0.0, 0.0, 10.0))
	assert y > 9.9 and abs(z) < 0.2                            # (el cabeceo se limita a 89 grados)
	m.oyente((0.0, 0.0, 0.0), 0.0, alabeo=90.0)               # alabeado a la derecha: el suelo queda a tu derecha
	x, y, z = m.a_oyente((0.0, 0.0, -10.0))
	assert x > 9.9
	m.orientacion_3d = False
	m.oyente((0.0, 0.0, 0.0), 0.0, cabeceo=90.0)
	assert m.a_oyente((0.0, 0.0, 10.0))[2] > 9.9
	# Sin cabeceo ni alabeo, igual que siempre.
	m.orientacion_3d = True
	m.oyente((5.0, 5.0, 0.0), 37.0)
	from juego.mundo import geometria as geo
	assert m.a_oyente((20.0, -3.0, 4.0)) == pytest.approx(geo.a_relativo((5.0, 5.0, 0.0), 37.0, (20.0, -3.0, 4.0)))


# ---------------------------------------------------------------------- seguimiento de cabeza
def test_paquete_de_opentrack():
	datos = struct.pack("<6d", 1.0, 2.0, 3.0, 30.0, -10.0, 5.0)
	assert SC.parsear_paquete(datos) == (30.0, -10.0, 5.0)
	assert SC.parsear_paquete(datos, invertir_giro=True) == (-30.0, -10.0, 5.0)
	assert SC.parsear_paquete(datos[:40]) is None
	assert SC.parsear_paquete(struct.pack("<6d", 0, 0, 0, float("nan"), 0, 0)) is None
	assert SC.parsear_paquete(struct.pack("<6d", 0, 0, 0, 500.0, 200.0, 0)) == (180.0, 90.0, 0.0)
	assert SC.parsear_paquete(b"") is None


def test_la_cabeza_gira_solo_el_oido(monkeypatch):
	seg = SC.SeguidorCabeza()
	seg.recibir(90.0, 0.0, 0.0)
	for _ in range(50):
		seg._t_suave -= 0.05
		y, p, r = seg.angulos()
	assert abs(y - 90.0) < 1.0
	monkeypatch.setattr(SC, "_seguidor", seg)
	m = _motor()
	m.oyente((0.0, 0.0, 0.0), 0.0)
	assert m.a_oyente((10.0, 0.0, 0.0))[1] > 9.9              # el este, delante: la cabeza mira a la derecha
	seg._t_ultimo = time.monotonic() - 5.0                    # deja de llegar nada: la cabeza vuelve al centro
	for _ in range(60):
		seg._t_suave -= 0.05
		y, p, r = seg.angulos()
	assert abs(y) < 2.0


def test_configurar_el_seguidor_no_bloquea():
	t = time.perf_counter()
	seg = SC.configurar(True, 0)                               # puerto 0: el sistema elige uno libre; nadie manda nada
	try:
		assert seg is not None and not seg.activo()
		assert seg.angulos() == pytest.approx((0.0, 0.0, 0.0))
	finally:
		SC.configurar(False)
	assert time.perf_counter() - t < 2.0 and SC.seguidor() is None


# ---------------------------------------------------------------------- perfiles, escucha y conmoción
def test_perfiles_de_mezcla():
	mz = MZ.Mezcla()
	mz.empujar(1.0)
	assert mz.hdr == 0.0                                       # táctico: sin HDR
	mz.poner_perfil("realista")
	mz.empujar(1.0, 1.0)
	assert mz.factor_hdr("combate") == pytest.approx(1 - MZ.PERFILES["realista"]["hdr_baja"])
	assert mz.factor_hdr("voz") == 1.0 and mz.factor_hdr("orientacion") == 1.0
	mz._hdr_hasta -= 2.0
	mz.fotograma()
	assert mz.hdr == 0.0                                       # suelta en su tiempo
	mz.poner_perfil("cintas")
	assert mz.curva_perfil(0.1, "combate") > 0.1               # lo flojo sube (compresión)
	assert mz.curva_perfil(0.1, "voz") == 0.1
	mz.poner_perfil("inventado")
	assert mz.perfil == "tactico"


def test_hdr_no_aparta_la_explosion_que_lo_provoca():
	m = _motor()
	m.mezcla.poner_perfil("realista")
	m.mezcla.empujar(1.0, 5.0)
	normal = m.sonidos[m.reproducir("x", (0.0, 5.0, 0.0), "efectos")]
	exento = m.sonidos[m.reproducir("x", (0.0, 5.0, 0.0), "efectos", exento=True)]
	assert exento._g > normal._g * 2


def test_modo_escucha_baja_el_ambiente_y_sube_lo_cercano():
	m = _motor()
	amb = m.sonidos[m.reproducir("amb", None, "ambiente")]
	paso = m.sonidos[m.reproducir("paso_tierra", (0.0, 8.0, 0.0), "efectos", realzable=True)]
	g_amb, g_paso, lf_paso = amb._g, paso._g, paso._lf
	m.mezcla.escucha_objetivo = 1.0
	for i in range(40):
		m.mezcla.fotograma(False, time.monotonic() + 0.05 * (i + 1))
	assert m.mezcla.escucha > 0.95
	m._calcular(amb)
	m._calcular(paso)
	assert amb._g < g_amb * 0.7 and paso._g > g_paso * 1.5 and paso._lf < lf_paso
	assert m.mezcla.factor_musica < 0.7


def test_conmocion_cierra_los_agudos_salvo_lo_protegido():
	mz = MZ.Mezcla()
	mz.poner_conmocion(3.0)
	mz.fotograma()
	assert mz.conmocion > 0.9
	assert mz.agudos_supresion("combate") < 0.2 and mz.agudos_supresion("voz") == 1.0 and mz.agudos_supresion("orientacion") == 1.0
	mz._conm_hasta = time.monotonic() - 0.1
	mz.fotograma()
	assert mz.conmocion == 0.0


# ---------------------------------------------------------------------- conos, materiales y ranuras
def test_cono_de_la_boca_del_arma():
	assert M.factor_cono((0, 1, 0), (0, 0, 0), (0, 10, 0), M.CONO_ARMA) == (1.0, 1.0)            # te apunta
	g, hf = M.factor_cono((0, 1, 0), (0, 0, 0), (0, -10, 0), M.CONO_ARMA)                       # dispara hacia el otro lado
	assert g == M.CONO_ARMA[2] and hf == M.CONO_ARMA[3]
	g2, _ = M.factor_cono((0, 1, 0), (0, 0, 0), (10, 0, 0), M.CONO_ARMA)                        # de lado: entre medias
	assert M.CONO_ARMA[2] < g2 < 1.0


def test_oclusion_por_material():
	from juego.interfaz.audio_mundo import MATERIALES_OCLUSION as T
	assert T["follaje"][1] > T["madera"][1] > T["piedra"][1] > T["hormigon"][1]
	assert T["follaje"][2] > T["madera"][2] > T["ladrillo"][2] >= T["hormigon"][2]
	m = _motor()
	m.ocluir = lambda pos: T["madera"]
	s = m.sonidos[m.reproducir("x", (0.0, 30.0, 0.0), "efectos")]
	assert s._g_ocl == T["madera"][1] and s._hf_ocl == T["madera"][2]
	m.ocluir = lambda pos: 1.0                                  # la forma de antes (un número) sigue valiendo
	m._calcular(s)
	assert s._g_ocl == pytest.approx(0.45) and s._hf_ocl == pytest.approx(0.15)


def test_eco_va_a_la_ranura_del_sitio_de_la_fuente():
	m = _motor()
	m.recinto_de = lambda pos: "interior" if pos[0] > 50 else "exterior"
	dentro = m.sonidos[m.reproducir("x", (60.0, 0.0, 0.0), "efectos")]
	fuera = m.sonidos[m.reproducir("x", (10.0, 0.0, 0.0), "efectos")]
	propio = m.sonidos[m.reproducir("x", None, "efectos")]
	nav = m.sonidos[m.reproducir("x", (60.0, 0.0, 0.0), "navegacion")]
	assert m.ranura_de(dentro) == "interior" and m.ranura_de(fuera) == "exterior"
	assert m.ranura_de(propio) == "exterior" and m.ranura_de(nav) is None
	m.poner_recintos("cabina")
	assert m.ranura_de(propio) == "cabina"
	g = M.ganancias_ranuras("interior")
	assert g["interior"] == 1.0 and g["exterior"] < 1.0 and g["cabina"] == 0.0
	m.reverb_realista = False
	assert m.ranura_de(propio) is None and m.ranura_de(dentro) == "exterior"


def test_valores_eax():
	v = M.valores_eax("piedra", 0.4, 1.2, (0.5, 0.0, 0.0))
	assert len(v) == 27 and v[2] == 0.4 and v[5] == 1.2 and v[10:13] == [0.5, 0.0, 0.0] and isinstance(v[-1], int)
	assert sum(n if n else 1 for _e, n in M.EAX_PARAMETROS) == 27
	for nombre in M.EAX_PRESETS:
		assert len(M.EAX_PRESETS[nombre]) == 27, nombre


def test_retardo_sin_extension_sale_en_su_fotograma(monkeypatch):
	m = _motor()
	reloj = [10.0]
	monkeypatch.setattr(M.time, "monotonic", lambda: reloj[0])
	assert m.reproducir("x", (0.0, 5.0, 0.0), "efectos", retardo=0.04) is None
	assert len(m._diferidos) == 1 and not any(s.clave == "x" and not s.relativo for s in m.sonidos.values())
	reloj[0] += 0.05
	m._sacar_diferidos(reloj[0])
	assert any(s.clave == "x" and not s.relativo for s in m.sonidos.values()) and not m._diferidos


# ---------------------------------------------------------------------- ambientes anclados
class _MapaAgua:
	def __init__(self):
		self.n, self.celda = 41, 5.0
		# El oeste es mar (x < 100) y el este, tierra.
		self.alturas = [(-3.0 if ix * 5.0 < 100 else 2.0) for iy in range(41) for ix in range(41)]


def test_la_orilla_esta_donde_acaba_el_agua():
	p = puntos_costa(_MapaAgua())
	assert len(p) > 0 and np.all(np.abs(p[:, 0] - 95.0) < 0.1)
	orilla = elegir_orilla(p, (150.0, 100.0), separacion=30.0)
	assert 1 <= len(orilla) <= 3
	assert all(abs(x - 95.0) < 0.1 for x, _y, _d in orilla)
	for i, a in enumerate(orilla):
		for b in orilla[i + 1:]:
			assert math.hypot(a[0] - b[0], a[1] - b[1]) >= 30.0
	assert elegir_orilla(p, (5000.0, 5000.0)) == []


def _audio_mundo(app):
	from juego.interfaz.audio_mundo import AudioMundo
	from juego.mundo import catalogo
	from juego.nucleo.config import POR_DEFECTO
	for clave in ("doppler", "absorcion_aire", "orientacion_3d", "reverb_realista", "cabina", "fuentes_grandes", "oclusion_materiales",
				  "ambientes_anclados", "fauna", "balistica", "explosiones_capas", "detalles_armas", "detalles_vehiculos", "foley",
				  "conmocion", "ecos_paredes", "oclusion", "retraso_por_distancia"):
		app.cfg.poner(f"audio.{clave}", POR_DEFECTO["audio"][clave], guardar=False)   # de fábrica, aunque otra prueba los cambiara
	return AudioMundo(app, catalogo.construir(catalogo.ficha("valle_del_trigo")), 1)


def test_frente_desde_los_disparos_lejanos_y_fauna_que_se_calla(app_robot):
	am = _audio_mundo(app_robot)
	amb = am.ambiente3d
	am.oyente = (100.0, 100.0, 10.0)
	amb.t = 50.0
	for i in range(5):
		amb.tiroteo((600.0, 100.0 + i, 10.0), 500.0)
	assert amb.fauna_callada_hasta < amb.t                      # lejos: la fauna sigue
	amb.actualizar(1.0, {}, {"clima": "despejado", "hora": "dia"}, True, False)
	assert amb.frente is not None and amb.frente[0] > 0.95     # el frente está al este
	h = amb.h.get("frente")
	if h is not None:
		s = am.motor.sonidos[h]
		assert not s.relativo and s.pos[0] > 300
	amb.tiroteo((120.0, 100.0, 10.0), 20.0)                     # tiroteo cerca: se callan entre 20 y 30 segundos
	assert 20.0 <= amb.fauna_callada_hasta - amb.t <= 30.0
	for _ in range(10):
		amb.actualizar(0.1, {}, {"clima": "despejado", "hora": "dia"}, True, False)
	assert amb.fauna_factor < 0.15
	am.parar_todo()


def test_lluvia_segun_el_refugio(app_robot):
	am = _audio_mundo(app_robot)
	am.banco.variantes["lluvia_metal"] = 1
	am.motor.registrar("lluvia_metal", np.zeros(4410, dtype=np.int16), 44100)
	amb = am.ambiente3d
	am.oyente = (100.0, 100.0, 10.0)
	amb.actualizar(0.5, {}, {"clima": "lluvia", "hora": "dia"}, False, True)     # en un vehículo cerrado
	h = amb.h.get("lluvia_arriba")
	assert h is not None
	s = am.motor.sonidos[h]
	assert s.clave.startswith("lluvia_metal") and s.relativo and s.sin_aislar and s.pos[2] > 0
	amb.actualizar(0.5, {}, {"clima": "despejado", "hora": "dia"}, False, False)
	for _ in range(20):
		amb.actualizar(0.2, {}, {"clima": "despejado", "hora": "dia"}, False, False)
	assert amb.h.get("lluvia_arriba") is None
	am.parar_todo()


# ---------------------------------------------------------------------- cabina, balística y armas
def test_cabina_cerrada_aisla_lo_de_fuera(app_robot):
	from juego.interfaz.audio_mundo import AISLAMIENTO
	from juego.simulacion import datos
	am = _audio_mundo(app_robot)
	tipo = next(k for k in datos.vehiculos() if datos.tipo_base(k) == "tanque" and (datos.vehiculos()[k].get("asientos") or [{}])[0].get("protegido"))
	yo = {"id": 1, "pos": [100, 100, 10], "vivo": True, "vehiculo": 9, "asiento": 0, "equipo": "A"}
	v = {"id": 9, "tipo": tipo, "pos": [100, 100, 10], "rumbo": 0, "cabeceo": 0, "alabeo": 0, "vel": 0, "vz": 0, "acel": 0, "vida": 100,
		 "destruido": False, "en_suelo": True, "asientos": [[1, 0, 0, 0, [], 0]], "equipo": "A"}
	am.actualizar({"t": 1.0, "yo": yo, "soldados": [], "vehiculos": [v], "clima": "despejado", "hora": "dia", "banderas": []}, 1 / 30, (100, 100, 12), 0.0)
	mo = am.motor
	assert mo.cabina == AISLAMIENTO["tanque"] and mo.recinto_oyente == "cabina"
	mo.registrar("x", np.zeros(4410, dtype=np.int16), 44100)
	fuera = mo.sonidos[mo.reproducir("x", (130.0, 100.0, 10.0), "efectos")]
	nav = mo.sonidos[mo.reproducir("x", (130.0, 100.0, 10.0), "navegacion")]
	assert fuera._aislado and not nav._aislado
	mo.cabina = None
	mo._calcular(fuera)
	g_libre, hf_libre = fuera._g, fuera._hf
	mo.cabina = AISLAMIENTO["tanque"]
	mo._calcular(fuera)
	assert fuera._g < g_libre * 0.6 and fuera._hf < hf_libre * 0.2
	app_robot.cfg.poner("audio.cabina", False, guardar=False)
	am.actualizar({"t": 1.1, "yo": yo, "soldados": [], "vehiculos": [v], "clima": "despejado", "hora": "dia", "banderas": []}, 1 / 30, (100, 100, 12), 0.0)
	assert mo.cabina is None
	app_robot.cfg.poner("audio.cabina", True, guardar=False)
	am.parar_todo()


def _con_sonido(am, *claves):
	for k in claves:
		am.banco.variantes[k] = 1
		am.motor.registrar(k, np.zeros(22050, dtype=np.int16), 44100)


def test_chasquido_supersonico_o_silbido_subsonico(app_robot):
	am = _audio_mundo(app_robot)
	_con_sonido(am, "bala_crack", "bala_silbido")
	am.oyente = (100.0, 100.0, 10.0)
	am.motor.oyente(am.oyente, 0.0)
	cpa = (101.0, 100.5, 10.4)
	antes = set(am.motor.sonidos)
	am.evento({"tipo": "bala_pasa", "pos": list(cpa), "supersonica": True, "distancia": 1.0, "desde": [400.0, 100.0, 10.0]})
	nuevos = [am.motor.sonidos[k] for k in set(am.motor.sonidos) - antes]
	crack = [s for s in nuevos if s.clave.startswith("bala_crack")]
	assert crack and tuple(crack[0].pos) == cpa and not crack[0].relativo    # en el punto de máximo acercamiento, a tu derecha
	antes = set(am.motor.sonidos)
	am.evento({"tipo": "bala_pasa", "pos": list(cpa), "supersonica": False, "distancia": 1.0, "desde": [400.0, 100.0, 10.0]})
	nuevos = [am.motor.sonidos[k] for k in set(am.motor.sonidos) - antes]
	silbido = [s for s in nuevos if s.clave.startswith("bala_silbido")]
	assert silbido and silbido[0].vel is not None and silbido[0].vel[0] < -100 and silbido[0].seguir is not None
	# Sin los campos nuevos: el sonido de siempre.
	antes = set(am.motor.sonidos)
	am.evento({"tipo": "bala_pasa", "pos": list(cpa)})
	assert any(am.motor.sonidos[k].clave.startswith("bala_pasa") for k in set(am.motor.sonidos) - antes)
	am.parar_todo()


def test_rafaga_a_cadencia_exacta(app_robot, monkeypatch):
	import juego.interfaz.audio_mundo as AMod
	am = _audio_mundo(app_robot)
	reloj = [0.0]
	monkeypatch.setattr(AMod.time, "monotonic", lambda: reloj[0])
	dat = {"automatica": True, "cadencia": 20.0}                # 1200 disparos por minuto: uno cada 50 ms
	momentos = []
	for paso in (0, 1, 3, 4, 6, 7, 9):                          # la simulación: pasos de 1/30 s, huecos de 33 y 67 ms
		reloj[0] = paso / 30.0
		momentos.append(reloj[0] + am._rafaga({"quien": 5, "arma": "mg42"}, dat))
	huecos = np.diff(momentos)
	assert np.allclose(huecos, 0.05, atol=1e-6)
	assert am._rafaga({"quien": 5, "arma": "mg42"}, {"automatica": False, "cadencia": 20}) == 0.0
	am.parar_todo()


def test_casquillos_segun_el_suelo_y_barro_en_los_pasos(app_robot):
	from juego.interfaz.audio_mundo import CASQUILLO_SUELO, CUERPO_SUELO
	assert CASQUILLO_SUELO["hormigon"] == "piedra" and CASQUILLO_SUELO["metal"] == "metal" and CASQUILLO_SUELO["nieve"] == "nieve"
	assert CUERPO_SUELO["barro"] == "barro" and CUERPO_SUELO["tierra"] == "hierba"
	am = _audio_mundo(app_robot)
	am.barro = 0.5
	x, y = 100.0, 100.0
	from juego.mundo.mapa import SUPERFICIES
	_, sup = am.mapa.suelo(x, y, am.mapa.altura(x, y) + 0.5)
	if SUPERFICIES.get(sup, ("tierra",))[0] in ("tierra", "hierba"):
		assert am._suelo_de((x, y, am.mapa.altura(x, y))) == "barro"
	am.parar_todo()


# ---------------------------------------------------------------------- modo escucha: tecla y mando
def test_tecla_de_modo_escucha_sin_choques():
	from juego.interfaz.teclado import Teclado
	tk = Teclado()
	a = tk.acciones["escuchar"]
	assert a.mantener and a.contexto == "pie" and a.combos
	for b in tk.acciones.values():
		if b.id != "escuchar" and b.contexto in ("pie", "general"):
			assert not any(k == a.combos[0][0] for k, _m in b.combos), b.id   # nadie más usa esa tecla (ni con modificador)


def test_modo_escucha_quieto_y_agachado(app_robot):
	am = _audio_mundo(app_robot)
	tecla = app_robot.teclado.acciones["escuchar"].combos[0][0]

	class Estado:
		def __init__(self, abajo):
			self.abajo = abajo

		def __getitem__(self, k):
			return self.abajo and k == tecla
	app_robot.estado_teclas = lambda: Estado(True)
	am._escuchar({"vivo": True, "vel": 0.0, "postura": "agachado"})
	assert am.escuchando and am.motor.mezcla.escucha_objetivo == 1.0
	am._escuchar({"vivo": True, "vel": 3.0, "postura": "agachado"})        # andando: no
	assert not am.escuchando and am.motor.mezcla.escucha_objetivo == 0.0
	app_robot.estado_teclas = lambda: Estado(False)
	am._escuchar({"vivo": True, "vel": 0.0, "postura": "tumbado"})
	assert not am.escuchando
	am.parar_todo()


def test_escuchar_se_puede_poner_en_un_boton(app_robot):
	from juego.interfaz.mando import Mando
	md = getattr(app_robot, "mando", None) or Mando(app_robot)
	md.asignar("pie", "touchpad", "escuchar")
	assert md.asignacion("pie").get("touchpad") == "escuchar"
	md.de_fabrica()


# ---------------------------------------------------------------------- opciones
def test_opciones_nuevas_y_sus_valores_de_fabrica():
	from juego.nucleo.config import POR_DEFECTO
	a = POR_DEFECTO["audio"]
	for clave in ("doppler", "absorcion_aire", "orientacion_3d", "reverb_realista", "cabina", "fuentes_grandes", "oclusion_materiales",
				  "ambientes_anclados", "fauna", "balistica", "explosiones_capas", "detalles_armas", "detalles_vehiculos", "foley", "conmocion",
				  "ecos_paredes", "convolucion"):
		assert a[clave] is True, clave
	assert a["acufeno"] is False and a["seguimiento_cabeza"] is False and a["perfil_mezcla"] == "tactico" and a["cabeza_puerto"] == 4242
	assert POR_DEFECTO["mando"]["vibracion_entorno"] is True


def test_menus_de_realismo_y_cabeza_tienen_ayuda(app_robot):
	from juego.interfaz.pantallas import _opciones_cabeza, _opciones_realismo
	for ops in (_opciones_realismo(app_robot), _opciones_cabeza(app_robot)):
		assert ops
		for o in ops:
			assert getattr(o, "ayuda", ""), o


def test_las_senales_de_orientacion_no_se_inclinan_con_la_mira():
	m = _motor()
	m.oyente((0.0, 0.0, 0.0), 0.0, cabeceo=40.0)
	baliza = m.sonidos[m.reproducir("x", (0.0, 50.0, 0.0), "navegacion")]
	disparo = m.sonidos[m.reproducir("x", (0.0, 50.0, 0.0), "efectos")]
	assert abs(baliza._rel[2]) < 1e-6                           # sigue a la altura del oído
	assert disparo._rel[2] < -20.0                              # el disparo, debajo de la mira levantada


def test_eventos_de_la_fisica_suenan(app_robot):
	am = _audio_mundo(app_robot)
	_con_sonido(am, "rebote_blindaje", "suspension_golpe")
	am.oyente = (100.0, 100.0, 10.0)
	am.motor.oyente(am.oyente, 0.0)
	# Rebote en tu tanque (eres tripulación): ¡CLANG! dentro, pegado a ti, que no apaga la cabina.
	antes = set(am.motor.sonidos)
	am.evento({"tipo": "rebote_blindaje", "pos": [103.0, 100.0, 11.0], "vehiculo": 9, "tripulacion": [1], "rebota": True})
	nuevos = [am.motor.sonidos[k] for k in set(am.motor.sonidos) - antes]
	assert any(s.clave.startswith("rebote_blindaje") and s.relativo and s.sin_aislar for s in nuevos)
	# Choque: cuanto más pesado, más grave.
	tonos = []
	for masa in (1000, 57000):
		antes = set(am.motor.sonidos)
		am.evento({"tipo": "vehiculo_choque", "vehiculo": 3, "otro": 4, "pos": [110.0, 100.0, 10.0], "fuerza": 9.0, "contra": "vehiculo", "masa": masa, "masa_otro": 900})
		tonos += [am.motor.sonidos[k].tono for k in set(am.motor.sonidos) - antes if am.motor.sonidos[k].clave.startswith("vehiculo_choque")]
	assert len(tonos) == 2 and tonos[1] < tonos[0]
	# Bache y subsistema dañado: no fallan aunque falten campos.
	am.evento({"tipo": "vehiculo_bache", "vehiculo": 3, "pos": [101.0, 100.0, 10.0], "fuerza": 0.7, "superficie": "tierra"})
	am.evento({"tipo": "subsistema_dañado", "vehiculo": 3, "parte": "orugas", "pos": [101.0, 100.0, 10.0]})
	am.evento({"tipo": "granada_rebota", "pos": [104.0, 100.0, 10.0], "superficie": "piedra", "fuerza": 6.0})
	am.evento({"tipo": "onda_expansiva", "pos": [105.0, 100.0, 10.0], "potencia": 1.0, "radio": 30.0})
	am.evento({"tipo": "crater", "pos": [105.0, 100.0, 10.0], "radio": 3.0})
	am.parar_todo()


# ---------------------------------------------------------------------- ecos de las paredes y convolución
def _mapa_con_casa(puertas=()):
	from juego.mundo.mapa import Edificio, Mapa
	n = int(200 / 8) + 1
	m = Mapa({"id": "prueba"}, 200.0, 8.0, [1.0] * (n * n), [0] * (n * n))
	m.edificios.append(Edificio(1, "casa", 40.0, 40.0, 50.0, 50.0, 1.0, 1, "piedra", list(puertas)))
	m.indexar()
	return m


def test_la_pared_cercana_devuelve_el_eco_desde_su_lado():
	from juego.audio.reflexiones import Reflexiones, VELOCIDAD_SONIDO
	r = Reflexiones(_mapa_con_casa())
	oyente = (37.0, 45.0, 2.6)                                  # a 3 metros de la pared oeste de la casa
	refl = r.actualizar(oyente, 0.0)
	pared = [q for q in refl if q.direccion[0] > 0.9]
	assert pared and abs(pared[0].distancia - 3.0) < 0.2 and pared[0].material == "piedra" and pared[0].normal[0] < -0.9
	imagen, retraso, g, agudos = r.ecos(oyente, oyente)[0]
	assert imagen[0] > 42.5                                     # la fuente imagen, al otro lado de la pared
	assert abs(retraso - 6.0 / VELOCIDAD_SONIDO) < 0.002 and 0 < g < 1 and agudos > 0.5


def test_una_puerta_abierta_es_un_hueco_sin_eco():
	from juego.audio.reflexiones import Reflexiones
	r = Reflexiones(_mapa_con_casa([(40.0, 45.0)]))            # puerta justo enfrente, en la pared oeste
	refl = r.actualizar((37.0, 45.0, 2.6), 0.0)
	assert not any(q.direccion[0] > 0.9 for q in refl) and r.huecos >= 1


def test_dentro_de_una_sala_las_paredes_y_el_techo():
	from juego.audio.reflexiones import Reflexiones
	r = Reflexiones(_mapa_con_casa([(50.0, 45.0)]))            # puerta en la pared este
	refl = r.actualizar((42.0, 45.0, 2.6), 0.0)
	assert any(q.direccion[0] < -0.9 and abs(q.distancia - 2.0) < 0.1 for q in refl)   # la pared oeste, a 2 m
	assert any(q.direccion[2] > 0.9 for q in refl)                                    # el techo
	assert not any(q.direccion[0] > 0.9 for q in refl)                                # la del este tiene la puerta


def test_tus_pasos_junto_a_una_pared_tienen_eco(app_robot):
	from juego.audio.reflexiones import Reflexiones
	app_robot.cfg.poner("audio.ecos_paredes", True, guardar=False)   # otra prueba de menús puede haberla alternado
	am = _audio_mundo(app_robot)
	am.en_cabina = False
	am.reflexiones = Reflexiones(_mapa_con_casa())
	am.oyente = (37.0, 45.0, 2.6)
	am.motor.oyente(am.oyente, 0.0)
	_con_sonido(am, "paso_piedra")
	llamadas = []
	original = am.motor.reproducir

	def apuntar(clave, pos=None, categoria="efectos", *a, **k):
		llamadas.append((clave, pos, categoria, k))
		return original(clave, pos, categoria, *a, **k)
	am.motor.reproducir = apuntar
	am._t_ecos = 0.0
	am.sonar("paso_piedra", None, "efectos", 0.6)
	ecos = [c for c in llamadas if c[3].get("recinto") == "ninguno"]
	assert len(llamadas) >= 2 and ecos                        # el paso y su eco
	clave, rel, _cat, k = ecos[0]
	assert k["relativo"] and rel[0] > 0.5 and k["hf_fijo"] > 0 and abs(k["retardo"] - 6.0 / 343.0) < 0.003   # desde la pared, 17 ms después
	app_robot.cfg.poner("audio.ecos_paredes", False, guardar=False)
	am._t_ecos = 0.0
	llamadas.clear()
	am.sonar("paso_piedra", None, "efectos", 0.6)
	assert len(llamadas) == 1
	app_robot.cfg.poner("audio.ecos_paredes", True, guardar=False)
	am.motor.reproducir = original
	am.parar_todo()


def test_eleccion_de_la_respuesta_al_impulso(tmp_path):
	import soundfile as sf
	assert M.buscar_irs(tmp_path) == {}
	sf.write(str(tmp_path / "ir_iglesia.wav"), np.random.default_rng(1).standard_normal(4800).astype(np.float32), 48000)
	irs = M.buscar_irs(tmp_path)
	assert list(irs) == ["iglesia"]
	assert M.elegir_ir("interior", "iglesia", "blindado", "campo", irs) == ("interior", "iglesia")
	assert M.elegir_ir("interior", "madera", "blindado", "campo", irs) == (None, None)      # sin grabación: EAX
	assert M.elegir_ir("exterior", "iglesia", "blindado", "bosque", irs) == (None, None)
	x = M.preparar_ir(np.ones((10 * 48000,), dtype=np.float32), quitar_directo=False)
	assert x.shape == (int(M.MAX_IR_S * 48000), 1) and abs(float((x.astype(np.float64) ** 2).sum()) - 1.0) < 1e-4
	x = M.preparar_ir(np.ones((10 * 96000,), dtype=np.float32), 96000, quitar_directo=False)
	assert x.shape == (int(M.MAX_IR_S * 96000), 1)                                         # los segundos, a su frecuencia


def test_la_respuesta_al_impulso_pierde_el_sonido_directo():
	sr = 48000
	t = np.arange(sr) / sr
	cola = (np.random.default_rng(3).standard_normal((sr, 2)) * np.exp(-t / 0.2)[:, None] * 0.05).astype(np.float32)
	ir = np.zeros((sr + 1000, 2), dtype=np.float32)
	ir[1000:] = cola
	ir[1000] = [1.0, 0.9]                         # el directo: un pico enorme a los 1000 de silencio inicial
	x = M.preparar_ir(ir, sr)
	corte = 1000 + int(round(M.IR_SIN_DIRECTO_S * sr))
	assert 0.0025 <= M.IR_SIN_DIRECTO_S <= 0.005
	assert len(x) == len(ir) - corte                            # fuera el silencio, el directo y lo de justo después
	assert abs(float(x[0, 0])) < 1e-6                           # empieza con un fundido de entrada
	assert np.allclose((x.astype(np.float64) ** 2).sum(axis=0), 1.0, atol=1e-4)   # la cola, a energía 1 por canal
	f = int(round(M.IR_FUNDIDO_S * sr))
	esperado = cola[corte - 1000 + f:] / np.sqrt((cola[corte - 1000:].astype(np.float64) ** 2).sum(axis=0)).astype(np.float32)
	assert np.abs(x[f:] - esperado).max() < 0.05 * np.abs(esperado).max()       # el resto es la cola grabada


def test_ganancia_del_eco_grabado_en_su_rango():
	for tipo in M.TIPOS_IR:
		for ranura in ("interior", "exterior", "cabina"):
			assert 0.0 < M.ganancia_ir(tipo, ranura) <= 1.0                         # AL_EFFECTSLOT_GAIN va de 0 a 1
	# calibradas con el motor real a ±3 dB del eco EAX de cada sitio (ver el comentario de FACTOR_IR)
	assert 0.15 <= M.ganancia_ir("iglesia", "interior") <= 0.3
	assert 0.1 <= M.ganancia_ir("hormigon", "interior") <= 0.2
	assert 0.6 <= M.ganancia_ir("tunel", "interior") <= 1.0
	assert 0.25 <= M.ganancia_ir("bosque", "exterior") <= 0.45
	assert 0.07 <= M.ganancia_ir("metal", "interior") <= 0.15
	assert M.ganancia_ir("metal", "cabina") < M.ganancia_ir("metal", "interior") * 0.5    # la cabina, mucho más seca
	assert M.ganancia_ir("desconocido", None) == M.GANANCIA_IR


def test_las_grabaciones_de_serie_estan_y_tienen_creditos():
	irs = M.buscar_irs()
	assert set(irs) == set(M.TIPOS_IR)
	creditos = (M.carpeta_ir() / "CREDITOS.md").read_text(encoding="utf-8")
	import soundfile as sf
	for tipo, ruta in irs.items():
		assert ruta.name in creditos
		datos, sr = sf.read(str(ruta), dtype="float32", always_2d=True)
		assert sr in (44100, 48000) and datos.shape[1] in (1, 2) and len(datos) <= M.MAX_IR_S * sr + 1
		x = M.preparar_ir(datos, sr)
		assert len(x) > 0.2 * sr and np.isfinite(x).all()
