"""Las acciones de la partida y sus teclas, reasignables desde Opciones.

Cada acción tiene un contexto (general, pie, vehiculo, avion) y una o varias combinaciones de tecla y modificadores.
La lista de teclas del manual y la ayuda F1 salen de aquí, así que siempre coinciden con lo que hace el juego.
Las teclas de los menús (flechas, Intro, Escape, F1) son fijas.
"""
from __future__ import annotations

import pygame

from ..nucleo.i18n import es, tr

K = pygame
# (id, descripción, contexto, [(tecla, modificadores)], mantener)
_ACCIONES = [
	# Movimiento a pie
	("adelante", es("Avanzar"), "pie", [(K.K_w, "")], True),
	("atras", es("Retroceder"), "pie", [(K.K_s, "")], True),
	("izquierda", es("Paso lateral a la izquierda"), "pie", [(K.K_a, "")], True),
	("derecha", es("Paso lateral a la derecha"), "pie", [(K.K_d, "")], True),
	("correr", es("Correr mientras la mantienes (o andar, si corres por defecto)"), "pie", [(K.K_LSHIFT, "")], True),
	("girar_izq", es("Girar a la izquierda mientras la mantienes"), "general", [(K.K_LEFT, "")], True),
	("girar_der", es("Girar a la derecha mientras la mantienes"), "general", [(K.K_RIGHT, "")], True),
	("mira_arriba", es("Subir la mira o el morro"), "general", [(K.K_UP, "")], True),
	("mira_abajo", es("Bajar la mira o el morro"), "general", [(K.K_DOWN, "")], True),
	("giro_45_izq", es("Girar 45 grados a la izquierda"), "pie", [(K.K_COMMA, "")], False),
	("giro_45_der", es("Girar 45 grados a la derecha"), "pie", [(K.K_PERIOD, "")], False),
	("giro_180", es("Media vuelta"), "pie", [(K.K_MINUS, "")], False),
	("mira_horizontal", es("Poner la mira horizontal"), "pie", [(K.K_0, "")], False),
	("saltar", es("Saltar, o levantarse; en caída libre abre el paracaídas"), "pie", [(K.K_j, "")], False),
	("agachar", es("Agacharse o levantarse"), "pie", [(K.K_x, "")], False),
	("tumbar", es("Cuerpo a tierra o levantarse"), "pie", [(K.K_z, "")], False),
	("subir", es("Subir una planta por la escalera"), "pie", [(K.K_HOME, "")], False),
	("bajar", es("Bajar una planta por la escalera"), "pie", [(K.K_END, "")], False),
	("paracaidas", es("Abrir el paracaídas"), "pie", [(K.K_p, "")], False),
	# 1.4.9: aguzar el oído (juego/interfaz/audio_mundo.py, _escuchar)
	("escuchar", es("Modo escucha mientras la mantienes, quieto y agachado o cuerpo a tierra: baja el ambiente y suben los pasos y las recargas cercanos"), "pie", [(K.K_7, "")], True),
	# Combate
	("disparar", es("Disparar o usar el equipo mientras la mantienes"), "general", [(K.K_SPACE, "")], True),
	("recargar", es("Recargar"), "general", [(K.K_r, "")], False),
	("arma_1", es("Arma o ranura 1"), "general", [(K.K_1, "")], False),
	("arma_2", es("Arma o ranura 2"), "general", [(K.K_2, "")], False),
	("arma_3", es("Arma o ranura 3"), "general", [(K.K_3, "")], False),
	("arma_4", es("Arma o ranura 4"), "general", [(K.K_4, "")], False),
	("arma_5", es("Arma o ranura 5"), "general", [(K.K_5, "")], False),
	("arma_6", es("Arma o ranura 6"), "general", [(K.K_6, "")], False),
	("granada", es("Lanzar una granada sin cambiar de arma"), "pie", [(K.K_g, "")], False),
	("cuchillo", es("Cuchillada rápida: por la espalda o sin que te vean, elimina en silencio"), "pie", [(K.K_f, "shift")], False),
	("culata", es("Culatazo con tu arma larga: de frente tumba y aturde; por la espalda deja fuera de combate"), "pie", [(K.K_f, "alt")], False),
	("vendar", es("Vendarte si sangras: quédate quieto tres segundos"), "pie", [(K.K_f, "ctrl")], False),

	("herramienta", es("Sacar el equipo de tu clase: botiquín, llave, prismáticos o minas"), "pie", [(K.K_f, "")], False),
	("blanco_sig", es("Ayuda de puntería: siguiente enemigo a la vista"), "general", [(K.K_TAB, "")], False),
	("blanco_ant", es("Ayuda de puntería: enemigo anterior"), "general", [(K.K_TAB, "shift")], False),
	("encarar", es("Ayuda de puntería: girar hacia el blanco elegido"), "general", [(K.K_t, "")], False),
	("girar_atacante", es("Girar hacia quien te disparó por última vez"), "general", [(K.K_t, "shift")], False),
	("historial_sonidos", es("Repasar los sonidos importantes recientes, cada uno desde donde sonó"), "general", [(K.K_h, "shift")], False),
	("usar", es("Usar: subir o bajar de un vehículo, recoger el equipo de un caído"), "general", [(K.K_e, ""), (K.K_RETURN, "")], False),
	# Vehículos
	("asiento_sig", es("Cambiar al siguiente asiento libre del vehículo"), "vehiculo", [(K.K_x, "")], False),
	("info_vehiculo", es("Estado del vehículo: velocidad, rumbo, altura, daños, asiento y arma"), "general", [(K.K_i, "")], False),
	("camino", es("Por dónde conduces: el suelo, lo que corta el paso, vehículos atravesados y hacia dónde está libre"), "vehiculo", [(K.K_q, "alt")], False),
	("asistente_vuelo", es("Asistente de vuelo: mantiene altura y rumbo; las flechas cambian el rumbo y la altura deseados"), "avion", [(K.K_BACKSPACE, "")], False),
	# Información y orientación
	("donde", es("Dónde estoy: zona, planta, suelo, altura, cuadrícula, bandera más cercana y frente"), "general", [(K.K_l, "")], False),
	("describir_zona", es("Describir la zona en la que estás"), "general", [(K.K_l, "shift")], False),
	("girar_cardinal", es("Girar al siguiente punto cardinal: norte, este, sur u oeste"), "general", [(K.K_c, "ctrl")], False),
	("escaner_direccional", es("Escáner direccional: apuntar un haz con las flechas sin girarte"), "general", [(K.K_q, "ctrl")], False),
	("baston", es("Bastón: barrido rápido de izquierda a derecha con un sonido por tipo de obstáculo"), "pie", [(K.K_q, "alt")], False),
	("radar_enemigos", es("Radar solo de enemigos"), "general", [(K.K_n, "ctrl")], False),
	("radar_objetos", es("Radar de vehículos libres, banderas y objetivos"), "general", [(K.K_n, "alt")], False),
	("ultima_muerte", es("Repetir cómo caíste la última vez"), "general", [(K.K_m, "ctrl")], False),

	("brujula", es("Rumbo de brújula"), "general", [(K.K_c, "")], False),
	("inclinacion", es("Inclinación de la mira"), "general", [(K.K_c, "shift")], False),
	("estado", es("Vida, arma y munición"), "general", [(K.K_h, "")], False),
	("banderas", es("Estado de las banderas"), "general", [(K.K_o, "")], False),
	("marcador", es("Tickets y puntuación"), "general", [(K.K_m, "")], False),
	("marcador_completo", es("Marcador completo de los dos equipos"), "general", [(K.K_m, "shift")], False),
	("objetivo", es("Objetivo actual de la misión o del modo"), "general", [(K.K_k, "")], False),
	("repetir_instruccion", es("Repetir la última orden o instrucción: paso del tutorial, objetivo de la misión u orden de radio"), "general", [(K.K_k, "shift")], False),
	("pista", es("Pedir una pista sobre qué hacer ahora"), "general", [(K.K_o, "shift")], False),
	("baliza", es("Elegir destino de la baliza de ruta"), "general", [(K.K_b, "")], False),
	("quitar_baliza", es("Apagar la baliza"), "general", [(K.K_b, "shift")], False),
	("tramo", es("Siguiente tramo de la ruta: hacia dónde y a cuánto"), "general", [(K.K_v, "")], False),
	("directo", es("Dirección y distancia en línea recta al destino"), "general", [(K.K_v, "shift")], False),
	("encarar_tramo", es("Girar hacia el siguiente tramo de la ruta de la baliza"), "pie", [(K.K_v, "ctrl")], False),

	("contactos", es("Radar: enemigos a la vista y compañeros cercanos"), "general", [(K.K_n, "")], False),
	("vehiculos_cerca", es("Vehículos cercanos y si tienen sitio"), "general", [(K.K_n, "shift")], False),
	("escaner", es("Escáner: paredes, obstáculos, agua, desniveles, puertas y escaleras alrededor"), "general", [(K.K_q, "")], False),
	("radio", es("Menú de radio"), "general", [(K.K_y, "")], False),
	("ordenes", es("Órdenes a tu escuadra"), "general", [(K.K_u, "")], False),
	("cambiar_soldado", es("Tomar el control del siguiente soldado de tu pelotón (también cuando has caído)"), "general", [(K.K_u, "shift")], False),
	("arma_sig", es("Siguiente arma o ranura"), "general", [(K.K_q, "shift")], False),
	# Mando, logística y equipo táctico (1.4.0)
	("comandante", es("Radio del comandante: artillería, humo, reconocimiento, suministros y refuerzos"), "general", [(K.K_r, "ctrl")], False),
	("foto_reconocimiento", es("Repetir la última foto del avión de reconocimiento, con su antigüedad"), "general", [(K.K_g, "ctrl")], False),
	("parte", es("Parte: tiempo, suministro, puestos avanzados, obras cercanas y punto de reunión"), "general", [(K.K_h, "ctrl")], False),
	("punto_reunion", es("Colocar el punto de reunión de tu escuadra"), "pie", [(K.K_p, "ctrl")], False),
	("construir", es("Construir la obra del punto fijo más cercano (ingeniero, quieto junto a ella)"), "pie", [(K.K_k, "ctrl")], False),
	("bengala", es("Lanzar una bengala hacia delante: revela a los enemigos de la zona, pero te delata"), "pie", [(K.K_t, "ctrl")], False),
	("detector_minas", es("Encender o apagar el detector de minas (ingeniero)"), "pie", [(K.K_z, "ctrl")], False),

	("chat", es("Escribir en el chat a todos"), "general", [(K.K_F9, "")], False),
	("chat_equipo", es("Escribir en el chat de tu equipo"), "general", [(K.K_F10, "")], False),
	# 1.4.0: red y comunidad (juego/comunidad/en_partida.py)
	("chat_escuadra", es("Escribir en el chat de tu escuadra"), "general", [(K.K_F9, "shift")], False),
	("hablar", es("Chat de voz: hablar a los que están cerca (mantén pulsado, o pulsa para empezar y otra vez para acabar)"), "general", [(K.K_v, "alt")], False),
	("hablar_radio", es("Chat de voz: hablar por la radio de tu escuadra (mantén pulsado, o pulsa para empezar y otra vez para acabar)"), "general", [(K.K_r, "alt")], False),
	("menu_red", es("Menú de red y comunidad: jugadores, silenciar, escuadra, votación, reglas, estadísticas y administración"), "general", [(K.K_m, "alt")], False),
	("explorar_mapa", es("Explorar el mapa sin moverte"), "general", [(K.K_F3, "")], False),
	("ayuda", es("Ayuda de las teclas de este momento"), "general", [(K.K_F1, "")], False),
	("acciones", es("Lista de todas las acciones: elige una y se hace (pensada para el mando)"), "general", [(K.K_F1, "shift")], False),
	("repetir", es("Repetir el último mensaje"), "general", [(K.K_F2, "")], False),
	("callar", es("Callar la voz al momento"), "general", [(K.K_LCTRL, "ctrl"), (K.K_RCTRL, "ctrl")], False),
	("historial_ant", es("Mensaje anterior del historial"), "general", [(K.K_PAGEUP, "")], False),
	("historial_sig", es("Mensaje siguiente del historial"), "general", [(K.K_PAGEDOWN, "")], False),
	("historial_primero", es("Primer mensaje del historial"), "general", [(K.K_PAGEUP, "ctrl")], False),
	("historial_ultimo", es("Último mensaje del historial"), "general", [(K.K_PAGEDOWN, "ctrl")], False),
	("musica", es("Activar o quitar la música"), "general", [(K.K_F4, "")], False),
	("musica_menos", es("Bajar la música"), "general", [(K.K_F5, "")], False),
	("musica_mas", es("Subir la música"), "general", [(K.K_F6, "")], False),
	("volumen_menos", es("Bajar el volumen general"), "general", [(K.K_F7, "")], False),
	("volumen_mas", es("Subir el volumen general"), "general", [(K.K_F8, "")], False),
	("detalle", es("Cambiar cuánto habla el juego: mucho, normal o poco"), "general", [(K.K_F12, "")], False),
	("reaparecer", es("Abandonar el cuerpo y volver a elegir aparición (pulsa dos veces)"), "general", [(K.K_F11, "")], False),
	("pausa", es("Pausa y menú de la partida"), "general", [(K.K_ESCAPE, "")], False),
]

