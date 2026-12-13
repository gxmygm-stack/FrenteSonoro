from _comun import *

# Revisión del grupo «armas_infanteria» del pack real del juego base (solo las claves que cambian).

# ---------------------------------------------------------------- claves que no tenían grabación
# 1.4.8 (foro): un solo disparo por archivo. El juego hace sonar una toma por disparo, a la cadencia real del arma;
# las tomas que eran tramos de ráfaga sonaban a ráfaga con un solo tiro y se pisaban en automático. Ahora cada toma
# es el último disparo de una ráfaga, con su cola limpia, cortado antes de cualquier otro tiro.
a("disparo_ppsh", 740896, 2.968, 0.70)
NOTE["disparo_ppsh"] = ("No hay grabación CC0 real del PPSh-41 (la única que se llama así está hecha golpeando un recipiente); "
                        "se usa un subfusil FN P90 grabado en exterior, de cadencia muy rápida como el PPSh (unos 900 "
                        "disparos por minuto): el último disparo de su ráfaga, con su cola. El juego lo repite a la cadencia "
                        "del arma.")

a("disparo_type100", 201671, 1.698, 0.72)
NOTE["disparo_type100"] = ("No hay grabación CC0 del subfusil japonés Tipo 100; se usa el más parecido: un subfusil MP5 de "
                           "9 milímetros, cartucho de pistola débil como el del Tipo 100, disparando cartuchos de fogueo en una "
                           "calle durante un rodaje (el último disparo de la ráfaga, con su cola).")

# ---------------------------------------------------------------- el arma exacta en vez de un sustituto
multi("disparo_mp40", 187534, [(0.648, 0.40), (1.714, 0.32)])
NOTE["disparo_mp40"] = ("Un MP 40 alemán de verdad, grabado de cerca y de lejos: el último disparo de cada una de sus dos "
                        "ráfagas, con su cola.")

# 1.4.8: cada toma traía también el disparo siguiente (a 0,9-1,5 s); ahora cada una acaba antes de él.
multi("disparo_arisaka", 675660, [(0.03, 1.30), (1.458, 2.0), (6.268, 0.95)], fo=0.5)
NOTE["disparo_arisaka"] = ("Disparos de un fusil japonés de una colección antigua de efectos de sonido grabada en película "
                           "(seguramente un Arisaka, aunque el título no dice el modelo), con el eco del campo y pájaros al fondo; "
                           "un disparo por toma.")

multi("disparo_carcano", 410552, [(0.50, 2.0)], fo=0.6)
multi("disparo_carcano", 486079, [(14.15, 1.61)], first=2)
NOTE["disparo_carcano"] = ("No hay grabación CC0 del Carcano. Toma 1: un fusil de cerrojo real del calibre 6,5 × 55 (el Mauser "
                           "sueco), casi el mismo cartucho de 6,5 milímetros del Carcano; su autor le bajó 12 dB el pico del "
                           "estampido. Toma 2: disparo suelto de un arma larga de una colección antigua de efectos de sonido.")

# ---------------------------------------------------------------- más tomas distintas (antes faltaban o se repetían)
multi("disparo_garand", 386842, [(0.03, 2.0)])
multi("disparo_garand", 385785, [(0.03, 1.7)], first=2)
multi("disparo_garand", 883066, [(0.04, 2.2)], first=3, fo=0.6)

a("garand_ping", 725398, 0.0, None)
a("garand_ping__2", 837455, 0.0, None)
NOTE["garand_ping"] = ("Toma 1: según su autor, grabación de efectos (foley) del «ping» del peine del M1 Garand al salir "
                       "despedido. Toma 2: un «ping» metálico que su autor hizo imitando el del peine del Garand.")

a("disparo_sten", 201672, 1.652, 0.64)
NOTE["disparo_sten"] = ("No hay grabación CC0 del Sten; se usa el más parecido: un subfusil MP5, también del calibre "
                        "9 milímetros, disparando cartuchos de fogueo en una calle durante un rodaje (el último disparo de "
                        "la ráfaga, con su cola).")

multi("disparo_lee_enfield", 450852, [(0.17, 0.62)])
multi("disparo_lee_enfield", 450854, [(0.03, 1.2)], first=2)
multi("disparo_lee_enfield", 410442, [(0.0, 1.6)], first=3, fo=0.5)
NOTE["disparo_lee_enfield"] = ("Tomas 1 y 2: un Lee-Enfield del calibre .303 de verdad. Toma 3: su autor la montó superponiendo "
                               "y ecualizando grabaciones reales de un Lee-Enfield.")

