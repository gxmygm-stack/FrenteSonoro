r"""Crea los mapas de las batallas históricas (data/mapas/h_*.json) de la Segunda Guerra Mundial y de Vietnam.

Uso: .venv\Scripts\python.exe herramientas\crear_mapas_historicos.py

Cada mapa es una ficha corta del generador: forma del terreno (bioma), paisaje, tamaño, relieve, los lugares reales
de la batalla como banderas (de la base del primer bando a la del segundo) y los dos ejércitos con sus vehículos.
El primer bando (A) es siempre el que ataca o desembarca; las campañas de los dos lados usan el mismo mapa.
Fuentes: adjuntos/investigacion_segunda_guerra.md, adjuntos/investigacion_vietnam.md, adjuntos/investigacion_polonia y
adjuntos/investigacion_china/china.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "data" / "mapas"

NOMBRES = {"eeuu": "Estados Unidos", "usmc": "Cuerpo de Marines", "reino_unido": "Reino Unido", "urss": "Unión Soviética", "alemania": "Alemania",
		   "japon": "Japón", "italia": "Italia", "eeuu_vietnam": "Estados Unidos", "vietnam_sur": "Vietnam del Sur",
		   "vietnam_norte": "Vietnam del Norte", "viet_cong": "Viet Cong", "francia_indochina": "Unión Francesa", "australia_vietnam": "Australia y Nueva Zelanda",
		   "polonia_1939": "Polonia", "polonia_oeste": "Polonia", "polonia_este": "Polonia", "polonia_francia": "Polonia", "alemania_1939": "Alemania",
		   "china": "China", "china_x": "China", "japon_1937": "Japón", "usmc_vietnam": "Cuerpo de Marines"}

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
						  "extra_A": {"vehiculos": {"tanque": "t34_76", "lanzacohetes_movil": "katiusha"}}, "aviacion": True, "submarinos": False}),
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
	# ---------------------------------------------------------------- Polonia, septiembre de 1939 (1.4.8)
	# Fuentes: adjuntos/investigacion_polonia/1939.md. Los nombres de lugar llevan sus diacríticos polacos.
	("h_westerplatte", "Westerplatte", "Del 1 al 7 de septiembre de 1939. Una península de arena y bosque a la entrada del puerto de Danzig: unos doscientos soldados polacos aguantan siete días al acorazado Schleswig-Holstein, a los Stukas y a los asaltos.",
	 "segunda_guerra", "puerto", "", 900, 0.1, 0.8, 1, ["Placówka Prom", "Placówka Wał", "Placówka Fort", "Wartownia nr 5", "Elektrownia", "Wartownia nr 1", "Koszary"],
	 "alemania_1939", "polonia_1939", {"nombres_pueblos": ["Nowy Port"], "armada": True, "aviacion": False, "blindados": False,
									   "extra_B": {"vehiculos": {"destructor": "", "lancha": ""}}}),
	("h_mokra", "Mokra", "1 de septiembre de 1939. La Brigada de Caballería de Volinia, pie a tierra, con cañones antitanque y fusiles Ur, frena a la 4.ª División Panzer entre trigales, bosques y la vía del tren blindado Śmiały.",
	 "segunda_guerra", "campo", "", 1300, 0.2, 0.5, 3, ["Rębielice Szlacheckie", "Wilkowiecko", "Izbiska", "Łobodno", "Mokra", "La vía del ferrocarril"],
	 "alemania_1939", "polonia_1939", {"nombres_pueblos": ["Mokra", "Wilkowiecko", "Kłobuck"]}),
	("h_wizna", "Wizna", "Del 7 al 10 de septiembre de 1939. Unos setecientos hombres del capitán Raginis en una línea de búnkeres sobre el Narew y los pantanos del Biebrza, contra el cuerpo blindado de Guderian.",
	 "segunda_guerra", "campo", "", 1300, 0.2, 0.4, 2, ["Búnker de Giełczyn", "El puente del Narew", "Wizna", "Búnker de Kurpiki", "Búnker de Maliszewo", "Grądy-Woniecko", "Góra Strękowa"],
	 "alemania_1939", "polonia_1939", {"nombres_pueblos": ["Wizna", "Grądy-Woniecko"]}),
	("h_varsovia_1939", "Varsovia, septiembre de 1939", "Del 8 al 28 de septiembre de 1939. Barricadas de tranvías volcados en Ochota y Wola frenan a la 4.ª División Panzer a las puertas de la capital; después, tres semanas de asedio.",
	 "segunda_guerra", "campo", "ruinas", 1200, 0.15, 0.2, 4, ["El aeródromo de Okęcie", "El fuerte Bema", "El reducto de Wola", "La barricada de la calle Grójecka", "La calle Wolska", "El mercado Zieleniak", "La plaza Narutowicza"],
	 "alemania_1939", "polonia_1939", {"nombres_pueblos": ["Ochota", "Wola", "Okęcie", "Śródmieście"]}),
	("h_bzura", "El Bzura", "Del 9 al 22 de septiembre de 1939. La mayor batalla de la campaña: los ejércitos Poznań y Pomorze cruzan el Bzura de noche y hacen retroceder a una división alemana entre trigales, estanques y aldeas.",
	 "segunda_guerra", "campo", "", 1600, 0.2, 0.5, 4, ["El vado de Sobota", "Łęczyca", "Piątek", "Góra Świętej Małgorzaty", "El palacio de Walewice", "Głowno", "Stryków"],
	 "polonia_1939", "alemania_1939", {"nombres_pueblos": ["Łęczyca", "Piątek", "Głowno", "Stryków"]}),
	("h_kampinos", "El bosque de Kampinos", "Del 17 al 20 de septiembre de 1939. Tras el Bzura, lo que queda de los ejércitos polacos cruza el río de noche y se abre paso por el bosque de Kampinos hacia Varsovia.",
	 "segunda_guerra", "campo", "", 1500, 0.2, 0.95, 3, ["Brochów", "El vado de Witkowice", "La linde de la Puszcza Kampinoska", "Sieraków", "Wólka Węglowa", "Młociny"],
	 "polonia_1939", "alemania_1939", {"nombres_pueblos": ["Brochów", "Sieraków", "Wólka Węglowa"]}),
	# ---------------------------------------------------------------- Polacos en el Oeste, 1940-1945 (1.4.8)
	# Fuentes: adjuntos/investigacion_polonia/oeste.md.
	("h_inglaterra_1940", "El cielo de Inglaterra", "Agosto a octubre de 1940. La batalla de Inglaterra: desde Northolt despegan los Hurricane del escuadrón 303 contra los bombarderos que cruzan el Canal hacia los muelles de Londres.",
	 "segunda_guerra", "campo", "bocage", 2600, 0.2, 0.4, 3, ["Dover", "Borough Green", "Biggin Hill", "El estuario del Támesis", "Los muelles del East End", "RAF Northolt"],
	 "alemania_1939", "polonia_oeste", {"nombres_pueblos": ["Dover", "Londres", "Northolt"], "aviacion": True, "blindados": False, "armada": False}),
	("h_gazala", "Gazala", "Del 15 al 17 de diciembre de 1941. La Brigada de los Cárpatos ataca las cotas fortificadas de la línea de Gazala; en la cota 183, los Universal Carrier cargan como caballería sobre orugas.",
	 "segunda_guerra", "desierto", "", 1400, 0.3, 0.05, 1, ["Ain el-Gazala", "La cota 183", "La cota 187", "La Via Balbia", "El wadi de aproximación"],
	 "italia", "polonia_oeste", {"nombres_pueblos": ["Ain el-Gazala"]}),
	("h_piedimonte", "Piedimonte San Germano", "Del 20 al 25 de mayo de 1944. En la línea Senger, detrás de Monte Cassino, un pueblo de piedra en la ladera con búnkeres y torretas de carro enterradas domina la Via Casilina.",
	 "segunda_guerra", "campo", "montana", 1300, 0.85, 0.4, 2, ["La Via Casilina", "Villa Santa Lucia", "Piedimonte San Germano", "La iglesia del pueblo alto", "Passo Corno", "Monte Cairo"],
	 "polonia_oeste", "alemania", {"nombres_pueblos": ["Piedimonte San Germano", "Villa Santa Lucia"], "nombre_volcan": "Monte Cairo"}),
	("h_ancona", "Ancona", "17 y 18 de julio de 1944. La única operación independiente del II Cuerpo polaco: los blindados flanquean por Monte della Crescia, cortan la costa en Chiaravalle y entran en el puerto.",
	 "segunda_guerra", "costa", "", 1500, 0.5, 0.4, 5, ["Castelfidardo", "Osimo", "Monte della Crescia", "Offagna", "Chiaravalle", "Torrette", "El puerto de Ancona"],
	 "polonia_oeste", "alemania", {"nombres_pueblos": ["Castelfidardo", "Osimo", "Offagna", "Chiaravalle", "Ancona"]}),
	("h_bolonia", "Bolonia", "Del 9 al 21 de abril de 1945. Operación Buckland: los polacos cruzan los diques del Senio y del Santerno, persiguen a los paracaidistas por la llanura del Po y entran los primeros en Bolonia.",
	 "segunda_guerra", "campo", "", 1700, 0.15, 0.5, 4, ["Los diques del Senio", "Castel Bolognese", "El río Santerno", "Imola", "Castel San Pietro Terme", "El río Idice", "Piazza Maggiore"],
	 "polonia_oeste", "alemania", {"nombres_pueblos": ["Castel Bolognese", "Imola", "Castel San Pietro Terme", "Bolonia"]}),
	("h_falaise", "Falaise y la Maczuga", "Agosto de 1944. Los carros de la 1.ª División Acorazada polaca cruzan los trigales al sur de Caen y cierran la bolsa de Falaise en la cota 262, la «Maczuga».",
	 "segunda_guerra", "campo", "", 1700, 0.35, 0.35, 3, ["Cramesnil", "Saint-Aignan-de-Cramesnil", "Cintheaux", "Trun", "Coudehard", "Chambois", "Cota 262 Norte"],
	 "polonia_oeste", "alemania", {"nombres_pueblos": ["Saint-Aignan-de-Cramesnil", "Trun", "Mont-Ormel"]}),
	("h_driel", "Driel", "Del 21 al 26 de septiembre de 1944. Los paracaidistas de Sosabowski saltan al sur del Rin, entre huertos y diques, e intentan cruzar el río hacia los británicos cercados en Oosterbeek.",
	 "segunda_guerra", "campo", "", 1200, 0.25, 0.6, 3, ["La zona de salto al este de Driel", "Driel", "El dique del Rin", "La rampa del transbordador de Heveadorp", "La Oude Kerk de Oosterbeek", "Westerbouwing"],
	 "polonia_oeste", "alemania", {"nombres_pueblos": ["Driel", "Heteren", "Oosterbeek"]}),
	("h_breda", "Breda", "Del 28 al 30 de octubre de 1944. La división de Maczek rodea Breda y la libera sin preparación artillera, para no dañar a sus vecinos ni su casco antiguo.",
	 "segunda_guerra", "campo", "", 1300, 0.1, 0.45, 4, ["Gilze", "Molenschot", "El canal del Mark", "Ginneken", "El Grote Markt", "El castillo de Breda"],
	 "polonia_oeste", "alemania", {"nombres_pueblos": ["Gilze", "Molenschot", "Ginneken", "Breda"]}),
	# ---------------------------------------------------------------- El Ejército Polaco del Este, 1943-1945 (1.4.8)
	# Fuentes: adjuntos/investigacion_polonia/este_y_varsovia.md (parte A).
	("h_lenino", "Lenino", "12 y 13 de octubre de 1943. La 1.ª División polaca Kościuszko entra en combate en Bielorrusia: niebla, el valle pantanoso del Miereja y las aldeas de Trygubowa y Połzuchy.",
	 "segunda_guerra", "campo", "", 1300, 0.3, 0.4, 3, ["Lenino", "La orilla del Miereja", "Trygubowa", "Połzuchy", "La cota 215,5", "Bajewo"],
	 "polonia_este", "alemania", {"nombres_pueblos": ["Lenino", "Trygubowa", "Połzuchy"]}),
	("h_kolobrzeg", "Kołobrzeg", "Del 4 al 18 de marzo de 1945. El 1.er Ejército polaco asedia la fortaleza de Kolberg, una ciudad portuaria del Báltico llena de refugiados, calle a calle hasta el faro y la playa.",
	 "segunda_guerra", "puerto", "ruinas", 1300, 0.15, 0.25, 4, ["Los Cuarteles Blancos y Rojos", "La estación", "La calle Trzebiatowska", "La fábrica de gas", "La colegiata", "La Wyspa Solna", "El puerto y el faro"],
	 "polonia_este", "alemania", {"nombres_pueblos": ["Kołobrzeg", "Stare Miasto", "Wyspa Solna", "El barrio del balneario"]}),
	("h_siekierki", "Siekierki", "16 de abril de 1945. Al norte de las colinas de Seelow, la 1.ª División polaca cruza la primera el Oder desde Siekierki, entre diques y praderas inundadas, al comienzo de la operación de Berlín.",
	 "segunda_guerra", "campo", "", 1300, 0.15, 0.35, 3, ["Siekierki", "La orilla del Oder", "El dique de la orilla oeste", "Las praderas inundadas", "El Alte Oder"],
	 "polonia_este", "alemania", {"nombres_pueblos": ["Siekierki", "Gozdowice", "Stare Łysogórki"]}),
	("h_berlin_charlottenburg", "Berlín: Charlottenburg y el Tiergarten", "Del 30 de abril al 2 de mayo de 1945. La 1.ª División polaca Kościuszko protege a los carros soviéticos por la Bismarckstraße, toma la Escuela Politécnica y llega a la Columna de la Victoria.",
	 "segunda_guerra", "campo", "ruinas", 1200, 0.15, 0.25, 4, ["Karl-August-Platz", "La Ópera Alemana", "La Bismarckstraße", "La Escuela Politécnica", "La Puerta de Charlottenburg", "La estación de Tiergarten", "La Columna de la Victoria"],
	 "polonia_este", "alemania", {"nombres_pueblos": ["Charlottenburg", "Tiergarten", "Moabit", "Großer Stern"]}),
	# ---------------------------------------------------------------- China y Birmania, 1937-1944 (1.4.9)
	# Fuentes: adjuntos/investigacion_china/china.md. Lugares en pinyin sin tonos.
	("h_shanghai_sihang", "Shanghái: el almacén Sihang", "Del 26 de octubre al 1 de noviembre de 1937. Zhabei arde. Un batallón chino de unos cuatrocientos hombres se encierra en el almacén de los Cuatro Bancos, a la orilla del arroyo Suzhou, mientras la Concesión Internacional mira desde la otra orilla.",
	 "segunda_guerra", "puerto", "ruinas", 1200, 0.1, 0.2, 3, ["El puente de Bazi", "La estación del Norte", "La calle Baoshan", "El Banco de Comunicaciones", "El almacén Sihang", "El puente Xinlaji"],
	 "japon_1937", "china", {"nombres_pueblos": ["Zhabei", "Hongkou", "La orilla del Suzhou"], "extra_B": {"vehiculos": {"destructor": ""}}}),
	("h_taierzhuang", "Taierzhuang", "Del 23 de marzo al 7 de abril de 1938. Una ciudad amurallada a la orilla del Gran Canal: los chinos defienden calle a calle y de noche salen con granadas y sables. La primera gran victoria china de la guerra.",
	 "segunda_guerra", "campo", "ruinas", 1200, 0.05, 0.3, 3, ["Liujiahu", "La estación del Norte", "La puerta del Norte", "El templo del Dios de la Ciudad", "La mezquita", "El pabellón Wenchang", "La puerta del Sur"],
	 "japon_1937", "china", {"nombres_pueblos": ["Taierzhuang", "Liujiahu", "La orilla del Gran Canal"], "armada": False}),
	("h_changsha", "Changsha", "Del 24 de diciembre de 1941 al 16 de enero de 1942. Nieva en Hunan. Los japoneses llegan a las puertas de Changsha y la artillería china les dispara desde el monte Yuelu, al otro lado del río Xiang: el «horno celestial» de Xue Yue.",
	 "segunda_guerra", "puerto", "ruinas", 1300, 0.3, 0.4, 2, ["El río Liuyang", "Jinpenling", "Houzishi", "La puerta Liuyang", "La calle Huangxing", "El hospital Xiangya", "El monte Yuelu"],
	 "japon", "china", {"nombres_pueblos": ["Changsha", "Yuelu"], "armada": False, "extra_A": {"vehiculos": {"caza": "ki43", "tanque_pesado": "", "destructor": "", "lancha": ""}},
						  "extra_B": {"vehiculos": {"destructor": ""}}, "submarinos": False}),
	("h_yenangyaung", "Yenangyaung", "Del 17 al 19 de abril de 1942. Los pozos de petróleo arden en el calor de Birmania. Un regimiento chino ataca para abrir el cerco japonés sobre una división británica, al otro lado del cauce del Pin Chaung.",
	 "segunda_guerra", "desierto", "", 1400, 0.5, 0.15, 2, ["El vado del Pin Chaung", "La carretera de Kyaukpadaung", "Twingon", "La cota 501", "Los pozos de petróleo", "Yenangyaung"],
	 "china", "japon", {"nombres_pueblos": ["Twingon", "Yenangyaung"], "armada": False,
						"extra_A": {"vehiculos": {"tanque": "m3_stuart_honey", "tanque_pesado": "", "blindado": "universal_carrier", "artilleria": "qf_25_libras", "destructor": ""}},
						"extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "caza": "ki43"}}}),
	("h_hukawng", "El valle de Hukawng", "Marzo de 1944. Hierba más alta que un hombre, selva y ríos: la Fuerza X china, con sus carros Stuart, y los Merodeadores de Merrill cortan la carretera de Kamaing en Walawbum a la 18.ª División japonesa.",
	 "segunda_guerra", "campo", "selva", 1500, 0.4, 1.0, 2, ["Maingkwan", "La hierba alta", "El río Nambyu", "Walawbum", "La carretera de Kamaing", "La cresta de Jambu Bum"],
	 "china_x", "japon", {"nombres_pueblos": ["Maingkwan", "Walawbum"], "extra_B": {"vehiculos": {"tanque": "type95_hago", "tanque_pesado": "", "caza": "ki43"}}}),
	("h_myitkyina", "Myitkyina", "Del 17 de mayo al 3 de agosto de 1944. Un golpe por sorpresa sobre el aeródromo y once semanas de asedio bajo el monzón, entre trincheras inundadas, hasta la orilla del Irawadi.",
	 "segunda_guerra", "campo", "selva", 1400, 0.25, 0.75, 3, ["El aeródromo del oeste", "La pista principal", "El aeródromo del norte", "La estación del ferrocarril", "La orilla del Irawadi"],
	 "china_x", "japon", {"nombres_pueblos": ["Myitkyina", "Sitapur", "Waingmaw"], "extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "caza": "ki43"}}}),
	# 1.4.9 (incidencia 10 e investigación con el CMH del Ejército de EE. UU. y las historias china e inglesa): las batallas
	# de 1938 a 1945 que faltaban. Solo los vehículos que constan en las fuentes; lo que no consta se quita (cadena vacía).
	("h_wanjialing", "Wanjialing", "Del 1 al 10 de octubre de 1938. Montes boscosos al oeste de De'an: la 106.ª División japonesa queda atrapada en un valle y los chinos de Xue Yue la cercan cima a cima.",
	 "segunda_guerra", "campo", "montana", 1300, 0.7, 0.8, 2, ["Zhanggushan", "Changling", "Shibaoshan", "Jianlusu", "Leimingguliu", "Tianbusu", "Wanjialing"],
	 "china", "japon_1937", {"nombres_pueblos": ["De'an", "Moxi", "Mahuiling"], "armada": False, "aviacion": False,
							 "extra_A": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "caza": "", "bombardero": "", "destructor": ""}},
							 "extra_B": {"vehiculos": {"tanque": "", "blindado": "", "caza": "", "bombardero": "", "destructor": "", "lancha": ""}}}),
	("h_kunlun", "El paso de Kunlun", "Del 18 de diciembre de 1939 al 11 de enero de 1940. Un paso de montaña al norte de Nanning: los carros soviéticos y la infantería del 5.º Ejército asaltan cota a cota la brigada de Nakamura.",
	 "segunda_guerra", "campo", "montana", 1400, 0.6, 0.6, 2, ["Xiannüshan", "Laomaoling", "Wanfucun", "La cota 441", "Las alturas de Jieshou", "El paso de Kunlun", "Jiutang"],
	 "china", "japon_1937", {"nombres_pueblos": ["Binyang", "Jiutang", "Batang"], "armada": False, "aviacion": False,
							 "extra_A": {"vehiculos": {"tanque": "", "tanque_pesado": "t26_cn", "blindado": "cv35_cn", "caza": "", "bombardero": "", "destructor": ""}},
							 "extra_B": {"vehiculos": {"tanque": "", "blindado": "", "caza": "", "bombardero": "", "destructor": "", "lancha": ""}}}),
	("h_changde", "Changde", "Del 18 de noviembre al 3 de diciembre de 1943. Una ciudad amurallada a orillas del río Yuan: la 57.ª División de Yu Chengwan la defiende puerta a puerta y calle a calle contra todo el 11.º Ejército japonés.",
	 "segunda_guerra", "puerto", "ruinas", 1200, 0.1, 0.3, 2, ["Hefushan", "Deshan", "La puerta del Norte", "La puerta Daximen", "Bijiacheng", "El Banco Central"],
	 "japon", "china", {"nombres_pueblos": ["Changde", "Taoyuan"], "armada": False,
						"extra_A": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "caza": "", "bombardero": "", "destructor": "", "lancha": ""}},
						"extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "caza": "p40_cacw", "bombardero": "", "destructor": ""}}, "submarinos": False}),
	("h_hengyang", "Hengyang", "Del 23 de junio al 8 de agosto de 1944. Una ciudad junto al río Xiang, cercada de colinas y arrozales: el 10.º Ejército de Fang Xianjue resiste cuarenta y siete días a los asaltos japoneses de la operación Ichi-Go.",
	 "segunda_guerra", "campo", "ruinas", 1300, 0.3, 0.4, 2, ["Huangchaling", "Tingbingshan", "Zhangjiashan", "Huxingchao", "Wuguiling", "El monte Yueping", "El Banco Central"],
	 "japon", "china", {"nombres_pueblos": ["Hengyang", "Quanxishi"], "armada": False,
						"extra_A": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "caza": "", "bombardero": "", "destructor": "", "lancha": ""}},
						"extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "caza": "p40_cacw", "bombardero": "", "destructor": ""}}}),
	("h_songshan", "Songshan", "Del 4 de junio al 7 de septiembre de 1944. Una montaña fortificada sobre el Salween que cierra la carretera de Birmania: la Fuerza Y sube cota a cota, con lanzallamas, hasta volar la cumbre con minas.",
	 "segunda_guerra", "campo", "montana", 1300, 1.0, 0.5, 2, ["El puente de Huitong", "Zhuzipo", "Yindengshan", "Gunlongpo", "Dayakou", "Huangtupo", "La cumbre Zigaodi"],
	 "china_x", "japon", {"nombres_pueblos": ["Lameng", "Dazhai"], "armada": False,
						  "extra_A": {"vehiculos": {"jeep": "", "tanque": "", "tanque_pesado": "", "blindado": ""}},
						  "extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "caza": "", "bombardero": "", "destructor": "", "lancha": ""}}}),
	("h_hunan_occidental", "Hunan occidental", "Del 9 de abril al 7 de junio de 1945. Los montes Xuefeng, entre arrozales y lluvia de primavera: el ejército chino frena la última ofensiva japonesa camino del aeródromo de Zhijiang y la hace retroceder.",
	 "segunda_guerra", "campo", "montana", 1500, 0.8, 0.7, 3, ["Wugang", "Gaosha", "Dongkou", "Shanmen", "Longtansi", "Jiangkou", "Anjiang"],
	 "japon", "china", {"nombres_pueblos": ["Wugang", "Dongkou", "Anjiang"], "armada": False,
						"extra_A": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "caza": "", "bombardero": "", "destructor": "", "lancha": ""}},
						"extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "caza": "p40_cacw", "bombardero": "b25_mitchell", "destructor": ""},
									"aliados": [{"nacion": "china_x", "proporcion": 0.3}]}}),
	# ---------------------------------------------------------------- 1.4.11: los marines en el I Cuerpo (1965-1969)
	("v_starlite", "Van Tuong (Operación Starlite)", "18 de agosto de 1965. Los marines desembarcan en la península de Van Tuong y atrapan a un regimiento del Viet Cong contra el mar: la primera gran batalla de Estados Unidos en Vietnam.",
	 "vietnam", "costa", "tropical", 1200, 0.3, 0.6, 3, ["La playa Verde", "An Cuong 2", "La colina 43", "La zona de aterrizaje Azul", "Nam Yen 3", "An Thoi"],
	 "usmc_vietnam", "viet_cong", {"nombres_pueblos": ["An Cuong", "Nam Yen", "An Thoi"], "helicopteros": True, "armada": True, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_hastings", "Valle del Song Ngan (Operación Hastings)", "Julio de 1966. Los marines llegan en helicóptero al «valle de los Helicópteros», junto a la zona desmilitarizada, para cerrar el paso a una división norvietnamita.",
	 "vietnam", "campo", "montana", 1400, 0.8, 0.9, 0, ["La zona de aterrizaje Crow", "El río Song Ngan", "La colina 208", "La Rockpile", "La colina 362"],
	 "usmc_vietnam", "vietnam_norte", {"helicopteros": True, "blindados": False, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_con_thien", "Con Thien (Operación Buffalo)", "2 de julio de 1967. Junto a la zona desmilitarizada, dos compañías de marines caen en una emboscada en «el Mercado», en la carretera 561: el peor día de los marines en Vietnam.",
	 "vietnam", "campo", "", 1300, 0.3, 0.4, 2, ["La colina de Con Thien", "La Traza", "Gia Binh", "El Mercado", "La carretera 561 al norte"],
	 "usmc_vietnam", "vietnam_norte", {"nombres_pueblos": ["Gia Binh", "An Kha"], "helicopteros": True, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_swift", "Valle de Que Son (Operación Swift)", "4 de septiembre de 1967. Antes del amanecer, una división norvietnamita ataca a los marines en las aldeas de Dong Son, entre arrozales y setos de bambú.",
	 "vietnam", "campo", "tropical", 1200, 0.4, 0.6, 3, ["El monte Nui Loc Son", "Dong Son 1", "Chau Lam", "El perímetro de la Compañía I", "Dong Son 2"],
	 "usmc_vietnam", "vietnam_norte", {"nombres_pueblos": ["Dong Son", "Chau Lam", "Que Son"], "helicopteros": True, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_dai_do", "Dai Do", "30 de abril de 1968. Un batallón de marines cruza el río Bo Dieu en tractores anfibios y lucha tres días, aldea por aldea, contra una división norvietnamita junto a Dong Ha.",
	 "vietnam", "puerto", "tropical", 1200, 0.1, 0.5, 4, ["El embarcadero del Bo Dieu", "An Lac", "Dong Huan", "Dai Do", "Dinh To"],
	 "usmc_vietnam", "vietnam_norte", {"nombres_pueblos": ["An Lac", "Dai Do", "Dinh To", "Dong Huan"], "helicopteros": True, "armada": True, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_dewey_canyon", "Valle del Da Krong (Operación Dewey Canyon)", "Enero a marzo de 1969. El 9.º de Marines avanza de cresta en cresta y de base de fuego en base de fuego, bajo la llovizna, hasta cortar la ruta del enemigo en la frontera de Laos.",
	 "vietnam", "campo", "montana", 1500, 0.9, 1.0, 0, ["La base de fuego Cunningham", "La base de fuego Razor", "La colina 1175", "Co Ka Leuye", "La ruta 922"],
	 "usmc_vietnam", "vietnam_norte", {"helicopteros": True, "blindados": False, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	# ---------------------------------------------------------------- 1.4.11: el Ejército en los últimos años (1970-1972)
	("v_fishhook", "El Anzuelo (Camboya)", "1 de mayo de 1970. Tras el bombardeo de los B-52, la caballería aérea y los blindados entran en Camboya a por los santuarios del enemigo.",
	 "vietnam", "campo", "selva", 1500, 0.2, 0.8, 2, ["La base de fuego de la frontera", "La zona de aterrizaje del primer asalto", "La plantación de Snuol", "Rock Island East", "La Ciudad"],
	 "eeuu_vietnam", "vietnam_norte", {"nombres_pueblos": ["Snuol", "Memot"], "helicopteros": True, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_ripcord", "Base de fuego Ripcord", "Julio de 1970. En una cima pelada al borde del valle del A Shau, la 101.ª Aerotransportada resiste veintitrés días de asedio, abastecida solo por helicóptero.",
	 "vietnam", "campo", "montana", 1100, 1.0, 0.8, 0, ["La cima de Ripcord", "La colina 902", "La colina 805", "La colina 1000"],
	 "eeuu_vietnam", "vietnam_norte", {"helicopteros": True, "blindados": False, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_lam_son", "La ruta 9 hacia Laos (Lam Son 719)", "Febrero y marzo de 1971. Los helicópteros estadounidenses llevan a las tropas survietnamitas por la ruta 9 hasta Tchepone, entre montañas llenas de antiaérea.",
	 "vietnam", "campo", "montana", 1600, 0.8, 0.9, 1, ["Khe Sanh", "La base de fuego 31", "Ranger Norte", "La zona de aterrizaje Lolo", "La zona de aterrizaje Hope"],
	 "eeuu_vietnam", "vietnam_norte", {"nombres_pueblos": ["Tchepone"], "helicopteros": True, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_mary_ann", "Base de fuego Mary Ann", "28 de marzo de 1971, de madrugada. En una cresta tranquila de Quang Tin, unos cincuenta zapadores del Viet Cong cruzan las alambradas de una base confiada.",
	 "vietnam", "campo", "montana", 900, 0.7, 0.8, 0, ["El centro de operaciones", "La artillería del sur", "El helipuerto central", "Las alambradas del noroeste", "El barranco de los zapadores"],
	 "eeuu_vietnam", "viet_cong", {"helicopteros": True, "blindados": False, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	("v_kontum", "Kontum", "Mayo de 1972, ofensiva de Pascua. Los carros norvietnamitas atacan la ciudad de las Tierras Altas; los survietnamitas, con asesores estadounidenses, helicópteros con misiles TOW y bombarderos B-52, la sostienen.",
	 "vietnam", "campo", "", 1400, 0.5, 0.5, 3, ["El aeródromo de Kontum", "La ciudad de Kontum", "El paso de Chu Pao", "La cresta de los Cohetes", "Tan Canh"],
	 "vietnam_sur", "vietnam_norte", {"nombres_pueblos": ["Kontum", "Tan Canh", "Dak To"], "helicopteros": True, "extra_A": {"vehiculos": {"antiaereo": ""}}, "extra_B": {"vehiculos": {"caza": "", "bombardero": ""}}}),
	# ---------------------------------------------------------------- Polonia 1939-1945, más batallas (1.4.11, GitHub, issue 4)
	# Fuentes: adjuntos/investigacion_polonia_1411.md (IPN, historia oficial británica de Narvik, historia local de Mirosławiec).
	("h_wysoka", "Jordanów y Wysoka", "Del 1 al 3 de septiembre de 1939. La Brigada Negra de Maczek cierra a la 2.ª División Panzer el paso de los Beskides entre Jordanów y Rabka; en la niebla de Wysoka, los Bofors de 37 milímetros paran el primer asalto.",
	 "segunda_guerra", "campo", "montana", 1400, 0.7, 0.5, 3, ["Spytkowice", "El puente del Pożoga", "Wysoka, cota 635", "La colina Działek", "La estación de Jordanów", "El río Skawa"],
	 "alemania_1939", "polonia_1939", {"nombres_pueblos": ["Spytkowice", "Wysoka", "Jordanów"], "aviacion": False, "armada": False,
									   "extra_A": {"vehiculos": {"tanque_pesado": ""}}, "extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": ""}}}),
	("h_montbard", "Montbard", "La noche del 16 de junio de 1940. La 10.ª Brigada de Caballería Blindada de Maczek, con sus Renault R35, ataca Montbard por el canal de Borgoña para cubrir la retirada francesa; los alemanes vuelan el puente.",
	 "segunda_guerra", "campo", "", 1200, 0.4, 0.4, 2, ["Savoisy", "Fontaines-les-Sèches", "La entrada de Montbard", "El puente del canal de Borgoña", "El centro de Montbard"],
	 "polonia_francia", "alemania_1939", {"nombres_pueblos": ["Montbard", "Savoisy"], "aviacion": False, "armada": False,
										 "extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": ""}}}),
	("h_lagarde", "Lagarde", "17 y 18 de junio de 1940. La 1.ª División de Granaderos del general Duch defiende el canal del Marne al Rin, en Lorena; de noche, su reserva echa a los alemanes de la cabeza de puente de Lagarde.",
	 "segunda_guerra", "campo", "", 1200, 0.3, 0.5, 2, ["Dieuze", "Lagarde", "El canal del Marne al Rin", "El bosque de Réchicourt", "La segunda posición"],
	 "alemania_1939", "polonia_francia", {"nombres_pueblos": ["Lagarde", "Dieuze"], "aviacion": False, "armada": False,
										 "extra_A": {"vehiculos": {"tanque": "", "tanque_pesado": ""}}, "extra_B": {"vehiculos": {"tanque": ""}}}),
	("h_narvik", "Narvik", "28 de mayo de 1940, con el sol de medianoche. La Brigada de Podhale desembarca en la península de Ankenes, toma las cotas sobre el fiordo y llega a Nyborg mientras cae Narvik: la primera victoria aliada en tierra con polacos.",
	 "segunda_guerra", "costa", "nieve", 1400, 0.8, 0.3, 2, ["La playa de Ankenes", "La cota 773", "La cota 275", "Ankenes", "Nyborg"],
	 "polonia_francia", "alemania_1939", {"nombres_pueblos": ["Ankenes", "Nyborg"], "aviacion": True, "armada": True, "portaaviones": False,
										 "extra_A": {"vehiculos": {"tanque": "", "caza": "", "bombardero": ""}},
										 "extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "blindado": "", "jeep": "", "caza": "", "destructor": "", "lancha": ""}}}),
	("h_miroslawiec", "La Muralla de Pomerania", "Del 5 al 10 de febrero de 1945. El 1.er Ejército Polaco rompe la Muralla de Pomerania entre los lagos y, al atardecer del 10, sus IS-2 y T-34 entran en Mirosławiec, donde un 88 escondido junto al cementerio les esperaba.",
	 "segunda_guerra", "campo", "nieve", 1400, 0.3, 0.5, 3, ["Zdbice", "El istmo de Morzyca", "Nadarzyce", "Piecnik", "El cementerio de Mirosławiec", "Mirosławiec"],
	 "polonia_este", "alemania", {"nombres_pueblos": ["Mirosławiec", "Nadarzyce", "Zdbice"], "aviacion": False, "armada": False,
								  "extra_A": {"vehiculos": {"lanzacohetes_movil": ""}}, "extra_B": {"vehiculos": {"tanque": "", "tanque_pesado": "", "antiaereo": "flak_88"}}}),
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
	"v_starlite": "1965-08-18", "v_hastings": "1966-07-15", "v_con_thien": "1967-07-02", "v_swift": "1967-09-04", "v_dai_do": "1968-04-30",
	"v_dewey_canyon": "1969-01-22", "v_fishhook": "1970-05-01", "v_ripcord": "1970-07-01", "v_lam_son": "1971-02-08", "v_mary_ann": "1971-03-28",
	"v_kontum": "1972-05-14",
	"h_wysoka": "1939-09-02", "h_montbard": "1940-06-16", "h_lagarde": "1940-06-17", "h_narvik": "1940-05-28", "h_miroslawiec": "1945-02-10",
	"h_westerplatte": "1939-09-01", "h_mokra": "1939-09-01", "h_wizna": "1939-09-07", "h_varsovia_1939": "1939-09-08", "h_bzura": "1939-09-09",
	"h_kampinos": "1939-09-17", "h_inglaterra_1940": "1940-08-30", "h_gazala": "1941-12-15", "h_piedimonte": "1944-05-20", "h_ancona": "1944-07-17",
	"h_bolonia": "1945-04-09", "h_falaise": "1944-08-08", "h_driel": "1944-09-21", "h_breda": "1944-10-28", "h_lenino": "1943-10-12",
	"h_kolobrzeg": "1945-03-04", "h_siekierki": "1945-04-16", "h_berlin_charlottenburg": "1945-04-30",
	"h_shanghai_sihang": "1937-10-27", "h_taierzhuang": "1938-03-23", "h_changsha": "1941-12-24", "h_yenangyaung": "1942-04-17",
	"h_hukawng": "1944-03-04", "h_myitkyina": "1944-05-17",
	"h_wanjialing": "1938-10-01", "h_kunlun": "1939-12-18", "h_changde": "1943-11-18", "h_hengyang": "1944-06-23", "h_songshan": "1944-06-04",
	"h_hunan_occidental": "1945-04-09",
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
	"v_starlite": ("An Cuong 2", "La trinchera de O'Malley", "Aquí el cabo Robert O'Malley limpió él solo una trinchera del Viet Cong: fue la primera Medalla de Honor de un marine en Vietnam."),
	"v_hastings": ("El río Song Ngan", "La orilla de la Compañía K", "La Compañía K del 3.er Batallón del 4.º de Marines aguantó aquí tres días de ataques. Su capitán, Robert Modrzejewski, y el sargento John McGinty recibieron la Medalla de Honor."),
	"v_con_thien": ("El Mercado", "El puesto de mando de la Compañía B", "Un solo proyectil destruyó aquí el puesto de mando de la Compañía B del 1.er Batallón del 9.º de Marines. Ese día el batallón perdió ochenta y cuatro hombres."),
	"v_swift": ("Dong Son 1", "Donde cayó el capellán Capodanno", "El capellán Vincent Capodanno, herido varias veces, siguió atendiendo a los marines caídos y murió protegiendo a un sanitario. Medalla de Honor."),
	"v_dai_do": ("Dai Do", "La compañía de Vargas", "El capitán Jay Vargas, herido, recorrió la aldea rescatando a sus hombres, y el capitán James Livingston rompió el cerco de su compañía: los dos recibieron la Medalla de Honor."),
	"v_dewey_canyon": ("Co Ka Leuye", "El asalto del teniente Fox", "El 22 de febrero de 1969, el primer teniente Wesley Fox, herido, dirigió aquí el asalto de su compañía contra un batallón atrincherado. Medalla de Honor."),
	"v_fishhook": ("La Ciudad", "Los almacenes de la Ciudad", "La Compañía C del 1.er Batallón del 5.º de Caballería encontró aquí un complejo de más de cuatrocientas chozas, con hospital y almacenes: el mayor depósito enemigo hallado hasta entonces."),
	"v_ripcord": ("La cima de Ripcord", "Donde cayó el teniente coronel Lucas", "El teniente coronel Andre Lucas dirigió la defensa desde el aire y desde esta cima, y murió por un mortero el 23 de julio de 1970, durante la evacuación. Medalla de Honor."),
	"v_lam_son": ("La zona de aterrizaje Hope", "El mayor asalto en helicóptero", "El 6 de marzo de 1971, ciento veinte helicópteros UH-1 llevaron aquí a dos batallones survietnamitas junto a Tchepone: el mayor asalto en helicóptero de toda la guerra."),
	"v_mary_ann": ("El helipuerto central", "La base que cayó en minutos", "Tras esta noche, el Ejército sancionó a seis oficiales, entre ellos al general que mandaba la división: un caso único en la guerra."),
	"v_kontum": ("La cresta de los Cohetes", "Los primeros misiles desde un helicóptero", "En mayo de 1972, los Huey del equipo Hawk's Claw destruyeron por aquí carros enemigos con misiles TOW: el primer uso en combate de misiles antitanque lanzados desde un helicóptero."),
	"v_saigon_1975": ("El palacio de la Independencia", "La verja del palacio", "Un carro norvietnamita derribó esta verja el 30 de abril de 1975."),
	"v_dien_bien_phu": ("Béatrice", "El reducto Béatrice", "Primer punto fuerte francés en caer, la primera noche del ataque."),
	"h_westerplatte": ("Placówka Prom", "La orilla del canal del puerto", "Desde el canal, el acorazado Schleswig-Holstein abrió fuego contra Westerplatte hacia las cuatro y cuarenta y cinco de la mañana del 1 de septiembre de 1939. Se recuerda como el primer disparo de la guerra, aunque la aviación alemana ya había bombardeado Wieluń minutos antes."),
	"h_mokra": ("La vía del ferrocarril", "La vía del tren blindado Śmiały", "Por esta vía maniobraba el tren blindado número 53, Śmiały. Disparó contra los carros alemanes a quemarropa y también desde unos dos kilómetros y medio, fuera del alcance de la mayoría de sus cañones."),
	"h_wizna": ("Góra Strękowa", "El búnker de mando de Raginis", "Desde aquí dirigió la defensa el capitán Władysław Raginis. El 10 de septiembre de 1939 ordenó salir a sus últimos hombres y se quitó la vida con una granada. Sus restos y los del teniente Brykalski descansan hoy en Góra Strękowa."),
	"h_varsovia_1939": ("La barricada de la calle Grójecka", "Los tranvías volcados", "Soldados y vecinos volcaron tranvías en la calle Grójecka para cerrar el paso a los carros. Un solo cañón de 75 milímetros destruyó aquí varios carros alemanes."),
	"h_bzura": ("El palacio de Walewice", "Los estanques de Walewice", "En la noche del 9 al 10 de septiembre de 1939, los ulanos del 17.º Regimiento de Wielkopolska combatieron aquí, entre un palacio clasicista y unos estanques de peces de cuatro kilómetros."),
	"h_kampinos": ("Wólka Węglowa", "El camino de Wólka Węglowa", "El 19 de septiembre de 1939, los ulanos de Jazłowiec y del 9.º Regimiento cargaron a caballo contra la infantería alemana para romper el cerco. Muchos murieron; los demás llegaron a Varsovia."),
	"h_inglaterra_1940": ("RAF Northolt", "La caseta de los pilotos", "Aquí esperaban los pilotos del escuadrón 303 junto al teléfono. Cuando sonaba, corrían a los Hurricane, que los mecánicos ya tenían calientes, y despegaban en dos o tres minutos."),
	"h_gazala": ("La cota 183", "La cota 183", "El 16 de diciembre de 1941, los polacos tomaron esta cota con apoyo de los Universal Carrier. Dentro, el motor no dejaba oír nada, y las órdenes se daban con gestos y golpes en el hombro."),
	"h_piedimonte": ("Villa Santa Lucia", "El camino de los dieciséis carros", "El 20 de mayo de 1944, un grupo de dieciséis carros polacos subió por aquí hacia Piedimonte sin infantería ni reconocimiento. Cuando Piedimonte cayó, solo uno seguía en servicio."),
	"h_ancona": ("Castelfidardo", "El camino de Loreto", "Cerca de aquí, en Loreto, soldados de la 3.ª División de los Cárpatos apagaron el incendio de la basílica tras un bombardeo alemán. En Loreto está el cementerio militar polaco de la campaña del Adriático."),
	"h_bolonia": ("Piazza Maggiore", "La plaza de los liberadores", "El 21 de abril de 1945, hacia las seis de la mañana, el 9.º Batallón de Fusileros de los Cárpatos entró el primero en Bolonia. La ciudad acuñó después medallas para los liberadores que entraron primero."),
	"h_falaise": ("Cota 262 Norte", "El Zameczek", "Un pabellón de caza que los polacos llamaban «el castillito». Aquí se custodiaba a los prisioneros, y contra él cayeron los ataques del 20 de agosto de 1944."),
	"h_driel": ("La rampa del transbordador de Heveadorp", "El transbordador hundido", "Los paracaidistas polacos contaban con cruzar el Rin en este transbordador, pero estaba fuera de servicio. Cruzaron de noche en botes, bajo el fuego de las alturas de Westerbouwing."),
	"h_breda": ("El Grote Markt", "La plaza mayor de Breda", "Los polacos atacaron sin preparación artillera para no dañar la ciudad. Todos los soldados que la liberaron recibieron la ciudadanía honoraria de Breda, y el general Maczek está enterrado aquí desde 1994."),
	"h_lenino": ("La orilla del Miereja", "El vado de los carros", "El 12 de octubre de 1943, los carros polacos se atascaron al cruzar el valle pantanoso del Miereja. El paso estaba mal preparado."),
	"h_kolobrzeg": ("La estación", "Los restos del tren blindado", "El tren blindado alemán Panzerzug 72A combatió en la defensa de la fortaleza y quedó destruido junto a la estación."),
	"h_siekierki": ("Siekierki", "El cementerio de Stare Łysogórki", "Cerca de aquí, en Stare Łysogórki, descansan 1.987 soldados del 1.er Ejército polaco caídos en el cruce del Oder y en Berlín."),
	"h_berlin_charlottenburg": ("La Columna de la Victoria", "La bandera del ángel", "La mañana del 2 de mayo de 1945, cinco artilleros polacos subieron a lo alto de la columna y ataron una bandera blanca y roja junto a la estatua. Por eso el 2 de mayo es hoy en Polonia el Día de la Bandera."),
	"h_shanghai_sihang": ("El almacén Sihang", "Las cicatrices del muro oeste", "El muro oeste del almacén no tenía ventanas: los defensores le abrieron troneras a golpe de cincel. Cuando se restauró el edificio, en dos mil quince, se dejaron a la vista los agujeros de los proyectiles."),
	"h_taierzhuang": ("La mezquita", "Los muros acribillados", "Los muros de la mezquita de Taierzhuang conservan todavía las marcas de las balas de la primavera de mil novecientos treinta y ocho. Aquí se luchó de pared a pared."),
	"h_changsha": ("El monte Yuelu", "Los cañones del monte Yuelu", "Desde esta colina, al otro lado del río Xiang, la artillería china batía a los japoneses que entraban en Changsha. En mil novecientos cuarenta y cuatro, los japoneses tomarían primero esta colina."),
	"h_yenangyaung": ("El vado del Pin Chaung", "El cauce casi seco", "El diecinueve de abril de mil novecientos cuarenta y dos, los soldados británicos e indios cercados cruzaron este cauce hacia las líneas chinas, con sus heridos, sus mulas y sus últimos carros."),
	"h_hukawng": ("Walawbum", "El bloqueo de la carretera", "Del tres al siete de marzo de mil novecientos cuarenta y cuatro, los Merodeadores de Merrill cortaron aquí la carretera de Kamaing, y el 113.º Regimiento chino llegó a relevarlos. Los japoneses escaparon abriendo un camino por la selva."),
	"h_wanjialing": ("Wanjialing", "Los montes de Moxi", "En estos montes, en octubre de mil novecientos treinta y ocho, el ejército de Xue Yue cercó a la 106.ª División japonesa. Hoy son un lugar de memoria de la guerra, y en su museo se guardan cascos, cantimploras y cajas de munición que los vecinos han ido sacando de la tierra."),
	"h_kunlun": ("El paso de Kunlun", "El cementerio del 5.º Ejército", "Entre mil novecientos cuarenta y mil novecientos cuarenta y cuatro, el 5.º Ejército levantó en el paso un cementerio para sus caídos: dos arcos, una escalinata de granito de trescientos treinta y un peldaños y una torre conmemorativa."),
	"h_changde": ("El Banco Central", "El último reducto", "El dos de diciembre de mil novecientos cuarenta y tres, lo que quedaba de la 57.ª División estaba encerrado en unos trescientos metros alrededor de este edificio, su puesto de mando. De sus más de ocho mil hombres, al final solo seguían en pie unas decenas."),
	"h_hengyang": ("El monte Yueping", "La torre de la ciudad conmemorativa", "En mil novecientos cuarenta y seis, el gobierno dio a Hengyang el título de Ciudad Conmemorativa de la Guerra de Resistencia, el único que recibió una ciudad china. Sobre este monte, donde se luchó en mil novecientos cuarenta y cuatro, se alzó después una torre en memoria del 10.º Ejército."),
	"h_songshan": ("La cumbre Zigaodi", "Los cráteres de las minas", "Los zapadores chinos cavaron túneles bajo los fortines japoneses de esta cumbre. El veinte de agosto de mil novecientos cuarenta y cuatro hicieron estallar unas tres toneladas de explosivo, y los cráteres siguen abiertos."),
	"h_hunan_occidental": ("Longtansi", "La bandera del Tigre Volador", "En mayo de mil novecientos cuarenta y cinco, la 51.ª División sostuvo Longtansi contra el avance japonés hacia Zhijiang, y por ello recibió la bandera del Tigre Volador."),
	"h_myitkyina": ("El aeródromo del oeste", "La pista tomada", "El diecisiete de mayo de mil novecientos cuarenta y cuatro, los chinos y los Merodeadores cayeron por sorpresa sobre esta pista. La contraseña para avisar de que la tenían era «Merchant of Venice», el mercader de Venecia."),
	"h_wysoka": ("Wysoka, cota 635", "El Bofors del cadete Mróz", "Desde esta ladera, el cadete Józef Mróz disparó de flanco con su Bofors de 37 milímetros contra los carros que salían de la niebla: los documentos alemanes cuentan entre ocho y catorce vehículos inmovilizados por su pieza."),
	"h_montbard": ("El puente del canal de Borgoña", "El puente volado", "Los alemanes volaron este puente sobre el canal de Borgoña la noche del 16 de junio de 1940, mientras los polacos de Maczek tomaban el pueblo. En 2026 Montbard dio a una de sus calles el nombre del general."),
	"h_lagarde": ("Lagarde", "Lagarde, 17-18 VI 1940", "Esas palabras están grabadas en la Tumba del Soldado Desconocido de Varsovia. Aquí la 1.ª División de Granaderos defendió el canal dos días; el 21 de junio, el mensaje cifrado «4444» del general Duch la disolvió."),
	"h_narvik": ("Ankenes", "El cementerio de Ankenes", "En el cementerio de Ankenes descansan soldados de la Brigada de Podhale caídos el 28 de mayo de 1940. El rey Haakon VII concedió a la brigada el cordón con los colores noruegos."),
	"h_miroslawiec": ("Mirosławiec", "El tiro de Jurkowski", "Aquí el soldado Andrzej Jurkowski, telefonista, derribó un avión alemán con su fusil durante el asalto del 10 de febrero de 1945, y recibió la Cruz al Valor."),
}

# 1.4.8: más lugares escondidos en algunas batallas: (bandera cercana, nombre, texto, sonido que se oye de cerca o None).
SECRETOS_EXTRA = {
	"h_cassino": [
		("La cota 593", "Góra Ofiarna", "Los polacos llaman a la cota 593 «Góra Ofiarna», el monte del Sacrificio. La 3.ª División de Fusileros de los Cárpatos luchó por ella del 12 al 17 de mayo de 1944; allí está su monumento.", None),
		("La cota 593", "Wojtek, el oso de la 22.ª Compañía", "Un oso pardo encontrado de cachorro en Irán y alistado como soldado en la 22.ª Compañía de Suministro de Artillería del II Cuerpo polaco. Según contaban sus compañeros, en Monte Cassino ayudaba a cargar cajas de proyectiles.", "oso_wojtek"),
	],
	"h_westerplatte": [
		("Wartownia nr 5", "Las ruinas del puesto de guardia número cinco", "El 2 de septiembre de 1939, unos sesenta Stukas bombardearon Westerplatte durante unos cuarenta minutos. Este puesto quedó destruido y murieron al menos cinco de sus defensores.", None),
	],
	"h_varsovia_1939": [
		("La calle Wolska", "La trementina ardiendo", "El teniente Pacak-Kuźmirski hizo verter e incendiar unos cien barriles de trementina de una fábrica ante su barricada de la calle Wolska, y los vehículos alemanes quedaron atrapados entre las llamas.", None),
	],
	"h_inglaterra_1940": [
		("Borough Green", "El campo de Borough Green", "El 27 de septiembre de 1940 cayó aquí, en Kent, el teniente Ludwik Paszkiewicz, el piloto del primer derribo del escuadrón 303.", None),
	],
	"h_falaise": [
		("Cota 262 Norte", "El cartel canadiense", "Al llegar a la cota, los zapadores canadienses pusieron un cartel que decía en inglés «A Polish Battlefield»: un campo de batalla polaco.", None),
	],
	"h_kolobrzeg": [
		("El puerto y el faro", "La playa de las bodas con el mar", "El 18 de marzo de 1945, en esta playa, el cabo Franciszek Niewidziajło, del 7.º Regimiento de Infantería, arrojó un anillo al mar en nombre de sus compañeros: las bodas de Polonia con el mar.", None),
	],
	"h_lenino": [
		("Lenino", "El camión incendiado", "Aniela Krzywoń, soldado del batallón femenino Emilia Plater, murió en Lenino durante un ataque aéreo, según los relatos de la época al intentar sacar a heridos y documentos de un camión en llamas.", None),
	],
	"h_shanghai_sihang": [
		("El almacén Sihang", "La bandera de bambú", "Al anochecer del veintiocho de octubre de mil novecientos treinta y siete, la exploradora Yang Huimin, de veintidós años, cruzó el puente con una bandera enrollada al cuerpo. A la mañana siguiente la izaron en el tejado, en un mástil de dos cañas de bambú, y la multitud de la otra orilla la vio al amanecer.", "multitud_orilla"),
	],
	"h_taierzhuang": [
		("La puerta del Norte", "El sable de la escuadra nocturna", "Muchos voluntarios de las escuadras de «atreverse a morir» salían de noche con granadas y con el dadao, un sable ancho de mango largo. Una marcha compuesta en mil novecientos treinta y siete, la Marcha de los sables, se cantaba en toda China.", "corneta_carga_china"),
	],
	"h_changsha": [
		("La calle Huangxing", "La carta del general", "Antes de la batalla, el general Fang Xianjue escribió a su mujer una carta de despedida y juró defender Changsha hasta el final. El diario de la ciudad la publicó, y sus soldados la conocían.", None),
	],
	"h_myitkyina": [
		("La orilla del Irawadi", "El último general", "El general japonés Mizukami Genzo tenía orden de defender Myitkyina hasta la muerte. Sacó a sus últimos soldados al otro lado del río y se quitó la vida el uno de agosto de mil novecientos cuarenta y cuatro.", None),
	],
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
	"v_starlite": {"dinamico": True, "inicial": "despejado", "estados": {"despejado": 4, "viento": 1}},                   # agosto, más de 38 grados
	"v_hastings": {"dinamico": True, "inicial": "despejado", "estados": {"despejado": 3, "tormenta": 2}},
	"v_swift": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 2, "despejado": 2, "niebla": 1}},           # empiezan las lluvias del noreste
	"v_dewey_canyon": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 3, "lluvia": 3, "despejado": 1}},     # la llovizna «crachin»
	"v_fishhook": {"dinamico": True, "inicial": "despejado", "estados": {"despejado": 3, "tormenta": 2}},                 # chaparrones de tarde
	"v_ripcord": {"dinamico": True, "inicial": "niebla", "estados": {"despejado": 3, "niebla": 2}},
	"v_lam_son": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 3, "despejado": 2}},
	"v_mary_ann": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 3, "despejado": 1}},
	"v_kontum": {"dinamico": True, "inicial": "despejado", "estados": {"despejado": 3, "lluvia": 2}},
	"h_lenino": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 3, "despejado": 2}},
	"h_driel": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 2, "lluvia": 2, "despejado": 2}},
	"h_changsha": {"dinamico": True, "inicial": "nieve", "estados": {"nieve": 3, "lluvia": 2, "niebla": 2}},
	"h_hukawng": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 3, "niebla": 2, "despejado": 2}},
	"h_myitkyina": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 4, "tormenta": 2, "despejado": 1}},
	"h_wanjialing": {"dinamico": True, "inicial": "despejado", "estados": {"despejado": 3, "niebla": 2, "lluvia": 1}},      # otoño en Jiangxi
	"h_kunlun": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 3, "lluvia": 2, "despejado": 2}},           # invierno húmedo
	"h_changde": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 3, "niebla": 2, "despejado": 2}},
	"h_hengyang": {"dinamico": True, "inicial": "despejado", "estados": {"despejado": 3, "lluvia": 2, "tormenta": 1}},     # verano, con lluvia
	"h_songshan": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 4, "niebla": 2, "despejado": 1}},         # monzón
	"h_hunan_occidental": {"dinamico": True, "inicial": "lluvia", "estados": {"lluvia": 3, "niebla": 2, "despejado": 2}},  # primavera lluviosa
	"h_wysoka": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 3, "despejado": 2}},
	"h_narvik": {"dinamico": True, "inicial": "niebla", "estados": {"niebla": 2, "despejado": 3, "nieve": 1}},
	"h_miroslawiec": {"dinamico": True, "inicial": "despejado", "estados": {"despejado": 3, "nieve": 2}},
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
	for cerca, nombre_l, texto, sonido in SECRETOS_EXTRA.get(ident, []):
		s = {"tipo": "lugar", "cerca": cerca, "nombre": nombre_l, "texto": texto}
		if sonido:
			s["sonido"] = sonido
		f.setdefault("secretos", []).append(s)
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
