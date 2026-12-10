# Matriz de requisitos

Esta matriz recoge los requisitos del encargo original (`adjuntos/04_SUPERPROMPT_IA.txt`, apartados «Alcance obligatorio de la versión completa», «Contrato de accesibilidad», «IA y red» y «Validación») y dice, para cada uno, en qué estado está y dónde está la prueba.

Estado a 9 de diciembre de 2026, versión 1.3.0. Las pruebas automáticas de `pruebas/` pasan con Python 3.15.0 en Windows 11 (`probar.bat`); la 1.3.0 añade `pruebas/test_novedades_13.py`. Además están las herramientas de comprobación de `herramientas/` (juego automático de la campaña y los mapas, recorrido de todas las pantallas en español e inglés, resolución de los tutoriales, prueba de los generadores y prueba de red con varios clientes), que se vuelven a pasar tras cada cambio grande. No se han vuelto a pasar con la 1.3.0. Estos fueron los resultados de una ejecución durante el desarrollo de la 1.1.0:

- `recorrer_pantallas.py`: en español, 67 pantallas y 469 opciones; en inglés, 69 pantallas y 483 opciones; 0 errores.
- `resolver_tutoriales.py`: 7 de 7 tutoriales completados.
- `probar_generadores.py`: 30 mapas sin problemas y 15 misiones sin errores.
- `probar_red.py`: 4 clientes contra un servidor dedicado; la reconexión recupera el mismo soldado; instantáneas cada 69 ms de media (p95 74 ms); 0 errores.
- `jugar_automatico.py --todo`: los 6 mapas terminan en conquista con ganadores repartidos; el bot en el puesto del jugador completó 5 de las 8 misiones en los primeros 25 minutos; paso de simulación p95 entre 1 y 7 ms.

## Cómo leer los estados

- **Implementado**: el código existe y se usa en el juego; no tiene una prueba automática propia.
- **Probado automáticamente**: implementado y cubierto por una prueba de `pruebas/` (se cita su nombre).
- **Pendiente de prueba humana**: implementado, pero falta comprobarlo con personas ciegas jugando, o con oído humano en el caso del audio. Las pruebas automáticas no demuestran que algo se entienda o se oiga bien.
- **Parcial**: hay una parte hecha y otra no; se explica cuál.
- **Pendiente**: no está hecho.

## Lo que no se ha hecho todavía

Para que no haya dudas, antes del detalle:

- No se han hecho sesiones con jugadores ciegos, ni de la partida completa ni de cada clase de vehículo.
- No se ha validado de forma perceptiva el HRTF (ocho azimuts, tres elevaciones, distancias, giro del oyente, oclusión) con personas: existe el laboratorio para hacerlo, pero no hay resultados humanos registrados.
- No se han hecho pruebas de red con latencia y pérdida simuladas (50, 100 y 150 ms; 1 y 3 % de pérdida) ni con dos equipos reales. Las pruebas de red usan el mismo equipo por TCP local: `test_servidor_y_cliente` y `herramientas/probar_red.py` (servidor dedicado y cuatro clientes).
- No se ha medido una partida de 64 combatientes.
- No se ha perfilado una partida de 30 minutos con 32 combatientes. Lo que sí se midió: una partida de solo bots, 32 combatientes, durante 4 minutos, en el equipo de desarrollo, dio un tiempo por paso de simulación de unos 9 ms de mediana (p50), 26 ms en el percentil 95 y 41 ms en el 99. El paso objetivo es de 33 ms (30 pasos por segundo), así que el p99 lo supera de vez en cuando. No se midieron memoria ni cortes de audio.
- No se ha probado el juego con mandos reales: el soporte de mando está probado con un mando simulado (`pruebas/test_mando.py`).
- No se ha comprobado el ejecutable en un Windows limpio sin Python ni en rutas con espacios, más allá de la prueba automática del servidor compilado que hace `compilar.py`.

## Alcance obligatorio

### R1. Modos y ciclo de partida

