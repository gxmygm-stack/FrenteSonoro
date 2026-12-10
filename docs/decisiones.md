# Registro de decisiones

Cada decisión importante del proyecto, con su motivo y sus consecuencias. Las más recientes van al final. Si una decisión cambia, no se borra: se añade otra que la sustituye.

## D1. Python 3.15 como lenguaje de todo el proyecto

- Decisión: la lógica del juego, el servidor, el editor y las herramientas están en CPython 3.15 de 64 bits, la variante normal con GIL.
- Motivo: requisito fijo del encargo.
- Consecuencias: solo se pueden usar bibliotecas con ruedas cp315 o Python puro. El entorno se crea con `py -3.15` (`entorno.bat`) y `pyproject.toml` declara `requires-python = "==3.15.*"`.

## D2. Sin Panda3D: mundo y física propios

- Decisión: no usar Panda3D ni Bullet. El mundo 3D (alturas, edificios, obstáculos, plataformas, agua) y la física de juego se escriben en Python con numpy.
- Motivo: el diagnóstico del paquete de investigación (`adjuntos/diagnostico_python315.json`) mostró que Panda3D 1.10.16, la última publicación en PyPI, no tiene ruedas cp315 ni abi3 para Windows; tampoco Synthizer ni pyenet. Compilar Panda3D desde fuentes para 3.15 era un riesgo grande sin garantía de mantenimiento.
- Consecuencias: no hay renderizado 3D ni visualizador de depuración. La física es de juego, no de simulador: coherente, determinista con semilla y aprendible de oído. Las colisiones son rayos y volúmenes sencillos. Si algún día hay un motor 3D con ruedas cp315, la simulación está desacoplada y se podría cambiar el mundo sin tocar la interfaz.

## D3. pygame-ce para ventana, teclado y bucle

- Decisión: una sola ventana de pygame-ce con el foco del teclado; bucle a 60 fotogramas.
- Motivo: tenía ruedas cp315 (2.5.8) y da entrada de teclado predecible, temporizadores y un mezclador de respaldo.
- Consecuencias: la ventana muestra el último mensaje en letra grande para quien ve poco; no hay más gráficos.

## D4. OpenAL Soft con ctypes para el audio 3D

- Decisión: usar la DLL de OpenAL Soft (`terceros/openal_soft/soft_oal.dll`) cargada con ctypes, con todas las firmas declaradas, HRTF activado y fuentes relativas al oyente.
- Motivo: HRTF binaural de calidad sin dependencias con ruedas incompatibles; la mezcla se hace en nativo y Python solo manda posiciones y volúmenes una vez por fotograma.
- Consecuencias: hay un motor estéreo de respaldo con pygame (paneo de potencia constante y atenuación detrás) y un motor nulo para pruebas y servidor. La atenuación por distancia y la oclusión las calcula el juego, no OpenAL, para que haya un único sitio que decida el volumen. La licencia LGPL de OpenAL Soft se cumple distribuyendo la DLL sin modificar y su licencia.

## D5. Simulación autoritativa compartida entre juego local y servidor

- Decisión: el mismo código de simulación corre dentro del juego sin conexión y en el servidor; el cliente solo manda intenciones y recibe instantáneas y eventos.
- Motivo: evitar dos versiones de la verdad y diseñar la autoridad de red desde el principio, como pedía el encargo.
- Consecuencias: el juego local también filtra lo que el jugador puede saber (`instantanea.py`), así que no hay ventajas ocultas sin conexión. Probar la simulación prueba también el servidor.

## D6. Protocolo de red: líneas JSON sobre TCP

- Decisión: mensajes JSON de una línea sobre TCP, con versión de protocolo, tamaño máximo y validación de cada campo. Nunca pickle.
- Motivo: sencillo, legible, seguro frente a deserialización de código y suficiente para la cantidad de datos de un audiojuego. TCP resuelve pérdida y reordenación.
- Consecuencias: con mucha latencia o pérdida, TCP puede retrasar instantáneas; no hay predicción ni interpolación de entidades remotas. Está documentado en [red.md](red.md) y en la matriz de requisitos como pendiente de probar con red simulada.

