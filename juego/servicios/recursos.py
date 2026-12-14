"""Completar una actualización que no copió todos los recursos (1.4.9, foro).

Hasta la 1.4.8, la actualización automática solo refrescaba seis carpetas de data (datos, mapas, misiones, idiomas,
sonidos y docs). Las campañas, las operaciones, los mods, la música, las voces y los perfiles de cabeza nunca llegaban
a quien actualizaba desde el juego: por eso no aparecían las campañas nuevas (foro, Def-Leppard) y los mods seguían con
sonidos ya corregidos. Desde la 1.4.9 el actualizador las refresca todas, pero el paso de la 1.4.8 a la 1.4.9 lo hace
todavía el actualizador viejo.

Por eso cada versión compilada lleva en data/datos (carpeta que sí se refresca siempre) la lista de los archivos de esas
carpetas con su tamaño y su huella SHA-256 (el tamaño solo no basta: un archivo cambiado puede medir lo mismo). Al
arrancar, en segundo plano y una vez por versión, el juego la compara con el disco; si falta algo o no coincide, el menú principal
ofrece «Completar la actualización»: baja del ZIP de esa misma versión (manifiesto firmado) solo los trozos de los
archivos que faltan, comprobando cada uno con su huella; si el servidor no da trozos o algo no cuadra, baja el ZIP
entero (tamaño y SHA-256 comprobados, como una actualización) y copia de él solo lo que falta. Lo que no se puede reemplazar con el juego
abierto se deja preparado en data/temp/reparacion y se coloca al arrancar la próxima vez.

Nunca borra nada y solo escribe en esas carpetas: los mods y las opciones del jugador no se tocan.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import zipfile
from pathlib import Path

from ..nucleo import cifrado, registro, rutas

log = registro.log("recursos")

CARPETAS = ("campanas", "operaciones", "mods", "musica", "voces", "hrtf")
LISTA = "recursos.json"                  # en data/datos; compilado, recursos.fsd
PENDIENTES = ("temp", "reparacion")      # dentro de data
_BLOQUE = 1 << 20


def _data(data=None) -> Path:
	return Path(data) if data is not None else rutas.data()


def huella(ruta) -> str:
	h = hashlib.sha256()
	with open(ruta, "rb") as f:
		while bloque := f.read(_BLOQUE):
			h.update(bloque)
	return h.hexdigest()


def generar(data, version: str) -> dict:
	"""La lista de los archivos de las CARPETAS de «data» con [tamaño, SHA-256] (la usa herramientas/compilar.py)."""
	data = Path(data)
	archivos = {}
	for c in CARPETAS:
		raiz = data / c
		if raiz.is_dir():
			for p in sorted(raiz.rglob("*")):
				if p.is_file():
					archivos[p.relative_to(data).as_posix()] = [p.stat().st_size, huella(p)]
	return {"version": version, "archivos": archivos}


def esperados(data=None) -> dict | None:
	r = _data(data) / "datos" / LISTA
	if not cifrado.existe(r):
		return None                      # desde el código fuente no hay lista: no se comprueba nada
	try:
		d = cifrado.leer_json(r)
	except (OSError, ValueError):
		log.warning("No se pudo leer la lista de recursos", exc_info=True)
		return None
	return d if isinstance(d, dict) and isinstance(d.get("archivos"), dict) else None


def que_falta(data=None, version: str | None = None) -> dict[str, list]:
	"""Los archivos de la lista que faltan o no son los de la versión: {ruta dentro de data: [tamaño, SHA-256]}."""
	if version is None:
		from .. import VERSION as version
	esp = esperados(data)
	if not esp or str(esp.get("version")) != version:
		return {}
	base = _data(data)
	faltan = {}
	for rel, valor in esp["archivos"].items():
		if not isinstance(rel, str) or rel.split("/")[0] not in CARPETAS or not isinstance(valor, list) or len(valor) != 2:
			continue
		p = base.joinpath(*rel.split("/"))
		try:
			bien = p.stat().st_size == valor[0] and huella(p) == valor[1]
		except OSError:
			bien = False
		if not bien:
			faltan[rel] = valor
	return faltan


def extraer(ruta_zip, faltan: dict[str, list], destino) -> int:
	"""Saca del ZIP de la versión solo los archivos de «faltan» (con el tamaño y la huella esperados) a «destino». Rutas
	seguras, como en la actualización: un nombre peligroso rechaza el paquete entero."""
	from .actualizador import ErrorPaquete, _partes_seguras
	destino = Path(destino)
	n = 0
	with zipfile.ZipFile(ruta_zip) as z:
		entradas = [(i, _partes_seguras(i.filename)) for i in z.infolist()]
		entradas = [(i, p) for i, p in entradas if p and not i.is_dir()]
		prefijo = 1 if len({p[0] for _i, p in entradas}) == 1 and all(len(p) > 1 for _i, p in entradas) else 0
		for info, partes in entradas:
			rel = partes[prefijo:]
			if len(rel) < 3 or rel[0].lower() != "data" or rel[1] not in CARPETAS:
				continue
			clave = "/".join(rel[1:])
			if clave not in faltan:
				continue
			tam, sha = faltan[clave]
			if info.file_size != tam:
				log.warning("El ZIP trae %s con otro tamaño (%d, se esperaba %d); se deja", clave, info.file_size, tam)
				continue
			salida = destino.joinpath(*rel[1:])
			salida.parent.mkdir(parents=True, exist_ok=True)
			escrito = 0
			h = hashlib.sha256()
			with z.open(info) as origen, open(salida, "wb") as f:
				while True:
					bloque = origen.read(_BLOQUE)
					if not bloque:
						break
					escrito += len(bloque)
					if escrito > info.file_size:
						raise ErrorPaquete("El paquete trae más datos de los anunciados.")
					h.update(bloque)
					f.write(bloque)
			if h.hexdigest() != sha:
				log.warning("%s no tiene la huella de la lista; se deja", clave)
				salida.unlink(missing_ok=True)
				continue
			n += 1
	return n


def aplicar_pendientes(data=None) -> tuple[int, int]:
	"""Coloca en data lo preparado en data/temp/reparacion. Devuelve (colocados, que siguen pendientes): un archivo en
	uso (la música que suena) se queda para el próximo arranque."""
	base = _data(data)
	pend = base.joinpath(*PENDIENTES)
	if not pend.is_dir():
		return 0, 0
	hechos = quedan = 0
	for p in sorted(pend.rglob("*")):
		if not p.is_file():
			continue
		rel = p.relative_to(pend)
		if rel.parts[0] not in CARPETAS:
			continue
		final = base / rel
		try:
			final.parent.mkdir(parents=True, exist_ok=True)
			os.replace(p, final)
			hechos += 1
		except OSError:
			quedan += 1
	if not quedan:
		shutil.rmtree(pend, ignore_errors=True)
	if hechos or quedan:
		log.info("Recursos completados: %d colocados, %d pendientes", hechos, quedan)
	return hechos, quedan


def completar(config, faltan: dict[str, list], progreso=None, cancelado=None, data=None) -> tuple[int, int]:
	"""Descarga el ZIP de la versión instalada, saca lo que falta y lo coloca. Devuelve (colocados, pendientes)."""
	from . import actualizador as act
	manifiesto = act._leer_manifiesto(config, config.url_manifiesto)
	act.verificar_firma(manifiesto, config.claves_publicas)
	info = act._info_desde_manifiesto(config, manifiesto, config.url_manifiesto)
	if act.comparar_versiones(info.version, config.version_actual) != 0:
		from ..nucleo.i18n import tr
		raise act.ErrorActualizacion(tr("La versión publicada es la {v}: actualiza el juego y llegará todo.").format(v=info.version))
	# 1.4.9: primero, solo los trozos del paquete que hacen falta (de la 1.4.8 a la 1.4.9, unos 70 megas en vez de 640). Si el servidor no da trozos
	# o algo no cuadra, se baja el paquete entero, como antes (juego/servicios/descarga_parcial.py).
	from . import descarga_parcial
	pendientes = _data(data).joinpath(*PENDIENTES)
	try:
		n = descarga_parcial.bajar(descarga_parcial.pedidor_http(config, info.url_zip), info.tamano, faltan, pendientes, progreso, cancelado)
		log.info("Completados %d archivos bajando solo sus trozos del paquete", n)
		return aplicar_pendientes(data)
	except descarga_parcial.SinTrozos as error:
		if cancelado is not None and cancelado():
			raise act.ErrorCancelado(act._("Descarga cancelada. Podrá continuarla más tarde.")) from error
		log.warning("No se pudo bajar solo lo que falta (%s): se baja el paquete entero", error)
		shutil.rmtree(pendientes, ignore_errors=True)
	ruta_zip = act.descargar(config, info, progreso, cancelado)
	act.verificar_paquete(ruta_zip, info)
	try:
		if progreso is not None:
			progreso("extraccion", 0, len(faltan))
		extraer(ruta_zip, faltan, _data(data).joinpath(*PENDIENTES))
	finally:
		ruta_zip.unlink(missing_ok=True)
	return aplicar_pendientes(data)
