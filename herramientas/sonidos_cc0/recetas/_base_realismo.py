from _comun import *

# Frente Sonoro: claves de realismo del juego base (herramientas/sonidos_realismo.py). Cada una tiene un «respaldo» en el
# catálogo; aquí van sus grabaciones reales CC0 de Freesound. Cuando no existe en CC0 la grabación del objeto exacto,
# se usa la más parecida de verdad y una NOTE lo explica.

# ---------------------------------------------------------------- Balas que pasan
a("bala_crack", 794514, 0.0, 0.7, fo=0.3)
a("bala_crack__2", 855248, 0.0, None, fo=0.03)
a("bala_crack__3", 791469, 0.90, 0.09, fo=0.05)
NOTE["bala_crack"] = ("No hay en CC0 grabaciones limpias del chasquido de una bala supersónica oída desde cerca. El chasquido de "
                      "un látigo es físicamente lo mismo (la punta rompe la barrera del sonido): la primera y la tercera toma "
                      "son latigazos reales (uno en un bosque, con su eco; otro de un látigo de cadena, cortado antes del "
                      "tintineo de los eslabones). La segunda es una bala real que pasa, sacada de un vídeo de un campo de tiro.")
a("bala_silbido", 789222, 0.0, 0.6, fo=0.25)
a("bala_silbido__2", 730351, 1.30, 0.75, fo=0.25)
a("bala_silbido__3", 730351, 5.10, 0.45, fo=0.15)
NOTE["bala_silbido"] = ("La primera toma es el zumbido real de un látigo que pasa junto al micrófono sin restallar, como una bala "
                        "lenta; las otras dos son pasadas de bala ya editadas por su autor (efecto de bala que vuela).")

# ---------------------------------------------------------------- Blindaje
a("rebote_blindaje", 386130, 0.0, None, fo=0.2)
a("rebote_blindaje__2", 329515, 0.30, 2.0, fo=0.8)
NOTE["rebote_blindaje"] = ("No existe en CC0 el rebote de un proyectil en un carro. Son golpes reales sobre acero grueso: un "
                           "martillo sobre una chapa de 6 mm encima de un yunque de 125 kilos, y dos golpes en la puerta "
                           "metálica de un ascensor, que resuena como un casco de acero.")
a("penetracion_blindaje", 530209, 0.0, 0.45, fo=0.12)
a("penetracion_blindaje__2", 530209, 0.92, 0.70, fo=0.3)
a("penetracion_blindaje__3", 726486, 0.0, 1.0, fo=0.4)
NOTE["penetracion_blindaje"] = ("Las dos primeras tomas son piedras y ladrillos de verdad lanzados contra una plancha de acero de "
                                "6 mm, grabados precisamente para imitar el impacto en un carro con esquirlas; la tercera, un "
                                "coche teledirigido que choca contra una barandilla metálica (crujido metálico).")

# ---------------------------------------------------------------- Granadas que rebotan
a("granada_rebota_piedra", 870787, 2.93, 1.05, fo=0.4)
a("granada_rebota_piedra__2", 870787, 8.26, 0.95, fo=0.4)
a("granada_rebota_piedra__3", 426848, 3.72, 1.1, fo=0.4)
NOTE["granada_rebota_piedra"] = ("No hay en CC0 una granada que cae. Son herramientas de acero (una llave inglesa grande y otras "
                                 "piezas macizas de un peso parecido) que caen sobre un suelo de hormigón.")
a("granada_rebota_madera", 388833, 0.0, 0.9, fo=0.3)
a("granada_rebota_madera__2", 213124, 0.45, 0.38, fo=0.15)
NOTE["granada_rebota_madera"] = ("Un martillo con cabeza de acero que cae sobre un suelo de madera, y una barra de hierro que cae "
                                 "sobre un suelo de tablas con serrín y paja.")