## D7. Menús propios hablados en el juego; wxPython solo para el editor

- Decisión: los menús del juego son pantallas habladas propias dentro de la ventana de pygame. wxPython se usa solo en el editor, que es un programa aparte.
- Motivo: no mezclar dos bucles de eventos en el mismo proceso ni perder el foco del teclado durante la partida; los menús propios suenan y hablan igual que el resto del juego.
- Consecuencias: el juego no depende de wx para arrancar. El editor tiene sus propias reglas de accesibilidad (etiquetas, letras de acceso, Control + H).

## D8. Voz por lector de pantalla con accessible_output2

- Decisión: hablar por el lector activo (y braille) con accessible_output2, y por SAPI 5 si no hay lector o si el jugador lo pide.
- Motivo: los jugadores ciegos usan su lector con su voz y su velocidad; SAPI es la alternativa universal en Windows.
- Consecuencias: un solo camino de voz con prioridades, interrupción, caducidad e historial (`voz.py`). Las voces grabadas son un complemento: si falta una, se dice con el lector.

## D9. Mapas como fichas cortas con semilla

- Decisión: un mapa es una ficha JSON corta (bioma, tamaño, semilla, relieve, banderas, pueblos, vegetación, aviación, armada, blindados) y el generador construye el mapa completo de forma determinista. La ficha puede fijar a mano banderas, bases, nombres y vehículos.
- Motivo: mapas originales variados sin herramientas visuales, fáciles de compartir y de validar, y el servidor solo tiene que mandar la ficha al cliente.
- Consecuencias: cambiar el generador cambia todos los mapas; por eso existe `VERSION_GENERADOR`, que entra en la semilla. Los mapas de serie y los del jugador usan el mismo formato.

## D10. Datos protegidos en el juego compilado (.fsd)

- Decisión: al compilar, todos los archivos de datos de `data` pasan de `.json` a `.fsd` («Frente Sonoro, datos»): comprimidos, cifrados y firmados con HMAC. La extensión propia deja claro que no son JSON editables. También las opciones del jugador (`data/config/opciones.fsd`) y lo que crea con los generadores. `cifrado.ruta()` y `leer_json()` aceptan las dos formas; `escribir_json()` escribe `.fsd` en el juego compilado y `.json` en el código fuente. `compilar.py` falla si queda algún `.json` en `data`. El editor abre y guarda ambas.
- Motivo: evitar ediciones casuales que rompan el juego y detectar archivos estropeados o manipulados, sin impedir los mods (un JSON legible sigue funcionando).
- Consecuencias: la clave va dentro del programa: impide la edición casual, no a quien desensamble el ejecutable. Está dicho así en el propio módulo.

## D11. Actualizaciones firmadas con Ed25519 desde GitHub

- Decisión: el manifiesto `version.json` se publica junto al ZIP en cada versión de GitHub y va firmado con Ed25519. El juego verifica firma, tamaño y SHA-256, no acepta versiones anteriores, hace copia de seguridad y vuelve atrás si la nueva no arranca. Un `.bat` hace la sustitución porque el ejecutable compilado no puede sustituirse a sí mismo.
- Motivo: actualizaciones automáticas seguras aunque alguien comprometiera el alojamiento.
- Consecuencias: la clave privada vive solo en `herramientas/claves` y nunca se sube. La dirección sale de `REPOSITORIO_GITHUB` en `juego/__init__.py`, y el jugador puede poner otra en Opciones.

## D12. Señales de orientación sintetizadas y fijas

- Decisión: las veinte señales de orientación (baliza, radar, proximidad, puntería, vuelo, sonda, granada, peligro, norte) las sintetiza el juego con semilla fija y no las cambian los packs.
- Motivo: el jugador las aprende una vez; si cambiaran con cada pack o versión, perdería esa costumbre.
- Consecuencias: los packs solo cambian efectos, vehículos, ambientes e interfaz.

