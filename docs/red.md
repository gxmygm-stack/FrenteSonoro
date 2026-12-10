# Red y protocolo

Frente Sonoro usa un servidor autoritativo: la simulación entera vive en el servidor y los clientes solo mandan intenciones. El mismo código de simulación corre dentro del juego en las partidas sin conexión (ver [arquitectura.md](arquitectura.md)).

Código: `juego/red/protocolo.py`, `juego/red/servidor.py`, `juego/red/fuente.py` y `juego/red/instantanea.py`. Arranque del servidor dedicado: `servidor_main.py`.

## Transporte y formato

- TCP, puerto 27960 por defecto. El socket del servidor usa `TCP_NODELAY`.
- Cada mensaje es un objeto JSON en una sola línea, en UTF-8, terminado en salto de línea (`\n`), sin espacios sobrantes.
- Todo mensaje tiene un campo `tipo` de texto. Un mensaje que no es JSON, no es un objeto o no tiene `tipo` provoca `ErrorProtocolo`.
- **Nunca se usa pickle** ni nada que ejecute código al leer: solo `json.loads`, y cada campo se comprueba antes de usarlo.
- Versión del protocolo: `PROTOCOLO = 1`. Si el cliente trae otra, el servidor contesta con un `rechazo` y cierra.

## Límites

- Tamaño máximo de una línea: 512 KiB (`MAX_LINEA`). Una línea más larga corta la conexión.
- Entradas: como mucho 90 por segundo por cliente (`MAX_ENTRADAS_POR_SEGUNDO`); las que sobran se descartan.
- Chat: un mensaje por segundo por cliente y 200 caracteres como máximo (`MAX_CHAT`); se quitan los caracteres no imprimibles (`texto_seguro`).
- Nombre del jugador: 24 caracteres.
- `Entrada.desde_dict` recorta cada eje a su rango (por ejemplo, `adelante` entre −1 y 1 y `giro_delta` a ±180 grados por mensaje) y acepta como mucho 12 acciones de 40 caracteres.
- El saludo debe llegar en 15 segundos.
- Cola de salida por cliente de 64 mensajes: si un cliente es lento, se tira lo más viejo (las instantáneas viejas no sirven).
- Número máximo de personas: `--max` (32 por defecto). Si está lleno, `rechazo`.
- Un mensaje mal formado de un cliente ya conectado le desconecta; el servidor sigue con los demás (lo comprueba `test_servidor_y_cliente`).

## Mensajes del cliente al servidor

- `hola`: el primero, obligatorio. Campos: `protocolo` (1), `juego` (la versión del juego), `nombre`, `equipo` (`A`, `B` o vacío para que elija el servidor) y `token` (vacío la primera vez; el recibido en la bienvenida al reconectar).
- `entrada`: `e` es la `Entrada` del paso: ejes (`adelante`, `lateral`, `giro`, `cabeceo`), giros acumulados (`giro_delta`, `cabeceo_delta`), `disparo`, `correr` y `acciones` (lista de textos como `usar`, `recargar`, `arma:2`, `granada`, `aparecer:<punto>:<clase>`, `radio:<clave>` o `radio:orden_atacar:<bandera>`). El cliente acumula los giros y las acciones entre envíos para no perder pulsaciones.
- `chat`: `texto` y `equipo` (true para el chat de equipo).
- `pedir_marcador`: pide el marcador completo.
- `adios`: se va.

## Mensajes del servidor al cliente

- `rechazo`: `motivo`, en texto para decir al jugador (versión distinta, servidor lleno).
- `bienvenida`: `id` del soldado del jugador, `equipo`, `token` de reconexión, `ficha_mapa` (la ficha completa; el cliente genera el mismo mapa a partir de ella), `modo`, `servidor` (nombre) y `version` del juego en el servidor.
- `estado`: `e` es la instantánea del jugador. Se manda 15 veces por segundo (`HZ_ESTADO`).
- `eventos`: `l` es la lista de eventos del paso que le tocan al jugador. Se manda en cada paso que tenga alguno (hasta 30 por segundo).
- `marcador`: `m` es el resumen del marcador (por equipo: nombre, tickets, banderas y jugadores con puntos, bajas, caídas, si es bot, si está vivo y su clase).
- `aviso`: `texto` del servidor (alguien entra o sale). El cliente lo convierte en un evento `servidor` que se lee en voz.

