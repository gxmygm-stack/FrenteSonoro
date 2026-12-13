"""Pantallas de red y comunidad: multijugador, navegador de servidores, crear partida (reglas, cooperativo, guerra),
repeticiones, progreso y estadísticas, y, dentro de la partida, el menú de red (jugadores, silenciar, escuadra,
votación, reglas, clasificación y administración). Las opciones de Red y comunidad también están aquí."""
from __future__ import annotations

import threading
import time

import pygame

from ..mundo import catalogo
from ..nucleo import registro
from ..nucleo.i18n import tr
from . import partida
from .menus import Dialogo, EntradaTexto, Menu, Opcion, Pantalla, ajuste

log = registro.log("pantallas_red")


def _sino():
	return [(True, tr("sí")), (False, tr("no"))]


# ====================================================================== multijugador
class MenuMultijugador(Menu):
	musica = "menu"

	def __init__(self, app):
		self.host = app.cfg.obtener("red.ultimo_servidor", "127.0.0.1")
		self.puerto = int(app.cfg.obtener("red.puerto", 27960))
		ops = [
			Opcion(tr("Buscar partidas"), lambda: app.poner(MenuNavegador(app)),
				   tr("Lista de servidores de tu red local y del listado público, con su modo, mapa, jugadores, ping y reglas. Filtros y salto por letras.")),
			Opcion(lambda: tr("Dirección del servidor: {h}").format(h=self.host), lambda: app.poner(EntradaTexto(app, tr("Dirección del servidor (IP o nombre)"), self._host, self.host, 120)),
				   tr("Para entrar en un servidor que no sale en la lista.")),
			Opcion(lambda: tr("Puerto: {p}").format(p=self.puerto), lambda: app.poner(EntradaTexto(app, tr("Puerto"), self._puerto, str(self.puerto), 5, numerico=True)),
				   tr("El puerto TCP del servidor; el de serie es 27960.")),
			Opcion(tr("Unirse"), lambda: partida.unirse(app, self.host, self.puerto), tr("Entra en el servidor de la dirección y el puerto de arriba.")),
			Opcion(tr("Mirar como espectador"), lambda: partida.unirse(app, self.host, self.puerto, espectador=True),
				   tr("Entra sin jugar: oyes la partida pegado a un soldado o con el oyente libre.")),
			Opcion(tr("Crear una partida en este equipo"), lambda: app.poner(MenuCrearServidor(app)),
				   tr("Abre un servidor dentro del juego para jugar en tu red local, también cooperativo contra bots, y te une a él.")),
			Opcion(tr("Cerrar el servidor de este equipo"), self._cerrar, visible=lambda: partida.servidor_activo() is not None),
			Opcion(tr("Repeticiones"), lambda: app.poner(MenuRepeticiones(app)), tr("Vuelve a oír tus partidas grabadas: pegado a cualquier soldado o con el oyente libre.")),
			Opcion(tr("Mi progreso y estadísticas"), lambda: app.poner(MenuProgreso(app)), tr("Tu rango en cada ejército, insignias, estadísticas, clan y variantes de época de las armas.")),
			Opcion(tr("Eventos de hoy"), self._eventos, tr("Fines de semana de puntos dobles y aniversarios de batallas.")),
			Opcion(tr("Cómo abrir un servidor dedicado"), lambda: app.poner(Dialogo(app, tr("Servidor dedicado"), ayuda_servidor())),
				   tr("Explica cómo abrir un servidor sin ventana con reglas, cooperativo, guerra persistente y administración.")),
			Opcion(tr("Cómo montar un listado público de servidores"), lambda: app.poner(Dialogo(app, tr("Listado público"), ayuda_listado())),
				   tr("Explica cómo montar un listado de servidores para que te encuentren por Internet.")),
		]
		super().__init__(app, tr("Multijugador"), ops)

	def _host(self, v):
		if v:
			self.host = v
			self.app.cfg.poner("red.ultimo_servidor", v)
		self.anunciar()

	def _puerto(self, v):
		try:
			p = int(v)
			if 1 <= p <= 65535:
				self.puerto = p
				self.app.cfg.poner("red.puerto", p)
		except ValueError:
			self.app.sonar("ui_error")

	def _cerrar(self):
		partida.parar_servidor()
		self.decir(tr("Servidor cerrado."))

	def _eventos(self):
		from ..comunidad import progreso
		ev = progreso.eventos_activos()
		if not ev:
			self.decir(tr("Hoy no hay ningún evento."))
			return
		lineas = []
		for e in ev:
			t = progreso.texto(e.get("nombre"))
			if e.get("multiplicador", 1) != 1:
				t += ". " + tr("Experiencia por {m}.").format(m=str(e["multiplicador"]).replace(".0", ""))
			if e.get("mapa"):
				t += " " + tr("Batalla destacada: {m}.").format(m=(catalogo.ficha(e["mapa"]) or {}).get("nombre", e["mapa"]))
			lineas.append(t)
		self.app.poner(Dialogo(self.app, tr("Eventos de hoy"), lineas))


