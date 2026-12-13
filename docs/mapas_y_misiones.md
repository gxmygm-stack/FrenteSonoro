# Formato de mapas y misiones

Los mapas y las misiones son archivos de datos JSON. Los de serie están en `data/mapas` y `data/misiones`; los que crea el jugador, en `data/mapas_usuario` y `data/misiones_usuario`. En el código fuente son `.json` legibles; en el juego compilado son `.fsd` protegidos (comprimidos, cifrados y firmados) y se abren con el editor de contenidos (`FrenteSonoroEditor.exe`), que también los crea desde plantillas. El juego lee las dos formas, así que un `.json` escrito a mano también vale en el juego compilado. El contenido que se describe aquí es el mismo en los dos casos.

La guía para jugadores está en `data/docs/generadores.html`.

## Coordenadas

- X crece hacia el este y Y hacia el norte, en metros, desde la esquina suroeste del mapa (0, 0) hasta (tamano, tamano).
- Z es la altura en metros; el nivel del mar es 0. En las fichas casi nunca hace falta: se toma del suelo.
- Los rumbos son de brújula en grados: 0 norte, 90 este.
- Equipos: `A` y `B`. En los mapas de serie originales, `A` son los Aliados y `B` el Eje. En los mapas históricos, `A` es siempre el bando que ataca o desembarca, sea del lado que sea. Los nombres visibles salen de `equipos`.

## Ficha de mapa

Una ficha es corta: el generador (`juego/mundo/generador.py`) construye el mapa 3D a partir de ella de forma determinista. La misma ficha da siempre el mismo mapa, en el juego, en el servidor y en los clientes.

### Campos básicos

Entre paréntesis, el valor por defecto que pone `ficha_por_defecto` cuando falta el campo.

- `formato` (1): versión del formato de la ficha.
- `generador` (1): versión del generador con la que se creó. Informativo; la que cuenta es `VERSION_GENERADOR` del código, que entra en la semilla.
- `id` (`<bioma>_<semilla>`): identificador único. Los mapas del jugador llevan el prefijo `u_` y el juego lo pone al guardar.
- `nombre` («Mapa generado»): obligatorio, no puede estar vacío.
- `descripcion` (vacía): se lee con F1 al elegir el mapa.
- `orden` (50): posición en las listas; los de serie originales van del 1 al 9, los históricos del 100 al 142 y los de los mods, mejor de 300 en adelante.
- `bioma` (`campo`): `campo`, `desierto`, `costa`, `islas` o `puerto`.
  - `campo`: valles y, si el relieve pasa de 0,2, un río de oeste a este con vado y puente.
  - `desierto`: dunas y un oasis junto a una bandera.
  - `costa`: el mar al sur; los Aliados empiezan en un portaaviones y el Eje defiende la costa con la mitad de las banderas.
  - `islas`: todo agua con islas en las banderas y en la base del Eje; portaaviones aliado.
  - `puerto`: el agua al oeste, muelles y bahía.
- `tamano` (1000): lado del mapa en metros. Válido entre 500 y 4000. El menú del generador del juego ofrece de 600 a 4000, y también el paisaje, el ejército de cada bando y los helipuertos; la Partida rápida puede agrandar cualquier mapa ×1,5, ×2 o ×3, con un máximo de 4000 (la ficha ampliada recibe el id `<id>_x<escala>`). En los biomas `costa` e `islas` el generador usa como mínimo 1000, aunque la ficha diga menos: el portaaviones y las lanchas necesitan mar abierto.
- `semilla` (1): número entero. Cambia todo lo que la ficha no fija.
- `relieve` (0,5): de 0 a 1.
- `num_banderas` (5): de 1 a 10.
- `num_pueblos` (2): de 0 a 6.
- `vegetacion` (0,5): de 0 a 1.
- `aviacion` (true): pistas, cazas y bombarderos.
- `armada` (true en costa, islas y puerto; false en los demás): lanchas y destructores.
- `blindados` (true): jeeps, transportes blindados y tanques.
- `equipos` (`{"A": {"nombre": "Aliados"}, "B": {"nombre": "Eje"}}`): los equipos. Cada uno admite, desde la 1.3.0:
  - `nombre`: el nombre visible.
  - `nacion`: el ejército, un id de `data/datos/naciones.json` (por ejemplo `usmc` o `viet_cong`). Convierte las armas de las clases y los vehículos genéricos del mapa en los de ese ejército. Si el ejército no tiene un vehículo (`null` en su tabla), no se pone. La partida rápida puede cambiarlo.
  - `vehiculos`: cambios de vehículo solo para este mapa, del genérico a un modelo concreto, por ejemplo `{"tanque": "tiger_i"}`.
  - `tuneles`: número de entradas de túnel ocultas de ese equipo. Si falta, se usa el de su nación (Viet Cong 5, Vietnam del Norte 2). Son puntos de aparición en su mitad del mapa, a entre 40 y 160 metros de sus banderas, y una explosión enemiga encima las derrumba.

