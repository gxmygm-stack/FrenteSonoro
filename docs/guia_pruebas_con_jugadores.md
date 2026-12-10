# Guía de las sesiones de prueba con jugadores ciegos

Esta guía sirve para preparar, dirigir y aprovechar las sesiones de prueba de Frente Sonoro con personas ciegas o con baja visión. Todos los juegos de referencia accesibles (The Last of Us Part II, Forza Motorsport, Street Fighter 6) se diseñaron probándolos con jugadores ciegos: las pruebas automáticas dicen si algo funciona, pero no si se entiende, si se oye bien o si cansa.

## Qué se busca

- Dónde se pierde la persona: menús, orientación en el mapa, objetivos que no entiende.
- Qué no se oye bien o se confunde: delante y detrás, la distancia, qué arma o vehículo es.
- Qué ayudas usa de verdad y cuáles no encuentra.
- Qué cansa: voz que habla demasiado, avisos repetidos, sonidos molestos.
- Qué echa en falta.

## Antes de la sesión

1. Instala la última versión en el equipo de la persona o en uno preparado, con auriculares.
2. Si es su primera vez con el juego, borra `data\config\opciones.json` (o `opciones.fsd` en el juego compilado) para que se abra el asistente de primera vez.
3. Activa el registro para probadores: Opciones, General, «Registro anónimo para probadores». Desde ese momento, el juego escribe en `data\logs` un archivo `pruebas_AAAAMMDD_HHMMSS.jsonl` por sesión.
4. Explica a la persona qué se va a hacer, cuánto dura (una hora como mucho, con descansos) y que se prueba el juego, no a ella. Pide permiso para tomar notas y, si se graba la pantalla o el audio, pídelo por escrito.
5. Ten a mano esta guía y una hoja de notas con una fila por tarea: tiempo, si la terminó, dónde dudó, qué dijo.

## Cómo dirigir la sesión

- Pide a la persona que piense en voz alta: qué oye, qué cree que pasa, qué va a hacer.
- No la ayudes salvo que lleve más de cinco minutos atascada o lo pida. Si ayudas, apúntalo: es justo lo que hay que mejorar.
- Observa si usa F1, Mayúsculas K (repetir la instrucción) y Mayúsculas O (pedir una pista), y si le sirven.
- Al final de cada tarea pregunta: «Del 1 al 5, ¿cómo de fácil ha sido?» y «¿Qué cambiarías?».

## Tareas

Haz las que se puedan en el tiempo, en este orden. Las que tienen un asterisco son las más importantes.

1. \* **Asistente de primera vez.** Que configure el juego a su gusto: idioma, perfil, sonido y auriculares, voz, nivel de ayudas y controles. Anota si entiende para qué sirve cada paso (F1) y si usa «Atrás» o «Saltar».
2. \* **Laboratorio de sonido 3D.** Prueba de dirección: diez sonidos. Apunta los aciertos y si confunde delante con detrás.
3. **Campo de tiro y retos de oído.** Campo de tiro de recluta y el reto «¿De dónde viene el disparo?». Apunta la medalla y la puntuación.
4. \* **Tutorial «Moverse y orientarse».** Hasta el final. Apunta el tiempo de cada paso y dónde se atasca.
5. **Tutorial «Combate a pie».**
6. \* **Primera conquista.** El tutorial «Tu primera conquista» o una partida rápida en Campo de Instrucción contra pocos bots fáciles: capturar una bandera.
7. **Una misión de serie**, por ejemplo «Bautismo de fuego»: cumplir el primer objetivo.
8. **Un vehículo:** subir a un jeep, llegar a una bandera conduciendo y bajar.
9. **Aviación** (si tiene experiencia): despegar, subir a 150 metros y aterrizar con el asistente de vuelo.
10. **Una batalla de Vietnam con helicópteros** y **una misión de campaña** (si hay tiempo).
11. **Partida en red** con otra persona (si hay dos equipos): unirse a un servidor y jugar cinco minutos.

## Preguntas al final

- ¿Qué te ha gustado más y qué menos?
- ¿Hubo algún momento en el que no sabías dónde estabas o qué hacer?
- ¿La voz habla demasiado, poco o lo justo? ¿Algún aviso te molestaba?
- ¿Algún sonido no se distinguía bien o era desagradable?
- ¿Usarías la dificultad adaptativa? ¿Te parece justo que las ayudas se retiren solas al mejorar?
- ¿Qué cambiarías primero?

## El archivo del registro

Al terminar, pide a la persona que te mande a mano el archivo `pruebas_….jsonl` de `data\logs` (Opciones, General, «Abrir la carpeta del registro de pruebas» abre la carpeta). El juego nunca lo envía solo. Es texto con una línea por evento y no guarda nada personal: ni el nombre del jugador, ni direcciones de red, ni lo que se escribe en el chat.

Eventos que contiene:

- `sesion`: versión del juego e idioma.
- `asistente`: inicio, fin o en qué paso se saltó.
- `partida_inicio` y `partida_fin`: mapa, modo, dificultad, duración, resultado, bajas, caídas, muertes por caída, cuántas veces se usó cada ayuda (radar, escáner, baliza, dónde estoy, objetivo, repetir instrucción, pistas...), pistas dadas y nivel de la dificultad adaptativa.
- `objetivo`: segundos hasta cumplir cada objetivo de una misión o cada paso de un tutorial.
- `muerte`: la causa (el arma o `caida`) y en qué segundo.
- `pista`: qué pista se dio, si la pidió la persona o llegó sola.
- `menu_atasco`: un menú en el que pasó más de 45 segundos o pulsó más de 25 teclas antes de elegir algo o salir, con cuántas veces pulsó F1.
- `reto`: puntuación y medalla en el campo de tiro y los retos de oído.
- `ayuda_retirada` y `dificultad_adaptativa`: cuándo se quitó una ayuda o cambió la dificultad.

Para leerlo basta un editor de texto. Con varios archivos, conviene sumar por tarea: tiempo medio hasta cada objetivo, menús con más atascos, ayudas más usadas y causas de muerte más frecuentes.

## Después de la sesión

1. Pasa las notas a limpio el mismo día, junto al archivo del registro.
2. Separa los problemas en tres grupos: impiden jugar, molestan, ideas.
3. Apunta en `docs/continuidad.md` lo más importante y abre una tarea por cada problema que impide jugar.
4. Vuelve a probar con la misma persona, si puede, cuando esté corregido.
5. Agradece la ayuda y, si la persona quiere, cita su nombre en los créditos.
