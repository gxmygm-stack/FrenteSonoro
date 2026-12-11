"""Pruebas de la 1.4.3: delante y detrás, arriba y abajo, y el HRTF con salidas que no son estéreo."""
import os

from juego.audio import motor as motor_audio
from juego.audio.motor import MotorAudio, Sonido


def _sonido(m, rel):
	s = Sonido(1, "x", rel, "efectos", 1.0, 1.0, False, True, 6.0, 1000.0, 1.0, None, 1)
	m._calcular(s)
	return s


def test_lo_de_detras_suena_mas_apagado():
	m = MotorAudio()
	m.realce_detras = 0.5
	delante, detras = _sonido(m, (0.0, 3.0, 0.0)), _sonido(m, (0.0, -3.0, 0.0))
	assert detras._hf < delante._hf
	assert detras._g < delante._g
	m.realce_detras = 0.0
	assert abs(_sonido(m, (0.0, -3.0, 0.0))._hf - delante._hf) < 1e-9


def test_arriba_mas_agudo_y_abajo_mas_grave():
	m = MotorAudio()
	m.realce_altura = 0.03
	assert _sonido(m, (0.0, 0.5, 3.0))._te > 1.0
	assert _sonido(m, (0.0, 0.5, -3.0))._te < 1.0
	assert _sonido(m, (3.0, 0.0, 0.0))._te == 1.0
	m.realce_altura = 0.0
	assert _sonido(m, (0.0, 0.5, 3.0))._te == 1.0


def test_con_hrtf_se_pide_salida_estereo_para_auriculares(monkeypatch, tmp_path):
	monkeypatch.delenv("ALSOFT_CONF", raising=False)
	monkeypatch.setattr(motor_audio.rutas, "config", lambda: tmp_path)
	ruta = motor_audio.preparar_config_openal(estereo=True)
	texto = open(ruta, encoding="utf-8").read()
	assert "channels = stereo" in texto and "stereo-mode = headphones" in texto
	monkeypatch.delenv("ALSOFT_CONF", raising=False)
	texto = open(motor_audio.preparar_config_openal(estereo=False), encoding="utf-8").read()
	assert "channels" not in texto
	os.environ.pop("ALSOFT_CONF", None)


def test_el_motor_explica_por_que_no_hay_hrtf():
	assert MotorAudio().motivo_hrtf()
