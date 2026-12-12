"""1.4.6 (foro, Byron Aguilar): los tutoriales hablan del mando a quien juega con mando, todos sus pasos se pueden hacer con
él, y el asistente de vuelo obedece a las palancas."""
from types import SimpleNamespace

import pygame
import pytest

from juego.interfaz import tutoriales
from juego.interfaz.mando import Mando


class _Cfg:
	def __init__(self, **valores):
		self.v = dict(valores)

	def obtener(self, clave, defecto=None):
		return self.v.get(clave, defecto)

	def poner(self, clave, valor):
		self.v[clave] = valor


def _juego(con_mando=True, **opciones):
	from juego.interfaz.teclado import Teclado
	app = SimpleNamespace(cfg=_Cfg(**opciones), voz=SimpleNamespace(decir=lambda *a, **k: None), pila=[])
	mando = Mando(app)
	mando.control = object()                   # un mando conectado (falso)
	mando.nombre = "Xbox Wireless Controller"
	app.mando = mando
	app.con_mando = lambda: con_mando
	return SimpleNamespace(app=app, tk=Teclado(app.cfg))


def test_todos_los_pasos_tienen_texto_para_mando_y_se_pueden_decir():
	j = _juego()
	sin_mando = []
	for d in tutoriales.TUTORIALES:
		for i, paso in enumerate(d["pasos"]):
			if len(paso) < 3:
				sin_mando.append((d["id"], i))
				continue
			txt = tutoriales.texto_mando(j, paso[1])
			assert txt, (d["id"], i)
			assert "{" not in txt and "}" not in txt, txt
	assert sin_mando == [("conquista", 2)]       # «quédate en la zona de captura» no nombra teclas


def test_el_paso_dice_los_botones_del_mando_y_si_no_las_teclas():
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == "movimiento")
	t = tutoriales.Tutorial(d)
	t.j = _juego(con_mando=True)
	texto = t.texto_actual()
	assert "palanca derecha" in texto and "flechas" not in texto
	assert "Botón Vista y B te dice el rumbo" in texto           # la brújula, en la segunda capa
	t.j = _juego(con_mando=False)
	assert "flechas" in t.texto_actual()


def test_con_mando_de_playstation_se_dicen_sus_nombres():
	j = _juego(**{"mando.nombres": "ps"})
	assert tutoriales.texto_mando(j, "Agáchate con {agachar}.") == "Agáchate con Círculo."
	assert "R2" in tutoriales.texto_mando(j, "{gatillo_disparo}")


def test_acciones_sin_boton_van_a_la_lista_de_acciones():
	j = _juego()
	txt = tutoriales.texto_mando(j, "Saca el equipo con {herramienta}.")
	assert "lista de acciones" in txt and "Sacar el equipo de tu clase" in txt
	txt = tutoriales.texto_mando(j, "{reaparecer}")
	assert "pulsa dos veces" not in txt         # desde la lista se abandona el cuerpo a la primera


def test_el_estado_con_vista_solo():
	j = _juego()
	assert "solo" in j.app.mando.botones_de("estado", "pie")


@pytest.mark.parametrize("esquema, andar, disparo", [("estandar", "la palanca izquierda", "gatillo derecho"),
													  ("zurdo", "la palanca derecha", "gatillo izquierdo"),
													  ("digital", "la cruceta", "gatillo derecho")])
def test_las_palancas_siguen_el_esquema(esquema, andar, disparo):
	j = _juego(**{"mando.esquema": esquema})
	p = tutoriales._palancas(j.app.mando)
	assert p["palanca_andar"] == andar and p["gatillo_disparo"] == disparo


def test_cambiar_de_arma_con_el_mando_completa_el_paso():
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == "combate")
	cond = d["pasos"][3][-1]
	t = tutoriales.Tutorial(d)
	assert not cond(None, t)
	t.anotar("arma_sig")
	t.anotar("arma_sig")
	assert cond(None, t)


def test_el_mando_marca_que_se_juega_con_el():
	j = _juego()
	m = j.app.mando
	assert m.t_uso == 0.0
	m.evento(pygame.event.Event(pygame.CONTROLLERAXISMOTION, axis=0, value=30000))
	assert m.t_uso > 0.0


def test_asistente_de_vuelo_con_la_palanca():
	from juego.interfaz.juego import PantallaJuego
	j = _juego()
	j.app.mando.ejes["lx"] = 1.0
	j.app.mando.ejes["ly"] = -1.0
	falso = SimpleNamespace(app=j.app, cfg=j.app.cfg)
	g, c, f, l = PantallaJuego._mando_asistente(falso, 1 / 30)
	assert g == 1.0 and c == 1.0                # a la derecha y hacia delante: más rumbo y más altura


