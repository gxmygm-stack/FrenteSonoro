from _comun import *

# ============================ Armas de la Liga
multi("ac_disparo_marea", 450852, [(0.17, 0.62)], fo=0.2)
multi("ac_disparo_marea", 450854, [(0.03, 1.2)], first=2, fo=0.4)
multi("ac_disparo_marea", 385785, [(0.03, 1.5)], first=3, fo=0.5)
NOTE["ac_disparo_marea"] = ("El fusil Marea es inventado; se usan fusiles reales de la misma época: un Lee-Enfield del calibre "
                            ".303 (dos tomas) y un M1 Garand (tercera toma).")

# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
a("ac_disparo_gaviota", 201672, 1.652, 0.64)
NOTE["ac_disparo_gaviota"] = ("El subfusil Gaviota es inventado; se usa un subfusil MP5 de 9 milímetros real, de cadencia alta, "
                              "disparando cartuchos de fogueo en una calle durante un rodaje (el último disparo de la ráfaga, con su cola).")

# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
a("ac_disparo_remora", 834247, 1.056, 0.80)
NOTE["ac_disparo_remora"] = ("El fusil ametrallador Rémora es inventado; se usa una ametralladora ligera real grabada de cerca "
                             "(el último disparo de una ráfaga corta, con su cola; la Bren lejana que se usaba antes no deja "
                             "separar los tiros).")

multi("ac_disparo_redera", 159710, [(0.05, 1.1)], fo=0.4)
multi("ac_disparo_redera", 427595, [(0.04, 1.2)], first=2, fo=0.4)
NOTE["ac_disparo_redera"] = ("La escopeta Redera es inventada; se usan escopetas reales: una Mossberg 500 del calibre 12 en un "
                             "bosque y una escopeta del calibre 20.")

a("ac_disparo_arpon", 466310, 0.0, 1.6, fo=0.6)
a("ac_disparo_arpon__2", 464697, 0.0, None, fo=0.15)
NOTE["ac_disparo_arpon"] = ("No hay grabación CC0 de un lanzaarpones; se usan las más parecidas: el golpe de aire comprimido de "
                            "una carabina de aire disparada en un valle (primera toma) y el silbido del sedal de un carrete de "
                            "pesca al lanzarlo, que acaba en un chapoteo (segunda toma).")

a("ac_explosion_lata", 182432, 0.40, 3.4, fo=1.0)
a("ac_explosion_lata__2", 189778, 4.05, 3.2, fo=1.0)
NOTE["ac_explosion_lata"] = ("No hay grabación CC0 de una granada casera con chatarra; se usan voladuras reales de explosivos "
                             "(vídeos del Gobierno de Estados Unidos), con el chisporroteo de los restos que caen.")

# ============================ Armas de la legión de Korvan
multi("ac_disparo_korvan", 802675, [(0.03, 1.8)], fo=0.7)
multi("ac_disparo_korvan", 169261, [(0.58, 1.8)], first=2, fo=0.7)
multi("ac_disparo_korvan", 675659, [(0.05, 2.2)], first=3, fo=0.7)
NOTE["ac_disparo_korvan"] = ("El fusil Korvan es inventado; se usan fusiles de cerrojo reales de calibre grueso: un Mauser 98k "
                             "disparando fogueo en una recreación histórica, un Springfield 1903 del calibre .30-06 (un diseño "
                             "Mauser) disparado en un teatro, y un fusil pesado británico que su autor llama «fusil para "
                             "elefantes», de una colección antigua de efectos.")

a("ac_cerrojo_korvan", 802673, 0.0, None, fo=0.1)
NOTE["ac_cerrojo_korvan"] = "Es el cerrojo de un fusil Mauser 98k de verdad, del mismo autor que el disparo del Mauser."

# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
multi("ac_disparo_legion", 675603, [(3.076, 0.53), (5.634, 0.34)])
NOTE["ac_disparo_legion"] = ("El subfusil K-12 es inventado; se usa un subfusil Thompson del calibre 45, de cadencia más lenta y "
                             "golpe más grave, de una colección antigua de efectos de sonido (el último disparo de dos ráfagas, con su cola).")

# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
a("ac_disparo_yunque", 239138, 3.230, 0.48)
NOTE["ac_disparo_yunque"] = ("La ametralladora Yunque es inventada; se usa una ametralladora pesada real del calibre 50, de "
                             "golpe grave y cadencia lenta (el último disparo de una ráfaga en unas prácticas, vídeo del Gobierno de Estados Unidos).")

multi("ac_disparo_trueno", 675581, [(0.03, 2.4)], fo=0.8)
multi("ac_disparo_trueno", 438531, [(2.40, 2.4)], first=2, fo=0.8)
NOTE["ac_disparo_trueno"] = ("El Tubo de Trueno es inventado; se usan disparos de bazuca, el lanzacohetes de la época, de dos "
                             "colecciones antiguas de efectos de sonido.")

multi("ac_disparo_cumbre", 438583, [(33.30, 2.4), (41.00, 2.4)], fo=0.9)
multi("ac_disparo_cumbre", 52357, [(0.05, 2.4)], first=3, fo=0.9)
NOTE["ac_disparo_cumbre"] = ("El fusil Cumbre es inventado; se usan disparos reales de fusil potente con eco largo: dos de una "
                             "colección antigua de efectos de sonido y uno disparado a gran distancia en un bosque, grabado "
                             "junto al punto del impacto.")

