from _comun import *
# Revisión del pack real del juego base, grupo «armas_pesadas» (solo las claves que mejoran)

# Ametralladora rotativa: ahora la minigun M134 de verdad (antes, el cañón M61 de un caza)
a("disparo_minigun", 165042, 8.0, 0.7)                  # rob762x51: Garwood M134G a 1,2 m
a("disparo_minigun__2", 85246, 12.5, 0.8)               # rob762x51: M134 a unos 60 m

# Cañón antiaéreo (1.4.7, foro): disparos sueltos de un cañón automático real. Antes era una grabación antigua de
# película, apagada, y dos de sus tres tomas traían dos y tres disparos cada una: como el juego hace sonar una toma por
# disparo, las ráfagas se pisaban. Ahora, tres disparos sueltos del Mk 46 de 30 mm (el último de cada ráfaga, con su
# cola entera, y el primero de la grabación, cortado antes del siguiente).
a("canon_antiaereo", 162259, 23.52, 1.0)
a("canon_antiaereo__2", 162259, 10.08, 0.95)
a("canon_antiaereo__3", 162259, 0.16, 0.30)
NOTE["canon_antiaereo"] = ("Cañón automático Mk 46 de 30 milímetros disparando de verdad (vídeo del Gobierno de Estados "
                           "Unidos), en disparos sueltos: el juego da a cada antiaéreo su cadencia real, como el «pom, pom» "
                           "lento del Bofors de 40 milímetros.")

# Artillería: se cambia la segunda toma (tenía mucho ruido de fondo) por un cañón de campaña limpio
a("canon_artilleria", 239137, 3.07, 1.99)
a("canon_artilleria__2", 702245, 0.0, None)             # InMotionAudio: cañón del 69.º de Artillería de Campaña
a("canon_artilleria__3", 239137, 5.09, 1.49)
a("canon_artilleria__4", 175430, 0.0, None)

# Lanzacohetes: tenía las mismas tomas que la bazuca y el RPG; ahora un lanzamiento real de cohete con su silbido
multi("disparo_lanzacohetes", 182794, [(0.50, 2.4), (7.20, 2.4), (19.15, 2.4)])
NOTE["disparo_lanzacohetes"] = "Lanzamientos reales de cohetes en unas prácticas militares (vídeo del Gobierno de Estados Unidos); no se dice el modelo."

# Mortero: la tercera toma pasa a ser un mortero real de 120 mm
a("disparo_mortero", 187542, 0.03, 1.70)
a("disparo_mortero__2", 187542, 1.99, 1.79)
a("disparo_mortero__3", 854478, 0.0, None)
NOTE["disparo_mortero"] = ("Morteros de verdad en prácticas militares (vídeos del Gobierno de Estados Unidos); la tercera toma "
                           "es un mortero M120 de 120 milímetros.")

# M79: la segunda toma era el lanzagranadas automático Mk 19; ahora otro disparo real de lanzagranadas de 40 mm
a("disparo_m79", 162402, 0.0, None)
a("disparo_m79__2", 151077, 0.0, None)                  # vabadus: M203 disparando una granada M406
NOTE["disparo_m79"] = ("No hay grabación CC0 del M79; se usan dos grabaciones del lanzagranadas M203, que dispara la misma "
                       "granada de 40 milímetros con el mismo «bloop».")

# DShK: faltaba la tercera toma; se añade una ametralladora Browning M2 del calibre 50 en combate real
# 1.4.8 (foro): un solo disparo por archivo. El juego hace sonar una toma por disparo, a la cadencia real del arma;
# las tomas que eran tramos de ráfaga sonaban a ráfaga con un solo tiro y se pisaban en automático. Ahora cada toma
# es el último disparo de una ráfaga (o un disparo suelto), con su cola limpia, cortado antes de cualquier otro tiro.
a("disparo_dshk", 249146, 17.914, 0.80)
NOTE["disparo_dshk"] = ("No hay grabación CC0 de la DShK; se usa una ametralladora pesada del calibre 50 (12,7 milímetros, "
                        "el mismo de la DShK): el último disparo de una ráfaga, con su cola.")

# Bren: tres ráfagas distintas de la misma grabación de una Bren (antes, dos tomas y una muy corta)
# La única Bren CC0 (craigsmith, 675591) está grabada tan lejos que los tiros se funden: no tiene ningún disparo suelto.
a("disparo_bren", 834247, 1.056, 1.0)
NOTE["disparo_bren"] = ("La única grabación CC0 de una Bren está tomada tan lejos que sus tiros se funden y no se puede sacar "
                        "uno suelto; se usa una ametralladora ligera real grabada de cerca (con una Zoom H5; su autor no dice "
                        "el modelo): el último disparo de una ráfaga corta, con su cola.")

