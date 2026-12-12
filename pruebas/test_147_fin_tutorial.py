"""1.4.7 (foro): al completar un tutorial se ofrece pasar al siguiente, seguir practicando o volver a la lista; en la
pausa de un tutorial hay «Volver a los tutoriales»; el último da la enhorabuena."""
from juego.interfaz import tutoriales


def _pantallas(app):
	return [type(p).__name__ for p in app.pila]


def _jugar(app, tid):
	from juego.interfaz.pantallas import MenuPrincipal
	app.poner(MenuPrincipal(app))
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == tid)
	tutoriales.iniciar(app, d)
	for _ in range(5):
		app.paso(1 / 30, [])
	return next(p for p in app.pila if type(p).__name__ == "PantallaJuego"), d


def _opcion(menu, texto):
	return next(o for o in menu.opciones if texto in str(o.texto() if callable(o.texto) else o.texto))


def test_pasar_al_siguiente(app_robot):
	app = app_robot
	j, d = _jugar(app, "movimiento")
	tutoriales.menu_final(j, d, {"movimiento"})
	m = app.pila[-1]
	assert "completado" in m.titulo
	_opcion(m, "Pasar al siguiente").accion()
	for _ in range(5):
		app.paso(1 / 30, [])
	assert _pantallas(app)[:3] == ["MenuPrincipal", "MenuTutoriales", "PantallaJuego"]
	nuevo = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	assert nuevo.tutorial.d["id"] == "combate"
	nuevo.salir_partida()


def test_volver_a_la_lista(app_robot):
	app = app_robot
	j, d = _jugar(app, "combate")
	tutoriales.menu_final(j, d, {"combate"})
	_opcion(app.pila[-1], "Volver a los tutoriales").accion()
	assert _pantallas(app) == ["MenuPrincipal", "MenuTutoriales"]


def test_el_ultimo_da_la_enhorabuena(app_robot):
	app = app_robot
	j, d = _jugar(app, "conquista")
	tutoriales.menu_final(j, d, {t["id"] for t in tutoriales.TUTORIALES})
	m = app.pila[-1]
	assert "Enhorabuena" in m.titulo
	assert not any("Pasar al siguiente" in str(o.texto) for o in m.opciones)
	j.salir_partida()


def test_la_pausa_de_un_tutorial_lleva_a_la_lista(app_robot):
	from juego.interfaz.pantallas_partida import menu_pausa
	app = app_robot
	j, d = _jugar(app, "movimiento")
	menu_pausa(app, j)
	textos = [str(o.texto) for o in app.pila[-1].opciones]
	assert textos.index("Volver a los tutoriales") == textos.index("Abandonar la partida") - 1
	j.salir_partida()


def test_las_dianas_que_pide_el_tutorial_salen_con_tabulador(app_robot):
	"""Foro: el paso pedía la diana de 45 metros, que está a un lado y el Tabulador no la elige (solo blancos de delante).
	Las que nombra cada paso tienen que estar entre las que se eligen nada más aparecer."""
	import re
	app = app_robot
	for tid in ("combate", "armas"):
		j, d = _jugar(app, tid)
		for _ in range(300):
			app.paso(1 / 30, [])
			if j.yo.get("vivo"):
				break
		assert j.yo.get("vivo"), tid
		for _ in range(10):
			app.paso(1 / 30, [])
		nombres = " | ".join(c[1].get("nombre", "") for c in j._candidatos())
		for paso in d["pasos"]:
			for m in re.findall(r"diana de (\d+) metros", paso[0]):
				assert f"Diana a {m} metros" in nombres, (tid, m, nombres)
		j.salir_partida()
