# Investigación de mejoras para Frente Sonoro

Fecha: 9 de diciembre de 2026. Versión del juego estudiada: 1.1.0.

Este documento reúne lo que valoran los jugadores de audiojuegos de combate y de juegos bélicos de la Segunda Guerra Mundial, lo compara con lo que Frente Sonoro ya tiene (según el README y el manual de usuario) y propone qué añadir, en qué orden y cómo hacerlo jugable sin ver la pantalla.

Está escrito para leerse con lector de pantalla: encabezados de nivel 2 para cada parte, de nivel 3 para cada propuesta y listas cortas, sin tablas.

## Índice

- Punto de partida: lo que el juego ya tiene
- 1. Fuentes consultadas
- 2. Funciones que faltan, por prioridad
- 3. Ideas de contenido: tres campañas
- 4. Sonidos y frases de voz nuevos
- Resumen: las diez prioridades

## Punto de partida: lo que el juego ya tiene

Para no proponer lo que ya existe, este es el resumen de lo que ofrece la versión 1.1.0:

- Cinco clases (asalto, reconocimiento, médico, ingeniero, antitanque), diez arquetipos de arma y equipo, granadas, minas antitanque, botiquín, caja de munición, llave de reparación y prismáticos que marcan enemigos.
- Jeep, transporte blindado, tanque, caza, bombardero, lancha de desembarco, destructor y portaaviones; nido de ametralladora, antiaéreo y artillería de tiro indirecto. Paracaídas al saltar de un avión.
- Conquista, combate por equipos, entrenamiento libre con dianas, misiones con objetivos en orden, campaña de ocho misiones sueltas (sin historia ni personajes) y siete tutoriales.
- Generador de mapas y generador de misiones (con plantillas llamadas «sabotaje» e «infiltración», que hoy se reducen a llegar lejos y destruir un depósito o un radar).
- Bots con percepción limitada y órdenes de escuadra básicas (seguidme, cubridme, defended aquí, atacad una bandera, subid a mi vehículo, libres).
- Multijugador con servidor autoritativo y dedicado, reconexión y chat.
- Orientación: dónde estoy, brújula, escáner tipo bastón, radar, baliza de ruta que rodea obstáculos, explorador del mapa con cuadrícula, señales automáticas fijas que no cambian con los packs.
- Ayuda de puntería en cuatro niveles que solo usa enemigos vistos de verdad; ayudas de vuelo con aterrizaje automático; sensor de proximidad y sonda.
- Mensajes con prioridades, historial, F2 para repetir, tres niveles de verbosidad, voces grabadas (tres por bando y el mando), música por situación, packs de sonidos, mods de datos y editor de contenidos.
- Opciones de ayuda: dificultad de los bots (tres niveles), daño recibido graduable, velocidad de giro, fuego amigo, sonido mono, oclusión, apoyo verbal de la dirección de los disparos.
- Perfil con partidas, victorias, bajas, caídas, capturas, minutos, tutoriales y misiones cumplidas.

Al revisar el código el 9 de diciembre de 2026 se ve que en la simulación ya hay ganchos iniciales que todavía no llegan al jugador: las opciones internas `hora` (día, atardecer, noche) y `clima` (despejado, niebla, lluvia, tormenta, viento) reducen el alcance de vista y oído de la percepción, el ruido depende de la postura (`RUIDO_POSTURA`), y existen las opciones `reaparicion` y `permitidos` (sin aviones, sin blindados, solo infantería). No hay menú que las exponga, ni sonido ambiente de noche o lluvia, ni cuchillo, silenciador, supresión, medallas ni rangos. Las propuestas de abajo parten de esos ganchos cuando existen.

## 1. Fuentes consultadas

Los foros de AudioGames.net y su base de datos rechazaron la lectura automática (error 403), así que de ellos solo se usan resúmenes de los buscadores. Varios audiojuegos de la lista de partida no se pudieron verificar en fuentes públicas legibles (Survive the Wild, Entombed, Grizzly Gulch, Red Spot, Tactical Battle, Battle Zone o Battle Tanks y The Last Stand): no se afirma nada de ellos en este documento.

### Pautas de accesibilidad

- Game Accessibility Guidelines, lista completa: <https://gameaccessibilityguidelines.com/full-list/>
- Xbox Accessibility Guidelines (índice de las XAG 101 a 123): <https://learn.microsoft.com/en-us/gaming/accessibility/guidelines>
- Xbox Accessibility Guideline 105, accesibilidad del audio: <https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/105>
- Can I Play That, opciones básicas para jugadores ciegos y con baja visión: <https://caniplaythat.com/basic-accessibility-options-for-blind-and-low-vision-players/>
- AFB AccessWorld, «Blindness Accessibility in Video Games: A Deep Dive» (otoño de 2023): <https://afb.org/aw/fall2023/Blindness-Accessibility-in-Video-Games-A-Deep-Dive>

### The Last of Us Part II como referencia de juego ciego

- PlayStation Blog, «The Last of Us Part II: accessibility features detailed»: <https://blog.playstation.com/2020/06/09/the-last-of-us-part-ii-accessibility-features-detailed>
- PlayStation, opciones de accesibilidad de The Last of Us Part II: <https://www.playstation.com/en-gb/games/the-last-of-us-part-ii/accessibility/>

### Audiojuegos

