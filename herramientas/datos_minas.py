r"""Minas antipersona de la Segunda Guerra Mundial para el ingeniero (1.4.8, foro: «estaría bueno que hubiera minas de
diferentes tipos: antipersona, antitanque, Claymore...»).

Uso: .venv\Scripts\python.exe herramientas\datos_minas.py

Añade o pone al día, sin tocar nada más:
- en data/datos/armas.json, la mina antipersona genérica («mina_ap») y las de cada ejército: la mina S alemana (la
  «Bouncing Betty» de los aliados), la M2 estadounidense y la POMZ-2 soviética;
- en data/datos/naciones.json, la familia «mina_ap» de cada ejército de la Segunda Guerra Mundial que tuvo una propia
  (los demás usan la genérica);
- en data/datos/clases.json, la mina antipersona en el equipo del ingeniero, detrás de la antitanque.

Funcionan con la lógica de minas antipersona que ya tenía el juego (armas_sim._mina_antipersona): saltan cuando un
enemigo a pie pasa a menos de «activacion» metros y estallan con metralla en su radio. Los vehículos no las activan.
Se puede ejecutar las veces que haga falta: lo que ya está igual no cambia. Va después de datos_segunda_guerra.py,
datos_polonia.py y datos_china.py, que reescriben naciones.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "datos"

GENERICA = {
	"nombre": "Mina antipersona", "arquetipo": "mina", "modo": "colocar", "daño": 120, "radio": 7, "cadencia": 1, "cargador": 1,
	"reserva": 2, "recarga": 1.2, "daño_vehiculo": 0, "blindaje_1": 0.0, "blindaje_2": 0.0, "antipersona": True, "activacion": 1.3,
	"sonido": "mina_colocar", "sonido_explosion": "explosion_mina",
	"descripcion": "Mina enterrada que salta cuando un enemigo a pie la pisa o tropieza con su cable: la metralla alcanza unos "
				   "siete metros. No la activan los vehículos.",
}

# (id, nación, nombre, descripción, cambios)
VARIANTES = [
	("mina_s_35", "alemania", "Mina S 35 («Bouncing Betty»)",
	 "La mina saltadora alemana: al pisarla suena un chasquido, salta a la altura de la cintura y estalla con trescientas "
	 "cincuenta bolas de acero. Los aliados la llamaban «Bouncing Betty».", {"daño": 140, "radio": 9}),
	("mina_s_35_39", "alemania_1939", "Mina S 35",
	 "La mina saltadora alemana, en servicio desde 1935: salta a la altura de la cintura antes de estallar.", {"daño": 140, "radio": 9}),
	("mina_m2_ap", "eeuu", "Mina saltadora M2",
	 "La mina antipersona saltadora estadounidense, copia de la mina S alemana: lanza al aire una granada de mortero de 60 "
	 "milímetros que estalla a poca altura.", {"daño": 130, "radio": 8}),
	("mina_pomz_2", "urss", "Mina de estaca POMZ-2",
	 "La mina soviética de fragmentación: un cuerpo de hierro fundido sobre una estaca, con un cable trampa a ras de suelo. "
	 "Barata y abundante.", {"daño": 110, "radio": 6, "activacion": 1.6}),
	("mina_pomz_2_pl", "polonia_este", "Mina de estaca POMZ-2",
	 "La mina soviética de fragmentación del 1.er Ejército Polaco: hierro fundido sobre una estaca y un cable trampa.",
	 {"daño": 110, "radio": 6, "activacion": 1.6}),
]

# Ejércitos que comparten la de otro (el mismo arsenal).
COPIAS = {"usmc": "mina_m2_ap", "china_x": "mina_m2_ap"}


def _escribir(ruta: Path, datos: dict) -> bool:
	crudo = ruta.read_bytes()
	crlf = b"\r\n" in crudo
	texto = json.dumps(datos, ensure_ascii=False, indent=1)
	if crlf:
		texto = texto.replace("\n", "\r\n")
	nuevo = texto.encode("utf-8")
	if crudo.endswith(b"\n") and not nuevo.endswith(b"\n"):
		nuevo += b"\r\n" if crlf else b"\n"
	if nuevo == crudo:
		return False
	ruta.write_bytes(nuevo)
	return True


def main() -> int:
	armas = json.loads((DATOS / "armas.json").read_text(encoding="utf-8"))
	naciones = json.loads((DATOS / "naciones.json").read_text(encoding="utf-8"))
	clases = json.loads((DATOS / "clases.json").read_text(encoding="utf-8"))

	armas["mina_ap"] = {**armas.get("mina_ap", {}), **GENERICA}
	for ident, nacion, nombre, desc, cambios in VARIANTES:
		d = dict(GENERICA)
		d.update(cambios)
		d.update({"nombre": nombre, "descripcion": desc, "base": "mina_ap", "nacion": nacion})
		armas[ident] = d

	propias = {nacion: ident for ident, nacion, *_ in VARIANTES}
	propias.update(COPIAS)
	for n, info in naciones.items():
		if n.startswith("_") or not isinstance(info, dict) or info.get("era", "segunda_guerra") != "segunda_guerra":
			continue
		lista = [propias[n]] if n in propias else ["mina_ap"]
		info.setdefault("armas", {})["mina_ap"] = lista

	ing = clases.get("ingeniero", {})
	lista = ing.get("armas", [])
	if "mina_ap" not in lista:
		lista.insert(lista.index("mina") + 1 if "mina" in lista else len(lista), "mina_ap")

	cambiados = [r for r, d in (("armas.json", armas), ("naciones.json", naciones), ("clases.json", clases)) if _escribir(DATOS / r, d)]
	print("Minas antipersona: 1 genérica y", len(VARIANTES), "de ejército.", "Archivos cambiados:", ", ".join(cambiados) or "ninguno")
	return 0


if __name__ == "__main__":
	sys.exit(main())
