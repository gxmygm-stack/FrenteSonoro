from _comun import *
# Comandos: grabaciones reales CC0 de Freesound

a("disparo_de_lisle", 693855, 0.0, None, fo=0.05)
a("disparo_de_lisle__2", 627087, 0.0, 1.2, fo=0.5)
a("disparo_de_lisle__3", 828790, 0.72, 0.6, fo=0.25)
NOTE["disparo_de_lisle"] = ("No hay grabación CC0 de la carabina De Lisle; se usan pistolas con silenciador de verdad: "
                            "las dos primeras tomas son del mismo calibre .45 ACP (una FN FNX-45 con silenciador SilencerCo "
                            "Osprey y una Colt 1911 con silenciador) y la tercera, una SIG Sauer P226 de 9 milímetros con silenciador.")

# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
multi("disparo_vickers_k", 205901, [(28.534, 0.80), (9.314, 0.80), (6.498, 0.80)])
NOTE["disparo_vickers_k"] = ("No hay grabación CC0 de la Vickers K; se usa el último disparo de tres ráfagas de una ametralladora rápida "
                             "de verdad disparando cartuchos de fogueo en un rodaje (se oyen de fondo los ventiladores del plató).")

auto("disparo_suomi", 201672, [1], peaks=True, floor=-6, maxlen=0.5, mingap2=0.15, fo=0.25)
auto("disparo_suomi", 201671, [2], peaks=True, floor=-6, maxlen=0.5, mingap2=0.15, fo=0.25)
a("disparo_suomi__3", 148839, 3.42, 0.4, fo=0.15)
NOTE["disparo_suomi"] = ("No hay grabación CC0 del Suomi; se usan los más parecidos, del mismo calibre 9 milímetros: el último "
                         "disparo de dos ráfagas de un subfusil MP5 de verdad disparando fogueo en una calle para una película, "
                         "y el disparo de una pistola de 9 milímetros grabado al aire libre.")

a("disparo_krag", 410552, 0.45, 2.2, fo=0.8)
a("disparo_krag__2", 675672, 2.03, 1.9, fo=0.6)
a("disparo_krag__3", 452154, 3.27, 1.6, fo=0.5)
NOTE["disparo_krag"] = ("No hay grabación CC0 del Krag-Jørgensen. La primera toma es un fusil del mismo cartucho, el 6,5×55; "
                        "la segunda, un disparo de fusil pequeño y agudo de una colección antigua de efectos de sonido; la "
                        "tercera, un fusil de caza Sako 85 (su autor dice que le quitó ruido y suena algo metálico).")

a("motor_jeep_sas", 234902, 15.0, 6.0, loop=0.6)
NOTE["motor_jeep_sas"] = ("No hay grabación CC0 de un Willys MB; se usa un Jeep CJ-5 de 1965, heredero directo del Willys "
                          "con un cuatro cilindros parecido, arrancando y alejándose. No se oyen los bidones.")

a("canoa_remos", 702386, 0.2, 7.6, loop=1.0)
NOTE["canoa_remos"] = "Es un kayak o canoa de verdad con las palas entrando en el agua; no es una canoa plegable de lona."

a("esquis_deslizar", 588618, 0.1, 5.4, loop=0.6)
NOTE["esquis_deslizar"] = "Esquí de fondo de verdad grabado en Finlandia."

a("lapiz_detonador", 445240, 0.0, None, fo=0.1)
a("lapiz_detonador__2", 131323, 0.0, 1.2, fo=0.3)
NOTE["lapiz_detonador"] = ("No hay grabación CC0 de un lápiz detonador; se usa lo más parecido al tubo que se aplasta con la "
                           "mano: una lata de aluminio estrujada en el puño (dos grabaciones). No se oyen la ampolla ni la tira.")

a("explosion_lewes", 855898, 0.0, None, fo=0.2)
a("explosion_lewes__2", 843101, 46.1, 3.8, fo=1.0)
NOTE["explosion_lewes"] = ("No hay grabación CC0 de una bomba Lewes. La primera toma es la explosión de una carga de "
                           "desactivación de explosivos de la Marina de Estados Unidos, con llamarada; la segunda, un neumático "
                           "que revienta en un coche que arde, con el fuego crepitando alrededor.")

a("cortar_alambrada", 383449, 1.3, 1.3, fo=0.4)
a("cortar_alambrada__2", 516591, 0.05, None, fo=0.2)
NOTE["cortar_alambrada"] = ("No hay grabación CC0 de una cizalla cortando alambre de espino; se usan un alambre de cobre "
                            "cortado con alicates y una cizalla grande cortando un perno, que queda vibrando.")

auto("nieve_helada_crujido", 559459, [1, 2, 3, 4], floor=-10, maxlen=0.6, mingap2=0.3, region=(0.0, 30.0), fo=0.15)
NOTE["nieve_helada_crujido"] = "Pasos de verdad sobre nieve dura y crujiente."

a("perro_guardian", 204773, 2.5, 2.0, fo=0.4)
a("perro_guardian__2", 431354, 2.3, 1.4, fo=0.3)
a("perro_guardian__3", 204773, 19.25, 1.6, fo=0.4)
NOTE["perro_guardian"] = ("Perros de verdad: un perro del tamaño de un pastor alemán que gruñe y ladra junto a una valla, y un "
                          "pastor alemán ladrando.")

a("generador_fabrica", 62592, 0.5, 22.0, loop=2.0)
NOTE["generador_fabrica"] = ("Es la sala de máquinas de una universidad estadounidense, no una central eléctrica de la época: "
                             "el zumbido de las máquinas y los ventiladores.")
