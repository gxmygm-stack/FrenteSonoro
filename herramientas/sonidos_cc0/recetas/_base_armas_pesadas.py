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
a("disparo_dshk", 249146, 17.95, 0.51)
a("disparo_dshk__2", 249146, 8.72, 0.51)
a("disparo_dshk__3", 339976, 0.85, 1.0)                 # ikbenraar: M2 .50 en Telskuf (Irak)
NOTE["disparo_dshk"] = ("No hay grabación CC0 de la DShK; se usan ametralladoras pesadas del calibre 50 (12,7 milímetros, "
                        "el mismo de la DShK); la tercera toma es una Browning M2 disparando en combate real.")

# Bren: tres ráfagas distintas de la misma grabación de una Bren (antes, dos tomas y una muy corta)
multi("disparo_bren", 675591, [(0.15, 1.0), (5.93, 1.0), (18.36, 1.0)])
NOTE["disparo_bren"] = "Es una ametralladora Bren oída a cierta distancia, de una colección antigua de efectos de sonido."

# DP-28: antes una sola toma, muy rápida (unos 1000 disparos por minuto) y casi saturada;
# ahora ráfagas limpias de una ametralladora ligera de época, de cadencia parecida (unos 600 por minuto)
multi("disparo_dp28", 675593, [(10.45, 1.0), (13.72, 0.95), (18.36, 0.9)])
NOTE["disparo_dp28"] = ("No hay grabación CC0 de la DP-28; se usan ráfagas de una ametralladora ligera de época, de cadencia "
                        "parecida, de una colección antigua de efectos de sonido; su autor no dice el modelo.")

# Tipo 99: antes recortes de 0,2 segundos de una batalla con mucho ruido de fondo
multi("disparo_type99", 675593, [(21.62, 0.95), (25.98, 0.95), (30.70, 0.9)])
NOTE["disparo_type99"] = ("No hay grabación CC0 de la Tipo 99; se usan ráfagas limpias de una ametralladora ligera de época, "
                          "de una colección antigua de efectos de sonido; su autor no dice el modelo.")

# Tipo 92 y Breda: ametralladora antigua lenta (unos 460 disparos por minuto, como ellas) y sin ambiente
multi("disparo_type92", 486052, [(1.45, 0.55), (12.25, 0.6), (16.95, 0.6)])
NOTE["disparo_type92"] = ("No hay grabación CC0 de la Tipo 92; se usan ráfagas cortas de una ametralladora antigua de "
                          "cadencia lenta, parecida a la suya, de una colección antigua de efectos de sonido.")
multi("disparo_breda", 486052, [(3.78, 0.8), (19.78, 0.8)])
NOTE["disparo_breda"] = ("No hay grabación CC0 de la Breda; se usan ráfagas de una ametralladora antigua de cadencia lenta, "
                         "parecida a la suya, de una colección antigua de efectos de sonido.")
