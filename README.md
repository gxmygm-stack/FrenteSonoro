# Frente Sonoro

**Español** · [English](README_en.md) · [简体中文](README_zh.md)

**Audiojuego bélico en 3D de armas combinadas, pensado para jugarse entero sin ver la pantalla.**

Infantería, blindados, aviones, helicópteros y barcos comparten el mismo campo de batalla en la Segunda Guerra Mundial y en la guerra de Vietnam. Todo se juega de oído: sonido binaural, voz por el lector de pantalla, línea braille y ayudas de orientación en cada mecánica.

- **Versión:** 1.4.11
- **Plataforma:** Windows 10 y 11 de 64 bits, portable (no se instala)
- **Idiomas:** español, inglés y chino simplificado (interfaz y documentación principal; las voces grabadas siguen en español e inglés)
- **Autor:** Héctor J. Benítez Corredera
- **Licencia:** uso no comercial nombrando al proyecto (código PolyForm Noncommercial 1.0.0; contenidos CC BY-NC-SA 4.0)
- **Descarga:** [página de versiones](https://github.com/hxebolax/FrenteSonoro/releases/latest)

Frente Sonoro es un juego original inspirado en la amplitud de las grandes batallas de armas combinadas. No usa mapas, sonidos, logotipos, personajes ni código de ningún juego comercial.

## Índice

**Para jugadores**

- [Novedades de la 1.4.11](#novedades-de-la-1411)
- [Novedades de la 1.4.10](#novedades-de-la-1410)
- [Novedades de la 1.4.9](#novedades-de-la-149)
- [Empezar en cinco minutos](#empezar-en-cinco-minutos)
- [Requisitos](#requisitos)
- [Lo que vas a encontrar](#lo-que-vas-a-encontrar)
  - [Accesibilidad de serie](#accesibilidad-de-serie)
  - [Sonido](#sonido)
  - [Física realista](#física-realista)
  - [Orientación sin vista](#orientación-sin-vista)
  - [Combate, heridas y pelotón](#combate-heridas-y-pelotón)
  - [Ejércitos, armas y vehículos](#ejércitos-armas-y-vehículos)
  - [Formas de jugar](#formas-de-jugar)
  - [Mando, logística y frente](#mando-logística-y-frente)
  - [Aprender a jugar](#aprender-a-jugar)
  - [Multijugador y comunidad](#multijugador-y-comunidad)
  - [Personalización](#personalización)
  - [Crear contenido y mods](#crear-contenido-y-mods)
- [Seguimiento de cabeza (OpenTrack)](#seguimiento-de-cabeza-opentrack)
- [Teclas principales](#teclas-principales)
- [Actualizaciones](#actualizaciones)
- [Ayuda y documentación para jugadores](#ayuda-y-documentación-para-jugadores)

**Para programadores**

- [Puesta en marcha](#puesta-en-marcha)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Arquitectura en resumen](#arquitectura-en-resumen)
- [Pruebas y verificación](#pruebas-y-verificación)
- [Herramientas de contenido](#herramientas-de-contenido)
- [Datos protegidos y editor](#datos-protegidos-y-editor)
- [Traducir](#traducir)
- [Compilar y publicar una versión](#compilar-y-publicar-una-versión)
- [Contribuir](#contribuir)
- [Documentación técnica](#documentación-técnica)

**Además:** [Créditos](#créditos) · [Apoyar el proyecto](#apoyar-el-proyecto) · [Licencia](#licencia) · [Colaboradores](#colaboradores)

---

# Para jugadores

## Novedades de la 1.4.11

Vietnam con los estadounidenses, más Polonia, submarinos y prisioneros de guerra. Casi todo, pedido en el foro y en GitHub ([notas completas](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.11), [novedades para jugadores](data/docs/novedades.html), [registro de cambios](CHANGELOG.md)):

- **Vietnam con los estadounidenses:** dos campañas nuevas de los marines y de 1970-1972, once batallas históricas, cuatro operaciones y el ejército del Cuerpo de Marines en Vietnam.
- **Más Polonia:** cinco batallas (Wysoka, Montbard, Lagarde, Narvik y la Muralla de Pomerania), tres misiones de campaña y el ejército polaco de 1940. Ya son 89 batallas históricas y 30 operaciones.
- **Misiones de soldado raso:** en algunas misiones manda un compañero con nombre, que te da las órdenes por radio y te espera.
- **Submarinos:** del U-Boot al Gato, con torpedos a cota periscópica; los destructores, con sonar y cargas de profundidad.
- **Prisioneros de guerra** y **observador para el mortero**; el equipo de los caídos se oye; reparación realista y el enemigo que busca a los mandos, como opciones.
- **Vehículos:** la moto BMW R75 con sidecar y las antiaéreas MG 42 y M45.
- **Aviones:** las intercepciones despegan, control de tierra y el aterrizaje automático casi rehecho: 72 de 80 aterrizajes de prueba y ningún choque.
- **Arreglos:** la Browning ya no dice «eh», tutoriales 3, 10 y 12, la baliza hasta el vehículo y el aviso de bordes.
- **Actualizaciones más pequeñas:** a partir de la próxima versión se bajará solo lo que haya cambiado.

## Novedades de la 1.4.10

Tu escuadra obedece de verdad en los vehículos y la actualización deja el juego completo y limpio, vengas de la versión que vengas. Casi todo, pedido en el foro ([notas completas](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.10), [novedades para jugadores](data/docs/novedades.html), [registro de cambios](CHANGELOG.md)):

- **«Subid a mi vehículo», arreglado:** tus soldados suben a tu vehículo aunque haya otro más cerca, y con ellos a bordo nadie se baja ni se pone al volante por su cuenta (se acabó el soldado que subía y bajaba sin parar).
- **«Conduce tú»:** orden nueva para que un soldado de tu escuadra conduzca o pilote tu vehículo y te lleve adonde digas, mientras tú disparas.
- **Culatazo** con el arma larga (<kbd>Alt</kbd> + <kbd>F</kbd>): tumba y aturde de frente, deja fuera de combate por la espalda.
- **Pistas que se inutilizan:** bombardea la pista enemiga y sus aviones no despegan hasta que la reparen.
- **Conducir sin ver:** el sensor avisa de los vehículos atravesados, y <kbd>Alt</kbd> + <kbd>Q</kbd> dice por dónde vas y hacia dónde está libre.
- **La actualización, completa y limpia:** al abrir la versión nueva, el juego comprueba todos sus archivos, descarga solo lo que falte, borra lo que sobre de versiones viejas y se reinicia. Tus datos no se tocan.

## Novedades de la 1.4.9

La guerra en China completa, hasta 1945, y muchos arreglos, casi todo pedido en el foro y en GitHub ([notas completas](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.9), [novedades para jugadores](data/docs/novedades.html), [registro de cambios](CHANGELOG.md)):

- **Menús que ya no se cuelgan:** en algunos ordenadores, Campañas y Batallas históricas tardaban en cada tecla y, con una flecha mantenida, el menú se movía solo y el juego se colgaba. Ahora responden al momento en todos.
- **La actualización automática, completa:** ahora trae también las campañas, las operaciones, los mods, la música y las voces nuevas, que antes se saltaba, y borra las grabaciones que una versión retira (el «eh» que sonaba en vez del disparo de la ametralladora). Si vienes de la 1.4.8 y falta algo, el menú principal ofrece «Completar la actualización».
- **La guerra en China, completa:** «Ocho años» llega a 1945 con dos capítulos nuevos (Hengyang y los montes Xuefeng), y hay seis batallas históricas nuevas: Wanjialing, el paso de Kunlun, Changde, Hengyang, Songshan y Hunan occidental.
- **La caja de suministros del comandante** se queda en tierra toda la partida y se marca con la baliza para ir a ella.
- **El tutorial del destructor:** el barco empieza mirando a mar abierto y la media vuelta se hace sin pararse, oyendo cuántos grados llevas.
- **Más fiel a la historia:** en Eben-Emael y en Creta, los paracaidistas alemanes ya no tienen el FG 42 ni el Panzerfaust, que llegaron en 1943.
- **Idiomas:** el chino, repasado por gxmygm-stack, y la bienvenida de la primera vez ya sale en tu idioma.

## Empezar en cinco minutos

1. Descarga `FrenteSonoro-x.y.z.zip` de la [página de versiones](https://github.com/hxebolax/FrenteSonoro/releases/latest).
2. Descomprímelo donde quieras. Sale la carpeta `FrenteSonoro`.
3. Ponte auriculares y ejecuta `FrenteSonoro.exe`.
4. La primera vez se abre un asistente de ocho pasos: perfil de jugador, voz, sonido, controles y ayudas. En cada opción, **F1 explica para qué sirve**. Se puede volver a abrir desde Opciones.
5. Recomendado: Aprender y ayuda, «Laboratorio de sonido 3D»; después Jugar, «Entrenamiento y tutoriales».

No hay instalación: tus opciones, perfiles y partidas se guardan en la carpeta `data` del juego. Para llevarte el juego a otro equipo, copia la carpeta entera.

## Requisitos

- Windows 10 u 11 de 64 bits. No hace falta Python: el juego compilado lo lleva dentro. Funciona también en equipos antiguos: si el procesador no tiene las instrucciones modernas, el juego usa una biblioteca de cálculo preparada para él.
- Auriculares. Con altavoces se juega, pero se pierde parte de la información espacial.
- Un lector de pantalla (NVDA, JAWS, Narrador...) o, si no hay, la voz de Windows (SAPI 5).
- Opcional: mando de Xbox, PlayStation, Nintendo o compatible, línea braille y micrófono para el chat de voz.
- Para alojar partidas por Internet: abrir un puerto TCP en el router del equipo que hace de servidor.

## Lo que vas a encontrar

### Accesibilidad de serie

- Todo se maneja con el teclado o con un mando. Todas las teclas y todos los botones se pueden cambiar. Con mando, los tutoriales dicen los botones de tu mando en vez de las teclas.
- Arranca en el idioma de Windows: español, inglés, chino simplificado o cualquier traducción que se añada en data\idiomas. Lo que falte en un idioma se dice en inglés.
- El juego habla por tu lector de pantalla y su línea braille. Los mensajes tienen prioridades: lo urgente interrumpe, los avisos viejos caducan, Control calla la voz y hay historial para repasar lo dicho.
- Verbosidad breve, normal o detallada por canal (radio, objetivos, combate y orientación), con ejemplo al cambiarla.
- Ayuda F1 en todas las opciones de todos los menús. Si te quedas quieto en un menú, el juego puede repetirte la opción.
- Doce perfiles de jugador que ajustan muchas opciones de una vez: primera vez, ciego con experiencia, baja visión, audición reducida, una mano, temblor y otros. Hay complementos como mano izquierda, mando adaptativo o línea braille.
- Opciones para baja visión (letra grande, contraste, subtítulos, indicador de sonidos, mapa de alto contraste, sin destellos), audición reducida (mono, equilibrio, ecualización por oído, rango dinámico) y movilidad (alternar en vez de mantener, avance automático, antirrebote, retardo de aceptación, modificadores pegajosos, esquemas para una mano).

### Sonido

- Sonido 3D binaural con OpenAL Soft: con auriculares distingues delante y detrás, arriba y abajo. Hay respaldo estéreo y mono.
- El sonido binaural funciona con cualquier auricular: si Windows solo deja sacar 7.1 (auriculares de juego USB, SteelSeries Sonar...), el juego calcula el sonido 3D por su cuenta y lo entrega en estéreo.
- Volumen medido como el de un juego de acción (unos -18 LUFS en combate), con volumen general hasta el 400 % y alcance del sonido ajustable.
- Realces de dirección ajustables: lo de detrás suena más apagado y lo de arriba algo más agudo, para no confundir delante con detrás ni arriba con abajo.
- Ocho perfiles HRTF (tipos de cabeza) para elegir el que mejor encaje con tus oídos: el de serie, tres calculados por el proyecto y cuatro medidos de la base SADIE II de la Universidad de York.
- Pack de grabaciones reales CC0 de serie, con el autor y el origen de cada archivo acreditados. El catálogo de serie tiene 382 sonidos (46 nuevos en la 1.4.8) y no falta ninguno. Cada grabación de un arma es un solo disparo: en automático, el juego los encadena a la cadencia real del arma.
- Cada arma suena siempre igual, para que la reconozcas por el oído, con una variación de tono casi imperceptible. Quien prefiera variedad puede activar «Tomas distintas en cada disparo».
- Física del sonido: el sonido viaja a 343 m/s (la bala que pasa se oye antes que el disparo lejano), oclusión, propagación por puertas, brechas y esquinas, reverberación por paisaje, y disparos y explosiones lejanos.
- Mezcla con prioridades: lo crítico (granadas, balas que pasan, daño) aparta lo demás. Hay limitador de picos y un tope de voces para que nunca sea un caos.
- Supresión que se siente: bajo fuego intenso el sonido se apaga, se oyen la respiración y el latido. Se puede ajustar o quitar.
- Sonido 3D realista (1.4.8), cada parte con su casilla en Opciones, Sonido y música, «Realismo del sonido 3D»: efecto Doppler, agudos que se pierden con la distancia, eco de cada sitio, cabina y blindaje, oclusión según el material, ambientes en su sitio del mundo, fauna que se calla con los disparos, explosiones por capas, cadencia exacta de las armas y tres perfiles de mezcla. La bala que pasa da su chasquido justo por donde pasa.
- Ecos de las paredes cercanas, como la ecolocalización: tus pasos, tus disparos y el bastón vuelven desde las paredes. Modo escucha (tecla 7, mantenida, quieto y agachado o tumbado) para oír los pasos cercanos.
- Eco grabado en lugares reales (convolución): una iglesia, un búnker, un túnel, un bosque y una cabina metálica, con respuestas al impulso de OpenAIR (Universidad de York) y Freesound.
- Seguimiento de cabeza con OpenTrack (salida «UDP over network», 127.0.0.1, puerto 4242): con una webcam o un móvil, giras la cabeza y el sonido gira con ella. El [paquete «OpenTrack para Frente Sonoro»](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip) lo trae todo ya configurado, con instrucciones en español, inglés y chino.
- Música orquestal propia para cada situación y cada época, también en los mods: 83 piezas generadas con Google Flow Music a partir de los prompts del proyecto, y más de 570 frases de voz grabadas en cada idioma: radio, órdenes, gritos de combate, cuartel general y narración de campañas.

### Física realista

Desde la 1.4.8 el juego tiene su propia física, la misma en el juego sin conexión y en el servidor. Las balas vuelan con su velocidad real, caen, frenan con el aire y se las lleva el viento; atraviesan setos y madera, pero no la piedra. Los carros tienen blindaje por caras, con rebotes según el ángulo y averías de orugas, ruedas, motor y torreta. Las granadas rebotan según el suelo, la onda expansiva tumba y empuja, y las bombas abren cráteres que sirven de cobertura. El viento mueve paracaídas, humo, balas, obuses y aviones, y los vehículos tienen masa, sienten la pendiente y el barro y derrapan sin volcar nunca. La ayuda de puntería y los bots corrigen la caída y el adelanto.

### Orientación sin vista

- «Dónde estoy» (L) con la bandera y el frente más cercanos, y descripción de la zona (Mayúsculas + L).
- Brújula, giro al siguiente punto cardinal y giros de 45 y 180 grados.
- Escáner de paredes, agua, desniveles, puertas y escaleras; escáner direccional que se apunta sin girarse; y bastón con un timbre por tipo de obstáculo.
- Radar general, solo de enemigos o solo de vehículos, banderas y objetivos.
- Baliza de ruta que rodea obstáculos, explorador del mapa con cuadrícula y aviso cuando intentas avanzar y no te mueves.
- Avisos de «te han visto» y «te apuntan», «¡cuerpo a tierra!» si va a caer artillería cerca, y sonido al perder el blanco fijado.
- Ayudas de vuelo (variómetro, horizonte, aviso de suelo y de pérdida, asistente de altura y rumbo, aterrizaje automático), sensor de proximidad para conducir y sonda para navegar.
- La ayuda de puntería es graduable y nunca revela a un enemigo que tu equipo no ve de verdad. Si quieres, el tabulador solo elige los enemigos a tiro de tu arma.

### Combate, heridas y pelotón

- Siete clases: asalto, reconocimiento, médico, ingeniero, antitanque, apoyo y comando. El arma principal se elige al aparecer. El ingeniero lleva seis armas, entre ellas minas antitanque y antipersona (en la Segunda Guerra Mundial, la de su ejército: la S 35 alemana, la M2 estadounidense o la POMZ-2 soviética).
- Heridas: hemorragia, vendaje, herido grave que pide sanitario, arrastre a cubierto y médicos que te levantan.
- Narración de cada muerte: quién te abatió, con qué, a qué distancia y desde dónde (Control + M la repite).
- Pelotón: órdenes a tu escuadra, formación en cuña y control de otro soldado del pelotón cuando caes.
- Sigilo y francotiradores: la noche y el tiempo cambian lo que se ve y se oye; guardias, alarma, cuchillo silencioso y caza de tiradores por el oído.
- Inteligencia enemiga configurable: visión, oído, memoria, coberturas, supresión, moral, retirada y doctrina propia de cada ejército, con reglas justas para quien juega de oído. Hay cinco dificultades, una de ellas personalizada.

### Ejércitos, armas y vehículos

- Veintiún ejércitos reales:
  - Segunda Guerra Mundial: Estados Unidos, Cuerpo de Marines, Reino Unido y Commonwealth, Unión Soviética, Alemania (y la de 1939-1940), Japón (y el de 1937-1938), Italia, Polonia en sus tres ejércitos (el de 1939, las Fuerzas Armadas en Occidente y el 1.er Ejército del Este) y China en dos: la de 1937-1945 y la Fuerza X de Birmania.
  - Guerra de Vietnam: Estados Unidos, Vietnam del Sur, Australia y Nueva Zelanda, Vietnam del Norte, Viet Cong y la Unión Francesa de 1954.
- 256 armas y 197 vehículos, cada uno con su sonido: del M1 Garand, el Kar98k o el PPSh-41 al M16 y el AK-47; del Sherman, el Tiger y el T-34 al Spitfire, el Stuka, el Huey, el Cobra y el Phantom.
- Jeeps, transportes blindados, tanques, cazas, bombarderos, lanchas de desembarco, destructores, portaaviones, helicópteros de transporte y de ataque, reactores con napalm, patrulleras fluviales y emplazamientos fijos.
- Los túneles del Viet Cong, las trampas y los helicópteros que aterrizan en cualquier claro hacen de Vietnam una guerra distinta.

### Formas de jugar

- **Campañas:** veintiuna campañas narradas, con personajes, medallas y progreso. Dieciocho son de los dos bandos de la Segunda Guerra Mundial y de Vietnam, con 151 misiones (cinco de ellas, de los soldados polacos: de Westerplatte y el escuadrón 303 a Monte Cassino, Falaise y Berlín; y «Ocho años», de los soldados chinos, de Shanghái a Birmania y a las montañas de Hunan en 1945; y dos más de Estados Unidos en Vietnam: los marines de 1965 a 1969 y los últimos años, de 1970 a 1972), y tres son historias originales.
- **Batallas históricas:** 89 batallas en lugares reales, de la Playa de Omaha, Westerplatte, el almacén Sihang de Shanghái, Hengyang, Stalingrado o Iwo Jima a Ia Drang, Khe Sanh o Dien Bien Phu. Eliges bando y juegas.
- **Operaciones:** treinta operaciones que encadenan batallas históricas, con continuidad entre una y otra y refuerzos.
- **Conquista y combate por equipos**, en seis mapas de serie y en los 73 históricos.
- **Partida rápida a medida:** mapa de hasta 4.000 metros, ejército de cada bando, hasta 64 soldados por equipo, hora, tiempo y vehículos.
- **Misiones sueltas** con objetivos encadenados (capturar, defender, sabotear, rescatar, infiltrarse, cazar francotiradores...) y las que crees tú.
- **Cooperativo contra bots** en red: oleadas, misiones, campañas y operaciones.

### Mando, logística y frente

- Comandante por radio con cinco habilidades: artillería, humo, reconocimiento, suministros y refuerzos. Puede hacerlo una persona o un bot.
- Puntos de reunión de escuadra, camiones de suministro, puestos avanzados y obras de ingeniero en puntos fijos.
- Destrucción predecible de paredes y parapetos, clima que cambia con parte meteorológico, bengalas y detector de minas.

### Aprender a jugar

- Doce tutoriales guiados y en orden: moverse y orientarse; combate a pie; tus armas y las granadas; clases, equipo y escuadra; vehículos de tierra; armas fijas; aviación; bombardear desde el avión; helicópteros; desembarco y barcos; el destructor; y tu primera conquista. Mayúsculas + K repite la instrucción y Mayúsculas + O da una pista.
- Laboratorio de sonido 3D y biblioteca para escuchar cada sonido del juego.
- Campo de tiro y retos de oído con medallas: de dónde viene el disparo, qué arma es, a qué distancia y qué vehículo se acerca.
- Glosario militar, Arsenal con las armas y vehículos de cada ejército, dificultad adaptativa opcional y ayudas que se retiran solas a medida que aprendes.

### Multijugador y comunidad

- Servidor autoritativo, dedicado (`FrenteSonoroServidor.exe`) o dentro del juego, con bots que dejan sitio a las personas y reconexión con el mismo soldado.
- Chat de voz posicional (oyes a quien está cerca, desde donde está) y radio de escuadra, con el códec Opus. Chat de texto leído con una voz distinta por canal.
- Navegador de servidores en la red local y listado público opcional.
- Reglas por servidor, votación de mapa y administración. La regla «Todos a ciegas» iguala a quien ve y a quien no.
- Clasificaciones, clanes, rangos por ejército, repeticiones y modo espectador, guerra persistente y eventos, con marca para servidores de principiantes.

### Personalización

Frente Sonoro está pensado para públicos muy distintos, así que casi todo se ajusta en Opciones:

- volúmenes por tipo de sonido, mezcla, HRTF, ecualización y volumen de cada oído;
- cuánto habla el juego y cómo dice las direcciones: reloj, lados, grados o puntos cardinales;
- distancias en metros o en pasos;
- ayudas de puntería, de navegación, de vuelo y de conducción;
- pausa automática, protección contra caídas, recogida automática y disparo automático;
- teclas, mando (con vibración direccional), repetición de teclas y esquemas para una mano;
- pantalla y subtítulos para baja visión;
- dificultad y comportamiento del enemigo.

### Crear contenido y mods

- **Generadores accesibles** de mapas (ocho paisajes: nieve, ruinas, selva, volcán, bocage, estepa, montaña y trópico) y de misiones. Los mapas se oyen descritos, se recorren con el explorador y se guardan.
- **Editor de contenidos** (`FrenteSonoroEditor.exe`), accesible con lector de pantalla, para armas, clases, vehículos, mapas, misiones, sonidos, voces, idiomas y mods.
- **Mods:** se activan desde el menú Mods. Vienen diez de ejemplo:
  - Guerra de Corea;
  - La Gran Guerra;
  - Guerra de Invierno;
  - Resistencia y partisanos;
  - Paracaidistas;
  - Filipinas;
  - Comandos;
  - La última trinchera (supervivencia por oleadas);
  - El Archipiélago de Ceniza (una guerra inventada);
  - Sonido de época (solo audio).

  Cada mod trae sus sonidos reales, sus voces, sus operaciones y su comandante de época.
- **Packs** de sonidos, música y voces: se sustituye cualquier sonido o grabación copiando archivos con el mismo nombre.

## Seguimiento de cabeza (OpenTrack)

Con el seguimiento de cabeza, al girar la cabeza de verdad el sonido del juego gira con ella: si un disparo suena delante y giras la cabeza a la derecha, pasa a sonar a tu izquierda. Es lo que mejor resuelve la confusión entre delante y detrás con auriculares. Solo gira el oído: el arma, la puntería y el rumbo del soldado no se mueven. Sigue el giro a los lados (hasta 180 grados), el cabeceo (hasta 90) y la inclinación (hasta 90). Si OpenTrack se para, el juego no espera: el oído vuelve solo al centro.

### Qué necesitas

- Frente Sonoro 1.4.8 o posterior, con auriculares y el sonido envolvente HRTF (el de fábrica).
- El paquete **OpenTrack para Frente Sonoro**, que se descarga de nuestro servidor: **[OpenTrack-para-FrenteSonoro.zip](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip)** (unos 69 MB). Trae OpenTrack 2026.1.0, programa libre ([github.com/opentrack/opentrack](https://github.com/opentrack/opentrack)), ya configurado para el juego, con lanzadores, la app de Android e instrucciones en español, inglés y chino.
- Algo que siga tu cabeza, una de estas opciones:
  - una webcam corriente (la del portátil o una USB), sin ponerte nada;
  - un móvil Android sujeto a los auriculares, con la app gratuita FreePIE IMU, incluida en el paquete;
  - un iPhone con una app que mande el giro a OpenTrack (por ejemplo, Smart Head Track for OpenTrack o Head Tracker).

### Qué trae configurado el paquete

- Rastreador de webcam «neuralnet tracker» (reconoce la cara, sin marcas ni luces) y filtro Accela contra los temblores.
- Salida «UDP over network» a 127.0.0.1, puerto 4242: justo lo que escucha el juego.
- Centrado al empezar y tecla **Pausa** para volver a centrar en cualquier momento.
- Arranque automático: con OpenTrack abierto, empieza a seguir la cabeza al abrir `FrenteSonoro.exe` y se para al cerrarlo.
- Perfiles para el móvil en puertos que no chocan con el juego: Android en el 5555 e iPhone en el 5550.
- Modo portable: guarda su configuración en su propia carpeta. Se han quitado los módulos que no hacen falta (Wii, Kinect, Tobii, Eyeware, Hydra, Rift).

### Cómo se pone en marcha

1. Descarga [el paquete](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip) y descomprímelo en una carpeta tuya, por ejemplo Documentos o el Escritorio (no en «Archivos de programa»).
2. En el juego, entra en Opciones, Sonido y música, «Seguimiento de cabeza (OpenTrack)», marca la casilla y deja el puerto en 4242. Se aplica al momento.
3. Abre `1 Abrir OpenTrack con la webcam.bat`. La primera vez, si Windows avisa, elige «Más información» y «Ejecutar de todas formas», y permite la red en redes privadas.
4. Mira al frente y abre el juego: OpenTrack empieza solo. También puedes pulsar Espacio en su ventana, donde el foco empieza en el botón Start.
5. Comprueba la línea «Estado» de esas opciones: debe decir «recibiendo» con los grados de tu cabeza.

Con un móvil Android: instala `FreePIE_IMU_Android9.apk`, pon en la app la IP del ordenador y el puerto 5555 y abre `1b Abrir OpenTrack con el movil Android.bat`. Con una app de iPhone: IP del ordenador y puerto 5550, y abre `1c Abrir OpenTrack con una app de iPhone.bat`.

### Opciones del juego

| Opción | Para qué sirve | De fábrica |
|---|---|---|
| Seguimiento de cabeza (OpenTrack) | Lo activa o lo quita | Desactivado |
| Puerto de OpenTrack | 4242, 4243, 4244, 5005 o 6000; tiene que coincidir con OpenTrack | 4242 |
| Invertir el giro de la cabeza | Si al girar a la derecha los sonidos se van también a la derecha | Desactivado |
| Estado | Informa de si llegan datos y con qué grados, o del error | — |

### Si algo no va

- «Estado: esperando datos»: OpenTrack no está en marcha; pulsa Start o abre el juego con OpenTrack abierto.
- «No se puede escuchar en el puerto 4242»: otro programa usa ese puerto; ciérralo o cambia el puerto en el juego y en OpenTrack.
- «Delante» no está donde miras: mira al frente y pulsa Pausa.
- El sonido tiembla: más luz en la cara (la webcam no funciona a oscuras).
- Con el móvil no llega nada: misma wifi, IP y puerto correctos, y el Firewall de Windows dejando entrar a `opentrack.exe` en redes privadas.

Más detalle en el [manual](data/docs/manual.html#opentrack).

## Teclas principales

Estas son las de fábrica; todas se cambian en Opciones, Teclas. La lista completa está en [data/docs/teclas.html](data/docs/teclas.html), y dentro de la partida F1 dice las teclas del momento.

| Para | Teclas |
|---|---|
| Moverse | W, S, A y D; Mayúsculas izquierda corre |
| Girar y apuntar | Flechas; Coma y Punto giran 45 grados; Guion da media vuelta |
| Postura | X agacharse, Z cuerpo a tierra, J saltar |
| Disparar y recargar | Espacio, R; 1 a 6 cambian de arma; G granada; Mayúsculas + F cuchillo |
| Vehículos | E o Intro subir y bajar; X cambiar de asiento; I estado del vehículo |
| Dónde estoy | L; Mayúsculas + L describe la zona |
| Brújula y giro cardinal | C; Control + C |
| Escáner, escáner direccional y bastón | Q; Control + Q; Alt + Q |
| Modo escucha (quieto y agachado o tumbado) | 7, mantenida |
| Radar general, de enemigos y de objetos | N; Control + N; Alt + N |
| Baliza de ruta y explorador del mapa | B; F3 |
| Vida, banderas, marcador y objetivo | H, O, M, K |
| Vendarte y última muerte | Control + F; Control + M |
| Radio, órdenes y cambiar de soldado | Y; U; Mayúsculas + U |
| Comandante, parte y punto de reunión | Control + R; Control + H; Control + P |
| Chat de voz cercano y radio de escuadra | Alt + V; Alt + R (mantener o pulsar dos veces) |
| Chat de texto | F9 a todos, F10 al equipo, Mayúsculas + F9 a la escuadra |
| Menú de red y comunidad | Alt + M |
| Ayuda | F1 teclas del momento; Mayúsculas + F1 todas las acciones |
| Repetir instrucción y pista | Mayúsculas + K; Mayúsculas + O |
| Voz | Control calla; F2 repite; Re Pág y Av Pág recorren el historial |
| Pausa | Escape |

Con mando, la palanca izquierda mueve, la derecha gira y apunta, el gatillo derecho dispara y el izquierdo corre. Los botones cambian de acción según el contexto y se pueden reasignar en Opciones, Mando.

## Actualizaciones

Al abrirse, el juego busca una versión nueva. Antes de instalarla comprueba tres cosas: la firma digital del autor (Ed25519), el tamaño del paquete y su huella SHA-256. Después:

- hace una copia de seguridad;
- instala sin tocar tus datos;
- vuelve atrás si la versión nueva no arranca.

Mientras descarga, cualquier tecla dice cómo va («42 por ciento: 180 de 430 megas») y Escape la cancela; la próxima vez sigue donde se quedó.

Nunca instala una versión más antigua ni una sin firmar. En Opciones, Actualizaciones, se elige dónde buscar (el servidor del juego, GitHub o los dos) o se desactiva la búsqueda.

## Ayuda y documentación para jugadores

Todo esto se abre también desde el juego, en Aprender y ayuda:

- [Manual](data/docs/manual.html)
- [Lista de teclas](data/docs/teclas.html)
- [Novedades de cada versión](data/docs/novedades.html)
- [Packs de sonidos, música y voces](data/docs/packs.html)
- [Generadores de mapas y misiones](data/docs/generadores.html)
- [Mods](data/docs/mods.html)
- [Editor de contenidos](data/docs/editor.html)

¿Un fallo o una idea? Abre una incidencia en <https://github.com/hxebolax/FrenteSonoro/issues>. Si algo falla, el motivo queda en `data\logs\sesion.log`: adjúntalo a la incidencia.

---

# Para programadores

## Puesta en marcha

Hace falta **Python 3.15 de 64 bits** (CPython normal, no la variante sin GIL) instalado con el lanzador `py`.

```
git clone https://github.com/hxebolax/FrenteSonoro.git
cd FrenteSonoro
entorno.bat
jugar.bat
```

| Archivo | Qué hace |
|---|---|
| `entorno.bat` | Crea `.venv` con `py -3.15` e instala `requirements-dev.txt` |
| `jugar.bat` | Abre el juego desde el código (`main.py`) |
| `servidor.bat` | Servidor dedicado desde el código (`servidor_main.py`), con las mismas opciones que el ejecutable |
| `editor.bat` | Editor de contenidos (`editor.py`) |
| `probar.bat` | Pasa las pruebas (`pytest pruebas`) |
| `compilar.bat` | Pruebas, compilación con cx_Freeze, protección de datos, autoprueba, ZIP y `version.json` firmado |
| `publicar.bat` | Publica la versión compilada en el servidor del juego |

Dependencias (versiones fijadas en `requirements.txt`): pygame-ce, numpy, soundfile, accessible-output2, pywin32, cryptography y wxPython; para desarrollar, también pytest y cx_Freeze. OpenAL Soft va como DLL en `terceros/openal_soft`. Con la variable `FRENTE_SIN_PAUSA`, los `.bat` no se paran al final.

## Estructura del proyecto

```
main.py                 arranque del juego
servidor_main.py        servidor dedicado
editor.py               editor de contenidos (wxPython)
juego/
  nucleo/               rutas, opciones, registro, traducción, cifrado de datos
  mundo/                mapa 3D, generador de mapas, navegación, catálogo de mapas
  simulacion/           simulación autoritativa: soldados, armas, vehículos, modos,
                        heridas, frente, comandante, logística, clima, operaciones
  ia/                   bots, táctica y doctrina de cada ejército
  red/                  protocolo, servidor, cliente, instantáneas, chat de voz
  comunidad/            clasificaciones, clanes, repeticiones, guerra persistente, eventos
  audio/                motor OpenAL/HRTF, mezcla, propagación, banco de sonidos, música, voces
  interfaz/             pantallas, partida, orientación, teclado, mando, voz, tutoriales
  servicios/            actualizador firmado
editor/                 modelo, esquemas y ventanas del editor
data/                   datos del juego (armas, clases, vehículos, ejércitos, IA, perfiles),
                        mapas, misiones, campañas, operaciones, mods, sonidos, música,
                        voces, HRTF, idiomas y documentación de usuario
herramientas/           compilación, firma, publicación, traducción, generadores de contenido,
                        robots de prueba y la cadena de grabaciones reales (sonidos_cc0)
pruebas/                pruebas con pytest
docs/                   documentación técnica
terceros/               OpenAL Soft y su licencia
```

## Arquitectura en resumen

- **Simulación autoritativa con paso fijo.** Hay una sola simulación (`juego/simulacion/simulacion.py`) para la partida local y para el servidor. En local, el cliente la ejecuta en proceso; en red, el servidor la ejecuta y manda a cada jugador una instantánea filtrada: solo lo que ese jugador puede saber (`juego/red/instantanea.py`). Así nadie oye lo que no debe.
- **Interfaz como pila de pantallas** (`juego/interfaz/app.py`). Cada pantalla recibe las teclas, habla por `voz.py` y suena por el banco de sonidos. Una tecla que abre o cierra una pantalla no vuelve a contar hasta que se suelta.
- **Audio.** `motor.py` maneja las fuentes OpenAL con HRTF. `mezcla.py` reparte el sonido en buses con prioridad, ducking, tope de voces y limitador. `propagacion.py` calcula oclusión y caminos por puertas. `sonidos.py` busca cada clave en este orden: pack elegido, pack de los mods, sonidos de los mods, respaldo y sonido de serie.
- **Datos antes que código.** Armas, vehículos, ejércitos, IA, reglas, progresión, mezcla y casi todo lo ajustable vive en `data/datos/*.json`. Los mods se fusionan encima con una mezcla profunda (`juego/simulacion/datos.py`).
- **Accesibilidad como requisito.** Toda opción tiene ayuda F1 (lo comprueba una prueba). Todo texto pasa por `tr()` y tiene traducción. Toda acción del teclado existe también en el mando.

Más detalle en [docs/arquitectura.md](docs/arquitectura.md), y las decisiones razonadas en [docs/decisiones.md](docs/decisiones.md).

## Pruebas y verificación

Todas las herramientas funcionan sin ventana ni sonido. Se ejecutan desde la carpeta del proyecto con `.venv\Scripts\python.exe`.

| Herramienta | Qué comprueba |
|---|---|
| `pytest pruebas` | Casi 600 pruebas: núcleo, mundo, simulación, IA, red, audio, interfaz, mods, sonidos y aprendizaje |
| `herramientas\jugar_automatico.py --todo` | Juega acelerado todas las campañas, misiones, mapas y batallas (con `FRENTE_TODOS_LOS_MODS=1`, también los mods) y anota excepciones y errores |
| `herramientas\recorrer_pantallas.py [--idioma en]` | Un robot entra en todas las pantallas y cambia todas las opciones |
| `herramientas\resolver_tutoriales.py` | Un robot completa los doce tutoriales con sus condiciones reales |
| `herramientas\probar_generadores.py` | Genera 30 mapas y 15 misiones y comprueba que se pueden jugar |
| `herramientas\probar_red.py [--voz --exe ...]` | Servidor dedicado con cuatro clientes, reconexión, mensajes basura y chat de voz |
| `herramientas\vigilar_voz.py` | Juega tutoriales, campañas, misiones, batallas y mods probando la baliza y avisa si el lector repite frases sin parar |
| `herramientas\medir_volumen.py [--escena] [--comparar]` | Sonoridad real (LUFS, ITU-R BS.1770) de una partida o de una escena fija, calculada con OpenAL sin sonar |
| `herramientas\verificar_docs.py` | Enlaces, anclas y teclas de la documentación |
| `herramientas\i18n.py comprobar --idioma en` | Textos sin traducir y huecos mal puestos |
| `herramientas\generar_sonidos.py --comprobar` | Que no falte ningún sonido del catálogo |

La compilación vuelve a pasar las pruebas y además arranca el juego compilado en modo de autoprueba, para comprobar el tiempo de arranque, la firma, el motor de audio y que no falte ningún sonido.

## Herramientas de contenido

- `herramientas\datos_segunda_guerra.py` y `datos_vietnam.py`: ejércitos, armas, vehículos y claves de sonido.
- `herramientas\datos_polonia.py`: los tres ejércitos polacos y la Alemania de 1939-1940. Solo añade lo suyo; si se vuelve a ejecutar `datos_segunda_guerra.py`, hay que ejecutarlo después.
- `herramientas\datos_china.py`: los dos ejércitos chinos y el Japón de 1937-1938, con las mismas reglas que `datos_polonia.py`.
- `herramientas\datos_usmc_vietnam.py`: el Cuerpo de Marines en Vietnam (con el M14 antes de abril de 1967), sus vehículos y la XM177 con cargador de 30 desde 1970.
- `herramientas\datos_apellidos.py`: los apellidos de los soldados de cada ejército, también los de los mods. Tras `datos_segunda_guerra.py`, se ejecutan `datos_polonia.py`, `datos_china.py`, `datos_usmc_vietnam.py` y esta.
- `herramientas\datos_fisica.py`: los datos de la física realista (velocidad de salida, coeficiente balístico y penetración de las armas; masa y blindaje por caras de los vehículos). Se puede pasar las veces que haga falta; hay que pasarla de nuevo después de cualquier `datos_*.py` de ejércitos. Con `--comprobar` solo dice si falta algo.
- `herramientas\crear_mapas_historicos.py`: los mapas de las 89 batallas históricas.
- `herramientas\crear_campanas.py [id] [--mod carpeta]`: campañas a partir de los guiones de `herramientas\historia` (ver [docs/guia_guion_campanas.md](docs/guia_guion_campanas.md)).
- `herramientas\crear_perfiles.py`: los perfiles de jugador.
- `herramientas\generar_voces.py --motor <modelo> --idioma es,en [--solo claves] [--narrador] [--mod carpeta]`: voces grabadas y narración.
- `herramientas\generar_musica.py`, `generar_sonidos.py`, `coser_bucle.py`: música, sonidos sintéticos y bucles.
- `herramientas\crear_hrtf.py` y `convertir_sofa.py`: perfiles HRTF propios y conversión de bases SOFA.
- `herramientas\sonidos_realismo.py`: las claves de los sonidos de realismo en el catálogo (balas, rebotes, casquillos, cascotes, fauna, lluvia...), cada una con un sonido de respaldo. Solo añade lo suyo.
- `herramientas\sonidos_cc0\`: cadena de las grabaciones reales. Busca en Freesound solo CC0 y comprueba la licencia. Después recorta y normaliza según recetas, escribe los créditos y verifica. El último paso, `una_toma_por_arma.py`, deja en cada arma solo las tomas de una misma grabación. Ver su `LEEME_PROYECTO.txt`.
- `herramientas\generar_teclas.py`: regenera `data\docs\teclas.html` desde el registro de teclas.

## Datos protegidos y editor

En el código, los datos son `.json` legibles. Al compilar, todos los `.json` de `data` se convierten en `.fsd`: comprimidos, cifrados y firmados, para que nadie los estropee por accidente y se detecte un archivo dañado. Si queda algún `.json`, la compilación falla. El juego lee las dos formas.

El editor de contenidos abre, valida y guarda unos y otros. Trae plantillas, deshacer y rehacer, búsqueda, prueba de mapas y misiones, y gestión de packs.

## Traducir

Los textos están en español en el código, dentro de `tr()`, y se traducen con catálogos en `data/idiomas/<código>/textos.json`. Lo que falta en un idioma sale en inglés (y, si tampoco está en inglés, en español), así que una traducción a medias no rompe nada.

- `herramientas\i18n.py extraer --idioma xx` añade los textos nuevos al catálogo.
- `herramientas\i18n.py comprobar --idioma xx` revisa lo que falta.

Las voces se generan por idioma. Guía completa: [docs/traducir.md](docs/traducir.md).

## Compilar y publicar una versión

1. Sube `VERSION` en `juego/__init__.py` y anota los cambios en `CHANGELOG.md`, `data/docs/novedades.html` y `herramientas/novedades.txt`.
2. Ejecuta `compilar.bat`. Salen `dist\FrenteSonoro` (portable), `dist\FrenteSonoro-x.y.z.zip` y `dist\version.json`, firmado si existe la clave privada `herramientas\claves\firma_ed25519.key`.
3. Ejecuta `publicar.bat`. Comprueba versión, firma y SHA-256, y copia el ZIP y el manifiesto al servidor del juego, que es la fuente de actualizaciones de fábrica.
4. Crea la versión en GitHub con la etiqueta `vx.y.z` y adjunta **los dos archivos**, `FrenteSonoro-x.y.z.zip` y `version.json`. El actualizador descarga el ZIP desde la misma dirección que el manifiesto.

La clave privada vive solo en `herramientas\claves` y nunca se sube al repositorio. La pública está en `CLAVES_PUBLICAS_ED25519` de `juego/servicios/actualizador.py`. Si el repositorio cambia de nombre, basta con cambiar `REPOSITORIO_GITHUB` en `juego/__init__.py`.

### Procesadores antiguos: las dos numpy

La numpy oficial (2.4 en adelante) exige un procesador con las instrucciones de x86-64-v2 (SSE4.2, SSSE3, POPCNT y demás). En uno anterior, cargarla hace que Windows cierre el programa con el código 0xC000001D. Para Python 3.15 no hay ruedas de numpy anteriores a esa exigencia, así que el juego compilado lleva dos:

- `lib\numpy`: la oficial de PyPI, para los procesadores actuales.
- `lib_antiguo\numpy`: la misma versión, compilada sin exigencias con `-Dcpu-baseline=none` y sin BLAS. Sigue usando las instrucciones modernas cuando el procesador las tiene, porque las elige al arrancar.

`juego/nucleo/procesador.py` pregunta a Windows qué instrucciones hay (`IsProcessorFeaturePresent`) antes de importar numpy y pone delante la carpeta que toca. Si la elegida no carga, prueba la otra; si no carga ninguna, el juego lo dice en voz alta y se cierra con normalidad. La variable de entorno `FRENTESONORO_NUMPY=antigua` (u `oficial`) fuerza una, para probar.

La rueda para procesadores antiguos está en `terceros/numpy_antiguo`, lista para usar: `compilar.bat` la coloca en la compilación con `herramientas/poner_numpy_antiguo.py` y arranca el juego compilado también con ella. Solo hay que rehacerla si cambia la versión de numpy o la de Python, con `herramientas\compilar_numpy_antiguo.bat`, que necesita Visual Studio con las herramientas de C++. Es el mismo sistema que usa Puerto Bravo.

## Contribuir

Lee [CONTRIBUTING.md](CONTRIBUTING.md). Las colaboraciones con código se agradecen de verdad; las peticiones hechas con IA que no traen código se cierran (lo explica CONTRIBUTING). Hay tres normas básicas:

- todo lo nuevo debe poder usarse sin ver la pantalla, con ayuda F1 y traducido;
- las pruebas deben pasar;
- todo lo que se añada debe tener una licencia compatible con el uso no comercial del proyecto.

## Documentación técnica

- [Arquitectura](docs/arquitectura.md) · [Registro de decisiones](docs/decisiones.md) · [Matriz de requisitos](docs/requisitos.md) · [Continuidad: estado y siguientes tareas](docs/continuidad.md)
- [Red y protocolo](docs/red.md) · [Red y comunidad](docs/red_y_comunidad.md)
- [Formato de mapas y misiones](docs/mapas_y_misiones.md) · [Guion de campañas](docs/guia_guion_campanas.md)
- [Packs, música y voces](docs/packs.md) · [Cómo se hace un mod](docs/mods.md) · [Traducir](docs/traducir.md)
- [Guía de pruebas con jugadores](docs/guia_pruebas_con_jugadores.md)
- [CHANGELOG.md](CHANGELOG.md) · [LICENCIAS.md](LICENCIAS.md)

---

## Créditos

- Diseño, programación y dirección: Héctor J. Benítez Corredera.
- Grabaciones reales: Freesound, con licencia CC0 o de dominio público. El autor y el origen de cada archivo están en los `CREDITOS.md` de cada pack.
- Sonidos sintéticos de respaldo: modelado físico con el Generador de Sonidos Extendidos, del mismo autor (MIT).
- Música de serie: generada con Google Flow Music (modelos Lyria) a partir de los prompts del proyecto (`adjuntos/musica/PROMPTS_MUSICA.md`) y preparada con `herramientas/importar_musica.py`. Las versiones anteriores, compuestas por procedimiento, se pueden recrear con `herramientas/generar_musica.py`.
- Voces: modelo Phonon 40m multilingual de Gradium (CC BY-NC 4.0, uso no comercial).
- Traducción al chino simplificado: gxmygm-stack (comunidad). Ayuda con la traducción al inglés: sandon (foro de audiogames.net). Ideas e historia de los soldados polacos: MichalBrajer123. La idea del ejército chino: piano777wzy.
- HRTF medidos: base SADIE II, Universidad de York (Apache 2.0).
- Eco grabado en lugares reales (respuestas al impulso): cuatro de OpenAIR, Audiolab de la Universidad de York (CC BY 4.0, www.openairlib.net), y una de Freesound (CC0). Autores y cambios en `data/sonidos/ir/CREDITOS.md`.
- Audio 3D: OpenAL Soft. Ventana y entrada: pygame-ce y SDL. Editor: wxPython.

La lista completa de componentes y licencias está en [LICENCIAS.md](LICENCIAS.md).

Contacto: Mastodon <https://comunidad.nvda.es/@HXeBoLaX> · Incidencias <https://github.com/hxebolax/FrenteSonoro/issues>

## Apoyar el proyecto

Si te gusta Frente Sonoro y quieres apoyar su desarrollo, puedes invitarme a un café: <https://www.paypal.com/paypalme/hjbcdonaciones>.

## Licencia

Copyright © 2026 Héctor J. Benítez Corredera y quienes contribuyen a Frente Sonoro.

Puedes usar, copiar, modificar y repartir Frente Sonoro y sus versiones modificadas solo sin fines comerciales, y siempre nombrando al proyecto Frente Sonoro y a sus autores. No se permite venderlo ni usarlo con fines comerciales.

- Código: PolyForm Noncommercial 1.0.0 ([LICENSE](LICENSE)).
- Contenidos propios (datos, mapas, campañas, textos, documentación, música y sonidos generados): Creative Commons Reconocimiento-NoComercial-CompartirIgual 4.0 ([LICENCIA_CONTENIDOS.txt](LICENCIA_CONTENIDOS.txt)).
- Hasta la versión 1.3.1, el código se publicó con la licencia GPL-3.0.

Se distribuye sin ninguna garantía. Los componentes de terceros, los sonidos, la música y las voces tienen sus propias licencias, recogidas en [LICENCIAS.md](LICENCIAS.md).

## Colaboradores

Frente Sonoro crece gracias a quienes lo juegan, lo prueban y aportan. Gracias de corazón a quienes han colaborado en GitHub:

| Colaborador | Aportación |
|---|---|
| [gxmygm-stack](https://github.com/gxmygm-stack) | La traducción completa al chino simplificado: la interfaz, las 22 campañas, los 10 mods y los 7 manuales, y sus correcciones posteriores (peticiones de cambio 2, 3, 6, 7, 8 y 9). |
| [MichalBrajer123](https://github.com/MichalBrajer123) | La propuesta de los soldados polacos y de una campaña polaca, con su historia (incidencia 4), y de las batallas polacas de la 1.4.11; las misiones de soldado raso (incidencia 18) y que el equipo de los caídos se oiga (incidencia 19). Prepara las voces en polaco. |
| [piano777wzy](https://github.com/piano777wzy) | La propuesta del ejército chino y de una física realista, que dieron lugar a los dos en la 1.4.8 (incidencia 5). |
| [jcandler1991](https://github.com/jcandler1991) | Pidió el juego en inglés (incidencia 1), el origen de la traducción completa. |
| [ebram212131](https://github.com/ebram212131) | Avisó de los fallos del piloto automático, de los tutoriales, de los nombres de las teclas y de la actualización que se bajaba entera (incidencia 17), y pidió los parches de versión a versión. |

Y en los foros: sandon, de audiogames.net, que completó el catálogo en inglés; Def-Leppard, por sus ideas y avisos; tyrion-lannister, por los submarinos, los prisioneros, la reparación realista y tantos avisos; miguelo, jere25 y los demás que prueban cada versión; y todas las personas de los foros en español y en inglés que cuentan lo que falla y lo que echan de menos.

¿Quieres colaborar? Lee [CONTRIBUTING.md](CONTRIBUTING.md).
