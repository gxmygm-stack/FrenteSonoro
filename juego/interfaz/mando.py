"""Mando de juego: Xbox, PlayStation, Nintendo y compatibles, con la API de mandos de SDL (misma disposición para todos).

- En los menús: cruceta o palanca izquierda para moverse (con repetición), A acepta, B vuelve, Y ayuda (F1), X repite,
  LB y RB saltan de diez en diez, Inicio vuelve atrás.
- En la partida: palanca izquierda para andar (o conducir, o alabeo y cabeceo en el avión), palanca derecha para girar y
  apuntar (o la torreta, o acelerador y timón en el avión), gatillo derecho dispara y el izquierdo corre.
- Los botones hacen acciones de la partida, las mismas del teclado, y se asignan por contexto (a pie, vehículo y avión)
  desde Opciones, Mando. Manteniendo el botón Vista (Share en PlayStation) los botones hacen una segunda acción: así
  caben todas las ayudas de información.
- Vibración al recibir daño o con explosiones cercanas (se puede quitar).
"""
from __future__ import annotations

import math
import time

import pygame

from ..nucleo import registro
from ..nucleo.i18n import es, tr

log = registro.log("mando")
BOTONES_SDL = {0: "a", 1: "b", 2: "x", 3: "y", 4: "back", 5: "guide", 6: "start", 7: "l3", 8: "r3", 9: "lb", 10: "rb",
			   11: "arriba", 12: "abajo", 13: "izquierda", 14: "derecha", 15: "misc", 20: "touchpad"}
EJES_SDL = {0: "lx", 1: "ly", 2: "rx", 3: "ry", 4: "lt", 5: "rt"}
BOTONES = ["a", "b", "x", "y", "lb", "rb", "l3", "r3", "arriba", "abajo", "izquierda", "derecha", "start", "back", "misc", "touchpad"]
MODIFICADOR = "back"
NOMBRES = {
	"xbox": {"a": "A", "b": "B", "x": "X", "y": "Y", "lb": "LB", "rb": "RB", "lt": es("gatillo izquierdo"), "rt": es("gatillo derecho"), "l3": es("pulsar la palanca izquierda"),
			 "r3": es("pulsar la palanca derecha"), "arriba": es("cruceta arriba"), "abajo": es("cruceta abajo"), "izquierda": es("cruceta izquierda"),
			 "derecha": es("cruceta derecha"), "back": es("botón Vista"), "start": es("botón Menú"),
			 "misc": es("botón Compartir"), "touchpad": es("panel táctil")},
	"ps": {"a": es("Equis"), "b": es("Círculo"), "x": es("Cuadrado"), "y": es("Triángulo"), "lb": "L1", "rb": "R1", "lt": "L2", "rt": "R2", "l3": "L3", "r3": "R3",
		   "arriba": es("cruceta arriba"), "abajo": es("cruceta abajo"), "izquierda": es("cruceta izquierda"), "derecha": es("cruceta derecha"),
		   "back": es("botón Share o Crear"), "start": es("botón Options"),
		   "misc": es("botón del micrófono"), "touchpad": es("panel táctil")},
	"nintendo": {"a": "B", "b": "A", "x": "Y", "y": "X", "lb": "L", "rb": "R", "lt": "ZL", "rt": "ZR", "l3": es("pulsar la palanca izquierda"),
				 "r3": es("pulsar la palanca derecha"), "arriba": es("cruceta arriba"), "abajo": es("cruceta abajo"), "izquierda": es("cruceta izquierda"),
				 "derecha": es("cruceta derecha"), "back": es("botón menos"), "start": es("botón más"),
				 "misc": es("botón de captura"), "touchpad": es("panel táctil")},
	"posicion": {"a": es("botón inferior"), "b": es("botón derecho"), "x": es("botón izquierdo"), "y": es("botón superior"), "lb": es("botón superior izquierdo"),
				 "rb": es("botón superior derecho"), "lt": es("gatillo izquierdo"), "rt": es("gatillo derecho"), "l3": es("pulsar la palanca izquierda"),
				 "r3": es("pulsar la palanca derecha"), "arriba": es("cruceta arriba"), "abajo": es("cruceta abajo"), "izquierda": es("cruceta izquierda"),
				 "derecha": es("cruceta derecha"), "back": es("botón de vista o compartir"), "start": es("botón de menú"),
				 "misc": es("botón central extra"), "touchpad": es("panel táctil")},
}
NOMENCLATURAS = [("auto", es("automático, según el mando")), ("xbox", es("Xbox")), ("ps", es("PlayStation")), ("nintendo", es("Nintendo")),
				 ("posicion", es("por posición"))]
