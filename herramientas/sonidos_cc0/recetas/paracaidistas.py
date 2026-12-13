from _comun import *

# Motores y vuelo (bucles)
a("motor_c47", 437835, 60.0, 10.0, loop=1.5)
NOTE["motor_c47"] = "Grabación real de un C-47 bimotor, tomada desde la cabina de mando (no desde la bodega de los paracaidistas)."
a("motor_ju52", 437863, 5.0, 10.0, loop=1.5)
NOTE["motor_ju52"] = "No hay grabación CC0 de un Ju 52 trimotor: es un avión de hélice antiguo de cuatro motores en crucero (motores de pistón desacompasados), lo más parecido encontrado."
a("planeador_viento", 437745, 5.0, 12.0, loop=1.5)
a("planeador_picado", 675715, 2.0, 12.0, loop=1.5)
NOTE["planeador_picado"] = "Viento fuerte y silbante de archivo (no grabado dentro de un planeador): representa el silbido del aire en las aristas durante el picado."
a("puerta_viento", 811077, 0.5, 8.0, loop=1.0)
NOTE["puerta_viento"] = "Interior de una avioneta de paracaidismo moderna justo antes del salto (viento en la puerta y motor detrás), no un C-47."

# Efectos
a("luz_verde_salto", 479992, 0.4, 2.8)
NOTE["luz_verde_salto"] = "Zumbador eléctrico antiguo de timbre de puerta en lugar del timbre de cabina; sin el grito «¡fuera!» del jefe de salto (no hay grito CC0 sin palabras inglesas)."
a("grillo_101", 231559, 3.25, 3.3)
NOTE["grillo_101"] = "Clicker metálico de adiestramiento de perros, el mismo mecanismo de lengüeta que el «cricket» de latón: un clic-clac y luego dos de respuesta."
a("planeador_aterrizaje", 487142, 0.0, None)
NOTE["planeador_aterrizaje"] = "Derrumbe de una estructura de madera (madera que se astilla y golpe final); no es un planeador real y no tiene el roce de los patines."
a("remos_bote", 438846, 3.0, 12.0, loop=1.5)
NOTE["remos_bote"] = "Bote de remos de madera (remos, crujidos y golpes en la borda); al fondo se oyen voces lejanas de hombres, ininteligibles."
a("paracaidas_abrir", 438636, 4.6, 1.3)

# Armas
a("disparo_fg42", 802675, 0.0, 2.0)
a("disparo_fg42__2", 385785, 0.0, 2.4)
a("disparo_fg42__3", 450854, 0.0, 2.0)
NOTE["disparo_fg42"] = "No hay grabación CC0 del FG 42. Toma 1: Mauser 98k (mismo cartucho 7,92 × 57); toma 2: M1 Garand (.30-06); toma 3: Lee-Enfield (.303). Fusiles reales de potencia completa."
# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
a("disparo_mg34", 675593, 4.216, 1.2)
NOTE["disparo_mg34"] = "Último disparo de una ráfaga (en las demás los tiros se funden) de una ametralladora ligera de época grabada en sonido óptico (modelo no identificado); no es una MG 34 confirmada."
multi("explosion_gammon", 483294, [(3.0, 3.8), (9.6, 3.8)])
NOTE["explosion_gammon"] = "Explosiones grandes y secas de un archivo de efectos antiguo; no es una granada Gammon concreta."

# Gritos
multi("clamor_paras_uk", 480809, [(2.8, 5.5), (8.5, 5.5)])
NOTE["clamor_paras_uk"] = "Grupo de hombres que grita al avanzar contra el enemigo, sin palabras reconocibles; no incluye el grito «Waho Mohammed» (no existe en CC0)."
multi("clamor_paras_eeuu", 764158, [(0.4, 5.0), (5.4, 5.3)])
NOTE["clamor_paras_eeuu"] = "Grupo que grita «Charge!» al lanzarse al ataque (grabación de doblaje de multitudes, voces estadounidenses)."
