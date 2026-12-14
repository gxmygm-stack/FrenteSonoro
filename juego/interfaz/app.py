"""La aplicación: ventana, bucle, pila de pantallas, voz, audio, música, opciones y teclado.

- Una sola ventana de pygame con el foco del teclado. Muestra en grande el último mensaje para quien ve poco.
- Bucle a 60 fotogramas por segundo; cada pantalla recibe teclas y ``actualizar(dt)``.
- Ningún error cierra el juego: se registra con su traza, suena el error y se dice.
"""
from __future__ import annotations

import math
import os
import time
import webbrowser

import pygame

from .. import NOMBRE, VERSION
from ..audio import motor as motor_audio
from ..audio.musica import Musica
from ..audio.sonidos import Banco
from ..audio.voces import Voces
from ..nucleo import i18n, registro
from ..nucleo.config import Config
from ..nucleo.i18n import tr
from .teclado import Teclado
from .voz import Voz

log = registro.log("app")


class App:
	def __init__(self, pruebas: bool = False):
		self.pruebas = pruebas
		self.cfg = Config()
		i18n.cargar(self.cfg.obtener("general.idioma", "auto"))
		if pruebas:
			os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
			os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
		pygame.init()
		pygame.display.set_caption(f"{NOMBRE} {VERSION}")
		try:
			self.pantalla = pygame.display.set_mode((960, 600))
		except pygame.error:
			self.pantalla = pygame.Surface((960, 600))
		self.voz = Voz(sapi=self.cfg.obtener("general.voz_sapi"), muda=pruebas)
		self.voz.detalle = self.cfg.obtener("general.detalle_voz", "normal")
		from .voz import RITMOS
		self.voz.cps = RITMOS.get(self.cfg.obtener("general.ritmo_lector", "rapido"), RITMOS["rapido"])
		self.teclado = Teclado(self.cfg)
		self.teclado.proveedor_estado = self.estado_teclas
		medir = os.environ.get("FRENTESONORO_MEDIR_VOLUMEN") == "1"      # herramientas/medir_volumen.py: OpenAL de verdad, sin sonar
		self.motor = motor_audio.crear(self.cfg.obtener("audio.motor", "auto"), self.cfg.obtener("audio.hrtf", True), nulo=pruebas and not medir,
									   salida="medicion" if medir else os.environ.get("FRENTESONORO_SALIDA_3D") or self.cfg.obtener("audio.salida_3d", "auto"))
		self.aplicar_volumenes()
		self.banco = Banco(self.motor, self.cfg.obtener("audio.pack_sonidos", "serie"))
		self.banco.armas_variadas = bool(self.cfg.obtener("audio.tomas_variadas_armas", False))
		self.banco.al_avisar = self._aviso_sonidos
		self._avisos_sonidos: list = []
		self.voces = Voces(self.motor)
		self.musica = Musica(self.cfg.obtener("audio.musica_activa", True), self.cfg.obtener("audio.volumen_musica", 0.45), nula=pruebas)
		self.voz.al_hablar = self.motor.al_hablar
		self.voz.mostrar = self._mostrar
		self.pila: list = []
		self.corriendo = True
		self.reloj = pygame.time.Clock()
		self._texto = ""
		self._fuente = None
		self.aplicar_pantalla()
		self.t_inicio = time.monotonic()
		self.cfg.oyentes.append(self._opcion_cambiada)
		from .mando import Mando
		self.mando = Mando(self)
		log.info("Juego abierto: versión %s, audio %s (binaural=%s), voz %s", VERSION, self.motor.nombre, self.motor.binaural, self.voz.nombre_salida())

	# ------------------------------------------------------------------ opciones
	def aplicar_volumenes(self) -> None:
		c = self.cfg
		m = self.motor
		m.general = c.obtener("audio.volumen_general", 1.0)
		for cat, clave in (("efectos", "volumen_efectos"), ("ambiente", "volumen_ambiente"), ("vehiculos", "volumen_vehiculos"),
						   ("navegacion", "volumen_navegacion"), ("interfaz", "volumen_interfaz")):
			m.volumenes[cat] = c.obtener(f"audio.{clave}", 0.8)
		m.atenuacion_voz = max(0.0, 1.0 - float(c.obtener("audio.atenuacion_voz", 0.5))) if c.obtener("audio.atenuar_al_hablar", True) else 1.0
		m.mono = c.obtener("audio.mono", False)
		m.tono_senales = float(c.obtener("audio.tono_senales", 1.0))
		m.balance = float(c.obtener("audio.balance", 0.0))
		m.rango = c.obtener("audio.rango_dinamico", "normal")
		m.volumen_alertas = float(c.obtener("audio.volumen_alertas", 1.0))
		m.simplificar = bool(c.obtener("audio.simplificar_mezcla", False))
		m.realce_detras = float(c.obtener("audio.realce_detras", 0.5))
		m.alcance = str(c.obtener("audio.alcance", "normal"))
		m.realce_altura = float(c.obtener("audio.realce_altura", 0.03))
		m.eq_modo = c.obtener("audio.ecualizacion", "plana")
		m.eq_db = float(c.obtener("audio.realce_db", 6.0))
		motor_audio.configurar(self)              # 1.4.0: ducking, limitador, HRTF, ajuste por oído, propagación y supresión
		self._revisar_sonidos()
		self.voz.sencillo = bool(c.obtener("avisos.lenguaje_sencillo", False))
		self.voz.modo_braille = c.obtener("avisos.braille", "todo")
		from ..mundo import geometria as _geo
		_geo.UNIDADES["unidades"] = c.obtener("avisos.unidades", "metros")
		_geo.UNIDADES["exactas"] = bool(c.obtener("juego.distancias_exactas", True))
		_geo.UNIDADES["direccion"] = c.obtener("avisos.formato_direccion", "reloj")
		if getattr(self, "pila", None):
			self._repetir(self.pila[-1])


	def _revisar_sonidos(self) -> None:
		"""1.4.9: si el pack o la ecualización ya no son los de los sonidos cargados, se vuelven a preparar en segundo
		plano, sin congelar el juego (vale también para los perfiles y las opciones de fábrica)."""
		banco = self.__dict__.get("banco")
		if banco is None or not hasattr(banco, "recargar"):
			return
		pack = self.cfg.obtener("audio.pack_sonidos", banco.pack)
		try:
			banco.recargar(pack, motivo="pack" if pack != banco.pack else "ecualizacion")
		except Exception:
			log.exception("No se pudieron recargar los sonidos")

	def _aviso_sonidos(self, evento: str, motivo: str, por_ciento: int) -> None:
		"""La carga de sonidos en segundo plano avisa al empezar, cada 25 % y al acabar. Se dice al final del fotograma,
		detrás de lo que diga el menú (el valor que acabas de elegir)."""
		if evento == "inicio":
			texto = {"pack": tr("Cargando el pack..."), "oido": tr("Aplicando el ajuste de agudos de cada oído...")}.get(motivo, tr("Aplicando la ecualización..."))
		elif evento == "progreso":
			texto = tr("{p} % cargado.").format(p=por_ciento)
		else:
			texto = {"pack": tr("Pack cargado."), "oido": tr("Ajuste de agudos de cada oído aplicado.")}.get(motivo, tr("Ecualización aplicada."))
			if motivo == "pack":
				self.sonar("ui_aceptar")
		self.__dict__.setdefault("_avisos_sonidos", []).append(texto)

	def _opcion_cambiada(self, clave: str, valor) -> None:
		from ..nucleo import perfiles as _perfiles
		if not _perfiles.APLICANDO and clave != "general.perfil_activo" and not clave.startswith(("perfil.", "teclas", "general.primera_vez")) \
				and self.cfg.obtener("general.perfil_activo", "personalizado") != "personalizado":
			self.cfg.poner("general.perfil_activo", "personalizado")     # una opción suelta: el perfil pasa a personalizado

		if clave.startswith("pantalla."):
			self.aplicar_pantalla()
		if clave in ("audio.ecualizacion", "audio.realce_db"):
			self.aplicar_volumenes()                  # la ecualización va en los sonidos: se preparan en segundo plano
		if clave == "audio.pack_sonidos":
			self._revisar_sonidos()
		if clave.startswith(("avisos.", "controles.repeticion")) or clave == "juego.distancias_exactas":
			self.aplicar_volumenes()
		if clave == "controles.esquema_teclado":
			self.teclado.aplicar_esquema()

		if clave.startswith("audio.volumen") or clave in ("audio.atenuar_al_hablar", "audio.mono", "audio.tono_senales", "audio.atenuacion_voz",

														"audio.balance", "audio.rango_dinamico", "audio.simplificar_mezcla", "audio.realce_detras", "audio.realce_altura", "audio.alcance"):

			self.aplicar_volumenes()
			if clave == "audio.volumen_musica":
				self.musica.poner_volumen(valor)
		elif clave == "general.detalle_voz":
			self.voz.detalle = valor
		elif clave == "general.ritmo_lector":
			from .voz import RITMOS
			self.voz.cps = RITMOS.get(valor, RITMOS["rapido"])
		elif clave == "audio.tomas_variadas_armas":
			self.banco.armas_variadas = bool(valor)

	# ------------------------------------------------------------------ pila
	def poner(self, p) -> None:
		if self.pila:
			try:
				self.pila[-1].al_salir()
			except Exception:
				self.fallo("salir de una pantalla")
		self.pila.append(p)
		self._repetir(p)
		if p.musica:
			self.musica.poner(p.musica)
		try:
			p.al_entrar()
		except Exception:
			self.fallo("abrir una pantalla")

	def quitar(self, p=None) -> None:
		if not self.pila:
			return
		if p is None:
			p = self.pila[-1]
		if p not in self.pila:
			return
		era_arriba = self.pila[-1] is p
		try:
			p.al_salir()
		except Exception:
			self.fallo("cerrar una pantalla")
		self.pila.remove(p)
		if era_arriba and self.pila:
			arriba = self.pila[-1]
			self._repetir(arriba)
			if arriba.musica:
				self.musica.poner(arriba.musica)
			try:
				arriba.al_volver()
			except Exception:
				self.fallo("volver a una pantalla")
		if not self.pila:
			self.corriendo = False

	def volver_al_principal(self) -> None:
		"""Quita todo lo que haya encima del menú principal sin que cada pantalla intermedia hable, y vuelve a él."""
		if getattr(self, "musica", None) is not None:
			self.musica.era = ""                    # fuera de la partida, la música de siempre
		from .pantallas import MenuPrincipal
		while self.pila and not isinstance(self.pila[-1], MenuPrincipal):
			p = self.pila.pop()
			try:
				p.al_salir()
			except Exception:
				self.fallo("cerrar una pantalla")
		if not self.pila:
			self.poner(MenuPrincipal(self))
			return
		arriba = self.pila[-1]
		self._repetir(arriba)
		self.musica.poner(arriba.musica or "menu")
		try:
			arriba.al_volver()
		except Exception:
			self.fallo("volver al menú principal")

	def sustituir(self, p) -> None:
		if self.pila:
			viejo = self.pila.pop()
			try:
				viejo.al_salir()
			except Exception:
				self.fallo("cerrar una pantalla")
		self.poner(p)

	def _olvidar_pulsadas(self, vuelve: bool) -> None:
		"""Al irte a otra ventana y volver, se olvida lo que estaba pulsado: así una tecla o una palanca cuyo «soltar» se
		perdió fuera no se queda repitiéndose sola (foro, 1.4.7: un menú que subía sin parar y no dejaba hablar al lector)."""
		mando = getattr(self, "mando", None)
		if mando is not None:
			try:
				mando.soltar()
			except Exception:
				log.debug("No se pudo soltar el mando", exc_info=True)
		self._mod_solo = None
		self._mod_pegado = 0
		for nombre in ("_teclas_consumidas", "_teclas_espera", "_ultimas_teclas"):
			v = self.__dict__.get(nombre)
			if hasattr(v, "clear"):
				v.clear()
		ret = self.__dict__.get("retencion")
		if ret is not None and hasattr(ret, "olvidar"):
			ret.olvidar()
		pygame.key.set_repeat()                    # corta cualquier repetición en marcha
		if vuelve and self.pila:
			self._repetir(self.pila[-1])

	def _repetir(self, p) -> None:
		if p.repetir_teclas:
			pygame.key.set_repeat(int(self.cfg.obtener("controles.repeticion_retardo_ms", 400)), int(self.cfg.obtener("controles.repeticion_intervalo_ms", 45)))
		else:
			pygame.key.set_repeat()

	# ------------------------------------------------------------------ utilidades
	def sonar(self, clave: str, volumen: float = 1.0) -> None:
		self.motor.reproducir(self.banco.clave(clave), None, "interfaz", volumen)

	def fallo(self, que: str) -> None:
		log.exception("Error al %s", que)
		self.sonar("ui_error")
		self.voz.decir(tr("Ha ocurrido un error al {que}. Se ha guardado en el registro y el juego sigue.").format(que=tr(que)), True, 4)

	def abrir_web(self, url: str) -> None:
		try:
			webbrowser.open(url)
			self.voz.decir(tr("Abriendo en el navegador."), True)
		except Exception:
			self.fallo("abrir el navegador")

	def _mostrar(self, texto: str) -> None:
		self._texto = texto

	COLORES = {"normal": ((8, 10, 14), (240, 200, 90), (255, 255, 255)), "alto": ((0, 0, 0), (255, 255, 255), (255, 255, 255)),
			   "amarillo_negro": ((0, 0, 0), (255, 255, 0), (255, 255, 0)), "invertido": ((255, 255, 255), (0, 0, 0), (0, 0, 0))}

	def aplicar_pantalla(self) -> None:
		"""Pantalla completa, tamaño de letra y colores (Opciones, Pantalla; perfil de baja visión)."""
		if self.pruebas:
			return
		try:
			completa = bool(self.cfg.obtener("pantalla.completa", False))
			if completa != getattr(self, "_completa", False):
				self._completa = completa
				self.pantalla = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if completa else pygame.display.set_mode((960, 600))
			self._fuente = None
		except pygame.error:
			log.debug("No se pudo cambiar el modo de pantalla", exc_info=True)

	def indicar_sonido(self, texto: str, segundos: float = 1.5) -> None:
		"""Indicador visual de sonidos (opción de pantalla): una flecha y una palabra grandes, sin parpadeos."""
		if self.cfg.obtener("pantalla.indicador_sonidos", False):
			self._indicador = (texto, time.monotonic() + segundos)

	def _dibujar_partida(self, p, c_texto, fondo) -> None:
		"""En partida: el indicador de sonidos abajo y, si se quiere, un mapa sencillo de alto contraste a la derecha."""
		ind = getattr(self, "_indicador", None)
		ancho, alto = p.get_size()
		if ind and time.monotonic() < ind[1]:
			grande = pygame.font.SysFont("segoeui,arial", max(48, int(self.cfg.obtener("pantalla.tamano_letra", 30)) * 2), bold=True)
			s = grande.render(ind[0], True, c_texto)
			p.blit(s, (max(10, (ancho - s.get_width()) // 2), alto - s.get_height() - 20))
		if not self.cfg.obtener("pantalla.mapa_visual", False):
			return
		juego = next((x for x in reversed(self.pila) if type(x).__name__ == "PantallaJuego"), None)
		if juego is None or not getattr(juego, "estado", None):
			return
		lado = min(alto - 40, ancho // 2 - 20)
		x0, y0 = ancho - lado - 20, 20
		T = float(juego.mapa.tamano) or 1.0
		pygame.draw.rect(p, c_texto, (x0, y0, lado, lado), 3)

		def punto(pos):
			return int(x0 + pos[0] / T * lado), int(y0 + lado - pos[1] / T * lado)
		mi = (juego.yo or {}).get("equipo")
		for b in juego.estado.get("banderas", []):
			color = (0, 220, 255) if b.get("dueño") == mi else (255, 80, 40) if b.get("dueño") in ("A", "B") else (230, 230, 230)
			pygame.draw.circle(p, color, punto(b["pos"]), max(6, lado // 50), 0)
		for s in juego.estado.get("soldados", []):
			if s.get("vivo") and s.get("equipo") != mi and s.get("detectado"):
				pygame.draw.circle(p, (255, 40, 40), punto(s["pos"]), max(3, lado // 120))
		yo = juego.yo or {}
		if yo.get("pos"):
			cx, cy = punto(yo["pos"])
			r = max(8, lado // 40)
			ang = math.radians(juego.rumbo_oyente())
			pts = [(cx + math.sin(ang) * r * 1.6, cy - math.cos(ang) * r * 1.6), (cx + math.sin(ang + 2.5) * r, cy - math.cos(ang + 2.5) * r),
				   (cx + math.sin(ang - 2.5) * r, cy - math.cos(ang - 2.5) * r)]
			pygame.draw.polygon(p, (255, 255, 0), pts)

	def _dibujar(self) -> None:

		if self.pruebas:
			return
		try:
			tam = int(max(20, min(120, self.cfg.obtener("pantalla.tamano_letra", 30))))
			if self._fuente is None or getattr(self, "_tam_fuente", 0) != tam:
				pygame.font.init()
				self._fuente = pygame.font.SysFont("segoeui,arial", tam, bold=tam >= 48)
				self._tam_fuente = tam
			fondo, c_titulo, c_texto = self.COLORES.get(self.cfg.obtener("pantalla.contraste", "normal"), self.COLORES["normal"])
			p = self.pantalla
			ancho, alto = p.get_size()
			p.fill(fondo)
			y = 30
			titulo = self._fuente.render(f"{NOMBRE} {VERSION}", True, c_titulo)
			p.blit(titulo, (30, y))
			y += int(tam * 2)
			if not self.cfg.obtener("pantalla.subtitulos", True):
				pygame.display.flip()
				return
			palabras = self._texto.split()
			linea = ""
			for w in palabras:
				prueba = (linea + " " + w).strip()
				if self._fuente.size(prueba)[0] > ancho - 60:
					p.blit(self._fuente.render(linea, True, c_texto), (30, y))
					y += int(tam * 1.35)
					linea = w
					if y > alto - tam:
						break
				else:
					linea = prueba
			if linea and y <= alto - tam:
				p.blit(self._fuente.render(linea, True, c_texto), (30, y))
			self._dibujar_partida(p, c_texto, fondo)
			pygame.display.flip()

		except Exception:
			log.debug("Fallo al dibujar", exc_info=True)


	# ------------------------------------------------------------------ bucle
	MODIFICADORES = {pygame.K_LSHIFT: pygame.KMOD_SHIFT, pygame.K_RSHIFT: pygame.KMOD_SHIFT, pygame.K_LCTRL: pygame.KMOD_CTRL,
					 pygame.K_RCTRL: pygame.KMOD_CTRL, pygame.K_LALT: pygame.KMOD_ALT, pygame.K_RALT: pygame.KMOD_ALT}

	def _filtrar_teclas(self, lista: list) -> list:
		"""Ayudas de teclado de las opciones de controles: modificadores pegajosos (Mayúsculas, Control y Alt se pulsan y
		se sueltan antes de la tecla) y retardo de aceptación (la tecla tiene que estar pulsada un momento para contar)."""
		cfg = self.cfg
		if self.pruebas:
			return lista                              # los robots de prueba pulsan y sueltan en el mismo instante
		pegajosos = cfg.obtener("controles.modificadores_pegajosos", False)
		retardo = int(cfg.obtener("controles.retardo_aceptacion_ms", 0) or 0) / 1000.0

		if not pegajosos and not retardo and not getattr(self, "_teclas_espera", None):
			return lista
		ahora = time.monotonic()
		espera = self.__dict__.setdefault("_teclas_espera", {})
		out = []
		for ev in lista:
			mando = getattr(ev, "mando", False)
			if ev.type == pygame.KEYDOWN and not mando:
				if pegajosos:
					if ev.key in self.MODIFICADORES:
						self._mod_solo = ev.key
						out.append(ev)
						continue
					self._mod_solo = None
					pegado = getattr(self, "_mod_pegado", 0)
					if pegado:
						ev = pygame.event.Event(pygame.KEYDOWN, key=ev.key, mod=ev.mod | pegado, unicode=getattr(ev, "unicode", ""),
												scancode=getattr(ev, "scancode", 0))
						self._mod_pegado = 0
				if retardo and ev.key not in self.MODIFICADORES:
					espera[ev.key] = (ahora + retardo, ev)
					continue
			elif ev.type == pygame.KEYUP and not mando:
				if ev.key in espera:
					del espera[ev.key]                   # soltada antes de tiempo: no cuenta
				if pegajosos and ev.key in self.MODIFICADORES and getattr(self, "_mod_solo", None) == ev.key:
					self._mod_pegado = getattr(self, "_mod_pegado", 0) | self.MODIFICADORES[ev.key]
					nombre = {pygame.KMOD_SHIFT: tr("Mayúsculas"), pygame.KMOD_CTRL: tr("Control"), pygame.KMOD_ALT: tr("Alt")}[self.MODIFICADORES[ev.key]]
					texto = tr("{m} pegado para la siguiente tecla.").format(m=nombre)
					if not getattr(self, "_pegado_explicado", False):
						# La primera vez de la sesión se dice de dónde viene y cómo se quita: lo activan los perfiles
						# «Una mano» y «Temblor», y quien no lo sabía no entendía el aviso (foro, 1.4.7).
						self._pegado_explicado = True
						texto += " " + tr("Lo hacen los modificadores pegajosos; se quitan en Opciones, Controles y automatismos.")
					self.voz.decir(texto, True, 2)
			out.append(ev)
		for k, (hasta, ev) in list(espera.items()):
			if ahora >= hasta:
				del espera[k]
				out.append(ev)                           # se ha mantenido lo bastante: cuenta
		return out

	def lector_reenvia_teclas(self) -> bool:
		"""¿La voz sale por JAWS? JAWS reenvía las flechas pulsando y soltando a la vez (ver ``RetencionLector``)."""
		ahora = time.monotonic()
		cache = self.__dict__.get("_jaws_cache")
		if cache is None or ahora - cache[0] > 5.0:
			try:
				nombre = str(self.voz.nombre_salida()).lower()
			except Exception:
				nombre = ""
			forzar = getattr(self, "cfg", None) is not None and bool(self.cfg.obtener("controles.flechas_lector", False))
			cache = (ahora, forzar or "jaws" in nombre)
			self._jaws_cache = cache
			if cache[1] and not self.pruebas and self.__dict__.get("gancho_flechas") is None:
				from .gancho_jaws import GanchoFlechas
				self.gancho_flechas = GanchoFlechas()
				self.gancho_flechas.iniciar()        # ve las flechas antes que JAWS (solo mira, las deja pasar)
		return cache[1]

	def con_mando(self) -> bool:
		"""¿Se juega con el mando? Hay uno activo y es lo último que se ha tocado (o no se ha tocado nada aún). Los
		tutoriales y algunos avisos dicen entonces los botones del mando en vez de las teclas."""
		mando = self.__dict__.get("mando")
		if mando is None or not mando.activo:
			return False
		return mando.t_uso >= self.__dict__.get("t_teclado", 0.0)

	def estado_teclas(self):
		"""Las teclas pulsadas ahora, contando las que el lector reenvía como pulsaciones sueltas."""
		from .teclado import EstadoTeclas
		ret = self.__dict__.get("retencion")
		jaws = self.lector_reenvia_teclas()
		gancho = self.__dict__.get("gancho_flechas") if jaws else None
		fisicas = gancho.estado if gancho is not None and gancho.activo and pygame.key.get_focused() else None
		return EstadoTeclas(pygame.key.get_pressed(), ret if jaws else None, time.monotonic(), fisicas)

	# 1.4.9 (foro: draco_malfoy, elgamer26, phenrir): si el juego se atasca un momento (un menú que tardaba en cada
	# tecla, cargar un pack, un antivirus lento), las repeticiones de una tecla mantenida se amontonan y, al soltarla, el
	# menú seguía moviéndose solo, sin dejar hablar al lector ni atender Escape, hasta que el juego se colgaba. En una
	# misma tanda de eventos solo cuentan las primeras pulsaciones de cada tecla; las sueltas pasan todas.
	MAX_PULSACIONES_POR_TANDA = 2

	@classmethod
	def _limitar_repeticiones(cls, lista: list) -> list:
		vistas: dict[int, int] = {}
		out = []
		for ev in lista:
			if ev.type == pygame.KEYDOWN and not getattr(ev, "mando", False):
				n = vistas.get(ev.key, 0) + 1
				vistas[ev.key] = n
				if n > cls.MAX_PULSACIONES_POR_TANDA:
					continue
			out.append(ev)
		if len(out) < len(lista):
			log.info("Descartadas %d pulsaciones repetidas acumuladas", len(lista) - len(out))
		return out

	def paso(self, dt: float, eventos=None) -> None:
		lista = self._limitar_repeticiones(self._filtrar_teclas(list(eventos if eventos is not None else pygame.event.get())))
		if self.lector_reenvia_teclas():
			from .teclado import RetencionLector
			ret = self.__dict__.get("retencion")
			if ret is None:
				ret = self.retencion = RetencionLector()
			ahora = time.monotonic()
			for ev in lista:
				if ev.type in (pygame.KEYDOWN, pygame.KEYUP) and not getattr(ev, "mando", False):
					ret.registrar(ev.type, ev.key, ahora)

		mando = getattr(self, "mando", None)
		if mando is not None:
			extra = []
			for ev in lista:
				if ev.type in (pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERBUTTONUP, pygame.CONTROLLERAXISMOTION, pygame.CONTROLLERDEVICEADDED,
							   pygame.CONTROLLERDEVICEREMOVED):
					try:
						extra.extend(mando.evento(ev))
					except Exception:
						self.fallo("atender el mando")
			try:
				extra.extend(mando.actualizar(dt))
			except Exception:
				self.fallo("atender el mando")
			lista.extend(extra)
		for ev in lista:
			if ev.type == pygame.QUIT:
				self.salir()
				return
			if ev.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWFOCUSGAINED):
				self._olvidar_pulsadas(ev.type == pygame.WINDOWFOCUSGAINED)
				continue
			if not self.pila:
				continue
			arriba = self.pila[-1]
			try:
				if ev.type == pygame.KEYDOWN:
					rebote = int(self.cfg.obtener("controles.antirrebote_ms", 0) or 0)
					if rebote and not getattr(ev, "mando", False):
						ahora = time.monotonic()
						ultimas = self.__dict__.setdefault("_ultimas_teclas", {})
						if ahora - ultimas.get(ev.key, -9) < rebote / 1000.0:
							continue                     # pulsación repetida sin querer (temblor): se ignora
						ultimas[ev.key] = ahora
					consumidas = self.__dict__.setdefault("_teclas_consumidas", set())
					real = not getattr(ev, "mando", False)
					if real:
						self.t_teclado = time.monotonic()
					if real and ev.key in consumidas:
						continue                         # repetición de la tecla que acaba de abrir o cerrar una pantalla
					arriba.tecla(ev)
					if real and (not self.pila or self.pila[-1] is not arriba):
						consumidas.add(ev.key)           # no cuenta otra vez hasta soltarla (Escape cierra la ayuda, no abre la pausa)

				elif ev.type == pygame.KEYUP:
					self.__dict__.setdefault("_teclas_consumidas", set()).discard(ev.key)
					arriba.soltar(ev)
				elif ev.type == pygame.TEXTINPUT:
					arriba.texto(ev.text)
			except Exception:
				self.fallo("atender una tecla")
		for p in list(self.pila):
			if getattr(p, "siempre_activa", False) or (self.pila and p is self.pila[-1]):
				try:
					p.actualizar(dt)
				except Exception:
					self.fallo("actualizar la pantalla")
		banco = self.__dict__.get("banco")
		if banco is not None and getattr(banco, "cargando", None) is not None and banco.cargando():
			try:
				banco.actualizar()                    # 1.4.9: los sonidos que se cargan en segundo plano, poco a poco
			except Exception:
				self.fallo("cargar los sonidos")
				banco.cancelar()
		avisos = self.__dict__.get("_avisos_sonidos")
		if avisos:
			for texto in avisos:
				self.voz.decir(texto, False, 2)
			avisos.clear()
		self.voz.actualizar()
		self.motor.actualizar()
		self.musica.actualizar()

	def bucle(self) -> None:
		frames = 0
		while self.corriendo:
			dt = self.reloj.tick(60) / 1000.0
			self.paso(min(dt, 0.1))
			frames += 1
			if frames % 6 == 0:
				self._dibujar()
		self.cerrar()

	def salir(self) -> None:
		self.corriendo = False

	def cerrar(self) -> None:
		log.info("Cerrando el juego")
		try:
			if hasattr(self.__dict__.get("banco"), "cancelar"):
				self.banco.cancelar()                 # una carga de sonidos a medias se para
		except Exception:
			log.exception("Fallo al parar la carga de sonidos")
		try:
			if self.__dict__.get("gancho_flechas") is not None:
				self.gancho_flechas.parar()
		except Exception:
			log.exception("Fallo al quitar el gancho de las flechas")
		try:
			self.cfg.guardar()
			self.musica.parar()
			self.motor.cerrar()
		except Exception:
			log.exception("Fallo al cerrar")
		pygame.quit()
