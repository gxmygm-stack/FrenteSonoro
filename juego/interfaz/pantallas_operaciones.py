"""Pantallas de la 1.4.0: radio del comandante, operaciones encadenadas y opciones de mando, logística y clima.

- ``MenuComandante``: las habilidades con su coste y lo que falta para que estén listas; cada una se apunta con la lista
  de puntos de interés (banderas, la última foto de reconocimiento, la baliza, delante de ti) o por sectores (dirección y
  distancia desde donde estás).
- ``MenuOperaciones`` y ``MenuFase``: elegir una operación, oír al narrador antes de cada día y jugarla contra bots.
- ``PantallaFinFase``: el resultado del día y cómo sigue la operación (continuidad: tickets y blindados perdidos).
- ``opciones_frente``: el submenú «Mando, logística y clima» de Opciones.
"""
from __future__ import annotations

from ..mundo import geometria as geo
from ..nucleo.i18n import tr
from ..simulacion import operaciones
from . import ayudas
from .frente_cliente import habilidad, nombre_habilidad
from .menus import Menu, Opcion, ajuste


def _cerrar_hasta(app, pantalla) -> None:
	while app.pila and app.pila[-1] is not pantalla:
		app.quitar(app.pila[-1])


# ====================================================================== comandante
class MenuComandante(Menu):
	"""La radio del comandante. Se abre con el estado que manda la simulación (evento «cmd_estado»)."""

	def __init__(self, app, juego, estado: dict):
		self.juego = juego
		self.estado = estado
		titulo = tr("Radio del comandante: {r} de {m} puntos de mando").format(r=estado.get("recurso", 0), m=estado.get("maximo", 300))
		super().__init__(app, titulo, self._ops, ayuda=tr("Cada habilidad cuesta puntos de mando, que suben con el tiempo y con las banderas que tenéis. "
														   "Tras usarla tarda en volver a estar lista. La petición por radio tarda unos segundos: si te alcanzan, se corta."))

	def _ops(self):
		ops = []
		nac = self.juego.frente.nacion()               # 1.4.0: las habilidades de la época y el ejército del jugador
		for h in self.estado.get("habilidades", []):
			hid = h["id"]
			if h.get("falta", 0) > 0:
				texto = tr("{n}: faltan {s} segundos, {c} puntos").format(n=nombre_habilidad(hid, nac), s=h["falta"], c=h["coste"])
			else:
				texto = tr("{n}: lista, {c} puntos").format(n=nombre_habilidad(hid, nac), c=h["coste"])
			ops.append(Opcion(texto, lambda h=h: self._elegir(h), tr(habilidad(hid, nac).get("descripcion", ""))))
		if self.juego.frente.foto:
			ops.append(Opcion(tr("Última foto de reconocimiento"), self.juego.frente.decir_foto))
		if not self.estado.get("jefe"):
			ops.insert(0, Opcion(tr("Asumir el mando de tu bando"), self._asumir,
								 tr("Solo hay un comandante por bando: el primero que lo pide. Mientras no haya ninguno, manda un bot.")))
		return ops

	def _asumir(self):
		_cerrar_hasta(self.app, self.juego)
		self.juego.acciones.append("cmd_asumir")

	def _elegir(self, h: dict) -> None:
		if not h.get("objetivo", True):
			_cerrar_hasta(self.app, self.juego)
			self.juego.frente.pedir(h["id"])
			return
		self.app.poner(MenuObjetivo(self.app, self.juego, h["id"]))


