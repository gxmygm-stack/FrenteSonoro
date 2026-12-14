"""Lista y carga de mapas: los de serie (data/mapas) y los del jugador (data/mapas_usuario)."""
from __future__ import annotations

import json
import re
from functools import lru_cache

from ..nucleo import registro, rutas
from ..nucleo import cifrado
from ..nucleo.cifrado import escribir_json, leer_json
from ..nucleo.i18n import tr
from . import generador

log = registro.log("mapas")


def _leer(ruta) -> dict | None:
	try:
		d = leer_json(ruta)
		return d if isinstance(d, dict) else None
	except (OSError, ValueError):
		log.warning("Mapa ilegible: %s", ruta, exc_info=True)
		return None


_CACHE: dict = {"clave": None, "fichas": []}


def _al_dia() -> list[dict]:
	"""La caché de fichas puesta al día, sin copiar (1.4.9, foro: copiar todas las fichas para dar una costaba 64 ms
	por tecla en los menús de batallas)."""
	from ..nucleo import i18n, mods
	carpetas = [(rutas.mapas(), False)] + [(c, False) for c in mods.carpetas("mapas")] + [(rutas.mapas_usuario(), True)]
	archivos = [(c, u, list(cifrado.buscar(c)) if c.is_dir() else []) for c, u in carpetas]
	clave = (i18n.actual(), tuple((str(r), r.stat().st_mtime_ns, r.stat().st_size) for _, _, lista in archivos for r in lista))
	if _CACHE["clave"] != clave:
		_CACHE["fichas"] = _leer_fichas(archivos)
		_CACHE["clave"] = clave
	return _CACHE["fichas"]


def fichas() -> list[dict]:
	"""Todas las fichas: primero las de serie, luego las del jugador. Cada una lleva «_usuario» y «_archivo».
	Se leen (y descifran) una sola vez: solo se vuelven a leer si cambia algún archivo, el idioma o los mods. Los menús
	piden las fichas muchas veces por cada tecla; sin la caché, en el juego compilado cada tecla tardaba casi un segundo."""
	import copy
	return copy.deepcopy(_al_dia())


def _leer_fichas(archivos) -> list[dict]:
	out = []
	for carpeta, usuario, lista in archivos:
		for r in lista:

			f = _leer(r)
			if f is None:
				continue
			f["_usuario"] = usuario
			f["_archivo"] = r.name
			if not usuario:
				f["nombre"] = tr(f.get("nombre", r.stem))
				f["descripcion"] = tr(f.get("descripcion", ""))
				for eq in f.get("equipos", {}).values():
					eq["nombre"] = tr(eq.get("nombre", ""))
			out.append(f)
	out.sort(key=lambda f: (f["_usuario"], f.get("orden", 50), f.get("nombre", "")))
	return out


def ficha(id_mapa: str) -> dict | None:
	import copy
	for f in _al_dia():                            # sin copiar todas para dar una (1.4.9: 64 ms por tecla en los menús)
		if f.get("id") == id_mapa:
			return copy.deepcopy(f)
	return None



def _clave(ficha: dict) -> str:
	return json.dumps({k: v for k, v in ficha.items() if not k.startswith("_")}, sort_keys=True, ensure_ascii=False)


@lru_cache(maxsize=4)
def _generar_cache(clave: str):
	return generador.generar(json.loads(clave))


def construir(ficha: dict):
	"""El mapa de una ficha (en caché: el mismo mapa no se genera dos veces seguidas)."""
	return _generar_cache(_clave(ficha))


def nombre_archivo(nombre: str) -> str:
	base = re.sub(r"[^a-z0-9_]+", "_", nombre.lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))).strip("_") or "mapa"
	return base[:40]


def guardar_usuario(ficha: dict) -> str:
	"""Guarda una ficha del jugador y devuelve su id. Si el nombre ya existe, añade un número."""
	base = nombre_archivo(ficha.get("nombre", "mapa"))
	carpeta = rutas.mapas_usuario()
	n, nombre = 1, base
	while cifrado.existe(carpeta / f"{nombre}.json") and (_leer(carpeta / f"{nombre}.json") or {}).get("id") != ficha.get("id"):
		n += 1
		nombre = f"{base}_{n}"
	ficha = {k: v for k, v in ficha.items() if not k.startswith("_")}
	ficha["id"] = "u_" + nombre
	escribir_json(carpeta / f"{nombre}.json", ficha)
	return ficha["id"]


def borrar_usuario(ficha: dict) -> bool:
	if not ficha.get("_usuario"):
		return False
	try:
		cifrado.borrar(rutas.mapas_usuario() / ficha["_archivo"])
		return True
	except OSError:
		log.exception("No se pudo borrar el mapa")
		return False
