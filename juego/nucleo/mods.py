"""Mods: carpetas en data/mods/<id>/ que amplían el juego sin tocar nada de serie.

Un mod es una carpeta con una ficha ``mod.json`` y, si las necesita, estas subcarpetas (todas opcionales):

- ``datos/``: armas.json, clases.json, vehiculos.json y naciones.json con entradas nuevas o cambios (se mezclan por
  identificador encima de los de serie).
- ``mapas/``, ``misiones/`` y ``campanas/``: fichas JSON como las de serie (salen en los menús junto a las de serie).
- ``sonidos/``: archivos <clave>.ogg (y <clave>__2.ogg...) que sustituyen o añaden sonidos, y ``catalogo.json`` con
  las claves nuevas ({"sonidos": [...]}, igual que data/sonidos/catalogo.json).
- ``musica/<circunstancia>/``: pistas que se suman a las de serie (o las sustituyen si la ficha dice
  ``"musica": "sustituir"``).
- ``voces/frases.json`` y ``voces/<idioma>/<voz>/<clave>.ogg``: frases y grabaciones; ``voces/<idioma>/narrador/``
  para las narraciones de sus campañas.
- ``idiomas/<código>/textos.json``: traducciones de sus textos (y, si trae idioma.json, un idioma nuevo).
- ``LEEME.txt``: lo que se lee en el menú Mods.

La ficha ``mod.json``: {"id", "nombre", "autor", "version", "descripcion", "licencia", "activo_por_defecto",
"requiere_version"}. Qué mods están activos se guarda en data/config/mods.json; los cambios se aplican al reiniciar.
"""
from __future__ import annotations

import json
from functools import lru_cache

from . import registro, rutas
from .cifrado import existe, leer_json

log = registro.log("mods")


def carpeta():
	return rutas.data() / "mods"


def _config_ruta():
	return rutas.config() / "mods.json"


def _config() -> dict:
	try:
		d = json.loads(_config_ruta().read_text(encoding="utf-8"))
		return d if isinstance(d, dict) else {}
	except (OSError, ValueError):
		return {}


@lru_cache(maxsize=1)
def listar() -> tuple:
	"""Todos los mods instalados (activos o no), por orden de nombre de carpeta."""
	out = []
	base = carpeta()
	if not base.is_dir():
		return ()
	conf = _config()
	activados, desactivados = set(conf.get("activos", [])), set(conf.get("desactivados", []))
	for d in sorted(base.iterdir()):
		if not d.is_dir():
			continue
		ficha = {}
		if existe(d / "mod.json"):
			try:
				ficha = leer_json(d / "mod.json")
			except (OSError, ValueError):
				log.warning("Ficha de mod ilegible: %s", d, exc_info=True)
		ident = str(ficha.get("id") or d.name)
		por_defecto = bool(ficha.get("activo_por_defecto", True))
		activo = ident in activados or (por_defecto and ident not in desactivados)
		out.append({**ficha, "id": ident, "ruta": d, "activo": activo, "nombre": ficha.get("nombre", d.name)})
	return tuple(out)


_FORZADOS: set = set()


def forzar_activo(ident: str) -> None:
	"""Tratar un mod como activo en este proceso aunque esté desactivado (lo usan las herramientas que construyen sus
	campañas y misiones)."""
	_FORZADOS.add(ident)
	listar.cache_clear()


def activos() -> list[dict]:
	import os
	if os.environ.get("FRENTE_TODOS_LOS_MODS"):
		return list(listar())                    # pruebas: todos los mods instalados, también los desactivados
	return [m for m in listar() if m["activo"] or m["id"] in _FORZADOS or m["ruta"].name in _FORZADOS]




def carpetas(*sub: str) -> list:
	"""Las subcarpetas que existen de los mods activos (por ejemplo carpetas("sonidos") o carpetas("voces", "es"))."""
	out = []
	for m in activos():
		p = m["ruta"].joinpath(*sub)
		if p.is_dir():
			out.append(p)
	return out


def activar(ident: str, si: bool) -> None:
	"""Activa o desactiva un mod (se aplica al reiniciar el juego)."""
	conf = _config()
	act = [x for x in conf.get("activos", []) if x != ident]
	des = [x for x in conf.get("desactivados", []) if x != ident]
	(act if si else des).append(ident)
	conf.update(activos=act, desactivados=des)
	r = _config_ruta()
	tmp = r.with_suffix(".tmp")
	tmp.write_text(json.dumps(conf, ensure_ascii=False, indent=1), encoding="utf-8")
	tmp.replace(r)
	listar.cache_clear()


def leeme(m: dict) -> str:
	from .i18n import ORIGEN, cadena
	preferidos: tuple = ()
	for codigo in cadena():           # el del idioma del juego, luego el inglés y al final el español
		if codigo == ORIGEN:
			break
		preferidos += (f"LEEME_{codigo}.txt", f"README_{codigo}.txt")
		if codigo == "en":
			preferidos += ("README.txt",)
	for nombre in preferidos + ("LEEME.txt", "LEEME.md", "README.txt"):
		p = m["ruta"] / nombre
		if p.exists():
			try:
				return p.read_text(encoding="utf-8")
			except OSError:
				pass
	return str(m.get("descripcion", ""))


def recargar() -> None:
	listar.cache_clear()
