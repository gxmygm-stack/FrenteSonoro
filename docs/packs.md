# Packs de sonidos, música y voces (desarrollo)

Este documento explica cómo carga el juego los sonidos, la música y las voces, y cómo se generan los de serie. La guía para jugadores está en `data/docs/packs.html`.

## Sonidos

### El catálogo

`data/sonidos/catalogo.json` (`catalogo.fsd` en el juego compilado) tiene un `_info` y una lista `sonidos`. Cada entrada:

- `clave`: nombre del sonido y de su archivo (`disparo_fusil` es `data/sonidos/serie/disparo_fusil.ogg`).
- `categoria`: el bus de mezcla: `efectos`, `vehiculos`, `ambiente`, `navegacion` o `interfaz`. Cada bus tiene su volumen en Opciones.
- `grupo`: el grupo con el que aparece en «Aprender los sonidos» (Armas, Explosiones, Impactos, Cuerpo y movimiento, Vehículos, Ambientes, Partida, Orientación (señales fijas) y Menús).
- `bucle`: si suena en bucle (motores, ambientes, latido).
- `descripcion`: lo que significa, en una frase. Se dice en «Aprender los sonidos» y se traduce.
- `sintetico`: true en las señales de orientación que genera el juego. No tienen archivo y los packs no las cambian.
- `receta` y `params`: lo que usa `herramientas/generar_sonidos.py` para crear el archivo de serie (ver abajo).
- `variantes`: cuántas tomas tiene (archivos `clave__2.ogg`, `clave__3.ogg`...).
- `respaldo` (1.3.0): otra clave que se usa si falta el archivo de esta (por ejemplo `disparo_mg42` tiene de respaldo `disparo_ametralladora_pesada`). Se sigue la cadena de respaldos hasta cinco claves, sin repetir.
- `opcional` (1.3.0): si es true y no hay ningún archivo, no suena nada. No se sintetiza sustituto (se usa en voces y gritos opcionales).

Versión 1.3.0: 282 entradas; 20 sintéticas y 262 sustituibles con packs. Las nuevas son las armas y vehículos históricos de cada ejército (disparos, recargas, motores, el «ping» del Garand, la sirena del Stuka), el lanzallamas, el mortero, la escopeta, las minas direccionales y trampas, el napalm, los helicópteros, los reactores, los túneles, los gritos de cada ejército y los pasos en nieve, barro y escombros. Los mods pueden añadir más con su propio `sonidos/catalogo.json`.

Versión 1.2.0: 174 entradas; 20 sintéticas y 154 sustituibles con packs. Las de la 1.1.0 añadieron realismo: `casquillo`, `cerrojo`, `rebote`, `disparo_lejano`, `explosion_lejana`, `metralla`, `motor_arranque`, `avion_pasada`, `sirena_antiaerea` y `respiracion`. Las de la 1.2.0 son del sigilo y del tiempo: `cuchillo_tajo`, `cuchillo_golpe`, `disparo_silenciado`, `disparo_carabina`, `carga_colocar`, `carga_tic` (el pitido de la carga, que suena en el bus de orientación), `explosion_carga`, `alarma_enemiga`, `papeles`, `amb_lluvia`, `amb_noche` (grillos) y `trueno`.

### Cómo los usa el juego

`juego/interfaz/audio_mundo.py` decide qué suena:

- Velocidad del sonido: los disparos, explosiones y destrucciones ajenos a más de 60 metros se encolan y suenan `distancia / 343` segundos después (hasta 200 en cola). El evento `bala_pasa` no se retrasa, así que el chasquido cercano llega antes que el estampido lejano.
- Distancia: un disparo de arma ligera a más de 350 metros usa `disparo_lejano`; un cañonazo o bomba a más de 1.200 metros y una explosión a más de 900 usan `explosion_lejana`.
- A menos de 40 metros de un disparo de bala suenan `casquillo` y, con fusil de cerrojo o de precisión, `cerrojo`. Los impactos en piedra, metal u hormigón a veces añaden `rebote`. Las explosiones a menos de 70 metros añaden `metralla`.
- `motor_arranque` al ponerse alguien al volante de un vehículo parado; `avion_pasada` cuando un avión a más de 35 m/s pasa a menos de 140 metros y empieza a alejarse; `sirena_antiaerea` en bucle si hay aviones enemigos a menos de 550 metros de tu base y tú estás a menos de 400 de ella; `respiracion` en bucle tras unos 7 segundos corriendo.