class MenuObjetivo(Menu):
	"""Dónde: puntos de interés o un sector (dirección y distancia desde donde estás)."""

	def __init__(self, app, juego, hid: str):
		self.juego = juego
		self.hid = hid
		super().__init__(app, tr("¿Dónde? {h}").format(h=nombre_habilidad(hid, juego.frente.nacion())), self._ops,
						 ayuda=tr("Elige un punto de interés o un sector. La distancia y la dirección se cuentan desde donde estás."))

	def _mandar(self, pos):
		def f():
			_cerrar_hasta(self.app, self.juego)
			self.juego.frente.pedir(self.hid, pos)
		return f

	def _ops(self):
		j = self.juego
		yo = j.yo or {}
		mi = yo.get("pos", [0, 0, 0])
		rumbo = j.rumbo_oyente()
		ops = []
		for b in j.estado.get("banderas", []):
			dueño = tr("nuestra") if b.get("dueño") == yo.get("equipo") else tr("neutral") if b.get("dueño") not in ("A", "B") else tr("enemiga")
			ops.append(Opcion(tr("Bandera {n}, {d}, {r}").format(n=b["nombre"], d=dueño, r=ayudas.relativa(mi, rumbo, b["pos"], False)), self._mandar(b["pos"])))
		foto = j.frente.foto
		if foto and foto.get("contactos"):
			edad = int(j.t - j.frente.t_foto_juego)
			inf = [c for c in foto["contactos"] if c.get("tipo") == "infanteria"]
			if inf:
				cx, cy = sum(c["pos"][0] for c in inf) / len(inf), sum(c["pos"][1] for c in inf) / len(inf)
				ops.append(Opcion(tr("Foto de hace {s} segundos: {n} de infantería, {r}").format(s=edad, n=len(inf), r=ayudas.relativa(mi, rumbo, [cx, cy], False)),
								  self._mandar([cx, cy])))
			from ..simulacion import datos
			for c in [c for c in foto["contactos"] if c.get("tipo") != "infanteria"][:4]:
				ops.append(Opcion(tr("Foto de hace {s} segundos: {v}, {r}").format(s=edad, v=datos.vehiculos().get(c["tipo"], {}).get("nombre", c["tipo"]),
																				 r=ayudas.relativa(mi, rumbo, c["pos"], False)), self._mandar(c["pos"])))
		if j.baliza is not None:
			ops.append(Opcion(tr("El destino de tu baliza: {n}").format(n=j.baliza.nombre), self._mandar(j.baliza.destino)))
		for metros in (100, 200, 300):
			dx, dy, _ = geo.direccion(rumbo)
			ops.append(Opcion(tr("Delante de ti, a {m} metros").format(m=metros), self._mandar([mi[0] + dx * metros, mi[1] + dy * metros])))
		ops.append(Opcion(tr("Por sector: dirección y distancia"), self._sectores))
		return ops

	def _sectores(self):
		mi = (self.juego.yo or {}).get("pos", [0, 0, 0])
		rumbos = [(0, tr("norte")), (45, tr("noreste")), (90, tr("este")), (135, tr("sureste")), (180, tr("sur")), (225, tr("suroeste")),
				  (270, tr("oeste")), (315, tr("noroeste"))]

		def distancias(r, nombre):
			ops = []
			for m in (100, 200, 300, 400, 600):
				dx, dy, _ = geo.direccion(r)
				ops.append(Opcion(tr("Al {c}, {m} metros").format(c=nombre, m=m), self._mandar([mi[0] + dx * m, mi[1] + dy * m])))
			self.app.poner(Menu(self.app, tr("¿A qué distancia?"), ops))
		self.app.poner(Menu(self.app, tr("¿Hacia dónde?"), [Opcion(n, lambda r=r, n=n: distancias(r, n)) for r, n in rumbos]))