- **R1.1 Entrenamiento**. Probado automáticamente en parte. Evidencia: `juego/simulacion/modos.py` (clase `Entrenamiento`, dianas que se levantan), `juego/interfaz/tutoriales.py`; prueba `test_tutoriales_definidos` (pruebas/test_interfaz.py). Pendiente de prueba humana.
- **R1.2 Conquista por puntos y tickets**. Probado automáticamente. Evidencia: `modos.py` (`Conquista`, `paso_banderas`, sangrado); pruebas `test_captura_de_bandera`, `test_daño_muerte_y_ticket` y `test_partida_con_bots_termina` (pruebas/test_simulacion.py).
- **R1.3 Combate por equipos**. Implementado. Evidencia: `modos.py` (`CombateEquipos`). Sin prueba propia.
- **R1.4 Selección de equipo, clase y aparición**. Probado automáticamente. Evidencia: `MenuPartidaRapida` (pantallas.py), `MenuAparicion` (pantallas_partida.py), `Simulacion.puntos_aparicion` y `aparecer`; prueba `test_aparecer_y_clase`.
- **R1.5 Muerte, reaparición, final de partida y marcador consultable**. Probado automáticamente. Evidencia: `REAPARICION_MIN`, `PantallaFin`, `mostrar_marcador`, teclas M y Mayúsculas + M; pruebas `test_daño_muerte_y_ticket`, `test_partida_con_bots_termina` y `test_menu_principal_y_partida`.
- **R1.7 Campañas con historia** (añadido). Implementado: tres campañas originales de siete misiones y, desde la 1.3.0, diez campañas históricas de los dos bandos (ver R9.6), con narración, personajes, desbloqueo en orden, progreso y medallas (`juego/simulacion/campanas.py`, `juego/interfaz/pantallas_campana.py`, `data/campanas`). Pendiente de prueba humana; narraciones grabadas solo en parte.
- **R1.8 Sigilo y francotiradores** (añadido). Implementado: hora y tiempo en la percepción, ruido, guardias y alarma, cuchillo, silenciador, cargas, clase Comando y objetivos `sigilo`, `eliminar_oficial`, `rescatar`, `recoger`, `puesto_tirador`, `contener` y `contrafrancotirador` (`modos.py`). Pendiente de prueba humana.
- **R1.6 Misiones** (añadido al alcance). Probado automáticamente. Evidencia: `modos.Mision`, `generador_misiones.py`, campaña en `data/misiones`; pruebas `test_mision_objetivos_en_orden`, `test_plantillas_validas`, `test_campana_de_serie_valida` y `test_guardar_y_listar` (pruebas/test_misiones.py).

### R2. Cinco clases y sus reglas

- **R2.1 Asalto, reconocimiento, médico, ingeniero y antitanque** (y comando desde la 1.2.0). Probado automáticamente. Evidencia: `data/datos/clases.json`; prueba `test_cinco_clases_y_diez_arquetipos`.
- **R2.2 Daños, munición y recarga**. Probado automáticamente. Evidencia: `armas_sim.py`; pruebas `test_disparo_gasta_municion_y_recarga`, `test_daño_muerte_y_ticket` y `test_sin_fuego_amigo`.
- **R2.3 Ayuda médica, reparación, minas y abastecimiento**. Implementado. Evidencia: `armas_sim._herramienta`, `_colocar_mina`, `paso_minas`; `Simulacion._reabastecer`. Sin prueba automática propia. Tarea: añadir pruebas de curar, reparar, abastecer y mina contra vehículo.

### R3. Diez arquetipos de equipo y emplazamientos

- **R3.1 Fusil, subfusil, ametralladora, precisión, pistola, granada, antitanque, mina, reparación y botiquín**. Probado automáticamente. Evidencia: `data/datos/armas.json` (campo `arquetipo`); prueba `test_cinco_clases_y_diez_arquetipos`.
- **R3.2 Emplazamientos de artillería y antiaéreos** (y nido de ametralladora). Implementado. Evidencia: `data/datos/vehiculos.json` (`artilleria`, `antiaereo`, `ametralladora_fija`), tiro indirecto y espoleta de proximidad en `armas_sim.py`; paso de artillería en el tutorial «Vehículos terrestres y emplazamientos». Sin prueba automática propia.

### R4. Vehículos