## D13. Ayuda de puntería basada en percepción real

- Decisión: la ayuda de puntería solo usa enemigos que el equipo ha detectado (línea de visión, marcas, disparos recientes), delante del jugador y a menos de 450 metros.
- Motivo: el encargo pedía no revelar información oculta. Una ayuda omnisciente sería injusta en red y rompería el juego.
- Consecuencias: el nivel 3 (seguir al blanco al disparar) está limitado a 12 grados y a una velocidad de giro moderada, y no funciona en aviones.

## D14. Sonidos, música y voces propios o con licencia clara

- Decisión: efectos generados por modelado físico con el Generador de Sonidos Extendidos (MIT), música procedural con una herramienta propia y voces con el modelo Phonon de Gradium (CC BY-NC 4.0).
- Motivo: no usar nada de Battlefield ni recursos de procedencia dudosa, y que todo se pueda regenerar con las herramientas del proyecto.
- Consecuencias: las voces impiden un uso comercial mientras no se sustituyan. Está dicho en LICENCIAS.md y en `data/voces/CREDITOS.md`.

## D15. Documentación accesible

- Decisión: documentación de usuario en HTML sencillo con encabezados, listas y sin tablas, en `data/docs`, abierta desde el juego. La lista de teclas se genera a partir del registro de acciones (`teclado.py`). Documentación de desarrollo en Markdown en `docs`.
- Motivo: se navega por encabezados con cualquier lector de pantalla, y la lista de teclas no puede quedarse desfasada.
- Consecuencias: al cambiar una tecla de fábrica hay que regenerar `data/docs/teclas.html` y revisar el manual.

## D16. Mando con la API de mandos de SDL

- Decisión: soporte de mandos con `pygame._sdl2.controller` (la API GameController de SDL), que da la misma disposición de botones para Xbox, PlayStation, Nintendo y compatibles. Los botones lanzan las mismas acciones que el teclado, con una asignación por contexto y una segunda capa manteniendo Vista o Share; en los menús, el mando genera pulsaciones de teclado sintéticas.
- Motivo: muchos jugadores ciegos prefieren el mando para la partida, y reutilizar el registro de acciones evita dos sistemas de control distintos.
- Consecuencias: teclado y mando funcionan a la vez; los nombres de los botones se dicen a la manera de cada fabricante o por posición. Probado con un mando simulado; falta probarlo con mandos reales.

## D17. Comprobaciones con robots además de las pruebas

- Decisión: herramientas que juegan partidas y misiones enteras aceleradas, recorren todas las pantallas en cada idioma, completan los tutoriales, generan muchos mapas y misiones y prueban la red con varios clientes (`herramientas/jugar_automatico.py`, `recorrer_pantallas.py`, `resolver_tutoriales.py`, `probar_generadores.py`, `probar_red.py`).
- Motivo: las pruebas unitarias no demuestran que una misión se pueda terminar o que ningún menú falle; estas herramientas lo hacen sin ventana ni sonido.
- Consecuencias: tardan más que `probar.bat` y no van en la integración continua. No sustituyen a las sesiones con jugadores ciegos.

## D18. Dos fuentes de actualización, la del autor primero

- Decisión: de fábrica, el juego busca versiones en el servidor web del autor (`https://xebolax.synology.me/FrenteSonoro/version.json`); GitHub queda como alternativa, o las dos a la vez (gana la más nueva). `publicar.bat` copia el ZIP y el manifiesto firmados a la carpeta de ese servidor.
- Motivo: publicar sin depender de una sola plataforma, y que una caída de una de las dos no deje sin actualizaciones.
- Consecuencias: la seguridad no cambia: el manifiesto va firmado con Ed25519 y el juego solo instala lo que verifica con su clave pública, venga de donde venga. `publicar_destino.txt` contiene una ruta local del autor.

## D19. Campañas generadas a partir de un guion

