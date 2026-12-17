"""Configuración persistente del juego en data/config/opciones.json.

- Valores por defecto en el código (``POR_DEFECTO``); el archivo solo guarda lo que el jugador ha cambiado o todo, da igual:
  al cargar se completan las claves nuevas y se descartan valores de tipo incorrecto.
- Escritura atómica (archivo temporal y ``os.replace``) con copia ``.bak`` de la anterior.
- Si el archivo está corrupto se aparta como ``opciones.corrupto.json`` y se recupera la copia; si tampoco vale, de fábrica.
- Versión del formato en ``_version`` y migraciones de claves renombradas en ``MIGRACIONES``.
- Claves con punto: ``cfg.obtener("audio.volumen_general")``.
"""
from __future__ import annotations

import copy
import json
import os
import threading

from . import cifrado, registro, rutas

VERSION_FORMATO = 1
log = registro.log("config")

POR_DEFECTO: dict = {
	"general": {
		"recursos_comprobados": "",       # 1.4.9: la versión cuyos recursos ya se compararon con su lista (juego/servicios/recursos.py)
		"idioma": "auto",                 # «auto»: el de Windows si está traducido (cualquier español, en español); si no, inglés
		"nombre_jugador": "Soldado",
		"detalle_voz": "normal",          # mucho, normal o poco
		"posicion_menus": True,           # decir «3 de 8» en los menús
		"menus_ciclicos": False,          # tras el último elemento de un menú, volver al primero
		"voz_sapi": False,                # forzar la voz de Windows aunque haya lector de pantalla
		"velocidad_sapi": 0,
		"ritmo_lector": "rapido",         # cuánto espera el juego a que el lector acabe un mensaje: lento, normal, rapido, muy_rapido
		"comprobar_actualizaciones": True,
		"fuente_actualizaciones": "servidor",  # servidor, github, ambas o personalizada
		"url_actualizaciones": "",        # la dirección personalizada (solo con la fuente «personalizada»)
		"primera_vez": True,
		"registro_pruebas": False,       # registro anónimo de eventos para probadores (data/logs/pruebas_*.jsonl)
		"contenido_suave": False,         # sin gritos de dolor ni sonidos crudos

		"perfil_activo": "personalizado", # el perfil de jugador elegido (data/datos/perfiles.json)
	},
	"audio": {
		"impactos_lejanos_propios": True, # 1.4.7: oír dónde pega tu bala aunque caiga lejos
		"motor": "auto",                  # auto, openal (HRTF) o estereo
		"hrtf": True,
		"volumen_general": 1.0,           # 1.4.4: puede pasar del 100 % (hasta 400 %); antes, 0.9
		"volumen_efectos": 1.0,
		"volumen_ambiente": 0.6,
		"volumen_vehiculos": 0.8,
		"volumen_navegacion": 1.0,
		"volumen_interfaz": 0.8,
		"volumen_musica": 0.45,
		"musica_activa": True,
		"pack_sonidos": "real_cc0",       # las grabaciones reales; «serie» son los sonidos generados
		"pack_revisado_13": True,         # ya se pasó al pack real por defecto de la 1.3.0
		"volumen_revisado_144": True,     # ya se subieron los volúmenes de fábrica de la 1.4.4
		"alcance": "normal",              # 1.4.4: realista, normal o lejos: desde dónde se oyen armas y vehículos
		"salida_3d": "auto",              # 1.4.4: auto, directa o juego (el HRTF lo calcula el juego y sale por SDL)

		"atenuar_al_hablar": True,
		"apoyo_verbal_direccion": False,  # decir también «a tu izquierda» en los avisos de amenaza
		"mono": False,
		"oclusion": True,
		"tono_senales": 1.0,              # tono de las señales de navegación (menos de 1: más graves, para pérdida de agudos)
		"atenuacion_voz": 0.25,           # cuánto bajan los efectos mientras habla la voz (0 nada, 1 silencio); 1.4.4: antes 0.5
		"balance": 0.0,                   # de -1 (todo a la izquierda) a 1 (todo a la derecha)
		"ecualizacion": "plana",          # plana, realzar_agudos o suavizar_agudos
		"realce_db": 6.0,                 # cuánto realza o suaviza los agudos (2 a 6 kHz), de 0 a 12 dB
		"lado_en_mono": "tono",           # con sonido mono, cómo se marca el lado de una amenaza: nada, tono o voz
		"rango_dinamico": "normal",       # completo, normal, reducido o nocturno (compresión de la mezcla)
		"retraso_por_distancia": True,    # el sonido lejano llega más tarde (velocidad del sonido)
		"tomas_variadas_armas": False,    # 1.4.1: cada arma suena siempre con su toma principal; True: alterna tomas de la misma grabación
		"simplificar_mezcla": False,      # en combate baja el ambiente y la música
		"volumen_alertas": 1.0,           # granadas, balas que pasan, daño y peligro
		"volumen_voz_chat": 1.0,          # 1.4.0: chat de voz de los demás jugadores
		"volumen_chat_texto": 0.9,        # 1.4.0: mensajes del chat leídos con voz

		"voces": True,                    # voces grabadas de radio, gritos y mando
		"leer_radio": False,              # además de la voz grabada, leer el mensaje con el lector
		# 1.4.0, mezcla y audio técnico (juego/audio/mezcla.py, propagacion.py y motor.configurar)
		"mezcla_ducking": 0.75,           # cuánto baja lo menos importante cuando suena lo crítico (0 a 1)
		"mezcla_limitador": True,         # limitador de picos en la salida
		"hrtf_nombre": "",                # HRTF elegido en el laboratorio; vacío: el de serie de OpenAL Soft
		"realce_detras": 0.5,             # 1.4.3: lo de detrás suena más apagado, para distinguir delante y detrás (0 a 0.8)
		"realce_altura": 0.03,            # 1.4.3: tono algo más agudo arriba y más grave abajo (0 a 0.06)
		"eq_izquierdo_db": 0.0,           # agudos del oído izquierdo: positivo realza, negativo suaviza (dB)
		"eq_derecho_db": 0.0,
		"ganancia_izquierda_db": 0.0,     # volumen de cada oído (dB)
		"ganancia_derecha_db": 0.0,
		"propagacion": True,              # el sonido rodea las paredes y llega por puertas y esquinas
		"supresion_intensidad": 0.6,      # cuánto se cierra el sonido cuando te pasan balas cerca (0 desactivada)
		# 1.4.9, realismo del sonido 3D (juego/audio/motor.py, ambiente_mundo.py e interfaz/audio_mundo.py)
		"doppler": True,                  # el tono sube al acercarse y baja al alejarse (aviones, obuses, vehículos, rebotes)
		"absorcion_aire": True,           # lo lejano pierde agudos poco a poco (más con lluvia, niebla o nieve)
		"orientacion_3d": True,           # el oído sigue el cabeceo de la mira y el alabeo del avión
		"reverb_realista": True,          # eco del sitio donde está la fuente (fuera, dentro, cabina) con fundido
		"cabina": True,                   # dentro de un tanque o de un avión cerrado, lo de fuera llega apagado
		"fuentes_grandes": True,          # fuentes con tamaño (incendios, motores, costa) y bocas de fuego que apuntan
		"oclusion_materiales": True,      # lo que tapa depende del material: seto, madera, ladrillo, piedra, hormigón
		"ambientes_anclados": True,       # costa, copas, frente y lluvia en su sitio del mundo
		"fauna": True,                    # pájaros, grillos y cigarras que se callan con los disparos
		"balistica": True,                # chasquido supersónico o silbido subsónico donde pasa la bala
		"explosiones_capas": True,        # onda, metralla, cascotes y munición que estalla en los vehículos
		"detalles_armas": True,           # cadencia exacta, últimas balas, cañón caliente y casquillos según el suelo
		"detalles_vehiculos": True,       # torreta, motor que tose, sacudidas antes de la pérdida y viento del fuselaje
		"foley": True,                    # pasos en barro, roce de la ropa y cuerpo a tierra según el suelo
		"conmocion": True,                # tras una explosión grande muy cerca, el oído se apaga unos segundos
		"acufeno": False,                 # pitido suave tras la explosión (desactivado: hay quien no soporta los agudos)
		"ecos_paredes": True,             # reflexiones tempranas de las paredes cercanas (ecolocalización pasiva)
		"convolucion": True,              # eco grabado en sitios reales si hay respuestas al impulso en data/sonidos/ir
		"perfil_mezcla": "tactico",       # tactico, realista (HDR) o cintas (cintas de guerra)
		"seguimiento_cabeza": False,      # OpenTrack por UDP (127.0.0.1): girar la cabeza mueve el oído
		"cabeza_puerto": 4242,
		"cabeza_invertir": False,         # si OpenTrack manda el giro al revés
	},
	"juego": {
		"dificultad": "normal",          # facil, normal, dificil
		"asistencia_punteria": 2,         # 0 nada, 1 tono guía, 2 tono y fijar objetivo, 3 giro automático
		"tab_solo_a_tiro": False,         # 1.4.8 (foro): el tabulador solo da los enemigos a tiro de tu arma
		"retirar_ayudas": False,          # las ayudas se quitan solas, con aviso, cuando mejoras (data/datos/aprendizaje.json)
		"correr_por_defecto": False,
		"velocidad_juego": 1.0,           # partidas sin conexión: 0.5, 0.75 o 1
		"recarga_automatica": False,      # recargar solo al quedar poco en el cargador y sin disparar
		"cambio_arma_automatico": False,  # cambiar de arma al quedarse sin munición
		"radar": "completo",              # qué dice el radar (N): completo, aliados o no
		"asistencia_navegacion": 1,       # 0 consultas; 1 tecla para encarar el tramo; 2 baliza más rápida bien encarado; 3 baliza sola al objetivo
		"disparo_automatico": False,      # dispara solo con el blanco fijado (ayuda de puntería 2 o 3)
		"punteria_cono": 2.5,             # grados de margen para dar el blanco por fijado
		"punteria_fuerza": 0.5,           # cuánto sigue la mira al blanco en el nivel 3
		"distancias_exactas": True,       # «32 metros» o «cerca, media distancia, lejos»
		"pausa_automatica": "menus",      # sin conexión: no, menus o menus_y_eventos
		"proteccion_caidas": False,       # a pie, no deja caer por desniveles ni entrar en agua profunda sin insistir
		"recogida_automatica": False,     # recoger munición de los caídos al pasar
		"sonido_equipo_caidos": True,     # 1.4.11 (issue 19): el equipo de los caídos cercanos suena cada 3 s

		"invertir_cabeceo_avion": False,
		"anuncios_automaticos": True,     # avisos periódicos de altitud, velocidad, etc.
		"pasos_giro": 15,                 # grados por pulsación de giro corto
		"velocidad_giro": 120,            # grados por segundo manteniendo
		"bots_por_equipo": 12,
		"tickets": 200,
		"fuego_amigo": False,
		"daño_jugador": 1.0,              # multiplicador del daño que recibe quien juega
	},
	"red": {
		"ultimo_servidor": "127.0.0.1",
		"puerto": 27960,
		# 1.4.0: red y comunidad (juego/comunidad, juego/audio/voz_red.py, juego/interfaz/pantallas_red.py)
		"chat_voz": True,                 # oír y poder hablar por el chat de voz
		"modo_hablar": "mantener",        # mantener (pulsar para hablar) o alternar (una pulsación empieza y otra acaba)
		"codec_voz": "auto",              # auto (Opus si está), opus o adpcm
		"calidad_voz": 20,                # kbit/s de Opus
		"microfono": "",                  # nombre del dispositivo de entrada; vacío = el de Windows
		"ganancia_microfono": 1.0,
		"silenciados": [],                # nombres de jugadores silenciados
		"anunciar_hablante": True,        # decir quién empieza a hablar por la radio de escuadra
		"chat_lectura": "voces",          # lector (lector de pantalla) o voces (una voz de Windows distinta por canal)
		"voz_chat_todos": "",             # voz de Windows de cada canal; vacía = automática
		"voz_chat_equipo": "",
		"voz_chat_escuadra": "",
		"listado": "",                    # dirección del listado público de servidores; vacía = la de data/datos/red.json
		"buscar_en_red_local": True,
		"clan": "",                       # etiqueta de clan (hasta 6 letras)
		"grabar_repeticiones": True,      # grabar las partidas para volver a oírlas
		"repeticiones_guardadas": 10,
		"variantes": {},                  # arma -> variante de época elegida (solo el nombre)
	},
	"mando": {
		"activo": True,
		"nombres": "auto",                # auto, xbox, ps, nintendo o posicion
		"zona_muerta": 0.2,
		"sensibilidad": 1.0,
		"invertir_y": False,
		"invertir_avion": False,          # 1.4.5: la palanca del avión, aparte de las flechas (hacia delante baja el morro)
		"encarar_al_elegir": True,        # 1.4.5: con mando, elegir blanco con la cruceta ya te encara hacia él
		"vibracion": True,
		"asignacion": {},                 # contexto -> botón -> acción; vacío = la de serie
		"movimiento_digital": False,      # cruceta para andar y girar, sin palancas (mando adaptativo, pulsadores)
		"intercambiar_palancas": False,
		"zona_muerta_gatillos": 0.3,
		"umbral_gatillo": 0.5,            # cuánto hay que apretar el gatillo para que cuente
		"modificador_pegajoso": False,    # pulsar y soltar Vista activa la segunda capa para el siguiente botón
		"vibracion_avisos": False,        # vibración como aviso: granada, daño, vida baja, bandera
		"vibracion_direccional": False,   # el motor del lado de la amenaza vibra más
		"vibracion_entorno": True,        # 1.4.9: balas que rozan, rebotes en tu blindaje, onda expansiva y tanques cerca
		"vibracion_intensidad": 1.0,
		"varios_mandos": True,            # aceptar varios mandos a la vez (copiloto)
		"curva": "cuadratica",            # respuesta de la palanca de giro: lineal, cuadratica o suave
		"esquema": "estandar",            # estandar, zurdo, una_mano_izquierda, una_mano_derecha o digital
		"repeticion_retardo_ms": 450,     # en los menús, cuándo empieza a repetir la palanca
		"repeticion_intervalo_ms": 120,
	},
	"orientacion": {                      # 1.4.0: ayudas para saber dónde estás (juego/interfaz/orientacion.py)
		"zonas_al_entrar": True,          # decir el nombre de la zona al entrar en ella
		"bordes": True,                   # roce que sube al acercarse a un desnivel o a agua profunda
		"se_puede": True,                 # avisos de «muro bajo, se puede saltar», «zanja», «puerta»...
		"radar_categorias": ["enemigos", "aliados", "vehiculos", "objetivos"],
		"radar_alcance": 400,             # metros
		"radar_maximo": 7,                # contactos que se dicen como mucho
		"baston_alcance": 8.0,            # metros del barrido del bastón
		"escaner_alcance": 40.0,          # metros del escáner direccional
		"escaner_paso": 15,               # grados que gira el escáner con cada flecha
	},
	"combate": {                          # 1.4.0: avisos y ayudas de combate
		"te_han_visto": True,
		"te_apuntan": True,
		"cuerpo_a_tierra": True,          # «¡Cuerpo a tierra!» si la artillería o una bomba va a caer cerca
		"perder_fijacion": True,          # sonido al perder el blanco fijado
		"tono_distancia": True,           # tono que dice la distancia al blanco fijado
		"siguiente_blanco": True,         # al abatir el blanco, pasar solo al siguiente
		"narrar_muerte": "completa",      # no, breve o completa: quién, con qué, a qué distancia y desde dónde
		"heridas": True,                  # hemorragia, vendaje, heridos graves y arrastre
		"segundos_herido": 25,            # tiempo que aguanta un herido grave antes de morir
		"reparacion_realista": False,     # 1.4.11: cada pieza lleva su trabajo con la caja de herramientas
		"buscan_mandos": False,           # 1.4.11: el enemigo busca primero a los jefes de escuadra y a los de más rango
		"prisioneros": True,              # 1.4.11: los enemigos desmoralizados se pueden rendir y hacerse prisioneros
	},
	"avisos": {
		"verbosidad": {"radio": "normal", "combate": "normal", "orientacion": "normal", "objetivos": "normal"},
		"repetir_inactivo": 0,            # segundos sin tocar nada en un menú para repetir la opción; 0 = nunca
		"recordar_objetivo": 0,           # minutos; 0 = nunca. Repite el objetivo si no cambia
		"pistas_contextuales": 3,         # minutos sin avanzar para dar una pista; 0 = nunca

		"formato_direccion": "reloj",     # reloj, lados (delante a la derecha) o grados
		"municion_baja": True,            # avisar al empezar el último cargador
		"ocupantes_vehiculo": True,       # 1.4.7: decir quién sube a tu vehículo o se baja de él
		"a_tiro": True,                   # 1.4.7: decir si tu blanco elegido está al alcance de tu arma
		"umbrales_vida": [50, 25],        # porcentajes de vida que se anuncian al cruzarlos
		"descanso": 0,                    # minutos de juego para sugerir un descanso; 0 = nunca
		"intervalo_minimo": 2.0,          # segundos mínimos entre dos avisos automáticos
		"pistas": "a_veces",              # explicaciones de teclas: frecuentes, a_veces o no
		"lenguaje_sencillo": False,       # avisos más cortos: solo la primera frase
		"radar_periodico": 0,             # segundos; 0 = nunca. Lanza el radar solo
		"unidades": "metros",             # metros o pasos
		"braille": "todo",                # qué va a la línea braille: todo, breve o importante
	},
	"ia": {                               # multiplican la dificultad elegida, solo sin conexión
		"reaccion": 1.0,                  # más: el enemigo reacciona más despacio
		"precision": 1.0,                 # menos: el enemigo apunta peor
		"agresividad": 1.0,
		"flanqueo": True,                 # si el enemigo puede rodearte
		"adaptativa": False,              # ajustar puntería y reacción según cómo juegas (límites en ia.json, ajuste_dinamico)
	},
	"pantalla": {
		"tamano_letra": 30,               # de 20 a 120
		"contraste": "normal",            # normal, alto, amarillo_negro o invertido
		"completa": False,
		"subtitulos": True,               # escribir en grande lo que dice la voz
		"indicador_sonidos": False,       # flechas grandes hacia los sonidos importantes
		"mapa_visual": False,             # mapa sencillo de alto contraste en la partida
		"sin_destellos": True,            # nada parpadea en pantalla

	},
	"controles": {

		"alternar": [],                   # acciones de mantener que pasan a pulsar una vez para empezar y otra para parar
		"avance_automatico": False,       # avanzar se activa y se para con una pulsación
		"antirrebote_ms": 0,              # ignorar la misma tecla si vuelve a llegar antes de este tiempo
		"retardo_aceptacion_ms": 0,       # la tecla tiene que estar pulsada este tiempo para contar
		"repeticion_retardo_ms": 400,     # al mantener una tecla, cuándo empieza a repetirse
		"repeticion_intervalo_ms": 45,    # y cada cuánto se repite
		"modificadores_pegajosos": False, # Mayúsculas, Control y Alt se pulsan y se sueltan antes de la tecla
		"flechas_lector": False,          # dar por mantenidas las teclas que el lector reenvía sueltas (con JAWS va solo)
		"esquema_teclado": "completo",    # completo, mano_izquierda, mano_derecha o sencillo
		"confirmar_peligrosas": "doble",  # reaparecer y abandonar: doble pulsación o un menú de confirmación
	},
	"frente": {                           # 1.4.0: mando, logística, destrucción, clima y eventos (juego/simulacion/frente.py)
		"comandante_jugador": True,       # en solitario eres el comandante de tu bando (radio del comandante)
		"comandante_bots": True,          # los bots comandantes usan artillería, humo, reconocimiento...
		"logistica": True,                # camiones, puestos avanzados, obras y puntos de reunión
		"destruccion": True,              # paredes y muros que se rompen con explosivos
		"clima_dinamico": "mapa",         # mapa, siempre o nunca: el tiempo cambia durante la partida
		"campeon": True,                  # anunciar por radio al soldado con más bajas seguidas
		"secretos": True,                 # documentos y lugares históricos escondidos en los mapas
		"aniversarios": True,             # la batalla de hoy, la primera del menú
	},
	"teclas": {},                         # acción -> lista de teclas (nombres de pygame); vacío = las de serie
	"perfil": {
		"partidas": 0, "victorias": 0, "derrotas": 0, "bajas": 0, "muertes": 0, "capturas": 0, "minutos": 0,
		"tutoriales_hechos": [],
		"secretos": [],                   # 1.4.0: «mapa:id» de los secretos encontrados
		"operaciones": {},                # 1.4.0: id de operación -> resultado
		"operacion_actual": {},           # 1.4.0: la operación a medias, para continuarla
		"medallas_retos": {},            # campo de tiro y retos de oído: id -> {"medalla", "puntos"}
		"ayudas_retiradas": {},          # opción -> valor que tenía antes de retirarse
		"progreso_ayudas": {},           # contadores para retirar ayudas (victorias seguidas...)
		"ajuste_ia": 0.0,                # último nivel de la dificultad adaptativa
		"campanas": {},                  # campaña -> misiones cumplidas (1.4.7: antes se perdía al volver a abrir el juego)
		"medallas": {},                  # medallas de las campañas
		"misiones_hechas": [],           # las misiones cumplidas, para el perfil
	},
}

