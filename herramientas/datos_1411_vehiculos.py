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

- «polonia_francia»: el ejército polaco en Francia y en Noruega en 1940 (GitHub, issue 4, MichalBrajer123), con el
  material francés que le dieron: fusil MAS 36, fusil ametrallador FM 24/29, ametralladora Hotchkiss 1914 (nueva,
  «hotchkiss_m1914», con su nido «nido_hotchkiss»), mortero de 60 mm, el carro Renault R35 («renault_r35», nuevo) de la
  10.ª Brigada de Caballería Blindada de Maczek y el destructor ORP Grom («orp_grom», nuevo, hundido en Narvik). Sin
  aviones propios. Investigación en adjuntos/investigacion_polonia_1411.md.

Los vehículos llevan «desde» (AAAA-MM-DD): en las batallas con fecha anterior no se ponen.

Como las otras herramientas de datos, toca solo sus propias entradas de data/datos/armas.json, vehiculos.json,
naciones.json y data/sonidos/catalogo.json (el resto se copia tal cual) y es idempotente. datos_segunda_guerra.py
reescribe naciones.json: después hay que ejecutar datos_polonia.py, datos_china.py, datos_usmc_vietnam.py, esta,
datos_1411_submarinos.py y datos_apellidos.py.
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
	hk = copy.deepcopy(a["ckm_wz30"])
	hk.update({"nombre": "Ametralladora Hotchkiss modelo 1914", "cadencia": 7.5, "cargador": 30, "reserva": 360, "recarga": 3.0,
			   "sonido": a["hotchkiss_wz25"].get("sonido", "disparo_type92"), "sonido_recarga": "recarga_cinta", "nacion": "polonia_francia",
			   "descripcion": "La ametralladora pesada francesa refrigerada por aire, con sus pletinas de treinta cartuchos y sus aletas de bronce: "
							  "la de los polacos en Francia y en Narvik en 1940.",
			   "_info": "1.4.11: la ametralladora de apoyo de polonia_francia."})
	return {"m45_cuadruple": m45, "mg42_antiaerea": mg42, "hotchkiss_m1914": hk}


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
	r35 = copy.deepcopy(v["7tp"])
	r35.update({"nombre": "Carro ligero Renault R35", "nacion": "polonia_francia", "vida": 620, "velocidad_max": 5.5, "aceleracion": 1.8, "giro": 34,
				"masa": 10600, "alto": 2.1, "radio": 3.0, "blindaje_zonas": {"frontal": 32, "lateral": 32, "trasero": 30, "techo": 12},
				"descripcion": "El carro de infantería francés: blindaje grueso para su tamaño, un cañón corto de 37 milímetros y apenas veinte kilómetros "
							   "por hora. Con él combatió la 10.ª Brigada de Caballería Blindada de Maczek en junio de 1940; en Montbard perdió tres.",
				"_info": "1.4.11: el carro de polonia_francia."})
	grom = copy.deepcopy(v["orp_blyskawica"])
	grom.update({"nombre": "Destructor ORP Grom", "nacion": "polonia_francia",
				 "descripcion": "Gemelo del Błyskawica, uno de los destructores más armados de su tiempo. Bombardeaba la costa del Rombaksfjord, en "
								"Narvik, cuando lo hundieron dos bombas de un He 111 el 4 de mayo de 1940: murieron 59 marineros.",
				 "_info": "1.4.11: el destructor de polonia_francia (Narvik)."})
	nido = copy.deepcopy(v["nido_ckm_wz30"])
	nido.update({"nombre": "Nido de ametralladora Hotchkiss", "nacion": "polonia_francia",
				 "descripcion": "Una Hotchkiss modelo 1914 sobre su trípode, tras sacos terreros o en una trinchera.",
				 "asientos": [{"nombre": "ametrallador", "armas": ["hotchkiss_m1914"], "torreta": True}],
				 "_info": "1.4.11: la ametralladora fija de polonia_francia."})
	return {"bmw_r75": r75, "m45_quadmount": m45, "flak_mg42": mg42, "renault_r35": r35, "orp_grom": grom, "nido_hotchkiss": nido}


ROLES = {"alemania": {"moto": "bmw_r75", "antiaereo_ligero": "flak_mg42"}, "eeuu": {"antiaereo_ligero": "m45_quadmount"}}


def naciones(n: dict) -> dict:
	return {k: {"vehiculos": {**n[k].get("vehiculos", {}), **roles}} for k, roles in ROLES.items() if k in n}


def nacion_nueva(n: dict) -> dict:
	"""El ejército polaco de 1940, con material francés (copia del de Occidente y cambia armas y vehículos)."""
	return {"polonia_francia": {
		"copia": "polonia_oeste", "nombre": "Polonia (1940)", "ejercito": "Ejército Polaco en Francia (1940)", "gentilicio": "polacos",
		"descripcion": "Los polacos que se rehicieron en Francia en 1939-1940 con material francés: fusiles MAS 36, fusiles ametralladores "
					   "FM 24/29, ametralladoras Hotchkiss y carros Renault R35. La brigada de Podhale en Narvik, la 10.ª Brigada de Caballería "
					   "Blindada de Maczek en Champaubert y Montbard y la 1.ª División de Granaderos en Lagarde.",
		"armas": {"fusil": ["mas36"], "carabina": ["mas36_lg"], "subfusil": [], "ametralladora": ["fm_24_29"], "precision": ["mas36_tirador"],
				  "pistola": ["vis_wz35"], "pistola_silenciada": ["vis_wz35"], "antitanque": ["ur_wz35"], "granada": ["granada_fr"],
				  "ametralladora_apoyo": ["hotchkiss_m1914"], "mortero": ["mortero_fr"], "ametralladora_vehiculo": ["hotchkiss_wz25"]},
		"vehiculos": {"jeep": None, "blindado": None, "tanque": "renault_r35", "tanque_pesado": None, "caza": None, "bombardero": None, "lancha": "lca",
					  "destructor": "orp_grom", "antiaereo": None, "artilleria": "armata_75_wz97", "ametralladora_fija": "nido_hotchkiss",
					  "helicoptero": None, "helicoptero_ataque": None, "reactor": None, "lanzacohetes_movil": None},
		"_info": "1.4.11: herramientas/datos_1411_vehiculos.py (GitHub, issue 4)."}}