MODS = {"shift": (K.KMOD_SHIFT,), "ctrl": (K.KMOD_CTRL,), "alt": (K.KMOD_ALT,)}
NOMBRES_TECLA = {K.K_SPACE: es("espacio"), K.K_RETURN: es("intro"), K.K_TAB: es("tabulador"), K.K_BACKSPACE: es("retroceso"), K.K_ESCAPE: es("escape"),
				 K.K_LEFT: es("flecha izquierda"), K.K_RIGHT: es("flecha derecha"), K.K_UP: es("flecha arriba"), K.K_DOWN: es("flecha abajo"),
				 K.K_HOME: es("inicio"), K.K_END: es("fin"), K.K_PAGEUP: es("re pág"), K.K_PAGEDOWN: es("av pág"), K.K_COMMA: es("coma"), K.K_PERIOD: es("punto"),
				 K.K_MINUS: es("guion"), K.K_LSHIFT: es("mayúsculas izquierda"), K.K_RSHIFT: es("mayúsculas derecha"), K.K_LCTRL: es("control izquierdo"),
				 K.K_RCTRL: es("control derecho"), K.K_LALT: es("alt izquierdo"), K.K_RALT: es("alt derecho"), K.K_DELETE: es("suprimir"), K.K_INSERT: es("insertar"),
				 K.K_BACKQUOTE: es("acento grave"), K.K_KP_ENTER: es("intro del teclado numérico"), K.K_KP_PLUS: es("teclado numérico más"),
				 K.K_KP_MINUS: es("teclado numérico menos"), K.K_KP_MULTIPLY: es("teclado numérico multiplicar"), K.K_KP_DIVIDE: es("teclado numérico dividir"),
				 K.K_KP_PERIOD: es("punto del teclado numérico"), K.K_KP0: es("teclado numérico 0"), K.K_KP1: es("teclado numérico 1"),
				 K.K_KP2: es("teclado numérico 2"), K.K_KP3: es("teclado numérico 3"), K.K_KP4: es("teclado numérico 4"), K.K_KP5: es("teclado numérico 5"),
				 K.K_KP6: es("teclado numérico 6"), K.K_KP7: es("teclado numérico 7"), K.K_KP8: es("teclado numérico 8"), K.K_KP9: es("teclado numérico 9")}