a("granada_rebota_metal", 859154, 0.0, 1.8, fo=0.6)
NOTE["granada_rebota_metal"] = ("Trozos macizos de hierro que caen dentro de un contenedor metálico, grabados en una calle de "
                                "Colonia: metal macizo contra chapa, más pesado que una granada.")
a("granada_rebota_tierra", 640204, 0.10, None, fo=0.2)
a("granada_rebota_tierra__2", 815415, 0.30, 1.1, fo=0.4)
NOTE["granada_rebota_tierra"] = ("Un objeto de metal pesado que cae en tierra, y una llave y una corona de sierra que caen en una "
                                 "caja de tierra.")

# ---------------------------------------------------------------- Casquillos según el suelo
a("casquillo_piedra", 210102, 0.0, 1.2, fo=0.4)
a("casquillo_piedra__2", 210102, 2.28, 1.2, fo=0.4)
a("casquillo_piedra__3", 460859, 0.20, 1.0, fo=0.4)
NOTE["casquillo_piedra"] = "Casquillos de latón reales que caen sobre hormigón (uno de ellos, del calibre 30, en un campo de tiro)."
a("casquillo_madera", 205126, 0.42, 1.3, fo=0.4)
a("casquillo_madera__2", 205126, 2.86, 1.2, fo=0.4)
a("casquillo_madera__3", 205126, 7.05, 1.2, fo=0.4)
NOTE["casquillo_madera"] = "Un casquillo real del calibre 30 (carabina M1) que cae sobre una mesa de madera."
a("casquillo_metal", 171322, 0.85, 0.45, fo=0.2)
a("casquillo_metal__2", 171322, 7.00, 0.45, fo=0.2)
a("casquillo_metal__3", 171322, 15.73, 0.6, fo=0.25)
NOTE["casquillo_metal"] = ("Casquillos vacíos de verdad que caen unos sobre otros: el tintineo de latón contra latón se parece "
                           "mucho al de un casquillo sobre chapa.")
a("casquillo_tierra", 711443, 0.0, None, fo=0.15)
NOTE["casquillo_tierra"] = ("No hay en CC0 un casquillo cayendo en tierra. Es un objeto pequeño que cae sobre hierba: un golpe "
                            "sordo con el roce de la hierba.")
a("casquillo_nieve", 182259, 0.55, 0.7, fo=0.3)
a("casquillo_nieve__2", 182259, 0.20, 0.35, fo=0.15)
a("casquillo_barro", 696021, 16.80, 0.45, fo=0.2)
a("casquillo_barro__2", 696021, 8.46, 0.45, fo=0.2)
NOTE["casquillo_barro"] = ("No hay en CC0 un casquillo cayendo en el barro. Son pequeños golpes en arcilla húmeda: el mismo "
                           "«plop» apagado.")

# ---------------------------------------------------------------- Explosiones: lo que viene después
a("cascotes_caen", 567251, 0.0, 3.6, fo=1.0)
a("cascotes_caen__2", 550342, 15.19, 3.8, fo=1.2)
NOTE["cascotes_caen"] = ("La primera es una mezcla, hecha por su autor, de tres grabaciones CC0 de rocas, ladrillos y piedras "
                         "que caen y ruedan; la segunda, piedras que caen al suelo.")
a("cascotes_tejado", 734610, 0.90, 2.6, fo=0.8)
a("cascotes_tejado__2", 734610, 3.80, 2.5, fo=0.8)
NOTE["cascotes_tejado"] = ("No hay en CC0 cascotes cayendo sobre un tejado oídos desde dentro. Son trozos de teja de barro que "
                           "caen sobre otras tejas y vasijas rotas, grabados de cerca.")
a("metralla_pasa", 730351, 6.68, 0.45, fo=0.2)
NOTE["metralla_pasa"] = ("No hay en CC0 metralla real pasando. Es una pasada rápida de proyectil, editada por su autor, del "
                         "mismo archivo que bala_silbido pero otra pasada distinta.")
