from _comun import *

# Armas
# 1.4.8 (foro): un solo disparo por toma, con su cola; el juego pone la cadencia del arma (antes, tramos de ráfaga).
a("disparo_blyskawica_res", 201672, 1.652, 0.64)
NOTE["disparo_blyskawica_res"] = "No hay grabación CC0 del Błyskawica; se usa el último disparo de una ráfaga real de MP5 (9 mm, con fogueo, en la calle)."
a("disparo_escopeta_caza_res", 410551, 0.5, 2.4)
a("disparo_escopeta_caza_res__2", 427595, 0.0, 1.7)
NOTE["disparo_escopeta_caza_res"] = "Escopetas reales del calibre 20 (en el bosque y al aire libre); no se sabe si son de dos cañones."
a("disparo_krag_res", 410552, 0.45, 2.5)
multi("disparo_krag_res", 675672, [(0.0, 2.0), (2.03, 2.0)], first=2)
NOTE["disparo_krag_res"] = "Toma 1: fusil real del 6,5 × 55 en el bosque (el cartucho del Krag noruego). Tomas 2 y 3: disparos de fusil ligero de un archivo de época, arma no identificada."
a("disparo_zb26_res", 834247, 1.056, 1.0)
NOTE["disparo_zb26_res"] = "La única grabación CC0 de una Bren está tomada tan lejos que sus tiros se funden; se usa una ametralladora ligera real grabada de cerca (su autor no dice el modelo): el último disparo de una ráfaga corta; no es el ZB 26."

# Radio
a("radio_clandestina_res", 343740, 0.8, 4.5)
NOTE["radio_clandestina_res"] = "Transmisión real de Morse manual captada en onda corta (4606,2 kHz, Polonia, años 2010), con su estática."
a("mensaje_bbc_res", 161693, 20.0, 6.0)
NOTE["mensaje_bbc_res"] = "Sin las cuatro notas de timbal: no hay grabación CC0 de esa señal ni de un timbal tocando ese ritmo. Es una estación de números captada en onda corta: estática y una voz lejana leyendo mensajes (en ruso, ininteligible)."

# Vehículos (bucles)
a("motor_bicicleta_res", 719482, 1.0, 12.0, loop=1.5)
NOTE["motor_bicicleta_res"] = "Bicicleta moderna real pedaleando y rodando (cadena, rueda libre y neumáticos), no una de los años cuarenta."
a("motor_traction_avant_res", 481719, 0.3, 10.0, loop=1.5)
NOTE["motor_traction_avant_res"] = "Motor de un coche antiguo de archivo («clattering old engine»), modelo no identificado; no es un Citroën Traction Avant confirmado."
a("motor_moto_sidecar_res", 632219, 5.0, 10.0, loop=1.5)
NOTE["motor_moto_sidecar_res"] = "Moto BMW moderna al ralentí en un garaje (bóxer de dos cilindros), sin sidecar; no es una R 75."
a("tren_mercancias_res", 675312, 0.5, 10.5, loop=1.5)
NOTE["tren_mercancias_res"] = "Tren de vapor de época en marcha rápida y constante; no se sabe si es de mercancías."

# Explosiones y fuego
a("explosion_via_ferrea_res", 438522, 3.0, 4.0)
a("explosion_via_ferrea_res__2", 674910, 12.4, 3.6)
NOTE["explosion_via_ferrea_res"] = "Explosiones reales de archivo con cascotes metálicos y escombros; no es la voladura de una vía."
# 1.4.8 (foro): la antigua toma 1 (Freesound 622890, «Molotovin_koktaili») era una persona diciendo «cóctel molotov»
# en finlandés, no un estallido. Queda solo la grabación de archivo de los molotovs contra las ventanas.
a("molotov_estallido_res", 483288, 3.8, 3.0)
NOTE["molotov_estallido_res"] = "Fragmento de molotovs lanzados contra ventanas que estallan, de un archivo de época."

# Gente y animales
a("campanas_rebato_res", 554653, 2.0, 6.0)
a("campanas_rebato_res__2", 323784, 40.0, 6.0)
NOTE["campanas_rebato_res"] = "Campanas de iglesia reales repicando sin orden (no un toque de rebato tradicional) y sin los gritos de los maquisards."
multi("perros_patrulla_res", 431354, [(1.2, 2.8), (16.6, 3.4)])
NOTE["perros_patrulla_res"] = "Ladridos reales de un pastor alemán, sin voces de mando."
multi("clamor_guerrilla_res", 563011, [(0.3, 6.0), (11.0, 7.3)])
NOTE["clamor_guerrilla_res"] = "Grupo que grita al cargar en una batalla (grabación de gritos de multitud), sin palabras reconocibles."
