# Cómo contribuir a Frente Sonoro

Gracias por querer ayudar. Frente Sonoro es un audiojuego para personas ciegas: cualquier cambio tiene que poder usarse sin ver la pantalla. Esta guía explica cómo preparar el entorno, cómo está escrito el código y cómo aportar código, traducciones, packs de sonidos, mapas y misiones. En inglés: [CONTRIBUTING_en.md](CONTRIBUTING_en.md); en chino: [CONTRIBUTING_zh.md](CONTRIBUTING_zh.md).

## Sobre las peticiones y el uso de la IA

Frente Sonoro es gratuito, de código abierto y colaborativo, y las colaboraciones se agradecen de verdad, sobre todo las que traen código. Pedir y proponer está muy bien, y hasta ahora he atendido todo lo que ha llegado. Pero cada propuesta grande supone estudiar el código, programarla, probarla, traducirla a todos los idiomas del juego y documentarla, y gran parte de ese trabajo se hace con IA, que tiene un coste. Hasta ahora ese coste lo he puesto yo solo, y tengo también otros proyectos.

Llegan propuestas escritas con IA a partir del código del juego: alguien toma el repositorio, lo estudia, saca propuestas y dice dónde y cómo cambiar cada cosa, pero no participa con código. Si alguien usa la IA para estudiar el código y redactar una propuesta, lo justo es que use esa misma IA para hacer el cambio y mandarlo como PR. Si no, tengo que poner yo los míos, y los necesito también para mis otros proyectos.

Desde ahora:

- Las peticiones que se vea que están hechas con IA y no vienen con código se cerrarán sin atender, sintiéndolo mucho.
- Las PR se revisan con gusto: cuanto más pequeñas y probadas, mejor. Las normas del código están en esta guía.
- Los avisos de fallos de quienes juegan, con su registro, se siguen atendiendo como siempre.
- Las traducciones, los sonidos y las voces con licencia libre también son colaboraciones, y se agradecen.
- Si no puedes aportar código, una donación al proyecto también ayuda: <https://www.paypal.com/paypalme/hjbcdonaciones>

Gracias por entenderlo y por jugar.

## Antes de empezar

- Para avisar de un fallo o proponer una idea, abre una incidencia en <https://github.com/hxebolax/FrenteSonoro/issues> con la plantilla que corresponda (fallo, mejora, sonidos o voces, traducción). En los fallos, di qué hiciste, qué esperabas y qué pasó, y adjunta el registro de la sesión (`data\logs\sesion.log`).
- Para cambios grandes, abre antes una incidencia y comenta la idea: así no se hace trabajo que luego no encaje.
- Todo lo que aportes se publica con la licencia del proyecto (PolyForm Noncommercial 1.0.0 para el código y CC BY-NC-SA 4.0 para los contenidos: uso no comercial, nombrando al proyecto). Aporta solo lo que hayas hecho tú o tenga una licencia compatible, y di de dónde sale.

## Preparar el entorno

1. Instala Python 3.15 de 64 bits desde python.org (CPython normal, no la variante sin GIL), con el lanzador `py`.
2. Clona el repositorio.
3. Ejecuta `entorno.bat`: crea `.venv` e instala `requirements-dev.txt`.
4. `jugar.bat` abre el juego, `probar.bat` pasa las pruebas y `servidor.bat` arranca un servidor dedicado.

## Estilo del código

- Sangría con tabuladores, no con espacios. La configuración de ruff de `pyproject.toml` lo refleja.
- Nombres de variables, funciones, comentarios y documentación en español de España.
- Cada módulo empieza con un docstring que explica qué hace y sus reglas.
- Los textos que ve u oye el jugador pasan por `tr("...")` (o se marcan con `es("...")` en las tablas fijas) para que se puedan traducir. Nunca se traduce lo que el programa compara: identificadores, claves de datos, nombres de archivo o mensajes del protocolo.
- La simulación (`juego/simulacion`) no sabe nada de sonido, teclado ni ventana: emite eventos. El sonido y la voz se deciden en `juego/interfaz`.
- Nada de pickle ni de `eval` con datos que vengan de fuera.
- Los errores no deben cerrar el juego: se registran con `registro.log(...)` y se avisa al jugador.
- Ningún mensaje se repite cada fotograma, y ninguna ayuda revela información que el jugador no debería tener (enemigos ocultos, por ejemplo).

## Accesibilidad: lo que se revisa en cada cambio

- Toda acción nueva tiene tecla, aparece en el registro de `juego/interfaz/teclado.py` con su descripción y su contexto, y no choca con otra del mismo contexto (lo comprueba la prueba `test_teclas_sin_choques`).
- Toda pantalla o menú nuevo dice su título, la opción y su posición, tiene ayuda con F1 y se cierra con Escape.
- Todo lo que pasa en la partida se oye: con un sonido en 3D desde donde ocurre, con voz, o con las dos cosas. Si añades un sonido, añádelo al catálogo (`data/sonidos/catalogo.json`) con su descripción y su grupo, para que aparezca en «Aprender los sonidos».
- Las señales de orientación (las marcadas como «sintetico» en el catálogo) no se cambian sin una razón muy buena: los jugadores las han aprendido.
- Los datos se leen y escriben siempre con `juego/nucleo/cifrado.py` (`ruta`, `buscar`, `leer_json`, `escribir_json`, `borrar`), nunca abriendo el `.json` a mano: así funcionan igual con `.json` y con `.fsd`.
- Los menús nuevos que tengan su propia salida (como la pausa) declaran `con_volver = False`; los demás reciben «Volver» solos.
- Actualiza el manual (`data/docs/manual.html` y sus traducciones). Si cambian teclas o botones de fábrica del mando, regenera la lista con `.venv\Scripts\python.exe herramientas\generar_teclas.py` (no la edites a mano), y al terminar pasa `herramientas\verificar_docs.py`, que comprueba enlaces, anclas y que cada tecla citada existe.
- Si añades una acción de partida, piensa también en el mando: puede asignarse a un botón en `POR_DEFECTO` de `juego/interfaz/mando.py`.
- Todo menú nuevo termina solo con la opción «Volver»; solo las preguntas de sí o no y el menú principal la quitan (`con_volver=False`).