### Campos de la 1.3.0

- `paisaje` (vacío): se aplica encima del bioma. Vacío deja el mapa como antes.
  - `nieve`: hierba, tierra y arena altas pasan a nieve; abetos; ambiente nevado.
  - `ruinas`: una ciudad en ruinas: más casas (un barrio en cada bandera), calles de escombros, cascotes y cráteres de bombas, menos árboles; ambiente y reverberación de ruinas.
  - `selva`: casi el doble de vegetación (árboles, palmeras y bambú) y barro; ambiente de selva.
  - `volcan`: un cono volcánico de 60 a 110 metros (junto a la orilla en costa e islas), suelo de arena volcánica y rocas. Su nombre sale de `nombre_volcan`.
  - `bocage`: setos altos que dividen los campos, como en Normandía.
  - `estepa`: casi llana y con muy pocos árboles.
  - `montana`: relieve mucho más alto, rocas y bosque de ladera; reverberación larga.
  - `tropical`: palmeras.
- `guerra`: `segunda_guerra`, `vietnam` o la época de un mod. Se dice en la lista de batallas. La música de época de la partida sale de la época de los ejércitos que juegan (`<circunstancia>_<época>`).
- `historico`: true para que salga en Jugar, «Batallas históricas».
- `nombres_banderas` con `orden_banderas: true`: los lugares reales en orden, de la base del primer bando a la del segundo. Sin `orden_banderas`, los nombres se barajan.
- `nombre_volcan`: el nombre del monte principal con paisaje `volcan` (por ejemplo «Monte Suribachi»). Por defecto, «El volcán».
- `helicopteros`: true pone un helipuerto junto a cada base con dos helicópteros de transporte y uno de ataque (y uno en la cubierta del portaaviones). La partida lo activa sola si algún ejército tiene helicópteros. El generador de mapas del juego lo ofrece como «Helipuertos».
- `portaaviones` (true): con `false`, en los biomas `costa` e `islas` el primer bando no empieza en un portaaviones sino en tierra.
- `ambiente`: el ambiente sonoro general del mapa; suena el sonido `amb_<ambiente>` (por ejemplo `"ambiente": "geiseres"`, si un mod trae `amb_geiseres`).
- `pasos`: cambia el sonido de los pasos según el suelo, por ejemplo `{"nieve": "paso_hielo"}`.

### Campos de la 1.4.8

