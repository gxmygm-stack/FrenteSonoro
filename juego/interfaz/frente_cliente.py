"""El lado del jugador del mando, la logística, la destrucción, el clima y los eventos de la ronda (1.4.0).

``PantallaJuego`` crea un ``ClienteFrente`` y le pasa las acciones nuevas (``accion``) y todos los eventos (``evento``).
Aquí se convierten los eventos de ``juego/simulacion/frente.py`` y sus sistemas en voz y sonido 3D, y las teclas en
acciones de la simulación. Funciona igual sin conexión y en red: solo usa eventos y acciones; lo único que hace de más sin
conexión es pasar las opciones del jugador a la simulación local.
"""
from __future__ import annotations

import math

from ..mundo.mapa import Obstaculo
from ..nucleo import registro
from ..nucleo.i18n import tr
from . import ayudas

log = registro.log("frente")

CLIMAS = {"despejado": "despejado", "niebla": "niebla", "lluvia": "lluvia", "tormenta": "tormenta", "viento": "viento", "nieve": "nieve"}
ACCIONES = {"punto_reunion": "reunion", "construir": "construir", "bengala": "bengala", "detector_minas": "detector"}


def nombre_clima(c: str) -> str:
	if c and c not in CLIMAS:                 # 1.4.0: un estado del tiempo de un mod (ventisca, monzón...)
		from ..simulacion import clima
		return tr(clima.estado(c).get("nombre") or c)
	return tr(CLIMAS.get(c, c or "despejado"))


def habilidad(hid: str, nacion: str = "") -> dict:
	"""Los datos de una habilidad del comandante para el ejército del jugador (los mods las cambian por época)."""
	from ..simulacion.comandante import habilidades_de
	from ..simulacion.frente import ajustes
	return habilidades_de(nacion).get(hid) or ajustes("comandante").get("habilidades", {}).get(hid, {})


def nombre_habilidad(hid: str, nacion: str = "") -> str:
	return tr(habilidad(hid, nacion).get("nombre", hid))


def opciones_sim(cfg) -> dict:
	return {"comandante": True, "comandante_bots": bool(cfg.obtener("frente.comandante_bots", True)),
			"logistica": bool(cfg.obtener("frente.logistica", True)), "destruccion": bool(cfg.obtener("frente.destruccion", True)),
			"clima_dinamico": cfg.obtener("frente.clima_dinamico", "mapa"), "campeon": bool(cfg.obtener("frente.campeon", True)),
			"secretos": bool(cfg.obtener("frente.secretos", True))}