def ayuda_servidor() -> list[str]:
	return [tr("El servidor dedicado no tiene ventana ni sonido: solo hace la partida para los demás."),
			tr("Desde el juego compilado: ejecuta FrenteSonoroServidor.exe. Desde el código: servidor.bat."),
			tr("Opciones: --puerto, --mapas (separados por comas), --modo, --bots, --tickets, --dificultad y --max."),
			tr("Reglas: --reglas con el nombre de un conjunto de data, datos, reglas.json, por ejemplo principiantes, competitivo o todos_a_ciegas."),
			tr("Cooperativo contra bots: --cooperativo oleadas, --cooperativo mision:identificador o --cooperativo campana:identificador."),
			tr("Guerra persistente: --guerra europa o --guerra pacifico. Repeticiones: --grabar. Administración: --admin con una contraseña."),
			tr("Operaciones encadenadas: --operacion con su identificador, por ejemplo overlord; con --operacion-bando A todos juntos en el bando que ataca."),
			tr("Para salir en el listado público: --publicar con la dirección del listado. Los jugadores de tu red local lo encuentran solos."),
			tr("Para jugar por Internet, abre el puerto TCP en tu router hacia el equipo del servidor."),
			tr("Los jugadores se unen con Multijugador, Buscar partidas, o poniendo la dirección y el puerto.")]


def ayuda_listado() -> list[str]:
	return [tr("Un listado público reúne los servidores de Internet para que todos los encuentren. Cualquiera puede montar uno."),
			tr("En un equipo con Internet, ejecuta: servidor.bat --listado (o FrenteSonoroServidor.exe --listado). Escucha en el puerto TCP 27970; cámbialo con --puerto."),
			tr("Abre ese puerto en el router. La dirección del listado es http://tu-dirección:27970."),
			tr("Cada servidor que quiera salir se arranca con --publicar http://tu-dirección:27970."),
			tr("Los jugadores ponen esa dirección en Opciones, Red y comunidad, Listado público. Si se deja vacía, se usa la de data, datos, red.json."),
			tr("También vale un archivo JSON estático con la lista, alojado en cualquier web. Más detalles en docs, red_y_comunidad.md.")]


# ====================================================================== navegador de servidores
class MenuNavegador(Menu):
	"""Lista de servidores leída: «Nombre. Modo, mapa. 12 de 32. Ping 40. Reglas... Principiantes. Chat de voz.»
	Las letras saltan al servidor que empieza por ella (como en todos los menús)."""
	musica = "menu"

	def __init__(self, app):
		self.servidores: list[dict] = []
		self.buscando = False
		self.error = ""
		self.filtro = "todos"
		self.orden = "ping"
		super().__init__(app, tr("Buscar partidas"), self._ops, ayuda=tr("Flechas para recorrer los servidores, una letra salta al que empieza por ella, Intro para entrar. "
																	   "F5 o la opción Actualizar vuelve a buscar."))

	def al_entrar(self):
		super().al_entrar()
		self.buscar()

	def buscar(self):
		if self.buscando:
			return
		self.buscando = True
		self.decir(tr("Buscando servidores..."), False)
		cfg = self.app.cfg

		def tarea():
			from ..red import descubrimiento
			out = []
			try:
				if cfg.obtener("red.buscar_en_red_local", True):
					out += descubrimiento.buscar_lan()
			except OSError:
				log.info("Sin búsqueda en la red local", exc_info=True)
			url = descubrimiento.url_listado(cfg)
			if url:
				try:
					out += descubrimiento.buscar_listado(url)
				except Exception as e:
					self.error = str(e)
					log.info("Listado público no disponible: %s", e)
			vistos, final = set(), []
			for f in out:
				k = (f.get("host"), f.get("puerto"))
				if k not in vistos:
					vistos.add(k)
					final.append(f)
			self.servidores = final
			self.buscando = False
		threading.Thread(target=tarea, daemon=True).start()
		self._esperando = True

	def actualizar(self, dt):
		if getattr(self, "_esperando", False) and not self.buscando:
			self._esperando = False
			n = len(self._visibles())
			self.pos = 0
			if n:
				self.decir(tr("{n} servidores.").format(n=n) + " " + self.opciones[0].texto_completo())
			else:
				self.decir(tr("No se ha encontrado ningún servidor.") + (" " + tr("El listado público no responde.") if self.error else ""))

	def tecla(self, ev):
		if ev.key == pygame.K_F5:
			self.buscar()
			return
		super().tecla(ev)

	def _visibles(self) -> list[dict]:
		f = self.filtro
		lista = [s for s in self.servidores if f == "todos" or (f == "principiantes" and s.get("principiantes")) or (f == "voz" and s.get("chat_voz"))
				 or (f == "cooperativo" and s.get("cooperativo")) or (f == "sitio" and s.get("jugadores", 0) < s.get("max", 32))
				 or (f == "a_ciegas" and s.get("a_ciegas"))]
		if self.orden == "ping":
			lista.sort(key=lambda s: s.get("ping") if s.get("ping") is not None else 9999)
		elif self.orden == "jugadores":
			lista.sort(key=lambda s: -s.get("jugadores", 0))
		else:
			lista.sort(key=lambda s: str(s.get("nombre", "")).lower())
		return lista

	@staticmethod
	def describir(s: dict) -> str:
		partes = [f"{s.get('nombre', '?')}. {s.get('modo', '')}, {s.get('mapa', '')}.",
				  tr("{j} de {m}.").format(j=s.get("jugadores", 0), m=s.get("max", 0)),
				  tr("Ping {p}.").format(p=s["ping"]) if s.get("ping") is not None else tr("Sin ping."),
				  str(s.get("resumen_reglas") or s.get("reglas") or "")]
		if s.get("principiantes"):
			partes.append(tr("Principiantes."))
		partes.append(tr("Chat de voz.") if s.get("chat_voz") else tr("Sin chat de voz."))
		if s.get("cooperativo"):
			partes.append(tr("Cooperativo."))
		return " ".join(p for p in partes if p)

	def _ops(self):
		ops = [Opcion(self.describir(s), (lambda s=s: self.app.poner(MenuServidor(self.app, s))), tr("Intro: entrar, mirar como espectador o ver su clasificación."))
			   for s in self._visibles()]
		if not ops:
			ops.append(Opcion(tr("Buscando servidores...") if self.buscando else tr("No hay servidores con este filtro."), None))
		ops += [
			ajuste(tr("Mostrar"), [("todos", tr("todos")), ("principiantes", tr("solo para principiantes")), ("voz", tr("solo con chat de voz")),
								   ("cooperativo", tr("solo cooperativos")), ("sitio", tr("solo con sitio libre")), ("a_ciegas", tr("solo todos a ciegas"))],
				   self.filtro, lambda v: setattr(self, "filtro", v), tr("Filtra la lista de servidores.")),
			ajuste(tr("Ordenar por"), [("ping", tr("ping")), ("jugadores", tr("jugadores")), ("nombre", tr("nombre"))], self.orden, lambda v: setattr(self, "orden", v)),
			Opcion(tr("Actualizar"), self.buscar, tr("Vuelve a buscar servidores. También con F5.")),
		]
		return ops