# ====================================================================== operaciones
class MenuOperaciones(Menu):
	musica = "briefing"

	def __init__(self, app):
		cfg = app.cfg
		self.ops = operaciones.listar()
		self.op = self.ops[0]["id"] if self.ops else ""
		actual = cfg.obtener("perfil.operacion_actual", {}) or {}
		if actual.get("id") in [o["id"] for o in self.ops]:
			self.op = actual["id"]
		self.bando = "A"
		self.bots = min(12, int(cfg.obtener("juego.bots_por_equipo", 12)))
		self.dificultad = cfg.obtener("juego.dificultad", "normal")
		self.peloton = 3
		super().__init__(app, tr("Operaciones"), self._ops, ayuda=tr("Una batalla histórica en varios mapas seguidos, un día cada uno. Lo que pasa un día "
																	   "cambia el siguiente: los tickets y los blindados perdidos pasan al día después. "
																	   "El atacante tiene batallones limitados; el bando que va perdiendo recibe un refuerzo que se oye llegar."))

	def _op(self) -> dict:
		return next((o for o in self.ops if o["id"] == self.op), {})

	def _ops(self):
		if not self.ops:
			return [Opcion(tr("No hay operaciones."), lambda: None)]
		cfg = self.app.cfg
		actual = cfg.obtener("perfil.operacion_actual", {}) or {}
		hechas = cfg.obtener("perfil.operaciones", {}) or {}

		def nombre(o):
			r = hechas.get(o["id"])
			n, f = tr(o.get("nombre", o["id"])), len(o.get("fases", []))
			if r and r.get("ganada"):
				return tr("{n}, {f} días, ganada").format(n=n, f=f)
			if r:
				return tr("{n}, {f} días, jugada").format(n=n, f=f)
			return tr("{n}, {f} días").format(n=n, f=f)
		op = self._op()
		ops = [ajuste(tr("Operación"), [(o["id"], nombre(o)) for o in self.ops], self.op, lambda v: setattr(self, "op", v),
					  lambda: tr(self._op().get("descripcion", ""))),
			   ajuste(tr("Tu bando"), [("A", tr("{b}, ataca").format(b=operaciones.nombre_bando(op, "A"))), ("B", tr("{b}, defiende").format(b=operaciones.nombre_bando(op, "B")))],
					  self.bando, lambda v: setattr(self, "bando", v), tr("El primer bando ataca y tiene que tomar todos los frentes; el segundo defiende.")),
			   ajuste(tr("Soldados por equipo"), [(n, str(n)) for n in (4, 6, 8, 10, 12, 16, 20, 24)], self.bots, lambda v: setattr(self, "bots", v),
					  tr("Contándote a ti.")),
			   ajuste(tr("Tu pelotón"), [(n, str(n)) for n in (0, 2, 3, 4, 6)], self.peloton, lambda v: setattr(self, "peloton", v),
					  tr("Los bots de tu escuadra.")),
			   ajuste(tr("Dificultad de los bots"), [("facil", tr("fácil (recluta)")), ("normal", tr("normal (regular)")), ("dificil", tr("difícil (veterano)")),
													 ("elite", tr("élite"))], self.dificultad, lambda v: setattr(self, "dificultad", v)),
			   Opcion(tr("Empezar la operación"), self._empezar, tr("Empieza desde el primer día."))]
		if actual.get("id") and not actual.get("terminada"):
			o = operaciones.operacion(actual["id"]) or {}
			ops.insert(0, Opcion(tr("Continuar {n}, día {d}").format(n=tr(o.get("nombre", actual["id"])), d=actual.get("dia", 1)),
								 lambda: self._continuar(actual), tr("Sigue la operación que dejaste a medias.")))
		return ops

	def _conf(self) -> dict:
		return {"bots": self.bots, "dificultad": self.dificultad, "peloton": self.peloton}

	def _empezar(self):
		op = self._op()
		if not op:
			return
		estado = operaciones.nuevo_estado(op, self.bando)
		estado["conf"] = self._conf()
		self.app.cfg.poner("perfil.operacion_actual", estado)
		self.app.poner(MenuFase(self.app, estado))

	def _continuar(self, estado):
		estado = dict(estado)
		estado.setdefault("conf", self._conf())
		self.app.poner(MenuFase(self.app, estado))


class MenuFase(Menu):
	"""El parte del narrador antes de cada día y el botón para jugarlo."""
	musica = "briefing"

	def __init__(self, app, estado: dict):
		self.estado = estado
		self.prep = operaciones.preparar_fase(estado)
		texto = self.prep["texto"] if self.prep else tr("No se encuentra el mapa de esta fase.")
		op = (self.prep or {}).get("op") or {}
		super().__init__(app, tr(op.get("nombre", tr("Operación"))), self._ops, intro=texto)

	def _ops(self):
		return [Opcion(tr("Empezar el día"), self._jugar, tr("Empieza la partida de este día.")),
				Opcion(tr("Repetir el parte"), lambda: self.decir(self.prep["texto"] if self.prep else "")),
				Opcion(tr("Abandonar la operación"), self._abandonar, tr("La operación se queda a medias: puedes continuarla otro día desde el menú."))]

	def _abandonar(self):
		self.app.quitar(self)

	def _jugar(self):
		if not self.prep:
			return
		jugar_fase(self.app, self.estado, self.prep)


def jugar_fase(app, estado: dict, prep: dict):
	from . import partida
	conf = estado.get("conf", {})
	bando = estado.get("bando", "A")
	j = partida.iniciar_local(app, prep["ficha"], "conquista", int(conf.get("bots", 12)), conf.get("dificultad"), int(prep["tickets"].get(prep.get("equipo", bando), 150)),
							  prep.get("equipo", bando), hora=prep.get("hora", "dia"), clima=prep.get("clima", "despejado"), peloton=int(conf.get("peloton", 3)))
	if j is None:
		return None
	sim = getattr(j.f, "sim", None)
	if sim is not None:
		operaciones.aplicar(sim, prep)
	j.info["operacion"] = estado
	j.info["revancha"] = None
	j.info["briefing"] = ""
	return j


