from _comun import *

# Frente Sonoro 1.4.0: claves nuevas del juego base (Mando y logística, Aprender, Red y comunidad).
# Las que llevan una segunda grabación mezclada se terminan con componer_140.py (después de build.py y docs.py).

# ============================ Mando y logística
a("artilleria_salida", 634629, 1.90, 3.0, fo=1.0)
NOTE["artilleria_salida"] = ("Salva real de un cañón divisional soviético ZiS-3 (de la Segunda Guerra Mundial) grabada a 1,2 "
                             "kilómetros: es un disparo de saludo, no de combate, pero la pieza y la distancia son las que tocan.")

a("humo_bote", 675768, 0.0, 3.0, fo=0.8)
NOTE["humo_bote"] = ("No hay grabación CC0 de un bote de humo militar; se usa un artefacto incendiario que se enciende y sisea "
                     "(colección antigua de efectos de cine), que suena muy parecido: chasquido de encendido y siseo continuo.")

a("avion_reconocimiento", 392481, 2.0, 6.0, fi=0.6, fo=1.5)
NOTE["avion_reconocimiento"] = ("Avión de hélice real que pasa alto y lejos; no es un avión de reconocimiento concreto de la época.")

a("foto_reconocimiento", 368177, 0.40, 0.56, fo=0.15)
NOTE["foto_reconocimiento"] = ("Obturador real de una cámara Kodak Brownie de cajón (modelo II, la cámara popular de los años "
                               "treinta y cuarenta), seguido del roce de un papel.")

a("suministros_caida", 456977, 1.15, 1.25, fo=0.4)
NOTE["suministros_caida"] = ("Una caja de madera real que cae al suelo, precedida por el chasquido de un paracaídas al abrirse "
                             "(colección antigua de efectos de cine).")

a("refuerzos_camiones", 487153, 4.5, 4.0, fi=0.3, fo=1.0)
NOTE["refuerzos_camiones"] = ("Un camión grande y antiguo que llega y frena (colección antigua de efectos de cine); es un solo "
                              "camión, no un convoy.")

a("radio_corte", 154654, 1.95, 1.0, fo=0.3)
NOTE["radio_corte"] = "Estática real de un walkie-talkie: un golpe de ruido y la señal que se pierde."

a("radio_estatica", 257880, 2.0, 1.5, fi=0.05, fo=0.4)
NOTE["radio_estatica"] = "Estática real de un receptor de onda corta."

a("reunion_colocar", 584442, 0.35, 0.65, fo=0.2)
NOTE["reunion_colocar"] = ("Una mochila real que cae al suelo, seguida de dos golpes reales de clavar una estaca de madera.")

a("reunion_perdida", 701326, 0.0, None, fo=0.1)
NOTE["reunion_perdida"] = ("Tono real de fin de transmisión de un walkie-talkie Cobra (dos pitidos): un aviso de radio corto.")

a("pala_cavar", 353907, 4.85, 1.5, fo=0.4)
NOTE["pala_cavar"] = "Pala real que se clava en tierra con hierba; no se oye el saco."

a("martillo_estacas", 204946, 1.25, 1.5, fo=0.4)
NOTE["martillo_estacas"] = ("Martillo real que clava un clavo en una tabla (tres golpes); no hay grabación CC0 de estacas de "
                            "alambrada, y suena parecido.")

a("obra_progreso", 693357, 0.0, 0.30, fo=0.12)
NOTE["obra_progreso"] = ("Una nota real de un glockenspiel de juguete antiguo (sol); el juego la sube de tono a medida que "
                         "avanza la obra.")

a("obra_terminada", 125531, 0.55, 1.2, fo=0.6)
NOTE["obra_terminada"] = "Un golpe real y seco de martillo de metal sobre madera, al aire libre: el último golpe de la obra."

a("estructura_derrumbe", 675899, 2.8, 3.0, fo=0.8)
NOTE["estructura_derrumbe"] = ("Un muro que se derrumba (colección antigua de efectos de cine: un muro que cae tras un incendio).")

a("suministro_descarga", 481890, 4.5, 1.5, fo=0.4)
NOTE["suministro_descarga"] = ("Cajas de madera reales que se dejan caer y se mueven (colección antigua de efectos de cine); "
                               "dentro de una sala, no junto a un camión.")

a("bengala_disparo", 675636, 3.40, 1.5, fo=0.5)

a("bengala_arde", 348767, 0.25, 5.95, fo=1.0)
NOTE["bengala_arde"] = ("Bengala de carretera real ardiendo (se enciende y chisporrotea); una bengala de señales militar arde "
                        "de la misma manera, aunque aquí se oye de cerca y no en el cielo.")

