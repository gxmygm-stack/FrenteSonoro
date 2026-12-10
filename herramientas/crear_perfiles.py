r"""Crea data/datos/perfiles.json a partir de la propuesta de adjuntos/investigacion_configuracion_usuarios.md.

Uso: .venv\Scripts\python.exe herramientas\crear_perfiles.py

Lee los bloques JSON de los perfiles y complementos del informe y deja solo las opciones que el juego ya conoce
(juego/nucleo/config.py, POR_DEFECTO); las demás se listan al final para implementarlas más adelante. Después de
crearlo, perfiles.json se puede editar a mano o con el editor.
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from juego.nucleo.config import POR_DEFECTO  # noqa: E402


def existe(k):
	x = POR_DEFECTO
	for p in k.split("."):
		if not isinstance(x, dict) or p not in x:
			return False
		x = x[p]
	return True


def main():
	t = (RAIZ / "adjuntos" / "investigacion_configuracion_usuarios.md").read_text(encoding="utf-8")
	perfiles, comps, fuera = [], [], set()

	def limpia(v):
		out = {}
		for k, val in v.items():
			(out.__setitem__(k, val) if existe(k) else fuera.add(k))
		return out
	for b in re.findall(r"```json\n(.*?)```", t, re.S):
		try:
			d = json.loads(b)
		except ValueError:
			continue
		if isinstance(d, dict) and "id" in d and "valores" in d:
			perfiles.append({**{k: d[k] for k in ("id", "orden", "nombre", "descripcion") if k in d}, "valores": limpia(d["valores"])})
		elif isinstance(d, dict) and "complementos" in d:
			for c in d["complementos"]:
				comps.append({"id": c["id"], "nombre": c["nombre"], "descripcion": c.get("descripcion", ""), "valores": limpia(c["valores"])})
	res = {"_info": "Perfiles de jugador: opciones pensadas para un tipo de persona. Se eligen en la primera ejecución y en Opciones, "
					"Perfil de jugador. «valores» usa las claves de las opciones («seccion.clave»); las que el juego no conoce se ignoran. "
					"Los complementos se suman al perfil. Diseño: adjuntos/investigacion_configuracion_usuarios.md.",
		   "version": 1, "perfiles": sorted(perfiles, key=lambda p: p.get("orden", 99)), "complementos": comps}
	(RAIZ / "data" / "datos" / "perfiles.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
	print(f"{len(perfiles)} perfiles y {len(comps)} complementos. Opciones propuestas que el juego aún no tiene: {', '.join(sorted(fuera))}")


if __name__ == "__main__":
	main()
