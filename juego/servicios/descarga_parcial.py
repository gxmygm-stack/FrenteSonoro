"""Bajar de un ZIP publicado solo los archivos que hacen falta, a trozos (1.4.9).

«Completar la actualización» (juego/servicios/recursos.py) necesita unos cientos de archivos del paquete de la versión,
no los 640 megas enteros (de la 1.4.8 a la 1.4.9, unos 70). Un ZIP dice al final, en su directorio central, dónde empieza cada archivo; y GitHub y el
servidor del juego dejan pedir un trozo de un archivo (cabecera Range, respuesta 206). Así que se pide el final del
ZIP, luego el directorio central, y después solo los trozos de los archivos que faltan.

La seguridad es la misma que con el paquete entero: la dirección sale del manifiesto firmado, y cada archivo bajado se
comprueba con su CRC y con la huella SHA-256 de la lista de recursos, que llegó dentro del paquete firmado de esta misma
versión. Si algo no sale exactamente como se espera (el servidor no da trozos, el ZIP no es como se cree, un archivo no
cuadra), se lanza ``SinTrozos`` y quien llama baja el paquete entero, como antes.
"""
from __future__ import annotations

import hashlib
import struct
import zlib
from pathlib import Path
from typing import Callable

COLA = 65536 + 22                 # lo más que puede ocupar el final del ZIP (fin del directorio y su comentario)
HUECO = 512 * 1024                # dos archivos más cerca que esto se piden en el mismo trozo
MAX_TROZO = 16 * 1024 * 1024
MARGEN_CABECERA = 1024            # lo que se pide de más por si la cabecera local trae campos extra


class SinTrozos(Exception):
	"""No se puede (o no conviene) bajar a trozos: hay que bajar el paquete entero."""


def _fin_del_directorio(cola: bytes) -> tuple[int, int, int]:
	"""(entradas, tamaño, posición) del directorio central, leídos del final del ZIP."""
	i = cola.rfind(b"PK\x05\x06")
	if i < 0 or len(cola) - i < 22:
		raise SinTrozos("no se encuentra el final del ZIP")
	_firma, _disco, _disco_dir, _n_disco, entradas, tam, pos, _coment = struct.unpack("<4sHHHHIIH", cola[i:i + 22])
	if entradas == 0xFFFF or tam == 0xFFFFFFFF or pos == 0xFFFFFFFF or b"PK\x06\x07" in cola[max(0, i - 20):i]:
		raise SinTrozos("ZIP64: se baja entero")
	return entradas, tam, pos


def leer_directorio(directorio: bytes, entradas: int) -> dict[str, dict]:
	"""{nombre dentro del ZIP: {metodo, crc, comprimido, tamano, posicion, nombre_bytes}}."""
	out = {}
	p = 0
	for _ in range(entradas):
		if directorio[p:p + 4] != b"PK\x01\x02":
			raise SinTrozos("directorio central dañado")
		(_f, _vh, _vn, banderas, metodo, _t, _d, crc, comp, tam, ln, le, lc, _dsk, _ai, _ae, pos) = struct.unpack(
			"<4sHHHHHHIIIHHHHHII", directorio[p:p + 46])
		nombre_b = directorio[p + 46:p + 46 + ln]
		nombre = nombre_b.decode("utf-8" if banderas & 0x800 else "cp437")
		out[nombre] = {"metodo": metodo, "crc": crc, "comprimido": comp, "tamano": tam, "posicion": pos, "banderas": banderas}
		p += 46 + ln + le + lc
	return out


def _plan(entradas: list[dict]) -> list[tuple[int, int, list[dict]]]:
	"""Agrupa los archivos en trozos (inicio, fin incluido, archivos), por orden en el ZIP."""
	trozos: list[list] = []
	for e in sorted(entradas, key=lambda x: x["posicion"]):
		ini = e["posicion"]
		fin = ini + 30 + len(e["nombre_zip"].encode("utf-8")) + MARGEN_CABECERA + e["comprimido"] - 1
		if trozos and ini - trozos[-1][1] <= HUECO and fin - trozos[-1][0] <= MAX_TROZO:
			trozos[-1][1] = max(trozos[-1][1], fin)
			trozos[-1][2].append(e)
		else:
			trozos.append([ini, fin, [e]])
	return [(a, b, c) for a, b, c in trozos]