- `equipos.X.aliados`: escuadras de otro ejército dentro del equipo X, como `[{"nacion": "polonia_oeste", "proporcion": 0.35}]`. Al crear los bots, esa proporción de escuadras (al menos una, empezando por las últimas y nunca la del jugador) es de esa nación: sus armas, sus nombres y rangos (`rangos_bot` y `nombres_bot` de la nación), su grito y sus voces nacionales. Una nación que no existe se ignora.
- `equipos.X.vehiculos`: como antes, cambia el vehículo de un tipo en ese mapa; ahora un valor vacío (`"tanque": ""`) lo quita aunque el ejército lo tenga. `null` no sirve: el juego vuelve al del ejército.
- `escuadrillas`: aviones de más junto a la pista de cada equipo, en fila por la calle derecha: `{"A": {"caza": 2, "bombardero": 3}, "B": {"caza": 3}}` (hasta seis de cada tipo). La plantilla `intercepcion` lo pone sola si la ficha no lo trae.
- `secretos[].sonido`: la clave de un sonido que suena desde el secreto cada diez o quince segundos cuando el jugador está a menos de 60 metros, y al encontrarlo (por ejemplo `"oso_wojtek"` en Monte Cassino). Así se encuentra de oído.

Superficies nuevas del suelo (`mapa.SUPERFICIES`): 10 nieve, 11 barro, 12 escombros y 13 arena volcánica, cada una con su sonido de pasos.

Física realista (1.4.8), lo que cuenta al hacer un mapa:

- La superficie importa más: las granadas rebotan mucho en piedra, hormigón y metal y casi nada en barro y nieve; el agarre de los vehículos de tierra baja en barro, nieve y arena.
- Las balas atraviesan setos, vegetación, madera, alambradas y chapa, y las paran la piedra, el ladrillo, el hormigón, los sacos terreros, los troncos, las rocas, el terreno y el agua. Un seto ya no es una cobertura.
- Las bombas y los obuses hunden cráteres en tierra blanda durante la partida (`mapa.añadir_crater`), que sirven de cobertura.
- El viento sale del tiempo de la partida (`VIENTO_ESTADO` en `juego/simulacion/clima.py`; un estado de `data/datos/clima.json` puede traer `"viento": [mínimo, máximo]` en m/s). Una partida puede fijarlo con la opción `viento`: `[rumbo de donde viene, m/s]`.
- Los datos de física de las armas y los vehículos no van en el mapa sino en `data/datos/armas.json` (`velocidad_salida`, `coef_balistico`, `penetracion_mm` y, en los explosivos, `onda`) y `data/datos/vehiculos.json` (`masa`, `blindaje_zonas` e `inclinacion_frontal`). Los de serie los pone `herramientas/datos_fisica.py`; un arma o un vehículo de un mod que no los traiga toma los de su arquetipo o su nivel de blindaje.

### Campos opcionales para fijar el mapa a mano

Si están, el generador los usa en lugar de decidirlos con la semilla:

- `bases`: posición de la base de cada equipo, por ejemplo `{"A": {"pos": [500, 80]}, "B": {"pos": [500, 920]}}`. Por defecto, la de A está al sur (8 % del lado) y la de B al norte (92 %), centradas. En costa e islas, la base aliada es el portaaviones y no se mueve con este campo.
- `banderas`: lista de banderas, cada una con `nombre`, `pos` ([x, y]), `dueño` (`A`, `B` o `neutral`; por defecto `neutral`) y `radio` de captura (por defecto 14). Si está, sustituye a `num_banderas`.
- `nombres_banderas`: lista de nombres para las banderas generadas. Por defecto, una lista por bioma («El Molino», «La Playa», «Los Muelles»...).
- `nombres_pueblos`: lista de nombres para los pueblos. Por defecto, «San Telmo», «Villaverde», «Santa Clara»...
- `vehiculos`: lista exacta de vehículos, cada uno con `tipo` (clave de `data/datos/vehiculos.json` o `.fsd`), `equipo` (`A`, `B` o vacío para sin dueño), `pos` ([x, y, z]) y `rumbo`. Si está, sustituye a todos los vehículos generados.

### Validación

`generador.validar_ficha` devuelve los errores en lenguaje llano: bioma desconocido, tamaño fuera de 500 a 4000, banderas fuera de 1 a 10 o nombre vacío. La usan el generador del juego, el editor y la prueba `test_validar_ficha`.

### Ejemplo

