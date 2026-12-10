"""El mando, con un mando simulado: menús, acciones de partida, palancas, segunda capa, reasignación y vibración."""
import pygame


class MandoFalso:
	name = "Xbox Wireless Controller"

	def __init__(self):
		self.vibraciones = []

	def rumble(self, a, b, ms):
		self.vibraciones.append((a, b, ms))


def boton(app, n, abajo=True):
	t = pygame.CONTROLLERBUTTONDOWN if abajo else pygame.CONTROLLERBUTTONUP
	app.paso(1 / 60, [pygame.event.Event(t, button=n, instance_id=0)])


def pulsar(app, n):
	boton(app, n, True)
	boton(app, n, False)


def eje(app, n, v):
	app.paso(1 / 60, [pygame.event.Event(pygame.CONTROLLERAXISMOTION, axis=n, value=int(v * 32767), instance_id=0)])


def preparar(app):
	app.mando.control = MandoFalso()
	app.mando.nombre = "Xbox Wireless Controller"


def test_menus_con_mando(app_robot):
	from juego.interfaz.pantallas import MenuPrincipal
	app = app_robot
	preparar(app)
	app.poner(MenuPrincipal(app))
	pulsar(app, 0)                       # A: entrar en «Jugar»
	pulsar(app, 12)                      # cruceta abajo
	pulsar(app, 12)
	pulsar(app, 12)
	assert "Misiones" in app.voz.registro[-1]
	pulsar(app, 0)
	assert type(app.pila[-1]).__name__ == "MenuMisiones"
	pulsar(app, 1)                       # B: volver
	pulsar(app, 1)
	assert type(app.pila[-1]).__name__ == "MenuPrincipal"


def test_partida_con_mando(app_robot):
	from juego.interfaz import partida
	from juego.interfaz.menus import Menu
	from juego.mundo import catalogo
	app = app_robot
	preparar(app)
	app.pila.append(Menu(app, "base", []))
	j = partida.iniciar_local(app, catalogo.ficha("campo_instruccion"), "entrenamiento", bots=0)
	j.aparecer("base", "asalto")
	for _ in range(20):
		app.paso(1 / 30, [])
	assert j.yo.get("vivo") and app.pila[-1] is j
	p0 = list(j.yo["pos"])
	eje(app, 1, -1.0)                    # palanca izquierda adelante
	for _ in range(60):
		app.paso(1 / 30, [])
	eje(app, 1, 0.0)
	assert ((j.yo["pos"][0] - p0[0]) ** 2 + (j.yo["pos"][1] - p0[1]) ** 2) ** 0.5 > 3
	r0 = j.rumbo_local
	eje(app, 2, 1.0)                     # palanca derecha: girar
	for _ in range(15):
		app.paso(1 / 30, [])
	eje(app, 2, 0.0)
	assert abs(j.rumbo_local - r0) > 10
	n = len(app.voz.registro)
	boton(app, 4, True)                  # Vista mantenido
	pulsar(app, 0)                       # + A = dónde estoy
	boton(app, 4, False)
	assert len(app.voz.registro) > n and "cuadrícula" in " ".join(app.voz.registro[n:])
	n = len(app.voz.registro)
	pulsar(app, 4)                       # Vista solo = estado
	assert "Vida" in " ".join(app.voz.registro[n:])
	app.mando.asignar("pie", "a", "brujula")
	n = len(app.voz.registro)
	pulsar(app, 0)
	assert "grados" in " ".join(app.voz.registro[n:])
	app.mando.de_fabrica()
	j.f.sim.dañar_soldado(j.f.sim.soldados[j.jid], 20, None, "fusil", [0, 0, 0])
	for _ in range(3):
		app.paso(1 / 30, [])
	assert app.mando.control.vibraciones