def _sacar(bloque: bytes, base: int, e: dict, pedir) -> bytes:
	"""Los datos sin comprimir de un archivo, sacados del trozo «bloque» que empieza en «base»."""
	r = e["posicion"] - base
	if bloque[r:r + 4] != b"PK\x03\x04":
		raise SinTrozos(f"cabecera local dañada: {e['nombre_zip']}")
	ln, le = struct.unpack("<HH", bloque[r + 26:r + 30])
	ini = r + 30 + ln + le
	datos = bloque[ini:ini + e["comprimido"]]
	if len(datos) < e["comprimido"]:                      # la cabecera traía más extra del previsto: se pide lo que falta
		abs_ini = base + ini + len(datos)
		datos += pedir(abs_ini, base + ini + e["comprimido"] - 1)
	if e["metodo"] == 0:
		crudo = datos
	elif e["metodo"] == 8:
		d = zlib.decompressobj(-15)
		crudo = d.decompress(datos, e["tamano"] + 1) + d.flush()
	else:
		raise SinTrozos(f"compresión no admitida ({e['metodo']})")
	if len(crudo) != e["tamano"] or (zlib.crc32(crudo) & 0xFFFFFFFF) != e["crc"]:
		raise SinTrozos(f"no cuadra al descomprimir: {e['nombre_zip']}")
	return crudo


def bajar(pedir: Callable[[int, int], bytes], tamano_zip: int, faltan: dict[str, list], destino,
		  progreso=None, cancelado=None) -> int:
	"""Baja a «destino» (con las rutas desde la carpeta del juego) los archivos de «faltan» ({ruta: [tamaño, sha256]}).

	«pedir(inicio, fin)» devuelve los bytes de esas posiciones del ZIP (fin incluido) o lanza SinTrozos. Devuelve cuántos
	archivos ha escrito; todos o lanza SinTrozos (nunca deja la mitad como si estuviera bien)."""
	destino = Path(destino)
	cola_ini = max(0, tamano_zip - COLA)
	entradas, tam_dir, pos_dir = _fin_del_directorio(pedir(cola_ini, tamano_zip - 1))
	if pos_dir + tam_dir > tamano_zip:
		raise SinTrozos("el directorio central se sale del ZIP")
	directorio = leer_directorio(pedir(pos_dir, pos_dir + tam_dir - 1), entradas)
	# Los nombres del paquete llevan delante la carpeta del juego («FrenteSonoro/data/...»); las rutas de «faltan» van
	# desde esa carpeta (1.4.10: «data/campanas/...», «lib/...», «FrenteSonoro.exe»).
	por_ruta = {}
	for nombre, e in directorio.items():
		partes = nombre.split("/")
		if len(partes) >= 2 and not nombre.endswith("/"):
			por_ruta["/".join(partes[1:])] = dict(e, nombre_zip=nombre)
	necesarias = []
	for rel, (tam, sha) in faltan.items():
		e = por_ruta.get(rel)
		if e is None or e["tamano"] != tam:
			raise SinTrozos(f"el paquete no trae {rel} como dice la lista")
		necesarias.append(dict(e, rel=rel, sha=sha))
	plan = _plan(necesarias)
	total = sum(min(fin, tamano_zip - 1) - ini + 1 for ini, fin, _ in plan)
	hecho = 0
	escritos = 0
	for ini, fin, grupo in plan:
		if cancelado is not None and cancelado():
			raise SinTrozos("cancelado")
		fin = min(fin, tamano_zip - 1)
		bloque = pedir(ini, fin)
		for e in grupo:
			crudo = _sacar(bloque, ini, e, pedir)
			if hashlib.sha256(crudo).hexdigest() != e["sha"]:
				raise SinTrozos(f"la huella no coincide: {e['rel']}")
			salida = destino.joinpath(*e["rel"].split("/"))
			salida.parent.mkdir(parents=True, exist_ok=True)
			salida.write_bytes(crudo)
			escritos += 1
		hecho += fin - ini + 1
		if progreso is not None:
			progreso("descarga", hecho, total)
	return escritos


def pedidor_http(config, url: str):
	"""Un «pedir(inicio, fin)» que usa la conexión segura del actualizador y exige una respuesta 206 exacta."""
	from . import actualizador as act

	def pedir(inicio: int, fin: int) -> bytes:
		try:
			respuesta = act._abrir(config, url, act.TIEMPO_DESCARGA, {"Range": f"bytes={inicio}-{fin}"})
		except Exception as error:
			raise SinTrozos(f"el servidor no da el trozo: {error}") from error
		with respuesta:
			rango = str(respuesta.headers.get("Content-Range", ""))
			if respuesta.status != 206 or not rango.startswith(f"bytes {inicio}-{fin}/"):
				raise SinTrozos(f"el servidor no da trozos ({respuesta.status} {rango!r})")
			largo = fin - inicio + 1
			datos = respuesta.read(largo + 1)
		if len(datos) != largo:
			raise SinTrozos(f"trozo incompleto ({len(datos)} de {largo})")
		return datos
	return pedir
