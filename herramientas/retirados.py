"""Apunta en data/datos/retirados.json los recursos que alguna versión publicada traía y la actual ya no (1.4.9).

La actualización automática nunca borra archivos, y el banco de sonidos y la música cogen todo lo que haya en sus
carpetas: una toma o una pista quitada seguía sonando en quien actualizaba (el «eh» de la ametralladora, foro). El juego
compilado borra al arrancar las rutas de esta lista (juego/nucleo/retirados.py), y solo esas.

Uso:
	python herramientas/retirados.py            lee los ZIP de dist/ y la versión nueva (dist/FrenteSonoro-<VERSION>.zip)
	python herramientas/retirados.py --comprobar   solo dice si falta apuntar algo (lo usa compilar.py)

Las versiones viejas se leen de los ZIP publicados que haya en dist/. Lo que ya está apuntado se conserva aunque no haya
ZIP de su versión, y una ruta que vuelva a existir en la versión nueva se quita de la lista.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from juego import VERSION  # noqa: E402
from juego.servicios.actualizador import DATA_ACTUALIZABLE, clave_version  # noqa: E402

DIST = RAIZ / "dist"
LISTA = RAIZ / "data" / "datos" / "retirados.json"


PREFIJO_RAIZ = "raiz:"     # 1.4.10: lo que está fuera de data (el programa y sus bibliotecas) va con este prefijo


def _clave(partes: list[str]) -> str | None:
	"""La clave de la lista para una ruta desde la carpeta del juego: dentro de data, la ruta desde data (como en la
	1.4.9); fuera, «raiz:» y la ruta desde la carpeta del juego. None si no es del juego (lo del jugador)."""
	from juego.servicios.recursos import en_alcance
	rel = "/".join(partes)
	if not en_alcance(rel):
		return None
	if partes[0] == "data":
		return "/".join(partes[1:]) if partes[1] in DATA_ACTUALIZABLE else None
	return PREFIJO_RAIZ + rel


def recursos_del_zip(ruta: Path) -> set[str]:
	"""Las claves de todos los archivos del juego de un ZIP publicado (sin lo del jugador)."""
	out = set()
	with zipfile.ZipFile(ruta) as z:
		for n in z.namelist():
			partes = n.rstrip("/").split("/")[1:]                 # sin la carpeta raíz «FrenteSonoro/»
			if n.endswith("/") or not partes:
				continue
			if (c := _clave(partes)) is not None:
				out.add(c)
	return out


def recursos_de_carpeta(data: Path) -> set[str]:
	"""Lo mismo, de una compilación (dist/FrenteSonoro/data: se mira toda dist/FrenteSonoro)."""
	raiz = data.parent
	return {c for p in raiz.rglob("*") if p.is_file() and (c := _clave(list(p.relative_to(raiz).parts))) is not None}


def comprobar(nueva: set[str]) -> list[str]:
	"""Los problemas de la lista frente a una versión nueva: retirados sin apuntar y apuntados que la versión trae
	(el juego los borraría)."""
	zips = [z for z in DIST.glob("FrenteSonoro-*.zip") if _version(z) != VERSION]
	previa = leer_lista()
	problemas = [f"sin apuntar: {r}" for r in sorted(set(calcular(nueva, zips, previa)) - set(previa))]
	problemas += [f"apuntado pero la versión lo trae: {r}" for r in sorted(set(previa) & nueva)]
	return problemas


def _version(ruta: Path) -> str | None:
	m = re.fullmatch(r"FrenteSonoro-(\d+\.\d+\.\d+)\.zip", ruta.name)
	return m.group(1) if m else None


def calcular(nueva: set[str], zips: list[Path], previa: dict[str, str]) -> dict[str, str]:
	"""{ruta: la primera versión que ya no la traía}: lo apuntado antes más lo que traían los ZIP viejos."""
	retirados = {r: v for r, v in previa.items() if r not in nueva}
	ordenados = sorted(((v, z) for z in zips if (v := _version(z)) and clave_version(v) < clave_version(VERSION)), key=lambda x: clave_version(x[0]))
	ultima: dict[str, int] = {}                                 # el último ZIP que todavía la traía
	for i, (_v, z) in enumerate(ordenados):
		for r in recursos_del_zip(z) - nueva:
			ultima[r] = i
	for r, i in ultima.items():
		if r not in previa:
			retirados[r] = ordenados[i + 1][0] if i + 1 < len(ordenados) else VERSION
	return dict(sorted(retirados.items()))


def leer_lista() -> dict[str, str]:
	if not LISTA.exists():
		return {}
	return {r["ruta"]: r["version"] for r in json.loads(LISTA.read_text(encoding="utf-8"))["retirados"]}


def main() -> int:
	nueva_zip = DIST / f"FrenteSonoro-{VERSION}.zip"
	if nueva_zip.exists():
		nueva = recursos_del_zip(nueva_zip)
	elif (DIST / "FrenteSonoro" / "data").is_dir():
		nueva = recursos_de_carpeta(DIST / "FrenteSonoro" / "data")
	else:
		print("No hay versión compilada en dist: compila primero.")
		return 1
	zips = [z for z in DIST.glob("FrenteSonoro-*.zip") if z != nueva_zip]
	previa = leer_lista()
	calculada = calcular(nueva, zips, previa)
	if "--comprobar" in sys.argv:
		problemas = comprobar(nueva)
		for pr in problemas[:20]:
			print(" ", pr)
		print(f"Retirados al día: {len(previa)}" if not problemas else f"{len(problemas)} problemas: python herramientas/retirados.py")
		return 1 if problemas else 0
	LISTA.write_text(json.dumps({"_info": "Recursos que una versión retiró: el juego compilado los borra al arrancar (juego/nucleo/retirados.py). "
										   "Lo genera herramientas/retirados.py.",
								 "retirados": [{"ruta": r, "version": v} for r, v in calculada.items()]}, ensure_ascii=False, indent=1) + "\n",
					 encoding="utf-8")
	print(f"{len(calculada)} recursos retirados apuntados en {LISTA.relative_to(RAIZ)}")
	return 0


if __name__ == "__main__":
	sys.exit(main())
