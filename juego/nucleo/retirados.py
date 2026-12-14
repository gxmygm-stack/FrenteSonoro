"""Archivos de recursos que una versión retiró y que la actualización automática no borra (1.4.9, foro).

El actualizador solo añade o reemplaza archivos en data, nunca borra: así no toca nada del jugador. Pero el banco de
sonidos busca en la carpeta todas las tomas de un sonido («clave__2.ogg», «clave__3.ogg»...) y la música todas las
pistas de su carpeta, así que una toma o una pista que se quitó del juego seguía sonando en quien actualizaba. En la
1.4.8 se quitó una toma de la Browning M1919 que era el «eh» de un locutor, y quien actualizó desde la 1.4.7 lo seguía
oyendo en vez del disparo (foro, tyrion-lannister y Erlking).

La lista está en data/datos/retirados.json (la genera herramientas/retirados.py con los ZIP de todas las versiones
publicadas, y compilar.py no deja compilar si falta apuntar algo). El juego compilado, al arrancar y antes de cargar los
sonidos, borra lo que de esa lista siga en disco. Solo esas rutas exactas, y solo dentro de las carpetas de recursos:
nada del jugador. Desde el código fuente no se borra nada.
"""
from __future__ import annotations

from pathlib import Path

from . import cifrado, registro, rutas

log = registro.log("retirados")

CARPETAS = ("datos", "mapas", "misiones", "idiomas", "sonidos", "docs", "campanas", "operaciones", "mods", "musica", "voces", "hrtf")


def lista(data: Path | None = None) -> list[tuple[str, str]]:
	"""(ruta dentro de data, versión que la retiró) de cada recurso retirado."""
	base = Path(data) if data is not None else rutas.data()
	r = base / "datos" / "retirados.json"
	if not cifrado.existe(r):
		return []
	try:
		d = cifrado.leer_json(r)
	except (OSError, ValueError):
		log.warning("No se pudo leer la lista de recursos retirados", exc_info=True)
		return []
	out = []
	for e in d.get("retirados", []) if isinstance(d, dict) else []:
		ruta = e.get("ruta") if isinstance(e, dict) else None
		partes = ruta.split("/") if isinstance(ruta, str) else []
		if len(partes) >= 2 and partes[0] in CARPETAS and all(p not in ("", ".", "..") and ":" not in p and "\\" not in p for p in partes):
			out.append((ruta, str(e.get("version", ""))))
	return out


def limpiar(data: Path | None = None) -> list[str]:
	"""Borra los recursos retirados que sigan en disco. Devuelve las rutas borradas. Nunca falla: un archivo que no se
	puede borrar (abierto, solo lectura) se deja y se anota en el registro."""
	base = Path(data) if data is not None else rutas.data()
	borrados = []
	for rel, version in lista(base):
		p = base.joinpath(*rel.split("/"))
		try:
			if p.is_file():
				p.unlink()
				borrados.append(rel)
				log.info("Recurso retirado en la %s borrado: %s", version, rel)
		except OSError:
			log.warning("No se pudo borrar el recurso retirado %s", rel, exc_info=True)
	return borrados