## Qué sabe cada jugador

`instantanea.construir` arma, para cada jugador, solo lo que puede saber:

- su propio estado completo (posición, vida, ranuras, asiento, puntos de aparición...);
- sus compañeros;
- los enemigos que su equipo tiene detectados (por línea de visión según distancia y postura, por marcas de prismáticos o radio, o porque acaban de disparar) o que se oyen moverse a menos de 45 metros;
- vehículos, banderas, objetivos de misión, tickets y estado de la partida.

`instantanea.filtrar_eventos` reparte los eventos:

- cada tipo tiene un alcance (`ALCANCE_EVENTO`): un disparo se oye a 1.500 metros, una explosión a 4.000, una recarga a 25, un cambio de postura a 12...;
- los eventos privados (daño, acierto, bala que pasa, granada cerca, sin munición, avisos, asiento...) solo los recibe su destinatario;
- radio, marcas y chat de equipo solo los recibe el equipo.

Nunca se manda la posición de un enemigo oculto. Como el juego sin conexión usa las mismas funciones, tampoco ahí hay información de más.

## Ciclo de una conexión

1. El cliente abre TCP y manda `hola`.
2. El servidor comprueba la versión del protocolo y si hay sitio. Si el `token` corresponde a un soldado que se desconectó hace menos de dos minutos, le devuelve ese soldado. Si no, crea uno en el equipo pedido o en el que tenga menos personas, y quita un bot de ese equipo (primero uno muerto).
3. Manda `bienvenida` y avisa a todos de que alguien se une.
4. Desde ahí, el cliente manda una `entrada` cada 1/30 de segundo con lo acumulado desde la anterior, y recibe `estado` y `eventos`.
5. Al cortarse la conexión, el servidor guarda el soldado con su token dos minutos. Pasado ese tiempo lo quita y vuelve a poner un bot si el equipo tiene menos soldados que `--bots`.

## Reconexión en el cliente

`FuenteRemota` detecta la conexión perdida, mete un evento `red` con estado `perdida` (se dice en voz) y reintenta seis veces, una cada 2,5 segundos, con 5 segundos de espera por intento y el mismo token. Si lo consigue, evento `recuperada`; si no, `fin` y el jugador sale con Escape.

## Partidas en el servidor

- Bucle de simulación a 30 pasos por segundo (`PASO = 1/30`). Si se retrasa más de un segundo, no intenta recuperar el tiempo perdido.
- Al empezar, rellena cada equipo con `--bots` soldados. Los bots dejan sitio a las personas.
- Al acabar una partida, espera 25 segundos y empieza otra en el siguiente mapa de `--mapas`; las personas conectadas pasan a la nueva.
- El modo es `conquista` o `equipos`. Las misiones y el entrenamiento son solo sin conexión.
- Opciones de `servidor_main.py`: `--puerto`, `--mapas`, `--modo`, `--bots`, `--tickets`, `--dificultad`, `--max`, `--nombre` y `--duracion` (segundos y se cierra; para pruebas). Con `--puerto 0` el sistema elige un puerto libre.

## Lo que falta

- No hay predicción del movimiento propio ni interpolación de entidades remotas. El cliente aplica su giro al momento y lo corrige si se desvía del servidor más de unos grados.
- No se ha probado con latencia ni pérdida simuladas ni entre dos equipos reales.
- No hay cifrado ni autenticación en la conexión: es un juego, el servidor no guarda datos personales y valida todo lo que llega. No escribas datos sensibles en el chat.
- No hay lista de servidores: se entra por dirección y puerto.
