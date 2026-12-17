# Registro de cambios

Todos los cambios importantes de Frente Sonoro se anotan aquí. El formato sigue la idea de «Keep a Changelog» y las versiones siguen el versionado semántico. Las novedades para jugadores, en lenguaje sencillo, están en data/docs/novedades.html.

## 1.4.12 (en preparación)

- Las novedades de la 1.4.11 ya no prometen actualizaciones más pequeñas en esa misma versión: los parches empiezan a servir desde la 1.4.11 en adelante.

## 1.4.11, 2026-12-17

### Estados Unidos en Vietnam (foro, Def-Leppard: «hay tres campañas de vietnamitas y solo una de americanos»)

- Dos campañas nuevas, investigadas con las historias oficiales de la USMC History Division y del Centro de Historia Militar del Ejército (adjuntos/investigacion_vietnam_1411.md), con narración grabada en español e inglés y textos en chino:
  - «Marines en el norte» (vn_marines, 6 misiones): una sección de marines del I Cuerpo de 1965 a 1969: Van Tuong (Starlite), el valle de los Helicópteros (Hastings), el Mercado en Con Thien (Buffalo), la noche de Dong Son (Swift), Dai Do y la ruta 922 (Dewey Canyon).
  - «Los últimos años» (vn_ultimos, 6 misiones): de 1970 a 1972, el Anzuelo de Camboya, Ripcord, Lam Son 719, Mary Ann y, como radio de un equipo de asesores con los survietnamitas («aliados»), An Loc y Kontum.
- Once batallas históricas nuevas (89 en total), con banderas en lugares reales, clima, fecha y un lugar histórico escondido cada una: Van Tuong, el valle del Song Ngan, Con Thien, el valle de Que Son, Dai Do, el valle del Da Krong, el Anzuelo, Ripcord, la ruta 9 hacia Laos, Mary Ann y Kontum. Sin cazas norvietnamitas, que no volaron sobre esas batallas («extra_B»: sin caza ni bombardero; también en la misión de An Loc).
- Cuatro operaciones nuevas (29 en total): «Los marines en la costa», «La zona desmilitarizada», «Camboya y el A Shau» y «Los últimos combates».
- Ejército nuevo «Cuerpo de Marines (Vietnam)» (usmc_vietnam, herramientas/datos_usmc_vietnam.py): su fusil, «m16a1_usmc», es el M14 antes del 1 de abril de 1967 («variantes_antes_de», datos.arma_de_fecha); tirador M40; tractor anfibio LVTP-5, helicóptero CH-46 Sea Knight, UH-1E artillado y A-4 Skyhawk; sin Sheridan.
- Sonido nuevo motor_helicoptero_tandem para el CH-46 (con respaldo en el del Huey), sintético y con una grabación real CC0 de un Chinook en el pack real.

### El cargador de 30 del M16 (Def-Leppard)

- Investigado: el cargador de 30 existió desde finales de 1967-1969, pero en Vietnam lo llevaron casi solo las fuerzas especiales (SOG, SEAL) y no sustituyó al de 20 hasta mediados de los setenta. El M16 del fusilero sigue con 20 en toda la guerra; la carabina XM177 de la clase comando lleva el de 30 en las batallas desde 1970 («xm177_30», «variantes_por_fecha»).
- La simulación sabe la fecha de la batalla (sim.fecha: opción «fecha» o la «fecha» o el «aniversario» del mapa) y entidades.ranuras_de_clase da la variante de época de cada arma.

### Obras (foro, Def-Leppard: «le doy y me manda a otro lado»)

- Control+K elegía siempre la obra pendiente más cercana a donde estabas en ese momento: con varias juntas, al acercarte a una, otra quedaba más cerca y te cambiaba el destino. Ahora la obra que te dijo se queda como tuya (logistica._obra_de) hasta que se construye; si estás junto a otra pendiente, construyes esa; al elegir, prefiere una de tu lado del frente y una que no tenga ya un ingeniero bot, y los bots no cogen la que eligió una persona. El aviso pone la baliza en la obra («Tu obra es…, la baliza te lleva»).

### Idiomas (GitHub, issue 17 de ebram212131)

- La ayuda de las teclas (F1) decía en español los nombres de las teclas («flecha izquierda», «tabulador», «coma», «re pág»...) aunque el juego estuviera en inglés o en chino. Ahora salen en el idioma del juego, también en Opciones al cambiar las teclas.

### Tutoriales (GitHub, issue 17 de ebram212131)

- «Tu primera conquista» saltaba del paso 1 al 3: con la asistencia de navegación al máximo, la baliza automática hacia la bandera más cercana ya contaba como «elige una bandera con la B». Ahora el paso pide que elijas tú el destino, y lo mismo el paso de elegir la playa en «Desembarco y barcos».
- «Desembarco y barcos» no te ponía en la lancha con el juego en inglés o en chino: buscaba la palabra «lancha» en el nombre, y en inglés se llama «LCVP "Higgins boat"», así que aparecías en el portaaviones. Ahora la busca por su tipo. El paso 1 dice además con qué nombre sale la lancha en la lista de aparición.

### Aterrizaje automático (GitHub, issue 17 de ebram212131: «el piloto automático nunca aterriza»)

- Con un banco de pruebas nuevo (herramientas/banco_aterrizaje.py: 80 aproximaciones en 8 mapas, desde cualquier sitio y rumbo), el asistente de vuelo con la baliza en una pista aterrizaba 52 veces, se estrellaba 18 y no llegaba 10. Ahora aterriza 73, se estrella 1 y no llega 6 (en 10 minutos de vuelo).
- Ya no se queda dando vueltas alrededor del punto de entrada: si le queda dentro del círculo de giro, sigue recto, toma distancia y vuelve encarado.
- En la entrada vuela por encima del terreno que tiene debajo y delante (en Iwo Jima se metía en el monte).
- En la final corrige el desvío que tendrá dentro de unos segundos: antes cruzaba el eje de lado a lado y llegaba con 20 o 30 metros de desvío, tocaba fuera de la pista y se estrellaba. Solo toma tierra bien alineado y al llegar a la pista; si no, dice «Aproximación frustrada», mete motor, sube y lo intenta de nuevo.
- Antes de la pista no baja de 6 metros sobre el campo que tiene delante, pone el motor al ralentí antes de tocar y frena en cuanto toca.
- Aterriza en el sentido de la pista siempre que la aproximación quepa en el mapa (acerca el punto de entrada hasta 400 metros): antes, a la mínima, aterrizaba al revés y rodaba contra los aviones aparcados en la cabecera.
- Los mapas tienen ahora, en los dos extremos de cada pista, un pasillo de aproximación de 300 metros sin árboles y sin cerros que sobresalgan de una pendiente suave (Héctor: «muévelas»). Las pistas pegadas al borde del mapa solo se pueden tomar por el lado de dentro, y ahí había taludes, como los 13 metros de la pista norvietnamita de Khe Sanh, y arboledas.
- El portaaviones tiene cables de frenado: el avión que toma tierra en la cubierta se para en pocos metros, también si aterrizas tú, en vez de rodar hasta los aviones aparcados y los cañones.
- Si en la final va muy desviado de lado (más de 18 metros) y ya bajo, aborta antes y lo vuelve a intentar: un F-4 en la pista norvietnamita de Khe Sanh tocaba fuera y se estrellaba. Con todo, en las 80 aproximaciones del banco aterriza 72 veces y no se estrella ninguna (antes 69 y 2); el campo de instrucción y el portaaviones aterrizan en todos los casos.
- El asistente todavía puede tardar más de 10 minutos en algunas aproximaciones largas.

### Actualizaciones (GitHub, issue 17 de ebram212131: «descarga unos 600 MB cada vez que abro el juego»)

- Si la versión nueva no llega a instalarse, el paquete ya descargado y comprobado se guarda y el siguiente intento lo aprovecha en vez de volver a bajar los 640 megas. Se borra cuando la versión nueva arranca bien, o al volver a la anterior.
- Antes de descargar, el juego comprueba que puede escribir en su carpeta. Si no puede (Archivos de programa, una carpeta protegida por el antivirus u OneDrive), lo dice y explica qué hacer, en vez de descargar un paquete que no podría instalar.
- Parches de versión a versión (también lo pidió ebram212131): el manifiesto firmado puede traer, para cada una de las tres versiones anteriores, un parche con solo los archivos que cambian (y el ejecutable). Desde la 1.4.11 (la propia 1.4.11 se baja entera, porque la descarga el actualizador de la versión anterior, que no conoce los parches), el juego baja el de su versión y lo instala igual que el completo; si falla (no está, llega mal o no se puede extraer), baja la versión completa. herramientas/crear_parche.py los crea después de compilar y los firma con el manifiesto; publicar.py los sube y comprueba sus huellas. pruebas/test_1411_parches.py.

### Foro (mensajes 97 a 124)

- «Los del 303» y las demás misiones de intercepción: no despegaba ningún avión, de ningún bando; los bots se iban a pie hacia las banderas y no había enemigos que encontrar (Def-Leppard). Ahora, al empezar, los pilotos de cada bando ya están en la cabina, y los que reaparecen van a los aviones libres de su pista. Los bots pilotos vuelan a velocidad de crucero y viran antes de salirse del mapa.
- Control de tierra (idea de Def-Leppard, el sistema Dowding): pilotando un avión, cada 30 segundos se dice dónde está el grupo de aviones enemigos más cercano, si está a más de 600 metros: cuántos, hacia dónde, a qué distancia y altura.
- Tutorial 3, «Armas»: el último paso no acababa si pulsabas la R con el cargador lleno o con la granada en la mano (jere25). Ahora vale con pulsarla; lo mismo en el paso de recargar del tutorial de combate.
- «¡Me han dado!» ya no se grita al caer de un tejado ni con el tiro que te mata (tyrion-lannister).
- La baliza, a pie hacia un vehículo o un compañero, te lleva hasta unos 3,5 metros, donde ya puedes subir con la E, y los últimos metros suena desde el propio destino. Antes callaba a 6 metros y había que buscar el vehículo a mano (tyrion-lannister).
- El aviso de bordes peligrosos mira hacia donde andas, también de lado o hacia atrás, no solo hacia donde miras (tyrion-lannister, que se cayó del tejado de una iglesia).

### Disparos que decían «eh» (foro, tyrion-lannister, Jonathan_Morgenstern y miguelo)

- La Browning M1919 (y la ametralladora polaca ckm wz. 30, que usa su sonido), la Chauchat del mod de la Gran Guerra y el Lahti-Saloranta del mod de la Guerra de Invierno usaban tomas de una colección antigua de efectos en las que se colaba una voz. Ahora son grabaciones reales y sin voces: para la Browning, una M240 del ejército de Estados Unidos (dominio público) y una ametralladora ligera grabada en un campo de tiro; para la Chauchat, una ametralladora del ejército estadounidense un 8 % más lenta y más grave; y para el Lahti-Saloranta, el primer disparo de esas ráfagas. No hay ninguna grabación con licencia libre de esas tres armas. Créditos y recetas actualizados.

### Vehículos y combate aéreo (foro, Def-Leppard y miguelo; Héctor: «hazlo todo»)

- La moto BMW R75 con sidecar en el ejército alemán, desde 1941: conductor, ametrallador con una MG 34 en el sidecar y un tercero detrás. Sale en sus bases, junto a los Kübelwagen. Con su motor bóxer: sintético y, en el pack de sonidos reales, una grabación CC0 de una BMW de dos cilindros.
- Antiaérea ligera en las bases: la MG 42 sobre su trípode antiaéreo, con el tambor de 50, en las alemanas desde mediados de 1942, y el montaje cuádruple M45, cuatro ametralladoras del calibre 50, en las estadounidenses desde 1943. Los bots las ocupan cuando hay aviones enemigos cerca.
- Los vehículos pueden llevar la fecha desde la que existen: en las batallas de antes no salen.
- El mapa de la batalla de Inglaterra mide ahora 2,6 kilómetros en vez de 1,8: con un caza se salía del campo de batalla cada dos por tres.
- Más combate entre vehículos: los cazas de los bots van primero a por los aviones enemigos, y los carros, a por los carros enemigos.

### Submarinos (foro, tyrion-lannister)

- Submarinos en los mapas de mar, para los ejércitos que los tenían y desde su fecha: el U-Boot tipo VIIC alemán, el clase Gato estadounidense, el I-19 japonés, el HMS Upholder británico, el ORP Orzeł polaco en 1940 y el ORP Sokół desde 1941 (herramientas/datos_1411_submarinos.py, papel opcional «submarino»). Las batallas de río (Stalingrado, Changsha y Changde) no los llevan («submarinos»: false en el mapa).
- Flecha abajo se sumerge y flecha arriba sube, hasta 60 metros o dos sobre el fondo; se dicen la inmersión, cada diez metros, la cota periscópica y la superficie, e I dice la profundidad y el fondo. Sumergido va a la mitad de velocidad y, por debajo de 3 metros, el enemigo no lo ve y solo le alcanzan torpedos y cargas de profundidad. El comandante lanza torpedos a cota periscópica (12 metros o menos): corren recto a ras de agua unos 450 metros. El cañón de cubierta solo dispara en superficie. Los bots no los usan (juego/simulacion/submarinos.py).
- Los destructores llevan cargas de profundidad en el asiento del capitán y sonar: con alguien a bordo localiza los submarinos a menos de 600 metros, se dice dónde y a qué profundidad, y el submarino oye «¡Sonar enemigo!». Un bot capitán las lanza solo.
- Sonidos nuevos, con su grabación CC0 en el pack real y su versión sintética: torpedo (aire comprimido, reg7783, Freesound 131302), sonar (SamsterBirdies, 539957: no hay grabaciones libres de un sonar de guerra, es una recreación del tono), inmersión (burbujas, ristooooo1, 539823) y explosión submarina (cubix, 124544).
- pruebas/test_1411_submarinos.py.

### Prisioneros de guerra (foro, tyrion-lannister)

- Un bot con la moral por los suelos, herido o solo, y con un enemigo cerca que lo ve, puede rendirse: tira el fusil (sonido nuevo «rendicion»: en el pack real, un fusil que cae al suelo, serøutōnin--deprivəd, Freesound 675009, CC0; y su versión sintética), ya no se mueve ni dispara, nadie le dispara y la ayuda de puntería no lo elige. Con usar (E) a su lado se le hace prisionero: cuenta como una baja de su bando, da puntos y se dice «Prisionero» y su nombre. La baliza y el radar lo encuentran, los bots de tu equipo que llegan a su lado también lo capturan y, si nadie lo hace en tres minutos, vuelve a luchar. Los ejércitos con carga banzai no se rinden. Opción «Prisioneros de guerra» (activada de fábrica) y regla de servidor «prisioneros» (Simulacion.rendirse y capturar, bots._rendirse).
- pruebas/test_1411_prisioneros.py.

### El rango cambia cuánto te buscan (foro, tyrion-lannister)

- Opción nueva, desactivada de fábrica, en Opciones, Orientación y combate (y regla de servidor «buscan_mandos»): el enemigo apunta primero a los jefes de escuadra (el primero de cada escuadra de bots y las personas, que siempre mandan la suya), 30 metros de preferencia, y a la persona según su rango de experiencia, 8 metros más por rango: un capitán atrae casi como si estuviera 90 metros más cerca (bots.Comandante.prioridad_mando). Sin la opción, el rango sigue sin dar ventajas ni desventajas.
- pruebas/test_1411_buscan_mandos.py.

### Reparación realista (foro, tyrion-lannister)

- Opción nueva, desactivada de fábrica, en Opciones, Orientación y combate (y regla de servidor «reparacion_realista»): al empezar a reparar se abre la caja de herramientas, con su sonido nuevo (caja_herramientas: en el pack real, una caja que se abre, elliotlp, Freesound 277311, CC0; y su versión sintética), y cada pieza rota lleva su trabajo manteniendo la llave: las orugas 8 segundos, las ruedas 5, el motor 10 y la torreta 7. Cada una suena distinta (martillo en las orugas y las ruedas, la llave en el motor y una llave más grave en la torreta) y se dice «Reparando el motor: 40 por ciento» y «El motor: arreglado». El casco se repara a un tercio de la velocidad. Sin la opción, todo sigue como antes (armas_sim._reparar_por_fases).
- pruebas/test_1411_reparacion_realista.py.

