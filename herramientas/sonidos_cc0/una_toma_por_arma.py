r"""Cada arma suena siempre igual: deja en sus variantes solo las tomas de la misma grabación que la principal.

Las variantes (clave__2.ogg, clave__3.ogg...) dan naturalidad cuando son tiros distintos de la MISMA arma grabada a la
vez. Si vienen de grabaciones distintas (otra pistola, otra sala, otra distancia), cada disparo parece de un arma
diferente. Esta herramienta, para las claves de armas (disparos, cañones, recargas, cerrojo...), aparta a
descartados/ las variantes que no salen de la misma grabación que el archivo principal, renumera las que quedan y
quita sus apartados de CREDITOS.md. Explosiones, impactos, pasos y voces no se tocan: ahí la variedad es natural.

Ejecutar después de build.py, docs.py y componer*.py (si se reconstruye un pack, se vuelve a ejecutar):
	PY una_toma_por_arma.py            hace los cambios
	PY una_toma_por_arma.py --ver      solo dice qué haría
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = AQUI.parent.parent / "data"
DESCARTADOS = AQUI / "descartados"

PREFIJOS = ("disparo_", "ac_disparo_", "ac_canon_", "canon_", "canones_", "cohetes_", "recarga_", "lanzallamas")
SUELTAS = {"cerrojo", "garand_ping", "carga_colocar", "carga_tic", "motor_arranque"}
NO = {"disparo_lejano"}                      # el tiroteo lejano es de muchas armas: la variedad está bien

SECCION = re.compile(r"^## (?P<f>\S+?)\.ogg\n(?P<cuerpo>.*?)(?=^## |\Z)", re.M | re.S)


def es_arma(clave: str) -> bool:
	return clave not in NO and (clave in SUELTAS or clave.startswith(PREFIJOS))


def partir(nombre: str) -> tuple[str, int]:
	m = re.fullmatch(r"(.+?)__(\d+)", nombre)
	return (m.group(1), int(m.group(2))) if m else (nombre, 1)


def original(cuerpo: str) -> str:
	m = re.search(r"^- Original: (.*)$", cuerpo, re.M)
	p = re.search(r"^- Página: (.*)$", cuerpo, re.M)
	return (p.group(1).strip() if p else "") or (m.group(1).strip() if m else "")


def tratar(carpeta: Path, ver: bool) -> int:
	creditos = carpeta / "CREDITOS.md"
	if not creditos.exists():
		return 0
	txt = creditos.read_text(encoding="utf-8")
	secciones = {m.group("f"): m for m in SECCION.finditer(txt)}
	grupos: dict[str, list[tuple[int, str]]] = {}
	for f in secciones:
		c, n = partir(f)
		grupos.setdefault(c, []).append((n, f))
	cambios = 0
	renombrar: dict[str, str] = {}
	quitar: set[str] = set()
	for clave, lista in grupos.items():
		if not es_arma(clave) or len(lista) < 2:
			continue
		lista.sort()
		if lista[0][0] != 1:
			continue                             # sin archivo principal acreditado: no se adivina
		base = original(secciones[lista[0][1]].group("cuerpo"))
		quedan = [f for n, f in lista if original(secciones[f].group("cuerpo")) == base]
		fuera = [f for n, f in lista if f not in quedan]
		if not fuera:
			continue
		cambios += len(fuera)
		print(f"  {carpeta.relative_to(DATA)}: {clave}: quedan {len(quedan)}, se apartan {len(fuera)}")
		quitar.update(fuera)
		for i, f in enumerate(quedan, 1):
			nuevo = clave if i == 1 else f"{clave}__{i}"
			if nuevo != f:
				renombrar[f] = nuevo
	if ver or not cambios:
		return cambios
	destino = DESCARTADOS / carpeta.relative_to(DATA)
	destino.mkdir(parents=True, exist_ok=True)
	for f in quitar:
		p = carpeta / f"{f}.ogg"
		if p.exists():
			shutil.move(str(p), str(destino / f"{f}.ogg"))
	temporales = {}
	for viejo, nuevo in renombrar.items():               # en dos pasos: __4 puede pasar a ser __2 mientras __2 se va
		t = carpeta / f"{viejo}.ogg.tmp"
		(carpeta / f"{viejo}.ogg").rename(t)
		temporales[t] = carpeta / f"{nuevo}.ogg"
	for t, final in temporales.items():
		t.rename(final)

	def sustituir(m):
		f = m.group("f")
		if f in quitar:
			(destino / "CREDITOS_apartados.md").open("a", encoding="utf-8").write(m.group(0))
			return ""
		if f in renombrar:
			return m.group(0).replace(f"## {f}.ogg", f"## {renombrar[f]}.ogg", 1)
		return m.group(0)

	creditos.write_text(SECCION.sub(sustituir, txt), encoding="utf-8")
	return cambios


def main() -> int:
	ver = "--ver" in sys.argv
	carpetas = sorted(p.parent for p in DATA.glob("sonidos/packs/*/CREDITOS.md")) + sorted(p.parent for p in DATA.glob("mods/*/packs/*/CREDITOS.md"))
	total = sum(tratar(c, ver) for c in carpetas)
	print(("Se apartarían" if ver else "Apartadas") + f" {total} variantes de otras grabaciones.")
	return 0


if __name__ == "__main__":
	sys.exit(main())
