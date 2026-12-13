r"""Comprueba la documentación: enlaces, anclas y teclas.

Uso (desde la carpeta del proyecto):

	.venv\Scripts\python.exe herramientas\verificar_docs.py

Revisa:
- que los enlaces relativos de data/docs/*.html, de los .md de la raíz y de docs/*.md apuntan a archivos que existen,
  y que sus anclas (#...) existen en el documento de destino;
- que cada tecla escrita entre <kbd>...</kbd> en los documentos de jugador (salvo editor.html, que tiene las teclas
  del editor) es una tecla del registro de acciones (juego/interfaz/teclado.py) o una tecla fija de los menús.

Devuelve 1 si hay algún problema, para poder usarla en scripts.
"""
from __future__ import annotations

import html
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pygame  # noqa: E402

pygame.init()
from juego.interfaz.teclado import Teclado  # noqa: E402

TECLAS_MODIFICADOR = {pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LALT, pygame.K_RALT}
# Teclas fijas de los menús, los diálogos, las entradas de texto, el explorador del mapa y la aparición.
FIJAS = {"Flecha arriba", "Flecha abajo", "Flecha izquierda", "Flecha derecha", "Inicio", "Fin", "Re Pág", "Av Pág", "Intro", "Espacio",
		 "Escape", "F1", "F2", "Retroceso", "Mayúsculas", "Control", "Alt", "D", "P", "E"}
# Teclas que el manual cita y no son del juego: H y 2 del lector de pantalla, Tab de Alt + Tab de Windows.
AJENAS = {"H", "2", "Tab"}
SIN_TECLAS = {"editor.html"}


def cap(t: str) -> str:
	if t in ("re pág", "av pág"):
		return t.title()
	return t[:1].upper() + t[1:]


def teclas_validas() -> set[str]:
	tk = Teclado()
	out = set(FIJAS) | AJENAS
	for a in tk.acciones.values():
		for k, m in a.combos:
			texto = tk.nombre_tecla(k, "" if k in TECLAS_MODIFICADOR else m)
			out.update(cap(p.strip()) for p in texto.split(" + "))
	return out


def slug_md(titulo: str) -> str:
	s = re.sub(r"[^\w\- ]", "", titulo.strip().lower())
	return s.replace(" ", "-")


def main() -> int:
	errores = []
	validas = teclas_validas()
	docs = sorted((RAIZ / "data" / "docs").glob("*.html"))
	ids = {d.name: set(re.findall(r'id="([^"]+)"', d.read_text(encoding="utf-8"))) for d in docs}
	for d in docs:
		texto = d.read_text(encoding="utf-8")
		# Las traducciones (manual_en.html, manual_zh.html...) escriben las teclas en su idioma: solo se miran sus enlaces.
		if d.name not in SIN_TECLAS and not re.search(r"_[a-z]{2}(_[a-z]{2})?\.html$", d.name):
			for k in re.findall(r"<kbd>(.*?)</kbd>", texto):
				if html.unescape(k) not in validas:
					errores.append(f"{d.name}: tecla desconocida «{html.unescape(k)}»")
		for href in re.findall(r'href="([^"]+)"', texto):
			if href.startswith(("http://", "https://", "mailto:")):
				continue
			archivo, _, ancla = href.partition("#")
			archivo = archivo or d.name
			if not (d.parent / archivo).exists():
				errores.append(f"{d.name}: enlace roto {href}")
			elif ancla and archivo in ids and ancla not in ids[archivo]:
				errores.append(f"{d.name}: ancla rota {href}")
	for d in sorted(list(RAIZ.glob("*.md")) + list((RAIZ / "docs").glob("*.md"))):
		texto = d.read_text(encoding="utf-8")
		titulos = {slug_md(h) for h in re.findall(r"^#+ (.+)$", texto, re.M)}
		for _, href in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", texto):
			if href.startswith(("http://", "https://", "mailto:")):
				continue
			archivo, _, ancla = href.partition("#")
			nombre = d.relative_to(RAIZ).as_posix()
			if not archivo:
				if ancla not in titulos:
					errores.append(f"{nombre}: ancla rota {href}")
				continue
			destino = d.parent / archivo
			if not destino.exists():
				errores.append(f"{nombre}: enlace roto {href}")
			elif ancla and destino.suffix == ".html" and ancla not in ids.get(destino.name, set()):
				errores.append(f"{nombre}: ancla rota {href}")
	for e in errores:
		print(e)
	print(f"{len(docs)} documentos HTML revisados; problemas: {len(errores)}")
	return 1 if errores else 0


if __name__ == "__main__":
	sys.exit(main())
