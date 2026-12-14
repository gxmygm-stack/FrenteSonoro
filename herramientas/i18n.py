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
		  "TIPOS_EDIFICIO", "ADJETIVOS", "NOMBRES", "CLASES_OBJETIVO", "NOMBRE_EQUIPO", "CONTEXTOS", "PLANTILLAS", "SI_NO", "PAISAJES", "GRUPOS", "ERAS"}
FUNCIONES = {"tr", "trf", "es", "_"}
METODOS = {"fallo"}       # métodos cuyo primer texto se traduce dentro: «Ha ocurrido un error al {que}»
PALABRAS = {"PUNTOS", "TIPOS_EDIFICIO", "DIRECCIONES", "ELEVACIONES", "BIOMAS", "PAISAJES"}    # tablas de palabras sueltas que sí se dicen
HUECO = re.compile(r"\{[^{}]*\}")


def _cadenas(nodo) -> list[str]:
	out = []
	for n in ast.walk(nodo):
		if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.strip() and not n.value.startswith(("_", "http")):
			out.append(n.value)
	return out


def del_codigo() -> dict[str, str]:
	textos: dict[str, str] = {}
	# 1.4.9: también main.py, que dice la bienvenida de la primera vez y el aviso de «Completar la actualización».
	archivos = [r for carpeta in ("juego", "editor") for r in sorted((RAIZ / carpeta).rglob("*.py"))] + [RAIZ / "main.py"]
	for r in archivos:
		try:
			arbol = ast.parse(r.read_text(encoding="utf-8"))
		except SyntaxError:
			continue
		rel = r.relative_to(RAIZ).as_posix()
		for n in ast.walk(arbol):
			if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in METODOS and n.args:
				a = n.args[0]                    # app.fallo("atender el mando"): el trozo se dice traducido (1.4.7)
				if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.strip():
					textos.setdefault(a.value, rel)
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


