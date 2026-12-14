# Cómo se escribe el guion de una campaña

Este documento es la guía para escribir campañas nuevas de Frente Sonoro (personas o agentes). Las campañas se escriben en
`herramientas/historia/campanas_<grupo>.json` y `herramientas/crear_campanas.py` las convierte en `data/campanas/<id>.json`.

## Formato del archivo

    {"campanas": [ { ...campaña... }, { ...otra... } ]}

Campos de la campaña (los textos van siempre en los dos idiomas: {"es": "...", "en": "..."}). Las traducciones a otros
idiomas (por ejemplo "zh") se añaden después en el archivo generado de data/campanas: crear_campanas.py las conserva
mientras el texto español no cambie; si cambia, ese texto se dice en inglés hasta que se vuelva a traducir.

- `id`: identificador sin espacios (por ejemplo `ww2_urss`).
- `orden`: número para ordenar el menú (las de serie de la Segunda Guerra Mundial del 10 al 29, las de Vietnam del 30 al 49).
- `guerra`: `segunda_guerra` o `vietnam`.
- `nacion`: el ejército del jugador (id de `data/datos/naciones.json`; los de la 1.4.8 son `polonia_1939`, `polonia_oeste`,
  `polonia_este`, `alemania_1939`, `china`, `china_x` y `japon_1937`).
- `etiqueta` (opcional, 1.4.9, PR 11 de gxmygm-stack): lo que se dice en la lista de campañas detrás del nombre, por ejemplo {"es": "China (1937-1945)",
  "en": "China (1937-1945)", "zh": "中国（1937—1945）"}. Sin él se dice el nombre del ejército, que lleva las fechas de su
  equipo y no las de la historia (incidencia 10: «Ocho años» llega a 1945 y el ejército «china» se llamaba 1937-1942).
- `nombre`, `descripcion`: textos.
- `personajes`: lista de {"id", "nombre", "descripcion": {es, en}}. Personajes ficticios dentro de unidades y hechos reales.
- `prologo`, `epilogo`: textos largos narrados (de 200 a 320 palabras cada uno, separados en párrafos con \n).
- `misiones`: lista ordenada.

Campos de cada misión:

- `mapa`: id de un mapa de `data/mapas` (los históricos empiezan por `h_` y `v_`; ver la lista en herramientas/crear_mapas_historicos.py).
- `equipo`: `A` o `B`, el bando del mapa en el que juega el jugador. En los mapas históricos el bando A es el que ataca.
- `naciones` (opcional): {"A": "...", "B": "..."} para cambiar el ejército de un bando solo en esta misión.
- `aliados` (opcional, 1.4.8): {"B": [{"nacion": "polonia_oeste", "proporcion": 0.35}]} para que parte de las escuadras de un
  bando sean de otro ejército solo en esta misión (los polacos con los británicos en Tobruk en octubre de 1941). Las misiones
  que no lo dicen no heredan los aliados del mapa, porque un mapa abarca meses y los aliados no estaban siempre.
- `vehiculos` (opcional, 1.4.8): {"A": {"tanque": ""}} quita o cambia vehículos de un bando solo en esta misión (en la
  «Hora W» de Varsovia todavía no hay Panther capturados).
- `escuadrillas` (opcional, 1.4.8): {"B": {"caza": 4}, "A": {"caza": 3, "bombardero": 5}} pone aviones de más en la pista
  de cada bando solo en esta misión (hasta seis de cada tipo; las misiones de cazas del escuadrón 303).
- `plantilla`: asalto, defensa, sabotaje, infiltracion, cazacarros, desembarco, supervivencia, sigilo, rescate, golpe_de_mano,
  francotirador, contrafrancotirador, vigia, duelo, emboscada, helitransporte, evacuacion, tuneles o intercepcion
  (qué hace cada una: PLANTILLAS en juego/simulacion/generador_misiones.py).
- `dificultad`: facil, normal o dificil (que suba a lo largo de la campaña).
- `semilla`: número entero distinto en cada misión (genera los objetivos).
- `bots`: soldados por equipo (de 8 a 24).
- `hora` (dia, atardecer, noche) y `clima` (despejado, niebla, lluvia, tormenta, viento o nieve): fieles a lo que ocurrió.
  Desde la 1.4.8 el clima también decide el viento, que desvía las balas, el humo, los paracaídas y los obuses.
- `nombre`, `capitulo`: textos («Capítulo 3: ...» no hace falta; basta «Capítulo 3»).
- `narracion_inicio` (de 150 a 230 palabras) y `narracion_fin` (de 70 a 120 palabras): se narran con voz grabada.
- `briefing`: qué hay que hacer, en 2 a 4 frases claras, con el contexto histórico.
- `nombres_objetivos` (opcional): lista con el nombre de cada objetivo, en orden ({"es", "en"} o un texto; `null` deja
  el de la plantilla). Sirve para que el objetivo se llame como en la historia («Las bombas del dique Normandie»)
  y no se pierde al volver a construir la campaña.


## Estilo

- Español de España y un inglés natural; los dos textos dicen lo mismo.
- Narración pensada para oírse: empieza por lo que se oye (motores, lluvia, radio, órdenes), frases cortas, diálogos con
  comillas angulares «» en español y “” en inglés, sin símbolos raros ni abreviaturas que una voz sintética lea mal
  (escribe «cuarenta y cinco» si hace falta que suene bien; los números de unidades se pueden dejar en cifras).
- Rigor histórico: fechas, unidades, lugares y armas reales (consulta adjuntos/investigacion_segunda_guerra.md,
  adjuntos/investigacion_vietnam.md, adjuntos/investigacion_polonia y adjuntos/investigacion_china/china.md). Los personajes son ficticios.
- Con respeto a todos los bandos: se cuenta la experiencia humana de los soldados, el miedo, el compañerismo y el coste de
  la guerra. Nunca se glorifica una ideología ni crímenes de guerra; en las campañas del Eje no hay símbolos, consignas ni
  propaganda del régimen, y el jugador nunca comete crímenes. Las atrocidades reales, si se mencionan, se cuentan con sobriedad.
- Nada de lenguaje soez gratuito.

## Comprobar

    .venv\Scripts\python.exe herramientas\crear_campanas.py <id de la campaña>

Si algo falla (mapa que no existe, plantilla mal escrita), lo dice y no escribe nada.
