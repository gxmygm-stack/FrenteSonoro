# Cómo se hace un mod de Frente Sonoro

Un mod amplía el juego sin tocar nada de serie: se copia su carpeta en `data/mods/` y, al abrir el juego, aparece en el
menú **Mods** (menú principal), desde donde se activa, se desactiva y se lee su explicación. Los cambios se aplican al
volver a abrir el juego.

Todo lo que se puede editar es JSON o archivos de sonido: armas, clases, vehículos, ejércitos, inteligencia artificial,
mapas, misiones, campañas, catálogo de sonidos, partituras de música, frases de voz y traducciones. La lógica (cómo
vuela un helicóptero, cómo arde el napalm) está en el código del juego y la usan todos los mods.

Los diez mods de ejemplo que vienen con el juego están en `data/mods/`: ábrelos y mira cómo están hechos.

## La carpeta de un mod

    data/mods/mi_mod/
        mod.json                 la ficha (obligatoria)
        LEEME.txt                lo que se lee en el menú Mods: qué trae y cómo está hecho
        datos/                   armas.json, clases.json, vehiculos.json, naciones.json, ia.json y, desde la 1.4.0,
                                 comandante.json, clima.json, logistica.json, progresion.json, eventos.json,
                                 glosario.json, reglas.json y retos.json
        operaciones/             operaciones encadenadas (1.4.0)
        mapas/                   fichas de mapa
        misiones/                misiones sueltas
        fuentes/campanas*.json   el guion de las campañas (lo que escribes)
        campanas/                las campañas ya construidas (las crea la herramienta)
        sonidos/                 catalogo.json y los archivos <clave>.ogg
        packs/<id>/              packs de sonido completos (opcional)
        musica/partituras/       partituras JSON de la música
        musica/<circunstancia>/  las pistas (las crea la herramienta o las pones tú)
        voces/frases.json        frases nuevas
        voces/<idioma>/<voz>/    las grabaciones (las crea la herramienta o las grabas tú)
        voces/<idioma>/narrador/ la narración de sus campañas
        idiomas/<código>/textos.json   traducciones de los textos del mod

Solo hace falta `mod.json`; el resto, lo que el mod necesite.

## La ficha: mod.json

    {
     "id": "mi_mod",
     "nombre": "Mi mod",
     "autor": "Tu nombre",
     "version": "1.0",
     "descripcion": "Una frase que se oye en el menú Mods.",
     "licencia": "CC BY 4.0",
     "activo_por_defecto": true,
     "requiere_version": "1.4.0",
     "musica": "sumar"
    }

- `id`: sin espacios ni tildes; es también el nombre de la carpeta.
- `activo_por_defecto`: si es `false`, el jugador tiene que activarlo en el menú Mods.
- `musica`: `sumar` (las pistas del mod se añaden a las de serie) o `sustituir` (solo suenan las del mod en las
  circunstancias para las que trae pistas).

## Datos de juego (carpeta datos)

Cada archivo tiene la misma forma que el de serie en `data/datos/` y se mezcla encima **por identificador**:

- Un identificador nuevo añade un arma, una clase, un vehículo o un ejército.
- Un identificador que ya existe cambia solo los campos que escribas (por ejemplo `{"m1_garand": {"daño": 55}}`).
- En `naciones.json`, las tablas `armas` y `vehiculos` de un ejército existente también se mezclan: puedes darle a
  Estados Unidos un vehículo más sin repetir todo lo demás.

### Armas

Lo más fácil es partir de un arma parecida. Los campos están explicados en `_info` de `data/datos/armas.json`. Lo que
importa para un arma histórica nueva:

- `base`: la familia genérica (fusil, carabina, subfusil, ametralladora, ametralladora_apoyo, precision, pistola,
  pistola_silenciada, escopeta, antitanque, granada, mortero, lanzallamas, lanzagranadas, mina, claymore, trampa...).
  Con ella el juego, los bots y el sonido saben qué es.
- `modo`: bala, proyectil, lanzar, colocar, carga, herramienta, observar, cuerpo, llama o mortero.
- `nacion`: el ejército al que pertenece (informativo).
- `sonido`, `sonido_recarga`, `sonido_explosion`, `sonido_vacio`: claves del catálogo de sonidos.
- Especiales: `perdigones` (escopeta), `emplazada` (ametralladora que solo es precisa agachado o tumbada), `silenciada`,
  `ruido` (a cuántos metros se oye el disparo), `napalm` ({"radio", "duracion", "daño"}), `antipersona`, `direccional`,
  `activacion` y `sin_explosion` (minas y trampas).

