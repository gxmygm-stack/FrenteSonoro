# Arquitectura de Frente Sonoro

Este documento explica cómo está organizado el código, cómo viaja la información durante una partida y qué convenciones usa todo el proyecto. Está pensado para quien vaya a mantener o ampliar el juego.

## Idea general

- Una **simulación autoritativa** decide todo lo que pasa en la partida, a paso fijo de 1/30 de segundo. No sabe nada de sonido, teclado ni ventana.
- Los jugadores y los bots solo mandan **intenciones** (una `Entrada`: avanzar, girar, disparar, acciones como usar o recargar). La simulación las valida.
- La simulación produce **eventos semánticos** (disparo, impacto, captura, despegue, aviso...) y una **instantánea** de lo que cada jugador puede saber.
- El **cliente** convierte eventos e instantáneas en sonido 3D y en voz, con prioridades.
- El **mismo camino** sirve sin conexión y en red: sin conexión, la simulación corre dentro del juego (`FuenteLocal`); en red, corre en el servidor y llega por TCP (`FuenteRemota`). La pantalla de la partida no sabe cuál de las dos usa.

## Flujo de datos de una partida

1. `juego/interfaz/juego.py` (`PantallaJuego`) lee el teclado según el contexto (a pie, vehículo, avión, emplazamiento, muerto) con el registro de acciones de `teclado.py` y construye una `Entrada`.
2. La entrada va a la fuente (`juego/red/fuente.py`). La local la pasa a la simulación; la remota la manda al servidor como mensaje `entrada`.
3. `juego/simulacion/simulacion.py` ejecuta un paso: entradas, bots (`juego/ia/bots.py`), soldados, vehículos (`vehiculos_fisica.py`), armas y proyectiles (`armas_sim.py`), minas, modo de juego (`modos.py`: banderas, tickets, objetivos), reapariciones, reabastecimiento y percepción.
4. La simulación acumula eventos. `juego/red/instantanea.py` construye, para cada jugador, su instantánea (su estado completo, compañeros, enemigos detectados o que se oyen muy cerca, vehículos, banderas, objetivos) y filtra los eventos por alcance (cada tipo tiene una distancia máxima), privacidad (los eventos privados solo los recibe su destinatario) y equipo (radio, marcas y chat de equipo).
5. El cliente recibe instantánea y eventos. `juego/interfaz/audio_mundo.py` coloca los sonidos en 3D (motores, pasos, disparos, explosiones, ambientes), retrasa los disparos y explosiones a más de 60 metros según la velocidad del sonido (343 m/s), elige las versiones lejanas a gran distancia y añade los detalles de realismo (casquillos, cerrojo, rebotes, metralla, arranque de motores, pasadas de aviones, sirena antiaérea, respiración) y `PantallaJuego` decide qué se dice y con qué prioridad (`juego/interfaz/voz.py`).
6. Las ayudas (`juego/interfaz/ayudas.py`: dónde estoy, escáner, proximidad, baliza) consultan la geometría real del mapa, la misma que usa la simulación.

Como el filtrado por jugador está en `instantanea.py` y se usa igual sin conexión, el modo local no puede «hacer trampas» que el modo en red no haría: el cliente nunca conoce enemigos ocultos.

## Mapa de módulos

- `main.py`: arranque del juego (registro, App, menú principal, confirmación tras actualizar, búsqueda de actualizaciones).
- `servidor_main.py`: arranque del servidor dedicado con argumentos de línea de órdenes.
- `juego/__init__.py`: nombre, versión, autor, enlaces y `REPOSITORIO_GITHUB`. Única fuente de la versión.
- `juego/nucleo/`
  - `rutas.py`: dónde está cada carpeta; todo vive en `data`. La variable `FRENTE_DATA` cambia la carpeta de datos (pruebas).
  - `config.py`: opciones en `data/config/opciones.json` (`opciones.fsd` en el juego compilado) con valores por defecto en código, escritura atómica, copia `.bak`, recuperación de archivos corruptos y migraciones.
  - `registro.py`: registro de sesión en `data/logs`.
  - `i18n.py`: `tr()` y `es()`; catálogos en `data/idiomas`.
  - `mods.py`: los mods de `data/mods/<id>`: `listar()` (con su ficha y si están activos), `activos()`, `carpetas(*sub)` (las subcarpetas de los mods activos, que usan datos, sonidos, música, voces e idiomas), `activar()` (guarda en `data/config/mods.json`) y `leeme()`.
  - `perfiles.py`: perfiles de jugador de `data/datos/perfiles.json`: `listar()`, `complementos()` y `aplicar(cfg, id, extras)`, que pone los valores del perfil y de los complementos sin tocar idioma, nombre, actualizaciones, teclas, botones ni estadísticas (`INTOCABLES`).
  - `cifrado.py`: los archivos de datos en sus dos formas: `.json` legible y `.fsd` protegido (comprimido, cifrado y firmado con HMAC). Cada archivo se pide por su nombre `.json`; `ruta()` devuelve el `.fsd` si existe y si no el `.json`, `buscar()` lista una carpeta con las dos formas (un archivo por nombre), `borrar()` quita las dos, `leer_json()` lee cualquiera y `escribir_json()` escribe de forma atómica `.fsd` en el juego compilado y `.json` en el código fuente, quita la otra forma y devuelve la ruta escrita.
- `juego/mundo/`
  - `mapa.py`: el mapa 3D: alturas, superficies, agua, edificios con plantas, puertas y escalera, obstáculos, plataformas, zonas, rayos de visión y de choque.
  - `generador.py`: de una ficha corta a un mapa completo, determinista por semilla. `PAISAJES` (nieve, ruinas, selva, volcán, bocage, estepa, montaña y trópico) cambian relieve, vegetación, suelos, zonas y ambiente encima del bioma; con `helicopteros` pone helipuertos en las bases.
  - `catalogo.py`: lista, carga, caché, guardado y borrado de fichas de serie y de usuario.
  - `navegacion.py`: rutas por tipo de locomoción y campos de flujo para los bots.
  - `geometria.py`: rumbos, ángulos, puntos cardinales, horas del reloj, metros.
