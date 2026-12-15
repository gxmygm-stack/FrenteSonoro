"""1.4.11 (issue 17 de ebram212131): el tutorial 12 saltaba del paso 1 al 3 y el tutorial 10 no aparecía en la lancha
con el juego en inglés."""
from types import SimpleNamespace

from juego.interfaz import tutoriales
from juego.interfaz.juego import PantallaJuego


def _paso(tid, i):
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == tid)
	return d["pasos"][i][-1]


def test_la_baliza_automatica_no_cumple_el_paso_de_elegir_bandera():
	cumple = _paso("conquista", 1)
	j = SimpleNamespace(baliza=object())                 # la «baliza automática» ya puesta al empezar
	assert not cumple(j, SimpleNamespace(usadas=set()))
	assert cumple(j, SimpleNamespace(usadas={"baliza_elegida"}))


def test_la_baliza_automatica_no_cumple_el_paso_de_elegir_playa():
	cumple = _paso("naval", 1)
	j = SimpleNamespace(baliza=object(), yo={"asiento": 0, "vehiculo": 1}, mi_vehiculo=lambda: {"tipo": "lcvp"})
	assert not cumple(j, SimpleNamespace(usadas=set()))


def test_el_tutorial_naval_aparece_en_la_lancha_aunque_no_se_llame_lancha():
	elegido = []
	puntos = [{"id": "portaaviones", "nombre": "Aircraft carrier"},
			  {"id": "vehiculo7", "nombre": 'Friendly LCVP "Higgins boat"', "tipo": "lancha"}]
	falso = SimpleNamespace(yo={"puntos_aparicion": puntos, "clase": "asalto"}, app=SimpleNamespace(pruebas=True, voz=None),
							tutorial=SimpleNamespace(d={"aparecer_en": "lancha"}), aparecer=lambda p, c: elegido.append(p))
	assert PantallaJuego._aparecer_tutorial(falso)
	assert elegido == ["vehiculo7"]


def test_los_puntos_de_vehiculo_dicen_su_tipo(sim_valle):
	puntos = [p for p in sim_valle.puntos_aparicion("A") if p["id"].startswith("vehiculo")]
	assert all("tipo" in p for p in puntos)