# Secciones que guardan lo que el juego vaya apuntando aunque aquí no esté su valor de fábrica: lo que el jugador
# ha conseguido nunca se tira al leer las opciones (1.4.7, foro: las campañas se borraban en cada arranque).
CONSERVAN_TODO = ("perfil",)

MIGRACIONES: dict[str, str] = {}          # "vieja.clave": "nueva.clave"


def _mezclar(defecto: dict, leido: dict, conservar: bool = False) -> dict:
	out = copy.deepcopy(defecto)
	for k, v in leido.items():
		if k not in defecto:
			if conservar or (isinstance(defecto, dict) and not defecto):     # secciones libres (teclas) y el perfil
				out[k] = v
			continue
		d = defecto[k]
		if isinstance(d, dict):
			if isinstance(v, dict):
				out[k] = _mezclar(d, v, conservar=defecto is POR_DEFECTO and k in CONSERVAN_TODO) if d else dict(v)
		elif isinstance(d, bool):
			if isinstance(v, bool):
				out[k] = v
		elif isinstance(d, (int, float)) and not isinstance(d, bool):
			if isinstance(v, (int, float)) and not isinstance(v, bool):
				out[k] = type(d)(v) if isinstance(d, float) else v
		elif isinstance(d, type(v)):
			out[k] = v
	return out


