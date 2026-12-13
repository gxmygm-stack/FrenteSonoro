"""1.4.9 (foro, tyrion-lannister): el tutorial del destructor. El barco empezaba mirando a la costa (a 140 metros) y se
varaba al acelerar; el paso de la media vuelta decía «frena y vira», y parado el barco apenas gira, sin oír avance."""
from juego.interfaz import tutoriales
from juego.mundo import geometria as geo
from juego.simulacion import datos


def _jugar(app):
	from juego.interfaz.pantallas import MenuPrincipal
	app.poner(MenuPrincipal(app))
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == "destructor")
	tutoriales.iniciar(app, d)
	j = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	for _ in range(150):
		app.paso(1 / 30, [])
		if j.mi_vehiculo() is not None:
			break
	return j


def _textos(app):
	return list(app.voz.historial) + [c[2] for c in app.voz.cola]


def test_empieza_mirando_a_mar_abierto(app_robot):
	j = _jugar(app_robot)
	v = j.mi_vehiculo()
	assert v is not None and datos.tipo_base(v["tipo"]) == "destructor"
	dx, dy, _ = geo.direccion(v["rumbo"])
	for dist in range(10, 400, 10):        # 400 metros de agua de su calado por delante, como mínimo
		x, y = v["pos"][0] + dx * dist, v["pos"][1] + dy * dist
		assert j.mapa.dentro_mapa(x, y, 10) and j.mapa.profundidad(x, y) >= 4, dist
	j.salir_partida()


def test_la_media_vuelta_no_pide_pararse():
	paso = next(t for t in tutoriales.TUTORIALES if t["id"] == "destructor")["pasos"][2]
	assert "sin pararte" in paso[0] and "sin pararte" in paso[1]


def test_avisa_de_los_grados_y_de_que_parado_no_gira(app_robot):
	app = app_robot
	j = _jugar(app)
	t = j.tutorial
	sim = j.f.sim
	barco = sim.vehiculos[j.mi_vehiculo()["id"]]
	t.i, t.rumbo0, t._giro_dicho, t._aviso_parado = 2, None, 0, False
	t.cambio_rumbo(j)
	t.tiempo_paso = 7.0
	t.ejes.add("derecha")
	barco.velocidad = 0.0
	app.paso(1 / 30, [])
	assert any("apenas gira" in x for x in _textos(app))
	barco.rumbo = geo.norm_rumbo(t.rumbo0 + 95)
	app.paso(1 / 30, [])
	assert any("Llevas 90 grados" in x for x in _textos(app))
	j.salir_partida()
