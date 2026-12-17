from _comun import *

# Frente Sonoro 1.4.11: el helicóptero de dos rotores de los marines (CH-46 Sea Knight). Grabación real CC0 de Freesound.

a("motor_helicoptero_tandem", 84472, 4.4, 4.0, loop=1.2, hp=45)
NOTE["motor_helicoptero_tandem"] = ("No hay en CC0 grabaciones del CH-46. Es un CH-47 Chinook de la RAF, el otro gran helicóptero de dos "
                                    "rotores en tándem, grabado de noche en Hankley Common (Surrey) mientras pasa: se oye el golpeteo de "
                                    "los rotores y las turbinas. Se ha tomado el tramo más estable y cerrado en bucle.")

# La moto BMW R75 con sidecar (foro, Def-Leppard). Motor bóxer BMW de dos cilindros al ralentí y acelerando.
a("motor_moto", 463842, 3.0, 8.0, loop=1.2, hp=40)
NOTE["motor_moto"] = ("No hay en CC0 grabaciones de una BMW R75 de 1941. Es una BMW R 1200 GS: el mismo tipo de motor, un bóxer de dos "
                      "cilindros opuestos de BMW, que es lo que da a la R75 su traqueteo característico. Tramo estable, cerrado en bucle.")

# La Browning M1919 (foro: tyrion-lannister, Jonathan_Morgenstern y miguelo). Las tomas de antes (craigsmith, colección
# «R12») llevaban una voz que decía «eh».
a("disparo_browning", 854641, 0.0, 0.79)
a("disparo_browning__2", 834247, 1.04, 0.34)
NOTE["disparo_browning"] = ("No hay grabación CC0 de la Browning M1919. La primera es una M240 del ejército de Estados Unidos (dominio "
                            "público) y la segunda, una ametralladora ligera grabada en un campo de tiro: ametralladoras de cinta del 7,62, "
                            "las más parecidas que hay con licencia libre.")

# El equipo de un caído en el suelo (GitHub, issue 19): una bolsa de lona con hebillas de metal movida sobre tierra seca.
a("equipo_caido", 380701, 0.08, 0.60)
a("equipo_caido__2", 380701, 0.82, 0.55)
NOTE["equipo_caido"] = ("Una bolsa de lona con hebillas de metal movida sobre tierra seca: el roce de la lona y el tintineo de las "
                        "hebillas, como el correaje y el equipo de un soldado caído.")

# La caja de herramientas de la reparación realista (foro, tyrion-lannister): una caja que se abre, con sus herramientas.
a("caja_herramientas", 277311, 0.0, 0.70)
NOTE["caja_herramientas"] = "Una caja de herramientas que se abre: los cierres, la tapa y las herramientas que se mueven dentro."

# Un soldado se rinde (foro, tyrion-lannister): el fusil que cae al suelo, la primera de tres caídas.
a("rendicion", 675009, 0.03, 0.80)
NOTE["rendicion"] = ("Un fusil (una réplica de AK de airsoft, de metal y polímero) que cae al suelo: el golpe y el rebote, como el "
                     "fusil que tira el soldado que se rinde.")

# Submarinos (foro, tyrion-lannister).
a("torpedo", 131302, 0.30, 1.10)
NOTE["torpedo"] = ("No hay grabaciones CC0 del lanzamiento de un torpedo. Es el escape de aire comprimido de una línea neumática: "
                   "el golpe de aire con el que el tubo lanza el torpedo.")
a("sonar", 539957, 0.10, 1.40)
NOTE["sonar"] = ("No hay grabaciones libres del sonar de un barco de guerra. El impulso del sonar es un tono electrónico; esta es una "
                 "recreación de su sonido con una onda senoidal y reverberación.")
a("inmersion", 539823, 1.00, 2.20)
NOTE["inmersion"] = "Burbujas de agua: el aire que escapa de los tanques de lastre cuando el submarino se sumerge."
a("explosion_submarina", 124544, 0.0, 3.20)
NOTE["explosion_submarina"] = "Una explosión bajo el agua, sorda y con eco: la carga de profundidad que estalla."