a("onda_expansiva", 149966, 0.0, 1.6, fo=0.6)
a("onda_expansiva__2", 132861, 0.10, 2.2, fo=0.9)
NOTE["onda_expansiva"] = ("Explosiones reales oídas desde lejos y amortiguadas: casi toda su energía está por debajo de 200 Hz, "
                          "el golpe de presión que se siente en el pecho.")
a("cook_off", 404998, 3.65, 1.65, fo=0.4)
a("cook_off__2", 404998, 14.02, 1.65, fo=0.4)
a("cook_off__3", 140711, 0.0, None, fo=0.2)
NOTE["cook_off"] = ("No hay en CC0 munición estallando dentro de un vehículo. Son petardos reales grabados de cerca: el mismo "
                    "rosario irregular de estallidos y chasquidos.")

# ---------------------------------------------------------------- Vehículos
a("suspension_golpe", 512475, 0.0, 0.9, fo=0.4)
a("suspension_golpe__2", 508279, 0.85, 0.9, fo=0.4)
NOTE["suspension_golpe"] = ("Un golpe metálico grave y sordo, y la carrocería de un camión viejo abandonado que cruje y golpea "
                            "al forzarla.")
a("derrape_grava", 637161, 0.10, None, fo=0.25)
a("derrape_grava__2", 437537, 0.40, 1.6, fo=0.5)
NOTE["derrape_grava"] = "Un coche o una furgoneta que frena derrapando sobre grava, y una bicicleta que frena sobre grava."
a("derrape_barro", 637197, 0.80, 1.6, fo=0.5)
a("derrape_barro__2", 637197, 7.30, 1.6, fo=0.5)
NOTE["derrape_barro"] = "Un camión real que arranca y sale tirando por el barro: ruedas que patinan y barro que salpica."
a("motor_tos", 481707, 0.30, 4.8, loop=0.6)
NOTE["motor_tos"] = "Motor de un coche viejo que petardea y falla sin parar (biblioteca antigua de cine)."

# ---------------------------------------------------------------- Aviones y viento
a("avion_buffeting", 437853, 37.5, 10.0, loop=1.5)
NOTE["avion_buffeting"] = ("No hay en CC0 la entrada en pérdida de un caza. Es el interior de un bombardero B-29 de cuatro "
                           "hélices cuando entra en aire turbulento: el fuselaje retumba y vibra (biblioteca antigua de cine; "
                           "tramo sin voces).")
a("viento_fuselaje", 361487, 2.0, 10.0, loop=1.5)
NOTE["viento_fuselaje"] = ("El viento grabado con el micrófono pegado a la ventanilla de un coche en marcha: el mismo soplido "
                           "aerodinámico del aire que corre sobre una cabina.")
a("viento_rafaga", 80937, 2.0, 8.5, fi=1.0, fo=2.5)

# ---------------------------------------------------------------- Objetos
a("cristal_roto", 141563, 0.15, None, fo=0.3)
a("cristal_roto__2", 221528, 0.30, 1.2, fo=0.4)
NOTE["cristal_roto"] = "La primera es una ventana real que se rompe; la segunda, una lámina de cristal rota de una pedrada."

# ---------------------------------------------------------------- Ambientes (bucles)
a("amb_fauna_dia", 191830, 0.5, 30.0, loop=2.5)
NOTE["amb_fauna_dia"] = "Pájaros en primavera en una reserva natural de Inglaterra."
a("amb_fauna_noche", 522299, 60.0, 30.0, loop=2.5)
NOTE["amb_fauna_noche"] = "Grillos de noche en un jardín en verano, con una tormenta lejana de fondo."
a("amb_cigarras", 272169, 8.0, 30.0, loop=2.5)
NOTE["amb_cigarras"] = ("Cigarras grabadas en Italia (una muy cerca y un coro detrás); no hay en CC0 una grabación limpia de "
                        "las cigarras de Vietnam, pero el zumbido es el mismo.")