### Orden de carga

`juego/audio/sonidos.py` (`Banco`) carga, para cada clave:

1. Si es `sintetico`, la genera con su semilla fija. Nunca cambia.
2. Recorre la cadena de la clave (la clave y sus respaldos). Para cada una, en orden: los archivos del pack elegido (`audio.pack_sonidos`; `.ogg`, `.wav`, `.flac` o `.mp3`, y sus tomas `__N`) y, si no, los de la carpeta `sonidos` de los mods activos (el último mod de la lista gana). Así un sonido nuevo de un mod gana al respaldo del pack, y un pack de grabaciones reales usa su propio respaldo antes que mezclar un sonido sintético.
3. Si ni el pack ni los mods traen nada de la cadena, recorre la misma cadena en `data/sonidos/serie`. Si usa un respaldo, lo apunta en `prestados`.
4. Si tampoco hay nada: si la entrada es `opcional`, no suena; si no, sintetiza un sustituto sencillo y lo anota en el registro, para que el juego nunca se quede mudo.

Los mods pueden traer también packs completos en `data/mods/<id>/packs/<pack>/`: salen en la lista de packs de Opciones junto a los de `data/sonidos/packs`. El mod de ejemplo «Sonido de época» trae el pack `archivo_1940` (las grabaciones reales filtradas como un noticiario de los años cuarenta).

Al cambiar de pack, la ecualización o su fuerza en Opciones (y, con el motor estéreo, los agudos de cada oído), el banco se recarga en segundo plano desde la 1.4.8 (`Banco.recargar`): unos hilos de trabajo leen, decodifican y ecualizan, y el hilo principal instala las claves poco a poco, cada una con todas sus tomas de golpe. La voz avisa al empezar, cada 25 % si dura más de un segundo y al acabar. Los bucles que ya suenan siguen con su búfer anterior hasta que vuelven a empezar. Cada toma de un disparo debe ser un solo disparo: el juego hace sonar una toma por disparo, a la cadencia del arma.

### Formato de un pack

`data/sonidos/packs/<carpeta>/pack.json` (o `pack.fsd`, protegido; el juego lee los dos) con `nombre`, `autor`, `version`, `descripcion` y `licencia`, más los archivos de sonido con el nombre de su clave. El id del pack es el nombre de la carpeta. El pack de ejemplo (`data/sonidos/packs/ejemplo`) es CC0 y sirve de modelo.

Desde la 1.3.0, el pack de fábrica es «Grabaciones reales (CC0)», `data/sonidos/packs/real_cc0` (`audio.pack_sonidos` vale `real_cc0` por defecto; `serie` son los sonidos generados). A quien tenía el pack `serie` se le cambia una sola vez al abrir la 1.3.0; la marca `audio.pack_revisado_13` evita que se repita, así que quien vuelva a elegir `serie` lo conserva. En la 1.2.0 tenía 360 grabaciones reales (de Freesound, con licencia CC0 o de dominio público) que cubren los 154 sonidos sustituibles, con 3 a 5 tomas en los sonidos frecuentes y armas, vehículos y aviones de la Segunda Guerra Mundial cuando hay grabaciones CC0 de ellos. El `CREDITOS.md` de su carpeta da, para cada archivo, la clave, el título original, el autor, la página, la licencia y los cambios hechos (recorte, mono, normalización). Funciona como cualquier otro pack y no cambia las señales de orientación.