### Observador para el mortero (foro, Def-Leppard)

- Quien marca enemigos con los prismáticos deja ese punto a los morteros de su equipo durante un minuto; también vale si lo marcas tú y luego sacas el mortero. Si el mortero mira más o menos hacia allí (35 grados a cada lado), tira a ese punto en distancia y dirección, y se dice «Mortero a 180 metros, al punto que marcó Kowalski». Tras cada impacto, el observador corrige visto desde el mortero («largo, 20 metros; 5 a la izquierda», «corto, 12 metros» o «en el blanco»), y cada disparo sobre el mismo punto cae más cerca (armas_sim.observacion, _corregir_observador).
- Los bots que llevan prismáticos marcan al enemigo que ven a más de 100 metros, cada 40 segundos como mucho, y hacen de observadores (bots._observar).
- pruebas/test_1411_observador_mortero.py.

### El equipo de los caídos se oye (GitHub, issue 19, MichalBrajer123)

- El equipo que deja un soldado al caer no sonaba, no salía en el radar ni en la baliza y desaparecía a los 45 segundos: con la recogida automática era cómodo, pero sin ver era casi imposible encontrarlo. Ahora, a menos de 25 metros, suena cada 3 segundos un ruido suave de correaje y metal desde los dos más cercanos; el radar dice dónde está el más cercano («Equipo de un caído a las 3, 10 metros»); la baliza puede llevar a uno de los tres más cercanos; y se queda dos minutos y medio en el suelo. También en red: el servidor manda los equipos hasta 60 metros.
- Tiene su sonido propio, equipo_caido: en el pack de grabaciones reales, una bolsa de lona con hebillas de metal movida sobre tierra (vckhaze, Freesound, CC0), y en el de sonidos generados, su versión sintética, con el tintineo de las hebillas, el roce de la lona y el metal del arma.
- Se puede apagar en Opciones, Juego y ayudas, «Sonido del equipo de los caídos» (activado de fábrica); el radar y la baliza lo siguen encontrando.
- pruebas/test_1411_equipo_caidos.py.

### Más Polonia (GitHub, issue 4, MichalBrajer123)

Investigación en adjuntos/investigacion_polonia_1411.md (IPN, historia oficial británica de Narvik, historia local de Mirosławiec).

- Cinco batallas históricas nuevas: Jordanów y Wysoka (septiembre de 1939, la Brigada Negra de Maczek contra la 2.ª División Panzer, con niebla), Montbard (junio de 1940, de noche), Lagarde (junio de 1940, los granaderos del general Duch), Narvik (mayo de 1940, la Brigada de Podhale con el sol de medianoche) y la Muralla de Pomerania (febrero de 1945, al atardecer, con nieve). Cada una con su lugar histórico escondido.
- Tres misiones nuevas de campaña, con narración grabada en español e inglés y textos en chino: «La niebla de Wysoka» en «Septiembre», «Montbard» al principio de «La Maza» y «El terraplén de Mirosławiec» en «De Lenino a Berlín». Un personaje nuevo, el cabo Tadeusz Mazur, motorista de la Brigada Negra, une Wysoka con Montbard. Las misiones que venían después pasan un puesto; quien tuviera la campaña empezada puede tener que repetir una.
- Un ejército nuevo, «Polonia (1940)», con el material francés: fusil MAS 36, fusil ametrallador FM 24/29, ametralladora Hotchkiss 1914, carro Renault R35 y destructor ORP Grom.
- Operaciones: «De Narvik al desierto» (antes «Del cielo de Londres al desierto») empieza en Narvik y Montbard, y una nueva, «Los frentes olvidados»: Wysoka, Lagarde y la Muralla de Pomerania. Ya son 30.

### Misiones de soldado raso (GitHub, issue 18, MichalBrajer123)

- En algunas misiones de campaña no mandas tú: manda un compañero con nombre, que va hacia cada objetivo, te da la orden por radio al empezarlo y te espera si te quedas atrás. La baliza va a su lado mientras toca seguirle; tu escuadra le sigue a él y el menú de órdenes te recuerda quién manda. Si cae, toma el mando otro. Los objetivos se cumplen igual aunque el jefe caiga o se atasque.
- Las dos primeras, en la campaña «Sesenta y tres días» del mod «La resistencia»: Gęsiówka, siguiendo a «Felek», y las alcantarillas, siguiendo a Irena «Kropka».
- Para quien hace campañas: en el guion, «soldado_raso» con el nombre del jefe y, por objetivo, «ordenes_jefe» con lo que dice y si hay que seguirle.

### Mando (foro, Def-Leppard)

- Al cambiar de arma se dice siempre cuál sacas, también con RB en el mando y con la tecla de la siguiente arma.
- Al soltar la palanca derecha después de girar a pie se dice hacia dónde miras, como al soltar las flechas.

### Pruebas

- pruebas/test_1411_obras_m16.py, test_1411_nombres_teclas.py, test_1411_actualizador_reintento.py, test_1411_tutoriales_issue17.py, test_1411_aterrizaje_automatico.py, test_1411_foro_97_124.py, test_1411_vehiculos_nuevos.py y test_1411_soldado_raso.py (y las de mapas, operaciones y campañas existentes, que ya cubren los 89 mapas y las 30 operaciones).

## 1.4.10, 2026-12-14

### Tu escuadra y los vehículos (foro: tyrion-lannister, Def-Leppard y miguelo)

- «Subid a mi vehículo» no funcionaba: el bot iba hasta el vehículo, pero la rama de la orden fijaba la tarea y salía de la decisión antes de llegar a la parte que pone «usar», así que se quedaba al lado sin subir. Y «usar» sube al vehículo más cercano, que podía ser otro atravesado (tyrion-lannister). Ahora el bot sube a ESE vehículo y a ese asiento con la acción nueva «subir_a» (juego/ia/bots.py, juego/simulacion/simulacion.py), solo a asientos de pasajero o de artillero.
- El soldado que subía y bajaba sin parar (miguelo): cuando la persona se pasaba al asiento de pasajero, un bot se ponía al volante, llegaba a la bandera, se bajaba y la orden «Subid» lo volvía a subir. Ahora, con la persona a bordo, los bots no se bajan ni cogen el volante por su cuenta; si la persona se baja, se bajan con ella y la siguen («Seguidme»); y quien se baja de un vehículo no vuelve a subir a él en 10 segundos.
- Orden nueva «Conduce tú» (orden_conducir, con voz grabada en los tres juegos de voces de cada bando y el mando): un soldado de la escuadra coge el volante o los mandos y lleva a la persona al objetivo, al destino de su baliza («p<x>,<y>»), a una bandera («b<i>»), «alto» o «yo» para volver a conducir; la persona pasa a otro asiento y, si ya va un compañero a bordo, se cambian. Con la persona a bordo, el conductor no se baja al llegar: para y espera. Funciona también con aviones y helicópteros (en vuelo, solo con un compañero a bordo).
- «Reagrupaos», «Seguidme», «Subid» y «Conduce tú» se cumplen antes que el repliegue por moral, el bot se mueve aunque tenga al enemigo a menos de 60 metros (antes se quedaba quieto disparando) y los que van en otro vehículo lo llevan hasta el jefe o se bajan. Las órdenes siguen siendo para la escuadra de la persona.
- Sensor de proximidad al conducir: avisa también de los vehículos atravesados (antes solo paredes y obstáculos) y dice cuál la primera vez. Acción nueva «camino» (<kbd>Alt</kbd> + <kbd>Q</kbd> en un vehículo): el suelo, lo que corta el paso y a qué distancia, los vehículos de delante, los lados libres para girar y el camino más cercano (juego/interfaz/ayudas.py).

### Combate

- Culatazo (miguelo), acción «culata», <kbd>Alt</kbd> + <kbd>F</kbd>: con un arma larga, a 1,9 metros; de frente 40 de daño, tumba y aturde 1,6 segundos (no dispara); por la espalda o sin ser visto, 90. Datos en data/datos/armas.json («culata»). Los bots lo usan en el cuerpo a cuerpo, sobre todo sin balas. Sonidos nuevos culata_golpe y culata_aire: sintéticos en data/sonidos/serie y grabaciones reales CC0 de Freesound en el pack real (créditos en su CREDITOS.md).
- Pistas que se inutilizan (tyrion-lannister y Def-Leppard), juego/simulacion/pistas.py: bombas, artillería, cargas y cañones navales sobre una pista de tierra abren cráteres (dos las de gran radio); con dos, la pista se cierra: los aviones de ese bando no pasan de la velocidad de rodaje en ella, los destruidos no reaparecen en ella y los bots no los cogen. Un cráter se tapa cada 75 segundos. Eventos pista_cerrada y pista_abierta, anunciados a los dos bandos. Ajustes en data/datos/logistica.json, sección «pistas».

### La actualización, completa y limpia, desde cualquier versión

- La lista de la versión (data/datos/recursos.json) cubre ahora todos los archivos del juego, no solo seis carpetas: los sueltos de la carpeta del juego, lib, lib_antiguo, share y las doce carpetas de recursos de data, con las rutas desde la carpeta del juego y nunca nada del jugador (recursos.en_alcance). La de la 1.4.9 se sigue entendiendo.
- La primera vez que se abre la versión nueva, si falta algo o no es de esta versión, se descarga solo en cuanto está delante el menú principal (antes había que elegir «Completar la actualización»), y al acabar el juego se reinicia solo («--tras-completar=PID»: el nuevo espera a que se cierre el anterior para colocar lo que este tenía abierto). Lo ya descargado que espera a colocarse no se vuelve a pedir. Escape lo deja para más tarde: se reintenta en cada arranque hasta que no falte nada.
- La descarga a trozos y la del paquete entero sirven ya para cualquier archivo de la lista, también del programa (juego/servicios/descarga_parcial.py, recursos.py).
- Retirados: herramientas/retirados.py mira todos los archivos de todos los ZIP publicados (de la 1.1.0 a la 1.4.9), también fuera de data; lo de fuera va con el prefijo «raiz:» y el juego lo borra igual (juego/nucleo/retirados.py). Hoy no sobra nada fuera de data; los 219 de data siguen en la lista.
- herramientas/compilar.py comprueba al final que la compilación es exactamente la de su lista (ni un archivo cambiado, ni de más ni de menos en lo que cubre) antes de hacer el ZIP.

### Más correcciones

- Los soldados se apellidan como su ejército (miguelo): «Soldado Smith» con Estados Unidos, «Sargento Müller» con Alemania, «Cabo Sato» con Japón. Hasta ahora solo los polacos y los chinos tenían apellidos propios y los demás eran siempre españoles. Lo pone herramientas/datos_apellidos.py en data/datos/naciones.json y en los ejércitos de los mods (los del archipiélago de ceniza, un mundo inventado, siguen igual); los rangos siguen en el idioma del juego. datos_segunda_guerra.py reescribe naciones.json: después hay que ejecutar datos_polonia.py, datos_china.py y esta.
- La mira balística de los bots (1.4.8) no convergía con un blanco fuera del alcance de su bala y daba puntos a 10^160 metros, que desbordaban sus cuentas: el bot dejaba de actuar (robot, misión 12 de la campaña de Vietnam de Estados Unidos). Ahora, si el punto calculado no es razonable, apunta al blanco.
- «¡Cuerpo a tierra!» se decía una vez por cada proyectil de una salva; ahora una sola vez.

### Pruebas

- pruebas/test_1410_ordenes_vehiculo.py, test_1410_culata_pistas_camino.py y test_1410_actualizacion_total.py.

## 1.4.9, 2026-12-14

### La guerra en China, completa (incidencia 10, de gxmygm-stack)

- La campaña «Ocho años» salía en la lista como «China (1937-1942)», que es el nombre del ejército, aunque la guerra duró hasta 1945. Las campañas pueden traer ahora su propia etiqueta para la lista (campo «etiqueta», por idioma; sin él, el nombre del ejército como antes), y la china dice «China (1937-1945)». Lo propuso y lo programó gxmygm-stack en la PR 11.
- «Ocho años» llega a 1945, con ocho misiones: «Cuarenta y siete días» (Hengyang, 1944, con la enfermera Su Wenying y Ma Shouyi) y «Los montes Xuefeng» (Hunan occidental, 1945, con Tan Fuqing y el Nuevo 6.º Ejército traído en avión a Zhijiang, la última gran batalla de la guerra en China). Narración grabada en español e inglés, y textos en chino.
- Seis batallas históricas nuevas, investigadas con la historia oficial del Ejército de EE. UU. (CMH) y las historias china e inglesa: Wanjialing (1938), el paso de Kunlun (1939-1940, con los T-26 del 5.º Ejército), Changde (1943), Hengyang (1944), Songshan (1944) y Hunan occidental (1945). Con sus banderas en lugares reales, su clima y un lugar histórico escondido en cada una. Solo llevan los vehículos que constan en las fuentes. Ya son 73 batallas históricas. Y dos operaciones nuevas: «Los contraataques chinos» (Wanjialing y Kunlun) y «La defensa de Hunan» (Changde, Hengyang y Hunan occidental); Songshan es la cuarta fase de «La carretera de Birmania». Ya son 25.
- El ejército «China (1937-1942)» pasa a llamarse «China (1937-1945)»: es el mismo ejército sin equipo estadounidense que defendió Changde y Hengyang.
- El lugar escondido del almacén Sihang apuntaba a una bandera que no existe («El muro oeste») y salía junto a cualquiera. Ahora está junto a «El almacén Sihang», y una prueba comprueba que cada lugar de cada mapa tiene su bandera.

### Correcciones