```json
{
 "formato": 1, "generador": 1, "id": "valle_del_trigo", "orden": 1,
 "nombre": "Valle del Trigo",
 "descripcion": "Campos de cultivo, dos pueblos y un río que parte el valle.",
 "bioma": "campo", "tamano": 1100, "semilla": 1942, "relieve": 0.55,
 "num_banderas": 5, "num_pueblos": 2, "vegetacion": 0.55,
 "aviacion": true, "armada": false, "blindados": true,
 "equipos": {"A": {"nombre": "Aliados"}, "B": {"nombre": "Eje"}}
}
```

### Lo que el generador añade

A partir de la ficha, el generador crea el relieve, las bases y sus apariciones, las banderas (la más cercana a cada base empieza siendo de ese equipo si hay tres o más, salvo en los desembarcos), el agua, las pistas, los muelles y el portaaviones, los pueblos con edificios de varias plantas (puertas, escalera y tejado), los caminos, las superficies del suelo, la vegetación, las fortificaciones, las zonas con su ambiente sonoro y los vehículos y emplazamientos. Si cambias el generador de forma que cambie el resultado, sube `VERSION_GENERADOR`.

## Misión

Una misión lleva dentro la ficha completa de su mapa, así que se puede compartir sola. La genera `juego/simulacion/generador_misiones.py` y la juega el modo `Mision` de `juego/simulacion/modos.py`.

### Campos

- `formato` (1).
- `id`: identificador. Los de serie son el nombre del archivo (`01_bautismo_de_fuego`); los del jugador llevan el prefijo `u_`.
- `nombre`: obligatorio.
- `plantilla`: la plantilla con la que se generó (ver «Plantillas del generador de misiones»). Informativo.
- `mapa`: id del mapa. Informativo; el que cuenta es `ficha_mapa`.
- `ficha_mapa`: la ficha completa del mapa, con el formato de arriba. Obligatoria.
- `equipo_jugador`: `A` o `B`.
- `dificultad`: `facil`, `normal` o `dificil`.
- `bots`: soldados por equipo, por ejemplo `{"A": 10, "B": 12}`. En el equipo del jugador, el número le incluye a él.
- `tickets`: tickets de cada equipo, por ejemplo `{"A": 150, "B": 150}`.
- `tiempo_limite`: segundos para toda la misión (0 sin límite). Si se acaba el tiempo antes de cumplir el último objetivo, la misión fracasa («Se ha acabado el tiempo de la misión»). Es independiente del `limite` de cada objetivo. El generador lo deja en 0; se cambia a mano o con el editor.
- `objetivos`: lista ordenada de objetivos. Al menos uno.
- `semilla`: la semilla con la que se generó.
- `briefing`: el texto que se lee al empezar. El generador y el editor lo rehacen a partir de los objetivos.
- `hora` (opcional): `dia`, `atardecer` o `noche`. Cambia el alcance de la vista: noche ×0,4, atardecer ×0,75.
- `clima` (opcional): `despejado`, `niebla`, `lluvia`, `tormenta`, `viento` o `nieve` (la nieve, también en el editor desde la 1.4.8). Vista: niebla ×0,45, lluvia ×0,8, tormenta ×0,65, viento ×0,95. Oído: lluvia y viento ×0,8, tormenta ×0,6.
- `sigilo` (opcional, true o false): misión de sigilo. Si el enemigo detecta al jugador (lo ve o lo oye), salta la alarma una sola vez.
- `guardias` (opcional): los bots enemigos vigilan, repartidos entre 8 y 45 metros alrededor de los puntos de los objetivos, en lugar de ir a por las banderas.
- `alarma` (opcional): qué pasa al saltar la alarma: `refuerzos` (por defecto: los guardias van a por el jugador y llegan `refuerzos` bots más, 4 si no se dice) o `falla` (la misión fracasa, salvo durante un objetivo `sigilo`, que ya fracasa por sí mismo).
- `refuerzos` (opcional): cuántos bots llegan con la alarma.
- `clase_recomendada` (opcional): la clase que se propone al empezar (`comando` en sigilo, `reconocimiento` en las de tirador).

### Objetivos

