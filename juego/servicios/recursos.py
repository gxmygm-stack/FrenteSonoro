"""Que la instalación quede completa después de actualizar, se venga de la versión que se venga (1.4.9; 1.4.10, foro).

Hasta la 1.4.8, la actualización automática solo refrescaba seis carpetas de data (datos, mapas, misiones, idiomas,
sonidos y docs). Las campañas, las operaciones, los mods, la música, las voces y los perfiles de cabeza nunca llegaban
a quien actualizaba desde el juego (foro, Def-Leppard). Desde la 1.4.9 el actualizador las refresca todas, pero quien
viene de una versión anterior pasa todavía por el actualizador viejo.

Por eso cada versión compilada lleva en data/datos (carpeta que sí se refresca siempre) la lista de TODOS sus archivos
(1.4.10: el programa, sus bibliotecas y todas las carpetas de recursos; antes solo seis carpetas), cada uno con su tamaño
y su huella SHA-256 (el tamaño solo no basta: un archivo cambiado puede medir lo mismo). Las rutas van desde la carpeta
del juego. Al arrancar la versión nueva por primera vez, en segundo plano, el juego la compara con el disco; si falta algo
o no coincide, lo descarga solo (1.4.10; antes había que pedirlo en el menú): baja del ZIP de esa misma versión
(manifiesto firmado) solo los trozos de los archivos que faltan, comprobando cada uno con su huella; si el servidor no da
trozos o algo no cuadra, baja el ZIP entero (tamaño y SHA-256 comprobados, como una actualización) y copia de él solo
lo que falta. Lo que no se puede reemplazar con el juego abierto se deja preparado en data/temp/reparacion y se coloca al
arrancar la próxima vez; el juego se reinicia solo para cargarlo todo.

Lo que sobra de versiones viejas lo borra juego/nucleo/retirados.py. Aquí nunca se borra nada, y solo se escribe en lo
que está en la lista: las opciones, las repeticiones, los mapas y misiones del jugador y sus propios mods no se tocan.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import zipfile
from pathlib import Path

from ..nucleo import cifrado, registro, rutas

log = registro.log("recursos")

CARPETAS = ("datos", "mapas", "misiones", "idiomas", "sonidos", "docs", "campanas", "operaciones", "mods", "musica", "voces", "hrtf")
PROGRAMA = ("lib", "lib_antiguo", "share")   # carpetas del programa, enteras (desde la carpeta del juego)
LISTA = "recursos.json"                  # en data/datos; compilado, recursos.fsd
PENDIENTES = ("temp", "reparacion")      # dentro de data
_BLOQUE = 1 << 20


def _data(data=None) -> Path:
	return Path(data) if data is not None else rutas.data()


def _raiz(data=None) -> Path:
	"""La carpeta del juego: la que contiene data."""
	return _data(data).parent


def huella(ruta) -> str:
	h = hashlib.sha256()
	with open(ruta, "rb") as f:
		while bloque := f.read(_BLOQUE):
			h.update(bloque)
	return h.hexdigest()


def en_alcance(rel: str) -> bool:
	"""¿Es una ruta (desde la carpeta del juego) de las que lleva la lista? Los archivos sueltos de la carpeta del juego,
	las carpetas del programa y las de recursos de data. Nunca la propia lista ni nada del jugador."""
	partes = rel.split("/")
	if not partes or any(p in ("", ".", "..", "__pycache__") or ":" in p or "\\" in p for p in partes):
		return False                                   # (lo que Python compila al vuelo no es de la versión)
	if len(partes) == 1:
		return True
	if partes[0] in PROGRAMA:
		return True
	if partes[0] == "data" and len(partes) >= 3 and partes[1] in CARPETAS:
		return not (partes[1] == "datos" and partes[2].split(".")[0] == LISTA.split(".")[0])
	return False


def generar(raiz, version: str) -> dict:
	"""La lista de los archivos de la versión con [tamaño, SHA-256], con las rutas desde la carpeta del juego «raiz»
	(la usa herramientas/compilar.py sobre dist/FrenteSonoro)."""
	raiz = Path(raiz)
	archivos = {}
	for p in sorted(raiz.rglob("*")):
		if p.is_file():
			rel = p.relative_to(raiz).as_posix()
			if en_alcance(rel):
				archivos[rel] = [p.stat().st_size, huella(p)]
	return {"version": version, "raiz": True, "archivos": archivos}


def esperados(data=None) -> dict | None:
	r = _data(data) / "datos" / LISTA
	if not cifrado.existe(r):
		return None                      # desde el código fuente no hay lista: no se comprueba nada
	try:
		d = cifrado.leer_json(r)
	except (OSError, ValueError):
		log.warning("No se pudo leer la lista de recursos", exc_info=True)
		return None
	if not isinstance(d, dict) or not isinstance(d.get("archivos"), dict):
		return None
	if not d.get("raiz"):
		# Lista de la 1.4.9: rutas dentro de data.
		d = dict(d, raiz=True, archivos={"data/" + k: v for k, v in d["archivos"].items() if isinstance(k, str)})
	return d


def que_falta(data=None, version: str | None = None) -> dict[str, list]:
	"""Los archivos de la lista que faltan o no son los de la versión: {ruta desde la carpeta del juego: [tamaño, SHA-256]}."""
	if version is None:
		from .. import VERSION as version
	esp = esperados(data)
	if not esp or str(esp.get("version")) != version:
		return {}
	raiz = _raiz(data)
	pend = _data(data).joinpath(*PENDIENTES)
	faltan = {}

	def igual(p, valor) -> bool:
		try:
			return p.stat().st_size == valor[0] and huella(p) == valor[1]
		except OSError:
			return False

	for rel, valor in esp["archivos"].items():
		if not isinstance(rel, str) or not en_alcance(rel) or not isinstance(valor, list) or len(valor) != 2:
			continue
		if igual(raiz.joinpath(*rel.split("/")), valor):
			continue
		if igual(pend.joinpath(*rel.split("/")), valor):
			continue                                  # ya descargado: se coloca al arrancar (estaba en uso)
		faltan[rel] = valor
	return faltan


def tamano(faltan: dict[str, list]) -> int:
	return sum(int(v[0]) for v in faltan.values() if isinstance(v, list) and v)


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
			clave = "/".join(partes[prefijo:])
			if clave not in faltan:
				continue
			tam, sha = faltan[clave]
			if info.file_size != tam:
				log.warning("El ZIP trae %s con otro tamaño (%d, se esperaba %d); se deja", clave, info.file_size, tam)
				continue
			salida = destino.joinpath(*clave.split("/"))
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
	"""Coloca en su sitio lo preparado en data/temp/reparacion (rutas desde la carpeta del juego). Devuelve (colocados,
	que siguen pendientes): un archivo en uso (la música que suena, una biblioteca cargada) se queda para el próximo
	arranque."""
	base = _data(data)
	raiz = _raiz(data)
	pend = base.joinpath(*PENDIENTES)
	if not pend.is_dir():
		return 0, 0
	hechos = quedan = 0
	for p in sorted(pend.rglob("*")):
		if not p.is_file():
			continue
		rel = p.relative_to(pend).as_posix()
		if rel.split("/")[0] in CARPETAS:
			rel = "data/" + rel                  # preparado por la 1.4.9: rutas dentro de data
		if not en_alcance(rel):
			continue
		final = raiz.joinpath(*rel.split("/"))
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