- `juego/simulacion/`
  - `simulacion.py`: la simulación autoritativa. Desde la 1.3.0: ejército de cada equipo (`nacion`), vehículos y armas nacionales, entradas de túnel como puntos de aparición (`_crear_tuneles`, `derrumbar_tuneles`), incendios de napalm (`incendios`) y cambio de soldado del pelotón (`cambiar_soldado`).
  - `entidades.py`: `Entrada`, `Soldado`, `Vehiculo`, `Proyectil`, `Mina`, `Kit`, `Objetivo`.
  - `armas_sim.py`: balas (también perdigones), proyectiles, granadas, explosiones, minas, herramientas de clase y marcado. Desde la 1.3.0: `llamarada` (lanzallamas en cono, entra en búnkeres), `_disparar_mortero` (busca solo la distancia del enemigo de delante), `_mina_antipersona` (mina direccional y trampas de estacas) y `paso_incendios`.
  - `vehiculos_fisica.py`: tierra, agua, aire y fijos; torretas; aterrizaje y choques. `_paso_helicoptero`: vuelo estacionario, colectivo con las flechas arriba y abajo, aterrizaje en cualquier sitio llano bajando despacio y autorrotación sin piloto.
  - `modos.py`: Conquista, Combate por equipos, Entrenamiento y Misión; banderas y objetivos.
  - `generador_misiones.py`: plantillas (también las de sigilo y de tirador), briefing, validación y archivos de misiones.
  - `campanas.py`: campañas con historia (`data/campanas`), textos por idioma, progreso, claves de narración y medallas (`MEDALLAS`).
  - `datos.py`: carga de `data/datos/*.json` (armas, clases, vehículos, naciones e ia) con los mods de datos encima y los nombres traducidos. `naciones()`, `nacion()`, `naciones_de_era()`, `eras()` (las de serie y las que traigan los mods), `variantes_arma()`, `arma_nacional()`, `vehiculo_nacional()`, `principales()`, `armas_de_clase()` y `perfil_ia()` (nivel de dificultad más doctrina del ejército).
- `juego/ia/bots.py`: el comandante de cada equipo y los bots (percepción, tareas por clase, vehículos y helicópteros, órdenes, moral, retirada, carga banzai, formación en cuña del pelotón).
- `juego/ia/tactica.py`: funciones de táctica sin estado: campo de visión, ritmo de detección, ruido, foco de la puntería que se afina, puntos de cobertura, bajas cercanas y la regla de cuántos pueden tirar a la vez a una persona.
- `juego/ia/doctrina.py`: la doctrina de cada ejército de `ia.json` (oleadas, fuego y movimiento, artillería con observador, infiltración, francotiradores apostados, trampas, golpe y retirada, zapadores...) y las reglas de justicia y del pelotón. Ver «Doctrina de cada ejército (1.4.0)».
- `juego/red/`
  - `protocolo.py`: líneas JSON sobre TCP, versión, límites y validación.
  - `servidor.py`: servidor autoritativo con hilos por cliente, cola de entradas y bucle a 30 pasos por segundo.
  - `fuente.py`: `FuenteLocal` y `FuenteRemota` con la misma interfaz.
  - `instantanea.py`: lo que cada jugador puede saber.
- `juego/audio/`
  - `motor.py`: `MotorOpenAL` (OpenAL Soft con HRTF mediante ctypes), `MotorEstereo` (pygame) y `MotorNulo`. `ENTORNOS` da la reverberación EFX de cada ambiente (también nieve, selva, ruinas, montaña y volcán) y `poner_entorno` la aplica.
  - `sonidos.py`: catálogo (también el de los mods), packs (también los de los mods), respaldos y sonidos opcionales, sonidos de serie y síntesis de las señales fijas.
  - `musica.py`: música por circunstancia con pygame.mixer.music, las pistas de los mods (sumar o sustituir) y la época de la partida (`era`: si existe `<circunstancia>_<era>`, suena esa).
  - `voces.py`: voces grabadas y efecto de radio.
- `juego/interfaz/`
  - `app.py`: ventana, bucle a 60 fotogramas, pila de pantallas, voz, audio, música, opciones y teclado.
  - `menus.py`: `Menu`, `Opcion`, `ajuste`, `Dialogo`, `EntradaTexto`, `confirmar`.
  - `pantallas.py`, `pantallas_partida.py`, `pantallas_generadores.py`: todas las pantallas. Desde la 1.3.0, en `pantallas.py`: `MenuPartidaRapida` (también como «Batallas históricas», con guerra y ejército de cada bando), `MenuMods`, `MenuArsenal`, `MenuPerfiles` y los submenús de Opciones Avisos, El enemigo, Controles y automatismos y Pantalla. En `pantallas_partida.py`, el menú de aparición ofrece «Tomar el control de un compañero».
  - `juego.py`: la pantalla de partida.
  - `teclado.py`: registro de acciones y teclas, reasignación y choques.
  - `mando.py`: mando de juego con la API de mandos de SDL: eventos de menú sintéticos (cruceta, A, B, Y, X, LB y RB se traducen a las teclas de los menús), botones que lanzan las acciones de `teclado.py` según el contexto (`POR_DEFECTO`, más una segunda capa con Vista), palancas y gatillos que se suman a la `Entrada` (`entrada_analogica`), nombres de botones por fabricante y vibración. Teclado y mando funcionan a la vez.
  - `voz.py`: salida por lector o SAPI con prioridades, caducidad e historial.
  - `ayudas.py`, `audio_mundo.py`, `tutoriales.py`, `partida.py`.
  - `pantallas_campana.py`: menús de las campañas agrupados por guerra (`MenuCampanas.GRUPOS`: Segunda Guerra Mundial, Vietnam, las épocas de los mods e Historias originales), narración (grabada o por voz) y personajes.