Cada objetivo tiene un `tipo` y los campos que ese tipo usa. Campos comunes:

- `bandera`: índice de la bandera en el mapa, empezando en 0 (si se pasa del número de banderas, se da la vuelta).
- `zona`: nombre de una zona del mapa (un pueblo, «La playa», la base...).
- `pos`: [x, y], un punto concreto. Tiene preferencia sobre `bandera` y `zona` para situar el objetivo.
- `limite`: segundos para cumplir el objetivo desde que empieza; si se pasan, la misión fracasa. 0 o ausente, sin límite.

Tipos:

- `capturar`: se cumple cuando la `bandera` es del equipo del jugador.
- `defender`: la `bandera` debe seguir siendo del equipo durante `segundos` (120 por defecto); si se pierde, el tiempo vuelve a empezar.
- `destruir`: aparece un objeto enemigo con `vida` (600 por defecto) junto a la `bandera` (15 metros al este y 10 al norte), en `pos` o en la `zona`; se cumple al destruirlo. `clase_objetivo` dice qué es (`deposito`, `radar`, `bateria`, `puente` o `puesto`; por defecto `deposito`) y `nombre_objetivo` cómo se llama.
- `proteger`: aparece un objeto propio, igual que en `destruir`, que debe aguantar `segundos` (120). Si lo destruyen, la misión fracasa.
- `eliminar`: el equipo del jugador debe abatir `cantidad` enemigos (10) desde que empieza el objetivo.
- `llegar`: el jugador debe estar vivo a menos de `radio` metros (15) de la `zona`, la `bandera` o `pos`. Si no hay ninguno, el punto es la base enemiga.
- `sobrevivir`: aguantar `segundos` (180).
- `destruir_vehiculos`: el equipo del jugador debe destruir `cantidad` vehículos enemigos (2).
- `sigilo`: llegar a menos de `radio` metros (20) de la `zona`, la `bandera` o `pos` sin que salte la alarma; si salta antes, la misión fracasa.
- `eliminar_oficial`: aparece un oficial enemigo (`nombre_objetivo`, por defecto «Oficial enemigo») en el punto del objetivo; se cumple al eliminarlo. Con el cuchillo por la espalda no hace ruido.
- `rescatar`: aparece un prisionero del equipo del jugador (`nombre_objetivo`) en el punto del objetivo. Al acercarse a menos de 4 metros queda liberado y sigue al jugador; se cumple cuando llega a menos de `radio` metros (30) de `extraccion` (nombre de una zona; si no, la base propia). Si muere, la misión fracasa.
- `recoger`: aparecen unos documentos (`nombre_objetivo`, por defecto «Documentos secretos») en el punto del objetivo; se recogen con Usar (E) a menos de 2,8 metros.
- `puesto_tirador`: busca el edificio alto más cercano al punto del objetivo (preferiblemente una iglesia: su campanario tiene cuatro plantas) y se cumple al estar en su planta más alta. La baliza lleva a la puerta del edificio; si no hay edificio, basta con llegar a 15 metros del punto. Si falta `nombre_objetivo`, se pone «el campanario de...» o el nombre del edificio.
- `contener`: desde el puesto de tirador, abatir `cantidad` enemigos (8). Cada `cada` segundos (30, la primera a los 8) se manda una oleada de `oleada` bots (5) hacia el puesto. Si el jugador está fuera del puesto más de `abandono` segundos (45), fracasa. Con `segundos`, también se cumple pasado ese tiempo si ha abatido al menos la mitad.
- `contrafrancotirador`: se colocan `cantidad` francotiradores enemigos (3) escondidos en plantas altas cerca del punto; se cumple al neutralizarlos a todos.

La misión se gana al cumplir el último objetivo, y se pierde si fracasa un objetivo, si se acaba el `tiempo_limite` de la misión o si el equipo del jugador se queda sin tickets.

### Validación

`generador_misiones.validar` comprueba que haya nombre, al menos un objetivo, tipos conocidos y una `ficha_mapa`. Las misiones que no la pasan no aparecen en el menú y se anotan en el registro.