# ---------------------------------------------------------------------- 1.4.7: la instrucción no se pierde
def test_la_instruccion_se_repite_si_un_aviso_vacia_la_cola():
	from collections import deque
	dichos = []
	voz = SimpleNamespace(historial=deque(maxlen=400), cola=[], decir=lambda t, *a, **k: dichos.append(t))
	t = tutoriales.Tutorial(tutoriales.TUTORIALES[0])
	j = SimpleNamespace(app=SimpleNamespace(voz=voz))
	t._pendiente = "Paso 1 de 8: gira."
	t._vigilar_instruccion(j)                     # no está en la cola ni se ha dicho: un aviso urgente la borró
	assert dichos == ["Paso 1 de 8: gira."]
	voz.cola = [(2, 0, "Paso 1 de 8: gira.", True)]
	t._vigilar_instruccion(j)                     # esperando su turno: no se repite
	assert len(dichos) == 1
	voz.cola = []
	voz.historial.append("Paso 1 de 8: gira.")
	t._vigilar_instruccion(j)                     # ya se oyó
	assert t._pendiente is None and len(dichos) == 1


def test_el_desembarco_aparece_en_la_lancha():
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == "naval")
	assert d.get("aparecer_en") == "lancha"


# ---------------------------------------------------------------------- 1.4.7: ningún mensaje se pierde
def _voz():
	from juego.interfaz.voz import Voz
	return Voz(muda=True)


def test_lo_que_interrumpe_no_borra_lo_pendiente():
	v = _voz()
	v.decir("Primero, largo y largo y largo y largo.", False, 2, 30)
	v.decir("Aviso en cola.", False, 1, 30)
	v.decir("Respuesta a una tecla.", True, 3)
	assert any(m[2] == "Aviso en cola." for m in v.cola)


def test_un_objetivo_cortado_a_medias_se_vuelve_a_decir():
	v = _voz()
	v.decir("Paso 1 de 8: gira con las flechas hasta mirar al este.", False, 2, 30)
	assert v.registro[-1].startswith("Paso 1 de 8")
	v.decir("¡Granada delante! ¡Apártate!", True, 4)                  # una emergencia lo corta a medias
	assert any(m[2].startswith("Paso 1 de 8") for m in v.cola)
	v.ocupada_hasta = 0.0
	v.actualizar()
	assert v.registro[-1].startswith("Paso 1 de 8")
	assert list(v.historial).count("Paso 1 de 8: gira con las flechas hasta mirar al este.") == 1   # una sola vez en el historial


def test_una_tecla_cortada_por_otra_no_se_repite():
	v = _voz()
	v.decir("Norte.", True, 3)
	v.decir("Noreste.", True, 3)
	assert not v.cola


def test_callar_lo_quita_todo():
	v = _voz()
	v.decir("Paso 1 de 8: gira.", False, 2, 30)
	v.decir("Otro aviso.", False, 1, 30)
	v.callar()
	v.decir("Algo.", True, 3)
	assert not v.cola


def test_lo_que_corta_una_tecla_tuya_no_se_repite():
	"""Pulsar la Q nada más oír «Pulsa la Q» corta la instrucción: no tiene que volver a decirse (foro, 1.4.7)."""
	v = _voz()
	v.decir("Paso 4 de 8: Pulsa la Q.", False, 2, 30)
	v.decir("Escáner: pared delante.", True, 3)
	assert not v.cola


def test_un_paso_cumplido_se_retira_de_la_cola():
	v = _voz()
	v.decir("Algo largo que se está diciendo todavía, con muchas palabras.", False, 3, 30)
	v.decir("Paso 4 de 8: Pulsa la Q.", False, 2, 30)
	assert any(m[2].startswith("Paso 4") for m in v.cola)
	v.retirar("Paso 4 de 8: Pulsa la Q.")
	assert not any(m[2].startswith("Paso 4") for m in v.cola)


def test_el_radar_automatico_calla_si_no_hay_nadie():
	from juego.interfaz.juego import PantallaJuego
	dichos = []
	falso = SimpleNamespace(yo={"equipo": "A", "pos": [0, 0, 0]}, oyente=lambda: (0.0, 0.0, 0.0), estado={"soldados": []},
							cfg=_Cfg(), decir=lambda t, *a, **k: dichos.append(t), app=SimpleNamespace(voz=SimpleNamespace(aviso=lambda *a, **k: dichos.append(a[0]))))
	PantallaJuego._radar(falso, automatico=True)
	assert dichos == []
	PantallaJuego._radar(falso)
	assert dichos and dichos[0].startswith("Sin contactos")


def test_el_rumbo_al_girar_no_repite_el_paso():
	"""Cada flecha dice el rumbo cortando el paso 1: el paso no tiene que volver a sonar con cada flecha (foro, 1.4.7)."""
	v = _voz()
	v.decir("Paso 1 de 8: Gira con las flechas izquierda y derecha hasta mirar al este.", False, 2, 30)
	for _ in range(5):
		v.decir("noroeste", True, 1)              # respuesta a la flecha, interrumpe con prioridad 1
	assert not any(m[2].startswith("Paso 1") for m in v.cola)


def test_un_mensaje_se_repite_una_vez_como_mucho():
	v = _voz()
	v.decir("Objetivo: toma la bandera del puente.", False, 2, 30)
	v.decir("¡Granada delante!", True, 4)
	assert sum(m[2].startswith("Objetivo") for m in v.cola) == 1
	v.ocupada_hasta = 0.0
	v.actualizar()                                # se repite
	v.decir("¡Granada detrás!", True, 4)          # y otra emergencia lo vuelve a cortar
	assert not any(m[2].startswith("Objetivo") for m in v.cola)