# DP-28: antes una sola toma, muy rápida (unos 1000 disparos por minuto) y casi saturada;
# ahora ráfagas limpias de una ametralladora ligera de época, de cadencia parecida (unos 600 por minuto)
a("disparo_dp28", 675593, 4.216, 0.92)
NOTE["disparo_dp28"] = ("No hay grabación CC0 de la DP-28; se usa una ametralladora ligera de época, de cadencia parecida, de "
                        "una colección antigua de efectos de sonido (el último disparo de una ráfaga, con su cola: en las demás "
                        "los tiros se funden); su autor no dice el modelo.")

# Tipo 99: antes recortes de 0,2 segundos de una batalla con mucho ruido de fondo
multi("disparo_type99", 486052, [(2.580, 0.80), (15.438, 0.80), (11.050, 0.80)])
NOTE["disparo_type99"] = ("No hay grabación CC0 de la Tipo 99; se usa una ametralladora de época sin ambiente, de una colección "
                          "antigua de efectos de sonido (el último disparo de tres ráfagas, con su cola, distintos de los de la "
                          "Tipo 92 y la Breda); su autor no dice el modelo. Antes era otra grabación en la que los tiros de "
                          "cada ráfaga se funden y no se puede sacar uno suelto.")

# Tipo 92 y Breda: ametralladora antigua lenta (unos 460 disparos por minuto, como ellas) y sin ambiente
multi("disparo_type92", 486052, [(7.106, 0.80), (22.224, 0.62), (13.338, 0.80)])
NOTE["disparo_type92"] = ("No hay grabación CC0 de la Tipo 92; se usa una ametralladora antigua de cadencia lenta, parecida "
                          "a la suya, de una colección antigua de efectos de sonido (el último disparo de tres ráfagas, con su "
                          "cola).")
multi("disparo_breda", 486052, [(5.120, 0.80), (18.346, 0.80)])
NOTE["disparo_breda"] = ("No hay grabación CC0 de la Breda; se usa una ametralladora antigua de cadencia lenta, parecida a la "
                         "suya, de una colección antigua de efectos de sonido (el último disparo de dos ráfagas, con su cola, "
                         "distintos de los de la Tipo 92).")

# Más ametralladoras que traían varios disparos en cada toma (1.4.8, foro)
multi("disparo_ametralladora_pesada", 160355, [(2.268, 0.28), (3.842, 0.28)])
NOTE["disparo_ametralladora_pesada"] = ("Ametralladora del calibre 50 de un vehículo antiaéreo Avenger en unas prácticas: "
                                        "disparos sueltos, cortados antes del siguiente.")
a("disparo_avion", 239138, 3.230, 0.48)
NOTE["disparo_avion"] = ("Es una ametralladora del calibre 50, el de las Browning M2 de las alas de muchos cazas de la época: "
                         "el último disparo de una ráfaga, con su cola.")
multi("disparo_browning_50", 183656, [(28.066, 0.90), (32.666, 0.90), (30.420, 0.90)])
NOTE["disparo_browning_50"] = ("Es una ametralladora del calibre 50 montada en un vehículo (vídeo del Gobierno de Estados "
                               "Unidos): disparos sueltos o el último de una ráfaga, con su cola.")
multi("disparo_m60", 205901, [(28.534, 0.80), (9.314, 0.80), (5.142, 0.80)])
NOTE["disparo_m60"] = ("No hay grabación CC0 de la M60 con disparos sueltos (la de una GPMG británica con alondras, que se usaba "
                       "antes, solo trae ráfagas cuyos tiros se funden); se usa una ametralladora real disparando cartuchos "
                       "de fogueo en un rodaje (el último disparo de tres ráfagas, con su cola); su autor no dice el modelo.")
multi("disparo_maxim", 802672, [(13.938, 0.80), (32.948, 0.80), (21.484, 0.80)])
NOTE["disparo_maxim"] = ("Son ametralladoras de principios del siglo XX, como la Maxim, disparando cartuchos de fogueo en una "
                         "recreación histórica; su autor no dice el modelo exacto. Cada toma es un disparo con su cola.")

# Fusiles antitanque (1.4.8, foro): las dos tomas de disparo_ptrd salían de Freesound 843412 («Lahti L-39 ...»), que no
# es un disparo: es su autor diciendo en finlandés el nombre del arma. Ahora, un disparo real del calibre .50 (Barrett
# M82A1), lo más parecido en grabación libre al 14,5 mm del PTRD. Lo usan el PTRD, el «Ur», el PzB 39 y el Boys.
a("disparo_ptrd", 855597, 0.0, 1.8)
NOTE["disparo_ptrd"] = ("Disparo real de un fusil Barrett M82A1 del calibre .50 en una competición de tiradores de la Guardia "
                        "Nacional de Estados Unidos; no hay grabación libre de un fusil antitanque PTRD.")
