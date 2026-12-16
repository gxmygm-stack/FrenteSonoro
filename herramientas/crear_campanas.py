r"""Crea las campañas con historia (data/campanas) a partir del guion de herramientas/historia/campanas.json.

Uso: .venv\Scripts\python.exe herramientas\crear_campanas.py

El guion tiene los textos (nombre, etiqueta, capítulo, narraciones, briefing, personajes) en español e inglés y, por misión, el mapa,
la plantilla, la semilla y la dificultad. Los objetivos los genera el generador de misiones con esa semilla, así que
siempre salen iguales. Las campañas salen en JSON legible; la compilación las protege (.fsd).
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from juego.mundo import catalogo  # noqa: E402
from juego.simulacion import generador_misiones as gm  # noqa: E402

GUION = RAIZ / "herramientas" / "historia" / "campanas.json"
COPIAR = ("nombre", "capitulo", "narracion_inicio", "narracion_fin", "briefing")
NOMBRES_NACION = {"eeuu": "Estados Unidos", "usmc": "Cuerpo de Marines", "reino_unido": "Reino Unido", "urss": "Unión Soviética", "alemania": "Alemania",
				  "japon": "Japón", "italia": "Italia", "eeuu_vietnam": "Estados Unidos", "vietnam_sur": "Vietnam del Sur", "vietnam_norte": "Vietnam del Norte",
				  "viet_cong": "Viet Cong", "francia_indochina": "Unión Francesa", "australia_vietnam": "Australia y Nueva Zelanda",
				  "polonia_1939": "Polonia", "polonia_oeste": "Polonia", "polonia_este": "Polonia", "alemania_1939": "Alemania",
				  "china": "China", "china_x": "China", "japon_1937": "Japón"}



def construir(c: dict) -> dict:
	salida = {"formato": 1, **{k: v for k, v in c.items() if k != "misiones"}, "misiones": []}
	for i, m in enumerate(c["misiones"]):
		f = catalogo.ficha(m["mapa"])
		if f is None:
			raise SystemExit(f"{c['id']}: el mapa {m['mapa']} no existe")
		if m.get("naciones"):
			# Cambiar el ejército de un bando solo en esta misión (por ejemplo, Vietnam del Sur en vez de Estados Unidos).
			f = json.loads(json.dumps(f))
			for eq, n in m["naciones"].items():
				from juego.simulacion import datos as _datos
				f["equipos"][eq] = {"nombre": NOMBRES_NACION.get(n) or _datos.nacion(n).get("nombre", n), "nacion": n}
		# 1.4.8: escuadras de otro ejército en un equipo (polacos con los británicos en Tobruk), solo en las misiones cuyo
		# guion lo dice con «aliados»: {"B": [{"nacion": "polonia_oeste", "proporcion": 0.3}]}. Las demás no las heredan
		# del mapa, porque un mapa abarca meses y los aliados no estaban siempre (Tobruk en abril de 1941, sin polacos).
		f = json.loads(json.dumps(f))
		for eq, info in f.get("equipos", {}).items():
			info.pop("aliados", None)
			if (m.get("aliados") or {}).get(eq):
				info["aliados"] = m["aliados"][eq]
			# Vehículos de un equipo solo en esta misión: {"A": {"tanque": ""}} quita el carro (los Panther capturados
			# en Varsovia no existen hasta el 2 de agosto); {"A": {"tanque": "id"}} lo cambia.
			if (m.get("vehiculos") or {}).get(eq):
				info["vehiculos"] = {**(info.get("vehiculos") or {}), **m["vehiculos"][eq]}
		# 1.4.8: aviones de más en la pista de cada equipo solo en esta misión (misiones de cazas): {"B": {"caza": 4}, "A": {...}}.
		if m.get("escuadrillas"):
			f["escuadrillas"] = m["escuadrillas"]
		f = {k: v for k, v in f.items() if not k.startswith("_")}
		nombre_es = m["nombre"]["es"] if isinstance(m["nombre"], dict) else m["nombre"]
		ficha = gm.generar(f, m["plantilla"], m.get("equipo", "A"), m.get("dificultad", "normal"), int(m["semilla"]), int(m.get("bots", 10)), 150,
						   nombre_es)
		ficha["id"] = f"{c['id']}_{i + 1}"
		for clave in ("hora", "clima"):
			if m.get(clave):
				ficha[clave] = m[clave]
		for clave in COPIAR:
			if m.get(clave):
				ficha[clave] = m[clave]
		# Nombres propios de los objetivos (por ejemplo «Las bombas del dique Normandie»), en el orden de los objetivos.
		for o, n in zip(ficha.get("objetivos", []), m.get("nombres_objetivos") or []):
			if n:
				o["nombre_objetivo"] = n
		# 1.4.11 (GitHub, issue 18): misión de soldado raso. «soldado_raso»: {"jefe": "nombre del bot que manda"}; y por
		# objetivo, en «ordenes_jefe», lo que dice el jefe al empezarlo ({"es", "en", "zh"} y «seguir»: true/false para que
		# la baliza vaya al jefe o al objetivo; si no se dice, se le sigue en los de llegar y de sigilo).
		if m.get("soldado_raso"):
			ficha["soldado_raso"] = m["soldado_raso"]
			for o, orden in zip(ficha.get("objetivos", []), m.get("ordenes_jefe") or []):
				if not orden:
					continue
				o["orden_jefe"] = {k: v for k, v in orden.items() if k != "seguir"}
				if "seguir" in orden:
					o["seguir_jefe"] = bool(orden["seguir"])
		errores = gm.validar({**ficha, "nombre": nombre_es, "briefing": ""})

		if errores:
			raise SystemExit(f"{ficha['id']}: {errores}")
		salida["misiones"].append(ficha)
	return salida


def _es_texto_por_idioma(d) -> bool:
	return isinstance(d, dict) and isinstance(d.get("es"), str) and all(isinstance(v, str) for v in d.values())


def conservar_idiomas(nuevo, viejo):
	"""Copia al resultado nuevo las traducciones que solo están en el archivo ya generado (por ejemplo el chino, que
	llega de la comunidad directamente a data/campanas y no está en el guion). Una traducción solo se conserva si el
	texto español no ha cambiado: si cambió, está vieja y el juego dirá ese texto en inglés hasta que se traduzca."""
	if _es_texto_por_idioma(nuevo) and _es_texto_por_idioma(viejo):
		if viejo.get("es") == nuevo.get("es"):
			for k, v in viejo.items():
				nuevo.setdefault(k, v)
		return nuevo
	if isinstance(nuevo, dict) and isinstance(viejo, dict):
		for k, v in nuevo.items():
			if k in viejo:
				nuevo[k] = conservar_idiomas(v, viejo[k])
	elif isinstance(nuevo, list) and isinstance(viejo, list):
		por_id = {x.get("id"): x for x in viejo if isinstance(x, dict) and x.get("id")}
		for i, v in enumerate(nuevo):
			antes = por_id.get(v.get("id")) if isinstance(v, dict) and v.get("id") else (viejo[i] if i < len(viejo) else None)
			if antes is not None:
				nuevo[i] = conservar_idiomas(v, antes)
	return nuevo


def main() -> int:
	args = sys.argv[1:]
	carpeta_guion, destino = GUION.parent, RAIZ / "data" / "campanas"
	if "--mod" in args:
		# Campañas de un mod: guion en <mod>/fuentes/campanas*.json y resultado en <mod>/campanas.
		i = args.index("--mod")
		mod = Path(args[i + 1])
		del args[i:i + 2]
		from juego.nucleo import mods as _mods
		_mods.forzar_activo(mod.name)                # aunque el mod esté desactivado, sus mapas cuentan
		carpeta_guion, destino = mod / "fuentes", mod / "campanas"
	campanas = []
	for g in sorted(carpeta_guion.glob("campanas*.json")):        # campanas.json y campanas_<algo>.json
		campanas += json.loads(g.read_text(encoding="utf-8"))["campanas"]
	destino.mkdir(parents=True, exist_ok=True)
	solo = args

	for c in campanas:
		if solo and c["id"] not in solo:
			continue

		out = construir(c)
		previo = destino / f"{c['id']}.json"
		if previo.exists():
			out = conservar_idiomas(out, json.loads(previo.read_text(encoding="utf-8")))
		(destino / f"{c['id']}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
		print(f"{c['id']}: {len(out['misiones'])} misiones: " + ", ".join(f"{m['plantilla']}" for m in out["misiones"]))
	return 0


if __name__ == "__main__":
	sys.exit(main())