a("disparo_stg44", 201669, 2.146, 1.0)
NOTE["disparo_stg44"] = ("No hay grabación CC0 del StG 44; se usa la más parecida: un fusil de asalto AK-47, de cadencia "
                         "parecida (unos 600 disparos por minuto), disparando cartuchos de fogueo en una calle durante un "
                         "rodaje (el último disparo de la ráfaga, con su eco en la calle).")

a("disparo_rpd", 156897, 18.944, 0.80)
NOTE["disparo_rpd"] = "Es una ametralladora ligera RPD de verdad (el último disparo de una de sus ráfagas, con su cola; en las demás el disparo siguiente llega antes de que se apague)."

# Más armas automáticas que traían varios disparos en cada toma (1.4.8, foro): un disparo con su cola.
multi("disparo_thompson", 675603, [(3.076, 0.53), (5.634, 0.34)])
NOTE["disparo_thompson"] = ("Un subfusil Thompson de una colección antigua de efectos de sonido grabada en película: el último "
                            "disparo de dos de sus ráfagas, con su cola.")

multi("disparo_m16", 187677, [(3.210, 1.2), (6.636, 1.2), (1.792, 1.2)])
NOTE["disparo_m16"] = ("Soldados estadounidenses disparando el fusil M16 en unas prácticas (vídeo del Gobierno de Estados "
                       "Unidos): disparos sueltos o el último de una ráfaga, con su cola.")

multi("disparo_m3", 368805, [(0.990, 1.0), (0.050, 0.87)])
NOTE["disparo_m3"] = ("No hay grabación CC0 del subfusil M3; se usa la más parecida: disparos reales de munición del calibre "
                      "45, el mismo grosor de bala, con un arma corta.")

# El M14 y el BAR comparten grabación (un fusil del .308); el BAR va un 5 % más lento y más grave, como antes.
multi("disparo_m14", 764954, [(8.686, 0.63), (12.180, 0.72)])
NOTE["disparo_m14"] = "Es un fusil del calibre .308 (7,62 milímetros OTAN), el mismo cartucho del M14."
multi("disparo_bar", 764954, [(8.686, 0.63), (12.180, 0.72)], tono=0.95)
NOTE["disparo_bar"] = ("1.4.5: sustituye a la grabación antigua de película (craigsmith, «R12-04-Browning Machine Gun»), que "
                       "en el juego sonaba como una voz que dice «five». Es un fusil del calibre .308, muy cercano al .30-06 "
                       "del BAR (las mismas tomas que el M14, un 5 % más graves). 1.4.8: un solo disparo por toma; antes "
                       "alguna traía dos.")

a("disparo_revolver", 49512, 0.09, 1.2)
a("disparo_revolver__2", 346906, 2.88, 1.1, fo=0.4)
NOTE["disparo_revolver"] = ("No hay grabación CC0 del Webley; se usan revólveres de verdad: uno del calibre .357 Magnum "
                            "(toma 1) y otro del .38 (toma 2).")

# ---------------------------------------------------------------- un lanzallamas en vez de un quemador imitado
a("lanzallamas", 395038, 9.65, 3.0, fi=0.03, fo=0.6)
a("lanzallamas__2", 387924, 0.30, 3.0)
NOTE["lanzallamas"] = ("Toma 1: una ráfaga de lanzallamas según su autor, que no dice el modelo. Toma 2: el rugido de un "
                       "fuego de gas muy fuerte, a falta de más grabaciones CC0 de un lanzallamas de verdad.")

# ---------------------------------------------------------------- tomas que faltaban en fusiles de cerrojo
multi("disparo_kar98k", 802675, [(0.03, 1.99)])
multi("disparo_kar98k", 169261, [(0.58, 2.0)], first=2, fo=0.7)
multi("disparo_kar98k", 431834, [(0.48, 1.7)], first=3, fo=0.6)
NOTE["disparo_kar98k"] = ("Toma 1: un Mauser 98k de verdad disparando un cartucho de fogueo en una recreación histórica. "
                          "No hay más grabaciones CC0 del Kar98k; toma 2: un Springfield 1903, fusil copiado del mecanismo "
                          "Mauser y de cartucho igual de potente, disparado dentro de un teatro pequeño; toma 3: un fusil de "
                          "cerrojo alemán actual (Sauer 404) disparado al aire libre.")

multi("disparo_springfield", 169261, [(0.58, 2.18)])
multi("disparo_springfield", 802675, [(0.03, 1.99)], first=2, fo=0.7)
NOTE["disparo_springfield"] = ("Toma 1: un Springfield 1903 de verdad disparado dentro de un teatro pequeño. No hay más "
                               "grabaciones CC0 del Springfield; toma 2: un Mauser 98k, el fusil del que se copió su mecanismo, "
                               "disparando fogueo en una recreación histórica.")
