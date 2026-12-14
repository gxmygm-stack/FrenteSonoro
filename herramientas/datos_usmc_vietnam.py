r"""El Cuerpo de Marines en Vietnam y el cargador de 30 de las fuerzas especiales (1.4.11).

Uso: .venv\Scripts\python.exe herramientas\datos_usmc_vietnam.py

Qué añade (investigación en adjuntos/investigacion_vietnam_1411.md, con las historias oficiales de la USMC History Division):
- El ejército «usmc_vietnam» (Cuerpo de Marines, 1965-1971): copia del de Estados Unidos en Vietnam con lo propio de los
  marines. Su fusil es «m16a1_usmc», que antes del 1 de abril de 1967 se convierte en el M14 («variantes_antes_de»):
  los marines recibieron el M16 en la primavera de 1967 (Starlite y Hastings se lucharon con el M14). Su tirador lleva
  el M40. Sus vehículos: el tractor anfibio LVTP-5 como transporte blindado, el helicóptero de dos rotores CH-46 Sea
  Knight, el UH-1E artillado y el avión de ataque A-4 Skyhawk. No tiene el carro Sheridan, que era del Ejército.
- La carabina XM177 de la clase comando lleva el cargador de 30 en las batallas desde 1970 («xm177_30»). El cargador
  de 30 existió desde finales de 1967-1969, pero en Vietnam lo usaron casi solo las fuerzas especiales (SOG, SEAL) y
  no sustituyó al de 20 hasta mediados de los setenta: el M16 del fusilero sigue con 20 en toda la guerra.

Como las otras herramientas de datos, toca solo sus propias entradas de data/datos/armas.json, vehiculos.json y
naciones.json (el resto se copia tal cual) y es idempotente. datos_segunda_guerra.py reescribe naciones.json: después
hay que ejecutar datos_polonia.py, datos_china.py, esta y datos_apellidos.py.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
from datos_apellidos import EEUU  # noqa: E402
from datos_china import _empalmar_objeto, _escribir, _leer, _miembros  # noqa: E402

DATOS = RAIZ / "data" / "datos"


def _objeto(t: str) -> dict:
	return json.loads(t)


def _poner(ruta: Path, nuevos: dict, retoques: dict | None = None) -> bool:
	"""Añade o sustituye entradas de primer nivel y, en «retoques», cambia claves sueltas de entradas ajenas."""
	t, crlf = _leer(ruta)
	raiz = t.index("{")
	for clave, cambios in (retoques or {}).items():
		miembros, _ = _miembros(t, raiz)
		ini = next(m[2] for m in miembros if m[0] == clave)
		t = _empalmar_objeto(t, ini, cambios, en_linea=True)
	t = _empalmar_objeto(t, raiz, nuevos)
	# Los apellidos van en una línea, como los deja datos_apellidos.py: así las dos herramientas no se pisan el formato.
	for clave, valor in nuevos.items():
		if isinstance(valor, dict) and "nombres_bot" in valor:
			miembros, _ = _miembros(t, raiz)
			ini = next(m[2] for m in miembros if m[0] == clave)
			t = _empalmar_objeto(t, ini, {"nombres_bot": valor["nombres_bot"]}, en_linea=True)
	return _escribir(ruta, t, crlf)


def armas(a: dict) -> tuple[dict, dict]:
	xm = copy.deepcopy(a["xm177"])
	xm.pop("variantes_por_fecha", None)
	xm.update({"nombre": "Carabina XM177 con cargador de 30", "cargador": 30, "reserva": 210,
			   "descripcion": "La carabina de las fuerzas especiales con el cargador de 30 cartuchos, que en Vietnam llevaron casi solo los equipos "
							  "SOG y SEAL desde 1969-1970.",
			   "_info": "1.4.11: variante por fecha de la XM177 (la usa la clase comando en las batallas desde 1970)."})
	m16 = copy.deepcopy(a["m16a1"])
	m16.update({"nacion": "usmc_vietnam",
				"descripcion": "El M16A1 de los marines, con cargador de veinte (en combate se cargaban dieciocho). Lo recibieron en la primavera de "
							   "1967; antes llevaban el M14.",
				"variantes_antes_de": {"1967-04-01": "m14"},
				"_info": "1.4.11: el fusil del ejército usmc_vietnam; antes del 1 de abril de 1967 se convierte en el M14."})
	return {"xm177_30": xm, "m16a1_usmc": m16}, {"xm177": {"variantes_por_fecha": {"1970-01-01": "xm177_30"}}}


def vehiculos(v: dict) -> dict:
	lvt = copy.deepcopy(v["m113"])
	lvt.update({"nombre": "Tractor anfibio LVTP-5", "nacion": "usmc_vietnam", "vida": 720, "velocidad_max": 14, "masa": 37400, "alto": 2.9,
				"radio": 4.2, "motor": "motor_tanque", "giro": 34,
				"descripcion": "El «amtrac» de los marines: una mole de casi cuarenta toneladas que nada y anda, con una torreta de ametralladora y sitio "
							   "para treinta y cuatro hombres. Sus tripulantes preferían ir sentados encima, por miedo a las minas.",
				"asientos": [{"nombre": "conductor", "armas": [], "protegido": True},
							 {"nombre": "torreta de ametralladora", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True}]
				+ [{"nombre": f"pasajero {i}", "armas": [], "protegido": True} for i in range(1, 7)]})
	ch46 = copy.deepcopy(v["uh1_huey"])
	ch46.update({"nombre": "Helicóptero CH-46 Sea Knight", "nacion": "usmc_vietnam", "vida": 560, "velocidad_max": 62, "subida": 7, "aceleracion": 6,
				 "giro": 45, "radio": 8, "alto": 5, "motor": "motor_helicoptero_tandem",
				 "descripcion": "El helicóptero de dos rotores de los marines, el «Frog»: llegó a Vietnam en 1966 y llevaba hasta diecisiete hombres, "
								"con una ametralladora en cada costado.",
				 "asientos": [{"nombre": "piloto", "armas": [], "protegido": True},
							  {"nombre": "ametrallador del costado izquierdo", "armas": ["ametralladora_puerta"], "torreta": True},
							  {"nombre": "ametrallador del costado derecho", "armas": ["ametralladora_puerta"], "torreta": True}]
				 + [{"nombre": f"pasajero {i}", "armas": []} for i in range(1, 9)]})
	uh1e = copy.deepcopy(v["helicoptero_ataque_arvn"])
	uh1e.update({"nombre": "Helicóptero UH-1E artillado", "nacion": "usmc_vietnam",
				 "descripcion": "El Huey de los marines con ametralladoras y cohetes, que escoltaba a los CH-46 hasta las zonas de aterrizaje."})
	a4 = copy.deepcopy(v["a1_skyraider"])
	a4.update({"nombre": "A-4 Skyhawk", "nacion": "usmc_vietnam", "vida": 380, "velocidad_max": 190, "velocidad_min": 60, "despegue": 66,
			   "aceleracion": 18, "giro": 46, "radio": 5, "alto": 3, "motor": "motor_reaccion", "techo": 1400,
			   "descripcion": "El pequeño avión de ataque de los marines: despegaba de pistas cortas como la de Chu Lai y soltaba bombas y napalm "
							  "muy cerca de sus propias tropas."})
	return {"lvtp5": lvt, "ch46": ch46, "uh1e_artillado": uh1e, "a4_skyhawk": a4}


def nacion(n: dict) -> dict:
	m = copy.deepcopy(n["eeuu_vietnam"])
	m.update({"nombre": "Cuerpo de Marines (Vietnam)", "ejercito": "Cuerpo de Marines de los Estados Unidos en Vietnam", "gentilicio": "marines",
			  "descripcion": "Los marines del I Cuerpo, en las provincias del norte de Vietnam del Sur, de 1965 a 1971: el M14 hasta la primavera de "
							 "1967 y el M16 después; los tractores anfibios LVTP-5, los helicópteros CH-46 Sea Knight y UH-1E y los aviones A-4 "
							 "Skyhawk, con carros M48 y artillería de 105 milímetros.",
			  "nombres_bot": EEUU})
	m["armas"] = {**m.get("armas", {}), "ametralladora": ["m16a1_usmc"], "precision": ["m40", "m21"]}
	m["vehiculos"] = {**m.get("vehiculos", {}), "blindado": "lvtp5", "helicoptero": "ch46", "helicoptero_ataque": "uh1e_artillado",
					  "bombardero": "a4_skyhawk", "tanque_pesado": None, "lancha": "lvt_amtrac"}
	return {"usmc_vietnam": m}


def main() -> int:
	a = json.loads((DATOS / "armas.json").read_text(encoding="utf-8"))
	v = json.loads((DATOS / "vehiculos.json").read_text(encoding="utf-8"))
	n = json.loads((DATOS / "naciones.json").read_text(encoding="utf-8"))
	nuevas, retoques = armas(a)
	cambios = [r for r, hecho in (("armas.json", _poner(DATOS / "armas.json", nuevas, retoques)),
								  ("vehiculos.json", _poner(DATOS / "vehiculos.json", vehiculos(v))),
								  ("naciones.json", _poner(DATOS / "naciones.json", nacion(n)))) if hecho]
	print("Cambiados: " + (", ".join(cambios) if cambios else "nada (ya estaba al día)"))
	return 0


if __name__ == "__main__":
	sys.exit(main())