class Accion:
	def __init__(self, id_, descripcion, contexto, combos, mantener):
		self.id = id_
		self.descripcion = descripcion
		self.contexto = contexto
		self.combos = list(combos)
		self.serie = list(combos)
		self.mantener = mantener


# Esquemas de teclado para jugar con una mano (opción controles.esquema_teclado). «sumar»: se añaden a tus teclas;
# si no, sustituyen a las de esas acciones y las teclas que pisan dejan de hacer lo anterior (todo sigue a mano en la
# lista de todas las acciones).
ESQUEMAS = {
	"mano_derecha": {"sumar": True, "teclas": {
		"adelante": [(K.K_KP8, "")], "atras": [(K.K_KP2, "")], "girar_izq": [(K.K_KP4, "")], "girar_der": [(K.K_KP6, "")],
		"izquierda": [(K.K_KP7, "")], "derecha": [(K.K_KP9, "")], "disparar": [(K.K_KP0, "")], "usar": [(K.K_KP_ENTER, "")],
		"recargar": [(K.K_KP_PLUS, "")], "agachar": [(K.K_KP_MINUS, "")], "granada": [(K.K_KP_MULTIPLY, "")],
		"arma_sig": [(K.K_KP_DIVIDE, "")], "acciones": [(K.K_KP5, "")], "estado": [(K.K_KP_PERIOD, "")], "correr": [(K.K_KP1, "")],
		"tumbar": [(K.K_KP3, "")]}},
	"mano_izquierda": {"sumar": False, "teclas": {
		"girar_izq": [(K.K_a, "")], "girar_der": [(K.K_d, "")], "izquierda": [(K.K_q, "")], "derecha": [(K.K_e, "")],
		"usar": [(K.K_f, ""), (K.K_RETURN, "")], "acciones": [(K.K_BACKQUOTE, "")], "escaner": [(K.K_q, "shift")],
		"herramienta": [(K.K_e, "shift")]}},
	"sencillo": {"sumar": True, "teclas": {"acciones": [(K.K_BACKQUOTE, ""), (K.K_RETURN, "ctrl")]}},
}