### Ejemplo de objetivos

```json
"objetivos": [
 {"tipo": "llegar", "zona": "La playa", "radio": 50},
 {"tipo": "capturar", "bandera": 1},
 {"tipo": "destruir", "bandera": 0, "vida": 700, "clase_objetivo": "bateria", "nombre_objetivo": "La batería costera"},
 {"tipo": "capturar", "bandera": 2}
]
```

## Plantillas del generador de misiones

- `asalto`: capturar hasta tres banderas enemigas, de la más cercana a la más lejana, y defender la última 90 segundos.
- `defensa`: defender la bandera propia más cercana 120 segundos, proteger un depósito 150 segundos y abatir 12 enemigos.
- `sabotaje`: llegar a una bandera intermedia, destruir un depósito en la más lejana y volver a la base.
- `infiltracion`: llegar a una zona al azar, destruir una estación de radar y aguantar 90 segundos.
- `cazacarros`: destruir 2 vehículos (3 en normal y difícil) y capturar una bandera enemiga.
- `desembarco`: llegar a la playa, capturar una bandera, destruir una batería costera y, si hay, capturar otra.
- `supervivencia`: aguantar 240 segundos y abatir 20 enemigos.
- `mixta`: una de las anteriores al azar y un objetivo extra (abatir 10, aguantar 120 segundos o destruir 2 vehículos) en un lugar al azar de la lista.

La dificultad cambia los números: en fácil, el equipo del jugador tiene un 40 % más de tickets y el enemigo un 30 % menos de soldados; en difícil, un 25 % menos de tickets propios y un 30 % más de soldados enemigos.

## Plantillas de Vietnam (1.3.0)

- `emboscada`: llegar a menos de 30 metros de la bandera del medio, abatir 6, 10 o 14 enemigos (según la dificultad) y aguantar 90 segundos. De noche o al atardecer, con lluvia, niebla o despejado; clase recomendada `apoyo`.
- `helitransporte` (Asalto en helicóptero): llegar a menos de 70 metros de la primera bandera enemiga, capturarla y defenderla 120 segundos. Activa `helicopteros` en la ficha del mapa.
- `evacuacion`: defender la última bandera propia 180 segundos y abatir 8 enemigos. Activa `helicopteros`.
- `tuneles` (Limpieza de túneles): destruir «La entrada principal del túnel» y «El depósito subterráneo» (vida 350 cada uno) en las dos primeras banderas enemigas y aguantar 60 segundos. Clase recomendada `ingeniero`.
- `intercepcion` (Intercepción aérea, 1.4.8): destruir 3, 5 o 7 aviones (según la dificultad) y aguantar 150 segundos. Activa `aviacion` y, si la ficha no las trae, pone `escuadrillas`: tres cazas más para el jugador y dos cazas y tres bombarderos más para el enemigo. De día salvo que la misión diga otra hora.

La lista completa de plantillas es: `asalto`, `defensa`, `sabotaje`, `infiltracion`, `cazacarros`, `desembarco`, `supervivencia`, `sigilo`, `rescate`, `golpe_de_mano`, `francotirador`, `contrafrancotirador`, `vigia`, `duelo`, `emboscada`, `helitransporte`, `evacuacion`, `tuneles`, `intercepcion` y `mixta`. Están en `PLANTILLAS` de `juego/simulacion/generador_misiones.py`.

## Mapas históricos (1.3.0)

`herramientas/crear_mapas_historicos.py` escribe 67 fichas con lugares reales: 54 de la Segunda Guerra Mundial (`data/mapas/h_*.json`, de ellas 18 de la 1.4.8 sobre los soldados polacos y 6 sobre China y Birmania: `h_shanghai_sihang`, `h_taierzhuang`, `h_changsha`, `h_yenangyaung`, `h_hukawng` y `h_myitkyina`) y 13 de Vietnam (`v_*.json`). Cada una tiene su bioma, su paisaje, sus banderas en orden (`orden_banderas`), sus pueblos y los dos ejércitos; el bando `A` es siempre el que ataca. Las campañas de los dos lados usan el mismo mapa. Fuentes: `adjuntos/investigacion_segunda_guerra.md`, `adjuntos/investigacion_vietnam.md`, `adjuntos/investigacion_polonia` y `adjuntos/investigacion_china/china.md`. La prueba `test_mapas_historicos_generan_y_banderas_en_orden` comprueba que se generan y que las banderas salen en orden.