- `juego/servicios/actualizador.py`: actualización firmada.
- `editor/`: editor de contenidos en wxPython, programa aparte (`editor.py`, `FrenteSonoroEditor.exe`). `modelo.py` no depende de wx y se prueba con pytest (archivos por categoría, documento con deshacer y rehacer, plantillas, validaciones, packs, mods e idiomas); la ventana y los diálogos llaman a ese modelo; `accesibilidad/` reúne voz, ayuda contextual y revisión de teclado. El juego lo lanza desde Crear, «Abrir el editor de contenidos». Ver `data/docs/editor.html`.
- `data/datos/`: `armas.json`, `clases.json`, `vehiculos.json`, `naciones.json` (los ejércitos y su arsenal), `ia.json` (niveles de dificultad, doctrina, justicia, pelotón) y `perfiles.json` (perfiles de jugador).
- `data/mods/<id>/`: mods completos (datos, mapas, misiones, campañas, sonidos, packs, música, voces e idiomas). Ver [mods.md](mods.md).
- `herramientas/`: `compilar.py`, `firmar_version.py`, `i18n.py`, `crear_campana.py`, `crear_campanas.py`, `crear_mapas_historicos.py`, `crear_perfiles.py`, `datos_segunda_guerra.py`, `datos_vietnam.py`, `generar_sonidos.py`, `coser_bucle.py`, `generar_musica.py`, `prompts_musica_html.py`, `generar_voces.py`; de comprobación, `jugar_automatico.py`, `recorrer_pantallas.py`, `resolver_tutoriales.py`, `probar_generadores.py` y `probar_red.py`; de documentación, `generar_teclas.py` y `verificar_docs.py`.
- `setup_cx.py`: configuración de cx_Freeze (tres ejecutables).

## Convenciones de coordenadas y unidades

- **Ejes del mundo**: X hacia el este, Y hacia el norte, Z hacia arriba.
- **Unidades**: metros, segundos, metros por segundo. Los grados se usan para rumbos y ángulos.
- **Rumbo**: de brújula, en grados: 0 norte, 90 este, 180 sur, 270 oeste, creciendo en el sentido de las agujas del reloj.
- **Cabeceo**: grados sobre la horizontal (positivo hacia arriba). **Alabeo**: grados, positivo hacia la derecha.
- **Relativo al oyente**: las ayudas dicen la dirección como hora del reloj (12 delante, 3 derecha) y la distancia en metros.
- **Cuadrícula**: celdas de 100 metros; columnas con letras de oeste a este, filas con números de sur a norte.
- **Nivel del mar**: Z = 0. Las celdas del relieve miden 8 metros. Cada planta de un edificio mide 3,2 metros.
- **Audio**: el juego pasa posiciones del mundo al motor. El motor las convierte al sistema del oyente (derecha, delante, arriba) y, para OpenAL, a sus ejes (X derecha, Y arriba, −Z delante) con fuentes relativas al oyente. La atenuación por distancia y la oclusión las calcula el juego, no OpenAL, para que haya un solo sitio que decida cuánto suena cada cosa.

## Por qué una física propia y no Panda3D

El paquete de investigación original (`adjuntos/01_REPOSITORIOS_Y_COMPATIBILIDAD.txt`) proponía Panda3D con Bullet como motor 3D preferido, condicionado a que funcionara con Python 3.15. El diagnóstico (`adjuntos/diagnostico_python315.json`, ejecutado con CPython 3.15.0 de 64 bits en Windows 11) encontró que la última publicación de Panda3D en PyPI, la 1.10.16, no tiene ruedas cp315 ni abi3 para Windows, y lo mismo pasaba con Synthizer y pyenet. En cambio, pygame-ce 2.5.8 y wxPython 4.3.2 sí tenían ruedas cp315.

Como Python 3.15 era un requisito fijo, se optó por:

- pygame-ce para la ventana, el teclado y el bucle;
- OpenAL Soft (DLL precompilada `terceros/openal_soft/soft_oal.dll`, cargada con ctypes por ruta conocida y con las firmas de todas las funciones declaradas, más las de EFX si están disponibles) para el audio 3D con HRTF;
- un mundo y una física de juego propios en Python y numpy: alturas por rejilla, edificios y obstáculos como volúmenes sencillos, rayos para visión, oclusión y disparos, y modelos de movimiento por tipo de vehículo.

Esta física no pretende ser un simulador: es coherente, determinista con semilla y aprendible de oído. No hay renderizado 3D; la ventana solo muestra el último mensaje en letra grande. El detalle de la decisión está en [decisiones.md](decisiones.md).

## Bucles y hilos

- El juego tiene un único bucle de pygame a 60 fotogramas por segundo (`App.bucle`). La simulación local avanza a pasos fijos de 1/30 s dentro de ese bucle.
- La partida local se pausa con cualquier menú encima, salvo el de aparición y los que se declaran `no_pausa`.
- El editor de wxPython es un programa aparte (`FrenteSonoroEditor.exe`), así que no hay dos bucles de eventos en el mismo proceso.
- El servidor tiene un hilo que acepta conexiones, un hilo de lectura y uno de escritura por cliente, y el bucle de simulación en su propio hilo. Las entradas llegan por una cola.
- Las tareas lentas (buscar actualizaciones, descargar) van en hilos y la interfaz espera con `EsperaHilo` sin bloquearse.

## Persistencia

- Opciones, teclas, botones del mando y perfil: `data/config/opciones.json` en el código fuente y `opciones.fsd` en el juego compilado, con `_version`, escritura atómica, `.bak` y recuperación.
- Mapas y misiones del jugador: `data/mapas_usuario` y `data/misiones_usuario`.
- Datos de serie y del jugador: `.json` legibles en el código fuente; `.fsd` protegidos en el juego compilado. Todo el programa lee con `cifrado.ruta()` y `leer_json()`, que aceptan las dos formas, así que los packs y mods escritos a mano en `.json` siguen valiendo.

## Distribución

`herramientas/compilar.py` pasa las pruebas, compila con cx_Freeze (`FrenteSonoro.exe`, `FrenteSonoroServidor.exe` y, si existe `editor.py`, `FrenteSonoroEditor.exe`), copia `data` sin lo personal, convierte todos los `.json` de `data` en `.fsd` protegidos y falla si queda alguno, arranca el servidor compilado unos segundos para comprobar que funciona y crea el ZIP y `version.json` (firmado si está la clave). Incluye los runtimes de Visual C++ (`include_msvcr`) y OpenAL Soft con su licencia.

## Percepción, hora y tiempo (1.2.0)

`juego/simulacion/simulacion.py` multiplica el alcance de la vista por la hora (`VISTA_HORA`: día 1, atardecer 0,75, noche 0,4) y el tiempo (`VISTA_CLIMA`), y el del oído por `OIDO_CLIMA`. Cada soldado tiene un `ruido` (metros a los que se le oye) que depende de la postura (`RUIDO_POSTURA`) y de sus disparos (unos 30 metros con silenciador, cientos sin él). La detección de cada equipo usa vista y oído; en las misiones de sigilo, `modos.Mision._vigilar_alarma` hace saltar la alarma en cuanto el jugador queda detectado. La supresión (`Soldado.supresion`, de 0 a 1) sube con las balas que pasan cerca, empeora la dispersión y baja sola; los bots muy suprimidos se tumban.