El editor de contenidos crea packs (menú Nuevo, Pack de sonidos) y tiene una ventana para ver qué claves trae un pack, escucharlas y añadir, sustituir, añadir variantes o quitar archivos.

Recomendaciones técnicas: mono para todo lo que suena en 3D (todo menos `ambiente`), 44,1 kHz, bucles sin costura, sin silencio inicial y con margen de volumen.

### Generar los sonidos de serie

`herramientas/generar_sonidos.py` usa el Generador de Sonidos Extendidos (programa aparte, licencia MIT) para escribir `data/sonidos/serie/<clave>.ogg` a partir de la `receta` y los `params` de cada entrada:

- La receta puede ser un texto (un identificador del catálogo del generador o una descripción libre) o un objeto `{"familia": ..., "params": {...}}` con un modelo físico y sus parámetros.
- `params` son los parámetros de generación (duración, distancia, entorno, intensidad, tono, tamaño, LUFS...).
- La herramienta pone `bucle=True` en las entradas con bucle y mono en todo lo que no sea ambiente, salvo que `params` diga otra cosa. Las tomas extra usan `variacion=1, 2...`; todo es determinista.

Uso, con el Python del generador:

```
<python del generador> herramientas\generar_sonidos.py --generador <carpeta del generador> [--solo a,b] [--forzar]
```

La carpeta también puede ir en la variable `GENERADOR_SONIDOS`. Con `--comprobar` no genera nada: revisa que cada clave tenga su archivo y que cumpla las reglas (mono, bucles sin costura, duraciones y picos).

Para añadir un sonido nuevo: añade su entrada al catálogo, genera su archivo, úsalo desde el código con su clave y ejecuta `herramientas\i18n.py extraer` para recoger su descripción.

## Música

`juego/audio/musica.py` toca la música con `pygame.mixer.music`, aparte del motor 3D, para no gastar fuentes de OpenAL.

- Circunstancias: `menu`, `carga`, `briefing`, `entrenamiento`, `combate_calma`, `combate_tension`, `combate_intenso`, `aire`, `mar`, `victoria`, `derrota`, `creditos`, `generador` y `sigilo`. Cada una es una carpeta de `data/musica`.
- Música por época (1.3.0): en una partida de otra época (`Musica.era`, que pone `partida.iniciar_local` según los ejércitos; por ejemplo `vietnam`), si existe la carpeta `<circunstancia>_<época>` y tiene pistas, suenan esas. La serie trae `aire_vietnam`, `briefing_vietnam`, `combate_calma_vietnam`, `combate_tension_vietnam`, `combate_intenso_vietnam`, `derrota_vietnam`, `sigilo_vietnam` y `victoria_vietnam`. Fuera de la partida, la época vuelve a estar vacía.
- Mods: las pistas de `data/mods/<id>/musica/<circunstancia>` se suman a las de serie; si el mod dice `"musica": "sustituir"` y trae pistas para esa circunstancia, solo suenan las de los mods.
- Al cambiar de circunstancia se elige un archivo al azar de su carpeta (`.ogg`, `.mp3`, `.wav` o `.flac`), con fundido de salida de 0,9 s y de entrada de 1,5 s. Todas suenan en bucle salvo `victoria` y `derrota`.
- Los cambios entre circunstancias de combate se agrupan: como mucho uno cada 8 segundos.
- Cada pantalla declara su circunstancia en el atributo `musica`. En partida, `PantallaJuego._musica_dinamica` elige según el contexto (avión, barco) y el combate cercano (enemigos detectados a menos de 120 metros y tiempo desde el último combate).
- Una carpeta vacía significa silencio en esa circunstancia.

