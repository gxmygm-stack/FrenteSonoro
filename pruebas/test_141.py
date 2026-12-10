"""Pruebas de la 1.4.1: Escape tras la ayuda vuelve a la partida y cada arma suena igual en cada disparo."""
import pygame

from juego.audio.sonidos import es_arma
from juego.mundo import catalogo


def _ev(t, k, mod=0):
	return pygame.event.Event(t, key=k, mod=mod, unicode="", scancode=0)


def _partida(app_robot):
	app = app_robot
	from juego.interfaz import partida
	partida.iniciar_local(app, catalogo.ficha("valle_del_trigo"), "conquista", bots=2)
	for _ in range(10):
		app.paso(1 / 60, [])
	juego = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
	juego.aparecer("base", "asalto")
	for _ in range(30):
		app.paso(1 / 60, [])
	while type(app.pila[-1]).__name__ != "PantallaJuego":
		app.quitar(app.pila[-1])
	return juego


def test_escape_mantenido_cierra_la_ayuda_y_no_abre_la_pausa(app_robot):
	app = app_robot
	_partida(app)
	app.paso(1 / 60, [_ev(pygame.KEYDOWN, pygame.K_F1), _ev(pygame.KEYUP, pygame.K_F1)])
	assert type(app.pila[-1]).__name__ == "Dialogo"
	for _ in range(4):                                   # Escape mantenido: el sistema repite la tecla
		app.paso(1 / 60, [_ev(pygame.KEYDOWN, pygame.K_ESCAPE)])
	assert type(app.pila[-1]).__name__ == "PantallaJuego"
	app.paso(1 / 60, [_ev(pygame.KEYUP, pygame.K_ESCAPE)])
	app.paso(1 / 60, [_ev(pygame.KEYDOWN, pygame.K_ESCAPE), _ev(pygame.KEYUP, pygame.K_ESCAPE)])
	assert type(app.pila[-1]).__name__ == "Menu"         # soltada y pulsada otra vez: ahora sí abre la pausa


def test_cada_arma_suena_siempre_con_la_misma_toma(app_robot):
	app = app_robot
	banco = app.banco
	banco.armas_variadas = False
	armas = [c for c, n in banco.variantes.items() if n > 1 and es_arma(c)]
	assert "disparo_ametralladora_pesada" in armas or "disparo_pistola" in [c for c in banco.variantes if es_arma(c)]
	for c in armas:
		assert {banco.clave(c) for _ in range(30)} == {c}
	otras = [c for c, n in banco.variantes.items() if n > 2 and not es_arma(c)]
	assert any(len({banco.clave(c) for _ in range(60)}) > 1 for c in otras)   # explosiones, pasos...: siguen variando
	banco.armas_variadas = True
	assert len({banco.clave("disparo_ametralladora_pesada") for _ in range(60)}) > 1


def test_es_arma():
	assert es_arma("disparo_pistola") and es_arma("canon_tanque") and es_arma("cerrojo")
	assert not es_arma("disparo_lejano") and not es_arma("explosion_granada") and not es_arma("paso_hormigon")
