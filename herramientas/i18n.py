r"""Herramienta de traducción.

	.venv\Scripts\python.exe herramientas\i18n.py extraer --idioma en [--nombre English]
	.venv\Scripts\python.exe herramientas\i18n.py comprobar --idioma en

«extraer» recoge todos los textos traducibles y actualiza data/idiomas/<código>/textos.json: conserva lo ya traducido,
añade lo nuevo vacío y aparta lo que ya no existe en «_obsoletos». Textos traducibles:
- en el código: las llamadas tr("..."), trf("...") y es("..."), y los textos de las tablas fijas de cada módulo;
- en los datos: nombres y descripciones de armas, clases, vehículos y asientos, naciones (también ejército y
  gentilicio), perfiles de jugador y sus complementos, mapas, misiones de serie, grupos y
  descripciones de los sonidos y nombres de banderas y pueblos del generador.
«comprobar» avisa de textos sin traducir y de traducciones a las que les falta o sobra un hueco {..}.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from juego.nucleo.cifrado import leer_json  # noqa: E402

TABLAS = {"AVISOS", "RADIO", "ORDENES", "DIRECCIONES", "ELEVACIONES", "BIOMAS", "PUNTOS", "NOMBRE_OBSTACULO", "NOMBRES_BANDERAS", "NOMBRES_PUEBLOS",
		  "TIPOS_EDIFICIO", "ADJETIVOS", "NOMBRES", "CLASES_OBJETIVO", "NOMBRE_EQUIPO", "CONTEXTOS", "PLANTILLAS", "SI_NO"}
FUNCIONES = {"tr", "trf", "es", "_"}
PALABRAS = {"PUNTOS", "TIPOS_EDIFICIO", "DIRECCIONES", "ELEVACIONES", "BIOMAS"}    # tablas de palabras sueltas que sí se dicen
HUECO = re.compile(r"\{[^{}]*\}")


def _cadenas(nodo) -> list[str]:
	out = []
	for n in ast.walk(nodo):
		if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.strip() and not n.value.startswith(("_", "http")):
			out.append(n.value)
	return out


def del_codigo() -> dict[str, str]:
	textos: dict[str, str] = {}
	for carpeta in ("juego", "editor"):
		for r in sorted((RAIZ / carpeta).rglob("*.py")):
			try:
				arbol = ast.parse(r.read_text(encoding="utf-8"))
			except SyntaxError:
				continue
			rel = r.relative_to(RAIZ).as_posix()
			for n in ast.walk(arbol):
				if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCIONES and n.args:
					a = n.args[0]
					if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.strip():
						textos.setdefault(a.value, rel)
				elif isinstance(n, (ast.Assign, ast.AnnAssign)):
					objetivos = n.targets if isinstance(n, ast.Assign) else [n.target]
					if any(isinstance(t, ast.Name) and t.id in TABLAS for t in objetivos) and n.value is not None:
						for c in _cadenas(n.value):
							palabras = any(isinstance(t, ast.Name) and t.id in PALABRAS for t in objetivos)
							if palabras and "_" not in c or not re.fullmatch(r"[a-z_0-9]+", c):          # las claves internas no se traducen
								textos.setdefault(c, rel)
	return textos


def de_los_datos() -> dict[str, str]:
	textos: dict[str, str] = {}
	data = RAIZ / "data"
	for nombre in ("armas", "clases", "vehiculos"):
		d = leer_json(data / "datos" / f"{nombre}.json")
		for k, v in d.items():
			if isinstance(v, dict):
				for c in ("nombre", "descripcion"):
					if isinstance(v.get(c), str):
						textos.setdefault(v[c], f"datos/{nombre}")
				for a in v.get("asientos", []):
					textos.setdefault(a.get("nombre", ""), f"datos/{nombre}")
	ruta_naciones = data / "datos" / "naciones.json"
	naciones = leer_json(ruta_naciones) if ruta_naciones.exists() else {}
	for k, v in naciones.items():
		if isinstance(v, dict):
			for c in ("nombre", "ejercito", "gentilicio", "descripcion"):
				if isinstance(v.get(c), str):
					textos.setdefault(v[c], "datos/naciones")
	ruta_perfiles = data / "datos" / "perfiles.json"
	if ruta_perfiles.exists():
		perfiles = leer_json(ruta_perfiles)
		for lista in ("perfiles", "complementos"):
			for p in perfiles.get(lista, []):
				for c in ("nombre", "descripcion"):
					if isinstance(p.get(c), str):
						textos.setdefault(p[c], "datos/perfiles")
	for r in sorted((data / "mapas").glob("*.json")):
		f = leer_json(r)
		for c in ("nombre", "descripcion"):
			if f.get(c):
				textos.setdefault(f[c], f"mapas/{r.name}")
		for eq in f.get("equipos", {}).values():
			if eq.get("nombre"):
				textos.setdefault(eq["nombre"], f"mapas/{r.name}")
	for r in sorted((data / "misiones").glob("*.json")):
		f = leer_json(r)
		for c in ("nombre", "briefing"):
			if f.get(c):
				textos.setdefault(f[c], f"misiones/{r.name}")
	cat = leer_json(data / "sonidos" / "catalogo.json")
	for e in cat.get("sonidos", []):
		textos.setdefault(e.get("descripcion", ""), "sonidos/catalogo")
		if e.get("grupo"):
			textos.setdefault(e["grupo"], "sonidos/catalogo")
	textos.pop("", None)
	return textos


def extraer(idioma: str, nombre: str | None) -> None:
	carpeta = RAIZ / "data" / "idiomas" / idioma
	carpeta.mkdir(parents=True, exist_ok=True)
	ruta = carpeta / "textos.json"
	previo = {}
	if ruta.exists():
		d = leer_json(ruta)
		previo = d.get("textos", d)
		previo.update(d.get("_obsoletos", {}))
	todos = {**de_los_datos(), **del_codigo()}
	textos = {k: previo.get(k, "") for k in sorted(todos)}
	obsoletos = {k: v for k, v in previo.items() if k not in todos and v}
	salida = {"_info": "Catálogo de traducción. Clave: texto en español; valor: la traducción (vacío = sin traducir, sale en español). Conserva los huecos {..}.",
			  "textos": textos}
	if obsoletos:
		salida["_obsoletos"] = obsoletos
	ruta.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
	info = carpeta / "idioma.json"
	if not info.exists() or nombre:
		info.write_text(json.dumps({"codigo": idioma, "nombre": nombre or idioma}, ensure_ascii=False, indent=1), encoding="utf-8")
	faltan = sum(1 for v in textos.values() if not v)
	print(f"{len(textos)} textos; sin traducir: {faltan}; obsoletos apartados: {len(obsoletos)}")


def comprobar(idioma: str) -> int:
	d = leer_json(RAIZ / "data" / "idiomas" / idioma / "textos.json")
	textos = d.get("textos", d)
	errores = 0
	faltan = 0
	for k, v in textos.items():
		if not v:
			faltan += 1
			continue
		if set(HUECO.findall(k)) != set(HUECO.findall(v)):
			errores += 1
			print(f"Huecos distintos: {k!r} -> {v!r}")
	print(f"{len(textos)} textos, {faltan} sin traducir, {errores} con huecos mal.")
	return 1 if errores else 0


def main() -> int:
	p = argparse.ArgumentParser(description="Traducción de Frente Sonoro")
	sub = p.add_subparsers(dest="orden", required=True)
	e = sub.add_parser("extraer")
	e.add_argument("--idioma", required=True)
	e.add_argument("--nombre")
	c = sub.add_parser("comprobar")
	c.add_argument("--idioma", required=True)
	a = p.parse_args()
	if a.orden == "extraer":
		extraer(a.idioma, a.nombre)
		return 0
	return comprobar(a.idioma)


if __name__ == "__main__":
	sys.exit(main())
