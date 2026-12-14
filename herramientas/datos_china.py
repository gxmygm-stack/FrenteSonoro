r"""Ejércitos de China (1937-1942 y la Fuerza X de Birmania, 1943-1945) y el Japón de 1937-1938: armas, vehículos,
naciones, rangos y sonidos.

Uso: .venv\Scripts\python.exe herramientas\datos_china.py

Qué hace y con qué reglas (las mismas que datos_polonia.py, de la que copia la edición quirúrgica):
- Añade o actualiza SOLO sus propias entradas en data/datos/armas.json, data/datos/vehiculos.json,
  data/datos/naciones.json, data/datos/progresion.json («rangos») y data/sonidos/catalogo.json. Lo demás no se
  toca ni se reformatea: el texto de cada entrada ajena se copia tal cual, byte a byte. Es idempotente: ejecutarla
  dos veces deja los archivos igual que una. El catálogo se lee justo antes de escribirlo, para no pisar lo que otra
  herramienta haya añadido mientras tanto.
- Cada arma o vehículo nuevo parte de una copia de otro ya existente y parecido («fuente») y cambia solo nombre,
  descripción, nación, sonido y las cifras que lo distinguen. «base» guarda la familia genérica y los vehículos guardan
  también «modelo» (el genérico del hueco que ocupan).
- Las cifras son de juego: respetan el orden y las proporciones reales según adjuntos/investigacion_china/china.md.
- datos_segunda_guerra.py reescribe naciones.json entero: si alguna vez se vuelve a ejecutar, hay que ejecutar
  datos_polonia.py y esta herramienta detrás.

Decisiones históricas que conviene saber:
- «china» es el Ejército Nacional Revolucionario de 1937 a 1942: fusil Tipo 24 «Zhongzheng» y Hanyang 88, la ZB-26, la
  Maxim Tipo 24, el Mauser C96 con culatín (la pistola y, a ráfagas, el «subfusil» de médicos y comandos) y la Thompson
  de Shanxi. No tenía carabina de dotación general ni fusil de tirador con visor: la carabina va vacía y el «precision»
  es un Tipo 24 escogido, sin mira. Su «antitanque» es el manojo de granadas: casi no había armas antitanque portátiles.
  Vehículos: tanqueta CV-35, Vickers de seis toneladas, T-26 (1938), Hawk III, Martin 139, el crucero Ning Hai, Flak 18
  de 37 mm y el cañón de montaña Bofors de 75 mm. Sin vehículo ligero («jeep»: null).
- «china_x» es la Fuerza X entrenada y armada en Ramgarh (India) por Estados Unidos: M1917 Enfield, carabina M1,
  Thompson, Bren, bazuca, M3A3 Stuart, M4A4 Sherman y P-40.
- «japon_1937» es el Japón de 1937-1938, porque «japon» es de 1941-1945 (Arisaka Tipo 99, Tipo 100, Chi-Ha, Zero...):
  Arisaka Tipo 38, ametralladoras Tipo 11 y Tipo 96, el subfusil Bergmann de la infantería de marina, la granada Tipo 91,
  el lanzallamas Tipo 93, tanqueta Tipo 94, carro Tipo 89, A5M, G3M, el crucero Izumo y el cañón de montaña Tipo 41.
  En la familia «subfusil» (médico y comando) va primero la carabina Tipo 44: el ejército casi no tenía subfusiles.
  Su «antitanque» es también un manojo de granadas, con una descripción que dice que fue un recurso improvisado: el fusil
  antitanque Tipo 97 no llegó a China hasta 1940.
- El dadao (el sable de las escuadras de asalto chinas) no se puede dar como arma: el juego usa siempre el cuchillo
  genérico para el cuerpo a cuerpo. Se cuenta en las narraciones y en un secreto del mapa de Taierzhuang.
- Sonidos reutilizados: el Tipo 24 y el Hanyang 88 disparan el cartucho de 7,92 del Mauser alemán (disparo_kar98k); la
  ZB-26 es la madre del Bren (disparo_bren); la Tipo 24 es una Maxim (disparo_maxim); el C96 a ráfagas, a unas 900 por
  minuto, suena con disparo_ppsh, y como pistola con disparo_luger; el Bergmann usa disparo_mp40; las Tipo 11 y 96 son de
  la misma familia Hotchkiss que la Tipo 99 (disparo_type99); el M1917 Enfield dispara el .30-06 del Springfield
  (disparo_springfield); el manojo de granadas usa granada_lanzar y explosion_carga.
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
_MANOJO = {"daño": 110, "radio": 5, "alcance": 22, "cadencia": 0.4, "cargador": 1, "reserva": 2, "recarga": 2.8, "dispersion": 1.4,
		   "velocidad": 13, "gravedad": 1.0, "daño_vehiculo": 330, "blindaje_1": 1.0, "blindaje_2": 0.6,
		   "sonido_explosion": "explosion_carga"}
A = [
	# --- China, Ejército Nacional Revolucionario, 1937-1942
	("tipo24_zhongzheng", "kar98k", "fusil", "china", "Fusil Tipo 24 «Zhongzheng»",
	 "El Mauser chino de cinco balas y 7,92 milímetros, copia del modelo estándar alemán, fabricado desde 1935 en Gongxian y "
	 "Hanyang. Lo llamaban «Zhongzheng», por Chiang Kai-shek. Estampido seco y cerrojo suave, como el Mauser alemán.",
	 "disparo_kar98k", "recarga_cerrojo", {}),
	("hanyang_88", "kar98k", "fusil", "china", "Fusil Hanyang 88",
	 "El «Hanyang zao», copia china del fusil alemán de 1888: largo, viejo y con el mismo cartucho de 7,92. Fue el fusil más "
	 "común del ejército chino en toda la guerra, cerca de un millón.",
	 "disparo_kar98k", "recarga_cerrojo", {"daño": 52, "dispersion": 0.75, "recarga": 3.6}),
	("c96_rafaga", "ppsh_41", "subfusil", "china", "Mauser C96 a ráfagas con culatín",
	 "El «cañón de caja»: una pistola Mauser de 7,63 milímetros cuya funda de madera se encaja como culata. Las versiones de "
	 "tiro a ráfagas, compradas a Alemania y España, vacían el cargador de veinte en un suspiro, a unas novecientas balas por "
	 "minuto: un chasquido agudo y rapidísimo.",
	 "disparo_ppsh", "recarga_pistola", {"daño": 15, "alcance": 70, "cadencia": 14, "cargador": 20, "reserva": 120, "recarga": 2.4,
										  "dispersion": 3.2}),
	("thompson_shanxi", "thompson", "subfusil", "china", "Subfusil Thompson de Shanxi",
	 "La Thompson del calibre 45 que copiaba el arsenal de Taiyuan, en Shanxi, además de las importadas: el mismo ritmo grave.",
	 "disparo_thompson", "recarga_subfusil", {"dispersion": 2.8}),
	("zb26", "bren", "ametralladora", "china", "Ametralladora ligera ZB-26",
	 "La «checa»: ametralladora ligera de 7,92 milímetros con cargador de veinte por arriba y unas 500 balas por minuto. China "
	 "compró más de treinta mil y la copió en sus arsenales. El Bren británico deriva de ella, y suena igual.",
	 "disparo_bren", "recarga_ametralladora", {"cargador": 20, "reserva": 200, "cadencia": 8.3}),
	("tipo24_tirador", "kar98k_zf", "precision", "china", "Fusil Tipo 24 de tirador escogido",
	 "El ejército chino no tenía fusiles de tirador con visor de dotación: el mejor tirador de la compañía llevaba un Tipo 24 "
	 "escogido por lo bien que agrupaba, sin mira.", "disparo_kar98k", "recarga_cerrojo",
	 {"daño": 80, "alcance": 380, "dispersion": 0.25, "_quitar": ["zoom"]}),
	("c96_pistola", "walther_p38", "pistola", "china", "Pistola Mauser C96",
	 "El «cañón de caja» como pistola: diez balas de 7,63 milímetros cargadas con peine. Fue la pistola más común de China, la "
	 "de oficiales, escoltas y mensajeros.", "disparo_luger", "recarga_pistola", {"daño": 26, "cargador": 10, "alcance": 60}),
	("dadao", "cuchillo", "cuchillo", "china", "Sable dadao",
	 "El sable pesado de hoja ancha de las tropas chinas, sobre todo del 29.º Ejército en la Gran Muralla en 1937 y de las "
	 "escuadras nocturnas de Taierzhuang: un tajo más lento que el cuchillo pero más fuerte, y el mismo golpe silencioso por la espalda.",
	 "cuchillo_tajo", "", {"daño": 75, "alcance": 2.6, "cadencia": 1.0}),
	("manojo_granadas", "panzerfaust", "antitanque", "china", "Manojo de granadas",
	 "Cinco o seis cabezas de granada atadas alrededor de una con mango. Era casi la única arma antitanque de la infantería china: "
	 "hay que acercarse a muy pocos metros del carro, lanzarlo a las orugas y echarse al suelo.",
	 "granada_lanzar", "", dict(_MANOJO)),
	("shouliudan", "stielhandgranate", "granada", "china", "Granada de mango china",
	 "La granada de mango de madera, copia local de la alemana: los arsenales y talleres chinos hacían cientos de miles al mes. "
	 "Se tira el cordón del mango y se lanza lejos.", "granada_lanzar", "", {}),
	("maxim_tipo24", "maxim_1910", "ametralladora_apoyo", "china", "Ametralladora Tipo 24",
	 "La Maxim china, copia de la alemana de 1908: refrigerada por agua, de cinta y con un traqueteo grave y regular. Cuatro de "
	 "ellas defendían el almacén Sihang.", "disparo_maxim", "recarga_cinta", {}),
	("mortero_82_cn", "mortero_rm38", "mortero", "china", "Mortero chino de 82 milímetros",
	 "El mortero de batallón de fabricación china, de tipo Brandt: el proyectil sale con un golpe hueco y cae en parábola.",
	 "disparo_mortero", "recarga_mortero", {"daño": 170, "radio": 9, "alcance": 360, "cadencia": 0.4}),
	# --- China, Fuerza X (Birmania, 1943-1945)
	("m1917_enfield_cn", "kar98k", "fusil", "china_x", "Fusil M1917 Enfield",
	 "El fusil de cerrojo estadounidense del calibre 30-06, de cinco balas, el más común en la Fuerza X; a algunos les recortaban "
	 "la culata porque era largo para soldados de poca estatura.", "disparo_springfield", "recarga_cerrojo", {"daño": 57}),
	("m1917_tirador_cn", "springfield_m1903a4", "precision", "china_x", "Fusil M1917 Enfield de tirador escogido",
	 "Un M1917 escogido, sin visor: los tiradores de la Fuerza X cazaban a los tiradores japoneses escondidos en los árboles.",
	 "disparo_springfield", "recarga_cerrojo", {"daño": 85, "alcance": 400, "dispersion": 0.22, "_quitar": ["zoom"]}),
	# --- Japón, 1937-1938
	("arisaka_38", "arisaka_99", "fusil", "japon_1937", "Arisaka Tipo 38",
	 "El fusil japonés de 1905, largo y de calibre 6,5: retroceso suave, poco fogonazo y una bala menos potente que la del "
	 "Tipo 99, que lo sustituiría después.", "disparo_arisaka", "recarga_cerrojo", {"daño": 50, "dispersion": 0.55}),
	("bergmann_snlf", "mp40", "subfusil", "japon_1937", "Subfusil Bergmann de la infantería de marina",
	 "Subfusiles Bergmann comprados en Suiza: los llevaba la infantería de marina de desembarco en las calles de Shanghái. En el "
	 "ejército de tierra casi no había subfusiles.", "disparo_mp40", "recarga_subfusil", {"cargador": 30, "cadencia": 9}),
	("type_11_lmg", "type_99_lmg", "ametralladora", "japon_1937", "Ametralladora ligera Tipo 11",
	 "La ametralladora ligera japonesa de 1922, de 6,5 milímetros: se carga por una tolva con peines de fusil, seis de cinco "
	 "balas. Ritmo de unas 500 por minuto; se encasquillaba con el polvo.", "disparo_type99", "recarga_ametralladora",
	 {"daño": 25, "cadencia": 8.3, "dispersion": 1.6}),
	("type_96_lmg", "type_99_lmg", "ametralladora", "japon_1937", "Ametralladora ligera Tipo 96",
	 "La sucesora de la Tipo 11, de 1936, con cargador curvo de treinta por arriba, como la ZB-26 china. Suena como la Tipo 99, "
	 "de la misma familia.", "disparo_type99", "recarga_ametralladora", {"daño": 25, "cadencia": 9}),
	("manojo_type91", "panzerfaust", "antitanque", "japon_1937", "Manojo de granadas Tipo 91",
	 "En 1937 la infantería japonesa no tenía arma antitanque propia: el fusil Tipo 97 no llegó a China hasta 1940. Contra los "
	 "carros chinos se improvisaba atando granadas Tipo 91 para lanzarlas a las orugas.", "granada_lanzar", "", dict(_MANOJO)),
	("type_91_granada", "type_97_granada", "granada", "japon_1937", "Granada Tipo 91",
	 "La granada japonesa de 1931: se golpea el percutor contra el casco y tarda en estallar, de siete a ocho segundos, así que "
	 "a veces el enemigo puede devolverla. También se disparaba con el lanzagranadas Tipo 89.", "granada_lanzar", "", {"mecha": 6.0}),
	("type_93_lanzallamas", "type_100_lanzallamas", "lanzallamas", "japon_1937", "Lanzallamas Tipo 93",
	 "El lanzallamas de mochila japonés de 1933, de tres depósitos, que se usó contra los búnkeres y las casas de piedra en China.",
	 "lanzallamas", "recarga_lanzallamas", {}),
	("type_91_montada", "type_97_montada", "ametralladora_vehiculo", "japon_1937", "Ametralladora de carro Tipo 91",
	 "La ametralladora de 6,5 milímetros de las tanquetas y carros japoneses de 1937, hija de la Tipo 11: ritmo lento y entrecortado.",
	 "disparo_type92", "recarga_cinta", {"daño": 22}),
]

# ------------------------------------------------------------------ vehículos
# (id, fuente, hueco, nacion, nombre, descripcion, cambios). «armas_asiento»: {índice de asiento: [armas]}.
_BOMBARDERO_4 = [
	{"nombre": "piloto", "armas": ["canon_caza"], "protegido": True},
	{"nombre": "bombardero", "armas": ["bombas"], "protegido": True, "mira_bombas": True},
	{"nombre": "ametrallador dorsal", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True, "mira_atras": True},
	{"nombre": "ametrallador ventral", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True, "mira_atras": True}]
_TANQUETA = [{"nombre": "conductor", "armas": [], "protegido": True},
			 {"nombre": "jefe y ametrallador", "armas": ["ametralladora_vehiculo"], "torreta": True, "protegido": True}]

V = [
	# --- China, 1937-1942
	("cv35_cn", "tks", "blindado", "china", "Tanqueta CV-35",
	 "Tanqueta italiana de dos tripulantes, baja, rápida y con ametralladoras: China compró un centenar en 1937 y 1938. Su "
	 "blindaje no para más que balas de fusil.",
	 {"vida": 300, "velocidad_max": 16, "asientos": copy.deepcopy(_TANQUETA)}),
	("vickers_6t", "type95_hago", "tanque", "china", "Carro Vickers de seis toneladas",
	 "Carro ligero británico de tres tripulantes con un cañón de 47 milímetros. China tenía veinte; en agosto de 1937 llegaron "
	 "por las calles de Hongkou hasta el río Huangpu, pero sin infantería que los acompañase acabaron destrozados.",
	 {"vida": 540, "blindaje": 1, "velocidad_max": 11, "giro": 36, "motor": "motor_tanque",
	  "armas_asiento": {0: ["canon_47", "ametralladora_vehiculo"]}}),
	("t26_cn", "type95_hago", "tanque_pesado", "china", "Carro T-26",
	 "Carro ligero soviético con cañón de 45 milímetros: llegaron 82 en 1938 para la 200.ª División, la primera división "
	 "mecanizada china, que los llevó al paso de Kunlun.",
	 {"vida": 620, "blindaje": 1, "velocidad_max": 11, "giro": 36, "motor": "motor_tanque",
	  "armas_asiento": {0: ["canon_47", "ametralladora_vehiculo"]}}),
	("hawk_iii", "a6m_zero", "caza", "china", "Curtiss Hawk III",
	 "Biplano de caza estadounidense con motor radial, el de los pilotos de Gao Zhihang que el 14 de agosto de 1937 derribaron "
	 "bombarderos japoneses sobre Hangzhou: ese día es en China el Día de la Fuerza Aérea.",
	 {"velocidad_max": 92, "giro": 78, "vida": 210, "motor": "motor_caza_radial"}),
	("martin_139", "ju88", "bombardero", "china", "Bombardero Martin 139",
	 "Bombardero bimotor estadounidense de morro acristalado. En mayo de 1938, dos de ellos volaron de noche hasta Japón y "
	 "lanzaron octavillas en lugar de bombas: la «expedición de papel».",
	 {"vida": 440, "velocidad_max": 90, "giro": 38, "asientos": copy.deepcopy(_BOMBARDERO_4)}),
	("ning_hai", "destructor_tribal", "destructor", "china", "Crucero ligero Ning Hai",
	 "Crucero ligero chino construido en Japón en 1932: en septiembre de 1937 defendió la barrera del Yangtsé en Jiangyin hasta "
	 "que la aviación japonesa lo hundió.", {"vida": 2400, "velocidad_max": 9, "giro": 10}),
	("flak18_37_cn", "flak_38", "antiaereo", "china", "Cañón antiaéreo Flak 18 de 37 milímetros",
	 "Antiaéreo alemán de tiro rápido: China recibió sesenta en 1937 para defender sus ciudades de los bombarderos.", {}),
	("bofors_75_montana", "obice_75_18", "artilleria", "china", "Cañón de montaña Bofors de 75 milímetros",
	 "El cañón sueco que China compró en gran cantidad: se desmonta en piezas para llevarlo a lomo de mula.", {}),
	("nido_tipo24", "nido_maxim", "ametralladora_fija", "china", "Nido de ametralladora Tipo 24",
	 "Una Maxim Tipo 24 tras sacos terreros o en la tronera de un edificio.", {"armas_asiento": {0: ["maxim_tipo24"]}}),
	# --- China, Fuerza X
	("m3a3_stuart_cn", "type95_hago", "tanque", "china_x", "Carro M3A3 Stuart",
	 "Carro ligero estadounidense con cañón de 37 milímetros del 1.er Grupo Provisional de Carros chino-estadounidense, formado "
	 "en Ramgarh en 1943. En la hierba alta de Birmania a los carristas les costaba distinguir a amigos de enemigos.",
	 {"vida": 600, "blindaje": 1, "velocidad_max": 15, "giro": 40, "motor": "motor_tanque"}),
	("m4a4_sherman_cn", "m4_sherman", "tanque_pesado", "china_x", "Carro M4A4 Sherman",
	 "El Sherman de motor múltiple que llegó a los carristas chinos en la primavera de 1944: cañón de 75 milímetros.", {}),
	("p40_cacw", "p51_mustang", "caza", "china_x", "Curtiss P-40 Warhawk",
	 "El caza de los Tigres Voladores y, desde 1943, del Ala Mixta Chino-Estadounidense: robusto, de morro largo y con la boca de "
	 "tiburón pintada.", {"velocidad_max": 118, "giro": 56, "vida": 250}),
	("m1a1_75_pack", "m2a1_105", "artilleria", "china_x", "Obús de montaña M1A1 de 75 milímetros",
	 "El obús que se desmonta en piezas para llevarlo por la selva a lomo de mula: la artillería de la Fuerza X en Birmania.", {}),
	# --- Reino Unido en Birmania, 1942 (solo para el mapa de Yenangyaung, con «equipos.A.vehiculos»)
	("m3_stuart_honey", "type95_hago", "tanque", "reino_unido", "Carro M3 Stuart «Honey» británico",
	 "El Stuart de la 7.ª Brigada Acorazada británica, veterana del desierto, que se retiró por toda Birmania en 1942. En Yenangyaung sus carros apoyaron al regimiento chino que rompió el cerco.",
	 {"vida": 580, "blindaje": 1, "velocidad_max": 15, "giro": 40, "motor": "motor_tanque"}),
	# --- Japón, 1937-1938
	("type94_tankette", "tks", "blindado", "japon_1937", "Tanqueta Tipo 94",
	 "Tanqueta de dos tripulantes con una ametralladora, baja y rápida: arrastraba remolques de munición y exploraba por delante "
	 "de la infantería. Se fabricaron más de ochocientas.",
	 {"vida": 300, "velocidad_max": 14, "asientos": copy.deepcopy(_TANQUETA)}),
	("type89_igo", "type95_hago", "tanque", "japon_1937", "Carro Tipo 89 I-Go",
	 "El carro medio japonés de los años treinta: cuatro tripulantes, lento, con un cañón corto de 57 milímetros para apoyar a la "
	 "infantería contra nidos de ametralladora.",
	 {"vida": 600, "blindaje": 1, "velocidad_max": 8, "giro": 30, "armas_asiento": {0: ["canon_57", "ametralladora_vehiculo"]}}),
	("a5m", "a6m_zero", "caza", "japon_1937", "Mitsubishi A5M",
	 "El primer caza monoplano de la marina japonesa, con tren fijo y dos ametralladoras: dominó el cielo de China en 1937 y 1938.",
	 {"velocidad_max": 104, "giro": 76, "vida": 180, "armas_asiento": {0: ["canon_caza"]}}),
	("g3m", "ju88", "bombardero", "japon_1937", "Mitsubishi G3M",
	 "Bombardero bimotor de la marina japonesa: desde agosto de 1937 cruzó el mar desde Taiwán y Kyushu para bombardear Shanghái, "
	 "Hangzhou y Nankín.", {"vida": 500, "velocidad_max": 96, "giro": 36, "asientos": copy.deepcopy(_BOMBARDERO_4)}),
	("izumo", "kagero", "destructor", "japon_1937", "Crucero acorazado Izumo",
	 "Viejo crucero acorazado de 1900, buque insignia de la flota japonesa en China, amarrado en el río Huangpu en el corazón de "
	 "Shanghái: sus cañones apoyaban a la infantería de marina.", {"vida": 3000, "velocidad_max": 7, "giro": 9}),
	("type41_75", "type91_105", "artilleria", "japon_1937", "Cañón de montaña Tipo 41 de 75 milímetros",
	 "El cañón de los regimientos de infantería japoneses: ligero, se desmonta para llevarlo a lomo de caballo.", {}),
]

# ------------------------------------------------------------------ naciones
_VACIAS = {"lanzallamas": [], "escopeta": [], "lanzagranadas": [], "claymore": [], "trampa": []}
_SIN_HELICOPTEROS = {"helicoptero": None, "helicoptero_ataque": None, "reactor": None}

# Empleos chinos para los nombres de los bots, en pinyin sin tonos (repetidos los de tropa).
RANGOS_BOT_CHINA = ["Erdengbing", "Yidengbing", "Shangdengbing", "Xiashi", "Zhongshi", "Erdengbing", "Yidengbing", "Shangdengbing"]
# Los apellidos chinos más frecuentes, en pinyin sin tonos.
APELLIDOS_CHINOS = ["Wang", "Li", "Zhang", "Liu", "Chen", "Yang", "Huang", "Zhao", "Wu", "Zhou", "Xu", "Sun", "Ma", "Zhu", "Hu",
					"Guo", "He", "Gao", "Lin", "Luo", "Zheng", "Liang", "Xie", "Song", "Tang", "Han", "Feng", "Deng", "Cao", "Peng",
					"Zeng", "Xiao", "Tian", "Dong", "Yuan", "Pan", "Jiang", "Cai", "Lu", "Wei"]

NACIONES = {
	"china": {
		"nombre": "China (1937-1945)", "ejercito": "Ejército Nacional Revolucionario", "gentilicio": "chinos", "bando": "aliados",
		"descripcion": "El ejército chino sin equipo estadounidense, de Shanghái y Taierzhuang a Changsha, Changde y Hengyang: fusiles Tipo 24 y Hanyang 88, la ametralladora "
					   "ligera ZB-26, el Mauser C96 «cañón de caja», manojos de granadas contra los carros y unos pocos carros "
					   "Vickers y T-26.",
		"grito": "clamor_china", "idioma_gritos": "zh", "era": "segunda_guerra",
		"armas": {"fusil": ["tipo24_zhongzheng", "hanyang_88"], "carabina": [], "subfusil": ["c96_rafaga", "thompson_shanxi"],
				  "ametralladora": ["zb26"], "precision": ["tipo24_tirador"], "pistola": ["c96_pistola"], "pistola_silenciada": ["c96_pistola"],
				  "antitanque": ["manojo_granadas"], "granada": ["shouliudan"], "ametralladora_apoyo": ["maxim_tipo24"],
				  "mortero": ["mortero_82_cn"], "ametralladora_vehiculo": ["vickers_montada", "dt_montada"], "cuchillo": ["dadao"], **_VACIAS},
		"vehiculos": {"jeep": None, "blindado": "cv35_cn", "tanque": "vickers_6t", "tanque_pesado": "t26_cn", "lanzacohetes_movil": None,
					  "caza": "hawk_iii", "bombardero": "martin_139", "lancha": None, "destructor": "ning_hai",
					  "antiaereo": "flak18_37_cn", "artilleria": "bofors_75_montana", "ametralladora_fija": "nido_tipo24", **_SIN_HELICOPTEROS},
		"rangos_bot": RANGOS_BOT_CHINA, "nombres_bot": APELLIDOS_CHINOS,
	},
	"china_x": {
		"nombre": "China (Fuerza X, Birmania)", "ejercito": "Ejército Chino en la India (Fuerza X)", "gentilicio": "chinos", "bando": "aliados",
		"descripcion": "Las divisiones chinas entrenadas y armadas por Estados Unidos en Ramgarh, en la India, que reconquistaron el "
					   "norte de Birmania en 1944: M1917 Enfield, Thompson, Bren, bazucas y carros Stuart y Sherman.",
		"grito": "clamor_china", "idioma_gritos": "zh", "era": "segunda_guerra",
		"armas": {"fusil": ["m1917_enfield_cn"], "carabina": ["m1_carbine"], "subfusil": ["thompson"], "ametralladora": ["bren", "zb26"],
				  "precision": ["m1917_tirador_cn"], "pistola": ["colt_m1911"], "pistola_silenciada": ["colt_m1911"], "antitanque": ["bazooka"],
				  "granada": ["mk2"], "ametralladora_apoyo": ["browning_m1919"], "mortero": ["mortero_m2"],
				  "ametralladora_vehiculo": ["m2_browning_50"], **_VACIAS, "lanzallamas": ["lanzallamas_m2"]},
		"vehiculos": {"jeep": "willys_mb", "blindado": "universal_carrier", "tanque": "m3a3_stuart_cn", "tanque_pesado": "m4a4_sherman_cn",
					  "lanzacohetes_movil": None, "caza": "p40_cacw", "bombardero": "b25_mitchell", "lancha": None, "destructor": None,
					  "antiaereo": "bofors_40", "artilleria": "m1a1_75_pack", "ametralladora_fija": "nido_m1919", **_SIN_HELICOPTEROS},
		"rangos_bot": RANGOS_BOT_CHINA, "nombres_bot": APELLIDOS_CHINOS,
	},
	"japon_1937": {
		"nombre": "Japón (1937-1938)", "ejercito": "Ejército y Armada Imperiales Japoneses", "gentilicio": "japoneses", "bando": "eje",
		"descripcion": "El Japón de la invasión de China en 1937 y 1938: Arisaka Tipo 38, ametralladoras Tipo 11 y Tipo 96, la "
					   "infantería de marina de Shanghái, tanquetas Tipo 94, carros Tipo 89, cazas A5M y bombarderos G3M.",
		"grito": "clamor_japon", "idioma_gritos": "ja", "era": "segunda_guerra",
		"armas": {"fusil": ["arisaka_38"], "carabina": ["arisaka_44"], "subfusil": ["arisaka_44", "bergmann_snlf"], "ametralladora": ["type_11_lmg", "type_96_lmg"],
				  "precision": ["arisaka_97"], "pistola": ["nambu_14"], "pistola_silenciada": ["nambu_14"], "antitanque": ["manojo_type91"],
				  "granada": ["type_91_granada"], "ametralladora_apoyo": ["type_92_hmg"], "mortero": ["type_89_mortero"],
				  "ametralladora_vehiculo": ["type_91_montada"], **_VACIAS, "lanzallamas": ["type_93_lanzallamas"]},
		"vehiculos": {"jeep": "kurogane", "blindado": "type94_tankette", "tanque": "type89_igo", "tanque_pesado": None, "lanzacohetes_movil": None,
					  "caza": "a5m", "bombardero": "g3m", "lancha": "daihatsu", "destructor": "izumo", "antiaereo": "type96_25",
					  "artilleria": "type41_75", "ametralladora_fija": "nido_type92", **_SIN_HELICOPTEROS},
	},
}

# Rangos de la progresión (data/datos/progresion.json): nueve por ejército, en el orden del «generico»
# (soldado, soldado de primera, cabo, sargento, sargento primero, alférez, teniente, capitán, comandante).
_RANGOS_CHINA = ["Erdengbing", "Shangdengbing", "Xiashi", "Zhongshi", "Shangshi", "Shaowei", "Zhongwei", "Shangwei", "Shaoxiao"]
RANGOS = {
	"china": list(_RANGOS_CHINA),
	"china_x": list(_RANGOS_CHINA),
	"japon_1937": ["Nitōhei", "Ittōhei", "Jōtōhei", "Gochō", "Gunsō", "Shōi", "Chūi", "Taii", "Shōsa"],
}

# ------------------------------------------------------------------ sonidos del catálogo (todos opcionales)
S = [
	{"clave": "clamor_china", "categoria": "efectos", "grupo": "Voces", "bucle": False,
	 "descripcion": "Gritos de soldados chinos al atacar: «¡Sha!» y «¡Chong a!» (¡a la carga!).",
	 "receta": "grupo de soldados gritando al cargar en chino mandarín", "params": {"duracion": 2.5, "lufs": -18.0}, "variantes": 2, "opcional": True},
	{"clave": "corneta_carga_china", "categoria": "efectos", "grupo": "Ambiente", "bucle": False,
	 "descripcion": "Corneta militar china tocando a la carga, lejana entre el humo.",
	 "receta": "corneta militar tocando a la carga a lo lejos, notas cortas y agudas", "params": {"duracion": 4.0, "lufs": -20.0}, "variantes": 2, "opcional": True},
	{"clave": "multitud_orilla", "categoria": "efectos", "grupo": "Ambiente", "bucle": False,
	 "descripcion": "Una multitud lejana al otro lado de un río aplaude y grita de ánimo.",
	 "receta": "multitud lejana que aplaude y vitorea al otro lado de un río", "params": {"duracion": 4.0, "lufs": -22.0}, "variantes": 1, "opcional": True},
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
	# Se lee justo ahora (no al principio): otra herramienta puede estar añadiendo sus propios sonidos.
	t_cat, crlf_c = _leer(CATALOGO)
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
