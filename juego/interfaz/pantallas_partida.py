"""Menús de dentro de la partida: aparición, pausa, baliza, radio, órdenes, marcador, resultados y explorador del mapa."""
from __future__ import annotations

import math

import pygame

from ..mundo import geometria as geo
from ..nucleo.i18n import tr
from ..simulacion import datos
from ..simulacion.entidades import Entrada
from . import ayudas
from .menus import Dialogo, Menu, Opcion, Pantalla, ajuste, confirmar
from .teclado import CONTEXTOS


# ------------------------------------------------------------------ aparición
class MenuAparicion(Menu):
	no_pausa = True
	con_volver = False                       # tiene «Abandonar la partida»; Escape abre la pausa

	def __init__(self, app, juego):
		self.juego = juego
		self.clase = juego.yo.get("clase", "asalto") if juego.yo else "asalto"
		self.punto = getattr(juego, "_ultimo_punto", "")
		self.principal = getattr(juego, "_ultima_principal", "")
		super().__init__(app, tr("Aparición"), self._ops, al_escape=self._escape)

	def _puntos(self):
		return self.juego.yo.get("puntos_aparicion", []) if self.juego.yo else []

	def _ops(self):
		puntos = self._puntos()
		ids = [p["id"] for p in puntos]
		if self.punto not in ids and puntos:
			self.punto = ids[0]
		yo = self.juego.yo or {}
		pos = yo.get("pos", [0, 0, 0])
		valores_p = [(p["id"], f"{p['nombre']}, {ayudas.absoluta(pos, p['pos'])}" if yo.get("muertes") else p["nombre"]) for p in puntos] or [("", tr("ninguno disponible"))]
		valores_c = [(c, datos.clases()[c]["nombre"]) for c in datos.orden_clases(self._nacion())]
		op_p = ajuste(tr("Aparecer en"), valores_p, self.punto, self._poner_punto, tr("Izquierda y derecha para elegir dónde aparecer: la base, una bandera de tu equipo o un transporte."))
		nac = self._nacion()
		op_c = ajuste(tr("Clase"), valores_c, self.clase, self._poner_clase, self._ayuda_clase)
		principales = datos.principales(self.clase, nac)
		if self.principal not in principales:
			self.principal = principales[0] if principales else ""
		op_a = ajuste(tr("Arma principal"), [(a, datos.arma(a).get("nombre", a)) for a in principales] or [("", tr("la de la clase"))], self.principal,
					  self._poner_principal, lambda: datos.arma(self.principal).get("descripcion", "") or tr("El arma de la ranura 1. Cada clase puede elegir entre varias."))
		espera = yo.get("espera", 0)
		return [op_p, op_c, op_a,
				Opcion(lambda: tr("Aparecer") if self.juego.yo.get("espera", 0) <= 0 else tr("Aparecer, en {s} segundos").format(s=math.ceil(self.juego.yo.get("espera", 0))), self._aparecer,
					   tr("Entra en combate con esta clase y en este punto.")),
				Opcion(tr("Tomar el control de un compañero"), self._companeros,
					   tr("En vez de esperar, sigue luchando en el cuerpo de un soldado vivo de tu pelotón."),
					   visible=lambda: bool(self._lista_companeros())),
				Opcion(tr("Marcador"), lambda: mostrar_marcador(self.app, self.juego.f), tr("Los tickets y la puntuación de cada soldado de los dos equipos, línea a línea.")),
				Opcion(tr("Estado de las banderas"), lambda: self.decir(self.juego._texto_banderas()), tr("De quién es cada bandera ahora, para decidir dónde aparecer.")),
				Opcion(tr("Explorar el mapa"), lambda: self.app.poner(ExploradorMapa(self.app, self.juego.mapa, pos, 0.0, juego=self.juego)),
					   tr("Recorre el mapa con las flechas sin moverte, para saber dónde está cada cosa. Escape vuelve aquí.")),
				Opcion(tr("Abandonar la partida"), self._abandonar, tr("Sale de la partida y vuelve al menú. Pregunta antes."))] if espera >= 0 else []

	def _lista_companeros(self) -> list:
		yo = self.juego.yo or {}
		esc = yo.get("escuadra", 0)
		if not esc:
			return []
		return [s for s in self.juego.estado.get("soldados", []) if s.get("vivo") and s.get("bot") and s.get("equipo") == yo.get("equipo")
				and s.get("escuadra") == esc and s.get("id") != self.juego.jid]

	def _companeros(self):
		yo = self.juego.yo or {}
		pos = yo.get("pos", [0, 0, 0])
		ops = []
		for s in self._lista_companeros():
			clase = datos.clases().get(s.get("clase", ""), {}).get("nombre", "")
			ops.append(Opcion(f"{s['nombre']}, {clase}, {ayudas.absoluta(pos, s['pos'])}", lambda sid=s["id"]: self._tomar(sid),
							  tr("Pasas a manejar a este soldado, con su vida, su clase y sus armas, donde está ahora.")))
		self.app.poner(Menu(self.app, tr("Tomar el control de un compañero"), ops))

	def _tomar(self, sid: int):
		self.juego.acciones.append(f"cambiar_soldado:{sid}")
		self.juego.f.enviar(Entrada(acciones=list(self.juego.acciones)))
		self.juego.acciones = []
		self.juego.aparicion_abierta = False
		self.app.quitar(self.app.pila[-1])
		if self.app.pila and self.app.pila[-1] is self:
			self.app.quitar(self)

	def _nacion(self) -> str:

		yo = self.juego.yo or {}
		return str(self.juego.mapa.equipos.get(yo.get("equipo", ""), {}).get("nacion", "") or "")

	def _ayuda_clase(self) -> str:
		nac = self._nacion()
		armas = [datos.arma(a).get("nombre", a) for a in datos.armas_de_clase(self.clase, nac, self.principal)]
		desc = datos.clases().get(self.clase, {}).get("descripcion", "")
		return desc + " " + tr("Lleva: {a}.").format(a=", ".join(armas)) if armas else desc

	def _poner_punto(self, v):
		self.punto = v


	def _poner_clase(self, v):
		self.clase = v
		self.principal = ""

	def _poner_principal(self, v):
		self.principal = v

	def _aparecer(self):
		yo = self.juego.yo
		if yo.get("espera", 0) > 0:
			self.decir(tr("Todavía no: quedan {s} segundos.").format(s=math.ceil(yo["espera"])))
			return
		if not self._puntos():
			self.decir(tr("Tu equipo no tiene ningún punto de aparición."))
			return
		self.juego._ultimo_punto = self.punto
		self.juego._ultima_principal = self.principal
		self.juego.aparecer(self.punto, self.clase, self.principal)
		self.juego.aparicion_abierta = False
		self.app.quitar(self)

	def _escape(self):
		menu_pausa(self.app, self.juego)

	def _abandonar(self):
		confirmar(self.app, tr("¿Abandonar la partida?"), lambda: (self.app.quitar(self), self.juego.salir_partida()))

	def actualizar(self, dt):
		if self.juego.yo and self.juego.yo.get("vivo"):
			self.juego.aparicion_abierta = False
			self.app.quitar(self)
		elif self.juego.estado.get("terminada"):
			self.juego.aparicion_abierta = False
			self.app.quitar(self)