a("ac_canon_bastion", 239135, 3.40, 3.0, fo=1.0)
a("ac_canon_bastion__2", 187767, 0.08, 3.0, fo=1.0)
NOTE["ac_canon_bastion"] = ("El Bastión es inventado; se usan cañonazos reales: carros de combate disparando y un cañón "
                            "(vídeos del Gobierno de Estados Unidos).")

a("ac_canon_martillo", 486029, 6.72, 3.3, fo=1.2)
a("ac_canon_martillo__2", 634629, 1.90, 3.5, fo=1.3)
NOTE["ac_canon_martillo"] = ("El obús Martillo es inventado; se usan piezas de artillería reales: un obús de 105 milímetros "
                             "en medio de una batalla, de una colección antigua de efectos, y un cañón ZiS-3 de 76 milímetros "
                             "disparando salvas, oído a 1,2 kilómetros.")

# ============================ Vehículos (bucles)
a("ac_motor_espadarte", 628349, 3.0, 9.0, loop=1.0)
NOTE["ac_motor_espadarte"] = ("La lancha Espadarte es inventada; se usa una grabación hecha a bordo de una lancha a motor real, "
                              "en la popa, con el agua y las olas que golpean el casco.")

a("ac_motor_salitre", 505820, 24.0, 8.0, loop=0.6)
NOTE["ac_motor_salitre"] = ("La camioneta Salitre es inventada; se usa el motor de cuatro cilindros de un descapotable MG "
                            "antiguo, al ralentí después de arrancar.")

a("ac_motor_albatros", 437726, 26.0, 9.0, loop=0.8)
NOTE["ac_motor_albatros"] = ("El Albatros es inventado; se usa un biplano de motor radial en vuelo, de una colección antigua de "
                             "efectos de sonido.")

a("ac_silbato_albatros", 675690, 21.0, 6.0, loop=0.6)
NOTE["ac_silbato_albatros"] = ("No hay grabación CC0 de una sirena de picado; se usa la más parecida: una sirena mecánica de "
                               "manivela sostenida en su nota alta (la sirena de los bombarderos en picado era también una "
                               "sirena mecánica), de una colección antigua de efectos de sonido.")

a("ac_motor_pelicano", 276492, 14.0, 9.0, loop=0.8)
NOTE["ac_motor_pelicano"] = ("El Pelícano es inventado; se usa un avión bimotor de hélice real en vuelo (de carga o bombardero, "
                             "según su autor), sin procesar.")

a("ac_motor_mastin", 329800, 4.5, 7.0, loop=0.6)
NOTE["ac_motor_mastin"] = ("El semioruga Mastín es inventado; se usa un carro ligero soviético T-26 de los años 30 en marcha, "
                           "con el motor y las orugas, grabado en el museo de carros de Parola (Finlandia).")

a("ac_motor_bastion", 438122, 70.0, 10.0, loop=0.8)
NOTE["ac_motor_bastion"] = ("El carro Bastión es inventado; se usan carros de combate reales oídos de cerca, al ralentí y "
                            "avanzando despacio, de una colección antigua de efectos de sonido.")

a("ac_motor_dirigible", 437892, 6.0, 12.0, loop=1.5)
NOTE["ac_motor_dirigible"] = ("No hay grabación CC0 de un dirigible de verdad; se usa la más parecida: el zumbido lejano de una "
                              "formación de bombarderos de cuatro motores de hélice, de una colección antigua de efectos. "
                              "No se oye el crujido del armazón.")

# ============================ Ambiente y efectos
a("ac_campana_niebla", 580980, 0.0, 8.0)
NOTE["ac_campana_niebla"] = "Es una campana de barco tocada en la niebla."

a("ac_gaviotas_volcanicas", 462462, 37.0, 26.0, loop=2.0)
NOTE["ac_gaviotas_volcanicas"] = ("Es una bandada de gaviotas reales grabada sin otros ruidos; no se oye el viento del volcán.")

a("ac_geiser", 441152, 20.0, 5.0, fi=0.4, fo=1.2, trim=False)
a("ac_geiser__2", 516934, 9.0, 6.0, fi=0.3, fo=1.5, trim=False)
NOTE["ac_geiser"] = ("La primera toma es un géiser natural de Sol de Mañana, en Bolivia; la segunda, un géiser artificial de "
                     "un parque de Disney World que hierve y suelta su chorro.")

multi("clamor_liga", 563011, [(0.30, 4.0), (11.0, 4.5)], fo=0.8)
NOTE["clamor_liga"] = ("Es un grupo de gente que grita al lanzarse a la carga, grabado para efectos de sonido; no se entienden "
                       "palabras. No incluye la campana de niebla.")

a("clamor_korvan", 237290, 1.30, 1.5, fo=0.3)
a("clamor_korvan__2", 237294, 0.15, 1.75, fo=0.3)
NOTE["clamor_korvan"] = ("Son órdenes gritadas en alemán: «Los, los, los!» («¡vamos, vamos, vamos!») y «Schnell, schnell!» "
                         "(«¡rápido, rápido!»).")