## Actualizaciones y publicación (1.2.0)

`juego/__init__.py` define `URL_SERVIDOR` (el servidor del autor) y `URL_GITHUB`. La opción `general.fuente_actualizaciones` (`servidor`, `github`, `ambas` o `personalizada`) decide dónde se busca; con `ambas` se consultan las dos y gana la versión más nueva, y si una falla se usa la otra. Toda versión se verifica con la clave pública Ed25519 del actualizador, venga de donde venga. `herramientas/publicar.py` (`publicar.bat`) verifica el ZIP y el manifiesto compilados y los copia a la carpeta de `publicar_destino.txt`.

## Ejércitos, paisajes e IA (1.3.0)

- Ejércitos: cada equipo del mapa puede tener `nacion`. La simulación convierte las armas genéricas de las clases y los vehículos genéricos del mapa en los de ese ejército (`datos.arma_nacional`, `vehiculo_nacional`); si el ejército no tiene un vehículo, no se pone. La partida rápida cambia el ejército de cada bando con `partida.poner_naciones`, que también activa los helipuertos si algún ejército tiene helicópteros; `partida.iniciar_local` pone además la época de la música (`musica.era`).
- Túneles: los ejércitos con `tuneles` (en la nación o en el equipo del mapa) tienen entradas ocultas en su mitad del mapa, que salen en sus puntos de aparición. Una explosión enemiga encima las derrumba (evento `tunel_destruido`).
- Incendios: un arma con `napalm` deja una zona que quema cada medio segundo a quien esté dentro (no a los blindados cerrados) y a los vehículos de tierra sin blindaje.
- Paisaje: el generador lo aplica sobre el bioma; `mapa.ambiente_general` toma el paisaje y el motor de audio pone su reverberación.
- IA: cada bot lee su perfil con `datos.perfil_ia(dificultad, nación)` y las opciones `ia.*` lo multiplican sin conexión. `tactica.py` reúne la percepción (campo de visión, detección que se acumula, oído, memoria), la puntería que se afina y las coberturas; `bots.py` decide moral, retirada, carga banzai, mortero por encima de la cobertura, pilotaje de helicópteros y la formación del pelotón.
- Pelotón: `Simulacion.cambiar_soldado` intercambia el cuerpo de la persona con el de un bot de su escuadra (vida, clase, armas, sitio y vehículo), con espera, bloqueo bajo fuego y uso al caer según `ia.json`, `peloton.cambio_personaje`.

## Mezcla y audio técnico (1.4.0)

- **Bus de prioridades** (`juego/audio/mezcla.py`, datos en `data/datos/mezcla.json`): cada sonido va a un bus (`voz`, `critico`, `orientacion`, `interfaz`, `cuerpo`, `radio`, `combate`, `vehiculos`, `ambiente`) según su clave (los avisos de `criticos`, los prefijos `voz/` y `radio/`) o su categoría; `reproducir(..., bus=...)` lo fuerza. Cada fotograma, `Mezcla.fotograma` mira qué buses suenan por encima de su umbral y baja los de menos nivel (`atenua` por la intensidad de la opción `audio.mezcla_ducking`), con ataque de 60 ms y suelta de 450 ms; la música (pygame) baja con el bus de ambiente. La voz del juego (lector o SAPI) sigue bajando lo demás con `audio.atenuacion_voz`. Los buses `protegido` (voz, avisos, orientación, interfaz, cuerpo) nunca bajan.
- **Tope de voces**: `tope` sonidos por bus. El nuevo roba la plaza al de menos nivel, más bajo y más antiguo; un sonido suelto se apaga en 40 ms y un bucle se calla hasta que haya plaza. La orientación no tiene tope. Con 32 combatientes, el número de sonidos vivos baja de unos 400 a menos de 100.
- **Limitador**: dos capas. En la mezcla, si la raíz de la suma de los cuadrados de las ganancias pasa de 1,25, se bajan los buses no protegidos (ataque 20 ms, suelta 350 ms). En la salida, con OpenAL, `ALC_OUTPUT_LIMITER_SOFT` (muestra a muestra; OpenAL Soft lo trae apagado cuando mezcla en coma flotante). Opción `audio.mezcla_limitador`.
- **Supresión** (`motor.poner_supresion(nivel)`): paso bajo general y algo menos de volumen en los buses no protegidos y bucles de respiración y latido (bus `cuerpo`). El objetivo baja solo a 0,35 por segundo; la intensidad es `audio.supresion_intensidad`.
- **Ajuste por oído** (`audio.eq_izquierdo_db`, `eq_derecho_db`, `ganancia_izquierda_db`, `ganancia_derecha_db`): con OpenAL y HRTF no hay acceso a cada canal de salida, así que se reparte por sonido según su lado (filtro pasa banda EFX por fuente: `GAINLF` para realzar agudos con ganancia de compensación, `GAINHF` para suavizarlos; `AL_MAX_GAIN` sube a 4). En el motor estéreo es exacto: la ecualización va en cada canal al cargar y la ganancia en el volumen izquierdo y derecho.
- **Propagación por rutas** (`juego/audio/propagacion.py`): si la oclusión de un sonido a menos de 250 m es de 0,5 o más, `Propagador.calcular` busca con A* el camino por las puertas y brechas del edificio de quien escucha o del sonido y por las esquinas de los edificios de en medio (visión en 2D contra las cajas de los edificios). El motor pone la fuente virtual en el último punto del camino que se ve, a la distancia del camino, con oclusión 0,25 más 0,2 por cada giro de más; si suena más la pared, se queda la oclusión de siempre. Caché de 0,5 s por celdas de 2 m y como mucho 4 rutas nuevas por fotograma. No se usa la navegación de los bots porque su rejilla de 8 m no conoce las puertas. Opción `audio.propagacion`. Medido con `herramientas/medir_audio.py` (h_berlin, 16 contra 16, 60 s): 0,05 ms por ruta de media, 0,1 ms como mucho.
- **HRTF** (ALC_SOFT_HRTF): antes de cargar la DLL, `preparar_config_openal` escribe `data/config/alsoft_frente.ini` (`hrtf-paths` a `data/hrtf` y `default-hrtf = Built-In HRTF`) y lo señala con `ALSOFT_CONF` (si el jugador ya tiene uno, se respeta). `hrtfs()` los lista con `alcGetStringiSOFT`, `elegir_hrtf()` y `poner_limitador()` usan `alcResetDeviceSOFT` sin cerrar el contexto. `data/hrtf` trae tres HRTF calculados por `herramientas/crear_hrtf.py` (cabeza esférica con pabellón, Brown y Duda) y es la carpeta donde el jugador pone los suyos. Opción `audio.hrtf_nombre` (vacía: el de serie), que `motor.configurar(app)` aplica al arrancar.
- `motor.configurar(app)` lleva todas estas opciones al motor; la llama `App.aplicar_volumenes` y se apunta como oyente de la configuración para las claves de `CLAVES_MEZCLA`.