- **R4.1 Jeep, transporte blindado, tanque, caza, bombardero, lancha, buque y portaaviones**. Probado automáticamente que existen y están completos. Evidencia: `vehiculos.json`; prueba `test_vehiculos_obligatorios`.
- **R4.2 Asientos, entrada y salida**. Probado automáticamente. Evidencia: `Simulacion._usar`, `_subir`, `bajar`, acción `asiento`; prueba `test_asiento_no_se_comparte`.
- **R4.3 Movimiento terrestre**. Probado automáticamente en parte. Evidencia: `vehiculos_fisica.py`; prueba `test_jeep_avanza`. Las orugas y las pendientes no tienen prueba propia.
- **R4.4 Armas, daños, reparación y reposición**. Implementado. Evidencia: armas de asiento, blindaje en `armas_sim.py`, `_reiniciar` en `vehiculos_fisica.py`, rearme en la base. Sin prueba propia.
- **R4.5 Vuelo real, despegue y aterrizaje**. Probado automáticamente el despegue. Evidencia: `_paso_aire` en `vehiculos_fisica.py`; prueba `test_avion_despega`. Aterrizaje y pérdida: implementados, sin prueba propia. Pendiente de prueba humana.
- **R4.6 Paracaídas**. Probado automáticamente. Evidencia: `Simulacion._abrir_paracaidas`; prueba `test_salto_en_paracaidas`.
- **R4.7 Barcos: calado, varada y desembarco**. Implementado. Evidencia: `vehiculos_fisica.py` (agua y varada), tutorial «Desembarco y barcos». Sin prueba automática propia.
- **R4.8 Portaaviones o base naval funcional**. Implementado. Evidencia: generador (`naval_A`, cubierta como plataforma), `Simulacion._base_perdida`. Sin prueba automática propia.

### R5. Cuatro mapas originales

- **R5.1 Pueblo y campo, desierto, costa e islas, puerto**. Probado automáticamente. Evidencia: `data/mapas` (cinco mapas de combate y uno de instrucción); pruebas `test_cuatro_biomas_obligatorios` y `test_mapas_de_serie_completos` (pruebas/test_mundo.py).
- **R5.2 Geometría 3D, desniveles, interiores y superficies**. Probado automáticamente en parte. Evidencia: `juego/mundo/mapa.py` y `generador.py`; prueba `test_vision_y_edificios`.
- **R5.3 Navegación y posiciones de aparición válidas**. Probado automáticamente en parte. Evidencia: `navegacion.py`, `generador.apariciones`; pruebas `test_ruta_a_pie_llega` y `test_mapas_de_serie_completos`.
- **R5.4 Zonas acústicas**. Implementado. Evidencia: zonas con `ambiente` en `mapa.py`, ambientes y oclusión en `audio_mundo.py`. Pendiente de prueba humana.
- **R5.5 Generación determinista** (añadido). Probado automáticamente. Prueba `test_generacion_determinista` y `test_validar_ficha`.

### R6. Bots, servidor dedicado, incorporación y reconexión

- **R6.1 Bots que combaten, capturan, cooperan por clase y usan vehículos**. Probado automáticamente que una partida solo de bots termina. Evidencia: `juego/ia/bots.py`; prueba `test_partida_con_bots_termina`. El uso de vehículos y la cooperación no tienen prueba propia.
- **R6.2 Juego sin conexión completo**. Probado automáticamente en parte. Prueba `test_menu_principal_y_partida`. Pendiente de prueba humana.
- **R6.3 Servidor dedicado autoritativo para LAN e Internet**. Probado automáticamente con TCP local. Evidencia: `juego/red/servidor.py`, `servidor_main.py`, prueba del ejecutable compilado en `compilar.py`; prueba `test_servidor_y_cliente` (pruebas/test_red.py). Pendiente: dos equipos reales.
- **R6.4 Incorporación a partida empezada y reconexión**. Implementado. Evidencia: token de reconexión de dos minutos en `servidor.py` y seis reintentos en `fuente.FuenteRemota._reconectar`. Probado con `herramientas/probar_red.py`: un cliente se desconecta de golpe y, al volver con su token, recupera el mismo soldado. Sin prueba de pytest propia.

### R7. Carga: 32 combatientes