# ------------------------------------------------------------------ pausa y ayuda
def menu_pausa(app, juego) -> None:
	from .pantallas import menu_opciones

	def continuar():
		app.quitar(m)

	def abandonar():
		confirmar(app, tr("¿Abandonar la partida? Se perderá lo que no hayas terminado."), lambda: (app.quitar(m), juego.salir_partida()))

	ops = [Opcion(tr("Continuar"), continuar, tr("Vuelve a la partida. Escape hace lo mismo.")),
		   Opcion(tr("Marcador"), lambda: mostrar_marcador(app, juego.f), tr("Los tickets y la puntuación de cada soldado de los dos equipos, línea a línea.")),
		   Opcion(tr("Objetivo actual"), lambda: m.decir(juego._texto_objetivo()), tr("Dice qué tienes que hacer ahora y hacia dónde está. En la partida, la K hace lo mismo.")),
		   Opcion(tr("Ayuda de las teclas"), lambda: ayuda_teclas(app, "pie"), tr("Las teclas de la partida, para leerlas línea a línea.")),
		   Opcion(tr("Explorar el mapa"), lambda: app.poner(ExploradorMapa(app, juego.mapa, juego.yo.get("pos", [0, 0, 0]), juego.rumbo_oyente(), juego=juego)),
				  tr("Recorre el mapa con las flechas sin moverte, para saber dónde está cada cosa.")),
		   Opcion(tr("Opciones"), lambda: menu_opciones(app), tr("Todas las opciones del juego; los cambios se notan al volver a la partida.")),
		   Opcion(tr("Abandonar la partida"), abandonar, tr("Sale de la partida y vuelve al menú. Pregunta antes."))]
	if getattr(juego, "tutorial", None) is not None:
		from . import tutoriales

		def a_la_lista():
			confirmar(app, tr("¿Volver a la lista de tutoriales? Este tutorial volverá a empezar desde el principio si lo eliges otra vez."),
					  lambda: (app.quitar(m), tutoriales.volver_a_la_lista(juego)))
		ops.insert(len(ops) - 1, Opcion(tr("Volver a los tutoriales"), a_la_lista, tr("Sale de este tutorial y vuelve a la lista de tutoriales. Pregunta antes.")))
	titulo = tr("Pausa") if not getattr(juego.f, "en_red", False) else tr("Menú de la partida (la partida en red sigue)")
	m = Menu(app, titulo, ops, al_escape=continuar, con_volver=False)
	app.poner(m)