class Teclado:
	def __init__(self, cfg=None):
		self.acciones = {a[0]: Accion(*a) for a in _ACCIONES}
		self.cfg = cfg
		self.proveedor_estado = None      # función que da el estado de las teclas (la app suma las que reenvía JAWS)
		if cfg is not None:
			for aid, combos in (cfg.obtener("teclas", {}) or {}).items():
				if aid in self.acciones and isinstance(combos, list):
					try:
						self.acciones[aid].combos = [(int(k), str(m)) for k, m in combos]
					except (TypeError, ValueError):
						pass
		self._base = {aid: list(a.combos) for aid, a in self.acciones.items()}
		self.aplicar_esquema()

	def aplicar_esquema(self, nombre: str | None = None) -> None:
		"""Pone el esquema de teclado elegido encima de las teclas del jugador (sin guardarlo en ellas)."""
		if nombre is None:
			nombre = self.cfg.obtener("controles.esquema_teclado", "completo") if self.cfg is not None else "completo"
		for aid, a in self.acciones.items():
			a.combos = list(self._base.get(aid, a.combos))
		esquema = ESQUEMAS.get(nombre)
		if not esquema:
			return
		nuevas = esquema["teclas"]
		pisadas = {c for combos in nuevas.values() for c in combos}
		for aid, a in self.acciones.items():
			if aid not in nuevas and not esquema["sumar"]:
				a.combos = [c for c in a.combos if c not in pisadas]
		for aid, combos in nuevas.items():
			if aid in self.acciones:
				a = self.acciones[aid]
				a.combos = (a.combos + [c for c in combos if c not in a.combos]) if esquema["sumar"] else list(combos)


	@staticmethod
	def nombre_tecla(tecla: int, mods: str = "") -> str:
		clave = NOMBRES_TECLA.get(tecla)
		if clave is not None:
			n = tr(clave)
		else:
			n = pygame.key.name(tecla) or str(tecla)
			if len(n) == 1:
				n = n.upper()
		# La tecla principal ya es el propio modificador: no repetirlo como prefijo.
		if (mods == "shift" and tecla in (K.K_LSHIFT, K.K_RSHIFT)) or (mods == "ctrl" and tecla in (K.K_LCTRL, K.K_RCTRL)) \
				or (mods == "alt" and tecla in (K.K_LALT, K.K_RALT)):
			mods = ""
		pre = {"shift": tr("mayúsculas") + " + ", "ctrl": tr("control") + " + ", "alt": tr("alt") + " + "}.get(mods, "")
		return pre + n

	def texto_teclas(self, aid: str) -> str:
		a = self.acciones[aid]
		return tr(" o ").join(self.nombre_tecla(k, m) for k, m in a.combos) if a.combos else tr("sin tecla")

	@staticmethod
	def mods_de(mod: int) -> str:
		if mod & K.KMOD_CTRL:
			return "ctrl"
		if mod & K.KMOD_ALT:
			return "alt"
		if mod & K.KMOD_SHIFT:
			return "shift"
		return ""

	def accion_de(self, tecla: int, mod: int, contextos: tuple) -> str | None:
		m = self.mods_de(mod)
		for a in self.acciones.values():
			if a.contexto not in contextos or a.mantener:
				continue
			for k, mm in a.combos:
				if k == tecla and mm == m:
					return a.id
		# Sin coincidencia exacta: probar sin mayúsculas (así correr con mayúsculas no bloquea otras teclas).
		if m == "shift":
			for a in self.acciones.values():
				if a.contexto in contextos and not a.mantener:
					for k, mm in a.combos:
						if k == tecla and mm == "" and not any(k2 == tecla and m2 == "shift" for b in self.acciones.values() for k2, m2 in b.combos):
							return a.id
		return None

	def pulsada(self, aid: str, estado=None) -> bool:
		"""¿Está pulsada ahora alguna tecla de esta acción? (para las que se mantienen)."""
		if estado is None:
			estado = self.proveedor_estado() if self.proveedor_estado is not None else pygame.key.get_pressed()
		for k, _ in self.acciones[aid].combos:
			try:
				if estado[k]:
					return True
			except IndexError:
				continue
		return False

	def conflictos(self, aid: str, tecla: int, mods: str) -> list[str]:
		a = self.acciones[aid]
		ctx_comp = {"general"} | {a.contexto} if a.contexto != "general" else {"general", "pie", "vehiculo", "avion"}
		out = []
		for b in self.acciones.values():
			if b.id == aid or b.contexto not in ctx_comp:
				continue
			if (tecla, mods) in b.combos:
				out.append(b.id)
		return out

	def asignar(self, aid: str, tecla: int, mods: str, reemplazar: bool = True) -> None:
		self._base[aid] = [(tecla, mods)] if reemplazar else self._base.get(aid, []) + [(tecla, mods)]
		self._guardar()
		self.aplicar_esquema()

	def de_fabrica(self) -> None:
		for a in self.acciones.values():
			self._base[a.id] = list(a.serie)
		self._guardar()
		self.aplicar_esquema()

	def _guardar(self) -> None:
		if self.cfg is None:
			return
		cambios = {a.id: [[k, m] for k, m in self._base.get(a.id, a.combos)] for a in self.acciones.values() if self._base.get(a.id, a.combos) != a.serie}
		self.cfg.poner("teclas", cambios)


	def lista(self, contexto: str | None = None) -> list[tuple[str, str, str]]:
		"""(id, descripción traducida, teclas) de las acciones de un contexto (y las generales)."""
		out = []
		for a in self.acciones.values():
			if contexto is None or a.contexto in ("general", contexto):
				out.append((a.id, tr(a.descripcion), self.texto_teclas(a.id)))
		return out


