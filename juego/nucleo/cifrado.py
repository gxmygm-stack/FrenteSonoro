"""Archivos JSON protegidos.

En el juego compilado, los datos (armas, clases, vehículos, mapas, misiones, catálogos, idiomas, voces, opciones) y lo
que crea el jugador con los generadores van en archivos con la extensión propia ``.fsd`` («Frente Sonoro, datos»), con
el contenido comprimido, cifrado y firmado: no se pueden abrir ni cambiar con un editor de texto, y un archivo
manipulado o estropeado se rechaza.

Todo el programa busca y lee con estas funciones, que aceptan las dos formas: ``archivo.json`` legible (el código
fuente, los mods escritos a mano) y ``archivo.fsd`` protegido. Cada ruta se pide con su nombre ``.json`` y ``ruta()``
devuelve la que exista. El editor (editor.py) abre, crea y guarda unos y otros.

Alcance: la clave va dentro del programa, como en cualquier juego sin servidor. Impide la edición casual; no detiene a
quien desensamble el ejecutable. Solo biblioteca estándar.

Formato: MARCA (8 bytes) + sal (16) + firma HMAC-SHA256 (32) + datos. Los datos son el JSON en UTF-8 comprimido con
zlib y combinado (XOR) con un flujo SHA-256 en modo contador.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import zlib

MARCA = b"FSONOR1\n"
EXT = ".fsd"
LEGIBLE = ".json"
_PIEZAS = ("frente", "sonoro", "armas", "combinadas", "c41d9e07", "audiojuego")
COMPILADO = bool(getattr(sys, "frozen", False))


class ArchivoProtegidoNoValido(ValueError):
	pass


def _clave(sal: bytes, uso: bytes) -> bytes:
	base = "|".join(reversed(_PIEZAS)).encode("utf-8")
	return hashlib.pbkdf2_hmac("sha256", base + uso, sal, 2000)


def _flujo(clave: bytes, n: int) -> bytes:
	return b"".join(hashlib.sha256(clave + i.to_bytes(8, "big")).digest() for i in range((n + 31) // 32))[:n]


def _xor(datos: bytes, flujo: bytes) -> bytes:
	return (int.from_bytes(datos, "big") ^ int.from_bytes(flujo, "big")).to_bytes(len(datos), "big") if datos else b""


def cifrar(objeto) -> bytes:
	claro = zlib.compress(json.dumps(objeto, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9)
	sal = os.urandom(16)
	cuerpo = _xor(claro, _flujo(_clave(sal, b"cifra"), len(claro)))
	firma = hmac.new(_clave(sal, b"firma"), cuerpo, hashlib.sha256).digest()
	return MARCA + sal + firma + cuerpo


def descifrar(datos: bytes):
	if not datos.startswith(MARCA) or len(datos) < len(MARCA) + 48:
		raise ArchivoProtegidoNoValido("El archivo no tiene el formato protegido del juego.")
	sal = datos[len(MARCA):len(MARCA) + 16]
	firma = datos[len(MARCA) + 16:len(MARCA) + 48]
	cuerpo = datos[len(MARCA) + 48:]
	if not hmac.compare_digest(firma, hmac.new(_clave(sal, b"firma"), cuerpo, hashlib.sha256).digest()):
		raise ArchivoProtegidoNoValido("El archivo protegido está dañado o ha sido modificado.")
	claro = _xor(cuerpo, _flujo(_clave(sal, b"cifra"), len(cuerpo)))
	return json.loads(zlib.decompress(claro).decode("utf-8"))


def esta_cifrado(ruta) -> bool:
	try:
		with open(ruta, "rb") as f:
			return f.read(len(MARCA)) == MARCA
	except OSError:
		return False


def ruta(r):
	"""La ruta real de un archivo de datos pedido como «nombre.json»: el .fsd protegido si existe, si no el .json."""
	from pathlib import Path
	r = Path(r)
	if r.suffix.lower() not in (EXT, LEGIBLE):
		return r
	protegido, legible = r.with_suffix(EXT), r.with_suffix(LEGIBLE)
	if COMPILADO:
		return protegido if protegido.exists() or not legible.exists() else legible
	return legible if legible.exists() or not protegido.exists() else protegido


def existe(r) -> bool:
	return ruta(r).exists()


def buscar(carpeta, patron: str = "*") -> list:
	"""Los archivos de datos de una carpeta (.json y .fsd), uno por nombre, ordenados."""
	from pathlib import Path
	carpeta = Path(carpeta)
	if not carpeta.is_dir():
		return []
	nombres = sorted({p.stem for p in list(carpeta.glob(patron + LEGIBLE)) + list(carpeta.glob(patron + EXT))})
	return [ruta(carpeta / (n + LEGIBLE)) for n in nombres]


def borrar(r) -> None:
	"""Borra las dos formas de un archivo de datos."""
	from pathlib import Path
	r = Path(r)
	for p in (r.with_suffix(EXT), r.with_suffix(LEGIBLE)):
		try:
			p.unlink()
		except FileNotFoundError:
			pass


def leer_json(r):
	"""Lee un archivo de datos legible o protegido. Lanza OSError o ValueError si no se puede."""
	with open(ruta(r), "rb") as f:
		datos = f.read()
	if datos.startswith(MARCA):
		return descifrar(datos)
	return json.loads(datos.decode("utf-8-sig"))


def escribir_json(r, objeto, cifrado: bool | None = None, sangria: int | None = 1):
	"""Escribe de forma atómica: protegido (.fsd) en el juego compilado y legible (.json) en el código fuente, salvo que
	se diga otra cosa. Quita la otra forma del mismo archivo, si la había. Devuelve la ruta escrita."""
	from pathlib import Path
	if cifrado is None:
		cifrado = COMPILADO
	r = Path(r)
	if r.suffix.lower() in (EXT, LEGIBLE):
		r = r.with_suffix(EXT if cifrado else LEGIBLE)
	datos = cifrar(objeto) if cifrado else json.dumps(objeto, ensure_ascii=False, indent=sangria).encode("utf-8")
	tmp = str(r) + ".tmp"
	with open(tmp, "wb") as f:
		f.write(datos)
	os.replace(tmp, r)
	otra = r.with_suffix(LEGIBLE if r.suffix == EXT else EXT)
	if otra != r and otra.exists():
		try:
			otra.unlink()
		except OSError:
			pass
	return r


def cifrar_archivo(r) -> bool:
	"""Protege un archivo de datos legible: deja «nombre.fsd» y quita el .json (lo usa la compilación)."""
	from pathlib import Path
	r = Path(r)
	if esta_cifrado(r) and r.suffix == EXT:
		return False
	with open(r, "rb") as f:
		datos = f.read()
	objeto = descifrar(datos) if datos.startswith(MARCA) else json.loads(datos.decode("utf-8-sig"))
	escribir_json(r.with_suffix(EXT), objeto, cifrado=True)
	if r.suffix != EXT and r.exists():
		r.unlink()
	return True


def descifrar_archivo(r, sangria: int = 1) -> bool:
	"""Deja legible (.json) un archivo protegido."""
	from pathlib import Path
	r = Path(r)
	if not esta_cifrado(r):
		return False
	with open(r, "rb") as f:
		objeto = descifrar(f.read())
	escribir_json(r.with_suffix(LEGIBLE), objeto, cifrado=False, sangria=sangria)
	if r.suffix != LEGIBLE and r.exists():
		r.unlink()
	return True
