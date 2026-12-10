r"""Crea los mapas de las batallas históricas (data/mapas/h_*.json) de la Segunda Guerra Mundial y de Vietnam.

Uso: .venv\Scripts\python.exe herramientas\crear_mapas_historicos.py

Cada mapa es una ficha corta del generador: forma del terreno (bioma), paisaje, tamaño, relieve, los lugares reales
de la batalla como banderas (de la base del primer bando a la del segundo) y los dos ejércitos con sus vehículos.
El primer bando (A) es siempre el que ataca o desembarca; las campañas de los dos lados usan el mismo mapa.
Fuentes: adjuntos/investigacion_segunda_guerra.md y adjuntos/investigacion_vietnam.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "data" / "mapas"

NOMBRES = {"eeuu": "Estados Unidos", "usmc": "Cuerpo de Marines", "reino_unido": "Reino Unido", "urss": "Unión Soviética", "alemania": "Alemania",
		   "japon": "Japón", "italia": "Italia", "eeuu_vietnam": "Estados Unidos", "vietnam_sur": "Vietnam del Sur",
		   "vietnam_norte": "Vietnam del Norte", "viet_cong": "Viet Cong", "francia_indochina": "Unión Francesa", "australia_vietnam": "Australia y Nueva Zelanda"}

# (id, nombre, descripción, guerra, bioma, paisaje, tamaño, relieve, vegetación, pueblos, [banderas A->B], A, B, {extra})
M = [
	# ---------------------------------------------------------------- Europa occidental 1944-1945
	("h_omaha", "Playa de Omaha", "6 de junio de 1944. La playa más sangrienta del Día D: acantilados, búnkeres y cinco quebradas que suben del arenal a los pueblos.",
	 "segunda_guerra", "costa", "bocage", 1400, 0.6, 0.5, 2,
	 ["Dog Green", "Quebrada D-1 de Vierville", "Easy Red", "Quebrada E-1", "Fox Green", "Saint-Laurent-sur-Mer", "Colleville-sur-Mer"], "eeuu", "alemania",
	 {"nombres_pueblos": ["Vierville-sur-Mer", "Colleville-sur-Mer"], "aviacion": True, "armada": True}),
	("h_pointe_du_hoc", "Pointe du Hoc", "Los rangers trepan con cuerdas un acantilado de treinta metros para silenciar la batería que amenaza las dos playas.",
	 "segunda_guerra", "costa", "", 1000, 0.8, 0.3, 1, ["Pie del acantilado", "Casamata de observación", "Los cráteres", "La batería", "Carretera de la costa"],
	 "eeuu", "alemania", {"nombres_pueblos": ["Saint-Pierre-du-Mont"], "blindados": False}),
	("h_sainte_mere", "Sainte-Mère-Église", "Noche del 5 al 6 de junio de 1944. Paracaidistas dispersos por los campos inundados y el pueblo del campanario.",
	 "segunda_guerra", "campo", "bocage", 1200, 0.3, 0.6, 2, ["Los pantanos del Merderet", "La Fière", "La granja", "Plaza de la iglesia", "Carretera de Carentan", "Neuville-au-Plain"],
	 "eeuu", "alemania", {"nombres_pueblos": ["Sainte-Mère-Église", "Neuville-au-Plain"], "aviacion": False}),
	("h_carentan", "Carentan", "Junio de 1944. La «calzada morada» entre marismas y la ciudad que une Utah con Omaha.",
	 "segunda_guerra", "campo", "bocage", 1200, 0.25, 0.5, 2, ["La calzada", "El puente número cuatro", "La granja Ingouf", "La estación", "Plaza del mercado", "Colina 30"],
	 "eeuu", "alemania", {"nombres_pueblos": ["Carentan", "Saint-Côme-du-Mont"]}),
	("h_caen", "Caen", "Julio de 1944. Los británicos y canadienses entran en una ciudad bombardeada hasta los cimientos.",
	 "segunda_guerra", "campo", "ruinas", 1300, 0.3, 0.3, 4, ["Carpiquet", "La abadía de Ardenne", "La universidad", "El castillo", "Saint-Pierre", "Las riberas del Orne", "Vaucelles"],
	 "reino_unido", "alemania", {"nombres_pueblos": ["Caen", "Carpiquet", "Vaucelles"]}),
	("h_arnhem", "Puente de Arnhem", "Septiembre de 1944. Market Garden: los paracaidistas británicos aguantan en el extremo norte del puente sobre el Rin.",
	 "segunda_guerra", "campo", "ruinas", 1200, 0.2, 0.4, 3, ["Zona de salto de Wolfheze", "Oosterbeek", "El hotel Hartenstein", "La iglesia", "Extremo norte del puente", "Extremo sur del puente"],
	 "reino_unido", "alemania", {"nombres_pueblos": ["Arnhem", "Oosterbeek"], "extra_B": {"vehiculos": {"tanque": "tiger_i"}}}),
	("h_bastogne", "Bastogne", "Diciembre de 1944. Nieve, niebla y bosque: la 101 Aerotransportada rodeada en las Ardenas.",
	 "segunda_guerra", "campo", "nieve", 1400, 0.5, 0.8, 3, ["Bastogne", "El bosque de Jacques", "Foy", "Noville", "Recogne", "Mardasson", "Bizory"],
	 "alemania", "eeuu", {"nombres_pueblos": ["Bastogne", "Foy", "Noville"], "extra_A": {"vehiculos": {"tanque": "panther", "tanque_pesado": "king_tiger"}}}),
	("h_hurtgen", "Bosque de Hürtgen", "Otoño de 1944. Un bosque de abetos tan denso que la artillería revienta en las copas.",
	 "segunda_guerra", "campo", "nieve", 1100, 0.7, 1.0, 2, ["Germeter", "Vossenack", "El barranco del Kall", "Kommerscheidt", "Schmidt"],
	 "eeuu", "alemania", {"nombres_pueblos": ["Vossenack", "Schmidt"], "aviacion": False}),
	("h_remagen", "Puente de Remagen", "Marzo de 1945. El último puente en pie sobre el Rin: los alemanes intentan volarlo mientras los americanos cruzan.",
	 "segunda_guerra", "campo", "", 1100, 0.6, 0.4, 2, ["Las colinas de Remagen", "Remagen", "Puente Ludendorff, orilla oeste", "Puente Ludendorff, orilla este", "Túnel de Erpel", "Erpeler Ley"],
	 "eeuu", "alemania", {"nombres_pueblos": ["Remagen", "Erpel"], "extra_A": {"vehiculos": {"tanque_pesado": "m26_pershing"}}}),
	# ---------------------------------------------------------------- Frente oriental
	("h_moscu", "Las puertas de Moscú", "Diciembre de 1941. Cuarenta grados bajo cero: los siberianos contraatacan con esquís y T-34.",
	 "segunda_guerra", "campo", "nieve", 1400, 0.3, 0.7, 3, ["Volokolamsk", "El cruce de Dubosekovo", "Krasnaya Polyana", "Kryukovo", "El canal Moscú-Volga"],
	 "urss", "alemania", {"nombres_pueblos": ["Volokolamsk", "Kryukovo", "Krasnaya Polyana"], "extra_A": {"vehiculos": {"tanque": "t34_76", "tanque_pesado": "kv1"}},
						  "extra_B": {"vehiculos": {"tanque": "panzer_iii"}}}),
	("h_stalingrado", "Stalingrado", "Otoño de 1942. Cada casa es una fortaleza: los soldados se disputan la ciudad piso a piso a orillas del Volga.",
	 "segunda_guerra", "puerto", "ruinas", 1400, 0.3, 0.2, 6, ["Embarcadero del Volga", "La casa de Pávlov", "El molino de Gerhardt", "La plaza del Primero de Mayo", "El elevador de grano", "Mamáyev Kurgán", "La estación central", "La fábrica de tractores"],
	 "urss", "alemania", {"nombres_pueblos": ["Barrio central", "Barrio de las fábricas", "Barrio sur", "Krasny Oktyabr", "Barrikady", "Spartanovka"],
						  "extra_A": {"vehiculos": {"tanque": "t34_76", "lanzacohetes_movil": "katiusha"}}, "aviacion": True}),
	("h_prokhorovka", "Prójorovka", "12 de julio de 1943. La gran batalla de carros de Kursk: cientos de T-34 cargan contra los Tiger por la estepa.",
	 "segunda_guerra", "campo", "estepa", 1800, 0.2, 0.2, 2, ["El terraplén del ferrocarril", "El koljós Oktyabrsky", "La cota 252,2", "El granjero de Storozhevoye", "Prójorovka", "El río Psel"],
	 "alemania", "urss", {"nombres_pueblos": ["Prójorovka", "Storozhevoye"], "extra_A": {"vehiculos": {"tanque": "tiger_i", "tanque_pesado": "panther"}}}),
	("h_bagration", "Operación Bagration", "Junio de 1944. El Ejército Rojo rompe el frente en Bielorrusia entre pantanos y bosques.",
	 "segunda_guerra", "campo", "", 1600, 0.25, 0.8, 3, ["Los pantanos del Berézina", "Bobruisk", "El puente de la carretera", "Vítebsk", "La estación de Minsk"],
	 "urss", "alemania", {"nombres_pueblos": ["Bobruisk", "Vítebsk", "Minsk"]}),
	("h_seelow", "Colinas de Seelow", "Abril de 1945. La última línea antes de Berlín: reflectores, barro del Oder y miles de cañones.",
	 "segunda_guerra", "campo", "", 1400, 0.6, 0.4, 2, ["Orilla del Oder", "Los diques del Oderbruch", "La estación de Seelow", "Seelow", "Diedersdorf"],
	 "urss", "alemania", {"nombres_pueblos": ["Seelow", "Diedersdorf"], "extra_A": {"vehiculos": {"tanque_pesado": "is2", "lanzacohetes_movil": "katiusha"}}}),
	("h_berlin", "Berlín", "Abril y mayo de 1945. Las calles de la capital del Reich: el puente Moltke, el Ministerio del Interior y el Reichstag.",
	 "segunda_guerra", "campo", "ruinas", 1300, 0.2, 0.2, 6, ["La estación de Anhalter", "El puente Moltke", "La casa de Himmler", "El Tiergarten", "La Puerta de Brandeburgo", "La Ópera Kroll", "El Reichstag"],
	 "urss", "alemania", {"nombres_pueblos": ["Moabit", "Tiergarten", "Mitte", "Kreuzberg", "Schöneberg", "Charlottenburg"],
						  "extra_A": {"vehiculos": {"tanque_pesado": "is2"}}, "extra_B": {"vehiculos": {"tanque_pesado": "king_tiger"}}}),
	# ---------------------------------------------------------------- África e Italia
	("h_tobruk", "Tobruk", "1941. Las «ratas de Tobruk» aguantan meses de asedio en el desierto libio.",
	 "segunda_guerra", "desierto", "", 1400, 0.3, 0.2, 2, ["El puerto", "El perímetro R33", "La cota de Ras el Madauar", "El Adem", "Bir el Gubi"],
	 "alemania", "reino_unido", {"nombres_pueblos": ["Tobruk", "El Adem"], "extra_A": {"vehiculos": {"tanque": "panzer_iii"}}, "extra_B": {"vehiculos": {"tanque": "matilda_ii"}}}),
	("h_alamein", "El Alamein", "Octubre de 1942. Montgomery contra Rommel: campos de minas, la cresta de Miteiriya y una noche de mil cañones.",
	 "segunda_guerra", "desierto", "", 1800, 0.25, 0.1, 1, ["El jardín del diablo", "La cresta de Miteiriya", "Kidney Ridge", "Tel el Aqqaqir", "El Alamein", "La depresión de Qattara"],
	 "reino_unido", "alemania", {"nombres_pueblos": ["El Alamein"], "extra_A": {"vehiculos": {"tanque": "crusader", "tanque_pesado": "sherman_firefly"}},
								 "extra_B": {"vehiculos": {"antiaereo": "flak_88"}}}),
	("h_kasserine", "Paso de Kasserine", "Febrero de 1943. El bautismo de fuego estadounidense frente al Afrika Korps entre montañas desnudas.",
	 "segunda_guerra", "desierto", "montana", 1400, 0.7, 0.1, 1, ["Sidi Bou Zid", "El paso", "Djebel Chambi", "Thala", "Kasserine"],
	 "alemania", "eeuu", {"nombres_pueblos": ["Kasserine"]}),
	("h_sicilia", "Sicilia", "Julio de 1943. Desembarco en Gela, olivares, muros de piedra y pueblos en lo alto.",
	 "segunda_guerra", "costa", "montana", 1400, 0.6, 0.4, 3, ["La playa de Gela", "Piano Lupo", "Niscemi", "Biazzo Ridge", "Ponte Olivo", "Troina"],
	 "eeuu", "italia", {"nombres_pueblos": ["Gela", "Niscemi", "Troina"]}),
	("h_cassino", "Monte Cassino", "Invierno y primavera de 1944. La abadía en lo alto, el pueblo en ruinas y el río Rápido: cuatro batallas para abrir el camino a Roma.",
	 "segunda_guerra", "campo", "montana", 1400, 0.9, 0.3, 2, ["El río Rápido", "Cassino", "La cota 593", "La Colina del Calvario", "La cota del Monasterio", "La abadía"],
	 "reino_unido", "alemania", {"nombres_pueblos": ["Cassino", "Caira"], "nombre_volcan": "Monte Cassino"}),
	("h_anzio", "Anzio", "Enero de 1944. Un desembarco por sorpresa que se convierte en un asedio en la llanura pantanosa.",
	 "segunda_guerra", "costa", "", 1400, 0.25, 0.4, 2, ["La playa de Anzio", "Nettuno", "La fábrica de Aprilia", "El paso elevado", "Cisterna"],
	 "eeuu", "alemania", {"nombres_pueblos": ["Anzio", "Aprilia"]}),
	# ---------------------------------------------------------------- Pacífico y Asia
	("h_pearl_harbor", "Pearl Harbor", "7 de diciembre de 1941, domingo por la mañana. Los aviones japoneses atacan la base de la flota en Oahu.",
	 "segunda_guerra", "puerto", "tropical", 1400, 0.4, 0.4, 2, ["Ford Island", "Hickam Field", "La fila de acorazados", "El astillero", "Wheeler Field"],
	 "japon", "usmc", {"nombres_pueblos": ["Pearl City", "Aiea"], "aviacion": True, "armada": True}),
	("h_guadalcanal", "Guadalcanal", "Agosto a octubre de 1942. Los marines defienden Henderson Field en una isla de selva, lluvia y malaria.",
	 "segunda_guerra", "costa", "selva", 1500, 0.6, 1.0, 1, ["Playa Roja", "Henderson Field", "El río Ilu", "La cresta de Edson", "El río Matanikau", "Monte Austen"],
	 "usmc", "japon", {"nombres_pueblos": ["Lunga"], "armada": True}),
	("h_tarawa", "Tarawa", "Noviembre de 1943. Betio, un atolón diminuto: la marea baja deja las lanchas encalladas en el arrecife.",
	 "segunda_guerra", "islas", "tropical", 1100, 0.15, 0.5, 0, ["Red Beach 1", "Red Beach 2", "El muelle largo", "La pista de Betio", "El búnker de mando", "La punta de Takarongo"],
	 "usmc", "japon", {}),
	("h_saipan", "Saipán", "Junio de 1944. Montañas, cañaverales y la carga banzai más grande de la guerra.",
	 "segunda_guerra", "costa", "tropical", 1500, 0.7, 0.6, 2, ["Las playas de Charan Kanoa", "El aeródromo de Aslito", "La garganta de la Muerte", "El monte Tapotchau", "Garapan", "Marpi Point"],
	 "usmc", "japon", {"nombres_pueblos": ["Garapan", "Charan Kanoa"], "nombre_volcan": "Monte Tapotchau"}),
	("h_peleliu", "Peleliu", "Septiembre de 1944. Coral, calor de cuarenta grados y la cresta de Umurbrogol llena de cuevas.",
	 "segunda_guerra", "islas", "montana", 1200, 0.7, 0.3, 0, ["Orange Beach", "El aeródromo", "La Punta", "La cresta de Umurbrogol", "La Bolsa de la China"],
	 "usmc", "japon", {}),
	("h_iwo_jima", "Iwo Jima", "Febrero de 1945. Arena volcánica negra en la que se hunden las botas, el monte Suribachi y cuevas por todas partes.",
	 "segunda_guerra", "costa", "volcan", 1400, 0.5, 0.1, 0, ["Playa Verde", "Playa Roja", "El aeródromo número 1", "El aeródromo número 2", "La cota 382", "La Picadora de Carne", "Punta Kitano"],
	 "usmc", "japon", {"nombre_volcan": "Monte Suribachi", "armada": True}),
	("h_okinawa", "Okinawa", "Abril a junio de 1945. La línea Shuri bajo la lluvia, el barro y los kamikazes.",
	 "segunda_guerra", "costa", "tropical", 1600, 0.6, 0.6, 3, ["Las playas de Hagushi", "Cacto Ridge", "Kakazu Ridge", "Sugar Loaf Hill", "El castillo de Shuri", "Naha"],
	 "usmc", "japon", {"nombres_pueblos": ["Naha", "Shuri", "Yonabaru"]}),
	("h_kohima", "Kohima", "Abril de 1944. En las montañas de la India, británicos e indios y japoneses luchan a los dos lados de una pista de tenis.",
	 "segunda_guerra", "campo", "selva", 1200, 0.9, 1.0, 2, ["La cresta de Kohima", "La pista de tenis", "Garrison Hill", "Jail Hill", "El bungalow del comisario", "Naga Village"],
	 "japon", "reino_unido", {"nombres_pueblos": ["Kohima", "Naga Village"], "aviacion": False}),
	("h_kokoda", "Sendero de Kokoda", "1942. Australianos y japoneses en un sendero de montaña por la selva de Nueva Guinea.",
	 "segunda_guerra", "campo", "selva", 1300, 1.0, 1.0, 2, ["Kokoda", "Isurava", "La cresta de Brigade Hill", "Ioribaiwa", "Imita Ridge"],
	 "japon", "reino_unido", {"nombres_pueblos": ["Kokoda", "Isurava"], "aviacion": False, "blindados": False}),
	# ---------------------------------------------------------------- Vietnam
	("v_ia_drang", "Valle de Ia Drang", "Noviembre de 1965. La primera gran batalla: la caballería aérea aterriza en la zona X-Ray al pie del monte Chu Pong.",
	 "vietnam", "campo", "selva", 1300, 0.6, 0.8, 1, ["Zona de aterrizaje X-Ray", "El lecho seco del arroyo", "El pelotón perdido", "Zona de aterrizaje Albany", "Ladera del Chu Pong"],
	 "eeuu_vietnam", "vietnam_norte", {"nombre_volcan": "Monte Chu Pong", "helicopteros": True}),
	("v_hue", "Hue", "Febrero de 1968, ofensiva del Tet. Combate casa por casa en la antigua capital imperial y su Ciudadela.",
	 "vietnam", "puerto", "ruinas", 1300, 0.2, 0.3, 5, ["El complejo del MACV", "El puente del río Perfume", "La universidad", "La puerta Thuong Tu", "La Ciudadela", "La torre de la bandera", "El palacio imperial"],
	 "eeuu_vietnam", "vietnam_norte", {"nombres_pueblos": ["Ciudad nueva", "Ciudadela", "Gia Hoi", "Barrio de la estación", "Phu Cam"], "helicopteros": True}),
	("v_saigon_tet", "Saigón, Tet de 1968", "31 de enero de 1968. Comandos del Viet Cong asaltan la embajada, el palacio y la radio en mitad de la noche.",
	 "vietnam", "puerto", "ruinas", 1200, 0.15, 0.3, 4, ["El hipódromo de Phu Tho", "La emisora de radio", "El palacio presidencial", "La embajada de Estados Unidos", "El aeropuerto de Tan Son Nhut"],
	 "viet_cong", "eeuu_vietnam", {"nombres_pueblos": ["Cholon", "Distrito 1", "Gia Dinh", "Tan Son Nhut"], "helicopteros": True}),
	("v_khe_sanh", "Khe Sanh", "Enero a abril de 1968. Una base de marines sitiada en las montañas, abastecida solo por el aire bajo la niebla y los obuses.",
	 "vietnam", "campo", "montana", 1500, 0.8, 0.7, 1, ["La pista de la base", "El depósito de munición", "La colina 861", "La colina 881 Sur", "La colina 950", "Lang Vei"],
	 "vietnam_norte", "eeuu_vietnam", {"nombres_pueblos": ["Khe Sanh"], "helicopteros": True, "extra_A": {"vehiculos": {"tanque": "pt76"}}}),
	("v_hamburger_hill", "Colina Hamburguesa", "Mayo de 1969. Diez asaltos colina arriba, bajo la lluvia, en el valle de A Shau.",
	 "vietnam", "campo", "montana", 1100, 1.0, 1.0, 0, ["Zona de aterrizaje del valle", "La primera cresta", "Los búnkeres de la ladera", "El collado", "La cima de la colina 937"],
	 "eeuu_vietnam", "vietnam_norte", {"helicopteros": True, "blindados": False, "nombre_volcan": "Dong Ap Bia"}),
	("v_cu_chi", "Túneles de Cu Chi", "1966. Operación Crimp: soldados buscan la red de túneles bajo los arrozales y la selva al noroeste de Saigón.",
	 "vietnam", "campo", "selva", 1200, 0.2, 0.9, 3, ["El arrozal", "La aldea de Ben Suc", "El bosque de Ho Bo", "La red de túneles", "El cuartel subterráneo"],
	 "eeuu_vietnam", "viet_cong", {"nombres_pueblos": ["Ben Suc", "Cu Chi", "Phu Hoa"], "helicopteros": True, "extra_B": {"tuneles": 8}}),
	("v_long_tan", "Long Tan", "18 de agosto de 1966. Una compañía australiana y neozelandesa rodeada en una plantación de caucho bajo un monzón.",
	 "vietnam", "campo", "selva", 1000, 0.2, 0.9, 1, ["La base de Nui Dat", "La linde de la plantación", "Las tres chozas", "El claro", "La plantación de caucho de Long Tan"],
	 "viet_cong", "australia_vietnam", {"nombres_pueblos": ["Long Tan"], "helicopteros": True}),
	("v_mekong", "Delta del Mekong", "1967-1969. Patrulleras fluviales, sampanes y aldeas entre canales, arrozales y manglares.",
	 "vietnam", "puerto", "selva", 1300, 0.15, 0.8, 3, ["La base flotante", "El canal de Ben Tre", "La aldea de pescadores", "El mercado flotante", "Los manglares", "El puesto del Viet Cong"],
	 "eeuu_vietnam", "viet_cong", {"nombres_pueblos": ["Ben Tre", "My Tho", "Cai Be"], "helicopteros": True, "armada": True}),
	("v_dak_to", "Dak To", "Noviembre de 1967. La colina 875 en la frontera de las Tierras Altas Centrales.",
	 "vietnam", "campo", "montana", 1200, 0.9, 0.9, 1, ["La base de fuego", "La colina 724", "La colina 875", "La cresta de los búnkeres", "Dak To"],
	 "eeuu_vietnam", "vietnam_norte", {"nombres_pueblos": ["Dak To"], "helicopteros": True}),
	("v_ho_chi_minh", "El sendero Ho Chi Minh", "1968. Columnas de porteadores y camiones bajan de noche por la selva de Laos esquivando los bombardeos.",
	 "vietnam", "campo", "selva", 1600, 0.8, 1.0, 2, ["El paso de Mu Gia", "El depósito escondido", "El vado del río", "El puesto antiaéreo", "Tchepone"],
	 "vietnam_norte", "eeuu_vietnam", {"nombres_pueblos": ["Tchepone", "Ban Karai"], "helicopteros": True}),
	("v_an_loc", "An Loc", "Abril de 1972, ofensiva de Pascua. Los survietnamitas resisten en una ciudad cercada por carros T-54.",
	 "vietnam", "campo", "ruinas", 1300, 0.2, 0.5, 3, ["La plantación de Quan Loi", "La colina Windy", "El mercado", "El cuartel general", "Las ruinas de An Loc"],
	 "vietnam_norte", "vietnam_sur", {"nombres_pueblos": ["An Loc", "Quan Loi", "Loc Ninh"], "helicopteros": True}),
	("v_saigon_1975", "Saigón, abril de 1975", "30 de abril de 1975. Los carros entran en Saigón y los últimos helicópteros despegan de los tejados.",
	 "vietnam", "puerto", "ruinas", 1300, 0.15, 0.3, 4, ["El puente de Newport", "El aeropuerto de Tan Son Nhut", "La embajada", "La catedral", "El palacio de la Independencia"],
	 "vietnam_norte", "vietnam_sur", {"nombres_pueblos": ["Gia Dinh", "Distrito 1", "Cholon", "Thu Duc"], "helicopteros": True}),
	("v_dien_bien_phu", "Dien Bien Phu", "Marzo a mayo de 1954. El Viet Minh sube artillería a las montañas y cerca la guarnición francesa del valle.",
	 "vietnam", "campo", "montana", 1400, 0.7, 0.6, 2, ["Las montañas del Viet Minh", "Béatrice", "Gabrielle", "Eliane", "Dominique", "La pista de aterrizaje", "El cuartel de De Castries"],
	 "vietnam_norte", "francia_indochina", {"nombres_pueblos": ["Muong Thanh"], "helicopteros": False, "aviacion": True}),
]


# 1.4.0: fecha de inicio de cada batalla (los aniversarios se destacan en el menú en su fecha). Para las batallas largas o
# sin día concreto, el día en que empezó la operación principal que representa el mapa.
ANIVERSARIOS = {
	"h_omaha": "1944-06-06", "h_pointe_du_hoc": "1944-06-06", "h_sainte_mere": "1944-06-06", "h_carentan": "1944-06-10", "h_caen": "1944-07-08",
	"h_arnhem": "1944-09-17", "h_bastogne": "1944-12-20", "h_hurtgen": "1944-11-02", "h_remagen": "1945-03-07", "h_moscu": "1941-12-05",
	"h_stalingrado": "1942-09-13", "h_prokhorovka": "1943-07-12", "h_bagration": "1944-06-22", "h_seelow": "1945-04-16", "h_berlin": "1945-04-20",
	"h_tobruk": "1941-04-10", "h_alamein": "1942-10-23", "h_kasserine": "1943-02-19", "h_sicilia": "1943-07-10", "h_cassino": "1944-01-17",
	"h_anzio": "1944-01-22", "h_pearl_harbor": "1941-12-07", "h_guadalcanal": "1942-08-07", "h_tarawa": "1943-11-20", "h_saipan": "1944-06-15",
	"h_peleliu": "1944-09-15", "h_iwo_jima": "1945-02-19", "h_okinawa": "1945-04-01", "h_kohima": "1944-04-04", "h_kokoda": "1942-07-21",
	"v_ia_drang": "1965-11-14", "v_hue": "1968-01-31", "v_saigon_tet": "1968-01-31", "v_khe_sanh": "1968-01-21", "v_hamburger_hill": "1969-05-10",
	"v_cu_chi": "1966-01-08", "v_long_tan": "1966-08-18", "v_mekong": "1967-06-01", "v_dak_to": "1967-11-03", "v_ho_chi_minh": "1968-11-15",
	"v_an_loc": "1972-04-13", "v_saigon_1975": "1975-04-30", "v_dien_bien_phu": "1954-03-13",
}

# 1.4.0: un lugar histórico escondido junto a una bandera de cada batalla: se anuncia al encontrarlo y se guarda en el perfil.
LUGARES = {
	"h_omaha": ("Dog Green", "Los restos de una lancha de desembarco", "Aquí desembarcaron las primeras compañías del 116 de Infantería bajo el fuego de las ametralladoras de Vierville."),
	"h_pointe_du_hoc": ("La batería", "Un emplazamiento vacío", "Los rangers encontraron los cañones retirados de sus casamatas y los inutilizaron tierra adentro."),
	"h_sainte_mere": ("Plaza de la iglesia", "El campanario", "Un paracaidista quedó colgado de este campanario durante el combate de la plaza, la noche del desembarco aéreo."),
	"h_carentan": ("La calzada", "La calzada entre marismas", "Los paracaidistas avanzaron en fila por este terraplén elevado, sin sitio donde cubrirse."),
	"h_caen": ("La abadía de Ardenne", "La torre de la abadía", "Desde sus torres se dominaba el avance canadiense hacia Caen."),
	"h_arnhem": ("Extremo norte del puente", "Las casas junto al puente", "Un batallón británico aguantó aquí varios días esperando a un ejército que no llegó."),
	"h_bastogne": ("El bosque de Jacques", "Las trincheras del bosque", "Agujeros de tirador en la nieve, donde la 101 Aerotransportada pasó el cerco de diciembre."),
	"h_hurtgen": ("El barranco del Kall", "El sendero del Kall", "Un camino de carros demasiado estrecho para los tanques, que se despeñaban por la ladera."),
	"h_remagen": ("Puente Ludendorff, orilla oeste", "Las torres del puente", "Las cargas de demolición fallaron y los americanos cruzaron el Rin por aquí."),
	"h_moscu": ("El cruce de Dubosekovo", "El cruce del ferrocarril", "Lugar de la defensa de los soldados de Panfílov, una de las leyendas de la batalla de Moscú."),
	"h_stalingrado": ("La casa de Pávlov", "El sótano de la casa", "Un puñado de soldados soviéticos defendió este edificio durante unos dos meses."),
	"h_prokhorovka": ("La cota 252,2", "La cota 252,2", "Sobre esta loma chocaron los blindados soviéticos y alemanes el 12 de julio de 1943."),
	"h_bagration": ("Los pantanos del Berézina", "Las sendas de troncos", "Los soviéticos cruzaron los pantanos por caminos de troncos que los alemanes creían intransitables."),
	"h_seelow": ("Los diques del Oderbruch", "Los diques inundados", "Los reflectores soviéticos del ataque nocturno deslumbraron a los suyos en la niebla y el humo."),
	"h_berlin": ("El Reichstag", "Los muros del Reichstag", "Los soldados soviéticos llenaron sus paredes de nombres y fechas al acabar la batalla."),
	"h_tobruk": ("El perímetro R33", "Un puesto del perímetro", "Los defensores, llamados «las ratas de Tobruk», resistieron aquí meses de asedio."),
	"h_alamein": ("El jardín del diablo", "Un pasillo entre minas", "Los zapadores abrieron pasillos en estos campos de minas la noche del ataque."),
	"h_kasserine": ("El paso", "La garganta del paso", "Primer gran choque de las tropas americanas contra el Afrika Korps."),
	"h_sicilia": ("Biazzo Ridge", "La cresta de Biazzo", "Paracaidistas dispersos frenaron aquí a los blindados alemanes que bajaban hacia la playa."),
	"h_cassino": ("La abadía", "Las ruinas de la abadía", "El monasterio fue bombardeado y sus ruinas se convirtieron en una fortaleza."),
	"h_anzio": ("La fábrica de Aprilia", "La fábrica", "Los soldados la llamaban así; fue tomada y perdida varias veces durante el cerco de la cabeza de playa."),
	"h_pearl_harbor": ("La fila de acorazados", "El amarre del Arizona", "El acorazado Arizona se hundió en este amarre con más de mil hombres a bordo."),
	"h_guadalcanal": ("La cresta de Edson", "La cresta de Edson", "Los marines de Edson defendieron esta cresta que protegía el aeródromo Henderson."),
	"h_tarawa": ("El muelle largo", "El muelle de Betio", "Con la marea baja, muchas lanchas encallaron en el arrecife y los marines vadearon hasta aquí."),
	"h_saipan": ("Marpi Point", "Los acantilados de Marpi", "Escenario de los suicidios de civiles al final de la batalla."),
	"h_peleliu": ("La cresta de Umurbrogol", "Las cuevas de la cresta", "Una red de cuevas fortificadas que costó semanas de combate."),
	"h_iwo_jima": ("La cota 382", "La cota 382", "Parte de la línea fortificada del norte que los marines llamaron la Picadora de Carne."),
	"h_okinawa": ("Sugar Loaf Hill", "La colina de Sugar Loaf", "Una pequeña colina que cambió de manos muchas veces en una semana."),
	"h_kohima": ("La pista de tenis", "La pista de tenis", "Las trincheras de los dos bandos quedaron a pocos metros, a cada lado de esta pista."),
	"h_kokoda": ("Isurava", "El memorial de Isurava", "Aquí resistieron los australianos el primer gran ataque japonés en el sendero."),
	"v_ia_drang": ("Zona de aterrizaje X-Ray", "La zona X-Ray", "Primera gran batalla entre el ejército de Estados Unidos y el norvietnamita, con tropas llegadas en helicóptero."),
	"v_hue": ("La Ciudadela", "Los muros de la Ciudadela", "La antigua ciudad imperial fue recuperada calle a calle durante casi un mes."),
	"v_saigon_tet": ("La embajada de Estados Unidos", "El muro de la embajada", "Un comando del Viet Cong entró en el recinto la primera noche del Tet."),
	"v_khe_sanh": ("La colina 881 Sur", "La colina 881 Sur", "Puesto avanzado de los marines, abastecido desde el aire durante todo el asedio."),
	"v_hamburger_hill": ("La cima de la colina 937", "La cima", "Tras diez días de asaltos, la colina fue abandonada poco después de tomarla."),
	"v_cu_chi": ("La red de túneles", "Una trampilla oculta", "Kilómetros de túneles con hospitales, cocinas y depósitos bajo la selva."),
	"v_long_tan": ("La plantación de caucho de Long Tan", "La cruz de Long Tan", "Una compañía australiana resistió bajo la lluvia monzónica a una fuerza muy superior."),
	"v_mekong": ("La base flotante", "La base flotante", "La Fuerza Fluvial Móvil vivía en barcos y desembarcaba en los canales del delta."),
	"v_dak_to": ("La colina 875", "La colina 875", "Una de las batallas más duras de las tierras altas centrales, en noviembre de 1967."),
	"v_ho_chi_minh": ("El paso de Mu Gia", "El paso de Mu Gia", "Uno de los pasos de montaña por donde los camiones cruzaban hacia Laos bajo los bombardeos."),
	"v_an_loc": ("Las ruinas de An Loc", "El cuartel de la guarnición", "La guarnición survietnamita resistió aquí un asedio de más de dos meses."),
	"v_saigon_1975": ("El palacio de la Independencia", "La verja del palacio", "Un carro norvietnamita derribó esta verja el 30 de abril de 1975."),
	"v_dien_bien_phu": ("Béatrice", "El reducto Béatrice", "Primer punto fuerte francés en caer, la primera noche del ataque."),
}

# 1.4.0: batallas con clima cambiante (el generador lo activa con la opción «Clima cambiante: cuando el mapa lo pida»).
CLIMAS = {
	"h_bastogne": {"dinamico": True, "inicial": "nieve", "estados": {"nieve": 4, "niebla": 3, "despejado": 1}},
	"h_hurtgen": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 3, "niebla": 3, "nieve": 2}},
	"h_moscu": {"dinamico": True, "inicial": "nieve", "estados": {"nieve": 4, "viento": 2, "despejado": 1}},
	"h_omaha": {"dinamico": True, "inicial": "viento", "estados": {"viento": 3, "despejado": 2, "lluvia": 1}},
	"h_seelow": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 3, "despejado": 2}},
	"h_guadalcanal": {"dinamico": True, "estados": {"lluvia": 3, "tormenta": 2, "despejado": 2}},
	"h_okinawa": {"dinamico": True, "estados": {"lluvia": 4, "tormenta": 1, "despejado": 2}},
	"h_kohima": {"dinamico": True, "estados": {"lluvia": 3, "niebla": 2, "despejado": 2}},
	"v_khe_sanh": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 4, "lluvia": 2, "despejado": 1}},
	"v_long_tan": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 3, "tormenta": 3, "despejado": 1}},
	"v_mekong": {"dinamico": True, "estados": {"lluvia": 3, "tormenta": 2, "despejado": 2}},
	"v_hue": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 3, "niebla": 2, "despejado": 1}},
}


def ficha(m) -> dict:
	(ident, nombre, desc, guerra, bioma, paisaje, tamano, relieve, veg, pueblos, banderas, a, b, extra) = m
	extra = dict(extra)
	eq_a = {"nombre": NOMBRES[a], "nacion": a, **extra.pop("extra_A", {})}
	eq_b = {"nombre": NOMBRES[b], "nacion": b, **extra.pop("extra_B", {})}
	f = {"formato": 1, "generador": 1, "id": ident, "orden": 100 + [x[0] for x in M].index(ident), "nombre": nombre, "descripcion": desc,
		 "guerra": guerra, "historico": True, "bioma": bioma, "paisaje": paisaje, "tamano": tamano, "semilla": abs(hash(ident)) % 100000 + 1944,
		 "relieve": relieve, "num_banderas": len(banderas), "num_pueblos": pueblos, "vegetacion": veg, "aviacion": True,
		 "armada": bioma in ("costa", "islas", "puerto"), "blindados": True, "nombres_banderas": banderas, "orden_banderas": True,
		 "equipos": {"A": eq_a, "B": eq_b}}
	f.update(extra)
	if ident in ANIVERSARIOS:
		f["aniversario"] = ANIVERSARIOS[ident]
	if ident in LUGARES:
		cerca, nombre_l, texto = LUGARES[ident]
		f["secretos"] = [{"tipo": "lugar", "cerca": cerca, "nombre": nombre_l, "texto": texto}]
	if ident in CLIMAS:
		f["clima"] = CLIMAS[ident]
	return f


def main() -> int:
	DESTINO.mkdir(parents=True, exist_ok=True)
	for m in M:
		f = ficha(m)
		# La semilla tiene que ser estable entre ejecuciones (hash() cambia en cada proceso).
		f["semilla"] = sum((i + 1) * ord(c) for i, c in enumerate(f["id"])) % 100000 + 1944
		(DESTINO / f"{f['id']}.json").write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding="utf-8")
	print(f"{len(M)} mapas históricos en {DESTINO}")
	return 0


if __name__ == "__main__":
	sys.exit(main())