`herramientas/generar_musica.py` compone y sintetiza la música de serie sin grabaciones ni modelos de IA: piezas con tempo, tonalidad, progresión y capas de instrumentos sintéticos, un tema principal común, bucles sin costura y sonoridad ajustada por pista. Es determinista (semilla por nombre de pista). Opciones: `--solo`, `--forzar`, `--lista`, `--partituras` y `--mod`. Desde la 1.3.0 las piezas también se escriben como partituras JSON (función `pieza_json`): las de serie nuevas están en `herramientas/musica/partituras` y las de un mod en `<mod>/musica/partituras`; con `--mod <carpeta>` se generan en `<mod>/musica/<circunstancia>`. `adjuntos/musica/PROMPTS_MUSICA.html` (creado con `herramientas/prompts_musica_html.py`) tiene los prompts para generadores externos con un botón «Copiar» en cada uno. `adjuntos/musica/PROMPTS_MUSICA.md` tiene instrucciones para crear música con un generador externo.

## Voces

`juego/audio/voces.py` carga las grabaciones al arrancar.

- `data/voces/frases.json` (`frases.fsd` en el juego compilado): `voces` (los siete juegos de voces, con equipo, género, descripción y la voz del motor por idioma) y `frases` (clave, texto por idioma y grupo). 45 frases en la versión 1.0.0: radio, órdenes, gritos y mando.
- Grabaciones: `data/voces/<idioma>/<voz>/<clave>.ogg` (o `.wav` o `.flac`). Si el idioma del juego no tiene carpeta, se usa `es`.
- Juegos de voces: `aliado_1` a `aliado_3`, `eje_1` a `eje_3` y `mando`. Cada soldado tiene siempre la misma voz según su número (`Voces.voz_de`).
- Cada grabación se registra dos veces en el motor: tal cual (`voz/<voz>/<clave>`, para los gritos en 3D desde quien grita) y con efecto de radio (`radio/<voz>/<clave>`: paso banda de 300 a 3.000 Hz, saturación suave y estática), calculado al cargar.
- `Voces.decir` devuelve la duración de la grabación, o 0 si no existe; en ese caso quien llama lo dice con el lector. La pantalla de partida retrasa la voz del lector mientras suena una grabación del mando.

`herramientas/generar_voces.py` genera las grabaciones con el modelo Phonon 40m multilingual de Gradium mediante el paquete `ptts` (o con SAPI 5 si Phonon no funciona en el equipo o se pide `--sapi`). Escribe OGG mono a 24 kHz, sin silencios y con el pico a unos −3 dBFS, y deja en `data/voces/<idioma>/generado.json` qué motor y qué voz se usó y una huella de cada archivo. No rehace lo que no ha cambiado y nunca sobrescribe un `.wav` puesto a mano. Opciones: `--motor`, `--idioma`, `--solo`, `--forzar`, `--sapi`, `--comprobar`, `--salida`, `--hilos`, `--narrador`, `--campanas` y `--mod` (frases de `<mod>/voces/frases.json`, campañas de `<mod>/campanas` y salida en `<mod>/voces`). El modelo no va dentro del juego.

Licencia: las voces de Phonon son CC BY-NC 4.0 (no comerciales, citando a Gradium). Ver `data/voces/CREDITOS.md` y `LICENCIAS.md`.

## Narrador de las campañas

Las narraciones de las campañas van en `data/voces/<idioma>/narrador/` con los nombres `<campaña>_prologo`, `<campaña>_epilogo`, `<campaña>_<n>_inicio` y `<campaña>_<n>_fin`. Se generan con `generar_voces.py --narrador` (y `--mod` para las campañas de un mod). Si no están, el texto lo lee la voz del juego. En la 1.3.0 hay grabaciones en español de las tres campañas originales y de «Cielos de cobre» (`vn_eeuu`); las demás campañas, de momento, las lee la voz. Las de un mod van en `<mod>/voces/<idioma>/narrador/`.

El catálogo de frases (`frases.json`) tiene 64 frases en la 1.3.0: 20 de radio, 22 gritos, 12 del mando y 10 órdenes. Los mods añaden las suyas en `voces/frases.json`.
