r"""Arsenal de la guerra de Vietnam: cuatro ejércitos, sus armas, helicópteros, reactores, barcas, napalm y trampas.

Uso (después de datos_segunda_guerra.py, que reescribe naciones.json):

	.venv\Scripts\python.exe herramientas\datos_segunda_guerra.py
	.venv\Scripts\python.exe herramientas\datos_vietnam.py

Añade a data/datos/armas.json, vehiculos.json y naciones.json lo de Vietnam (era «vietnam») y al catálogo de sonidos
las claves nuevas. Como en la Segunda Guerra Mundial, cada arma o vehículo parte de uno genérico («base»).
Cifras de juego ajustadas a partir de adjuntos/investigacion_vietnam.md.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
from datos_segunda_guerra import CATALOGO, DATOS, _arma, _vehiculo  # noqa: E402

GENERICAS = {
	"lanzagranadas": {"nombre": "Lanzagranadas", "descripcion": "Lanza una granada de 40 milímetros en curva a unos 150 metros: estalla al tocar algo.",
					  "arquetipo": "lanzagranadas", "modo": "proyectil", "daño": 110, "radio": 6, "alcance": 300, "cadencia": 0.6, "cargador": 1,
					  "reserva": 18, "recarga": 2.2, "dispersion": 1.2, "velocidad": 60, "gravedad": 1.0, "daño_vehiculo": 90, "blindaje_1": 0.4,
					  "blindaje_2": 0.05, "sonido": "disparo_m79", "sonido_recarga": "recarga_m79", "sonido_explosion": "explosion_granada"},
	"claymore": {"nombre": "Mina direccional", "descripcion": "Se coloca mirando hacia el enemigo: cuando alguien entra en su abanico delantero, barre 25 metros con setecientos perdigones.",
				 "arquetipo": "mina", "modo": "colocar", "daño": 170, "radio": 25, "cadencia": 1, "cargador": 1, "reserva": 2, "recarga": 1.0,
				 "antipersona": True, "direccional": True, "activacion": 9, "daño_vehiculo": 0, "blindaje_1": 0, "blindaje_2": 0,
				 "sonido": "mina_colocar", "sonido_explosion": "explosion_claymore"},
	"trampa": {"nombre": "Trampa de estacas", "descripcion": "Un hoyo tapado con estacas afiladas: hiere en silencio a quien lo pisa y no hace ruido.",
			   "arquetipo": "trampa", "modo": "colocar", "daño": 60, "radio": 1, "cadencia": 1, "cargador": 1, "reserva": 3, "recarga": 2.0,
			   "antipersona": True, "sin_explosion": True, "activacion": 1.1, "daño_vehiculo": 0, "blindaje_1": 0, "blindaje_2": 0,
			   "sonido": "trampa_colocar"},
	"minigun": {"nombre": "Ametralladora rotativa", "descripcion": "Seis cañones que giran: miles de balas por minuto con un zumbido continuo.",
				"arquetipo": "ametralladora", "modo": "bala", "daño": 22, "alcance": 450, "cadencia": 30, "cargador": 600, "reserva": 1800, "recarga": 6.0,
				"dispersion": 2.2, "daño_vehiculo": 9, "blindaje_1": 0.25, "blindaje_2": 0.02, "automatica": True, "sonido": "disparo_minigun",
				"sonido_recarga": "recarga_cinta", "caida": 0.4},
	"cohetes_aire": {"nombre": "Cohetes de 70 milímetros", "descripcion": "Cohetes de aviación que salen en ráfaga hacia delante.",
					 "arquetipo": "cohete", "modo": "proyectil", "daño": 140, "radio": 8, "alcance": 1200, "cadencia": 5, "cargador": 14, "reserva": 28,
					 "recarga": 10.0, "dispersion": 1.0, "velocidad": 300, "gravedad": 0.3, "automatica": True, "daño_vehiculo": 320, "blindaje_1": 1.0,
					 "blindaje_2": 0.7, "sonido": "cohetes_aire", "sonido_recarga": "recarga_canon", "sonido_explosion": "explosion_cohete"},
	"napalm": {"nombre": "Bomba de napalm", "descripcion": "Un depósito de gasolina gelatinosa que incendia una franja de selva durante casi veinte segundos.",
			   "arquetipo": "bomba", "modo": "proyectil", "daño": 150, "radio": 16, "alcance": 3000, "cadencia": 1.2, "cargador": 2, "reserva": 4,
			   "recarga": 8.0, "dispersion": 0, "velocidad": 0, "gravedad": 1.0, "hereda_velocidad": True, "daño_vehiculo": 200, "blindaje_1": 0.6,
			   "blindaje_2": 0.2, "napalm": {"radio": 24, "duracion": 18, "daño": 16}, "sonido": "bomba_suelta", "sonido_explosion": "explosion_napalm"},
}

VEHICULOS_GENERICOS = {
	"helicoptero": {"nombre": "Helicóptero de transporte", "descripcion": "Lleva a una escuadra y la deja en cualquier claro; dos ametralladoras en las puertas.",
					"categoria": "aire", "locomocion": "helicoptero", "vida": 420, "blindaje": 0, "velocidad_max": 55, "subida": 8, "aceleracion": 7,
					"giro": 60, "radio": 6, "alto": 4, "reaparicion": 60, "motor": "motor_helicoptero", "techo": 450, "punto_aparicion": True,
					"asientos": [{"nombre": "piloto", "armas": [], "protegido": True},
								 {"nombre": "ametrallador de la puerta izquierda", "armas": ["ametralladora_puerta"], "torreta": True},
								 {"nombre": "ametrallador de la puerta derecha", "armas": ["ametralladora_puerta"], "torreta": True},
								 {"nombre": "pasajero 1", "armas": []}, {"nombre": "pasajero 2", "armas": []},
								 {"nombre": "pasajero 3", "armas": []}, {"nombre": "pasajero 4", "armas": []}]},
	"helicoptero_ataque": {"nombre": "Helicóptero de ataque", "descripcion": "Estrecho y rápido, con ametralladora rotativa y cohetes.",
						   "categoria": "aire", "locomocion": "helicoptero", "vida": 380, "blindaje": 0, "velocidad_max": 62, "subida": 9, "aceleracion": 8,
						   "giro": 70, "radio": 5, "alto": 3.5, "reaparicion": 75, "motor": "motor_helicoptero_ataque", "techo": 450,
						   "asientos": [{"nombre": "piloto", "armas": ["cohetes_aire", "minigun"], "protegido": True},
										{"nombre": "artillero", "armas": ["minigun", "lanzagranadas_torreta"], "torreta": True, "protegido": True}]},
	"reactor": {"nombre": "Cazabombardero a reacción", "descripcion": "Un reactor: pasa a tanta velocidad que se oye después de haber pasado. Lleva napalm.",
				"base": "caza", "velocidad_max": 210, "velocidad_min": 60, "despegue": 70, "aceleracion": 22, "giro": 48, "vida": 300, "techo": 1500,
				"motor": "motor_reaccion", "reaparicion": 90, "armas_asiento": {0: ["canon_caza", "napalm"]}},
	"barca": {"nombre": "Barca", "descripcion": "Una barca de madera de remo y motor pequeño, para los ríos y los arrozales inundados.",
			  "base": "lancha", "vida": 140, "blindaje": 0, "velocidad_max": 9, "radio": 2.5, "alto": 1.2, "calado": 0.4, "motor": "motor_barca",
			  "punto_aparicion": False,
			  "asientos": [{"nombre": "piloto", "armas": []}, {"nombre": "proa", "armas": [], "propias": True}, {"nombre": "popa", "armas": [], "propias": True}]},
}

A = [
	# --- Estados Unidos en Vietnam
	("m16a1", "ametralladora", "eeuu_vietnam", "Fusil M16A1", "Fusil de asalto ligero del calibre 5,56 con cargador de veinte: chasquido seco y agudo, ráfagas muy rápidas.",
	 "disparo_m16", "recarga_m16", {"daño": 25, "cadencia": 12, "cargador": 20, "reserva": 200, "alcance": 230, "dispersion": 1.5, "recarga": 2.4}),
	("xm177", "subfusil", "eeuu_vietnam", "Carabina XM177", "El M16 corto de las fuerzas especiales, con su enorme fogonazo.", "disparo_m16", "recarga_m16",
	 {"daño": 23, "cadencia": 12, "cargador": 20, "reserva": 200, "alcance": 140, "dispersion": 2.0}),
	("m14", "fusil", "eeuu_vietnam", "Fusil M14", "Fusil de batalla del calibre 7,62 de veinte balas: potente, pesado y preciso.",
	 "disparo_m14", "recarga_m16", {"daño": 52, "cadencia": 2.5, "cargador": 20, "reserva": 100, "alcance": 300, "dispersion": 0.8}),
	("m60", "ametralladora_apoyo", "eeuu_vietnam", "Ametralladora M60", "«El cerdo»: ametralladora de cinta del calibre 7,62, de ritmo pausado y golpe grave.",
	 "disparo_m60", "recarga_cinta", {"daño": 28, "cadencia": 9.5, "cargador": 100, "reserva": 300}),
	("m21", "precision", "eeuu_vietnam", "Fusil de tirador M21", "El M14 seleccionado con visor para los tiradores del ejército.", "disparo_m14", "recarga_m16",
	 {"cadencia": 1.5, "cargador": 20, "reserva": 60}),
	("m40", "precision", "eeuu_vietnam", "Fusil de tirador M40", "El fusil de cerrojo de los tiradores de los marines.", "disparo_m14", "recarga_cerrojo", {"daño": 100}),
	("m1911a1", "pistola", "eeuu_vietnam", "Pistola M1911A1", "La Colt del calibre 45 de siempre.", "disparo_colt", "recarga_pistola", {"daño": 32, "cargador": 7}),
	("ithaca_37", "escopeta", "eeuu_vietnam", "Escopeta Ithaca 37", "Escopeta de corredera de los exploradores en la selva.", "disparo_escopeta", "recarga_escopeta", {}),
	("m79", "lanzagranadas", "eeuu_vietnam", "Lanzagranadas M79", "El «Thumper»: un «bloop» hueco al disparar y la granada cae en curva.", "disparo_m79", "recarga_m79", {}),
	("m72_law", "antitanque", "eeuu_vietnam", "Lanzacohetes M72 LAW", "Tubo desechable de 66 milímetros: ligero, de un solo uso.", "disparo_bazooka", "recarga_lanzacohetes",
	 {"reserva": 3, "recarga": 2.0, "velocidad": 145, "gravedad": 0.3}),
	("m26_granada", "granada", "eeuu_vietnam", "Granada M26", "La granada «limón» de fragmentación.", "granada_lanzar", "", {}),
	("m18_claymore", "claymore", "eeuu_vietnam", "Mina Claymore M18A1", "La mina direccional: «este lado hacia el enemigo».", "", "", {}),
	("mortero_m19", "mortero", "eeuu_vietnam", "Mortero M19 de 60 milímetros", "Mortero ligero de compañía.", "disparo_mortero", "recarga_mortero", {}),
	("lanzallamas_m2a1", "lanzallamas", "eeuu_vietnam", "Lanzallamas M2A1-7", "Lanzallamas de mochila para limpiar búnkeres y túneles.", "lanzallamas", "recarga_lanzallamas", {}),
	("m1911_silenciada", "pistola_silenciada", "eeuu_vietnam", "Pistola Hush Puppy", "La pistola silenciada de los SEAL.", "disparo_silenciado", "recarga_pistola", {}),
	("m60_puerta", "ametralladora_puerta", "eeuu_vietnam", "Ametralladora M60 de puerta", "La M60 colgada en la puerta del helicóptero.", "disparo_m60", "recarga_cinta", {}),
	("m2_50_vietnam", "ametralladora_vehiculo", "eeuu_vietnam", "Ametralladora M2 del calibre 50", "La «Ma Deuce» de los M113 y las barcas fluviales.", "disparo_browning_50", "recarga_cinta",
	 {"daño": 30, "cadencia": 8.5, "daño_vehiculo": 12, "blindaje_1": 0.3}),
	("m75_torreta", "lanzagranadas_torreta", "eeuu_vietnam", "Lanzagranadas automático M129", "Lanzagranadas de 40 milímetros en la torreta del helicóptero de ataque.",
	 "disparo_m79", "recarga_cinta", {}),
	# --- Vietnam del Sur (ARVN): armamento estadounidense, mucho de la Segunda Guerra Mundial al principio
	("m16a1_arvn", "ametralladora", "vietnam_sur", "Fusil M16A1", "El M16 que recibió el ejército survietnamita desde 1968.", "disparo_m16", "recarga_m16",
	 {"daño": 25, "cadencia": 12, "cargador": 20, "reserva": 200, "alcance": 230, "dispersion": 1.5}),
	("m2_carbine", "carabina", "vietnam_sur", "Carabina M2", "La carabina M1 con fuego automático y cargador de treinta: ligera, perfecta para soldados menudos.",
	 "disparo_carabina", "recarga_subfusil", {"cadencia": 9, "cargador": 30, "reserva": 180, "automatica": True, "dispersion": 2.2}),
	("garand_arvn", "fusil", "vietnam_sur", "M1 Garand", "El Garand de la Segunda Guerra Mundial, aún en servicio.", "disparo_garand", "recarga_garand",
	 {"daño": 50, "cadencia": 2.2, "cargador": 8, "reserva": 64, "recarga": 2.2, "sonido_vacio": "garand_ping"}),
	("bar_arvn", "ametralladora_apoyo", "vietnam_sur", "Fusil automático BAR", "El BAR de los pelotones survietnamitas.", "disparo_bar", "recarga_ametralladora",
	 {"daño": 30, "cadencia": 8, "cargador": 20, "reserva": 200, "dispersion": 2.0}),
	("thompson_arvn", "subfusil", "vietnam_sur", "Subfusil Thompson", "El Thompson de los rangers survietnamitas.", "disparo_thompson", "recarga_subfusil",
	 {"daño": 21, "cadencia": 11, "cargador": 30}),
	("m1911_arvn", "pistola", "vietnam_sur", "Pistola M1911A1", "Pistola del calibre 45.", "disparo_colt", "recarga_pistola", {"daño": 32, "cargador": 7}),
	("springfield_arvn", "precision", "vietnam_sur", "Springfield M1903A4", "El viejo fusil de tirador.", "disparo_springfield", "recarga_cerrojo", {}),
	("m79_arvn", "lanzagranadas", "vietnam_sur", "Lanzagranadas M79", "El «Thumper» de los survietnamitas.", "disparo_m79", "recarga_m79", {}),
	("m72_arvn", "antitanque", "vietnam_sur", "Lanzacohetes M72 LAW", "Contra los carros norvietnamitas de 1972.", "disparo_bazooka", "recarga_lanzacohetes", {"reserva": 3}),
	("m26_arvn", "granada", "vietnam_sur", "Granada M26", "Granada de fragmentación.", "granada_lanzar", "", {}),
	("claymore_arvn", "claymore", "vietnam_sur", "Mina Claymore", "La mina direccional.", "", "", {}),
	("m60_arvn_puerta", "ametralladora_puerta", "vietnam_sur", "Ametralladora M60 de puerta", "La M60 de los helicópteros survietnamitas.", "disparo_m60", "recarga_cinta", {}),
	# --- Vietnam del Norte (Ejército Popular de Vietnam)
	("ak47", "ametralladora", "vietnam_norte", "Fusil de asalto AK-47", "El «Kalashnikov»: treinta balas del 7,62 corto, un estampido grave y áspero que nunca se atasca.",
	 "disparo_ak47", "recarga_ak47", {"daño": 30, "cadencia": 10, "cargador": 30, "reserva": 180, "alcance": 200, "dispersion": 2.0, "recarga": 2.6}),
	("sks", "fusil", "vietnam_norte", "Carabina SKS", "Semiautomática de diez balas con bayoneta plegable.", "disparo_sks", "recarga_cerrojo",
	 {"daño": 45, "cadencia": 2.0, "cargador": 10, "reserva": 70, "alcance": 230, "dispersion": 0.9}),
	("k50m", "subfusil", "vietnam_norte", "Subfusil K-50M", "La versión vietnamita del PPSh, con cargador curvo.", "disparo_ppsh", "recarga_subfusil",
	 {"daño": 16, "cadencia": 14, "cargador": 35, "reserva": 175}),
	("rpd", "ametralladora_apoyo", "vietnam_norte", "Ametralladora ligera RPD", "Ametralladora de tambor de cien balas, ligera y temible en las emboscadas.",
	 "disparo_rpd", "recarga_tambor", {"daño": 27, "cadencia": 11, "cargador": 100, "reserva": 200, "dispersion": 2.8}),
	("mosin_pu_vn", "precision", "vietnam_norte", "Mosin-Nagant con visor PU", "El viejo fusil de tirador soviético, mortal en manos de un tirador paciente.", "disparo_mosin", "recarga_cerrojo",
	 {"daño": 98}),
	("tt33_vn", "pistola", "vietnam_norte", "Pistola Tipo 54", "La copia china de la Tokarev.", "disparo_pistola", "recarga_pistola", {"daño": 30}),
	("rpg7", "antitanque", "vietnam_norte", "Lanzagranadas RPG-7", "El B41: un estampido seco, la granada enciende su cohete en el aire y vuela silbando.",
	 "disparo_rpg", "recarga_lanzacohetes", {"daño_vehiculo": 340, "velocidad": 115, "gravedad": 0.35, "recarga": 3.8, "reserva": 4}),
	("rpg2", "antitanque", "vietnam_norte", "Lanzagranadas B40 (RPG-2)", "El lanzagranadas más sencillo, sin cohete: alcance corto.", "disparo_rpg", "recarga_lanzacohetes",
	 {"daño_vehiculo": 260, "velocidad": 84, "gravedad": 0.7, "alcance": 120, "reserva": 5}),
	("granada_mango_china", "granada", "vietnam_norte", "Granada de mango Tipo 67", "Granada de mango de madera de origen chino.", "granada_lanzar", "", {"velocidad": 19, "radio": 7}),
	("mortero_82", "mortero", "vietnam_norte", "Mortero de 82 milímetros", "El mortero con el que bombardeaban las bases de noche.", "disparo_mortero", "recarga_mortero",
	 {"radio": 11, "daño": 170}),
	("lpo50", "lanzallamas", "vietnam_norte", "Lanzallamas LPO-50", "Lanzallamas soviético de tres cargas.", "lanzallamas", "recarga_lanzallamas", {"cargador": 60, "reserva": 60}),
	("dshk", "ametralladora_vehiculo", "vietnam_norte", "Ametralladora DShK de 12,7 milímetros", "La «Dushka»: ametralladora pesada antiaérea y de vehículos.", "disparo_dshk", "recarga_cinta",
	 {"daño": 32, "cadencia": 9, "daño_vehiculo": 14, "blindaje_1": 0.35}),
	("makarov_silenciada", "pistola_silenciada", "vietnam_norte", "Pistola Makarov con silenciador", "Pistola de los zapadores de asalto.", "disparo_silenciado", "recarga_pistola", {}),
	# --- Viet Cong (Frente Nacional de Liberación)
	("tipo56", "ametralladora", "viet_cong", "Fusil de asalto Tipo 56", "La copia china del AK-47, el arma de las unidades principales del Viet Cong.",
	 "disparo_ak47", "recarga_ak47", {"daño": 30, "cadencia": 10, "cargador": 30, "reserva": 150, "alcance": 200, "dispersion": 2.1}),
	("sks_vc", "fusil", "viet_cong", "Carabina SKS", "La carabina semiautomática de las milicias.", "disparo_sks", "recarga_cerrojo",
	 {"daño": 45, "cadencia": 2.0, "cargador": 10, "reserva": 60, "alcance": 230}),
	("mosin_m44", "carabina", "viet_cong", "Carabina Mosin-Nagant M44", "Carabina de cerrojo corta con bayoneta: vieja pero mortal.", "disparo_mosin", "recarga_cerrojo",
	 {"daño": 55, "cadencia": 0.9, "cargador": 5, "reserva": 40, "alcance": 220}),
	("mat49", "subfusil", "viet_cong", "Subfusil MAT-49", "Subfusil francés capturado y recalibrado.", "disparo_mp40", "recarga_subfusil", {"daño": 18, "cadencia": 10, "cargador": 32}),
	("rpd_vc", "ametralladora_apoyo", "viet_cong", "Ametralladora ligera RPD", "La ametralladora de tambor de las emboscadas.", "disparo_rpd", "recarga_tambor",
	 {"daño": 27, "cadencia": 11, "cargador": 100, "reserva": 100, "dispersion": 2.8}),
	("mosin_pu_vc", "precision", "viet_cong", "Mosin-Nagant con visor", "El tirador escondido entre los árboles.", "disparo_mosin", "recarga_cerrojo", {"daño": 98}),
	("tt33_vc", "pistola", "viet_cong", "Pistola Tipo 54", "Pistola de oficial.", "disparo_pistola", "recarga_pistola", {"daño": 30}),
	("rpg2_vc", "antitanque", "viet_cong", "Lanzagranadas B40 (RPG-2)", "El arma antitanque de las milicias.", "disparo_rpg", "recarga_lanzacohetes",
	 {"daño_vehiculo": 260, "velocidad": 84, "gravedad": 0.7, "alcance": 120, "reserva": 4}),
	("granada_vc", "granada", "viet_cong", "Granada artesanal", "Granada de lata hecha en talleres de la jungla: poco fiable.", "granada_lanzar", "", {"radio": 6, "daño": 100, "mecha": 4.5}),
	("punji", "trampa", "viet_cong", "Trampa de estacas punji", "Estacas de bambú afiladas en un hoyo tapado con hojas.", "", "", {"reserva": 4}),
	("mina_bambu", "claymore", "viet_cong", "Mina direccional casera", "Copia artesanal de la mina direccional, dirigida contra el sendero.", "", "", {"daño": 140, "radio": 20}),
	("mortero_60_vc", "mortero", "viet_cong", "Mortero de 60 milímetros", "Mortero ligero que se lleva a hombros por los senderos.", "disparo_mortero_ligero", "recarga_mortero", {}),
	("dshk_vc", "ametralladora_vehiculo", "viet_cong", "Ametralladora DShK", "La Dushka de los nidos antiaéreos.", "disparo_dshk", "recarga_cinta",
	 {"daño": 32, "cadencia": 9, "daño_vehiculo": 14, "blindaje_1": 0.35}),
	# --- Australia y Nueva Zelanda (Fuerza Operativa Australiana)
	("l1a1_slr", "fusil", "australia_vietnam", "Fusil L1A1 SLR", "El fusil de batalla semiautomático de veinte balas del 7,62: lento y certero.", "disparo_m14", "recarga_m16",
	 {"daño": 54, "cadencia": 2.3, "cargador": 20, "reserva": 100, "alcance": 300, "dispersion": 0.7}),
	("owen", "subfusil", "australia_vietnam", "Subfusil Owen", "El subfusil australiano de cargador por arriba, feo e indestructible.", "disparo_sten", "recarga_subfusil",
	 {"daño": 18, "cadencia": 11, "cargador": 33}),
	("m16_aus", "ametralladora", "australia_vietnam", "Fusil M16A1", "El M16 de los exploradores australianos.", "disparo_m16", "recarga_m16",
	 {"daño": 25, "cadencia": 12, "cargador": 20, "reserva": 200, "alcance": 230, "dispersion": 1.5}),
	("m60_aus", "ametralladora_apoyo", "australia_vietnam", "Ametralladora M60", "La M60 de la sección australiana.", "disparo_m60", "recarga_cinta",
	 {"daño": 28, "cadencia": 9.5, "cargador": 100, "reserva": 300}),
	("l42_aus", "precision", "australia_vietnam", "Fusil de tirador L42A1", "El Lee-Enfield convertido al 7,62 con visor.", "disparo_lee_enfield", "recarga_cerrojo", {"cargador": 10}),
	("browning_hp", "pistola", "australia_vietnam", "Pistola Browning Hi-Power", "Pistola de trece balas.", "disparo_luger", "recarga_pistola", {"cargador": 13}),
	("m79_aus", "lanzagranadas", "australia_vietnam", "Lanzagranadas M79", "El M79 de la sección.", "disparo_m79", "recarga_m79", {}),
	("m72_aus", "antitanque", "australia_vietnam", "Lanzacohetes M72 LAW", "Contra búnkeres.", "disparo_bazooka", "recarga_lanzacohetes", {"reserva": 3}),
	("m26_aus", "granada", "australia_vietnam", "Granada M26", "Granada de fragmentación.", "granada_lanzar", "", {}),
	("claymore_aus", "claymore", "australia_vietnam", "Mina Claymore", "La mina direccional.", "", "", {}),
	("mortero_aus", "mortero", "australia_vietnam", "Mortero de 81 milímetros", "El mortero de la compañía.", "disparo_mortero", "recarga_mortero", {}),
	("m60_aus_puerta", "ametralladora_puerta", "australia_vietnam", "Ametralladora M60 de puerta", "La M60 de los Huey de la RAAF.", "disparo_m60", "recarga_cinta", {}),
	# --- Unión Francesa en Indochina (1946-1954)
	("mas36", "fusil", "francia_indochina", "Fusil MAS-36", "Fusil de cerrojo francés de cinco balas, sin seguro, robusto y corto.", "disparo_kar98k", "recarga_cerrojo", {}),
	("mat49_fr", "subfusil", "francia_indochina", "Subfusil MAT-49", "Subfusil de chapa con cargador plegable, el arma de los paracaidistas.", "disparo_mp40", "recarga_subfusil",
	 {"daño": 18, "cadencia": 10, "cargador": 32}),
	("fm_24_29", "ametralladora", "francia_indochina", "Fusil ametrallador FM 24/29", "Ametralladora ligera francesa de cargador por arriba y dos gatillos.", "disparo_bren", "recarga_ametralladora",
	 {"daño": 28, "cadencia": 8, "cargador": 25, "reserva": 150}),
	("mas36_lg", "carabina", "francia_indochina", "Carabina M1 (ayuda estadounidense)", "La carabina M1 que recibieron las tropas francesas.", "disparo_carabina", "recarga_subfusil", {}),
	("mas36_tirador", "precision", "francia_indochina", "MAS-36 con visor", "El fusil de tirador francés.", "disparo_kar98k", "recarga_cerrojo", {}),
	("mac50", "pistola", "francia_indochina", "Pistola MAC 50", "Pistola militar francesa de 9 milímetros.", "disparo_luger", "recarga_pistola", {}),
	("bazooka_fr", "antitanque", "francia_indochina", "Bazuca M20", "La bazuca de 89 milímetros contra los búnkeres del Viet Minh.", "disparo_bazooka", "recarga_lanzacohetes", {}),
	("granada_fr", "granada", "francia_indochina", "Granada OF 37", "Granada ofensiva francesa.", "granada_lanzar", "", {}),
	("browning_fr", "ametralladora_apoyo", "francia_indochina", "Ametralladora Browning M1919", "Ametralladora de cinta de la ayuda estadounidense.", "disparo_browning", "recarga_cinta", {}),
	("mortero_fr", "mortero", "francia_indochina", "Mortero de 81 milímetros", "Mortero de las posiciones fortificadas.", "disparo_mortero", "recarga_mortero", {}),
	("browning_50_fr", "ametralladora_vehiculo", "francia_indochina", "Ametralladora Browning del calibre 50", "La ametralladora pesada de los carros y los blocaos.", "disparo_browning_50", "recarga_cinta",
	 {"daño": 30, "cadencia": 8.5}),
]

V = [
	# Estados Unidos
	("m151", "jeep", "eeuu_vietnam", "Todoterreno M151 MUTT", "El sucesor del jeep, con una M60 en el soporte.", {"velocidad_max": 26}),
	("m113", "blindado", "eeuu_vietnam", "Transporte blindado M113", "La «caja» de aluminio con orugas: lleva once hombres y una ametralladora del calibre 50.",
	 {"vida": 600, "velocidad_max": 17, "motor": "motor_m113"}),
	("m48_patton", "tanque", "eeuu_vietnam", "Carro M48A3 Patton", "Carro medio con cañón de 90 milímetros y botes de metralla contra la infantería.",
	 {"vida": 1050, "velocidad_max": 13, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_90", "ametralladora_vehiculo"]}}),
	("m551_sheridan", "tanque_pesado", "eeuu_vietnam", "Carro M551 Sheridan", "Carro ligero de aluminio con un cañón corto de 152 milímetros.",
	 {"vida": 700, "blindaje": 1, "velocidad_max": 17, "armas_asiento": {0: ["canon_122", "ametralladora_vehiculo"]}}),
	("f4_phantom", "reactor", "eeuu_vietnam", "F-4 Phantom II", "El gran cazabombardero de la guerra: dos turbinas, napalm y un rugido que llega tarde.", {}),
	("a1_skyraider", "bombardero", "eeuu_vietnam", "A-1 Skyraider", "Avión de hélice de ataque a tierra: lento, robusto y cargado de bombas y napalm.",
	 {"vida": 520, "velocidad_max": 100, "motor": "motor_caza_radial", "asientos": [
		 {"nombre": "piloto", "armas": ["canon_caza", "napalm", "bombas"], "protegido": True}]}),
	("uh1_huey", "helicoptero", "eeuu_vietnam", "Helicóptero UH-1 Huey", "El sonido de la guerra de Vietnam: el «whop-whop» de sus dos palas. Lleva una escuadra y dos M60 en las puertas.", {}),
	("ah1_cobra", "helicoptero_ataque", "eeuu_vietnam", "Helicóptero AH-1 Cobra", "El primer helicóptero de ataque: estrecho, rápido, con ametralladora rotativa y cohetes.", {}),
	("pbr", "lancha", "eeuu_vietnam", "Patrullera fluvial PBR", "Barca de fibra de vidrio con propulsión a chorro para los ríos del delta, con ametralladoras del calibre 50.",
	 {"vida": 360, "blindaje": 0, "velocidad_max": 18, "calado": 0.5, "motor": "motor_pbr", "punto_aparicion": True, "asientos": [
		 {"nombre": "patrón", "armas": [], "protegido": True},
		 {"nombre": "ametrallador de proa", "armas": ["ametralladora_vehiculo"], "torreta": True},
		 {"nombre": "ametrallador de popa", "armas": ["ametralladora_vehiculo"], "torreta": True},
		 {"nombre": "pasajero 1", "armas": [], "propias": True}, {"nombre": "pasajero 2", "armas": [], "propias": True}]}),
	("destructor_vietnam", "destructor", "eeuu_vietnam", "Destructor clase Gearing", "Destructor que apoyaba desde la costa con sus cañones de 127 milímetros.", {}),
	("m42_duster", "antiaereo", "eeuu_vietnam", "M42 Duster", "Antiaéreo doble de 40 milímetros, usado sobre todo contra la infantería.", {}),
	("m101_105", "artilleria", "eeuu_vietnam", "Obús M101 de 105 milímetros", "El obús de las bases de fuego.", {}),
	("nido_m60", "ametralladora_fija", "eeuu_vietnam", "Nido de ametralladora M60", "Una M60 tras sacos terreros en el perímetro de la base.", {}),
	# Vietnam del Sur
	("m151_arvn", "jeep", "vietnam_sur", "Todoterreno M151", "El todoterreno del ejército survietnamita.", {}),
	("m113_arvn", "blindado", "vietnam_sur", "Transporte blindado M113", "El «dragón verde» de la caballería blindada survietnamita.", {"vida": 600, "velocidad_max": 17, "motor": "motor_m113"}),
	("m41_walker", "tanque", "vietnam_sur", "Carro ligero M41 Walker Bulldog", "Carro ligero y rápido con cañón de 76 milímetros.",
	 {"vida": 800, "blindaje": 1, "velocidad_max": 16, "armas_asiento": {0: ["canon_76", "ametralladora_vehiculo"]}}),
	("m48_arvn", "tanque_pesado", "vietnam_sur", "Carro M48A3 Patton", "Los Patton que recibió Vietnam del Sur en 1971.",
	 {"vida": 1050, "velocidad_max": 13, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_90", "ametralladora_vehiculo"]}}),
	("a1_arvn", "bombardero", "vietnam_sur", "A-1 Skyraider", "El avión de ataque de la fuerza aérea survietnamita.",
	 {"vida": 520, "velocidad_max": 100, "motor": "motor_caza_radial", "asientos": [{"nombre": "piloto", "armas": ["canon_caza", "napalm", "bombas"], "protegido": True}]}),
	("f5_freedom", "reactor", "vietnam_sur", "F-5 Freedom Fighter", "Reactor ligero de ataque de Vietnam del Sur.", {"velocidad_max": 190}),
	("uh1_arvn", "helicoptero", "vietnam_sur", "Helicóptero UH-1 Huey", "Los Huey de la fuerza aérea survietnamita.", {}),
	("helicoptero_ataque_arvn", "helicoptero_ataque", "vietnam_sur", "Huey artillado", "Un Huey con cohetes y ametralladora rotativa.", {"vida": 400, "velocidad_max": 55}),
	("barca_arvn", "barca", "vietnam_sur", "Lancha fluvial", "Barca de las fuerzas fluviales.", {}),
	("m101_arvn", "artilleria", "vietnam_sur", "Obús M101 de 105 milímetros", "Artillería survietnamita.", {}),
	("nido_m60_arvn", "ametralladora_fija", "vietnam_sur", "Nido de ametralladora", "Ametralladora del calibre 30 tras sacos terreros.", {}),
	# Vietnam del Norte
	("gaz69", "jeep", "vietnam_norte", "Todoterreno GAZ-69", "El todoterreno soviético de los oficiales.", {"velocidad_max": 22}),
	("btr152", "blindado", "vietnam_norte", "Transporte blindado BTR-152", "Camión blindado soviético de seis ruedas.",
	 {"locomocion": "rueda", "vida": 560, "velocidad_max": 18, "motor": "motor_camion"}),
	("t55", "tanque", "vietnam_norte", "Carro T-54/T-55", "El carro soviético con cañón de 100 milímetros: los que entraron en Saigón en 1975.",
	 {"vida": 1100, "velocidad_max": 13, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_100", "ametralladora_vehiculo"]}}),
	("pt76", "tanque_pesado", "vietnam_norte", "Carro anfibio PT-76", "Carro ligero que flota y cruza los ríos: el que atacó Lang Vei en 1968.",
	 {"vida": 620, "blindaje": 1, "velocidad_max": 12, "motor": "motor_tanque_diesel", "armas_asiento": {0: ["canon_76", "ametralladora_vehiculo"]}}),
	("mig21", "reactor", "vietnam_norte", "MiG-21", "Interceptor a reacción, rapidísimo y ligero.", {"velocidad_max": 220, "giro": 52, "vida": 260, "armas_asiento": {0: ["canon_caza", "cohetes_aire"]}}),
	("mig17", "bombardero", "vietnam_norte", "MiG-17", "Caza a reacción subsónico, ágil y armado con cañones; también ataca a tierra.",
	 {"velocidad_max": 170, "despegue": 62, "velocidad_min": 55, "vida": 300, "motor": "motor_reaccion", "techo": 1300, "asientos": [
		 {"nombre": "piloto", "armas": ["canon_caza", "bombas_picado"], "protegido": True}]}),
	("sampan", "lancha", "vietnam_norte", "Sampán", "Barca de madera de fondo plano que lleva hombres y munición por los ríos.",
	 {"vida": 140, "blindaje": 0, "velocidad_max": 8, "radio": 2.5, "alto": 1.2, "calado": 0.4, "motor": "motor_barca", "asientos": [
		 {"nombre": "patrón", "armas": []}, {"nombre": "pasajero 1", "armas": [], "propias": True}, {"nombre": "pasajero 2", "armas": [], "propias": True},
		 {"nombre": "pasajero 3", "armas": [], "propias": True}]}),
	("zpu4", "antiaereo", "vietnam_norte", "Antiaéreo ZPU-4", "Cuatro ametralladoras pesadas de 14,5 milímetros: la pesadilla de los helicópteros.",
	 {"asientos": [{"nombre": "artillero", "armas": ["canon_20mm"], "torreta": True}]}),
	("m46_130", "artilleria", "vietnam_norte", "Cañón M-46 de 130 milímetros", "Cañón de largo alcance que bombardeaba Khe Sanh y Con Thien.", {}),
	("nido_dshk", "ametralladora_fija", "vietnam_norte", "Nido de DShK", "Una Dushka en un hoyo camuflado.", {}),
	# Viet Cong
	("sampan_vc", "lancha", "viet_cong", "Sampán", "Barca de madera de los ríos y canales del delta.",
	 {"vida": 140, "blindaje": 0, "velocidad_max": 8, "radio": 2.5, "alto": 1.2, "calado": 0.4, "motor": "motor_barca", "asientos": [
		 {"nombre": "patrón", "armas": []}, {"nombre": "pasajero 1", "armas": [], "propias": True}, {"nombre": "pasajero 2", "armas": [], "propias": True},
		 {"nombre": "pasajero 3", "armas": [], "propias": True}]}),
	("dshk_aa_vc", "antiaereo", "viet_cong", "DShK antiaérea", "Ametralladora pesada en un trípode alto contra los helicópteros.",
	 {"vida": 260, "asientos": [{"nombre": "artillero", "armas": ["ametralladora_vehiculo"], "torreta": True}]}),
	("mortero_82_vc", "artilleria", "viet_cong", "Emplazamiento de mortero de 82 milímetros", "Un mortero pesado camuflado entre los árboles.",
	 {"vida": 260, "asientos": [{"nombre": "artillero", "armas": ["obus_artilleria"], "torreta": True, "indirecto": True}]}),
	("nido_vc", "ametralladora_fija", "viet_cong", "Búnker de ametralladora", "Un búnker de troncos y tierra, casi invisible, con una ametralladora.", {"vida": 330}),
	# Australia
	("land_rover", "jeep", "australia_vietnam", "Land Rover", "El todoterreno australiano.", {"velocidad_max": 24}),
	("m113_aus", "blindado", "australia_vietnam", "Transporte blindado M113", "Los M113 que llegaron con munición a Long Tan bajo la lluvia.", {"vida": 600, "velocidad_max": 17, "motor": "motor_m113"}),
	("centurion", "tanque", "australia_vietnam", "Carro Centurion", "Carro pesado británico que abría camino entre los búnkeres.",
	 {"vida": 1150, "velocidad_max": 10, "motor": "motor_tanque_pesado", "armas_asiento": {0: ["canon_85", "ametralladora_vehiculo"]}}),
	("uh1_raaf", "helicoptero", "australia_vietnam", "Helicóptero UH-1 Huey de la RAAF", "Los Huey del escuadrón 9 de la RAAF.", {}),
	("m101_aus", "artilleria", "australia_vietnam", "Obús L5 de 105 milímetros", "La artillería neozelandesa de Nui Dat.", {}),
	("nido_aus", "ametralladora_fija", "australia_vietnam", "Nido de M60", "Una M60 en el perímetro.", {}),
	# Unión Francesa
	("jeep_fr", "jeep", "francia_indochina", "Jeep Willys", "El jeep de la ayuda estadounidense.", {}),
	("m3_fr", "blindado", "francia_indochina", "Semioruga M3", "Semioruga de la ayuda estadounidense.", {}),
	("m24_chaffee", "tanque", "francia_indochina", "Carro ligero M24 Chaffee", "Diez Chaffee llegaron desmontados en avión a Dien Bien Phu: los «Bisonte».",
	 {"vida": 700, "blindaje": 1, "velocidad_max": 15, "armas_asiento": {0: ["canon_75", "ametralladora_vehiculo"]}}),
	("f8f_bearcat", "caza", "francia_indochina", "Grumman F8F Bearcat", "Caza de hélice con bombas y napalm, el apoyo aéreo francés.",
	 {"velocidad_max": 130, "motor": "motor_caza_radial", "armas_asiento": {0: ["canon_caza", "napalm"]}}),
	("dakota", "bombardero", "francia_indochina", "C-47 Dakota", "El avión de transporte que lanzaba paracaidistas y víveres sobre el valle.", {"vida": 520, "velocidad_max": 85}),
	("m2a1_fr", "artilleria", "francia_indochina", "Obús de 105 milímetros", "La artillería del campo atrincherado.", {}),
	("nido_fr", "ametralladora_fija", "francia_indochina", "Blocao", "Un fortín de sacos y troncos con una ametralladora.", {}),
	("quad50_fr", "antiaereo", "francia_indochina", "Cuádruple del calibre 50", "Cuatro ametralladoras pesadas usadas contra la infantería.", {}),
]

# Armas genéricas de puerta y torreta del helicóptero de ataque.
GENERICAS_VEHICULO = {
	"ametralladora_puerta": {"base_de": "ametralladora_vehiculo", "nombre": "Ametralladora de puerta", "descripcion": "Ametralladora colgada en la puerta de un helicóptero."},
	"lanzagranadas_torreta": {"base_de": "lanzagranadas", "nombre": "Lanzagranadas automático", "descripcion": "Lanzagranadas de 40 milímetros en torreta.",
							  "cargador": 50, "reserva": 150, "cadencia": 4, "automatica": True, "recarga": 6.0},
	"canon_100": {"base_de": "canon_tanque", "nombre": "Cañón de 100 milímetros", "descripcion": "El cañón del T-54 y el T-55.", "daño": 165, "velocidad": 280,
				  "daño_vehiculo": 360, "blindaje_2": 0.95, "sonido": "canon_pesado"},
}

NACIONES = {
	"eeuu_vietnam": {"nombre": "Estados Unidos", "ejercito": "Fuerzas de los Estados Unidos en Vietnam", "gentilicio": "estadounidenses", "bando": "estados_unidos",
					 "descripcion": "Fusil M16, ametralladora M60, lanzagranadas M79, helicópteros Huey y Cobra, carros Patton, Phantom con napalm y patrulleras fluviales.",
					 "clamor": "clamor_eeuu", "vehiculos_extra": {"destructor": "destructor_vietnam"}},
	"vietnam_sur": {"nombre": "Vietnam del Sur", "ejercito": "Ejército de la República de Vietnam", "gentilicio": "survietnamitas", "bando": "estados_unidos",
					"descripcion": "Armamento estadounidense, mucho de la Segunda Guerra Mundial: Garand, carabina M2, BAR; M113, carros M41 y Huey.",
					"clamor": "clamor_vietnam_sur", "vehiculos_ausentes": ["destructor"]},
	"vietnam_norte": {"nombre": "Vietnam del Norte", "ejercito": "Ejército Popular de Vietnam", "gentilicio": "norvietnamitas", "bando": "vietnam_norte",
					  "descripcion": "AK-47, RPD y RPG-7, morteros de 82, antiaéreos ZPU-4, carros T-55 y PT-76 y cazas MiG. Ataques nocturnos y asedios.",
					  "clamor": "clamor_vietnam_norte", "tuneles": 2, "vehiculos_ausentes": ["helicoptero", "helicoptero_ataque", "destructor", "portaaviones"]},
	"australia_vietnam": {"nombre": "Australia y Nueva Zelanda", "ejercito": "Primera Fuerza Operativa Australiana", "gentilicio": "australianos", "bando": "estados_unidos",
						  "descripcion": "Patrullas lentas y silenciosas por la selva: fusil SLR, ametralladora M60, carros Centurion y la artillería neozelandesa.",
						  "clamor": "clamor_eeuu", "vehiculos_ausentes": ["helicoptero_ataque", "reactor", "destructor", "caza", "bombardero"]},
	"francia_indochina": {"nombre": "Unión Francesa",
 "ejercito": "Cuerpo Expedicionario Francés del Extremo Oriente", "gentilicio": "franceses", "bando": "francia",
						  "descripcion": "Legionarios y paracaidistas de 1954 con el fusil MAS-36, el subfusil MAT-49, carros Chaffee y cazas Bearcat.",
						  "clamor": "clamor_francia", "vehiculos_ausentes": ["helicoptero", "helicoptero_ataque", "reactor", "destructor"]},
	"viet_cong": {"nombre": "Viet Cong", "ejercito": "Frente Nacional de Liberación de Vietnam del Sur", "gentilicio": "guerrilleros del Viet Cong", "bando": "vietnam_norte",
				  "descripcion": "Guerrilla: Tipo 56, SKS, RPD, B40, trampas de estacas y minas, túneles para aparecer por sorpresa. Sin carros ni aviones.",
				  "clamor": "clamor_viet_cong", "tuneles": 5,
				  "vehiculos_ausentes": ["jeep", "blindado", "tanque", "tanque_pesado", "caza", "bombardero", "reactor", "helicoptero", "helicoptero_ataque",
										 "destructor", "portaaviones"]},
}

# Clases: qué cambia cada ejército de Vietnam en las ranuras (el ingeniero lleva claymore o trampas en vez de la mina antitanque).
ARMAS_EXTRA_NACION = {"eeuu_vietnam": {"mina": ["m18_claymore"], "carabina": ["m2_carbine"]}, "vietnam_sur": {"mina": ["claymore_arvn"]},
					  "vietnam_norte": {"mina": ["mina_bambu"], "carabina": ["mosin_m44"]}, "viet_cong": {"mina": ["punji", "mina_bambu"]}}

S = [
	("disparo_m16", "Armas", "Disparo del M16: chasquido agudo y seco del 5,56.", "disparo de fusil de asalto M16, chasquido agudo", {"duracion": 0.6, "lufs": -14.5}, 3, "disparo_ametralladora"),
	("recarga_m16", "Armas", "Recarga del M16: cargador fuera, cargador dentro y el golpe del botón del cerrojo.", "recarga de fusil de asalto", {"duracion": 1.8, "lufs": -18.0}, 1, "recarga_ametralladora"),
	("disparo_m14", "Armas", "Disparo del M14: estampido potente del 7,62.", "disparo_rifle", {"duracion": 1.2, "lufs": -14.0}, 3, "disparo_fusil"),
	("disparo_m60", "Armas", "Ráfaga de la M60: golpes graves y pausados.", "disparo_ametralladora", {"duracion": 0.7, "lufs": -13.5, "tono": -0.2}, 3, "disparo_ametralladora_pesada"),
	("disparo_m79", "Armas", "El «bloop» hueco del lanzagranadas M79.", "disparo de lanzagranadas, golpe hueco", {"duracion": 0.8, "lufs": -15.0}, 2, "disparo_mortero_ligero"),
	("recarga_m79", "Armas", "Recarga del M79: abrir el arma, sacar la vaina y meter la granada.", "arma de cañón basculante que se abre y se cierra", {"duracion": 1.8, "lufs": -19.0}, 1, "recarga_fusil"),
	("disparo_ak47", "Armas", "Disparo del AK-47: estampido grave, áspero y con eco.", "disparo de fusil de asalto AK-47, grave y áspero", {"duracion": 0.6, "lufs": -14.0}, 3, "disparo_ametralladora"),
	("recarga_ak47", "Armas", "Recarga del AK-47: el cargador curvo que se balancea y la palanca que se monta de golpe.", "recarga de fusil de asalto AK", {"duracion": 2.0, "lufs": -18.0}, 1, "recarga_ametralladora"),
	("disparo_sks", "Armas", "Disparo de la SKS.", "disparo_rifle", {"duracion": 1.0, "lufs": -14.5, "tono": 0.15}, 3, "disparo_fusil"),
	("disparo_rpd", "Armas", "Ráfaga de la RPD.", "disparo_ametralladora", {"duracion": 0.55, "lufs": -14.0, "tono": 0.1}, 3, "disparo_ametralladora"),
	("disparo_rpg", "Armas", "RPG: un estampido seco y el silbido del cohete que se enciende.", "disparo de lanzagranadas RPG con silbido de cohete", {"duracion": 1.8, "lufs": -13.0}, 2, "disparo_lanzacohetes"),
	("disparo_dshk", "Armas", "La DShK: golpes muy graves y lentos de 12,7 milímetros.", "disparo_ametralladora", {"duracion": 0.8, "lufs": -13.0, "tono": -0.5}, 3, "disparo_ametralladora_pesada"),
	("disparo_minigun", "Armas", "La ametralladora rotativa: un zumbido continuo como una sierra.", "ametralladora rotativa minigun, zumbido continuo", {"duracion": 0.5, "lufs": -13.0}, 2, "disparo_ametralladora_pesada"),
	("cohetes_aire", "Vehículos", "Cohetes de aviación que salen silbando.", "cohete que despega silbando", {"duracion": 1.2, "lufs": -13.0}, 3, "cohetes_salva"),
	("explosion_napalm", "Armas", "Napalm: una explosión sorda y una ola de fuego que ruge.", "explosión de napalm, fuego que ruge", {"duracion": 4.0, "lufs": -11.0}, 2, "explosion_bomba"),
	("incendio", "Armas", "Un gran incendio que crepita y ruge.", "gran incendio crepitando", {"duracion": 6.0, "lufs": -16.0}, 1, "fuego"),
	("explosion_claymore", "Armas", "Explosión de una mina direccional: un estallido seco y metralla que barre.", "explosión seca con metralla", {"duracion": 2.0, "lufs": -12.0}, 2, "explosion_mina"),
	("trampa_colocar", "Armas", "Preparar una trampa: tierra que se excava y hojas.", "cavar tierra y colocar hojas", {"duracion": 1.5, "lufs": -22.0}, 1, "mina_colocar"),
	("trampa_punji", "Armas", "Caer en una trampa de estacas: crujido de ramas y un golpe.", "ramas que se rompen y caída en un hoyo", {"duracion": 1.2, "lufs": -16.0}, 2, "dolor"),
	("tunel_derrumbe", "Armas", "Un túnel que se derrumba: tierra que cae.", "derrumbe de tierra", {"duracion": 3.0, "lufs": -15.0}, 1, "explosion_carga"),
	("motor_helicoptero", "Vehículos", "El helicóptero Huey: el «whop-whop» de sus dos palas y la turbina.", "helicóptero de dos palas, rotor whop whop y turbina", {"duracion": 4.0, "lufs": -15.0}, 1, "motor_bombardero"),
	("motor_helicoptero_ataque", "Vehículos", "Helicóptero de ataque: rotor rápido y turbina aguda.", "helicóptero de ataque, rotor y turbina", {"duracion": 4.0, "lufs": -15.0}, 1, "motor_helicoptero"),
	("motor_reaccion", "Vehículos", "Reactor: el rugido de la turbina, que llega después de que haya pasado.", "rugido de avión a reacción", {"duracion": 4.0, "lufs": -14.0}, 1, "motor_caza"),
	("motor_m113", "Vehículos", "Motor diésel y orugas del M113.", "motor diesel de transporte blindado con orugas", {"duracion": 4.0, "lufs": -18.0}, 1, "motor_blindado"),
	("motor_pbr", "Vehículos", "Patrullera fluvial: motores diésel y el chorro de agua.", "lancha rápida de río", {"duracion": 4.0, "lufs": -18.0}, 1, "motor_lancha"),
	("motor_barca", "Vehículos", "Motor pequeño de una barca de madera, de cola larga.", "motor pequeño de barca", {"duracion": 3.0, "lufs": -20.0}, 1, "motor_lancha"),
	("amb_arrozal", "Ambiente", "Arrozales: agua quieta, ranas, insectos y algún búfalo lejano.", "arrozal con ranas e insectos", {"duracion": 20.0, "lufs": -26.0}, 1, "amb_campo"),
	("amb_monzon", "Ambiente", "Lluvia monzónica sobre la selva.", "lluvia tropical intensa sobre hojas", {"duracion": 20.0, "lufs": -24.0}, 1, "amb_lluvia"),
	("paso_agua_arrozal", "Movimiento", "Pasos por el agua de un arrozal.", "pasos en agua poco profunda con barro", {"duracion": 0.5, "lufs": -24.0}, 4, "paso_agua"),
	("clamor_vietnam_norte", "Voces", "Órdenes y gritos de asalto en vietnamita.", "grupo de soldados gritando al atacar", {"duracion": 2.0, "lufs": -18.0}, 2, ""),
	("clamor_viet_cong", "Voces", "Gritos de guerrilleros en vietnamita.", "grupo de soldados gritando al atacar", {"duracion": 2.0, "lufs": -18.0}, 2, ""),
	("clamor_vietnam_sur", "Voces", "Órdenes de soldados survietnamitas.", "grupo de soldados gritando al atacar", {"duracion": 2.0, "lufs": -18.0}, 2, ""),
	("clamor_francia", "Voces", "Órdenes y gritos en francés.", "grupo de soldados gritando al atacar", {"duracion": 2.0, "lufs": -18.0}, 2, ""),

]


def main() -> int:
	armas = json.loads((DATOS / "armas.json").read_text(encoding="utf-8"))
	vehs = json.loads((DATOS / "vehiculos.json").read_text(encoding="utf-8"))
	nac = json.loads((DATOS / "naciones.json").read_text(encoding="utf-8"))
	for k, d in GENERICAS.items():
		armas[k] = {**armas.get(k, {}), **d}
	for k, d in GENERICAS_VEHICULO.items():
		d = dict(d)
		base = d.pop("base_de")
		nuevo = copy.deepcopy(armas[base])
		nuevo.update(d)
		nuevo["base"] = armas[base].get("base", base)
		armas[k] = nuevo
	# El ametrallador de puerta y el lanzagranadas de torreta son familias propias para que cada nación tenga el suyo.
	armas["ametralladora_puerta"].pop("base", None)
	armas["lanzagranadas_torreta"].pop("base", None)
	for (ident, base, nacion, nombre, desc, sonido, recarga, cambios) in A:
		b = armas[base]
		armas[ident] = _arma(b, base if "base" not in b else b["base"], nacion, nombre, desc, sonido, recarga, cambios)
	for k, d in VEHICULOS_GENERICOS.items():
		d = copy.deepcopy(d)
		base = d.pop("base", None)
		por_asiento = d.pop("armas_asiento", {})
		if base:
			gen = copy.deepcopy(vehs[base])
			gen.update(d)
			gen["base"] = vehs[base].get("base", base)
		else:
			gen = d
		for i, w in por_asiento.items():
			gen["asientos"][int(i)]["armas"] = list(w)
		vehs[k] = gen
	for (ident, base, nacion, nombre, desc, cambios) in V:
		gen = vehs[base]
		d = _vehiculo(gen, base, nacion, nombre, desc, cambios)
		d["base"] = gen.get("base", base)
		vehs[ident] = d
	for n, info in NACIONES.items():
		d = {k: v for k, v in info.items() if k not in ("vehiculos_extra", "vehiculos_ausentes")}
		d["era"] = "vietnam"
		mapa_armas: dict = {}
		for (ident, base, na, *_r) in A:
			if na == n:
				mapa_armas.setdefault(base, []).append(ident)
		for g, lista in ARMAS_EXTRA_NACION.get(n, {}).items():
			mapa_armas[g] = list(lista)
		for g in ("escopeta", "lanzallamas", "lanzagranadas", "pistola_silenciada"):
			mapa_armas.setdefault(g, [])
		mapa_veh: dict = {}
		for (ident, base, na, *_r) in V:
			if na == n and base not in mapa_veh:
				mapa_veh[base] = ident
		mapa_veh.update(info.get("vehiculos_extra", {}))
		if "reactor" in mapa_veh:
			mapa_veh.setdefault("caza", mapa_veh["reactor"])        # en los mapas genéricos, el «caza» es su reactor

		for t in info.get("vehiculos_ausentes", []):
			mapa_veh[t] = None
		d["armas"] = mapa_armas
		d["vehiculos"] = mapa_veh
		d["grito"] = d.pop("clamor")
		nac[n] = d
	# Las naciones de la Segunda Guerra Mundial no tienen lo de Vietnam; y ningún ejército elige como principal un arma
	# genérica que no es suya (en las ranuras fijas de la clase sí se usa la genérica si no tiene otra).
	for n, d in nac.items():
		if not isinstance(d, dict) or n.startswith("_"):
			continue
		for g in ("fusil", "carabina", "subfusil", "ametralladora", "ametralladora_apoyo", "escopeta", "lanzallamas", "lanzagranadas"):
			d["armas"].setdefault(g, [])
		if d.get("era") == "segunda_guerra":
			for g in ("lanzagranadas", "claymore", "trampa"):
				d["armas"].setdefault(g, [])

			for t in ("helicoptero", "helicoptero_ataque", "reactor"):
				d["vehiculos"].setdefault(t, None)
	(DATOS / "armas.json").write_text(json.dumps(armas, ensure_ascii=False, indent=1), encoding="utf-8")
	(DATOS / "vehiculos.json").write_text(json.dumps(vehs, ensure_ascii=False, indent=1), encoding="utf-8")
	(DATOS / "naciones.json").write_text(json.dumps(nac, ensure_ascii=False, indent=1), encoding="utf-8")
	cat = json.loads(CATALOGO.read_text(encoding="utf-8"))
	claves = {e["clave"]: e for e in cat["sonidos"]}
	categoria = {"Armas": "efectos", "Vehículos": "vehiculos", "Movimiento": "efectos", "Ambiente": "ambiente", "Voces": "efectos"}
	nuevas = 0
	for (clave, grupo, desc, receta, params, variantes, respaldo) in S:
		bucle = clave.startswith(("motor_", "amb_", "incendio"))
		e = {"clave": clave, "categoria": categoria[grupo], "grupo": grupo, "bucle": bucle, "descripcion": desc, "receta": receta, "params": params,
			 "variantes": variantes}
		if respaldo and grupo != "Voces":
			e["respaldo"] = respaldo
		if grupo == "Voces":
			e["opcional"] = True
		if clave in claves:
			claves[clave].update({k: v for k, v in e.items() if k not in ("receta", "params")})
		else:
			cat["sonidos"].append(e)
			nuevas += 1
	CATALOGO.write_text(json.dumps(cat, ensure_ascii=False, indent=1), encoding="utf-8")
	print(f"Vietnam: {len(A)} armas, {len(V)} vehículos, {len(NACIONES)} ejércitos, {nuevas} sonidos nuevos.")
	return 0


if __name__ == "__main__":
	sys.exit(main())
