r"""Ejércitos de Polonia (1939, Occidente y Este) y la Wehrmacht de 1939-1940: armas, vehículos, naciones, rangos y sonidos.

Uso: .venv\Scripts\python.exe herramientas\datos_polonia.py

Qué hace y con qué reglas:
- Añade o actualiza SOLO sus propias entradas en data/datos/armas.json, data/datos/vehiculos.json,
  data/datos/naciones.json, data/datos/progresion.json («rangos») y data/sonidos/catalogo.json. Lo demás no se
  toca ni se reformatea: el texto de cada entrada ajena se copia tal cual, byte a byte. Es idempotente: ejecutarla
  dos veces deja los archivos igual que una.
- Cada arma o vehículo nuevo parte de una copia de otro ya existente y parecido («fuente»: un arma o vehículo
  nacional de la misma familia) y cambia solo nombre, descripción, nación, sonido y las cifras que lo distinguen.
  «base» guarda siempre la familia genérica («fusil», «tanque», «caza»...) y los vehículos guardan también «modelo»
  (el genérico del hueco que ocupan), como hace datos_segunda_guerra.py.
- Las cifras son de juego: respetan el orden y las proporciones reales (cadencia, cargador, alcance, blindaje,
  velocidad) según adjuntos/investigacion_polonia (1939.md, oeste.md y este_y_varsovia.md), pero ajustadas para que
  las partidas sean jugables y coherentes con las armas que ya había.
- datos_segunda_guerra.py reescribe naciones.json entero: si alguna vez se vuelve a ejecutar, hay que ejecutar esta
  herramienta detrás.

Decisiones históricas que conviene saber:
- Polonia no tuvo subfusil de dotación en 1939: la familia «subfusil» (la de las clases médico y comando) empieza
  por una carabina, la Karabinek wz. 98. El Mors wz. 39 se ofrece como segunda opción, con una descripción que dice
  lo rarísimo que fue (unos 36 de serie).
- Tampoco tuvo fusil de francotirador de dotación: el «precision» es un wz. 29 escogido, sin visor.
- Ninguno de los cuatro ejércitos tenía pistola silenciada de dotación. Una lista vacía haría que el comando
  recibiese la pistola silenciada genérica, así que esa familia lleva la pistola reglamentaria (que suena como tal).
  Lanzallamas, escopeta, lanzagranadas, mina Claymore y trampa: listas vacías (no las tuvieron).
- Polonia (1939) no tenía carros pesados («tanque_pesado»: null, no aparece). Las Fuerzas del Oeste no usaron el
  Churchill (el II Cuerpo no lo tuvo) ni el Mosquito, y el Wellington de sus escuadrones de bombardeo no está en el
  juego: «bombardero» es null.
- Alemania (1939-1940): MP 38 (el MP 40 llegó en 1940), MG 34, Panzerbüchse (ni Panzerschreck ni Panzerfaust
  existían), Panzer II y 38(t), Flak 30, Flammenwerfer 35 y el acorazado escuela Schleswig-Holstein como buque.
  El bombardero de la nación es el He 111 (Polonia y la batalla de Inglaterra); los mapas de 1939 que quieran el
  Stuka (ju87_stuka, ya existente) o el Do 17 lo cambian en su equipo con «equipos.X.vehiculos»
  (por ejemplo {"bombardero": "ju87_stuka"}).
- Sonidos reutilizados: el Kb wz. 29 dispara el mismo cartucho de 7,92 que el Mauser alemán (disparo_kar98k); el
  rkm wz. 28 es un BAR (disparo_bar); la ckm wz. 30 es una Browning (disparo_browning); la Hotchkiss de la TKS usa
  disparo_type92 (la Tipo 92 japonesa deriva de la Hotchkiss); el «Ur», el PzB 39 y el Boys usan disparo_ptrd; el MP 38
  usa disparo_mp40; la MG 34 usa disparo_ametralladora, porque disparo_mg42 es demasiado rápido para ella.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "datos"
CATALOGO = RAIZ / "data" / "sonidos" / "catalogo.json"

# ------------------------------------------------------------------ armas
# (id, fuente, familia, nacion, nombre, descripcion, sonido, sonido_recarga, cambios)
# «fuente»: el arma existente que se copia. «cambios» puede llevar «_quitar»: claves que se borran de la copia.
A = [
	# --- Polonia, septiembre de 1939
	("kb_wz29", "kar98k", "fusil", "polonia_1939", "Karabinek wz. 29",
	 "El fusil de cerrojo polaco de cinco balas, un Mauser fabricado en Radom con el mismo cartucho de 7,92 milímetros "
	 "que el alemán: estampido seco y cerrojo suave.", "disparo_kar98k", "recarga_cerrojo", {}),
	("kbk_wz98", "kar98k", "carabina", "polonia_1939", "Karabinek wz. 98",
	 "Carabina Mauser corta de cinco balas, la versión polaca de la carabina alemana de 1898. En 1939 la seguían "
	 "llevando la caballería, la artillería y las tropas de servicios: Polonia no tuvo subfusil de dotación.",
	 "disparo_kar98k", "recarga_cerrojo", {"daño": 52, "alcance": 220, "cadencia": 1.0, "dispersion": 0.7}),
	("mors_wz39", "mp40", "subfusil", "polonia_1939", "Subfusil Mors wz. 39",
	 "Subfusil polaco de 9 milímetros con bípode y cargador de 25, de unas 400 balas por minuto. Rarísimo: solo se "
	 "fabricaron unos 36 de serie y apenas unos pocos combatieron, en la defensa de Varsovia.",
	 "disparo_mp40", "recarga_subfusil", {"cadencia": 6.7, "cargador": 25, "reserva": 125, "dispersion": 1.9, "alcance": 100}),
	("rkm_wz28", "bar_m1918", "ametralladora", "polonia_1939", "Fusil ametrallador rkm wz. 28",
	 "El BAR polaco de 7,92 milímetros, uno por pelotón: unas 400 balas por minuto en la práctica, potente y preciso, "
	 "pero sus cargadores de veinte se vacían enseguida.", "disparo_bar", "recarga_ametralladora", {"cadencia": 7}),
	("kb_wz29_tirador", "kar98k_zf", "precision", "polonia_1939", "Karabinek wz. 29 de tirador selecto",
	 "Polonia no tenía fusil de francotirador de dotación en 1939: el mejor tirador de la compañía llevaba un wz. 29 "
	 "escogido por lo bien que agrupaba, sin visor.", "disparo_kar98k", "recarga_cerrojo",
	 {"daño": 80, "alcance": 380, "dispersion": 0.25, "_quitar": ["zoom"]}),
	("vis_wz35", "walther_p38", "pistola", "polonia_1939", "Pistola Vis wz. 35",
	 "Pistola polaca de 9 milímetros y ocho balas, robusta y precisa, considerada una de las mejores de su tiempo. La "
	 "llevaban oficiales, carristas y aviadores.", "disparo_luger", "recarga_pistola", {"daño": 29, "cargador": 8}),
	("ur_wz35", "ptrd_41", "antitanque", "polonia_1939", "Fusil antitanque wz. 35 «Ur»",
	 "El arma secreta polaca: 7,92 milímetros con una bala rapidísima y cargador de cuatro. Estampido muy fuerte y seco; "
	 "perfora los Panzer I y II y los blindados ligeros, y el cañón se gastaba en unos 200 disparos.",
	 "disparo_ptrd", "recarga_cerrojo", {"daño": 110, "alcance": 300, "cadencia": 0.6, "cargador": 4, "reserva": 20, "recarga": 3.0,
										 "dispersion": 0.3, "daño_vehiculo": 130, "blindaje_1": 0.85, "blindaje_2": 0.1}),
	("granat_wz33", "f1_limonka", "granada", "polonia_1939", "Granada defensiva wz. 33",
	 "Granada polaca de fundición en forma de piña: su metralla llega muy lejos, así que hay que lanzarla desde cubierto.",
	 "granada_lanzar", "", {"radio": 9}),
	("ckm_wz30", "browning_m1919", "ametralladora_apoyo", "polonia_1939", "Ametralladora ckm wz. 30",
	 "La Browning polaca: ametralladora pesada refrigerada por agua, de cinta larga y unas 600 balas por minuto, con un "
	 "traqueteo grave y regular.", "disparo_browning", "recarga_cinta", {"cadencia": 10, "cargador": 130, "reserva": 390}),
	("granatnik_wz36", "type_89_mortero", "mortero", "polonia_1939", "Lanzagranadas wz. 36 de 46 milímetros",
	 "El granatnik: un tubo ligero de compañía que lanza la granada en parábola por encima de muros y setos, hasta "
	 "unos 800 metros.", "disparo_mortero_ligero", "recarga_mortero", {"alcance": 260, "cadencia": 0.8}),
	("ckm_wz30_montada", "vickers_montada", "ametralladora_vehiculo", "polonia_1939", "Ametralladora ckm wz. 30 de carro",
	 "La Browning polaca de 7,92 milímetros montada en los carros 7TP, los trenes blindados y los nidos.",
	 "disparo_browning", "recarga_cinta", {"cadencia": 10}),
	("hotchkiss_wz25", "vickers_montada", "ametralladora_vehiculo", "polonia_1939", "Ametralladora Hotchkiss wz. 25",
	 "Ametralladora francesa de peines rígidos de las tanquetas TKS y los autoblindados polacos: ritmo lento y entrecortado.",
	 "disparo_type92", "recarga_cinta", {"cadencia": 7.5, "cargador": 25, "reserva": 500, "recarga": 2.5}),
	# --- Fuerzas Armadas Polacas en Occidente (con equipo británico)
	("fusil_boys", "ptrd_41", "antitanque", "polonia_oeste", "Fusil antitanque Boys",
	 "El fusil antitanque británico del calibre 55, con cargador de cinco: la Brigada de los Cárpatos lo usó en Tobruk "
	 "y Gazala, antes de que llegase el PIAT en 1943.", "disparo_ptrd", "recarga_cerrojo",
	 {"daño": 110, "alcance": 300, "cadencia": 0.6, "cargador": 5, "reserva": 25, "recarga": 3.2, "dispersion": 0.35,
	  "daño_vehiculo": 120, "blindaje_1": 0.8, "blindaje_2": 0.1}),
	# --- Ejército Polaco del Este (con equipo soviético)
	("mosin_m44_pl", "mosin_nagant", "carabina", "polonia_este", "Carabina Mosin-Nagant M44",
	 "La carabina corta de 1944 con bayoneta plegable: la recibieron las tropas polacas del Este en 1944 y 1945.",
	 "disparo_mosin", "recarga_cerrojo", {"daño": 55, "alcance": 220, "dispersion": 0.75}),
	# --- Alemania, 1939-1940
	("mp38", "mp40", "subfusil", "alemania_1939", "Subfusil MP 38",
	 "El precursor del MP 40, con el cajón fresado en vez de estampado: el mismo traqueteo de unas 500 balas por minuto. "
	 "En 1939 aún era escaso: lo llevaban sobre todo jefes de pelotón y tripulaciones de vehículos.",
	 "disparo_mp40", "recarga_subfusil", {}),
	("mg34_ligera", "mg42_ligera", "ametralladora", "alemania_1939", "Ametralladora MG 34 con bípode",
	 "La primera ametralladora de uso general: cinta o tambor de cincuenta balas y unas 850 por minuto, más lenta que la "
	 "MG 42 que vendría después.", "disparo_ametralladora", "recarga_cinta", {"cadencia": 14, "daño": 24}),
	("mg34_apoyo", "mg42_apoyo", "ametralladora_apoyo", "alemania_1939", "Ametralladora MG 34 sobre trípode",
	 "La MG 34 en su trípode con alza óptica: fuego preciso y continuo a mucha distancia.",
	 "disparo_ametralladora", "recarga_cinta", {"cadencia": 14}),
	("pzb39", "ptrd_41", "antitanque", "alemania_1939", "Fusil antitanque Panzerbüchse 39",
	 "Fusil antitanque alemán de un tiro de 7,92 milímetros: estampido enorme y solo perfora blindajes finos. En Polonia "
	 "combatió apenas un puñado de su antecesor, el PzB 38; el 39 llegó en 1940.", "disparo_ptrd", "recarga_cerrojo",
	 {"daño": 105, "alcance": 300, "cadencia": 0.5, "cargador": 1, "reserva": 30, "recarga": 2.4, "daño_vehiculo": 120,
	  "blindaje_1": 0.8, "blindaje_2": 0.08}),
	("flammenwerfer_35", "flammenwerfer_41", "lanzallamas", "alemania_1939", "Lanzallamas Flammenwerfer 35",
	 "Lanzallamas de mochila de un solo depósito y unos 36 kilos: los zapadores alemanes lo usaron contra los búnkeres de "
	 "Westerplatte.", "lanzallamas", "recarga_lanzallamas", {}),
]

# ------------------------------------------------------------------ vehículos
# (id, fuente, hueco, nacion, nombre, descripcion, cambios). «hueco»: el vehículo genérico que sustituye
# («tanque», «tanque_pesado», «caza»...). «armas_asiento»: {índice de asiento: [armas]}.
_BOMBARDERO_4 = [
	{"nombre": "piloto", "armas": ["canon_caza"], "protegido": True},
	{"nombre": "bombardero", "armas": ["bombas"], "protegido": True, "mira_bombas": True},
	{"nombre": "ametrallador dorsal", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True, "mira_atras": True},
	{"nombre": "ametrallador ventral", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True, "mira_atras": True}]

V = [
	# --- Polonia, septiembre de 1939
	("7tp", "type95_hago", "tanque", "polonia_1939", "Carro ligero 7TP",
	 "El mejor carro polaco de 1939: blindaje fino, tres tripulantes y un cañón Bofors de 37 milímetros que perforaba "
	 "cualquier carro alemán de la campaña. Fue de los primeros carros del mundo con motor diésel.",
	 {"vida": 560, "blindaje": 1, "velocidad_max": 13, "giro": 40, "alto": 2.3, "motor": "motor_tanque_diesel",
	  "asientos": [{"nombre": "comandante y artillero", "armas": ["canon_37", "ametralladora_vehiculo"], "torreta": True, "protegido": True},
				   {"nombre": "cargador", "armas": [], "protegido": True}]}),
	("tks", "universal_carrier", "blindado", "polonia_1939", "Tanqueta TKS",
	 "Tanqueta de reconocimiento de dos tripulantes, baja y rápida, con una ametralladora Hotchkiss y solo 10 milímetros "
	 "de blindaje. Polonia fabricó unas 575 tanquetas TK y TKS.",
	 {"vida": 320, "velocidad_max": 18, "radio": 2.2, "alto": 1.3, "punto_aparicion": False,
	  "asientos": [{"nombre": "conductor", "armas": [], "protegido": True},
				   {"nombre": "jefe y ametrallador", "armas": ["hotchkiss_wz25"], "torreta": True, "protegido": True}]}),
	("polski_fiat_508", "fiat_508", "jeep", "polonia_1939", "Polski Fiat 508 «Łazik»",
	 "Coche ligero militar fabricado en Varsovia con licencia Fiat: llevaba oficiales, enlaces y armas de apoyo.",
	 {"velocidad_max": 20}),
	("pzl_p11c", "a6m_zero", "caza", "polonia_1939", "PZL P.11c",
	 "Caza polaco de ala de gaviota y motor radial: muy ágil, pero más lento que los Messerschmitt y con solo dos o cuatro "
	 "ametralladoras. Casi ninguno llevaba radio: los pilotos se entendían por señas.",
	 {"velocidad_max": 100, "giro": 70, "vida": 230, "motor": "motor_caza_radial"}),
	("pzl_37_los", "ju88", "bombardero", "polonia_1939", "PZL.37 Łoś",
	 "Bombardero medio bimotor polaco, moderno y rápido para 1939: atacó de día las columnas blindadas alemanas.",
	 {"vida": 460, "velocidad_max": 102, "giro": 40, "asientos": copy.deepcopy(_BOMBARDERO_4)}),
	("bofors_40_wz36", "bofors_40", "antiaereo", "polonia_1939", "Cañón antiaéreo Bofors wz. 36 de 40 milímetros",
	 "El Bofors fabricado en Polonia: unos 120 disparos por minuto contra los Stukas.", {}),
	("armata_75_wz97", "obice_75_18", "artilleria", "polonia_1939", "Cañón de campaña de 75 milímetros wz. 1897",
	 "El famoso «75» francés, la pieza de la artillería ligera polaca, arrastrada por seis caballos.", {}),
	("nido_ckm_wz30", "nido_mg42", "ametralladora_fija", "polonia_1939", "Nido de ametralladora ckm wz. 30",
	 "Una ckm wz. 30 sobre trípode tras sacos terreros o en un búnker de hormigón.",
	 {"armas_asiento": {0: ["ckm_wz30"]}}),
	("orp_blyskawica", "destructor_tribal", "destructor", "polonia_1939", "Destructor ORP Błyskawica",
	 "Destructor polaco de construcción británica y muy bien armado. Zarpó hacia Gran Bretaña el 29 de agosto de 1939 "
	 "con el plan «Pekín» y combatió toda la guerra junto a la Marina Real.", {}),
	# --- Fuerzas Armadas Polacas en Occidente
	("sherman_v_pl", "m4_sherman", "tanque", "polonia_oeste", "Sherman V",
	 "El Sherman M4A4 con su nombre británico: el carro de la 1.ª División Acorazada de Maczek en Normandía y, con el "
	 "Sherman III, de la 2.ª Brigada Acorazada en Italia.", {}),
	("hurricane_303", "hurricane", "caza", "polonia_oeste", "Hawker Hurricane Mk I (escuadrón 303)",
	 "El Hurricane de ocho ametralladoras del escuadrón polaco 303 «Kościuszko», el que más derribos reclamó en la "
	 "batalla de Inglaterra.", {}),
	# --- Alemania, 1939-1940
	("panzer_ii", "panzer_iii", "tanque", "alemania_1939", "Panzer II",
	 "Carro ligero de tres tripulantes con un cañón automático de 20 milímetros y unos 14 milímetros de blindaje; con el "
	 "Panzer I era el grueso de las divisiones blindadas en Polonia.",
	 {"vida": 520, "blindaje": 1, "velocidad_max": 14, "giro": 42, "armas_asiento": {0: ["canon_20mm", "ametralladora_vehiculo"]}}),
	("panzer_38t", "panzer_iii", "tanque_pesado", "alemania_1939", "Panzer 38(t)",
	 "Carro checo incautado con cañón de 37 milímetros, fiable y rápido; el mejor carro alemán de 1939, aunque en Polonia "
	 "solo lo llevaba la 3.ª División Ligera.",
	 {"vida": 640, "blindaje": 1, "velocidad_max": 14, "giro": 40, "armas_asiento": {0: ["canon_37", "ametralladora_vehiculo"]}}),
	("kfz1_stoewer", "kubelwagen", "jeep", "alemania_1939", "Coche ligero Stoewer Kfz. 1",
	 "El «Einheits-PKW», coche todoterreno de mando de la Wehrmacht en 1939; el Kübelwagen no llegó hasta 1940.", {}),
	("sdkfz_231", "ab41", "blindado", "alemania_1939", "Autoblindado pesado Sd.Kfz. 231 de ocho ruedas",
	 "Autoblindado de reconocimiento con cañón de 20 milímetros y ametralladora; podía conducirse igual hacia delante "
	 "que hacia atrás.", {"vida": 480, "velocidad_max": 22}),
	("bf109e", "bf109", "caza", "alemania_1939", "Messerschmitt Bf 109 E «Emil»",
	 "El caza alemán de 1939 y 1940, con motor de inyección y cañones en las alas: el rival de los PZL, los Hurricane y "
	 "los Spitfire.", {"velocidad_max": 130}),
	("he111", "ju88", "bombardero", "alemania_1939", "Heinkel He 111",
	 "Bombardero medio bimotor de morro acristalado: el gran bombardero de la Luftwaffe en Polonia y en la batalla de "
	 "Inglaterra, defendido por ametralladoras sueltas.",
	 {"vida": 520, "velocidad_max": 95, "giro": 36, "asientos": copy.deepcopy(_BOMBARDERO_4)}),
	("do17", "ju88", "bombardero", "alemania_1939", "Dornier Do 17",
	 "El «lápiz volador», bombardero bimotor de fuselaje muy fino; atacó Polonia, Francia y Gran Bretaña.",
	 {"vida": 440, "velocidad_max": 100, "giro": 40, "asientos": copy.deepcopy(_BOMBARDERO_4)}),
	("schleswig_holstein", "destructor_aleman", "destructor", "alemania_1939", "Acorazado escuela Schleswig-Holstein",
	 "Viejo acorazado de antes de la Primera Guerra Mundial con cañones de 280 milímetros: sus disparos contra "
	 "Westerplatte el 1 de septiembre de 1939 abrieron la guerra.", {"vida": 3200, "velocidad_max": 8, "giro": 9}),
	("flak_30", "flak_38", "antiaereo", "alemania_1939", "Flak 30 de 20 milímetros",
	 "El antiaéreo ligero alemán de 1939, de tiro rápido; el Flak 38, más rápido aún, llegó después.", {}),
	("nido_mg34", "nido_mg42", "ametralladora_fija", "alemania_1939", "Nido de MG 34",
	 "Una MG 34 sobre trípode tras sacos terreros.", {"armas_asiento": {0: ["mg34_apoyo"]}}),
]

# ------------------------------------------------------------------ naciones
_VACIAS = {"lanzallamas": [], "escopeta": [], "lanzagranadas": [], "claymore": [], "trampa": []}
_SIN_HELICOPTEROS = {"helicoptero": None, "helicoptero_ataque": None, "reactor": None}

# Empleos polacos para los nombres de los bots (repetidos los de tropa, que son los más numerosos).
RANGOS_BOT_POLONIA = ["Strzelec", "Szeregowiec", "Starszy szeregowiec", "Kapral", "Plutonowy", "Sierżant", "Strzelec", "Szeregowiec"]
RANGOS_BOT_POLONIA_ESTE = ["Szeregowy", "Starszy szeregowy", "Kapral", "Plutonowy", "Sierżant", "Szeregowy"]
# Los 40 apellidos más frecuentes de Polonia, todos presentes en la época (adjuntos/investigacion_polonia/1939.md, 4.3).
APELLIDOS_POLACOS = ["Nowak", "Kowalski", "Wiśniewski", "Wójcik", "Kowalczyk", "Kamiński", "Lewandowski", "Zieliński", "Szymański",
					 "Woźniak", "Dąbrowski", "Kozłowski", "Jankowski", "Mazur", "Wojciechowski", "Kwiatkowski", "Krawczyk", "Kaczmarek",
					 "Piotrowski", "Grabowski", "Zając", "Pawłowski", "Michalski", "Król", "Wieczorek", "Jabłoński", "Wróbel", "Nowakowski",
					 "Majewski", "Olszewski", "Stępień", "Malinowski", "Jaworski", "Adamczyk", "Dudek", "Nowicki", "Pawlak", "Górski",
					 "Witkowski", "Sikora"]

NACIONES = {
	"polonia_1939": {
		"nombre": "Polonia (1939)", "ejercito": "Ejército Polaco (Wojsko Polskie)", "gentilicio": "polacos", "bando": "aliados",
		"descripcion": "El ejército de septiembre de 1939: fusil wz. 29, el fusil ametrallador rkm wz. 28, el fusil antitanque «Ur», "
					   "carros 7TP, tanquetas TKS y los cazas PZL P.11c.",
		"grito": "clamor_polonia", "idioma_gritos": "pl", "era": "segunda_guerra",
		"armas": {"fusil": ["kb_wz29"], "carabina": ["kbk_wz98"], "subfusil": ["kbk_wz98", "mors_wz39"], "ametralladora": ["rkm_wz28"],
				  "precision": ["kb_wz29_tirador"], "pistola": ["vis_wz35"], "pistola_silenciada": ["vis_wz35"], "antitanque": ["ur_wz35"],
				  "granada": ["granat_wz33"], "ametralladora_apoyo": ["ckm_wz30"], "mortero": ["granatnik_wz36"],
				  "ametralladora_vehiculo": ["ckm_wz30_montada", "hotchkiss_wz25"], **_VACIAS},
		"vehiculos": {"jeep": "polski_fiat_508", "blindado": "tks", "tanque": "7tp", "tanque_pesado": None, "lanzacohetes_movil": None,
					  "caza": "pzl_p11c", "bombardero": "pzl_37_los", "lancha": None, "destructor": "orp_blyskawica",
					  "antiaereo": "bofors_40_wz36", "artilleria": "armata_75_wz97", "ametralladora_fija": "nido_ckm_wz30", **_SIN_HELICOPTEROS},
		"rangos_bot": RANGOS_BOT_POLONIA, "nombres_bot": APELLIDOS_POLACOS,
	},
	"polonia_oeste": {
		"nombre": "Polonia (Fuerzas Armadas en Occidente)", "ejercito": "Fuerzas Armadas Polacas en Occidente (Polskie Siły Zbrojne)",
		"gentilicio": "polacos", "bando": "aliados",
		"descripcion": "Los polacos que siguieron luchando con equipo británico: Lee-Enfield, Bren, Sten, PIAT, los Sherman de la "
					   "1.ª División Acorazada y los Hurricane del escuadrón 303.",
		"grito": "clamor_polonia", "idioma_gritos": "pl", "era": "segunda_guerra",
		"armas": {"fusil": ["lee_enfield_no4"], "carabina": [], "subfusil": ["sten_mk2", "thompson_uk"], "ametralladora": ["bren"],
				  "precision": ["lee_enfield_t"], "pistola": ["webley_mk4", "colt_m1911"], "pistola_silenciada": ["webley_mk4"],
				  "antitanque": ["piat", "fusil_boys"], "granada": ["mills_36"], "ametralladora_apoyo": ["vickers"],
				  "mortero": ["mortero_2_pulgadas"], "ametralladora_vehiculo": ["vickers_montada", "bren_montada"], **_VACIAS},
		"vehiculos": {"jeep": "willys_mb", "blindado": "universal_carrier", "tanque": "sherman_v_pl", "tanque_pesado": "sherman_firefly",
					  "lanzacohetes_movil": None, "caza": "hurricane_303", "bombardero": None, "lancha": "lca",
					  "destructor": "orp_blyskawica", "antiaereo": "bofors_40_uk", "artilleria": "qf_25_libras",
					  "ametralladora_fija": "nido_vickers", **_SIN_HELICOPTEROS},
		"rangos_bot": RANGOS_BOT_POLONIA, "nombres_bot": APELLIDOS_POLACOS,
	},
	"polonia_este": {
		"nombre": "Polonia (1.er Ejército Polaco)", "ejercito": "Ejército Polaco del Este (Ludowe Wojsko Polskie)",
		"gentilicio": "polacos", "bando": "aliados",
		"descripcion": "El ejército polaco formado en la Unión Soviética en 1943, con armamento soviético: Mosin, PPSh-41, DP-28, "
					   "carros T-34-85 e IS-2 y aviones Yak-9 e Il-2.",
		"grito": "clamor_polonia", "idioma_gritos": "pl", "era": "segunda_guerra",
		"armas": {"fusil": ["mosin_nagant"], "carabina": ["mosin_m44_pl"], "subfusil": ["ppsh_41", "pps_43"], "ametralladora": ["dp_28"],
				  "precision": ["mosin_pu"], "pistola": ["tokarev_tt33"], "pistola_silenciada": ["tokarev_tt33"],
				  "antitanque": ["ptrd_41"], "granada": ["f1_limonka"], "ametralladora_apoyo": ["maxim_1910"],
				  "mortero": ["mortero_rm38"], "ametralladora_vehiculo": ["dt_montada"], **_VACIAS},
		"vehiculos": {"jeep": "gaz_67", "blindado": "zis_5", "tanque": "t34_85", "tanque_pesado": "is2", "lanzacohetes_movil": "katiusha",
					  "caza": "yak_9", "bombardero": "il2", "destructor": None, "antiaereo": "antiaereo_61k", "artilleria": "zis3",
					  "ametralladora_fija": "nido_maxim", **_SIN_HELICOPTEROS},
		"rangos_bot": RANGOS_BOT_POLONIA_ESTE, "nombres_bot": APELLIDOS_POLACOS,
	},
	"alemania_1939": {
		"nombre": "Alemania (1939-1940)", "ejercito": "Wehrmacht", "gentilicio": "alemanes", "bando": "eje",
		"descripcion": "La Wehrmacht de la invasión de Polonia y de 1940: Kar98k, el subfusil MP 38, la ametralladora MG 34, carros "
					   "Panzer II y 38(t), el Stuka y el He 111.",
		"grito": "clamor_alemania", "idioma_gritos": "de", "era": "segunda_guerra",
		"armas": {"fusil": ["kar98k"], "carabina": [], "subfusil": ["mp38"], "ametralladora": ["mg34_ligera"], "precision": ["kar98k_zf"],
				  "pistola": ["luger_p08", "walther_p38"], "pistola_silenciada": ["luger_p08"], "antitanque": ["pzb39"],
				  "granada": ["stielhandgranate"], "ametralladora_apoyo": ["mg34_apoyo"], "mortero": ["granatwerfer_34"],
				  "ametralladora_vehiculo": ["mg34_montada"], **_VACIAS, "lanzallamas": ["flammenwerfer_35"]},
		"vehiculos": {"jeep": "kfz1_stoewer", "blindado": "sdkfz_231", "tanque": "panzer_ii", "tanque_pesado": "panzer_38t",
					  "lanzacohetes_movil": None, "caza": "bf109e", "bombardero": "he111", "lancha": "lancha_alemana",
					  "destructor": "schleswig_holstein", "antiaereo": "flak_30", "artilleria": "lefh_18", "ametralladora_fija": "nido_mg34",
					  **_SIN_HELICOPTEROS},
	},
}

# Rangos de la progresión (data/datos/progresion.json): nueve por ejército, en el orden del «generico»
# (soldado, soldado de primera, cabo, sargento, sargento primero, alférez, teniente, capitán, comandante).
RANGOS = {
	"polonia_1939": ["Szeregowiec", "Starszy szeregowiec", "Kapral", "Sierżant", "Starszy sierżant", "Podporucznik", "Porucznik", "Kapitan", "Major"],
	"polonia_oeste": ["Szeregowiec", "Starszy szeregowiec", "Kapral", "Sierżant", "Starszy sierżant", "Podporucznik", "Porucznik", "Kapitan", "Major"],
	"polonia_este": ["Szeregowy", "Starszy szeregowy", "Kapral", "Sierżant", "Starszy sierżant", "Podporucznik", "Porucznik", "Kapitan", "Major"],
	"alemania_1939": ["Schütze", "Gefreiter", "Obergefreiter", "Unteroffizier", "Feldwebel", "Leutnant", "Oberleutnant", "Hauptmann", "Major"],
}

# ------------------------------------------------------------------ sonidos del catálogo (todos opcionales)
S = [
	{"clave": "clamor_polonia", "categoria": "efectos", "grupo": "Voces", "bucle": False,
	 "descripcion": "Gritos de soldados polacos al atacar: «¡Hurra!» y «¡Naprzód!».",
	 "receta": "grupo de soldados gritando hurra al atacar", "params": {"duracion": 2.5, "lufs": -18.0}, "variantes": 2, "opcional": True},
	{"clave": "oso_wojtek", "categoria": "efectos", "grupo": "Ambiente", "bucle": False,
	 "descripcion": "El oso Wojtek, el soldado oso del II Cuerpo Polaco, gruñe y resopla.",
	 "receta": "oso pardo que gruñe y resopla", "params": {"duracion": 3.0, "lufs": -20.0}, "variantes": 2, "opcional": True},
	{"clave": "campana_alarma", "categoria": "efectos", "grupo": "Partida", "bucle": False,
	 "descripcion": "Campana de alarma de un aeródromo de la RAF: ¡todos a los aviones!",
	 "receta": "campana de alarma eléctrica que suena sin parar", "params": {"duracion": 4.0, "lufs": -18.0}, "variantes": 1, "opcional": True},
]


# ------------------------------------------------------------------ edición quirúrgica del texto JSON
_DEC = json.JSONDecoder()


def _saltar_blancos(t: str, i: int) -> int:
	while t[i] in " \t\r\n":
		i += 1
	return i


def _miembros(t: str, i: int) -> tuple[list[tuple[str, int, int, int]], int]:
	"""Los miembros del objeto JSON que abre en t[i] («{»): [(clave, inicio de la clave, inicio del valor, fin del valor)]
	y el índice de «}»."""
	out = []
	i = _saltar_blancos(t, i + 1)
	if t[i] == "}":
		return out, i
	while True:
		k = i
		clave, i = _DEC.raw_decode(t, i)
		i = _saltar_blancos(t, i)
		assert t[i] == ":"
		ini = _saltar_blancos(t, i + 1)
		_, fin = _DEC.raw_decode(t, ini)
		out.append((clave, k, ini, fin))
		i = _saltar_blancos(t, fin)
		if t[i] == "}":
			return out, i
		assert t[i] == ","
		i = _saltar_blancos(t, i + 1)


def _elementos(t: str, i: int) -> tuple[list[tuple[int, int]], int]:
	"""Los elementos de la lista JSON que abre en t[i] («[»): [(inicio, fin)] y el índice de «]»."""
	out = []
	i = _saltar_blancos(t, i + 1)
	if t[i] == "]":
		return out, i
	while True:
		_, fin = _DEC.raw_decode(t, i)
		out.append((i, fin))
		i = _saltar_blancos(t, fin)
		if t[i] == "]":
			return out, i
		assert t[i] == ","
		i = _saltar_blancos(t, i + 1)


def _volcar(valor, sangria: str, en_linea: bool = False) -> str:
	"""Un valor con el estilo de los archivos (json.dumps con indent=1), sangrado para ir dentro de su contenedor."""
	if en_linea:
		return json.dumps(valor, ensure_ascii=False)
	return json.dumps(valor, ensure_ascii=False, indent=1).replace("\n", "\n" + sangria)


def _empalmar_objeto(t: str, i: int, nuevos: dict, en_linea: bool = False) -> str:
	"""Reescribe el objeto que abre en t[i]: los miembros de «nuevos» se sustituyen donde estén o se añaden al final;
	el texto de los demás se copia tal cual."""
	miembros, cierre = _miembros(t, i)
	sangria = t[i + 1:miembros[0][1]] if miembros else "\n "
	final = t[miembros[-1][3]:cierre] if miembros else "\n"
	partes = []
	hechos = set()
	for clave, k, ini, fin in miembros:
		if clave in nuevos:
			partes.append(json.dumps(clave, ensure_ascii=False) + ": " + _volcar(nuevos[clave], sangria[1:], en_linea))
			hechos.add(clave)
		else:
			partes.append(t[k:fin])
	for clave, valor in nuevos.items():
		if clave not in hechos:
			partes.append(json.dumps(clave, ensure_ascii=False) + ": " + _volcar(valor, sangria[1:], en_linea))
	return t[:i + 1] + sangria + ("," + sangria).join(partes) + final + t[cierre:]


def _leer(ruta: Path) -> tuple[str, bool]:
	t = ruta.read_bytes().decode("utf-8")
	return t.replace("\r\n", "\n"), "\r\n" in t


def _escribir(ruta: Path, t: str, crlf: bool) -> bool:
	"""Escribe solo si cambia algo; respeta el fin de línea que tuviera el archivo."""
	nuevo = (t.replace("\n", "\r\n") if crlf else t).encode("utf-8")
	if ruta.read_bytes() == nuevo:
		return False
	ruta.write_bytes(nuevo)
	return True


# ------------------------------------------------------------------ construcción de las entradas
def _arma(armas: dict, ident, fuente, familia, nacion, nombre, desc, sonido, recarga, cambios) -> dict:
	d = copy.deepcopy(armas[fuente])
	cambios = dict(cambios)
	for k in cambios.pop("_quitar", []):
		d.pop(k, None)
	d.update(cambios)
	d["nombre"] = nombre
	d["descripcion"] = desc
	d["base"] = familia
	d["nacion"] = nacion
	if sonido:
		d["sonido"] = sonido
	if recarga:
		d["sonido_recarga"] = recarga
	return d


def _vehiculo(vehs: dict, ident, fuente, hueco, nacion, nombre, desc, cambios) -> dict:
	d = copy.deepcopy(vehs[fuente])
	cambios = copy.deepcopy(cambios)
	por_asiento = cambios.pop("armas_asiento", {})
	d.update(cambios)
	for i, armas in por_asiento.items():
		d["asientos"][int(i)]["armas"] = list(armas)
	d["nombre"] = nombre
	d["descripcion"] = desc
	d["base"] = vehs[hueco].get("base", hueco)
	d["modelo"] = hueco
	d["nacion"] = nacion
	return d


def main() -> int:
	# Las fuentes se leen del archivo ya escrito, pero nunca son entradas de esta herramienta: el resultado no depende
	# de si ya se había ejecutado antes.
	propias_a = {x[0] for x in A}
	propias_v = {x[0] for x in V}
	t_armas, crlf_a = _leer(DATOS / "armas.json")
	t_vehs, crlf_v = _leer(DATOS / "vehiculos.json")
	t_nac, crlf_n = _leer(DATOS / "naciones.json")
	t_prog, crlf_p = _leer(DATOS / "progresion.json")
	t_cat, crlf_c = _leer(CATALOGO)
	armas = json.loads(t_armas)
	vehs = json.loads(t_vehs)

	nuevas_a = {}
	for (ident, fuente, *resto) in A:
		assert fuente not in propias_a, fuente
		nuevas_a[ident] = _arma(armas, ident, fuente, *resto)
		# Un identificador que ya usa otra nación no es nuestro: no se pisa.
		assert armas.get(ident, nuevas_a[ident]).get("nacion") == nuevas_a[ident]["nacion"], f"{ident} ya existe y no es de esta herramienta"
	nuevos_v = {}
	for (ident, fuente, *resto) in V:
		assert fuente not in propias_v, fuente
		nuevos_v[ident] = _vehiculo(vehs, ident, fuente, *resto)
		assert vehs.get(ident, nuevos_v[ident]).get("nacion") == nuevos_v[ident]["nacion"], f"{ident} ya existe y no es de esta herramienta"

	# Comprobaciones: todo lo que se nombra existe.
	todas_a = {**armas, **nuevas_a}
	todos_v = {**vehs, **nuevos_v}
	for n, d in NACIONES.items():
		for fam, lista in d["armas"].items():
			for a in lista:
				assert a in todas_a, (n, fam, a)
		for hueco, v in d["vehiculos"].items():
			assert v is None or v in todos_v, (n, hueco, v)
	for ident, d in nuevos_v.items():
		for asiento in d["asientos"]:
			for a in asiento["armas"]:
				assert a in todas_a, (ident, a)
	for n, lista in RANGOS.items():
		assert len(lista) == 9, n

	cambios = []
	if _escribir(DATOS / "armas.json", _empalmar_objeto(t_armas, t_armas.index("{"), nuevas_a), crlf_a):
		cambios.append("armas.json")
	if _escribir(DATOS / "vehiculos.json", _empalmar_objeto(t_vehs, t_vehs.index("{"), nuevos_v), crlf_v):
		cambios.append("vehiculos.json")
	if _escribir(DATOS / "naciones.json", _empalmar_objeto(t_nac, t_nac.index("{"), NACIONES), crlf_n):
		cambios.append("naciones.json")
	# progresion.json: solo el objeto «rangos», con cada lista en una línea como las demás.
	miembros, _ = _miembros(t_prog, t_prog.index("{"))
	ini_rangos = next(ini for clave, _k, ini, fin in miembros if clave == "rangos")
	if _escribir(DATOS / "progresion.json", _empalmar_objeto(t_prog, ini_rangos, RANGOS, en_linea=True), crlf_p):
		cambios.append("progresion.json")
	# catalogo.json: la lista «sonidos»; cada sonido propio se sustituye donde esté o se añade al final.
	miembros, _ = _miembros(t_cat, t_cat.index("{"))
	ini_lista = next(ini for clave, _k, ini, fin in miembros if clave == "sonidos")
	elementos, cierre = _elementos(t_cat, ini_lista)
	sangria = t_cat[ini_lista + 1:elementos[0][0]]
	propios = {e["clave"]: e for e in S}
	partes, hechos = [], set()
	for ini, fin in elementos:
		clave = json.loads(t_cat[ini:fin]).get("clave")
		if clave in propios:
			partes.append(_volcar(propios[clave], sangria[1:]))
			hechos.add(clave)
		else:
			partes.append(t_cat[ini:fin])
	partes += [_volcar(e, sangria[1:]) for e in S if e["clave"] not in hechos]
	t_cat2 = t_cat[:ini_lista + 1] + sangria + ("," + sangria).join(partes) + t_cat[elementos[-1][1]:cierre] + t_cat[cierre:]
	if _escribir(CATALOGO, t_cat2, crlf_c):
		cambios.append("catalogo.json")

	print(f"Armas: {len(A)}. Vehículos: {len(V)}. Naciones: {len(NACIONES)}. Rangos: {len(RANGOS)}. Sonidos: {len(S)}.")
	print("Archivos cambiados:", ", ".join(cambios) if cambios else "ninguno (ya estaba todo al día)")
	return 0


if __name__ == "__main__":
	sys.exit(main())