- GMA Games, Shades of Doom: <https://www.gmagames.com/sod.shtml>
- GMA Games, Lone Wolf (submarino de la Segunda Guerra Mundial): <https://gmagames.com/lonewolf.shtml>
- Playing in the Dark, Top Speed: <https://www.playinginthedark.net/topspeed_e.php>
- Inviocean, ficha de Swamp: <https://inviocean.com/?p=1064>
- AudioGames.net, mensaje del autor de Swamp sobre su origen (vía buscador): <https://forum.audiogames.net/post/198132/>
- Second Sense, «A Hero's Call: combating your foes in 3D audio»: <https://www.second-sense.org/?p=6703>
- Designing Sound, «Role playing with sound: an interview with Drew Becker» (A Hero's Call): <https://designingsound.org/2016/11/11/role-playing-with-sound-an-interview-with-drew-becker/>
- SoundRTS en GitHub: <https://github.com/soundmud/soundrts>
- PC Gamer, «Muffled Warfare is a multiplayer FPS where everyone is blind»: <https://pcgamer.com/muffled-warfare-is-a-multiplayer-fps-where-everyone-is-blind>

### Juegos bélicos para videntes

- Wikipedia, Battlefield 1942: Secret Weapons of WWII: <https://en.wikipedia.org/wiki/Battlefield_1942:_Secret_Weapons_of_WWII>
- GameSpot, avance de Secret Weapons of WWII en el E3 2003: <https://www.gamespot.com/articles/battlefield-1942-secret-weapons-of-wwii-e3-2003-preshow-report/1100-6026610/>
- Wikipedia, Battlefield 2 (rangos, medallas, escuadras, comandante): <https://en.wikipedia.org/wiki/Battlefield_2>
- Battlefield Wiki, medallas de Battlefield 2: <https://battlefield.fandom.com/wiki/Medals_(Battlefield_2)>
- EA, «Battlefield V deep-dive: gameplay changes and additions»: <https://www.ea.com/games/battlefield/news/battlefield-5-deep-dive-gameplay-changes-and-additions>
- EA, «Battlefield V Grand Operations and multiplayer modes»: <https://www.ea.com/games/battlefield/news/battlefield-5-grand-operations-and-multiplayer-modes>
- Wikipedia, Day of Defeat: Source: <https://en.wikipedia.org/wiki/Day_of_Defeat:_Source>
- Day of Defeat Wiki, parche del 19 de mayo de 2004 (límites de clase): <https://dayofdefeat.fandom.com/wiki/Day_of_Defeat_patches/May_19,_2004>
- bit-tech, análisis de Red Orchestra 2: Heroes of Stalingrad: <https://bit-tech.net/reviews/gaming/pc/red-orchestra-2-heroes-of-stalingrad-revie/1/>
- GameSkinny, suministros, camiones y lanzamientos en Hell Let Loose: <https://www.gameskinny.com/tips/hell-let-loose-supplies-support-trucks-and-airdrops-explained/>
- GameGrin, guía de iniciación a Post Scriptum: <https://www.gamegrin.com/articles/a-beginners-guide-to-post-scriptum/>
- PC Gamer, «Call of Duty: WWII's best mission feels like it's from another series»: <https://www.pcgamer.com/call-of-duty-wwiis-best-mission-feels-like-its-from-another-series>
- Medal of Honor Wiki, nivel «Scuttling the U-529» de Allied Assault: <https://medalofhonor.fandom.com/wiki/Scuttling_the_U-529_(Level)>
- PC Gamer, «Brothers in Arms: Road to Hill 30 felt authentic without becoming a chore»: <https://www.pcgamer.com/reinstall-brothers-in-arms/>
- Wikipedia, Brothers in Arms: Road to Hill 30: <https://en.wikipedia.org/wiki/Brothers_in_Arms:_Road_to_Hill_30>
- Digital Trends, guía de Sniper Elite 3: <https://digitaltrends.com/gaming/sniper-elite-3-guide>
- Gamepressure, sigilo en Sniper Elite 5: <https://www.gamepressure.com/sniper-elite-5/stealth/z5fe6d>
- Attack of the Fanboy, «Empty Lung» en Sniper Elite 5: <https://attackofthefanboy.com/guides/sniper-elite-5-what-is-empty-lung/>
- PC Gamer, consejos de Sniper Elite 5: <https://www.pcgamer.com/au/sniper-elite-5-tips-guide>
- GameSpot, análisis de Commandos: Behind Enemy Lines: <https://www.gamespot.com/pc/strategy/commandosbehindenemylines/review.html>
- Wikipedia, Commandos: Behind Enemy Lines: <https://en.wikipedia.org/wiki/Commandos:_Behind_Enemy_Lines>

### Lo que dicen las fuentes, en pocas líneas

- The Last of Us Part II reúne más de 60 opciones de accesibilidad con preajustes por tipo de necesidad. Para jugar sin ver ofrece un modo de escucha ampliado que hace sonar objetos y enemigos desde su sitio (el tono indica si están arriba o abajo), una ayuda de navegación que te orienta hacia el camino o hacia lo último escaneado, señales sonoras de recorrido (huecos, salientes, zonas para agacharse, objetos), señales de combate (agarres, golpes que llegan, apuntar a un enemigo, acertar), protección contra caídas, saltar acertijos, texto a voz con resumen de estado a petición, invisibilidad al estar tumbado, fijación de blanco, cámara lenta y «los enemigos no flanquean» (PlayStation Blog).
- Las Game Accessibility Guidelines piden, entre otras cosas: audiodescripción, voz para todo, «GPS» hablado, mapa de sonar consultable, orientación por puntos cardinales, sonido distinto para cada objeto y suceso, volúmenes separados, repetir toda narración e instrucción, ajustar la velocidad del juego, muchos niveles de dificultad, cambiarla durante la partida, exponer el mayor número posible de variables y una zona de práctica sin fracaso.
- Can I Play That recomienda velocidad de juego ajustable (mejor si ralentiza a los enemigos y no al jugador), modos de ayuda seleccionables uno a uno, tutoriales repetibles, recordar las instrucciones en cualquier momento y audiodescripción de las escenas.
- AFB recomienda voz que se interrumpe, anunciar solo los cambios significativos, teclas de consulta con letra mnemotécnica, señales artificiales para lo que no suena de forma natural, y cita Swamp como ejemplo de radar y baliza.
- Shades of Doom ofrece cinco niveles de dificultad, guardado de hasta nueve partidas, un analizador del entorno, ecos de pasos y viento en pasillos, cuchillo y puños además de armas de fuego, y una historia con pistas que se van encontrando (GMA Games).
- Lone Wolf, el submarino de GMA, trae 17 misiones, un módulo para crear misiones (la página habla de más de cien creadas por usuarios) y rutinas que frenan el juego para dar tiempo al sintetizador de voz (GMA Games).
- Top Speed guarda récords de pista para compararlos con otros jugadores e incluye recorridos con distintos efectos de clima (Playing in the Dark).
- A Hero's Call tiene más de 17.000 palabras de diálogo con actores (financiado por Kickstarter) y navega con balizas y radar sonoros (Second Sense; entrevista en Designing Sound).
- Battlefield 1942: Secret Weapons of WWII añadió un modo de objetivos (por ejemplo, destruir una instalación de armas secretas) y comandos británicos con cuchillo (Wikipedia; GameSpot).
- Battlefield 2 introdujo rangos, condecoraciones (cintas, insignias y medallas), estadísticas persistentes, escuadras con aparición junto al líder y el puesto de comandante (Wikipedia; Battlefield Wiki).
- Battlefield V permite construir fortificaciones, hace escasos la munición y la salud (desgaste), da refuerzos de escuadra que paga el líder con puntos y encadena «días» de batalla en Grand Operations, donde el resultado de un día influye en el siguiente (EA).
- Day of Defeat: Source tiene seis clases por bando, límites de clase por servidor que se muestran en el menú de clase, y ametralladoras que hay que desplegar para disparar con precisión (Wikipedia; Day of Defeat Wiki).
- Red Orchestra 2 castiga estar bajo fuego sostenido con visión borrosa, menos movilidad y peor puntería (bit-tech).
- Hell Let Loose y Post Scriptum basan la partida en la logística: camiones de suministro, cajas lanzadas en paracaídas y puntos de aparición que construye el propio equipo (GameSkinny; GameGrin).
- Call of Duty: WWII tiene en «Liberación» una misión de infiltración en París sin disparar en su primera mitad, pasando controles con documentos falsos, y la prensa la consideró la mejor de la campaña (PC Gamer).
- Medal of Honor: Allied Assault tiene niveles de disfraz y sabotaje, como el del submarino U-529: encontrar un disfraz, destruir un prototipo, poner cargas y escapar (Medal of Honor Wiki).
- Brothers in Arms basa su táctica en fijar al enemigo con fuego de supresión y flanquearlo («encontrar, fijar, flanquear, rematar»), con órdenes a la escuadra entera y un indicador de supresión sobre el enemigo (PC Gamer; Wikipedia).
- Sniper Elite permite contener la respiración para estabilizar el tiro, ligado al ritmo cardiaco, y ocultar los disparos bajo ruidos fuertes del entorno (generadores, motores); los enemigos buscan unos minutos y vuelven a su puesto (Digital Trends; Gamepressure; PC Gamer).
- Commandos muestra el campo de visión de cada guardia con zonas de detección inmediata y zonas donde se puede pasar arrastrándose, y usa distracciones para girar a los guardias (GameSpot; Wikipedia).
- Muffled Warfare demuestra que un shooter multijugador donde todos juegan solo de oído puede tener buena acogida (PC Gamer).

## 2. Funciones que faltan, por prioridad

Cada propuesta lleva cuatro apartados: qué es, por qué importa a este público, cómo hacerlo accesible con sonido, teclado y mando, e idea de implementación en términos del juego (eventos de la simulación, sonidos, frases de voz y opciones). Las claves de sonido nuevas se recogen en la parte 4.

Regla común a todas: cada función nueva sale con su paso en un tutorial, su entrada en Aprender los sonidos, su explicación con F1, su tecla reasignable y su botón de mando, y su texto en los catálogos de idiomas.

### Prioridad alta

#### A1. Sistema de sigilo: ruido, visibilidad, cobertura, alarma y patrullas

- Qué es: que el enemigo te detecte por lo que ve y por lo que oye, con estados graduales (tranquilo, sospecha, búsqueda, alarma), patrullas con rutas, puestos de guardia, alarmas que llaman refuerzos y armas silenciadas.
- Por qué importa: el sigilo es la mecánica de los niveles mejor recordados del género (Liberación en Call of Duty: WWII, el U-529 en Medal of Honor) y de series enteras (Commandos, Sniper Elite). Para quien juega de oído encaja de forma natural: escuchar pasos, conversaciones y ruidos es exactamente lo que un jugador ciego ya hace. The Last of Us Part II demuestra que un juego de sigilo se puede terminar sin ver con señales sonoras y opciones como invisibilidad al estar tumbado.
- Cómo hacerlo accesible:
  - Un «medidor de detección» sonoro que no depende de la vista: un tono suave desde la posición del guardia que te está detectando, que sube de tono y de ritmo a medida que se llena; un sonido distinto al pasar a sospecha y otro a alarma. Con varios guardias, solo suena el más avanzado, y la tecla de radar (N) dice su estado: «guardia a las 2, 25 metros, sospecha».
  - Los guardias hablan en voz alta según su estado («¿Quién anda ahí?», «Habrá sido el viento», «¡Alarma!»), como en los juegos de sigilo para videntes; eso informa sin interfaz.
  - Una consulta de sigilo (por ejemplo Mayúsculas + H): tu nivel de ruido, si estás a cubierto o a la vista, la luz donde estás y el estado de alerta de la zona.
  - Una señal de cobertura al llegar junto a un muro, un seto o unos sacos terreros que tapan, distinta de la señal de obstáculo.
  - Patrullas: los pasos del guardia y un objeto que lleva (linterna, perro, tintineo de equipo) se oyen en 3D; la baliza puede apuntar a «la ruta de patrulla más cercana».
  - Opciones de ayuda al estilo de The Last of Us Part II: invisibilidad al estar tumbado y quieto (limitada o sin límite), detección más lenta, alarmas desactivadas y «los guardias no se dan la vuelta mientras te acercas por detrás».
- Idea de implementación:
  - La percepción ya calcula vista y ruido con `factor_vista`, `factor_oido` y `RUIDO_POSTURA`. Añadir a cada soldado un valor `deteccion` por observador que sube con la exposición (distancia, postura, luz, cobertura, movimiento, ruido de suelo) y baja con el tiempo, con umbrales de sospecha, búsqueda y alarma.
  - Eventos nuevos: `sospecha` (con la posición que investiga el guardia), `busqueda`, `alarma` (con zona y refuerzos), `alarma_cancelada` y `detectado`.
  - Ruido por superficie (grava y metal suenan más que hierba), por correr, por recargar, por abrir puertas y por disparar; los disparos silenciados generan un ruido corto de poco alcance.
  - Ruidos del entorno que tapan tus disparos y pasos, como en Sniper Elite: generadores, motores, artillería lejana y tormenta reducen temporalmente el oído de los guardias cercanos (evento `ruido_enmascarado`).
  - Bots en estado de guardia con rutas de patrulla definidas en la misión (lista de puntos) y puestos fijos; un guardia que encuentra un cuerpo da la alarma.
  - Alarmas físicas que se pueden sabotear (cortar el cable de la sirena) o activar (campana, sirena, bengala) y que hacen aparecer refuerzos al cabo de un tiempo.
  - Opciones: `ayuda_sigilo_invisible_tumbado`, `velocidad_deteccion` (50 a 200 por ciento), `alarmas_activas`, `avisar_estado_guardias`.

#### A2. Cuchillo y derribos silenciosos

- Qué es: un arma cuerpo a cuerpo para todas las clases (cuchillo o bayoneta), con golpe rápido y con derribo silencioso por la espalda o con el enemigo desprevenido.
- Por qué importa: hoy no hay manera de abatir sin ruido; sin eso el sigilo no funciona. Shades of Doom, uno de los audiojuegos de acción más conocidos, da al jugador cuchillo y puños desde el principio (GMA Games), y Secret Weapons of WWII dio cuchillo a sus comandos (Wikipedia).
- Cómo hacerlo accesible:
  - Una tecla propia y reasignable (por ejemplo, el 6, libre hoy porque las armas van del 1 al 5) y un botón del mando (pulsar la palanca derecha, habitual en los shooters).
  - Señal sonora de «derribo posible» cuando tienes a un enemigo de espaldas a menos de dos metros y no te ha detectado; otra señal si está alerta y el ataque sería un forcejeo ruidoso.
  - El derribo se resuelve en un forcejeo corto con sonido propio y, opcionalmente, una pulsación repetida o mantenida (con opción de convertirla en una sola pulsación, como piden las pautas de motricidad).
  - Una señal de combate cuerpo a cuerpo entrante (como The Last of Us Part II): cuando un enemigo va a golpearte, suena un aviso desde su lado y queda un instante para esquivar o contraatacar.
- Idea de implementación:
  - Arma nueva `cuchillo` en `armas.json` (alcance de 2 metros, daño alto, sin munición) en la ranura 6 de todas las clases, o una acción `atacar_cuerpo_a_cuerpo` sin cambiar de arma, como la granada con G.
  - El servidor valida la distancia, el ángulo (espalda: más de 120 grados respecto a la mirada del enemigo) y el estado de alerta. Eventos `derribo_silencioso`, `forcejeo`, `golpe_cuerpo_a_cuerpo`.
  - Ruido del derribo casi nulo; el cuerpo queda en el suelo y puede ser descubierto. Opción de arrastrar el cuerpo a un sitio oscuro (Mayúsculas + E) en misiones de sigilo.
  - Frases: el enemigo ahoga un grito; tu personaje no habla para no delatarte.

#### A3. Misiones de infiltración y sabotaje de verdad

- Qué es: objetivos nuevos que se hacen con las manos y no con balas: colocar cargas explosivas con temporizador, cortar alambradas y cables de teléfono, robar documentos, abrir cajas fuertes, liberar prisioneros, escoltarlos, poner o quitar disfraces, marcar blancos para la artillería y escapar.
- Por qué importa: las plantillas «sabotaje» e «infiltración» del generador hoy se reducen a llegar y destruir. Las misiones recordadas del género son las de disfraz, documentos y cargas (Medal of Honor Wiki, PC Gamer sobre Call of Duty: WWII; Secret Weapons of WWII con explosivos en los conductos de ventilación según su ficha). Además rompen la monotonía de disparar y dan un papel a quien prefiere pensar a apuntar.
- Cómo hacerlo accesible:
  - Cada objeto interactivo suena desde su sitio con un sonido fijo de su tipo (caja fuerte, carpeta, alambrada, cable, prisionero que respira o pide ayuda), y aparece en la lista de la baliza y en el escáner.
  - Las acciones largas se hacen manteniendo E (o el botón de usar) con un sonido de progreso que dice por cuartos «cortando, mitad», como ya hace la captura de banderas; se pueden interrumpir y retomar.
  - Las cargas con temporizador tienen un tic que se acelera y una cuenta hablada («carga puesta, 30 segundos», «10 segundos») que se puede desactivar.
  - El escoltado sigue al jugador como un bot con la orden «seguidme», dice cuando se queda atrás o está herido, y la baliza puede apuntar a él.
  - Disfraz: mientras lo llevas, los guardias a más de cierta distancia no te reconocen; acercarte, correr o llevar un arma en la mano lo rompe. Se avisa con una frase al ponerlo y otra cuando «un guardia te mira con atención».
- Idea de implementación:
  - Tipos de objetivo nuevos en las misiones: `colocar_carga`, `cortar`, `recoger_objeto` (documentos, llaves, planos), `abrir` (caja fuerte, puerta cerrada), `liberar`, `escoltar` (hasta un punto, con el escoltado como entidad que puede morir), `marcar_objetivo` (prismáticos sobre un blanco), `escapar` (llegar a la zona de extracción), `no_ser_detectado` (condición que falla con la alarma) y `mantener_disfraz`.
  - Clase o equipo «zapador» o «comando» opcional, o ampliar el ingeniero: carga de demolición (temporizador o detonador), cizalla y ganzúa.
  - Eventos: `carga_colocada`, `carga_tic`, `carga_detonada`, `alambrada_cortada`, `cable_cortado`, `documentos_robados`, `prisionero_liberado`, `escoltado_herido`, `disfraz_puesto`, `disfraz_descubierto`.
  - El generador de misiones aprovecha esos objetivos en las plantillas «sabotaje» e «infiltración» y en una nueva, «rescate».

#### A4. Campaña narrativa con personajes y dramas sonoros

- Qué es: una o varias campañas con historia, personajes recurrentes que hablan, escenas entre misiones narradas como radioteatro, decisiones o variantes, progreso guardado y cosas que se desbloquean.
- Por qué importa: hoy la campaña son ocho misiones sueltas sin historia. En los audiojuegos la narración es uno de los mayores atractivos: A Hero's Call financió con Kickstarter más de 17.000 palabras de diálogo con actores (Second Sense, Designing Sound), y Shades of Doom guía al jugador con una historia que se descubre por pistas (GMA Games). Una escena en audio no necesita audiodescripción aparte: ya es audio.
- Cómo hacerlo accesible:
  - Las escenas son pistas de audio con voces, efectos y música; si falta una grabación la dice el lector, como pasa ya con las voces.
  - Se pueden pausar, repetir la última frase, saltar a la siguiente frase o saltar la escena entera, y releer su texto línea a línea (las pautas piden poder repetir toda narración).
  - Antes de cada misión, briefing con el mismo formato que hoy; después, informe de resultado con lo conseguido.
  - Un menú de campaña con capítulos, misión actual, misiones cumplidas, nivel de dificultad elegido y escenas ya vistas para volver a oírlas.
- Idea de implementación:
  - Formato de campaña en datos: `campañas/<id>/campaña.json` con capítulos, misiones, escenas y condiciones; escenas como lista de líneas (`personaje`, `clave_voz`, `texto`, `efecto`, `pausa`) que se reproducen con el motor de sonido y se leen si falta el audio.
  - Personajes con voz propia (carpeta `data\voces\<idioma>\campaña\<personaje>`), reutilizando el sistema de voces sustituibles.
  - Eventos de guion dentro de la misión: `dialogo` (un personaje habla por radio o en 3D), `escena` (pausa la partida en solitario y reproduce), `objetivo_secreto`.
  - Desbloqueos: misiones extra, armas nuevas en el entrenamiento, pistas de música y escenas en una «sala de archivos».
  - El editor de contenidos gana una plantilla de campaña y de escena.

#### A5. Personalizar la partida

- Qué es: que quien crea una partida rápida o un servidor elija mucho más que mapa, modo, soldados, dificultad, tickets y tiempo: tamaño del mapa, tamaño de cada equipo por separado, tiempo de reaparición, límites por clase, vehículos disponibles, hora del día y clima, munición limitada, fuego amigo y dificultad por aspecto.
- Por qué importa: las pautas piden exponer el mayor número posible de variables. Los jugadores de audiojuegos tienen niveles muy distintos y montan partidas a su medida; los servidores de Day of Defeat limitan clases como francotirador y ametrallador (Wikipedia, Day of Defeat Wiki). El juego ya tiene casi todo esto por dentro (`reaparicion`, `permitidos`, `hora`, `clima`) sin forma de elegirlo.
- Cómo hacerlo accesible:
  - Un submenú «Ajustes avanzados» dentro de Partida rápida y de Crear partida, con ajustes que se cambian con las flechas y F1 en cada uno, para no alargar el menú principal.
  - Perfiles guardables («Mi partida nocturna», «Solo infantería») y botón de volver a los valores de serie.
  - En el menú de aparición, las clases llenas se anuncian como «Antitanque, llena, 2 de 2» (Day of Defeat ya lo hacía en su menú de clases, según su wiki).
- Idea de implementación:
  - Exponer las opciones existentes de la simulación y añadir: `limite_clase` (diccionario por clase), `soldados_A` y `soldados_B`, `municion_limitada`, `reaparicion_vehiculos` (multiplicador), `vehiculos` por tipo (casillas), `tamaño_mapa` para mapas generados, `bots_dificultad_por_equipo`.
  - Opciones nuevas del servidor dedicado: `--reaparicion`, `--hora`, `--clima`, `--limites "reconocimiento=2,antitanque=3"`, `--vehiculos sin_aviones`.
  - Dificultad por aspecto (ver A6).

#### A6. Opciones de dificultad y accesibilidad propias de los audiojuegos

- Qué es: un conjunto de ayudas que se activan una a una: velocidad del juego, giro automático hacia el sonido, verbosidad de cada tipo de señal, avisos de lo que pasa detrás, dificultad separada para puntería, percepción y agresividad de los bots, y campos de práctica temáticos.
- Por qué importa: las pautas piden ajustar la velocidad del juego, muchos niveles de dificultad que se puedan cambiar durante la partida, y modos de ayuda seleccionables por separado (Game Accessibility Guidelines, Can I Play That). Lone Wolf incluye rutinas que frenan el juego para dar tiempo a la voz (GMA Games); Shades of Doom tiene cinco niveles de dificultad; The Last of Us Part II tiene cámara lenta, fijación de blanco y enemigos que no flanquean.
- Cómo hacerlo accesible:
  - Velocidad del juego de 50 a 100 por ciento en partidas sin conexión, con la opción de ralentizar solo a los enemigos (lo que Can I Play That considera ideal).
  - Pausa automática breve, en solitario, cuando el lector tiene que decir algo urgente y largo (por ejemplo, el briefing de un objetivo nuevo), opcional.
  - Giro automático: al recibir un disparo, opción de girarse hacia el tirador, o una tecla que te encara al último que te disparó.
  - Verbosidad por categoría (combate, orientación, vehículos, radio, mando), además del F12 global.
  - Dificultad por aspecto: puntería de los bots, tiempo de reacción, alcance de vista, si flanquean, daño recibido (ya existe), cantidad de enemigos y si los vehículos enemigos se usan.
  - Campos de práctica: galería de tiro con dianas que se mueven y suenan, pista de obstáculos para el sigilo con guardias que no disparan, polígono de granadas y de antitanque, circuito de conducción y de aterrizaje, puntuación y récord personal.
- Idea de implementación:
  - La simulación ya tiene un paso fijo; aplicar un multiplicador del tiempo en el bucle sin conexión, y en el modo «solo enemigos» escalar la velocidad, la cadencia y la reacción de los bots.
  - Opciones: `velocidad_juego`, `ralentizar_solo_enemigos`, `girar_hacia_atacante`, `verbosidad_<categoria>`, `bots_flanquean`, `bots_punteria`, `bots_reaccion`, `bots_vista`.
  - Preajustes al estilo de The Last of Us Part II: «Aprender sin presión», «Normal», «Veterano», con cada opción cambiable después.

#### A7. Noche y clima que cambian lo que se ve y lo que se oye

- Qué es: hora del día (día, atardecer, noche, amanecer) y clima (despejado, niebla, lluvia, tormenta, viento, tormenta de arena) que afectan al alcance de vista y oído de bots y jugadores, al vuelo y a la navegación, con ambiente sonoro propio.
- Por qué importa: el juego tiene una misión llamada «Noche en el puerto» que hoy no cambia nada. La noche y el mal tiempo son el aliado natural del sigilo y añaden variedad a los mapas. Top Speed ya usaba efectos de clima en sus recorridos (Playing in the Dark). Para el jugador ciego es una ventaja justa: la noche iguala a los videntes con él.
- Cómo hacerlo accesible:
  - Ambiente sonoro por hora y clima: grillos, ranas y búhos de noche; lluvia que suena distinta sobre tejado, chapa, tierra y agua; truenos que iluminan (los enemigos te ven un instante, y se avisa); viento con ráfagas; sirena de niebla en la costa.
  - El ruido del clima tapa pasos y disparos lejanos para todos por igual: el jugador lo oye, y los bots también lo sufren.
  - Bengalas y reflectores: un sonido de bengala al subir y un zumbido de reflector que barre; si te ilumina, aviso «te ilumina el reflector».
  - L (dónde estoy) y el inicio de la partida dicen la hora y el clima; el ambiente no tapa nunca las señales de orientación (categoría «navegacion» con prioridad máxima, como ya ocurre).
- Idea de implementación:
  - Usar `VISTA_HORA`, `VISTA_CLIMA` y `OIDO_CLIMA`, que ya existen, y exponer `hora` y `clima` en partida rápida, servidor, misiones y generador de misiones.
  - Añadir `luz_local`: zonas iluminadas (farolas, incendios, bengalas, reflectores) que anulan la noche en un radio, y eventos `bengala`, `reflector_te_ilumina`, `relampago`.
  - Clima dinámico opcional (empieza despejado y llega la tormenta) con evento `cambio_clima` y frase del mando.
  - En el aire: niebla y tormenta bajan la visibilidad del piloto y los avisos de suelo ganan importancia; turbulencias en tormenta.
  - En el mar: oleaje que mueve la lancha y la sonda.

#### A8. Repetir y repasar las señales sonoras

- Qué es: poder volver a oír los últimos sonidos importantes en su posición original, no solo los mensajes de voz, y consultar qué significaba cada uno.
- Por qué importa: el juego ya tiene historial de mensajes, pero un sonido de aviso (granada, mina, disparo de francotirador, carga, alarma) pasa una vez y no se puede repasar. Las pautas piden repetir toda narración e instrucción; AFB recomienda una tecla para repetir la información no interactiva. Es la ayuda que más falta cuando hay mucho ruido en combate.
- Cómo hacerlo accesible:
  - Una tecla (por ejemplo, Mayúsculas + F2) repite el último sonido de aviso desde donde sonó, y dice qué era, desde dónde y hace cuánto: «Disparo de fusil de precisión, a las 10, unos 300 metros, hace 4 segundos».
  - Un «historial de sonidos» que se recorre como el de mensajes, con Control + Mayúsculas + Re Pág y Av Pág.
  - Opción de describir con voz algunos sonidos clave al oírlos la primera vez en una partida (modo aprendizaje), con la misma explicación que en Aprender los sonidos.
- Idea de implementación:
  - La capa de audio del mundo ya traduce eventos a sonidos; guardar en un búfer circular los últimos 20 eventos «importantes» con clave, posición relativa en el momento y hora.
  - Opciones: `historial_sonidos`, `describir_sonidos_nuevos`.

#### A9. Órdenes de escuadra ampliadas y escuadra que se nota

- Qué es: una escuadra con nombre y personalidad, más órdenes (fuego de supresión sobre una zona, flanquear por la izquierda o la derecha, alto el fuego, silencio para el sigilo, tomar cobertura, reagruparse, usar ese vehículo, curarme, poner minas aquí, llamar artillería al objetivo marcado), estado de la escuadra a petición, líder de escuadra con aparición junto a él y respuestas habladas de los compañeros.
- Por qué importa: Brothers in Arms convirtió las órdenes y la táctica de fijar y flanquear en su seña de identidad (PC Gamer). Battlefield 2 hizo que la escuadra fuera un punto de aparición (Wikipedia). Para quien juega sin ver, una escuadra que avisa en voz alta de lo que ve y hace es una fuente de información enorme y además compañía.
- Cómo hacerlo accesible:
  - El menú de órdenes (U) se agrupa en movimiento, fuego, apoyo y sigilo; cada orden dice el destino (la dirección a la que miras, la baliza o el blanco elegido con Tabulador).
  - Los compañeros contestan y avisan en 3D con su voz: «¡Tanque a las 3!», «Flanqueando por la izquierda», «Estoy herido», «Sin munición».
  - Una tecla de estado de la escuadra: quién está vivo, su vida, su munición y dónde está («Cabo Ruiz, 60 por ciento, a las 8, 15 metros»).
  - Un acceso rápido de mando: mantener U y pulsar una dirección de la cruceta.
- Idea de implementación:
  - Ampliar la IA de bots con órdenes `suprimir(zona)`, `flanquear(lado, objetivo)`, `silencio`, `cubrirse`, `reagrupar`, `usar_vehiculo(id)`, `curar(jugador)`, `minar(punto)`.
  - Eventos `orden_aceptada`, `orden_imposible` (con motivo), `aviso_compañero` (tipo y posición).
  - En multijugador, puesto de líder de escuadra humano con aparición junto a él y marcadores de orden que los demás oyen como baliza.

### Prioridad media

#### M1. Supresión y moral

- Qué es: estar bajo fuego cercano (balas que pasan, explosiones) aumenta un valor de supresión que empeora la puntería y la velocidad, y que hace que los bots se agachen y dejen de disparar; el fuego de supresión pasa a ser una táctica.
- Por qué importa: en Red Orchestra 2 estar bajo fuego sostenido nubla la vista, reduce la movilidad y empeora la puntería (bit-tech), y en Brothers in Arms suprimir para flanquear es la base del juego. Da sentido a las ametralladoras más allá de las bajas.
- Cómo hacerlo accesible:
  - El efecto no es visual: con supresión alta, los sonidos de fuera se amortiguan con un filtro de paso bajo, se oye un pitido de oídos tras explosiones cercanas, el latido y la respiración aumentan; nada de eso tapa nunca las señales de orientación.
  - Aviso hablado al pasar el umbral («¡Te están suprimiendo!») y cuando baja, opcional.
  - Una señal cuando tu fuego está suprimiendo a un enemigo («enemigo suprimido» desde su posición), equivalente al indicador de Brothers in Arms.
  - Opción para reducir o quitar el efecto sobre el sonido (por accesibilidad auditiva).
- Idea de implementación:
  - Campo `supresion` en cada soldado que sube con los chasquidos de bala (la simulación ya calcula la bala que pasa cerca) y las explosiones, y baja con el tiempo y estando a cubierto.
  - Afecta a la dispersión, a la velocidad de giro de la mira y, en bots, a la probabilidad de disparar y de moverse.
  - Eventos `suprimido`, `supresion_fin`, `enemigo_suprimido`. Opciones `efecto_supresion_sonido`, `avisar_supresion`.

#### M2. Francotirador: mira, respiración y distancia

- Qué es: una mira telescópica con zoom que reduce el campo y estabiliza la puntería, contener la respiración unos segundos para un tiro perfecto, cansancio que lo dificulta tras correr, y la caída de la bala a gran distancia.
- Por qué importa: el fusil de precisión es hoy un fusil más preciso, sin técnica propia. Sniper Elite construye todo su juego sobre contener la respiración ligado al ritmo cardiaco y sobre ocultar el disparo bajo ruidos (Digital Trends, Attack of the Fanboy).
- Cómo hacerlo accesible:
  - Al apuntar con la mira suena un clic de mira y el tono de la ayuda de puntería se vuelve más fino (más preciso, más agudo cuanto más centrado).
  - Mantener una tecla (o el gatillo izquierdo a medias) contiene la respiración: se oye la inspiración, el latido baja y el tono guía deja de oscilar; al acabarse el aire se oye la exhalación forzada y la mira tiembla más.
  - La distancia al blanco elegido se dice al apuntar («blanco a 320 metros») y la mira se puede ajustar a 100, 200, 300 o 400 metros con dos teclas, con anuncio.
  - Viento opcional, solo en dificultad alta, anunciado al empezar y con L.
- Idea de implementación:
  - Estado `apuntando_mira` en el soldado con multiplicador de dispersión y de velocidad de giro, y estado `respiracion_contenida` con un contador.
  - El ritmo cardiaco ya se oye con poca vida; generalizarlo con el esfuerzo (la respiración agitada tras correr ya existe).
  - Eventos `mira_dentro`, `mira_fuera`, `respiracion_contenida`, `respiracion_agotada`, `ajuste_alza`.

#### M3. Medallas, rangos, progresión y estadísticas

- Qué es: rangos que suben con los puntos, condecoraciones por logros concretos (capturas, curaciones, reparaciones, derribos de aviones, misiones de sigilo sin alarma), estadísticas detalladas por arma, clase y vehículo, y desbloqueos cosméticos o de variantes de arma.
- Por qué importa: Battlefield 2 introdujo 21 rangos con desbloqueos y condecoraciones (cintas, insignias, medallas) guardadas en el servidor, y es una de las razones por las que sus jugadores siguieron años (Wikipedia, Battlefield Wiki). En los audiojuegos con comunidad (Swamp, Top Speed con sus récords) el progreso y la comparación son parte de la motivación.
- Cómo hacerlo accesible:
  - Cada ascenso y medalla suena con una fanfarria corta y una frase del mando, y no interrumpe lo urgente (prioridad baja, espera al final de la acción).
  - Tu perfil gana secciones que se leen línea a línea: rango y puntos hasta el siguiente, medallas con su descripción y fecha, y estadísticas por arma, clase, vehículo y mapa.
  - Lista de medallas pendientes con lo que falta («Medalla del ingeniero: 640 de 1.000 puntos de reparación»).
- Idea de implementación:
  - El final de partida ya calcula bajas, caídas, capturas y puntos; añadir contadores por evento (curar, reparar, munición dada, marcas, derribos, aterrizajes, minas que estallan, derribos silenciosos).
  - Archivo de datos `medallas.json` con condiciones, para que se puedan editar y traducir, y rangos en `rangos.json`.
  - En multijugador, el servidor manda las estadísticas al cliente al terminar; el perfil sigue siendo local.
  - Los bots ya tienen rangos de nombre (Soldado, Cabo, Sargento); se pueden ligar a su dificultad.

#### M4. Vehículos y logística: camión de suministro, reparación, lanzamientos en paracaídas

- Qué es: un camión de suministro (munición y reparación para lo que está cerca, punto de aparición opcional), cajas lanzadas en paracaídas que pide el líder o el comandante, avión de transporte para saltar sobre una zona, vehículo de reparación y fortificaciones que se pueden construir.
- Por qué importa: Hell Let Loose y Post Scriptum basan su juego de equipo en camiones de suministro, cajas en paracaídas y puntos de aparición que monta el equipo (GameSkinny, GameGrin); Battlefield V hace escasos la munición y la vida y deja construir sacos terreros y alambradas (EA). Da trabajo útil a quien no quiere estar en primera línea.
- Cómo hacerlo accesible:
  - Un sonido de zona de suministro (traqueteo de cajas) desde el camión; al entrar en su radio, señal y frase «Zona de suministro».
  - Las cajas en paracaídas se oyen caer (avión que pasa, paracaídas que se abre, golpe al tocar suelo) y entran en la baliza como «Caja de suministro, a las 2, 80 metros».
  - Construir: mantener E delante de un punto de construcción, con sonido de pala o martillo y progreso por cuartos.
- Idea de implementación:
  - Tipo de vehículo `camion` en `vehiculos.json` con `suministro_radio` y `aparicion`; reutilizar la recarga de munición de banderas y bases.
  - Orden de radio nueva «Pido suministro» y, para el líder, «Lanzamiento de suministros» con tiempo de espera; evento `lanzamiento_paracaidas` con la caja como objeto recogible.
  - Avión de transporte con asientos de paracaidista y salto en grupo; modo de partida «Asalto aerotransportado».
  - Fortificaciones como objetos del mapa con vida: sacos terreros, alambrada y obstáculo antitanque, que el ingeniero pone y que bloquean el escáner y la ruta.

#### M5. Operaciones encadenadas

- Qué es: una partida larga en varias fases o mapas seguidos donde el resultado de cada fase cambia la siguiente (tickets, vehículos, posición de partida).
- Por qué importa: es la forma moderna de dar sensación de campaña al multijugador; Battlefield V la llama Grand Operations y encadena varios «días» de batalla (EA).
- Cómo hacerlo accesible: briefing hablado entre fases con el resumen de lo ocurrido, y una tecla para oír el estado de la operación (fase actual, ventaja acumulada).
- Idea de implementación: archivo de operación con lista de mapa, modo y reglas de arrastre; el servidor dedicado ya rota mapas y puede pasar el estado de una fase a la siguiente.

#### M6. Clasificaciones

- Qué es: tablas de récords locales y, opcionalmente, en línea: mejor tiempo por misión, mejor puntuación en los campos de práctica, aterrizajes más precisos, rachas.
- Por qué importa: Top Speed guarda récords para compararlos con otros jugadores (Playing in the Dark), y la comparación es lo que mantiene viva una comunidad pequeña.
- Cómo hacerlo accesible: tablas que se leen línea a línea («1. Nombre, 3 minutos 12 segundos, dificultad difícil»), con tu posición dicha al terminar.
- Idea de implementación: primero local, en el perfil. Después, un servicio opcional y desactivable en el que el servidor dedicado firma los resultados; nunca datos personales más allá del nombre de soldado.

#### M7. Avisos de amenaza por la espalda y flanqueo

- Qué es: un aviso sonoro breve cuando un enemigo visible para tu equipo se acerca por detrás o por un flanco a corta distancia.
- Por qué importa: es la información que un vidente obtiene con un vistazo y que de oído se pierde en el fragor. The Last of Us Part II resuelve lo mismo con «enemigos no flanquean» y señales de combate.
- Cómo hacerlo accesible: un sonido corto desde la dirección, solo para enemigos que tu equipo ve de verdad (la misma regla honesta de la ayuda de puntería), desactivable.
- Idea de implementación: comprobación en la percepción del cliente con el mismo filtro de enemigos vistos; evento `amenaza_flanco`.

### Prioridad baja

#### B1. Mods de comportamiento y repositorio de contenido

- Qué es: ampliar los mods de datos (que ya existen en `data\mods`) con guiones de misión sencillos (condiciones y acciones declarativas), campañas de usuario, y un repositorio dentro del juego para descargar mapas, misiones y campañas de la comunidad.
- Por qué importa: Lone Wolf presume de más de cien misiones creadas por usuarios gracias a su módulo de creación (GMA Games), y en Swamp la creación de campañas es un tema habitual de su comunidad en AudioGames.net. El generador y el editor ya ponen la base.
- Cómo hacerlo accesible: navegador de contenidos en menú hablado, con descripción, autor, valoración y tamaño antes de descargar, y pregunta de confirmación.
- Idea de implementación: guiones declarativos en JSON (disparadores «cuando entra en zona», «cuando suena la alarma», acciones «dialogo», «aparecer refuerzos», «cambiar clima»), sin código ejecutable, validados por el editor; descargas firmadas como las actualizaciones.

#### B2. Puesto de comandante

- Qué es: un jugador por equipo que ve el campo de batalla con el radar ampliado y pide artillería, reconocimiento aéreo, lanzamientos de suministros y da órdenes a las escuadras.
- Por qué importa: lo introdujo Battlefield 2 (Wikipedia) y existe en Hell Let Loose; para jugadores ciegos puede ser un papel estratégico muy atractivo, cercano a SoundRTS.
- Cómo hacerlo accesible: interfaz basada en el explorador del mapa (F3), que ya existe, con listas de escuadras y de capacidades con su tiempo de recarga.
- Idea de implementación: asiento especial en la base; reutiliza el explorador, la artillería y los lanzamientos de M4.

#### B3. Otras armas y equipo de época

- Qué es: escopeta, lanzallamas, mortero ligero, ametralladora que hay que desplegar (sobre bípode) y que se recalienta, cócteles incendiarios, granadas de humo.
- Por qué importa: en Day of Defeat la ametralladora hay que desplegarla para disparar con precisión y la del Eje se recalienta (Wikipedia, Day of Defeat Wiki); el humo es la contrapartida natural del sigilo y de la supresión.
- Cómo hacerlo accesible: cada arma con su sonido y su explicación en F1; el humo como zona que se anuncia al entrar y que corta la vista (no el oído).
- Idea de implementación: nuevos arquetipos en `armas.json` con propiedades `despliegue`, `recalentamiento`, `humo`, `incendio`.

#### B4. Submarino

- Qué es: un submarino jugable con periscopio, sonar e inmersión.
- Por qué importa: Lone Wolf, de GMA, es un juego de submarinos de la Segunda Guerra Mundial con sonar, periscopio y torpedos, muy citado en la comunidad (GMA Games), y el juego ya tiene sonda y destructores.
- Cómo hacerlo accesible: el sonar es por naturaleza un sonido; pings activos que revelan y delatan, escucha pasiva por rumbo.
- Idea de implementación: vehículo naval con profundidad como tercer eje, torpedos como proyectiles lentos, cargas de profundidad para el destructor.

## 3. Ideas de contenido: tres campañas

Las tres son ficción original. Los nombres de lugares, personajes y unidades son inventados; solo el marco general (desembarcos en Europa, guerra del desierto, islas del Pacífico) es histórico. Cada campaña mezcla batallas de armas combinadas con misiones de sigilo e infiltración, y cada misión dice qué mapa de serie o qué bioma del generador puede servir.

### Campaña 1: «Marea de Acero» (desembarco en Europa y avance)

Protagonista: el sargento Julián Arce, de la 3.ª Compañía de un batallón inventado, el «Batallón Gaviota». Personajes recurrentes: la cabo Nora Vidal, radiotelegrafista de voz tranquila; el soldado Pepe «Chispas» Molina, ingeniero bromista; Claire Duret, enlace de la resistencia local; el comandante enemigo, coronel Ruprecht Halder-Sohm, que habla por los altavoces del puerto. Las escenas entre misiones son cartas, emisiones de radio y conversaciones en la trinchera.

1. «La víspera» (infiltración nocturna, costa): antes del desembarco, Arce y dos comandos llegan en bote neumático de noche, cortan las alambradas de la playa, quitan cargas de las minas marcadas y señalan los nidos de ametralladora para la artillería naval. Fracasa si suena la alarma. Mapa: Cabo Tormenta de noche, con niebla.
2. «Cabeza de playa» (asalto de armas combinadas, costa): desembarco en lanchas con apoyo de cazas; capturar el faro y los búnkeres que la noche anterior se marcaron (si la misión 1 salió bien, hay menos nidos activos).
3. «Los setos» (combate de escuadra, campo): avanzar entre setos con la escuadra usando órdenes de supresión y flanqueo; destruir dos cañones anticarro. Mapa: Valle del Trigo.
4. «El puente de Saint-Aubert» (sabotaje y escolta, campo): de noche, llevar a la ingeniera de la resistencia hasta el puente, protegerla mientras retira las cargas que el enemigo puso para volarlo y aguantar el contraataque al amanecer.
5. «Papeles» (sigilo con disfraz, puerto): Claire consigue a Arce un uniforme; entrar en el cuartel del puerto, pasar dos controles sin correr ni sacar el arma, fotografiar o robar los planos de las defensas y salir. Opción de silenciar a un oficial con el cuchillo en un despacho. Mapa: Puerto Esperanza.
6. «Prisioneros» (rescate, pueblo): liberar a la tripulación de un bombardero derribado retenida en una granja, de noche y con lluvia; sacar a tres prisioneros heridos hasta un jeep y escapar.
7. «Tormenta de hierro» (batalla grande, campo): conquista con tanques, artillería y aviación para tomar el cruce de caminos; Halder-Sohm se rinde por radio si se toman todas las banderas antes del tiempo límite (final alternativo).

### Campaña 2: «Arena y Sed» (la guerra del desierto)

Protagonista: la piloto de reconocimiento y después jefa de patrulla Lucía Ferrer, de una «Patrulla del Desierto» inventada que opera tras las líneas en jeeps. Personajes: el guía nómada Idris, que oye el desierto mejor que nadie; el mecánico Tobías Grau; el capitán enemigo Falk Weinmeister, cazador de patrullas. Las escenas son conversaciones junto al fuego del campamento, con el viento siempre presente.

1. «Aterrizaje forzoso» (supervivencia y orientación, desierto): el caza de Ferrer cae en la arena; con la brújula y el viento hay que llegar al oasis antes de que el calor y la sed acaben con ella, evitando una patrulla en moto. Enseña orientación sin baliza (opción de activarla en fácil). Mapa: Arenas de Kasbah.
2. «Los camellos de hierro» (incursión con jeeps): de noche, atacar un aeródromo enemigo, destruir aviones aparcados con cargas y escapar antes de que despeguen los cazas.
3. «El pozo envenenado» (sigilo y escolta): Idris debe llegar a un pozo vigilado para comprobar si lo han envenenado; escoltarlo entre patrullas con perros y regresar sin ser vistos.
4. «Tormenta de arena» (batalla con clima, desierto): una tormenta de arena reduce la vista de todos a pocos metros; defender el oasis contra un ataque de blindados guiándose por el oído.
5. «El mapa del coronel» (infiltración en las ruinas): robar el cuaderno de campos de minas de Weinmeister de su tienda de mando en las ruinas, con guardias que hacen rondas y un generador cuyo ruido tapa los pasos.
6. «Corredor de minas» (ingenieros, desierto): con el cuaderno, abrir un pasillo en un campo de minas para que pasen los tanques aliados, marcando el camino con banderines y defendiendo a los zapadores.
7. «El último tren» (asalto final): detener un tren de suministros enemigo volando la vía y emboscándolo; Weinmeister viaja en él y el duelo final es de francotiradores en las dunas, con respiración contenida y viento.

### Campaña 3: «Islas del Humo» (el Pacífico)

Protagonista: el marinero y después operador de radio Ernesto Salas, en un destructor inventado, el «Albatros», y su hermana Rosa Salas, enfermera en el hospital de una isla. La guerra se cuenta desde el mar, el aire y la selva. El enemigo es la guarnición de las islas (sin nombres reales). Las escenas son guardias nocturnas en cubierta, mensajes en clave y cartas entre hermanos.

1. «Rumbo a la niebla» (naval, islas): escoltar un convoy entre islas con niebla, defendiéndolo de lanchas torpederas y aviones con el antiaéreo y el cañón naval; usar la sonda entre arrecifes. Mapa: Archipiélago del Coral.
2. «La estación de radio» (infiltración desde el mar): de noche y con lluvia, bajar a tierra en bote, subir por la selva evitando patrullas y centinelas en árboles, cortar los cables y robar el libro de claves de la estación de radio enemiga.
3. «Desembarco en Isla Ceniza» (armas combinadas): asalto anfibio con lanchas, tanques y cazas desde el portaaviones; tomar la pista de aviación para que los aviones propios puedan aterrizar (aterrizaje automático disponible).
4. «Los túneles» (combate cercano y sigilo): limpiar un sistema de búnkeres y túneles con escuadra, linterna y cuchillo; el eco y la oclusión son clave, y los enemigos tienden emboscadas.
5. «El hospital» (defensa y escolta): una ofensiva nocturna amenaza el hospital de Rosa; aguantar hasta que lleguen las lanchas y escoltar a los heridos hasta la playa.
6. «Pilotos perdidos» (rescate aéreo y en selva): saltar en paracaídas para rescatar a dos pilotos caídos, guiarlos de noche hasta una playa y llamar a un hidroavión o una lancha para sacarlos.
7. «El volcán» (batalla final con clima): tormenta tropical y erupción de fondo; conquista de la última isla con todo el equipo, con la opción de sabotear antes los cañones costeros en una fase de sigilo que cambia la dificultad del asalto.

## 4. Sonidos y frases de voz nuevos

Las claves siguen la convención del catálogo actual (snake_case en español). Las marcadas como «señal» son señales de orientación o de interfaz: deberían ir en la categoría de navegación o interfaz y no cambiar con los packs, como las actuales. Las demás son sustituibles por packs.

### Sigilo y alarma

- senal_deteccion: señal. Tono suave desde el guardia que te está detectando; sube de tono y de ritmo a medida que se llena el medidor.
- senal_sospecha: señal. Dos notas ascendentes cuando un guardia pasa a sospecha.
- senal_busqueda: señal. Patrón intermitente mientras te buscan.
- senal_detectado: señal. Golpe seco y grave cuando un guardia te ha detectado del todo.
- senal_oculto: señal. Nota descendente y suave cuando vuelves a estar oculto o la búsqueda termina.
- senal_cobertura: señal. Toque corto al llegar a una cobertura que tapa la vista.
- senal_derribo_posible: señal. Clic suave cuando un enemigo desprevenido está a tu alcance por la espalda.
- senal_zona_iluminada: señal. Tono brillante al entrar en una zona con luz (farola, incendio, bengala).
- alarma_sirena: sirena de alarma de un puesto enemigo, en 3D.
- alarma_campana: campana de alarma de un campamento.
- alarma_silbato: silbato de un guardia que da la voz de alarma.
- pasos_sigilo: pasos lentos y cuidadosos (variantes por suelo, como los pasos actuales).
- perro_ladrido: ladrido de perro de patrulla; perro_gruñido: gruñido cuando huele algo cerca.
- linterna_clic: encender o apagar una linterna.
- reflector_zumbido: zumbido continuo de un reflector que barre; reflector_encendido: golpe eléctrico al encenderse.
- bengala_disparo y bengala_chisporroteo: disparo de bengala y su chisporroteo mientras ilumina al caer.
- disparo_silenciado: disparo de pistola o subfusil con silenciador.
- cuerpo_arrastrar: arrastrar un cuerpo por el suelo.
- puerta_chirrido: puerta que chirría (ruido que delata).
- tropiezo_lata: lata o botella que pateas sin querer (ruido que delata).
- generador_motor: generador eléctrico en marcha, que tapa disparos y pasos cercanos.

### Cuerpo a cuerpo

- cuchillo_desenvainar: sacar el cuchillo.
- cuchillo_tajo: tajo al aire.
- cuchillo_golpe: golpe de cuchillo que alcanza.
- derribo_silencioso: forcejeo breve y grito ahogado.
- forcejeo_ruidoso: lucha cuerpo a cuerpo que se oye lejos.
- culatazo: golpe con la culata.
- senal_golpe_entrante: señal. Aviso desde el lado del enemigo que va a golpearte.

### Infiltración, sabotaje y rescate

- carga_colocar: colocar una carga de demolición y ajustar el temporizador.
- carga_tic: tic del temporizador (se acelera al final).
- detonador_activar: palanca del detonador.
- cizalla_cortar: cortar alambre de espino.
- cable_cortar: cortar un cable de teléfono o de una sirena.
- ganzua: abrir una cerradura con ganzúa.
- caja_fuerte_rueda y caja_fuerte_abrir: giro de la rueda y apertura de una caja fuerte.
- documentos_hojear: hojear papeles y guardarlos.
- camara_foto: disparo de una cámara de fotos de época.
- cuerdas_cortar: cortar las cuerdas de un prisionero.
- prisionero_respiracion: respiración agitada de un prisionero que espera (sirve para encontrarlo de oído).
- disfraz_ponerse: ponerse un uniforme.
- senal_objeto_mision: señal. Pulso desde un objeto interactivo de la misión.
- senal_progreso_accion: señal. Progreso por cuartos de una acción larga (cortar, abrir, colocar).

### Noche y clima

- ambiente_noche_campo: grillos, ranas y algún búho.
- ambiente_noche_desierto: viento suave y silencio con insectos lejanos.
- ambiente_noche_selva: insectos, aves nocturnas y goteo.
- lluvia_suave y lluvia_fuerte: lluvia en general.
- lluvia_tejado, lluvia_chapa y lluvia_agua: lluvia sobre distintas superficies cercanas.
- trueno_cercano y trueno_lejano: truenos.
- viento_rafaga: ráfaga de viento.
- tormenta_arena: arena que azota, con silbido.
- sirena_niebla: sirena de niebla de la costa o de un barco.
- oleaje_fuerte: mar agitado contra el casco.

### Supresión y francotirador

- bala_supresion: varias balas que pasan muy cerca seguidas.
- oido_pitido: pitido de oídos tras una explosión cercana.
- respiracion_contener: inspiración profunda al contener la respiración.
- respiracion_soltar: exhalación al soltar el aire o al agotarse.
- latido_calmo: latido lento mientras contienes la respiración.
- mira_dentro y mira_fuera: llevarse la mira al ojo y apartarla.
- alza_ajuste: clic de ajuste del alza de la mira.
- senal_enemigo_suprimido: señal. Toque desde un enemigo al que estás suprimiendo.
- senal_amenaza_flanco: señal. Aviso corto desde la dirección de un enemigo que se acerca por detrás o por un lado.

### Logística y vehículos

- camion_motor: motor de camión de suministro.
- camion_suministro_zona: traqueteo de cajas en la zona de suministro.
- avion_transporte: motores de un avión de transporte.
- caja_paracaidas_abrir y caja_paracaidas_suelo: paracaídas de una caja que se abre y la caja que golpea el suelo.
- construir_pala y construir_martillo: cavar y clavar al levantar una fortificación.
- sacos_terreros_colocar: colocar sacos terreros.
- ametralladora_desplegar: apoyar la ametralladora en el bípode.
- ametralladora_recalentada: siseo de cañón recalentado.

### Progresión e interfaz

- medalla_concedida: fanfarria corta de condecoración.
- ascenso_rango: fanfarria de ascenso.
- record_superado: señal alegre de nuevo récord.
- escena_inicio y escena_fin: entrada y salida de una escena narrada.
- campaña_capitulo: sonido de nuevo capítulo de campaña.

### Frases de voz de los soldados enemigos (por voz de bando)

- guardia_quien_anda: «¿Quién anda ahí?»
- guardia_habra_sido_viento: «Habrá sido el viento.»
- guardia_voy_a_mirar: «Voy a echar un vistazo.»
- guardia_alarma: «¡Alarma! ¡Intrusos!»
- guardia_cuerpo_encontrado: «¡Aquí hay un hombre caído!»
- guardia_busqueda_fin: «No hay nadie. Volved a los puestos.»
- guardia_papeles: «Documentación, por favor.»
- guardia_sospecha_disfraz: «Tú no eres de esta unidad…»
- guardia_relevo: «Relevo de la guardia.» (sirve para saber cuándo cambia la patrulla)

### Frases de voz de la escuadra y la radio (por voz de bando)

- orden_suprimir: «¡Fuego de supresión sobre esa posición!»
- orden_flanquear_izquierda y orden_flanquear_derecha: «¡Flanquead por la izquierda!» o «por la derecha».
- orden_silencio: «Silencio. Nadie dispara sin mi orden.»
- orden_cubrirse: «¡A cubierto!»
- orden_reagrupar: «¡Reagrupaos conmigo!»
- orden_alto_fuego: «¡Alto el fuego!»
- respuesta_flanqueando: «Flanqueando.»
- respuesta_suprimiendo: «¡Les mantengo la cabeza agachada!»
- respuesta_imposible: «No podemos llegar ahí.»
- grito_suprimido: «¡Me tienen clavado!»
- grito_sin_municion: «¡Sin munición!»
- grito_carga_puesta: «¡Carga puesta! ¡Atrás!»
- grito_ametralladora: «¡Ametralladora!»
- grito_flanco: «¡Por el flanco!»
- radio_pido_suministro: «Pido suministro en mi posición.»
- radio_suministro_lanzado: «Suministros en camino.»

### Frases del mando

- mando_alarma_zona: «El enemigo ha dado la alarma. Refuerzos en camino.»
- mando_sigilo_roto: «Os han descubierto. Cambio de plan.»
- mando_objetivo_secreto: «Objetivo secundario cumplido.»
- mando_carga_detonada: «Objetivo destruido. Buen trabajo.»
- mando_prisioneros_liberados: «Prisioneros a salvo.»
- mando_cambio_clima: «Se acerca una tormenta.»
- mando_anochece: «Cae la noche. Atentos.»
- mando_medalla: «Ha sido condecorado.»
- mando_ascenso: «Enhorabuena: ha ascendido.»

### Voces de campaña

Cada personaje de las campañas necesita su propia carpeta de voz con las líneas de sus escenas y unas frases de combate (avisos, heridas, ánimo). Ejemplos de claves para «Marea de Acero»: arce_intro_1, vidal_radio_inicio, molina_chiste_puente, duret_papeles, halder_altavoz_rendicion. Si falta alguna grabación, el lector la dice, como ya ocurre con las voces actuales.

## Resumen: las diez prioridades

1. Sistema de sigilo con ruido, visibilidad, cobertura, alarma, patrullas y armas silenciadas (A1).
2. Cuchillo y derribos silenciosos (A2).
3. Misiones de infiltración y sabotaje con cargas, cortes, documentos, rescates, escoltas y disfraz (A3).
4. Campaña narrativa con personajes y escenas como radioteatro (A4).
5. Personalizar la partida: reaparición, límites de clase, vehículos, tamaño de equipos, hora y clima (A5).
6. Opciones de dificultad y accesibilidad: velocidad del juego, giro hacia el atacante, verbosidad por categoría, dificultad por aspecto y campos de práctica (A6).
7. Noche y clima que cambian vista y oído, con su ambiente sonoro (A7).
8. Repetir y repasar las señales sonoras (A8).
9. Órdenes de escuadra ampliadas y escuadra que avisa (A9).
10. Supresión y moral (M1).