- Segunda Guerra Mundial: Playa de Omaha, Pointe du Hoc, Sainte-Mère-Église, Carentan, Caen, Puente de Arnhem, Bastogne, Bosque de Hürtgen, Puente de Remagen, Las puertas de Moscú, Stalingrado, Prójorovka, Operación Bagration, Colinas de Seelow, Berlín, Tobruk, El Alamein, Paso de Kasserine, Sicilia, Monte Cassino, Anzio, Pearl Harbor, Guadalcanal, Tarawa, Saipán, Peleliu, Iwo Jima, Okinawa, Kohima y Sendero de Kokoda.
- Vietnam: Valle de Ia Drang, Saigón (Tet de 1968), Hue, Colina Hamburguesa, Túneles de Cu Chi, Long Tan, Delta del Mekong, Dak To, El sendero Ho Chi Minh, Khe Sanh, An Loc, Saigón (abril de 1975) y Dien Bien Phu.

## Las misiones sueltas de serie

`herramientas/crear_campana.py` genera las ocho misiones sueltas de `data/misiones` con plantillas y semillas fijas. Si cambias el generador de misiones o de mapas, vuelve a ejecutarla y comprueba que pasan `test_campana_de_serie_valida` y `test_mapas_de_serie_completos`.

## Plantillas de sigilo y de tirador (1.2.0)

- `sigilo` (Infiltración silenciosa), `rescate` y `golpe_de_mano`: la ficha lleva `sigilo`, `guardias`, `alarma: refuerzos` (4 refuerzos, 6 en difícil), `hora: noche` (el golpe de mano, noche o atardecer) y `clase_recomendada: comando`. El equipo del jugador es pequeño (3 soldados; 5 en el golpe de mano) y el enemigo, el 80 % del número elegido.
- `francotirador`, `contrafrancotirador` y `vigia` (Ángel guardián): `clase_recomendada: reconocimiento`, hora y tiempo elegidos con la semilla.
- `duelo`: como las de tirador, pero de noche o al atardecer, con sigilo, guardias y 3 refuerzos; el jugador va solo.

## Campañas

Las campañas con historia están en `data/campanas` (`.json` en el código fuente, `.fsd` en el juego compilado) y las carga `juego/simulacion/campanas.py`. Se crean con `herramientas/crear_campanas.py` a partir de los guiones `herramientas/historia/campanas*.json` (`campanas.json` tiene las tres originales; `campanas_aliados_occidentales_pacifico.json`, `campanas_eje.json`, `campanas_urss_commonwealth.json`, `campanas_vietnam_norte.json` y `campanas_vietnam_sur_eeuu.json`, las de la 1.3.0; `campanas_polonia.json` y `campanas_china.json`, las de la 1.4.8), que tiene por campaña sus textos y, por misión, el mapa, la plantilla, el equipo, la dificultad, la semilla, los bots, la hora, el clima, el nombre, el capítulo, las narraciones y el briefing. Los objetivos los genera el generador de misiones con esa semilla, así que siempre salen iguales. Si cambias el generador, vuelve a crear las campañas.

### Formato de una campaña