### Vehículos

Igual: parte de un genérico (`base`: jeep, blindado, tanque, caza, bombardero, lancha, destructor, antiaereo,
artilleria, ametralladora_fija, helicoptero...). Campos clave: `vida`, `blindaje` (0, 1, 2), `velocidad_max`, `giro`,
`motor` (clave de sonido), `asientos` (con sus `armas`, `torreta`, `protegido`, `indirecto`), `punto_aparicion`
y, en los aviones, `sirena` (sonido al picar). Un helicóptero lleva `"categoria": "aire", "locomocion": "helicoptero"`.

### Ejércitos (naciones.json)

    "finlandia": {
     "nombre": "Finlandia", "ejercito": "Ejército finlandés", "gentilicio": "finlandeses", "era": "segunda_guerra",
     "descripcion": "...", "grito": "clamor_finlandia",
     "armas": {"fusil": ["m39"], "subfusil": ["suomi_kp31"], "lanzallamas": []},
     "vehiculos": {"tanque": "t26_capturado", "caza": "fokker_d21", "helicoptero": null}
    }

- `copia`: el id de otro ejército del que parte; solo hay que escribir lo que cambia (sus tablas `armas` y
  `vehiculos` se mezclan con las del original).
- `armas`: familia genérica -> lista de armas del ejército; la primera es la de serie y las demás se eligen al

  aparecer. Una lista vacía quiere decir que ese ejército no tiene esa arma.
- `vehiculos`: vehículo genérico de los mapas -> el del ejército. `null`: no tiene ese vehículo (no se pone).
- `era`: `segunda_guerra`, `vietnam` o una nueva que inventes (por ejemplo `corea`); las épocas nuevas salen en la
  partida rápida con su identificador.
- `tuneles`: número de entradas de túnel ocultas por las que aparece ese ejército.
- `grito`: clave de sonido opcional que suena cuando un grupo de ese ejército grita en combate.

### Inteligencia (ia.json)

Añade la doctrina de tus ejércitos en `doctrina` (mira las de serie en `data/datos/ia.json`: agresividad, prudencia,
flanqueo, granadas, moral, umbral de retirada, carga banzai, emboscada, uso de la ametralladora...). También puedes
cambiar los niveles de dificultad.

### Clases

`clases.json` define las ranuras de cada clase con armas **genéricas**: cada ejército las convierte en las suyas.
Una clase nueva de un mod aparece en los menús detrás de las de serie. Con `"naciones": ["finlandia"]` solo la pueden
elegir esos ejércitos (por ejemplo, un esquiador con `"velocidad": 1.25`).


## Mapas

Una ficha de mapa es corta: el generador construye el terreno. Copia uno de `data/mapas/h_*.json` y cambia:

- `id`, `nombre`, `descripcion`, `orden` (mejor de 300 en adelante para los mods), `guerra`, `historico` (true si
  quieres que salga en Batallas históricas).
- `bioma`: campo, desierto, costa, islas o puerto (la forma del terreno y del agua).
- `paisaje`: nieve, ruinas, selva, volcan, bocage, estepa, montana, tropical o vacío (vegetación, suelo y sonido).
- `tamano` (500 a 4000 metros), `relieve`, `vegetacion`, `num_pueblos`, `semilla`.
- `nombres_banderas` con `orden_banderas: true`: los lugares en orden, de la base del primer bando a la del segundo.
- `nombres_pueblos`, `nombre_volcan` (el monte principal).
- `equipos`: {"A": {"nombre", "nacion", "vehiculos": {...cambios...}, "tuneles": n}, "B": {...}}.
- `helicopteros`: true para poner helipuertos en las bases; `aviacion`, `armada`, `blindados`.
- `portaaviones`: false para que, en los biomas costa e islas, el primer bando no empiece en un portaaviones sino en
  tierra (por ejemplo, una isla tomada por paracaidistas).

- `pasos`: cambia el sonido de los pasos según el suelo, por ejemplo `{"nieve": "paso_hielo"}` (suelos: hierba, tierra,
  arena, roca, piedra, agua, madera, metal, hormigon, nieve, barro, escombros).