- **R7.1 32 combatientes entre jugadores y bots**. Parcial. La partida rápida admite hasta 32 por equipo y el servidor 32 personas. Medido: 32 bots, 4 minutos, paso de simulación p50 de unos 9 ms, p95 de 26 ms y p99 de 41 ms en el equipo de desarrollo. En las partidas aceleradas de `jugar_automatico.py` (mapas de serie, bots), el p95 del paso quedó entre 1 y 7 ms. Pendiente: 30 minutos con 32 combatientes en tiempo real, memoria, cortes de audio y hardware declarado.
- **R7.2 64 combatientes**. Pendiente: no medido. Desde la 1.2.0 la partida rápida permite hasta 64 por equipo (128 combatientes) y avisa de que hace falta un ordenador potente; no se afirma que funcione bien.

### R8. Servicios del juego

- **R8.1 Radio por menú**. Implementado. Evidencia: `RADIO` en `juego/interfaz/juego.py`, `menu_radio`, `Simulacion.radio`.
- **R8.2 Escuadras y órdenes a bots**. Implementado. Evidencia: `ORDENES`, `menu_ordenes`, `orden` de los bots en `bots.py`. Sin prueba propia.
- **R8.3 Chat de texto accesible**. Implementado. Evidencia: F9 y F10, `EntradaTexto`, mensaje `chat` del protocolo con `texto_seguro` y límite de uno por segundo.
- **R8.4 Perfiles**. Implementado. Evidencia: sección `perfil` de `config.py`, `mostrar_perfil`, `PantallaFin._registrar_perfil`. Desde la 1.3.0 hay además perfiles de jugador (conjuntos de opciones): ver R9.10.
- **R8.5 Configuración persistente**. Probado automáticamente. Evidencia: `juego/nucleo/config.py`; pruebas `test_config_corrupta_se_recupera` y `test_config_descarta_tipos_malos` (pruebas/test_nucleo.py).
- **R8.6 Remapeo de teclas**. Probado automáticamente que no hay choques de fábrica. Evidencia: `teclado.py` (`asignar`, `conflictos`, `de_fabrica`), `MenuTeclas` y `CapturaTecla`; prueba `test_teclas_sin_choques`.
- **R8.6b Mando de juego** (añadido). Implementado y probado con un mando simulado. Desde la 1.2.0 con paridad completa: toda acción del teclado se alcanza con un botón, con Vista y botón o con la lista de todas las acciones (Vista y L3), y también se escribe texto y se explora el mapa con el mando. Evidencia: `juego/interfaz/mando.py` (asignación por contexto `POR_DEFECTO`, segunda capa con Vista, nombres por fabricante, zona muerta, sensibilidad, eje invertido, vibración), `MenuMando`, `MenuBotones` y `PruebaMando` en `pantallas.py`; pruebas `test_menus_con_mando` y `test_partida_con_mando` (pruebas/test_mando.py). Pendiente: probar con mandos reales de Xbox, PlayStation y Nintendo.
- **R8.7 Calibración sonora**. Implementado. Evidencia: `MenuLaboratorio` y `PruebaDireccion` en `pantallas.py`. Pendiente de prueba humana.
- **R8.8 Tutoriales**. Probado automáticamente que están bien definidos. Evidencia: `tutoriales.py`; prueba `test_tutoriales_definidos`. Pendiente de prueba humana.
- **R8.9 Manual**. Hecho. El editor de contenidos tiene su propio manual (`data/docs/editor.html`). Evidencia: `data/docs/manual.html`, `teclas.html` (generado del registro de acciones), `packs.html`, `generadores.html`, `novedades.html`.
- **R8.10 Distribución portable**. Implementado. Evidencia: `setup_cx.py`, `herramientas/compilar.py` (incluye runtimes de Visual C++ y prueba el servidor compilado). Pendiente: prueba en un Windows limpio.

### R9. Ampliaciones de la 1.3.0

Requisitos añadidos al alcance en la 1.3.0. Ninguno tiene todavía prueba humana.