- Los menús que se movían solos y colgaban el juego (foro: draco_malfoy, elgamer26 y phenrir): en Campañas, cada pulsación leía y descifraba las 28 campañas tres veces (150 ms en un ordenador rápido; segundos en uno lento o con el antivirus revisando cada archivo), y en Batallas históricas y Partida rápida se buscaban los mapas en el disco doce veces por tecla (65 ms). Con una flecha mantenida, las repeticiones se amontonaban: el menú seguía moviéndose al soltarla, el lector no podía hablar, Escape no respondía y el juego acababa colgándose. Ahora cada menú lee una vez al abrirse (de 0 a 9 ms por tecla en todos los menús), y si el juego se atasca por cualquier otro motivo, las repeticiones acumuladas de una tecla se descartan (App._limitar_repeticiones). A quien tiene un ordenador rápido no le pasaba, por eso no les ocurría a todos.
- El motor de sonido recorría su lista de sonidos mientras otro hilo (la carga de un pack, la voz) la cambiaba, y el juego podía caerse («dictionary changed size during iteration»); ahora recorre una copia.
- Tutorial del destructor (lo avisó tyrion-lannister en el foro): el barco empezaba mirando a la costa, a 140 metros, y al acelerar como pide el paso 2 se varaba. Ahora un barco que empieza parado en un tutorial mira hacia donde tiene más agua de su calado por delante (en el cabo de la tormenta, unos 670 metros hacia el oeste).
- El paso 3 del mismo tutorial («da media vuelta») decía «frena y vira», y parado un barco gira a menos de 2 grados por segundo: la media vuelta tardaba minuto y medio sin que se oyera nada. Ahora pide virar sin pararse, avisa cada 45 grados de cuánto se lleva girado y, si estás parado con el timón metido, te dice que des máquina.
- La caja de suministros del comandante (lo preguntó alexelobo en el foro): solo se anunciaba una vez al caer y luego no sonaba ni salía en ningún sitio, así que costaba llegar a ella. Ahora se queda en tierra toda la partida («duracion» 0 en data/datos/comandante.json y en los mods, cuyas descripciones cambian en los tres idiomas), con un máximo de 4 por bando (la más vieja se retira). Sale en la lista de la baliza (B) y suena cada 3 segundos durante su primer minuto y medio y, después, mientras la baliza te lleva a ella; al caer, el aviso dice cómo marcarla. Funciona igual en red: el cliente la apunta con el aviso de la caída.
- El «eh» en vez del disparo de la ametralladora (foro, tyrion-lannister y Erlking, también en la 1.4.8): la toma de la Browning M1919 que era la voz de un locutor se quitó en la 1.4.8, pero la actualización automática nunca borra archivos y el banco de sonidos busca en la carpeta todas las tomas de cada sonido, así que quien actualizó desde la 1.4.7 la seguía oyendo. Lo mismo con la toma del PTRD que era su autor hablando en finlandés y la del cóctel molotov del mod «La resistencia». No eran las únicas: 219 tomas y pistas de música que alguna versión quitó seguían sonando en quien venía actualizando. Ahora herramientas/retirados.py apunta en data/datos/retirados.json todo lo que traía alguna versión publicada y la actual ya no, y el juego compilado lo borra al arrancar, antes de cargar los sonidos (juego/nucleo/retirados.py; solo esas rutas exactas, nunca desde el código fuente). La compilación se para si falta apuntar algo o si la lista tiene algo que la versión trae.
- La actualización automática no refrescaba las campañas, las operaciones, los mods, la música, las voces ni los perfiles de cabeza: quien actualizaba desde el juego no recibía las campañas nuevas (foro, Def-Leppard) ni los arreglos de los mods (como los cañones del MiG-15 con un hombre hablando). Ahora el actualizador refresca todas esas carpetas. Para quien llega desde la 1.4.8, que todavía actualiza con el actualizador viejo, la versión compilada lleva en data/datos la lista de esos archivos con su tamaño: al arrancar se comparan con el disco y, si falta algo, el menú principal ofrece «Completar la actualización», que baja del paquete de la misma versión solo los trozos de los archivos que faltan (GitHub y el servidor del juego dejan pedir trozos de un archivo; juego/servicios/descarga_parcial.py), unos 70 megas en vez de 640 al venir de la 1.4.8, y comprueba cada uno con su CRC y su huella; si el servidor no da trozos o algo no cuadra, descarga el paquete entero (firma, tamaño y SHA-256 comprobados) y copia de él solo lo que falta (juego/servicios/recursos.py, herramientas/compilar.py). La lista lleva la huella SHA-256 de cada archivo, porque un archivo cambiado puede medir lo mismo, y se compara en segundo plano una vez por versión. La autoprueba de la compilación dice cuántos faltan y exige cero. Probado de verdad: una 1.4.7 actualizada a la 1.4.8 y luego a la 1.4.9 con el actualizador de la 1.4.8 queda, tras «Completar la actualización», idéntica archivo por archivo a una 1.4.9 recién descomprimida, salvo los datos del jugador.
- Mod de paracaidistas (foro, Def-Leppard): en Eben-Emael (1940) y Creta (1941) salían el FG 42 y el Panzerfaust, que llegaron en 1943. Esos mapas, su misión y las cuatro misiones de Creta de la campaña usan ahora los «Paracaidistas alemanes (1940-1941)», con el MP 38, la MG 34, el PzB 39 y el lanzallamas 35. Pegaso y Varsity siguen con los de siempre.
- La bienvenida de la primera vez salía en español en todos los idiomas: herramientas/i18n.py no leía main.py. Ahora sí, y está traducida.

### Traducción al chino (PR 8, de gxmygm-stack)

- Repaso del chino de la 1.4.8: los títulos y descripciones de los mods con números escritos a la manera china, «Repeat, please» traducido, los bersaglieri como infantería ligera (no tiradores) y «la Maczuga» como «狼牙棒», la maza.
- PR 9: «El muro oeste» (西墙) y la Maczuga como «狼牙棒» también en el título y la descripción del mapa de Falaise.
- herramientas/i18n.py: al extraer, cada idioma conserva su propio «_info», los nombres de época de los mods se recogen como textos traducibles y los textos que traduce algún mod ya no se apartan a «_obsoletos».

### Pruebas

- pruebas/test_149_tutorial_destructor.py, test_149_caja_suministros.py, test_149_actualizacion_completa.py, test_149_paracaidistas_1941.py, test_149_china.py, test_149_menus_rapidos.py y test_149_descarga_parcial.py.
- Cada prueba usa sus propias opciones de fábrica en una carpeta temporal (variable FRENTE_CONFIG): una prueba de red guardaba el último puerto en data/config/opciones.json de quien juega, y unas pruebas heredaban opciones cambiadas por otras.

## 1.4.8, 2026-12-13

### Polonia en la guerra (incidencia 4)

- Cuatro ejércitos nuevos, con armas, vehículos, rangos y nombres de su época (herramientas/datos_polonia.py, que solo añade lo suyo y se puede ejecutar las veces que haga falta):
  - Polonia (1939): fusil Karabinek wz. 29, carabina wz. 98, el Mors wz. 39 como rareza, el fusil ametrallador rkm wz. 28, el fusil antitanque wz. 35 «Ur», la pistola Vis, la ametralladora ckm wz. 30, el lanzagranadas wz. 36; el carro 7TP, la tanqueta TKS, el Łazik, el caza PZL P.11c, el bombardero PZL.37 Łoś, el Bofors de 40 mm, el cañón de 75 wz. 97 y el destructor ORP Błyskawica. No tenía subfusiles de serie ni fusil de tirador: el juego no se los inventa.
  - Polonia en Occidente (Fuerzas Armadas Polacas, con equipo británico): Sherman V, Sherman Firefly, el Hurricane Mk I del escuadrón 303 y el fusil antitanque Boys de Tobruk. Sin Churchill, que el II Cuerpo no usó.
  - Polonia, 1.er Ejército Polaco del Este (con equipo soviético): Mosin y su carabina M44, PPSh, DP-28, T-34-85, IS-2, Yak-9 e Il-2.
  - Alemania (1939-1940): MP 38, MG 34, fusil antitanque PzB 39, lanzallamas 35, Panzer II, Panzer 38(t), Sd.Kfz. 231, Stoewer Kfz. 1, Bf 109 E, He 111, Do 17, Flak 30 y el acorazado escuela Schleswig-Holstein. Sin Panzerfaust, MP 40, Panther ni nada posterior.
- Dieciocho mapas históricos nuevos: Westerplatte, Mokra, Wizna, Varsovia 1939, el Bzura, Kampinos, la batalla de Inglaterra, Gazala, Piedimonte San Germano, Ancona, Bolonia, Falaise y la cota 262, Driel, Breda, Lenino, Kołobrzeg, Siekierki y Charlottenburg en Berlín.
- Cinco campañas nuevas, escritas con la investigación de adjuntos/investigacion_polonia (fuentes polacas e inglesas: IPN, Wikipedia, museos): «Septiembre» (1939), «Los del 303» (la batalla de Inglaterra en Hurricane), «El camino de Anders» (de Tobruk a Bolonia, con Monte Cassino), «La Maza» (Maczek en Falaise, Driel con los paracaidistas de Sosabowski y Breda) y «De Lenino a Berlín» (el 1.er Ejército polaco). Cada una en español, inglés y chino.
- El mod «La resistencia», versión 1.2: campaña «Sesenta y tres días» sobre el levantamiento de Varsovia (de la hora W al paso por las alcantarillas de Mokotów) y cinco mapas nuevos de Varsovia: Wola, el centro, Krakowskie Przedmieście, Czerniaków y Mokotów.
- Escuadras polacas donde estuvieron de verdad: con los británicos en Tobruk en octubre de 1941 (la Brigada de los Cárpatos) y con los soviéticos en el Tiergarten de Berlín el 30 de abril de 1945 (la 1.ª División «Kościuszko»).
- Seis operaciones nuevas (septiembre de 1939, el Bzura, los polacos en 1940 y 1941, el II Cuerpo en Italia, Maczek en 1944 y de Lenino a Berlín): ya son veintiuna.
- El oso Wojtek, de la 22.ª Compañía de Suministro de Artillería, es un secreto de Monte Cassino que se encuentra de oído: gruñe y resopla cuando estás cerca.
- Sonidos nuevos, grabaciones reales CC0 de Freesound: el oso, la campana de alarma de un aeródromo y el clamor de los soldados polacos. Créditos en data/sonidos/packs/real_cc0/CREDITOS.md.

### El ejército chino (incidencia 5, idea de piano777wzy)

- Tres ejércitos nuevos (herramientas/datos_china.py, con las mismas reglas que datos_polonia.py: solo añade lo suyo y se puede ejecutar las veces que haga falta). Las notas de investigación están en adjuntos/investigacion_china/china.md.
  - China (1937-1942), el Ejército Nacional Revolucionario: fusiles Tipo 24 «Zhongzheng» y Hanyang 88, la ametralladora ligera ZB-26, la ametralladora Tipo 24, el Mauser C96 (pistola y, a ráfagas con culatín, el «subfusil»), la Thompson de Shanxi, el manojo de granadas contra los carros y el mortero de 82; la tanqueta CV-35, el Vickers de seis toneladas, el T-26, el caza Curtiss Hawk III, el bombardero Martin 139, el crucero Ning Hai, el Flak 18 de 37 mm y el cañón de montaña Bofors de 75. Sin carabina de dotación ni fusil con visor (el tirador lleva un Tipo 24 escogido) y sin vehículo ligero.
  - China (Fuerza X, Birmania), entrenada y armada por Estados Unidos en Ramgarh: M1917 Enfield, carabina M1, Thompson, Bren, bazuca, M3A3 Stuart, M4A4 Sherman y P-40.
  - Japón (1937-1938), porque el «japon» de serie es el de 1941-1945: Arisaka Tipo 38, ametralladoras Tipo 11 y Tipo 96, el subfusil Bergmann de la infantería de marina, la tanqueta Tipo 94, el carro Tipo 89, el A5M, el G3M y el crucero Izumo.
- El sable dadao es el arma cuerpo a cuerpo de China. Cada ejército puede tener ahora la suya (el hueco «cuchillo» de su lista de armas en naciones.json); los que no la traen usan el cuchillo de siempre.
- Seis mapas históricos: h_shanghai_sihang (el almacén Sihang, 1937), h_taierzhuang (1938), h_changsha (1941-1942, con nieve), h_yenangyaung (1942), h_hukawng (el valle de Hukawng, 1944) y h_myitkyina (1944). Ya son 54 batallas de la Segunda Guerra Mundial y 67 en total.
- Dos operaciones: «Ocho años de resistencia» (Sihang, Taierzhuang y Changsha) y «La carretera de Birmania» (Yenangyaung, Hukawng y Myitkyina). Ya son veintitrés.
- La campaña «Ocho años» (data/campanas/cn_resistencia.json, guion en herramientas/historia/campanas_china.json): seis misiones de 1937 a 1944 con cinco personajes chinos, en español, inglés y chino. Ya son doce campañas de la Segunda Guerra Mundial.
- Sonidos de la nación, entre los 46 nuevos: el clamor de los soldados chinos y la corneta de carga, grabaciones reales CC0.

### Física realista

- Física propia, sin motor externo, determinista y la misma en el juego sin conexión y en el servidor dedicado. Datos en data/datos/armas.json y vehiculos.json, puestos por herramientas/datos_fisica.py (idempotente; hay que pasarla de nuevo después de las herramientas datos_*.py de los ejércitos).
- Balas de verdad (juego/simulacion/balistica.py y armas_sim.py): ya no son rayos instantáneos. Vuelan con la velocidad de salida real de su arma, caen, frenan con el aire según el modelo G1 y se las lleva el viento. El daño baja con la energía que les queda.
- El chasquido de la bala que pasa suena en su punto real: el de máximo acercamiento a tu cabeza. Chasquido si la bala es supersónica; silbido si es subsónica.
- Penetración de materiales: los setos, la vegetación, la madera, las alambradas y la chapa se atraviesan perdiendo velocidad y daño; la piedra, el ladrillo, el hormigón, los sacos terreros, el terreno y el agua paran la bala.
- Blindaje por caras (juego/simulacion/blindaje.py): frontal, lateral, trasero y techo, con su grosor y la inclinación de la plancha frontal. Un impacto muy inclinado o que no llega al grosor rebota sin daño, así que compensa flanquear. La penetración baja con la distancia (salvo las cargas huecas).
- Subsistemas: un impacto que entra puede romper las orugas o las ruedas (inmovilizado), el motor (menos velocidad) o la torreta (gira más despacio). Lo repara el ingeniero; si nadie lo hace, la tripulación lo apaña sola en 35 a 60 segundos.
- Las granadas rebotan según el suelo (más en piedra o metal, menos en barro o nieve) y después ruedan.
- La onda expansiva de las explosiones grandes tumba y empuja hasta 2 metros; las granadas no tumban a nadie fuera de su radio.
- Viento (juego/simulacion/clima.py): un viento por partida que depende del tiempo, cambia poco a poco y tiene rachas en tormenta. Mueve los paracaídas, el humo, las balas, los proyectiles de mortero, artillería y bombas, y los aviones y helicópteros.
- Vehículos de tierra (juego/simulacion/vehiculos_fisica.py) con masa real y pendiente: cuesta arriba aceleran menos y cuesta abajo se embalan. El agarre depende del suelo y del barro; deprisa y girando derrapan un poco y se corrigen solos, sin vuelcos ni trompos. Los choques se reparten según la masa (el pesado empuja al ligero) y los baches y cráteres sacuden la suspensión.
- Las bombas y los obuses hunden cráteres en tierra blanda, que sirven de cobertura.
- La ayuda de puntería y los bots corrigen la caída y el adelanto (balistica.punto_de_mira): apuntan más alto de lejos, por delante del que corre y contra el viento.

### Sonido 3D realista

- Submenú nuevo en Opciones, Sonido y música, «Realismo del sonido 3D», con cada parte por separado: perfil de mezcla (táctico, realista o cintas de guerra), efecto Doppler, agudos que se pierden con la distancia, el oído que sigue la mira y el alabeo del avión, eco realista según el sitio (reverberación por recintos con fundido al cruzar una puerta), ecos de las paredes cercanas, eco grabado en lugares reales (convolución), cabina y blindaje, fuentes grandes y bocas de fuego que apuntan, oclusión según el material, ambientes en su sitio del mundo, fauna que se calla con los disparos, balas que pasan, explosiones por capas, detalles de las armas (cadencia exacta, últimas balas, cañón caliente, casquillos según el suelo) y de los vehículos, pasos en barro, roce de la ropa y cuerpo a tierra, conmoción y pitido en los oídos. Todo activado de fábrica salvo el pitido.
- Ecos de las paredes cercanas (juego/audio/reflexiones.py): tus pasos, tus disparos, el chasquido del bastón (Alt+Q) y las voces de al lado vuelven desde las paredes a menos de 15 metros, según su material. Una puerta abierta es un hueco del que no vuelve nada.
- Ambientes anclados (juego/audio/ambiente_mundo.py): el oleaje en la orilla de verdad, las hojas en las copas, el frente desde donde se combate y la lluvia según dónde estés.
- Eco grabado en lugares reales (convolución): el juego trae cinco respuestas al impulso en data/sonidos/ir. Iglesia: St Andrew's Church; búnker: sala del reactor nuclear R1 de Estocolmo; túnel: Innocent Railway Tunnel de Edimburgo; bosque: Wheldrake Wood de York (las cuatro de OpenAIR, Universidad de York, CC BY 4.0); cabina de los blindados: interior de un ascensor (Freesound, CC0). Autores, cambios y licencias en data/sonidos/ir/CREDITOS.md y en LICENCIAS.md. Donde no hay grabación sigue el eco calculado.
- Seguimiento de cabeza con OpenTrack (juego/audio/seguimiento_cabeza.py), submenú «Seguimiento de cabeza (OpenTrack)»: salida «UDP over network», dirección 127.0.0.1 y puerto 4242, con una webcam o con auriculares con giróscopo. Gira solo el oído, nunca el arma. Desactivado de fábrica. Paquete ya configurado para descargar aparte (OpenTrack 2026.1.0 portable, webcam, móvil Android o app de iPhone, tecla Pausa para centrar y arranque automático con el juego): https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip
- Modo escucha: mantener la tecla 7 quieto y agachado o tumbado baja el ambiente y el combate lejano y sube los pasos, las recargas y los roces cercanos. En el mando no tiene botón de fábrica: se pone en Opciones, Mando, Botones a pie.
- Opciones, Mando, «Vibración del entorno»: el mando vibra con las balas que te rozan (más por su lado), los rebotes en tu blindaje, la onda expansiva, los baches y choques de tu vehículo, el traqueteo del avión antes de la pérdida y un temblor grave cuando un tanque enemigo está a menos de 50 metros. Activada de fábrica.
- 46 sonidos nuevos con grabaciones reales CC0 de Freesound. Los de realismo los añade herramientas/sonidos_realismo.py, con un sonido de respaldo para cada uno: restallido y silbido de las balas, rebotes y penetraciones en el blindaje, casquillos y granadas según el suelo, cascotes, metralla, onda expansiva, suspensión, derrapes, motor que tose, munición que estalla, viento en el fuselaje, fauna, lluvia en el tejado, las hojas y el metal, olas, ropa, cuerpo a tierra, bípode, últimas balas del cargador y cañón caliente. Los otros tres son el clamor y la corneta chinos y una multitud en la orilla. El catálogo de serie tiene ya 382 sonidos. Créditos en data/sonidos/packs/real_cc0/CREDITOS.md.

