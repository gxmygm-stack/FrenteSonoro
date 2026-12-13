from _comun import *

# Frente Sonoro: claves del juego base para el ejército chino (herramientas/datos_china.py). Las tres son opcionales.

# ---------------------------------------------------------------- Gritos de carga chinos
a("clamor_china", 479580, 12.3, 4.5, fi=0.1, fo=0.6)
a("clamor_china__2", 479580, 17.0, 4.5, fi=0.1, fo=0.6)
NOTE["clamor_china"] = ("Soldados chinos que gritan en combate en mandarín mientras corren hacia el micrófono, en campo abierto "
                        "(biblioteca antigua de cine). No son exactamente «¡Sha!» ni «¡Chong a!»: entre los gritos se oye "
                        "«¡más deprisa!».")

# ---------------------------------------------------------------- Corneta de carga
a("corneta_carga_china", 438633, 9.0, 5.6, fo=0.8)
a("corneta_carga_china__2", 410877, 1.0, 4.5, fo=0.8)
NOTE["corneta_carga_china"] = ("No hay en CC0 una corneta del ejército chino. La primera toma es el toque de carga de caballería "
                               "de una corneta militar (la segunda vez que suena en la grabación; el mod de la guerra de Corea "
                               "usa la primera); la segunda, un corneta de una banda militar de Veracruz (México) ensayando. "
                               "Están grabadas de cerca: la lejanía la pone el juego al situarlas.")

# ---------------------------------------------------------------- Multitud al otro lado del río
a("multitud_orilla", 102108, 8.0, 6.5, fi=0.4, fo=1.5)
NOTE["multitud_orilla"] = ("Grabación de campo de una multitud que aplaude y vitorea a lo lejos; no está junto a un río, pero "
                           "se oye igual de distante.")