def _textos_en(obj, campos) -> list[str]:
	"""Los valores de texto de esos campos, en cualquier nivel de unos datos (sin identificadores en minúsculas_con_guion)."""
	out = []
	if isinstance(obj, dict):
		for k, v in obj.items():
			if k in campos and isinstance(v, str) and v.strip() and not re.fullmatch(r"[a-z_0-9]+", v):
				out.append(v)
			elif isinstance(v, (dict, list)):
				out += _textos_en(v, campos)
	elif isinstance(obj, list):
		for v in obj:
			out += _textos_en(v, campos)
	return out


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
		if isinstance(f.get("nombre_volcan"), str) and f["nombre_volcan"].strip():
			textos.setdefault(f["nombre_volcan"], f"mapas/{r.name}")
		for eq in f.get("equipos", {}).values():
			if eq.get("nombre"):
				textos.setdefault(eq["nombre"], f"mapas/{r.name}")
		for c in ("nombres_banderas", "nombres_pueblos"):          # 1.4.7: los nombres de lugar se dicen traducidos
			for n in f.get(c) or []:
				if isinstance(n, str) and n.strip():
					textos.setdefault(n, f"mapas/{r.name}")
		for bb in f.get("banderas") or []:
			if isinstance(bb, dict) and isinstance(bb.get("nombre"), str):
				textos.setdefault(bb["nombre"], f"mapas/{r.name}")
		for sec in f.get("secretos") or []:                 # 1.4.7: los secretos (nombre y texto) y las zonas escritas
			for c in ("nombre", "texto"):
				if isinstance(sec, dict) and isinstance(sec.get(c), str) and sec[c].strip():
					textos.setdefault(sec[c], f"mapas/{r.name}")
		for z in f.get("zonas") or []:
			for c in ("nombre", "descripcion"):
				if isinstance(z, dict) and isinstance(z.get(c), str) and z[c].strip():
					textos.setdefault(z[c], f"mapas/{r.name}")
	# 1.4.7 (traducción de la comunidad del foro en inglés): lo que se decía en español por no recogerse.
	for r in sorted((data / "campanas").glob("*.json")) if (data / "campanas").is_dir() else []:
		c_ = leer_json(r)
		for mi in c_.get("misiones") or []:
			fm = mi.get("ficha_mapa") if isinstance(mi, dict) else None
			if not isinstance(fm, dict):
				continue
			for c in ("nombres_banderas", "nombres_pueblos"):
				for n in fm.get(c) or []:
					if isinstance(n, str) and n.strip():
						textos.setdefault(n, f"campanas/{r.name}")
			for sec in fm.get("secretos") or []:
				for c in ("nombre", "texto"):
					if isinstance(sec, dict) and isinstance(sec.get(c), str) and sec[c].strip():
						textos.setdefault(sec[c], f"campanas/{r.name}")
			for o in mi.get("objetivos") or []:
				if isinstance(o, dict):
					for c in ("zona", "extraccion"):
						if isinstance(o.get(c), str) and o[c].strip():
							textos.setdefault(o[c], f"campanas/{r.name}")
		for per in c_.get("personajes") or []:
			if isinstance(per, dict) and isinstance(per.get("nombre"), str) and per["nombre"].strip():
				textos.setdefault(per["nombre"], f"campanas/{r.name}")
	for nombre in ("comandante", "progresion", "guerra", "glosario"):
		ruta = data / "datos" / f"{nombre}.json"
		if ruta.exists():
			d = leer_json(ruta)
			for t in _textos_en(d, ("nombre", "descripcion")):
				textos.setdefault(t, f"datos/{nombre}")
			if nombre == "progresion":
				for lista in (d.get("rangos") or {}).values():
					for rango in lista if isinstance(lista, list) else []:
						if isinstance(rango, str) and rango.strip():
							textos.setdefault(rango, "datos/progresion")
				for lista in (d.get("variantes") or {}).values():
					for v in lista if isinstance(lista, list) else []:
						if isinstance(v, dict) and isinstance(v.get("nombre"), str) and v["nombre"].strip():
							textos.setdefault(v["nombre"], "datos/progresion")
	for r in sorted((data / "operaciones").glob("*.json")) if (data / "operaciones").is_dir() else []:
		f = leer_json(r)                                    # 1.4.7: las operaciones no se recogían y salían en español
		fuente = f"operaciones/{r.name}"
		for c in ("nombre", "descripcion", "narracion", "final_A", "final_B"):
			if isinstance(f.get(c), str) and f[c].strip():
				textos.setdefault(f[c], fuente)
		for v in (f.get("bandos") or {}).values():
			if isinstance(v, str) and v.strip():
				textos.setdefault(v, fuente)
		for v in (f.get("refuerzos") or {}).values():
			if isinstance(v, dict) and isinstance(v.get("nombre"), str):
				textos.setdefault(v["nombre"], fuente)
		for fase in f.get("fases") or []:
			for c in ("nombre", "narracion"):
				if isinstance(fase.get(c), str) and fase[c].strip():
					textos.setdefault(fase[c], fuente)
	for r in sorted((data / "misiones").glob("*.json")):
		f = leer_json(r)
		for c in ("nombre", "briefing"):
			if f.get(c):
				textos.setdefault(f[c], f"misiones/{r.name}")
		for o in f.get("objetivos") or []:
			if isinstance(o, dict):
				for c in ("nombre_objetivo", "zona"):
					if isinstance(o.get(c), str) and o[c].strip():
						textos.setdefault(o[c], f"misiones/{r.name}")
		fm = f.get("ficha_mapa") if isinstance(f.get("ficha_mapa"), dict) else {}
		for c in ("nombre", "descripcion"):
			if isinstance(fm.get(c), str) and fm[c].strip():
				textos.setdefault(fm[c], f"misiones/{r.name}")
		if isinstance(fm.get("nombre_volcan"), str) and fm["nombre_volcan"].strip():
			textos.setdefault(fm["nombre_volcan"], f"misiones/{r.name}")
		for c in ("nombres_banderas", "nombres_pueblos"):
			for n in fm.get(c) or []:
				if isinstance(n, str) and n.strip():
					textos.setdefault(n, f"misiones/{r.name}")
		for bb in fm.get("banderas") or []:
			if isinstance(bb, dict) and isinstance(bb.get("nombre"), str):
				textos.setdefault(bb["nombre"], f"misiones/{r.name}")
		for sec in fm.get("secretos") or []:
			for c in ("nombre", "texto"):
				if isinstance(sec, dict) and isinstance(sec.get(c), str) and sec[c].strip():
					textos.setdefault(sec[c], f"misiones/{r.name}")
		for eq in (fm.get("equipos") or {}).values():
			if isinstance(eq, dict) and isinstance(eq.get("nombre"), str) and eq["nombre"].strip():
				textos.setdefault(eq["nombre"], f"misiones/{r.name}")
	for r in sorted((data / "mods").glob("*/mod.json")) if (data / "mods").is_dir() else []:   # 1.4.8: la tarjeta del mod se
		f = leer_json(r)                                                                       # lee aunque esté desactivado
		for c in ("nombre", "descripcion", "autor", "licencia"):
			if isinstance(f.get(c), str) and f[c].strip():
				textos.setdefault(f[c], f"mods/{r.parent.name}")
	for r in sorted((data / "mods").glob("*/datos/naciones.json")) if (data / "mods").is_dir() else []:   # 1.4.9: el nombre
		for n in (leer_json(r) or {}).values():                                                        # de la época
			if isinstance(n, dict) and isinstance(n.get("era_nombre"), str) and n["era_nombre"].strip():
				textos.setdefault(n["era_nombre"], f"mods/{r.parent.parent.name}")
	for r in sorted((data / "sonidos" / "packs").glob("*/pack.json")):      # 1.4.8: los packs se listan traducidos en Opciones
		f = leer_json(r)
		for c in ("nombre", "autor", "descripcion", "licencia"):
			if isinstance(f.get(c), str) and f[c].strip():
				textos.setdefault(f[c], f"sonidos/packs/{r.parent.name}")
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
	# 1.4.9 (PR 8 del chino): los textos de los mods que el juego enseña con el mod activo (nombres de guerras y
	# ejércitos que llegan por una variable, «Guerra de Corea», «Paracaidistas»...) siguen activos si ya estaban
	# traducidos aquí; antes cada «extraer» los apartaba a «_obsoletos».
	de_mods = set()
	for r in sorted((RAIZ / "data" / "mods").glob(f"*/idiomas/{idioma}/textos.json")):
		try:
			dm = leer_json(r)
		except Exception:
			continue
		de_mods.update((dm.get("textos", dm) or {}).keys())
	for k, v in previo.items():
		if k not in todos and v and k in de_mods:
			todos[k] = "mods"
	textos = {k: previo.get(k, "") for k in sorted(todos)}
	obsoletos = {k: v for k, v in previo.items() if k not in todos and v}
	info_txt = d.get("_info") if ruta.exists() and isinstance(d.get("_info"), str) else None    # cada idioma conserva el suyo
	salida = {"_info": info_txt or "Catálogo de traducción. Clave: texto en español; valor: la traducción (vacío = sin traducir, sale en español). Conserva los huecos {..}.",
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