class MenuServidor(Menu):
	def __init__(self, app, s: dict):
		self.s = s
		host, puerto = s.get("host", "127.0.0.1"), int(s.get("puerto", 27960))
		ops = [Opcion(tr("Unirse"), lambda: partida.unirse(app, host, puerto)),
			   Opcion(tr("Mirar como espectador"), lambda: partida.unirse(app, host, puerto, espectador=True)),
			   Opcion(tr("Clasificación de jugadores"), lambda: self._clasificacion(False)),
			   Opcion(tr("Clasificación de clanes"), lambda: self._clasificacion(True))]
		if s.get("guerra"):
			ops.append(Opcion(tr("Parte de guerra"), lambda: self.decir(s["guerra"])))
		super().__init__(app, s.get("nombre", ""), ops, intro=MenuNavegador.describir(s))

	def _clasificacion(self, clanes: bool):
		res = {}

		def tarea():
			from ..red.fuente import consultar
			try:
				res["m"] = consultar(self.s.get("host"), int(self.s.get("puerto", 27960)), "clasificacion", clanes=clanes)
			except Exception as e:
				res["e"] = str(e)

		def despues():
			if "e" in res:
				self.app.sonar("ui_error")
				self.decir(tr("No se ha podido consultar: {e}").format(e=res["e"]))
			else:
				mostrar_clasificacion(self.app, res["m"].get("lista", []), res["m"].get("orden", "experiencia"), clanes)
		from .pantallas import EsperaHilo
		h = threading.Thread(target=tarea, daemon=True)
		h.start()
		self.app.poner(EsperaHilo(self.app, h, despues))


def mostrar_clasificacion(app, lista: list, orden: str, clanes: bool) -> None:
	from ..comunidad import progreso
	ops = []
	for i, x in enumerate(lista, 1):
		if not isinstance(x, dict):
			continue
		nombre = str(x.get("nombre", ""))
		if not clanes and x.get("clan"):
			nombre = f"{nombre} [{x['clan']}]"
		texto = tr("{n}: puesto {i}, {x} de experiencia, {b} bajas, {v} victorias, {c} curas.").format(
			n=nombre, i=i, x=int(x.get("experiencia", 0)), b=x.get("bajas", 0), v=x.get("victorias", 0), c=x.get("curas", 0))
		if clanes:
			texto += " " + tr("{m} miembros.").format(m=x.get("miembros", 0))
		else:
			texto += " " + progreso.nombre_rango(float(x.get("experiencia", 0)))
		ops.append(Opcion(texto, None))
	if not ops:
		ops.append(Opcion(tr("Todavía no hay nadie en la clasificación."), None))
	titulo = tr("Clasificación de clanes") if clanes else tr("Clasificación de jugadores")
	app.poner(Menu(app, titulo, ops, ayuda=tr("Una letra salta al primer nombre que empieza por ella.")))