- Decisión: las campañas se escriben como guion (`herramientas/historia/campanas.json`: textos en español e inglés, y por misión mapa, plantilla, semilla y dificultad) y `herramientas/crear_campanas.py` genera las misiones con el generador de misiones.
- Motivo: la historia se puede reescribir y traducir sin tocar los objetivos, y los objetivos salen siempre iguales gracias a la semilla.
- Consecuencias: si cambian el generador de mapas o el de misiones, hay que volver a crear las campañas y revisar que la historia sigue cuadrando con los objetivos.

## D20. Paridad completa del mando

- Decisión: toda acción del teclado se puede hacer con el mando: con un botón, con la segunda capa (Vista y botón) o desde la lista de todas las acciones (Vista y L3; Mayúsculas + F1 en el teclado). Las entradas de texto y el explorador del mapa también se manejan con el mando.
- Motivo: quien juega con mando no debería tener que soltarlo para nada.
- Consecuencias: al añadir una acción nueva aparece sola en la lista de todas las acciones; si es frecuente, conviene darle un botón en `POR_DEFECTO`.

## D21. Ejércitos históricos sobre familias genéricas («base»)

- Decisión: cada arma y cada vehículo histórico (`m1_garand`, `tiger_i`, `uh1_huey`...) parte de uno genérico (`fusil`, `tanque_pesado`, `helicoptero`...) con el campo `base` y cambia solo lo que lo distingue. `data/datos/naciones.json` traduce, para cada ejército, el genérico al suyo: `armas` es una lista (la primera es la de serie y las demás se eligen al aparecer) y `vehiculos` da el modelo nacional. Una lista vacía o un `null` quieren decir que ese ejército no tiene esa arma o ese vehículo, y no se pone. Las clases y los mapas siguen hablando solo de genéricos.
- Motivo: las clases, los mapas, los bots, el sonido de respaldo y las reglas solo tienen que conocer una docena de familias; los ejércitos se añaden con datos, también desde un mod, sin tocar el código.
- Consecuencias: `datos.generico`, `variantes_arma`, `arma_nacional`, `vehiculo_nacional` y `principales` hacen la traducción. Los históricos se escriben con `herramientas/datos_segunda_guerra.py` y `datos_vietnam.py` (en ese orden). Las cifras son de juego: respetan el orden y las proporciones reales, no los valores exactos.

## D22. Paisaje separado del bioma

- Decisión: la ficha de mapa tiene dos campos. `bioma` (campo, desierto, costa, islas o puerto) decide la forma del terreno y del agua. `paisaje` (nieve, ruinas, selva, volcán, bocage, estepa, montaña, trópico o vacío) decide el relieve añadido, la vegetación, los suelos, los nombres de zonas, el ambiente sonoro y la reverberación EFX (`motor.ENTORNOS`).
- Motivo: combinar sin multiplicar casos: Iwo Jima es costa con volcán, Stalingrado es puerto en ruinas, Bastogne es campo con nieve. Los mapas antiguos (paisaje vacío) salen exactamente igual que antes.
- Consecuencias: los suelos nuevos (nieve, barro, escombros, arena volcánica) necesitan sus sonidos de pasos. La reverberación solo se oye con el motor OpenAL cuando EFX está disponible.

## D23. Mods por capas

- Decisión: un mod es una carpeta en `data/mods/<id>` con `mod.json`. Sus datos se mezclan encima de los de serie por identificador (un id nuevo añade, uno existente cambia solo los campos escritos; en `naciones.json` también se mezclan las tablas `armas` y `vehiculos`). Mapas, misiones y campañas se suman a las listas. Sonidos: para cada clave se busca primero en el pack elegido, luego en los mods activos (el último de la lista gana), luego los respaldos de la clave en el mismo orden y por último los de serie. Música: `sumar` o `sustituir` según la ficha. Qué mods están activos se guarda en `data/config/mods.json` y se aplica al volver a abrir el juego.
- Motivo: ampliar el juego sin tocar nada de serie, con el mismo formato que los datos de serie y deshacer con un solo cambio (desactivar).
- Consecuencias: un mod que cambia algo global (por ejemplo, la munición de todos) debe venir con `activo_por_defecto: false`. La lógica (vuelo, napalm, túneles) es del código y la comparten todos los mods. Guía: [mods.md](mods.md).