### Ajustes de sonido instantáneos (foro)

- En el foro avisaron de que el juego se congelaba hasta 50 segundos al cambiar el pack o la ecualización, a veces con un bucle de sonido horrible. Ahora «Pack de sonidos», «Ecualización», su fuerza y los agudos de cada oído del motor estéreo se aplican en segundo plano (Banco.recargar en juego/audio/sonidos.py): unos hilos de trabajo leen, decodifican y ecualizan, y el hilo principal pone las claves poco a poco, cada una con todas sus tomas de golpe. El menú sigue respondiendo y ninguna clave se queda sin sonido.
- La voz avisa al empezar («Cargando el pack...», «Aplicando la ecualización...» o «Aplicando el ajuste de agudos de cada oído...»), cada 25 % si la carga dura más de un segundo («50 % cargado.») y al acabar («Pack cargado.», «Ecualización aplicada.»). Al acabar un pack suena el sonido de aceptar. Vale también al cambiar de perfil y al volver a las opciones de fábrica (App._revisar_sonidos).
- Lo que sonaba en bucle (motores, ambientes) sigue con el sonido anterior hasta que vuelve a empezar: OpenAL no deja borrar un búfer que suena, así que se borra cuando su fuente lo suelta.
- La ecualización es mucho más rápida: usa una FFT de longitud rápida (factores 2, 3 y 5) y el cálculo tarda de 2 a 7 veces menos con la misma curva (menos de 0,5 dB de diferencia). Con el motor OpenAL, el banco guarda las muestras sin ecualizar, así que cambiarla ya no vuelve a leer el disco; el motor estéreo sí las relee, pero en segundo plano.
- El arranque es más rápido: cada carpeta de sonidos se lee una sola vez (os.scandir) y OpenAL ya no guarda una segunda copia de cada sonido (unos 270 MB menos).
- «HRTF binaural», «Motor de sonido» y «Salida del sonido 3D» siguen aplicándose al volver a abrir el juego.
- Herramienta nueva para desarrolladores: herramientas/medir_opciones_sonido.py cronometra cada opción de Opciones, Sonido y música (y de sus submenús) con el motor de verdad y sin sonar: lo que tarda en el hilo principal, lo que deja en segundo plano y el fotograma más largo. Usa unas opciones temporales y no toca las tuyas.

### Un solo disparo por toma (foro)

- En el foro avisaron de que el MP 40 y el StG 44 sonaban a ráfaga con un solo tiro y de que en automático las ráfagas se superponían. Desde la 1.4.8 el juego hace sonar una toma por disparo, a la cadencia del arma, así que cada toma tiene que ser un solo disparo.
- 124 grabaciones del pack real (data/sonidos/packs/real_cc0) y de los packs reales de los mods se han recortado a un solo disparo, con su cola de eco (recetas de herramientas/sonidos_cc0; créditos al día en cada CREDITOS.md).
- Grabaciones nuevas, también CC0 de Freesound, para la Bren, la M60 y la Tipo 99.
- 13 ametralladoras del pack «Sonidos generados» (el de serie, data/sonidos/serie) sonaban como una ametralladora retro de 8 bits: arregladas.
- Grabaciones que eran voces en vez de sonidos (foro, tyrion-lannister), encontradas buscando tramos de habla en todas las grabaciones reales: el disparo del PTRD (que usan también el «Ur», el PzB 39 y el Boys) era su autor diciendo en finlandés el nombre del Lahti L-39, y ahora es un disparo real del calibre .50; una de las tres tomas de la Browning M1919 era el «eh» de un locutor, y se ha quitado; en el mod «La resistencia», una toma del cóctel molotov era alguien diciendo la palabra; y en el mod de Corea, los cañones del MiG-15 eran una ráfaga con un hombre hablando debajo, y ahora son un disparo suelto de un cañón automático de 30 mm. Las tomas quitadas están en herramientas/sonidos_cc0/descartados/voces_148.

### Minas antipersona (foro)

- El ingeniero lleva minas antipersona en la ranura 4, detrás de la antitanque (data/datos/clases.json). En la Segunda Guerra Mundial, cada ejército la suya: la mina S 35 alemana (la «Bouncing Betty» de los aliados), la M2 saltadora estadounidense (también los marines y la Fuerza X china), la POMZ-2 soviética (también el 1.er Ejército Polaco del Este) y una genérica para el resto de ejércitos. En Vietnam, el ingeniero también lleva la genérica en esa ranura.
- Saltan cuando un enemigo a pie la pisa o tropieza con el cable; los vehículos no las activan, ni los compañeros. Usan la lógica de minas antipersona que ya había (armas_sim._mina_antipersona). Cuentan para el límite de seis minas puestas y el detector de minas las encuentra.
- Las pone herramientas/datos_minas.py (idempotente; va después de datos_segunda_guerra.py, datos_polonia.py y datos_china.py, que reescriben naciones.json).

### Teclas

- La tecla 6 es ahora «Arma o ranura 6» (arma_6), porque las clases pueden tener 6 armas y el ingeniero las tiene.
- El modo escucha pasa a la tecla 7, mantenida.
- En el editor, las clases admiten 6 ranuras (editor/modelo.py y editor/plantillas.py).
- teclas.html, teclas_en.html y teclas_zh.html, al día.

### El tabulador, solo a tiro (foro)

- Opción nueva en Opciones, Juego y ayudas, junto a «Ayuda de puntería»: «El tabulador solo elige enemigos a tiro de tu arma» (juego.tab_solo_a_tiro, desactivada). Con ella, Tab solo pasa por los enemigos a los que llega el arma que llevas en la mano.
- Si no hay ninguno a tiro, lo dice: «Hay 3 enemigos a la vista, pero ninguno a tiro: tu arma llega a 50 metros».

### Estadísticas más claras (foro)

- Donde decía «bajas» y «caídas» ahora dice «enemigos abatidos» y «caído N veces»: en el marcador (M y Mayúsculas + M), en el resumen al acabar la partida y en el perfil.

### Motor