## Aprender jugando: asistente, retos, glosario, pistas, dificultad adaptativa y registro de pruebas (1.4.0)

- `juego/interfaz/pantallas_aprender.py`:
  - `Asistente` y `PasoAsistente`: el asistente de primera vez (`main.py` lo abre si `general.primera_vez`; Opciones, «Asistente de configuración inicial», lo vuelve a abrir). Pasos en `Asistente.PASOS`; cada paso es un menú que sustituye al anterior, con «Siguiente», «Atrás» (también Escape) y «Saltar». Al salir de «complementos» aplica el perfil con `perfiles.aplicar`. `aplicar_velocidad_voz` pone `general.velocidad_sapi` en la voz de Windows (con un lector de pantalla manda el lector). `AYUDA_COMPLEMENTOS` explica los complementos de `perfiles.json`, que no traen descripción.
  - `MenuCampoTiro`, `PantallaCampoTiro` y `PantallaReto`: campo de tiro y retos de oído. `MenuGlosario`: el glosario. `reactivar_ayudas`.
- `juego/simulacion/retos.py`: la lógica sin sonido (`Reto`, `CampoTiro`, puntos, medallas en `perfil.medallas_retos`) sobre `data/datos/retos.json`. `texto()` elige el texto por idioma de los datos bilingües (`{"es": ..., "en": ...}`).
- `juego/simulacion/aprendizaje.py`: glosario (`data/datos/glosario.json`), textos de las pistas, niveles de ayuda del asistente y ayudas que se retiran solas (`tras_partida`, `reactivar`), todo sobre `data/datos/aprendizaje.json`. Lo retirado se guarda en `perfil.ayudas_retiradas` con su valor anterior.
- `juego/interfaz/guia_partida.py`: `GuiaPartida`, que `PantallaJuego` crea y llama en `_accion`, `_evento` y `actualizar`. Guarda la última instrucción (paso del tutorial, objetivo de misión, orden de radio), atiende `repetir_instruccion` (Mayúsculas K) y `pista` (Mayúsculas O), da pistas solas tras `avisos.pistas_contextuales` minutos sin progreso (cumplir un objetivo, acercarse 15 metros más que nunca al objetivo, capturar, abatir, reaparecer), anuncia los cambios de la dificultad adaptativa, retira ayudas al acabar la partida y apunta los eventos del registro de pruebas.
- `juego/ia/adaptativa.py`: `AjusteDinamico`. `Comandante` lo crea si `ia.adaptativa` (llega en `ia_ajustes`) o `ia.json` `ajuste_dinamico.activo`; cada 30 segundos mira las muertes y bajas de las personas en la ventana de `ajuste_dinamico` y mueve `nivel` un `paso`, sin pasar de `margen`. `Comandante.perfil` aplica el nivel a las claves de `afecta` solo en los equipos sin personas; el cambio espera a que nadie esté recibiendo daño si `solo_en_calma`. Los avisos se dicen desde `GuiaPartida` y el nivel se guarda en `perfil.ajuste_ia`.
- `juego/nucleo/registro_pruebas.py`: registro opcional y anónimo (`general.registro_pruebas`) en `data/logs/pruebas_*.jsonl`. `Menu.tecla` le pasa cada tecla para detectar menús donde alguien se atasca. Guía de las sesiones: [guia_pruebas_con_jugadores.md](guia_pruebas_con_jugadores.md).
- Pruebas: `pruebas/test_aprendizaje_14.py`. `test_todas_las_opciones_tienen_ayuda_f1` recorre todos los menús (con el robot de `herramientas/recorrer_pantallas.py`, más el asistente y los menús de dentro de la partida) y falla si alguna opción no tiene ayuda F1 propia ni del menú.

## Mando, logística, destrucción, clima y metajuego (1.4.0)

Todo entra en la simulación por un solo objeto, `juego/simulacion/frente.py` (`Frente`), que `Simulacion` crea al arrancar y llama en cuatro sitios: al final de cada `paso`, con las acciones que no conoce (`_accion` y, muerto, `cmd_asumir`, `cmd_estado`, `parte_meteo` y `logistica`), al listar los puntos de aparición y al aparecer (`filtrar_aparicion`). Lo demás lo descubre leyendo los eventos que la propia simulación emite (explosiones, muertes, vehículos destruidos, apariciones y subidas a vehículos), así que no toca armas, entidades ni bots. Sus sistemas:

- `comandante.py` (`Mando`): recurso de puntos de mando por equipo, habilidades con coste y recarga (artillería, humo, reconocimiento, suministros y refuerzos), petición por radio con locución que se corta si el que pide recibe daño o supresión, efectos programados y el bot comandante (usa solo lo que su equipo tiene detectado). Datos: `data/datos/comandante.json`.
- `logistica.py` (`Logistica`): puntos de reunión con oleadas y alarma, camiones `camion_suministro` (en `vehiculos.json`, base `jeep`), puestos avanzados que dan aparición, reserva de la base, obras en puntos fijos (también las que construyen los bots ingenieros con una orden «defender» exacta), bengala y detector de minas. Bots logistas: `_asignar_conductores` manda a un bot libre a por el camión y lo sube; `bots.py` (`_decidir_en_vehiculo`) pregunta a `destino_camion` adónde llevarlo (puesto fijo hasta vaciarlo, o la base a cargar); `_escoltar` pone a dos bots con orden «seguidme» tras el conductor; `_reuniones_bots` hace que el bot más antiguo y a pie de cada escuadra sin persona ponga el punto de reunión a menos de 300 m de una bandera ajena y sin enemigos cerca. Datos: `data/datos/logistica.json` y `comandante.json` («reunion»).
- `destruccion.py`: lee los eventos `explosion` y resta vida a las estructuras de `mapa.destructibles`; al romperse, `Mapa.abrir_brecha` añade una puerta y una brecha (se pasa, se ve y deja pasar el sonido) o quita el obstáculo, y se borran las rutas en caché de `Navegacion`.
- `clima.py`: cambia `sim.opciones["clima"]` (así la percepción, la instantánea y el audio lo ven sin más cambios), avisa antes con `parte_meteo`, acumula barro y limita la velocidad de los vehículos de tierra. Datos: `data/datos/clima.json`; la ficha del mapa puede traer `clima: {"dinamico", "inicial", "estados"}`.
- `operaciones.py`: operaciones de `data/operaciones/*.json` (y `<mod>/operaciones`), estado, continuidad entre fases (tickets y blindados perdidos), batallones del atacante, fases `invertir` (el bando A de la operación es el B del mapa) y el `Refuerzo` audible. Funciones puras: sirven igual para un servidor.
- `metajuego.py`: aniversarios (`aniversario` en las fichas de `crear_mapas_historicos.py`) y secretos guardados en `perfil.secretos`. El campeón de la ronda y la detección de secretos están en `Frente`.

En el mapa (`mapa.py`): `obras`, `puestos`, `destructibles`, `secretos` y `humos`; `guardar_original()` deja el mapa como estaba al empezar cada partida (los mapas se guardan en caché entre partidas); `vision(..., humo=True)` tiene en cuenta el humo (el audio la llama con `humo=False`). El generador (`_Generador.frente`) pone esos puntos con su propio azar, sin cambiar el resto del mapa; la ficha puede darlos hechos (`obras`, `puestos`, `destructibles`, `secretos` con `pos`) o quitarlos (`logistica: false`, `destruccion: false`).

Eventos nuevos (todos con datos, sin frases): `cmd_jefe`, `cmd_estado`, `cmd_aviso`, `cmd_locucion`, `cmd_cortado`, `cmd_confirmado`, `cmd_listo`, `cmd_salida`, `cmd_silbido`, `cmd_humo`, `cmd_avion`, `cmd_foto`, `cmd_suministros`, `cmd_refuerzos`, `reunion_colocada`, `reunion_perdida`, `reunion_oleada`, `logistica_aviso`, `logistica_estado`, `obra_empieza`, `obra_progreso`, `obra_pausa`, `obra_sonido`, `obra_terminada`, `estructura_rota`, `camion_carga`, `suministro_descarga`, `puesto_activo`, `puesto_perdido`, `bengala_disparo`, `bengala_luz`, `bengala_contactos`, `detector`, `detector_mina`, `parte_meteo`, `clima_cambio`, `campeon`, `campeon_abatido`, `secreto` y `refuerzo_llega`. Los que son de un equipo se mandan uno por jugador humano con `para`, así que `instantanea.py` no necesita cambios. En el cliente, `juego/interfaz/frente_cliente.py` (`ClienteFrente`) los convierte en voz y sonido y aplica al mapa del cliente las brechas y las obras (en red); `pantallas_operaciones.py` tiene la radio del comandante, el menú de operaciones, el fin de cada día y el submenú de opciones.

### Los mods y los sistemas nuevos (1.4.0)

- `datos._leer` mezcla en profundidad (`_mezclar`) los archivos de `PROFUNDOS` (comandante, logistica, clima, eventos, progresion, reglas, glosario, retos, heridas) con los de los mods: diccionarios por clave y listas de elementos con `id` por id. `progreso._leer_datos`, `aprendizaje.glosario`, `reglas._todo` y `retos.datos` leen por ahí, así que los mods añaden rangos, eventos, términos, conjuntos de reglas y retos; `frente.ajustes` ya lo hacía.
- `comandante.habilidades_de(nación)`: las habilidades de serie con `por_era` (la era de la nación) y `por_nacion` encima; null quita una, `como` dice qué hace una nueva, `sonido` y `sonido_silbido` viajan en los eventos `cmd_salida`, `cmd_silbido`, `cmd_avion`, `cmd_suministros` y `cmd_refuerzos`. `Mando.habs(equipo)` usa la nación del equipo en el mapa; el bot elige con `_hid` entre las habilidades listas de cada tipo. En el cliente, `frente_cliente.habilidad`/`nombre_habilidad(hid, nación)` y `ClienteFrente.nacion()`. El arma de la artillería se pasa entera a `armas_sim.explosion` (un napalm deja fuego), igual que en `operaciones.Refuerzo`, que admite además `sonido`, `arma` y `alfombra`.
- `clima.estado`, `clima.base` y `clima.factor`: un estado de un mod con `como` (el de serie al que suena), `vista`, `oido` y `aviso`. Lo usan `Simulacion.factor_vista` y `factor_oido`, `AudioMundo` (lluvia, viento y pasos) y los avisos del cliente.
- El generador acepta `tipos_obra` en la ficha y, en `zonas` sin x ni y, describe todas las zonas generadas de ese nombre.
- Pruebas: `pruebas/test_mods_140.py`.

## Red y comunidad (1.4.0)

Detalle completo en [red_y_comunidad.md](red_y_comunidad.md).

- `juego/red/voz_codec.py` (Opus por ctypes con la DLL de pygame, o IMA-ADPCM), `juego/red/descubrimiento.py` (red local por UDP, listado público por HTTP) y, en `servidor.py`, el relé de voz, el chat de escuadra, las reglas, la votación, la administración, el cooperativo, las estadísticas, la guerra persistente, la grabación y los espectadores. Los mensajes nuevos de comunidad viajan dentro de un sobre `com` y llegan a la partida como eventos `com_<tipo>`.
- `juego/audio/voz_red.py` (`ChatVoz`) y `juego/audio/chat_voz.py` (`LectorChat`). El motor de audio tiene flujos (añadidos al final de cada clase) para la voz que llega por trozos.
- `juego/comunidad/`: `reglas.py`, `progreso.py`, `guerra.py`, `cooperativo.py`, `repeticion.py` y `en_partida.py`. `PantallaJuego.red` (`ComplementoRed`) recibe `accion`, `evento`, `actualizar` y `cerrar`; nada de ahí puede romper la partida.
- `juego/interfaz/pantallas_red.py`: Multijugador, navegador de servidores, crear partida, repeticiones, progreso, votación, menú de red de la partida (`Alt` + `M`), administración y las opciones de Red y comunidad.
- `Config.forzar` y `quitar_forzadas`: opciones temporales que mandan sobre las guardadas sin guardarse (las ayudas que el servidor no permite).
- `FuenteLocal.oyentes`: funciones que reciben los eventos crudos de cada paso (estadísticas y grabación de la repetición).

