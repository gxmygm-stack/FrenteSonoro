from _comun import *

# Frente Sonoro 1.4.10: el culatazo (golpe con la culata del arma larga). Grabaciones reales CC0 de Freesound.

a("culata_golpe", 276600, 0.15, 0.38, fo=0.12)
a("culata_golpe__2", 344402, 0.22, 0.50, fo=0.2)
a("culata_golpe__3", 517744, 0.38, 0.45, fo=0.2)
NOTE["culata_golpe"] = ("No hay en CC0 la grabación de un culatazo real. Son golpes secos de verdad contra un cuerpo: una mano "
                        "enguantada que golpea un casco con su correaje en una partida de airsoft, un cuerpo que choca contra "
                        "una pared y un puñetazo contra la palma de la mano.")
a("culata_aire", 352719, 0.0, None, fo=0.15)
a("culata_aire__2", 719637, 0.0, None, fo=0.15)
a("culata_aire__3", 719636, 0.0, None, fo=0.15)
NOTE["culata_aire"] = ("El barrido de un arma larga en el aire: un palo largo y fino y una caña de bambú movidos deprisa, "
                       "grabados de verdad.")