class ClienteFrente:
	def __init__(self, juego):
		self.j = juego
		self.app = juego.app
		self.cfg = juego.cfg
		self.foto = None                     # la última foto de reconocimiento de mi equipo
		self.t_foto_juego = 0.0              # cuándo llegó, en el reloj de la partida del cliente
		self.abrir_menu = False
		self.detector = False
		self._t_mina = -9.0
		self._ultimo_progreso = -1
		self.cajas: list[dict] = []          # 1.4.9: cajas de suministros de mi bando que aún reponen (para oírlas y la baliza)
		sim = getattr(juego.f, "sim", None)
		if sim is not None and getattr(sim, "frente", None) is not None:
			try:
				sim.frente.configurar(opciones_sim(self.cfg))
			except Exception:
				log.exception("No se pudieron pasar las opciones a la simulación")
		self._asumir = bool(self.cfg.obtener("frente.comandante_jugador", True)) and not getattr(juego.f, "en_red", False)

	# ------------------------------------------------------------------ utilidades
	@property
	def voz(self):
		return self.app.voz

	def _mio(self, e) -> bool:
		return e.get("quien") == self.j.jid

	def _baliza_a(self, nombre: str, pos) -> None:
		"""Pone la baliza de ruta en ese punto (si no apunta ya allí)."""
		j = self.j
		pos = list(pos[:2]) + [j.mapa.altura(pos[0], pos[1])]
		actual = getattr(j, "baliza", None)
		if actual is not None and math.dist(actual.destino[:2], pos[:2]) < 2:
			return
		j.baliza = ayudas.Baliza(j.nav, nombre, pos, j._loc())

	def _rel(self, pos) -> str:
		if not pos:
			return ""
		return ayudas.relativa(self.j.oyente(), self.j.rumbo_oyente(), pos, con_altura=False)

	def _dist(self, pos) -> float:
		if not pos:
			return 0.0
		o = self.j.oyente()
		return math.hypot(pos[0] - o[0], pos[1] - o[1])

	def _sonar(self, clave, pos=None, vol=1.0, ref=8.0, maximo=1500.0, cat="efectos", tono=1.0):
		try:
			return self.j.audio.sonar(clave, pos, cat, vol, tono, ref=ref, maximo=maximo)
		except Exception:
			log.exception("No se pudo sonar %s", clave)
			return None

	def mi_equipo(self) -> str:
		return (self.j.yo or {}).get("equipo", "A")

	def nacion(self) -> str:
		"""El ejército de mi bando en este mapa (para los nombres de las habilidades del comandante de los mods)."""
		try:
			return str((self.j.mapa.equipos.get(self.mi_equipo()) or {}).get("nacion", "") or "")
		except Exception:
			return ""

	# ------------------------------------------------------------------ cada fotograma
	def actualizar(self, dt: float) -> None:
		if self._asumir and self.j.yo:
			self._asumir = False
			self._asumir_solo = True              # lo pide el juego, no la persona: si no hay comandante en este modo, en silencio
			self.j.acciones.append("cmd_asumir")
		self._sonar_cajas()

	PERIODO_CAJA = 3.0                       # cada cuántos segundos suena una caja de suministros
	CAJA_SUENA_SOLA = 90.0                   # los primeros segundos en tierra suena siempre; luego, si la baliza va a ella

	def _sonar_cajas(self) -> None:
		"""1.4.9 (foro): la caja de suministros suena para encontrarla de oído: siempre en su primer minuto y medio en
		tierra y, después, mientras la baliza te lleva a ella (dura toda la partida y no debe sonar sin parar)."""
		t = self.j.t
		self.cajas = [c for c in self.cajas if c["hasta"] > t]
		for c in self.cajas:
			if t < c["proximo"]:
				continue
			if t - c["t0"] < self.CAJA_SUENA_SOLA or (c.get("baliza") is not None and getattr(self.j, "baliza", None) is c["baliza"]):
				c["proximo"] = t + self.PERIODO_CAJA
				self._sonar("municion", c["pos"], 0.9, ref=10.0, maximo=250.0)

	def cajas_vigentes(self) -> list[dict]:
		return [c for c in self.cajas if c["hasta"] > self.j.t]

	# ------------------------------------------------------------------ teclas
	def accion(self, aid: str) -> bool:
		if aid == "comandante":
			self.abrir_menu = True
			self.j.acciones.append("cmd_estado")
			return True
		if aid == "foto_reconocimiento":
			self.decir_foto()
			return True
		if aid == "parte":
			self.j.acciones.append("logistica")
			return True
		if aid in ACCIONES:
			self.j.acciones.append(ACCIONES[aid])
			return True
		return False

	def pedir(self, hid: str, pos=None) -> None:
		"""Lo usa el menú del comandante: manda la petición (con el punto, si la habilidad lo necesita)."""
		if pos is None:
			self.j.acciones.append(f"cmd:{hid}")
		else:
			self.j.acciones.append(f"cmd:{hid}:{int(pos[0])}:{int(pos[1])}")

	def decir_foto(self) -> None:
		f = self.foto
		if not f:
			self.voz.decir(tr("No hay ninguna foto de reconocimiento todavía."), True)
			return
		edad = max(0, int(self.j.t - self.t_foto_juego))
		self.voz.decir(self.texto_foto(f, edad), True, 2)

	def texto_foto(self, f: dict, edad: int) -> str:
		cont = f.get("contactos", [])
		if not cont:
			return tr("Foto de hace {s} segundos: no se ve a nadie en la zona, {d}.").format(s=edad, d=self._rel(f.get("pos")))
		inf = [c for c in cont if c.get("tipo") == "infanteria"]
		veh = [c for c in cont if c.get("tipo") != "infanteria"]
		partes = []
		if inf:
			cx = sum(c["pos"][0] for c in inf) / len(inf)
			cy = sum(c["pos"][1] for c in inf) / len(inf)
			partes.append(tr("{n} de infantería {d}").format(n=len(inf), d=self._rel([cx, cy, 0])))
		from ..simulacion import datos
		for c in veh[:4]:
			partes.append(tr("{v} {d}").format(v=datos.vehiculos().get(c["tipo"], {}).get("nombre", c["tipo"]), d=self._rel(c["pos"])))
		return tr("Foto de hace {s} segundos: {c}.").format(s=edad, c="; ".join(partes))

	# ------------------------------------------------------------------ eventos
	def evento(self, e: dict) -> None:
		t = e.get("tipo", "")
		f = getattr(self, "_ev_" + t, None)
		if f is not None:
			try:
				f(e)
			except Exception:
				log.exception("Fallo al tratar el evento %s", t)

	# Comandante
	def _ev_cmd_jefe(self, e):
		self.voz.aviso(tr("Eres el comandante de tu bando. {t} abre la radio del comandante.").format(t=self.app.teclado.texto_teclas("comandante")), 1, 12)

	def _ev_cmd_aviso(self, e):
		m = e.get("motivo")
		if m == "no_disponible" and self.__dict__.pop("_asumir_solo", False):
			return                                # entrenamiento y tutoriales: antes cortaba la voz al aparecer (y el paso del tutorial)
		h = nombre_habilidad(e.get("habilidad", ""), self.nacion())
		txt = {"no_disponible": tr("La radio del comandante no está disponible en este modo."),
			   "ya_hay_jefe": tr("Tu bando ya tiene comandante: {n}.").format(n=e.get("nombre", "")),
			   "no_eres_jefe": tr("Solo el comandante puede pedir apoyo por radio."),
			   "recarga": tr("{h} no está lista: faltan {s} segundos.").format(h=h, s=e.get("falta", 0)),
			   "sin_recursos": tr("{h} cuesta {c} puntos de mando y tienes {r}.").format(h=h, c=e.get("coste", 0), r=e.get("recurso", 0)),
			   "ocupado": tr("Ya hay una petición por radio en curso.")}.get(m, "")
		if txt:
			self.app.sonar("ui_error")
			self.voz.decir(txt, True, 3)

	def _ev_cmd_estado(self, e):
		if not self.abrir_menu:
			return
		self.abrir_menu = False
		from .pantallas_operaciones import MenuComandante
		self.app.poner(MenuComandante(self.app, self.j, e))

	def _ev_cmd_locucion(self, e):
		self._sonar("radio_on", None, 0.8, cat="interfaz")
		self.voz.decir(tr("Pidiendo {h} por radio. Aguanta {s} segundos sin que te alcancen.").format(h=nombre_habilidad(e.get("habilidad", ""), self.nacion()),
																										 s=int(e.get("segundos", 3))), True, 2)

	def _ev_cmd_cortado(self, e):
		self._sonar("radio_corte", None, 1.0, cat="interfaz")
		if self.j.mando("mando_repita"):
			self.voz.aviso(tr("La petición de {h} se ha cortado.").format(h=nombre_habilidad(e.get("habilidad", ""), self.nacion())), 3, 6)
		else:
			self.voz.decir(tr("Repita, cambio. La petición de {h} se ha cortado.").format(h=nombre_habilidad(e.get("habilidad", ""), self.nacion())), True, 3)

	def _ev_cmd_confirmado(self, e):
		self._sonar("radio_off", None, 0.8, cat="interfaz")
		h = nombre_habilidad(e.get("habilidad", ""), self.nacion())
		if e.get("quien") == self.j.jid:
			from ..simulacion.comandante import como
			tipo = como(e.get("habilidad", ""), habilidad(e.get("habilidad", ""), self.nacion()))
			self.j.mando({"humo": "mando_humo", "reconocimiento": "mando_reconocimiento", "suministros": "mando_suministros"}.get(tipo, "mando_recibido"))
			txt = tr("Recibido: {h} en camino, {d}. Llega en {s} segundos.").format(h=h, d=self._rel(e.get("pos")), s=int(e.get("retraso", 0)))
		else:
			txt = tr("El comandante ha pedido {h} {d}.").format(h=h, d=self._rel(e.get("pos")))
		self.voz.aviso(txt, 2, 8)

	def _ev_cmd_listo(self, e):
		from ..simulacion.comandante import como
		if como(e.get("habilidad", ""), habilidad(e.get("habilidad", ""), self.nacion())) == "artilleria":
			self.j.mando("mando_artilleria_lista")
		self.voz.aviso(tr("{h}: lista.").format(h=nombre_habilidad(e.get("habilidad", ""), self.nacion())), 1, 10)

	def _ev_cmd_salida(self, e):
		base = self.j.mapa.bases.get(e.get("equipo"), {}).get("pos")
		pos = [base[0], base[1], 5.0] if base else None
		self._sonar(e.get("sonido") or "artilleria_salida", pos, 1.0, ref=200.0, maximo=6000.0)

	def _ev_cmd_silbido(self, e):
		self._sonar(e.get("sonido") or "obus_silbido", e.get("pos"), 1.0, ref=30.0, maximo=900.0)
		if self._dist(e.get("pos")) < 40 and (self.j.yo or {}).get("vivo"):
			self.j.decir_aviso("cmd_cuerpo", tr("¡Artillería encima! ¡Cuerpo a tierra!"), 4.0, 4, True)

	def _ev_cmd_humo(self, e):
		self._sonar("humo_bote", e.get("pos"), 0.9, ref=10.0, maximo=300.0)
		if e.get("equipo") == self.mi_equipo() or self._dist(e.get("pos")) < 200:
			propio = self._nombre_propio(e)
			if propio:
				self.voz.aviso(tr("{h} {d}: tapa la vista durante {s} segundos.").format(h=propio, d=self._rel(e.get("pos")), s=int(e.get("duracion", 0))), 1, 6)
			else:
				self.voz.aviso(tr("Cortina de humo {d}: tapa la vista durante {s} segundos.").format(d=self._rel(e.get("pos")), s=int(e.get("duracion", 0))), 1, 6)

	def _ev_cmd_avion(self, e):
		self._sonar(e.get("sonido") or "avion_reconocimiento", e.get("pos"), 1.0, ref=150.0, maximo=4000.0)

	def _ev_cmd_foto(self, e):
		self.foto = e.get("foto")
		self.t_foto_juego = self.j.t
		self._sonar("foto_reconocimiento", None, 0.7, cat="interfaz")
		self.voz.aviso(self.texto_foto(self.foto, 0) + " " + tr("{t} la repite.").format(t=self.app.teclado.texto_teclas("foto_reconocimiento")), 2, 10)

	def _ev_cmd_suministros(self, e):
		self._sonar(e.get("sonido") or "suministros_caida", e.get("pos"), 1.0, ref=20.0, maximo=800.0)
		if e.get("equipo") == self.mi_equipo():
			propio = self._nombre_propio(e)
			pos = e.get("pos")
			if pos:
				x, y = float(pos[0]), float(pos[1])
				z = float(pos[2]) if len(pos) > 2 else 0.0
				dur = float(e.get("duracion", 0) or 0)
				self.cajas.append({"pos": (x, y, z), "hasta": self.j.t + dur if dur > 0 else math.inf, "t0": self.j.t, "proximo": self.j.t + 2.0,
								   "nombre": propio or tr("Caja de suministros")})
				from ..simulacion.comandante import MAX_CAJAS
				del self.cajas[:-MAX_CAJAS]
			dur = int(e.get("duracion", 0) or 0)
			if dur > 0:
				texto = (tr("{h} {d}: munición durante {s} segundos.").format(h=propio, d=self._rel(e.get("pos")), s=dur) if propio else
						 tr("Suministros lanzados {d}: munición durante {s} segundos.").format(d=self._rel(e.get("pos")), s=dur))
			else:
				texto = (tr("{h} {d}: la caja se queda en tierra toda la partida.").format(h=propio, d=self._rel(e.get("pos"))) if propio else
						 tr("Suministros lanzados {d}: la caja se queda en tierra toda la partida.").format(d=self._rel(e.get("pos"))))
			pista = tr("Suena al caer; para ir a ella, márcala con la baliza, {t}.").format(t=self.app.teclado.texto_teclas("baliza"))
			self.voz.aviso(texto + " " + pista, 2, 8)

	def _nombre_propio(self, e) -> str:
		"""El nombre de la habilidad de mi bando si un mod la ha cambiado (columna de porteadores, autobús de Shetland...);
		vacío si es la de serie o es del enemigo."""
		if e.get("equipo") != self.mi_equipo() or not e.get("habilidad"):
			return ""
		from ..simulacion.frente import ajustes
		hid = e["habilidad"]
		propio = habilidad(hid, self.nacion()).get("nombre", "")
		serie = ajustes("comandante").get("habilidades", {}).get(hid, {}).get("nombre", "")
		return tr(propio) if propio and propio != serie else ""

	def _ev_cmd_refuerzos(self, e):
		self._sonar(e.get("sonido") or "refuerzos_camiones", None, 0.8, cat="interfaz")
		if e.get("equipo") == self.mi_equipo():
			self.j.mando("mando_refuerzos")
			self.voz.aviso(tr("Llegan refuerzos: {n} tickets más para tu bando.").format(n=e.get("tickets", 0)), 2, 8)
		elif not self.j.mando("mando_refuerzos_enemigo"):
			self.voz.aviso(tr("El enemigo recibe refuerzos."), 1, 8)

	# Puntos de reunión
	def _ev_reunion_colocada(self, e):
		self._sonar("reunion_colocar", None if self._mio(e) else e.get("pos"), 0.9, ref=5.0, maximo=200.0)
		if self._mio(e):
			self.voz.decir(tr("Punto de reunión colocado. Tu escuadra puede reaparecer aquí en oleadas."), True, 2)
		else:
			self.voz.aviso(tr("{n} ha colocado el punto de reunión {d}.").format(n=e.get("nombre", ""), d=self._rel(e.get("pos"))), 1, 8)

	def _ev_reunion_perdida(self, e):
		self._sonar("reunion_perdida", None, 1.0, cat="interfaz")
		if e.get("motivo") == "agotado":
			txt = tr("El punto de reunión se ha agotado.")
		else:
			txt = tr("¡Punto de reunión perdido! Hay enemigos cerca de él: {d}.").format(d=self._rel(e.get("pos")))
			if self.j.mando("mando_reunion_perdida"):
				txt = tr("Hay enemigos cerca de él: {d}.").format(d=self._rel(e.get("pos")))
		self.voz.decir(txt, True, 3)
		if not (self.j.yo or {}).get("vivo"):
			self.j.aparicion_abierta = False

	def _ev_reunion_oleada(self, e):
		self.j.aparicion_abierta = True
		self.voz.decir(tr("Reaparecerás con la oleada en el punto de reunión dentro de {s} segundos.").format(s=e.get("segundos", 0)), True, 2)

	def _ev_logistica_aviso(self, e):
		m = e.get("motivo")
		tk = self.app.teclado
		txt = {"no_disponible": tr("La logística no está disponible en este modo."),
			   "reunion_no_aqui": tr("Aquí no se puede colocar el punto de reunión."),
			   "sin_escuadra": tr("No tienes escuadra: el punto de reunión es del jefe de escuadra."),
			   "reunion_espera": tr("Espera {s} segundos para colocar otro punto de reunión.").format(s=e.get("segundos", 0)),
			   "reunion_enemigos": tr("No se puede: hay enemigos a menos de {m} metros.").format(m=e.get("metros", 50)),
			   "obra_clase": tr("Solo el ingeniero puede construir."),
			   "obra_ninguna": tr("No hay obras pendientes en este mapa."),
			   "obra_lejos": tr("Tu obra es {n}, {d}. La baliza te lleva; al llegar, pulsa {t}.").format(n=e.get("nombre", ""), d=self._rel(e.get("pos")),
																							t=tk.texto_teclas("construir")),
			   "obra_sin_suministro": tr("Falta suministro: la obra cuesta {c} y hay {h}. Trae un camión a un puesto avanzado.").format(
				   c=e.get("coste", 0), h=e.get("disponible", 0)),
			   "sin_bengalas": tr("No te quedan bengalas."),
			   "detector_clase": tr("El detector de minas es del ingeniero.")}.get(m, "")
		if m == "obra_lejos" and e.get("pos"):
			self._baliza_a(e.get("nombre", ""), e["pos"])          # 1.4.11: la baliza lleva a la obra
		if txt:
			self.voz.decir(txt, True, 2)

	# Obras
	def _ev_obra_empieza(self, e):
		self._ultimo_progreso = int(float(e.get("progreso", 0)) * 4)
		self.voz.decir(tr("Construyendo {n}: {p} por ciento. Quédate quieto junto a la obra.").format(n=e.get("nombre", ""),
																									  p=int(float(e.get("progreso", 0)) * 100)), True, 2)

	def _ev_obra_progreso(self, e):
		p = float(e.get("progreso", 0))
		self._sonar("obra_progreso", None, 0.5, cat="interfaz", tono=0.8 + 0.8 * p)
		cuarto = int(p * 4)
		if cuarto != self._ultimo_progreso and cuarto < 4:
			self._ultimo_progreso = cuarto
			self.voz.aviso(tr("{p} por ciento.").format(p=cuarto * 25), 1, 3)

	def _ev_obra_pausa(self, e):
		self.voz.decir(tr("Obra en pausa: {n}, {p} por ciento. Vuelve y pulsa otra vez para seguir.").format(n=e.get("nombre", ""),
																												p=int(float(e.get("progreso", 0)) * 100)), True, 2)

	def _ev_obra_sonido(self, e):
		if self._mio(e):
			self._sonar(e.get("sonido", "pala_cavar"), None, 0.7)
		else:
			self._sonar(e.get("sonido", "pala_cavar"), e.get("pos"), 0.8, ref=4.0, maximo=90.0)

	def _ev_obra_terminada(self, e):
		o = e.get("obstaculo")
		if o and getattr(self.j.f, "en_red", False):
			self.j.mapa.poner_obstaculo(Obstaculo(o["x"], o["y"], o["radio"], o["alto"], o["tipo"], o["z"], "tierra", o["ident"]))
			self.j.mapa.destructibles = [d for d in self.j.mapa.destructibles if d.get("id") != o["ident"]] + [
				{"id": o["ident"], "tipo": "muro", "pos": [o["x"], o["y"], o["z"]], "vida": 200.0, "nombre": e.get("nombre", "")}]
		if self._mio(e):
			self._sonar("obra_terminada", None, 0.9, cat="interfaz")
			self.voz.decir(tr("Obra terminada: {n}.").format(n=e.get("nombre", "")), True, 2)
		elif e.get("equipo") == self.mi_equipo() and self._dist(e.get("pos")) < 300:
			self.voz.aviso(tr("Los nuestros han construido {n}, {d}.").format(n=e.get("nombre", ""), d=self._rel(e.get("pos"))), 0, 5)

	# Destrucción
	def _ev_estructura_rota(self, e):
		try:
			self.j.mapa.abrir_brecha(e.get("id", ""))              # en red: el mapa del cliente cambia igual (sin conexión ya lo está)
		except Exception:
			log.exception("No se pudo abrir la brecha en el mapa del cliente")
		self._sonar("estructura_derrumbe", e.get("pos"), 1.0, ref=15.0, maximo=1500.0)
		if self._dist(e.get("pos")) < 300:
			n = e.get("nombre", "")
			txt = tr("Se ha abierto {n}, {d}: ahora se puede pasar y ver por ahí.") if e.get("estructura") == "pared" else tr("Ha volado {n}, {d}.")
			self.voz.aviso(txt.format(n=n, d=self._rel(e.get("pos"))), 2, 6)

	# Camiones y puestos
	def _ev_camion_carga(self, e):
		if e.get("cargado"):
			self.voz.aviso(tr("Camión cargado: {c} de suministro. Llévalo a un puesto avanzado y párate junto a él.").format(c=e.get("carga", 0)), 1, 6)
		else:
			self.voz.aviso(tr("Camión: {c} de suministro.").format(c=e.get("carga", 0)), 1, 6)

	def _ev_suministro_descarga(self, e):
		self._sonar("suministro_descarga", None, 0.7, cat="interfaz")
		self.voz.aviso(tr("Descargando en {p}: {s} de suministro. Quedan {c} en el camión.").format(p=e.get("puesto", ""), s=e.get("suministro", 0),
																									 c=e.get("carga", 0)), 1, 4)

	def _ev_puesto_activo(self, e):
		self.voz.aviso(tr("Puesto avanzado listo para aparecer: {n}, con {s} de suministro.").format(n=e.get("nombre", ""), s=e.get("suministro", 0)), 2, 8)

	def _ev_puesto_perdido(self, e):
		if e.get("equipo") == self.mi_equipo():
			self._sonar("radio_estatica", None, 0.7, cat="interfaz")
			self.voz.aviso(tr("¡Hemos perdido {n}! El enemigo lo ha saboteado: hay enemigos allí.").format(n=e.get("nombre", "")), 2, 8)
		else:
			self.voz.aviso(tr("Puesto enemigo saboteado: {n}.").format(n=e.get("nombre", "")), 1, 6)

	def _ev_logistica_estado(self, e):
		partes = []
		c = e.get("clima") or {}
		partes.append(tr("Tiempo: {c}.").format(c=nombre_clima(c.get("actual"))))
		if c.get("siguiente") and c.get("en_s") is not None:
			partes.append(tr("Se espera {c} en {m} minutos.").format(c=nombre_clima(c["siguiente"]), m=max(1, round(c["en_s"] / 60))))
		if float(c.get("barro", 0)) > 0.25:
			partes.append(tr("Hay barro: los vehículos van más despacio."))
		if e.get("activo"):
			partes.append(tr("Reserva de la base: {r} de suministro.").format(r=e.get("reserva", 0)))
			if e.get("camion") is not None:
				partes.append(tr("Tu camión lleva {c}.").format(c=e["camion"]))
			mi = self.mi_equipo()
			propios = [p for p in e.get("puestos", []) if p.get("equipo") == mi]
			for p in propios:
				partes.append(tr("{n}: {s} de suministro, {d}.").format(n=p["nombre"], s=p["suministro"], d=self._rel(p["pos"])))
			if not propios and e.get("puestos"):
				p = min(e["puestos"], key=lambda p: self._dist(p["pos"]))
				partes.append(tr("Ningún puesto avanzado vuestro. El más cercano: {n}, {d}.").format(n=p["nombre"], d=self._rel(p["pos"])))
			if e.get("reunion"):
				partes.append(tr("Punto de reunión {d}.").format(d=self._rel(e["reunion"])))
			for o in e.get("obras", [])[:2]:
				estado = tr("construida") if o.get("hecha") else tr("pendiente, {p} por ciento").format(p=int(float(o.get("progreso", 0)) * 100))
				partes.append(tr("Obra {n}, {e}, {d}.").format(n=o["nombre"], e=estado, d=self._rel(o["pos"])))
		for n in e.get("rotos", [])[-2:]:
			partes.append(tr("Destruido: {n}.").format(n=n))
		self.voz.decir(" ".join(partes), True, 2)

	# Bengala y detector
	def _ev_bengala_disparo(self, e):
		mio = self._mio(e)
		self._sonar("bengala_disparo", None if mio else e.get("pos"), 1.0, ref=10.0, maximo=600.0)
		if mio:
			self.voz.decir(tr("Bengala lanzada. Te quedan {n}. Cuidado: te has delatado.").format(n=e.get("quedan", 0)), True, 2)

	def _ev_bengala_luz(self, e):
		self._sonar("bengala_arde", e.get("pos"), 0.9, ref=40.0, maximo=900.0)

	def _ev_bengala_contactos(self, e):
		c = e.get("contactos", [])
		if not c:
			self.voz.aviso(tr("Bengala: no hay enemigos en la zona."), 2, 5)
			return
		cerca = min(c, key=lambda p: self._dist(p))
		self.voz.aviso(tr("Bengala: {n} enemigos a la vista; el más cercano {d}.").format(n=len(c), d=self._rel(cerca)), 3, 6)

	def _ev_detector(self, e):
		self.detector = bool(e.get("activo"))
		self._sonar("detector_encender", None, 0.6, cat="interfaz")
		self.voz.decir(tr("Detector de minas encendido: pita más deprisa cerca de una mina. Su zumbido se oye.") if self.detector
					   else tr("Detector de minas apagado."), True, 2)

	def _ev_detector_mina(self, e):
		m = float(e.get("metros", 10))
		alcance = float(e.get("alcance", 20)) or 20
		self._sonar("detector_pitido", None, 0.6, cat="interfaz", tono=1.0 + (1.0 - min(1.0, m / alcance)))
		if self.j.t - self._t_mina > 4.0:
			self._t_mina = self.j.t
			self.voz.aviso(tr("Mina a {m} metros, {d}.").format(m=round(m), d=self._rel(e.get("pos"))), 3, 3)

	# Clima
	def _ev_parte_meteo(self, e):
		if e.get("aviso"):
			self._sonar("radio_on", None, 0.6, cat="interfaz")
			self.j.mando("mando_parte_meteo")
			self.voz.aviso(tr("Parte meteorológico: {c} en {m} minutos.").format(c=nombre_clima(e.get("siguiente")), m=max(1, round(float(e.get("en_s", 60)) / 60))), 2, 10)
			return
		txt = tr("Tiempo: {c}.").format(c=nombre_clima(e.get("actual")))
		if e.get("siguiente") and e.get("en_s") is not None:
			txt += " " + tr("Se espera {c} en {m} minutos.").format(c=nombre_clima(e["siguiente"]), m=max(1, round(float(e["en_s"]) / 60)))
		elif not e.get("dinamico"):
			txt += " " + tr("No se esperan cambios.")
		self.voz.decir(txt, True, 2)

	def _ev_clima_cambio(self, e):
		c = e.get("clima")
		extra = {"lluvia": tr("La lluvia tapa los pasos."), "tormenta": tr("La tormenta tapa los pasos y los sonidos lejanos."),
				 "niebla": tr("La niebla quita vista a todos."), "nieve": tr("La nieve frena a los vehículos."), "despejado": ""}.get(c, "")
		if c and c not in CLIMAS:                 # 1.4.0: estado de un mod: su propio aviso
			from ..simulacion import clima
			extra = tr(clima.estado(c).get("aviso", ""))
		self.voz.aviso((tr("El tiempo cambia: {c}.").format(c=nombre_clima(c)) + " " + extra).strip(), 2, 8)

	# Campeón y secretos
	def _ev_campeon(self, e):
		self._sonar("radio_on", None, 0.6, cat="interfaz")
		if e.get("quien") == self.j.jid:
			txt = tr("¡Eres el campeón de la ronda: {r} bajas seguidas! El enemigo irá a por ti.").format(r=e.get("racha", 0))
		elif e.get("equipo") == self.mi_equipo():
			txt = tr("Atención: {n}, de los nuestros, lleva {r} bajas seguidas.").format(n=e.get("nombre", ""), r=e.get("racha", 0))
		else:
			self.j.mando("mando_campeon_enemigo")
			txt = tr("Atención: el enemigo {n} lleva {r} bajas seguidas. Abatirle da recompensa.").format(n=e.get("nombre", ""), r=e.get("racha", 0))
		self.voz.aviso(txt, 2, 8)

	def _ev_campeon_abatido(self, e):
		if e.get("asesino") == self.j.jid:
			txt = tr("¡Has abatido al campeón {v}! {p} puntos más.").format(v=e.get("victima_nombre", ""), p=e.get("recompensa", 0))
		elif e.get("victima") == self.j.jid:
			txt = tr("Fin de tu racha: te ha abatido {a}.").format(a=e.get("asesino_nombre", ""))
		else:
			txt = tr("{a} ha abatido al campeón {v}.").format(a=e.get("asesino_nombre", ""), v=e.get("victima_nombre", ""))
		self.voz.aviso(txt, 2, 8)

	def _ev_secreto(self, e):
		from ..simulacion import metajuego
		nuevo = metajuego.guardar_secreto(self.cfg, e.get("mapa", ""), e.get("id", ""))
		self._sonar("secreto", None, 0.8, cat="interfaz")
		if e.get("sonido") and e.get("pos"):
			self._sonar(e["sonido"], tuple(e["pos"]), 1.0, cat="efectos")
		titulo = tr("Documento encontrado") if e.get("clase") == "documento" else tr("Lugar histórico")
		txt = f"{titulo}: {tr(e.get('nombre', ''))}. {tr(e.get('texto', ''))}"
		if nuevo:
			txt += " " + tr("Guardado en tu perfil.")
		txt += " " + tr("Llevas {h} de {t} en este mapa.").format(h=e.get("hallados", 1), t=e.get("total", 1))
		self.voz.decir(txt, True, 2)

	# Refuerzo de las operaciones
	def _ev_refuerzo_llega(self, e):
		self._sonar(e.get("sonido", "refuerzo_bombarderos"), None, 1.0, cat="efectos")
		nombre = tr(e.get("nombre", "")) or tr("el refuerzo")
		if e.get("equipo") == self.mi_equipo():
			txt = tr("¡Llega nuestro refuerzo: {n}! Atacará en {s} segundos.").format(n=nombre, s=int(e.get("segundos", 20)))
		else:
			txt = tr("¡Cuidado! Refuerzo enemigo: {n}. Atacará en {s} segundos: ponte a cubierto.").format(n=nombre, s=int(e.get("segundos", 20)))
		self.voz.decir(txt, True, 3)