## Orientación, avisos de combate y heridas (1.4.0)

- `juego/interfaz/orientacion.py`: clase `Orientacion` (la crea `PantallaJuego` como `self.orient` y la llama en cada
  paso): «dónde estoy» con bandera y frente, estado extra, radar con categorías (`orientacion.radar_*`), giro a un punto
  cardinal (respeta la regla de servidor `giro_instantaneo`), descripción de zonas, roce de bordes y avisos de «aquí se
  puede», bastón, avisos de te han visto y te apuntan (reglas `aviso_te_han_visto` y `aviso_te_apuntan`), «¡Cuerpo a
  tierra!» calculando el punto de caída de los proyectiles, pérdida de fijación y tono de distancia, narración de la
  muerte, avisos de heridas, verbosidad por canal (`avisos.verbosidad`) y la supresión sentida (llama a
  `motor.poner_supresion`). `EscanerDireccional` es la pantalla del escáner que se apunta (`no_pausa`: la partida sigue).
- `juego/simulacion/heridas.py`: hemorragia (`Soldado.sangrado`), vendaje (acción `vendar`), herido grave
  (`incapacitado_hasta`) en lugar de muerte por un golpe de bala, arrastre con «usar» y levantar con el botiquín. Se
  engancha en `Simulacion.dañar_soldado`, `matar`, `aparecer`, `_accion` y el bucle de `paso`; valores en
  `data/datos/heridas.json`; se activa con `sim.opciones["heridas"]` (opción `combate.heridas`).
- `juego/simulacion/avisos_jugador.py`: calcula para la instantánea (`juego/red/instantanea.py`) si el enemigo te ha
  detectado (`visto`, `visto_desde`) y quién te apunta (`apuntado_desde`), cuatro veces por segundo; nunca da la
  posición de un enemigo oculto más allá de la dirección.
- El evento `muerte` lleva `desde`, `clase_asesino` y `vehiculo_asesino` para la narración. Las zonas (`Zona`) tienen
  `descripcion`, que sale del campo `zonas` de la ficha del mapa (`generador._zonas_de_ficha`).
- Pruebas: `pruebas/test_orientacion_140.py`.

## Doctrina de cada ejército (1.4.0)

`juego/ia/doctrina.py` (`Doctrina`, creada por `bots.Comandante` como `self.doctrina`) hace que la IA use toda la sección «doctrina» de `data/datos/ia.json`, con los números del nivel de dificultad encima. La investigación de la que sale es `adjuntos/investigacion_ia_enemiga.md` (apartados 1.5 a 1.15, 2 y 4.6 a 4.13). `bots.py` solo la llama desde unos ganchos: `paso`, `_muerto` (`esperar_oleada`, `tras_aparecer`), `_bandera_deseada` (`bonus_bandera`), `_decidir` (`en_retirada`, `decidir`), `_buscar_enemigo` (`conocido`, `prioridad`, `aviso_a_persona`), `_actuar` (`actuar_previo`, `combate`, `companero`, `postura`, `sigiloso`), `_cubrirse` (`sin_cobertura`, `cobertura_valida`), `_sin_contacto` (`cebo`, `suprime_base`) y `_apuntar` (`factor_foco`, `ficha_desconocido`, `retener_fuego`, `factor_rafaga`, `al_disparar`).

Qué hace cada clave:

