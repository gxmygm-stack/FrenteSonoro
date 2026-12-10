r"""Robot que recorre todas las pantallas y opciones del juego, sin ventana ni sonido, sobre una copia de data.

Entra en cada opción de cada menú, cambia cada ajuste a izquierda y derecha, abre los submenús, lee los diálogos,
escribe en las entradas de texto, contesta «No» a las confirmaciones y vuelve atrás. Comprueba que ningún paso dé un
error, que todos los menús (salvo el principal y las preguntas de Sí o No) acaben en «Volver», y que Escape vuelva
siempre a la pantalla anterior.

	.venv\Scripts\python.exe herramientas\recorrer_pantallas.py [--idioma en]
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# Lo que no se pulsa al recorrer: sale del juego, empieza partidas (eso lo prueban otras herramientas) o toca la red.
NO_PULSAR = ("salir", "exit", "quit", "empezar", "start", "jugar", "play", "unirse", "join", "abrir el servidor", "open the server", "actualizar ahora",
			 "update now", "aparecer", "spawn", "crear una partida", "create a game", "volver", "back", "abandonar", "leave", "continuar", "continue",
			 "buscar ahora", "check now", "buscar actualizaciones", "check for updates", "moverse", "combate", "clases", "vehículos terrestres",
			 "aviación", "desembarco", "tu primera", "entrenamiento libre", "free training", "move", "combat", "classes", "ground", "aviation", "landing",
			 "your first", "guardar y jugar", "save and play", "abrir el editor", "open the content editor", "open the editor")


def preparar_data() -> Path:
	tmp = Path(tempfile.mkdtemp(prefix="frente_recorrido_"))
	destino = tmp / "data"
	for sub in ("datos", "mapas", "misiones", "idiomas", "voces", "docs", "operaciones"):
		if (RAIZ / "data" / sub).is_dir():
			shutil.copytree(RAIZ / "data" / sub, destino / sub)
	(destino / "sonidos").mkdir(parents=True)
	shutil.copy(RAIZ / "data" / "sonidos" / "catalogo.json", destino / "sonidos" / "catalogo.json")
	if (RAIZ / "data" / "sonidos" / "packs").is_dir():
		shutil.copytree(RAIZ / "data" / "sonidos" / "packs", destino / "sonidos" / "packs")
	os.environ["FRENTE_DATA"] = str(destino)
	return tmp


class Recorrido:
	def __init__(self, idioma: str):
		import pygame
		from juego.interfaz.app import App
		from juego.nucleo.config import Config
		cfg = Config()
		cfg.poner("general.idioma", idioma)
		self.pg = pygame
		self.app = App(pruebas=True)
		self.app.abrir_web = lambda url: self.app.voz.decir("web " + url, True)
		self.fallos: list[str] = []
		fallo_original = self.app.fallo

		def fallo(que):
			import traceback
			self.fallos.append(f"{que}: {traceback.format_exc()[-800:]}")
			fallo_original(que)
		self.app.fallo = fallo
		self.pantallas: set[str] = set()
		self.opciones = 0
		self.ajustes = 0
		self.problemas: list[str] = []

	def tecla(self, k, mod=0, u=""):
		pg = self.pg
		self.app.paso(1 / 60, [pg.event.Event(pg.KEYDOWN, key=k, mod=mod, unicode=u, scancode=0), pg.event.Event(pg.KEYUP, key=k, mod=mod, unicode=u, scancode=0)])

	def frames(self, n=1):
		for _ in range(n):
			self.app.paso(1 / 60, [])

	def nombre(self, p) -> str:
		from juego.interfaz.menus import _txt
		return f"{type(p).__name__}:{_txt(getattr(p, 'titulo', ''))}"

	def volver_a(self, nivel: int) -> None:
		"""Escape hasta volver a tener «nivel» pantallas; si Escape no basta, se apunta y se quita a mano."""
		for _ in range(8):
			if len(self.app.pila) <= nivel:
				return
			arriba = self.app.pila[-1]
			self.tecla(self.pg.K_ESCAPE)
			self.frames(3)
			if len(self.app.pila) > nivel and self.app.pila[-1] is arriba:
				# Un menú de Sí o No que no se cierra con Escape, o algo raro.
				self.problemas.append(f"Escape no cierra {self.nombre(arriba)}")
				self.app.quitar(arriba)
		while len(self.app.pila) > nivel:
			self.app.quitar(self.app.pila[-1])

	def recorrer(self, profundidad: int = 0) -> None:
		from juego.interfaz.menus import Dialogo, EntradaTexto, Menu, _txt
		pg = self.pg
		p = self.app.pila[-1]
		nombre = self.nombre(p)
		if profundidad > 6:
			return
		clave = nombre
		ya = clave in self.pantallas
		self.pantallas.add(clave)
		if isinstance(p, Dialogo):
			for _ in range(min(len(p.lineas), 60)):
				self.tecla(pg.K_DOWN)
			self.tecla(pg.K_HOME)
			return
		if isinstance(p, EntradaTexto):
			self.app.paso(1 / 60, [pg.event.Event(pg.TEXTINPUT, text="12")])
			self.tecla(pg.K_BACKSPACE)
			self.tecla(pg.K_ESCAPE)
			return
		if type(p).__name__ in ("CapturaTecla",):
			self.tecla(pg.K_ESCAPE)
			return
		if type(p).__name__ == "ExploradorMapa":
			for k in (pg.K_UP, pg.K_RIGHT, pg.K_DOWN, pg.K_LEFT, pg.K_d, pg.K_HOME, pg.K_F1):
				self.tecla(k)
			self.tecla(pg.K_UP, pg.KMOD_SHIFT)
			return
		if type(p).__name__ == "EsperaHilo":
			for _ in range(600):
				self.frames(1)
				if p not in self.app.pila:
					break
			return
		if not isinstance(p, Menu):
			return
		ops = p.opciones
		es_pregunta = len(ops) == 2 and not p.con_volver
		if p.con_volver and (not ops or not getattr(ops[-1], "es_volver", False)):
			self.problemas.append(f"Sin «Volver»: {nombre}")
		if es_pregunta:
			return
		if ya and profundidad > 1:
			return
		nivel = len(self.app.pila)
		for i in range(len(ops)):
			if p not in self.app.pila:
				return
			ops = p.opciones
			if i >= len(ops):
				break
			o = ops[i]
			texto = _txt(o.texto).lower()
			p.pos = i
			self.tecla(pg.K_F1)
			self.opciones += 1
			if o.es_ajuste():
				self.ajustes += 1
				self.tecla(pg.K_RIGHT)
				self.tecla(pg.K_LEFT)
				continue
			grupo_principal = profundidad == 0 and texto in ("jugar", "play")
			if getattr(o, "es_volver", False) or (any(texto.startswith(n) for n in NO_PULSAR) and not grupo_principal) or o.accion is None:
				continue
			if o.casilla is not None:
				self.tecla(pg.K_RETURN)
				self.tecla(pg.K_RETURN)
				continue
			self.tecla(pg.K_RETURN)
			self.frames(3)
			if len(self.app.pila) > nivel:
				nuevo = self.app.pila[-1]
				if isinstance(nuevo, Menu) and not nuevo.con_volver:
					# Pregunta de Sí o No: se contesta No.
					nuevo.pos = 1
					self.tecla(pg.K_RETURN)
					self.frames(2)
				else:
					self.recorrer(profundidad + 1)
				self.volver_a(nivel)


def main() -> int:
	a = argparse.ArgumentParser()
	a.add_argument("--idioma", default="es")
	args = a.parse_args()
	tmp = preparar_data()
	try:
		from juego.interfaz.pantallas import MenuPrincipal
		r = Recorrido(args.idioma)
		r.app.poner(MenuPrincipal(r.app))
		r.recorrer()
		# Escape en el principal pregunta si salir: se contesta No.
		r.tecla(r.pg.K_ESCAPE)
		r.app.pila[-1].pos = 1
		r.tecla(r.pg.K_RETURN)
		print(f"Idioma {args.idioma}: {len(r.pantallas)} pantallas, {r.opciones} opciones, {r.ajustes} ajustes.")
		print(f"Errores: {len(r.fallos)}; problemas: {len(r.problemas)}")
		for f in r.fallos[:20]:
			print("ERROR", f)
		for pr in sorted(set(r.problemas))[:40]:
			print("PROBLEMA", pr)
		muestra = [x for x in r.app.voz.registro if x][-3:]
		print("Últimas frases:", muestra)
		r.app.cerrar()
		return 1 if r.fallos or r.problemas else 0
	finally:
		shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
	sys.exit(main())