CONTEXTOS = ("pie", "vehiculo", "avion")
# Asignación de serie: contexto -> botón (o "back+botón") -> acción del teclado (o «arma_sig»).
POR_DEFECTO = {
	"pie": {"a": "saltar", "b": "agachar", "x": "recargar", "y": "usar", "lb": "granada", "rb": "arma_sig", "l3": "tumbar", "r3": "cuchillo",
			"arriba": "blanco_sig", "abajo": "escaner", "izquierda": "baliza", "derecha": "contactos", "start": "pausa",
			"misc": "hablar", "touchpad": "hablar_radio"},
	"vehiculo": {"a": "asiento_sig", "b": "repetir", "x": "recargar", "y": "usar", "lb": "info_vehiculo", "rb": "arma_sig", "l3": "acciones", "r3": "encarar",
				 "arriba": "blanco_sig", "abajo": "escaner", "izquierda": "baliza", "derecha": "contactos", "start": "pausa",
			"misc": "hablar", "touchpad": "hablar_radio"},
	"avion": {"a": "asistente_vuelo", "x": "recargar", "y": "usar", "lb": "info_vehiculo", "rb": "arma_sig", "b": "paracaidas", "l3": "acciones",
			  "r3": "encarar",
			  "arriba": "blanco_sig", "abajo": "tramo", "izquierda": "baliza", "derecha": "contactos", "start": "pausa",
			"misc": "hablar", "touchpad": "hablar_radio"},
	"segunda": {"a": "donde", "b": "brujula", "x": "banderas", "y": "cambiar_soldado", "arriba": "tramo", "abajo": "directo", "izquierda": "objetivo",
				"derecha": "vehiculos_cerca", "lb": "radio", "rb": "ordenes", "l3": "acciones", "r3": "girar_atacante", "start": "ayuda",
				"misc": "menu_red", "touchpad": "chat_escuadra"},
}
MENU = {"a": pygame.K_RETURN, "b": pygame.K_ESCAPE, "start": pygame.K_ESCAPE, "y": pygame.K_F1, "x": pygame.K_F2, "lb": pygame.K_PAGEUP,
		"rb": pygame.K_PAGEDOWN, "arriba": pygame.K_UP, "abajo": pygame.K_DOWN, "izquierda": pygame.K_LEFT, "derecha": pygame.K_RIGHT, "back": pygame.K_HOME}


