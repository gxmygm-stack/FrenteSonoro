"""La pantalla de la partida.

- Convierte el teclado en intenciones (Entrada) según el contexto: a pie, conduciendo, en una torreta, pilotando un
  avión, en un barco o en un emplazamiento fijo.
- Convierte los eventos de la simulación en sonido 3D y en voz, con prioridades: las amenazas antes que la
  información, y nada se repite cada fotograma.
- Ayudas de orientación (dónde estoy, brújula, escáner, radar, baliza de ruta), de puntería (tono guía y blanco
  elegido, solo con enemigos que tu equipo ve de verdad), de vuelo (variómetro, horizonte, pérdida, suelo, asistente
  de altura y rumbo, guía de pista) y de conducción (sensor de proximidad y sonda).
"""
from __future__ import annotations

import math
import time

import pygame

from ..mundo import geometria as geo
from ..nucleo import registro
from ..nucleo.i18n import tr
from ..simulacion import datos
from ..simulacion.entidades import ALTURA_PECHO, Entrada
from . import ayudas
from .audio_mundo import AudioMundo
from .menus import Pantalla

log = registro.log("juego")

AVISOS = {
	"no_escalera": "No estás dentro de un edificio con escalera.", "lejos_escalera": "La escalera está más allá; usa el escáner con la Q.",
	"sin_planta": "No hay más plantas en esa dirección.", "nada_que_usar": "No hay nada que usar aquí.", "asiento_ocupado": "Ese asiento está ocupado.",
	"sin_asiento": "No hay otro asiento libre.", "sin_armas": "En este asiento no hay armas.", "sin_ranura": "No tienes nada en esa ranura.",
	"sin_granadas": "No te quedan granadas.", "nadie_herido": "No hay nadie herido cerca.", "nadie_sin_municion": "Nadie cerca necesita munición.",
	"nada_que_reparar": "No hay ningún vehículo dañado a tu alcance.", "nada_a_la_vista": "No ves enemigos en esa dirección.",
	"limite_mapa": "Límite del campo de batalla.", "agua_profunda": "Agua demasiado profunda para este vehículo.", "pendiente": "Pendiente demasiado fuerte.",
	"poco_fondo": "Poco fondo: el barco no puede seguir.", "fuera_zona": "Estás saliendo del campo de batalla. Da la vuelta.",
	"torpedo_hondo": "Demasiado hondo para lanzar: sube a cota periscópica, 12 metros o menos.",
	"sumergido_no_dispara": "Sumergido: el cañón de cubierta no dispara. Sal a la superficie.", "fondo_cerca": "¡Fondo cerca! No puedes bajar más.",
	"municion_recogida": "Has recogido munición.", "no_sangras": "No estás sangrando.",
	"nadie_conduce": "Nadie conduce. Para que lo lleve un soldado de tu escuadra, abre las órdenes y elige «Conduce tú».",
	"conducir_sin_vehiculo": "Para mandar «Conduce tú» tienes que ir en un vehículo.", "ya_conduces": "Ya llevas tú el volante.",
	"nadie_a_bordo_conduce": "En vuelo solo puede tomar los mandos un compañero que vaya a bordo, y no hay ninguno.",
	"nadie_para_conducir": "No hay ningún soldado de tu escuadra cerca que pueda conducir.",
	"sin_sitio_conductor": "No queda ningún asiento libre al que pasarte: no puede conducir otro.",
	"pista_crateres": "La pista está llena de cráteres: no puedes coger velocidad para despegar.",
	"sin_culata": "No llevas un arma larga con la que dar un culatazo.",

	"cambio_sin_companeros": "No hay ningún compañero de tu pelotón al que puedas tomar.",

	"cambio_espera": "Espera un poco antes de cambiar otra vez de soldado.",
	"cambio_bajo_fuego": "Ahora no: estáis bajo fuego. Ponte a cubierto primero.",
	"cambio_desactivado": "El cambio de soldado está desactivado.",
}
RADIO = [("recibido", "Recibido."), ("negativo", "Negativo."), ("gracias", "Gracias."), ("medico", "¡Necesito un médico!"),
		 ("municion", "¡Necesito munición!"), ("reparacion", "¡Necesito reparación!"), ("enemigo_localizado", "¡Enemigo localizado!"),
		 ("cubridme", "¡Cubridme!"), ("ataque", "¡Al ataque!"), ("defended", "¡Defended la posición!"), ("retirada", "¡Retirada!"),
		 ("transporte", "¡Necesito transporte!"), ("subid", "¡Subid, nos vamos!"), ("apoyo_aereo", "¡Pedimos apoyo aéreo!"),
		 ("artilleria", "¡Pedimos fuego de artillería!"), ("bandera_peligro", "¡La bandera está en peligro!")]
ORDENES = [("orden_seguidme", "Seguidme"), ("orden_cubridme", "Cubridme"), ("orden_defender", "Defended aquí"), ("orden_atacar", "Atacad una bandera"),
		   ("orden_flanquear", "Flanquead una bandera por un costado"), ("orden_reagrupar", "Reagrupaos conmigo"),
		   ("orden_alto_el_fuego", "Alto el fuego: no disparéis si no os disparan"), ("orden_subid", "Subid a mi vehículo"),
		   ("orden_conducir", "Conduce tú: un soldado lleva tu vehículo"), ("orden_libre", "Libres: actuad por vuestra cuenta")]
NOMBRE_EQUIPO = {"A": "Aliados", "B": "Eje"}


def texto_radio(clave: str) -> str:
	for k, t in RADIO + ORDENES:
		if k == clave:
			return tr(t)
	return {"recibido_orden": tr("¡Entendido!"), "te_cubro": tr("¡Te cubro desde aquí!"), "conduzco": tr("¡Yo conduzco!")}.get(clave, clave)


# 1.4.11 (reparación realista): las piezas que llevan su trabajo, y cómo se dice cada una.
PIEZAS_REPARACION = ("orugas", "ruedas", "motor", "torreta")


def nombre_pieza(fase: str) -> str:
	return {"orugas": tr("Las orugas"), "ruedas": tr("Las ruedas"), "motor": tr("El motor"), "torreta": tr("La torreta")}.get(fase, "")