- `formato` (1), `id` (por ejemplo `marea_de_acero`), `orden` (posición en la lista: las originales del 1 al 3, las de la Segunda Guerra Mundial del 10 al 29 y las de Vietnam del 30 al 49).
- `guerra` (1.3.0): `segunda_guerra`, `vietnam` o la época de un mod. El menú Campañas agrupa por guerra; las que no tienen guerra van a «Historias originales».
- `nacion` (1.3.0): el ejército del jugador; se dice junto al nombre en el menú.
- `nombre`, `descripcion`: textos.
- `personajes`: lista con `id`, `nombre`, `voz` (un juego de voces, como `aliado_1`) y `descripcion`.
- `prologo` y `epilogo`: textos narrados al empezar la campaña y al terminarla.
- `misiones`: lista ordenada de misiones completas con el formato de arriba, más `capitulo` (título), `narracion_inicio` y `narracion_fin`. Si una misión no trae `id`, se le pone `<campaña>_<n>`.

En el guion, cada misión puede llevar `naciones` (`{"A": "...", "B": "..."}`) para cambiar el ejército de un bando solo en esa misión: `crear_campanas.py` lo escribe en `equipos` de la ficha del mapa de la misión. Cómo se escribe un guion: [guia_guion_campanas.md](guia_guion_campanas.md). Las campañas de un mod se escriben en `<mod>/fuentes/campanas*.json` y se construyen con `crear_campanas.py --mod <carpeta>`: ver [mods.md](mods.md).

Cualquier texto puede ser un diccionario por idioma (`{"es": "...", "en": "..."}`, se usa el del juego y, si falta, el español) o un texto en español, que pasa por el catálogo de traducción.

### Narración

Las narraciones grabadas van en `data/voces/<idioma>/narrador/` con estos nombres: `<campaña>_prologo`, `<campaña>_epilogo`, `<campaña>_<n>_inicio` y `<campaña>_<n>_fin` (n desde 1), en OGG o WAV. Si no están, el texto lo lee la voz del juego.

### Progreso y medallas

El perfil guarda, por campaña, cuántas misiones se han cumplido (`perfil.campanas`); la siguiente es la única que se puede jugar. Las medallas (`perfil.medallas`, definidas en `MEDALLAS`) se ganan al cumplir una misión de campaña: `valor` siempre, `fantasma` si era de sigilo y no saltó la alarma, `intocable` si no caíste, `tirador` con diez bajas o más y `campana` al terminar la última misión.

### Las campañas históricas (1.3.0)

Diez campañas, 103 misiones:

- Segunda Guerra Mundial: «De Normandía al Rin» (Estados Unidos, 12 misiones), «La Gran Guerra Patria» (Unión Soviética, 12), «Ratas del desierto, tigres de la selva» (Reino Unido y Commonwealth, 10), «Mar de fuego» (Cuerpo de Marines, 10), «El largo invierno» (Alemania, 10) y «Flores de ceniza» (Japón, 9).
- Vietnam: «Cielos de cobre» (Estados Unidos, 12), «El largo camino al sur» (Vietnam del Norte, 11), «Bajo la tierra» (Viet Cong, 9) y «Los olvidados» (Vietnam del Sur, 8).

### Las campañas de la 1.4.8

Seis campañas, 34 misiones, de la Segunda Guerra Mundial: «Septiembre» (Polonia, 1939, 6 misiones), «Los del 303» (5), «El camino de Anders» (7), «La Maza» (5) y «De Lenino a Berlín» (5), en `campanas_polonia.json`; y «Ocho años» (China, 6 misiones, de Shanghái en 1937 a Myitkyina en 1944), en `campanas_china.json`, con el chino escrito dentro del archivo generado (`data/campanas/cn_resistencia.json`).

### Las tres campañas originales

- Marea de Acero (Aliados): Cabo Tormenta, Valle del Trigo y Puerto Esperanza; infiltración, desembarco, cazacarros, francotirador en un campanario, robo de documentos, rescate y asalto final.
- Arena y Sed: Arenas de Kasbah y Puerto Esperanza; supervivencia, sabotaje, rescate, defensa, robo de documentos, golpe de mano y duelo de tiradores.
- Islas del Humo: Archipiélago del Coral y Cabo Tormenta; caza de francotiradores, infiltración, desembarco, ángel guardián, supervivencia, rescate y asalto final.
