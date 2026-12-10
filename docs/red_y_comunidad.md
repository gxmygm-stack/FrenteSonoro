# Red y comunidad (1.4.0)

Este documento explica cómo funcionan el chat de voz, el navegador de servidores, las reglas, la votación, la administración, el cooperativo, las estadísticas, la guerra persistente, las repeticiones y el espectador, y cómo montar un listado público de servidores.

## Archivos

- `juego/red/protocolo.py`, `servidor.py`, `fuente.py`, `instantanea.py`: el protocolo (JSON por líneas sobre TCP), el servidor autoritativo y los clientes.
- `juego/red/voz_codec.py`: códecs del chat de voz.
- `juego/red/descubrimiento.py`: búsqueda en la red local (UDP), anuncio en el listado y el propio listado (HTTP).
- `juego/audio/voz_red.py`: micrófono, envío y recepción de voz, búfer contra el jitter y filtro de radio.
- `juego/audio/chat_voz.py`: el chat de texto leído con una voz de Windows por canal.
- `juego/comunidad/`: `reglas.py`, `progreso.py` (estadísticas, rangos, insignias, clanes, eventos), `guerra.py`, `cooperativo.py`, `repeticion.py` y `en_partida.py` (lo que se engancha a la pantalla de la partida).
- `juego/interfaz/pantallas_red.py`: menús (multijugador, navegador, crear partida, repeticiones, progreso, votación, menú de red de la partida, administración y las opciones de Red y comunidad).
- Datos: `data/datos/reglas.json`, `progresion.json`, `eventos.json` (compartido con el campeón y los aniversarios de `juego/simulacion/frente.py` y `metajuego.py`), `guerra.json` y `red.json`.
- Lo que guarda el servidor: `data/servidor/estadisticas.json`, `vetados.json` y `guerra_<frente>.json`. Lo del jugador: `data/config/progreso.json` y `data/repeticiones/*.fsrep`.

## Protocolo: lo nuevo

El número de protocolo sigue siendo 1: los mensajes nuevos son tipos nuevos que un cliente o servidor antiguo ignora. La bienvenida lleva `comunidad: 2`, `reglas` (las ayudas como claves sueltas: `fijacion_blanco`, `giro_instantaneo`, `aviso_te_apuntan`, `aviso_te_han_visto`, `mapa_visual`, y además `a_ciegas`, `chat_voz`, `voz_enemigos`, `principiantes`...), `resumen_reglas`, `escuadra`, `eventos`, `parte_guerra`, `nombre_modo`, `cooperativo` y `espectador`.

Del cliente al servidor:

- `hola` admite `clan`, `escuadra` (1 a 9), `espectador` y `consulta` (`info` o `clasificacion`: responde y cierra, sin entrar en la partida).
- `voz`: `{"k": "cerca"|"escuadra", "c": "opus"|"adpcm", "s": número de la primera trama, "d": [tramas en base64]}`. Tres tramas de 20 ms por mensaje.
- `chat` con `canal` (`todos`, `equipo` o `escuadra`).
- `escuadra`, `voto`, `admin` (`entrar` con `clave`, `expulsar`, `vetar`, `quitar_veto`, `vetados`, `siguiente_mapa`, `mapa`, `rotacion`, `mensaje`, `jugadores`, `mapas`), `pedir_jugadores`, `pedir_clasificacion`, `pedir_estadisticas`, `pedir_guerra` y `espectador` (`sig`, `ant`, `libre`).

Del servidor al cliente: `voz` (con `de`, `n` y, en la de cerca, `p`: la posición de quien habla) y `com`, un sobre para todo lo de comunidad (`{"tipo": "com", "e": {"tipo": "votacion", ...}}`). `FuenteRemota` convierte cada `com` en un evento `com_<tipo>` que trata `ComplementoRed`. Una `bienvenida` en mitad de la conexión es una partida nueva en el servidor: el cliente reconstruye el mapa y sigue.

## Chat de voz

- Códec: Opus por ctypes con la `libopus-0.dll` que ya trae pygame-ce (se busca antes en `terceros/opus/`), a 16 kHz, mono, tramas de 20 ms, modo VoIP, 20 kbit/s y FEC, como recomiendan el RFC 7587 y la guía de ajustes de Xiph. Si no hay Opus, IMA-ADPCM en numpy (64 kbit/s). Cada paquete dice su códec.
- El servidor no decodifica: valida (tamaño, base64, 40 mensajes por segundo como mucho) y reenvía. Radio de escuadra: a los del mismo equipo y escuadra. Cerca: a los vivos a menos de 60 metros (`ALCANCE_VOZ`) de quien habla vivo, también al enemigo si la regla `voz_enemigos` lo deja. Los espectadores no reciben voz.
- El cliente guarda 60 ms antes de empezar a sonar, rellena huecos con la ocultación de pérdidas del códec y da por terminado al hablante tras 400 ms sin paquetes. La voz de cerca suena desde el soldado (un flujo del motor por hablante, con HRTF, distancia y oclusión); la de radio, en el centro con el mismo efecto que las voces de radio grabadas pero continuo (FIR de paso banda 300-3000 Hz con la cola de cada trozo, saturación y estática).
- Motor de audio: se añadieron al final de `MotorAudio`, `MotorOpenAL` y `MotorEstereo` los flujos (`abrir_flujo`, `encolar_flujo`, `colocar_flujo`, `pendiente_flujo`, `datos_flujo`, `actualizar_flujos`, `cerrar_flujo`). OpenAL usa una fuente con cola de búferes (`alSourceQueueBuffers`); el estéreo, la cola del canal de pygame; el nulo simula el paso del tiempo (pruebas).
- Las pruebas no abren el micrófono: `ChatVoz.inyectar` mete voz sintética. `herramientas/probar_red.py --voz` y `pruebas/test_red_comunidad.py` arrancan el servidor dedicado como programa aparte, conectan cuatro clientes y comprueban quién oye cada canal.

