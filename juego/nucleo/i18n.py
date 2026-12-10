"""Traducción de los textos del juego.

- ``tr("texto")`` traduce al idioma del juego un texto escrito en español (el idioma de origen).
- ``es("texto")`` solo marca un texto para que la herramienta de extracción lo recoja; se traduce después con ``tr``.
- Los catálogos son JSON planos en ``data/idiomas/<código>/textos.json``: {"texto de origen": "traducción"}.
  Lo que falta sale en español: una traducción a medias nunca rompe el juego.
- Los huecos ``{nombre}`` se rellenan con ``.format`` después de traducir; la traducción debe conservarlos.
- Nunca se traduce lo que el programa compara: identificadores, claves de datos, nombres de archivo o del protocolo.

Para añadir un idioma: ``herramientas/i18n.py extraer --idioma xx``, traducir ``data/idiomas/xx/textos.json`` y
escribir su nombre en ``data/idiomas/xx/idioma.json``. Detalles en docs/traducir.md.
"""
from __future__ import annotations

import json
import os
import re

from . import rutas
from .cifrado import existe, leer_json

ORIGEN = "es"
_estado: dict = {"idioma": None, "catalogo": {}}


def es(texto: str) -> str:
	return texto


def disponibles() -> list[tuple[str, str]]:
	"""Los idiomas instalados: (código, nombre en su idioma). El español siempre está."""
	from . import mods
	out = [(ORIGEN, "Español")]
	carpeta = rutas.idiomas()
	candidatas = sorted(carpeta.iterdir()) if carpeta.is_dir() else []
	for c in mods.carpetas("idiomas"):
		candidatas += sorted(c.iterdir())
	if candidatas:
		for d in candidatas:
			if any(c == d.name for c, _ in out):
				continue
			if d.is_dir() and d.name != ORIGEN and existe(d / "textos.json"):
				nombre = d.name
				try:
					nombre = leer_json(d / "idioma.json").get("nombre", d.name)
				except (OSError, ValueError):
					pass
				out.append((d.name, nombre))
	return out


def cargar(idioma: str | None = None) -> str:
	idioma = (idioma or os.environ.get("FRENTE_IDIOMA") or ORIGEN).lower()
	catalogo: dict = {}
	if idioma != ORIGEN:
		ruta = rutas.idiomas() / idioma / "textos.json"
		try:
			datos = leer_json(ruta)
			catalogo = datos.get("textos", datos) if isinstance(datos, dict) else {}
			catalogo = {k: v for k, v in catalogo.items() if isinstance(v, str) and v}
		except (OSError, ValueError):
			catalogo = {}
		from . import mods
		for c in mods.carpetas("idiomas", idioma):         # los mods traen sus propias traducciones
			try:
				extra = leer_json(c / "textos.json")
				extra = extra.get("textos", extra) if isinstance(extra, dict) else {}
				catalogo.update({k: v for k, v in extra.items() if isinstance(v, str) and v})
			except (OSError, ValueError):
				pass
	_estado.update(idioma=idioma, catalogo=catalogo)

	return idioma


def actual() -> str:
	if _estado["idioma"] is None:
		cargar()
	return _estado["idioma"]


def tr(texto):
	"""El texto en el idioma del juego, o tal cual si no está traducido."""
	if _estado["idioma"] is None:
		cargar()
	if not isinstance(texto, str):
		return texto
	return _estado["catalogo"].get(texto) or texto


def trf(texto: str, **huecos) -> str:
	"""Traduce y rellena los huecos. Si la traducción rompe un hueco, usa el original para no fallar."""
	t = tr(texto)
	try:
		return t.format(**huecos)
	except (KeyError, IndexError, ValueError):
		return texto.format(**huecos)


def huecos(texto: str) -> set[str]:
	return set(re.findall(r"\{[^{}]*\}", texto or ""))
