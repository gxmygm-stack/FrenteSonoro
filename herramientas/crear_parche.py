r"""Parches de versión a versión (1.4.11, GitHub, issue 17 de ebram212131: «descarga unos 600 MB cada vez»).

	.venv\Scripts\python.exe herramientas\crear_parche.py                 (desde las 3 versiones anteriores que haya en dist)
	.venv\Scripts\python.exe herramientas\crear_parche.py --desde 1.4.10   (solo desde esa)

Se ejecuta después de compilar.bat y antes de publicar.bat. Para cada versión anterior cuyo paquete completo siga en
dist (dist\FrenteSonoro-<anterior>.zip):

1. Compara archivo a archivo el paquete anterior con el nuevo (por el CRC y el tamaño de cada miembro del ZIP).
2. Crea dist\FrenteSonoro-<anterior>-a-<nueva>.zip con los archivos nuevos o cambiados, con la misma carpeta raíz, y
   siempre el ejecutable (el instalador lo exige para dar el paquete por bueno).
3. Añade el parche a «parches» en dist\version.json y vuelve a firmar el manifiesto entero con la clave privada.

Qué hace el juego (juego/servicios/actualizador.py): si «parches» trae uno «desde» la versión instalada, baja ese;
la instalación copia encima sin borrar nada, igual que con el completo, y lo que la versión nueva retira lo borra el
juego al arrancar (juego/nucleo/retirados.py). Si el parche falla (no está, llega mal o no se puede extraer), baja la
versión completa. Y si después falta algún archivo, el juego lo completa solo (juego/servicios/recursos.py).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from juego import VERSION  # noqa: E402

DIST = RAIZ / "dist"
EJECUTABLE = "FrenteSonoro.exe"
MAX_ANTERIORES = 3


def _clave_version(v: str) -> tuple:
	return tuple(int(x) for x in re.findall(r"\d+", v))


def anteriores(dist: Path = DIST, actual: str = VERSION) -> list[str]:
	"""Las versiones anteriores a la actual con su paquete completo en dist, de la más nueva a la más vieja."""
	vs = []
	for p in dist.glob("FrenteSonoro-*.zip"):
		m = re.fullmatch(r"FrenteSonoro-(\d+(?:\.\d+)+)\.zip", p.name)
		if m and _clave_version(m.group(1)) < _clave_version(actual):
			vs.append(m.group(1))
	return sorted(vs, key=_clave_version, reverse=True)


def crear(viejo: Path, nuevo: Path, salida: Path) -> tuple[int, int]:
	"""Crea el parche de ``viejo`` a ``nuevo``. Devuelve (archivos que lleva, archivos del paquete nuevo)."""
	with zipfile.ZipFile(viejo) as zv:
		antes = {i.filename: (i.CRC, i.file_size) for i in zv.infolist() if not i.is_dir()}
	n = 0
	with zipfile.ZipFile(nuevo) as zn, zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zp:
		miembros = [i for i in zn.infolist() if not i.is_dir()]
		for i in miembros:
			if antes.get(i.filename) == (i.CRC, i.file_size) and not i.filename.endswith("/" + EJECUTABLE):
				continue
			zp.writestr(i, zn.read(i))
			n += 1
	return n, len(miembros)


def _sha256(ruta: Path) -> str:
	h = hashlib.sha256()
	with ruta.open("rb") as f:
		for bloque in iter(lambda: f.read(1024 * 1024), b""):
			h.update(bloque)
	return h.hexdigest()


def main() -> int:
	ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	ap.add_argument("--desde", action="append", help="versión de origen (se puede repetir); por defecto, las 3 anteriores en dist")
	a = ap.parse_args()
	nuevo = DIST / f"FrenteSonoro-{VERSION}.zip"
	ruta_man = DIST / "version.json"
	if not nuevo.exists() or not ruta_man.exists():
		print("No hay versión compilada: ejecuta primero compilar.bat")
		return 1
	man = json.loads(ruta_man.read_text(encoding="utf-8"))
	if man.get("version") != VERSION:
		print(f"version.json no es de la versión {VERSION}: vuelve a compilar.")
		return 1
	desde = a.desde or anteriores()[:MAX_ANTERIORES]
	parches = []
	for v in desde:
		viejo = DIST / f"FrenteSonoro-{v}.zip"
		if not viejo.exists():
			print(f"No está {viejo.name}: sin parche desde la {v}.")
			continue
		salida = DIST / f"FrenteSonoro-{v}-a-{VERSION}.zip"
		lleva, total = crear(viejo, nuevo, salida)
		parches.append({"desde": v, "file": salida.name, "sha256": _sha256(salida), "size": salida.stat().st_size})
		print(f"Parche desde la {v}: {lleva} de {total} archivos, {salida.stat().st_size / 1e6:.1f} MB "
			  f"(el completo: {nuevo.stat().st_size / 1e6:.1f} MB).")
	if not parches:
		print("No se ha creado ningún parche.")
		return 1
	man["parches"] = parches
	ruta_man.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
	clave = RAIZ / "herramientas" / "claves" / "firma_ed25519.key"
	if not clave.exists():
		print("Sin clave privada: version.json queda SIN firmar (las instalaciones lo rechazarían).")
		return 1
	r = subprocess.run([sys.executable, str(RAIZ / "herramientas" / "firmar_version.py"), "firmar", str(ruta_man), "--clave", str(clave)], cwd=RAIZ)
	if r.returncode != 0:
		print("No se pudo firmar version.json.")
		return 1
	print("version.json firmado con los parches.")
	return 0


if __name__ == "__main__":
	sys.exit(main())
