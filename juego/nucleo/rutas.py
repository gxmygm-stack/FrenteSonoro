"""Dónde está cada carpeta. El juego es portable: todo vive en data/, junto a main.py o junto al ejecutable.

La variable de entorno FRENTE_DATA permite a las pruebas usar otra carpeta de datos sin tocar la real.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def base() -> Path:
	"""La carpeta del programa: la del ejecutable compilado o la raíz del código fuente."""
	if getattr(sys, "frozen", False):
		return Path(sys.executable).resolve().parent
	return Path(__file__).resolve().parent.parent.parent


def data() -> Path:
	otra = os.environ.get("FRENTE_DATA")
	return Path(otra) if otra else base() / "data"


def _sub(*partes: str, crear: bool = True) -> Path:
	p = data().joinpath(*partes)
	if crear:
		p.mkdir(parents=True, exist_ok=True)
	return p


def datos() -> Path:
	"""Datos de serie del juego (clases, armas, vehículos, ajustes). Solo lectura."""
	return data() / "datos"


def mapas() -> Path:
	return data() / "mapas"


def misiones() -> Path:
	return data() / "misiones"


def mapas_usuario() -> Path:
	return _sub("mapas_usuario")


def misiones_usuario() -> Path:
	return _sub("misiones_usuario")


def config() -> Path:
	"""Las opciones. FRENTE_CONFIG la cambia por otra carpeta: las pruebas la usan para no escribir nunca en las
	opciones de quien juega (1.4.9: una prueba de red guardaba ahí el último puerto)."""
	otra = os.environ.get("FRENTE_CONFIG")
	if otra:
		p = Path(otra)
		p.mkdir(parents=True, exist_ok=True)
		return p
	return _sub("config")


def logs() -> Path:
	return _sub("logs")


def temp() -> Path:
	return _sub("temp")


def sonidos() -> Path:
	return data() / "sonidos"


def musica() -> Path:
	return data() / "musica"


def idiomas() -> Path:
	return data() / "idiomas"


def docs() -> Path:
	return data() / "docs"


def partidas() -> Path:
	return _sub("partidas")


def terceros() -> Path:
	return base() / "terceros"
