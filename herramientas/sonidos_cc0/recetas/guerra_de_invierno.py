from _comun import *
# Guerra de Invierno (1939-40): grabaciones reales CC0 de Freesound (ver CREDITOS.md)

# Subfusiles
a("disparo_suomi", 201671, 0.0, 1.1)
a("disparo_suomi__2", 201672, 0.2, 1.2)
a("disparo_suomi__3", 201671, 1.0, 1.4)
NOTE["disparo_suomi"] = "Ráfagas reales de un subfusil MP5 de 9 mm con salvas en la calle (mismo calibre y cadencia parecida), no del Suomi KP/-31."
a("recarga_suomi", 677160, 0.0, 4.0)
NOTE["recarga_suomi"] = "Recarga completa de un subfusil de cargador recto (Uzi), montada con réplicas de airsoft; no es el tambor de 71 balas del Suomi."
a("disparo_ppd", 675603, 0.0, 1.15)
a("disparo_ppd__2", 675603, 1.38, 1.0)
a("disparo_ppd__3", 675603, 3.58, 1.0)
NOTE["disparo_ppd"] = "Ráfagas de un subfusil Thompson (biblioteca antigua), de cadencia más lenta, no del PPD soviético."

# Ametralladora ligera, fusil anticarro y pistola
a("disparo_lahti_saloranta", 486042, 0.15, 1.4)
a("disparo_lahti_saloranta__2", 486042, 4.6, 1.3)
a("disparo_lahti_saloranta__3", 486042, 7.45, 1.3)
NOTE["disparo_lahti_saloranta"] = "Ráfagas de un fusil ametrallador Browning BAR (biblioteca antigua), arma de la misma clase; no es el Lahti-Saloranta M/26."
a("disparo_lahti_l39", 668071, 0.0, 1.9)
a("disparo_lahti_l39__2", 675659, 0.0, 2.3)
NOTE["disparo_lahti_l39"] = "Disparo real de un fusil del calibre .50 BMG en exterior y de un «rifle para elefantes» (biblioteca antigua): lo más grande y grave disponible en CC0; no es el L-39 de 20 mm."
a("disparo_lahti_l35", 402789, 1.2, 1.5)
a("disparo_lahti_l35__2", 803497, 0.0, 1.4)
NOTE["disparo_lahti_l35"] = "Disparos reales de pistolas pequeñas (de 9 mm de fogueo en un cuarto y de bolsillo desde fuera), no de la Lahti L-35."

# Cóctel molotov
a("molotov_rompe", 483288, 0.0, 3.5)
a("molotov_rompe__2", 483288, 3.85, 3.5)
a("molotov_rompe__3", 483288, 10.0, 3.5)
NOTE["molotov_rompe"] = "Efecto de biblioteca antigua de bombas de gasolina que atraviesan ventanas y estallan: rotura más explosión, con menos soplido de llama que un molotov real."

# Motores
a("motor_fokker", 437727, 26.0, 9.0, loop=1.5)
NOTE["motor_fokker"] = "Biplano Stearman de motor radial pasando (biblioteca antigua), no el Bristol Mercury del Fokker D.XXI."
a("motor_i16", 437726, 27.0, 9.0, loop=1.5)
NOTE["motor_i16"] = "Biplano con motor radial pasando rápido (biblioteca antigua, modelo sin precisar), no el M-25 del I-16."
a("motor_t26", 329800, 7.0, 5.5, loop=1.0)   # T-26 real en el museo de carros de Parola (Finlandia)

# Gritos, nieve y hielo
multi("clamor_finlandia", 486193, [(0.4, 5.5), (5.5, 6.0)])
NOTE["clamor_finlandia"] = "Grupo de hombres gritando en una pelea, sin palabras reconocibles (biblioteca antigua); no son finlandeses."
a("esquis_nieve", 588618, 0.0, 1.6)
a("esquis_nieve__2", 588618, 1.75, 1.5)
a("esquis_nieve__3", 588618, 3.2, 1.5)
NOTE["esquis_nieve"] = "Esquí de fondo real en Finlandia con esquís modernos; no son de madera ni se oye nieve polvo virgen."
a("hielo_cruje", 737896, 8.0, 4.5)
a("hielo_cruje__2", 737896, 39.7, 4.6)
NOTE["hielo_cruje"] = "Grabaciones reales de hielo de lago que se raja y resuena bajo el agua (el «piu» del hielo), en dos tramos de la misma grabación."
a("viento_taiga", 454365, 40.0, 30.0, loop=3.0)
NOTE["viento_taiga"] = "Viento frío de invierno, racheado y arremolinado; sin abetos ni troncos que restallen."
