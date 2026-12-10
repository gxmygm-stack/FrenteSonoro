from _comun import *


def A(name, sid, start, length, **o):
    """Como a(), con un fundido de salida del 30 % de la duración (igual que las tomas actuales del pack) salvo que se indique otro."""
    if "fo" not in o and length:
        o["fo"] = round(0.3 * length, 2)
    a(name, sid, start, length, **o)

# Revisión del pack real del juego base, grupo «cuerpo_explosiones_voces» (explosiones, impactos, pasos, cuerpo y gritos).

# ---------------------------------------------------------------- Gritos de carga (antes SIN GRABACIÓN)
a("clamor_urss", 480809, 5.5, 4.5, fi=0.1, fo=0.6)
a("clamor_urss__2", 486200, 9.0, 4.5, fi=0.1, fo=0.6)
NOTE["clamor_urss"] = ("No existe en CC0 una grabación del «¡Urá!» soviético. Son grupos de hombres que gritan al avanzar contra el "
                       "enemigo (biblioteca antigua de cine), sin palabras reconocibles; no es ruso.")
a("clamor_japon", 480809, 10.0, 4.0, fi=0.1, fo=0.6)
a("clamor_japon__2", 486200, 14.0, 4.5, fi=0.1, fo=0.6)
NOTE["clamor_japon"] = ("No existe en CC0 una grabación real de soldados japoneses gritando «¡Banzai!». Se usan grupos de hombres "
                        "que gritan al lanzarse al ataque, sin palabras claras (craigsmith); se descartaron las imitaciones de "
                        "japonés hechas por el cine, por caricaturescas.")
a("clamor_italia", 438414, 11.0, 4.5, fi=0.1, fo=0.6)
a("clamor_italia__2", 438414, 21.0, 4.5, fi=0.1, fo=0.6)
NOTE["clamor_italia"] = ("No hay gritos de soldados italianos en CC0. Es un grupo grande de hombres gritando enfurecidos (biblioteca "
                         "antigua de cine), sin palabras reconocibles; no es italiano.")
a("clamor_vietnam_norte", 479578, 12.0, 4.5, fi=0.1, fo=0.6)
a("clamor_vietnam_norte__2", 479578, 28.0, 4.5, fi=0.1, fo=0.6)
NOTE["clamor_vietnam_norte"] = ("No hay gritos en vietnamita en CC0. Son soldados chinos gritando en mandarín mientras corren al asalto "
                                "(biblioteca antigua de cine): idioma asiático, pero no vietnamita.")
a("clamor_viet_cong", 479582, 5.0, 4.5, fi=0.1, fo=0.6)
a("clamor_viet_cong__2", 479582, 28.0, 4.5, fi=0.1, fo=0.6)
NOTE["clamor_viet_cong"] = ("No hay gritos en vietnamita en CC0. Son muchas voces muy excitadas gritando en mandarín en un combate cuerpo "
                            "a cuerpo (biblioteca antigua de cine): idioma asiático, pero no vietnamita.")
a("clamor_vietnam_sur", 486200, 0.0, 4.0, fi=0.1, fo=0.6)
a("clamor_vietnam_sur__2", 438414, 6.0, 4.5, fi=0.1, fo=0.6)
NOTE["clamor_vietnam_sur"] = ("No hay gritos ni órdenes en vietnamita en CC0. Se usan grupos de hombres que gritan al atacar, sin "
                              "palabras claras (craigsmith); se descartaron las imitaciones de idiomas asiáticos, por caricaturescas.")
a("clamor_francia", 101871, 2.0, 4.5, fi=0.1, fo=0.6)
a("clamor_francia__2", 101871, 28.3, 4.5, fi=0.1, fo=0.6)
NOTE["clamor_francia"] = ("Grupo de 15 a 20 personas gritando enfadadas al aire libre, en francés y en inglés mezclados, grabado para "
                          "un espectáculo; no son soldados.")

# ---------------------------------------------------------------- Explosiones
# Granada: se conservan las cuatro primeras; la quinta era un cohete lejano de 0,6 s -> granada de 40 mm real que estalla en grava.
A("explosion_granada", 171971, 0.0, None, fo=0.45)
A("explosion_granada__2", 182429, 0.03, 2.0)
A("explosion_granada__3", 182431, 0.0, 1.6)
A("explosion_granada__4", 674893, 0.76, 0.8)
A("explosion_granada__5", 151076, 0.0, None, fo=0.3)

