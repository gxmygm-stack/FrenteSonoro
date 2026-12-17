r"""Submarinos, torpedos y cargas de profundidad (1.4.11, foro, tyrion-lannister).

Uso: .venv\Scripts\python.exe herramientas\datos_1411_submarinos.py

Qué añade:
- «submarino»: el submarino genérico (papel opcional «submarino»: solo lo tienen los ejércitos que lo llevan). Navega en
  superficie a unos 16 nudos y sumergido a la mitad; con las flechas arriba y abajo se sumerge hasta 60 metros (o hasta
  donde deje el fondo). A cota periscópica (12 metros o menos) lanza torpedos; más hondo, las balas y los cañones no le
  alcanzan y solo le hacen daño las cargas de profundidad. Ver juego/simulacion/submarinos.py.
- Los de cada ejército, con «desde»:
  - «u_boot_vii»: el U-Boot tipo VIIC alemán, el de la batalla del Atlántico (desde septiembre de 1939).
  - «gato»: el clase Gato estadounidense, el de la guerra del Pacífico (desde 1942).
  - «i_19»: el I-19, tipo B1 japonés, que hundió el portaaviones Wasp en 1942 (desde 1941).
  - «hms_upholder»: el HMS Upholder, clase U británico, el más laureado de la Royal Navy en el Mediterráneo (desde 1940).
  - «orp_orzel»: el ORP Orzeł polaco, que escapó de Tallin en 1939 y hundió el transporte Rio de Janeiro frente a
    Noruega en abril de 1940 (polonia_francia, la Polonia de 1940).
  - «orp_sokol»: el ORP Sokół, un clase U británico cedido a Polonia en 1941, uno de los «gemelos terribles» del
    Mediterráneo y del Adriático (polonia_oeste, desde 1941).
- «torpedo»: el arma del comandante del submarino (cuatro tubos a proa y ocho de reserva). Corre a ras de agua, recto,
  a unos 35 nudos y unos 450 metros, y estalla al dar en un barco.
- «carga_profundidad»: los destructores la llevan en el asiento del capitán. Cae por la popa y estalla a los dos
  segundos y medio, en el agua: daña al submarino que haya a menos de 30 metros.
- Sonidos nuevos: «torpedo» (el lanzamiento con aire comprimido y la hélice que se aleja), «sonar» (el impulso del sonar),
  «inmersion» (el aire que sale de los tanques al sumergirse) y «explosion_submarina» (la carga de profundidad que estalla
  bajo el agua).

Como las otras herramientas de datos, toca solo sus propias entradas y es idempotente. Va después de
datos_1411_vehiculos.py.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
from datos_1411_vehiculos import _poner  # noqa: E402
from datos_china import _escribir, _leer  # noqa: E402

DATOS = RAIZ / "data" / "datos"
CATALOGO = RAIZ / "data" / "sonidos" / "catalogo.json"


def armas(a: dict) -> dict:
	return {
		"torpedo": {"nombre": "Torpedo", "arquetipo": "torpedo", "modo": "torpedo", "daño": 300, "radio": 10, "alcance": 450, "cadencia": 0.25,
					"cargador": 4, "reserva": 8, "recarga": 12.0, "dispersion": 0.3, "velocidad": 18, "gravedad": 0.0, "daño_vehiculo": 950,
					"blindaje_1": 1.0, "blindaje_2": 1.0, "sonido": "torpedo", "sonido_recarga": "recarga_canon", "sonido_explosion": "explosion_obus",
					"ruido": 600,
					"descripcion": "El torpedo del submarino: sale del tubo con un golpe de aire comprimido y corre recto a ras de agua, a unos 35 nudos, "
								   "hasta unos 450 metros. Tres hunden un destructor. Solo se lanza a cota periscópica.",
					"_info": "1.4.11: herramientas/datos_1411_submarinos.py (foro, tyrion-lannister)."},
		"carga_profundidad": {"nombre": "Cargas de profundidad", "arquetipo": "carga_profundidad", "modo": "carga_profundidad", "daño": 0, "radio": 30,
							  "alcance": 30, "cadencia": 0.25, "cargador": 2, "reserva": 24, "recarga": 6.0, "daño_vehiculo": 700,
							  "sonido": "mina_colocar", "sonido_recarga": "recarga_canon", "sonido_explosion": "explosion_submarina",
							  "descripcion": "Los barriles de explosivo que el destructor deja caer por la popa: estallan bajo el agua a los dos segundos y "
											 "medio y dañan al submarino que haya a menos de 30 metros. El sonar dice dónde está.",
							  "_info": "1.4.11: herramientas/datos_1411_submarinos.py (foro, tyrion-lannister)."},
	}


def vehiculos(v: dict) -> dict:
	base = {"nombre": "Submarino", "categoria": "agua", "locomocion": "submarino", "vida": 1300, "blindaje": 1, "velocidad_max": 8.0,
			"velocidad_sumergido": 4.0, "marcha_atras": 2, "aceleracion": 0.8, "giro": 10, "radio": 8, "alto": 4, "calado": 4,
			"profundidad_max": 60, "reaparicion": 150, "motor": "motor_buque", "punto_aparicion": True,
			"descripcion": "Un submarino de la Segunda Guerra Mundial: navega en superficie con los motores diésel y sumergido con los "
						   "eléctricos, más despacio. A cota periscópica lanza torpedos; más hondo, solo le alcanzan las cargas de profundidad.",
			"asientos": [{"nombre": "comandante", "armas": ["torpedo"], "protegido": True},
						 {"nombre": "cañón de cubierta", "armas": ["ametralladora_vehiculo"], "torreta": True}],
			"_info": "1.4.11: herramientas/datos_1411_submarinos.py (foro, tyrion-lannister). Física en juego/simulacion/submarinos.py."}

	def nacional(nombre, nacion, desde, descripcion, **extra):
		d = copy.deepcopy(base)
		d.update({"nombre": nombre, "base": "submarino", "nacion": nacion, "desde": desde, "descripcion": descripcion}, **extra)
		return d

	return {
		"submarino": base,
		"u_boot_vii": nacional("U-Boot tipo VIIC", "alemania", "1939-09-01",
							   "El submarino de la batalla del Atlántico: 67 metros, 44 hombres, cuatro tubos a proa y uno a popa. Se construyeron "
							   "más de 560; cazaban en «manadas de lobos» los convoyes que cruzaban hacia Inglaterra."),
		"gato": nacional("Submarino clase Gato", "eeuu", "1942-01-01",
						 "El submarino estadounidense de la guerra del Pacífico: 95 metros, seis tubos a proa y cuatro a popa, y autonomía "
						 "para patrullar hasta las costas de Japón. Los submarinos hundieron más de la mitad de la flota mercante japonesa.",
						 vida=1500, velocidad_max=9.5),
		"i_19": nacional("Submarino I-19 (tipo B1)", "japon", "1941-04-01",
						 "Un submarino oceánico japonés con un hidroavión en cubierta. El 15 de septiembre de 1942 hundió con una sola salva el "
						 "portaaviones Wasp, el destructor O'Brien y dañó el acorazado North Carolina.",
						 vida=1500, velocidad_max=10.0),
		"hms_upholder": nacional("Submarino HMS Upholder (clase U)", "reino_unido", "1940-10-01",
								 "Un submarino británico pequeño y ágil, hecho para el Mediterráneo. Al mando de Malcolm Wanklyn hundió más de 90 000 "
								 "toneladas desde Malta antes de desaparecer en 1942.",
								 vida=1100, velocidad_max=7.0, profundidad_max=50),
		"orp_orzel": nacional("Submarino ORP Orzeł", "polonia_francia", "1939-09-01",
							  "El submarino polaco que escapó internado de Tallin en septiembre de 1939, sin cartas de navegación, y llegó a "
							  "Inglaterra. El 8 de abril de 1940 hundió frente a Noruega el transporte alemán Rio de Janeiro, con tropas para la "
							  "invasión. Desapareció en junio de 1940."),
		"orp_sokol": nacional("Submarino ORP Sokół (clase U)", "polonia_oeste", "1941-01-19",
							  "Un clase U británico cedido a la Marina polaca en 1941. Con su gemelo el Dzik formó los «gemelos terribles» del "
							  "Mediterráneo y del Adriático: hundió barcos de suministro italianos y alemanes desde Malta hasta 1944.",
							  vida=1100, velocidad_max=7.0, profundidad_max=50),
	}


DESTRUCTORES_CON_CARGAS = "Destructor"


def retoques_destructores(v: dict) -> dict:
	"""Los destructores llevan las cargas de profundidad en el asiento del capitán, después del cañón."""
	out = {}
	for k, d in v.items():
		if not isinstance(d, dict) or d.get("categoria") != "agua" or not str(d.get("nombre", "")).startswith(DESTRUCTORES_CON_CARGAS):
			continue
		asientos = copy.deepcopy(d.get("asientos") or [])
		if not asientos or "carga_profundidad" in asientos[0].get("armas", []):
			continue
		asientos[0]["armas"] = list(asientos[0].get("armas", [])) + ["carga_profundidad"]
		out[k] = {"asientos": asientos}
	return out


ROLES = {"alemania": "u_boot_vii", "eeuu": "gato", "japon": "i_19", "reino_unido": "hms_upholder", "polonia_oeste": "orp_sokol",
		 "polonia_francia": "orp_orzel"}


def naciones(n: dict) -> dict:
	return {k: {"vehiculos": {**n[k].get("vehiculos", {}), "submarino": t}} for k, t in ROLES.items()
			if k in n and n[k].get("vehiculos", {}).get("submarino") != t}


SONIDOS = [
	{"clave": "torpedo", "categoria": "efectos", "grupo": "Armas", "bucle": False,
	 "descripcion": "Se lanza un torpedo (1.4.11): el golpe de aire comprimido del tubo y la hélice que se aleja bajo el agua.",
	 "receta": {"familia": "secuencia", "params": {"eventos": [
		 {"t": 0, "familia": "golpe", "params": {"material": "acero", "forma": "hueco", "tamano": 2.0, "impactor": "aire", "fuerza": 0.9}, "g": 0.9},
		 {"t": 0.05, "familia": "whoosh", "params": {"objeto": "palo", "velocidad": 30}, "g": 0.6},
		 {"t": 0.4, "familia": "liquido", "params": {"tipo": "burbujas", "caudal": 3.0}, "dur": 1.6, "g": 0.4}],
		 "sala": "ninguno", "mezcla_sala": 0.2}},
	 "params": {"duracion": 2.2, "lufs": -18.0}, "variantes": 1, "respaldo": "disparo_lanzacohetes"},
	{"clave": "sonar", "categoria": "efectos", "grupo": "Vehículos", "bucle": False,
	 "descripcion": "El impulso del sonar (1.4.11): un tono agudo y limpio que resuena bajo el agua.",
	 "receta": {"familia": "tono", "params": {"f": 1500.0, "patron": "0.25,1.0", "forma": "seno"}},
	 "params": {"duracion": 1.4, "lufs": -22.0}, "variantes": 1, "respaldo": "radar_aliado"},
	{"clave": "inmersion", "categoria": "efectos", "grupo": "Vehículos", "bucle": False,
	 "descripcion": "El submarino se sumerge (1.4.11): el aire que escapa de los tanques de lastre y el agua que entra.",
	 "receta": {"familia": "secuencia", "params": {"eventos": [
		 {"t": 0, "familia": "viento", "params": {"velocidad": 30.0, "rafagas": 0.1, "silbido": 0.6}, "dur": 1.5, "g": 0.8},
		 {"t": 0.3, "familia": "liquido", "params": {"tipo": "burbujas", "caudal": 4.5}, "dur": 1.6, "g": 0.7}],
		 "sala": "ninguno", "mezcla_sala": 0.2}},
	 "params": {"duracion": 2.0, "lufs": -19.0}, "variantes": 1, "respaldo": "caida_agua"},
	{"clave": "explosion_submarina", "categoria": "efectos", "grupo": "Explosiones", "bucle": False,
	 "descripcion": "Una carga de profundidad estalla bajo el agua (1.4.11): un golpe sordo y grave y la columna de agua que cae.",
	 "receta": {"familia": "secuencia", "params": {"eventos": [
		 {"t": 0, "familia": "explosion_tnt", "params": {"kg_tnt": 100.0, "distancia": 120.0, "escombros": 0.0, "entorno": "campo", "mezcla_entorno": 0.2}, "g": 0.9},
		 {"t": 0.5, "familia": "liquido", "params": {"tipo": "salpicadura", "caudal": 5.0}, "dur": 1.8, "g": 0.7}],
		 "sala": "ninguno", "mezcla_sala": 0.2}},
	 "params": {"duracion": 2.5, "lufs": -14.0}, "variantes": 1, "respaldo": "explosion_agua"},
]


def catalogo() -> bool:
	t, crlf = _leer(CATALOGO)
	cat = json.loads(t)
	faltan = [s for s in SONIDOS if not any(e.get("clave") == s["clave"] for e in cat["sonidos"])]
	if not faltan:
		return False
	fin = t.rindex("]")
	previo = t[:fin].rstrip()
	nuevos = ",\n".join("  " + json.dumps(s, ensure_ascii=False, indent=1).replace("\n", "\n  ") for s in faltan)
	t = previo + ",\n" + nuevos + "\n " + t[fin:]
	json.loads(t)
	return _escribir(CATALOGO, t, crlf)


def main() -> int:
	a = json.loads((DATOS / "armas.json").read_text(encoding="utf-8"))
	v = json.loads((DATOS / "vehiculos.json").read_text(encoding="utf-8"))
	n = json.loads((DATOS / "naciones.json").read_text(encoding="utf-8"))
	nuevas_armas = {k: x for k, x in armas(a).items() if k not in a}
	nuevos_veh = {k: x for k, x in vehiculos(v).items() if k not in v}
	cambios = [r for r, hecho in (("armas.json", _poner(DATOS / "armas.json", nuevas_armas)),
								  ("vehiculos.json", _poner(DATOS / "vehiculos.json", nuevos_veh, retoques_destructores(v))),
								  ("naciones.json", _poner(DATOS / "naciones.json", {}, naciones(n))),
								  ("catalogo.json", catalogo())) if hecho]
	print("Cambiados: " + (", ".join(cambios) if cambios else "nada (ya estaba al día)"))
	return 0


if __name__ == "__main__":
	sys.exit(main())