- **R9.1 Ejércitos reales con su arsenal**. Probado automáticamente. Siete ejércitos de la Segunda Guerra Mundial (Estados Unidos, Cuerpo de Marines, Reino Unido y Commonwealth, Unión Soviética, Alemania, Japón e Italia) y seis de Vietnam (Estados Unidos, Vietnam del Sur, Australia y Nueva Zelanda, Vietnam del Norte, Viet Cong y Unión Francesa). Unas 180 armas y 140 vehículos históricos, cada uno con su clave de sonido. Evidencia: `data/datos/naciones.json`, `armas.json`, `vehiculos.json`, `datos.variantes_arma`, `vehiculo_nacional`, `herramientas/datos_segunda_guerra.py` y `datos_vietnam.py`; pruebas `test_cada_nacion_tiene_sus_armas_y_vehiculos` y `test_soldados_y_vehiculos_de_su_nacion`.
- **R9.2 Clase Apoyo y armas nuevas**. Implementado. Clase `apoyo` (ametralladora de cinta, que solo es precisa agachado o tumbado, y mortero). Escopeta con perdigones, lanzallamas (`armas_sim.llamarada`), mortero que busca solo la distancia (`_disparar_mortero`), lanzagranadas, mina direccional, trampas de estacas (`_mina_antipersona`), fusiles antitanque y el «ping» del Garand (`sonido_vacio`). Sin prueba propia salvo el napalm.
- **R9.3 Vietnam: helicópteros, reactores, napalm, túneles y patrulleras**. Probado automáticamente en parte. Helicóptero de transporte (punto de aparición, aterriza en cualquier claro llano) y de ataque (`vehiculos_fisica._paso_helicoptero`), reactores, napalm que deja un incendio (`Simulacion.incendios`, `armas_sim.paso_incendios`), entradas de túnel como puntos de aparición que se derrumban con explosiones (`_crear_tuneles`, `derrumbar_tuneles`), patrulleras fluviales. Pruebas `test_helicoptero_despega_vuela_y_aterriza` y `test_napalm_incendia_y_quema`. Túneles sin prueba propia.
- **R9.4 Paisajes del generador**. Probado automáticamente en parte. Ocho paisajes (nieve, ruinas, selva, volcán, bocage, estepa, montaña y trópico) con relieve, vegetación, suelos, ambiente y reverberación propios (`generador.PAISAJES`, `mapa.SUPERFICIES` 10 a 13, `motor.ENTORNOS`). Se eligen también en el generador de mapas del juego, con los ejércitos de cada bando y los helipuertos (`pantallas_generadores.GeneradorMapas`). La ficha admite además `ambiente`, `pasos` y `portaaviones`. Prueba indirecta: `test_mapas_historicos_generan_y_banderas_en_orden`. Reverberación pendiente de prueba humana.
- **R9.5 Batallas históricas**. Probado automáticamente. 43 mapas con lugares reales (30 de la Segunda Guerra Mundial y 13 de Vietnam) en Jugar, «Batallas históricas»; la partida rápida elige guerra y ejército de cada bando. Evidencia: `herramientas/crear_mapas_historicos.py`, `MenuPartidaRapida(historicas=True)`, `partida.poner_naciones`; prueba `test_mapas_historicos_generan_y_banderas_en_orden`.
- **R9.6 Campañas de los dos bandos**. Implementado. Diez campañas nuevas (seis de la Segunda Guerra Mundial y cuatro de Vietnam, 103 misiones) y menú de campañas agrupado por guerra (`MenuCampanas.GRUPOS`). Narración grabada en español y en inglés (`generar_voces.py --narrador`). El guion admite `nombres_objetivos`.
- **R9.7 Plantillas de misión nuevas**. Implementado. `emboscada`, `helitransporte`, `evacuacion` y `tuneles` en `generador_misiones.PLANTILLAS`. Cubiertas por `test_plantillas_validas`.
- **R9.8 IA enemiga configurable**. Probado automáticamente. Campo de visión, detección gradual, oído, memoria, puntería que se afina, coberturas, supresión, moral, retirada, carga banzai y doctrina por ejército; reglas justas para quien juega por el oído (gracia al reaparecer, disparo de aviso, tiradores limitados). Evidencia: `juego/ia/tactica.py`, `bots.py`, `datos.perfil_ia`, `data/datos/ia.json`, Opciones, «El enemigo»; prueba `test_ia_configurable_por_dificultad_y_doctrina`. Los cinco niveles (fácil = recluta, normal = regular, difícil = veterano, élite y personalizado) se eligen en todos los menús de dificultad. De la doctrina se usan también `emboscada` y `ataque_nocturno`. Parcial: otras claves de doctrina no las usa el código todavía y el ajuste dinámico está desactivado (ver `continuidad.md`).
- **R9.9 Pelotón: cambiar de soldado y formación**. Probado automáticamente. `Simulacion.cambiar_soldado`, acción `cambiar_soldado` (Mayúsculas + U; Vista + Y en el mando), «Tomar el control de un compañero» en el menú de aparición; formación en cuña (`_hueco_formacion` en `bots.py`). Prueba `test_cambio_de_soldado_en_el_peloton`.
- **R9.10 Perfiles de jugador y opciones de accesibilidad**. Implementado. Doce perfiles y siete complementos (`data/datos/perfiles.json`, `juego/nucleo/perfiles.py`, `MenuPerfiles`), elegidos la primera vez y en Opciones. Opciones nuevas de avisos, controles, pantalla, tono de señales y contenido suave. Prueba `test_perfiles_de_jugador`. Opciones, Mando tiene ya vibración como aviso (daño con su lado, granada, balas que pasan, vida baja y bandera capturada), vibración direccional y su fuerza, cruceta para andar, intercambio de palancas, umbral de gatillos, modificador pegajoso y varios mandos. Implementadas también todas las opciones que proponía el informe: equilibrio, ecualización, rango dinámico, alertas, lado en mono, retraso por distancia, mezcla simplificada, lenguaje sencillo, braille, unidades y formato de dirección, asistencia de navegación (Control + V), disparo automático, pausa automática, protección contra caídas, recogida automática, radar periódico, retardo de aceptación, repetición de teclas, modificadores pegajosos, esquemas de teclado y de mando, curva de la palanca, indicador de sonidos, mapa visual y sin destellos. El perfil pasa a «Personalizado» al cambiar una opción suelta. Pendiente de prueba con las personas destinatarias.
- **R9.11 Mods**. Implementado. Menú Mods para activar, desactivar y leer cada mod; datos, mapas, misiones, campañas, sonidos, packs, música, voces e idiomas por capas (`juego/nucleo/mods.py`). Diez mods de ejemplo terminados en `data/mods`, cada uno con `LEEME.txt` y `LEEME_en.txt`. Ejércitos con `copia`, clases de mods limitadas con `naciones` y `crear_campanas.py --mod` con el mod desactivado. Sin prueba propia del menú.
- **R9.12 Sonido y música**. Implementado. El pack de grabaciones reales es el de fábrica; respaldo por sonido y sonidos opcionales en el catálogo; música por época (`<circunstancia>_<época>`: la de la Segunda Guerra Mundial se suma a la de serie y la de otras épocas la sustituye) y partituras JSON. Pendiente de prueba humana.
- **R9.13 Arsenal**. Implementado. Aprender y ayuda, «Arsenal»: armas y vehículos de cada ejército con sus datos y su sonido (`MenuArsenal`).

