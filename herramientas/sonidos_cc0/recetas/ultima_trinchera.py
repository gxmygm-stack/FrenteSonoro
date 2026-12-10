from _comun import *

a("campana_oleada", 563016, 0.0, 6.0, fo=2.0)
NOTE["campana_oleada"] = "Es una campana de barco de bronce tocada tres veces."

a("cuenta_atras", 696048, 0.98, None, fo=0.05)
NOTE["cuenta_atras"] = ("Son pitidos de señal horaria (los que suenan antes de las noticias en la radio): cuatro cortos, uno "
                        "por segundo, y uno más largo al final; el último es más largo pero no más agudo. El autor los hizo "
                        "editando otro sonido de tonos de Freesound.")

a("sirena_fin_oleada", 239498, 2.8, 11.0, fo=4.0)
NOTE["sirena_fin_oleada"] = ("Es una sirena de manivela de verdad, de las que usan los bomberos rurales: sube, aguanta y se "
                             "apaga.")

a("caja_municion_paracaidas", 456977, 1.15, 2.6, fo=0.8)
NOTE["caja_municion_paracaidas"] = ("No hay grabación CC0 de una caja lanzada en paracaídas; se usa la más parecida: una caja de "
                                    "madera de verdad que cae y golpea contra el asfalto. No se oyen la seda del paracaídas "
                                    "ni las cintas de balas.")

a("silbato_oleada", 451464, 0.7, None, fo=0.3)
a("silbato_oleada__2", 568995, 3.55, 1.4, fo=0.25)
NOTE["silbato_oleada"] = ("No hay grabación CC0 de un silbato militar; se usan silbatos metálicos de verdad: el de un policía de "
                          "tráfico en la India, con dos pitadas y eco (primera toma), y un silbato de árbitro soplado fuerte "
                          "en una pitada larga (segunda toma).")

a("bengala_iluminacion", 675636, 3.35, 1.6, fo=0.6)
NOTE["bengala_iluminacion"] = ("Es una pistola de bengalas que dispara, de una colección antigua de efectos de sonido. Solo se "
                               "oye el disparo hueco y su eco; no se oyen el silbido al subir ni el siseo de la bengala.")

a("latas_alambre", 562407, 0.3, 2.6, fo=0.8)
a("latas_alambre__2", 562407, 1.0, 2.0, fo=0.7)
NOTE["latas_alambre"] = ("Son latas de verdad atadas en una cuerda que se sacuden. Las dos tomas salen de la misma grabación "
                         "(la segunda empieza en el golpe más fuerte).")

multi("sacos_terreros", 481107, [(6.35, 0.75), (12.1, 0.95)], fo=0.3)
NOTE["sacos_terreros"] = ("Son sacos terreros de verdad que se dejan caer desde lo alto sobre un suelo de madera, de una "
                          "colección antigua de efectos de sonido.")