# ====================================================================== crear partida
class MenuCrearServidor(Menu):
	def __init__(self, app):
		from ..comunidad import reglas
		from ..comunidad.guerra import frentes
		fichas = catalogo.fichas()
		self.mapa = fichas[0]["id"]
		self.modo = "conquista"
		self.bots = 8
		self.tickets = 200
		self.dificultad = "normal"
		self.reglas = "estandar"
		self.cooperativo = ""
		self.guerra = ""
		self.operacion = ""
		self.operacion_bando = ""
		self.grabar = False
		self.admin = ""
		self.puerto = int(app.cfg.obtener("red.puerto", 27960))
		misiones = self._misiones()
		campanas = self._campanas()
		ops = [
			ajuste(tr("Mapa"), [(f["id"], f["nombre"]) for f in fichas], self.mapa, lambda v: setattr(self, "mapa", v)),
			ajuste(tr("Modo"), [("conquista", tr("Conquista")), ("equipos", tr("Combate por equipos"))], self.modo, lambda v: setattr(self, "modo", v)),
			ajuste(tr("Cooperativo contra bots"), [("", tr("no: partida normal"))] + [("oleadas", tr("modo oleadas"))] + misiones + campanas, self.cooperativo,
				   lambda v: setattr(self, "cooperativo", v), tr("Para jugar de 2 a 4 personas juntas contra la IA: oleadas, una misión o una campaña entera.")),
			ajuste(tr("Reglas"), [(i, f"{n}: {d}") for i, n, d in reglas.listar()], self.reglas, lambda v: setattr(self, "reglas", v),
				   tr("Las reglas están en data, datos, reglas.json: vehículos, fuego amigo, ayudas permitidas, todos a ciegas, chat de voz y principiantes.")),
			ajuste(tr("Guerra persistente"), [("", tr("no"))] + [(k, (v.get("nombre", {}) or {}).get("es", k) if isinstance(v.get("nombre"), dict) else k)
																 for k, v in frentes().items()], self.guerra, lambda v: setattr(self, "guerra", v),
				   tr("Cada partida mueve el frente, que se guarda en este equipo. El mapa lo decide la región en disputa.")),
			ajuste(tr("Operación encadenada"), [("", tr("no"))] + self._operaciones(), self.operacion, lambda v: setattr(self, "operacion", v),
				   tr("Una batalla histórica en varios días seguidos: el narrador cuenta cada día y los tickets y blindados perdidos pasan al siguiente. El progreso se guarda en este equipo.")),
			ajuste(tr("En la operación, las personas"), [("", tr("repartidas entre los dos bandos")), ("A", tr("juntas en el bando que ataca, contra bots")),
														  ("B", tr("juntas en el bando que defiende, contra bots"))], self.operacion_bando,
				   lambda v: setattr(self, "operacion_bando", v), tr("Juntas es el cooperativo de la operación: todas en el mismo bando contra la IA.")),
			ajuste(tr("Bots por equipo"), [(n, str(n)) for n in (0, 2, 4, 6, 8, 10, 12, 16)], self.bots, lambda v: setattr(self, "bots", v)),
			ajuste(tr("Tickets"), [(n, str(n)) for n in (100, 200, 300, 500)], self.tickets, lambda v: setattr(self, "tickets", v)),
			ajuste(tr("Dificultad de los bots"), [("facil", tr("fácil (recluta)")), ("normal", tr("normal (regular)")), ("dificil", tr("difícil (veterano)")), ("elite", tr("élite")),
												  ("personalizado", tr("personalizado (data, datos, ia.json)"))], self.dificultad, lambda v: setattr(self, "dificultad", v)),
			ajuste(tr("Grabar las partidas del servidor"), _sino(), self.grabar, lambda v: setattr(self, "grabar", v), tr("Se guardan en data, repeticiones.")),
			Opcion(lambda: tr("Contraseña de administrador: {c}").format(c=tr("puesta") if self.admin else tr("ninguna")),
				   lambda: app.poner(EntradaTexto(app, tr("Contraseña de administrador (vacía: sin administración)"), lambda v: setattr(self, "admin", v), self.admin, 40)),
				   tr("Con ella, desde el menú de red de la partida (Alt más M) se puede expulsar, vetar, cambiar de mapa y mandar mensajes.")),
			Opcion(tr("Abrir el servidor y unirme"), self._abrir),
		]
		super().__init__(app, tr("Crear partida en red"), ops)

	@staticmethod
	def _operaciones() -> list:
		try:
			from ..simulacion import operaciones
			return [(o["id"], tr(o.get("nombre", o["id"]))) for o in operaciones.listar()]
		except Exception:
			log.debug("Sin operaciones", exc_info=True)
			return []

	@staticmethod
	def _misiones() -> list:
		try:
			from ..simulacion import generador_misiones
			return [("mision:" + m["id"], tr("misión: {n}").format(n=m.get("nombre", m["id"]))) for m in generador_misiones.listar() if m.get("id")]
		except Exception:
			log.debug("Sin misiones para el cooperativo", exc_info=True)
			return []

	@staticmethod
	def _campanas() -> list:
		try:
			from ..simulacion import campanas
			return [("campana:" + c["id"], tr("campaña: {n}").format(n=campanas.texto(c.get("nombre")))) for c in campanas.listar()]
		except Exception:
			log.debug("Sin campañas para el cooperativo", exc_info=True)
			return []

	def _abrir(self):
		if partida.crear_servidor(self.app, [self.mapa], self.modo, self.puerto, self.bots, self.tickets, self.dificultad, reglas=self.reglas,
								  cooperativo=self.cooperativo, guerra=self.guerra, admin_clave=self.admin, grabar=self.grabar,
								  operacion=self.operacion, operacion_bando=self.operacion_bando):
			time.sleep(0.4)
			partida.unirse(self.app, "127.0.0.1", partida.servidor_activo().puerto)


