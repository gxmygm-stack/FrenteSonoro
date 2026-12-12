"""Lo que la red y la comunidad añaden a la pantalla de la partida (PantallaJuego.red).

- Chat de voz (pulsar para hablar a los cercanos o por la radio de escuadra) y chat de texto leído con una voz por
  canal, también el de escuadra.
- Reglas del servidor: se anuncian al entrar y se apagan las ayudas no permitidas mientras dura la partida.
- Votación del siguiente mapa, anuncios del campeón y de los eventos, parte de guerra, progreso al terminar.
- Sin conexión: estadísticas y experiencia en el perfil local, campeón de la ronda y grabación de la repetición.
- Repeticiones y espectador: las teclas de siempre sirven para mirar (Tab sigue a otro soldado, T oyente libre,
  R pausa, 1 a 5 la velocidad, Re Pág y Av Pág... ver ``accion``).

La pantalla de la partida llama a ``accion`` (True si la ha hecho), ``evento`` (True si no hay que seguir tratándolo),
``actualizar`` y ``cerrar``. Nada de aquí puede romper la partida: los fallos se anotan y se sigue.
"""
from __future__ import annotations

import time

from ..nucleo import registro
from ..nucleo.i18n import tr

log = registro.log("en_partida")


class ComplementoRed:
	def __init__(self, juego):
		self.j = juego
		self.app = juego.app
		self.cfg = juego.app.cfg
		self.f = juego.f
		self.en_red = bool(getattr(self.f, "en_red", False))
		self.espectador = bool(getattr(self.f, "es_espectador", False))
		self.repeticion = bool(getattr(self.f, "es_repeticion", False))
		self.info = getattr(self.f, "info", {}) or {}
		self.reglas = self.info.get("reglas", {}) if self.en_red else {}
		self.chat = None
		self.lector = None
		self.hablando: tuple | None = None        # (canal, origen «teclado»/«mando», acción)
		self.contador = None
		self.grabador = None
		self.variantes = {}
		self.anunciado = False
		self.fin_contado = False
		self.votacion = None
		self._iniciar()

	def _iniciar(self) -> None:
		try:
			from ..audio.chat_voz import LectorChat
			self.lector = LectorChat(self.app)
		except Exception:
			log.exception("Sin lectura del chat por voces")
		try:
			from . import progreso
			self.variantes = progreso.aplicar_variantes(self.cfg.obtener("red.variantes", {}) or {})
		except Exception:
			log.exception("No se pudieron poner las variantes de época")
		if self.en_red and not self.espectador:
			try:
				from . import reglas
				reglas.forzar_en_cliente(self.cfg, self.reglas)
			except Exception:
				log.exception("No se pudieron aplicar las reglas del servidor")
			if self.reglas.get("chat_voz", True) and hasattr(self.f, "mandar"):
				try:
					from ..audio.voz_red import ChatVoz
					self.chat = ChatVoz(self.app.motor, self.cfg, self.f.mandar, self._posicion_de)
					self.chat.al_empezar = self._al_empezar_voz
					self.f.al_voz = self.chat.recibir
					for m in list(getattr(self.f, "voz_recibida", [])):
						self.chat.recibir(m)
				except Exception:
					log.exception("Sin chat de voz")
		elif not self.en_red and not self.repeticion and getattr(self.f, "sim", None) is not None:
			self._iniciar_local()

	def _iniciar_local(self) -> None:
		from . import progreso
		sim = self.f.sim
		jid = self.f.jugador_id

		def humanos():
			return {jid: (self.cfg.obtener("general.nombre_jugador", "Soldado"), self.cfg.obtener("red.clan", ""))}
		self.contador = progreso.Contador(sim, humanos)          # sin conexión, el final ya lo cuenta la pantalla de resultados
		self.f.oyentes.append(self.contador.eventos)
		import os
		pruebas = getattr(self.app, "pruebas", False) and not os.environ.get("FRENTE_GRABAR_PRUEBAS")
		if self.cfg.obtener("red.grabar_repeticiones", True) and self.j.tutorial is None and not pruebas:
			try:
				from .repeticion import Grabador, podar
				podar(int(self.cfg.obtener("red.repeticiones_guardadas", 10)) - 1)
				self.grabador = Grabador(sim, self.f.ficha_mapa, jugador=jid)
				self.f.oyentes.append(self.grabador.paso)
			except Exception:
				log.exception("No se puede grabar la repetición")

	# ------------------------------------------------------------------ utilidades
	def _posicion_de(self, sid):
		for s in self.j.estado.get("soldados", []):
			if s.get("id") == sid:
				return tuple(s["pos"])
		return None

	def _decir(self, texto: str, prioridad: int = 2, interrumpir: bool = False) -> None:
		if interrumpir:
			self.app.voz.decir(texto, True, prioridad)
		else:
			self.app.voz.aviso(texto, prioridad, 10)

	def _radio(self, texto: str) -> None:
		self.j.audio.sonar("radio_on", None, "interfaz", 0.6)
		self._decir(texto, 2)

	def _anunciar_local(self, texto: str, equipo=None) -> None:
		self._radio(texto)

	def _al_empezar_voz(self, nombre: str, canal: str) -> None:
		if canal == "escuadra":
			self.j.audio.sonar("radio_on", None, "interfaz", 0.4)
			if self.cfg.obtener("red.anunciar_hablante", True):
				self.app.voz.aviso(tr("Radio: {n}.").format(n=nombre), 1, 3)

	# ------------------------------------------------------------------ acciones
	def accion(self, aid: str, ctx: str) -> bool:
		try:
			if self.repeticion or self.espectador:
				if self._accion_espectador(aid):
					return True
			if aid in ("hablar", "hablar_radio"):
				self._hablar("cerca" if aid == "hablar" else "escuadra", aid)
				return True
			if aid == "chat_escuadra":
				if not self.en_red:
					self._decir(tr("El chat de escuadra solo funciona en las partidas en red."), 3, True)
					return True
				from ..interfaz.menus import EntradaTexto
				self.app.poner(EntradaTexto(self.app, tr("Mensaje a tu escuadra"), lambda t: t and self.f.chat(t, False, "escuadra")))
				return True
			if aid in ("chat", "chat_equipo") and self.en_red and hasattr(self.f, "mandar"):
				return False
			if aid == "menu_red":
				from ..interfaz.pantallas_red import menu_red_partida
				menu_red_partida(self.app, self.j)
				return True
		except Exception:
			self.app.fallo("hacer una acción de red")
			return True
		return False

	def _hablar(self, canal: str, aid: str) -> None:
		if not self.en_red or self.chat is None:
			self._decir(tr("El chat de voz solo funciona en las partidas en red con un servidor que lo permita."), 3, True)
			return
		if self.hablando is not None:
			self.chat.parar()
			self.hablando = None
			self.j.audio.sonar("radio_off" if canal == "escuadra" else "voz_soltar", None, "interfaz", 0.4)
			return
		if not self.chat.empezar(canal, sintetica=bool(getattr(self.app, "pruebas", False))):
			if self.chat.error_microfono == "sin_sounddevice":
				self._decir(tr("No se puede hablar: falta el módulo sounddevice para el micrófono."), 3, True)
			else:
				self._decir(tr("No se puede abrir el micrófono: {e}").format(e=self.chat.error_microfono), 3, True)
			return
		mando = getattr(self.app, "mando", None)
		origen = "mando" if mando is not None and mando.activo and any(mando.accion_de(b, self._ctx_mando()) == aid for b in mando.pulsados) else "teclado"
		self.hablando = (canal, origen, aid)
		self.j.audio.sonar("radio_on" if canal == "escuadra" else "voz_hablar", None, "interfaz", 0.4)

	def _ctx_mando(self) -> str:
		c = self.j.contexto()
		return c if c in ("pie", "vehiculo", "avion") else "pie"

	def _seguir_hablando(self) -> bool:
		"""Con «mantener»: ¿sigue pulsada la tecla o el botón de hablar?"""
		canal, origen, aid = self.hablando
		if self.cfg.obtener("red.modo_hablar", "mantener") != "mantener":
			return True
		if origen == "mando":
			mando = getattr(self.app, "mando", None)
			return mando is not None and any(mando.accion_de(b, self._ctx_mando()) == aid for b in mando.pulsados)
		try:
			return self.app.teclado.pulsada(aid)
		except Exception:
			return False

	def _accion_espectador(self, aid: str) -> bool:
		f = self.f
		if aid in ("blanco_sig", "blanco_ant"):
			if self.repeticion:
				n = f.seguir(1 if aid == "blanco_sig" else -1)
				self._decir(tr("Siguiendo a {n}.").format(n=n), 3, True)
			else:
				f.mandar({"tipo": "espectador", "orden": "sig" if aid == "blanco_sig" else "ant"})
			return True
		if aid == "encarar":
			if self.repeticion:
				f.libre()
			else:
				f.mandar({"tipo": "espectador", "orden": "libre"})
			self._decir(tr("Oyente libre: muévete con las teclas de andar y girar."), 3, True)
			return True
		if not self.repeticion:
			return aid in ("disparar", "usar", "recargar", "granada", "cuchillo", "herramienta", "saltar", "agachar", "tumbar", "cambiar_soldado")
		if aid == "recargar":
			f.pausa_usuario = not f.pausa_usuario
			self._decir((tr("Pausa.") if f.pausa_usuario else tr("Seguimos.")) + " " + f.posicion_texto(), 3, True)
			return True
		if aid.startswith("arma_") and aid[5:].isdigit():
			from .repeticion import VELOCIDADES
			i = int(aid[5:]) - 1
			if 0 <= i < len(VELOCIDADES):
				f.poner_velocidad(VELOCIDADES[i])
				self._decir(tr("Velocidad {v}.").format(v=str(VELOCIDADES[i]).replace(".0", "")), 3, True)
			return True
		if aid == "giro_45_izq" or aid == "giro_45_der":
			f.saltar(-30 if aid == "giro_45_izq" else 30)
			self._decir(f.posicion_texto(), 3, True)
			return True
		if aid == "objetivo":
			self._decir(f.posicion_texto(), 3, True)
			return True
		if aid == "ayuda":
			self._decir(tr("Repetición. Tab y mayúsculas más Tab: seguir al siguiente o al anterior soldado. T: oyente libre, que se mueve con las teclas de andar y girar. "
						   "R: pausa. 1 a 5: velocidad, de la mitad a ocho veces. Coma y punto: 30 segundos atrás o adelante. K: en qué minuto estás. "
						   "Las demás teclas de información funcionan como en la partida. Escape para salir."), 3, True)
			return True
		return aid in ("disparar", "usar", "granada", "cuchillo", "herramienta", "saltar", "agachar", "tumbar", "cambiar_soldado", "reaparecer")

	# ------------------------------------------------------------------ eventos
	def evento(self, e: dict) -> bool:
		t = e.get("tipo", "")
		try:
			if t in ("chat", "chat_equipo"):
				self.j.audio.sonar("chat", None, "interfaz", 0.6)
				canal = "equipo" if t == "chat_equipo" else "todos"
				if self.lector is not None:
					self.lector.leer(canal, e.get("quien_nombre", ""), e.get("texto", ""))
				else:
					self.app.voz.aviso(f"{tr('Todos') if canal == 'todos' else tr('Equipo')}, {e.get('quien_nombre', '')}: {e.get('texto', '')}", 2, 12)
				return True
			if t == "oleada":
				self._oleada(e)
				return True
			if t.startswith("com_"):
				self._com(t[4:], e)
				return True
		except Exception:
			log.exception("Fallo al tratar el evento de comunidad %s", t)
			return True
		return False

	def _oleada(self, e: dict) -> None:
		est = e.get("estado")
		if est == "espera":
			self._radio(tr("Preparaos: la oleada {n} de {t} llega en {s} segundos.").format(n=e.get("numero", 1), t=e.get("total", 0), s=e.get("segundos", 0)))
		elif est == "empieza":
			self.j.audio.sonar("oleada_llega", None, "interfaz", 0.7)
			self._radio(tr("¡Oleada {n} de {t}! {e} enemigos.").format(n=e.get("numero", 1), t=e.get("total", 0), e=e.get("enemigos", 0)))
		elif est == "superada":
			self._radio(tr("Oleada {n} superada. Respiro de {s} segundos: curaos y reabasteceos.").format(n=e.get("numero", 1), s=e.get("segundos", 0)))

	def _com(self, tipo: str, e: dict) -> None:
		from ..interfaz.menus import Dialogo
		if tipo == "chat_escuadra":
			self.j.audio.sonar("chat", None, "interfaz", 0.6)
			if self.lector is not None:
				self.lector.leer("escuadra", e.get("quien_nombre", ""), e.get("texto", ""))
			else:
				self.app.voz.aviso(f"{tr('Escuadra')}, {e.get('quien_nombre', '')}: {e.get('texto', '')}", 2, 12)
		elif tipo == "anuncio":
			if e.get("narrador"):
				self._decir(str(e.get("texto", "")), 3)          # el narrador de la operación, entre días
			elif e.get("radio"):
				self._radio(str(e.get("texto", "")))
			else:
				self.j.audio.sonar("aviso_admin" if e.get("admin") else "chat", None, "interfaz", 0.8)
				self._decir(str(e.get("texto", "")), 3)
		elif tipo == "votacion":
			from ..interfaz.pantallas_red import MenuVotacion
			self.j.audio.sonar("votacion_abierta", None, "interfaz", 0.7)
			self.votacion = MenuVotacion(self.app, self.j, e.get("opciones", []), float(e.get("segundos", 20)))
			self.app.poner(self.votacion)
		elif tipo == "voto_recibido":
			pass
		elif tipo == "resultado_votacion":
			if self.votacion is not None and self.votacion in self.app.pila:
				self.app.quitar(self.votacion)
			self.votacion = None
			self._radio(tr("Siguiente mapa: {m}, con {v} votos.").format(m=e.get("nombre", ""), v=e.get("votos", 0)))
		elif tipo == "progreso":
			c = e.get("cuentas", {})
			texto = tr("Has ganado {x} de experiencia. Rango: {r}.").format(x=int(c.get("experiencia", 0)), r=e.get("rango", ""))
			if e.get("insignias"):
				texto += " " + tr("Insignias nuevas: {i}.").format(i=", ".join(e["insignias"]))
			self._decir(texto, 2)
		elif tipo == "admin":
			lista = e.get("lista")
			if lista is not None:
				lineas = [self._linea_jugador(x) if isinstance(x, dict) and "nombre" in x and "equipo" in x else (x.get("nombre", "") if isinstance(x, dict) else str(x))
						  for x in lista]
				self.app.poner(Dialogo(self.app, str(e.get("texto", "")), lineas or [tr("Nadie.")]))
			else:
				self.app.sonar("ui_aceptar" if e.get("ok") else "ui_error")
				self._decir(str(e.get("texto", "")), 3, True)
		elif tipo == "clasificacion":
			from ..interfaz.pantallas_red import mostrar_clasificacion
			mostrar_clasificacion(self.app, e.get("lista", []), e.get("orden", "experiencia"), bool(e.get("clanes")))
		elif tipo == "jugadores":
			from ..interfaz.pantallas_red import MenuJugadores
			self.app.poner(MenuJugadores(self.app, self, e.get("lista", [])))
		elif tipo == "estadisticas":
			from . import progreso
			self.app.poner(Dialogo(self.app, tr("Tus estadísticas en este servidor"), progreso.describir(e.get("est", {}), e.get("nacion", ""))))
		elif tipo == "espectando":
			n = e.get("nombre")
			self._decir(tr("Siguiendo a {n}.").format(n=n) if n else tr("Oyente libre: muévete con las teclas de andar y girar."), 3, True)
		elif tipo == "partida_nueva":
			self._partida_nueva()

	@staticmethod
	def _linea_jugador(x: dict) -> str:
		partes = [x.get("nombre", "")]
		if x.get("clan"):
			partes[0] = f"[{x['clan']}] {partes[0]}"
		if x.get("espectador"):
			partes.append(tr("espectador"))
		else:
			partes.append(tr("equipo {e}, escuadra {n}").format(e=x.get("equipo", ""), n=x.get("escuadra", 0)))
		if x.get("admin"):
			partes.append(tr("administrador"))
		return ", ".join(partes)

	def _partida_nueva(self) -> None:
		"""El servidor ha empezado otra partida (otro mapa): se reconstruye el mapa y se sigue en el servidor."""
		from ..mundo import catalogo
		from ..mundo.navegacion import Navegacion
		f = self.f
		f.mapa = catalogo.construir(f.ficha_mapa)
		j = self.j
		j.mapa = f.mapa
		j.jid = f.jugador_id
		j.nav = Navegacion(f.mapa)
		try:
			j.audio.parar_todo()
			from ..interfaz.audio_mundo import AudioMundo
			j.audio = AudioMundo(self.app, f.mapa, j.jid)
			j.audio.motor.ocluir = j.audio._ocluir if self.cfg.obtener("audio.oclusion", True) else None
		except Exception:
			log.exception("No se pudo preparar el audio del mapa nuevo")
		j.fin_mostrado = False
		j.aparicion_abierta = False
		j.baliza = None
		self.info = getattr(f, "info", {}) or {}
		while self.app.pila and self.app.pila[-1] is not j and j in self.app.pila:
			self.app.quitar(self.app.pila[-1])
		self.anunciado = False
		self._decir(tr("Partida nueva en {m}. {modo}").format(m=f.mapa.nombre, modo=self.info.get("nombre_modo", "")), 3, True)

	# ------------------------------------------------------------------ cada fotograma
	def actualizar(self, dt: float) -> None:
		try:
			self._actualizar(dt)
		except Exception:
			log.exception("Fallo en la parte de red y comunidad de la partida")

	def _actualizar(self, dt: float) -> None:
		if not self.anunciado and self.j.t > 2.5:
			self.anunciado = True
			self._anunciar_entrada()
		if self.lector is not None:
			self.lector.actualizar()
		if self.chat is not None:
			if self.hablando is not None and not self._seguir_hablando():
				canal = self.hablando[0]
				self.chat.parar()
				self.hablando = None
				self.j.audio.sonar("radio_off" if canal == "escuadra" else "voz_soltar", None, "interfaz", 0.4)
			self.chat.actualizar(dt)
		if self.contador is not None and not self.fin_contado and self.j.estado.get("terminada"):
			self.fin_contado = True
			self._fin_local()

	def _anunciar_entrada(self) -> None:
		partes = []                              # en red, las reglas, el parte de guerra y los eventos van en el briefing
		if self.espectador:
			partes.append(tr("Estás de espectador. Tab sigue a otro soldado y T pasa al oyente libre."))
		if self.repeticion:
			partes.append(tr("Repetición. F1 para sus teclas."))
		elif not self.en_red and getattr(self.j, "tutorial", None) is None:     # en un tutorial, solo sus instrucciones
			from . import progreso
			ev = progreso.texto_eventos()
			if ev:
				partes.append(ev)
		if partes:
			self.app.voz.aviso(" ".join(partes), 1, 30)

	def _fin_local(self) -> None:
		from . import progreso
		est = self.j.estado
		cuentas, _campeon = self.contador.terminar(est.get("ganador", ""), (time.monotonic() - self.j.t_inicio) / 60.0)
		c = cuentas.get(self.f.jugador_id)
		if c is None:
			return
		reg = progreso.Registro.local()
		nombre = self.cfg.obtener("general.nombre_jugador", "Soldado")
		yo = self.j.yo or {}
		nacion = progreso.nacion_de(self.f.sim, yo.get("equipo", "A"))
		nuevas = reg.sumar(nombre, c, self.cfg.obtener("red.clan", ""), nacion)
		reg.guardar()
		est_j = reg.jugador(nombre)
		xp_n = est_j.get("por_nacion", {}).get(nacion, est_j.get("experiencia", 0))
		texto = tr("Has ganado {x} de experiencia. Rango: {r}.").format(x=int(c.get("experiencia", 0)), r=progreso.nombre_rango(xp_n, nacion))
		if nuevas:
			texto += " " + tr("Insignias nuevas: {i}.").format(i=", ".join(progreso.texto(i["nombre"]) for i in nuevas))
		self.app.voz.aviso(texto, 1, 30)

	def cerrar(self) -> None:
		try:
			if self.chat is not None:
				self.chat.cerrar()
			if self.grabador is not None:
				self.grabador.cerrar()
			if hasattr(self.cfg, "quitar_forzadas"):
				self.cfg.quitar_forzadas()
			from . import progreso
			progreso.deshacer_variantes(self.variantes)
		except Exception:
			log.exception("Fallo al cerrar la parte de red de la partida")
