# Continuidad: estado del proyecto y siguientes tareas

Este archivo sirve para retomar el trabajo en otra sesión sin empezar de cero: cómo se ejecuta todo, qué pasa y qué falla, qué limitaciones se conocen y cuáles son las siguientes tareas. Actualízalo al terminar cada bloque de trabajo.

Estado a 10 de diciembre de 2026, versión 1.4.1. Repositorio público: https://github.com/hxebolax/FrenteSonoro (la carpeta adjuntos/ no se sube). En la 1.4.1, cada arma usa una sola toma por defecto (sonidos.es_arma) y una tecla que abre o cierra una pantalla no cuenta hasta soltarla (App.paso).


## Cómo ejecutar

Todo desde la carpeta del proyecto, en Windows con Python 3.15 de 64 bits instalado con el lanzador `py`:

- Preparar el entorno: `entorno.bat` (crea `.venv` e instala `requirements-dev.txt`).
- Jugar desde el código: `jugar.bat` (o `.venv\Scripts\python.exe main.py`). El argumento `--sin-actualizar` evita la búsqueda de actualizaciones al abrir.
- Pruebas: `probar.bat` (o `.venv\Scripts\python.exe -m pytest pruebas -q -p no:cacheprovider`).
- Servidor dedicado: `servidor.bat --puerto 27960 --mapas valle_del_trigo --bots 8`. Con `--duracion 30` se cierra solo a los 30 segundos (útil en pruebas).
- Publicar en el servidor del juego: `publicar.bat` (tras `compilar.bat`).
- Editor de contenidos: `editor.bat` (o desde el juego, Crear, «Abrir el editor de contenidos»).
- Compilar y empaquetar: `compilar.bat` (`--sin-pruebas` para saltarse las pruebas). Resultado en `dist\`.
- Firmar a mano: `.venv\Scripts\python.exe herramientas\firmar_version.py firmar dist\version.json --clave herramientas\claves\firma_ed25519.key [--novedades herramientas\novedades.txt]`, y `verificar dist\version.json`.

### Herramientas de contenido

Con `.venv\Scripts\python.exe` salvo que se diga otra cosa:

- Arsenal histórico, en este orden (la primera reescribe `naciones.json`):
  - `herramientas\datos_segunda_guerra.py`: ejércitos, armas, vehículos y claves de sonido de la Segunda Guerra Mundial.
  - `herramientas\datos_vietnam.py`: lo mismo para Vietnam (helicópteros, reactores, napalm, trampas, barcas).
- Mapas históricos: `herramientas\crear_mapas_historicos.py` escribe `data\mapas\h_*.json` y `v_*.json`.
- Campañas: `herramientas\crear_campanas.py [id] [--mod carpeta]`. Sin argumentos construye todas desde `herramientas\historia\campanas*.json`. Con un id, solo esa. Con `--mod data\mods\mi_mod`, lee el guion de `fuentes\` del mod y escribe en su carpeta `campanas`.
- Misiones sueltas de serie: `herramientas\crear_campana.py`.
- Perfiles de jugador: `herramientas\crear_perfiles.py` regenera `data\datos\perfiles.json` desde `adjuntos\investigacion_configuracion_usuarios.md` y, si alguna opción propuesta no existiera en `config.py`, la lista al final (hoy no queda ninguna). Ojo: sobrescribe los cambios hechos a mano en `perfiles.json`.
- Música: `herramientas\generar_musica.py [--solo ...] [--forzar] [--lista] [--mod carpeta]`. Con `--mod`, lee `<mod>\musica\partituras\*.json` y escribe en `<mod>\musica\<circunstancia>`.
- Prompts de música para generadores externos: `herramientas\prompts_musica_html.py` convierte `adjuntos\musica\PROMPTS_MUSICA.md` en `PROMPTS_MUSICA.html`, con un botón «Copiar» por prompt.
- Sonidos: `<python del generador> herramientas\generar_sonidos.py --generador <carpeta> [--catalogo archivo] [--salida carpeta] [--solo a,b] [--forzar]` (o la variable `GENERADOR_SONIDOS`). `--catalogo` y `--salida` sirven para generar los sonidos de un mod. `--comprobar` solo revisa.
- Coser un bucle con salto: `herramientas\coser_bucle.py archivo.ogg [más.ogg ...] --ms 80` (fundido cruzado en el punto de bucle).
- Voces: `<python con ptts> herramientas\generar_voces.py --motor <carpeta del modelo> --idioma es,en` (o la variable `FRENTE_MOTOR_VOZ`). Opciones nuevas:
  - `--narrador`: genera la narración de las campañas en `data\voces\<idioma>\narrador`.
  - `--mod carpeta`: frases de `<mod>\voces\frases.json`, campañas de `<mod>\campanas` y salida en `<mod>\voces`.
  - `--comprobar` solo revisa.
- Traducción: `herramientas\i18n.py extraer --idioma en` y `comprobar --idioma en`.

Variables de entorno útiles: `FRENTE_DATA` (otra carpeta de datos, para pruebas), `FRENTE_SIN_PAUSA` (los `.bat` no esperan al final), `SDL_VIDEODRIVER=dummy` y `SDL_AUDIODRIVER=dummy` (sin ventana ni sonido), `FIRMA_CONTRASENA` (cifra la clave privada al generarla y la descifra al usarla).

## Qué pasa y qué falla

- Las pruebas de `pruebas/` pasan: 205 en la última ejecución, unos 2 minutos. La 1.3.0 añade `test_novedades_13.py`: arsenal de cada ejército, soldados y vehículos de su ejército, helicóptero que despega, vuela y aterriza, napalm que incendia, cambio de soldado en el pelotón, IA por dificultad y doctrina, perfiles de jugador y mapas históricos con las banderas en orden.
- Herramientas de comprobación pasadas con la 1.3.0/1.3.1: `jugar_automatico.py --todo` con todos los mods (421 partidas, todas las misiones de las campañas de serie y de los mods, sin excepciones ni errores), `resolver_tutoriales.py` (7 de 7), `recorrer_pantallas.py` (118 pantallas en español y 114 en inglés, 0 errores), `probar_generadores.py`, `probar_red.py`, `verificar_docs.py` y `i18n.py comprobar`. Voces comprobadas con `generar_voces.py --comprobar` (también `--narrador` y `--mod`).
- Rendimiento del juego compilado: abre en unos segundos (las voces por radio se preparan al oírlas y los sonidos se leen en paralelo) y los menús leen mapas y misiones de una caché. La autoprueba de la compilación falla si el arranque pasa de 20 segundos o si no se puede comprobar la firma de las actualizaciones.
- Grabaciones reales: el pack `data/sonidos/packs/real_cc0` (584 archivos) y los de los mods (`data/mods/<mod>/packs/real_cc0`, 254 archivos) son de Freesound con licencia CC0 y cada archivo tiene su sección en `CREDITOS.md`. Las recetas (qué grabación, desde qué segundo y cuánto) y la herramienta que las construye se usaron fuera del repositorio; para cambiar un sonido basta con sustituir el archivo y su sección de créditos.

- Documentación: `herramientas/generar_teclas.py` regenera `data/docs/teclas.html` y `herramientas/verificar_docs.py` comprueba enlaces, anclas y teclas.
- La versión de Python comprobada es CPython 3.15.0 de 64 bits en Windows 11 con pygame-ce 2.5.8 (SDL 2.32.10), numpy 2.5.4, soundfile 0.14.0, cryptography 51.0.1 y wxPython 4.3.2.
- No hay fallos conocidos que impidan jugar. Lo que falta está en «Limitaciones conocidas» y en la [matriz de requisitos](requisitos.md).

## Limitaciones conocidas

### Generales

- Sin validación humana: no ha habido sesiones con jugadores ciegos ni pruebas perceptivas del HRTF. Las pruebas automáticas no demuestran que algo se entienda o se oiga bien.
- Red: no probada con latencia ni pérdida simuladas ni entre dos equipos reales. No hay predicción de movimiento ni interpolación de entidades remotas; las instantáneas llegan 15 veces por segundo.
- Rendimiento: con 32 bots, el paso de simulación medido en 4 minutos fue de unos 9 ms de mediana, 26 ms en el p95 y 41 ms en el p99. No medido con la IA nueva de la 1.3.0, ni 30 minutos, memoria, cortes de audio o 64 combatientes.
- Mezcla de audio: desde la 1.4.0 hay bus de prioridades con ducking, tope de voces por bus y limitador de picos (juego/audio/mezcla.py). Falta validarla de oído en partidas grandes.
- Mando: probado con un mando simulado; falta probarlo con mandos reales de cada fabricante.
- Traducción: la interfaz está en español e inglés. La documentación de usuario solo está en español, salvo README_en. Tras añadir textos nuevos hay que volver a extraer y traducir (`herramientas\i18n.py`).
- El juego no tiene visualizador 3D de depuración.
- Los sonidos de serie, la música y las voces se generan con herramientas externas o propias; en el repositorio deben estar ya generados. Si falta un archivo, el juego usa su respaldo o sintetiza un sustituto sencillo y lo anota en el registro.
- Las voces tienen licencia CC BY-NC 4.0: no se puede vender el juego con ellas.
- `setup_cx.py` solo crea `FrenteSonoroEditor.exe` si existe `editor.py` en la raíz.

### Perfiles de jugador

Todas las opciones que proponen los perfiles de `adjuntos/investigacion_configuracion_usuarios.md` existen ya en `config.py` y tienen ajuste en Opciones; `crear_perfiles.py` no deja ninguna fuera. Al cambiar una opción suelta, el perfil activo pasa a «Personalizado» (`juego/nucleo/perfiles.py`). Falta probar cada perfil con las personas para las que está pensado.

### Mando, logística, destrucción, clima y operaciones (1.4.0)

- Funcionan en solitario contra bots y en red (`juego/simulacion/frente.py` y sus sistemas; ver arquitectura): comandante por bando con «Asumir el mando», puntos de reunión, obras, clima y operaciones encadenadas en el servidor dedicado y en cooperativo (`--operacion`, `--operacion-bando`).
- Bots logistas: un bot libre va a por el camión de su base, lo lleva al puesto avanzado que más lo necesita (el destino se mantiene hasta vaciarlo), vuelve a cargar y hasta dos bots cercanos lo escoltan (si están lejos o ocupados, va solo). Los ingenieros bots construyen las obras y los jefes de las escuadras de bots ponen y reponen su punto de reunión cerca del frente.
- Los sonidos nuevos tienen versión sintética y grabación real CC0 (herramientas/sonidos_cc0); se eligieron por título, descripción y medidas, sin escucharlos.
- Las fechas de aniversario de las batallas largas o sin día concreto son las del inicio de la operación principal (`ANIVERSARIOS` en `herramientas/crear_mapas_historicos.py`).

### IA enemiga

- Las cinco dificultades (fácil = recluta, normal = regular, difícil = veterano, élite y personalizado) se eligen en la partida rápida, las batallas históricas, el generador de misiones, la partida en red y Opciones. El menú Misiones usa la dificultad que trae cada misión.
- Dificultad adaptativa (`juego/ia/adaptativa.py`): es opcional y viene apagada. La enciende la opción «Dificultad adaptativa» de Opciones, El enemigo (`ia.adaptativa`, solo sin conexión); `ajuste_dinamico.activo` de `ia.json` vale `false` y no hace falta cambiarlo: si se pone a `true`, se fuerza para todas las partidas aunque la opción esté apagada. El resto de `ajuste_dinamico` (margen, ventana, paso, calma, objetivo y `afecta`) se usa siempre que esté encendida.
- Doctrina (1.4.0): la IA usa todas las claves de doctrina, dificultad y justicia de `ia.json` (`juego/ia/doctrina.py`; qué hace cada una en [arquitectura](arquitectura.md), «Doctrina de cada ejército»). `pruebas/test_ia_doctrina_140.py` falla si aparece una clave que no lea ningún código. La artillería que piden los bots solo existe donde hay comandante (Conquista y Combate por equipos, opción `frente_comandante`); en misiones y en sigilo no hay. El «árbol» del francotirador japonés es un puesto junto al tronco, a ras de suelo: la simulación no sube soldados a los árboles.
- `peloton.compañeros` se usa entero: `iniciativa` (sin orden, cada compañero actúa por su cuenta con esa probabilidad; los demás siguen a la persona), `reanimacion` (activa: van a por el herido grave del pelotón, la persona primero, lo arrastran a cubierto y el médico lo cura; la duración del herido grave es la de `heridas.json`) y `avisos` (en `juego.py`: intervalo de los avisos de contacto, dirección relativa, absoluta o ninguna, voces del ejército si hay carpetas `<nación>_N` grabadas —hoy no hay ninguna— y susurro en sigilo). El texto nuevo «{q}: ¡contacto!» hay que traducirlo con `herramientas\i18n.py`.
- Sin probar con personas: si los gritos nuevos (`grito_vamos` al avanzar, `grito_contacto` al descubrirte, `grito_artilleria`) cansan o ayudan, y si la gracia y los disparos de aviso bastan para jugar de oído contra el Viet Cong pegado y las oleadas.

### Contenido

- El generador de mapas del juego ya tiene Paisaje, Ejército del primer bando, Ejército del segundo bando y Helipuertos. Los campos nuevos `ambiente`, `pasos` y `portaaviones` de la ficha solo se ponen a mano o con el editor.
- Narración grabada: las campañas tienen narración grabada en español y en inglés (`data\voces\<idioma>\narrador`, generada con `generar_voces.py --narrador`); la de los mods se genera con `--narrador --mod`. Si falta un archivo, la lee la voz del juego. Comprueba con `generar_voces.py --narrador --comprobar` que está completa antes de publicar.
- Los diez mods de ejemplo están terminados, cada uno con `LEEME.txt` y `LEEME_en.txt`. El menú Mods solo lee `LEEME.txt` (también en inglés). La campaña «Cartas desde el barro» de `gran_guerra` tiene seis misiones, una menos que las demás.

## Siguientes tareas

Por orden de prioridad:

1. Escuchar las grabaciones reales cambiadas en la 1.3.1 y en la 1.4.0 (se eligieron por título, descripción y medidas, sin oírlas): la sirena del Stuka, la batalla lejana, los gritos de carga, las armas pesadas, oleada_llega, refuerzos_camiones, refuerzo_acorazado y artilleria_salida. Escuchar también los HRTF y la supresión.
2. Repetir las comprobaciones en cada versión: `jugar_automatico.py --todo` con `FRENTE_TODOS_LOS_MODS=1`, `resolver_tutoriales.py`, `recorrer_pantallas.py` en los dos idiomas, `probar_red.py --voz` y las pruebas.
3. Probar los perfiles y las opciones de accesibilidad con las personas para las que están pensados (una mano, temblor, audición reducida, un oído, baja visión, braille).
4. Probar con jugadores ciegos la doctrina nueva de la IA (oleadas, artillería, infiltración, trampas, golpe y retirada, pelotón) y grabar la frase `grito_artilleria`.
5. Sesiones con jugadores ciegos: tutoriales, una partida completa sin conexión y una en red, una batalla de Vietnam con helicópteros y una campaña nueva. Anotar qué no se entiende, qué cansa y qué falta.
6. Validación perceptiva del HRTF y de la reverberación por paisaje con el laboratorio.
7. Pruebas de red con latencia y pérdida simuladas y con dos equipos reales.
8. Perfil de 32 combatientes durante 30 minutos con la IA nueva; después 64.
9. Pruebas automáticas que faltan: curar, reparar, abastecer, minas antitanque, minas direccionales y trampas, mortero, lanzallamas, túneles, aterrizaje del avión, varada, órdenes de escuadra.
10. Probar el chat de voz con micrófonos reales y el listado público de servidores por Internet.
11. Probar el mando con mandos reales de Xbox, PlayStation y Nintendo.
12. Traducción al inglés de la documentación de usuario.
13. Prueba del paquete compilado en un Windows limpio y en una ruta con espacios.

## Archivos clave para retomar

- Versión y enlaces: `juego/__init__.py`.
- Teclas: `juego/interfaz/teclado.py` y `mando.py` (regenerar `data/docs/teclas.html` si cambian).
- Reglas: `juego/simulacion/` y `data/datos/*.json` (armas, clases, vehículos, naciones, ia y perfiles).
- IA: `juego/ia/bots.py`, `juego/ia/tactica.py` y `data/datos/ia.json`.
- Mods: `juego/nucleo/mods.py` y [mods.md](mods.md).
- Guion de campañas: `herramientas/historia/` y [guia_guion_campanas.md](guia_guion_campanas.md).
- Formato de los datos (`.json` en el código, `.fsd` en el juego compilado): `juego/nucleo/cifrado.py`; la conversión la hace `herramientas/compilar.py`.
- Requisitos y estado: `docs/requisitos.md`. Decisiones: `docs/decisiones.md`.
- Investigación: `adjuntos/` (empezar por `00_LEEME.txt`; los informes de la 1.3.0 son `investigacion_segunda_guerra.md`, `investigacion_vietnam.md`, `investigacion_ia_enemiga.md`, `investigacion_configuracion_usuarios.md` y, tras la 1.3.1, `investigacion_mejoras.md`: 42 propuestas priorizadas para las próximas versiones, con sus notas de fuentes en `investigacion_mejoras_notas/`).