class Config:
	def __init__(self, ruta=None):
		self.ruta = ruta or (rutas.config() / "opciones.json")
		self._candado = threading.RLock()
		self.datos = copy.deepcopy(POR_DEFECTO)
		self.oyentes: list = []
		self.cargar()

	def cargar(self) -> None:
		with self._candado:
			leido = self._leer(self.ruta)
			if leido is None:
				bak = self.ruta.with_suffix(".bak")
				real = cifrado.ruta(self.ruta)
				if real.exists():
					try:
						real.replace(real.with_name("opciones.corrupto" + real.suffix))
						log.warning("Opciones corruptas apartadas; se recupera la copia")
					except OSError:
						log.exception("No se pudo apartar el archivo de opciones corrupto")
				leido = self._leer(bak) or {}
			for vieja, nueva in MIGRACIONES.items():
				v = self._quitar(leido, vieja)
				if v is not None:
					self._poner(leido, nueva, v)
			leido.pop("_version", None)
			# Desde la 1.3.0 el pack de serie son las grabaciones reales: se cambia una sola vez a quien tenía el antiguo.
			audio = leido.get("audio") if isinstance(leido.get("audio"), dict) else None
			if audio is not None and not audio.get("pack_revisado_13") and audio.get("pack_sonidos") == "serie":
				audio["pack_sonidos"] = "real_cc0"
			if audio is not None:
				audio["pack_revisado_13"] = True
			# 1.4.4: el juego sonaba bajo. A quien tenía los valores de fábrica antiguos se le suben una sola vez.
			if audio is not None and not audio.get("volumen_revisado_144"):
				for clave, viejo, nuevo in (("volumen_general", 0.9, 1.0), ("volumen_efectos", 0.9, 1.0), ("atenuacion_voz", 0.5, 0.25)):
					valor = audio.get(clave, viejo)
					if isinstance(valor, (int, float)) and not isinstance(valor, bool) and abs(float(valor) - viejo) < 1e-6:
						audio[clave] = nuevo                 # (un valor que no es número lo descarta después la validación)
				audio["volumen_revisado_144"] = True
			# 1.4.5: la palanca del avión tiene su propia opción. Quien ya había invertido el avión (que también la invertía)
			# la conserva invertida.
			mando = leido.get("mando") if isinstance(leido.get("mando"), dict) else None
			juego_ = leido.get("juego") if isinstance(leido.get("juego"), dict) else None
			if juego_ is not None and juego_.get("invertir_cabeceo_avion") is True and (mando is None or "invertir_avion" not in mando):
				leido.setdefault("mando", {})["invertir_avion"] = True
			self.datos = _mezclar(POR_DEFECTO, leido)

	@staticmethod
	def _leer(ruta):
		try:
			d = cifrado.leer_json(ruta)
			return d if isinstance(d, dict) else None
		except FileNotFoundError:
			return {}
		except (OSError, ValueError):
			log.warning("No se pudo leer %s", ruta, exc_info=True)
			return None

	def guardar(self) -> bool:
		with self._candado:
			datos = dict(self.datos)
			datos["_version"] = VERSION_FORMATO
			texto = json.dumps(datos, ensure_ascii=False, indent=1)
		try:
			self.ruta.parent.mkdir(parents=True, exist_ok=True)
			real = cifrado.ruta(self.ruta)
			if real.exists():
				try:
					import shutil
					shutil.copy2(real, self.ruta.with_suffix(".bak"))
				except OSError:
					log.debug("Sin copia .bak", exc_info=True)
			cifrado.escribir_json(self.ruta, json.loads(texto))
			return True
		except OSError:
			log.exception("No se pudieron guardar las opciones")
			return False

	@staticmethod
	def _quitar(d: dict, clave: str):
		partes = clave.split(".")
		for p in partes[:-1]:
			d = d.get(p)
			if not isinstance(d, dict):
				return None
		return d.pop(partes[-1], None)

	@staticmethod
	def _poner(d: dict, clave: str, valor) -> None:
		partes = clave.split(".")
		for p in partes[:-1]:
			d = d.setdefault(p, {})
		d[partes[-1]] = valor

	def obtener(self, clave: str, defecto=None):
		forzadas = self.__dict__.get("forzadas")
		if forzadas and clave in forzadas:
			return forzadas[clave]
		with self._candado:
			d = self.datos
			for p in clave.split("."):
				if not isinstance(d, dict) or p not in d:
					return defecto
				d = d[p]
			return copy.deepcopy(d) if isinstance(d, (dict, list)) else d

	def forzar(self, clave: str, valor) -> None:
		"""Opción temporal que manda sobre la guardada (las reglas de un servidor durante la partida). No se guarda."""
		self.__dict__.setdefault("forzadas", {})[clave] = valor

	def quitar_forzadas(self) -> None:
		self.__dict__.pop("forzadas", None)

	def poner(self, clave: str, valor, guardar: bool = True) -> None:
		with self._candado:
			self._poner(self.datos, clave, valor)
		for f in list(self.oyentes):
			try:
				f(clave, valor)
			except Exception:
				log.exception("Un oyente de opciones ha fallado")
		if guardar:
			self.guardar()

	def de_fabrica(self, seccion: str | None = None) -> None:
		with self._candado:
			if seccion:
				self.datos[seccion] = copy.deepcopy(POR_DEFECTO[seccion])
			else:
				perfil = self.datos.get("perfil")
				self.datos = copy.deepcopy(POR_DEFECTO)
				if perfil:
					self.datos["perfil"] = perfil
		self.guardar()