class PantallaJuego(Pantalla):
	repetir_teclas = False
	siempre_activa = True
	musica = "combate_calma"

	def __init__(self, app, fuente, info: dict | None = None):
		super().__init__(app)
		self.f = fuente
		self.info = info or {}
		self.mapa = fuente.mapa
		self.jid = fuente.jugador_id
		from ..mundo.navegacion import Navegacion
		self.nav = getattr(getattr(fuente, "sim", None), "nav", None) or Navegacion(self.mapa)
		self.audio = AudioMundo(app, self.mapa, self.jid)
		self.cfg = app.cfg
		self.tk = app.teclado
		self.rumbo_local = 0.0
		self.acciones: list[str] = []
		self.giro_45 = 0.0
		self.baliza: ayudas.Baliza | None = None
		self.blanco = None
		self.t = 0.0
		self.t_avisos: dict = {}
		self.ultima_zona = None
		self.ultima_planta = None
		self.ultimo_ambiente = None
		self.en_bandera = None
		self.progreso_dicho = {}
		self.t_tono = 0.0
		self.fijado = False
		self.asistente = None            # {"rumbo": r, "altura": a} cuando el asistente de vuelo está activo
		self.tonos_vuelo = {}
		self.t_prox = 0.0
		self.t_sensor = 0.0
		self.t_altura = None
		self.vel_dicha = 0
		self.aparicion_abierta = False
		self.fin_mostrado = False
		self.contexto_previo = None
		self.t_reaparecer = -99.0
		self.ultimo_vivo = False
		self.ultima_entrada_t = 0.0
		self.pausada = False
		self.t_inicio = time.monotonic()
		self.bajas_mias = 0
		self.tutorial = self.info.get("tutorial")
		from .guia_partida import GuiaPartida
		self.guia = GuiaPartida(self)        # 1.4.0: repetir instrucción, pistas, dificultad adaptativa, registro de pruebas
		self._mov_previo = (False, False)
		self.t_bloqueo = 0.0
		from .frente_cliente import ClienteFrente
		self.frente = ClienteFrente(self)        # 1.4.0: comandante, logística, destrucción, clima y eventos
		from .orientacion import Orientacion
		self.orient = Orientacion(self)            # 1.4.0: orientación, avisos de combate y heridas
		from ..comunidad.en_partida import ComplementoRed
		self.red = ComplementoRed(self)            # 1.4.0: chat de voz y de texto, reglas, votación, estadísticas, repeticiones


	# ------------------------------------------------------------------ datos de la instantánea
	@property
	def estado(self) -> dict:
		return self.f.estado

	@property
	def yo(self) -> dict:
		return self.f.estado.get("yo") or {}

	def mi_vehiculo(self) -> dict | None:
		vid = self.yo.get("vehiculo")
		if vid is None:
			return None
		for v in self.estado.get("vehiculos", []):
			if v["id"] == vid:
				return v
		return None

	def contexto(self) -> str:
		yo = self.yo
		if not yo or not yo.get("vivo"):
			return "muerto"
		v = self.mi_vehiculo()
		if v is None:
			return "pie"
		cat = datos.vehiculos().get(v["tipo"], {}).get("categoria")
		if cat == "aire" and yo.get("asiento") == 0:
			return "avion"
		return "vehiculo"

	def asiento_datos(self) -> dict:
		v = self.mi_vehiculo()
		if v is None:
			return {}
		ads = datos.vehiculos().get(v["tipo"], {}).get("asientos", [])
		i = self.yo.get("asiento", 0)
		return ads[i] if i < len(ads) else {}

	def oyente(self) -> tuple:
		yo = self.yo
		if not yo:
			return (0.0, 0.0, 0.0)
		p = yo.get("pos", [0, 0, 0])
		alto = {"pie": 1.6, "agachado": 1.0, "tumbado": 0.35}.get(yo.get("postura", "pie"), 1.6)
		v = self.mi_vehiculo()
		if v is not None:
			alto = float(datos.vehiculos().get(v["tipo"], {}).get("alto", 2)) * 0.8
		return (p[0], p[1], p[2] + alto)

	def rumbo_oyente(self) -> float:
		v = self.mi_vehiculo()
		if v is not None:
			ad = self.asiento_datos()
			if ad.get("torreta"):
				a = v["asientos"][self.yo.get("asiento", 0)]
				return a[1]
			return v["rumbo"]
		return self.rumbo_local

	def _ocupante_mio(self, e: dict) -> bool:
		"""Alguien sube a tu vehículo o baja de él: se dice quién y a qué asiento (foro, 1.4.7: antes solo sonaba la
		puerta y había que cambiar de asiento para saber si la escuadra había subido al helicóptero)."""
		v = self.mi_vehiculo()
		if v is None or e.get("vehiculo") != v["id"] or not self.cfg.obtener("avisos.ocupantes_vehiculo", True):
			return False
		quien = self.nombre_soldado(e.get("quien")) or tr("Alguien")
		if e.get("tipo") == "vehiculo_entrar":
			asientos = datos.vehiculos().get(v["tipo"], {}).get("asientos", [])
			i = e.get("asiento", 0)
			sitio = asientos[i].get("nombre", "") if isinstance(i, int) and 0 <= i < len(asientos) else ""
			texto = tr("{n} sube contigo: {a}.").format(n=quien, a=sitio) if sitio else tr("{n} sube contigo.").format(n=quien)
		else:
			texto = tr("{n} salta.").format(n=quien) if e.get("salto") else tr("{n} se baja.").format(n=quien)
		self.app.voz.aviso(texto, 1, 2)
		return True

	def nombre_soldado(self, sid) -> str:
		for s in self.estado.get("soldados", []):
			if s["id"] == sid:
				return s["nombre"]
		return ""

	def _voces_activas(self) -> bool:
		return bool(self.cfg.obtener("audio.voces", True))

	def mando(self, clave: str) -> bool:
		"""Un aviso grabado del cuartel por radio. Lo que se diga después espera a que termine; y si el lector está
		hablando, la radio espera a que acabe (antes sonaban a la vez y no se entendía ninguno, foro 1.4.7)."""
		if not self._voces_activas():
			return False
		if time.monotonic() < self.app.voz.ocupada_hasta - 0.2 and self.app.voces.tiene("mando", clave):
			self.__dict__.setdefault("_radio_pendiente", []).append((clave, time.monotonic() + 20.0))
			return True
		return self._mando_ya(clave)

	def _radio_al_callar(self) -> None:
		"""La radio del cuartel que esperaba a que callara el lector."""
		pend = self.__dict__.get("_radio_pendiente")
		if not pend or time.monotonic() < self.app.voz.ocupada_hasta or self.app.voz.cola:
			return
		clave, hasta = pend.pop(0)
		if time.monotonic() <= hasta:
			self._mando_ya(clave)

	def _mando_ya(self, clave: str) -> bool:
		mi = self.yo.get("equipo", "A")
		dur = self.app.voces.decir("mando", clave, radio=True, volumen=0.9)
		if dur:
			import time as _t
			self.app.voz.ocupada_hasta = max(self.app.voz.ocupada_hasta, _t.monotonic() + dur)
		return dur > 0

	def grito(self, clave: str, sid, equipo: str, pos, cada: float = 4.0) -> None:
		"""Un grito de combate, en 3D desde quien grita."""
		if not self._voces_activas() or sid is None or pos is None:
			return
		if math.dist(pos[:2], self.oyente()[:2]) > 70:
			return
		if self.t - self.t_avisos.get("grito_" + clave, -99) < cada:
			return
		volumen = 0.9
		if sid != self.jid and equipo == (self.yo or {}).get("equipo") and self._en_sigilo() and self._avisos_peloton().get("susurro_en_sigilo", True):
			if math.dist(pos[:2], self.oyente()[:2]) > 25:
				return                                   # en sigilo los compañeros susurran: solo se les oye de cerca
			volumen = 0.35
		self.t_avisos["grito_" + clave] = self.t
		self.app.voces.decir(self._voz_soldado(sid, equipo), clave, None if sid == self.jid else tuple(pos), volumen=volumen)

	@staticmethod
	def _avisos_peloton() -> dict:
		"""ia.json, peloton.compañeros.avisos: intervalo, forma de decir la dirección, voces nacionales y susurro."""
		return datos.ia().get("peloton", {}).get("compañeros", {}).get("avisos", {}) or {}

	def _en_sigilo(self) -> bool:
		return bool(self.estado.get("sigilo")) and not self.estado.get("alarma")

	def _voz_soldado(self, sid, equipo: str) -> str:
		"""La voz de un soldado. Con «voces_nacionales», si hay voces grabadas de su ejército (carpetas «<nación>_1»,
		«<nación>_2»... en data/voces/<idioma> o en un mod), se usa una de ellas; si no, las del bando."""
		voces = self.app.voces
		if self._avisos_peloton().get("voces_nacionales", True):
			# 1.4.8: un soldado de una escuadra aliada de otro ejército habla con las voces de su nación
			suyo = next((x.get("nac") for x in (self.estado or {}).get("soldados", []) if x.get("id") == sid), "")
			nac = str(suyo or getattr(self.mapa, "equipos", {}).get(equipo, {}).get("nacion", "") or "")
			if nac:
				propias = sorted({v for v, _ in voces.disponibles if v.startswith(nac + "_")})
				if propias:
					return propias[int(sid) % len(propias)]
		return voces.voz_de(sid, equipo)

	def _voz_radio(self, sid, equipo: str, clave: str) -> str:
		"""La voz de un mensaje de radio: la nacional del soldado si tiene esa frase grabada; si no, la del bando."""
		voz = self._voz_soldado(sid, equipo)
		return voz if self.app.voces.tiene(voz, clave) else self.app.voces.voz_de(sid, equipo)

	def _vibrar_por(self, e: dict) -> None:
		"""Vibración como aviso (Opciones, Mando): granada cerca, te dan, balas que pasan, banderas. Con la direccional,
		el motor del lado de donde viene la amenaza vibra más."""
		mando = getattr(self.app, "mando", None)
		t = e["tipo"]
		if t != "bandera" and e.get("para") not in (None, self.jid):
			return
		if t in ("daño", "granada_cerca"):
			self.audio.marcar_lado(e.get("desde") or e.get("pos"))   # con sonido mono, de qué lado viene
		if mando is None:
			return

		lado = 0.0
		pos = e.get("desde") or e.get("pos")
		if pos and t != "bandera":
			o = self.oyente()
			rel = geo.dif_angulo(self.rumbo_oyente(), geo.rumbo_hacia(o[0], o[1], pos[0], pos[1]))
			lado = math.sin(math.radians(rel))
		if t == "daño":
			mando.aviso_vibracion("daño", lado)
		elif t == "granada_cerca":
			mando.aviso_vibracion("granada", lado)
		elif t == "bala_pasa":
			mando.aviso_vibracion("bala", lado)
		elif t == "bandera" and e.get("estado") == "capturada" and e.get("equipo") == (self.yo or {}).get("equipo"):
			mando.aviso_vibracion("bandera")

	def _grito_aliado_cerca(self, clave: str, pos, mi_eq: str, cada: float) -> None:

		"""Un compañero cercano avisa a gritos (o el propio jugador lo oye de un compañero)."""
		if not pos:
			return
		cerca = [s for s in self.estado.get("soldados", []) if s.get("equipo") == mi_eq and s.get("vivo") and s.get("id") != self.jid
				 and math.dist(s["pos"][:2], self.oyente()[:2]) < 40]
		if cerca:
			s = min(cerca, key=lambda s: math.dist(s["pos"][:2], pos[:2]))
			self.grito(clave, s["id"], mi_eq, s["pos"], cada)

	def _aviso_reabastecido(self, e: dict) -> None:
		"""Las cajas de munición reponen poco a poco: se dice al empezar y al quedar completa, no con cada cargador."""
		donde = e.get("donde", "")
		if donde == "kit":
			self.decir_aviso("muni_kit", tr("Has recogido munición de un caído."), 2.0, 2)
		elif donde == "propia":
			self.decir_aviso("muni_propia", tr("Te das munición."), 2.0, 2)
		elif self.t - getattr(self, "_t_caja", -99) > 20:
			self.decir_aviso("muni_caja", {"base": tr("Caja de munición de la base: vas recuperando munición."),
											"bandera": tr("Caja de munición de la bandera: vas recuperando munición."),
											"suministros": tr("Suministros: vas recuperando munición.")}.get(donde, tr("Vas recuperando munición.")), 2.0, 2)
		self._t_caja = self.t
		if e.get("lleno"):
			self.decir_aviso("muni_llena", tr("Munición completa."), 5.0, 2)

	def decir_aviso(self, clave: str, texto: str, cada: float = 3.0, prioridad: int = 1, interrumpir: bool = False) -> None:
		"""Un aviso que no se repite antes de «cada» segundos (ni antes del intervalo mínimo de las opciones de avisos)."""
		if not interrumpir:
			cada = max(cada, float(self.cfg.obtener("avisos.intervalo_minimo", 2.0)))
		if self.t - self.t_avisos.get(clave, -99) < cada:
			return
		self.t_avisos[clave] = self.t
		if interrumpir:
			self.app.voz.decir(texto, True, prioridad)
		else:
			self.app.voz.aviso(texto, prioridad)

	# ------------------------------------------------------------------ ciclo de vida
	def al_entrar(self) -> None:
		if not getattr(self.f, "en_red", False):
			self.f.velocidad = float(self.cfg.obtener("juego.velocidad_juego", 1.0))
		self.app.musica.poner("combate_calma")
		self.mando("mando_inicio")
		self.audio.motor.ocluir = self.audio._ocluir if self.cfg.obtener("audio.oclusion", True) else None
		modo = self.info.get("nombre_modo", "")
		if self.tutorial is not None:
			# Corta: hasta que se dice entera no llega la primera orden.
			from . import tutoriales
			texto = tr("Tutorial {t}. Te daré una orden cada vez; al cumplirla oirás un sonido y la siguiente.").format(t=tutoriales.titulo(self.tutorial.d))
		else:
			texto = tr("Empieza la partida en {m}. {modo}").format(m=self.mapa.nombre, modo=modo)
		hora, clima = self.estado.get("hora", "dia"), self.estado.get("clima", "despejado")
		if hora != "dia" or clima != "despejado":
			from .frente_cliente import nombre_clima           # 1.4.0: también los estados del tiempo de los mods
			texto += " " + tr("Hora: {h}. Tiempo: {c}.").format(h=tr({"atardecer": "atardecer", "noche": "noche", "dia": "día"}.get(hora, hora)),
																 c=nombre_clima(clima))
		if self.info.get("briefing"):
			texto += " " + self.info["briefing"]
		# En cola y no interrumpiendo: espera a que acabe la radio del cuartel de «mando_inicio» (sonaban a la vez).
		self.app.voz.decir(texto if self.tutorial is not None else texto + " " + tr("F1 para la ayuda de teclas."), False, 3, 60)
		yo = self.yo
		if yo:
			self.rumbo_local = yo.get("rumbo", 0.0)

	def al_volver(self) -> None:
		self.pausada = False
		if hasattr(self.f, "pausada"):
			self.f.pausada = False
		if self.contexto() == "muerto":
			return
		self.decir(tr("Vuelves a la partida."))

	def salir_partida(self) -> None:
		"""Cierra la partida y todas las pantallas que tenga encima (aparición, pausa, confirmaciones)."""
		if getattr(self, "_saliendo", False):
			return
		self._saliendo = True
		self.audio.parar_todo()
		self.red.cerrar()
		self.f.cerrar()
		from .pantallas import MenuPrincipal
		if any(isinstance(p, MenuPrincipal) for p in self.app.pila):
			self.app.volver_al_principal()
		else:
			while self in self.app.pila:
				self.app.quitar(self.app.pila[-1])

	# ------------------------------------------------------------------ teclado
	def tecla(self, ev) -> None:
		if getattr(self, "_pausa_evento", False):
			self._pausa_evento = False
			self.decir(tr("Seguimos."))
			return
		ctx = self.contexto()
		if ctx == "muerto":
			if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
				self._abrir_aparicion()
				return
		contextos = ("general", "pie") if ctx in ("pie", "muerto") else ("general", "vehiculo", "avion") if ctx == "avion" else ("general", "vehiculo")
		aid = self.tk.accion_de(ev.key, ev.mod, contextos)
		if aid is None:
			return
		try:
			self._accion(aid, ctx)
		except Exception:
			self.app.fallo("hacer una acción de la partida")

	def _lector_reenvia(self) -> bool:
		f = getattr(self.app, "lector_reenvia_teclas", None)
		return bool(f()) if f is not None else False

	def _avisar_al_parar(self, ctx: str, gir: float, cab: float) -> None:
		"""Con JAWS, cada repetición de la flecha llega como pulsar y soltar: el rumbo o la mira se dirían sin parar.
		Aquí se dicen cuando el giro o la subida paran de verdad."""
		if ctx != "pie":
			self._jaws_giro = self._jaws_mira = False
			return
		if gir:
			self._jaws_giro = True
		elif self.__dict__.get("_jaws_giro"):
			self._jaws_giro = False
			if self.cfg.obtener("juego.anuncios_automaticos", True):
				self.app.voz.decir(geo.punto_cardinal(self.rumbo_local), True, 1)
		if cab:
			self._jaws_mira = True
		elif self.__dict__.get("_jaws_mira"):
			self._jaws_mira = False
			self.app.voz.decir(self._texto_cabeceo(self.yo.get("cabeceo", 0)), True, 1)

	def soltar(self, ev) -> None:
		ctx = self.contexto()
		if self._lector_reenvia() and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
			return                                   # con JAWS lo dice _avisar_al_parar, cuando paras de verdad
		if ctx == "pie" and ev.key in [k for k, _ in self.tk.acciones["girar_izq"].combos + self.tk.acciones["girar_der"].combos]:
			if self.cfg.obtener("juego.anuncios_automaticos", True):
				self.app.voz.decir(geo.punto_cardinal(self.rumbo_local), True, 1)
		elif ctx == "pie" and ev.key in [k for k, _ in self.tk.acciones["mira_arriba"].combos + self.tk.acciones["mira_abajo"].combos]:
			c = round(self.yo.get("cabeceo", 0))
			self.app.voz.decir(self._texto_cabeceo(c), True, 1)

	def _texto_cabeceo(self, c: float) -> str:
		c = round(c)
		if abs(c) < 2:
			return tr("mira horizontal")
		return tr("mira {n} grados arriba").format(n=c) if c > 0 else tr("mira {n} grados abajo").format(n=-c)

	def _accion(self, aid: str, ctx: str) -> None:
		v = self.mi_vehiculo()
		if self.tutorial is not None:
			self.tutorial.anotar(aid)
		self.guia.al_accion(aid)                 # repetir_instruccion y pista, y cuenta el uso de las ayudas
		if self.red.accion(aid, ctx):
			return
		if aid == "pausa":
			self._pausa()
		elif aid == "ayuda":
			self._ayuda(ctx)
		elif aid == "acciones":
			from .pantallas_partida import menu_acciones
			menu_acciones(self.app, self, ctx)
		elif aid == "repetir":
			self.app.voz.repetir()
		elif aid == "callar":
			self.app.voz.callar()
		elif aid == "historial_ant":
			self.app.voz.repasar(-1)
		elif aid == "historial_sig":
			self.app.voz.repasar(1)
		elif aid == "historial_primero":
			self.app.voz.extremo(False)
		elif aid == "historial_ultimo":
			self.app.voz.extremo(True)
		elif aid == "musica":
			activa = self.app.musica.alternar()
			self.cfg.poner("audio.musica_activa", activa)
			self.decir(tr("Música activada.") if activa else tr("Música desactivada."))
		elif aid in ("musica_menos", "musica_mas"):
			nv = round(self.app.musica.volumen + (0.05 if aid == "musica_mas" else -0.05), 2)
			nv = max(0.0, min(1.0, nv))
			self.cfg.poner("audio.volumen_musica", nv)
			self.app.musica.poner_volumen(nv)
			self.decir(tr("Música {n} por ciento.").format(n=int(nv * 100)))
		elif aid in ("volumen_menos", "volumen_mas"):
			actual = float(self.cfg.obtener("audio.volumen_general", 1.0))
			paso = 0.05 if (actual < 1.0 or (actual == 1.0 and aid == "volumen_menos")) else 0.25    # por encima del 100 %, de 25 en 25
			nv = round(actual + (paso if aid == "volumen_mas" else -paso), 2)
			nv = max(0.0, min(4.0, nv))
			self.cfg.poner("audio.volumen_general", nv)
			self.decir(tr("Volumen {n} por ciento.").format(n=int(nv * 100)))
		elif aid == "detalle":
			orden = ["mucho", "normal", "poco"]
			act = self.cfg.obtener("general.detalle_voz", "normal")
			nuevo = orden[(orden.index(act) + 1) % 3] if act in orden else "normal"
			self.cfg.poner("general.detalle_voz", nuevo)
			self.decir(tr("Detalle de voz: {d}.").format(d=tr(nuevo)))
		elif aid == "reaparecer":
			if self.cfg.obtener("controles.confirmar_peligrosas", "doble") == "menu":
				from .menus import confirmar
				confirmar(self.app, tr("¿Abandonar este cuerpo y volver a elegir dónde aparecer?"),
						  lambda: (self.acciones.append("suicidio"), self.decir(tr("Vuelves a elegir dónde aparecer."))))
			elif self.t - self.t_reaparecer < 2.5:

				self.acciones.append("suicidio")
				self.decir(tr("Vuelves a elegir dónde aparecer."))
			else:
				self.t_reaparecer = self.t
				if self.app.con_mando() if hasattr(self.app, "con_mando") else False:
					self.decir(tr("Vuelve a hacerlo para abandonar el cuerpo y volver a aparecer."))
				else:
					self.decir(tr("Pulsa otra vez F11 para abandonar el cuerpo y volver a aparecer."))
		elif aid == "donde":
			self.decir(self.orient.donde())
		elif aid == "describir_zona":
			self.orient.describir_zona()
		elif aid == "girar_cardinal":
			self.orient.girar_cardinal()
		elif aid == "escaner_direccional":
			from .orientacion import EscanerDireccional
			self.app.poner(EscanerDireccional(self.app, self))
		elif aid == "baston":
			self.orient.baston()
		elif aid == "radar_enemigos":
			self.orient.radar(["enemigos"])
		elif aid == "radar_objetos":
			self.orient.radar(["vehiculos", "objetivos"])
		elif aid == "vendar":
			self.acciones.append("vendar")
		elif aid == "ultima_muerte":
			self.decir(self.orient.ultima_muerte or tr("Todavía no has caído en esta partida."))

		elif aid == "brujula":
			r = self.rumbo_oyente()
			self.decir(tr("{c}, {g} grados.").format(c=geo.punto_cardinal(r), g=int(round(r)) % 360))
		elif aid == "inclinacion":
			if v is not None and self.asiento_datos().get("torreta"):
				c = v["asientos"][self.yo.get("asiento", 0)][2]
			else:
				c = self.yo.get("cabeceo", 0)
			self.decir(self._texto_cabeceo(c))
		elif aid == "estado":
			extra = self.orient.estado_extra() if (self.yo or {}).get("vivo") else ""
			self.decir(self._texto_estado() + (" " + extra + "." if extra else ""))

		elif aid == "info_vehiculo":
			self.decir(self._texto_vehiculo())
		elif aid == "banderas":
			self.decir(self._texto_banderas())
		elif aid == "marcador":
			self.decir(self._texto_marcador())
		elif aid == "marcador_completo":
			from .pantallas_partida import mostrar_marcador
			mostrar_marcador(self.app, self.f)
		elif aid == "objetivo":
			self.decir(self._texto_objetivo())
		elif aid == "baliza":
			from .pantallas_partida import MenuBaliza
			self.app.poner(MenuBaliza(self.app, self))
		elif aid == "quitar_baliza":
			self.baliza = None
			self.decir(tr("Baliza apagada."))
		elif aid == "tramo":
			self._decir_tramo()
		elif aid == "directo":
			self._decir_directo()
		elif aid == "contactos":
			self.orient.radar()

		elif aid == "vehiculos_cerca":
			self._vehiculos_cerca()
		elif aid == "escaner":
			frases = ayudas.escaner(self.mapa, self.yo.get("pos", [0, 0, 0]), self.rumbo_oyente())
			self.decir(". ".join(frases) + ".")
		elif aid == "radio":
			from .pantallas_partida import menu_radio
			menu_radio(self.app, self)
		elif aid == "ordenes":
			m = self.estado.get("mision") or {}
			if m.get("jefe") is not None:
				# 1.4.11: en una misión de soldado raso no mandas tú.
				self.decir(tr("En esta misión no mandas tú: manda {n}. Síguele y haz lo que te diga.").format(n=m.get("jefe_nombre") or tr("tu jefe")))
				return
			from .pantallas_partida import menu_ordenes
			menu_ordenes(self.app, self)
		elif aid in ("chat", "chat_equipo"):
			from .menus import EntradaTexto
			equipo = aid == "chat_equipo"
			self.app.poner(EntradaTexto(self.app, tr("Mensaje a tu equipo") if equipo else tr("Mensaje a todos"), lambda t: t and self.f.chat(t, equipo)))
		elif aid == "explorar_mapa":
			from .pantallas_partida import ExploradorMapa
			self.app.poner(ExploradorMapa(self.app, self.mapa, self.yo.get("pos", [0, 0, 0]), self.rumbo_oyente(), juego=self))
		elif aid == "blanco_sig" or aid == "blanco_ant":
			self._elegir_blanco(1 if aid == "blanco_sig" else -1)
		elif aid == "encarar":
			self._encarar()
		elif aid == "girar_atacante":
			self._girar_atacante()
		elif aid == "historial_sonidos":
			self._repasar_sonidos()
		elif aid == "usar":
			self.acciones.append("usar")
		elif aid == "recargar":
			self.acciones.append("recargar")
		elif aid == "encarar_tramo":
			self._encarar_tramo()
		elif aid == "cambiar_soldado":

			self.acciones.append("cambiar_soldado")
		elif aid == "arma_sig":
			self.acciones.append("arma_sig")
		elif aid.startswith("arma_"):

			self.acciones.append(f"arma:{aid[5:]}")
		elif aid == "granada":
			self._lanzar_granada()
		elif aid == "cuchillo":
			self.acciones.append("cuchillo")
		elif aid == "culata":
			self.acciones.append("culata")
		elif aid == "camino":
			self._decir_camino()
		elif aid == "herramienta":
			self._herramienta()
		elif aid == "saltar":
			self.acciones.append("paracaidas" if self.yo.get("cayendo") == "libre" else "saltar")
		elif aid == "paracaidas":
			self.acciones.append("paracaidas")
		elif aid in ("agachar", "tumbar", "subir", "bajar"):
			self.acciones.append(aid)
		elif aid == "giro_45_izq":
			self.giro_45 -= 45
		elif aid == "giro_45_der":
			self.giro_45 += 45
		elif aid == "giro_180":
			self.giro_45 += 180
		elif aid == "mira_horizontal":
			self.acciones.append("__horizontal")
		elif aid == "asiento_sig":
			self.acciones.append("asiento")
		elif aid == "asistente_vuelo":
			self._alternar_asistente()
		else:
			self.frente.accion(aid)

	# ------------------------------------------------------------------ ayudas que se configuran por perfil
	def _radar_aereo(self, yo: dict) -> None:
		"""1.4.11 (foro, Def-Leppard: «no encuentro enemigos ni a tiros» en «Los del 303»; idea suya, el sistema Dowding):
		pilotando un avión, cada 30 segundos el control de tierra dice dónde está el grupo de aviones enemigos en vuelo
		más cercano, si está a más de 600 metros (más cerca ya se oyen): cuántos, hacia dónde, a qué distancia y altura."""
		if self.t < getattr(self, "_t_radar_aereo", 20.0) or not yo.get("vivo") or self.contexto() != "avion":
			return
		self._t_radar_aereo = self.t + 30.0
		v = self.mi_vehiculo()
		if v is None or v.get("en_suelo"):
			return
		mi = yo.get("equipo")
		aire = [o for o in self.estado.get("vehiculos", []) if o.get("equipo") and o.get("equipo") != mi and not o.get("destruido")
				and not o.get("en_suelo", True) and datos.vehiculos().get(o.get("tipo"), {}).get("categoria") == "aire"]
		if not aire:
			return
		p = v["pos"]
		cerca = min(aire, key=lambda o: math.dist(o["pos"][:2], p[:2]))
		if math.dist(cerca["pos"][:2], p[:2]) < 600:
			return
		grupo = [o for o in aire if math.dist(o["pos"][:2], cerca["pos"][:2]) < 500]
		plantilla = tr("Control: un avión enemigo {r}, altura {a}.") if len(grupo) == 1 else tr("Control: {n} aviones enemigos {r}, altura {a}.")
		self.app.voz.aviso(plantilla.format(n=len(grupo), r=ayudas.relativa(p, v["rumbo"], cerca["pos"], False),
										   a=geo.metros(cerca["pos"][2] - self.mapa.altura(*cerca["pos"][:2]))), 1, 4)

	def _ayudas_configurables(self, yo: dict) -> None:
		"""Recordar el objetivo cada cierto tiempo, avisar del último cargador y de los umbrales de vida, sugerir un
		descanso, y recargar o cambiar de arma solo (todo según Opciones o el perfil de jugador)."""
		cfg = self.cfg
		voz = self.app.voz
		t = self.t
		minutos = int(cfg.obtener("avisos.recordar_objetivo", 0) or 0)
		if minutos and yo.get("vivo"):
			txt = self._texto_objetivo()
			if txt != getattr(self, "_ult_obj_txt", None):
				self._ult_obj_txt, self._t_obj = txt, t
			elif t - getattr(self, "_t_obj", t) > minutos * 60:
				self._t_obj = t
				voz.aviso(tr("Recuerda: {o}").format(o=txt), 1, 3)
		descanso = int(cfg.obtener("avisos.descanso", 0) or 0)
		if descanso and t - getattr(self, "_t_descanso", 0.0) > descanso * 60:
			self._t_descanso = t
			if t > 60:
				voz.aviso(tr("Llevas un buen rato jugando: quizá sea buen momento para descansar un poco. Escape pausa la partida."), 1, 2)
		if not yo.get("vivo"):
			self._vida_anunciada = 100
			return
		if cfg.obtener("juego.recogida_automatica", False) and yo.get("vehiculo") is None and t - getattr(self, "_t_recoger", 0) > 1.0:
			p = yo.get("pos", [0, 0, 0])
			if any(math.dist(k["pos"][:2], p[:2]) < 2.5 for k in self.estado.get("kits", [])):
				self._t_recoger = t
				self.acciones.append("recoger_municion")
		self._sonar_kits(t, yo)
		radar = int(cfg.obtener("avisos.radar_periodico", 0) or 0)
		if radar and t - getattr(self, "_t_radar_auto", 0.0) > radar:
			self._t_radar_auto = t
			if self.tutorial is None:
				self._radar(automatico=True)         # el radar se lanza solo cada tantos segundos (no en los tutoriales)
		vida = float(yo.get("vida", 100))
		umbrales = sorted((int(u) for u in (cfg.obtener("avisos.umbrales_vida", [50, 25]) or [])), reverse=True)
		previa = getattr(self, "_vida_anunciada", 100)
		for u in umbrales:
			if vida <= u < previa:
				voz.aviso(tr("Vida por debajo de {u}.").format(u=u), 2, 2)
				mando = getattr(self.app, "mando", None)
				if mando is not None:
					mando.aviso_vibracion("vida_baja")
				break
		self._vida_anunciada = vida if vida < previa else max(previa, vida) if vida > previa + 20 else previa
		ranuras, actual = self._ranuras_actuales()
		if not ranuras or actual >= len(ranuras):
			return
		arma, cargador, reserva = ranuras[actual][0], ranuras[actual][1], ranuras[actual][2]
		d = datos.arma(arma)
		if d.get("modo") in ("herramienta", "observar", "cuerpo"):
			return
		clave = (arma, actual)
		if cfg.obtener("avisos.municion_baja", True) and reserva == 0 and cargador > 0 and getattr(self, "_ultimo_cargador", None) != clave:
			self._ultimo_cargador = clave
			voz.aviso(tr("Último cargador."), 1, 2)
		elif reserva > 0 and getattr(self, "_ultimo_cargador", None) == clave:
			self._ultimo_cargador = None
		if cfg.obtener("juego.cambio_arma_automatico", False) and cargador + reserva == 0 and t - getattr(self, "_t_auto_arma", 0) > 1.5:
			self._t_auto_arma = t
			self.acciones.append("arma_sig")
		elif cfg.obtener("juego.recarga_automatica", False) and reserva > 0 and cargador <= max(1, int(d.get("cargador", 1)) // 4) \
				and t - getattr(self, "_t_auto_recarga", 0) > 2.0 and not self.tk.pulsada("disparar") and yo.get("recargando_hasta", 0) <= 0:
			self._t_auto_recarga = t
			self.acciones.append("recargar")

	def _proteger_caida(self, fwd: float, lat: float):
		"""Protección contra caídas (opción): a pie, no deja bajar un desnivel de más de dos metros y medio ni meterse en
		agua profunda sin insistir. Insistir es volver a pulsar la tecla de movimiento antes de tres segundos."""
		if not self.cfg.obtener("juego.proteccion_caidas", False) or (not fwd and not lat):
			self._mov_previo = False
			return fwd, lat
		yo = self.yo or {}
		if yo.get("nadando") or yo.get("vehiculo") is not None:
			return fwd, lat
		nuevo = not getattr(self, "_mov_previo", False)
		self._mov_previo = True
		if self.t < getattr(self, "_borde_permitido_hasta", 0.0):
			return fwd, lat
		p = yo.get("pos", [0, 0, 0])
		rumbo = self.rumbo_local + math.degrees(math.atan2(lat, fwd))
		dx, dy, _ = geo.direccion(rumbo)
		x, y = p[0] + dx * 1.6, p[1] + dy * 1.6
		suelo, _ = self.mapa.suelo(x, y, p[2] + 0.5)
		peligro = ""
		if p[2] - suelo > 2.5:
			peligro = tr("Cuidado: desnivel de {m} delante.").format(m=geo.metros(p[2] - suelo))
		elif self.mapa.es_agua(x, y) and self.mapa.profundidad(x, y) > 1.3:
			peligro = tr("Cuidado: agua profunda delante.")
		if not peligro:
			return fwd, lat
		if nuevo and self.t - getattr(self, "_t_aviso_borde", -99) < 3.0:
			self._borde_permitido_hasta = self.t + 3.0   # ha insistido: le dejamos pasar
			self.decir(tr("De acuerdo, adelante."))
			return fwd, lat
		if self.t - getattr(self, "_t_aviso_borde", -99) > 2.0:
			self._t_aviso_borde = self.t
			self.audio.sonar("ui_borde", None, "navegacion", 0.8)
			self.decir(peligro + " " + tr("Suelta y vuelve a pulsar para seguir."))
		return 0.0, 0.0

	def _alternada(self, accion: str, pulsada: bool) -> bool:

		"""Acciones de mantener que el jugador ha puesto como alternar: una pulsación empieza, otra para."""
		alternar = set(self.cfg.obtener("controles.alternar", []) or [])
		if self.cfg.obtener("controles.avance_automatico", False):
			alternar.add("adelante")
		if accion not in alternar:
			return pulsada
		previas = self.__dict__.setdefault("_alt_prev", {})
		estado = self.__dict__.setdefault("_alt_on", {})
		if pulsada and not previas.get(accion):
			estado[accion] = not estado.get(accion, False)
			if accion == "adelante":
				self.app.voz.aviso(tr("Avance automático.") if estado[accion] else tr("Parado."), 1, 1)
		previas[accion] = pulsada
		return estado.get(accion, False)

	# ------------------------------------------------------------------ entrada continua
	def _construir_entrada(self, dt: float) -> Entrada:
		e = Entrada(acciones=[])
		ctx = self.contexto()
		tk = self.tk
		est = self.app.estado_teclas() if hasattr(self.app, "estado_teclas") else pygame.key.get_pressed()
		p = lambda a: self._alternada(a, tk.pulsada(a, est))

		vel_giro = float(self.cfg.obtener("juego.velocidad_giro", 120))
		if ctx == "muerto":
			e.acciones = self.acciones
			self.acciones = []
			return e
		ad = self.asiento_datos()
		if self.__dict__.get("_alt_on", {}).get("adelante") and (tk.pulsada("atras", est) or tk.pulsada("izquierda", est) and tk.pulsada("derecha", est)):
			self._alt_on["adelante"] = False         # atrás para el avance automático
		fwd = (1.0 if p("adelante") else 0.0) - (1.0 if p("atras") else 0.0)

		lat = (1.0 if p("derecha") else 0.0) - (1.0 if p("izquierda") else 0.0)
		gir = (1.0 if p("girar_der") else 0.0) - (1.0 if p("girar_izq") else 0.0)
		cab = (1.0 if p("mira_arriba") else 0.0) - (1.0 if p("mira_abajo") else 0.0)
		if self._lector_reenvia():
			self._avisar_al_parar(ctx, gir, cab)
		e.disparo = p("disparar")
		correr = p("correr")
		if self.cfg.obtener("juego.correr_por_defecto", False):
			correr = not correr
		e.correr = correr
		if ctx == "pie":
			fwd, lat = self._proteger_caida(fwd, lat)
			e.adelante, e.lateral = fwd, lat

			e.giro_delta = gir * vel_giro * dt + self.giro_45
			e.cabeceo_delta = cab * 60.0 * dt
			self.giro_45 = 0.0
			self.rumbo_local = geo.norm_rumbo(self.rumbo_local + e.giro_delta)
		elif ctx == "avion":
			invertir = self.cfg.obtener("juego.invertir_cabeceo_avion", False)
			if self.asistente is not None:
				mg, mc, mf, ml = self._mando_asistente(dt)
				self._asistente_vuelo(e, gir or mg, cab or mc, fwd or mf, lat or ml, dt)
			else:
				e.adelante = fwd
				e.lateral = lat
				e.giro = gir
				e.cabeceo = -cab if invertir else cab
		else:
			v = self.mi_vehiculo()
			conductor = self.yo.get("asiento") == 0
			if conductor:
				e.adelante = fwd
				e.lateral = lat
				if not ad.get("torreta"):
					e.giro = gir
				if v is not None and datos.vehiculos().get(v["tipo"], {}).get("locomocion") == "submarino":
					e.cabeceo = cab                      # 1.4.11: flecha arriba sube, flecha abajo se sumerge
			if ad.get("torreta"):
				e.giro_delta = gir * 70.0 * dt
				e.cabeceo_delta = cab * 30.0 * dt
			if v is not None and datos.vehiculos().get(v["tipo"], {}).get("categoria") == "fijo":
				e.giro_delta = gir * 60.0 * dt
				e.cabeceo_delta = cab * 20.0 * dt
		self._analogico(e, ctx, ad, dt)
		self._ayuda_punteria_activa(e, dt)
		acc = []
		for a in self.acciones:
			if a == "__horizontal":
				e.cabeceo_delta -= self.yo.get("cabeceo", 0)
			else:
				acc.append(a)
		e.acciones = acc
		self.acciones = []
		return e

	def _analogico(self, e: Entrada, ctx: str, ad: dict, dt: float) -> None:
		"""Suma lo que aportan las palancas y los gatillos del mando (el teclado y el mando funcionan a la vez)."""
		mando = getattr(self.app, "mando", None)
		if mando is None or not mando.activo:
			return
		from .mando import entrada_analogica
		d = entrada_analogica(mando, ctx, bool(ad.get("torreta")) or (self.mi_vehiculo() is not None and datos.vehiculos().get(self.mi_vehiculo()["tipo"], {}).get("categoria") == "fijo"),
							  bool(self.cfg.obtener("mando.invertir_avion", False)), float(self.cfg.obtener("juego.velocidad_giro", 120)), dt)
		if not d:
			return
		e.disparo = e.disparo or d.get("disparo", False)
		if d.get("correr"):
			e.correr = not self.cfg.obtener("juego.correr_por_defecto", False)
		def mezcla(a, b):
			return max(-1.0, min(1.0, a + b))
		if ctx == "avion" and self.asistente is not None:
			return                                   # con el asistente, las palancas no mueven los mandos de vuelo
		e.adelante = mezcla(e.adelante, d.get("adelante", 0.0))
		e.lateral = mezcla(e.lateral, d.get("lateral", 0.0))
		e.giro = mezcla(e.giro, d.get("giro", 0.0))
		e.cabeceo = mezcla(e.cabeceo, d.get("cabeceo", 0.0))
		gd = d.get("giro_delta", 0.0)
		e.giro_delta += gd
		cd = d.get("cabeceo_delta", 0.0)
		e.cabeceo_delta += cd
		if ctx == "pie" and gd:
			self.rumbo_local = geo.norm_rumbo(self.rumbo_local + gd)
		self._avisar_mira_palanca(ctx, ad, bool(cd))
		self._avisar_giro_palanca(ctx, bool(gd))

	def _avisar_giro_palanca(self, ctx: str, girando: bool) -> None:
		"""1.4.11 (foro, Def-Leppard): al soltar la palanca derecha después de girar a pie se dice el punto cardinal al que
		miras, igual que al soltar las flechas izquierda y derecha del teclado."""
		if girando:
			self._giro_palanca_t = self.t
			return
		desde = self.__dict__.get("_giro_palanca_t")
		if desde is None or self.t - desde < 0.25:
			return
		self._giro_palanca_t = None
		if ctx == "pie" and self.cfg.obtener("juego.anuncios_automaticos", True):
			self.app.voz.decir(geo.punto_cardinal(self.rumbo_local), True, 1)

	def _avisar_mira_palanca(self, ctx: str, ad: dict, moviendo: bool) -> None:
		"""Con la palanca derecha se sube y se baja la mira (a pie) o el cañón (en una torreta). Al soltarla se dice cómo
		ha quedado, igual que al soltar las flechas arriba y abajo del teclado."""
		if moviendo:
			self._mira_palanca_t = self.t
			return
		desde = self.__dict__.get("_mira_palanca_t")
		if desde is None or self.t - desde < 0.25:
			return                                   # sigue moviéndose (o acaba de soltarla: se espera un momento)
		self._mira_palanca_t = None
		if ctx == "pie":
			self.app.voz.decir(self._texto_cabeceo(self.yo.get("cabeceo", 0)), True, 1)
		elif ad.get("torreta"):
			v = self.mi_vehiculo()
			if v is not None:
				try:
					c = v["asientos"][self.yo.get("asiento", 0)][2]
				except (IndexError, KeyError, TypeError):
					return
				self.app.voz.decir(self._texto_cabeceo(c), True, 1)

	# ------------------------------------------------------------------ actualizar
	def actualizar(self, dt: float) -> None:
		self._radio_al_callar()
		arriba = self.app.pila and self.app.pila[-1] is self
		local = not getattr(self.f, "en_red", False)
		if local:
			# La partida local se para con cualquier menú encima, salvo el de aparición (los bots siguen).
			from .pantallas_partida import MenuAparicion
			encima = self.app.pila[-1] if self.app.pila else None
			modo = self.cfg.obtener("juego.pausa_automatica", "menus")
			if modo == "no":
				self.f.pausada = not arriba and getattr(self, "pausada", False)      # solo el menú de pausa para la partida
			else:
				self.f.pausada = not arriba and not isinstance(encima, MenuAparicion) and not getattr(encima, "no_pausa", False)
			if getattr(self, "_pausa_evento", False):
				self.f.pausada = True                    # objetivo nuevo: parado hasta pulsar una tecla
		self.t += dt
		if arriba:
			self.f.enviar(self._construir_entrada(dt))
		elif self.contexto() != "muerto":
			self.f.enviar(Entrada(acciones=[]))
		self.f.actualizar(dt)
		for e in self.f.eventos():
			try:
				self._evento(e)
			except Exception:
				log.exception("Fallo al tratar el evento %s", e.get("tipo"))
		self.red.actualizar(dt)
		yo = self.yo
		if not yo:
			return
		# El rumbo del jugador lo manda el servidor; en local solo se corrige si se desvía (por ejemplo al subir a un vehículo).
		if abs(geo.dif_angulo(self.rumbo_local, yo.get("rumbo", 0))) > 25 or not arriba:
			self.rumbo_local = yo.get("rumbo", 0.0)
		if getattr(self.f, "en_red", False) and abs(geo.dif_angulo(self.rumbo_local, yo.get("rumbo", 0))) > 3 and time.monotonic() - self.ultima_entrada_t > 0.5:
			self.rumbo_local = yo.get("rumbo", 0.0)
		self.audio.actualizar(self.estado, dt, self.oyente(), self.rumbo_oyente())
		self._vida_y_muerte()
		self._ayudas_configurables(yo)
		self._radar_aereo(yo)
		self.orient.paso(dt)
		if yo.get("vivo"):

			ctx = self.contexto()
			self._orientacion_automatica(ctx, dt)
			self._baliza_al_jefe()
			self._baliza_automatica()
			self._baliza(dt)
			self._punteria_tono(dt)
			if self.t - getattr(self, "_t_contacto", 0) > 0.5:
				self._t_contacto = self.t
				self._avisos_de_compañeros()
			if ctx == "avion":
				self._ayudas_vuelo(dt)
			else:
				self._parar_tonos_vuelo()
			if ctx == "vehiculo":
				self._sensores_vehiculo(dt)
			self._musica_dinamica()
		if self.tutorial is not None:
			try:
				self.tutorial.actualizar(self, dt)
			except Exception:
				log.exception("Fallo en el tutorial")
		self.guia.actualizar(dt)
		self.frente.actualizar(dt)
		if self.estado.get("terminada") and not self.fin_mostrado:
			self.fin_mostrado = True
			if self.info.get("operacion"):
				from .pantallas_operaciones import PantallaFinFase
				self.app.poner(PantallaFinFase(self.app, self))
			else:
				from .pantallas_partida import PantallaFin
				self.app.poner(PantallaFin(self.app, self))

	# ------------------------------------------------------------------ vida y muerte
	def _vida_y_muerte(self) -> None:
		yo = self.yo
		vivo = bool(yo.get("vivo"))
		if vivo and not self.ultimo_vivo:
			self.rumbo_local = yo.get("rumbo", 0.0)
			self.aparicion_abierta = False
		if not vivo and not self.aparicion_abierta and yo.get("espera", 1) <= 0 and not self.estado.get("terminada"):
			if self.app.pila and self.app.pila[-1] is self:
				self._abrir_aparicion()
		self.ultimo_vivo = vivo

	def _abrir_aparicion(self) -> None:
		if self.aparicion_abierta or self.yo.get("vivo"):
			return
		if self.tutorial is not None and not getattr(self.tutorial, "aparecido", False) and self._aparecer_tutorial():
			return
		from .pantallas_partida import MenuAparicion
		self.aparicion_abierta = True
		self.app.poner(MenuAparicion(self.app, self))
		if self.tutorial is not None:
			mando = self.app.con_mando() if hasattr(self.app, "con_mando") else False
			self.app.voz.decir(tr("En este menú, arriba y abajo van por las opciones, e izquierda y derecha cambian el punto o la clase. Cuando esté a tu gusto, baja hasta «Aparecer» y pulsa A.") if mando else
							   tr("En este menú, las flechas arriba y abajo van por las opciones, e izquierda y derecha cambian el punto o la clase. Cuando esté a tu gusto, baja hasta «Aparecer» y pulsa Intro."), False, 2, 20)

	def _aparecer_tutorial(self) -> bool:
		"""Al empezar un tutorial se aparece solo, en la base (o donde diga el tutorial, como la lancha del desembarco):
		el menú de aparición, con su «1 de 8», despistaba al que empieza y el primer paso no llegaba (foro, 1.4.7)."""
		puntos = self.yo.get("puntos_aparicion", []) or []
		if not puntos:
			return False
		if not getattr(self.app, "pruebas", False) and getattr(self.app.voz, "cola", None):
			return True                          # la presentación ya va al lector; «Apareces» va en cola detrás, sin cortarla
		quiero = str(self.tutorial.d.get("aparecer_en", "")).lower()
		punto = next((p for p in puntos if quiero and (p.get("tipo") == quiero or quiero in str(p.get("nombre", "")).lower())), puntos[0])
		self.tutorial.aparecido = True
		self.aparicion_abierta = True          # hasta estar vivo (_vida_y_muerte lo vuelve a poner en falso)
		self.aparecer(punto["id"], self.yo.get("clase") or "asalto")
		return True

	def aparecer(self, punto: str, clase: str, principal: str = "") -> None:
		self.acciones.append(f"aparecer:{punto}:{clase}:{principal}")
		self.f.enviar(Entrada(acciones=list(self.acciones)))
		self.acciones = []

	# ------------------------------------------------------------------ eventos
	def _evento(self, e: dict) -> None:
		self.audio.evento(e)
		self.frente.evento(e)
		if self.red.evento(e):
			return
		t = e["tipo"]
		yo = self.yo
		mi_eq = yo.get("equipo", "A")
		if t == "granada_cae":
			self._granada_caida(e)
		elif t == "sin_armar" and e.get("quien") == self.jid:
			self.app.voz.aviso(tr("No ha estallado: demasiado cerca para que se arme la granada. El M79 necesita unos 14 metros."), 2, 4)
		if self.tutorial is not None:
			try:
				self.tutorial.al_evento(self, e)
			except Exception:
				log.exception("Fallo en el tutorial al tratar un evento")
		self.guia.al_evento(e)
		self._gritos(e, mi_eq)
		self._anotar_sonido(e)
		if t == "explosion" and e.get("pos") and math.dist(e["pos"][:2], self.oyente()[:2]) < 60:
			mando = getattr(self.app, "mando", None)
			if mando is not None:
				d = math.dist(e["pos"][:2], self.oyente()[:2])
				mando.vibrar(max(0.2, 1 - d / 60), max(0.1, 0.7 - d / 90), 300)
		voz = self.app.voz
		mio = e.get("quien") == self.jid
		detalle = self.cfg.obtener("general.detalle_voz", "normal")
		if t == "daño":
			mando = getattr(self.app, "mando", None)
			if mando is not None:
				mando.vibrar(min(1.0, 0.3 + e.get("cantidad", 10) / 60), 0.5, 220)
			txt = tr("¡Herido!")
			if e.get("desde") and yo.get("pos"):
				rel = geo.dif_angulo(self.rumbo_oyente(), geo.rumbo_hacia(yo["pos"][0], yo["pos"][1], e["desde"][0], e["desde"][1]))
				txt = tr("¡Herido desde {l}!").format(l=geo.lado(rel))
			if e.get("arma") == "caida":
				txt = tr("¡Te haces daño al caer!")
			self.decir_aviso("daño", f"{txt} {tr('Vida')} {int(e.get('vida', 0))}.", 1.5, 3, interrumpir=True)
		elif t == "granada_cerca":
			self.audio.sonar("granada_aviso", None, "navegacion", 1.0)
			pos = e.get("pos")
			lado = ""
			if pos and yo.get("pos"):
				lado = geo.lado(geo.dif_angulo(self.rumbo_oyente(), geo.rumbo_hacia(yo["pos"][0], yo["pos"][1], pos[0], pos[1])))
			if e.get("quien") == self.jid:
				# La tuya, demasiado cerca: su metralla también te alcanza (la Mk 2 hiere a unos 10 metros).
				self.decir_aviso("granada", tr("¡Tu granada ha caído muy cerca, {l}! ¡Al suelo o apártate!").format(l=lado), 2.0, 4, True)
			else:
				self.decir_aviso("granada", tr("¡Granada {l}! ¡Apártate!").format(l=lado), 2.0, 4, True)
		elif t == "bala_pasa":
			if self.cfg.obtener("audio.apoyo_verbal_direccion", False) and e.get("desde") and yo.get("pos"):
				rel = geo.dif_angulo(self.rumbo_oyente(), geo.rumbo_hacia(yo["pos"][0], yo["pos"][1], e["desde"][0], e["desde"][1]))
				self.decir_aviso("bala", tr("Te disparan desde {l}.").format(l=geo.lado(rel)), 4.0, 2)
		elif t == "arma_caliente" and e.get("para") == self.jid:
			self.decir_aviso("calor", tr("El cañón se calienta: dispara en ráfagas cortas."), 10.0, 2)
		elif t == "arma_recalentada" and e.get("para") == self.jid:
			voz.decir(tr("¡Cañón al rojo! No dispara hasta que se enfríe, unos {s} segundos.").format(s=e.get("segundos", 15)), True, 3)
		elif t == "arma_enfriada" and e.get("para") == self.jid:
			voz.decir(tr("Cañón enfriado: puedes volver a disparar."), True, 2)
		elif t == "acierto":
			self.audio.sonar("baja" if e.get("mata") else "acierto", None, "interfaz", 0.7)
			if e.get("derriba"):
				self.decir_aviso("derriba", tr("Enemigo herido grave en el suelo: todavía no está muerto."), 3.0, 2)
		elif t == "muerte":
			if e.get("victima") == self.jid:
				txt = self.orient.narrar_muerte(e)
				voz.decir(txt + " " + tr("Podrás volver a aparecer en unos segundos."), True, 4)
				self.blanco = None
			elif e.get("asesino") == self.jid and e.get("arma") == "prisionero":
				voz.decir(tr("Prisionero: {n}.").format(n=e.get("victima_nombre", "")), False, 2)
				self.orient.blanco_abatido(e.get("victima"))
			elif e.get("asesino") == self.jid:
				self.bajas_mias += 1
				voz.decir(tr("Baja: {n}.").format(n=e.get("victima_nombre", "")), False, 2)
				self.orient.blanco_abatido(e.get("victima"))

			elif detalle == "mucho" and e.get("victima_nombre"):
				voz.aviso(tr("{a} abate a {v}.").format(a=e.get("asesino_nombre") or tr("Alguien"), v=e["victima_nombre"]), 0, 3)
		elif t == "bandera":
			nombre = e.get("nombre", "")
			eq = e.get("equipo")
			est = e.get("estado")
			if est == "capturada":
				self.mando("mando_bandera_capturada" if eq == mi_eq else "mando_bandera_perdida")
				if eq == mi_eq:
					self.audio.sonar("bandera_capturada", None, "interfaz")
					voz.aviso(self.orient.texto_bandera(e, tr("{b} nuestra.").format(b=nombre), tr("Hemos capturado {b}.").format(b=nombre)), 2, 6)
				else:
					self.audio.sonar("bandera_perdida", None, "interfaz")
					voz.aviso(self.orient.texto_bandera(e, tr("{b} perdida.").format(b=nombre), tr("El enemigo ha capturado {b}.").format(b=nombre)), 2, 6)

			elif est == "neutral":
				self.audio.sonar("bandera_neutral", None, "interfaz")
				voz.aviso(tr("{b} queda neutral.").format(b=nombre) if eq != mi_eq else tr("Hemos perdido {b}: queda neutral.").format(b=nombre), 2, 6)
			elif est == "disputa" and eq == mi_eq:
				self.mando("mando_bandera_disputa")
				self.audio.sonar("bandera_disputa", None, "interfaz")
				voz.aviso(self.orient.texto_bandera(e, tr("¡{b} en disputa!").format(b=nombre), tr("¡El enemigo está tomando {b}!").format(b=nombre)), 2, 6)

		elif t == "tickets_bajos":
			if e.get("equipo") == mi_eq:
				self.mando("mando_tickets_bajos")
			self.audio.sonar("tickets_bajos", None, "interfaz")
			nom = NOMBRE_EQUIPO.get(e.get("equipo"), "")
			voz.aviso(tr("Quedan {n} tickets a los {e}.").format(n=e.get("quedan"), e=tr(nom)), 2, 8)
		elif t == "fin":
			self.mando("mando_victoria" if e.get("ganador") == mi_eq else "mando_derrota")
		elif t in ("radio",):
			self.audio.sonar("radio_on", None, "interfaz", 0.6)
			texto = self.orient.texto_radio(e, texto_radio(e.get("mensaje", "")))

			clave = e.get("mensaje", "")
			grabada = 0.0
			if self._voces_activas():
				grabada = self.app.voces.decir(self._voz_radio(e.get("quien", 0), e.get("quien_equipo") or mi_eq, clave), clave, radio=True)
			if grabada and not self.cfg.obtener("audio.leer_radio", False):
				voz.historial.append(texto)
			else:
				voz.aviso(texto, 1, 6)
		elif t in ("chat", "chat_equipo"):
			self.audio.sonar("chat", None, "interfaz", 0.6)
			pre = tr("Equipo") if t == "chat_equipo" else tr("Todos")
			voz.aviso(f"{pre}, {e.get('quien_nombre', '')}: {e.get('texto', '')}", 2, 12)
		elif t == "marcado":
			self.audio.sonar("marcado", tuple(e["pos"]) if e.get("pos") else None, "navegacion", 0.7)
			if mio or detalle != "poco":
				tipos = e.get("tipos", [])
				nombres = ", ".join(tr("infantería") if x == "infanteria" else datos.vehiculos().get(x, {}).get("nombre", x) for x in tipos[:4])
				pos = e.get("pos")
				donde = ayudas.relativa(self.oyente(), self.rumbo_oyente(), pos) if pos else ""
				voz.aviso(tr("{n} enemigos marcados: {t}, el primero {d}.").format(n=e.get("cantidad", 0), t=nombres, d=donde), 2, 5)
		elif t == "aviso":
			txt = AVISOS.get(e.get("texto"), "")
			if txt:
				self.decir_aviso("aviso_" + e.get("texto", ""), tr(txt), 2.0, 3)
		elif t == "bloqueado":
			motivo = {"pared": tr("Pared delante."), "obstaculo": tr("Obstáculo delante."), "vehiculo": tr("Un vehículo te corta el paso."),
					  "escalon": tr("Desnivel demasiado alto."), "pendiente": tr("Pendiente demasiado fuerte."), "barandilla": tr("Barandilla de la cubierta.")}.get(e.get("motivo"), "")
			self.decir_aviso("bloqueado", motivo, 2.5, 1)
		elif t == "sin_municion":
			self.decir_aviso("sin_municion", tr("Sin munición."), 2.0, 3)
		if t in ("daño", "granada_cerca", "bala_pasa", "bandera"):
			self._vibrar_por(e)
		if t == "cambio_soldado" and e.get("para") == self.jid:

			self.audio.sonar("radio_on", None, "interfaz", 0.8)
			partes = [tr("Ahora eres {n}").format(n=e.get("cuerpo", "")), datos.clases().get(e.get("clase", ""), {}).get("nombre", ""),
					  tr("vida {v}").format(v=e.get("vida", 0)), tr({"pie": "de pie", "agachado": "agachado", "tumbado": "tumbado"}.get(e.get("postura"), ""))]
			if e.get("vehiculo") is not None:
				partes.append(tr("en un vehículo"))
			voz.aviso(", ".join(x for x in partes if x) + ".", 3, 1)
			self.aparicion_abierta = False
		elif t == "trampa" and e.get("para") == self.jid:

			self.decir_aviso("trampa", tr("¡Una trampa! Has pisado estacas."), 1.0, 4, True)
		elif t == "tunel_destruido":
			amigo = e.get("equipo") == (self.yo or {}).get("equipo")
			voz.aviso(tr("Han derrumbado nuestra {n}.").format(n=e.get("nombre", "")) if amigo else tr("Túnel enemigo derrumbado: {n}.").format(n=e.get("nombre", "")), 2, 6)
		elif t == "incendio" and e.get("pos") and math.dist(e["pos"][:2], self.oyente()[:2]) < float(e.get("radio", 20)) + 30:
			self.decir_aviso("incendio", tr("¡Napalm! Fuego {d}: sal de ahí.").format(d=ayudas.relativa(self.oyente(), self.rumbo_oyente(), e["pos"])), 2.0, 4, True)
		elif t == "mortero" and mio:

			if e.get("observador") is not None:
				# 1.4.11 (foro, Def-Leppard): el mortero tira al punto que marcó un observador con los prismáticos.
				texto = (tr("Mortero a {d} metros, al punto que marcó {n}.").format(d=e.get("distancia", 0), n=e["observador"]) if e["observador"]
						 else tr("Mortero a {d} metros, al punto que marcaste.").format(d=e.get("distancia", 0)))
				self.decir_aviso("mortero", texto, 1.0, 2)
			else:
				self.decir_aviso("mortero", tr("Mortero a {d} metros.").format(d=e.get("distancia", 0)), 1.0, 2)
		elif t == "rendicion" and e.get("pos"):
			# 1.4.11 (foro, tyrion-lannister): un soldado se rinde; con usar (E) a su lado se le hace prisionero.
			if e.get("equipo") != mi_eq:
				rel = ayudas.relativa(self.oyente(), self.rumbo_oyente(), e["pos"])
				if math.dist(self.oyente()[:2], e["pos"][:2]) < 80:
					self.decir_aviso("rendicion", tr("¡Un enemigo se rinde! {r}. Acércate y pulsa E para hacerlo prisionero.").format(r=rel), 3.0, 3)
			elif detalle != "poco":
				voz.aviso(tr("{n} se ha rendido.").format(n=e.get("nombre", "")), 1, 4)
		elif t == "prisionero" and e.get("quien") != self.jid:
			if e.get("equipo") == mi_eq:
				voz.aviso(tr("{a} hace prisionero a {n}.").format(a=e.get("quien_nombre") or tr("Un compañero"), n=e.get("nombre", "")), 1, 4)
			else:
				voz.aviso(tr("{n} ha caído prisionero.").format(n=e.get("nombre", "")), 1, 4)
		elif t == "rendido_huye" and e.get("equipo") != mi_eq and e.get("pos") and math.dist(self.oyente()[:2], e["pos"][:2]) < 80:
			self.decir_aviso("rendido_huye", tr("El enemigo rendido ha vuelto a coger un arma."), 3.0, 2)
		elif t == "inmersion" and e.get("para") == self.jid:
			voz.decir(tr("¡Inmersión!"), True, 2)                # 1.4.11: submarinos
		elif t == "emersion" and e.get("para") == self.jid:
			voz.decir(tr("En superficie."), True, 2)
		elif t == "profundidad" and mio:
			txt = tr("Profundidad {p}.").format(p=geo.metros(e.get("metros", 0)))
			if e.get("cruza"):
				txt += " " + (tr("Cota periscópica: puedes lanzar torpedos.") if e.get("periscopio") else tr("Por debajo de la cota periscópica."))
			self.decir_aviso("profundidad", txt, 0.5, 2, interrumpir=True)
		elif t == "sonar" and mio:
			rel = ayudas.relativa(self.oyente(), self.rumbo_oyente(), e["pos"], False) if e.get("pos") else ""
			prof = int(e.get("prof", 0))
			que = tr("en superficie") if prof < 1 else tr("a {p} de profundidad").format(p=geo.metros(prof))
			self.decir_aviso("sonar", tr("Sonar: submarino {r}, {q}.").format(r=rel, q=que), 3.0, 2)
		elif t == "sonar_enemigo" and mio:
			self.decir_aviso("sonar_enemigo", tr("¡Sonar enemigo! Un destructor te ha localizado a {d}.").format(d=geo.metros(e.get("distancia", 0))), 6.0, 3)
		elif t == "torpedo" and mio:
			self.decir_aviso("torpedo", tr("¡Torpedo lanzado!"), 1.0, 2)
		elif t == "carga_lanzada" and mio:
			self.decir_aviso("carga_lanzada", tr("Carga de profundidad lanzada."), 1.0, 2)
		elif t == "observador" and mio:
			self.decir_aviso("observador", self._correccion_observador(e), 1.0, 2)
		elif t == "recarga" and mio:
			pass
		elif t == "jefe" and e.get("para") == self.jid:
			if e.get("caido"):
				voz.decir(tr("{c} ha caído. Ahora manda {n}.").format(c=e["caido"], n=e.get("nombre", "")), True, 3)
			else:
				voz.decir(tr("Manda {n}: síguele y haz lo que te diga. La baliza te lleva a su lado.").format(n=e.get("nombre", "")), False, 3)
		elif t == "orden_jefe" and e.get("para") == self.jid:
			from ..nucleo.i18n import de_dict
			self.audio.sonar("radio_on", None, "interfaz", 0.6)
			voz.decir(tr("{n}: «{t}»").format(n=e.get("nombre", ""), t=de_dict(e.get("texto")) if isinstance(e.get("texto"), dict) else str(e.get("texto", ""))), False, 3)
		elif t == "cambio_arma" and mio:
			# 1.4.11 (foro, Def-Leppard): se dice el arma que sacas venga el cambio de donde venga: el número, la siguiente arma
			# (también con RB en el mando), la herramienta de la clase o el cambio automático al quedarse sin balas.
			self.decir(datos.arma(e.get("arma", "")).get("nombre", e.get("arma", "")))
		elif t in ("vehiculo_entrar", "vehiculo_salir") and not mio and self._ocupante_mio(e):
			pass
		elif t == "vehiculo_entrar" and mio:
			self._anunciar_vehiculo(e.get("vehiculo"), e.get("asiento", 0))
		elif t == "asiento":
			self._anunciar_vehiculo(e.get("vehiculo"), e.get("asiento", 0), solo_asiento=True)
		elif t == "vehiculo_salir" and mio:
			self.asistente = None
			self._parar_tonos_vuelo()
			if e.get("salto"):
				heli = datos.vehiculos().get(next((v["tipo"] for v in self.estado.get("vehiculos", []) if v["id"] == e.get("vehiculo")), ""), {}).get("locomocion") == "helicoptero"
				voz.decir(tr("Saltas del helicóptero. P o J para abrir el paracaídas.") if heli else tr("Saltas del avión. P o J para abrir el paracaídas."), True, 3)
			else:
				voz.decir(tr("Bajas del vehículo."), True, 3)
		elif t == "vehiculo_daño":
			v = self.mi_vehiculo()
			if v:
				pct = int(100 * e.get("vida", 0) / max(1, datos.vehiculos().get(v["tipo"], {}).get("vida", 100)))
				self.decir_aviso("veh_daño", tr("Vehículo al {p} por ciento.").format(p=pct), 3.0, 3)
				if pct < 30:
					self.audio.sonar("alarma_daño", None, "navegacion", 0.8)
		elif t == "vehiculo_llamas":
			v = self.mi_vehiculo()
			if v and v["id"] == e.get("vehiculo"):
				voz.decir(tr("¡Tu vehículo está ardiendo! Sal con la E o pide reparación."), True, 4)
		elif t == "vehiculo_destruido":
			pass
		elif t == "despegue" and self._mio_veh(e):
			voz.decir(tr("Despegue. Estás en el aire.") if not e.get("sin_velocidad") else tr("¡Te has salido de la pista sin velocidad! Baja el morro y acelera."), True, 3)
		elif t == "aterrizaje" and self._mio_veh(e) and getattr(self, "_aproximando", False):
			voz.decir(tr("Aterrizaje automático completado en {l}. Frenando.").format(l=e.get("lugar", "")), True, 3)
		elif t == "aterrizaje" and self._mio_veh(e):
			voz.decir(tr("Aterrizaje correcto en {l}.").format(l=e.get("lugar", "")), True, 3)
		elif t == "perdida":
			self.audio.sonar("perdida_alarma", None, "navegacion", 1.0)
			self.decir_aviso("perdida", tr("¡Pérdida! Baja el morro y acelera."), 2.0, 4, True)
		elif t == "varado" and self._mio_veh(e):
			voz.decir(tr("Lancha varada en {l}. Pulsa E para desembarcar.").format(l=e.get("lugar", tr("la playa"))), True, 3)
		elif t == "paracaidas" and mio:
			voz.decir(tr("Paracaídas abierto.") if not e.get("auto") else tr("El paracaídas se abre solo."), True, 3)
		elif t == "aterriza" and mio and self.yo.get("cayendo") == "" and e.get("fuerza", 0) > 4:
			pass
		elif t == "kit":
			clase = datos.clases().get(e.get("clase"), {}).get("nombre", "")
			voz.decir(tr("Recoges el equipo de {c}.").format(c=clase), True, 3)
		elif t in ("herido_grave", "pide_sanitario") and e.get("quien") != self.jid and e.get("equipo") == (self.yo or {}).get("equipo") and e.get("pos"):
			nombre = self.nombre_soldado(e.get("quien"))
			self.audio.sonar("radar_aliado", tuple(e["pos"]), "navegacion", 0.7, ref=10.0, maximo=200.0)
			if t == "herido_grave":
				self.decir_aviso("herido_" + str(e.get("quien")), tr("{n} herido grave {r}: llévale un botiquín o arrástralo con {u}.").format(
					n=nombre, r=ayudas.relativa(self.oyente(), self.rumbo_oyente(), e["pos"], False), u=self.tk.texto_teclas("usar")), 10.0, 2)
			else:
				self.decir_aviso("sanitario", tr("{n}: ¡Sanitario!").format(n=nombre), 5.0, 1)   # varios a la vez: una sola frase (el grito suena de cada uno)
			self.grito("grito_sanitario", e.get("quien"), e.get("equipo", "A"), e["pos"], 5.0)

		elif t == "reanimado" and e.get("pos"):
			if e.get("quien") == self.jid:
				self.decir(tr("Te han levantado. Sigues en combate."))
			elif e.get("equipo") == (self.yo or {}).get("equipo"):
				self.decir_aviso("reanimado", tr("{n} vuelve al combate.").format(n=self.nombre_soldado(e.get("quien"))), 3.0, 1)
		elif t == "vendaje" and mio:
			est = e.get("estado")
			if est == "empieza":
				self.audio.sonar("recarga_fusil", None, "efectos", 0.4, 0.6)
				self.decir_aviso("vendaje", tr("Vendándote: no te muevas."), 1.0, 2, True)
			elif est == "hecho":
				self.decir_aviso("vendaje", tr("Vendado: ya no sangras."), 1.0, 2, True)
			elif est == "interrumpido":
				self.decir_aviso("vendaje", tr("Vendaje interrumpido: te has movido."), 1.0, 2, True)
		elif t == "arrastre" and e.get("pos"):
			if e.get("estado") == "mueve":
				self.audio.sonar("arrastrarse", tuple(e["pos"]), "efectos", 0.6, ref=4.0, maximo=60.0)
			elif mio:
				self.decir(tr("Lo arrastras: muévete hacia cubierto; vuelve a pulsar usar para soltarlo.") if e.get("estado") == "agarra" else tr("Lo sueltas."))
				if e.get("estado") == "agarra":
					self.grito("grito_te_tengo", self.jid, (self.yo or {}).get("equipo", "A"), e["pos"], 4.0)

			elif e.get("herido") == self.jid:
				self.decir(tr("Te arrastran a cubierto.") if e.get("estado") == "agarra" else tr("Te sueltan."))
		elif t == "experiencia" and mio:
			self.decir_aviso("exp", tr("Más {p} puntos por levantar a un compañero.").format(p=e.get("puntos", 0)), 2.0, 1)
		elif t == "curar" and e.get("objetivo") == self.jid and not mio:

			self.decir_aviso("curado", tr("Te curan: vida {v}.").format(v=e.get("vida")), 2.0, 2)
		elif t == "curar" and mio:
			self.decir_aviso("curo", tr("Curas: vida {v}.").format(v=e.get("vida")), 2.0, 2)
		elif t == "reparar" and mio:
			fase = e.get("fase", "casco")
			if fase in PIEZAS_REPARACION:
				# 1.4.11: reparación realista; la pieza y su trabajo, y cuando queda arreglada.
				pieza = nombre_pieza(fase)
				if int(e.get("progreso", 0)) >= 100:
					self.decir_aviso("reparo", tr("{p}: arreglado.").format(p=pieza), 0.5, 2, interrumpir=True)
				else:
					self.decir_aviso("reparo", tr("Reparando {p}: {n} por ciento.").format(p=pieza.lower(), n=e.get("progreso", 0)), 2.0, 2)
			else:
				pct = int(100 * e.get("vida", 0) / max(1, e.get("vida_max", 1)))
				self.decir_aviso("reparo", tr("Reparando: {p} por ciento.").format(p=pct), 2.0, 2)
		elif t == "reabastecido" and e.get("para") == self.jid:
			self._aviso_reabastecido(e)
		elif t == "municion" and e.get("objetivo") == self.jid and not mio:
			self.decir_aviso("muni", tr("Te dan munición."), 3.0, 2)
		elif t == "municion" and mio:
			self.decir_aviso("muni2", tr("Repartes munición."), 3.0, 2)
		elif t == "mina_colocada":
			self.decir_aviso("mina", tr("Mina colocada."), 1.0, 2)
		elif t == "escalera" and mio:
			voz.decir(tr("Tejado.") if e.get("tejado") else tr("Planta {p}.").format(p=e.get("planta")) if e.get("planta") else tr("Planta baja."), True, 3)
		elif t == "postura" and mio:
			voz.decir({"pie": tr("De pie."), "agachado": tr("Agachado."), "tumbado": tr("Cuerpo a tierra.")}.get(e.get("postura"), ""), True, 3)
		elif t == "aparicion" and mio:
			# En un tutorial no corta la presentación: va detrás (antes la cortaba, o había que esperarla entera).
			voz.decir(tr("Apareces en {p}. Mirando al {c}.").format(p=e.get("punto", ""), c=geo.punto_cardinal(self.yo.get("rumbo", 0))), self.tutorial is None, 3, 30)
		elif t == "eliminacion_silenciosa":
			voz.decir(tr("Eliminación silenciosa."), False, 2, 4)
		elif t == "aturdido" and mio:
			voz.decir(tr("¡Culatazo! Estás en el suelo y aturdido un momento."), True, 3)
		elif t == "pista_cerrada":
			propia = e.get("equipo") == mi_eq
			self.audio.sonar("mision_objetivo" if not propia else "alarma_enemiga", None, "interfaz", 0.6)
			if propia:
				voz.aviso(tr("¡Han bombardeado {p}! Está cerrada: nuestros aviones no pueden despegar de ella hasta que la reparen.").format(p=e.get("pista", "")), 3, 8)
			else:
				voz.aviso(tr("¡{p} está llena de cráteres! Sus aviones no pueden despegar ni volver a salir de ella hasta que la reparen.").format(p=e.get("pista", "")), 3, 8)
		elif t == "pista_abierta":
			voz.aviso(tr("{p} vuelve a estar operativa: han tapado los cráteres.").format(p=e.get("pista", "")), 2, 8)
		elif t == "sospecha":
			if e.get("quien") is not None and e.get("pos"):
				self.grito("grito_quien_va", e["quien"], e.get("equipo", "B"), e["pos"], 3.0)
			voz.decir(tr("¡Cuidado! Un guardia sospecha. Quieto, agáchate o escóndete antes de que dé la alarma."), True, 3)
		elif t == "alarma":
			self.audio.sonar("alarma_enemiga", tuple(e["pos"]) if e.get("pos") else None, "efectos", 1.0, ref=60.0, maximo=3000.0)
			if not self.mando("mando_alarma"):
				pass
			voz.decir(tr("¡Alarma! Te han descubierto. El enemigo viene a por ti."), True, 4)
			cerca = [x for x in self.estado.get("soldados", []) if x["equipo"] != mi_eq and x.get("vivo") and math.dist(x["pos"][:2], self.oyente()[:2]) < 70]
			if cerca:
				self.grito("grito_alarma", cerca[0]["id"], cerca[0]["equipo"], cerca[0]["pos"], 5.0)
		elif t == "oleada" and e.get("equipo") != mi_eq:
			voz.aviso(tr("¡Atención! Una oleada enemiga viene hacia tu puesto."), 3, 6)
		elif t == "carga_colocada":
			voz.decir(tr("Carga colocada: explota en {s} segundos. ¡Aléjate!").format(s=int(e.get("segundos", 10))), True, 3)
		elif t == "recoger" and mio:
			self.audio.sonar("papeles", None, "efectos", 0.9)
			voz.decir(tr("Recoges {n}.").format(n=e.get("nombre", "")), True, 3)
		elif t == "prisionero" and e.get("estado") == "liberado":
			self.grito("prisionero_gracias", e.get("quien"), mi_eq, e.get("pos"), 1.0)
			voz.decir(tr("Prisionero liberado: te sigue. Llévalo a la extracción."), False, 3, 8)
		elif t == "personaje" and e.get("papel") == "oficial" and self.cfg.obtener("general.detalle_voz", "normal") == "mucho":
			voz.aviso(tr("Hay un oficial enemigo en la zona del objetivo."), 1, 6)
		elif t == "mision_objetivo":
			self.mando("mando_objetivo_nuevo")
			self.audio.sonar("mision_objetivo", None, "interfaz")
			voz.decir(tr("Objetivo {i} de {n}: {d}").format(i=e.get("indice", 0) + 1, n=e.get("total", 1), d=e.get("descripcion", "")), False, 2, 15)
			if self.cfg.obtener("juego.pausa_automatica", "menus") == "menus_y_eventos" and not getattr(self.f, "en_red", False) and e.get("indice", 0) > 0:
				self._pausa_evento = True
				voz.decir(tr("Partida en pausa. Pulsa cualquier tecla para seguir."), False, 2, 15)

		elif t == "mision_hecho":
			self.mando("mando_objetivo_cumplido")
			self.audio.sonar("mision_hecho", None, "interfaz")
			voz.decir(tr("Objetivo cumplido."), False, 2, 10)
		elif t == "mision_fallida":
			self.mando("mando_mision_fallida")
			self.audio.sonar("mision_fallida", None, "interfaz")
			voz.decir(tr("Misión fallida: {m}").format(m=e.get("motivo", "")), True, 4)
		elif t == "objetivo_destruido":
			if e.get("diana"):
				self.audio.sonar("diana", None, "interfaz", 0.8)
				voz.decir(tr("Diana derribada."), False, 2)
			else:
				voz.aviso(tr("Destruido: {n}.").format(n=e.get("nombre", "")), 2, 6)
		elif t == "vehiculo_robado" and e.get("equipo") != mi_eq:
			pass
		elif t == "red":
			est = e.get("estado")
			voz.decir({"perdida": tr("Se ha perdido la conexión con el servidor. Intentando reconectar."), "recuperada": tr("Conexión recuperada."),
					   "fin": tr("No se ha podido reconectar. Pulsa Escape para salir.")}.get(est, ""), True, 4)
		elif t == "servidor":
			voz.aviso(e.get("texto", ""), 2, 8)

	def _equipo_de(self, sid) -> str:
		if sid == self.jid:
			return self.yo.get("equipo", "A")
		for s in self.estado.get("soldados", []):
			if s["id"] == sid:
				return s["equipo"]
		return ""

	def _gritos(self, e: dict, mi_eq: str) -> None:
		t = e["tipo"]
		q = e.get("quien")
		if t == "disparo" and datos.generico(e.get("arma", "")) == "granada" and q != self.jid:
			self.grito("grito_granada", q, self._equipo_de(q) or mi_eq, e.get("pos"), 3.0)
		elif t == "disparo" and datos.generico(e.get("arma", "")) == "lanzallamas" and q != self.jid and self._equipo_de(q) != mi_eq:
			self._grito_aliado_cerca("grito_lanzallamas", e.get("pos"), mi_eq, 8.0)
		elif t == "mortero" and q != self.jid and self._equipo_de(q) != mi_eq:
			self._grito_aliado_cerca("grito_mortero", e.get("pos"), mi_eq, 10.0)
		elif t == "retirada" and q != self.jid:
			self.grito("grito_retirada", q, e.get("equipo") or mi_eq, e.get("pos"), 6.0)
		elif t == "carga" and q != self.jid:
			self.grito("grito_carga", q, e.get("equipo") or mi_eq, e.get("pos"), 6.0)
		elif t == "bot_grita" and q != self.jid and e.get("clave"):
			self.grito(str(e["clave"]), q, e.get("equipo") or mi_eq, e.get("pos"), 6.0)     # gritos de la doctrina (juego/ia/doctrina.py)
		elif t == "trampa" and e.get("para") != self.jid:
			self._grito_aliado_cerca("grito_trampa", e.get("pos"), mi_eq, 10.0)
		elif t == "incendio" and e.get("pos"):
			self._grito_aliado_cerca("grito_napalm", e.get("pos"), mi_eq, 10.0)
		elif t == "tunel_destruido" and e.get("equipo") != mi_eq:
			self._grito_aliado_cerca("radio_tunel", e.get("pos"), mi_eq, 20.0)

		elif t == "recarga" and q != self.jid and self.audio.t - self.audio.t_combate < 10:
			self.grito("grito_recargando", q, self._equipo_de(q) or mi_eq, e.get("pos"), 8.0)
		elif t == "muerte" and e.get("equipo") == mi_eq and e.get("victima") != self.jid and e.get("pos") and e.get("arma") != "prisionero":
			cerca = [s for s in self.estado.get("soldados", []) if s["equipo"] == mi_eq and s.get("vivo") and math.dist(s["pos"][:2], e["pos"][:2]) < 40]
			if cerca:
				s = cerca[0]
				self.grito("grito_hombre_caido", s["id"], mi_eq, s["pos"], 8.0)
		elif t == "daño" and e.get("para") == self.jid and e.get("cantidad", 0) > 20 and float(e.get("vida", 1) or 0) > 0 \
				and e.get("arma") not in ("caida", "suicidio"):
			# 1.4.11 (foro, tyrion-lannister): «¡Me han dado!» solo si te dan y sigues en pie; no al caer de un tejado ni con
			# el tiro que te mata.
			self.grito("grito_herido", self.jid, mi_eq, self.oyente(), 6.0)
		elif t == "marcado" and q is not None and q != self.jid:
			tipos = e.get("tipos", [])
			bases = [datos.tipo_base(x) for x in tipos]
			clave = "grito_tanque" if "tanque" in bases else "grito_avion" if any(x in ("caza", "bombardero") for x in bases) else ""

			if clave:
				s = next((x for x in self.estado.get("soldados", []) if x["id"] == q), None)
				if s:
					self.grito(clave, q, s["equipo"], s["pos"], 10.0)

	def _mio_veh(self, e) -> bool:
		v = self.mi_vehiculo()
		return v is not None and v["id"] == e.get("vehiculo")

	# ------------------------------------------------------------------ textos
	def _texto_estado(self) -> str:
		yo = self.yo
		if not yo:
			return ""
		if not yo.get("vivo"):
			return tr("Estás fuera de combate.")
		clase = datos.clases().get(yo.get("clase"), {}).get("nombre", "")
		partes = [tr("Vida {v}").format(v=int(yo.get("vida", 0))), clase]
		ranuras, actual = self._ranuras_actuales()
		if ranuras:
			r = ranuras[actual] if actual < len(ranuras) else ranuras[0]
			d = datos.arma(r[0])
			nombre = d.get("nombre", r[0])
			if d.get("modo") in ("herramienta", "observar"):
				partes.append(nombre)
			elif r[0] == "granada":
				partes.append(tr("{n}: {c}").format(n=nombre, c=r[1] + r[2]))
			else:
				partes.append(tr("{n}: {c} en el cargador, {r} de reserva").format(n=nombre, c=r[1], r=r[2]))
			if time.monotonic() and yo.get("recargando_hasta", 0) > self.estado.get("t", 0):
				partes.append(tr("recargando"))
		if yo.get("vehiculo") is None:
			for r in yo.get("ranuras", []):
				if r[0] == "granada":
					partes.append(tr("granadas {n}").format(n=r[1] + r[2]))
		return ". ".join(p for p in partes if p) + "."

	def _ranuras_actuales(self):
		v = self.mi_vehiculo()
		yo = self.yo
		if v is not None:
			a = v["asientos"][yo.get("asiento", 0)]
			if a[4]:
				return a[4], a[3]
			if not self.asiento_datos().get("propias"):
				return [], 0
		return yo.get("ranuras", []), yo.get("arma_actual", 0)

	def _anunciar_arma(self, i: int) -> None:
		ranuras, _ = self._ranuras_actuales()
		if 0 <= i < len(ranuras):
			d = datos.arma(ranuras[i][0])
			self.decir(d.get("nombre", ranuras[i][0]))

	def _herramienta(self) -> None:
		yo = self.yo
		for i, r in enumerate(yo.get("ranuras", [])):
			if datos.arma(r[0]).get("modo") in ("herramienta", "observar", "colocar"):
				actual = yo.get("arma_actual", 0)
				# Si ya la lleva, pasa a la siguiente herramienta (médico: botiquín y munición).
				if actual == i:
					continue
				self.acciones.append(f"arma:{i + 1}")
				return
		self.acciones.append("arma:1")

	def _texto_vehiculo(self) -> str:
		v = self.mi_vehiculo()
		yo = self.yo
		if v is None:
			cercanos = self._lista_vehiculos(40)
			return cercanos[0] if cercanos else tr("No vas en ningún vehículo y no hay ninguno cerca.")
		d = datos.vehiculos().get(v["tipo"], {})
		ad = self.asiento_datos()
		vida = int(100 * v["vida"] / max(1, d.get("vida", 100)))
		kmh = int(abs(v["vel"]) * 3.6)
		partes = [f"{d.get('nombre', v['tipo'])}, {ad.get('nombre', '')}", tr("daños: queda el {p} por ciento").format(p=vida)]
		cat = d.get("categoria")
		if cat == "aire":
			suelo, _ = self.mapa.suelo(v["pos"][0], v["pos"][1], v["pos"][2] + 1)
			partes.append(tr("{k} kilómetros por hora").format(k=kmh))
			partes.append(tr("altura {a} sobre el suelo").format(a=geo.metros(max(0, v["pos"][2] - suelo))))
			partes.append(tr("acelerador {p} por ciento").format(p=int(v.get("acel", 0) * 100)))
			partes.append(tr("rumbo {c}, {g} grados").format(c=geo.punto_cardinal(v["rumbo"]), g=int(v["rumbo"])))
			partes.append(tr("morro {c}").format(c=self._texto_cabeceo(v.get("cabeceo", 0)).replace(tr("mira"), "").strip()))
			al = v.get("alabeo", 0)
			partes.append(tr("alas niveladas") if abs(al) < 4 else tr("alabeo {g} grados a la {l}").format(g=int(abs(al)), l=tr("derecha") if al > 0 else tr("izquierda")))
			if v.get("en_suelo"):
				partes.append(tr("en tierra"))
			elif d.get("locomocion") == "helicoptero":
				partes.append(self._texto_posarse(v).rstrip("."))
		elif cat in ("tierra", "agua"):
			partes.append(tr("{k} kilómetros por hora").format(k=kmh))
			partes.append(tr("rumbo {c}").format(c=geo.punto_cardinal(v["rumbo"])))
			if d.get("locomocion") == "submarino":
				# 1.4.11: la profundidad del submarino y lo que le queda de fondo debajo.
				prof = float(v.get("prof", 0.0))
				partes.append(tr("en superficie") if prof < 0.5 else tr("sumergido a {p}").format(p=geo.metros(prof))
							  + (", " + tr("cota periscópica") if prof <= 12 else ""))
				partes.append(tr("fondo a {p}").format(p=geo.metros(max(0.0, self.mapa.profundidad(v["pos"][0], v["pos"][1]) - prof))))
			elif cat == "agua":
				partes.append(tr("profundidad {p}").format(p=geo.metros(self.mapa.profundidad(v["pos"][0], v["pos"][1]))))
				if v.get("varado"):
					partes.append(tr("varada"))
		if ad.get("torreta"):
			a = v["asientos"][yo.get("asiento", 0)]
			rel = geo.dif_angulo(v["rumbo"], a[1])
			partes.append(tr("arma hacia las {h}, inclinación {c} grados").format(h=geo.reloj(rel), c=int(a[2])))
			if ad.get("indirecto"):
				partes.append(tr("alcance aproximado {d}").format(d=geo.metros(self._alcance_artilleria(a))))
		ranuras, actual = self._ranuras_actuales()
		if ranuras:
			r = ranuras[actual]
			partes.append(tr("{n}: {c} y {r} de reserva").format(n=datos.arma(r[0]).get("nombre", r[0]), c=r[1], r=r[2]))
		ocup = sum(1 for a in v["asientos"] if a[0] is not None)
		partes.append(tr("{o} de {t} asientos ocupados").format(o=ocup, t=len(v["asientos"])))
		return ". ".join(partes) + "."

	def _alcance_artilleria(self, a) -> float:
		r = a[4][a[3]] if a[4] else None
		d = datos.arma(r[0]) if r else {}
		vel = float(d.get("velocidad", 140))
		g = 9.81 * float(d.get("gravedad", 1))
		return vel * vel * math.sin(math.radians(2 * max(1.0, a[2]))) / g

	def _texto_banderas(self) -> str:
		yo = self.yo
		bs = self.estado.get("banderas", [])
		if not bs:
			if self.estado.get("modo") == "mision":
				return tr("En esta misión no hay banderas que tomar: la K te dice el objetivo y la baliza te lleva hasta él.")
			return tr("En este modo no hay banderas.")
		mi_eq = yo.get("equipo", "A")
		frases = []
		for b in bs:
			if b["dueño"] == mi_eq:
				d = tr("nuestra")
			elif b["dueño"] == "neutral":
				d = tr("neutral")
			else:
				d = tr("enemiga")
			if b.get("disputa"):
				d += ", " + tr("en disputa")
			pos = (b["pos"][0], b["pos"][1], self.mapa.altura(*b["pos"]))
			frases.append(f"{b['nombre']}: {d}, {ayudas.relativa(self.oyente(), self.rumbo_oyente(), pos, False)}")
		return ". ".join(frases) + "."

	def _texto_marcador(self) -> str:
		tk = self.estado.get("tickets", {})
		yo = self.yo
		mi = yo.get("equipo", "A")
		bs = self.estado.get("banderas", [])
		mias = sum(1 for b in bs if b["dueño"] == mi)
		suyas = sum(1 for b in bs if b["dueño"] not in (mi, "neutral"))
		otro = "B" if mi == "A" else "A"
		txt = tr("Tickets: nosotros {a}, ellos {b}.").format(a=tk.get(mi, 0), b=tk.get(otro, 0))
		if bs:
			txt += " " + tr("Banderas: {a} nuestras, {b} suyas.").format(a=mias, b=suyas)
		txt += " " + tr("Tú: {b} enemigos abatidos, caído {m} veces, {p} puntos.").format(b=yo.get("bajas", 0), m=yo.get("muertes", 0), p=yo.get("puntos", 0))
		return txt

	def _texto_objetivo(self) -> str:
		m = self.estado.get("mision")
		if m:
			txt = tr("Misión {n}. Objetivo {i} de {t}: {o}").format(n=m.get("nombre", ""), i=m["indice"] + 1, t=m["total"], o=m.get("objetivo", ""))
			if m.get("pos"):
				txt += " " + ayudas.relativa(self.oyente(), self.rumbo_oyente(), m["pos"])
			return txt
		if self.tutorial is not None:
			return self.tutorial.texto_actual()
		modo = self.estado.get("modo")
		if modo == "conquista":
			return tr("Conquista: captura las banderas enemigas y defiende las tuyas. Pulsa O para oír su estado.")
		if modo == "equipos":
			return tr("Combate por equipos: abate enemigos hasta dejarlos sin tickets.")
		return tr("Entrenamiento libre: practica con las dianas y los vehículos.")

	def _decir_tramo(self) -> None:
		b = self.baliza
		if b is None:
			self.decir(tr("No hay baliza. Pulsa B para elegir un destino."))
			return
		p = self.oyente()
		sig = b.siguiente(p, self.t, self._loc())
		destino_txt = ayudas.relativa(p, self.rumbo_oyente(), (sig[0], sig[1], self.mapa.suelo(sig[0], sig[1])[0]), False)
		self.decir(tr("Siguiente tramo {d}. Quedan {r} de camino hasta {n}.").format(d=destino_txt, r=geo.metros(b.restante(p)), n=b.nombre))

	def _decir_directo(self) -> None:
		b = self.baliza
		if b is None:
			self.decir(tr("No hay baliza. Pulsa B para elegir un destino."))
			return
		p = self.oyente()
		self.decir(tr("{n} en línea recta: {r}; {a}.").format(n=b.nombre, r=ayudas.relativa(p, self.rumbo_oyente(), b.destino), a=ayudas.absoluta(p, b.destino)))

	@staticmethod
	def _correccion_observador(e: dict) -> str:
		"""«Observador: largo, 20 metros; 5 a la izquierda.» o «En el blanco.», vistos desde el mortero."""
		largo, lado = int(e.get("largo", 0)), int(e.get("lado", 0))
		partes = []
		if abs(largo) >= 5:
			partes.append((tr("largo, {m} metros") if largo > 0 else tr("corto, {m} metros")).format(m=abs(largo)))
		if abs(lado) >= 5:
			partes.append((tr("{m} a la derecha") if lado > 0 else tr("{m} a la izquierda")).format(m=abs(lado)))
		quien = e.get("nombre") or tr("Observador")
		if not partes:
			return tr("{q}: en el blanco.").format(q=quien)
		return tr("{q}: {c}.").format(q=quien, c="; ".join(partes))

	PERIODO_KIT = 3.0       # cada cuántos segundos suena el equipo de los caídos cercanos
	RADIO_KIT = 25.0        # a qué distancia se oye y lo dice el radar

	def kits_cercanos(self, radio: float | None = None) -> list[dict]:
		"""El equipo de los caídos que manda el servidor, del más cercano al más lejano (hasta ``radio`` metros)."""
		p = (self.yo or {}).get("pos") or self.oyente()
		radio = PantallaJuego.RADIO_KIT if radio is None else radio
		kits = [k for k in self.estado.get("kits", []) if k.get("pos") and math.dist(p[:2], k["pos"][:2]) < radio]
		return sorted(kits, key=lambda k: math.dist(p[:2], k["pos"][:2]))

	def _sonar_kits(self, t: float, yo: dict) -> None:
		"""1.4.11 (issue 19, MichalBrajer123): el equipo que deja un caído no sonaba y sin ver era casi imposible
		encontrarlo. Ahora, cada 3 segundos, suena suave el ruido del equipo (correaje y metal del arma) desde los dos más
		cercanos, a menos de 25 metros, como la caja de suministros del comandante (sonido propio: equipo_caido)."""
		if yo.get("vehiculo") is not None or t < getattr(self, "_t_kits", 0.0) or not self.cfg.obtener("juego.sonido_equipo_caidos", True):
			return
		cerca = self.kits_cercanos()[:2]
		if not cerca:
			return
		self._t_kits = t + self.PERIODO_KIT
		for k in cerca:
			try:
				self.audio.sonar("equipo_caido", tuple(k["pos"]), "efectos", 0.6, 1.0, ref=4.0, maximo=self.RADIO_KIT + 10)
			except Exception:
				log.exception("No se pudo sonar el equipo de un caído")

	def _radar(self, automatico: bool = False) -> None:
		yo = self.yo
		p = self.oyente()
		mi = yo.get("equipo")
		modo = self.cfg.obtener("juego.radar", "completo")
		if modo == "no":
			self.decir(tr("El radar está desactivado en este perfil: guíate por el oído."))
			return
		contactos = []
		for s in self.estado.get("soldados", []):
			if not s.get("vivo"):
				continue
			d = math.dist(p[:2], s["pos"][:2])
			if s["equipo"] != mi and modo == "aliados":
				continue                                 # realismo: solo se sabe dónde están los tuyos
			if s["equipo"] != mi:

				contactos.append((0, d, s, "enemigo"))
			elif d < 150:
				contactos.append((1, d, s, "aliado"))
		contactos.sort(key=lambda c: (c[0], c[1]))
		# 1.4.11 (issue 19): el equipo de un caído más cercano, solo al pedir el radar (el automático no lo repite).
		kit = None if automatico else next(iter(PantallaJuego.kits_cercanos(self)), None)
		kit_frase = tr("Equipo de un caído {r}").format(r=ayudas.relativa(p, self.rumbo_oyente(), kit["pos"])) if kit else ""
		if not contactos:
			if kit_frase:
				self.decir(kit_frase + ".")
			elif not automatico:                     # el automático calla si no hay nadie (antes lo repetía cada 20 s)
				self.decir(tr("Sin contactos: ningún enemigo a la vista ni compañeros cerca."))
			return
		frases = []
		for i, (_, d, s, tipo) in enumerate(contactos[:7]):
			que = tr("Enemigo") if tipo == "enemigo" else s["nombre"]
			if s.get("vehiculo") is not None:
				veh = next((v for v in self.estado.get("vehiculos", []) if v["id"] == s["vehiculo"]), None)
				if veh:
					que += " " + tr("en {v}").format(v=datos.vehiculos().get(veh["tipo"], {}).get("nombre", ""))
			elif tipo == "enemigo" and s.get("rendido"):
				que = tr("Enemigo rendido")
			elif tipo == "enemigo":
				que += " " + datos.clases().get(s.get("clase"), {}).get("nombre", "").lower()
			frases.append(f"{que} {ayudas.relativa(p, self.rumbo_oyente(), s['pos'])}")
			self._ping_diferido(0.35 * i, "radar_enemigo" if tipo == "enemigo" else "radar_aliado", tuple(s["pos"]))
		if kit_frase:
			frases.append(kit_frase)
		if automatico:
			self.app.voz.aviso(". ".join(frases) + ".", 1, 6)   # espera su turno: no corta lo que se está diciendo
		else:
			self.decir(". ".join(frases) + ".")

	def _ping_diferido(self, retraso: float, clave: str, pos) -> None:
		if not hasattr(self, "_pings"):
			self._pings = []
		self._pings.append((self.t + retraso, clave, pos))

	def _lista_vehiculos(self, radio: float) -> list[str]:
		p = self.oyente()
		mi = self.yo.get("equipo")
		out = []
		vs = sorted(self.estado.get("vehiculos", []), key=lambda v: math.dist(p[:2], v["pos"][:2]))
		for v in vs:
			d = math.dist(p[:2], v["pos"][:2])
			if d > radio or v.get("destruido") or v["tipo"] == "portaaviones" or v["id"] == self.yo.get("vehiculo"):
				continue
			dd = datos.vehiculos().get(v["tipo"], {})
			libres = sum(1 for a in v["asientos"] if a[0] is None)
			dueño = tr("aliado") if v["equipo"] == mi else tr("sin dueño") if not v["equipo"] else tr("enemigo")
			estado = tr("vacío") if libres == len(v["asientos"]) else tr("{n} asientos libres").format(n=libres) if libres else tr("lleno")
			out.append(f"{dd.get('nombre', v['tipo'])} {dueño}, {estado}, {ayudas.relativa(p, self.rumbo_oyente(), v['pos'])}")
		return out

	def _decir_camino(self) -> None:
		"""1.4.10 (foro): por dónde vas conduciendo, qué corta el paso, qué vehículos hay atravesados y por dónde está libre."""
		v = self.mi_vehiculo()
		if v is None:
			self.decir(tr("No vas en un vehículo."))
			return
		nombres = {k: d.get("nombre", k) for k, d in datos.vehiculos().items()}
		rumbo = v["rumbo"] if v.get("vel", 0) >= 0 else geo.norm_rumbo(v["rumbo"] + 180)
		frases = ayudas.camino_vehiculo(self.mapa, v["pos"], rumbo, self.estado.get("vehiculos", []), v["id"], self.yo.get("equipo", "A"), nombres)
		self.decir(". ".join(frases) + ".")

	def _vehiculos_cerca(self) -> None:
		lista = self._lista_vehiculos(250)
		self.decir(". ".join(lista[:6]) + "." if lista else tr("No hay vehículos cerca."))

	def _anunciar_vehiculo(self, vid, asiento: int, solo_asiento: bool = False) -> None:
		v = next((x for x in self.estado.get("vehiculos", []) if x["id"] == vid), None)
		tipo = v["tipo"] if v else ""
		d = datos.vehiculos().get(tipo, {})
		ads = d.get("asientos", [])
		ad = ads[asiento] if asiento < len(ads) else {}
		reales = v["asientos"][asiento][4] if v and asiento < len(v.get("asientos", [])) else []
		armas = ", ".join(datos.arma(r[0]).get("nombre", r[0]) for r in reales) if reales else \
			", ".join(datos.arma(w).get("nombre", w) for w in ad.get("armas", []))
		txt = ad.get("nombre", "") if solo_asiento else f"{d.get('nombre', tipo)}, {ad.get('nombre', '')}"
		if armas:
			txt += ". " + tr("Armas: {a}").format(a=armas)
		pistas = self.cfg.obtener("avisos.pistas", "a_veces")
		vistos = self.__dict__.setdefault("_pistas_vistas", set())
		dar_pista = pistas == "frecuentes" or (pistas == "a_veces" and (tipo, asiento) not in vistos)
		vistos.add((tipo, asiento))
		if self.cfg.obtener("general.detalle_voz", "normal") != "poco" and not solo_asiento and dar_pista:
			cat = d.get("categoria")
			if cat == "aire" and asiento == 0 and d.get("locomocion") == "helicoptero":
				txt += ". " + tr("Flecha arriba sube y despega, flecha abajo baja y aterriza en cualquier claro llano. W avanza, S retrocede, A y D o las flechas izquierda y derecha giran. Para posarte, baja despacio y casi parado.")
			elif cat == "aire" and asiento == 0:

				txt += ". " + tr("W y S, acelerador. Flechas arriba y abajo, morro; izquierda y derecha, alabeo. A y D, timón. Retroceso activa el asistente de vuelo. Para despegar, acelera y sube el morro al pasar de 150 kilómetros por hora.")
			elif d.get("locomocion") == "submarino" and asiento == 0:
				txt += ". " + tr("W acelera, S frena y da marcha atrás, A y D giran. Flecha abajo se sumerge y flecha arriba sube. Espacio lanza un torpedo hacia proa, a cota periscópica: 12 metros o menos. Sumergido solo te alcanzan los torpedos y las cargas de profundidad.")
			elif cat in ("tierra", "agua") and asiento == 0:
				txt += ". " + tr("W acelera, S frena y da marcha atrás, A y D giran.")
				if ad.get("torreta"):
					txt += " " + tr("Las flechas mueven la torreta.")
			elif ad.get("torreta"):
				txt += ". " + tr("Las flechas apuntan, espacio dispara.")
			if ad.get("indirecto"):
				txt += " " + tr("Flechas arriba y abajo cambian la elevación y el alcance; la I te dice el alcance.")
			txt += " " + tr("X cambia de asiento, E para bajar.")
		self.decir(txt)

	def _ayuda(self, ctx: str) -> None:
		from .pantallas_partida import ayuda_teclas
		ayuda_teclas(self.app, "avion" if ctx == "avion" else "vehiculo" if ctx == "vehiculo" else "pie")

	def _pausa(self) -> None:
		from .pantallas_partida import menu_pausa
		self.pausada = True
		menu_pausa(self.app, self)

	# ------------------------------------------------------------------ orientación automática
	def _loc(self) -> str:
		v = self.mi_vehiculo()
		if v is None:
			return "pie"
		d = datos.vehiculos().get(v["tipo"], {})
		return {"rueda": "rueda", "oruga": "oruga", "agua": "agua", "agua_profunda": "agua_profunda", "aire": "aire"}.get(d.get("locomocion"), "pie")

	def _orientacion_automatica(self, ctx: str, dt: float) -> None:
		yo = self.yo
		p = yo["pos"]
		auto = self.cfg.obtener("juego.anuncios_automaticos", True)
		# Pings del radar.
		for item in list(getattr(self, "_pings", [])):
			if self.t >= item[0]:
				self._pings.remove(item)
				self.audio.sonar(item[1], item[2], "navegacion", 0.8, ref=10.0, maximo=3000.0)
		# Zona.
		zona = self.mapa.zona_de(p[0], p[1])
		nombre = zona.nombre if zona else None
		if nombre != self.ultima_zona:
			if nombre and auto and ctx != "avion" and self.cfg.obtener("orientacion.zonas_al_entrar", True):
				self.audio.sonar("zona_entrar", None, "navegacion", 0.5)
				self.app.voz.aviso(tr("Entras en {z}.").format(z=nombre), 1, 4)

			self.ultima_zona = nombre
		# Edificio y planta.
		e = self.mapa.edificio_en(p[0], p[1])
		planta = (e.id, e.planta_de(p[2])) if e is not None and p[2] < e.techo - 0.3 else None
		if planta != self.ultima_planta and ctx == "pie":
			if planta is not None and (self.ultima_planta is None or self.ultima_planta[0] != planta[0]):
				self.app.voz.aviso(tr("Entras en {n}, {p} plantas.").format(n=e.nombre, p=e.plantas), 1, 4)
			elif planta is None and self.ultima_planta is not None:
				self.app.voz.aviso(tr("Sales al exterior."), 1, 4)
			self.ultima_planta = planta
		# Zona de captura.
		dentro = None
		for i, b in enumerate(self.estado.get("banderas", [])):
			if math.dist(p[:2], b["pos"][:2]) <= b.get("radio", 14):
				dentro = i
				break
		if dentro != self.en_bandera:
			if dentro is not None:
				b = self.estado["banderas"][dentro]
				self.audio.sonar("bandera_zona", None, "interfaz", 0.7)
				mi = yo.get("equipo")
				dueño = tr("nuestra") if b["dueño"] == mi else tr("neutral") if b["dueño"] == "neutral" else tr("enemiga")
				self.app.voz.decir(tr("Zona de captura de {b}, {d}.").format(b=b["nombre"], d=dueño), False, 2)
				self.progreso_dicho = {}
			self.en_bandera = dentro
		if dentro is not None:
			b = self.estado["banderas"][dentro]
			prog = b["progreso"] if yo.get("equipo") == "A" else -b["progreso"]
			paso = int((prog + 1) * 4)     # 0..8: cada cuarto de camino
			if self.progreso_dicho.get("p") is not None and paso != self.progreso_dicho["p"] and b["dueño"] != yo.get("equipo"):
				pct = int((prog + 1) * 50)
				self.app.voz.aviso(tr("Captura al {p} por ciento.").format(p=pct), 2, 3)
			self.progreso_dicho["p"] = paso
		# Atasco: se intenta avanzar y no se avanza.
		if ctx == "pie" and self.tk.pulsada("adelante") and yo.get("vel", 0) < 0.2 and not yo.get("nadando"):
			self._t_quieto = getattr(self, "_t_quieto", 0.0) + dt
			if self._t_quieto > 2.5:
				self._t_quieto = 0.0
				self.decir_aviso("atasco", tr("No avanzas. Pulsa Q para saber qué tienes delante, o gira y prueba por otro lado."), 6.0, 2)
		else:
			self._t_quieto = 0.0
		# Proximidad al andar: pared, agua, desnivel; puertas y escaleras.
		if ctx == "pie" and self.t - self.t_prox > 0.35:
			self.t_prox = self.t
			if yo.get("mov") and yo.get("vel", 0) > 0.3 or self.tk.pulsada("adelante"):
				aviso = ayudas.proximidad(self.mapa, p, self.rumbo_local)
				if aviso:
					self.audio.sonar({"pared": "nav_pared", "agua": "nav_agua", "caida": "nav_caida"}[aviso], None, "navegacion", 0.7)
			self._puertas_y_escaleras(p)

	def _puertas_y_escaleras(self, p) -> None:
		if self.t - self.t_avisos.get("puerta_ping", -99) > 2.5:
			mejor, md = None, 9.0
			for e in self.mapa.edificios_cerca(p[0], p[1]) + self.mapa.edificios_cerca(p[0] + 16, p[1]) + self.mapa.edificios_cerca(p[0] - 16, p[1]):
				for d in e.puertas:
					dd = math.hypot(d[0] - p[0], d[1] - p[1])
					if dd < md:
						mejor, md = (d[0], d[1], e.z + 1.0), dd
			if mejor is not None:
				self.t_avisos["puerta_ping"] = self.t
				self.audio.sonar("nav_puerta", mejor, "navegacion", 0.5, ref=3.0, maximo=15.0)
		e = self.mapa.edificio_en(p[0], p[1])
		cerca = e is not None and math.hypot(e.escalera[0] - p[0], e.escalera[1] - p[1]) < 2.2
		if cerca and not getattr(self, "_escalera_cerca", False):
			self.audio.sonar("nav_escalera", (e.escalera[0], e.escalera[1], p[2] + 1), "navegacion", 0.6, ref=3.0, maximo=10.0)
			self.app.voz.aviso(tr("Escalera: Inicio para subir, Fin para bajar."), 1, 3)
		self._escalera_cerca = cerca

	def _baliza(self, dt: float) -> None:
		b = self.baliza
		if b is None:
			return
		b.actualizar_destino()
		p = self.oyente()
		loc = self._loc()
		dist = math.dist(p[:2], b.destino[:2])
		llegada = 6.0 if loc == "pie" else 25.0 if loc != "aire" else 120.0
		if loc == "pie" and b.dinamica is not None:
			# 1.4.11 (foro, tyrion-lannister): a pie hacia un vehículo o un compañero, la baliza guía hasta 3,5 metros, donde
			# ya se puede subir con la E. Antes callaba a 6 metros del centro del vehículo, fuera del alcance para subir, y
			# había que buscarlo a mano con la B y las flechas.
			llegada = 3.5
		if loc == "aire" and self._pista_de_baliza() is not None:
			llegada = -1.0                          # en el aire, la baliza de una pista sigue hasta aterrizar
		if dist < llegada:
			# Una sola vez. Con un destino que se mueve (un vehículo, un compañero) la baliza no se quita, y antes avisaba en
			# cada fotograma: el lector repetía «Has llegado» sin parar y no se podía seguir (foro, tutoriales de vehículos).
			if not b.llegado:
				b.llegado = True
				self.audio.sonar("nav_llegada", None, "navegacion", 1.0)
				self.app.voz.decir(tr("Has llegado a {n}.").format(n=b.nombre), True, 3)
				if self.tutorial is not None:
					self.tutorial.cuenta["llegada"] = self.tutorial.cuenta.get("llegada", 0) + 1
				if b.dinamica is None:
					self.baliza = None
			return                                   # junto al destino, la baliza calla
		if b.llegado and dist > llegada * 1.5 + 2:
			b.llegado = False                        # te has alejado (o el destino se ha ido): vuelve a guiarte
		intervalo = max(0.45, min(1.6, dist / 60.0))
		if int(self.cfg.obtener("juego.asistencia_navegacion", 1)) >= 2:
			sig0 = b.siguiente(p, self.t, loc)
			if abs(geo.dif_angulo(self.rumbo_oyente(), geo.rumbo_hacia(p[0], p[1], sig0[0], sig0[1]))) < 15:
				intervalo *= 0.5                         # bien encarado: la baliza pita el doble de rápido
		if self.t - b.t_ping >= intervalo:
			b.t_ping = self.t
			sig = b.siguiente(p, self.t, loc)
			if dist < 15.0 and loc == "pie":
				sig = (b.destino[0], b.destino[1])      # los últimos metros, desde el propio destino, no desde un punto del camino
			z = self.mapa.suelo(sig[0], sig[1], p[2])[0] + 1.6 if loc != "aire" else b.destino[2] + 2
			self.audio.sonar("nav_baliza", self.pos_baliza(p, (sig[0], sig[1], z)), "navegacion", 0.9, ref=12.0, maximo=5000.0)

	ALCANCE_GRITO_CONTACTO = 150.0        # metros: más lejos, el compañero no grita «¡contacto!» (no lo ve)
	BALIZA_MAX_M = 18.0

	@classmethod
	def pos_baliza(cls, oyente, punto) -> tuple:
		"""Dónde suena el pitido: en la dirección del siguiente punto, pero a 18 metros como mucho. La distancia ya la dice
		el ritmo del pitido; puesto en el punto de verdad (a cientos de metros en una lancha o un avión), sonaba tan flojo
		que el motor propio lo tapaba (foro, 1.4.5)."""
		dx, dy, dz = punto[0] - oyente[0], punto[1] - oyente[1], punto[2] - oyente[2]
		d = math.sqrt(dx * dx + dy * dy + dz * dz)
		if d <= cls.BALIZA_MAX_M:
			return tuple(punto)
		k = cls.BALIZA_MAX_M / d
		return (oyente[0] + dx * k, oyente[1] + dy * k, oyente[2] + dz * k)

	def _baliza_al_jefe(self) -> None:
		"""1.4.11: en una misión de soldado raso, mientras toca seguir al jefe la baliza va a él (se mueve con él); cuando el
		objetivo es otro, la baliza vuelve a lo de siempre."""
		m = self.estado.get("mision") or {}
		jid = m.get("jefe")
		b = self.baliza
		if jid is None or not m.get("seguir"):
			if b is not None and getattr(b, "al_jefe", False):
				self.baliza = None
			return
		if b is not None and getattr(b, "al_jefe", None) == jid:
			return
		def pos_jefe(jid=jid):
			s = next((x for x in self.estado.get("soldados", []) if x["id"] == jid and x.get("vivo")), None)
			return s["pos"] if s else None
		p = pos_jefe()
		if p is None:
			return
		self.baliza = ayudas.Baliza(self.nav, m.get("jefe_nombre") or tr("tu jefe"), p, self._loc(), pos_jefe)
		self.baliza.al_jefe = jid

	def _baliza_automatica(self) -> None:
		"""Asistencia de navegación 3: si no hay baliza, se pone sola hacia el objetivo (el de la misión o la bandera que
		hay que tomar más cerca)."""
		if int(self.cfg.obtener("juego.asistencia_navegacion", 1)) < 3 or self.baliza is not None or not self.yo.get("vivo"):
			return
		if self.t - getattr(self, "_t_baliza_auto", -99) < 8:
			return
		self._t_baliza_auto = self.t
		p = self.oyente()
		m = self.estado.get("mision") or {}
		nombre, pos = None, None
		if m.get("pos"):
			nombre, pos = tr("el objetivo"), m["pos"]
		else:
			mi = self.yo.get("equipo")
			ajenas = [b for b in self.estado.get("banderas", []) if b.get("dueño") != mi]
			if ajenas:
				b = min(ajenas, key=lambda b: math.dist(p[:2], b["pos"][:2]))
				nombre, pos = b["nombre"], list(b["pos"][:2]) + [self.mapa.altura(*b["pos"][:2])]
		if pos is not None and math.dist(p[:2], pos[:2]) > 15:
			self.baliza = ayudas.Baliza(self.nav, nombre, pos, self._loc())
			self.app.voz.aviso(tr("Baliza automática hacia {n}.").format(n=nombre), 1, 4)

	def _encarar_tramo(self) -> None:
		"""Asistencia de navegación 1 o más: girar hacia el siguiente tramo de la ruta de la baliza."""
		if int(self.cfg.obtener("juego.asistencia_navegacion", 1)) < 1:
			self.decir(tr("La asistencia de navegación está desactivada en las opciones."))
			return
		if self.baliza is None:
			self.decir(tr("No hay baliza: elige un destino con la B."))
			return
		p = self.oyente()
		sig = self.baliza.siguiente(p, self.t, self._loc())
		rel = geo.dif_angulo(self.rumbo_local, geo.rumbo_hacia(p[0], p[1], sig[0], sig[1]))
		self.giro_45 += rel
		self.decir(tr("Encarado hacia el siguiente tramo, a {d}.").format(d=geo.metros(math.dist(p[:2], sig[:2]))))

	# ------------------------------------------------------------------ puntería
	def _candidatos(self) -> list:
		"""Enemigos que tu equipo tiene a la vista (detectados), delante de ti. Nada que no se vea."""
		yo = self.yo
		p = self.oyente()
		mi = yo.get("equipo")
		r0, c0 = self._mira()
		out = []
		for s in self.estado.get("soldados", []):
			if s["equipo"] == mi or not s.get("vivo") or not s.get("detectado") or s.get("rendido"):
				continue                                 # 1.4.11: al que se rinde no se le elige como blanco
			# Al pecho según su postura, como lo cuenta la simulación: antes era siempre 1,2 metros y a uno tumbado
			# (pecho a 0,25) la mira se quedaba casi un metro por encima; de lejos no se le acertaba nunca (foro, 1.4.7).
			pos = (s["pos"][0], s["pos"][1], s["pos"][2] + ALTURA_PECHO.get(s.get("postura"), 1.25))
			d = math.dist(p, pos)
			if d > 450:
				continue
			# 1.4.8: las balas caen, tardan en llegar y se las lleva el viento: la ayuda apunta donde hay que apuntar.
			mira = self._mira_balistica(p, pos, s)
			rel = geo.dif_angulo(r0, geo.rumbo_hacia(p[0], p[1], mira[0], mira[1]))
			if abs(rel) > 80:
				continue
			out.append((abs(rel), s, pos, rel, geo.cabeceo_hacia(p, mira) - c0, d))
		for o in self.estado.get("objetivos", []):
			if o.get("destruido") or o["equipo"] == mi:
				continue
			d = math.dist(p, o["pos"])
			rel = geo.dif_angulo(r0, geo.rumbo_hacia(p[0], p[1], o["pos"][0], o["pos"][1]))
			if d < 200 and abs(rel) < 80 and self.mapa.vision(p, o["pos"]):
				mira = self._mira_balistica(p, tuple(o["pos"]))
				out.append((abs(rel), {"id": f"o{o['id']}", "nombre": o["nombre"], "objetivo": True}, tuple(o["pos"]), rel, geo.cabeceo_hacia(p, mira) - c0, d))
		out.sort(key=lambda x: x[0])
		return out

	def _mira_balistica(self, p, pos, s: dict | None = None) -> tuple:
		"""1.4.8: con la ayuda de puntería, el punto al que hay que apuntar con el arma de bala que llevas para dar en
		«pos»: sube lo que cae la bala a esa distancia, adelanta lo que se mueve el blanco mientras vuela la bala (su
		velocidad sale de las dos últimas instantáneas) y corrige el viento. Sin ayuda (nivel 0) o con otra arma, «pos»."""
		if int(self.cfg.obtener("juego.asistencia_punteria", 2)) < 1:
			return pos
		ranuras, actual = self._ranuras_actuales()
		if not ranuras or not (0 <= actual < len(ranuras)):
			return pos
		d = datos.arma(ranuras[actual][0])
		if d.get("modo") != "bala":
			return pos
		vb = (0.0, 0.0, 0.0)
		if s is not None and s.get("id") is not None:
			huellas = self.__dict__.setdefault("_huellas_blancos", {})
			t = float(self.estado.get("t", 0.0) or 0.0)
			h = huellas.get(s["id"])
			if h is None or t - h[0] > 1.0:
				huellas[s["id"]] = (t, tuple(s["pos"]), (0.0, 0.0, 0.0))
			elif t > h[0] + 1e-3:
				dt = t - h[0]
				v = ((s["pos"][0] - h[1][0]) / dt, (s["pos"][1] - h[1][1]) / dt, 0.0)
				if math.hypot(v[0], v[1]) > 12.0:
					v = (0.0, 0.0, 0.0)          # un salto (reaparición, subir a un vehículo): no es velocidad
				huellas[s["id"]] = (t, tuple(s["pos"]), v)
			vb = huellas[s["id"]][2]
			if len(huellas) > 200:
				huellas.clear()
		w = self.estado.get("viento") or [0, 0]
		try:
			dx, dy, _ = geo.direccion(float(w[0]) + 180.0)
			viento = (dx * float(w[1]), dy * float(w[1]))
			from ..simulacion import balistica
			return balistica.punto_de_mira(d, p, pos, vb, viento)[0]
		except (TypeError, ValueError, IndexError, ZeroDivisionError, OverflowError):
			return pos

	def _mira(self) -> tuple[float, float]:
		v = self.mi_vehiculo()
		if v is not None:
			ad = self.asiento_datos()
			a = v["asientos"][self.yo.get("asiento", 0)]
			if ad.get("torreta"):
				return a[1], a[2]
			return v["rumbo"], v.get("cabeceo", 0)
		return self.rumbo_local, self.yo.get("cabeceo", 0)

	def _punteria_tono(self, dt: float) -> None:
		nivel = int(self.cfg.obtener("juego.asistencia_punteria", 2))
		if nivel <= 0 or self.contexto() == "avion" and nivel < 1:
			return
		cands = self._candidatos()
		obj = None
		if self.blanco is not None:
			obj = next((c for c in cands if c[1]["id"] == self.blanco), None)
			if obj is None:
				# Tu blanco ha dejado de verse: casi siempre se ha agachado o tumbado al oír tus tiros (de lejos ya no se
				# ve) o se ha metido tras algo. Antes el tono saltaba en silencio a otro y parecía derribado sin el sonido
				# de baja (foro, 1.4.7). Ahora se dice, el tono calla y, si vuelve a asomar, se avisa y sigue con él.
				estado = self._estado_blanco()
				if estado == "oculto" and self.__dict__.get("_blanco_visto", True):
					self._blanco_visto = False
					self.app.voz.aviso(tr("Tu blanco ya no se ve: se ha agachado, tumbado o cubierto, pero sigue vivo. Espera a que asome o elige otro."), 2, 5)
				elif estado == "fuera":
					self.blanco = None
					self._blanco_visto = True
				self.fijado = False
				return
			if not self.__dict__.get("_blanco_visto", True):
				self._blanco_visto = True
				self.app.voz.aviso(tr("Tu blanco vuelve a verse."), 2, 4)
		if obj is None and cands:
			obj = cands[0]
		if obj is None:
			self.fijado = False
			return
		err = math.hypot(obj[3], obj[4] * 1.2)
		# ¿Llega tu arma? (foro, 1.4.7: «me cuesta distinguir cuando tengo a alguien a tiro»). Con margen para que no
		# cambie a cada paso en el borde: entra al 95 % del alcance y sale al pasarlo.
		a_tiro = True
		arma = self._alcance_arma_actual() if self.cfg.obtener("avisos.a_tiro", True) else None
		if arma is not None:
			antes = self.__dict__.get("_a_tiro")
			a_tiro = obj[5] <= (arma if antes else arma * 0.95)
			if self.blanco is not None and obj[1]["id"] == self.blanco and antes is not None and a_tiro != antes:
				self.app.voz.aviso(tr("Blanco a tiro.") if a_tiro else tr("Blanco fuera de alcance."), 2, 2)
			self._a_tiro = a_tiro
		intervalo = 0.12 + min(1.0, err / 40.0)
		if self.t - self.t_tono >= intervalo:
			self.t_tono = self.t
			tono = 1.6 if err < 3 else 1.0 + max(0.0, (20 - err) / 40)
			if not a_tiro:
				tono *= 0.6                      # más grave: lo apuntas, pero tu arma no llega
			self.audio.sonar("apuntar_tono", obj[2], "navegacion", 0.45, tono, ref=10.0, maximo=1000.0)
		# «Fijado» de verdad: dentro del cono de las opciones y, de lejos, encima del cuerpo (un metro y medio a esa
		# distancia). Antes, a 300 metros, sonaba con la mira a 13 metros del blanco (foro, 1.4.7).
		cono = float(self.cfg.obtener("juego.punteria_cono", 2.5))
		if obj[5] > 1.0:
			cono = min(cono, max(0.3, math.degrees(math.atan2(1.5, obj[5]))))
		fijado = err < cono
		if fijado and not self.fijado and a_tiro:
			self.audio.sonar("apuntar_fijado", None, "navegacion", 0.6)
		self.fijado = fijado

	def _estado_blanco(self) -> str:
		"""Qué es de tu blanco elegido cuando no está entre los que se pueden elegir: «oculto» (vivo, pero tu equipo ya no
		lo ve), «visto» (se le ve, pero no delante de ti: te has girado) o «fuera» (muerto, destruido o ya no existe)."""
		b = self.blanco
		if isinstance(b, str) and b.startswith("o"):
			o = next((x for x in self.estado.get("objetivos", []) if f"o{x['id']}" == b), None)
			return "fuera" if o is None or o.get("destruido") else "visto"
		s = next((x for x in self.estado.get("soldados", []) if x["id"] == b), None)
		if s is None or not s.get("vivo"):
			return "fuera"
		return "visto" if s.get("detectado") else "oculto"

	def _alcance_arma_actual(self) -> float | None:
		"""Hasta dónde llega el arma que llevas en la mano (o la del asiento): sus balas no pasan de ahí. None para lo que
		no se apunta directo (granadas, morteros, artillería, herramientas)."""
		ranuras, actual = self._ranuras_actuales()
		if not ranuras or not (0 <= actual < len(ranuras)):
			return None
		if self.mi_vehiculo() is not None and self.asiento_datos().get("indirecto"):
			return None
		d = datos.arma(ranuras[actual][0])
		if d.get("modo") in ("lanzar", "mortero", "colocar", "herramienta", "observar", "carga") or not d.get("alcance"):
			return None
		return float(d["alcance"])

	def _elegir_blanco(self, delta: int) -> None:
		if int(self.cfg.obtener("juego.asistencia_punteria", 2)) < 2:
			self.decir(tr("La ayuda para elegir blanco está desactivada en las opciones."))
			return
		cands = self._candidatos()
		if not cands:
			self.blanco = None
			self.decir(tr("No hay enemigos a la vista delante de ti."))
			return
		if self.cfg.obtener("juego.tab_solo_a_tiro", False):
			# 1.4.8 (foro): el tabulador solo da los enemigos a los que llega tu arma de ahora.
			arma = self._alcance_arma_actual()
			if arma is not None:
				a_tiro = [c for c in cands if c[5] <= arma]
				if not a_tiro:
					self.blanco = None
					self.decir(tr("Hay {n} enemigos a la vista, pero ninguno a tiro: tu arma llega a {a}.").format(
						n=len(cands), a=geo.metros(arma)))
					return
				cands = a_tiro
		ids = [c[1]["id"] for c in cands]
		i = (ids.index(self.blanco) + delta) % len(ids) if self.blanco in ids else 0
		self.blanco = ids[i]
		self._blanco_visto = True
		c = cands[i]
		s = c[1]
		if s.get("objetivo"):
			que = s["nombre"]
		elif s.get("vehiculo") is not None:
			veh = next((v for v in self.estado.get("vehiculos", []) if v["id"] == s["vehiculo"]), None)
			que = datos.vehiculos().get(veh["tipo"], {}).get("nombre", tr("vehículo")) if veh else tr("vehículo")
		else:
			que = tr("enemigo") + " " + datos.clases().get(s.get("clase"), {}).get("nombre", "").lower()
		pos = tr(", {i} de {n}").format(i=i + 1, n=len(cands)) if self.cfg.obtener("general.posicion_menus", True) else ""
		tiro = ""
		alcance = self._alcance_granada() if self.contexto() == "pie" else None
		if alcance is not None and self._granada_mia()[1] > 0 and math.dist(self.oyente()[:2], c[2][:2]) <= alcance + 1.0:
			tiro = ", " + tr("a tiro de granada")
		elif self.cfg.obtener("avisos.a_tiro", True):
			arma = self._alcance_arma_actual()
			if arma is not None:
				self._a_tiro = c[5] <= arma
				tiro = ", " + (tr("a tiro") if self._a_tiro else tr("fuera de alcance: tu arma llega a {a}").format(a=geo.metros(arma)))
		self.decir(f"{que}, {ayudas.relativa(self.oyente(), self._mira()[0], c[2])}{tiro}{pos}")

	# ------------------------------------------------------------------ granadas (1.4.7)
	def _granada_mia(self):
		"""(id del arma, cuántas quedan) de la granada que llevas, o None."""
		for r in (self.yo or {}).get("ranuras", []):
			if datos.generico(r[0]) == "granada" and datos.arma(r[0]).get("modo") == "lanzar":
				return r[0], int(r[1]) + int(r[2])
		return None

	def _alcance_granada(self) -> float | None:
		g = self._granada_mia()
		if g is None:
			return None
		from ..simulacion.armas_sim import alcance_granada
		return alcance_granada(datos.arma(g[0]), (self.yo or {}).get("postura", "pie"))

	def _lanzar_granada(self) -> None:
		"""Con un blanco elegido (Tabulador o cruceta), la granada va hacia él si está a tiro; si está más lejos, se dice y no
		se gasta. Sin blanco, cae delante: más cerca cuanto más bajas la mira. Al caer se dice dónde (a qué distancia del
		blanco o de ti), porque una granada lejana no se oye caer (foro, 1.4.7)."""
		self._granada_blanco = None
		alcance = self._alcance_granada()
		if alcance is None or self.contexto() != "pie" or self.blanco is None:
			self.acciones.append("granada")
			return
		c = next((x for x in self._candidatos() if x[1]["id"] == self.blanco), None)
		if c is None:
			self.app.voz.aviso(tr("Tu blanco ya no está a la vista: la granada cae delante de ti."), 3, 4)
			self.blanco = None
			self.acciones.append("granada")
			return
		pos = c[2]
		dist = math.dist(self.oyente()[:2], pos[:2])
		if dist > alcance + 1.0:
			self.decir(tr("Fuera de tiro de granada: el blanco está a {d} y {p} llegas a unos {a}. Acércate, o lánzala sin blanco elegido.").format(
				d=geo.metros(dist), p=self._texto_postura(), a=geo.metros(alcance)))
			return
		suelo = self.mapa.altura(pos[0], pos[1])
		self.acciones.append(f"granada:{pos[0]:.1f}:{pos[1]:.1f}:{suelo:.1f}")
		self._granada_blanco = (pos[0], pos[1], suelo)

	def _texto_postura(self) -> str:
		return {"agachado": tr("agachado"), "tumbado": tr("tumbado")}.get((self.yo or {}).get("postura"), tr("de pie"))

	def _granada_caida(self, e: dict) -> None:
		"""Dónde ha caído tu granada."""
		pos = e.get("pos")
		if e.get("quien") != self.jid or not pos:
			return
		b = getattr(self, "_granada_blanco", None)
		if b is not None:
			d = math.dist(pos[:2], b[:2])
			if self.tutorial is not None and d <= 5.0:
				self.tutorial.cuenta["granada_buena"] = self.tutorial.cuenta.get("granada_buena", 0) + 1
				if (self.yo or {}).get("postura") == "tumbado":
					self.tutorial.cuenta["granada_tumbado"] = self.tutorial.cuenta.get("granada_tumbado", 0) + 1
			txt = tr("Cae junto al blanco.") if d < 2.0 else tr("Cae a {d} del blanco.").format(d=geo.metros(d))
		else:
			txt = tr("Cae a {d} de ti.").format(d=geo.metros(math.dist(pos[:2], self.oyente()[:2])))
		self.app.voz.aviso(txt, 2, 4)

	def _girar_atacante(self) -> None:
		yo = self.yo
		r = yo.get("dir_daño")
		if r is None or self.estado.get("t", 0) - yo.get("ultimo_daño", -99) > 30:
			self.decir(tr("No te han disparado hace poco."))
			return
		delta = geo.dif_angulo(self.rumbo_oyente(), r)
		e = Entrada(acciones=[])
		e.giro_delta = delta
		if self.contexto() == "pie":
			self.rumbo_local = geo.norm_rumbo(self.rumbo_local + delta)
		self.f.enviar(e)
		hace = int(self.estado.get("t", 0) - yo.get("ultimo_daño", 0))
		self.decir(tr("Te giras hacia el {c}: de ahí vino el ataque hace {s} segundos.").format(c=geo.punto_cardinal(r), s=hace))

	def _anotar_sonido(self, e: dict) -> None:
		"""Guarda los sonidos importantes para poder repasarlos con Mayúsculas+H."""
		t = e["tipo"]
		yo = self.yo
		pos = e.get("pos")
		if not pos or not yo.get("pos"):
			return
		d = math.dist(pos[:2], yo["pos"][:2])
		que = None
		if t == "disparo" and e.get("quien") != self.jid and d < 400:
			eq = self._equipo_de(e.get("quien"))
			que = tr("disparos enemigos") if eq and eq != yo.get("equipo") else tr("disparos aliados") if eq else tr("disparos")
		elif t == "explosion" and d < 1500:
			que = tr("explosión")
		elif t == "granada_cae" and d < 40:
			que = tr("granada")
		elif t == "vehiculo_destruido" and d < 1500:
			que = tr("vehículo destruido")
		elif t == "alarma":
			que = tr("alarma")
		if que is None:
			return
		if not hasattr(self, "_sonidos_recientes"):
			from collections import deque
			self._sonidos_recientes = deque(maxlen=12)
		ultimo = self._sonidos_recientes[-1] if self._sonidos_recientes else None
		if ultimo and ultimo[1] == que and math.dist(ultimo[2][:2], pos[:2]) < 30 and self.t - ultimo[0] < 3:
			return                                   # una ráfaga cuenta como un solo sonido
		self._sonidos_recientes.append((self.t, que, list(pos)))

	def _repasar_sonidos(self) -> None:
		lista = list(getattr(self, "_sonidos_recientes", []))[-6:]
		if not lista:
			self.decir(tr("No ha sonado nada importante hace poco."))
			return
		frases = []
		for i, (t, que, pos) in enumerate(reversed(lista)):
			frases.append(tr("{q} {d}, hace {s} segundos").format(q=que, d=ayudas.relativa(self.oyente(), self.rumbo_oyente(), pos, False), s=int(self.t - t)))
			self._ping_diferido(0.5 * i, "radar_enemigo" if "enemig" in que or que in (tr("granada"), tr("alarma")) else "radar_vehiculo", tuple(pos))
		self.decir(". ".join(frases) + ".")

	def _avisos_de_compañeros(self) -> None:
		"""Un compañero de pelotón que ve a un enemigo nuevo lo avisa en voz alta, desde su sitio."""
		yo = self.yo
		mi = yo.get("equipo")
		vistos = getattr(self, "_enemigos_vistos", set())
		nuevos = [s for s in self.estado.get("soldados", []) if s["equipo"] != mi and s.get("detectado") and s["id"] not in vistos]
		self._enemigos_vistos = {s["id"] for s in self.estado.get("soldados", []) if s["equipo"] != mi and s.get("detectado")}
		av = self._avisos_peloton()
		intervalo = float(av.get("intervalo_min_s", 8.0))
		if not nuevos or self.t - self.t_avisos.get("contacto", -99) < intervalo:
			return
		compas = [s for s in self.estado.get("soldados", []) if s["equipo"] == mi and s.get("vivo") and s.get("bot") and math.dist(s["pos"][:2], yo["pos"][:2]) < 60]
		if not compas:
			return
		# Realismo: solo grita quien puede tenerlo delante. Que el equipo sepa de un enemigo a 400 metros (lo ha visto
		# otro, lejos) no hace gritar «¡contacto!» al compañero de al lado: así no se delata sin motivo ni lo dice con
		# nada a la vista.
		par = next(((c, n) for n in sorted(nuevos, key=lambda n: math.dist(n["pos"][:2], yo["pos"][:2]))
					for c in compas if math.dist(c["pos"][:2], n["pos"][:2]) <= self.ALCANCE_GRITO_CONTACTO), None)
		if par is None:
			return
		self.t_avisos["contacto"] = self.t
		c, n = par
		self.grito("grito_contacto", c["id"], mi, c["pos"], intervalo)
		if self.cfg.obtener("general.detalle_voz", "normal") != "poco":
			# «direccion» (ia.json, avisos): relativa a donde miras («a tu derecha»), absoluta (punto cardinal) o ninguna.
			forma = str(av.get("direccion", "relativa"))
			if forma == "ninguna":
				texto = tr("{q}: ¡contacto!").format(q=c["nombre"])
			else:
				d = ayudas.absoluta(self.oyente(), n["pos"]) if forma == "absoluta" else ayudas.relativa(self.oyente(), self.rumbo_oyente(), n["pos"], False)
				texto = tr("{q}: ¡contacto {d}!").format(q=c["nombre"], d=d)
			self.app.voz.aviso(texto, 2, 4)

	def _encarar(self) -> None:
		if int(self.cfg.obtener("juego.asistencia_punteria", 2)) < 2:
			self.decir(tr("La ayuda para encarar está desactivada en las opciones."))
			return
		cands = self._candidatos()
		c = next((x for x in cands if x[1]["id"] == self.blanco), None) or (cands[0] if cands else None)
		if c is None:
			if self.contexto() == "pie" and abs(self.yo.get("cabeceo", 0)) >= 2:
				self.acciones.append("__horizontal")   # sin blanco, la mira vuelve a la horizontal
				self.decir(tr("No hay ningún blanco a la vista. Mira horizontal."))
			else:
				self.decir(tr("No hay ningún blanco a la vista."))
			return
		self.blanco = c[1]["id"]
		self._blanco_visto = True
		e = Entrada(acciones=[])
		e.giro_delta = c[3]
		e.cabeceo_delta = c[4]
		if self.contexto() == "pie":
			self.rumbo_local = geo.norm_rumbo(self.rumbo_local + c[3])
		self.f.enviar(e)
		self.audio.sonar("apuntar_fijado", None, "navegacion", 0.6)

	def _ayuda_punteria_activa(self, e: Entrada, dt: float) -> None:
		"""Nivel 3: al disparar con un blanco cerca de la mira, la mira lo sigue sola (con la fuerza de las opciones).
		Disparo automático (niveles 2 y 3): con el blanco fijado, se dispara solo."""
		nivel = int(self.cfg.obtener("juego.asistencia_punteria", 2))
		if nivel >= 2 and self.cfg.obtener("juego.disparo_automatico", False) and self.fijado and self.contexto() == "pie":
			e.disparo = True
		if nivel < 3 or not e.disparo or self.contexto() == "avion":
			return
		cands = self._candidatos()
		c = next((x for x in cands if x[1]["id"] == self.blanco), None) or (cands[0] if cands else None)
		if c is None or abs(c[3]) > 12:
			return
		lim = 180 * float(self.cfg.obtener("juego.punteria_fuerza", 0.5)) * dt
		e.giro_delta += geo.limitar(c[3], -lim, lim)
		e.cabeceo_delta += geo.limitar(c[4], -lim, lim)
		if self.contexto() == "pie":
			self.rumbo_local = geo.norm_rumbo(self.rumbo_local + geo.limitar(c[3], -lim, lim))

	# ------------------------------------------------------------------ vuelo
	def _alternar_asistente(self) -> None:
		v = self.mi_vehiculo()
		if v is None:
			return
		self._aproximando = False
		if self.asistente is None:
			suelo, _ = self.mapa.suelo(v["pos"][0], v["pos"][1], v["pos"][2])
			self.asistente = {"rumbo": round(v["rumbo"] / 5) * 5, "altura": max(80.0, round((v["pos"][2]) / 25) * 25)}
			self.decir(tr("Asistente de vuelo activado: rumbo {r}, altura {a}. Izquierda y derecha cambian el rumbo, arriba y abajo la altura.").format(
				r=int(self.asistente["rumbo"]), a=int(self.asistente["altura"])))
		else:
			self.asistente = None
			self.decir(tr("Asistente de vuelo desactivado: mandos manuales."))

	def _pista_de_baliza(self) -> dict | None:
		b = self.baliza
		if b is None:
			return None
		return next((p for p in self.mapa.pistas if p["nombre"] == b.nombre), None)

	def _aterrizaje_automatico(self, v: dict, e: Entrada, pista: dict) -> None:
		"""Aproximación y aterrizaje automáticos a la pista de la baliza: punto de entrada, alineación, senda de unos
		4 grados, velocidad de aproximación, recogida y frenada. Quien juega puede retomar los mandos con Retroceso."""
		d = datos.vehiculos().get(v["tipo"], {})
		vmax = float(d.get("velocidad_max", 120))
		vmin = float(d.get("velocidad_min", 38))
		cubierta = bool(pista.get("cubierta"))
		r = pista["rumbo"]
		dx, dy, _ = geo.direccion(r)
		ix, iy, iz = pista["inicio"]
		# Sentido de aterrizaje: el de la pista, que toma tierra pasados los aviones aparcados en su cabecera (y en un
		# portaaviones, entrando por popa). 1.4.11 (issue 17): antes, si el punto de entrada de 900 metros quedaba fuera
		# del mapa, se aterrizaba al revés y el avión rodaba contra los aviones aparcados o los cañones de la cubierta.
		# Ahora primero se acerca el punto de entrada, y solo se da la vuelta si ni a 400 metros cabe.
		T = self.mapa.tamano
		entrada = next((e for e in (900, 750, 600, 500, 400) if 60 < ix - dx * e < T - 60 and 60 < iy - dy * e < T - 60), None)
		if entrada is None:
			entrada = 900
			ix, iy = ix + dx * pista["largo"], iy + dy * pista["largo"]
			r = geo.norm_rumbo(r + 180)
			dx, dy = -dx, -dy
		toma = 15.0 if cubierta else min(40.0, pista["largo"] * 0.15)
		tx, ty = ix + dx * toma, iy + dy * toma
		px, py, pz = v["pos"]
		# s: metros antes del punto de toma a lo largo del eje; c: desvío lateral (positivo, a la derecha del eje).
		rx, ry = px - tx, py - ty
		s = -(rx * dx + ry * dy)
		c = rx * dy - ry * dx
		if v.get("en_suelo"):
			e.adelante = -1.0
			e.cabeceo = e.giro = 0.0
			e.lateral = geo.limitar(geo.dif_angulo(v["rumbo"], r) / 20.0, -1, 1)
			if abs(v["vel"]) < 1.0:
				self.baliza = None
				self._aproximando = False
				self.asistente = None
				self.app.voz.decir(tr("Avión detenido. Asistente de vuelo desactivado."), True, 3)
			return
		if not getattr(self, "_aproximando", False):
			self._aproximando = True
			self._alejarse = self._encarado = False
			self._frustrada = -1.0
			self.app.voz.decir(tr("Aproximación automática a {p}. Retroceso para retomar los mandos.").format(p=pista["nombre"]), True, 3)
		resto = -(pista["largo"] - toma - 30)                # se puede tomar tierra hasta 60 m antes del final de la pista
		en_final = resto < s < 1300 and abs(c) < 150 and abs(geo.dif_angulo(v["rumbo"], r)) < 50 and (s > 350 or abs(c) < 60)
		if en_final:
			# 1.4.11 (issue 17): se corrige el desvío que habrá dentro de unos segundos, no solo el de ahora. Sin eso el
			# avión cruzaba el eje de lado a lado y llegaba a la pista con 20 o 30 metros de desvío: tocaba fuera de lo
			# allanado y se estrellaba.
			c_pronto = c + abs(v["vel"]) * math.sin(math.radians(geo.dif_angulo(r, v["rumbo"]))) * 4.0
			if s > 300:
				quiero_r = geo.norm_rumbo(r - geo.limitar(c_pronto * 0.35, -30, 30))
			else:
				quiero_r = geo.norm_rumbo(r - geo.limitar(c_pronto * 0.6, -20, 20))
			quiero_z = iz + max(0.0, s) * 0.07 - 1.5
			vel_obj = vmin * (1.15 if cubierta else 1.3)
		else:
			fx, fy = tx - dx * entrada, ty - dy * entrada
			quiero_r = geo.rumbo_hacia(px, py, fx, fy)
			vel_obj = vmin * 1.4
			# 1.4.11 (issue 17, «el piloto automático nunca aterriza»): por encima de lo que haya debajo y delante (en Iwo
			# Jima se metía en el monte Suribachi volando a la altura de la pista más 65 metros).
			va = geo.direccion(v["rumbo"])
			delante = max(self.mapa.suelo(px + va[0] * d_, py + va[1] * d_, 9999)[0] for d_ in (0, 150, 300, 500))
			quiero_z = max(iz + 65, delante + 55)
			distancia = math.hypot(fx - px, fy - py)
			radio_giro = max(30.0, abs(v["vel"])) ** 2 / (9.8 * math.tan(math.radians(35)))
			# Si el punto queda dentro del círculo de giro, nunca se llega: se da vueltas a su alrededor. Entonces se sigue
			# recto hasta tener sitio (tres radios de giro) y se vuelve encarado, sin volver a alejarse hasta llegar.
			if distancia < 200:
				self._alejarse = False
				quiero_r = geo.norm_rumbo(r - geo.limitar(c * 0.8, -40, 40))
			else:
				if not getattr(self, "_alejarse", False) and distancia < radio_giro * 2.0 and abs(geo.dif_angulo(v["rumbo"], quiero_r)) > 90 \
						and not getattr(self, "_encarado", False):
					self._alejarse = True
				if getattr(self, "_alejarse", False):
					if distancia > radio_giro * 3.0 or not (80 < px < self.mapa.tamano - 80 and 80 < py < self.mapa.tamano - 80):
						self._alejarse, self._encarado = False, True
					else:
						quiero_r = v["rumbo"]
		rel = geo.dif_angulo(v["rumbo"], quiero_r)
		self._dbg_aterrizaje = ("final" if en_final else "entrada", round(s), round(c), round(quiero_r), round(quiero_z), round(r))
		alabeo_q = geo.limitar(rel * 1.2, -35, 35) if pz - iz > 15 else geo.limitar(rel * 0.6, -8, 8)
		e.giro = geo.limitar((alabeo_q - v.get("alabeo", 0)) / 15.0, -1, 1)
		agl = pz - self.mapa.suelo(px, py, pz + 1)[0]
		# 1.4.11 (issue 17): solo se toma tierra sobre la pista (pasado su principio y con menos de 12 metros de desvío;
		# lo allanado mide unos 44 de ancho). Antes la recogida empezaba 250 metros antes y con hasta 35 de desvío, y el
		# avión tocaba en el campo o en el borde y se estrellaba. Si en los últimos metros no va bien, motor y arriba.
		alineado = abs(c) < 12 and resto < s < toma + 45 and abs(geo.dif_angulo(v["rumbo"], r)) < 15
		# 1.4.11: muy desviado de lado y ya bajo, también se aborta antes (un F-4 en Khe Sanh llegaba a 3 metros del suelo con
		# 28 de desvío y aún a 45 del umbral, y se estrellaba fuera de la pista).
		muy_desviado = en_final and abs(c) > 18 and agl < 25 and s < toma + 150
		if en_final and (muy_desviado or (agl < 6 and not alineado and s < toma + 20)) and self.t >= getattr(self, "_frustrada", -1.0):
			self._frustrada = self.t + 12.0
			self.app.voz.decir(tr("Aproximación frustrada: motor y arriba, lo intento otra vez."), True, 3)
		if self.t < getattr(self, "_frustrada", -1.0):
			e.giro = geo.limitar((0.0 - v.get("alabeo", 0)) / 15.0, -1, 1)
			e.cabeceo = geo.limitar((10.0 - v.get("cabeceo", 0)) / 8.0, -1, 1)
			e.adelante, e.lateral = 1.0, 0.0
			return
		if en_final and s > toma + 45:
			# Antes de la pista, sin tocar el campo: 6 metros por encima de lo más alto de los próximos 150 metros.
			va = geo.direccion(v["rumbo"])
			campo = max(self.mapa.suelo(px + va[0] * d_, py + va[1] * d_, pz + 1)[0] for d_ in (0, 50, 100, 150))
			quiero_z = max(quiero_z, campo + 6.0)
		recogida = agl < 8 and alineado
		if recogida:
			quiero_cab = -3.5                           # últimos metros: descenso firme hasta tocar (unos 3 m/s)
			vel_obj = min(vel_obj, vmin * 1.2)
		else:
			quiero_cab = geo.limitar((quiero_z - pz) * 0.25 - 3.0, -12, 10)
			if pz < quiero_z:                           # por debajo de lo que toca: se deja de bajar ya, no a medias
				quiero_cab = max(quiero_cab, geo.limitar((quiero_z - pz) * 0.8, -12, 10))
			if agl < 25 and not en_final:
				quiero_cab = max(quiero_cab, 8.0)
		e.cabeceo = geo.limitar((quiero_cab - v.get("cabeceo", 0)) / 8.0, -1, 1)
		e.adelante = geo.limitar((vel_obj - abs(v["vel"])) / 6.0, -1, 1)
		if recogida and agl < 6:
			e.adelante = -1.0                           # motor al ralentí antes de tocar: frena en cuanto toca tierra
		e.lateral = 0.0

	def _mando_asistente(self, dt: float) -> tuple:
		"""Con el asistente de vuelo, el mando hace lo de las flechas: cada empujón de la palanca de alabeo a un lado cambia el
		rumbo deseado 15 grados, y hacia delante o atrás la altura 25 metros; la otra palanca sigue siendo acelerador y timón."""
		mando = getattr(self.app, "mando", None)
		if mando is None or not mando.activo:
			return 0.0, 0.0, 0.0, 0.0
		from .mando import entrada_analogica
		d = entrada_analogica(mando, "avion", False, bool(self.cfg.obtener("mando.invertir_avion", False)), 0.0, dt)
		if not d:
			return 0.0, 0.0, 0.0, 0.0
		def escalon(v):
			return (1.0 if v > 0 else -1.0) if abs(v) > 0.6 else 0.0
		return escalon(d.get("giro", 0.0)), escalon(d.get("cabeceo", 0.0)), d.get("adelante", 0.0), d.get("lateral", 0.0)

	def _asistente_vuelo(self, e: Entrada, gir, cab, fwd, lat, dt) -> None:
		v = self.mi_vehiculo()
		a = self.asistente
		if v is None:
			return
		pista = self._pista_de_baliza()
		if pista is not None and (not v.get("en_suelo") or getattr(self, "_aproximando", False)):
			self._aterrizaje_automatico(v, e, pista)
			return
		for clave, cambio, paso, txt in (("rumbo", gir, 15, "Rumbo {v}."), ("altura", cab, 25, "Altura {v}.")):
			anterior = getattr(self, f"_asis_{clave}", 0)
			if cambio != 0 and anterior == 0:
				a[clave] = (a[clave] + cambio * paso) % 360 if clave == "rumbo" else max(40.0, min(850.0, a[clave] + cambio * paso))
				self.app.voz.decir(tr(txt).format(v=int(a[clave])), True, 3)
			setattr(self, f"_asis_{clave}", cambio)
		e.adelante = fwd
		e.lateral = lat
		if v.get("en_suelo"):
			e.cabeceo = 0.8 if abs(v["vel"]) > float(datos.vehiculos().get(v["tipo"], {}).get("despegue", 42)) + 2 else 0.0
			return
		rel = geo.dif_angulo(v["rumbo"], a["rumbo"])
		alabeo_q = geo.limitar(rel * 1.3, -45, 45)
		e.giro = geo.limitar((alabeo_q - v.get("alabeo", 0)) / 20.0, -1, 1)
		quiero_cab = geo.limitar((a["altura"] - v["pos"][2]) * 0.12, -12, 18)
		suelo, _ = self.mapa.suelo(v["pos"][0], v["pos"][1], v["pos"][2])
		if v["pos"][2] - suelo < 40:
			quiero_cab = max(quiero_cab, 15.0)
		e.cabeceo = geo.limitar((quiero_cab - v.get("cabeceo", 0)) / 10.0, -1, 1)

	def _ayudas_vuelo(self, dt: float) -> None:
		v = self.mi_vehiculo()
		if v is None:
			return
		d = datos.vehiculos().get(v["tipo"], {})
		suelo, _ = self.mapa.suelo(v["pos"][0], v["pos"][1], v["pos"][2] + 1)
		agl = v["pos"][2] - suelo
		vz = v.get("vz", 0.0)
		if not v.get("en_suelo"):
			# Variómetro y horizonte: tonos continuos y suaves.
			if not self.audio.motor.sonando(self.tonos_vuelo.get("vario")):
				self.tonos_vuelo["vario"] = self.audio.motor.reproducir("vario_tono", None, "navegacion", 0.18, 1.0, bucle=True)
			self.audio.motor.ajustar(self.tonos_vuelo["vario"], 0.16, geo.limitar(1.0 + vz / 25.0, 0.5, 2.0))
			al = math.radians(v.get("alabeo", 0))
			pos_h = (math.sin(al) * 2.0, 1.0, 0.0)
			if not self.audio.motor.sonando(self.tonos_vuelo.get("horizonte")):
				self.tonos_vuelo["horizonte"] = self.audio.motor.reproducir("horizonte_tono", pos_h, "navegacion", 0.12, 1.0, bucle=True, relativo=True)
			self.audio.motor.mover(self.tonos_vuelo["horizonte"], pos_h)
			self.audio.motor.ajustar(self.tonos_vuelo["horizonte"], 0.12, geo.limitar(1.0 + v.get("cabeceo", 0) / 60.0, 0.5, 2.0))
			heli = d.get("locomocion") == "helicoptero"
			# Aviso de suelo. El helicóptero baja despacio a propósito para posarse: solo se le avisa si baja tan deprisa
			# que se estrellaría (a más de 5,5 metros por segundo se rompe al tocar).
			if (agl < 60 and vz < -3) if not heli else (agl < 25 and vz < -4.5):
				if self.t - self.t_avisos.get("suelo_beep", -9) > 0.4:
					self.t_avisos["suelo_beep"] = self.t
					self.audio.sonar("aviso_suelo", None, "navegacion", 0.9)
				self.decir_aviso("suelo", tr("¡Suelo! ¡Sube!") if not heli else tr("¡Bajas muy deprisa! Sube un poco."), 3.0, 4, True)
			if heli:
				self._ayuda_posarse(v, agl)
			elif abs(v["vel"]) < float(d.get("velocidad_min", 38)) and self.t - self.t_avisos.get("perdida_beep", -9) > 1.0:
				self.t_avisos["perdida_beep"] = self.t
				self.audio.sonar("perdida_alarma", None, "navegacion", 0.8)
			# Altura cada 100 metros.
			if self.cfg.obtener("juego.anuncios_automaticos", True):
				banda = int(agl // 100)
				if self.t_altura is None:
					self.t_altura = banda
				elif banda != self.t_altura:
					self.t_altura = banda
					self.app.voz.aviso(tr("Altura {a}.").format(a=banda * 100), 1, 2)
			self._guia_pista(v, agl)
		else:
			self._parar_tonos_vuelo()
			kmh = int(abs(v["vel"]) * 3.6)
			banda = kmh // 30
			if banda != self.vel_dicha and kmh > 20 and self.cfg.obtener("juego.anuncios_automaticos", True):
				self.vel_dicha = banda
				despegue = int(float(d.get("despegue", 42)) * 3.6)
				txt = tr("{k} kilómetros por hora.").format(k=kmh)
				if kmh >= despegue:
					txt += " " + tr("Velocidad de despegue: sube el morro.")
				self.app.voz.aviso(txt, 1, 2)

	def _ayuda_posarse(self, v: dict, agl: float) -> None:
		"""Helicóptero cerca del suelo (foro, 1.4.7: «¿cómo sé dónde puedo posarme?»): por debajo de 30 metros dice la
		altura cada 5 metros, y al bajar de 12 dice si ahí se puede posar."""
		if not self.cfg.obtener("juego.anuncios_automaticos", True):
			return
		banda = int(agl // 5) if agl < 30 else None
		if banda != self.__dict__.get("_banda_heli"):
			bajando = banda is not None and (self.__dict__.get("_banda_heli") is None or banda < self._banda_heli)
			self._banda_heli = banda
			if bajando:
				txt = tr("{a} metros.").format(a=max(1, banda * 5))
				if banda * 5 < 12:
					txt += " " + self._texto_posarse(v)
				self.app.voz.aviso(txt, 1, 2)

	def _texto_posarse(self, v: dict) -> str:
		"""Si el helicóptero se puede posar justo debajo: las mismas reglas que la simulación (agua, pendiente, velocidad)."""
		x, y, z = v["pos"]
		_, sup = self.mapa.suelo(x, y, z + 1)
		if sup == 6 and self.mapa.plataforma_en(x, y, z + 1) is None:
			return tr("Debajo hay agua: aquí no te puedes posar.")
		techo = self.mapa.edificio_en(x, y) is not None and self.mapa.plataforma_en(x, y, z + 1) is None
		pend = self.mapa.pendiente(x, y)
		if not techo and pend >= 14:
			return tr("Demasiada pendiente, {g} grados: busca un sitio más llano.").format(g=int(pend))
		nombres = {0: tr("hierba"), 1: tr("tierra"), 2: tr("arena"), 3: tr("roca"), 4: tr("camino"), 5: tr("calle empedrada"),
				   7: tr("madera"), 8: tr("cubierta metálica"), 9: tr("hormigón"), 10: tr("nieve"), 11: tr("barro"), 12: tr("escombros"),
				   13: tr("arena volcánica")}
		sitio = tr("un tejado") if techo else nombres.get(sup, tr("suelo"))
		if abs(v.get("vel", 0)) >= 12:
			return tr("Debajo, {s}: se puede posar, pero vas muy deprisa. Frena antes de tocar.").format(s=sitio)
		return tr("Debajo, {s}: puedes posarte. Baja despacio.").format(s=sitio)

	def _guia_pista(self, v: dict, agl: float) -> None:
		b = self.baliza
		if b is None or not b.nombre.lower().startswith(tr("pista").lower()) or self.t - self.t_avisos.get("guia", -9) < 4:
			return
		self.t_avisos["guia"] = self.t
		p = v["pos"]
		dist = math.dist(p[:2], b.destino[:2])
		rel = geo.dif_angulo(v["rumbo"], geo.rumbo_hacia(p[0], p[1], b.destino[0], b.destino[1]))
		dirtxt = tr("de frente") if abs(rel) < 5 else tr("gira {g} grados a la {l}").format(g=int(abs(rel)), l=tr("derecha") if rel > 0 else tr("izquierda"))
		consejo = ""
		altura_ideal = max(15.0, dist * 0.08)
		if agl > altura_ideal + 40:
			consejo = tr("desciende")
		elif agl < altura_ideal - 20:
			consejo = tr("estás bajo")
		kmh = int(abs(v["vel"]) * 3.6)
		self.app.voz.aviso(tr("Pista a {d}, {r}, altura {a}, {k} kilómetros por hora. {c}").format(d=geo.metros(dist), r=dirtxt, a=int(agl), k=kmh, c=consejo), 2, 3)

	def _parar_tonos_vuelo(self) -> None:
		for h in self.tonos_vuelo.values():
			self.audio.motor.parar(h)
		self.tonos_vuelo = {}

	def _sensores_vehiculo(self, dt: float) -> None:
		v = self.mi_vehiculo()
		if v is None or self.yo.get("asiento") != 0:
			return
		d = datos.vehiculos().get(v["tipo"], {})
		cat = d.get("categoria")
		if self.t - self.t_sensor < 0.15:
			return
		if cat == "tierra" and abs(v["vel"]) > 0.3:
			sentido = 0 if v["vel"] >= 0 else 180
			dx, dy, _ = geo.direccion(v["rumbo"] + sentido)
			r = float(d.get("radio", 2))
			o = (v["pos"][0] + dx * r, v["pos"][1] + dy * r, v["pos"][2] + 1.0)
			g = self.mapa.rayo(o, (o[0] + dx * 14, o[1] + dy * 14, o[2]), paso=1.0)
			dist = g[0] * 14 if g is not None and g[1] in ("edificio", "obstaculo") else None
			# 1.4.10 (foro): también los vehículos atravesados en el camino, con su nombre la primera vez.
			otro = ayudas.vehiculo_delante(self.estado.get("vehiculos", []), v["id"], v["pos"], v["rumbo"] + sentido, 14.0, 25.0, r)
			if otro is not None and (dist is None or otro[0] < dist):
				dist = otro[0]
				if self.__dict__.get("_atravesado") != otro[1]["id"]:
					self._atravesado = otro[1]["id"]
					nombre = datos.vehiculos().get(otro[1]["tipo"], {}).get("nombre", otro[1]["tipo"])
					self.app.voz.aviso(tr("{n} atravesado delante, a {d}.").format(n=nombre, d=geo.metros(otro[0])), 2, 3)
			elif otro is None:
				self._atravesado = None
			if dist is not None and self.t - self.t_sensor > 0.15 + dist / 14 * 0.6:
				self.t_sensor = self.t
				self.audio.sonar("sensor_proximidad", None, "navegacion", 0.6, 1.0 + (14 - dist) / 14)
		elif cat == "agua":
			dx, dy, _ = geo.direccion(v["rumbo"])
			r = float(d.get("radio", 4))
			prof = self.mapa.profundidad(v["pos"][0] + dx * r * 2, v["pos"][1] + dy * r * 2)
			calado = float(d.get("calado", 1))
			if prof < calado + 1.5 and abs(v["vel"]) > 0.3 and self.t - self.t_sensor > 0.3 + prof:
				self.t_sensor = self.t
				self.audio.sonar("sonda", None, "navegacion", 0.6, 1.0 + max(0.0, calado + 1.5 - prof) / 3)

	def _musica_dinamica(self) -> None:
		ctx = self.contexto()
		if ctx == "avion":
			circ = "aire"
		elif ctx == "vehiculo" and self._loc() in ("agua", "agua_profunda"):
			circ = "mar"
		else:
			combate = self.t - self.audio.t_combate
			enemigos = sum(1 for s in self.estado.get("soldados", []) if s.get("detectado") and math.dist(s["pos"][:2], self.yo["pos"][:2]) < 120)
			if combate < 6 and enemigos >= 2:
				circ = "combate_intenso"
			elif combate < 15 or enemigos:
				circ = "combate_tension"
			else:
				circ = "combate_calma"
		if self.estado.get("modo") == "entrenamiento" and circ == "combate_calma":
			circ = "entrenamiento"
		if self.estado.get("sigilo") and not self.estado.get("alarma") and circ in ("combate_calma", "combate_tension"):
			circ = "sigilo"                       # infiltración sin descubrir: música contenida
		self.app.musica.poner(circ)