def ayuda_teclas(app, contexto: str) -> None:
	tk = app.teclado
	lineas = [tr("Teclas {c}. Flechas para leer, Escape para volver.").format(c=tr(CONTEXTOS.get(contexto, contexto)).lower())]
	mando = getattr(app, "mando", None)
	con_mando = mando is not None and mando.activo
	if con_mando:
		lineas.append(tr("Con el mando: palanca izquierda para moverte, palanca derecha para girar y apuntar, gatillo derecho para disparar, "
						 "gatillo izquierdo para correr. Botón Vista solo: tu estado; Vista y palanca izquierda pulsada: todas las acciones."))
	for aid, desc, teclas in tk.lista(contexto):
		b = mando.botones_de(aid, contexto) if con_mando else ""
		lineas.append(f"{teclas}: {desc}" + (f". {tr('Mando')}: {b}" if b else ""))
	app.poner(Dialogo(app, tr("Ayuda de teclas"), lineas))


CONTEXTO_ACCIONES = {"pie": ("general", "pie"), "vehiculo": ("general", "vehiculo"), "avion": ("general", "vehiculo", "avion"),
					 "muerto": ("general",)}
MOVIMIENTO_MANDO = {"adelante": "palanca izquierda", "atras": "palanca izquierda", "izquierda": "palanca izquierda", "derecha": "palanca izquierda",
					"girar_izq": "palanca derecha", "girar_der": "palanca derecha", "mira_arriba": "palanca derecha", "mira_abajo": "palanca derecha",
					"disparar": "gatillo derecho", "correr": "gatillo izquierdo",
					"escuchar": "el botón que le pongas en Opciones, Mando, Botones a pie (se mantiene pulsado)"}


def menu_acciones(app, juego, ctx: str) -> None:
	"""Todas las acciones del teclado en una lista: así el mando puede hacer cualquier cosa que haga una tecla."""
	tk = app.teclado
	mando = getattr(app, "mando", None)
	ctxs = CONTEXTO_ACCIONES.get(ctx, ("general",))
	ops = []
	for a in tk.acciones.values():
		if a.contexto not in ctxs or a.id == "acciones":
			continue
		if a.mantener:
			continue                                 # se hacen con las palancas y los gatillos
		def hacer(aid=a.id):
			app.quitar(m)
			try:
				if aid == "reaparecer":
					juego.t_reaparecer = juego.t         # elegirla en la lista ya es la confirmación: no hay que elegirla dos veces
				juego._accion(aid, juego.contexto())
			except Exception:
				app.fallo("hacer una acción")
		boton = mando.botones_de(a.id, ctx) if mando is not None and mando.activo else ""
		ayuda = tr("Teclado: {t}.").format(t=tk.texto_teclas(a.id)) + (" " + tr("Mando: {b}.").format(b=boton) if boton else "")
		ops.append(Opcion(tr(a.descripcion), hacer, ayuda))
	m = Menu(app, tr("Todas las acciones"), ops, ayuda=tr("Elige una acción y se hace al momento. F1 o el botón Y dice su tecla y su botón. "
														  "Moverse, girar, apuntar, disparar y correr se hacen con las palancas y los gatillos."))
	app.poner(m)


def mostrar_marcador(app, fuente) -> None:
	m = fuente.marcador() or {}
	lineas = []
	for eq in ("A", "B"):
		d = m.get(eq)
		if not d:
			continue
		lineas.append(tr("{n}: {t} tickets, {b} banderas.").format(n=tr(d.get("nombre", eq)), t=d.get("tickets", 0), b=d.get("banderas", 0)))
		for i, j in enumerate(d.get("jugadores", []), 1):
			bot = tr(" (bot)") if j.get("bot") else ""
			lineas.append(tr("{i}. {n}{b}: {p} puntos, {k} enemigos abatidos, caído {m} veces.").format(i=i, n=j["nombre"], b=bot, p=j["puntos"], k=j["bajas"], m=j["muertes"]))
	if not lineas:
		lineas = [tr("El marcador todavía no ha llegado del servidor. Vuelve a intentarlo.")]
	app.poner(Dialogo(app, tr("Marcador"), lineas))