## Contrato de accesibilidad

- **A1 Las pantallas anuncian título, control, valor y cambios**. Implementado. Evidencia: `Menu.al_entrar`, `anunciar`, `Opcion.texto_completo` (menus.py). Prueba indirecta: `test_menu_principal_y_partida` y `test_generador_de_mapas_robot`.
- **A2 Orden de foco, Escape, letras sin conflictos y restauración del foco**. Implementado. Los menús del juego son listas lineales con Escape y salto por letra, y todos terminan con la opción «Volver», salvo el principal, las preguntas de sí o no y los que tienen su propia salida (pausa, aparición, resultados y aviso de actualización); se pueden hacer cíclicos (Opciones, General, «Menús cíclicos»); al volver a un menú se anuncia la opción en la que estaba. La posición («3 de 8») se puede quitar en Opciones, General. `recorrer_pantallas.py` comprueba que cada menú acaba en «Volver» y que Escape vuelve a la pantalla anterior. Las letras de acceso y la restauración del foco del editor wxPython son responsabilidad del editor (`editor/accesibilidad/revision_teclado.py`).
- **A3 Ayuda F1 y contextual Ctrl+H**. Parcial. En el juego, F1 da la ayuda de la opción y, en partida, la de las teclas del contexto. Control + H solo existe en el editor; en el juego no hace falta porque F1 ya es contextual.
- **A4 Manual de teclas generado o contrastado con el registro real**. Hecho. La ayuda F1, la lista de teclas del juego y `data/docs/teclas.html` salen de `juego/interfaz/teclado.py`.
- **A5 Lector activo primero, voz del sistema como alternativa, sin duplicar**. Implementado. Evidencia: `voz.abrir_salida` (accessible_output2 automático o SAPI 5 forzado). Pendiente de prueba humana con NVDA, JAWS y Narrador.
- **A6 Cola con prioridad, interrupción, caducidad, repetición y silenciamiento; no hablar cada fotograma**. Probado automáticamente prioridad y caducidad (`test_voz_prioridad_y_caducidad`). Repetición con F2 e historial. Silenciamiento: Control izquierdo o derecho calla la voz al momento (acción `callar`), y el nivel de detalle «poco» quita avisos menores.
- **A7 Navegación por siguiente punto transitable, con consulta separada del rumbo directo**. Implementado. Evidencia: `ayudas.Baliza.siguiente`, teclas V y Mayúsculas + V. Prueba relacionada: `test_ruta_a_pie_llega`.
- **A8 Anunciar obstáculos, escalones, puertas, agua, caídas, plantas y cambios de región**. Implementado. Evidencia: `ayudas.escaner`, `ayudas.proximidad`, `_puertas_y_escaleras` y `_orientacion_automatica` en juego.py, evento `bloqueado`.
- **A9 Detectar atasco y recalcular sin oscilación**. Implementado. La baliza recalcula cada 4 segundos y al apartarse más de 80 metros, los choques se anuncian con su motivo y, a pie, tras 2,5 segundos intentando avanzar sin moverse se avisa «No avanzas...» (`_orientacion_automatica` en juego.py). Pendiente de prueba humana.
- **A10 Sonidos distinguibles para aliados, enemigos, objetivos y peligros**. Implementado. Evidencia: señales `radar_aliado`, `radar_enemigo`, `radar_vehiculo`, `radar_bandera`, `granada_aviso`, `peligro` en `data/sonidos/catalogo.json`; pruebas `test_senales_de_navegacion_sintetizadas` y `test_sonidos_pedidos_existen` (pruebas/test_contenido.py). Pendiente de prueba humana.
- **A11 La ayuda de puntería no revela información oculta; el servidor define la percepción**. Implementado. Evidencia: `PantallaJuego._candidatos` usa solo soldados `detectado`; `instantanea.visible` y `Simulacion._percepcion` deciden qué llega al cliente.
- **A12 Puntería por teclado con ayudas graduables, sin depender del ratón**. Implementado. Cuatro niveles en Opciones (`juego.asistencia_punteria`). Desde la 1.2.0, además, Mayúsculas + T gira hacia el último atacante, Mayúsculas + H repasa los sonidos importantes recientes desde donde sonaron y «Velocidad del juego» (0,5, 0,75 o 1, sin conexión) da más tiempo para reaccionar.
- **A13 Ayudas de vehículos terrestres: movimiento, rumbo, torreta, obstáculos y asientos**. Implementado. Tecla I, sensor de proximidad, anuncio de asiento y armas.
- **A14 Ayudas de aviones: altitud, rumbo, alabeo, cabeceo, velocidad, pérdida, proximidad y guiado de pista**. Implementado. `_ayudas_vuelo`, `_guia_pista`, `_asistente_vuelo` y `_aterrizaje_automatico` (aproximación, aterrizaje y frenada automáticos en pistas y portaaviones con el asistente y la baliza en una pista). El tutorial de aviación lo cubre (`resolver_tutoriales.py`: completado). Pendiente de prueba humana.
- **A15 Ayudas navales: costa, profundidad, rumbo, puestos y desembarco**. Implementado. Sonda, profundidad en la tecla I, aviso de poco fondo, varada.
- **A16 Prácticas guiadas para todo lo anterior**. Implementado. Tutoriales de terrestres, aviación y desembarco.
- **A17 Mezcla con buses, limitación de picos, rango dinámico ajustable y prioridad de amenazas**. Parcial. Hay buses con volumen propio, fuentes reservadas para la orientación, prioridad por categoría y atenuación al hablar. No hay un limitador de picos ni un control de rango dinámico en la mezcla en tiempo real.
- **A17b Realismo sonoro** (añadido). Implementado: retraso por la velocidad del sonido (343 m/s) en disparos y explosiones a más de 60 metros, versiones lejanas de disparos y explosiones, casquillos, cerrojo, rebotes, metralla, arranque de motor, pasada de avión, sirena antiaérea y respiración (`juego/interfaz/audio_mundo.py`); los sonidos que pide el código existen en el catálogo (`test_sonidos_pedidos_existen`). Pendiente de prueba humana.
- **A18 HRTF probada en azimut y elevación, apoyos verbales y calibración; no confundir paneo con 3D**. Parcial. OpenAL Soft con HRTF, motor estéreo de respaldo claramente separado, apoyo verbal de dirección y laboratorio. Pendiente: validación perceptiva con personas.