# ====================================================================== repeticiones
class MenuRepeticiones(Menu):
	musica = "menu"

	def __init__(self, app):
		super().__init__(app, tr("Repeticiones"), self._ops, ayuda=tr("Intro para volver a oír una partida. Dentro: Tab sigue a otro soldado, T oyente libre, R pausa, "
																	 "1 a 5 la velocidad, coma y punto saltan 30 segundos. F1 dice todas las teclas."))

	def _ops(self):
		from ..comunidad import repeticion
		ops = []
		for r in repeticion.listar():
			ops.append(Opcion(f"{r['nombre']}. {r['modo']}", (lambda r=r: self.app.poner(MenuUnaRepeticion(self.app, r)))))
		if not ops:
			ops.append(Opcion(tr("Todavía no hay repeticiones. Se graban solas al jugar (Opciones, Red y comunidad)."), None))
		return ops


class MenuUnaRepeticion(Menu):
	def __init__(self, app, r: dict):
		self.r = r
		super().__init__(app, r["nombre"], [Opcion(tr("Volver a oír"), lambda: partida.ver_repeticion(app, r["ruta"])),
											Opcion(tr("Borrar esta repetición"), self._borrar)])

	def _borrar(self):
		from .menus import confirmar

		def si():
			try:
				self.r["ruta"].unlink()
			except OSError:
				pass
			self.cerrar()
			self.decir(tr("Repetición borrada."))
		confirmar(self.app, tr("¿Borrar esta repetición? No se puede deshacer."), si)


# ====================================================================== progreso
class MenuProgreso(Menu):
	musica = "menu"

	def __init__(self, app):
		cfg = app.cfg
		ops = [
			Opcion(tr("Mis estadísticas y rangos"), self._estadisticas, tr("Partidas, bajas, apoyo a tus compañeros, tu rango en cada ejército e insignias.")),
			Opcion(lambda: tr("Etiqueta de clan: {c}").format(c=cfg.obtener("red.clan", "") or tr("ninguna")),
				   lambda: app.poner(EntradaTexto(app, tr("Etiqueta de clan, hasta 6 letras (vacía para ninguna)"),
												  lambda v: cfg.poner("red.clan", "".join(ch for ch in v.upper() if ch.isalnum())[:6]), cfg.obtener("red.clan", ""), 6)),
				   tr("Sale junto a tu nombre en los servidores y suma tus estadísticas a las de tu clan.")),
			Opcion(tr("Variantes de época de las armas"), lambda: app.poner(Menu(app, tr("Variantes de época"), self._variantes)),
				   tr("Modelos de época con el mismo rendimiento: solo cambia el nombre que oyes. Se desbloquean con el rango.")),
			Opcion(tr("Clasificación local"), self._clasificacion, tr("Los perfiles de este equipo ordenados por experiencia.")),
		]
		super().__init__(app, tr("Mi progreso"), ops)

	def _estadisticas(self):
		from ..comunidad import progreso
		reg = progreso.Registro.local()
		nombre = self.app.cfg.obtener("general.nombre_jugador", "Soldado")
		est = dict(reg.jugador(nombre), nombre=nombre)
		self.app.poner(Dialogo(self.app, tr("Mis estadísticas"), progreso.describir(est)))

	def _clasificacion(self):
		from ..comunidad import progreso
		mostrar_clasificacion(self.app, progreso.Registro.local().clasificacion(), "experiencia", False)

	def _variantes(self):
		from ..comunidad import progreso
		from ..simulacion import datos
		cfg = self.app.cfg
		reg = progreso.Registro.local()
		est = reg.jugador(cfg.obtener("general.nombre_jugador", "Soldado"))
		desbloq = progreso.variantes_desbloqueadas(est)
		ops = []
		for arma, vs in progreso.config_progresion().get("variantes", {}).items():
			elegidas = cfg.obtener("red.variantes", {}) or {}
			valores = [("", datos.arma(arma).get("nombre", arma) + " " + tr("(de serie)"))]
			valores += [(v["id"], tr(v["nombre"])) for v in desbloq.get(arma, [])]
			bloqueadas = len(vs) - len(desbloq.get(arma, []))

			def poner(v, arma=arma):
				d = cfg.obtener("red.variantes", {}) or {}
				if v:
					d[arma] = v
				else:
					d.pop(arma, None)
				cfg.poner("red.variantes", d)
			ayuda = tr("{n} variantes por desbloquear.").format(n=bloqueadas) if bloqueadas else ""
			ops.append(ajuste(datos.arma(arma).get("nombre", arma), valores, elegidas.get(arma, ""), poner, ayuda))
		return ops or [Opcion(tr("No hay variantes."), None)]