- `ambiente`: el ambiente sonoro general del mapa;
 suena el sonido `amb_<ambiente>` (por ejemplo `"ambiente": "geiseres"`
  con un sonido `amb_geiseres` en el catálogo del mod).

Se prueba en el juego con Batallas históricas o Partida rápida.

## Misiones y campañas

Las misiones sueltas se hacen con el generador de misiones del juego (Crear) y se copian del `data/misiones_usuario`
a la carpeta `misiones` del mod.

Las campañas se escriben como guion en `fuentes/campanas_<lo_que_sea>.json` siguiendo `docs/guia_guion_campanas.md`
(textos en español e inglés, narraciones, personajes, plantillas de misión) y se construyen con:

    .venv\Scripts\python.exe herramientas\crear_campanas.py --mod data\mods\mi_mod

Funciona aunque el mod esté desactivado en el menú Mods. En el guion, cada misión puede llevar `nombres_objetivos`:
una lista con el nombre de cada objetivo, en orden (por ejemplo «El puente de Pegasus»), que sustituye al nombre
que pone el generador.

## Sonidos

1. Escribe en `sonidos/catalogo.json` las claves nuevas, con el mismo formato que `data/sonidos/catalogo.json`:

        {"sonidos": [{"clave": "disparo_suomi", "categoria": "efectos", "grupo": "Armas", "bucle": false,
          "descripcion": "Ráfaga del Suomi.", "receta": "disparo_subfusil", "params": {"duracion": 0.4, "lufs": -15, "tono": 0.2},
          "variantes": 3, "respaldo": "disparo_subfusil"}]}

   `respaldo` es el sonido que se usa si falta el archivo. `opcional: true` hace que, si falta, no suene nada.
2. Pon los archivos `<clave>.ogg` (y `<clave>__2.ogg`...) en `sonidos/`: grabaciones tuyas o con licencia libre, o
   generados con el Generador de Sonidos Extendidos:

        <python del generador> herramientas\generar_sonidos.py --generador <carpeta del generador> --catalogo data\mods\mi_mod\sonidos\catalogo.json --salida data\mods\mi_mod\sonidos

3. Si además tienes grabaciones reales, ponlas en `packs/real_cc0/` con los mismos nombres (`<clave>.ogg`,
   `<clave>__2.ogg`...) y un `CREDITOS.md` con el autor, la página, la licencia y los cambios de cada archivo. No hace
   falta `pack.json`: esa carpeta no es un pack nuevo, sino la parte del mod del pack «Grabaciones reales (CC0)», que es
   el de serie. Con ese pack elegido suenan las grabaciones; con el pack «Sonidos generados», los sintéticos de
   `sonidos/`. Lo mismo vale para cualquier otro pack: `packs/<id del pack>/` con las claves del mod.
   Los diez mods de ejemplo lo hacen así: todas sus grabaciones son de Freesound con licencia CC0 y cada uno trae
   sus créditos en `packs/real_cc0/CREDITOS.md`.

Orden en que se busca cada sonido: la clave exacta en el pack elegido, luego en la versión de ese pack que traen los
mods (`packs/<id>/`) y luego en los sonidos de los mods; si no está, su `respaldo` en el mismo orden; y por último los
de serie. Así un sonido nuevo de un mod suena aunque el pack tenga su respaldo, con el pack real suena grabado y no
sintético, y un pack de grabaciones reales nunca mezcla un sonido sintético si tiene uno parecido.



## Música

La música se escribe como partitura JSON en `musica/partituras/*.json` (mira `herramientas/generar_musica.py`, función
`pieza_json`, y las partituras de los mods de ejemplo) y se genera con:

    .venv\Scripts\python.exe herramientas\generar_musica.py --mod data\mods\mi_mod

La pista va a `musica/<circunstancia>/`. Circunstancias: menu, carga, briefing, entrenamiento, combate_calma,
combate_tension, combate_intenso, aire, mar, victoria, derrota, creditos, generador, sigilo. Para una época, añade
`_<época>` (por ejemplo `combate_intenso_vietnam` o `combate_tension_segunda_guerra`): suena solo en las batallas
de esa época. La de la Segunda Guerra Mundial (`_segunda_guerra`) se suma a la música de serie; la de cualquier otra
época la sustituye en sus partidas. También puedes poner
directamente archivos OGG, MP3, WAV o FLAC compuestos por ti.

## Voces