## Navegador y listado público

- Red local: el cliente manda un datagrama `{"tipo": "buscar", "juego": "frente_sonoro"}` a 255.255.255.255 y a 127.0.0.1, puerto UDP 27961 (`red.json`, `puerto_descubrimiento`), y cada servidor contesta con su ficha. El ping es lo que tarda la respuesta. La difusión no cruza routers.
- Listado público: GET `<url>/servidores` devuelve `{"servidores": [fichas]}`; los servidores con `--publicar <url>` hacen POST `<url>/anunciar` cada minuto y caducan a los tres minutos. El ping de esos servidores se mide abriendo una conexión TCP. Vale también un JSON estático con la misma forma.
- Cómo montar uno: en un equipo con Internet, `servidor.bat --listado` (o `FrenteSonoroServidor.exe --listado`), que escucha en el puerto TCP 27970 (`--puerto` lo cambia). Abre ese puerto en el router. Los servidores se anuncian con `--publicar http://tu-dirección:27970` y los jugadores ponen esa dirección en Opciones, Red y comunidad, «Listado público», o se reparte como valor de serie en `data/datos/red.json` (`listado`, vacío de fábrica). El listado no guarda nada en disco ni datos personales: solo la ficha de cada servidor y su IP, en memoria.

## Reglas, votación y administración

- `reglas.json`: cada conjunto completa al «estandar». El servidor pasa a la simulación `fuego_amigo`, `permitidos` (vehículos), `tickets`, `reaparicion` y `heridas`; el cliente apaga con `Config.forzar` (opciones temporales, no se guardan) las ayudas prohibidas: la puntería se limita a 1 sin fijación de blanco y se quitan el disparo automático, el giro instantáneo, los avisos de te apuntan o te han visto y el mapa visual (todos a ciegas). `cerrar` de la partida las quita.
- Votación: al terminar la partida, si las reglas lo permiten y hay más de un mapa, se ofrecen hasta cuatro de la rotación durante 20 segundos.
- Administración: con `--admin <contraseña>`; se compara con `hmac.compare_digest` y a los cinco intentos fallidos se corta la conexión. Los vetos se guardan por nombre y por IP (nunca la de este mismo equipo).

## Cooperativo, estadísticas, guerra y repeticiones

- Cooperativo: `--cooperativo oleadas | mision:<id> | campana:<id>`. Todas las personas van al equipo de la misión (o al A). `ModoOleadas` crea cada oleada con bots que no reaparecen; `MisionCooperativa` elige en cada paso como «jugador» de la misión a la persona más cercana al objetivo.
- Estadísticas: `progreso.Contador` escucha los eventos crudos de la simulación (en local, por `FuenteLocal.oyentes`; en el servidor, en su bucle). Cuenta curas (evento `curar`), reanimaciones (`reanimado` tras un `curar`), reparaciones, abastecimientos (`municion` a otro), arrastres (`arrastre` con `agarra`), bajas, capturas, campeonatos y campeones abatidos (los eventos `campeon` y `campeon_abatido` de `juego/simulacion/frente.py`, que es quien anuncia las rachas). La experiencia de cada acción y los rangos por ejército están en `progresion.json`; los eventos de puntos dobles, en `eventos.json`.
- Operaciones encadenadas (`juego/simulacion/operaciones.py`): `--operacion <id>` y, para jugarlas en cooperativo, `--operacion-bando A|B`. El servidor usa `preparar_fase` para el mapa, la hora, el tiempo y el texto del narrador (que manda a todos como anuncio con `narrador` y pone en el briefing), `aplicar` tras crear la simulación (tickets, blindados perdidos y refuerzo) y, al acabar cada día, `registrar` con `Frente.resumen()`. El estado se guarda en `data/servidor/operacion_<id>.json`; al terminar la operación empieza otra vez. Sin votación de mapa.
- Comandante en red (`juego/simulacion/comandante.py`): vive en la simulación del servidor, así que funciona igual: uno por bando, el primero que manda la acción `cmd_asumir`; al segundo le llega `cmd_aviso` con `ya_hay_jefe`.
- Guerra persistente: `--guerra europa`. La región en disputa decide el mapa; tras cada partida, si gana el bando que no la tiene, cambia de manos.
- Repeticiones: `Grabador` escribe cinco cuadros por segundo del campo entero y todos los eventos (gzip, JSON por líneas). `FuenteRepeticion` tiene la interfaz de las fuentes y construye, para el soldado seguido o la cámara libre, la misma instantánea que vería un jugador (con id -1). El servidor usa las mismas funciones (`cuadro`, `vista`, `filtrar`) para los espectadores.
