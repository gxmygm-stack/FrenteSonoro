# Traducir Frente Sonoro

Frente Sonoro está escrito en español: el texto en español es a la vez el texto de origen y la clave de traducción. Cada idioma tiene un catálogo JSON con la traducción de cada texto. Lo que no está traducido sale en inglés (y, si tampoco está en inglés, en español), así que una traducción a medias nunca rompe el juego.

## Cómo funciona en el código

- `tr("texto")` traduce al idioma del juego un texto escrito en español (`juego/nucleo/i18n.py`).
- `es("texto")` solo marca un texto para que la herramienta lo recoja; se traduce después, al usarlo, con `tr`. Se usa en tablas que se crean al importar el módulo, cuando todavía no se ha cargado el idioma (por ejemplo, las descripciones de `teclado.py` o los pasos de `tutoriales.py`).
- Los huecos entre llaves, como `{n}` o `{nombre}`, se rellenan con `.format` después de traducir. La traducción debe conservarlos todos, aunque puede cambiarlos de orden.
- Nunca se traduce lo que el programa compara: identificadores, claves de datos (`asalto`, `conquista`), nombres de archivo, opciones de la línea de órdenes ni mensajes del protocolo de red.
- Los datos de serie (nombres y descripciones de armas, clases, vehículos y asientos, naciones, perfiles de jugador, mapas, misiones de serie, grupos y descripciones de sonidos) también pasan por el catálogo. Los nombres que el jugador escribe (sus mapas, sus misiones, su soldado) no se traducen.

## Los archivos

- `data/idiomas/<código>/textos.json` (`textos.fsd` en el juego compilado): el catálogo. Tiene un `_info`, los `textos` (clave: el texto en español; valor: la traducción, vacía si falta) y, si los hay, los `_obsoletos` (traducciones de textos que ya no existen, guardadas por si vuelven).
- `data/idiomas/<código>/idioma.json` (`idioma.fsd`): el código y el nombre del idioma tal como se ve en Opciones, General, Idioma.

Desde el código fuente se trabaja con los `.json`. En el juego compilado están protegidos como `.fsd`: para traducir sobre el juego compilado, usa el editor de contenidos (menú Nuevo, Idioma, crea el catálogo de un idioma nuevo; F4 salta al siguiente texto sin traducir), o pon a mano un `textos.json` legible en la carpeta del idioma, que el juego también lee.

## Paso a paso

1. Extrae los textos. Crea la carpeta si no existe, conserva lo ya traducido, añade lo nuevo vacío y aparta lo que ya no existe:

   ```
   .venv\Scripts\python.exe herramientas\i18n.py extraer --idioma fr --nombre Français
   ```

   Dice cuántos textos hay, cuántos faltan y cuántos se han apartado como obsoletos.

2. Traduce los valores vacíos de `data\idiomas\fr\textos.json` con un editor de texto que guarde en UTF-8. Consejos:
   - Conserva los huecos `{...}` exactamente.
   - Respeta la puntuación final: muchos mensajes se juntan con otros.
   - Los textos se leen con lector de pantalla: frases cortas, sin abreviaturas raras ni símbolos.
   - Las teclas se nombran como las dice el juego; si cambias «Mayúsculas» por «Shift», hazlo igual en todo el catálogo.

3. Comprueba la traducción:

   ```
   .venv\Scripts\python.exe herramientas\i18n.py comprobar --idioma fr
   ```

   Dice cuántos textos faltan y avisa de cada traducción a la que le falta o le sobra un hueco. Si hay huecos mal, devuelve un código de error.

4. Prueba en el juego: Opciones, General, Idioma, elige el tuyo y vuelve a abrir el juego.

5. Repite el paso 1 cada vez que cambie el código: los textos nuevos aparecen vacíos y lo ya traducido se conserva.

## Qué recoge la herramienta

- En el código de `juego/` y `editor/`: los argumentos de texto de `tr(...)`, `trf(...)`, `es(...)` y `_(...)`, y los textos de las tablas fijas de cada módulo (`AVISOS`, `RADIO`, `ORDENES`, `DIRECCIONES`, `ELEVACIONES`, `BIOMAS`, `PUNTOS`, `NOMBRE_OBSTACULO`, `NOMBRES_BANDERAS`, `NOMBRES_PUEBLOS`, `TIPOS_EDIFICIO`, `ADJETIVOS`, `NOMBRES`, `CLASES_OBJETIVO`, `NOMBRE_EQUIPO`, `CONTEXTOS`, `PLANTILLAS`, `SI_NO`, `PAISAJES` y, desde la 1.4.8, `GRUPOS` y `ERAS`, con las épocas de las guerras). Las cadenas que parecen claves internas (solo minúsculas, números y guiones bajos) no se recogen.
- En los datos: `data/datos/armas.json`, `clases.json` y `vehiculos.json` (nombre, descripción y asientos), `naciones.json` (nombre, ejército, gentilicio y descripción), `perfiles.json` (nombre y descripción de los perfiles y de los complementos), `data/mapas/*.json` (nombre, descripción y equipos, y desde la 1.4.7 los nombres de las banderas, los pueblos, los secretos y las zonas), `data/misiones/*.json` (nombre, briefing y objetivos), `data/operaciones/*.json`, los personajes, banderas y objetivos de `data/campanas`, `comandante.json`, `progresion.json`, `guerra.json` y `glosario.json`, la tarjeta de cada mod (`data/mods/*/mod.json`: nombre, descripción, autor y licencia, aunque el mod esté desactivado; desde la 1.4.8, antes salían en español también en inglés), la de cada pack de sonidos (`pack.json`) y `data/sonidos/catalogo.json` (descripción y grupo).

Si añades una tabla nueva con textos visibles, añade su nombre a `TABLAS` en `herramientas/i18n.py`, o marca cada texto con `es(...)`.

## Lo que no está en el catálogo

- **Las campañas**: sus textos (nombres, capítulos, narraciones, briefings, personajes) van por idioma dentro de cada campaña (`{"es": ..., "en": ...}`), escritos en el guion `herramientas/historia/campanas.json`. Para otro idioma, añade su texto en el guion y vuelve a ejecutar `herramientas/crear_campanas.py`. Las narraciones grabadas van en `data/voces/<idioma>/narrador/`.

- **Las voces grabadas**: sus textos están en `data/voces/frases.json`, con un campo por idioma (`es`, `en`...). Las grabaciones van en `data/voces/<código>/`; si un idioma no tiene, se usan las de español y, si falta una frase, la dice el lector en el idioma del juego. Ver [packs.md](packs.md).
- **La documentación de usuario**: el menú Manual y ayuda abre `data/docs/<nombre>_<código>.html` si existe (por ejemplo `manual_fr.html`) y, si no, la versión en español. Para traducir un documento, cópialo con ese nombre, cambia `lang="es"` por el código del idioma y tradúcelo.
- **El editor**: sus textos se recogen con los del juego, pero los menús de wxPython pueden tener cadenas propias; revisa el editor después de traducir.

## Estado actual

- Español: idioma de origen, completo.
- Inglés (`en`): interfaz traducida por completo (catálogo, datos, frases de las voces en `frases.json`). `herramientas/recorrer_pantallas.py --idioma en` recorre todas las pantallas en inglés sin errores. La documentación de usuario está traducida entera. Cada vez que se añaden textos al código hay que volver a extraer, traducir lo nuevo y comprobar.