- `voces/frases.json`: {"frases": {"clave": {"grupo": "radio", "es": "...", "en": "..."}}} (mira `data/voces/frases.json`).
- Grabaciones en `voces/<idioma>/<voz>/<clave>.ogg`, o generadas:

        D:\...\python con Phonon herramientas\generar_voces.py --motor <modelo> --idioma es,en --mod data\mods\mi_mod
        ... la misma orden con --narrador genera la narración de las campañas del mod

## Traducciones

Los textos del mod (nombres de armas, descripciones, mapas, misiones) se escriben en español y su traducción va en
`idiomas/en/textos.json`: {"textos": {"Texto en español": "Text in English"}}. Un mod puede traer un idioma entero
nuevo: `idiomas/fr/idioma.json` ({"nombre": "Français"}) y `idiomas/fr/textos.json`.

## Novedades de la 1.4.0 para mods

Los diez mods de ejemplo están adaptados a la 1.4.0 (versión 1.1 de cada mod) y cada `LEEME.txt` explica al final, archivo
por archivo, lo que usa. El más completo es `gran_guerra`. Todo es JSON y se mezcla con lo de serie: no hace falta repetir
nada.

### Cómo se mezclan los datos nuevos

`comandante.json`, `clima.json`, `logistica.json`, `eventos.json`, `progresion.json`, `reglas.json`, `glosario.json`,
`retos.json` y `heridas.json` de la carpeta `datos` del mod se mezclan **en profundidad** con los de serie
(`juego/simulacion/datos.py`, `_leer` y `_mezclar`):

- Un diccionario se mezcla clave a clave a cualquier profundidad: `{"obras": {"tipos": {"trinchera_gg": {...}}}}` añade
  una obra y deja las de serie y el resto de `obras`.
- Una lista de elementos con `id` (eventos, términos del glosario, retos, insignias) se mezcla por `id`: uno nuevo se
  añade y uno que ya existe se cambia.
- Cualquier otro valor del mod (un número, un texto, una lista sin `id` como `umbrales`) sustituye al de serie.

Los mods suelen estar activos a la vez y casi todo esto vale para todas las partidas. Por eso lo que solo es de tu época
va por época o por ejército, como se explica abajo, y los identificadores nuevos llevan el prefijo del mod.

### Comandante (comandante.json)

    {"por_era": {"primera_guerra": {
        "reconocimiento": {"nombre": "Avión de observación", "descripcion": "...", "retraso": 18,
                           "sonido": "motor_biplano_lineal_gg"},
        "suministros": {"nombre": "Columna de porteadores", "sonido": "paso_barro"}}},
     "por_nacion": {"gg_alemania": {"artilleria": {"arma": "gg_fk96_77"}},
                    "china_corea": {"napalm": null}}}

- `por_era` cambia las habilidades de los ejércitos de esa época (la `era` de `naciones.json`) y `por_nacion`, las de
  un ejército. No uses `por_era` con `segunda_guerra` o `vietnam`: cambiarías las batallas de serie. Usa `por_nacion`.
- Cada cambio se escribe encima de la habilidad de serie: `nombre`, `descripcion`, `coste`, `recarga`, `retraso`,
  `duracion`, `proyectiles`, `dispersion`, `radio`, `daño`, `marcar_s`, `suministro`, `tickets`...
- `arma`: el arma cuya explosión suena y hace daño (un arma de `armas.json`; si tiene `napalm`, deja fuego).
- `sonido`: la clave que se oye (la salida de la artillería, el avión, la caída de los suministros o la llegada de los
  refuerzos); `sonido_silbido`: el del proyectil que llega.
- `null` quita la habilidad. Una habilidad nueva (por ejemplo `napalm`) lleva `"como"`: lo que hace (`artilleria`,
  `humo`, `reconocimiento`, `suministros` o `refuerzos`). El bot comandante también la usa.
- El jugador oye los nombres de las habilidades de su ejército en la radio del comandante y en los avisos.

### Clima (clima.json)

    {"estados": {"ventisca_chosin": {"nombre": "ventisca", "como": "nieve", "vista": 0.35, "oido": 0.6,
                                     "barro": 0.05, "frena": 0.4, "aviso": "La ventisca ciega..."}}}

- `como`: el estado de serie (despejado, viento, niebla, lluvia, tormenta o nieve) al que suena y que tapa los pasos
  igual; `vista` y `oido` multiplican lo que ven y oyen bots y jugador; `barro` es el barro por minuto; `frena`, lo que
  frena a los vehículos de tierra; `aviso`, lo que se dice cuando llega.