# ====================================================================== dentro de la partida
class MenuVotacion(Menu):
	"""Votar el siguiente mapa: flechas e Intro, con el tiempo que queda dicho en voz alta."""
	no_pausa = True

	def __init__(self, app, juego, opciones: list, segundos: float):
		self.juego = juego
		self.hasta = time.monotonic() + segundos
		self.dichos = set()
		self.votado = ""
		ops = [Opcion(lambda o=o: o.get("nombre", "") + (" " + tr("(tu voto)") if self.votado == o.get("id") else ""), (lambda o=o: self._votar(o)))
			   for o in opciones if isinstance(o, dict)]
		ops.append(Opcion(tr("Tiempo que queda"), lambda: self.decir(self._quedan())))
		super().__init__(app, tr("Vota el siguiente mapa"), ops, intro=self._quedan(), ayuda=tr("Flechas para elegir mapa e Intro para votar. Puedes cambiar el voto."))

	def _quedan(self) -> str:
		return tr("Quedan {s} segundos.").format(s=max(0, int(self.hasta - time.monotonic())))

	def _votar(self, o):
		self.votado = o.get("id")
		if hasattr(self.juego.f, "mandar"):
			self.juego.f.mandar({"tipo": "voto", "mapa": self.votado})
		self.decir(tr("Has votado {m}.").format(m=o.get("nombre", "")))

	def actualizar(self, dt):
		q = self.hasta - time.monotonic()
		for marca in (10, 5):
			if q <= marca and marca not in self.dichos:
				self.dichos.add(marca)
				self.app.voz.aviso(tr("Quedan {s} segundos para votar.").format(s=marca), 2, 3)
		if q <= -2:
			self.cerrar()


def menu_red_partida(app, juego) -> None:
	f = juego.f
	en_red = bool(getattr(f, "en_red", False)) and hasattr(f, "mandar")
	red = juego.red
	info = red.info or {}
	ops = []
	if en_red:
		def pedir(tipo, **d):
			def h():
				app.quitar(m)
				f.mandar(dict(d, tipo=tipo))
				app.voz.decir(tr("Pidiendo al servidor..."), True, 2)
			return h
		ops += [
			Opcion(tr("Jugadores: silenciar o volver a oír"), pedir("pedir_jugadores"), tr("Lista de las personas del servidor. Intro sobre una para silenciar su voz o volver a oírla.")),
			Opcion(tr("Reglas de este servidor"), lambda: app.voz.decir(info.get("resumen_reglas") or tr("Reglas estándar."), True, 3)),
			Opcion(tr("Cambiar de escuadra"), lambda: app.poner(Menu(app, tr("Cambiar de escuadra"), [Opcion(tr("Escuadra {n}").format(n=n), (lambda n=n: _escuadra(app, f, n)))
																							   for n in range(1, 10)])),
				   tr("La radio de escuadra y el chat de escuadra solo llegan a tu escuadra.")),
			Opcion(lambda: tr("Chat de voz: {e}").format(e=tr("activado") if app.cfg.obtener("red.chat_voz", True) else tr("desactivado")),
				   lambda: app.cfg.poner("red.chat_voz", not app.cfg.obtener("red.chat_voz", True)), tr("Desactivado no oyes a nadie ni puedes hablar.")),
			Opcion(tr("Quién está hablando"), lambda: app.voz.decir(", ".join(red.chat.quien_habla()) if red.chat and red.chat.quien_habla() else tr("Nadie."), True, 3)),
			Opcion(tr("Mis estadísticas en este servidor"), pedir("pedir_estadisticas")),
			Opcion(tr("Clasificación de jugadores"), pedir("pedir_clasificacion", orden="experiencia", clanes=False)),
			Opcion(tr("Clasificación de clanes"), pedir("pedir_clasificacion", orden="experiencia", clanes=True)),
			Opcion(tr("Parte de guerra"), pedir("pedir_guerra"), visible=lambda: bool(info.get("parte_guerra"))),
			Opcion(tr("Administración del servidor"), lambda: app.poner(MenuAdmin(app, f)), tr("Con la contraseña de administrador del servidor.")),
		]
	else:
		from ..comunidad import progreso
		ops.append(Opcion(tr("Mis estadísticas y rangos"), lambda: app.poner(Dialogo(app, tr("Mis estadísticas"), progreso.describir(
			dict(progreso.Registro.local().jugador(app.cfg.obtener("general.nombre_jugador", "Soldado")), nombre=app.cfg.obtener("general.nombre_jugador", "Soldado")))))))
		if getattr(f, "es_repeticion", False):
			ops.append(Opcion(tr("Posición en la repetición"), lambda: app.voz.decir(f.posicion_texto(), True, 3)))
	m = Menu(app, tr("Red y comunidad"), ops)
	m.no_pausa = en_red
	app.poner(m)


def _escuadra(app, f, n):
	f.mandar({"tipo": "escuadra", "n": n})
	app.quitar(app.pila[-1])
	app.voz.decir(tr("Ahora estás en la escuadra {n}.").format(n=n), True, 3)


