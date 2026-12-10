r"""Arsenal histórico de la Segunda Guerra Mundial: naciones, armas, vehículos y sus sonidos.

Uso: .venv\Scripts\python.exe herramientas\datos_segunda_guerra.py

Escribe data/datos/naciones.json y añade (o actualiza) en data/datos/armas.json y data/datos/vehiculos.json las armas
y los vehículos de cada nación, y en data/sonidos/catalogo.json las claves de sonido nuevas. Cada arma o vehículo
histórico parte de uno genérico («base») y cambia solo lo que lo distingue: así el juego, los bots y el sonido saben
siempre a qué familia pertenece. Lo que ya está en los JSON y este archivo no define no se toca.

Las cifras son de juego: respetan el orden y las proporciones reales (cadencia, cargador, alcance, blindaje y velocidad,
según adjuntos/investigacion_segunda_guerra.md) pero están ajustadas para que las partidas sean jugables.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "datos"
CATALOGO = RAIZ / "data" / "sonidos" / "catalogo.json"

# ------------------------------------------------------------------ armas genéricas nuevas
GENERICAS = {
	"escopeta": {"nombre": "Escopeta de corredera", "descripcion": "Escopeta de combate: nueve perdigones por disparo, devastadora a pocos metros e inútil de lejos.",
				 "arquetipo": "escopeta", "modo": "bala", "daño": 15, "perdigones": 9, "alcance": 38, "cadencia": 1.1, "cargador": 6, "reserva": 30,
				 "recarga": 4.2, "dispersion": 3.2, "daño_vehiculo": 2, "blindaje_1": 0.0, "blindaje_2": 0.0, "sonido": "disparo_escopeta",
				 "sonido_recarga": "recarga_escopeta", "caida": 0.9},
	"lanzallamas": {"nombre": "Lanzallamas", "descripcion": "Lanza un chorro de fuego a unos 25 metros: quema a quien esté delante aunque se esconda en un búnker. Poco combustible.",
					"arquetipo": "lanzallamas", "modo": "llama", "daño": 9, "alcance": 25, "cono": 9, "cadencia": 10, "cargador": 80, "reserva": 80,
					"recarga": 5.0, "dispersion": 0, "daño_vehiculo": 3, "blindaje_1": 0.3, "blindaje_2": 0.05, "automatica": True,
					"sonido": "lanzallamas", "sonido_recarga": "recarga_lanzallamas"},
	"mortero": {"nombre": "Mortero ligero", "descripcion": "Dispara en parábola por encima de muros y setos. Apunta solo a la distancia del enemigo más cercano que tengas delante; si no hay ninguno, a 120 metros.",
				"arquetipo": "mortero", "modo": "mortero", "daño": 150, "radio": 9, "alcance": 320, "alcance_min": 40, "cadencia": 0.45, "cargador": 1,
				"reserva": 12, "recarga": 2.0, "dispersion": 6, "velocidad": 0, "gravedad": 1.0, "daño_vehiculo": 220, "blindaje_1": 0.7, "blindaje_2": 0.25,
				"sonido": "disparo_mortero", "sonido_recarga": "recarga_mortero", "sonido_explosion": "explosion_mortero"},
	"ametralladora_apoyo": {"nombre": "Ametralladora de apoyo", "descripcion": "Ametralladora de cinta: mucho fuego y mucha munición, pero solo es precisa agachado o tumbado.",
							"arquetipo": "ametralladora", "modo": "bala", "daño": 26, "alcance": 260, "cadencia": 9, "cargador": 100, "reserva": 300,
							"recarga": 6.0, "dispersion": 3.2, "daño_vehiculo": 6, "blindaje_1": 0.15, "blindaje_2": 0.0, "automatica": True,
							"sonido": "disparo_ametralladora", "sonido_recarga": "recarga_cinta", "caida": 0.5, "emplazada": True},
}

VEHICULOS_GENERICOS = {
	"tanque_pesado": {"base": "tanque", "nombre": "Tanque pesado", "descripcion": "Blindaje grueso y cañón grande; lento y difícil de mover.",
					  "vida": 1350, "velocidad_max": 8, "aceleracion": 1.8, "giro": 26, "radio": 3.8, "alto": 3.0, "reaparicion": 90, "motor": "motor_tanque_pesado",
					  "armas_asiento": {0: ["canon_88", "ametralladora_vehiculo"]}},
	"lanzacohetes_movil": {"base": "artilleria", "nombre": "Lanzacohetes múltiple", "descripcion": "Camión con una batería de cohetes: dispara una salva en abanico muy lejos.",
						   "categoria": "tierra", "locomocion": "rueda", "vida": 380, "blindaje": 0, "velocidad_max": 16, "marcha_atras": 5, "aceleracion": 3.5,
						   "giro": 40, "radio": 3.2, "alto": 3.0, "reaparicion": 90, "motor": "motor_camion", "pendiente_max": 28,
						   "asientos": [{"nombre": "conductor y artillero", "armas": ["cohetes_salva"], "torreta": True, "indirecto": True, "protegido": True},
										{"nombre": "acompañante", "armas": [], "propias": True}]},
}

# ------------------------------------------------------------------ armas de cada nación
# (id, base, nacion, nombre, descripcion, sonido, sonido_recarga, cambios)
A = [
	# --- Estados Unidos (y Cuerpo de Marines)
	("m1_garand", "fusil", "eeuu", "M1 Garand", "Fusil semiautomático de ocho balas. Cuando se vacía expulsa el peine con un «ping» metálico inconfundible.",
	 "disparo_garand", "recarga_garand", {"daño": 50, "cadencia": 2.2, "cargador": 8, "reserva": 64, "recarga": 2.2, "dispersion": 0.7, "sonido_vacio": "garand_ping"}),
	("m1_carbine", "carabina", "eeuu", "Carabina M1", "Carabina ligera de quince balas: rápida de manejar y de poco retroceso.",
	 "disparo_carabina", "recarga_subfusil", {}),
	("thompson", "subfusil", "eeuu", "Subfusil Thompson M1A1", "El «Tommy gun»: calibre 45, pesado, de ritmo grave y contundente. Cargador de treinta.",
	 "disparo_thompson", "recarga_subfusil", {"daño": 21, "cadencia": 11, "cargador": 30, "reserva": 180, "alcance": 85}),
	("m3_grease_gun", "subfusil", "eeuu", "Subfusil M3 «Grease Gun»", "Subfusil barato de chapa estampada: dispara despacio, unas 450 balas por minuto, y es muy fácil de controlar.",
	 "disparo_m3", "recarga_subfusil", {"daño": 21, "cadencia": 7.5, "cargador": 30, "reserva": 180, "dispersion": 2.0, "alcance": 85}),
	("bar_m1918", "ametralladora", "eeuu", "Fusil automático Browning BAR", "Fusil automático de veinte balas, calibre 30: potente y preciso, pero pesado.",
	 "disparo_bar", "recarga_ametralladora", {"daño": 30, "cadencia": 8, "cargador": 20, "reserva": 160, "alcance": 210, "dispersion": 1.8}),
	("springfield_m1903a4", "precision", "eeuu", "Springfield M1903A4", "Fusil de cerrojo con visor de 2,5 aumentos, el de los tiradores estadounidenses.",
	 "disparo_springfield", "recarga_cerrojo", {}),
	("colt_m1911", "pistola", "eeuu", "Pistola Colt M1911", "Pistola del calibre 45 con siete balas: golpe seco y grave.",
	 "disparo_colt", "recarga_pistola", {"daño": 32, "cargador": 7, "cadencia": 3.0}),
	("winchester_m1897", "escopeta", "eeuu", "Escopeta Winchester M1897", "La «escopeta de trinchera» de corredera, con sus cinco cartuchos de perdigones.",
	 "disparo_escopeta", "recarga_escopeta", {"cargador": 5}),
	("hdm_silenciada", "pistola_silenciada", "eeuu", "Pistola High Standard HDM", "Pistola del calibre 22 con silenciador de la OSS: apenas un chasquido.", "disparo_silenciado", "recarga_pistola", {}),
	("bazooka", "antitanque", "eeuu", "Bazuca M1A1", "Lanzacohetes de 60 milímetros: un siseo largo y el cohete vuela recto contra el blindaje.",
	 "disparo_bazooka", "recarga_lanzacohetes", {}),
	("mk2", "granada", "eeuu", "Granada Mk 2", "La granada «piña» de fragmentación, con su mecha de unos cuatro segundos.", "granada_lanzar", "", {"mecha": 4.0}),
	("browning_m1919", "ametralladora_apoyo", "eeuu", "Ametralladora Browning M1919A4", "Ametralladora de cinta del calibre 30, de unas 500 balas por minuto.",
	 "disparo_browning", "recarga_cinta", {"cadencia": 8.5}),
	("mortero_m2", "mortero", "eeuu", "Mortero M2 de 60 milímetros", "Mortero ligero de compañía: el proyectil sale con un golpe hueco y cae silbando.", "disparo_mortero", "recarga_mortero", {}),
	("lanzallamas_m2", "lanzallamas", "eeuu", "Lanzallamas M2", "Lanzallamas de mochila de los marines, imprescindible contra los búnkeres del Pacífico.", "lanzallamas", "recarga_lanzallamas", {}),
	("m2_browning_50", "ametralladora_vehiculo", "eeuu", "Ametralladora Browning M2 del calibre 50", "La «Ma Deuce»: ametralladora pesada de vehículos y emplazamientos.",
	 "disparo_browning_50", "recarga_cinta", {"daño": 30, "cadencia": 8.5, "daño_vehiculo": 12, "blindaje_1": 0.3}),
	# --- Reino Unido y la Commonwealth
	("lee_enfield_no4", "fusil", "reino_unido", "Lee-Enfield n.º 4", "Fusil de cerrojo de diez balas con el cerrojo más rápido de la guerra: el «minuto loco» de los británicos.",
	 "disparo_lee_enfield", "recarga_cerrojo", {"cargador": 10, "reserva": 60, "cadencia": 1.2}),
	("sten_mk2", "subfusil", "reino_unido", "Subfusil Sten Mk II", "Subfusil sencillo de tubo y chapa, de 9 milímetros: traqueteo seco y metálico.",
	 "disparo_sten", "recarga_subfusil", {"daño": 18, "cadencia": 9, "cargador": 32, "dispersion": 2.8}),
	("thompson_uk", "subfusil", "reino_unido", "Subfusil Thompson M1928", "El Thompson de los comandos y del desierto, con cargador de veinte.",
	 "disparo_thompson", "recarga_subfusil", {"daño": 21, "cadencia": 12, "cargador": 20, "reserva": 160}),
	("bren", "ametralladora", "reino_unido", "Fusil ametrallador Bren", "Ametralladora ligera de cargador curvo por arriba: precisa, fiable y de ritmo regular.",
	 "disparo_bren", "recarga_ametralladora", {"daño": 28, "cadencia": 8, "cargador": 30, "reserva": 180, "dispersion": 1.5, "alcance": 220}),
	("lee_enfield_t", "precision", "reino_unido", "Lee-Enfield n.º 4 Mk I (T)", "El Lee-Enfield de tirador, con visor de 3 aumentos y cargador de diez.",
	 "disparo_lee_enfield", "recarga_cerrojo", {"cargador": 10, "reserva": 40}),
	("webley_mk4", "pistola", "reino_unido", "Revólver Webley Mk IV", "Revólver de seis balas que se carga rompiendo el arma por la mitad.", "disparo_revolver", "recarga_revolver",
	 {"cargador": 6, "cadencia": 2.2, "recarga": 2.6, "daño": 34}),
	("de_lisle", "carabina", "reino_unido", "Carabina silenciosa De Lisle", "Carabina de cerrojo integralmente silenciada de los comandos: casi no se oye a diez metros.",
	 "disparo_silenciado", "recarga_cerrojo", {"daño": 60, "cadencia": 0.9, "cargador": 11, "reserva": 44, "silenciada": True, "dispersion": 0.6}),
	("welrod", "pistola_silenciada", "reino_unido", "Pistola Welrod", "Pistola de cerrojo silenciada del servicio secreto británico.", "disparo_silenciado", "recarga_pistola",
	 {"cadencia": 1.2, "daño": 40, "cargador": 8}),
	("piat", "antitanque", "reino_unido", "PIAT", "Lanzador de muelle: un golpe metálico fuerte en vez de un siseo, y la granada vuela más lenta y curva.",
	 "disparo_piat", "recarga_piat", {"velocidad": 70, "gravedad": 0.6, "recarga": 4.5}),
	("mills_36", "granada", "reino_unido", "Granada Mills n.º 36", "La granada de fragmentación británica, con su palanca que salta al lanzarla.", "granada_lanzar", "", {}),
	("vickers", "ametralladora_apoyo", "reino_unido", "Ametralladora Vickers", "Ametralladora pesada refrigerada por agua: puede disparar horas sin parar con un ritmo pausado.",
	 "disparo_vickers", "recarga_cinta", {"cadencia": 7.5, "dispersion": 2.8}),
	("mortero_2_pulgadas", "mortero", "reino_unido", "Mortero de 2 pulgadas", "El mortero ligero de pelotón británico.", "disparo_mortero", "recarga_mortero", {"radio": 8}),
	("lanzallamas_wasp", "lanzallamas", "reino_unido", "Lanzallamas portátil n.º 2", "El lanzallamas de mochila británico, el «salvavidas» por su depósito en forma de rosco.",
	 "lanzallamas", "recarga_lanzallamas", {}),
	("vickers_montada", "ametralladora_vehiculo", "reino_unido", "Ametralladora Besa", "Ametralladora de los carros británicos.", "disparo_vickers", "recarga_cinta", {"cadencia": 9}),
	# --- Unión Soviética
	("mosin_nagant", "fusil", "urss", "Mosin-Nagant 91/30", "Fusil de cerrojo largo y duro de cinco balas, el arma de millones de soldados soviéticos.",
	 "disparo_mosin", "recarga_cerrojo", {"daño": 58}),
	("svt_40", "carabina", "urss", "Fusil semiautomático SVT-40", "Fusil semiautomático de diez balas, potente y con un freno de boca ruidoso.",
	 "disparo_semiauto", "recarga_cerrojo", {"daño": 46, "cadencia": 2.0, "cargador": 10, "reserva": 60, "alcance": 230}),
	("ppsh_41", "subfusil", "urss", "Subfusil PPSh-41", "El «pepechá»: cargador de tambor de 71 balas y cerca de mil disparos por minuto, un zumbido continuo.",
	 "disparo_ppsh", "recarga_tambor", {"daño": 16, "cadencia": 15, "cargador": 71, "reserva": 213, "recarga": 3.4, "dispersion": 3.0}),
	("pps_43", "subfusil", "urss", "Subfusil PPS-43", "Subfusil de chapa de Leningrado: ligero, de 35 balas y ritmo más contenido que el PPSh.",
	 "disparo_ppsh", "recarga_subfusil", {"daño": 17, "cadencia": 11, "cargador": 35, "reserva": 175}),
	("dp_28", "ametralladora", "urss", "Ametralladora ligera DP-28", "La «tocadiscos», por su cargador plano de 47 balas encima del arma.",
	 "disparo_dp28", "recarga_tambor", {"daño": 28, "cadencia": 9, "cargador": 47, "reserva": 141, "recarga": 4.0}),
	("mosin_pu", "precision", "urss", "Mosin-Nagant con visor PU", "El fusil de los grandes tiradores soviéticos de Stalingrado.", "disparo_mosin", "recarga_cerrojo", {"daño": 98}),
	("tokarev_tt33", "pistola", "urss", "Pistola Tokarev TT-33", "Pistola de ocho balas de cartucho rápido y estampido agudo.", "disparo_pistola", "recarga_pistola", {"daño": 30}),
	("nagant_bramit", "pistola_silenciada", "urss", "Revólver Nagant con silenciador Bramit", "Revólver de siete balas cuyo cilindro sella el gas: el único revólver silenciable.",
	 "disparo_silenciado", "recarga_revolver", {"cargador": 7, "cadencia": 1.8}),
	("ptrd_41", "antitanque", "urss", "Fusil antitanque PTRD-41", "Fusil de un tiro de 14,5 milímetros: un estampido enorme que perfora blindajes ligeros y medios de lejos.",
	 "disparo_ptrd", "recarga_cerrojo", {"modo": "bala", "daño": 120, "alcance": 400, "cadencia": 0.5, "cargador": 1, "reserva": 30, "recarga": 2.6,
										"dispersion": 0.3, "daño_vehiculo": 150, "blindaje_1": 0.9, "blindaje_2": 0.25, "caida": 0.4}),
	("f1_limonka", "granada", "urss", "Granada F-1", "La «limonka», granada defensiva de fragmentación de mucho alcance.", "granada_lanzar", "", {"radio": 9}),
	("maxim_1910", "ametralladora_apoyo", "urss", "Ametralladora Maxim 1910", "Ametralladora pesada de ruedas y escudo, refrigerada por agua, de ritmo constante.",
	 "disparo_maxim", "recarga_cinta", {"cadencia": 9.5}),
	("mortero_rm38", "mortero", "urss", "Mortero de 50 milímetros RM-38", "Mortero ligero de compañía soviético.", "disparo_mortero", "recarga_mortero", {"radio": 8}),
	("lanzallamas_rokS3", "lanzallamas", "urss", "Lanzallamas ROKS-3", "Lanzallamas de mochila disimulado como un fusil.", "lanzallamas", "recarga_lanzallamas", {}),
	("dt_montada", "ametralladora_vehiculo", "urss", "Ametralladora DT", "Ametralladora de los carros soviéticos, con cargador de tambor.", "disparo_dp28", "recarga_tambor", {}),
	# --- Alemania
	("kar98k", "fusil", "alemania", "Mauser Kar98k", "El fusil de cerrojo alemán de cinco balas: estampido seco y el chasquido del cerrojo Mauser.",
	 "disparo_kar98k", "recarga_cerrojo", {}),
	("gewehr_43", "carabina", "alemania", "Fusil semiautomático Gewehr 43", "Fusil semiautomático de diez balas con cargador extraíble.",
	 "disparo_semiauto", "recarga_ametralladora", {"daño": 46, "cadencia": 2.0, "cargador": 10, "reserva": 60, "alcance": 230}),
	("mp40", "subfusil", "alemania", "Subfusil MP 40", "Subfusil de 9 milímetros de unas 500 balas por minuto, con su traqueteo regular y metálico.",
	 "disparo_mp40", "recarga_subfusil", {"daño": 18, "cadencia": 8.5, "cargador": 32, "dispersion": 2.2}),
	("stg44", "ametralladora", "alemania", "Fusil de asalto StG 44", "El primer fusil de asalto: treinta balas de cartucho intermedio, ráfagas controlables.",
	 "disparo_stg44", "recarga_ametralladora", {"daño": 26, "cadencia": 9.5, "cargador": 30, "reserva": 180, "alcance": 190, "dispersion": 1.7}),
	("mg42_ligera", "ametralladora", "alemania", "Ametralladora MG 42 con bípode", "La «sierra de Hitler»: 1.200 balas por minuto, un desgarro continuo que no se parece a nada.",
	 "disparo_mg42", "recarga_cinta", {"daño": 24, "cadencia": 18, "cargador": 50, "reserva": 200, "recarga": 4.5, "dispersion": 2.8, "emplazada": True}),
	("kar98k_zf", "precision", "alemania", "Kar98k con visor ZF 39", "El Mauser de tirador con visor de cuatro aumentos.", "disparo_kar98k", "recarga_cerrojo", {}),
	("walther_p38", "pistola", "alemania", "Pistola Walther P38", "Pistola de doble acción de ocho balas de 9 milímetros.", "disparo_luger", "recarga_pistola", {}),
	("luger_p08", "pistola", "alemania", "Pistola Luger P08", "La pistola de rodillera articulada, codiciada como recuerdo por todos los ejércitos.", "disparo_luger", "recarga_pistola", {"daño": 29}),
	("walther_ppk_s", "pistola_silenciada", "alemania", "Walther PPK con silenciador", "Pistola pequeña de oficial con silenciador.", "disparo_silenciado", "recarga_pistola", {"cargador": 7}),
	("panzerschreck", "antitanque", "alemania", "Panzerschreck", "El «terror de los tanques»: lanzacohetes de 88 milímetros con escudo, más potente que la bazuca.",
	 "disparo_bazooka", "recarga_lanzacohetes", {"daño_vehiculo": 360, "blindaje_2": 1.0, "recarga": 4.0}),
	("panzerfaust", "antitanque", "alemania", "Panzerfaust", "Lanzagranadas desechable de un solo tiro: corto alcance y una carga hueca que perfora cualquier tanque.",
	 "disparo_panzerfaust", "recarga_lanzacohetes", {"daño_vehiculo": 380, "blindaje_2": 1.0, "alcance": 60, "velocidad": 45, "gravedad": 0.8,
													  "cargador": 1, "reserva": 3, "recarga": 2.5}),
	("stielhandgranate", "granada", "alemania", "Granada de mango M24", "La granada alemana de mango de madera: se lanza más lejos pero tiene menos metralla.",
	 "granada_lanzar", "", {"velocidad": 20, "radio": 7, "mecha": 4.5}),
	("mg42_apoyo", "ametralladora_apoyo", "alemania", "Ametralladora MG 42 sobre trípode", "La MG 42 en su trípode con alza: fuego preciso y continuo a mucha distancia.",
	 "disparo_mg42", "recarga_cinta", {"cadencia": 18, "daño": 25, "dispersion": 2.6, "alcance": 300}),
	("granatwerfer_34", "mortero", "alemania", "Mortero Granatwerfer 34", "Mortero de 81 milímetros, famoso por su precisión.", "disparo_mortero", "recarga_mortero", {"radio": 11, "daño": 170, "dispersion": 4}),
	("flammenwerfer_41", "lanzallamas", "alemania", "Lanzallamas Flammenwerfer 41", "Lanzallamas de mochila alemán de dos depósitos.", "lanzallamas", "recarga_lanzallamas", {}),
	("mg34_montada", "ametralladora_vehiculo", "alemania", "Ametralladora MG 34", "Ametralladora de los carros y nidos alemanes, de cadencia muy alta.", "disparo_mg42", "recarga_cinta",
	 {"cadencia": 14, "daño": 24}),
	# --- Japón
	("arisaka_99", "fusil", "japon", "Arisaka Tipo 99", "Fusil de cerrojo japonés de cinco balas, del calibre 7,7.", "disparo_arisaka", "recarga_cerrojo", {}),
	("arisaka_44", "carabina", "japon", "Carabina Arisaka Tipo 44", "Carabina de caballería con bayoneta plegable incorporada.", "disparo_arisaka", "recarga_cerrojo",
	 {"daño": 50, "cadencia": 1.0, "cargador": 5, "reserva": 45, "alcance": 200}),
	("type_100", "subfusil", "japon", "Subfusil Tipo 100", "El único subfusil japonés de la guerra, escaso y de cartucho débil.", "disparo_type100", "recarga_subfusil",
	 {"daño": 16, "cadencia": 9, "cargador": 30}),
	("type_99_lmg", "ametralladora", "japon", "Ametralladora ligera Tipo 99", "Ametralladora ligera de cargador curvo, precisa y de ritmo lento.", "disparo_type99", "recarga_ametralladora",
	 {"daño": 28, "cadencia": 7.5, "cargador": 30, "reserva": 180, "dispersion": 1.4, "alcance": 220}),
	("arisaka_97", "precision", "japon", "Arisaka Tipo 97 de tirador", "Fusil de tirador de calibre 6,5: casi sin fogonazo ni humo, muy difícil de localizar.",
	 "disparo_arisaka_tirador", "recarga_cerrojo", {"daño": 88, "ruido": 250}),
	("nambu_14", "pistola", "japon", "Pistola Nambu Tipo 14", "Pistola de ocho balas de 8 milímetros, de disparo flojo.", "disparo_nambu", "recarga_pistola", {"daño": 24}),
	("nambu_silenciada", "pistola_silenciada", "japon", "Pistola Tipo 94 con silenciador", "Pistola pequeña de oficial con silenciador improvisado.", "disparo_silenciado", "recarga_pistola", {"cargador": 6}),
	("type_97_at", "antitanque", "japon", "Fusil antitanque Tipo 97", "Enorme fusil semiautomático de 20 milímetros: estampido brutal y eficaz solo contra blindajes ligeros.",
	 "disparo_ptrd", "recarga_ametralladora", {"modo": "bala", "daño": 120, "alcance": 350, "cadencia": 1.0, "cargador": 7, "reserva": 28, "recarga": 4.5,
											   "dispersion": 0.5, "daño_vehiculo": 140, "blindaje_1": 0.8, "blindaje_2": 0.15, "caida": 0.4}),
	("type_97_granada", "granada", "japon", "Granada Tipo 97", "Granada que se activa golpeando la espoleta contra el casco o una piedra.", "granada_lanzar", "", {"mecha": 4.5}),
	("type_92_hmg", "ametralladora_apoyo", "japon", "Ametralladora pesada Tipo 92", "El «pájaro carpintero»: ametralladora de peines con un ritmo lento y entrecortado.",
	 "disparo_type92", "recarga_cinta", {"cadencia": 7, "cargador": 30, "reserva": 270, "recarga": 3.0, "daño": 30}),
	("type_89_mortero", "mortero", "japon", "Lanzagranadas Tipo 89", "El mal llamado «mortero de rodilla»: se apoya en el suelo y lanza granadas a 200 metros.",
	 "disparo_mortero_ligero", "recarga_mortero", {"alcance": 220, "radio": 7, "daño": 120, "cadencia": 0.7}),
	("type_100_lanzallamas", "lanzallamas", "japon", "Lanzallamas Tipo 100", "Lanzallamas de mochila japonés.", "lanzallamas", "recarga_lanzallamas", {}),
	("type_97_montada", "ametralladora_vehiculo", "japon", "Ametralladora Tipo 97", "Ametralladora de los carros y nidos japoneses.", "disparo_type92", "recarga_cinta", {"cadencia": 8}),
	# --- Italia
	("carcano_91_38", "fusil", "italia", "Carcano M91/38", "Fusil de cerrojo italiano de seis balas.", "disparo_carcano", "recarga_cerrojo", {"cargador": 6, "daño": 52}),
	("beretta_mab38", "subfusil", "italia", "Subfusil Beretta MAB 38", "Subfusil muy bien acabado, preciso y apreciado por todos los bandos.", "disparo_mp40", "recarga_subfusil",
	 {"daño": 19, "cadencia": 10, "cargador": 40, "reserva": 200, "dispersion": 2.0}),
	("breda_30", "ametralladora", "italia", "Ametralladora ligera Breda 30", "Ametralladora ligera de cargador fijo que se llena con peines: lenta de recargar.",
	 "disparo_breda", "recarga_ametralladora", {"daño": 26, "cadencia": 8, "cargador": 20, "reserva": 160, "recarga": 4.5}),
	("carcano_tirador", "precision", "italia", "Carcano con visor", "El Carcano de tirador.", "disparo_carcano", "recarga_cerrojo", {"daño": 90}),
	("beretta_m1934", "pistola", "italia", "Pistola Beretta M1934", "Pistola pequeña y fiable de siete balas.", "disparo_pistola", "recarga_pistola", {"cargador": 7, "daño": 24}),
	("solothurn_s18", "antitanque", "italia", "Fusil antitanque Solothurn S-18/1000", "Fusil antitanque de 20 milímetros, enorme y semiautomático.",
	 "disparo_ptrd", "recarga_ametralladora", {"modo": "bala", "daño": 120, "alcance": 350, "cadencia": 1.0, "cargador": 10, "reserva": 30, "recarga": 4.5,
											   "dispersion": 0.5, "daño_vehiculo": 145, "blindaje_1": 0.8, "blindaje_2": 0.15, "caida": 0.4}),
	("srcm_35", "granada", "italia", "Granada SRCM 35", "La «diablo rojo», pequeña granada ofensiva de percusión.", "granada_lanzar", "", {"radio": 6, "daño": 100}),
	("breda_37", "ametralladora_apoyo", "italia", "Ametralladora pesada Breda 37", "Ametralladora pesada de peines rígidos de veinte balas.", "disparo_breda", "recarga_cinta",
	 {"cadencia": 7.5, "cargador": 40, "reserva": 240}),
	("brixia_35", "mortero", "italia", "Mortero Brixia 35", "Mortero ligero de 45 milímetros.", "disparo_mortero_ligero", "recarga_mortero", {"radio": 6, "daño": 110, "alcance": 260}),
	("breda_38_montada", "ametralladora_vehiculo", "italia", "Ametralladora Breda 38", "Ametralladora de los carros italianos.", "disparo_breda", "recarga_cinta", {}),
	# --- Cañones de carros y piezas
	("canon_37", "canon_tanque", "", "Cañón de 37 milímetros", "Cañón ligero de carro.", "canon_ligero", "recarga_canon",
	 {"daño": 95, "radio": 3, "velocidad": 240, "recarga": 2.2, "daño_vehiculo": 200, "blindaje_1": 0.9, "blindaje_2": 0.35}),
	("canon_47", "canon_tanque", "", "Cañón de 47 milímetros", "Cañón ligero de carro, eficaz contra blindados ligeros.", "canon_ligero", "recarga_canon",
	 {"daño": 105, "radio": 3.5, "velocidad": 230, "recarga": 2.6, "daño_vehiculo": 220, "blindaje_1": 0.95, "blindaje_2": 0.45}),
	("canon_57", "canon_tanque", "", "Cañón de 57 milímetros de baja velocidad", "Cañón corto de apoyo a la infantería: buen explosivo, poca perforación.", "canon_ligero", "recarga_canon",
	 {"daño": 125, "radio": 5, "velocidad": 160, "recarga": 2.8, "daño_vehiculo": 210, "blindaje_1": 0.9, "blindaje_2": 0.4}),
	("canon_6_libras", "canon_tanque", "", "Cañón de 6 libras", "Cañón británico de 57 milímetros de alta velocidad.", "canon_tanque", "recarga_canon",
	 {"daño": 120, "velocidad": 260, "recarga": 3.0, "daño_vehiculo": 270, "blindaje_2": 0.75}),
	("canon_75", "canon_tanque", "", "Cañón de 75 milímetros", "El cañón medio de los carros de la mitad de la guerra.", "canon_tanque", "recarga_canon", {}),
	("canon_76", "canon_tanque", "", "Cañón de 76 milímetros", "Cañón de carro de alta velocidad.", "canon_tanque", "recarga_canon",
	 {"daño": 140, "velocidad": 250, "daño_vehiculo": 310, "blindaje_2": 0.85}),
	("canon_75_largo", "canon_tanque", "", "Cañón largo de 75 milímetros", "Cañón de tubo largo y altísima velocidad, el del Panther.", "canon_tanque", "recarga_canon",
	 {"daño": 150, "velocidad": 300, "dispersion": 0.2, "daño_vehiculo": 340, "blindaje_2": 0.95}),
	("canon_85", "canon_tanque", "", "Cañón de 85 milímetros", "El cañón del T-34/85.", "canon_tanque", "recarga_canon",
	 {"daño": 155, "velocidad": 260, "daño_vehiculo": 330, "blindaje_2": 0.9}),
	("canon_88", "canon_tanque", "", "Cañón de 88 milímetros", "El temido 88: perfora cualquier carro aliado a gran distancia.", "canon_pesado", "recarga_canon",
	 {"daño": 170, "radio": 6, "velocidad": 300, "recarga": 4.2, "dispersion": 0.2, "daño_vehiculo": 380, "blindaje_2": 1.0}),
	("canon_90", "canon_tanque", "", "Cañón de 90 milímetros", "El cañón del Pershing, capaz de enfrentarse a los Tiger.", "canon_pesado", "recarga_canon",
	 {"daño": 165, "radio": 6, "velocidad": 290, "recarga": 4.0, "daño_vehiculo": 370, "blindaje_2": 1.0}),
	("canon_122", "canon_tanque", "", "Cañón de 122 milímetros", "El enorme cañón del IS-2: dispara despacio pero cada impacto es demoledor.", "canon_pesado", "recarga_canon",
	 {"daño": 230, "radio": 8, "velocidad": 250, "cadencia": 0.12, "recarga": 7.5, "reserva": 28, "daño_vehiculo": 480, "blindaje_2": 1.0}),
	("canon_20mm", "canon_antiaereo", "", "Cañón automático de 20 milímetros", "Cañón ligero automático de autoametralladoras y antiaéreos.", "canon_antiaereo", "recarga_canon",
	 {"daño": 40, "radio": 3, "cadencia": 6, "cargador": 20, "velocidad": 450, "daño_vehiculo": 55, "blindaje_1": 0.5, "blindaje_2": 0.1, "proximidad": 0}),
	("canon_flak_88", "canon_antiaereo", "", "Cañón Flak 36 de 88 milímetros", "El famoso 88 antiaéreo, también usado contra carros a bocajarro.", "canon_pesado", "recarga_canon",
	 {"daño": 170, "radio": 12, "cadencia": 0.33, "cargador": 1, "reserva": 60, "recarga": 3.0, "velocidad": 420, "daño_vehiculo": 380, "blindaje_1": 1.0,
	  "blindaje_2": 1.0, "proximidad": 18}),
	("cohetes_salva", "obus_artilleria", "", "Salva de cohetes", "Dieciséis cohetes que salen en pocos segundos con un aullido que se oye a kilómetros.", "cohetes_salva", "recarga_canon",
	 {"daño": 150, "radio": 13, "cadencia": 4, "cargador": 16, "reserva": 32, "recarga": 12.0, "dispersion": 2.5, "velocidad": 140, "automatica": True,
	  "sonido_explosion": "explosion_artilleria"}),
	("bombas_picado", "bombas", "", "Bomba de picado", "Una bomba pesada que se suelta al final del picado, muy precisa.", "bomba_suelta", "", {"cargador": 1, "reserva": 4, "daño": 300, "radio": 18}),
]

# ------------------------------------------------------------------ vehículos de cada nación
# (id, base, nacion, nombre, descripcion, cambios). «armas_asiento»: {índice de asiento: [armas]}.
V = [
	# Estados Unidos
	("willys_mb", "jeep", "eeuu", "Jeep Willys MB", "El jeep: ligero, ágil y con una ametralladora del calibre 30 en el soporte trasero.", {}),
	("m3_semioruga", "blindado", "eeuu", "Semioruga M3", "Transporte de tropas semioruga con ametralladora del calibre 50.", {}),
	("m4_sherman", "tanque", "eeuu", "M4 Sherman", "El carro medio aliado por excelencia: fiable, rápido de reparar y fabricado por decenas de miles.",
	 {"vida": 900, "velocidad_max": 13, "giro": 36, "armas_asiento": {0: ["canon_75", "ametralladora_vehiculo"]}}),
	("m4_sherman_76", "tanque", "eeuu", "M4A3E8 Sherman «Easy Eight»", "El Sherman tardío con cañón de 76 milímetros y suspensión mejorada.",
	 {"vida": 950, "velocidad_max": 13, "giro": 36, "armas_asiento": {0: ["canon_76", "ametralladora_vehiculo"]}}),
	("m26_pershing", "tanque_pesado", "eeuu", "M26 Pershing", "Carro pesado estadounidense de 1945 con cañón de 90 milímetros.",
	 {"vida": 1200, "velocidad_max": 10, "armas_asiento": {0: ["canon_90", "ametralladora_vehiculo"]}}),
	("m10_wolverine", "tanque", "eeuu", "Cazacarros M10 Wolverine", "Cazacarros de torreta abierta: buen cañón y poco blindaje.",
	 {"vida": 720, "blindaje": 1, "velocidad_max": 14, "armas_asiento": {0: ["canon_76", "ametralladora_vehiculo"]}}),
	("p51_mustang", "caza", "eeuu", "P-51 Mustang", "Caza de escolta de largo alcance con motor Merlin.", {"velocidad_max": 140}),
	("p47_thunderbolt", "caza", "eeuu", "P-47 Thunderbolt", "Caza bombardero pesado y robusto de motor radial: el azote de las columnas alemanas.",
	 {"velocidad_max": 132, "vida": 320, "giro": 54, "motor": "motor_caza_radial"}),
	("b25_mitchell", "bombardero", "eeuu", "B-25 Mitchell", "Bombardero medio bimotor.", {"vida": 500}),
	("lcvp", "lancha", "eeuu", "Lancha LCVP «Higgins»", "La lancha de desembarco de rampa delantera: treinta y seis hombres hasta la orilla.", {}),
	("fletcher", "destructor", "eeuu", "Destructor clase Fletcher", "Destructor estadounidense con cinco cañones de 127 milímetros.", {}),
	("bofors_40", "antiaereo", "eeuu", "Cañón antiaéreo Bofors de 40 milímetros", "El antiaéreo de los aliados: «pom, pom, pom» a dos disparos por segundo.", {}),
	("m2a1_105", "artilleria", "eeuu", "Obús M2A1 de 105 milímetros", "La pieza de artillería divisionaria estadounidense.", {}),
	("nido_m1919", "ametralladora_fija", "eeuu", "Nido de ametralladora estadounidense", "Ametralladora del calibre 50 tras sacos terreros.", {}),
	# Cuerpo de Marines (Pacífico)
	("f4u_corsair", "caza", "usmc", "F4U Corsair", "Caza de alas de gaviota invertida, rápido y robusto; los japoneses lo llamaban «la muerte silbante».",
	 {"velocidad_max": 136, "vida": 300, "motor": "motor_caza_radial"}),
	("f6f_hellcat", "caza", "usmc", "F6F Hellcat", "Caza embarcado robusto de motor radial, el gran rival del Zero.", {"velocidad_max": 130, "vida": 320, "motor": "motor_caza_radial"}),
	("sbd_dauntless", "bombardero", "usmc", "SBD Dauntless", "Bombardero en picado embarcado: el que hundió cuatro portaaviones japoneses en Midway.",
	 {"vida": 360, "velocidad_max": 105, "giro": 48, "motor": "motor_caza_radial", "asientos": [
		 {"nombre": "piloto", "armas": ["canon_caza", "bombas_picado"], "protegido": True},
		 {"nombre": "artillero de cola", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True, "mira_atras": True}]}),
	("lvt_amtrac", "lancha", "usmc", "Tractor anfibio LVT", "El «amtrac» de orugas: cruza el arrecife de coral que deja varadas a las lanchas.",
	 {"vida": 480, "velocidad_max": 9, "calado": 0.5}),
	# Reino Unido
	("universal_carrier", "blindado", "reino_unido", "Universal Carrier", "Pequeño transporte de orugas con un Bren: el vehículo blindado más fabricado de la guerra.",
	 {"vida": 480, "velocidad_max": 16, "radio": 2.6, "alto": 1.6, "asientos": [
		 {"nombre": "conductor", "armas": [], "protegido": True},
		 {"nombre": "ametrallador", "armas": ["bren_montada"], "torreta": True},
		 {"nombre": "pasajero 1", "armas": [], "propias": True},
		 {"nombre": "pasajero 2", "armas": [], "propias": True}]}),
	("cromwell", "tanque", "reino_unido", "Cromwell", "Carro de crucero británico, el más rápido de su tiempo.",
	 {"vida": 820, "velocidad_max": 17, "giro": 40, "armas_asiento": {0: ["canon_75", "ametralladora_vehiculo"]}}),
	("sherman_firefly", "tanque", "reino_unido", "Sherman Firefly", "Sherman británico con el cañón de 17 libras, el único carro aliado capaz de matar Tiger a distancia en 1944.",
	 {"vida": 880, "velocidad_max": 12, "armas_asiento": {0: ["canon_88", "ametralladora_vehiculo"]}}),
	("crusader", "tanque", "reino_unido", "Crusader", "Carro de crucero del desierto: rápido y poco blindado.",
	 {"vida": 650, "blindaje": 1, "velocidad_max": 16, "armas_asiento": {0: ["canon_6_libras", "ametralladora_vehiculo"]}}),
	("matilda_ii", "tanque", "reino_unido", "Matilda II", "La «reina del desierto»: lentísima y casi inmune a los cañones de 1940.",
	 {"vida": 1100, "velocidad_max": 7, "armas_asiento": {0: ["canon_47", "ametralladora_vehiculo"]}}),
	("churchill", "tanque_pesado", "reino_unido", "Churchill", "Carro de infantería pesadísimo y lento que trepa por cualquier ladera.",
	 {"vida": 1250, "velocidad_max": 7, "pendiente_max": 40, "armas_asiento": {0: ["canon_75", "ametralladora_vehiculo"]}}),
	("spitfire", "caza", "reino_unido", "Supermarine Spitfire", "El caza de la batalla de Inglaterra: ágil y con el sonido del motor Merlin.", {"giro": 66, "vida": 240, "velocidad_max": 135}),
	("hurricane", "caza", "reino_unido", "Hawker Hurricane", "Caza robusto que derribó más aviones que el Spitfire en 1940.", {"giro": 60, "vida": 270, "velocidad_max": 122}),
	("mosquito", "bombardero", "reino_unido", "De Havilland Mosquito", "Bombardero rápido de madera: tan veloz que casi no necesita defensa.",
	 {"vida": 380, "velocidad_max": 128, "giro": 50, "asientos": [
		 {"nombre": "piloto", "armas": ["canon_caza", "bombas"], "protegido": True},
		 {"nombre": "navegante", "armas": [], "protegido": True}]}),
	("lca", "lancha", "reino_unido", "Lancha LCA", "Lancha de asalto británica, baja y con cubierta blindada.", {"vida": 400}),
	("destructor_tribal", "destructor", "reino_unido", "Destructor clase Tribal", "Destructor británico de la Marina Real.", {}),
	("bofors_40_uk", "antiaereo", "reino_unido", "Cañón antiaéreo Bofors de 40 milímetros", "El antiaéreo ligero británico.", {}),
	("qf_25_libras", "artilleria", "reino_unido", "Obús de 25 libras", "La pieza de campaña británica, de fuego rápido y preciso.", {}),
	("nido_vickers", "ametralladora_fija", "reino_unido", "Nido de ametralladora Vickers", "Ametralladora Vickers tras sacos terreros.", {}),
	# URSS
	("gaz_67", "jeep", "urss", "GAZ-67", "El todoterreno soviético, duro y sencillo.", {"velocidad_max": 22}),
	("zis_5", "blindado", "urss", "Camión ZiS-5", "Camión de tres toneladas que lleva a la infantería al frente. No tiene blindaje.",
	 {"locomocion": "rueda", "blindaje": 0, "vida": 360, "velocidad_max": 17, "motor": "motor_camion", "asientos": [
		 {"nombre": "conductor", "armas": [], "protegido": True},
		 {"nombre": "pasajero 1", "armas": [], "propias": True}, {"nombre": "pasajero 2", "armas": [], "propias": True},
		 {"nombre": "pasajero 3", "armas": [], "propias": True}, {"nombre": "pasajero 4", "armas": [], "propias": True},
		 {"nombre": "pasajero 5", "armas": [], "propias": True}]}),
	("t34_85", "tanque", "urss", "T-34/85", "El T-34 con torreta grande y cañón de 85 milímetros.",
	 {"vida": 950, "velocidad_max": 15, "giro": 38, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_85", "ametralladora_vehiculo"]}}),
	("t34_76", "tanque", "urss", "T-34/76", "El carro que sorprendió a los alemanes en 1941: blindaje inclinado, orugas anchas y motor diésel.",
	 {"vida": 900, "velocidad_max": 15, "giro": 38, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_76", "ametralladora_vehiculo"]}}),
	("kv1", "tanque_pesado", "urss", "KV-1", "Carro pesado soviético de 1941, casi invulnerable para los cañones alemanes de entonces.",
	 {"vida": 1300, "velocidad_max": 8, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_76", "ametralladora_vehiculo"]}}),
	("is2", "tanque_pesado", "urss", "IS-2", "El carro pesado de la ofensiva final, con su cañón de 122 milímetros.",
	 {"vida": 1350, "velocidad_max": 9, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_122", "ametralladora_vehiculo"]}}),
	("su76", "tanque", "urss", "SU-76", "Cañón autopropulsado ligero de casamata abierta.",
	 {"vida": 600, "blindaje": 1, "velocidad_max": 12, "armas_asiento": {0: ["canon_76"]}}),
	("katiusha", "lanzacohetes_movil", "urss", "Katiusha BM-13", "El «órgano de Stalin»: camión con dieciséis cohetes que aúllan al salir.", {}),
	("yak_9", "caza", "urss", "Yak-9", "Caza soviético ligero y muy maniobrable a baja altura.", {"giro": 66, "vida": 240}),
	("il2", "bombardero", "urss", "Ilyushin Il-2 Shturmovik", "El avión de ataque blindado, el «tanque volador»: bombas, cañones y un artillero de cola.",
	 {"vida": 620, "blindaje": 1, "velocidad_max": 95, "giro": 44, "asientos": [
		 {"nombre": "piloto", "armas": ["canon_caza", "bombas"], "protegido": True},
		 {"nombre": "artillero de cola", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True, "mira_atras": True}]}),
	("antiaereo_61k", "antiaereo", "urss", "Cañón antiaéreo 61-K de 37 milímetros", "Antiaéreo automático soviético.", {}),
	("zis3", "artilleria", "urss", "Cañón divisionario ZiS-3", "Cañón de 76 milímetros, ligero y preciso; también antitanque.", {}),
	("nido_maxim", "ametralladora_fija", "urss", "Nido de ametralladora Maxim", "Una Maxim con su escudo tras los sacos.", {}),
	# Alemania
	("kubelwagen", "jeep", "alemania", "Kübelwagen", "El coche ligero alemán, con su motor bóxer refrigerado por aire.", {"velocidad_max": 22, "motor": "motor_kubelwagen"}),
	("sdkfz_251", "blindado", "alemania", "Semioruga Sd.Kfz. 251", "El «Hanomag»: transporte semioruga de la infantería alemana con una MG 34.", {}),
	("panzer_iv", "tanque", "alemania", "Panzer IV", "El caballo de batalla de los blindados alemanes, con cañón largo de 75 milímetros.",
	 {"vida": 870, "velocidad_max": 11, "armas_asiento": {0: ["canon_75", "ametralladora_vehiculo"]}}),
	("panzer_iii", "tanque", "alemania", "Panzer III", "El carro medio alemán de comienzos de la guerra.",
	 {"vida": 780, "velocidad_max": 12, "armas_asiento": {0: ["canon_47", "ametralladora_vehiculo"]}}),
	("panther", "tanque", "alemania", "Panther", "Carro medio con cañón largo de 75 y blindaje frontal inclinado: quizá el mejor de la guerra.",
	 {"vida": 1150, "velocidad_max": 12, "motor": "motor_tanque_pesado", "armas_asiento": {0: ["canon_75_largo", "ametralladora_vehiculo"]}}),
	("stug_iii", "tanque", "alemania", "StuG III", "Cañón de asalto sin torreta: el cañón solo apunta hacia donde mira el casco.",
	 {"vida": 900, "velocidad_max": 11, "alto": 2.2, "asientos": [
		 {"nombre": "jefe y artillero", "armas": ["canon_75", "ametralladora_vehiculo"], "protegido": True},
		 {"nombre": "cargador", "armas": ["ametralladora_vehiculo"], "torreta": True}]}),
	("tiger_i", "tanque_pesado", "alemania", "Tiger I", "El carro pesado más temido: cañón de 88 milímetros y blindaje de 100.",
	 {"vida": 1400, "velocidad_max": 8, "armas_asiento": {0: ["canon_88", "ametralladora_vehiculo"]}}),
	("king_tiger", "tanque_pesado", "alemania", "Tiger II", "El «Tigre Real», 68 toneladas: casi inmune de frente y muy lento.",
	 {"vida": 1600, "velocidad_max": 7, "giro": 22, "armas_asiento": {0: ["canon_88", "ametralladora_vehiculo"]}}),
	("bf109", "caza", "alemania", "Messerschmitt Bf 109", "El caza alemán de toda la guerra, con motor de inyección.", {"giro": 62, "velocidad_max": 135}),
	("fw190", "caza", "alemania", "Focke-Wulf Fw 190", "Caza de motor radial, robusto y muy armado.", {"giro": 60, "velocidad_max": 136, "vida": 290, "motor": "motor_caza_radial"}),
	("ju87_stuka", "bombardero", "alemania", "Junkers Ju 87 Stuka", "Bombardero en picado con sirena: al picar aúlla como una trompeta.",
	 {"vida": 380, "velocidad_max": 95, "giro": 46, "sirena": "sirena_stuka", "asientos": [
		 {"nombre": "piloto", "armas": ["canon_caza", "bombas_picado"], "protegido": True},
		 {"nombre": "artillero de cola", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True, "mira_atras": True}]}),
	("ju88", "bombardero", "alemania", "Junkers Ju 88", "Bombardero medio bimotor, polivalente.", {"vida": 500}),
	("lancha_alemana", "lancha", "alemania", "Lancha de asalto", "Lancha de desembarco de los zapadores alemanes.", {}),
	("destructor_aleman", "destructor", "alemania", "Destructor clase 1936", "Destructor de la marina alemana.", {}),
	("flak_38", "antiaereo", "alemania", "Flak 38 de 20 milímetros", "Antiaéreo ligero de tiro muy rápido.",
	 {"asientos": [{"nombre": "artillero", "armas": ["canon_20mm"], "torreta": True}]}),
	("flak_88", "antiaereo", "alemania", "Flak 36 de 88 milímetros", "El 88: antiaéreo pesado y el mejor cañón antitanque de la guerra.",
	 {"vida": 520, "radio": 2.2, "asientos": [{"nombre": "artillero", "armas": ["canon_flak_88"], "torreta": True}]}),
	("lefh_18", "artilleria", "alemania", "Obús leFH 18 de 105 milímetros", "La pieza divisionaria alemana.", {}),
	("nebelwerfer", "artilleria", "alemania", "Nebelwerfer", "Lanzacohetes de seis tubos: los aliados lo llamaban «Moaning Minnie» por su gemido.",
	 {"asientos": [{"nombre": "artillero", "armas": ["cohetes_salva"], "torreta": True, "indirecto": True}]}),
	("nido_mg42", "ametralladora_fija", "alemania", "Nido de MG 42", "Una MG 42 sobre trípode tras sacos terreros.",
	 {"asientos": [{"nombre": "ametrallador", "armas": ["mg42_apoyo"], "torreta": True}]}),
	# Japón
	("kurogane", "jeep", "japon", "Kurogane Tipo 95", "Coche de reconocimiento japonés.", {"velocidad_max": 21}),
	("type1_hoha", "blindado", "japon", "Semioruga Tipo 1 Ho-Ha", "Transporte semioruga japonés.", {}),
	("type97_chiha", "tanque", "japon", "Tipo 97 Chi-Ha", "Carro medio japonés: ligero, de blindaje fino y cañón corto.",
	 {"vida": 600, "blindaje": 1, "velocidad_max": 11, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_57", "ametralladora_vehiculo"]}}),
	("type97_shinhoto", "tanque_pesado", "japon", "Tipo 97 Shinhoto Chi-Ha", "El Chi-Ha con torreta nueva y cañón de 47 milímetros de alta velocidad.",
	 {"vida": 700, "blindaje": 1, "velocidad_max": 11, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_47", "ametralladora_vehiculo"]}}),
	("type95_hago", "tanque", "japon", "Tipo 95 Ha-Go", "Carro ligero japonés, muy rápido y poco protegido.",
	 {"vida": 480, "blindaje": 1, "velocidad_max": 13, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_37", "ametralladora_vehiculo"]}}),
	("a6m_zero", "caza", "japon", "Mitsubishi A6M Zero", "El caza embarcado japonés: el más ágil del Pacífico, pero sin blindaje.",
	 {"giro": 74, "vida": 190, "velocidad_max": 126, "motor": "motor_caza_radial"}),
	("ki43", "caza", "japon", "Nakajima Ki-43 Hayabusa", "El caza del ejército japonés, ligerísimo.", {"giro": 72, "vida": 180, "velocidad_max": 120, "motor": "motor_caza_radial"}),
	("d3a_val", "bombardero", "japon", "Aichi D3A Val", "Bombardero en picado embarcado de Pearl Harbor.",
	 {"vida": 330, "velocidad_max": 100, "giro": 48, "motor": "motor_caza_radial", "asientos": [
		 {"nombre": "piloto", "armas": ["canon_caza", "bombas_picado"], "protegido": True},
		 {"nombre": "artillero de cola", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True, "mira_atras": True}]}),
	("b5n_kate", "bombardero", "japon", "Nakajima B5N Kate", "Bombardero torpedero y de nivel embarcado.", {"vida": 380}),
	("daihatsu", "lancha", "japon", "Lancha Daihatsu", "La lancha de desembarco japonesa de rampa, la que inspiró a las aliadas.", {}),
	("kagero", "destructor", "japon", "Destructor clase Kagero", "Destructor japonés rápido y bien armado.", {}),
	("type96_25", "antiaereo", "japon", "Antiaéreo Tipo 96 de 25 milímetros", "El antiaéreo automático japonés.",
	 {"asientos": [{"nombre": "artillero", "armas": ["canon_20mm"], "torreta": True}]}),
	("type91_105", "artilleria", "japon", "Obús Tipo 91 de 105 milímetros", "Obús de campaña japonés.", {}),
	("nido_type92", "ametralladora_fija", "japon", "Búnker con ametralladora Tipo 92", "Un nido de troncos de cocotero y arena con una Tipo 92.",
	 {"vida": 330, "asientos": [{"nombre": "ametrallador", "armas": ["type_92_hmg"], "torreta": True}]}),
	# Italia
	("fiat_508", "jeep", "italia", "Fiat 508 CM Coloniale", "Coche ligero militar italiano.", {"velocidad_max": 21}),
	("ab41", "blindado", "italia", "Autoametralladora AB 41", "Blindado de ruedas con torreta y cañón de 20 milímetros.",
	 {"locomocion": "rueda", "vida": 520, "velocidad_max": 20, "punto_aparicion": False, "asientos": [
		 {"nombre": "conductor", "armas": [], "protegido": True},
		 {"nombre": "artillero", "armas": ["canon_20mm", "ametralladora_vehiculo"], "torreta": True, "protegido": True}]}),
	("m13_40", "tanque", "italia", "Carro M13/40", "El carro medio italiano del desierto, remachado y poco blindado.",
	 {"vida": 620, "blindaje": 1, "velocidad_max": 9, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_47", "ametralladora_vehiculo"]}}),
	("macchi_c202", "caza", "italia", "Macchi C.202 Folgore", "Caza italiano elegante y veloz.", {"giro": 64, "vida": 240}),
	("sm79", "bombardero", "italia", "Savoia-Marchetti SM.79", "El «Sparviero», bombardero trimotor.", {"vida": 460}),
	("breda_20_65", "antiaereo", "italia", "Antiaéreo Breda de 20 milímetros", "Antiaéreo ligero italiano.",
	 {"asientos": [{"nombre": "artillero", "armas": ["canon_20mm"], "torreta": True}]}),
	("obice_75_18", "artilleria", "italia", "Obús de 75/18", "Obús de montaña italiano.", {}),
	("nido_breda", "ametralladora_fija", "italia", "Nido de ametralladora Breda", "Una Breda 37 tras sacos terreros.", {}),
]

# El arma montada del Universal Carrier.
A.append(("bren_montada", "ametralladora_vehiculo", "reino_unido", "Bren montado", "El Bren en el soporte del carrier.", "disparo_bren", "recarga_ametralladora",
		  {"cadencia": 8, "cargador": 30, "reserva": 300, "daño": 28}))

NACIONES = {
	"eeuu": {"nombre": "Estados Unidos", "ejercito": "Ejército de los Estados Unidos", "gentilicio": "estadounidenses", "bando": "aliados",
			 "descripcion": "Infantería con el fusil semiautomático M1 Garand, carros Sherman, bazucas y una aviación y artillería abundantísimas.",
			 "grito": "clamor_eeuu", "idioma_gritos": "en"},
	"usmc": {"nombre": "Cuerpo de Marines", "ejercito": "Cuerpo de Marines de los Estados Unidos", "gentilicio": "marines", "bando": "aliados",
			 "descripcion": "Las tropas de asalto anfibio del Pacífico: Garand, BAR, lanzallamas, tractores anfibios y cazas Corsair.",
			 "copia": "eeuu", "grito": "clamor_eeuu", "idioma_gritos": "en"},
	"reino_unido": {"nombre": "Reino Unido", "ejercito": "Ejército Británico y de la Commonwealth", "gentilicio": "británicos", "bando": "aliados",
					"descripcion": "Lee-Enfield de diez balas, el fusil ametrallador Bren, el PIAT, carros Cromwell y Churchill y los cazas Spitfire.",
					"grito": "clamor_uk", "idioma_gritos": "en"},
	"urss": {"nombre": "Unión Soviética", "ejercito": "Ejército Rojo", "gentilicio": "soviéticos", "bando": "aliados",
			 "descripcion": "Masas de infantería con el subfusil PPSh-41, el T-34, los Katiusha y una artillería enorme.",
			 "grito": "clamor_urss", "idioma_gritos": "ru"},
	"alemania": {"nombre": "Alemania", "ejercito": "Wehrmacht", "gentilicio": "alemanes", "bando": "eje",
				 "descripcion": "La ametralladora MG 42, el fusil de asalto StG 44, el Panzerfaust, los carros Panther y Tiger y el Stuka.",
				 "grito": "clamor_alemania", "idioma_gritos": "de"},
	"japon": {"nombre": "Japón", "ejercito": "Ejército Imperial Japonés", "gentilicio": "japoneses", "bando": "eje",
			  "descripcion": "Fusiles Arisaka, ametralladoras Tipo 92, lanzagranadas de rodilla, búnkeres ocultos en la selva y el caza Zero.",
			  "grito": "clamor_japon", "idioma_gritos": "ja"},
	"italia": {"nombre": "Italia", "ejercito": "Regio Esercito", "gentilicio": "italianos", "bando": "eje",
			   "descripcion": "Fusil Carcano, subfusil Beretta, ametralladoras Breda y carros M13/40 en el desierto.",
			   "grito": "clamor_italia", "idioma_gritos": "it"},
}

# Variantes que solo sirven en el Pacífico para los marines.
VEHICULOS_USMC = {"caza": "f4u_corsair", "bombardero": "sbd_dauntless", "lancha": "lvt_amtrac"}

# ------------------------------------------------------------------ sonidos nuevos del catálogo
S = [
	# (clave, grupo, descripción, receta, params, variantes, respaldo, bucle)
	("disparo_garand", "Armas", "Disparo del M1 Garand: estampido seco y potente del calibre 30.", "disparo_rifle", {"duracion": 1.2, "lufs": -14.0, "tono": 0.0}, 3, "disparo_fusil", False),
	("garand_ping", "Armas", "El «ping» del peine del M1 Garand al salir despedido cuando se vacía.", "ping metálico agudo de un clip de acero que rebota", {"duracion": 0.6, "lufs": -18.0}, 2, "casquillo", False),
	("recarga_garand", "Armas", "Recarga del Garand: el peine de ocho balas entra y el cerrojo se cierra de golpe.", "recarga de fusil semiautomático con clip y cierre del cerrojo", {"duracion": 1.6, "lufs": -18.0}, 1, "recarga_fusil", False),
	("disparo_thompson", "Armas", "Ráfaga grave y contundente del Thompson del calibre 45.", "disparo_subfusil", {"duracion": 0.5, "lufs": -14.0, "tono": -0.25}, 3, "disparo_subfusil", False),
	("disparo_m3", "Armas", "Disparo lento y sordo del subfusil M3.", "disparo_subfusil", {"duracion": 0.5, "lufs": -15.0, "tono": -0.4}, 2, "disparo_subfusil", False),
	("disparo_bar", "Armas", "Disparo pesado del fusil automático BAR.", "disparo_rifle", {"duracion": 0.9, "lufs": -14.0, "tono": -0.1}, 3, "disparo_ametralladora", False),
	("disparo_springfield", "Armas", "Estampido del Springfield de tirador, con eco largo.", "disparo_rifle", {"duracion": 2.0, "lufs": -13.0}, 2, "disparo_precision", False),
	("disparo_colt", "Armas", "Disparo grave de la Colt del calibre 45.", "disparo_pistola", {"duracion": 0.7, "lufs": -15.0, "tono": -0.3}, 3, "disparo_pistola", False),
	("disparo_escopeta", "Armas", "Escopetazo: un estallido ancho y grave de perdigones.", "disparo de escopeta de corredera, estampido ancho", {"duracion": 1.2, "lufs": -13.0}, 3, "disparo_fusil", False),
	("recarga_escopeta", "Armas", "Corredera de la escopeta: cartuchos que entran y el ¡clac-clac! de la corredera.", "carga de cartuchos y corredera de escopeta", {"duracion": 2.0, "lufs": -18.0}, 1, "recarga_fusil", False),
	("disparo_bazooka", "Armas", "Salida del cohete de la bazuca o del Panzerschreck: un siseo con estampido.", "disparo_lanzacohetes", {"duracion": 1.5, "lufs": -13.0}, 2, "disparo_lanzacohetes", False),
	("disparo_browning", "Armas", "Ráfaga de la Browning M1919, de ritmo medio.", "disparo_ametralladora", {"duracion": 0.6, "lufs": -14.0, "tono": -0.1}, 3, "disparo_ametralladora_pesada", False),
	("disparo_browning_50", "Armas", "La ametralladora pesada del calibre 50: golpes graves y lentos.", "disparo_ametralladora", {"duracion": 0.8, "lufs": -13.0, "tono": -0.45}, 3, "disparo_ametralladora_pesada", False),
	("disparo_lee_enfield", "Armas", "Disparo del Lee-Enfield: estampido seco del calibre 303.", "disparo_rifle", {"duracion": 1.2, "lufs": -14.0, "tono": 0.1}, 3, "disparo_fusil", False),
	("disparo_sten", "Armas", "Traqueteo seco y metálico del Sten.", "disparo_subfusil", {"duracion": 0.4, "lufs": -15.0, "tono": 0.2}, 3, "disparo_subfusil", False),
	("disparo_bren", "Armas", "Disparo regular y preciso del Bren.", "disparo_ametralladora", {"duracion": 0.6, "lufs": -14.0, "tono": 0.05}, 3, "disparo_ametralladora", False),
	("disparo_revolver", "Armas", "Disparo del revólver Webley: estampido grave.", "disparo_pistola", {"duracion": 0.8, "lufs": -15.0, "tono": -0.2}, 2, "disparo_pistola", False),
	("recarga_revolver", "Armas", "Recarga del revólver: abrir, vaciar los casquillos y meter las balas una a una.", "recarga de revólver con casquillos que caen", {"duracion": 2.2, "lufs": -19.0}, 1, "recarga_pistola", False),
	("disparo_piat", "Armas", "El PIAT: un golpe metálico de muelle y un estampido.", "golpe metálico fuerte de muelle y estampido", {"duracion": 1.2, "lufs": -14.0}, 2, "disparo_lanzacohetes", False),
	("recarga_piat", "Armas", "Recarga del PIAT: tensar el muelle a pulso y meter la granada.", "muelle metálico que se tensa y chasquido", {"duracion": 2.4, "lufs": -19.0}, 1, "recarga_lanzacohetes", False),
	("disparo_vickers", "Armas", "Ráfaga pausada de la Vickers refrigerada por agua.", "disparo_ametralladora", {"duracion": 0.7, "lufs": -14.0, "tono": -0.2}, 3, "disparo_ametralladora_pesada", False),
	("disparo_mosin", "Armas", "Estampido largo y duro del Mosin-Nagant.", "disparo_rifle", {"duracion": 1.4, "lufs": -13.5, "tono": -0.05}, 3, "disparo_fusil", False),
	("disparo_semiauto", "Armas", "Disparo de fusil semiautomático con freno de boca.", "disparo_rifle", {"duracion": 1.0, "lufs": -14.0, "tono": 0.15}, 3, "disparo_carabina", False),
	("disparo_ppsh", "Armas", "El zumbido continuo del PPSh-41.", "disparo_subfusil", {"duracion": 0.35, "lufs": -15.0, "tono": 0.3}, 3, "disparo_subfusil", False),
	("recarga_tambor", "Armas", "Recarga de cargador de tambor: soltar el tambor, encajar el nuevo y montar.", "recarga de cargador de tambor metálico", {"duracion": 2.4, "lufs": -18.0}, 1, "recarga_subfusil", False),
	("disparo_dp28", "Armas", "Ráfaga de la ametralladora ligera DP-28.", "disparo_ametralladora", {"duracion": 0.6, "lufs": -14.0, "tono": 0.0}, 3, "disparo_ametralladora", False),
	("disparo_ptrd", "Armas", "El enorme estampido de un fusil antitanque de 14,5 o 20 milímetros.", "disparo de fusil antitanque, estampido enorme", {"duracion": 2.2, "lufs": -12.0}, 2, "disparo_precision", False),
	("disparo_maxim", "Armas", "Ráfaga constante de la ametralladora Maxim.", "disparo_ametralladora", {"duracion": 0.7, "lufs": -14.0, "tono": -0.15}, 3, "disparo_ametralladora_pesada", False),
	("disparo_kar98k", "Armas", "Estampido seco del Mauser Kar98k.", "disparo_rifle", {"duracion": 1.3, "lufs": -14.0, "tono": 0.05}, 3, "disparo_fusil", False),
	("disparo_mp40", "Armas", "Traqueteo regular y metálico del MP 40.", "disparo_subfusil", {"duracion": 0.45, "lufs": -15.0, "tono": 0.1}, 3, "disparo_subfusil", False),
	("disparo_stg44", "Armas", "Ráfaga del fusil de asalto StG 44.", "disparo_ametralladora", {"duracion": 0.55, "lufs": -14.5, "tono": 0.15}, 3, "disparo_ametralladora", False),
	("disparo_mg42", "Armas", "El desgarro de la MG 42: tan rápida que suena como una tela que se rasga.", "ráfaga de ametralladora muy rápida, como tela que se rasga", {"duracion": 0.35, "lufs": -13.0}, 3, "disparo_ametralladora_pesada", False),
	("disparo_luger", "Armas", "Disparo de pistola alemana de 9 milímetros.", "disparo_pistola", {"duracion": 0.6, "lufs": -15.0, "tono": 0.15}, 3, "disparo_pistola", False),
	("disparo_panzerfaust", "Armas", "Panzerfaust: un estallido sordo y una gran bocanada hacia atrás.", "disparo_lanzacohetes", {"duracion": 1.4, "lufs": -13.0, "tono": -0.3}, 2, "disparo_lanzacohetes", False),
	("disparo_arisaka", "Armas", "Disparo del Arisaka: estampido más agudo y corto.", "disparo_rifle", {"duracion": 1.1, "lufs": -14.5, "tono": 0.25}, 3, "disparo_fusil", False),
	("disparo_arisaka_tirador", "Armas", "Disparo del tirador japonés de 6,5: corto y difícil de localizar.", "disparo_rifle", {"duracion": 0.9, "lufs": -16.0, "tono": 0.4}, 2, "disparo_precision", False),
	("disparo_type100", "Armas", "Ráfaga del subfusil japonés Tipo 100, de cartucho débil.", "disparo_subfusil", {"duracion": 0.4, "lufs": -16.0, "tono": 0.35}, 3, "disparo_subfusil", False),
	("disparo_type99", "Armas", "Ráfaga lenta de la ametralladora ligera Tipo 99.", "disparo_ametralladora", {"duracion": 0.6, "lufs": -14.5, "tono": 0.2}, 3, "disparo_ametralladora", False),
	("disparo_type92", "Armas", "El «pájaro carpintero» Tipo 92: golpes lentos y entrecortados.", "disparo_ametralladora", {"duracion": 0.8, "lufs": -14.0, "tono": 0.1}, 3, "disparo_ametralladora_pesada", False),
	("disparo_nambu", "Armas", "Disparo flojo de la pistola Nambu.", "disparo_pistola", {"duracion": 0.5, "lufs": -16.0, "tono": 0.3}, 2, "disparo_pistola", False),
	("disparo_carcano", "Armas", "Disparo del Carcano.", "disparo_rifle", {"duracion": 1.1, "lufs": -14.5, "tono": 0.2}, 2, "disparo_fusil", False),
	("disparo_breda", "Armas", "Ráfaga de la Breda.", "disparo_ametralladora", {"duracion": 0.6, "lufs": -14.5, "tono": 0.1}, 2, "disparo_ametralladora", False),
	("recarga_cerrojo", "Armas", "Recarga con peine: el cerrojo se abre, las balas bajan del peine y el cerrojo se cierra.", "recarga de fusil de cerrojo con peine de balas", {"duracion": 2.4, "lufs": -18.0}, 1, "recarga_fusil", False),
	("recarga_cinta", "Armas", "Cambiar la cinta de una ametralladora: tapa que se abre, cinta metálica y montar.", "recarga de ametralladora de cinta, tapa metálica y cinta", {"duracion": 3.0, "lufs": -18.0}, 1, "recarga_ametralladora", False),
	("disparo_mortero", "Armas", "El «tunc» hueco de un proyectil de mortero que sale del tubo.", "disparo de mortero, golpe hueco de tubo", {"duracion": 1.2, "lufs": -14.0}, 3, "canon_artilleria", False),
	("disparo_mortero_ligero", "Armas", "Disparo del lanzagranadas ligero: un golpe seco y corto.", "disparo de mortero ligero, golpe corto", {"duracion": 0.9, "lufs": -15.0}, 2, "disparo_mortero", False),
	("recarga_mortero", "Armas", "Preparar el siguiente proyectil de mortero.", "proyectil metálico que se saca de una caja", {"duracion": 1.4, "lufs": -20.0}, 1, "recarga_canon", False),
	("silbido_mortero", "Armas", "Silbido de un proyectil de mortero que cae.", "silbido de proyectil de mortero que cae", {"duracion": 2.5, "lufs": -16.0}, 2, "obus_silbido", False),
	("explosion_mortero", "Armas", "Explosión de un proyectil de mortero.", "explosion_granada", {"duracion": 2.5, "lufs": -12.0, "tamano": 1.2}, 3, "explosion_granada", False),
	("lanzallamas", "Armas", "El rugido del lanzallamas: un chorro de fuego a presión.", "lanzallamas, rugido de fuego a presión", {"duracion": 0.6, "lufs": -14.0}, 2, "vehiculo_llamas", False),
	("recarga_lanzallamas", "Armas", "Cambiar el depósito del lanzallamas: válvulas y presión.", "válvula de gas y siseo de presión", {"duracion": 2.5, "lufs": -20.0}, 1, "recarga_canon", False),
	("fuego", "Armas", "Algo que arde cerca: crepitar de llamas.", "fuego crepitando", {"duracion": 2.0, "lufs": -18.0}, 1, "vehiculo_llamas", False),
	("canon_ligero", "Vehículos", "Cañón ligero de carro: un estampido corto y seco.", "canon_tanque", {"duracion": 1.8, "lufs": -13.0, "tono": 0.3}, 2, "canon_tanque", False),
	("canon_pesado", "Vehículos", "El estampido enorme de un cañón de 88 o más: hace temblar el aire.", "canon_tanque", {"duracion": 3.0, "lufs": -11.0, "tono": -0.3}, 2, "canon_tanque", False),
	("cohetes_salva", "Vehículos", "Salida de un cohete de una batería múltiple: un aullido creciente.", "cohete que despega aullando", {"duracion": 1.6, "lufs": -13.0}, 3, "disparo_lanzacohetes", False),
	("motor_tanque_diesel", "Vehículos", "Motor diésel de carro, como el del T-34: un ronroneo grave y áspero.", "motor diesel de tanque al ralentí", {"duracion": 4.0, "lufs": -18.0}, 1, "motor_tanque", True),
	("motor_tanque_pesado", "Vehículos", "Motor de carro pesado: un rugido profundo de gasolina con chirrido de orugas.", "motor de tanque pesado de gasolina", {"duracion": 4.0, "lufs": -17.0}, 1, "motor_tanque", True),
	("motor_kubelwagen", "Vehículos", "Motor bóxer refrigerado por aire del Kübelwagen: un traqueteo característico.", "motor boxer refrigerado por aire", {"duracion": 3.0, "lufs": -19.0}, 1, "motor_jeep", True),
	("motor_camion", "Vehículos", "Motor de camión militar.", "motor de camión militar antiguo", {"duracion": 3.0, "lufs": -19.0}, 1, "motor_jeep", True),
	("motor_caza_radial", "Vehículos", "Motor radial de avión, como el del Corsair o el Zero: un zumbido grave y pulsante.", "motor radial de avión", {"duracion": 4.0, "lufs": -17.0}, 1, "motor_caza", True),
	("sirena_stuka", "Vehículos", "La sirena del Stuka al picar: un aullido que sube y sube.", "sirena de avión en picado, aullido creciente", {"duracion": 4.0, "lufs": -14.0}, 1, "avion_pasada", True),
	("paso_nieve", "Movimiento", "Pasos sobre nieve: un crujido blando.", "pasos sobre nieve", {"duracion": 0.4, "lufs": -24.0}, 4, "paso_arena", False),
	("paso_barro", "Movimiento", "Pasos sobre barro: chapoteo pegajoso.", "pasos sobre barro", {"duracion": 0.4, "lufs": -24.0}, 4, "paso_tierra", False),
	("paso_escombros", "Movimiento", "Pasos sobre cascotes y cristales.", "pasos sobre escombros y cristales", {"duracion": 0.4, "lufs": -24.0}, 4, "paso_piedra", False),
	("amb_selva", "Ambiente", "Selva tropical: aves, insectos y hojas que gotean.", "selva tropical con aves e insectos", {"duracion": 20.0, "lufs": -26.0}, 1, "amb_bosque", True),
	("amb_nieve", "Ambiente", "Bosque nevado en invierno: viento frío entre pinos y silencio.", "viento invernal en un bosque nevado", {"duracion": 20.0, "lufs": -27.0}, 1, "amb_bosque", True),
	("amb_ruinas", "Ambiente", "Ciudad en ruinas: viento entre paredes rotas, cascotes que caen y fuegos lejanos.", "ciudad en ruinas con viento y escombros", {"duracion": 20.0, "lufs": -26.0}, 1, "amb_pueblo", True),
	("amb_montana", "Ambiente", "Montaña: viento en las laderas y eco.", "viento de montaña", {"duracion": 20.0, "lufs": -27.0}, 1, "amb_campo", True),
	("amb_volcan", "Ambiente", "Isla volcánica: olas pesadas y viento sobre arena negra.", "olas sobre playa volcánica y viento", {"duracion": 20.0, "lufs": -26.0}, 1, "amb_playa", True),
	("clamor_eeuu", "Voces", "Gritos de soldados estadounidenses o británicos al cargar.", "grupo de soldados gritando al atacar", {"duracion": 2.0, "lufs": -18.0}, 2, "", False),
	("clamor_uk", "Voces", "Gritos de soldados británicos al cargar.", "grupo de soldados gritando al atacar", {"duracion": 2.0, "lufs": -18.0}, 2, "", False),
	("clamor_urss", "Voces", "El «¡Urá!» de la infantería soviética al cargar.", "grupo de soldados gritando hurra al atacar", {"duracion": 2.5, "lufs": -18.0}, 2, "clamor_eeuu", False),
	("clamor_alemania", "Voces", "Órdenes y gritos de soldados alemanes.", "grupo de soldados gritando al atacar", {"duracion": 2.0, "lufs": -18.0}, 2, "clamor_eeuu", False),
	("clamor_japon", "Voces", "El «¡Banzai!» de la carga japonesa.", "grupo de soldados gritando banzai al cargar", {"duracion": 2.5, "lufs": -18.0}, 2, "clamor_eeuu", False),
	("clamor_italia", "Voces", "Gritos de soldados italianos.", "grupo de soldados gritando al atacar", {"duracion": 2.0, "lufs": -18.0}, 2, "clamor_eeuu", False),
]


def _arma(base_d: dict, base: str, nacion: str, nombre: str, desc: str, sonido: str, recarga: str, cambios: dict) -> dict:
	d = copy.deepcopy(base_d)
	d.update(cambios)
	d["nombre"] = nombre
	d["descripcion"] = desc
	d["base"] = base
	if nacion:
		d["nacion"] = nacion
	if sonido:
		d["sonido"] = sonido
	if recarga:
		d["sonido_recarga"] = recarga
	return d


def _vehiculo(gen: dict, base: str, nacion: str, nombre: str, desc: str, cambios: dict) -> dict:
	d = copy.deepcopy(gen)
	cambios = dict(cambios)
	por_asiento = cambios.pop("armas_asiento", {})
	d.update(cambios)
	for i, armas in por_asiento.items():
		d["asientos"][int(i)]["armas"] = list(armas)
	d["nombre"] = nombre
	d["descripcion"] = desc
	d["base"] = d.get("base", base) if base not in ("tanque_pesado", "lanzacohetes_movil") else gen.get("base", base)
	d["modelo"] = base
	if nacion:
		d["nacion"] = nacion
	return d


def main() -> int:
	armas = json.loads((DATOS / "armas.json").read_text(encoding="utf-8"))
	vehs = json.loads((DATOS / "vehiculos.json").read_text(encoding="utf-8"))
	for k, d in GENERICAS.items():
		armas[k] = {**armas.get(k, {}), **d}
	for (ident, base, nacion, nombre, desc, sonido, recarga, cambios) in A:
		armas[ident] = _arma(armas[base], base if "base" not in armas[base] else armas[base]["base"], nacion, nombre, desc, sonido, recarga, cambios)
	for k, d in VEHICULOS_GENERICOS.items():
		d = copy.deepcopy(d)
		base = d.pop("base")
		gen = copy.deepcopy(vehs[base])
		por_asiento = d.pop("armas_asiento", {})
		gen.update(d)
		for i, w in por_asiento.items():
			gen["asientos"][int(i)]["armas"] = list(w)
		gen["base"] = base
		vehs[k] = gen
	for (ident, base, nacion, nombre, desc, cambios) in V:
		gen = vehs[base]
		d = _vehiculo(gen, base, nacion, nombre, desc, cambios)
		d["base"] = gen.get("base", base)
		vehs[ident] = d
	# Naciones: qué arma y qué vehículo sustituye a cada genérico.
	naciones = {"_info": "Naciones de la Segunda Guerra Mundial. armas: arma genérica -> lista de armas de la nación (la primera es la de serie; "
						 "las demás se pueden elegir al aparecer); una lista vacía quita esa arma a la nación. vehiculos: vehículo genérico -> el de la nación. "
						 "copia: parte de otra nación y cambia solo lo que se diga. Cada equipo de un mapa dice su nación con «nacion» y puede cambiar vehículos con «vehiculos»."}
	for n, info in NACIONES.items():
		d = dict(info)
		fuente = d.get("copia", n)
		mapa_armas: dict = {}
		for (ident, base, nac, *_r) in A:
			if nac == fuente:
				mapa_armas.setdefault(base, []).append(ident)
		mapa_veh: dict = {}
		for (ident, base, nac, *_r) in V:
			if nac == fuente and base not in mapa_veh:
				mapa_veh[base] = ident
		if n == "usmc":
			mapa_veh.update(VEHICULOS_USMC)
		d.setdefault("era", "segunda_guerra")
		d["armas"] = mapa_armas

		d["vehiculos"] = mapa_veh
		d.pop("copia", None)
		naciones[n] = d
	# Las que no tienen arma de un tipo no la pueden elegir (ni lanzallamas ni escopeta salvo quien la tuvo).
	for n in naciones:
		if n.startswith("_"):
			continue
		for g in ("escopeta", "lanzallamas"):
			naciones[n]["armas"].setdefault(g, [])
	(DATOS / "armas.json").write_text(json.dumps(armas, ensure_ascii=False, indent=1), encoding="utf-8")
	(DATOS / "vehiculos.json").write_text(json.dumps(vehs, ensure_ascii=False, indent=1), encoding="utf-8")
	(DATOS / "naciones.json").write_text(json.dumps(naciones, ensure_ascii=False, indent=1), encoding="utf-8")
	# Catálogo de sonidos.
	cat = json.loads(CATALOGO.read_text(encoding="utf-8"))
	claves = {e["clave"]: e for e in cat["sonidos"]}
	categoria = {"Armas": "efectos", "Vehículos": "vehiculos", "Movimiento": "efectos", "Ambiente": "ambiente", "Voces": "efectos"}
	nuevas = 0
	for (clave, grupo, desc, receta, params, variantes, respaldo, bucle) in S:
		e = {"clave": clave, "categoria": categoria[grupo], "grupo": grupo, "bucle": bucle, "descripcion": desc, "receta": receta,
			 "params": params, "variantes": variantes}
		if respaldo and grupo != "Voces":
			e["respaldo"] = respaldo
		if grupo == "Voces":
			e["opcional"] = True                # sin grabación no suenan

		if clave in claves:
			claves[clave].update({k: v for k, v in e.items() if k not in ("receta", "params") or k not in claves[clave]})
		else:
			cat["sonidos"].append(e)
			claves[clave] = e
			nuevas += 1
	CATALOGO.write_text(json.dumps(cat, ensure_ascii=False, indent=1), encoding="utf-8")
	print(f"Armas: {len(A)} históricas + {len(GENERICAS)} genéricas. Vehículos: {len(V)} históricos + {len(VEHICULOS_GENERICOS)} genéricos. "
		  f"Naciones: {len(NACIONES)}. Sonidos nuevos en el catálogo: {nuevas}.")
	if "--sin-vietnam" not in sys.argv:
		import datos_vietnam                   # naciones.json se reescribe arriba: Vietnam va siempre detrás
		datos_vietnam.main()
	return 0



if __name__ == "__main__":
	sys.exit(main())