## IA y red

- **I1 Bots con percepción limitada, memoria y presupuesto de CPU**. Implementado. Los bots deciden unas cuatro veces por segundo y solo atacan lo que ven o lo marcado por su equipo.
- **I2 Servidor que valida movimiento, daño, munición, cadencia, captura, tickets y asientos**. Implementado; probado en parte por las pruebas de simulación, que son el mismo código.
- **I3 Protocolo versionado, con límites de tamaño y frecuencia, sin pickle**. Probado automáticamente. Pruebas `test_protocolo_rechaza_basura` y `test_entrada_desde_dict_limita`; `test_servidor_y_cliente` manda basura y comprueba que el servidor sigue vivo.
- **I4 Pérdida y reordenación**. Implementado por TCP (fiable y ordenado). Pendiente: pruebas con latencia y pérdida simuladas.
- **I5 Predicción, reconciliación e interpolación**. Parcial. El cliente aplica su propio giro al momento y lo corrige si se desvía del servidor; no hay predicción del movimiento ni interpolación de entidades remotas. Las instantáneas llegan 15 veces por segundo.
- **I6 No distribuir información secreta**. Implementado. `instantanea.py` no manda posiciones de enemigos ocultos y filtra los eventos privados y de equipo.

## Validación

- **V1 Pruebas unitarias de capturas, tickets, daños, munición, cambio de clase, vehículos, asientos, rutas, voz, persistencia y protocolo**. Probado automáticamente (más de 118 pruebas, contando las del editor, las del mando y las de contenido).
- **V2 Pruebas de integración y partidas completas con semillas**. Probado automáticamente: `test_partida_con_bots_termina`, `test_menu_principal_y_partida`, `test_servidor_y_cliente`, y las herramientas `jugar_automatico.py` (campaña y mapas completos), `recorrer_pantallas.py`, `resolver_tutoriales.py` y `probar_generadores.py`, con los resultados de arriba.
- **V3 Pruebas de audio con 8 azimuts, 3 elevaciones, distancias, giro, oclusión y varias fuentes, con resultados humanos**. Pendiente de prueba humana. El laboratorio permite hacerlas.
- **V4 Pruebas de NVDA y voz alternativa, cambio de foco, remapeo y recuperación de dispositivo**. Pendiente de prueba humana (el remapeo tiene prueba automática de choques).
- **V5 Sesiones con personas ciegas por clase de vehículo y partida completa**. Pendiente.
- **V6 Perfil de 32 combatientes durante 30 minutos con p95 y p99, memoria y cortes de audio**. Parcial: solo la medición de 4 minutos descrita arriba.
- **V7 Pruebas de red con 50, 100 y 150 ms de RTT, 1 y 3 % de pérdida, desconexión, entrada tardía y mensajes inválidos**. Parcial: mensajes inválidos, exceso de mensajes, desconexión brusca y vuelta con el mismo soldado probados (`test_servidor_y_cliente`, `probar_red.py`); latencia y pérdida simuladas, pendientes.
- **V8 Colisión continua para vehículos rápidos**. Implementado como mitigación: los aviones comprueban el choque con un rayo entre la posición anterior y la nueva.
- **V9 Empaquetado: DLL, HRTF, rutas con espacios, recursos, licencias y ejecución sin Python**. Parcial: `compilar.py` empaqueta DLL, licencias y datos, y arranca el servidor compilado. Pendiente: Windows limpio y rutas con espacios.