a("lluvia_tejado", 333509, 0.3, 22.0, loop=2.0)
NOTE["lluvia_tejado"] = "Lluvia de enero sobre el tejado, grabada desde dentro de la buhardilla."
a("lluvia_follaje", 678435, 13.0, 30.0, loop=2.5)
NOTE["lluvia_follaje"] = "Lluvia suave en un bosque: gotas que caen sobre las hojas."
a("lluvia_metal", 239939, 13.0, 30.0, loop=2.5)
NOTE["lluvia_metal"] = "Lluvia que cae sobre un tejado de chapa."
a("olas_orilla", 531015, 3.0, 32.0, loop=3.0)
a("hojas_copas", 523389, 1.0, 27.0, loop=2.0)
NOTE["hojas_copas"] = "Ramas y hojas de un árbol que se agitan con las rachas, con el rumor de las copas lejanas detrás."

# ---------------------------------------------------------------- Cuerpo y movimiento
a("ropa_roce", 19291, 0.45, 1.5, fo=0.4)
a("ropa_roce__2", 788342, 7.10, 0.8, fo=0.3)
a("ropa_roce__3", 788342, 13.00, 0.9, fo=0.3)
NOTE["ropa_roce"] = ("Roce de una manga y de ropa al andar (jersey, chaqueta vaquera y pantalones): no hay en CC0 el correaje "
                     "de lona de un soldado.")
a("cuerpo_tierra_hierba", 504626, 0.30, 1.2, fo=0.4)
a("cuerpo_tierra_hierba__2", 210867, 0.60, 1.5, fo=0.5)
NOTE["cuerpo_tierra_hierba"] = ("Caídas reales de un cuerpo sobre tierra (una de ellas con un pequeño resbalón); no hay en CC0 "
                                "una caída sobre hierba sin voces.")
a("cuerpo_tierra_nieve", 683789, 10.30, 0.6, fo=0.3)
a("cuerpo_tierra_nieve__2", 683789, 3.40, 0.6, fo=0.3)
NOTE["cuerpo_tierra_nieve"] = "Golpes fuertes y secos sobre nieve."
a("cuerpo_tierra_barro", 816992, 0.0, 1.6, fo=0.5)
a("cuerpo_tierra_barro__2", 813365, 0.45, 1.5, fo=0.5)
NOTE["cuerpo_tierra_barro"] = "Caídas en el barro grabadas con un micrófono de contacto."
a("cuerpo_tierra_piedra", 483236, 1.35, 1.6, fo=0.5)
a("cuerpo_tierra_piedra__2", 461697, 0.10, 1.6, fo=0.6)
NOTE["cuerpo_tierra_piedra"] = ("Un cuerpo que cae sobre grava o arena (biblioteca antigua de cine) y un cuerpo que cae sobre "
                                "escombros que crujen.")

# ---------------------------------------------------------------- Armas: detalles
a("bipode", 465358, 36.0, 1.25, fo=0.3)
a("bipode__2", 491728, 2.68, 0.35, fo=0.15)
NOTE["bipode"] = ("No hay en CC0 el bípode de una ametralladora. Son las patas metálicas de un trípode que se abren, encajan "
                  "y se apoyan en el suelo.")
a("cargador_ultimas", 873154, 2.18, 0.45, fo=0.2)
a("cargador_ultimas__2", 873154, 5.00, 0.45, fo=0.2)
NOTE["cargador_ultimas"] = ("Un cartucho de prácticas que entra y sale de un cargador de pistola de 9 mm como última bala: el "
                            "tintineo del muelle y del elevador.")
a("arma_caliente_siseo", 50620, 0.0, 4.5, fo=1.5)
a("arma_caliente_siseo__2", 436470, 0.05, 3.5, fo=1.2)
NOTE["arma_caliente_siseo"] = ("Metal al rojo vivo metido en agua y una pala caliente enfriada en agua: el siseo y chisporroteo "
                               "del acero muy caliente.")
