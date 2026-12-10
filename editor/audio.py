"""Escuchar un sonido desde el editor (para probar los de un pack, del catálogo o de las voces).

Usa soundfile + sounddevice si están (lo habitual en el entorno del juego) y, si no, pygame. Nunca bloquea: el
sonido suena en segundo plano y ``detener()`` lo corta.
"""
from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger("frente.editor.audio")
_pygame_listo = False


class ErrorAudio(RuntimeError):
	pass


def disponible() -> bool:
	try:
		import sounddevice  # noqa: F401
		import soundfile  # noqa: F401
		return True
	except Exception:
		log.debug("sounddevice o soundfile no están disponibles", exc_info=True)
	try:
		import pygame  # noqa: F401
		return True
	except Exception:
		log.debug("pygame no está disponible", exc_info=True)
		return False


def reproducir(ruta) -> float:
	"""Reproduce el archivo y devuelve su duración en segundos (0 si no se sabe). Lanza ErrorAudio si no puede."""
	ruta = Path(ruta)
	if not ruta.is_file():
		raise ErrorAudio(f"No se encuentra el archivo {ruta.name}.")
	detener()
	ultimo: Exception | None = None
	try:
		import sounddevice as sd
		import soundfile as sf
		datos, frecuencia = sf.read(str(ruta), dtype="float32", always_2d=False)
		sd.play(datos, frecuencia)
		return len(datos) / float(frecuencia)
	except ImportError:
		log.debug("Sin sounddevice/soundfile; se prueba con pygame", exc_info=True)
	except Exception as e:
		log.warning("sounddevice no pudo reproducir %s; se prueba con pygame", ruta, exc_info=True)
		ultimo = e
	try:
		global _pygame_listo
		import pygame
		if not _pygame_listo:
			pygame.mixer.init()
			_pygame_listo = True
		sonido = pygame.mixer.Sound(str(ruta))
		sonido.play()
		return float(sonido.get_length())
	except Exception as e:
		log.error("No se pudo reproducir %s", ruta, exc_info=True)
		raise ErrorAudio(f"No se pudo reproducir {ruta.name}: {ultimo or e}") from e


def detener() -> None:
	try:
		import sounddevice as sd
		sd.stop()
	except Exception:
		log.debug("No se pudo detener sounddevice", exc_info=True)
	if _pygame_listo:
		try:
			import pygame
			pygame.mixer.stop()
		except Exception:
			log.debug("No se pudo detener pygame", exc_info=True)