class MenuJugadores(Menu):
	no_pausa = True

	def __init__(self, app, red, lista: list):
		self.red = red
		ops = []
		for x in lista:
			if not isinstance(x, dict) or x.get("yo"):
				continue
			nombre = str(x.get("nombre", ""))
			ops.append(Opcion(lambda x=x, nombre=nombre: red._linea_jugador(x) + (", " + tr("silenciado") if nombre.lower() in self._silenciados() else ""),
							  (lambda nombre=nombre: self._alternar(nombre)), tr("Intro silencia su voz o la vuelve a activar.")))
		if not ops:
			ops.append(Opcion(tr("No hay más personas en el servidor."), None))
		super().__init__(app, tr("Jugadores"), ops)

	def _silenciados(self) -> set:
		return {str(x).lower() for x in (self.app.cfg.obtener("red.silenciados", []) or [])}

	def _alternar(self, nombre: str):
		if self.red.chat is not None:
			silenciado = self.red.chat.silenciar(nombre)
		else:
			lista = [x for x in (self.app.cfg.obtener("red.silenciados", []) or []) if str(x).lower() != nombre.lower()]
			silenciado = nombre.lower() not in self._silenciados()
			self.app.cfg.poner("red.silenciados", lista + ([nombre] if silenciado else []))
		self.decir(tr("{n} silenciado.").format(n=nombre) if silenciado else tr("Vuelves a oír a {n}.").format(n=nombre))


class MenuAdmin(Menu):
	no_pausa = True

	def __init__(self, app, f):
		self.f = f

		def orden(o, **d):
			return lambda: f.mandar(dict(d, tipo="admin", orden=o))

		def con_nombre(o, titulo):
			return lambda: app.poner(EntradaTexto(app, titulo, lambda v: v and f.mandar({"tipo": "admin", "orden": o, "nombre": v})))
		ops = [
			Opcion(tr("Entrar con la contraseña"), lambda: app.poner(EntradaTexto(app, tr("Contraseña de administrador"),
																				lambda v: f.mandar({"tipo": "admin", "orden": "entrar", "clave": v}), "", 40))),
			Opcion(tr("Lista de jugadores"), orden("jugadores")),
			Opcion(tr("Expulsar a un jugador"), con_nombre("expulsar", tr("Nombre del jugador que quieres expulsar"))),
			Opcion(tr("Vetar a un jugador"), con_nombre("vetar", tr("Nombre del jugador que quieres vetar")), tr("No podrá volver a entrar ni con ese nombre ni desde su dirección.")),
			Opcion(tr("Quitar un veto"), con_nombre("quitar_veto", tr("Nombre del jugador al que quitas el veto"))),
			Opcion(tr("Lista de vetados"), orden("vetados")),
			Opcion(tr("Pasar al siguiente mapa"), orden("siguiente_mapa")),
			Opcion(tr("Cambiar de mapa ahora"), lambda: app.poner(Menu(app, tr("Cambiar de mapa"), [Opcion(fi["nombre"], (lambda fi=fi: f.mandar({"tipo": "admin", "orden": "mapa", "mapa": fi["id"]})))
																						   for fi in catalogo.fichas()]))),
			Opcion(tr("Rotación de mapas"), lambda: app.poner(MenuRotacion(app, f)), tr("Elige los mapas que se juegan uno tras otro.")),
			Opcion(tr("Mensaje del administrador a todos"), lambda: app.poner(EntradaTexto(app, tr("Mensaje a todos"),
																						 lambda v: v and f.mandar({"tipo": "admin", "orden": "mensaje", "texto": v}), "", 200))),
		]
		super().__init__(app, tr("Administración del servidor"), ops)


class MenuRotacion(Menu):
	def __init__(self, app, f):
		self.f = f
		self.elegidos: list[str] = []
		ops = [Opcion(fi["nombre"], (lambda fi=fi: self._alternar(fi["id"])), casilla=(lambda fi=fi: fi["id"] in self.elegidos)) for fi in catalogo.fichas()]
		ops.insert(0, Opcion(tr("Aplicar la rotación"), self._aplicar, tr("Manda al servidor los mapas marcados, en este orden.")))
		super().__init__(app, tr("Rotación de mapas"), ops)

	def _alternar(self, mid):
		if mid in self.elegidos:
			self.elegidos.remove(mid)
		else:
			self.elegidos.append(mid)

	def _aplicar(self):
		if not self.elegidos:
			self.sonar("ui_error")
			self.decir(tr("Marca antes algún mapa."))
			return
		self.f.mandar({"tipo": "admin", "orden": "rotacion", "mapas": list(self.elegidos)})
		self.cerrar()