class PantallaFinFase(Menu):
	"""Fin de un día de la operación: quién ha ganado, cómo sigue y la continuidad para mañana."""
	con_volver = False

	def __init__(self, app, juego):
		self.juego = juego
		self.estado = dict(juego.info.get("operacion") or {})
		sim = getattr(juego.f, "sim", None)
		if sim is not None and getattr(sim, "frente", None) is not None:
			resumen = sim.frente.resumen()
		else:
			est = juego.estado
			resumen = {"ganador": est.get("ganador", ""), "tickets": est.get("tickets", {}), "vehiculos_perdidos": {}, "bajas": {}}
		r = operaciones.registrar(self.estado, resumen)
		cfg = app.cfg
		if r["terminada"]:
			hechas = dict(cfg.obtener("perfil.operaciones", {}) or {})
			previo = hechas.get(self.estado["id"], {})
			hechas[self.estado["id"]] = {"ganada": bool(previo.get("ganada")) or r["ganador"] == self.estado.get("bando"), "dias": self.estado["dia"] - 1}
			cfg.poner("perfil.operaciones", hechas)
			cfg.poner("perfil.operacion_actual", {})
		else:
			cfg.poner("perfil.operacion_actual", self.estado)
		mi = (juego.yo or {}).get("equipo", self.estado.get("bando", "A"))
		gana = resumen.get("ganador")
		titulo = tr("Día ganado.") if gana == mi else tr("Empate.") if not gana else tr("Día perdido.")
		bando = self.estado.get("bando", "A")
		if r["terminada"]:
			titulo = tr("¡Operación ganada!") if r["ganador"] == bando else tr("Operación perdida.")
		self.musica = "victoria" if (r["ganador"] == bando if r["terminada"] else gana == mi) else "derrota"
		ops = []
		if not r["terminada"]:
			ops.append(Opcion(tr("Siguiente día"), self._siguiente, tr("Oye el parte del narrador y juega el día siguiente.")))
		from .pantallas_partida import mostrar_marcador
		ops += [Opcion(tr("Ver el marcador"), lambda: mostrar_marcador(app, juego.f)), Opcion(tr("Volver al menú principal"), self._salir)]
		super().__init__(app, titulo, ops, al_escape=self._salir, intro=r["texto"])

	def _salir(self):
		self.app.quitar(self)
		self.juego.salir_partida()

	def _siguiente(self):
		estado = self.estado
		self.app.quitar(self)
		self.juego.salir_partida()
		self.app.poner(MenuFase(self.app, estado))


# ====================================================================== opciones
def opciones_frente(app) -> list:
	cfg = app.cfg

	def casilla(texto, clave, ayuda):
		return Opcion(texto, lambda: cfg.poner(clave, not cfg.obtener(clave)), ayuda, casilla=lambda: bool(cfg.obtener(clave)))
	return [
		casilla(tr("En solitario, eres el comandante de tu bando"), "frente.comandante_jugador",
				tr("Con Control más R abres la radio del comandante: artillería, humo, avión de reconocimiento, suministros y refuerzos. "
				   "Si lo quitas, manda un bot.")),
		casilla(tr("Los bots comandantes usan la radio"), "frente.comandante_bots",
				tr("El comandante bot de cada bando pide artillería, humo, reconocimiento, suministros y refuerzos con lo que su equipo ve.")),
		casilla(tr("Logística: camiones, puestos avanzados, obras y puntos de reunión"), "frente.logistica",
				tr("Camiones de suministro que se descargan en puestos avanzados, fortificaciones que construye el ingeniero en puntos fijos "
				   "y puntos de reunión de la escuadra. Solo en Conquista y Combate por equipos.")),
		casilla(tr("Destrucción: paredes y muros que se rompen"), "frente.destruccion",
				tr("Algunas paredes y parapetos del mapa se abren con explosivos o cañón y se anuncia. Cambian por dónde se pasa, lo que se ve y lo que tapa el sonido.")),
		ajuste(tr("Clima cambiante"), [("mapa", tr("cuando el mapa lo pida")), ("siempre", tr("siempre")), ("nunca", tr("nunca"))],
			   cfg.obtener("frente.clima_dinamico", "mapa"), lambda v: cfg.poner("frente.clima_dinamico", v),
			   tr("El tiempo cambia durante la partida y un parte por radio lo avisa antes. La lluvia tapa los pasos, la niebla quita vista "
				  "y el barro y la nieve frenan los vehículos. Al crear la partida también puedes elegir el tiempo «cambiante».")),
		casilla(tr("Anunciar al campeón de la ronda"), "frente.campeon",
				tr("Por radio se anuncia a quien encadena muchas bajas sin caer. Abatirle da puntos.")),
		casilla(tr("Secretos en los mapas"), "frente.secretos",
				tr("Documentos de inteligencia y lugares históricos escondidos: se anuncian al encontrarlos y se guardan en tu perfil.")),
		casilla(tr("Destacar los aniversarios de las batallas"), "frente.aniversarios",
				tr("En la fecha de una batalla real, sale la primera en el menú de Batallas históricas.")),
	]
