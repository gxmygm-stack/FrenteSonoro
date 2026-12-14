"""1.4.9 (foro: draco_malfoy, elgamer26 y phenrir): en Campañas y en Batallas históricas el menú se movía solo, como con
la flecha mantenida, sin dejar hablar al lector, y el juego acababa colgándose. Cada pulsación leía y descifraba todas
las campañas tres veces (150 ms en un ordenador rápido, segundos en uno lento o con el antivirus mirando cada archivo),
y las repeticiones de la tecla se amontonaban. Ahora cada menú lee una vez al abrirse, y las repeticiones acumuladas en
una misma tanda de eventos se descartan."""
import pygame

from juego.interfaz.app import App


def _flecha(tipo=pygame.KEYDOWN, tecla=pygame.K_DOWN, mando=False):
	ev = pygame.event.Event(tipo, key=tecla, mod=0, unicode="", scancode=0)
	if mando:
		ev.mando = True
	return ev


def test_las_repeticiones_acumuladas_se_descartan_y_las_sueltas_no():
	lista = [_flecha() for _ in range(40)] + [_flecha(pygame.KEYUP)] + [_flecha(tecla=pygame.K_RETURN)]
	out = App._limitar_repeticiones(lista)
	assert sum(1 for e in out if e.type == pygame.KEYDOWN and e.key == pygame.K_DOWN) == App.MAX_PULSACIONES_POR_TANDA
	assert any(e.type == pygame.KEYUP for e in out)                     # la suelta llega siempre
	assert any(e.key == pygame.K_RETURN for e in out)                    # las demás teclas no se tocan
	# Una tanda normal (un fotograma) no cambia, y el mando tiene su propia repetición.
	normal = [_flecha(), _flecha(pygame.KEYUP)]
	assert App._limitar_repeticiones(normal) == normal
	del_mando = [_flecha(mando=True) for _ in range(5)]
	assert App._limitar_repeticiones(del_mando) == del_mando


def test_el_menu_de_campanas_no_relee_las_campanas_en_cada_tecla(app_robot, monkeypatch):
	from juego.interfaz.pantallas_campana import MenuCampanas
	from juego.simulacion import campanas
	m = MenuCampanas(app_robot, "segunda_guerra")
	app_robot.poner(m)
	app_robot.paso(1 / 60, [])
	lecturas = []
	original = campanas.listar
	monkeypatch.setattr(campanas, "listar", lambda: (lecturas.append(1), original())[1])
	for _ in range(10):
		app_robot.paso(1 / 60, [_flecha(), _flecha(pygame.KEYUP)])
	assert not lecturas, len(lecturas)
	assert m.pos != 0


def test_el_menu_de_batallas_no_busca_los_mapas_en_el_disco_en_cada_tecla(app_robot, monkeypatch):
	from juego.interfaz import pantallas
	from juego.mundo import catalogo
	m = pantallas.MenuPartidaRapida(app_robot, historicas=True)
	app_robot.poner(m)
	app_robot.paso(1 / 60, [])
	busquedas = []
	original = catalogo.ficha
	monkeypatch.setattr(catalogo, "ficha", lambda i: (busquedas.append(i), original(i))[1])
	for _ in range(10):
		app_robot.paso(1 / 60, [_flecha(), _flecha(pygame.KEYUP)])
	assert len(busquedas) <= 10, len(busquedas)          # antes, doce por cada tecla
