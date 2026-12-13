from _comun import *

# Frente Sonoro: claves del juego base para los ejércitos polacos (herramientas/datos_polonia.py). Las tres son
# opcionales: sin grabación no suenan. Los cortes de los gritos no repiten ninguno de los que ya usan otros clamor_*.

# ---------------------------------------------------------------- Gritos de carga polacos
a("clamor_polonia", 438414, 25.8, 4.5, fi=0.1, fo=0.6)
a("clamor_polonia__2", 438414, 15.6, 4.4, fi=0.1, fo=0.6)
NOTE["clamor_polonia"] = ("No existe en CC0 ninguna grabación de soldados polacos gritando «¡Hurra!» o «¡Naprzód!». Es un grupo "
                          "grande de hombres gritando enfurecidos (biblioteca antigua de cine), sin palabras reconocibles; no es "
                          "polaco. Son tramos de la grabación distintos de los que usan los gritos italianos y survietnamitas.")

# ---------------------------------------------------------------- Wojtek, el oso soldado
a("oso_wojtek", 763026, 1.15, 1.6, fi=0.05, fo=0.4)
a("oso_wojtek__2", 763026, 3.9, None, fi=0.05, fo=0.5)
NOTE["oso_wojtek"] = ("Grabación de campo real de un oso negro enfadado en una montaña de Canadá (el autor la hizo con la "
                      "grabadora en el bolsillo); Wojtek era un oso pardo sirio. Se han cogido los gruñidos y resoplidos, no "
                      "el rugido más fuerte: los osos no rugen como en el cine.")

# ---------------------------------------------------------------- Aeródromo de la RAF
a("campana_alarma", 678345, 0.0, 4.5, fo=0.6)
NOTE["campana_alarma"] = ("Una campana eléctrica real de alarma de incendios que suena sin parar y se apaga; en los aeródromos "
                          "de la RAF de 1940 una campana parecida llamaba a los pilotos a despegar.")