# ------------------------------------------------------------------ resultados
class PantallaFin(Menu):
	musica = "victoria"
	con_volver = False                       # ya tiene «Volver al menú principal»

	def __init__(self, app, juego):
		self.app = app                           # antes de Menu.__init__: lo usan los cálculos de abajo
		self.juego = juego
		est = juego.estado

		yo = juego.yo or {}
		mi = yo.get("equipo", "A")
		gana = est.get("ganador")
		if not gana:
			self.titulo_fin = tr("Empate.")
			self.musica = "derrota"
		elif gana == mi:
			self.titulo_fin = tr("¡Victoria!")
		else:
			self.titulo_fin = tr("Derrota.")
			self.musica = "derrota"
		motivo = {"tickets": tr("Un equipo se ha quedado sin tickets."), "tiempo": tr("Se ha acabado el tiempo."), "mision": tr("Misión cumplida."),
				  "mision_fallida": tr("La misión ha fracasado.")}.get(est.get("motivo"), "")
		resumen = tr("{b} enemigos abatidos, caído {m} veces, {c} capturas y {p} puntos.").format(b=yo.get("bajas", 0), m=yo.get("muertes", 0), c=yo.get("capturas", 0),
																				   p=yo.get("puntos", 0))
		self._registrar_perfil(gana == mi, yo)
		self.medallas = []
		self.campana = juego.info.get("campana")
		self.siguiente = None
		if self.campana and gana == mi:
			resumen += " " + self._campana_cumplida(yo, est)
		ops = [Opcion(tr("Ver el marcador"), lambda: mostrar_marcador(app, juego.f), tr("El resultado de cada soldado de los dos equipos, línea a línea.")),
			   Opcion(tr("Volver al menú principal"), self._salir, tr("Cierra la partida y vuelve al menú principal."))]
		if self.campana:
			if self.siguiente is not None:
				ops.insert(0, Opcion(tr("Siguiente misión de la campaña"), self._siguiente, tr("Sigue la historia con la misión siguiente.")))
			if gana == mi and self.campana.get("narracion_fin"):
				ops.insert(0, Opcion(tr("Escuchar el final de la misión"), self._narrar_fin, tr("La narración de cómo acaba esta misión.")))
			if gana != mi:
				ops.insert(0, Opcion(tr("Reintentar la misión"), self._revancha, tr("Vuelve a jugar esta misión desde el principio.")))
		if juego.info.get("revancha"):
			ops.insert(0, Opcion(tr("Jugar otra vez"), self._revancha, tr("Otra partida con el mismo mapa y los mismos ajustes.")))
		super().__init__(app, self.titulo_fin, ops, al_escape=self._salir, intro=f"{motivo} {tr('Tú')}: {resumen}")

	def al_entrar(self):
		self.sonar("victoria" if self.musica == "victoria" else "derrota")
		super().al_entrar()
		if self.campana and self.musica == "victoria" and self.campana.get("narracion_fin") and not getattr(self, "_fin_oido", False):
			self._fin_oido = True
			self._narrar_fin()

	def _campana_cumplida(self, yo: dict, est: dict) -> str:
		from ..simulacion import campanas
		c = self.campana
		cfg = self.app.cfg
		terminada = campanas.completar(cfg, c["id"], int(c["indice"]), int(c["total"]))
		ganadas = ["valor"]
		if est.get("sigilo") and not est.get("alarma"):
			ganadas.append("fantasma")
		if int(yo.get("muertes", 0)) == 0:
			ganadas.append("intocable")
		if int(yo.get("bajas", 0)) >= 10:
			ganadas.append("tirador")
		if terminada and int(c["indice"]) == int(c["total"]) - 1:
			ganadas.append("campana")
		nuevas = campanas.dar_medallas(cfg, ganadas)
		self.medallas = nuevas
		for cc in campanas.listar():
			if cc["id"] == c["id"] and int(c["indice"]) + 1 < len(cc["misiones"]):
				self.siguiente = (cc, cc["misiones"][int(c["indice"]) + 1])
		partes = []
		if nuevas:
			partes.append(tr("Medallas nuevas: {m}.").format(m=", ".join(tr(campanas.MEDALLAS[m][0]) for m in nuevas)))
		if terminada and int(c["indice"]) == int(c["total"]) - 1:
			partes.append(tr("¡Has terminado la campaña!"))
		return " ".join(partes)

	def _narrar_fin(self):
		from ..simulacion import campanas
		from .pantallas_campana import PantallaNarracion
		c = self.campana
		siguiente = None
		if c.get("epilogo"):
			def siguiente():
				self.app.poner(PantallaNarracion(self.app, tr("Epílogo"), campanas.texto(c["epilogo"]), campanas.clave_narracion(c["id"], None, "epilogo")))
		self.app.poner(PantallaNarracion(self.app, tr("Final de la misión"), campanas.texto(c["narracion_fin"]),
										 campanas.clave_narracion(c["id"], int(c["indice"]), "fin"), al_cerrar=siguiente))

	def _siguiente(self):
		from .pantallas_campana import MenuMisionCampana
		cc, m = self.siguiente
		self.app.quitar(self)
		self.juego.salir_partida()
		from .pantallas_campana import MenuCampanas, MenuCampana
		self.app.poner(MenuCampanas(self.app))
		self.app.poner(MenuCampana(self.app, cc))
		self.app.poner(MenuMisionCampana(self.app, cc, m))

	def _registrar_perfil(self, victoria: bool, yo: dict) -> None:
		cfg = self.app.cfg
		p = cfg.obtener("perfil", {})
		p["partidas"] = p.get("partidas", 0) + 1
		p["victorias" if victoria else "derrotas"] = p.get("victorias" if victoria else "derrotas", 0) + 1
		p["bajas"] = p.get("bajas", 0) + int(yo.get("bajas", 0))
		p["muertes"] = p.get("muertes", 0) + int(yo.get("muertes", 0))
		p["capturas"] = p.get("capturas", 0) + int(yo.get("capturas", 0))
		p["minutos"] = p.get("minutos", 0) + int(self.juego.t // 60)
		mid = self.juego.info.get("mision_id")
		if victoria and mid:
			p["misiones_hechas"] = sorted(set(p.get("misiones_hechas", []) or []) | {mid})
		cfg.poner("perfil", p)

	def _salir(self):
		self.app.quitar(self)
		self.juego.salir_partida()

	def _revancha(self):
		rev = self.juego.info.get("revancha")
		self.app.quitar(self)
		self.juego.salir_partida()
		rev()


# ------------------------------------------------------------------ baliza
class MenuBaliza(Menu):
	def __init__(self, app, juego):
		self.juego = juego
		super().__init__(app, tr("Destino de la baliza"), self._ops, ayuda=tr("Elige un destino: la baliza sonará desde el siguiente punto del camino hacia él."))

	def _ops(self):
		j = self.juego
		yo = j.yo or {}
		p = j.oyente()
		mi = yo.get("equipo", "A")
		ops = []

		def poner(nombre, pos, dinamica=None):
			def f():
				j.baliza = ayudas.Baliza(j.nav, nombre, pos, j._loc(), dinamica)
				if getattr(j, "tutorial", None) is not None:
					j.tutorial.anotar("baliza_elegida")     # 1.4.11 (issue 17): la baliza automática no cumple el paso
				self.app.quitar(self)
				self.decir(tr("Baliza hacia {n}, {r}.").format(n=nombre, r=ayudas.relativa(p, j.rumbo_oyente(), pos, False)))
			return f

		m = j.estado.get("mision")
		if m and m.get("pos"):
			ops.append(Opcion(tr("Objetivo de la misión"), poner(tr("el objetivo"), m["pos"])))
		frente = getattr(j, "frente", None)
		for c in (frente.cajas_vigentes() if frente is not None else []):
			# 1.4.9 (foro): la caja de suministros en tierra; la baliza lleva hasta ella y, mientras, la caja suena.
			rel = ayudas.relativa(p, j.rumbo_oyente(), c["pos"], False)
			texto = (tr("{n}, quedan {s} segundos, {r}").format(n=c["nombre"], s=max(1, int(c["hasta"] - j.t)), r=rel) if math.isfinite(c["hasta"])
					 else tr("{n}, {r}").format(n=c["nombre"], r=rel))

			def a_caja(c=c):
				poner(c["nombre"], c["pos"])()
				c["baliza"] = j.baliza
			ops.append(Opcion(texto, a_caja))
		# 1.4.11 (foro, tyrion-lannister): los enemigos rendidos, para ir a hacerlos prisioneros.
		for s in sorted((s for s in j.estado.get("soldados", []) if s.get("rendido") and s.get("vivo") and s["equipo"] != mi),
						key=lambda s: math.dist(p[:2], s["pos"][:2]))[:3]:
			sid = s["id"]
			ops.append(Opcion(tr("Enemigo rendido, {r}").format(r=ayudas.relativa(p, j.rumbo_oyente(), s["pos"], False)),
							  poner(tr("el enemigo rendido"), tuple(s["pos"]),
									lambda sid=sid: next((tuple(o["pos"]) for o in j.estado.get("soldados", []) if o["id"] == sid), None))))
		# 1.4.11 (issue 19): el equipo de los caídos cercanos (los tres más cercanos que manda el servidor, hasta 60 m).
		for k in (j.kits_cercanos(60.0)[:3] if hasattr(j, "kits_cercanos") else []):
			pos = tuple(k["pos"])
			ops.append(Opcion(tr("Equipo de un caído, {r}").format(r=ayudas.relativa(p, j.rumbo_oyente(), pos, False)),
							  poner(tr("el equipo de un caído"), pos)))
		for b in j.estado.get("banderas", []):
			dueño = tr("nuestra") if b["dueño"] == mi else tr("neutral") if b["dueño"] == "neutral" else tr("enemiga")
			pos = (b["pos"][0], b["pos"][1], j.mapa.altura(*b["pos"]))
			ops.append(Opcion(f"{tr('Bandera')} {b['nombre']}, {dueño}, {ayudas.relativa(p, j.rumbo_oyente(), pos, False)}", poner(b["nombre"], pos)))
		base = j.mapa.bases.get(mi)
		if base:
			pos = (base["pos"][0], base["pos"][1], j.mapa.altura(*base["pos"]))
			ops.append(Opcion(f"{base['nombre']}, {ayudas.relativa(p, j.rumbo_oyente(), pos, False)}", poner(base["nombre"], pos)))
		for pi in j.mapa.pistas:
			ini = pi["inicio"]
			ops.append(Opcion(f"{pi['nombre']}, {ayudas.relativa(p, j.rumbo_oyente(), ini, False)}", poner(pi["nombre"], ini)))
		for o in j.estado.get("objetivos", []):
			if not o.get("destruido"):
				ops.append(Opcion(f"{o['nombre']}, {ayudas.relativa(p, j.rumbo_oyente(), o['pos'], False)}", poner(o["nombre"], o["pos"])))
		vs = sorted((v for v in j.estado.get("vehiculos", []) if not v.get("destruido") and (v["equipo"] in (mi, "")) and any(a[0] is None for a in v["asientos"])
					 and v["tipo"] != "portaaviones"), key=lambda v: math.dist(p[:2], v["pos"][:2]))
		# Los seis más cercanos, todos los de alrededor (150 m) y el más cercano de cada clase (nido, obús, avión...):
		# en una base hay más de seis y el que pedía el tutorial se quedaba fuera de la lista (foro, 1.4.7).
		clases_vistas = set()
		for n, v in enumerate(vs):
			clase = datos.tipo_base(v["tipo"])
			if n >= 6 and math.dist(p[:2], v["pos"][:2]) > 150 and clase in clases_vistas:
				continue
			clases_vistas.add(clase)
			nombre = datos.vehiculos().get(v["tipo"], {}).get("nombre", v["tipo"])
			vid = v["id"]

			def din(vid=vid):
				vv = next((x for x in j.estado.get("vehiculos", []) if x["id"] == vid), None)
				return vv["pos"] if vv else None
			ops.append(Opcion(f"{nombre} {tr('libre')}, {ayudas.relativa(p, j.rumbo_oyente(), v['pos'], False)}", poner(nombre, v["pos"], din)))
		for z in j.mapa.zonas:
			if z.ambiente in ("pueblo", "playa", "puerto", "bosque", "ruinas", "selva", "nieve", "montana"):
				pos = (z.x, z.y, j.mapa.altura(z.x, z.y))
				ops.append(Opcion(f"{z.nombre}, {ayudas.relativa(p, j.rumbo_oyente(), pos, False)}", poner(z.nombre, pos)))
		for s in j.estado.get("soldados", []):
			if s["equipo"] == mi and s.get("vivo") and not s.get("bot") and s["id"] != j.jid:
				sid = s["id"]

				def din2(sid=sid):
					ss = next((x for x in j.estado.get("soldados", []) if x["id"] == sid), None)
					return ss["pos"] if ss else None
				ops.append(Opcion(f"{s['nombre']}, {ayudas.relativa(p, j.rumbo_oyente(), s['pos'], False)}", poner(s["nombre"], s["pos"], din2)))
		if j.baliza is not None:
			ops.append(Opcion(tr("Apagar la baliza"), lambda: (setattr(j, "baliza", None), self.app.quitar(self), self.decir(tr("Baliza apagada.")))))
		return ops


# ------------------------------------------------------------------ radio y órdenes
def menu_radio(app, juego) -> None:
	from .juego import RADIO

	def mandar(clave):
		def f():
			app.quitar(m)
			juego.acciones.append(f"radio:{clave}")
		return f
	m = Menu(app, tr("Radio"), [Opcion(tr(t), mandar(k), tr("Tu soldado lo dice por radio a tu equipo; los bots cercanos reaccionan.")) for k, t in RADIO],
			 ayuda=tr("Mensajes rápidos para tu equipo. Intro lo manda y vuelves a la partida."))
	app.poner(m)


def menu_ordenes(app, juego) -> None:
	from .juego import ORDENES

	def mandar(clave, dato=""):
		def f():
			while app.pila and app.pila[-1] is not juego:
				app.quitar(app.pila[-1])
			juego.acciones.append(f"radio:{clave}:{dato}")
			app.voz.decir(tr("Orden enviada a tu escuadra."), True)
		return f

	def atacar_con(clave):
		bs = juego.estado.get("banderas", [])
		if not bs:
			app.voz.decir(tr("No hay banderas en este modo."), True)
			return
		sub = Menu(app, tr("¿Qué bandera?"), [Opcion(b["nombre"], mandar(clave, str(i)), tr("Tu escuadra irá a por esta bandera.")) for i, b in enumerate(bs)])
		app.poner(sub)

	def conducir():
		"""1.4.10 (foro): un soldado de la escuadra coge el volante o los mandos y te lleva adonde digas."""
		if juego.mi_vehiculo() is None:
			app.voz.decir(tr("Para mandar «Conduce tú» tienes que ir en un vehículo."), True)
			return
		sub = [Opcion(tr("Hacia el objetivo del equipo"), mandar("orden_conducir", ""), tr("Te lleva a la bandera que toca atacar o defender."))]
		baliza = getattr(juego, "baliza", None)
		if baliza is not None and getattr(baliza, "destino", None):
			x, y = baliza.destino[0], baliza.destino[1]
			sub.append(Opcion(tr("Al destino de mi baliza: {n}").format(n=baliza.nombre), mandar("orden_conducir", f"p{x:.1f},{y:.1f}"),
							  tr("Te lleva al punto que marcaste con la baliza.")))
		for i, b in enumerate(juego.estado.get("banderas", [])):
			sub.append(Opcion(tr("A la bandera {n}").format(n=b["nombre"]), mandar("orden_conducir", f"b{i}"), tr("Te lleva a esta bandera.")))
		sub.append(Opcion(tr("Para aquí y espera"), mandar("orden_conducir", "alto"), tr("El conductor para y espera contigo a bordo.")))
		sub.append(Opcion(tr("Llevo yo el volante"), mandar("orden_conducir", "yo"), tr("Vuelves al asiento del conductor y el soldado pasa al tuyo.")))
		app.poner(Menu(app, tr("Conduce tú: ¿adónde?"), sub, ayuda=tr("Un soldado de tu escuadra conduce o pilota tu vehículo. Si conducías tú, pasas a otro asiento.")))

	ops = []
	for k, t in ORDENES:
		if k == "orden_conducir":
			ops.append(Opcion(tr(t), conducir))
			continue
		ops.append(Opcion(tr(t), (lambda k=k: atacar_con(k)) if k in ("orden_atacar", "orden_flanquear") else mandar(k)))
	m = Menu(app, tr("Órdenes a la escuadra"), ops, ayuda=tr("Los bots de tu escuadra cumplen estas órdenes."))
	app.poner(m)


# ------------------------------------------------------------------ explorador del mapa
class ExploradorMapa(Pantalla):
	"""Recorrer el mapa con un cursor sin mover al personaje: aprender dónde está cada cosa.

	Flechas: 25 metros al norte, sur, este u oeste (con Mayúsculas, 100; con Control, 5). Inicio: volver a tu
	posición. Intro: poner la baliza aquí. D: dirección y distancia desde ti. P: lugares de interés. Escape: salir.
	"""
	repetir_teclas = True
	musica = None

	def __init__(self, app, mapa, pos, rumbo, juego=None):
		super().__init__(app)
		self.mapa = mapa
		self.origen = (pos[0], pos[1], pos[2] if len(pos) > 2 else 0)
		self.cur = [pos[0], pos[1]]
		self.rumbo = rumbo
		self.juego = juego

	def al_entrar(self):
		self.sonar("ui_abrir")
		self.decir(tr("Explorador del mapa. Flechas para mover el cursor 25 metros, con Mayúsculas 100. Intro pone la baliza aquí, D dice dónde está respecto a ti, P lista los lugares, Inicio vuelve a tu posición, Escape sale.") + " " + self._describir())

	def _describir(self) -> str:
		x, y = self.cur
		m = self.mapa
		partes = [ayudas.cuadricula(x, y), m.nombre_lugar(x, y)]
		e = m.edificio_en(x, y)
		if e is not None:
			partes.append(tr("{n}, {p} plantas").format(n=e.nombre, p=e.plantas))
		else:
			suelo, sup = m.suelo(x, y)
			if sup == 6:
				partes.append(tr("agua, {p} de profundidad").format(p=geo.metros(m.profundidad(x, y))))
			else:
				partes.append(ayudas.nombre_superficie(sup))
				partes.append(tr("altura {a}").format(a=geo.metros(max(0, suelo))))
		cerca = []
		for b in m.banderas:
			d = math.hypot(b["pos"][0] - x, b["pos"][1] - y)
			if d < 60:
				cerca.append(tr("bandera {n} {r}").format(n=b["nombre"], r=ayudas.absoluta((x, y), b["pos"])))
		for p in m.pistas:
			if math.hypot(p["inicio"][0] - x, p["inicio"][1] - y) < 60:
				cerca.append(p["nombre"])
		for v in m.vehiculos:
			if math.hypot(v["pos"][0] - x, v["pos"][1] - y) < 25:
				cerca.append(datos.vehiculos().get(v["tipo"], {}).get("nombre", v["tipo"]))
		if cerca:
			partes.append(", ".join(cerca[:4]))
		return ". ".join(partes) + "."

	def _mover(self, dx, dy):
		nx, ny = self.cur[0] + dx, self.cur[1] + dy
		if not self.mapa.dentro_mapa(nx, ny):
			self.sonar("ui_borde")
			self.decir(tr("Borde del mapa."))
			return
		self.cur = [nx, ny]
		self.sonar("ui_mover")
		z = self.mapa.suelo(nx, ny)[0] + 1
		self.app.motor.oyente(self.origen, self.rumbo)
		self.app.motor.reproducir("radar_bandera", (nx, ny, z), "navegacion", 0.5, ref=20.0, maximo=5000.0)
		self.decir(self._describir())

	def tecla(self, ev):
		k = ev.key
		paso = 100 if ev.mod & pygame.KMOD_SHIFT else 5 if ev.mod & pygame.KMOD_CTRL else 25
		if getattr(ev, "mando", False):
			# Con el mando: LB y RB cambian el paso (5, 25, 100 m), X dice dónde está el cursor, Y la ayuda, Vista vuelve a ti.
			pasos = (5, 25, 100)
			if k in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
				i = pasos.index(getattr(self, "_paso_mando", 25))
				i = max(0, min(2, i + (1 if k == pygame.K_PAGEDOWN else -1)))
				self._paso_mando = pasos[i]
				self.decir(tr("Paso de {m} metros.").format(m=pasos[i]))
				return
			if k == pygame.K_F2:
				k = pygame.K_d
			elif k == pygame.K_F1 and getattr(self, "_f1_mando", False):
				k = pygame.K_p                      # Y dos veces: lista de lugares
			self._f1_mando = k == pygame.K_F1
			paso = getattr(self, "_paso_mando", 25)
		if k == pygame.K_UP:
			self._mover(0, paso)
		elif k == pygame.K_DOWN:
			self._mover(0, -paso)
		elif k == pygame.K_RIGHT:
			self._mover(paso, 0)
		elif k == pygame.K_LEFT:
			self._mover(-paso, 0)
		elif k == pygame.K_HOME:
			self.cur = [self.origen[0], self.origen[1]]
			self.decir(tr("Tu posición.") + " " + self._describir())
		elif k == pygame.K_d:
			self.decir(ayudas.relativa(self.origen, self.rumbo, (self.cur[0], self.cur[1], self.mapa.suelo(*self.cur)[0])) + ". " + ayudas.absoluta(self.origen, self.cur))
		elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
			if self.juego is not None:
				x, y = self.cur
				nombre = tr("el punto {c}").format(c=ayudas.cuadricula(x, y))
				self.juego.baliza = ayudas.Baliza(self.juego.nav, nombre, (x, y, self.mapa.suelo(x, y)[0]), self.juego._loc())
				if getattr(self.juego, "tutorial", None) is not None:
					self.juego.tutorial.anotar("baliza_elegida")
				self.sonar("ui_aceptar")
				self.decir(tr("Baliza puesta en {n}.").format(n=nombre))
				self.cerrar()
			else:
				self.sonar("ui_error")
		elif k == pygame.K_p:
			self._lugares()
		elif k == pygame.K_F1:
			self.decir(_txt_ayuda_explorador())
		elif k == pygame.K_ESCAPE:
			self.sonar("ui_cancelar")
			self.cerrar()

	def _lugares(self):
		m = self.mapa
		lugares = [(tr("Bandera {n}").format(n=b["nombre"]), b["pos"]) for b in m.banderas]
		lugares += [(b["nombre"], b["pos"]) for b in m.bases.values()]
		lugares += [(p["nombre"], p["inicio"]) for p in m.pistas]
		lugares += [(z.nombre, (z.x, z.y)) for z in m.zonas if z.ambiente in ("pueblo", "playa", "puerto", "bosque", "ruinas", "selva", "nieve", "montana")]

		def ir(pos):
			def f():
				self.app.quitar(menu)
				self.cur = [pos[0], pos[1]]
				self.decir(self._describir())
			return f
		menu = Menu(self.app, tr("Lugares del mapa"), [Opcion(f"{n}, {ayudas.absoluta(self.origen, p)}", ir(p)) for n, p in lugares])
		self.app.poner(menu)

	def al_volver(self):
		pass


def _txt_ayuda_explorador() -> str:
	return tr("Flechas: mover el cursor 25 metros al norte, sur, este u oeste; con Mayúsculas 100 y con Control 5. Inicio: volver a tu posición. D: dónde está el cursor respecto a ti. P: lista de lugares. Intro: poner la baliza en el cursor. Escape: salir. Con el mando: cruceta para mover, LB y RB cambian el paso, X dice dónde está el cursor, Y dos veces abre la lista de lugares, A pone la baliza y B sale.")
