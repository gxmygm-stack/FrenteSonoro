from _comun import *
# Guerra de Corea: grabaciones reales CC0 de Freesound (ver CREDITOS.md)

# Corneta y silbatos
a("corneta_china_asalto", 438633, 3.25, 4.9)          # craigsmith: corneta, carga de caballería
a("corneta_china_asalto__2", 868980, 2.95, 5.9)       # Boscoricardo17: corneta militar
NOTE["corneta_china_asalto"] = "Toques de corneta militar reales (carga de caballería y llamada a la acción), no la corneta china; sin los silbatos de los jefes de pelotón."
a("silbato_asalto", 324539, 0.2, 2.0)   # silbato militar antiguo, tipo 1914
a("silbato_asalto__2", 324539, 5.9, 1.5, lufs=-24, hp=300)  # más lejano: más bajo y sin graves
NOTE["silbato_asalto"] = "Silbato militar antiguo de trinchera; la segunda toma es el mismo silbato más bajo para sonar lejano."

# Gritos de asalto
multi("clamor_corea_norte", 479581, [(4.8, 6.0), (10.8, 6.0)])
NOTE["clamor_corea_norte"] = "Soldados chinos gritando en mandarín mientras corren (biblioteca antigua); no es coreano y no lleva silbato."
multi("clamor_corea_sur", 480805, [(0.1, 4.3), (4.5, 5.2)])
NOTE["clamor_corea_sur"] = "Grupo de hombres gritando en un idioma que no es inglés (biblioteca antigua); no es coreano."

# Armas
a("disparo_bazuca_35", 675581, 0.0, 2.4)               # craigsmith: disparo de bazuca
a("disparo_bazuca_35__2", 249298, 0.05, 2.4)           # klangfabrik: lanzacohetes RPG en exterior
NOTE["disparo_bazuca_35"] = "Disparo de bazuca de biblioteca antigua (modelo sin precisar) y, en la segunda toma, un lanzacohetes RPG real; no es la superbazuca M20 de 89 mm."
# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
a("disparo_tipo50", 740896, 2.968, 0.70)
NOTE["disparo_tipo50"] = "Último disparo de una ráfaga real de un FN P90 (subfusil de cadencia rápida, unos 900 disparos por minuto), no del Tipo 50 / PPSh."
a("disparo_zb26", 834247, 1.056, 1.0)
NOTE["disparo_zb26"] = "La única grabación CC0 de una Bren está tomada tan lejos que sus tiros se funden; se usa una ametralladora ligera real grabada de cerca (su autor no dice el modelo): el último disparo de una ráfaga corta; no es el ZB vz. 26."
multi("disparo_sg43", 205901, [(28.534, 1.2), (9.314, 1.2), (6.498, 1.2)])
NOTE["disparo_sg43"] = "Ametralladora real disparando salvas en un rodaje (modelo sin precisar; el último disparo de tres ráfagas), no la Goriunov SG-43."
# 1.4.8 (foro): antes era una ráfaga de 2,4 s de una grabación (Freesound 438508) en la que un hombre habla todo el rato;
# además, el juego hace sonar una toma por disparo, así que la ráfaga se repetía en cada tiro. Ahora, un disparo suelto
# real de un cañón automático de 30 mm, la misma toma que el antiaéreo del juego base.
a("canones_mig15", 162259, 23.52, 1.0)
NOTE["canones_mig15"] = "Disparo suelto de un cañón automático Mk 46 de 30 milímetros (vídeo del Gobierno de Estados Unidos); no son los cañones N-37 y NR-23 del MiG-15 en vuelo."

# Motores
a("motor_f86", 205581, 20.0, 10.0, loop=1.5)
NOTE["motor_f86"] = "Prueba de una turbina de reactor militar moderna (vídeo del Gobierno de EE. UU.), no el J47 del F-86."
a("motor_mig15", 534856, 1.0, 7.5, loop=1.0)
NOTE["motor_mig15"] = "Reactor en banco de pruebas, más grave y áspero; no es la turbina centrífuga VK-1 del MiG-15."
a("rotor_h13", 479511, 14.0, 10.0, loop=1.5)
NOTE["rotor_h13"] = "Helicóptero pequeño de época en estacionario (biblioteca antigua, modelo sin precisar)."
a("motor_m46", 438121, 26.0, 10.0, loop=1.5)
NOTE["motor_m46"] = "Carro M4 Sherman de gasolina pasando despacio (biblioteca antigua), no el M46 Patton."

# Ambiente y pasos
a("viento_chosin", 675709, 10.0, 30.0, loop=3.0)
auto("paso_hielo", 447822, [1, 2, 3, 4], region=(101, 116), maxlen=0.55, floor=-9)
NOTE["paso_hielo"] = "Pasos reales sobre nieve con costra de hielo (aguanieve helada)."