# Obús: antes eran disparos de mortero y de obús (la salida del cañón), no la explosión del proyectil.
A("explosion_obus", 674897, 0.3, 3.4, fo=0.8)
A("explosion_obus__2", 486037, 1.75, 3.0, fo=0.8)
A("explosion_obus__3", 182431, 0.0, 1.6)
A("explosion_obus__4", 486037, 8.73, 3.0, fo=0.8)

# Artillería: antes cuatro cortes de la misma grabación saturada de disparos de mortero.
A("explosion_artilleria", 674897, 4.1, 3.6, fo=0.8)
A("explosion_artilleria__2", 674897, 24.75, 4.2, fo=0.8)
A("explosion_artilleria__3", 855893, 0.0, None, fo=0.55)
A("explosion_artilleria__4", 438517, 13.0, 3.6, fo=0.8)

# Agua: dos cargas de profundidad reales sustituyen a dos efectos sintetizados con reverberación.
A("explosion_agua", 519008, 0.0, None, fo=0.6)
A("explosion_agua__2", 674886, 0.4, 4.0, fo=0.8)
A("explosion_agua__3", 674886, 18.3, 4.0, fo=0.8)

# Vehículo: la primera era una «bomba casera» hecha por capas en el ordenador -> bola de fuego pirotécnica real.
A("explosion_vehiculo", 251759, 0.0, None, fo=0.9)
A("explosion_vehiculo__2", 483278, 1.38, 4.49)
A("explosion_vehiculo__3", 438716, 8.88, 3.0)

# Objetivo: las dos primeras se solapaban (misma explosión del torpedo) -> la segunda pasa a ser dinamita real en la montaña.
A("explosion_objetivo", 438716, 3.7, 6.0)
A("explosion_objetivo__2", 251401, 0.0, 6.0, fo=1.5)
A("explosion_objetivo__3", 165808, 2.1, 8.0)

# Lejana: las dos primeras eran casi el mismo tramo -> retumbo sordo oído desde un refugio.
A("explosion_lejana", 483279, 9.7, 3.0)
A("explosion_lejana__2", 203260, 7.6, 4.0, fo=1.0)
A("explosion_lejana__3", 184275, 9.0, 2.58)
A("explosion_lejana__4", 184275, 11.98, 2.98)

# ---------------------------------------------------------------- Balas

A("rebote", 148840, 0.41, 0.40)
A("rebote__2", 675955, 0.17, 1.2, fo=0.4)
A("rebote__3", 675955, 3.60, 1.3, fo=0.4)
A("rebote__4", 148840, 1.34, 0.44)

A("impacto_metal", 675951, 1.60, 0.7)
A("impacto_metal__2", 675951, 8.43, 0.7)
A("impacto_metal__3", 675600, 0.72, 0.8, fo=0.3)
A("impacto_metal__4", 675951, 19.75, 0.7)
NOTE["impacto_metal"] = ("Balas de verdad contra blancos de acero de una galería de tiro y un rebote de ametralladora (biblioteca antigua); "
                         "no es el blindaje de un carro.")

A("impacto_chapa", 262516, 0.0, 0.5)
A("impacto_chapa__2", 182263, 4.45, 0.5)
A("impacto_chapa__3", 182263, 7.28, 0.45)
NOTE["impacto_chapa"] = "Golpe seco de acero sobre una chapa y dos tomas de foley de bala contra metal; no es una bala real atravesando chapa."

A("impacto_agua", 675947, 2.77, 0.9)
A("impacto_agua__2", 675947, 5.60, 0.9)
A("impacto_agua__3", 675947, 8.57, 0.9)



# ---------------------------------------------------------------- Pasos
A("paso_metal", 749711, 3.26, 0.5)
A("paso_metal__2", 749711, 5.85, 0.5)
A("paso_metal__3", 749711, 9.91, 0.5)
A("paso_metal__4", 208101, 12.53, 0.5)
A("paso_metal__5", 208101, 14.91, 0.5)
NOTE["paso_metal"] = "Botas sobre una superficie metálica y pasos sobre una plancha de metal; no es la cubierta de un barco."

# ---------------------------------------------------------------- Alemania: faltaba la segunda toma
A("clamor_alemania", 237290, 1.40, 1.13)
A("clamor_alemania__2", 237294, 0.15, 1.75, fo=0.3)
NOTE["clamor_alemania"] = ("Es una voz que grita en alemán «Los, los, los!» («¡vamos, vamos, vamos!», la orden de avanzar) y "
                           "«Schnell, schnell!» («¡rápido, rápido!»).")
