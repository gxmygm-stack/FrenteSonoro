"""Editor de contenidos de Frente Sonoro: abre y guarda armas, clases, vehículos, mapas, misiones, sonidos, voces,
idiomas y mods, estén protegidos (cifrados) o en JSON legible.

Uso: editor.bat, o ``.venv\\Scripts\\pythonw.exe editor.py``. El registro va a data/logs/editor.log.
"""
from __future__ import annotations

import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
	raiz = str(Path(__file__).resolve().parent)
	if raiz not in sys.path:
		sys.path.insert(0, raiz)


def _aviso_fatal(texto: str) -> None:
	"""Último recurso si ni wx ni el registro arrancan: un cuadro de Windows, que el lector siempre lee."""
	try:
		import ctypes
		ctypes.windll.user32.MessageBoxW(None, texto, "Editor de Frente Sonoro", 0x10)
	except Exception:
		print(texto, file=sys.stderr)


def principal() -> int:
	try:
		from juego.nucleo import registro
		registro.iniciar(nombre="editor")
	except Exception as e:
		_aviso_fatal(f"No se pudo iniciar el registro del editor:\n{e}")
		return 1
	import logging
	log = logging.getLogger("frente.editor")
	from juego.nucleo import procesador
	if not procesador.preparar():                          # numpy oficial o la de procesadores antiguos, antes de cargarla
		procesador.avisar_incompatible(log)
		return 1
	try:
		from editor.app import main
		return main()
	except Exception as e:
		log.critical("El editor no pudo arrancar", exc_info=True)
		_aviso_fatal(f"El editor no pudo arrancar:\n{type(e).__name__}: {e}\n\nEl detalle está en data/logs/editor.log.")
		return 1


if __name__ == "__main__":
	sys.exit(principal())