- Se usa en la ficha del mapa (`"clima": {"dinamico": true, "inicial": "nieve", "estados": {"nieve": 3,
  "ventisca_chosin": 2}}`, con el peso de cada estado) y en las fases de las operaciones (`"clima": "ventisca_chosin"`).
- Pon un identificador propio (`ventisca_chosin`, `aguacero`, `monzon`, `lluvia_de_ceniza`) para no pisar a otro mod.

### Logística y obras (logistica.json)

`{"obras": {"tipos": {"trinchera_gg": {"nombre", "coste", "segundos", "radio", "alto", "sonido"}}}}` añade un tipo de obra
(con `vehiculo` en vez de `radio` y `alto`, la obra es un arma fija). La ficha del mapa dice cuáles construyen sus
ingenieros: `"tipos_obra": ["trinchera_gg", "alambrada", "nido"]`.

### Mapas: zonas, secretos y aniversario

- `zonas`: `[{"nombre", "descripcion"}]` pone la descripción a las zonas que el generador ya llama así (las banderas y
  los pueblos); `[{"nombre", "x", "y", "radio", "ambiente", "descripcion"}]` es un sitio nuevo (x e y en metros desde la
  esquina). Se oyen al entrar y con Mayúsculas+L.
- `secretos`: `[{"tipo": "lugar", "cerca": "<nombre de una bandera>", "nombre", "texto"}]`, o con `pos` si el sitio no
  se puede elegir solo (una cima muy empinada).
- `aniversario`: `"1916-10-24"`. Ese día la batalla sale la primera en Batallas históricas.

### Operaciones encadenadas (carpeta operaciones)

Un archivo por operación, como los de `data/operaciones`: `id`, `orden` (mejor de 330 en adelante, sin repetir el de otro
mod), `nombre`, `guerra`, `descripcion`, `narracion`, `tickets`, `batallones`, `clima_dinamico`, `fases` (de 2 a 4, cada
una con `mapa`, `nombre`, `narracion`, `hora`, `clima` e `invertir: true` si el bando A de la operación es el B de ese
mapa), `refuerzos`, `final_A`, `final_B` y `bandos`. Cada refuerzo puede traer, además de `tipo` y `nombre`: `sonido`
(la clave que se oye al llegar), `arma` (la explosión), `alfombra` (true: una línea de bombas; false: impactos alrededor
del blanco), `impactos`, `duracion_s`, `llegada_s` y `tickets`.

### Rangos, eventos, glosario, reglas y retos

- `progresion.json`: `{"rangos": {"<ejército>": [nueve rangos, del más bajo al más alto]}}`, en el idioma del ejército.
- `eventos.json`: `{"eventos": [{"id", "nombre": {"es", "en"}, "fecha": "MM-DD", "mapa", "multiplicador"}]}`.
- `glosario.json`: `{"terminos": [{"id", "es": {"termino", "definicion", "ejemplo"}, "en": {"term", "definition", "example"}}]}`.
- `reglas.json`: `{"conjuntos": {"<id>": {"orden", "nombre": {"es", "en"}, "descripcion": {"es", "en"}, ...}}}`; lo que
  no se escribe sale de `estandar`.
- `retos.json`: `{"retos": [{"id", "tipo", "nombre": {...}, "descripcion": {...}, ...}]}`, como los de serie; un reto
  puede usar las claves de sonido del mod.

### Traducciones

Los textos en español de zonas, secretos, habilidades, estados del tiempo, obras y operaciones pasan por la traducción:
pon su versión inglesa en `idiomas/en/textos.json`. El glosario, los eventos, las reglas y los retos ya se escriben en
los dos idiomas. La prueba `pruebas/test_mods_140.py` comprueba los diez mods de ejemplo.

## Comprobar el mod

1. Copia la carpeta a `data/mods/`, abre el juego y entra en **Mods**: tiene que salir activo.
2. Mira el registro `data/logs/sesion.log`: si un JSON tiene un error, lo dice.
3. Juega sus mapas en Partida rápida o Batallas históricas y sus campañas en Campañas.
4. El editor de contenidos abre también los JSON de los mods.

## Licencias

Pon en `mod.json` y en `LEEME.txt` la licencia de tu mod y de cada sonido, música o voz que no sea tuyo. Las voces
generadas con el modelo Phonon tienen licencia CC BY-NC 4.0 (no comercial).