SONIDOS = [{"clave": "motor_moto", "categoria": "vehiculos", "grupo": "Vehículos", "bucle": True,
			"descripcion": "La moto BMW R75 con sidecar (1.4.11): el traqueteo del motor bóxer de dos cilindros.",
			"receta": "motor boxer de moto, dos cilindros, traqueteo rápido", "params": {"duracion": 3.0, "lufs": -19.0},
			"variantes": 1, "respaldo": "motor_kubelwagen"},
		   # 1.4.11 (GitHub, issue 19): el equipo de un caído suena para encontrarlo de oído (juego.PantallaJuego._sonar_kits).
		   {"clave": "equipo_caido", "categoria": "efectos", "grupo": "Partida", "bucle": False,
			"descripcion": "El equipo de un caído en el suelo (1.4.11): tintineo suave de hebillas y del metal del arma, y el roce del correaje.",
			"receta": {"familia": "secuencia", "params": {"eventos": [
				{"t": 0, "familia": "cadena", "params": {"eslabones": 5, "f_eslabon": 3200, "material": "laton", "sacudidas": 1}, "dur": 0.35, "g": 0.55},
				{"t": 0.12, "familia": "tela", "params": {"tipo": "frufru", "fibra": "lona", "velocidad": 0.8}, "dur": 0.4, "g": 0.4},
				{"t": 0.3, "familia": "golpe", "params": {"material": "acero", "forma": "barra", "tamano": 0.3, "impactor": "acero", "fuerza": 0.25}, "g": 0.45}],
				"sala": "ninguno", "mezcla_sala": 0.1}},
			"params": {"duracion": 0.7, "lufs": -22.0}, "variantes": 2, "respaldo": "cambio_arma"},
		   # 1.4.11 (foro, tyrion-lannister): la reparación realista abre la caja de herramientas al empezar.
		   {"clave": "caja_herramientas", "categoria": "efectos", "grupo": "Armas", "bucle": False,
			"descripcion": "Se abre la caja de herramientas (1.4.11): los cierres de metal, la tapa y las herramientas que tintinean dentro.",
			"receta": {"familia": "secuencia", "params": {"eventos": [
				{"t": 0, "familia": "golpe", "params": {"material": "acero", "forma": "placa", "tamano": 0.08, "impactor": "acero", "fuerza": 0.5}, "g": 0.6},
				{"t": 0.12, "familia": "golpe", "params": {"material": "acero", "forma": "placa", "tamano": 0.08, "impactor": "acero", "fuerza": 0.5}, "g": 0.6},
				{"t": 0.35, "familia": "golpe", "params": {"material": "acero", "forma": "hueco", "tamano": 0.5, "impactor": "acero", "fuerza": 0.4}, "g": 0.7},
				{"t": 0.45, "familia": "cadena", "params": {"eslabones": 8, "f_eslabon": 2200, "material": "acero", "sacudidas": 1}, "dur": 0.5, "g": 0.55}],
				"sala": "ninguno", "mezcla_sala": 0.1}},
			"params": {"duracion": 1.1, "lufs": -20.0}, "variantes": 1, "respaldo": "reparar"},
		   # 1.4.11 (foro, tyrion-lannister): un soldado se rinde y tira el fusil al suelo.
		   {"clave": "rendicion", "categoria": "efectos", "grupo": "Partida", "bucle": False,
			"descripcion": "Un soldado se rinde (1.4.11): el fusil cae al suelo, madera y metal que golpean y rebotan.",
			"receta": {"familia": "secuencia", "params": {"eventos": [
				{"t": 0, "familia": "golpe", "params": {"material": "madera_dura", "forma": "barra", "tamano": 1.0, "impactor": "tierra", "fuerza": 0.7}, "g": 0.8},
				{"t": 0.05, "familia": "golpe", "params": {"material": "acero", "forma": "barra", "tamano": 0.6, "impactor": "tierra", "fuerza": 0.6}, "g": 0.6},
				{"t": 0.28, "familia": "golpe", "params": {"material": "madera_dura", "forma": "barra", "tamano": 1.0, "impactor": "tierra", "fuerza": 0.35}, "g": 0.5},
				{"t": 0.45, "familia": "golpe", "params": {"material": "acero", "forma": "barra", "tamano": 0.6, "impactor": "tierra", "fuerza": 0.2}, "g": 0.35}],
				"sala": "ninguno", "mezcla_sala": 0.1}},
			"params": {"duracion": 0.9, "lufs": -18.0}, "variantes": 1, "respaldo": "cambio_arma"}]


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
								  ("naciones.json", _poner(DATOS / "naciones.json", nacion_nueva(n), naciones(n))),
								  ("catalogo.json", catalogo())) if hecho]
	print("Cambiados: " + (", ".join(cambios) if cambios else "nada (ya estaba al día)"))
	return 0


if __name__ == "__main__":
	sys.exit(main())