# ====================================================================== opciones
def opciones_red(app) -> list:
	cfg = app.cfg

	def poner(clave):
		return lambda v: cfg.poner(clave, v)

	def casilla(texto, clave, ayuda):
		return Opcion(texto, lambda: cfg.poner(clave, not cfg.obtener(clave)), ayuda, casilla=lambda: bool(cfg.obtener(clave)))
	from ..audio import chat_voz, voz_red
	voces = [("", tr("automática"))] + [(v, v) for v in chat_voz.voces_windows()]
	pc = [(round(v / 100, 2), f"{v} %") for v in range(0, 101, 5)]
	micros = [("", tr("el de Windows"))]
	if voz_red.sounddevice_disponible():
		try:
			import sounddevice as sd
			micros += [(d["name"], d["name"]) for d in sd.query_devices() if d.get("max_input_channels", 0) > 0][:30]
		except Exception:
			log.debug("Sin lista de micrófonos", exc_info=True)
	return [
		casilla(tr("Chat de voz"), "red.chat_voz", tr("Oír a los demás jugadores y poder hablar. Alt más V habla a los que están cerca; Alt más R, por la radio de tu escuadra.")),
		ajuste(tr("Cómo se habla"), [("mantener", tr("mantener pulsado para hablar")), ("alternar", tr("una pulsación empieza y otra acaba"))],
			   cfg.obtener("red.modo_hablar", "mantener"), poner("red.modo_hablar"), tr("Alternar es más cómodo con una mano o con un mando adaptado.")),
		ajuste(tr("Volumen del chat de voz"), pc, cfg.obtener("audio.volumen_voz_chat", 1.0), poner("audio.volumen_voz_chat"), tr("Lo fuerte que suenan los demás jugadores.")),
		ajuste(tr("Micrófono"), micros, cfg.obtener("red.microfono", ""), poner("red.microfono"), tr("El dispositivo con el que hablas. Necesita el módulo sounddevice.")),
		ajuste(tr("Volumen de tu micrófono"), [(v, f"{int(v * 100)} %") for v in (0.5, 0.75, 1.0, 1.5, 2.0, 3.0)], cfg.obtener("red.ganancia_microfono", 1.0),
			   poner("red.ganancia_microfono"), tr("Súbelo si los demás te oyen flojo.")),
		ajuste(tr("Códec de voz"), [("auto", tr("automático: Opus si está")), ("opus", "Opus"), ("adpcm", tr("ADPCM: más sencillo, gasta más red"))],
			   cfg.obtener("red.codec_voz", "auto"), poner("red.codec_voz"), tr("Opus suena mejor y gasta poca red. Deja el automático salvo que haya problemas.")),
		ajuste(tr("Calidad de la voz con Opus"), [(v, tr("{v} kilobits por segundo").format(v=v)) for v in (12, 16, 20, 24, 32)], cfg.obtener("red.calidad_voz", 20),
			   poner("red.calidad_voz"), tr("Más calidad gasta más red.")),
		casilla(tr("Decir quién habla por la radio de escuadra"), "red.anunciar_hablante", tr("Dice el nombre de quien empieza a hablar por la radio.")),
		ajuste(tr("Leer el chat de texto"), [("voces", tr("con una voz de Windows distinta por canal")), ("lector", tr("con el lector de pantalla"))],
			   cfg.obtener("red.chat_lectura", "voces"), poner("red.chat_lectura"), tr("Con voces, todos, equipo y escuadra suenan distintos y la escuadra lleva filtro de radio.")),
		ajuste(tr("Voz del chat a todos"), voces, cfg.obtener("red.voz_chat_todos", ""), poner("red.voz_chat_todos"), tr("La voz de Windows que lee los mensajes a todos.")),
		ajuste(tr("Voz del chat de equipo"), voces, cfg.obtener("red.voz_chat_equipo", ""), poner("red.voz_chat_equipo"), tr("La voz de Windows que lee los mensajes de tu equipo.")),
		ajuste(tr("Voz del chat de escuadra"), voces, cfg.obtener("red.voz_chat_escuadra", ""), poner("red.voz_chat_escuadra"), tr("La voz de Windows que lee los mensajes de tu escuadra, con filtro de radio.")),
		ajuste(tr("Volumen del chat leído con voz"), pc, cfg.obtener("audio.volumen_chat_texto", 0.9), poner("audio.volumen_chat_texto"), tr("Lo fuerte que se leen los mensajes del chat.")),
		Opcion(lambda: tr("Jugadores silenciados: {n}").format(n=len(cfg.obtener("red.silenciados", []) or [])), lambda: cfg.poner("red.silenciados", []),
			   tr("Intro los vuelve a oír a todos. Para silenciar a alguien, en la partida: Alt más M, Jugadores.")),
		casilla(tr("Buscar servidores en la red local"), "red.buscar_en_red_local", tr("El navegador de servidores pregunta a los equipos de tu red.")),
		Opcion(lambda: tr("Listado público: {u}").format(u=cfg.obtener("red.listado", "") or tr("el de serie")),
			   lambda: app.poner(EntradaTexto(app, tr("Dirección del listado público (vacía para la de serie)"), lambda v: cfg.poner("red.listado", v), cfg.obtener("red.listado", ""), 300)),
			   tr("Dirección http de un listado de servidores. Cualquiera puede montar uno con servidor.bat --listado.")),
		casilla(tr("Grabar las partidas para volver a oírlas"), "red.grabar_repeticiones", tr("Las repeticiones están en Multijugador, Repeticiones.")),
		ajuste(tr("Repeticiones que se guardan"), [(n, str(n)) for n in (3, 5, 10, 20, 50)], cfg.obtener("red.repeticiones_guardadas", 10), poner("red.repeticiones_guardadas"),
			   tr("Al pasar de este número se borra la más vieja.")),
	]


__all__ = ["MenuMultijugador", "MenuCrearServidor", "MenuNavegador", "MenuVotacion", "menu_red_partida", "opciones_red", "Pantalla"]