a("detector_encender", 414366, 0.10, 0.60, fo=0.15)
NOTE["detector_encender"] = ("Un detector de metales moderno real al encenderse; los detectores de minas de la época (el SCR-625) "
                             "daban un pitido parecido en los auriculares.")

a("detector_pitido", 414366, 3.00, 0.28, fo=0.05)
NOTE["detector_pitido"] = ("Un pitido real de un detector de metales moderno; el juego lo sube de tono cuanto más cerca está "
                           "la mina.")

a("secreto", 447931, 0.0, None, fo=0.2)
NOTE["secreto"] = "Un mapa real que se despliega, seguido de una nota suave de una caja de música de manivela."

a("refuerzo_tren", 574922, 11.0, 8.0, fi=1.0, fo=1.5)
NOTE["refuerzo_tren"] = ("Una locomotora de vapor real que se acerca tocando el silbato y la campana; no es un tren blindado, "
                         "pero el traqueteo, el vapor y el silbato son los de la época.")

a("refuerzo_acorazado", 438511, 1.6, 6.0, fo=1.5)
NOTE["refuerzo_acorazado"] = ("No hay grabación CC0 de la andanada de un acorazado; se usan disparos reales de cañones grandes "
                              "con su eco largo (colección antigua de efectos de cine).")

a("refuerzo_bombarderos", 437892, 4.0, 8.0, fi=1.0, fo=1.5)
NOTE["refuerzo_bombarderos"] = ("Formación real de bombarderos de cuatro motores de hélice (colección antigua de efectos de "
                                "cine).")

a("refuerzo_b52", 203260, 7.6, 8.0, fi=0.05, fo=1.5)
NOTE["refuerzo_b52"] = ("No hay grabación CC0 de un B-52; se juntan dos grabaciones reales: el retumbo de un bombardeo lejano "
                        "oído desde un refugio (una lluvia de explosiones, como una alfombra de bombas) y el rugido de un "
                        "reactor que pasa a gran altura.")

a("refuerzo_artilleria", 486027, 2.6, 5.0, fo=1.5)
NOTE["refuerzo_artilleria"] = ("Artillería real disparando a lo lejos (colección antigua de efectos de cine); no se distingue "
                               "si son cañones o lanzacohetes.")

# ============================ Aprender: campo de tiro y retos
a("campo_blanco", 784156, 0.0, None, fo=0.2)
NOTE["campo_blanco"] = ("Una placa de acero gruesa golpeada con un martillo pequeño: suena como una bala que da en un blanco "
                        "metálico lejano.")

a("campo_acierto", 365569, 0.0, None, fo=0.3)
NOTE["campo_acierto"] = "Una placa de metal real que recibe un golpe y cae al suelo."

a("campo_fallo", 319222, 0.25, 0.55, fo=0.15)
NOTE["campo_fallo"] = ("Una piedra lanzada contra la tierra, grabada a propósito para imitar una bala que da en el suelo.")

a("reto_correcto", 685111, 0.78, 0.9, fo=0.5)
NOTE["reto_correcto"] = "Un timbre de mostrador real (el de «llame para ser atendido»): respuesta correcta."

a("reto_incorrecto", 455746, 1.0, 0.6, fi=0.01, fo=0.08)
NOTE["reto_incorrecto"] = "El zumbador real del portero automático de un edificio: respuesta equivocada."

a("medalla", 689967, 0.75, 1.4, fo=0.5)
NOTE["medalla"] = "Una medalla de metal real que cae y tintinea."

# ============================ Red y comunidad
a("voz_hablar", 346323, 0.0, None, fo=0.05)
NOTE["voz_hablar"] = "El clic real del botón de hablar de una radio portátil Motorola."

a("voz_soltar", 760245, 0.0, None, fo=0.1)
NOTE["voz_soltar"] = "El chasquido real de un walkie-talkie al soltar el botón de hablar."

a("votacion_abierta", 618138, 1.10, 0.7, fo=0.4)
NOTE["votacion_abierta"] = "Un mazo de madera real sobre una mesa, como el de una asamblea que abre la votación."

a("oleada_llega", 438204, 12.45, 2.5, fo=0.6)
NOTE["oleada_llega"] = ("La alarma real de zafarrancho de combate de un submarino (colección antigua de efectos de cine): "
                        "ráfagas de tono repetidas.")

a("aviso_admin", 238428, 0.0, 1.6, fo=0.5)
NOTE["aviso_admin"] = "Las campanillas reales de megafonía de una tienda, las que suenan antes de un aviso."