## D24. IA por perfil de dificultad y doctrina por ejército

- Decisión: los bots leen sus parámetros de `data/datos/ia.json` con `datos.perfil_ia(dificultad, nación)`: el nivel de dificultad (recluta, regular, veterano, élite o personalizado, que parte de otro y aplica cambios) y, encima, la doctrina de su ejército. Los números que están en los dos se suman; el resto se toma de la doctrina. Un apartado `justicia` fija reglas para quien juega por el oído: gracia al reaparecer, primer disparo de aviso que pasa silbando, número limitado de tiradores a la vez contra cada persona y nada de detectar más allá de lo audible. Las opciones de «El enemigo» multiplican reacción, puntería y agresividad, solo sin conexión.
- Motivo: un enemigo creíble (no ve por la espalda, tarda en darse cuenta, recuerda, se cubre, se retira) y distinto en cada ejército (la ametralladora como eje alemana, la carga banzai, la emboscada y la retirada del Viet Cong), sin que una persona ciega muera sin haber oído nada.
- Consecuencias: el diseño está en `adjuntos/investigacion_ia_enemiga.md` y la lógica en `juego/ia/tactica.py` y `bots.py`. Las dificultades del menú usan `niveles_juego` (fácil, normal y difícil son recluta, regular y veterano). Cambiar un número de `ia.json` no necesita tocar código.

## D25. Perfiles de jugador

- Decisión: `data/datos/perfiles.json` trae doce perfiles (primera vez, ciego con experiencia, realismo total, baja visión, audición reducida, un oído, una mano, temblor, memoria, infantil, tranquilo y personalizado) y siete complementos que se suman al perfil. Se genera con `herramientas/crear_perfiles.py` a partir de `adjuntos/investigacion_configuracion_usuarios.md` y solo conserva las claves que existen en `config.POR_DEFECTO`. Se elige en la primera ejecución y en Opciones, «Perfil de jugador». `juego/nucleo/perfiles.py` lo aplica sin tocar el idioma, el nombre, las actualizaciones, las teclas, los botones ni las estadísticas.
- Motivo: cada persona necesita muchas opciones a la vez; elegir un perfil cercano y ajustar después es más fácil que recorrer todos los menús.
- Consecuencias: las opciones propuestas que aún no existen se pierden al generar el archivo y se listan al final de la herramienta (ver `continuidad.md`). Al implementar una, hay que volver a generar `perfiles.json`.

## D26. Licencia no comercial desde la 1.4.0

- Decisión: el código pasa de GPL-3.0 a la licencia PolyForm Noncommercial 1.0.0 (archivo LICENSE) y los contenidos
  propios se publican con Creative Commons Reconocimiento-NoComercial-CompartirIgual 4.0 (LICENCIA_CONTENIDOS.txt).
- Motivo: el autor quiere que el juego se pueda usar, modificar y repartir nombrando al proyecto, pero no venderlo
  ni usarlo con fines comerciales. La GPL permite el uso comercial; además, las voces Phonon ya eran no comerciales.
- Compatibilidad comprobada: ninguna dependencia es GPL. Las LGPL (pygame-ce, libsndfile, OpenAL Soft) van como
  bibliotecas aparte que se pueden sustituir; BSD, MIT, Apache 2.0 (cryptography, HRTF de SADIE II), zlib, PSF y
  wxWindows permiten distribuirlas dentro de un programa no comercial conservando sus avisos; CC0 no pone
  condiciones. Todo lo que se añada en adelante tiene que tener una licencia compatible con esto (nada que exija uso
  comercial libre ni copyleft fuerte sobre el juego) y figurar en LICENCIAS.md.
