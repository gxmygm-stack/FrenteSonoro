from _comun import *

# Revisión del pack real del juego base: grupo vehiculos_ambientes_partida.

# ============================ Sirena del Stuka (no tenía grabación)
a("sirena_stuka", 479899, 4.6, 5.6, loop=1.2)
NOTE["sirena_stuka"] = ("No hay grabación CC0 real de la sirena del Stuka (la «trompeta de Jericó»); se usa la más parecida: "
                        "una sirena mecánica antigua de verdad, movida por un rotor como la del Stuka, grabada en estudio "
                        "mientras coge vueltas y su aullido sube (de una colección antigua de efectos de sonido).")

# ============================ Aviones
a("motor_bombardero", 437892, 6.0, 8.0, loop=1.0)
NOTE["motor_bombardero"] = ("Es una formación de bombarderos de hélice de la Segunda Guerra Mundial en vuelo: un zumbido "
                            "grave y constante de muchos motores, de una colección antigua de efectos de sonido.")

a("motor_caza_radial", 437778, 2.5, 9.0, loop=1.0)
NOTE["motor_caza_radial"] = ("No hay grabación CC0 del Corsair ni del Zero; se usa el motor radial de un Grumman TBF Avenger, "
                             "un avión embarcado de la misma guerra con un motor radial del mismo tipo, en vuelo constante "
                             "(de una colección antigua de efectos de sonido).")

# ============================ Ambientes
a("amb_batalla_lejana", 675142, 3.0, 36.0, loop=3.0)
NOTE["amb_batalla_lejana"] = ("Es el fondo continuo de una batalla de carros de combate (cañonazos, explosiones y disparos "
                              "mezclados, sin voces), de una colección antigua de efectos de sonido; sustituye a una grabación "
                              "de fuego real demasiado cercano y saturado.")

# ============================ Cohetes de aviación (faltaba la tercera toma)
a("cohetes_aire", 699823, 0.0, None, fo=0.15)
a("cohetes_aire__2", 479516, 1.60, 3.5, fo=0.8)
a("cohetes_aire__3", 675749, 0.0, None, fo=0.3)
NOTE["cohetes_aire"] = ("Primera toma: el lanzacohetes Hydra 70 de un helicóptero. Segunda: un cohete que pasa silbando. "
                        "Tercera: la salida de un cohete pequeño. Las dos últimas son de una colección antigua de efectos de sonido.")

# ============================ Carros de combate
a("motor_tanque", 438122, 21.0, 8.0, loop=1.0)
NOTE["motor_tanque"] = ("Son carros de combate de época oídos de cerca, con el ruido del motor y el traqueteo de las "
                        "cadenas, de una colección antigua de efectos de sonido.")