- `fuego_y_movimiento` (con `coordinacion` del nivel): al empezar un contacto, con probabilidad `fuego_y_movimiento × (0,4 + 0,6 × coordinacion)`, la escuadra de bots se parte en dos grupos (por orden de id) que se turnan cada 3 a 5 segundos: el que «mueve» corre hacia una cobertura unos 12 metros más cerca del enemigo sin disparar (`tactica.puntos_cobertura` con `centro`), el de «fuego» se queda quieto y dispara o suprime la última posición conocida aunque no lleve ametralladora. Grito `grito_vamos` al cambiar. Estado por escuadra en `Doctrina.escuadras`; las escuadras con una persona no entran (las manda ella).
- `disciplina_fuego`: si el enemigo no le ha detectado, no abre fuego más allá de `distancia_preferida_m[1]` (según un azar fijo por bot y vida, `Doctrina.azar`); ráfagas más cortas (`factor_rafaga`).
- `distancia_preferida_m`: las coberturas se puntúan por la distancia media del par; más allá del máximo, el bot se acerca; la segunda línea no se deja pegar por debajo del mínimo.
- `fuego_sorpresa` y `cambio_posicion_s`: ráfagas aún más cortas y, tras 5 a 10 segundos disparando desde el mismo sitio, busca otra cobertura a 5 metros como poco (`puntos_cobertura(minimo=5)`) y no dispara mientras cambia (`reubicar_hasta`).
- `contraataque`: una bandera perdida hace menos de 90 segundos atrae a los bots del bando que la perdió a menos de 300 metros (`bonus_bandera`, +900 × contraataque) y desarma la segunda línea.
- `oleadas`, `oleada_intervalo_s`, `oleada_carga_s`: los caídos (tras la primera aparición) solo reaparecen en la ventana de 3 segundos de cada oleada; los de la oleada no se cubren y avanzan disparando durante `oleada_carga_s`. Un evento `carga` (con `oleada`) por oleada, que el cliente dice con `grito_carga`.
- `infiltracion`: papel «infiltrador» al aparecer con probabilidad `infiltracion × (0,35 + 0,65 × noche)` (atardecer y amanecer cuentan medio). Cerca del objetivo enemigo anda agachado sin correr, no se cubre y no dispara a más de 25 metros si no le han descubierto.
- `francotirador_arbol` y `francotiradores`: papel «francotirador» para el reconocimiento. Busca un puesto 40 a 110 metros por delante de su bandera más adelantada, detrás del tronco de un árbol (`arbol`, `palmera`, `bambu`, `abeto`) si hay uno a menos de unos 50 metros, se queda quieto y agachado y no dispara a más de `distancia_disparo_emboscada_m` si no le han descubierto.
- `defensa_profundidad`: papel «profundidad» (probabilidad `defensa_profundidad × 0,25`): un puesto 40 a 100 metros por detrás de la bandera propia más adelantada, hacia su base.
- `llamar_artilleria`, `artilleria_retardo_mult`, `distancia_seguridad_artilleria_m` (con `artilleria_error_m`, `artilleria_retardo_s` y `coordinacion` del nivel): cada 4 segundos, si hay comandante (`frente.mando` activo, modos Conquista y Combate por equipos) y no manda una persona, un bot que ve un grupo de 2 o 3 enemigos conocidos por radio pide la artillería con `Mando.pedir(..., retraso_extra)`: el punto lleva un error de la mitad a todo `artilleria_error_m` y la batería tarda `artilleria_retardo_s × artilleria_retardo_mult` en total. No se pide si hay propios a menos de la distancia de seguridad. El bot comandante (`Mando._bot`) usa la misma distancia, error y retardo. Grito `grito_artilleria`.
- `agarrar_cinturon_m`: contra un bando con apoyo de fuego (comandante con habilidades, o aviones, tanques, artillería o destructores), el bot se pega al enemigo hasta esa distancia antes de disparar. Así la distancia de seguridad deja sin artillería al rival.
- `golpe_y_retirada_s` y `bajas_para_retirada`: la escuadra se retira tras ese tiempo de contacto o al perder esa fracción; `iniciativa`: si les hieren antes de haber disparado, rompen el contacto con probabilidad `iniciativa × 0,6`. Retirada de 25 segundos a una entrada de `tuneles` propia a menos de 400 metros o lejos del enemigo y hacia su base; `recuperar_caidos`: antes, uno va a por el herido grave más cercano y lo arrastra (`heridas.usar`). Evento `retirada` con `motivo`. Descanso de 45 segundos antes de otra.
- `trampas`: en calma, con probabilidad `trampas × 0,02` por decisión, un bot va a un punto 15 a 45 metros por delante de su bandera (hacia el enemigo) y pone una trampa del arsenal de su ejército que no estalle (`datos.variantes_arma("trampa")` con `sin_explosion`: la punji, 60 de daño) con `armas_sim._colocar_mina`. Tope por equipo: 2 + 6 × trampas.
- `zapadores`: papel «zapador» para ingenieros y comandos con carga explosiva (0,3 + 0,5 × noche): va agachado a la arma fija enemiga o al objetivo de misión más cercano (menos de 500 metros), pone la carga y se retira 60 metros.
- `antiaereo_ligero`: a pie solo disparan a aviones y helicópteros en vuelo los bots con un azar por debajo de este valor, y hasta 300 × valor metros más lejos.
- `apoyo_helicoptero`: los bots se suben como pasajeros a un helicóptero propio posado con piloto si el objetivo está lejos; el piloto bot espera hasta 12 segundos si vienen.
- `cebo_para_localizar`: perdido el enemigo (4 a 25 segundos), el primero de la escuadra se levanta y dispara al aire hacia la última posición conocida, como mucho tres veces.
- `coordinacion`, `recuperacion_supresion` (la simulación baja la supresión 0,3 por segundo; la doctrina suma `0,3 × (r − 0,5)`), `retardo_radio_s` (`Doctrina.conocido`: lo detectado por el equipo no cuenta para un bot hasta ese tiempo), `proporcion_bots` (`crear_bots` en el bando sin personas, solo al preparar la partida), `recarga_factor` (`Soldado.factor_recarga`, lo usa `armas_sim.recargar`), `gracia_jugador_s` y la supresión fuerte (por encima de 0,5 + 0,3 × moral no se asoma).

Justicia (`ia.json`, «justicia»): `aviso_antes_de_disparar` (grito `grito_contacto` y `gracia_jugador_s` antes de poder herir), `retardo_ficha_si_jugador_no_conoce_al_tirador` (si el equipo de la persona no tiene detectado al tirador, sus primeros segundos son disparos de aviso), `no_detectar_mas_alla_de_lo_audible` (el oído de un bot contra una persona no pasa de 1,0), `silbido_artilleria_s` (`Mando._confirmar` adelanta el silbido de cada proyectil) y el fuego de supresión contra una persona, que apunta 3,5 metros a un lado.

Pelotón de la persona (`peloton.compañeros`): `seguir_postura_lider_s`, `cono_libre_delante_lider_grados`, `radio_cobertura_alrededor_lider_m`, `recolocar_si_lejos_m`, `huir_de_granada_m`, `agacharse_francotirador_s`, `permiso_fuego` («libre», «si_descubiertos» o «si_disparan»), `letalidad` y `acertar_si_jugador_no_lo_oye` (multiplican el error de puntería), `proteger_al_jugador` (prioridad del enemigo a menos de 50 metros de la persona), `curar_umbral_vida` (lo usan todos los médicos), `iniciativa` (`seguir_por_iniciativa`: sin orden de la persona, los compañeros con un azar por encima de la iniciativa la siguen en su hueco de la cuña) y `reanimacion` (`_rescates` cada medio segundo asigna `reanimadores_por_caido` compañeros a menos de `radio_m` a cada herido grave del pelotón, la persona primero; `rescate` los lleva a él, lo agarran con «usar», lo arrastran hasta `tiempo_reanimar_s` hacia una cobertura lejos del enemigo, lo sueltan y, si son médicos, lo curan con el botiquín en `actuar_previo`). `avisos` lo usa la interfaz (`juego.py`: `_avisos_de_compañeros`, `grito`, `_voz_soldado`, `_en_sigilo`): intervalo mínimo de los avisos de contacto, forma de decir la dirección, voces de carpetas `<nación>_N` si existen y susurro (volumen bajo y solo a menos de 25 metros) en misiones de sigilo sin alarma.

Eventos nuevos: `bot_grita` (`clave`, `quien`, `equipo`, `pos`): el cliente (`juego.py`, `_gritos`) lo dice con la voz de ese bot si está a menos de 70 metros. Frase nueva: `grito_artilleria` en `data/voces/frases.json`. Pruebas: `pruebas/test_ia_doctrina_140.py`, que además comprueba que todas las claves de doctrina, dificultad y justicia de `ia.json` las lee algún código.