- Escuadras de otro ejército dentro de un equipo: en la ficha del mapa o en el guion de la misión, equipos.X.aliados = [{"nacion": ..., "proporcion": 0.3}]. Esas escuadras llevan sus armas, sus nombres y rangos, su grito y, si las hay, sus voces. La escuadra del jugador es siempre de su ejército. El soldado guarda su nación (Soldado.nacion, «nac» en la instantánea) y Simulacion.nacion_de la da.
- Plantilla de misión nueva «Intercepción aérea»: derribar aviones y aguantar el ataque. Las fichas aceptan «escuadrillas» (aviones de más junto a la pista de cada equipo).
- Los secretos de un mapa pueden tener «sonido»: suena desde su sitio cuando estás a menos de 60 metros, y al encontrarlo.
- Voces de un ejército en su idioma, sea cual sea el del juego, en data/voces/nacionales/<nación>_<n>/ (para las voces en polaco que prepara la comunidad). Los mensajes de radio de un soldado usan su voz nacional si tiene esa frase.
- Un vehículo con valor vacío en la ficha («tanque": "") ya no se pone, aunque el ejército lo tenga. El guion de una campaña puede cambiar los vehículos y los aliados de una sola misión («vehiculos» y «aliados»).
- herramientas/crear_campanas.py conserva las traducciones de otros idiomas que ya estén en data/campanas (el chino) mientras el texto español no cambie.
- La nieve se puede elegir como clima de una misión en el editor (editor/modelo.py, CLIMAS).
- Los nidos de ametralladora, los jeeps y los antiaéreos de los bots ya no disparan a los carros: sus balas rebotarían (juego/ia/bots.py).

### Idiomas

- Chino simplificado, aportado por la comunidad (peticiones de cambio 2 y 3 de gxmygm-stack): catálogo completo, las campañas, los mods, los siete manuales, los LEEME y README_zh.md. Un Windows en chino arranca el juego en chino.
- Lo que falte en un idioma sale en inglés, no en español; el español es el origen y siempre está completo (i18n.cadena y i18n.de_dict). Vale para los textos, las campañas, las frases de voz, los retos, el glosario, los manuales y los LEEME de los mods.
- Documentación en inglés: los siete manuales (manual_en.html, teclas_en.html...), CHANGELOG_en.md, CONTRIBUTING_en.md, los LEEME_en.txt de cada carpeta y docs/mods_en.md, packs_en.md, traducir_en.md y HELP_en.md. Y en chino, CONTRIBUTING_zh.md.
- Traducidos al inglés los nombres que entraron con la petición 3: rangos, personajes de campaña, zonas de los objetivos y «Bot {n}».
- Inglés: «Cambiar de arma solo al quedarte sin munición» decía «only when out of ammunition»; ahora «automatically when you run out of ammunition».
- herramientas/verificar_docs.py no mira los nombres de teclas de los manuales traducidos (que los escriben en su idioma), pero sí sus enlaces.
- Correcciones del chino (petición de cambio 6 de gxmygm-stack): puntuación de la información de los mods y finales de las licencias.
- Separadores traducibles (petición de cambio 7 de gxmygm-stack): los estados de los mods, los sufijos de época de las guerras y los separadores de los menús pasan por el catálogo.
- herramientas/i18n.py recoge ahora las tablas GRUPOS y ERAS (las épocas) y las tarjetas de los mods (nombre, descripción, autor y licencia de cada mod.json, aunque el mod esté desactivado), que antes salían en español también en inglés.

### GitHub

- Plantillas de incidencias (fallo, mejora, sonidos o voces, traducción) y de petición de cambio, con el enlace de donación, como en Puerto Bravo. CONTRIBUTING explica en los tres idiomas que las colaboraciones con código se agradecen y que las peticiones hechas con IA que no traen código se cerrarán.

### Pruebas

- test_148_idiomas.py (el respaldo en inglés, los catálogos completos y que cada manual y LEEME tenga su traducción) y test_148_polonia.py (los ejércitos, las escuadras aliadas, la intercepción y los secretos que suenan).
- test_149_fisica.py (balística, penetración, blindaje, subsistemas, granadas, onda expansiva, viento y vehículos), test_149_audio.py (el realismo del sonido 3D, los ecos, OpenTrack y el modo escucha) y test_149_china.py (los tres ejércitos, los mapas, las operaciones y la campaña).
- test_149_ajustes_rapidos.py (la ecualización rápida e igual que antes, la carga en segundo plano con sus avisos y que ningún sonido se quede sin búfer) y test_149_foro.py (las minas antipersona del ingeniero, la opción del tabulador y las estadísticas).
- compilar.py borra después de las autopruebas todo lo que la compilación nunca copia (las autopruebas dejaban tres repeticiones de partida en data/repeticiones) y se para si queda algún archivo personal o de las pruebas antes de crear el ZIP (comprobar_limpio).

## 1.4.7, 2026-12-12

### Los bots ya no estrellan los vehículos (foro)

- Medido con herramientas/jugar_automatico.py (que ahora cuenta choques y roces por vehículo y por contra qué, y acepta --semilla): en 8 partidas iguales de 15 minutos, de 938 choques de vehículos de tierra y barcas a 7 (de unos 1,7 por minuto conducido a 0,03), y los bots capturan más banderas.
- Los conductores miran delante (más lejos cuanto más deprisa): frenan, prueban a desviarse 20, 40, 60 o 90 grados, frenan en las curvas cerradas, siguen al vehículo que va delante y ceden el paso en los cruces. Para desatascarse dan marcha atrás despacio y solo si hay sitio detrás, y luego rodean (bots._conducir, _hueco).
- Las rutas de los vehículos ven los árboles y rodean los obstáculos grandes, y no cortan esquinas (navegacion.paso_campo_recto). Los tanques aplastan también abetos y bambú.
- Arreglado: un helicóptero que rozaba un árbol o un tejado al posarse recibía daño en cada instante y se destruía en menos de un segundo. Ahora se para y sube un poco, sin daño.
- Los helicópteros de los bots despegan en vertical, vuelan por encima de lo que tienen delante (relieve, tejados y copas), eligen un sitio llano y despejado para posarse y bajan despacio; el de transporte espera a la tropa en la base y la lleva a la bandera, y ya no hace eses junto a ella.
- Pruebas en test_147_bots_conducen.py.

### Domingo en Pearl Harbor (foro)

- Misión suelta nueva, «Domingo en Pearl Harbor» (data/misiones/09_domingo_en_pearl_harbor.json): el 7 de diciembre de 1941, con los marines, en los Bofors de la fila de acorazados. Los aviones japoneses (Zero, Val y Kate) despegan de una pista en un islote de la bahía y vuelven a salir al derribarlos; los marines bots también manejan los cañones. Objetivos: llegar a la fila de acorazados, proteger el acorazado Arizona cinco minutos, derribar seis aviones y aguantar dos minutos más. Comprobada en simulación (se gana derribando aviones). Pruebas en test_147_pearl_harbor.py.
- Los nombres de objetivo de las misiones sueltas («el acorazado Arizona») se traducen (modos._nombre_objetivo).

### El inglés, completo (foro en inglés)

- La herramienta de traducción no recogía muchos textos que el juego dice: los nombres de banderas y pueblos de los mapas y de las campañas, los secretos y las zonas de los mapas, las quince operaciones enteras, las habilidades del comandante, la progresión de armas, los nombres de la guerra dinámica, los paisajes del generador, los nombres de objetivo de las misiones y los trozos de los mensajes de error («Ha ocurrido un error al…»). Ahora los recoge todos (herramientas/i18n.py) y están traducidos: el catálogo inglés pasa de 4.216 a 4.803 textos, sin ninguno sin traducir. Gracias a sandon, del foro de audiogames.net, cuyo catálogo completado ha servido para rellenar parte.
- Los nombres de las banderas y de los secretos se traducen al generar el mapa: en inglés se decía «The enemy has captured El astillero». Los nombres de operación generados se traducen por partes («Operation Hammer of Dawn»).
- Cambiar el idioma en Opciones se aplica en el momento (foro: tras cambiarlo seguían saliendo menús en español hasta reiniciar).
- Las licencias y créditos tienen versión en inglés (LICENSES_en.md), que el juego muestra cuando se juega en inglés.
- Comprobado recorriendo en inglés todas las pantallas y dos partidas: de 2.490 frases distintas no queda ninguna en español salvo nombres propios y mensajes del propio Windows.

### Puntería de lejos, el Garand y la M60 (foro: Def-Leppard)

- Arreglado: la ayuda de puntería apuntaba siempre a 1,2 metros del suelo, la altura del pecho de alguien de pie. A un enemigo tumbado (pecho a 0,25) la T dejaba la mira casi un metro por encima, y de lejos no se le acertaba nunca aunque sonara el «fijado». Ahora apunta al pecho según la postura, como lo cuenta la simulación (ALTURA_PECHO).
- El «fijado» ya no engaña de lejos: además del margen de las opciones, la mira tiene que estar a menos de metro y medio del blanco a su distancia (a 300 metros, 0,3 grados). Antes sonaba con la mira a 13 metros del blanco.
- Tu bala se oye donde pega aunque caiga lejos (hasta 500 metros), para saber si te quedas corto o te pasas: antes los impactos solo se oían a menos de 70 metros de ti, y un fallo lejano no sonaba. Opción en Sonido.
- El «ping» del peine del M1 Garand se oye cada vez que se vacía: la recarga automática empezaba en el mismo instante y lo tapaba, y solo se oía al gastar toda la munición. Ahora suena más fuerte y la recarga espera a que acabe.
- La M60 de la puerta del Huey se oye: al disparar desde tu vehículo, el motor y el viento se apartan un momento (a un 60 %) y tu disparo suena más fuerte. Entre el rotor y el viento no se sabía cuándo se disparaba.
- Los packs pueden dar un sonido a un arma concreta: cerrojo_<arma>, recarga_<arma>, vacio_<arma> o disparo_<arma> (por ejemplo cerrojo_mosin_nagant.ogg), con sus tomas; el juego los encuentra solos al cargar el pack (Banco._claves_por_arma, Banco.de_arma). Explicado en la guía de packs.

### El progreso de las campañas ya no se pierde (foro)

- Arreglado: el progreso de las campañas, sus medallas, las misiones cumplidas del perfil y la última nota del laboratorio de sonido se borraban cada vez que se volvía a abrir el juego. Se guardaban bien al ganar cada misión, pero al leer las opciones al arrancar se tiraban las claves del perfil que no estaban entre sus valores de fábrica, y el siguiente guardado las borraba del archivo. No era la actualización ni la forma de cerrar. Ahora el perfil conserva todo lo que el juego apunta (config.CONSERVAN_TODO) y «campanas», «medallas» y «misiones_hechas» tienen valor de fábrica. Lo ya perdido no se puede recuperar.

### El idioma se elige solo (como Puerto Bravo)

- La opción de idioma vale «Automático» de fábrica: en cada arranque se mira el idioma de Windows (GetUserDefaultUILanguage). Cualquier variante de español (es, es_ES, es_MX, es_US, es_419...) arranca en español; un idioma que el juego tiene traducido arranca en él (la variante exacta, como pt_BR, o la de su idioma); y si no está, en inglés (i18n.elegir).
- Los idiomas no se apuntan en ningún sitio: son las carpetas de data\idiomas (y de los mods) con su textos.json. Una carpeta nueva se encuentra y se elige sola, y sale con su nombre en su lengua aunque no traiga idioma.json (tabla i18n.NOMBRES_IDIOMAS).
- En Opciones, General, y en el asistente de la primera vez, el idioma ofrece «Automático, el de Windows» además de cada idioma. Quien ya había elegido uno lo conserva.
- Las pruebas fijan el español con FRENTE_IDIOMA, para que pasen igual en un Windows en inglés.

### Saber si el blanco está a tiro (foro)

- Al elegir blanco con Tabulador se dice «a tiro» o «fuera de alcance: tu arma llega a…». Mientras se apunta, «Blanco a tiro» y «Blanco fuera de alcance» al cruzar el alcance del arma (con margen para que no se repita en el borde); fuera de alcance el tono de puntería suena más grave y no suena el «fijado». Opción en Avisos, «Decir si tu blanco está a tiro».

### Quién sube a tu vehículo (foro)

- Cuando alguien sube a tu vehículo o se baja, la voz dice quién y a qué asiento, o que ha saltado: antes solo sonaba la puerta y había que cambiar de asiento para saber si la escuadra estaba dentro. Opción en Avisos, «Decir quién sube a tu vehículo».

### Posar el helicóptero (foro)

- Por debajo de 30 metros se dice la altura cada 5 metros al bajar; por debajo de 12, qué hay debajo y si se puede posar (agua, demasiada pendiente, demasiado deprisa, o «puedes posarte»), con las mismas reglas que la simulación. La I lo dice también en vuelo.
- Arreglado: en el helicóptero sonaba sin parar la alarma de pérdida de los aviones (quieto en el aire va despacio) y «¡Suelo! ¡Sube!» en cada bajada normal. Ahora no hay alarma de pérdida y el aviso de suelo solo salta si baja tan deprisa que se estrellaría.
- Al saltar del helicóptero se dice «Saltas del helicóptero» en vez de «del avión».

### El menú que se movía solo (foro)

- Arreglado: con mando, un menú podía subir o bajar sin parar sin dejar hablar al lector. La palanca izquierda empujada al acabar una partida movía el menú de campañas nada más abrirse, y al desconectarse el mando principal teniendo otro conectado se quitaba el que no era y la palanca se quedaba «empujada» para siempre. Ahora, al volver de una partida, el menú espera a que la palanca vuelva al centro; al desconectar se quita el mando que se ha ido y se olvida lo pulsado; si la palanca sigue inclinada más de unos cinco segundos se para y se avisa; y al cambiar de ventana se olvidan las teclas y la palanca y se corta la repetición de teclas.

### Los tutoriales se entienden desde el primer momento (foro)

- Al empezar un tutorial se aparece solo en la base (en el de desembarco, en la lancha), cuando termina la presentación: antes se abría el menú de aparición, con su «Aparecer en: Base de Aliados, 1 de 8», y quien empieza no sabía que tenía que bajar hasta «Aparecer» y pulsar Intro, así que el tutorial no arrancaba (Juego._aparecer_tutorial, campo «aparecer_en» del tutorial).
- La presentación dice qué tutorial es y cómo funciona («te daré una sola orden cada vez…») en vez de «Entrenamiento libre».
- La instrucción del paso ya no se pierde: si un aviso urgente vaciaba la cola de la voz antes de decirla, el tutorial se quedaba callado. Ahora se vuelve a pedir hasta que se oye (Tutorial._vigilar_instruccion).
- Arreglado: al aparecer en cualquier partida local sin comandante (entrenamiento, tutoriales), el juego pedía el puesto de comandante por su cuenta y decía «La radio del comandante no está disponible en este modo» con un pitido de error, cortando lo que se estaba diciendo. Ahora, si lo pide el juego y no hay comandante, calla.
- En un tutorial, el menú de aparición (al reaparecer) explica cómo se usa, con teclado o con mando, y no se dicen los eventos del día.
- Ningún mensaje se pierde (foro): lo que interrumpe (la respuesta a una tecla, un aviso urgente) ya no vacía la cola de la voz, y si corta a medias un mensaje que no era respuesta a una tecla (un objetivo, un paso del tutorial, un aviso), ese mensaje se vuelve a decir justo después, sin repetirse en el historial (Voz._rescatar_cortado). Solo la tecla de callar lo quita todo.
- La radio grabada del cuartel ya no suena encima del lector: si el lector está hablando, espera a que termine; y la presentación de la partida espera a que acabe la radio de inicio (antes sonaban a la vez).
- Mientras habla el lector, los efectos y la radio bajan durante todo el mensaje (antes, solo los 4 primeros segundos).
- Pruebas nuevas en pruebas/test_146_mando_tutorial.py.

### Sin esperas entre mensajes

- El juego suponía un lector lento (15 caracteres por segundo) y esperaba ese tiempo antes de decir el siguiente mensaje: con un lector rápido había silencios, y al empezar un tutorial la primera orden tardaba unos 25 segundos. Nueva opción «Ritmo de tu lector de pantalla» (lento, normal, rápido o muy rápido; de fábrica, rápido, 30 caracteres por segundo). Quedarse corto no pierde nada: lo que no interrumpe se pone en cola en el propio lector. Con la voz de Windows se usa su velocidad.
- Al empezar un tutorial, la presentación es corta («Tutorial 1. Moverse y orientarse, a pie…»), apareces en cuanto empieza a decirse y «Apareces en…» va detrás sin cortarla: la primera orden llega a los 6 o 7 segundos.

- Un mensaje que cortas tú pulsando una tecla ya no se repite después: al pulsar la Q nada más oír «Pulsa la Q», la instrucción volvía a sonar aunque ya la hubieras cumplido. Solo se repite lo que corta una emergencia del juego («¡Granada!»), y una vez como mucho: el rumbo que se dice al girar con las flechas cortaba el paso 1 y lo volvía a poner en cola con cada flecha. Y al cumplir un paso del tutorial, su instrucción se retira de la cola si aún no se había dicho (Voz.retirar).
- El radar automático (Opciones, Avisos; el perfil «Primera vez» lo pone cada 20 segundos) calla si no hay nadie (antes repetía «Sin contactos» cada vez), espera su turno sin cortar lo que se está diciendo y no suena en los tutoriales.

- Al completar un tutorial se abre un menú: pasar al siguiente, seguir practicando ahí o volver a la lista de tutoriales (con los hechos marcados). El último da la enhorabuena si están todos hechos y ofrece ir al menú principal (tutoriales.menu_final). En la pausa de un tutorial, «Volver a los tutoriales» encima de «Abandonar la partida». Pruebas en pruebas/test_147_fin_tutorial.py.

### Granadas como las de verdad (foro: Def-Leppard)

Datos del manual de granadas del Ejército de EE. UU. (FM 3-23.30) y de las fichas de cada modelo.

- Alcance real según la postura: de pie, el de cada granada (Mk 2, 30 metros; M26, 40; de mango alemana, 40; F-1, 35; Mills, 27; SRCM 35, 25...); agachado, el 80 %, y tumbado, la mitad. Antes todas salían a 17 m/s y llegaban a unos 19 metros.
- Con un blanco elegido, la granada va hacia él en arco de 40 grados, con un error realista; si está fuera de alcance, se dice con la distancia y no se gasta. Sin blanco, cae delante: a tres cuartos del alcance mirando al frente, más lejos o más cerca según la mira (armas_sim._lanzar_granada, campo «alcance_lanzamiento»).
- Al elegir un blanco al que llegas se dice «a tiro de granada», y al caer tu granada se dice a cuántos metros del blanco o de ti ha quedado; su caída se oye aunque esté lejos.
- Espoletas y radios reales: Mk 2 y M26, 4,5 segundos; Mills, 4; F-1, 3,8; la SRCM 35 italiana estalla al tocar el suelo («impacto»). La M26 hiere a 12 metros y la Mk 2 y la F-1, a 10.
- La granada rueda un poco al caer, más cuesta abajo; contra una pared se queda al pie.
- El parapeto de los nidos y emplazamientos fijos para la metralla de fuera (25 %); si la granada cae dentro, hace más daño (130 %).
- La granada de 40 mm del M79 se arma a los 14 metros: más cerca golpea sin estallar, y se avisa.
- Si tu propia granada cae muy cerca, se avisa como tuya («¡Tu granada ha caído muy cerca!»).
- Los bots lanzan sus granadas hacia su enemigo con el mismo cálculo.

### Tutoriales para manejarlo todo, en orden

- Doce tutoriales numerados y agrupados (a pie, en tierra, en el aire, en el mar y la batalla); al completar uno se dice cuál es el siguiente.
- Nuevos: «Tus armas y las granadas», «Armas fijas: el nido y el antiaéreo», «Bombardear desde el avión», «Helicópteros: el Huey y el Cobra» (en la guerra de Vietnam) y «El destructor» (empiezas en su puente). Todos con su texto para mando y comprobados con el robot de tutoriales.
- Los tutoriales pueden elegir los ejércitos («naciones»), empezar a bordo de un vehículo («empieza_en») y reponer las granadas («reponer_granadas»); los pasos cuentan desde que empiezan (Tutorial.nuevo).
- Arreglado (foro): el paso de la granada que no llega pedía la diana de 45 metros, que está a un lado de la base y no sale con Tabulador (solo se eligen blancos de delante). Ahora es la de 60 metros, que está delante, y el paso dice cómo acercarse: encararla con la T, avanzar con la W y volver a elegirla hasta oír «a tiro de granada».
- Arreglado (foro): lo que piden los tutoriales se encuentra. Revisados los doce, paso a paso, con lo que se oye en la lista de la B y con el Tabulador al aparecer:
  - La lista de la B tenía solo los seis vehículos libres más cercanos; en una base hay más y el obús o el nido se quedaban fuera. Ahora también salen todos los que hay a menos de 150 metros y el más cercano de cada clase.
  - Los pasos dicen el nombre con el que sale cada cosa en la lista: «Obús M2A1 de 105 milímetros» (antes, «la pieza de artillería»), «Nido de ametralladora estadounidense», «Cañón antiaéreo Bofors de 40 milímetros», «Jeep Willys MB», «M4 Sherman» (antes, «un tanque») y «P-51 Mustang». En el desembarco, «elige la playa más cercana» (hay nueve «La playa»).
  - El entrenamiento y los tutoriales ponen un nido de ametralladora en tu base: el único del campo de instrucción estaba en una bandera, a 365 metros (Entrenamiento.poner_nido).
  - Al aparecer en la base del entrenamiento se elige un punto desde el que las dianas de 15, 30, 60 y 120 metros quedan delante, a la vista y a más de 10 metros: desde algunos puntos del anillo de la base la de 15 quedaba a un lado o pegada y el Tabulador no la daba (Entrenamiento.aparicion_buena).

### El blanco que se esconde (foro)

- Si el enemigo que tienes elegido deja de verse (casi siempre porque se agacha o se tumba al oír tus tiros, y de lejos ya no se le ve: de pie se ve hasta 260 metros, agachado hasta 170 y tumbado hasta 70), el juego lo dice. Antes el tono de puntería saltaba en silencio a otro blanco y parecía derribado sin el sonido de baja, y luego el Tabulador lo volvía a encontrar en el mismo sitio. Ahora el tono calla, el blanco se conserva y, si vuelve a asomar, se avisa «Tu blanco vuelve a verse» (PantallaJuego._estado_blanco). Prueba nueva en pruebas/test_147_blanco_oculto.py.

### El cañón antiaéreo suena como uno de verdad

- Sonido nuevo: disparos sueltos de un cañón automático real, el Mk 46 de 30 milímetros (grabación del Gobierno de Estados Unidos, dominio público), cada uno con su eco. Antes era una grabación antigua de película, apagada, y dos de sus tres tomas traían dos y tres disparos: como el juego hace sonar una toma por disparo, las ráfagas se pisaban.
- Cadencia real: el antiaéreo de 40 milímetros, como el Bofors, dispara 2 veces por segundo (unos 120 por minuto), no 4; cada proyectil hace más daño (110 en vez de 60; a vehículos, 130 en vez de 70), así que contra los aviones rinde parecido. El M42 Duster lleva dos cañones de 40 milímetros y dispara 4 por segundo («canon_antiaereo_doble»).

### Perfiles y actualizaciones (foro)

- Los perfiles dicen lo que cambian de los controles: «Ciego con experiencia» hace correr siempre (Mayúsculas para andar), y «Una mano» y «Temblor» ponen los modificadores pegajosos. Quien los elegía en el asistente no sabía por qué su soldado corría siempre o por qué oía «Control pegado para la siguiente tecla». Las descripciones y el manual lo explican, con dónde se cambia.
- La primera vez de cada sesión que suena «… pegado para la siguiente tecla», el juego explica que son los modificadores pegajosos y dónde se quitan.
- Actualizador: la versión nueva tiene 3 minutos para confirmar que arranca, en vez de 1. La primera vez que se abre, el antivirus puede revisar sus más de 500 MB y tardar más del minuto; entonces se volvía a la versión anterior y el juego pedía actualizar otra vez (ESPERA_SALUD). Vale para las actualizaciones que haga esta versión en adelante.

### Helicóptero

- En los últimos 12 metros el helicóptero baja despacio solo (3 m/s): mantener «bajar» lo posaba a 8 m/s y se estrellaba, y había que dar toques.

## 1.4.6, 2026-12-12

### Los tutoriales con mando (foro: Byron Aguilar)

- Quien juega con mando oye cada paso de los tutoriales con los botones de su mando, con sus nombres (Xbox, PlayStation, Nintendo o por posición) y con los botones que tenga asignados en Opciones, Mando; las palancas y los gatillos siguen el esquema elegido (zurdo, una mano, cruceta). Las acciones que no tienen botón propio se explican con la lista de todas las acciones. Se usa el texto del mando cuando lo último que se ha tocado es el mando, y el del teclado cuando es el teclado (App.con_mando, Mando.t_uso); si alguien cambia a mitad, el paso se repite con el bueno al pedirlo.
- Todos los pasos se pueden hacer con el mando: cambiar de arma con el botón de siguiente arma cuenta para el paso de «saca la pistola», y girar y frenar el jeep con la palanca cuenta para el paso de conducir.
- Al empezar un tutorial con mando se dice cómo repetir el paso (botón Vista y cruceta izquierda) y dónde está «Pedir una pista».
- El asistente de vuelo obedece al mando: cada empujón de la palanca a un lado cambia el rumbo deseado 15 grados y hacia delante o atrás la altura 25 metros, como las flechas; antes, con el asistente puesto, el mando no hacía nada.
- «Abandonar el cuerpo» elegido en la lista de todas las acciones se hace a la primera (elegirlo ya es la confirmación), y el aviso de «pulsa otra vez F11» no nombra la tecla a quien juega con mando.
- La ayuda de botones dice que el estado se oye con el botón Vista solo.
- Pruebas nuevas en pruebas/test_146_mando_tutorial.py.

## 1.4.5, 2026-12-12

### Armas con su cadencia y su nombre reales (foro: Def-Leppard y tyrion-lannister)

- La cadencia de las armas automáticas era más baja que la real: la simulación avanza a pasos de 1/30 de segundo y el disparo siguiente contaba desde el paso en que salía el anterior, así que la MG 34 (840 por minuto, uno cada 2,1 pasos) disparaba uno cada 3 pasos, 600 por minuto, y la MG 42 bajaba de 1.200 a 900. Ahora, con fuego seguido, se cuenta desde la hora exacta en que tocaba el disparo (armas_sim._siguiente_disparo) y la cadencia media es la del arma.
- Cadencias y cargadores revisados con los históricos: MG 42 1.200 por minuto (antes 1.080), ametralladora ligera Tipo 99 810 (450), Tipo 92 450 (420), carabina M2 750 (540), Bren 510 (480), DShK 600 (540), Maxim M/32-33 840 (660); peines de 20 de la Breda 37 (40), MAC 50 de 9 balas y High Standard HDM de 10.
- Cada nido lleva su ametralladora: el nido Vickers montaba una Besa de tanque, el Maxim una DT, el estadounidense y el de M60 una M2 del calibre 50 y el italiano una Breda 38 de tanque. Ahora Browning M1919, Vickers, Maxim 1910, M60 y Breda 37.
- Las ametralladoras de los nidos y emplazamientos refrigeradas por aire se recalientan: unos 150 disparos seguidos y el cañón se pone al rojo; no dispara hasta que se enfría (unos 15 segundos). Se avisa al 80 % («dispara en ráfagas cortas»), al rojo y al enfriarse. Las refrigeradas por agua (Maxim, Vickers, MG 08, Browning M1917) aguantan casi sin límite, como las de verdad (campo «refrigeracion» de armas.json).
- Los tutoriales daban armas genéricas («Fusil de precisión», «Pistola»): el campo de instrucción no tenía ejércitos. Ahora es estadounidense contra alemán, con armas y vehículos reales (Garand, Thompson, Willys, Sherman, P-51...).

### Puntería y mando (foro: Def-Leppard)

- Con mando, a pie no había forma de encarar el blanco: la T del teclado no tenía botón. Ahora cruceta arriba elige el siguiente enemigo a la vista y te gira hacia él, subiendo o bajando la mira a su altura (opción «Al elegir blanco con la cruceta, encararlo», mando.encarar_al_elegir, de fábrica activada). Sin blanco, la mira vuelve a la horizontal; la T del teclado hace lo mismo.
- La palanca derecha sube y baja la mira, pero no decía cómo quedaba: al soltarla dice «mira 12 grados arriba» o «mira horizontal», igual que las flechas del teclado. En una torreta, el ángulo del cañón.
- Dejar a un enemigo herido grave en el suelo sonaba como una baja y no se decía nada. Ahora se dice «Enemigo herido grave en el suelo: todavía no está muerto»; la baja sigue diciéndose con su nombre.

### JAWS (foro: tyrion-lannister)

- Con JAWS, las flechas no giraban dentro de la partida y el juego decía el rumbo sin parar: JAWS captura las flechas con su gancho de teclado y las reenvía pulsadas y soltadas una y otra vez. Ahora, solo cuando la voz sale por JAWS: (1) el juego pone su propio gancho de teclado de bajo nivel (WH_KEYBOARD_LL, juego/interfaz/gancho_jaws.py), que Windows llama antes que el de JAWS por ser el último; solo mira qué flechas están abajo de verdad (descarta las reenviadas, marcadas LLKHF_INJECTED) y deja pasar todas las teclas, así que JAWS sigue igual; (2) como respaldo, si JAWS se pone delante, las pulsaciones relámpago se dan por mantenidas mientras siguen llegando (teclado.RetencionLector); (3) el rumbo y la altura de la mira se dicen al parar de verdad, no en cada repetición. Con NVDA, Narrador o la voz de Windows no se instala nada. Con otro lector que haga lo mismo se puede activar en Opciones, Controles y automatismos, «Flechas reenviadas por el lector de pantalla».

### Realismo del combate (foro: tyrion-lannister, Geralt de Rivia y Def-Leppard)

- El compañero que tenías al lado gritaba «¡Contacto!» en cuanto alguien de tu equipo veía a un enemigo, aunque estuviera a cientos de metros y él no viera nada. Ahora solo grita quien tiene al enemigo a 150 metros como mucho.
- Varios compañeros pidiendo sanitario a la vez se decían todos seguidos (lo marcó vigilar_voz en «La última trinchera»): ahora el lector lo dice una vez cada 5 segundos, y el grito sigue sonando desde cada uno.
- Un vehículo de tierra de un bot que se atascaba (los camiones de suministro, sobre todo, en una cuesta o contra un edificio) dejaba al conductor sentado para siempre; si era jefe de escuadra, sus hombres lo esperaban con «seguidme» y nadie iba a por la bandera del centro: la partida se quedaba en tablas. Ahora, con 20 segundos atascado (contados con el reloj de la simulación), se baja y sigue a pie (Comandante._atascado). En el campo de instrucción, 10 partidas de bots seguidas terminan todas; antes, 2 de cada 11 se quedaban en tablas.
- En las misiones de rescate, sabotaje, infiltración y demás, las banderas se capturaban y se anunciaban aunque no pintaran nada. Ahora una misión solo tiene banderas si algún objetivo es tomarlas o defenderlas; si no, los puntos del mapa son lugares, y la O dice que la K da el objetivo.


### Munición (foro: «disparo, recargo y la munición sigue igual»)

- Las cajas de munición de la base (50 m) y de las banderas propias (18 m) reponían un cargador de cada arma y una granada cada 2 segundos, sin decir nada: tirabas una granada o recargabas junto a la base y al momento volvía a estar todo, como si la munición no bajara. Ahora reponen un cargador cada 4 segundos y una granada, mina, carga o cohete cada 10, empiezan a contar al llegar, y se dice al empezar («Caja de munición de la base: vas recuperando munición») y al acabar («Munición completa»), con el sonido de la munición (Simulacion._reponer_en_caja).
- El tope de las granadas al reponer era el del arma (4) y no el de la clase: el reconocimiento, que lleva una, acababa con cuatro. Ranura.tope, Ranura.maximo y Ranura.reponer() (juego/simulacion/entidades.py) son ahora la única forma de reponer: cajas, suministros del comandante, equipo de los caídos y caja del médico.
- Los suministros del comandante decían «Repartes munición» a quien la recibía, y el equipo de un caído decía dos frases. Ahora todos usan el evento «reabastecido» con su aviso.

### Sonido

- La BAR (y las armas de los mods que usan su sonido) sonaba como una voz que dice «five»: era una grabación de película de los años 30 a 60 (craigsmith, «R12-04-Browning Machine Gun»). Ahora usa la grabación del .308 (Christian.Combrinck, CC0), un 5 % más grave y de 0,9 segundos. Créditos actualizados.
- Bombas: al soltarla, el piloto oía el silbido de la bomba dentro de la cabeza y los de tierra lo oían arriba, en el avión; el silbido que sigue a la bomba al caer solo llegaba a los enemigos. Ahora el piloto oye el enganche que se abre, y el silbido va con la bomba para todos los que están debajo, de los dos bandos. La explosión de las bombas (y de la artillería) se oye desde mucho más lejos: desde el avión sonaba como un golpe flojo, unos segundos después, al soltar la siguiente.
- El motor y el viento de tu propio vehículo bajan a la mitad mientras habla el lector, y el motor del avión propio suena algo más bajo: al despegar tapaba al lector.
- La baliza suena siempre a 18 metros como mucho, en la dirección del siguiente punto (la distancia la da el ritmo): en una lancha o un avión, con el punto a cientos de metros, el motor propio la tapaba.

### Heridos

- Un bot que pulsaba «usar» para otra cosa (subir a un vehículo) junto a un herido grave lo agarraba, y el siguiente «usar» lo soltaba, una y otra vez: «Te arrastran a cubierto», «Te sueltan»... hasta 17 veces seguidas. Ahora un bot solo agarra al herido que ha decidido rescatar (Soldado.agarrar_a, puesto por la doctrina). Lo encontró herramientas/vigilar_voz.py, que ya no cuenta como avalancha caer y volver a aparecer.

### Mando

- Opción nueva «Invertir la palanca del avión» (mando.invertir_avion), aparte de la de las flechas del teclado. Quien ya tenía invertido el avión la conserva invertida.

### Avisos al actualizar (como en Puerto Bravo)

- «Todo listo. El juego se cierra...» no se oía: el juego lo mandaba al lector y se cerraba en el mismo fotograma. Ahora una pantalla de espera (EsperaCierre, juego/interfaz/pantallas.py) deja que el lector termine, como mínimo 3 segundos y como máximo 12, sin que ninguna tecla lo corte, y solo entonces lanza el instalador y cierra. El aviso dice también a qué versión se actualiza y que las opciones, el perfil y los mapas no se tocan.
- Al volver a abrirse tras actualizar, el juego no decía nada. Ahora dice «Juego actualizado a la versión x. Las novedades están en el menú principal, en Manual y ayuda, Novedades de esta versión.» (actualizador.mensaje_tras_actualizar, con la marca --tras-actualizar que pone el instalador). El resultado «correcta» del instalador no servía: se escribe después de que la versión nueva confirma que arranca y se leería en el arranque siguiente.
- Pruebas en pruebas/test_145.py.

## 1.4.4, 2026-12-11

### Sonido binaural con cualquier dispositivo (informe adjuntos/informe_steelseries_sonido_3d.md, propuesta 4)

- Cálculo del sonido por el juego: con ALC_SOFT_loopback, OpenAL Soft calcula el estéreo binaural y el juego lo entrega a una salida de audio de SDL abierta con ctypes, que lo convierte al formato del dispositivo (en 7.1, a los canales delanteros). Opción «Salida del sonido 3D» (audio.salida_3d): automática (directa, y si con HRTF Windows no da estéreo, cálculo por el juego), directa o a través del juego. Así funciona con SteelSeries Sonar y otros auriculares que Windows solo abre en 7.1.
- Sin bloqueos ni cortes: pausar y cerrar la salida se hace por ctypes, que suelta el intérprete (con pygame._sdl2 se bloqueaba al cerrar); el cambio de cabeza se protege con un cerrojo. Medido con 64 bots simulando a diez veces la velocidad y 48 cambios de cabeza: 492 entregas a su ritmo (21,3 ms), ninguna tarde.

### Descarga de las actualizaciones (como en Puerto Bravo)

- Mientras se descarga una versión nueva, cualquier tecla dice cómo va: «42 por ciento: 180 de 430 megas.», y en las fases siguientes si está comprobando, descomprimiendo o preparando la instalación. Sigue avisando sola al 25, 50 y 75 %.
- Escape cancela la descarga de verdad y espera a que pare (antes cerraba la espera pero la descarga seguía y nunca se instalaba). La próxima vez se reanuda donde se quedó.
- Pruebas en pruebas/test_144.py con una descarga simulada.

### Baliza de ruta (foro: tutoriales del jeep y del avión)

- Con una baliza hacia algo que se mueve (un vehículo, un compañero), «Has llegado» se repetía en cada fotograma, unas sesenta veces por segundo, interrumpiéndose: el lector «se enloquecía» y no se podía seguir el tutorial sin quitar la baliza con Mayúsculas B. Ahora avisa una vez, calla mientras sigues junto al destino y vuelve a guiar si te alejas (juego/interfaz/juego.py, _baliza; prueba en pruebas/test_144.py).
- Las órdenes de mando y logística de un soldado caído (también antes de aparecer) se ejecutaban dos veces: al recibir la entrada y otra vez en el paso de la simulación. «Eres el comandante de tu bando» sonaba doble. Ahora la entrada quita las que ya ha hecho (juego/simulacion/simulacion.py).
- herramientas/vigilar_voz.py: juega los 7 tutoriales, la primera misión de las 22 campañas, las 35 misiones sueltas, batallas históricas y un mapa de cada mod; prueba la baliza hacia cada destino del menú (llegar, quedarse, alejarse, volver, subir y bajar de los vehículos) y deja correr el combate, grabando lo que se manda al lector. Marca la misma frase 4 veces en 5 s o más de 14 frases en 2 s. Resultado: 79 partidas, 931 destinos y 8.375 frases, sin ninguna repetición.

### Volumen (informe adjuntos/informe_volumen_bajo.md)

- El volumen general se aplica al final, en el oyente de OpenAL, después del limitador de la mezcla, que antes anulaba cualquier subida; el límite final lo pone el limitador de salida. Nivel de salida +6 dB y +3 dB de compensación del reparto binaural (volume-adjust de OpenAL Soft).
- Volumen general hasta el 400 % (también con F7 y F8, de 25 en 25 por encima del 100 %); de fábrica, volumen general y de efectos al 100 % y los efectos bajan un 25 % mientras habla la voz (antes 90 %, 90 % y 50 %). A quien tenía los valores de fábrica antiguos se le suben una vez (audio.volumen_revisado_144); lo que eligió el jugador se respeta.
- Alcance del sonido (audio.alcance): realista (la caída de antes), normal (de fábrica: el doble de distancia de referencia y caída más suave) o lejos, para disparos, explosiones y vehículos. Un disparo a 60 m suena unos 10 dB más que antes.
- Rango dinámico también en el asistente de primera vez.
- herramientas/medir_volumen.py: sonoridad integrada (ITU-R BS.1770, validada con la señal de calibración) de una partida o de una escena fija repetible, calculada con OpenAL sin sonar. La escena pasa de -27,4 LUFS (1.4.3) a -18,4 LUFS, con un 0,001 % de muestras en el techo; una prueba comprueba que queda entre -24 y -14.

## 1.4.3, 2026-12-11

### Procesadores antiguos: las dos numpy (como en Puerto Bravo)

- La numpy oficial exige un procesador con las instrucciones de x86-64-v2 (SSE4.2, SSSE3, POPCNT...); en uno anterior Windows cerraba el juego con el código 0xC000001D. El juego compilado lleva ahora dos: lib\numpy, la oficial, y lib_antiguo\numpy, la misma versión compilada sin exigencias (-Dcpu-baseline=none, sin BLAS), que sigue usando las instrucciones modernas cuando las hay.
- juego/nucleo/procesador.py pregunta a Windows qué instrucciones hay (IsProcessorFeaturePresent) antes de cargar numpy y elige; si la elegida no carga, prueba la otra, y si no carga ninguna lo dice en voz alta y en un cuadro y se cierra con normalidad. Lo usan el juego, el servidor y el editor. FRENTESONORO_NUMPY=antigua u oficial fuerza una para probar.
- La rueda está en terceros/numpy_antiguo (la misma de Puerto Bravo, numpy 2.5.4 para Python 3.15); la compilación la coloca con herramientas/poner_numpy_antiguo.py y arranca el juego compilado también con ella forzada. Solo hay que rehacerla si cambia numpy o Python: herramientas/compilar_numpy_antiguo.bat (necesita Visual Studio con C++).

### Sonido 3D (a raíz de lo que contaron los primeros jugadores en el foro de La Sala de Juegos)

- Con «HRTF binaural» activado, el juego pide a OpenAL Soft salida estéreo para auriculares (channels = stereo, stereo-mode = headphones en data/config/alsoft_frente.ini). Con auriculares USB «7.1» o Windows en sonido envolvente, OpenAL sacaba sonido envolvente sin HRTF: delante y detrás sonaban casi igual y no se podía cambiar el tipo de cabeza.
- Realce de detrás (audio.realce_detras, medio de fábrica): lo que suena a la espalda llega con menos agudos y algo más bajo, como con la oreja de verdad.
- Realce de arriba y abajo (audio.realce_altura, suave de fábrica): variación pequeña del tono según la altura de cada sonido.
- «Tipo de cabeza (HRTF)» también en Opciones, Sonido y música, y el juego dice por qué no hay sonido binaural cuando no lo hay (estado ALC_HRTF_STATUS_SOFT).

## 1.4.2, 2026-12-10

### Música

- Toda la música del juego y de los mods (83 piezas) generada con Google Flow Music (Lyria) a partir de los prompts del proyecto, una pieza por prompt: las 14 situaciones de serie (con dos o tres piezas en menú, calma, tensión, intenso y aire), Vietnam (las 8 situaciones y una nueva, mar_vietnam, para las patrulleras), Corea, Primera Guerra Mundial y Ceniza (briefing, calma, tensión, intenso, sigilo, aire, victoria y derrota, y mar en Ceniza) y las 29 piezas de los mods de la Segunda Guerra Mundial. Sustituye a las piezas sintéticas, que se apartan sin borrarse (herramientas/musica/retirada, fuera del repositorio; se recrean con generar_musica.py).
- Herramienta herramientas/importar_musica.py: recorta el silencio, iguala el volumen al de cada situación, cose el bucle con un fundido de igual potencia y guarda en OGG; con --sustituir aparta las piezas sintéticas de la carpeta.
- adjuntos/musica/PROMPTS_MUSICA: 77 pistas (antes 34), con las situaciones que faltaban en las épocas de los mods (tensión, sigilo, aire, mar y derrota) y un prompt para cada pieza de los mods de la Segunda Guerra Mundial.

## 1.4.1, 2026-12-10

### Arreglos

- Escape tras la ayuda de teclas (F1) ya no abre el menú de pausa: la repetición automática de una tecla que acaba de abrir o cerrar una pantalla no cuenta hasta soltarla (juego/interfaz/app.py). Vale para todas las pantallas y menús.
- Cada arma suena siempre igual: las variantes de un arma venían de grabaciones distintas y cada disparo parecía de otra arma. Ahora suena siempre la toma principal con una variación de tono de ±1,5 % (juego/audio/sonidos.py `es_arma`, juego/interfaz/audio_mundo.py). Opción nueva «Tomas distintas en cada disparo» (audio.tomas_variadas_armas), desactivada de fábrica.
- Herramienta herramientas/sonidos_cc0/una_toma_por_arma.py: en las armas, aparta las variantes que no son de la misma grabación que la principal (109 en el pack del juego y los mods).

### Documentación

- README.md y README_en.md reescritos: lo que encuentra el jugador y una sección completa para programadores. Proyecto publicado en GitHub.

## 1.4.0, 2026-12-10

Todas las propuestas del informe adjuntos/investigacion_mejoras.md (salvo la presencia en Discord, descartada).

### Licencia

- El código pasa de GPL-3.0 a PolyForm Noncommercial 1.0.0 (LICENSE) y los contenidos propios a CC BY-NC-SA 4.0 (LICENCIA_CONTENIDOS.txt): uso, modificación y distribución sin fines comerciales y nombrando al proyecto; no se puede vender. Decisión D26 en docs/decisiones.md.

### Orientación y combate (juego/interfaz/orientacion.py)

- «Dónde estoy» con la bandera y el frente más cercanos; estado con postura, hemorragia, tickets y escuadra; zonas con descripción (Mayúsculas+L) escritas en las fichas de mapa (campo `zonas`, también en el editor).
- Radar con categorías, alcance y número de contactos; radar de enemigos (Control+N) y de objetos (Alt+N); giro al siguiente punto cardinal (Control+C); escáner direccional que se apunta sin girarse (Control+Q); bastón con timbre por tipo de obstáculo (Alt+Q); roce ante bordes peligrosos y avisos de «aquí se puede».
- Avisos de te han visto y te apuntan (juego/simulacion/avisos_jugador.py), «¡Cuerpo a tierra!» si la artillería va a caer cerca, sonido al perder la fijación, tono de distancia al blanco y paso al siguiente blanco.
- Narración de la muerte: quién, con qué, a qué distancia y desde dónde (Control+M la repite).
- Heridas (juego/simulacion/heridas.py): hemorragia, vendaje (Control+F), herido grave que pide sanitario, arrastre con usar y médicos que levantan; los bots se vendan, acuden a los heridos y no disparan al herido en el suelo.
- Verbosidad breve, normal o detallada por canal (radio, objetivos, combate, orientación) con ejemplo al cambiarla; repetir la opción de un menú tras un rato sin tocar nada.

### Sonido y mezcla (juego/audio/mezcla.py, propagacion.py)

- Bus de prioridades con ducking, tope de voces por bus y limitador de picos (también el de salida de OpenAL Soft); botón «Restablecer volúmenes accesibles».
- Selector de HRTF en el laboratorio: el de serie, tres calculados por el proyecto y cuatro medidos de la base SADIE II de la Universidad de York (licencia Apache 2.0; herramientas/convertir_sofa.py).
- Ajuste de agudos y de volumen por oído; propagación del sonido por puertas, brechas y esquinas; supresión sentida por el jugador (paso bajo, respiración y latido), configurable.
- 37 sonidos nuevos con versión sintética y grabación real CC0; ya no falta ningún sonido del catálogo. Herramientas de grabaciones reales en herramientas/sonidos_cc0.

### Aprender (juego/interfaz/pantallas_aprender.py, guia_partida.py)

- Asistente de primera vez en ocho pasos, con ayuda F1 en cada opción, que se puede volver a abrir desde Opciones; ayuda F1 en todas las opciones de todos los menús (lo comprueba una prueba).
- Campo de tiro y retos de oído (de dónde viene el disparo, qué arma es, a qué distancia, qué vehículo) con medallas; glosario militar; repetir instrucción (Mayúsculas+K) y pistas (Mayúsculas+O); dificultad adaptativa opcional; ayudas que se retiran solas; registro anónimo para probadores y guía de sesiones de prueba.

### Mando, logística y metajuego (juego/simulacion/frente.py y sus sistemas)

- Comandante por radio con cinco habilidades (artillería, humo, reconocimiento, suministros, refuerzos), también el bot comandante; puntos de reunión; camiones de suministro y puestos avanzados; obras en puntos fijos; destrucción predecible de paredes y parapetos; clima que cambia con parte meteorológico; operaciones encadenadas sobre las batallas históricas (15) con continuidad y refuerzo audible; campeón de la ronda, secretos y aniversarios; bengala y detector de minas. Los bots conducen los camiones y ponen puntos de reunión.

### Red y comunidad (juego/red, juego/comunidad)

- Chat de voz posicional y radio de escuadra (Opus de pygame-ce o IMA-ADPCM), probado con el servidor dedicado y cuatro clientes; chat de texto con voz por canal; navegador de servidores (red local y listado público opcional); reglas por servidor, votación de mapa y administración; cooperativo contra bots (oleadas, misiones, campañas y operaciones); clasificaciones, clanes, rangos por ejército y variantes de época; repeticiones y espectador; guerra persistente; eventos y marca «Principiantes»; regla «Todos a ciegas».

### Mods

- Los diez mods de ejemplo traen zonas descritas, operaciones, comandante de su época, clima propio, rangos, eventos, secretos y glosario; los sistemas nuevos leen de los mods (docs/mods.md, «Novedades de la 1.4.0 para mods»).

### Arreglos

- La pantalla de fin de partida usaba la aplicación antes de tenerla.

## 1.3.1, 2026-12-10

### Arreglado

- El juego compilado tardaba unos 40 segundos en abrir: preparaba de golpe la versión «por radio» de las 1183 voces y leía uno a uno todos los sonidos. Ahora la versión por radio se prepara al oírla por primera vez y los sonidos y las voces se leen en paralelo (`leer_en_paralelo` en `juego/audio/motor.py`): la carga pasa de unos 38 a unos 4 segundos.
- Los menús de Batallas históricas, Partida rápida y Misiones tardaban casi un segundo por tecla en el juego compilado (releían y descifraban todos los mapas o misiones varias veces por pulsación), y al mantener una flecha el menú seguía moviéndose solo. Mapas y misiones se leen una vez y solo se releen si cambia algún archivo, el idioma o los mods (`catalogo.fichas`, `generador_misiones.listar`).
- El juego compilado no podía comprobar la firma de las actualizaciones: `cryptography` carga `python3t.dll`, y la compilación copiaba la del Python sin GIL, que reenvía a una DLL que el juego no trae. Ahora se copia la de `abi3t-compat`, que reenvía al Python normal (`arreglar_abi3t` en `herramientas/compilar.py`), y la autoprueba comprueba la firma y que el arranque tarde menos de 20 segundos.

- En las misiones de sigilo, ni los guardias ni sus puestos aparecen a menos de 200 metros de donde empieza el jugador (en «Barro» te descubrían a los 7 segundos).
- Los tutoriales de combate y de aviación se completan con las armas y los vehículos de cada ejército.

### Sonido

- Los diez mods de ejemplo traen grabaciones reales (Freesound, CC0) de todos sus sonidos en `packs/real_cc0/`, con sus créditos: 254 archivos. Con el pack real, que es el de serie, suenan las grabaciones; con «Sonidos generados», los sintéticos del mod.
- Orden de búsqueda: un mod puede traer la versión de un pack (`packs/<id>/` con sus claves), que gana a sus sonidos sintéticos cuando ese pack está elegido.
- Revisado el pack real del juego: grabaciones más exactas o más limpias en unas 50 claves (MP 40 real, minigun M134 real, fusiles japoneses, impactos de bala en metal y en agua, cargas de profundidad, explosiones de artillería, bombarderos en formación, carros de época, batalla lejana) y grabaciones nuevas para el PPSh, el Tipo 100, la sirena del Stuka y los gritos de carga de siete ejércitos. 584 archivos, todos CC0 y con crédito.

## 1.3.0, 2026-12-09


### Ejércitos y arsenal

- Ejércitos reales con su arsenal (data/datos/naciones.json): Segunda Guerra Mundial (Estados Unidos, Cuerpo de Marines, Reino Unido y Commonwealth, Unión Soviética, Alemania, Japón e Italia) y guerra de Vietnam (Estados Unidos, Vietnam del Sur, Australia y Nueva Zelanda, Vietnam del Norte, Viet Cong y Unión Francesa de 1954). Unas 180 armas y 140 vehículos históricos, cada uno con su sonido, creados por herramientas/datos_segunda_guerra.py y herramientas/datos_vietnam.py.
- Cada arma o vehículo histórico parte de uno genérico («base»); cada ejército traduce los genéricos de las clases y de los mapas a los suyos, y una lista vacía o null quita lo que ese ejército no tenía.
- Clase nueva Apoyo: ametralladora de cinta («emplazada», precisa solo agachado o tumbado) y mortero ligero que busca solo la distancia del enemigo más cercano que tienes delante (de 40 a 320 metros).
- Armas nuevas: escopeta de perdigones, lanzallamas (cono de fuego que entra en los búnkeres), mortero, lanzagranadas, mina direccional, trampa de estacas (silenciosa) y fusiles antitanque. Sonido de peine vacío («ping» del M1 Garand). Las clases eligen como arma principal las de su ejército.
- Arsenal en Aprender y ayuda: armas y vehículos por guerra y ejército, con datos y sonido.

### Vietnam

- Helicópteros de transporte (punto de aparición, dos ametralladores de puerta, cuatro pasajeros, aterrizan en cualquier claro llano) y de ataque (cohetes y ametralladora rotativa), con helipuertos en las bases si algún ejército los tiene.
- Reactores y napalm: el fuego incendia una zona de unos 24 metros durante unos 18 segundos y quema a quien está dentro, salvo en blindados cerrados.
- Túneles del Viet Cong (5) y de Vietnam del Norte (2): entradas ocultas para aparecer que se derrumban con una explosión enemiga encima.
- Trampas de estacas, minas direccionales caseras, patrulleras fluviales y sampanes.

### Mapas, batallas y campañas

- Paisajes del generador, separados del bioma: nieve, ruinas, selva, volcán, bocage, estepa, montaña y trópico, con su vegetación, sus suelos (nieve, barro, escombros, arena volcánica), su ambiente y su reverberación.
- 43 batallas históricas (data/mapas/h_*.json y v_*.json, herramientas/crear_mapas_historicos.py) con lugares reales en orden y los ejércitos de cada bando. Menú Jugar, «Batallas históricas».
- Partida rápida: «Guerra» y «Ejército» de cada bando.
- Diez campañas nuevas de los dos bandos (seis de la Segunda Guerra Mundial y cuatro de Vietnam, 103 misiones), escritas en herramientas/historia/campanas_*.json y construidas con crear_campanas.py. El menú de campañas se agrupa por guerra; las tres anteriores pasan a «Historias originales».
- Narración grabada de las campañas en español y en inglés (generar_voces.py --narrador).
- Plantillas de misión nuevas: emboscada, helitransporte (asalto en helicóptero), evacuacion y tuneles (limpieza de túneles).
- Generador de mapas del juego: Paisaje, Ejército del primer bando, Ejército del segundo bando y Helipuertos; tamaño hasta 4.000 metros.
- Campos nuevos de la ficha de mapa: «ambiente» (suena amb_<ambiente>), «pasos» (suelo -> sonido de pasos) y «portaaviones»: false.

### Inteligencia del enemigo

- IA nueva configurable en data/datos/ia.json (juego/ia/tactica.py): campo de visión, detección gradual, oído, memoria de la última posición, puntería que se afina, coberturas, supresión con ametralladora, moral, retirada y carga banzai.
- Niveles recluta, regular, veterano, élite y personalizado, elegibles en todos los menús de dificultad (partida rápida, batallas históricas, generador de misiones, partida en red y Opciones) como fácil (recluta), normal (regular), difícil (veterano), élite y personalizado. Doctrina por ejército sumada al nivel; de ella se usan agresividad, prudencia, granadas, moral, retirada, carga banzai, peso de la ametralladora, flanqueo, emboscada (con distancia_disparo_emboscada_m: si no los han visto, no abren fuego hasta tener cerca al enemigo) y ataque_nocturno (más agresivos de noche). Las demás claves de doctrina de ia.json aún no las usa el código.
- Reglas justas para jugar de oído: gracia al reaparecer, primer disparo de aviso y número limitado de tiradores a la vez.
- Opciones, «El enemigo»: rapidez de reacción, puntería, agresividad y flanqueo (solo sin conexión).

### Pelotón

- Cambiar de soldado: Mayúsculas + U (mando: Vista + Y) toma el cuerpo de otro bot de tu pelotón; al caer, también desde el menú de aparición («Tomar el control de un compañero»).
- Los compañeros siguen al jugador en formación de cuña.

### Perfiles y opciones

- Perfiles de jugador (data/datos/perfiles.json, herramientas/crear_perfiles.py): 12 perfiles y 7 complementos, elegidos la primera vez y en Opciones, «Perfil de jugador».
- Implementadas todas las opciones que proponen los perfiles (crear_perfiles.py ya no deja ninguna fuera), con su ajuste en Opciones:
  - Sonido y música: atenuación de efectos con la voz, equilibrio, ecualización y realce de agudos, rango dinámico (completo, normal, reducido o nocturno), lado de las amenazas con sonido mono (tono o voz), retraso por distancia, mezcla simplificada en combate y volumen de las alertas (juego/audio/motor.py, juego/interfaz/audio_mundo.py).
  - Juego y ayudas: radar de contactos, asistencia de navegación de 0 a 3 (con baliza automática al objetivo), disparo automático, cono y fuerza de la puntería y pausa automática con menús y con objetivos nuevos.
  - Avisos: intervalo mínimo, pistas de teclas, lenguaje sencillo, radar periódico, distancias en metros o pasos, exactas o aproximadas, formato de dirección (reloj, lados, grados o cardinal) y línea braille (todo, breve o importante) (juego/interfaz/voz.py, juego/mundo/geometria.py, ayudas.py).
  - Controles y automatismos: retardo de aceptación, repetición de teclas, modificadores pegajosos, esquemas de teclado (completo, mano derecha con el teclado numérico, mano izquierda alrededor de WASD y sencillo con el acento grave para la lista de acciones), confirmar reaparecer con una pregunta, protección contra caídas y recogida automática de munición, además de avance automático, alternar correr y disparar, antirrebote y recarga y cambio de arma automáticos.
  - Pantalla: indicador visual de sonidos, mapa sencillo de alto contraste y sin destellos, además de letra, contraste, pantalla completa, subtítulos y tono de las señales.
  - Mando: esquemas zurdo, una mano izquierda, una mano derecha y digital, curva de la palanca, repetición en los menús y zona muerta de los gatillos.
- Al cambiar una opción suelta, el perfil activo pasa a «Personalizado» (juego/nucleo/perfiles.py).
- Tecla nueva: Control + V gira hacia el siguiente tramo de la baliza (acción encarar_tramo).
- El menú Mods lee LEEME_en.txt con el juego en inglés.
- Opciones, Mando: vibración como aviso (daño, por el lado de donde viene; granada cerca; balas que pasan; vida baja; bandera capturada por tu equipo), vibración direccional, fuerza de la vibración, andar y girar con la cruceta, intercambiar palancas, cuánto apretar los gatillos, modificador pegajoso y varios mandos a la vez.
- Mayúsculas + Q: siguiente arma.

### Mods

- Sistema de mods por capas (juego/nucleo/mods.py): datos que se mezclan por identificador, mapas, misiones, campañas, sonidos, packs, música, voces e idiomas. Menú Mods en el menú principal; la activación se guarda en data/config/mods.json y se aplica al reiniciar.
- Diez mods de ejemplo terminados en data/mods, cada uno con LEEME.txt y LEEME_en.txt: guerra_de_corea, guerra_de_invierno, gran_guerra, resistencia, paracaidistas, filipinas, comandos, ultima_trinchera (desactivado de fábrica), archipielago_de_ceniza y sonido_de_epoca.
- Datos de mods: «copia» de ejércitos también en los mods; clases nuevas de los mods elegibles, limitadas a unos ejércitos con «naciones»; «nombres_objetivos» en el guion de las campañas; crear_campanas.py --mod funciona aunque el mod esté desactivado.
- Guía para jugadores data/docs/mods.html (también en Manual y ayuda) y guías de desarrollo docs/mods.md y docs/guia_guion_campanas.md.

### Sonido, música y voces

- El pack «Grabaciones reales (CC0)» es el de fábrica (se cambia una sola vez a quien tenía el de serie).
- Sonidos con «respaldo»: un pack usa el respaldo de su propia carpeta antes que el sonido de serie. Sonidos «opcionales» que no suenan si falta el archivo. Packs dentro de los mods.
- Catálogo de 282 sonidos; 20 señales de orientación fijas.
- Música por época (carpetas <circunstancia>_<época>, como _vietnam) y circunstancia sigilo. La de la Segunda Guerra Mundial (_segunda_guerra) se suma a la de serie; la de otras épocas la sustituye. Partituras JSON en generar_musica.py y opción --mod; prompts de música en adjuntos/musica/PROMPTS_MUSICA.html con botón de copiar (herramientas/prompts_musica_html.py).
- generar_voces.py --mod y --narrador; generar_sonidos.py --catalogo y --salida; coser_bucle.py para coser bucles.

## 1.2.0, 2026-12-09

### Campañas

- Campañas con historia en Jugar, «Campañas»: Marea de Acero, Arena y Sed e Islas del Humo, de siete misiones cada una (data/campanas, creadas por herramientas/crear_campanas.py a partir del guion herramientas/historia/campanas.json).
- Prólogo, introducción y final de cada misión y epílogo narrados: con grabaciones en data/voces/<idioma>/narrador si existen y, si no, con la voz del juego. Personajes, misiones que se abren en orden, progreso en el perfil, «Siguiente misión de la campaña» y «Reintentar la misión».
- Medallas: al Valor, Fantasma, del Intocable, de Tirador y de Campaña (juego/simulacion/campanas.py, MEDALLAS).

### Sigilo y francotiradores

- Hora (día, atardecer, noche) y tiempo (despejado, niebla, lluvia, tormenta, viento) cambian lo que se ve y lo que se oye. Ruido según la postura y el arma.
- Misiones de sigilo con guardias y alarma (fracaso o refuerzos). Cuchillo (Mayúsculas + F; con mando, pulsar la palanca derecha) que elimina en silencio por la espalda o a quien no te ha visto, pistola con silenciador, carabina ligera y cargas explosivas con 10 segundos de mecha y pitidos.
- Clase nueva: Comando.
- Objetivos nuevos: sigilo, eliminar_oficial, rescatar (el prisionero te sigue), recoger (documentos con E), puesto_tirador, contener y contrafrancotirador.
- Las iglesias tienen cuatro plantas: campanarios como puesto de tirador. La baliza lleva a la puerta del edificio.
- Plantillas nuevas del generador de misiones: sigilo, rescate, golpe_de_mano, francotirador, contrafrancotirador, vigia y duelo.

### Partidas

- Arma principal a elegir por clase en el menú de aparición.
- Partida rápida: tamaño del mapa ×1,5, ×2 o ×3 (hasta 4.000 metros), hasta 64 soldados por equipo, pelotón de 0 a 12, hora, tiempo, vehículos permitidos y tiempo para reaparecer. Las fichas de mapa admiten hasta 4.000 metros.
- Fuego de supresión: las balas cercanas empeoran la puntería y los bots se tumban. Órdenes nuevas: flanquear, reagruparse y alto el fuego. Los compañeros avisan de los enemigos que ven.
- Bots: salen de los edificios por las puertas y se desatascan en las esquinas.

### Accesibilidad y mando

- Opciones, Juego y ayudas, «Velocidad del juego»: la mitad, tres cuartos o normal (solo sin conexión).
- Mayúsculas + T: girarse hacia quien te disparó por última vez. Mayúsculas + H: repasar los sonidos importantes recientes, cada uno desde donde sonó. Mayúsculas + F1: lista de todas las acciones.
- Mando con todas las acciones del teclado: botones, segunda capa con Vista, lista de todas las acciones con Vista y L3, escritura de textos con la cruceta y explorador del mapa con el mando.

### Sonido y voces

- Lluvia, noche con grillos, truenos, alarma enemiga, cuchillo, disparo silenciado, carabina, cargas y documentos, en los sonidos de serie y en el pack real_cc0. Catálogo de 174 sonidos, 154 sustituibles. Frases de voz nuevas.

### Actualizaciones y publicación

- Opciones, Actualizaciones, «Buscar en»: el servidor del juego (https://xebolax.synology.me/FrenteSonoro/version.json, de fábrica), GitHub, los dos (gana la versión más nueva y, si uno falla, se usa el otro) o una dirección personalizada.
- publicar.bat (herramientas/publicar.py) comprueba la firma y copia el ZIP y version.json a la carpeta de publicar_destino.txt.

## 1.1.0, 2026-12-08

### Menús y manejo

- Menú principal en grupos: Jugar (partida rápida, misiones, entrenamiento y tutoriales, multijugador), Crear (generador de misiones, generador de mapas y «Abrir el editor de contenidos», que lanza FrenteSonoroEditor.exe o editor.py), Aprender y ayuda (aprender los sonidos, laboratorio de sonido 3D, manual y ayuda), Opciones, Tu perfil, Acerca de y actualizaciones (donde pasa «Buscar actualizaciones») y Salir.
- Todos los menús terminan con la opción «Volver», salvo el principal, las preguntas de sí o no, la pausa, la aparición, los resultados y el aviso de actualización, que tienen su propia salida.
- Opciones nuevas en General: «Decir la posición en los menús» y «Menús cíclicos» (de la última opción a la primera, con el aviso de borde). En Sonido y música, los volúmenes pasan a un submenú.
- Abandonar la partida (desde la pausa, la aparición o los resultados) vuelve directamente al menú principal.
- Mando de Xbox, PlayStation, Nintendo o compatible (API de mandos de SDL): menús con cruceta o palanca, palancas y gatillos en la partida según el contexto, botones reasignables a pie, en vehículo y pilotando, segunda capa manteniendo Vista o Share, Vista solo para el estado, nombres de botones por fabricante o por posición, zona muerta, sensibilidad, eje vertical invertido, pantalla de prueba y vibración con el daño y las explosiones cercanas.
- Tecla para callar la voz al momento (Control izquierdo o derecho).
- Aviso de atasco a pie: «No avanzas...» tras dos segundos y medio intentando avanzar sin moverse.
- Aterrizaje automático con el asistente de vuelo cuando la baliza apunta a una pista o a la cubierta del portaaviones: aproximación, toma de tierra y frenada, con el sentido de aterrizaje que deja la aproximación dentro del mapa.
- Interfaz traducida por completo al inglés.

### Sonido

- Sonidos de realismo: casquillos, cerrojo, rebotes, metralla tras las explosiones cercanas, arranque del motor, pasada de avión, sirena antiaérea en la base cuando se acercan aviones enemigos y respiración agitada tras unos siete segundos corriendo.
- Los disparos de armas ligeras a más de 350 metros suenan como disparos lejanos, y las explosiones muy lejanas como un retumbo.
- El sonido viaja a 343 metros por segundo: los disparos y explosiones a más de 60 metros llegan con retraso, así que el chasquido de una bala que pasa cerca se oye antes que el estampido lejano.
- Catálogo de 162 sonidos, 142 sustituibles con packs.
- Pack «Grabaciones reales (CC0)» (data/sonidos/packs/real_cc0): los 142 sonidos sustituibles con 325 grabaciones reales de dominio público o CC0, de 3 a 5 tomas en los sonidos frecuentes, con los créditos de cada archivo en su CREDITOS.md.

### Datos y editor

- En el juego compilado todos los archivos de datos usan la extensión .fsd (comprimidos, cifrados y firmados), también las opciones del jugador (data/config/opciones.fsd). El código fuente sigue con .json legibles, el juego lee las dos formas y la compilación falla si queda algún .json en data.
- Editor de contenidos reescrito: crear desde plantillas armas, clases, vehículos, mapas, misiones, banderas, objetivos, vehículos de un mapa, sonidos del catálogo, frases de voz, textos traducidos, idiomas nuevos, packs de sonidos y mods; abrir y guardar .fsd y .json; deshacer y rehacer; gestión de los sonidos de un pack; escuchar sonidos; validaciones con las reglas del juego; probar mapas y misiones.
- Mods de datos en data/mods/<nombre>/datos, que se ponen encima de los datos de serie.
- El límite de tiempo de las misiones (tiempo_limite) se aplica: al acabarse, la misión fracasa.
- Los mapas de costa e islas miden al menos 1.000 metros de lado.

### Herramientas y pruebas

- Herramientas de comprobación sin ventana: jugar_automatico.py (campaña y mapas acelerados), recorrer_pantallas.py (todas las pantallas en español e inglés), resolver_tutoriales.py, probar_generadores.py y probar_red.py.
- Herramientas de documentación: generar_teclas.py (la lista de teclas y botones del mando desde el código) y verificar_docs.py (enlaces, anclas y teclas).
- Más de 118 pruebas automáticas con pytest, 43 de ellas del editor, y pruebas del mando con un mando simulado.

## 1.0.0, 2026-12-08

Primera versión publicada.

### Partidas y contenido

- Modos Conquista (banderas, tickets y sangrado de tickets), Combate por equipos, Entrenamiento libre con dianas que se levantan solas y Misión con objetivos en orden.
- Partida rápida contra bots: mapa, modo, equipo, de 2 a 32 soldados por equipo, dificultad, tickets y límite de tiempo.
- Campaña de ocho misiones generadas con semillas fijas (herramientas/crear_campana.py).
- Seis mapas de serie generados desde fichas: Valle del Trigo, Arenas de Kasbah, Cabo Tormenta, Puerto Esperanza, Archipiélago del Coral y Campo de Instrucción. Cinco biomas: campo, desierto, costa, islas y puerto.
- Mapas 3D con relieve, agua, ríos, edificios de varias plantas con puertas, escaleras y tejados, obstáculos, vegetación, plataformas (muelles y cubierta del portaaviones), pistas, zonas con ambiente y diez superficies con pasos distintos.
- Cinco clases y diez arquetipos de equipo (fusil, subfusil, ametralladora, precisión, pistola, granada, antitanque, mina, reparación y botiquín), más prismáticos y caja de munición.
- Vehículos: jeep, transporte blindado, tanque, caza, bombardero, lancha de desembarco, destructor y portaaviones; emplazamientos de nido de ametralladora, cañón antiaéreo y artillería de tiro indirecto. Asientos con armas propias, torretas, reaparición de vehículos, reparación y rearme en la base.
- Física de juego propia: vuelo con sustentación por velocidad, pérdida, alabeo, despegue y aterrizaje con condiciones; barcos con calado y varada; terrestres con pendientes, agua y obstáculos; paracaídas.
- Bots con percepción limitada (línea de visión, distancia y postura), tareas por clase, uso de vehículos, órdenes de escuadra y tres dificultades.

### Accesibilidad

- Voz por el lector de pantalla activo o SAPI, con prioridades, interrupción, caducidad de avisos, historial y tres niveles de detalle.
- Menús hablados con posición, ayuda F1, letras de salto, ajustes con izquierda y derecha y sonidos de interfaz.
- Orientación: dónde estoy, brújula, inclinación, escáner en ocho direcciones, radar con señales 3D, vehículos cercanos, baliza de ruta por camino transitable con recálculo, siguiente tramo y dirección directa, explorador del mapa con cuadrícula, señales automáticas de pared, agua, caída, puertas y escaleras, y anuncios de zona, edificio, planta y captura.
- Ayuda de puntería en cuatro niveles basada solo en enemigos detectados por el equipo.
- Ayudas de vuelo: variómetro, horizonte sonoro, aviso de suelo, alarma de pérdida, altura cada 100 metros, velocidad en pista, asistente de altura y rumbo, y guía de pista. Sensor de proximidad en vehículos de tierra y sonda en barcos.
- Siete tutoriales guiados con pasos comprobados en la partida real.
- Laboratorio de sonido 3D (ocho direcciones y tres alturas, prueba de dirección y distancias) y biblioteca «Aprender los sonidos» con buscador.
- Teclas de la partida reasignables, con detección de choques; la ayuda de teclas sale del mismo registro de acciones.
- Opciones de apoyo verbal de dirección, sonido mono, oclusión, daño recibido reducido y correr por defecto.

### Audio

- Motor OpenAL Soft con HRTF mediante ctypes, motor estéreo de respaldo con pygame y motor nulo para pruebas y servidor.
- Buses con volumen propio (efectos, vehículos, ambiente, orientación e interfaz), fuentes reservadas para las señales de orientación y atenuación de efectos mientras habla la voz.
- Catálogo de 154 sonidos con descripción; 20 señales de orientación sintetizadas por el juego que no cambian con los packs.
- Packs de sonidos con tomas múltiples y respaldo a los de serie.
- Música por circunstancia (13 carpetas) con fundidos y agrupación de cambios en combate; música de serie procedural.
- Voces grabadas de radio, órdenes, gritos en 3D y cuartel general, con efecto de radio aplicado por el juego y respaldo por el lector.

### Red

- Servidor dedicado autoritativo sin ventana ni sonido, y servidor dentro del juego.
- Protocolo de líneas JSON sobre TCP, versión 1, con tamaño máximo de mensaje, límite de entradas y de chat por segundo y sin pickle.
- Instantáneas filtradas por jugador: no se envían posiciones de enemigos ocultos.
- Entrada en mitad de la partida, relleno con bots y reconexión con token durante dos minutos.
- Rotación de mapas al acabar cada partida.

### Herramientas y mantenimiento

- Configuración persistente con escritura atómica, copia de seguridad y recuperación de archivos corruptos.
- Registro de sesiones en data/logs.
- JSON de datos protegidos (comprimidos, cifrados y firmados) en el juego compilado, legibles en el código fuente.
- Editor de datos accesible en wxPython (FrenteSonoroEditor.exe).
- Generadores de mapas y misiones dentro del juego y en el editor.
- Actualizador con manifiesto firmado con Ed25519, SHA-256, protección contra versiones anteriores, copia de seguridad y vuelta atrás.
- Herramienta de traducción (extraer y comprobar) y catálogo de inglés preparado.
- Compilación con cx_Freeze en una carpeta portable y un ZIP, con prueba del servidor compilado.
- Herramientas de generación de sonidos, música y voces.
- Pruebas automáticas con pytest (simulación, mundo, misiones, red, núcleo, interfaz, contenido y editor).