CONTEXTOS = {"pie": es("A pie"), "vehiculo": es("En vehículo"), "avion": es("Pilotando un avión"), "general": es("En cualquier momento")}


class RetencionLector:
	"""Teclas que el lector de pantalla reenvía en vez de dejarlas pasar.

	JAWS captura las flechas incluso dentro del juego: cuando las mantienes no las deja pulsadas, sino que manda al juego
	una pulsación y una suelta casi a la vez, y las repite a su ritmo (la repetición del teclado de Windows). El juego,
	que mira si la flecha sigue pulsada para girar, no la veía nunca abajo y no giraba. Aquí se reconocen esas
	pulsaciones relámpago (soltadas en menos de ``RELAMPAGO`` segundos) y la tecla se da por mantenida un momento: al
	principio lo que tarda Windows en empezar a repetir y, mientras siguen llegando repeticiones, muy poco más. Solo se
	usa con JAWS como salida de voz, para no cambiar nada a quien usa NVDA o Narrador."""

	RELAMPAGO = 0.045        # una pulsación humana dura más; la reenviada por el lector, casi nada
	PRIMERA = 0.55           # lo que tarda la repetición del teclado en arrancar
	SIGUIENTES = 0.14        # mientras se repite, cuánto aguanta sin una repetición nueva

	def __init__(self) -> None:
		self._bajada: dict[int, float] = {}
		self._hasta: dict[int, float] = {}
		self._ultima: dict[int, float] = {}

	def registrar(self, tipo: int, tecla: int, ahora: float) -> None:
		if tipo == pygame.KEYDOWN:
			self._bajada[tecla] = ahora
		elif tipo == pygame.KEYUP:
			bajada = self._bajada.pop(tecla, None)
			if bajada is None or ahora - bajada > self.RELAMPAGO:
				self._hasta.pop(tecla, None)     # suelta de verdad: deja de contar al momento
				self._ultima.pop(tecla, None)
				return
			seguida = ahora - self._ultima.get(tecla, -9.0) < self.PRIMERA + 0.1
			self._ultima[tecla] = ahora
			self._hasta[tecla] = ahora + (self.SIGUIENTES if seguida else self.PRIMERA)

	def retenida(self, tecla: int, ahora: float) -> bool:
		return self._hasta.get(tecla, 0.0) > ahora

	def olvidar(self) -> None:
		self._bajada.clear()
		self._hasta.clear()
		self._ultima.clear()


class EstadoTeclas:
	"""El estado de ``pygame.key.get_pressed()`` más las teclas que el lector reenvía (ver ``RetencionLector``) y, con
	JAWS, las flechas que de verdad están abajo según el gancho de teclado (``gancho_jaws``)."""

	def __init__(self, estado, retencion: RetencionLector | None, ahora: float, fisicas=None) -> None:
		self.estado, self.retencion, self.ahora, self.fisicas = estado, retencion, ahora, fisicas

	def __getitem__(self, tecla: int) -> bool:
		if self.estado[tecla]:
			return True
		if self.fisicas is not None and self.fisicas.pulsada(tecla):
			return True
		return bool(self.retencion is not None and self.retencion.retenida(tecla, self.ahora))