## Pruebas

- Ejecuta `probar.bat` antes de proponer un cambio. Todas las pruebas deben pasar.
- Las pruebas están en `pruebas/`, se ejecutan sin ventana ni sonido (controladores SDL «dummy») y las que escriben archivos usan una carpeta `data` temporal (fixture `data_temporal`).
- Si arreglas un fallo, añade una prueba que lo habría detectado. Si añades una regla de juego (daño, captura, munición, asientos...), añade su prueba en `pruebas/test_simulacion.py`.
- Las pruebas automáticas no sustituyen a jugar: si tu cambio afecta al sonido, la voz o el manejo, pruébalo con auriculares y lector de pantalla, y cuéntalo en la propuesta.
- GitHub Actions pasa las pruebas en cada envío (`.github/workflows/pruebas.yml`).
- Para cambios grandes, pasa también las herramientas de comprobación: `recorrer_pantallas.py` (y con `--idioma en`), `resolver_tutoriales.py`, `probar_generadores.py`, `probar_red.py` y `jugar_automatico.py --todo`. Están descritas en el README.

## Proponer código

1. Crea una rama a partir de `main`.
2. Haz cambios pequeños y centrados en una sola cosa.
3. Pasa `probar.bat` y, si quieres, `ruff check`.
4. Abre una solicitud de extracción (pull request) explicando qué cambia, por qué y cómo lo has probado.

## Traducciones

El juego está escrito en español y se traduce con catálogos JSON (`.json` en el código, `.fsd` protegidos en el juego compilado). El procedimiento completo está en [docs/traducir.md](docs/traducir.md). En resumen:

1. `.venv\Scripts\python.exe herramientas\i18n.py extraer --idioma xx --nombre "Nombre del idioma"`
2. Traduce los valores vacíos de `data\idiomas\xx\textos.json`, conservando los huecos entre llaves como `{n}`.
3. `.venv\Scripts\python.exe herramientas\i18n.py comprobar --idioma xx`
4. Si quieres, traduce también los documentos de `data\docs` como `manual_xx.html`, `teclas_xx.html` y así: el juego abre la versión del idioma activo si existe; si no, la inglesa (`_en`), y al final la española.

Lo que falte en un idioma sale en inglés, no en español; el español es el idioma de origen y siempre está completo.

### Los idiomas siempre al día

Cada cambio que se sube tiene que dejar todos los idiomas del juego al día (hoy español, inglés y chino simplificado):

- `herramientas\i18n.py extraer` y `comprobar` para cada idioma, con 0 textos sin traducir.
- Las campañas, los datos con textos por idioma (`{"es": ..., "en": ..., "zh": ...}`) y las frases de voz, con todos los idiomas.
- Los manuales de `data\docs` (`manual.html`, `manual_en.html`, `manual_zh.html`...), las novedades, el `CHANGELOG` de cada idioma, los README y los LEEME de cada carpeta.

## Packs de sonidos

Un pack es una carpeta con un `pack.json` (o `pack.fsd`) y archivos que se llaman como la clave del sonido que sustituyen. Lee [data/docs/packs.html](data/docs/packs.html) y [docs/packs.md](docs/packs.md). Los packs se comparten aparte del juego; en el repositorio solo están el pack de ejemplo y el de grabaciones reales. Indica siempre la licencia y el autor de los sonidos.

## Mapas y misiones

- Crea el mapa con el generador del juego o con el editor, y la misión con el generador de misiones.
- Para proponerlos como contenido de serie, copia la ficha a `data/mapas` o la misión a `data/misiones` (en `.json` legible: en el repositorio nunca van `.fsd`; los crea la compilación), añade su nombre y descripción, y comprueba que pasan las pruebas `test_mapas_de_serie_completos` y `test_campana_de_serie_valida`.
- El formato de los archivos, también el de las campañas, está en [docs/mapas_y_misiones.md](docs/mapas_y_misiones.md).
- Las campañas se escriben en el guion `herramientas/historia/campanas*.json` (textos en español e inglés) y se generan con `herramientas/crear_campanas.py`; no edites a mano `data/campanas`. La herramienta conserva las traducciones de otros idiomas que ya estén en `data/campanas` (como el chino) mientras el texto español no cambie.
- Los mapas se generan desde la ficha con una semilla: cambiar el generador cambia todos los mapas. Si tocas `juego/mundo/generador.py` de forma que cambie el resultado, sube `VERSION_GENERADOR` y dilo en la propuesta.

## Música y voces

- La música de serie es procedural; si quieres aportar música propia, indica su licencia. Las carpetas de `data/musica` están explicadas en `data/musica/LEEME.txt`.
- Las voces se generan con `herramientas/generar_voces.py`. Las grabaciones nuevas deben respetar los nombres de `data/voces/frases.json` y tener una licencia compatible. Las voces de un ejército en su propio idioma, sea cual sea el del juego, van en `data/voces/nacionales/<nación>_<n>/`.

## Seguridad

- Nunca subas la clave privada de firma (`herramientas/claves`). Está excluida por `.gitignore`.
- Si encuentras un problema de seguridad (por ejemplo, en el actualizador o en el protocolo de red), avisa al autor por Mastodon (<https://comunidad.nvda.es/@HXeBoLaX>) antes de publicarlo.
