"""1.4.7 (foro): el blanco elegido que deja de verse (se agacha o se tumba lejos al oír los tiros) se anuncia; el tono no
salta en silencio a otro, y si vuelve a asomar se avisa."""
import math

from juego.interfaz import tutoriales


def _partida(app):
	from juego.interfaz.pantallas import MenuPrincipal
	app.poner(MenuPrincipal(app))
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == "combate")
	tutoriales.iniciar(app, d)
	j = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	for _ in range(300):
		app.paso(1 / 30, [])
		if j.yo.get("vivo"):
			break
	return j


def test_el_blanco_que_se_oculta_se_anuncia(app_robot, monkeypatch):
	app = app_robot
	j = _partida(app)
	dichos = []
	monkeypatch.setattr(app.voz, "aviso", lambda t, *a, **k: dichos.append(t))
	p = j.oyente()
	r = math.radians(j.rumbo_local)
	enemigo = {"id": 9999, "equipo": "B", "vivo": True, "detectado": True, "clase": "asalto",
			   "pos": [p[0] + math.sin(r) * 200, p[1] + math.cos(r) * 200, p[2] - 1.2]}
	j.estado["soldados"] = [s for s in j.estado["soldados"] if s["id"] != 9999] + [enemigo]
	j.estado["objetivos"] = []
	assert any(c[1]["id"] == 9999 for c in j._candidatos())
	j.blanco = 9999
	j._blanco_visto = True
	j._punteria_tono(0.03)
	assert not dichos

	enemigo["detectado"] = False                 # se ha tumbado a 200 metros: ya no se ve
	j._punteria_tono(0.03)
	j._punteria_tono(0.03)
	assert sum("ya no se ve" in t for t in dichos) == 1, dichos
	assert j.blanco == 9999 and not j.fijado

	enemigo["detectado"] = True                  # vuelve a asomar
	j._punteria_tono(0.03)
	assert any("vuelve a verse" in t for t in dichos), dichos

	enemigo["vivo"] = False                      # muerto: se suelta sin decir que se ha ocultado
	dichos.clear()
	j._punteria_tono(0.03)
	assert j.blanco is None and not dichos
	j.salir_partida()