class Mando:
	def __init__(self, app):
		self.app = app
		self.cfg = app.cfg
		self.control = None
		self.nombre = ""
		self.ejes = {k: 0.0 for k in EJES_SDL.values()}
		self.pulsados: set[str] = set()
		self._repeticion = {}           # dirección del menú -> siguiente repetición
		self._repeticiones = 0          # cuántas seguidas lleva la palanca en la misma dirección
		self._esperar_centro = False    # no mover los menús hasta que la palanca vuelva al centro
		self._en_partida_antes = False
		self._usado_modificador = False
		self._pegado = False             # modificador pegajoso activado
		self.extra: list = []            # otros mandos abiertos a la vez
		self.captura = None              # función(botón) mientras se asigna un botón en Opciones
		self.t_uso = 0.0                 # cuándo se tocó el mando por última vez (los tutoriales hablan del mando si es lo último usado)

		try:
			from pygame._sdl2 import controller
			controller.init()
			self._mod = controller
			for i in range(controller.get_count()):
				if controller.is_controller(i):
					self._abrir(i)
					break
		except Exception:
			self._mod = None
			log.info("Sin soporte de mandos", exc_info=True)

	# ------------------------------------------------------------------ conexión
	def _abrir(self, indice: int) -> None:
		try:
			self.control = self._mod.Controller(indice)
			self.nombre = self.control.name or "mando"
			log.info("Mando conectado: %s", self.nombre)
		except Exception:
			log.warning("No se pudo abrir el mando", exc_info=True)
			self.control = None

	@property
	def activo(self) -> bool:
		return self.control is not None and self.cfg.obtener("mando.activo", True)

	def tipo(self) -> str:
		n = self.cfg.obtener("mando.nombres", "auto")
		if n != "auto":
			return n
		nombre = (self.nombre or "").lower()
		if any(x in nombre for x in ("playstation", "ps4", "ps5", "dualshock", "dualsense", "sony")):
			return "ps"
		if any(x in nombre for x in ("nintendo", "switch", "joy-con", "pro controller")):
			return "nintendo"
		return "xbox"

	def nombre_boton(self, b: str) -> str:
		if b.startswith(MODIFICADOR + "+"):
			return tr("{m} y {b}").format(m=tr(NOMBRES[self.tipo()][MODIFICADOR]), b=self.nombre_boton(b[len(MODIFICADOR) + 1:]))
		return tr(NOMBRES[self.tipo()].get(b, b))

	# ------------------------------------------------------------------ asignación
	def asignacion(self, contexto: str) -> dict:
		guardada = (self.cfg.obtener("mando.asignacion", {}) or {}).get(contexto)
		return dict(guardada) if isinstance(guardada, dict) else dict(POR_DEFECTO.get(contexto, {}))

	def asignar(self, contexto: str, boton: str, accion: str | None) -> None:
		todo = self.cfg.obtener("mando.asignacion", {}) or {}
		mapa = self.asignacion(contexto)
		for b, a in list(mapa.items()):
			if a == accion:
				del mapa[b]
		if accion:
			mapa[boton] = accion
		else:
			mapa.pop(boton, None)
		todo[contexto] = mapa
		self.cfg.poner("mando.asignacion", todo)

	def de_fabrica(self) -> None:
		self.cfg.poner("mando.asignacion", {})

	def accion_de(self, boton: str, contexto: str) -> str | None:
		if MODIFICADOR in self.pulsados and boton != MODIFICADOR:
			return self.asignacion("segunda").get(boton)
		return self.asignacion(contexto).get(boton)

	# ------------------------------------------------------------------ ejes
	def eje(self, nombre: str) -> float:
		if not self.activo:
			return 0.0
		v = self.ejes.get(nombre, 0.0)
		zona = float(self.cfg.obtener("mando.zona_muerta", 0.2))
		if nombre in ("lt", "rt"):
			return v if v > float(self.cfg.obtener("mando.zona_muerta_gatillos", 0.3)) else 0.0
		if abs(v) < zona:
			return 0.0
		signo = 1 if v > 0 else -1
		return signo * min(1.0, (abs(v) - zona) / (1 - zona))

	def gatillo(self, nombre: str) -> bool:
		return self.eje(nombre) > float(self.cfg.obtener("mando.umbral_gatillo", 0.5))

	def aviso_vibracion(self, tipo: str, lado: float = 0.0) -> None:
		"""Vibración como aviso (opción mando.vibracion_avisos): granada cerca, te disparan, vida baja, bandera. Con
		mando.vibracion_direccional, el motor del lado de la amenaza vibra más (lado: -1 izquierda, 1 derecha)."""
		if not self.cfg.obtener("mando.vibracion_avisos", False):
			return
		k = float(self.cfg.obtener("mando.vibracion_intensidad", 1.0))
		fuerte, debil, ms = {"granada": (1.0, 1.0, 500), "daño": (0.7, 0.4, 220), "vida_baja": (0.4, 0.0, 700),
							 "bandera": (0.0, 0.5, 160), "bala": (0.2, 0.5, 90)}.get(tipo, (0.5, 0.5, 200))
		if self.cfg.obtener("mando.vibracion_direccional", False) and lado:
			fuerte, debil = (fuerte * (1.0 if lado < 0 else 0.15), debil * (1.0 if lado > 0 else 0.15))
		self.vibrar(min(1.0, fuerte * k), min(1.0, debil * k), ms)

	def vibrar(self, fuerte: float, debil: float, ms: int) -> None:
		if self.activo and self.cfg.obtener("mando.vibracion", True):
			try:
				self.control.rumble(fuerte, debil, ms)
			except Exception:
				log.debug("Sin vibración", exc_info=True)

	# ------------------------------------------------------------------ eventos
	def evento(self, ev) -> list:
		"""Trata un evento del mando. Devuelve eventos de teclado sintéticos para los menús (lista vacía si no hay)."""
		t = ev.type
		if t == pygame.CONTROLLERDEVICEADDED:
			if self._mod is not None and (self.control is None or self.cfg.obtener("mando.varios_mandos", True)):
				previo = self.control
				self._abrir(ev.device_index)
				if previo is not None and self.control is not None and self.control is not previo:
					self.extra.append(self.control)          # varios mandos a la vez (copiloto): todos manejan al mismo soldado
					self.control = previo
				self.app.voz.decir(tr("Mando conectado: {n}.").format(n=self.nombre), True, 3)
			return []
		if t == pygame.CONTROLLERDEVICEREMOVED:
			# Se quita el que se ha desconectado de verdad (antes se quitaba siempre el último extra aunque se fuera el
			# principal, que se quedaba con la palanca «empujada» para siempre y los menús bajaban o subían solos: foro, 1.4.7).
			quitado = getattr(ev, "instance_id", None)
			self.soltar()
			if quitado is not None:
				for c in list(self.extra):
					if _id_de(c) == quitado:
						self.extra.remove(c)
						return []
				if self.control is not None and _id_de(self.control) not in (quitado, None):
					return []                    # uno que no era nuestro
			elif self.extra:
				self.extra.pop()
				return []
			if self.control is not None:
				if self.extra:
					self.control = self.extra.pop(0)  # el copiloto pasa a ser el principal
					return []
				self.control = None
				self.app.voz.decir(tr("Mando desconectado."), True, 3)
			return []
		if not self.activo:
			return []
		if t == pygame.CONTROLLERAXISMOTION:
			nombre = EJES_SDL.get(ev.axis)
			if nombre:
				self.ejes[nombre] = max(-1.0, min(1.0, ev.value / 32767.0))
				if abs(self.ejes[nombre]) > 0.5:
					self.t_uso = time.monotonic()
			return []
		if t in (pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERBUTTONUP):
			b = BOTONES_SDL.get(ev.button)
			if b is None:
				return []
			if t == pygame.CONTROLLERBUTTONDOWN:
				self.t_uso = time.monotonic()
				self.pulsados.add(b)
				if self._pegado and b != MODIFICADOR:
					self.pulsados.add(MODIFICADOR)           # modificador pegajoso: la segunda capa para este botón
				if b == MODIFICADOR:
					self._usado_modificador = False
				if self.captura is not None:
					f, self.captura = self.captura, None
					f(("back+" + b) if MODIFICADOR in self.pulsados and b != MODIFICADOR else b)
					return []
				if not self.en_partida():
					k = MENU.get(b)
					return [_tecla(k)] if k else []
				if MODIFICADOR in self.pulsados and b != MODIFICADOR:
					self._usado_modificador = True
				if b != MODIFICADOR:
					self._accion_partida(b)
				if self._pegado and b != MODIFICADOR:
					self._pegado = False
					self.pulsados.discard(MODIFICADOR)
			else:
				self.pulsados.discard(b)
				if b == MODIFICADOR and self.en_partida() and not self._usado_modificador:
					if self.cfg.obtener("mando.modificador_pegajoso", False):
						self._pegado = not self._pegado      # pulsar y soltar Vista: el siguiente botón va a la segunda capa
						self.app.voz.decir(tr("Segunda capa.") if self._pegado else tr("Primera capa."), True, 2)
					else:
						self._accion_partida("__solo_vista")  # Vista solo, sin otro botón: estado.
			return []
		return []

	def en_partida(self) -> bool:
		arriba = self.app.pila[-1] if self.app.pila else None
		return type(arriba).__name__ == "PantallaJuego"

	def _accion_partida(self, boton: str) -> None:
		juego = self.app.pila[-1]
		if getattr(juego, "_pausa_evento", False):
			juego._pausa_evento = False              # cualquier botón quita la pausa del objetivo nuevo
			juego.decir(tr("Seguimos."))
			return
		ctx = juego.contexto()

		if ctx == "muerto" and MODIFICADOR not in self.pulsados:
			if boton in ("a", "y", "start"):
				juego._abrir_aparicion() if boton != "start" else juego._accion("pausa", ctx)
			elif boton == "l3":
				juego._accion("acciones", ctx)
			elif boton == "x":
				juego._accion("marcador", ctx)
			return
		if (self.cfg.obtener("mando.movimiento_digital", False) or self.cfg.obtener("mando.esquema", "estandar") == "digital") and ctx == "pie" and MODIFICADOR not in self.pulsados and \
				boton in ("arriba", "abajo", "izquierda", "derecha"):
			return                                       # cruceta para andar y girar: lo lee entrada_analogica
		if boton == "__solo_vista":
			aid = "estado"
		else:
			aid = self.accion_de(boton, ctx if ctx in CONTEXTOS else "pie")
		if not aid or aid == "escuchar":
			return                                       # el modo escucha se mira mientras el botón está pulsado (audio_mundo)
		try:
			if aid == "arma_sig":
				juego.acciones.append("arma_sig")
				if getattr(juego, "tutorial", None) is not None:
					juego.tutorial.anotar("arma_sig")  # el paso de cambiar de arma se puede hacer con el mando
			else:
				juego._accion(aid, ctx)
				if aid in ("blanco_sig", "blanco_ant") and ctx != "avion" and self.cfg.obtener("mando.encarar_al_elegir", True):
					if getattr(juego, "blanco", None) is not None:
						juego._encarar()                 # con mando no hay T: elegir el blanco ya te encara (mira arriba o abajo incluida)
					elif ctx == "pie" and abs((juego.yo or {}).get("cabeceo", 0)) >= 2:
						juego.acciones.append("__horizontal")   # sin blanco: la mira vuelve a la horizontal
		except Exception:
			self.app.fallo("hacer una acción del mando")

	def soltar(self, esperar_centro: bool = True) -> None:
		"""Olvida lo que estaba pulsado o inclinado: al desconectarse un mando, al perder o recuperar el foco la ventana."""
		self.pulsados.clear()
		self.ejes = {k: 0.0 for k in self.ejes}
		self._repeticion.clear()
		self._repeticiones = 0
		self._esperar_centro = esperar_centro

	def actualizar(self, dt: float) -> list:
		"""Repetición de la palanca izquierda en los menús. Devuelve eventos de teclado sintéticos."""
		partida = self.en_partida()
		if partida != self._en_partida_antes:
			self._en_partida_antes = partida
			if not partida:
				self._esperar_centro = True      # al acabar la misión la palanca suele seguir empujada hacia delante
		if not self.activo or partida:
			self._repeticion.clear()
			return []
		out = []
		ahora = time.monotonic()
		ly, lx = self.eje("ly"), self.eje("lx")
		if self._esperar_centro:
			if abs(ly) < 0.3 and abs(lx) < 0.3:
				self._esperar_centro = False
			return []
		for nombre, activo, tecla in (("abajo", ly > 0.6, pygame.K_DOWN), ("arriba", ly < -0.6, pygame.K_UP),
									  ("derecha", lx > 0.6, pygame.K_RIGHT), ("izquierda", lx < -0.6, pygame.K_LEFT)):
			if activo:
				sig = self._repeticion.get(nombre)
				if sig is None:
					self._repeticion[nombre] = ahora + int(self.cfg.obtener("mando.repeticion_retardo_ms", 450)) / 1000.0
					out.append(_tecla(tecla))
				elif ahora >= sig:
					self._repeticion[nombre] = ahora + int(self.cfg.obtener("mando.repeticion_intervalo_ms", 120)) / 1000.0
					self._repeticiones += 1
					if self._repeticiones > 40:
						# Unos cinco segundos sin soltar: casi seguro que la palanca está desviada o el mando se ha quedado
						# colgado. Se para hasta que vuelva al centro, para que la voz se oiga y el teclado mande.
						self._repeticion.clear()
						self._repeticiones = 0
						self._esperar_centro = True
						self.app.voz.decir(tr("La palanca izquierda del mando sigue inclinada y paro de moverme. Suéltala o céntrala. "
											  "Si no lo está, el mando puede estar desviado: se quita en Opciones, Mando."), True, 3)
						return []
					out.append(_tecla(tecla))

			else:
				self._repeticion.pop(nombre, None)
		if not self._repeticion:
			self._repeticiones = 0
		return out

	def botones_de(self, aid: str, contexto: str) -> str:
		"""Con qué botones del mando se hace una acción en ese contexto ("" si con ninguno)."""
		out = [self.nombre_boton(b) for b, a in self.asignacion(contexto if contexto in CONTEXTOS else "pie").items() if a == aid]
		out += [self.nombre_boton(MODIFICADOR + "+" + b) for b, a in self.asignacion("segunda").items() if a == aid]
		if aid == "estado" and not self.cfg.obtener("mando.modificador_pegajoso", False):
			out.append(tr("{v} solo (sin otro botón)").format(v=self.nombre_boton(MODIFICADOR)))
		return tr(" o ").join(out)

	def texto_asignacion(self, contexto: str) -> list[str]:
		from .teclado import Teclado
		tk = self.app.teclado
		out = []
		for b, a in self.asignacion(contexto).items():
			desc = tr("Siguiente arma") if a == "arma_sig" else tr(tk.acciones[a].descripcion) if a in tk.acciones else a
			out.append(f"{self.nombre_boton(b)}: {desc}")
		del Teclado
		return out


