r"""La moto con sidecar alemana y las ametralladoras antiaéreas (1.4.11, foro, Def-Leppard).

Uso: .venv\Scripts\python.exe herramientas\datos_1411_vehiculos.py

Qué añade:
- «bmw_r75»: la BMW R75 con sidecar de la Wehrmacht, con una MG 34 en el sidecar. Se fabricó desde 1941 y la usaron las
  unidades de reconocimiento y los motoristas de enlace en todos los frentes. Tres plazas: el conductor, el ametrallador
  del sidecar y el que va detrás. Es el papel «moto» del ejército alemán; no sale en las batallas de antes de 1941.
- «m45_quadmount»: el montaje cuádruple M45 «Maxson» de Estados Unidos, cuatro ametralladoras Browning M2 del calibre
  50 en una torreta eléctrica, desde 1943. Le llamaban «la picadora de carne».
- «flak_mg42»: la MG 42 sobre el trípode antiaéreo (Fliegerdreibein) con el tambor de 50, desde mediados de 1942.
  Las dos son el papel «antiaereo_ligero» de su ejército y salen en la base, junto al antiaéreo pesado.

Los vehículos llevan «desde» (AAAA-MM-DD): en las batallas con fecha anterior no se ponen.

Como las otras herramientas de datos, toca solo sus propias entradas de data/datos/armas.json, vehiculos.json,
naciones.json y data/sonidos/catalogo.json (el resto se copia tal cual) y es idempotente. datos_segunda_guerra.py
reescribe naciones.json: después hay que ejecutar datos_polonia.py, datos_china.py, datos_usmc_vietnam.py, esta y
datos_apellidos.py.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
from datos_china import _empalmar_objeto, _escribir, _leer, _miembros  # noqa: E402

DATOS = RAIZ / "data" / "datos"
CATALOGO = RAIZ / "data" / "sonidos" / "catalogo.json"


def _poner(ruta: Path, nuevos: dict, retoques: dict | None = None) -> bool:
	t, crlf = _leer(ruta)
	raiz = t.index("{")
	for clave, cambios in (retoques or {}).items():
		miembros, _ = _miembros(t, raiz)
		ini = next(m[2] for m in miembros if m[0] == clave)
		t = _empalmar_objeto(t, ini, cambios, en_linea=True)
	if nuevos:
		t = _empalmar_objeto(t, raiz, nuevos)
	return _escribir(ruta, t, crlf)


def armas(a: dict) -> dict:
	m45 = copy.deepcopy(a["m2_browning_50"])
	m45.update({"nombre": "Cuatro ametralladoras Browning M2 del montaje M45", "arquetipo": "antiaereo", "cadencia": 32, "cargador": 200,
				"reserva": 1600, "recarga": 7.0, "alcance": 450, "dispersion": 2.2, "daño_vehiculo": 16, "base": "ametralladora_vehiculo",
				"descripcion": "Cuatro M2 del calibre 50 que disparan a la vez desde la torreta M45: una cortina de balas contra los aviones "
							   "que vuelan bajo, y temible también contra la infantería.",
				"nacion": "eeuu", "_info": "1.4.11: el arma del montaje cuádruple M45 (m45_quadmount)."})
	mg42 = copy.deepcopy(a["mg42_apoyo"])
	for k in ("emplazada",):
		mg42.pop(k, None)
	mg42.update({"nombre": "MG 42 antiaérea", "arquetipo": "antiaereo", "cargador": 50, "reserva": 600, "recarga": 3.0, "alcance": 350,
				 "dispersion": 2.4, "daño_vehiculo": 7, "base": "ametralladora_vehiculo",
				 "descripcion": "La MG 42 sobre el trípode antiaéreo, con el tambor de cincuenta cartuchos: muy rápida pero ligera; contra un avión "
								"hay que acertarle mucho.",
				 "nacion": "alemania", "_info": "1.4.11: el arma de la MG 42 antiaérea (flak_mg42)."})
	return {"m45_cuadruple": m45, "mg42_antiaerea": mg42}


def vehiculos(v: dict) -> dict:
	r75 = copy.deepcopy(v["kubelwagen"])
	r75.update({"nombre": "Moto BMW R75 con sidecar", "masa": 420, "vida": 160, "velocidad_max": 25, "marcha_atras": 4, "aceleracion": 7,
				"giro": 80, "radio": 1.5, "alto": 1.3, "motor": "motor_moto", "pendiente_max": 34, "desde": "1941-01-01",
				"descripcion": "La moto con sidecar de la Wehrmacht, con tracción también en la rueda del sidecar y una MG 34 delante del que va "
							   "sentado en él: reconocimiento, enlace y patrullas en todos los frentes desde 1941.",
				"asientos": [{"nombre": "conductor", "armas": []},
							 {"nombre": "ametrallador del sidecar", "armas": ["mg34_montada"], "torreta": True},
							 {"nombre": "detrás del conductor", "armas": [], "propias": True}],
				"_info": "1.4.11: el papel «moto» del ejército alemán (foro, Def-Leppard)."})
	m45 = copy.deepcopy(v["flak_38"])
	m45.update({"nombre": "Montaje cuádruple M45", "vida": 380, "radio": 1.8, "alto": 2.0, "nacion": "eeuu", "desde": "1943-01-01",
				"descripcion": "Cuatro ametralladoras del calibre 50 en una torreta eléctrica, la «picadora de carne»: antiaéreo ligero de las "
							   "bases estadounidenses desde 1943.",
				"asientos": [{"nombre": "artillero", "armas": ["m45_cuadruple"], "torreta": True}],
				"_info": "1.4.11: el papel «antiaereo_ligero» de Estados Unidos (foro, Def-Leppard)."})
	mg42 = copy.deepcopy(v["flak_38"])
	mg42.update({"nombre": "MG 42 sobre trípode antiaéreo", "vida": 220, "radio": 1.2, "alto": 1.8, "blindaje": 0, "nacion": "alemania",
				 "desde": "1942-06-01",
				 "descripcion": "La MG 42 en su trípode antiaéreo, con el tambor de cincuenta: defensa ligera contra los aviones que bajan a "
								"ametrallar.",
				 "asientos": [{"nombre": "ametrallador", "armas": ["mg42_antiaerea"], "torreta": True}],
				 "_info": "1.4.11: el papel «antiaereo_ligero» de Alemania (foro, Def-Leppard)."})
	return {"bmw_r75": r75, "m45_quadmount": m45, "flak_mg42": mg42}


ROLES = {"alemania": {"moto": "bmw_r75", "antiaereo_ligero": "flak_mg42"}, "eeuu": {"antiaereo_ligero": "m45_quadmount"}}


def naciones(n: dict) -> dict:
	return {k: {"vehiculos": {**n[k].get("vehiculos", {}), **roles}} for k, roles in ROLES.items() if k in n}


SONIDOS = [{"clave": "motor_moto", "categoria": "vehiculos", "grupo": "Vehículos", "bucle": True,
			"descripcion": "La moto BMW R75 con sidecar (1.4.11): el traqueteo del motor bóxer de dos cilindros.",
			"receta": "motor boxer de moto, dos cilindros, traqueteo rápido", "params": {"duracion": 3.0, "lufs": -19.0},
			"variantes": 1, "respaldo": "motor_kubelwagen"}]


def catalogo() -> bool:
	t, crlf = _leer(CATALOGO)
	cat = json.loads(t)
	if all(any(e.get("clave") == s["clave"] for e in cat["sonidos"]) for s in SONIDOS):
		return False
	# Se añaden como texto al final de la lista, sin reformatear el catálogo.
	fin = t.rindex("]")
	previo = t[:fin].rstrip()
	nuevos = ",\n".join("  " + json.dumps(s, ensure_ascii=False, indent=1).replace("\n", "\n  ") for s in SONIDOS
						if not any(e.get("clave") == s["clave"] for e in cat["sonidos"]))
	t = previo + ",\n" + nuevos + "\n " + t[fin:]
	json.loads(t)
	return _escribir(CATALOGO, t, crlf)


def main() -> int:
	a = json.loads((DATOS / "armas.json").read_text(encoding="utf-8"))
	v = json.loads((DATOS / "vehiculos.json").read_text(encoding="utf-8"))
	n = json.loads((DATOS / "naciones.json").read_text(encoding="utf-8"))
	cambios = [r for r, hecho in (("armas.json", _poner(DATOS / "armas.json", armas(a))),
								  ("vehiculos.json", _poner(DATOS / "vehiculos.json", vehiculos(v))),
								  ("naciones.json", _poner(DATOS / "naciones.json", {}, naciones(n))),
								  ("catalogo.json", catalogo())) if hecho]
	print("Cambiados: " + (", ".join(cambios) if cambios else "nada (ya estaba al día)"))
	return 0


if __name__ == "__main__":
	sys.exit(main())
