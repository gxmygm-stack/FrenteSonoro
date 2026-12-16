from _comun import *
# La Gran Guerra: grabaciones reales CC0 de Freesound

a("disparo_lebel_gg", 802675, 0.03, 2.0, fo=0.7)
a("disparo_lebel_gg__2", 438583, 25.58, 2.4, fo=0.8)
a("disparo_lebel_gg__3", 450854, 0.03, 1.2, fo=0.4)
NOTE["disparo_lebel_gg"] = ("No hay grabación CC0 del Lebel; se usan fusiles de cerrojo de la misma época: un Mauser 98k de "
                            "verdad (también de 8 milímetros) disparando fogueo en una recreación histórica, un fusil potente de "
                            "una colección antigua de efectos de sonido y un Lee-Enfield .303.")

a("recarga_lebel_gg", 505201, 19.7, 6.0, fo=0.2)
NOTE["recarga_lebel_gg"] = ("No hay grabación CC0 del Lebel; se usa un Mauser de 8 milímetros cargado cartucho a cartucho "
                            "y el cerrojo que se cierra al final.")

# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
# 1.4.11: las tomas de antes (craigsmith, colección «R12») llevaban una voz que decía «eh» (foro, miguelo).
a("disparo_chauchat_gg", 482122, 1.31, 0.29, tono=0.92)
a("disparo_chauchat_gg__2", 482121, 1.25, 0.13, tono=0.92)
NOTE["disparo_chauchat_gg"] = ("No hay grabación CC0 del Chauchat. Es el último disparo de dos ráfagas de ametralladora de vídeos del ejército "
                               "de Estados Unidos (dominio público), un 8 % más lento y más grave para acercarlo al 8 mm Lebel.")

auto("disparo_mg08_gg", 486052, [1, 2, 3], peaks=True, floor=-4, maxlen=0.6, mingap2=0.25, fo=0.2)
NOTE["disparo_mg08_gg"] = ("No hay grabación CC0 de la MG 08; se usa una ametralladora antigua de una colección de efectos de "
                           "sonido, con la cadencia lenta y regular de la Maxim; su autor no dice el modelo.")

# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
multi("disparo_lewis_gg", 675604, [(3.368, 0.52), (23.620, 0.38)])
NOTE["disparo_lewis_gg"] = ("No hay grabación CC0 de la Lewis; se usan ametralladoras oídas a media distancia de una colección "
                            "antigua de efectos de sonido (el último disparo de dos ráfagas); su autor no dice el modelo.")

# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
a("disparo_avion_sincronizado_gg", 437792, 1.100, 0.40)
NOTE["disparo_avion_sincronizado_gg"] = ("No hay grabación CC0 de un biplano disparando; se usa el último disparo de una ráfaga de las ametralladoras de un caza de la "
                                         "Segunda Guerra Mundial oídas desde la cabina, con el motor de fondo, de una colección "
                                         "antigua de efectos de sonido.")

a("disparo_granada_fusil_gg", 151077, 0.0, None, fo=0.1)
a("disparo_granada_fusil_gg__2", 162402, 0.0, None, fo=0.15)
NOTE["disparo_granada_fusil_gg"] = ("No hay grabación CC0 de una granada de fusil de la Gran Guerra; se usa lo más parecido: un "
                                    "lanzagranadas M203 montado bajo un fusil disparando de verdad. No se oye el silbido de la granada.")

a("explosion_barro_gg", 438517, 13.55, 3.5, fo=1.2)
auto("explosion_barro_gg", 674897, [2], floor=-4, maxlen=3.5, mingap2=1.5, fo=1.2)
a("explosion_barro_gg__3", 675586, 31.85, 2.0, fo=0.8)
NOTE["explosion_barro_gg"] = ("Explosiones de obuses de una colección antigua de efectos de sonido (la primera, con el silbido "
                              "del proyectil que llega); no está grabado en barro.")

a("lanzallamas_trinchera_gg", 395038, 1.95, 2.3, fo=0.4, fi=0.03)
a("lanzallamas_trinchera_gg__2", 395039, 2.2, 2.6, fo=0.5, fi=0.03)
NOTE["lanzallamas_trinchera_gg"] = ("Ráfagas de un lanzallamas según su autor, que no dice el modelo; no es un lanzallamas de "
                                    "mochila de la Gran Guerra.")

a("motor_biplano_rotativo_gg", 437740, 20.8, 5.8, loop=0.6)
NOTE["motor_biplano_rotativo_gg"] = ("Es un biplano Nieuport con motor rotativo pasando, de una colección antigua de efectos de "
                                     "sonido; según su autor, el motor petardea.")

a("motor_biplano_lineal_gg", 437771, 18.0, 10.0, loop=0.6)
NOTE["motor_biplano_lineal_gg"] = ("No hay grabación CC0 del SPAD ni del Fokker D.VII; se usa el más parecido: el zumbido constante "
                                   "del motor en V de doce cilindros refrigerado por agua de un Stuka (Junkers Jumo), heredero de "
                                   "los motores en línea alemanes de la Gran Guerra, de una colección antigua de efectos de sonido.")

a("motor_tanque_1917_gg", 438122, 8.5, 9.5, loop=0.6)
NOTE["motor_tanque_1917_gg"] = ("No hay grabación CC0 de un carro de la Gran Guerra; se usan carros de la Segunda Guerra Mundial "
                                "al ralentí y avanzando despacio, de una colección antigua de efectos de sonido. No se oye el barro.")

a("silbato_asalto_gg", 324539, 0.2, 2.6, fo=0.3)
a("silbato_asalto_gg__2", 324539, 2.7, 2.9, fo=0.3)
NOTE["silbato_asalto_gg"] = ("Es un silbato militar antiguo como los de la Gran Guerra, según su autor: un toque largo y tres "
                             "toques cortos. No se oye el grito de los soldados.")

a("campana_alarma_gas_gg", 418705, 1.0, 3.6, fo=0.8)
NOTE["campana_alarma_gas_gg"] = ("No hay grabación CC0 de un casquillo de obús golpeado; se usa la campana de alarma de un velero, "
                                 "tocada deprisa.")