def _tecla(k):
	return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0, mando=True)


def entrada_analogica(mando: Mando, ctx: str, asiento_torreta: bool, invertir_avion: bool, vel_giro: float, dt: float) -> dict:
	"""Lo que aportan las palancas y gatillos a la Entrada de este paso, según el contexto."""
	if mando is None or not mando.activo:
		return {}
	lx, ly, rx, ry = mando.eje("lx"), mando.eje("ly"), mando.eje("rx"), mando.eje("ry")
	esquema = mando.cfg.obtener("mando.esquema", "estandar")
	gat_disparo, gat_correr = "rt", "lt"
	if mando.cfg.obtener("mando.intercambiar_palancas", False) or esquema == "zurdo":
		lx, ly, rx, ry = rx, ry, lx, ly
	if esquema == "zurdo":
		gat_disparo, gat_correr = "lt", "rt"
	elif esquema == "una_mano_izquierda" and ctx == "pie":
		rx, lx = lx, 0.0                  # palanca izquierda: arriba y abajo andan, a los lados gira; gatillo izquierdo dispara
		gat_disparo, gat_correr = "lt", ""
	elif esquema == "una_mano_derecha" and ctx == "pie":
		ly, rx, lx = ry, rx, 0.0          # palanca derecha: arriba y abajo andan, a los lados gira; gatillo derecho dispara
		ry = 0.0
		gat_disparo, gat_correr = "rt", ""
	curva = mando.cfg.obtener("mando.curva", "cuadratica")
	def giro_de(v):
		return v if curva == "lineal" else v * v * v if curva == "suave" else v * abs(v)
	if (mando.cfg.obtener("mando.movimiento_digital", False) or esquema == "digital") and ctx == "pie" and MODIFICADOR not in mando.pulsados:
		# Sin palancas (mando adaptativo, pulsadores): cruceta arriba y abajo andan, izquierda y derecha giran.
		p = mando.pulsados
		ly = (1.0 if "abajo" in p else 0.0) - (1.0 if "arriba" in p else 0.0) or ly
		rx = (1.0 if "derecha" in p else 0.0) - (1.0 if "izquierda" in p else 0.0) or rx

	sens = float(mando.cfg.obtener("mando.sensibilidad", 1.0))
	inv = -1 if mando.cfg.obtener("mando.invertir_y", False) else 1
	d = {"disparo": mando.gatillo(gat_disparo), "correr": mando.gatillo(gat_correr) if gat_correr else False}
	if ctx == "pie":
		d.update(adelante=-ly, lateral=lx, giro_delta=giro_de(rx) * vel_giro * sens * dt, cabeceo_delta=-ry * inv * 60.0 * sens * dt)
	elif ctx == "avion":
		cab = -ly if not invertir_avion else ly
		d.update(giro=lx, cabeceo=cab, adelante=-ry, lateral=rx, giro_axis=lx, cab_axis=cab)
	else:
		d.update(adelante=-ly, lateral=lx)
		if asiento_torreta:
			d.update(giro_delta=rx * 70.0 * sens * dt, cabeceo_delta=-ry * inv * 30.0 * sens * dt)
		else:
			d.update(giro=rx)
	return d


__all__ = ["Mando", "entrada_analogica", "POR_DEFECTO", "NOMENCLATURAS", "BOTONES", "CONTEXTOS", "math"]


def _id_de(control):
	"""El número con que SDL identifica un mando abierto (el de sus eventos), o None si no se sabe."""
	try:
		return control.as_joystick().get_instance_id()
	except Exception:
		try:
			return control.id
		except Exception:
			return None
