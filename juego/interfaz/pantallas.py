"""Las pantallas fuera de la partida: menú principal, partida rápida, misiones, multijugador, opciones, teclas,
laboratorio de sonido 3D, aprender los sonidos, perfil, manual, actualizaciones y Acerca de."""
from __future__ import annotations

import math
import random
import threading
import time

import pygame

from pathlib import Path

from .. import AUTOR, ANIO, CAFE, FALLOS, MASTODON, NOMBRE, VERSION, WEB
from ..audio import sonidos as banco_sonidos
from ..mundo import catalogo
from ..nucleo import i18n, registro, rutas
from ..nucleo.i18n import tr
from ..simulacion import datos, generador_misiones, modos
from . import partida
from .menus import Dialogo, EntradaTexto, Menu, Opcion, Pantalla, ajuste, confirmar
from .teclado import CONTEXTOS

log = registro.log("pantallas")
SI_NO = [(True, "sí"), (False, "no")]


def _sino():
	return [(True, tr("sí")), (False, tr("no"))]


def _por_ciento(paso=5):
	return [(round(v / 100, 2), f"{v} %") for v in range(0, 101, paso)]


def volumenes_generales(paso=5):
	"""Del 0 al 400 %: por encima del 100 % el juego amplifica y el limitador de picos evita que sature (1.4.4)."""
	return _por_ciento(paso) + [(v / 100, f"{v} %") for v in (125, 150, 175, 200, 250, 300, 400)]


# ====================================================================== menú principal
class MenuPrincipal(Menu):
	musica = "menu"
	con_volver = False

	def __init__(self, app):
		def grupo(titulo, ops, ayuda=""):
			return Opcion(titulo, lambda: app.poner(Menu(app, titulo, ops)), ayuda)

		jugar = [
			Opcion(tr("Campañas"), self._campanas, tr("Historias completas de la Segunda Guerra Mundial y de Vietnam, de los dos bandos, en misiones encadenadas con narración y personajes.")),
			Opcion(tr("Batallas históricas"), lambda: app.poner(MenuPartidaRapida(app, historicas=True)),
				   tr("Las batallas reales de la Segunda Guerra Mundial y de Vietnam, con sus lugares y sus ejércitos: elige bando y juega.")),
			Opcion(tr("Partida rápida"), lambda: app.poner(MenuPartidaRapida(app)), tr("Una batalla contra bots en el mapa y modo que elijas.")),
			Opcion(tr("Misiones"), lambda: app.poner(MenuMisiones(app)), tr("Misiones sueltas de serie y las que hayas creado con el generador o el editor.")),
			Opcion(tr("Operaciones"), lambda: _abrir_operaciones(app),
				   tr("Una batalla histórica en varios mapas seguidos, un día cada uno, con narrador y continuidad: lo que pierdes hoy falta mañana.")),
			Opcion(tr("Entrenamiento y tutoriales"), lambda: app.poner(MenuTutoriales(app)), tr("Aprende a moverte, combatir, conducir, volar y desembarcar paso a paso.")),
			Opcion(tr("Multijugador"), lambda: app.poner(MenuMultijugador(app)), tr("Únete a un servidor o crea uno en tu red.")),
		]
		crear = [
			Opcion(tr("Generador de misiones"), self._gen_misiones, tr("Crea misiones nuevas en cualquier mapa a partir de una plantilla.")),
			Opcion(tr("Generador de mapas"), self._gen_mapas, tr("Crea mapas nuevos: bioma, tamaño, relieve, banderas, pueblos, agua, aviación y armada.")),
			Opcion(tr("Abrir el editor de contenidos"), self._editor, tr("Abre el editor aparte: armas, clases, vehículos, mapas, misiones, sonidos, voces, idiomas, packs y mods.")),
		]
		aprender = [
			Opcion(tr("Aprender los sonidos"), lambda: app.poner(MenuAprenderSonidos(app)), tr("Todos los sonidos del juego, por grupos, con lo que significan.")),
			Opcion(tr("Arsenal: armas y vehículos de cada ejército"), lambda: app.poner(MenuArsenal(app)),
				   tr("Por guerra y por ejército: cada arma y cada vehículo con sus datos y su sonido.")),

			Opcion(tr("Laboratorio de sonido 3D"), lambda: app.poner(MenuLaboratorio(app)), tr("Comprueba con tus auriculares que distingues delante, detrás, arriba y abajo.")),
			Opcion(tr("Campo de tiro y retos de oído"), self._campo_tiro,
				   tr("Practica la puntería con blancos que suenan desde su sitio y aprende a reconocer de oído de dónde viene un disparo, qué arma es, a qué "
					  "distancia está y qué vehículo se acerca. Con puntuación hablada y medallas.")),
			Opcion(tr("Glosario militar"), self._glosario, tr("Las palabras militares y del juego, como flanquear, supresión o ticket, con su definición y un ejemplo.")),
			Opcion(tr("Manual y ayuda"), lambda: app.poner(MenuAyuda(app)), tr("El manual completo, la lista de teclas, las novedades y las guías de packs, generadores y mods.")),
		]
		ops = [
			grupo(tr("Jugar"), jugar, tr("Partida rápida, misiones, entrenamiento y tutoriales, y multijugador.")),
			grupo(tr("Crear"), crear, tr("Los generadores de misiones y de mapas, y el editor de contenidos.")),
			grupo(tr("Aprender y ayuda"), aprender, tr("Los sonidos del juego, el arsenal, el laboratorio de sonido 3D, el campo de tiro y los retos de oído, el glosario, el manual y las teclas.")),
			Opcion(tr("Opciones"), lambda: menu_opciones(app), tr("Todo lo que se puede ajustar: perfil, asistente de configuración, sonido, voz, ayudas, avisos, teclas y mando.")),
			Opcion(tr("Mods"), lambda: app.poner(MenuMods(app)), tr("Los mods instalados: actívalos o desactívalos y lee qué trae cada uno.")),
			Opcion(tr("Tu perfil"), lambda: mostrar_perfil(app), tr("Tus partidas, victorias, bajas, campañas, medallas y tutoriales hechos.")),
			Opcion(tr("Completar la actualización"), lambda: completar_recursos(app),
				   tr("La actualización automática no copió todos los archivos de esta versión. Descarga solo los que faltan y los pone en su sitio."),
				   visible=lambda: bool(getattr(app, "recursos_faltan", None))),
			Opcion(tr("Acerca de y actualizaciones"), lambda: app.poner(MenuAcerca(app)), tr("La versión, el autor, la licencia, los créditos y buscar actualizaciones.")),
			Opcion(tr("Salir"), lambda: confirmar(app, tr("¿Salir de {n}?").format(n=NOMBRE), app.salir), tr("Cierra el juego. Pregunta antes.")),
		]
		super().__init__(app, f"{NOMBRE} {VERSION}", ops, al_escape=lambda: confirmar(app, tr("¿Salir de {n}?").format(n=NOMBRE), app.salir))

	def actualizar(self, dt):
		super().actualizar(dt)
		# 1.4.10: si al arrancar la versión nueva falta algo, se completa solo en cuanto el menú principal está delante.
		if getattr(self.app, "recursos_auto", False) and self.app.pila and self.app.pila[-1] is self:
			self.app.recursos_auto = False
			completar_recursos(self.app, automatico=True)

	def _campanas(self):
		from .pantallas_campana import MenuCampanas
		self.app.poner(MenuCampanas(self.app))

	def _campo_tiro(self):
		from .pantallas_aprender import MenuCampoTiro
		self.app.poner(MenuCampoTiro(self.app))

	def _glosario(self):
		from .pantallas_aprender import MenuGlosario
		self.app.poner(MenuGlosario(self.app))

	def _gen_misiones(self):
		from .pantallas_generadores import GeneradorMisiones
		self.app.poner(GeneradorMisiones(self.app))

	def _gen_mapas(self):
		from .pantallas_generadores import GeneradorMapas
		self.app.poner(GeneradorMapas(self.app))

	def _editor(self):
		"""Abre el editor como programa aparte (el juego sigue abierto)."""
		import subprocess
		import sys as _sys
		try:
			if getattr(_sys, "frozen", False):
				exe = rutas.base() / "FrenteSonoroEditor.exe"
				subprocess.Popen([str(exe)], cwd=str(rutas.base()))
			else:
				pyw = Path(_sys.executable).with_name("pythonw.exe")
				subprocess.Popen([str(pyw if pyw.exists() else _sys.executable), str(rutas.base() / "editor.py")], cwd=str(rutas.base()))
			self.decir(tr("Abriendo el editor de contenidos en otra ventana."))
		except Exception:
			self.app.fallo("abrir el editor")


# ====================================================================== mods
class MenuMods(Menu):
	"""Los mods de data/mods: activar o desactivar cada uno y leer su LEEME. Los cambios se aplican al reiniciar."""

	def __init__(self, app):
		from ..nucleo import mods
		self.mods = mods
		super().__init__(app, tr("Mods"), self._ops,
						 intro=tr("Los cambios se aplican al volver a abrir el juego."))

	def _ops(self):
		lista = self.mods.listar()
		if not lista:
			return [Opcion(tr("No hay mods instalados. Se ponen en la carpeta data/mods."), None, tr("Un mod es una carpeta con mapas, misiones, sonidos o armas nuevos. La guía de mods, en Manual y ayuda, explica cómo instalarlos."))]
		return [Opcion(lambda m=m: f"{tr(m['nombre'])}{tr(', {e}').format(e=tr('Activado') if m['activo'] else tr('Desactivado'))}",
					   lambda m=m: self._abrir(m), lambda m=m: tr(str(m.get("descripcion", "")))) for m in lista]

	def _abrir(self, m):
		mods = self.mods
		nombre = tr(str(m.get("nombre", "")))

		def alternar():
			actual = next((x for x in mods.listar() if x["id"] == m["id"]), m)
			mods.activar(m["id"], not actual["activo"])
			self.decir(tr("{n} se activará al reiniciar el juego.").format(n=nombre) if not actual["activo"]
					   else tr("{n} se desactivará al reiniciar el juego.").format(n=nombre))

		def estado():
			actual = next((x for x in mods.listar() if x["id"] == m["id"]), m)
			return tr("Desactivar") if actual["activo"] else tr("Activar")
		info = tr("{n}, versión {v}, de {a}. Licencia: {l}.").format(n=nombre, v=m.get("version", "1.0"), a=tr(str(m.get("autor", tr("autor desconocido")))),
																   l=tr(str(m.get("licencia", tr("sin indicar")))))
		ops = [Opcion(estado, alternar, tr("Activa o desactiva este mod. El cambio se aplica al volver a abrir el juego.")),
			   Opcion(tr("Leer qué trae y cómo está hecho"), lambda: self.app.poner(Dialogo(self.app, nombre, tr(mods.leeme(m)))), tr("Lee el archivo LEEME del mod línea a línea.")),
			   Opcion(tr("Información"), lambda: self.decir(info), tr("Dice la versión, el autor y la licencia del mod."))]
		self.app.poner(Menu(self.app, nombre, ops))


# ====================================================================== partida rápida

def _opciones_frente(app):
	def ops():
		from .pantallas_operaciones import opciones_frente
		return opciones_frente(app)
	return ops


def _abrir_operaciones(app) -> None:
	from .pantallas_operaciones import MenuOperaciones
	app.poner(MenuOperaciones(app))


def _texto_aniversario(app, f: dict) -> str:
	"""1.4.0: «, aniversario: hoy hace 82 años» si la batalla cumple años hoy."""
	if not f.get("aniversario") or not app.cfg.obtener("frente.aniversarios", True):
		return ""
	from ..simulacion import metajuego
	n = metajuego.aniversario(f)
	return tr(", aniversario: hoy hace {n} años").format(n=n) if n is not None else ""


class MenuPartidaRapida(Menu):
	musica = "briefing"

	def __init__(self, app, historicas: bool = False):
		cfg = app.cfg
		fichas = catalogo.fichas()
		self.historicas = historicas
		if historicas:
			fichas = [f for f in fichas if f.get("historico")]
			if cfg.obtener("frente.aniversarios", True):
				from ..simulacion import metajuego
				fichas = metajuego.ordenar(fichas)      # 1.4.0: la batalla que cumple años hoy, la primera

		self.fichas = fichas
		self.mapa = fichas[0]["id"] if fichas else ""
		self.modo = "conquista"
		self.equipo = "A"
		self.bots = cfg.obtener("juego.bots_por_equipo", 12)
		self.dificultad = cfg.obtener("juego.dificultad", "normal")
		self.tickets = cfg.obtener("juego.tickets", 200)
		self.tiempo = 0
		self.escala = 1.0
		self.hora = "dia"
		self.clima = "despejado"
		self.reaparicion = 6.0
		self.permitidos = "todos"
		self.peloton = 3
		self.era = ""
		self.nacion = {"A": "", "B": ""}
		super().__init__(app, tr("Batallas históricas") if historicas else tr("Partida rápida"), self._ops)

	def _ficha(self) -> dict:
		# 1.4.9 (foro): las fichas ya están en self.fichas desde que se abrió el menú; buscarlas en el disco doce veces por
		# tecla hacía que cada flecha tardara casi 50 ms aquí y mucho más en un ordenador lento.
		return next((f for f in self.fichas if f.get("id") == self.mapa), None) or catalogo.ficha(self.mapa) or {}

	def _nombre_equipo(self, eq: str) -> str:
		n = self.nacion.get(eq)
		if n:
			return datos.nacion(n).get("nombre", n)
		return self._ficha().get("equipos", {}).get(eq, {}).get("nombre", eq)

	def _ejercitos(self, eq: str) -> list:
		out = [("", tr("el del mapa: {n}").format(n=self._ficha().get("equipos", {}).get(eq, {}).get("nombre", eq)))]
		for n in (datos.naciones_de_era(self.era) if self.era else [k for k in datos.naciones() if not k.startswith("_")]):
			d = datos.nacion(n)
			out.append((n, tr("{n} ({e})").format(n=d.get('nombre', n), e=tr(datos.eras().get(d.get('era', 'segunda_guerra'), ''))) if not self.era else d.get("nombre", n)))
		return out

	def _poner_era(self, v):
		self.era = v
		for eq in ("A", "B"):
			if self.nacion[eq] and datos.nacion(self.nacion[eq]).get("era") != v and v:
				self.nacion[eq] = ""
		if v:
			# Al elegir una guerra, bandos típicos de esa guerra para empezar.
			lista = datos.naciones_de_era(v)
			defecto = {"segunda_guerra": ("eeuu", "alemania"), "vietnam": ("eeuu_vietnam", "vietnam_norte")}.get(
				v, (lista[0] if lista else "", lista[1] if len(lista) > 1 else (lista[0] if lista else "")))

			self.nacion = {"A": self.nacion["A"] or defecto[0], "B": self.nacion["B"] or defecto[1]}

	def _ops(self):
		fichas = self.fichas
		def ayuda_ejercito(eq):
			return lambda: datos.nacion(self.nacion[eq]).get("descripcion", "") or tr("Las armas y vehículos que dice el mapa.")
		ops = [
			ajuste(tr("Batalla") if self.historicas else tr("Mapa"),
				   [(f["id"], f["nombre"] + (tr(" (tuyo)") if f.get("_usuario") else "") +
					 (tr(", {e}").format(e=tr(datos.eras().get(f.get('guerra', ''), ''))) if f.get("historico") else "") + _texto_aniversario(self.app, f)) for f in fichas],
				   self.mapa, lambda v: setattr(self, "mapa", v), lambda: (catalogo.ficha(self.mapa) or {}).get("descripcion", "")),

			ajuste(tr("Modo"), [("conquista", tr("Conquista")), ("equipos", tr("Combate por equipos"))], self.modo, lambda v: setattr(self, "modo", v),
				   lambda: modos.crear(self.modo).describir(None)),
			ajuste(tr("Guerra"), [("", tr("la del mapa"))] + [(k, tr(v)) for k, v in datos.eras().items()], self.era, self._poner_era,
				   tr("La Segunda Guerra Mundial o la guerra de Vietnam: cambia las armas, los vehículos, los sonidos y los gritos de los dos bandos.")),
			ajuste(tr("Ejército del primer bando"), self._ejercitos("A"), self.nacion["A"], lambda v: self.nacion.__setitem__("A", v), ayuda_ejercito("A")),
			ajuste(tr("Ejército del segundo bando"), self._ejercitos("B"), self.nacion["B"], lambda v: self.nacion.__setitem__("B", v), ayuda_ejercito("B")),
			ajuste(tr("Tu bando"), [("A", self._nombre_equipo("A")), ("B", self._nombre_equipo("B"))], self.equipo, lambda v: setattr(self, "equipo", v),
				   tr("Puedes jugar con cualquiera de los dos bandos. En los mapas de desembarco, el primero ataca desde el mar.")),

			ajuste(tr("Tamaño del mapa"), [(1.0, tr("el de serie")), (1.5, tr("grande, una vez y media")), (2.0, tr("enorme, el doble")),
										   (3.0, tr("gigante, el triple"))], self.escala, lambda v: setattr(self, "escala", v),
				   tr("Más grande: más distancias, más espacio para vehículos y aviones. El mapa se genera de nuevo con su misma semilla.")),
			ajuste(tr("Soldados por equipo"), [(n, str(n)) for n in (2, 4, 6, 8, 10, 12, 14, 16, 20, 24, 32, 40, 48, 64)], self.bots, lambda v: setattr(self, "bots", v),
				   tr("Contándote a ti. 16 por equipo son 32 combatientes; con más de 32 por equipo hace falta un ordenador potente.")),
			ajuste(tr("Tu pelotón"), [(n, tr("{n} soldados contigo").format(n=n) if n else tr("vas solo")) for n in (0, 1, 2, 3, 4, 6, 8, 10, 12)], self.peloton,
				   lambda v: setattr(self, "peloton", v), tr("Los bots de tu escuadra: cumplen tus órdenes con la tecla U.")),
			ajuste(tr("Hora"), [("dia", tr("día")), ("atardecer", tr("atardecer")), ("noche", tr("noche"))], self.hora, lambda v: setattr(self, "hora", v),
				   tr("De noche se ve mucho menos, para ti y para el enemigo: ideal para el sigilo.")),
			ajuste(tr("Tiempo"), [("despejado", tr("despejado")), ("niebla", tr("niebla")), ("lluvia", tr("lluvia")), ("tormenta", tr("tormenta")),
								  ("viento", tr("viento")), ("nieve", tr("nieve")), ("cambiante", tr("cambiante: cambia durante la partida"))], self.clima,
				   lambda v: setattr(self, "clima", v),
				   tr("La niebla quita vista; la lluvia y la tormenta tapan los pasos y los sonidos lejanos; la nieve frena los vehículos. "
					  "Con «cambiante» el tiempo cambia durante la partida y un parte por radio lo avisa antes.")),
			ajuste(tr("Vehículos"), [("todos", tr("todos")), ("sin_aviones", tr("sin aviones")), ("sin_blindados", tr("sin tanques ni blindados")),
									 ("solo_infanteria", tr("ninguno: solo infantería"))], self.permitidos, lambda v: setattr(self, "permitidos", v),
				   tr("Qué vehículos hay en el mapa. Solo infantería es más sencillo de seguir de oído.")),
			ajuste(tr("Tiempo para reaparecer"), [(s, tr("{s} segundos").format(s=s)) for s in (3, 6, 10, 15, 20, 30)], self.reaparicion, lambda v: setattr(self, "reaparicion", float(v)),
				   tr("Los segundos que esperas para volver a aparecer después de caer.")),
			ajuste(tr("Dificultad de los bots"), [("facil", tr("fácil (recluta)")), ("normal", tr("normal (regular)")), ("dificil", tr("difícil (veterano)")), ("elite", tr("élite")), ("personalizado", tr("personalizado (data, datos, ia.json)"))], self.dificultad,
				   lambda v: setattr(self, "dificultad", v), tr("Lo bien que ven, oyen, apuntan y reaccionan los bots enemigos en esta partida.")),
			ajuste(tr("Tickets"), [(n, str(n)) for n in (50, 100, 150, 200, 300, 500)], self.tickets, lambda v: setattr(self, "tickets", v),
				   tr("Los tickets con los que empieza cada equipo: el que se queda sin ninguno pierde.")),
			ajuste(tr("Límite de tiempo"), [(0, tr("sin límite")), (600, tr("10 minutos")), (1200, tr("20 minutos")), (1800, tr("30 minutos"))], self.tiempo,
				   lambda v: setattr(self, "tiempo", v), tr("Si se acaba el tiempo, gana el equipo con más tickets.")),
			Opcion(tr("Empezar"), self._empezar, tr("Empieza la partida con todo lo elegido. Al cargar se dice el mapa y el modo; F1 en la partida dice las teclas.")),
		]
		return ops


	def _empezar(self):
		f = catalogo.ficha(self.mapa)
		if f is None:
			self.decir(tr("No hay mapas."))
			return
		partida.iniciar_local(self.app, f, self.modo, self.bots, self.dificultad, self.tickets, self.equipo, tiempo_limite=self.tiempo, escala=self.escala,
							  hora=self.hora, clima=self.clima, reaparicion=self.reaparicion, permitidos=self.permitidos, peloton=self.peloton,
							  naciones={k: v for k, v in self.nacion.items() if v})



# ====================================================================== misiones
class MenuMisiones(Menu):
	musica = "briefing"

	def __init__(self, app):
		super().__init__(app, tr("Misiones"), self._ops)

	def _ops(self):
		ops = []
		hechas = set(self.app.cfg.obtener("perfil.misiones_hechas", []) or [])
		for m in generador_misiones.listar():
			marca = tr(", cumplida") if m.get("id") in hechas else ""
			pre = tr("Tuya: ") if m.get("_usuario") else ""
			ops.append(Opcion(f"{pre}{m['nombre']}, {m['ficha_mapa'].get('nombre', '')}{marca}", self._abrir(m), m.get("briefing", "")))
		if not ops:
			ops.append(Opcion(tr("No hay misiones. Crea una con el generador de misiones."), None))
		return ops

	def _abrir(self, m):
		return lambda: self.app.poner(MenuMision(self.app, m))


class MenuMision(Menu):
	musica = "briefing"

	def __init__(self, app, mision):
		self.m = mision
		clases = [(c, datos.clases()[c]["nombre"]) for c in datos.orden_clases()]
		self.clase = mision.get("clase_recomendada", "asalto")
		ops = [Opcion(tr("Jugar"), self._jugar, tr("Empieza la misión. En la partida, la K dice el objetivo y Mayúsculas K repite la última instrucción.")),
			   Opcion(tr("Leer el briefing línea a línea"), lambda: app.poner(Dialogo(app, mision["nombre"], mision.get("briefing", "").replace(". ", ".\n"))),
					  tr("La explicación de la misión: qué pasa y qué tienes que hacer. Flechas para leerla línea a línea.")),
			   ajuste(tr("Tu clase al empezar"), clases, self.clase, lambda v: setattr(self, "clase", v),
					  tr("Con qué clase de soldado empiezas: cada una tiene sus armas y su equipo. Puedes cambiarla al reaparecer."))]
		if mision.get("_usuario"):
			ops.append(Opcion(tr("Borrar esta misión"), self._borrar))
		super().__init__(app, mision["nombre"], ops, intro=mision.get("briefing", ""))

	def _jugar(self):
		m = self.m
		partida.iniciar_local(self.app, m["ficha_mapa"], "mision", dificultad=m.get("dificultad", "normal"), equipo=m.get("equipo_jugador", "A"),
							  clase=self.clase, mision=m)

	def _borrar(self):
		def si():
			if generador_misiones.borrar_usuario(self.m):
				self.app.quitar(self)
				self.app.voz.decir(tr("Misión borrada."), True)
		confirmar(self.app, tr("¿Borrar la misión {n}? No se puede deshacer.").format(n=self.m["nombre"]), si)


# ====================================================================== tutoriales
class MenuTutoriales(Menu):
	musica = "entrenamiento"

	def __init__(self, app):
		from . import tutoriales
		hechos = set(app.cfg.obtener("perfil.tutoriales_hechos", []) or [])
		ops = []
		for t in tutoriales.TUTORIALES:
			marca = tr(", hecho") if t["id"] in hechos else ""
			ops.append(Opcion(tutoriales.titulo(t) + marca, self._iniciar(t), tr(t["descripcion"])))
		ops.append(Opcion(tr("Entrenamiento libre en cualquier mapa, sin enemigos"), self._libre, tr("Todos los vehículos y dianas de práctica, sin presión.")))
		super().__init__(app, tr("Entrenamiento y tutoriales"), ops)

	def _iniciar(self, t):
		from . import tutoriales
		return lambda: tutoriales.iniciar(self.app, t)

	def _libre(self):
		fichas = catalogo.fichas()
		m = Menu(self.app, tr("¿En qué mapa?"), [Opcion(f["nombre"], (lambda f=f: partida.iniciar_local(self.app, f, "entrenamiento", bots=0))) for f in fichas])
		self.app.poner(m)


# ====================================================================== multijugador (1.4.0: en pantallas_red.py)
from .pantallas_red import MenuCrearServidor, MenuMultijugador  # noqa: E402,F401


# ====================================================================== opciones
def menu_opciones(app) -> None:
	cfg = app.cfg

	def sub(titulo, ops_f, ayuda=""):
		return Opcion(titulo, lambda: app.poner(Menu(app, titulo, ops_f)), ayuda)

	def poner(clave):
		return lambda v: cfg.poner(clave, v)

	def casilla(texto, clave, ayuda=""):
		return Opcion(texto, lambda: cfg.poner(clave, not cfg.obtener(clave)), ayuda, casilla=lambda: bool(cfg.obtener(clave)))

	def general():
		idiomas = [("auto", tr("Automático, el de Windows: {i}").format(i=i18n.nombre_de(i18n.elegir("auto"))))] + i18n.disponibles()
		return [
			ajuste(tr("Idioma"), idiomas, cfg.obtener("general.idioma", "auto"), _cambiar_idioma(app), tr("Se aplica al volver a abrir el juego.")),
			Opcion(lambda: tr("Tu nombre: {n}").format(n=cfg.obtener("general.nombre_jugador")),
				   lambda: app.poner(EntradaTexto(app, tr("Tu nombre de soldado"), lambda v: v and cfg.poner("general.nombre_jugador", v[:24]), cfg.obtener("general.nombre_jugador"), 24)),
				   tr("El nombre con el que te ven los demás en las partidas en red y en el marcador. Hasta 24 letras. Intro para escribirlo.")),
			ajuste(tr("Cuánto habla el juego"), [("mucho", tr("mucho")), ("normal", tr("normal")), ("poco", tr("poco"))], cfg.obtener("general.detalle_voz"),
				   poner("general.detalle_voz"), tr("Con poco se quitan las explicaciones de teclas y los avisos menores.")),
			ajuste(tr("Ritmo de tu lector de pantalla"), [("lento", tr("lento")), ("normal", tr("normal")), ("rapido", tr("rápido")), ("muy_rapido", tr("muy rápido"))],
				   cfg.obtener("general.ritmo_lector", "rapido"), poner("general.ritmo_lector"),
				   tr("Ponlo como hable tu lector. El juego espera a que acabe un mensaje antes de decir el siguiente: si lo pones más lento que tu lector, te quedas en silencio esperando; si lo pones más rápido, los mensajes se ponen en cola en el lector y no se pierde ninguno. Con la voz de Windows se usa su propia velocidad.")),
			casilla(tr("Usar la voz de Windows aunque haya lector de pantalla"), "general.voz_sapi", tr("Se aplica al volver a abrir el juego.")),
			casilla(tr("Anuncios automáticos (zonas, altura, velocidad, rumbo al girar)"), "juego.anuncios_automaticos",
					tr("El juego dice solo, sin que pulses nada, la zona en la que entras, la altura y la velocidad del avión y el rumbo al dejar de girar. Quítalo si prefieres preguntar tú.")),
			casilla(tr("Decir la posición en los menús, como «3 de 8»"), "general.posicion_menus", tr("Al moverte por un menú se dice en qué posición estás y cuántas opciones hay. Quítalo para que los menús hablen menos.")),
			casilla(tr("Menús cíclicos: tras el último vuelve al primero"), "general.menus_ciclicos", tr("Al pasar del final al principio, o al revés, suena el aviso de borde.")),
			Opcion(tr("Registro anónimo para probadores"), lambda: _alternar_registro_pruebas(app),
				   tr("Para las sesiones de prueba con jugadores: guarda en data, logs, un archivo que empieza por «pruebas» con datos anónimos para mejorar el juego "
					  "(tiempo hasta cada objetivo, caídas, uso del radar y de las ayudas, menús en los que te atascas). No guarda tu nombre ni nada personal "
					  "y no se envía solo: si quieres, lo mandas tú a mano. Desactivado de fábrica."),
				   casilla=lambda: bool(cfg.obtener("general.registro_pruebas", False))),
			Opcion(tr("Abrir la carpeta del registro de pruebas"), lambda: _abrir_carpeta_logs(app),
				   tr("Abre la carpeta data, logs en el explorador de Windows para que puedas copiar o enviar el archivo de pruebas.")),
		]

	def audio():
		packs = [(p["id"], p["nombre"]) for p in banco_sonidos.packs()]
		def volumenes():
			return [
				ajuste(tr("Volumen general"), volumenes_generales(), cfg.obtener("audio.volumen_general"), poner("audio.volumen_general"), tr("El volumen de todo lo que suena en el juego, salvo la voz, que lleva tu lector. Puede pasar del 100 % hasta el 400 % si todo te suena bajo: el limitador de picos evita que se distorsione. En la partida, F7 y F8 lo cambian.")),
				ajuste(tr("Volumen de efectos y armas"), _por_ciento(), cfg.obtener("audio.volumen_efectos"), poner("audio.volumen_efectos"), tr("Disparos, explosiones, impactos y pasos.")),
				ajuste(tr("Volumen de vehículos"), _por_ciento(), cfg.obtener("audio.volumen_vehiculos"), poner("audio.volumen_vehiculos"), tr("Motores de jeeps, tanques, aviones y barcos.")),
				ajuste(tr("Volumen de ambiente"), _por_ciento(), cfg.obtener("audio.volumen_ambiente"), poner("audio.volumen_ambiente"), tr("El fondo de cada lugar: viento, pájaros, olas, batalla lejana. Bájalo si te tapa lo importante.")),
				ajuste(tr("Volumen de las señales de orientación"), _por_ciento(), cfg.obtener("audio.volumen_navegacion"), poner("audio.volumen_navegacion"), tr("Las señales que te orientan: baliza, radar, tono de puntería, sonda y tonos de vuelo.")),
				ajuste(tr("Volumen de los menús"), _por_ciento(), cfg.obtener("audio.volumen_interfaz"), poner("audio.volumen_interfaz"), tr("Los sonidos al moverte por los menús y los avisos de la partida, como banderas y objetivos.")),
				ajuste(tr("Volumen de la música"), _por_ciento(), cfg.obtener("audio.volumen_musica"), lambda v: (cfg.poner("audio.volumen_musica", v), app.musica.poner_volumen(v)),
				   tr("La música de los menús y de la partida. En la partida, F5 y F6 la cambian y F4 la quita.")),
				Opcion(tr("Restablecer volúmenes accesibles"), lambda: _volumenes_accesibles(app),
					   tr("Pone unos volúmenes pensados para oír bien lo importante: efectos algo bajos, ambiente y música bajos, señales y alertas al máximo, ducking alto y limitador activado.")),
			]
		return [
			sub(tr("Volúmenes"), volumenes, tr("El volumen de cada tipo de sonido por separado: general, efectos, vehículos, ambiente, señales, menús y música.")),
			sub(tr("Mezcla, oídos y propagación"), lambda: _opciones_mezcla(app),
				tr("Qué se aparta cuando suena lo importante, el limitador de picos, el ajuste de cada oído, el sonido que rodea las paredes y la supresión.")),
			sub(tr("Realismo del sonido 3D"), lambda: _opciones_realismo(app),
				tr("Doppler, agudos que se pierden con la distancia, eco según el sitio, cabina y blindaje, ambientes en su sitio, fauna, balas que pasan, explosiones por capas, detalles de armas y vehículos, perfil de mezcla y modo escucha. Cada cosa se puede quitar por separado.")),
			sub(tr("Seguimiento de cabeza (OpenTrack)"), lambda: _opciones_cabeza(app),
				tr("Girar la cabeza de verdad para que el sonido gire con ella, con una webcam y el programa libre OpenTrack o con auriculares con giróscopo. Desactivado de fábrica.")),
			casilla(tr("Música"), "audio.musica_activa", tr("Activa o quita la música de los menús y de la partida. La música cambia según lo que pasa: calma, tensión o combate.")),
			ajuste(tr("Pack de sonidos"), packs, cfg.obtener("audio.pack_sonidos"), _cambiar_pack(app),
				   tr("Los packs están en data, sonidos, packs. Lo que un pack no trae suena con los de serie.")),
			ajuste(tr("Motor de sonido"), [("auto", tr("automático")), ("openal", tr("envolvente binaural con OpenAL")), ("estereo", tr("estéreo sencillo"))],
				   cfg.obtener("audio.motor"), poner("audio.motor"), tr("El envolvente distingue delante y detrás con auriculares. Se aplica al volver a abrir el juego.")),
			casilla(tr("HRTF binaural"), "audio.hrtf", tr("Desactívalo si usas altavoces. Se aplica al volver a abrir el juego.")),
			Opcion(lambda: tr("Tipo de cabeza (HRTF): {h}").format(h=nombre_hrtf(app.motor.hrtf_actual()) if app.motor.hrtf_actual() else tr("no disponible") + ": " + app.motor.motivo_hrtf()),
				   lambda: app.poner(MenuHRTF(app)),
				   tr("Cada persona oye la dirección de forma distinta según la forma de su cabeza y sus orejas. Aquí eliges entre ocho perfiles: escuchas un sonido que da la vuelta a tu cabeza con cada uno y te quedas con el que mejor te sitúa delante y detrás. Se cambia al momento, sin volver a abrir el juego.")),
			casilla(tr("Bajar los efectos mientras habla la voz"), "audio.atenuar_al_hablar", tr("Mientras habla la voz, los disparos, motores y el ambiente bajan un poco para que la entiendas bien.")),
			casilla(tr("Sonidos tapados por paredes y relieve"), "audio.oclusion", tr("Lo que está detrás de una pared o de una colina suena más apagado, como en la realidad. Ayuda a saber si hay algo en medio.")),
			casilla(tr("Decir también de dónde vienen los disparos"), "audio.apoyo_verbal_direccion", tr("Apoyo verbal para quien no distingue bien la dirección de los sonidos.")),
			casilla(tr("Sonido mono"), "audio.mono", tr("Para quien oye por un solo oído: todo suena por los dos lados.")),
			casilla(tr("Voces grabadas de radio, gritos y mando"), "audio.voces", tr("Los mensajes de radio, los gritos de los soldados y las órdenes del mando con voces grabadas. Sin ellas, lo dice la voz del juego.")),
			casilla(tr("Leer también con el lector los mensajes de radio grabados"), "audio.leer_radio", tr("Además de oír la voz grabada, el lector lee el mensaje de radio: útil si no se entiende bien o usas braille.")),
			ajuste(tr("Cuánto bajan los efectos mientras habla la voz"), [(v / 100, f"{v} %") for v in (0, 25, 50, 75, 90)], cfg.obtener("audio.atenuacion_voz", 0.5),
				   poner("audio.atenuacion_voz"), tr("Cuánto bajan los efectos mientras habla la voz, si está activado bajarlos. 90 % casi los silencia.")),
			ajuste(tr("Equilibrio entre los oídos"), [(-1.0, tr("todo a la izquierda")), (-0.5, tr("más a la izquierda")), (0.0, tr("centrado")), (0.5, tr("más a la derecha")),
													  (1.0, tr("todo a la derecha"))], cfg.obtener("audio.balance", 0.0), poner("audio.balance"),
				   tr("Para quien oye peor por un oído: desplaza los sonidos hacia el otro.")),
			ajuste(tr("Ecualización"), [("plana", tr("plana")), ("realzar_agudos", tr("realzar los agudos")), ("suavizar_agudos", tr("suavizar los agudos"))],
				   cfg.obtener("audio.ecualizacion", "plana"), poner("audio.ecualizacion"), tr("Realzar los agudos ayuda con la pérdida de audición en los agudos. Se aplica al momento.")),
			ajuste(tr("Cuánto se realzan o suavizan los agudos"), [(v, tr("{v} decibelios").format(v=v)) for v in (2, 4, 6, 8, 10, 12)], cfg.obtener("audio.realce_db", 6.0),
				   poner("audio.realce_db"), tr("La fuerza de la ecualización: cuántos decibelios se suben o se bajan los agudos.")),
			ajuste(tr("Rango dinámico"), [("completo", tr("completo: máximo realismo")), ("normal", tr("normal")), ("reducido", tr("reducido: lo flojo se oye más")),
										 ("nocturno", tr("nocturno: nada muy fuerte"))], cfg.obtener("audio.rango_dinamico", "normal"), poner("audio.rango_dinamico"), tr("La diferencia entre lo flojo y lo fuerte. Reducido hace que lo flojo se oiga más; nocturno, que nada suene muy fuerte para jugar de noche.")),
			ajuste(tr("Con sonido mono, marcar el lado de las amenazas"), [("nada", tr("no")), ("tono", tr("con un tono: agudo a la derecha, grave a la izquierda")),
																		   ("voz", tr("diciendo izquierda o derecha"))], cfg.obtener("audio.lado_en_mono", "tono"), poner("audio.lado_en_mono"), tr("Con sonido mono no se sabe de qué lado viene algo: un tono agudo o grave, o la voz, lo marcan en los avisos de amenaza.")),
			ajuste(tr("Alcance del sonido"), [("realista", tr("realista")), ("normal", tr("normal")), ("lejos", tr("lejos"))],
				   cfg.obtener("audio.alcance", "normal"), poner("audio.alcance"),
				   tr("Desde qué distancia se oyen bien los disparos, las explosiones y los vehículos. Realista: el sonido cae como en la vida real y el combate lejano se oye muy bajo. Normal, la de fábrica: se oye desde más lejos y baja más despacio, sin perder la sensación de distancia. Lejos: casi todo el combate se oye fuerte.")),
			ajuste(tr("Salida del sonido 3D"), [("auto", tr("automática")), ("directa", tr("directa por OpenAL")), ("juego", tr("a través del juego"))],
				   cfg.obtener("audio.salida_3d", "auto"), poner("audio.salida_3d"),
				   tr("Cómo llega el sonido envolvente a tus auriculares. Automática: directa, y si Windows no deja sacar estéreo (auriculares de juego USB 7.1, SteelSeries Sonar y parecidos) el juego calcula el sonido binaural por su cuenta y lo entrega a Windows. A través del juego: siempre así; funciona con cualquier dispositivo. Directa: como antes. Se aplica al volver a abrir el juego.")),
			casilla(tr("Tomas distintas en cada disparo"), "audio.tomas_variadas_armas",
					tr("Desactivado, cada arma suena siempre igual, con un cambio de tono casi imperceptible, y la reconoces por el oído. Activado, alterna varios tiros de la misma grabación: más variado, pero cada disparo suena algo distinto.")),
			casilla(tr("Retraso del sonido con la distancia"), "audio.retraso_por_distancia", tr("Lo lejano llega más tarde, como en la realidad: un cañón a un kilómetro se oye tres segundos después.")),
			casilla(tr("Oír dónde pega tu bala aunque caiga lejos"), "audio.impactos_lejanos_propios",
					tr("Tus balas que pegan en el suelo, en una pared o en un vehículo lejos de ti se oyen desde donde pegan, hasta 500 metros: así sabes si te quedas corto, te pasas o te desvías. Si aciertas a un enemigo suena el acierto.")),
			casilla(tr("Simplificar la mezcla en combate"), "audio.simplificar_mezcla", tr("En combate bajan el ambiente y la música para oír lo importante.")),
			ajuste(tr("Volumen de las alertas (granadas, balas, daño)"), _por_ciento(), cfg.obtener("audio.volumen_alertas", 1.0), poner("audio.volumen_alertas"), tr("El volumen de los sonidos de peligro: granada a tus pies, balas que pasan cerca y daño recibido.")),
			Opcion(tr("Motor en uso: ") + f"{app.motor.nombre}" + (tr(", binaural") if app.motor.binaural else ""), None,
				   tr("Solo informa: el motor de sonido que está funcionando ahora y si da sonido envolvente binaural.")),
		]

	def juego():
		return [
			ajuste(tr("Dificultad por defecto"), [("facil", tr("fácil (recluta)")), ("normal", tr("normal (regular)")), ("dificil", tr("difícil (veterano)")), ("elite", tr("élite")), ("personalizado", tr("personalizado (data, datos, ia.json)"))], cfg.obtener("juego.dificultad"), poner("juego.dificultad"),
				   tr("Lo bien que ven, oyen, apuntan y reaccionan los enemigos en la partida rápida y las batallas. Las misiones traen la suya. Personalizado usa lo que pongas en data, datos, ia.json.")),
			ajuste(tr("Ayuda de puntería"), [(0, tr("ninguna")), (1, tr("tono guía")), (2, tr("tono y elegir blanco con Tab y T")), (3, tr("además, la mira sigue al blanco al disparar"))],
				   cfg.obtener("juego.asistencia_punteria"), poner("juego.asistencia_punteria"), tr("Solo ayuda con enemigos que tu equipo ve de verdad.")),
			casilla(tr("El tabulador solo elige enemigos a tiro de tu arma"), "juego.tab_solo_a_tiro",
					tr("Si lo marcas, Tab solo pasa por los enemigos a los que llega el arma que llevas en la mano: una pistola, los de menos de cien metros; un fusil de tirador, muchos más. Si hay enemigos a la vista pero ninguno a tiro, te lo dice con el alcance de tu arma.")),
			casilla(tr("Correr por defecto (Mayúsculas para andar)"), "juego.correr_por_defecto", tr("Si lo marcas, siempre corres y Mayúsculas te hace andar. Correr hace más ruido.")),
			ajuste(tr("Radar de contactos (N)"), [("completo", tr("enemigos a la vista y compañeros")), ("aliados", tr("solo compañeros")), ("no", tr("desactivado"))],
				   cfg.obtener("juego.radar", "completo"), poner("juego.radar"), tr("Para más realismo, sin radar de enemigos: solo lo que oyes.")),

			ajuste(tr("Velocidad del juego"), [(0.5, tr("la mitad: para aprender")), (0.75, tr("tres cuartos")), (1.0, tr("normal"))],
				   cfg.obtener("juego.velocidad_juego", 1.0), poner("juego.velocidad_juego"), tr("Solo en las partidas sin conexión: todo pasa más despacio.")),
			casilla(tr("Invertir el cabeceo del avión (flecha arriba baja el morro)"), "juego.invertir_cabeceo_avion", tr("Como en los simuladores: flecha arriba baja el morro y flecha abajo lo sube.")),
			ajuste(tr("Velocidad de giro"), [(v, tr("{v} grados por segundo").format(v=v)) for v in (45, 60, 90, 120, 150, 180, 240)], cfg.obtener("juego.velocidad_giro"),
				   poner("juego.velocidad_giro"), tr("Lo deprisa que giras al mantener las flechas izquierda y derecha. Más lento es más preciso.")),
			ajuste(tr("Soldados por equipo por defecto"), [(n, str(n)) for n in (4, 8, 12, 16, 20, 24, 32)], cfg.obtener("juego.bots_por_equipo"), poner("juego.bots_por_equipo"), tr("Cuántos soldados tiene cada bando en la partida rápida si no eliges otra cosa. Más soldados, más ruido y más caos.")),
			ajuste(tr("Tickets por defecto"), [(n, str(n)) for n in (100, 150, 200, 300, 500)], cfg.obtener("juego.tickets"), poner("juego.tickets"), tr("Los tickets con los que empieza cada equipo: más tickets, partidas más largas.")),
			casilla(tr("Fuego amigo"), "juego.fuego_amigo", tr("Si lo marcas, tus disparos y granadas también hieren a tus compañeros. Más realista y más difícil.")),
			ajuste(tr("Asistencia de navegación"), [(0, tr("solo consultas")), (1, tr("además, Control más V te encara hacia el siguiente tramo")),
												   (2, tr("además, la baliza pita más rápido si vas bien encarado")), (3, tr("además, la baliza se pone sola hacia el objetivo"))],
				   cfg.obtener("juego.asistencia_navegacion", 1), poner("juego.asistencia_navegacion"), tr("Cuánto te ayuda la baliza a llegar: de solo responder a tus consultas a ponerse sola hacia el objetivo.")),
			casilla(tr("Disparo automático con el blanco fijado (ayuda de puntería 2 o 3)"), "juego.disparo_automatico", tr("Con la ayuda de puntería 2 o 3, dispara solo cuando el blanco elegido está en la mira.")),
			ajuste(tr("Margen para dar el blanco por fijado"), [(v, tr("{v} grados").format(v=v)) for v in (1.0, 2.5, 4.0, 6.0, 8.0)], cfg.obtener("juego.punteria_cono", 2.5),
				   poner("juego.punteria_cono"), tr("Cuántos grados de error se aceptan para dar el blanco por fijado y que suene la señal de disparar. Más grados, más fácil.")),
			ajuste(tr("Fuerza con que la mira sigue al blanco (nivel 3)"), [(v / 100, f"{v} %") for v in (25, 50, 75, 100)], cfg.obtener("juego.punteria_fuerza", 0.5),
				   poner("juego.punteria_fuerza"), tr("Con la ayuda de puntería 3, cuánto corrige la mira hacia el blanco al disparar.")),
			ajuste(tr("Pausa automática sin conexión"), [("no", tr("no: solo con Escape")), ("menus", tr("al abrir menús")),
														 ("menus_y_eventos", tr("al abrir menús y con cada objetivo nuevo"))], cfg.obtener("juego.pausa_automatica", "menus"),
				   poner("juego.pausa_automatica"), tr("Sin conexión, la partida se para sola al abrir un menú y, si quieres, con cada objetivo nuevo hasta que pulses una tecla.")),
			ajuste(tr("Daño que recibes"), [(0.0, tr("ninguno")), (0.25, "25 %"), (0.5, "50 %"), (0.75, "75 %"), (1.0, "100 %"), (1.5, "150 %")],
				   cfg.obtener("juego.daño_jugador"), poner("juego.daño_jugador"), tr("Una ayuda para aprender sin presión.")),
			casilla(tr("Retirar las ayudas cuando mejoras"), "juego.retirar_ayudas",
					tr("Cuando ganas varias partidas seguidas, haces muchas bajas o dejas de caerte, algunas ayudas se desactivan solas y la voz lo avisa, por ejemplo "
					   "la recarga automática. Las reglas están en data, datos, aprendizaje.json.")),
			Opcion(tr("Volver a activar las ayudas retiradas"), lambda: _reactivar_ayudas(app),
				   tr("Vuelve a poner como estaban las ayudas que se desactivaron solas al mejorar. Pregunta antes.")),
		]

	def actualizaciones():
		return [
			casilla(tr("Buscar actualizaciones al abrir el juego"), "general.comprobar_actualizaciones", tr("Al abrir el juego mira si hay una versión nueva y te pregunta antes de instalarla.")),
			ajuste(tr("Buscar en"), [("servidor", tr("el servidor del juego")), ("github", "GitHub"), ("ambas", tr("el servidor y GitHub (gana la más nueva)")),
									 ("personalizada", tr("una dirección personalizada"))], cfg.obtener("general.fuente_actualizaciones", "servidor"),
				   poner("general.fuente_actualizaciones"), tr("Con las dos, si una falla se usa la otra. Todas las versiones van firmadas: solo se instala lo que firma el autor.")),
			Opcion(lambda: tr("Dirección personalizada: {u}").format(u=cfg.obtener("general.url_actualizaciones") or tr("ninguna")),
				   lambda: app.poner(EntradaTexto(app, tr("Dirección https del version.json (vacía para la de serie)"),
												  lambda v: cfg.poner("general.url_actualizaciones", v), cfg.obtener("general.url_actualizaciones"), 300)),
				   tr("Solo con «una dirección personalizada»: la dirección https de un version.json. Intro para escribirla.")),
			Opcion(tr("Buscar ahora"), lambda: buscar_actualizaciones(app, manual=True), tr("Mira ahora si hay una versión nueva. Si la hay, te pregunta antes de descargarla.")),
		]

	def fabrica():
		confirmar(app, tr("¿Volver a las opciones de fábrica? Tu perfil se conserva."), lambda: (cfg.de_fabrica(), app.aplicar_volumenes(), app.voz.decir(tr("Opciones de fábrica."), True)))

	def avisos():
		return [
			ajuste(tr("Recordar el objetivo"), [(0, tr("nunca"))] + [(m, tr("cada {m} minutos").format(m=m) if m > 1 else tr("cada minuto")) for m in (1, 2, 3, 5, 10)],
				   cfg.obtener("avisos.recordar_objetivo", 0), poner("avisos.recordar_objetivo"), tr("Repite el objetivo si no ha cambiado en ese tiempo.")),
			ajuste(tr("Dar una pista si llevas un rato sin avanzar"), [(0, tr("nunca"))] + [(m, tr("a los {m} minutos").format(m=m) if m > 1 else tr("al minuto")) for m in (1, 2, 3, 5, 10)],
				   cfg.obtener("avisos.pistas_contextuales", 3), poner("avisos.pistas_contextuales"),
				   tr("Si en ese tiempo no cumples un objetivo, no te acercas a él ni capturas nada, la voz te da una pista según lo que pasa, por ejemplo "
					  "«Pon la baliza con la B y sigue el pitido». En la partida, Mayúsculas O pide una pista cuando quieras y Mayúsculas K repite la última instrucción.")),
			casilla(tr("Avisar al empezar el último cargador"), "avisos.municion_baja", tr("La voz dice «Último cargador» cuando ya no te queda munición de reserva.")),
			casilla(tr("Decir quién sube a tu vehículo"), "avisos.ocupantes_vehiculo",
					tr("Cuando alguien sube a tu vehículo o se baja, la voz dice quién y a qué asiento: así sabes si tu escuadra ya está dentro.")),
			casilla(tr("Decir si tu blanco está a tiro"), "avisos.a_tiro",
					tr("Al elegir blanco con Tabulador se dice si tu arma llega hasta él, y la voz avisa cuando entra o sale de su alcance. Fuera de alcance el tono de puntería suena más grave.")),
			ajuste(tr("Avisar de la vida al bajar de"), [([50, 25], "50 y 25"), ([75, 50, 25], "75, 50 y 25"), ([30], "30"), ([], tr("nunca"))],
				   cfg.obtener("avisos.umbrales_vida", [50, 25]), poner("avisos.umbrales_vida"), tr("La voz avisa al bajar tu vida de esos valores.")),
			ajuste(tr("Sugerir un descanso"), [(0, tr("nunca")), (30, tr("cada media hora")), (45, tr("cada 45 minutos")), (60, tr("cada hora")), (90, tr("cada hora y media"))],
				   cfg.obtener("avisos.descanso", 0), poner("avisos.descanso"), tr("Te sugiere descansar cada cierto tiempo de juego. Escape pausa la partida.")),
			casilla(tr("Contenido suave: sin quejidos ni sonidos crudos"), "general.contenido_suave", tr("Quita los quejidos, los gritos de dolor y los sonidos más crudos. Pensado para niños o para quien lo prefiera.")),
			ajuste(tr("Tiempo mínimo entre avisos"), [(v, tr("{v} segundos").format(v=v)) for v in (0.5, 1.0, 2.0, 3.0, 5.0, 10.0)], cfg.obtener("avisos.intervalo_minimo", 2.0),
				   poner("avisos.intervalo_minimo"), tr("Lo menos que pasa entre dos avisos automáticos. Más tiempo, menos avisos seguidos; los peligros se dicen siempre.")),
			ajuste(tr("Explicaciones de teclas"), [("frecuentes", tr("siempre")), ("a_veces", tr("la primera vez")), ("no", tr("nunca"))], cfg.obtener("avisos.pistas", "a_veces"),
				   poner("avisos.pistas"), tr("Las frases que te explican qué tecla usar en cada momento, por ejemplo al subir a un vehículo.")),
			casilla(tr("Lenguaje sencillo: avisos más cortos"), "avisos.lenguaje_sencillo", tr("Los avisos dicen solo su primera frase, la importante.")),
			ajuste(tr("Radar automático"), [(0, tr("nunca")), (10, tr("cada 10 segundos")), (20, tr("cada 20 segundos")), (30, tr("cada 30 segundos")), (60, tr("cada minuto"))],
				   cfg.obtener("avisos.radar_periodico", 0), poner("avisos.radar_periodico"), tr("El radar (N) se lanza solo cada cierto tiempo, sin que lo pidas.")),
			ajuste(tr("Distancias en"), [("metros", tr("metros")), ("pasos", tr("pasos"))], cfg.obtener("avisos.unidades", "metros"), poner("avisos.unidades"), tr("Las distancias se dicen en metros o en pasos, de unos 75 centímetros.")),
			ajuste(tr("Cómo se dicen las direcciones"), [("reloj", tr("como un reloj: a las 3")), ("lados", tr("delante, a la derecha, detrás...")),
														 ("grados", tr("en grados: 40 grados a la derecha")), ("cardinal", tr("con los puntos cardinales"))],
				   cfg.obtener("avisos.formato_direccion", "reloj"), poner("avisos.formato_direccion"), tr("Cómo se dice hacia dónde está algo: como las horas de un reloj, con palabras, en grados o con los puntos cardinales.")),
			casilla(tr("Distancias exactas (si no: cerca, media distancia, lejos)"), "juego.distancias_exactas", tr("Si lo quitas, las distancias se dicen con palabras: cerca, media distancia o lejos.")),
			ajuste(tr("Línea braille"), [("todo", tr("todo")), ("breve", tr("solo lo esencial de cada mensaje")), ("importante", tr("solo lo importante"))],
				   cfg.obtener("avisos.braille", "todo"), poner("avisos.braille"), tr("Qué se manda a la línea braille: todo, lo esencial de cada mensaje o solo lo que interrumpe.")),
			ajuste(tr("Repetir la opción del menú si no tocas nada"), [(0, tr("nunca")), (10, tr("a los 10 segundos")), (20, tr("a los 20 segundos")), (40, tr("a los 40 segundos"))],
				   cfg.obtener("avisos.repetir_inactivo", 0), poner("avisos.repetir_inactivo"),
				   tr("Si te quedas un rato sin pulsar nada en un menú, se vuelve a decir dónde estás. Útil si te distraes o la voz se corta.")),
		]


	def orientacion_y_combate():
		niveles = [("breve", tr("breve")), ("normal", tr("normal")), ("detallado", tr("detallado"))]
		ejemplos = {"radio": (tr("Necesito un médico."), tr("Radio, cabo Ruiz: Necesito un médico."), tr("Radio, cabo Ruiz: Necesito un médico. A las 3, 40 metros.")),
					"objetivos": (tr("B perdida."), tr("El enemigo ha capturado B."), tr("El enemigo ha capturado B, granja de Saint-Lô, a las 2, 200 metros.")),
					"combate": (tr("(solo el sonido)"), tr("Te han visto, en las misiones de sigilo."), tr("Te han visto, delante a la derecha.")),
					"orientacion": (tr("Dónde estoy: solo el lugar."), tr("Dónde estoy: el lugar, la bandera más cercana y el frente."), tr("Además, el bastón dice lo que tienes delante."))}

		def verbo(canal):
			def f(v):
				d = dict(cfg.obtener("avisos.verbosidad", {}) or {})
				d[canal] = v
				cfg.poner("avisos.verbosidad", d)
				ej = ejemplos[canal][[n for n, _ in niveles].index(v)]
				app.voz.decir(tr("Ejemplo: {e}").format(e=ej), False, 2)       # vista previa de cómo sonará
			return f
		verb = cfg.obtener("avisos.verbosidad", {}) or {}
		nombres = {"radio": tr("Detalle de la radio"), "objetivos": tr("Detalle de banderas y objetivos"), "combate": tr("Detalle de los avisos de combate"),
				   "orientacion": tr("Detalle de la orientación")}
		return [
			casilla(tr("Decir el nombre de la zona al entrar"), "orientacion.zonas_al_entrar",
					tr("Al entrar en un pueblo, una cota o una playa con nombre suena un aviso y se dice su nombre. Mayúsculas+L describe la zona.")),
			casilla(tr("Aviso de bordes peligrosos"), "orientacion.bordes",
					tr("Un roce grave que sube al acercarte a un desnivel fuerte o a agua profunda, antes de llegar al borde. La protección contra caídas, en Juego y ayudas, además te frena.")),
			casilla(tr("Avisos de aquí se puede"), "orientacion.se_puede",
					tr("Un doble pitido suave y una frase junto a un muro bajo que se puede saltar, una alambrada o una buena cobertura.")),
			ajuste(tr("Alcance del radar"), [(v, tr("{m} metros").format(m=v)) for v in (100, 200, 400, 800, 1500)], cfg.obtener("orientacion.radar_alcance", 400),
				   poner("orientacion.radar_alcance"), tr("Hasta dónde llega el radar (N). Control+N es el radar solo de enemigos; Alt+N, el de vehículos libres, banderas y objetivos.")),
			ajuste(tr("Contactos que dice el radar"), [(v, str(v)) for v in (3, 5, 7, 10, 15)], cfg.obtener("orientacion.radar_maximo", 7), poner("orientacion.radar_maximo"),
				   tr("Cuántos contactos dice como mucho cada barrido. Menos es más rápido de escuchar.")),
			ajuste(tr("Qué incluye el radar"), [(["enemigos", "aliados", "vehiculos", "objetivos"], tr("todo")), (["enemigos", "aliados"], tr("soldados")),
												 (["enemigos"], tr("solo enemigos")), (["enemigos", "objetivos"], tr("enemigos y objetivos"))],
				   cfg.obtener("orientacion.radar_categorias", ["enemigos", "aliados", "vehiculos", "objetivos"]), poner("orientacion.radar_categorias"),
				   tr("Las categorías del radar normal (N).")),
			ajuste(tr("Alcance del bastón"), [(v, tr("{m} metros").format(m=v)) for v in (4.0, 6.0, 8.0, 12.0, 20.0)], cfg.obtener("orientacion.baston_alcance", 8.0),
				   poner("orientacion.baston_alcance"), tr("El bastón (Alt+Q) barre de izquierda a derecha: golpe seco para muros, chasquido para setos y alambradas, soplo para libre, tono que cae para agua o desnivel.")),
			ajuste(tr("Alcance del escáner direccional"), [(v, tr("{m} metros").format(m=v)) for v in (20.0, 40.0, 80.0, 150.0)], cfg.obtener("orientacion.escaner_alcance", 40.0),
				   poner("orientacion.escaner_alcance"), tr("El escáner direccional (Control+Q) apunta con las flechas sin girarte; arriba y abajo cambian el alcance.")),
			casilla(tr("Aviso de te han visto"), "combate.te_han_visto",
					tr("Un soplo tenso desde el lado de quien te ha visto. En las misiones de sigilo, también lo dice la voz.")),
			casilla(tr("Aviso de te apuntan"), "combate.te_apuntan",
					tr("Un pitido fino y lejano desde donde un tirador, un cañón o un antiaéreo te está apuntando. Un servidor puede desactivarlo en sus reglas.")),
			casilla(tr("¡Cuerpo a tierra! ante la artillería"), "combate.cuerpo_a_tierra",
					tr("La voz avisa si un proyectil de artillería, un mortero o una bomba va a caer a menos de 25 metros, con tiempo para tumbarte (Z).")),
			casilla(tr("Sonido al perder el blanco fijado"), "combate.perder_fijacion", tr("Dos notas que bajan cuando el blanco elegido sale de la mira.")),
			casilla(tr("Tono de distancia al blanco"), "combate.tono_distancia",
					tr("Con un blanco elegido (Tab), un tono corto que se repite más deprisa y más agudo cuanto más cerca está.")),
			casilla(tr("Pasar al siguiente blanco al abatir el actual"), "combate.siguiente_blanco", tr("Tras una baja, la ayuda de puntería elige sola el siguiente enemigo a la vista.")),
			ajuste(tr("Cuando caes, decir"), [("completa", tr("quién, con qué, a qué distancia y desde dónde")), ("breve", tr("solo quién")), ("no", tr("solo que has caído"))],
				   cfg.obtener("combate.narrar_muerte", "completa"), poner("combate.narrar_muerte"),
				   tr("La narración de la muerte enseña de dónde vino el peligro. Control+M la repite.")),
			casilla(tr("Heridas: hemorragia, vendaje y heridos graves"), "combate.heridas",
					tr("Los balazos hacen sangrar hasta que te vendas (Control+F, quieto tres segundos). Un golpe mortal de bala te deja herido grave unos segundos: "
					   "un médico puede levantarte y cualquiera puede arrastrarte a cubierto con usar. Sin heridas, se muere al momento. Se aplica en la partida siguiente.")),
			ajuste(tr("Tiempo que aguanta un herido grave"), [(v, tr("{s} segundos").format(s=v)) for v in (10, 15, 25, 40, 60)], cfg.obtener("combate.segundos_herido", 25),
				   poner("combate.segundos_herido"), tr("Cuánto tiempo hay para levantar o arrastrar a un herido grave antes de que muera.")),
			casilla(tr("Prisioneros de guerra"), "combate.prisioneros", tr("Un enemigo con la moral por los suelos, herido o solo, y con uno de los tuyos cerca, puede rendirse: tira el arma y levanta las manos. Acércate y pulsa E para hacerlo prisionero; cuenta como una baja de su bando. Los ejércitos que cargan a la bayoneta hasta el final no se rinden.")),
			casilla(tr("Los enemigos buscan a los mandos"), "combate.buscan_mandos", tr("El enemigo apunta primero a los jefes de escuadra y a los de más rango: tú siempre mandas tu escuadra, y cuanto más rango tengas por tu experiencia, más te buscan. Es más realista y más difícil. Se aplica en la partida siguiente.")),
			casilla(tr("Reparación realista"), "combate.reparacion_realista", tr("Con la caja de herramientas, cada pieza rota lleva su trabajo manteniendo la llave: las orugas 8 segundos, las ruedas 5, el motor 10 y la torreta 7, y cada una suena distinta. El casco se repara a un tercio de la velocidad. Se aplica en la partida siguiente.")),
		] + [ajuste(nombres[c], niveles, verb.get(c, "normal"), verbo(c), tr("Breve: solo lo esencial. Normal: la frase completa. Detallado: además, dónde. Al cambiarlo se oye un ejemplo."))
			 for c in ("radio", "objetivos", "combate", "orientacion")]

	def enemigo():
		return [

			ajuste(tr("Rapidez de reacción del enemigo"), [(3.0, tr("muy lenta")), (2.0, tr("lenta")), (1.5, tr("algo lenta")), (1.0, tr("la de la dificultad")),
														  (0.8, tr("rápida")), (0.6, tr("muy rápida"))], cfg.obtener("ia.reaccion", 1.0), poner("ia.reaccion"),
				   tr("Multiplica lo que tarda el enemigo en reaccionar y en darse cuenta de que estás ahí. Solo sin conexión.")),
			ajuste(tr("Puntería del enemigo"), [(0.25, tr("muy mala")), (0.5, tr("mala")), (0.75, tr("algo peor")), (1.0, tr("la de la dificultad")), (1.25, tr("mejor")),
											   (1.5, tr("mucho mejor"))], cfg.obtener("ia.precision", 1.0), poner("ia.precision"), tr("Multiplica lo bien que apunta el enemigo. Solo sin conexión.")),
			ajuste(tr("Agresividad del enemigo"), [(0.5, tr("prudente")), (0.75, tr("algo prudente")), (1.0, tr("la de su ejército")), (1.25, tr("agresiva")),
												  (1.5, tr("muy agresiva"))], cfg.obtener("ia.agresividad", 1.0), poner("ia.agresividad"), tr("Si el enemigo avanza y ataca más o se queda a cubierto. Solo sin conexión.")),
			casilla(tr("Dificultad adaptativa"), "ia.adaptativa",
					tr("El enemigo apunta y reacciona un poco peor si caes mucho y un poco mejor si ganas con facilidad, siempre dentro de los límites de data, datos, "
					   "ia.json, sección ajuste_dinamico. Cada cambio se anuncia y el nivel se guarda para la partida siguiente. Solo sin conexión.")),
			casilla(tr("El enemigo puede rodearte y flanquear"), "ia.flanqueo", tr("Si lo quitas, el enemigo solo ataca de frente y es más fácil saber por dónde viene.")),
			Opcion(tr("Los niveles y la doctrina de cada ejército están en data, datos, ia.json"), None,
				   tr("Solo informa: los números de cada dificultad y la forma de combatir de cada ejército se pueden cambiar a mano en ese archivo o con el editor.")),
		]

	def controles():
		alt = cfg.obtener("controles.alternar", []) or []

		def alternar(accion):
			def f():
				lista = cfg.obtener("controles.alternar", []) or []
				lista = [x for x in lista if x != accion] if accion in lista else lista + [accion]
				cfg.poner("controles.alternar", lista)
			return f
		del alt
		return [
			casilla(tr("Avance automático: una pulsación para avanzar y otra para parar"), "controles.avance_automatico", tr("No hace falta mantener la W: una pulsación empieza a avanzar y otra para.")),
			Opcion(tr("Correr con una pulsación en vez de mantener"), alternar("correr"), tr("Una pulsación de Mayúsculas empieza a correr y otra para, sin mantenerla."), casilla=lambda: "correr" in (cfg.obtener("controles.alternar", []) or [])),
			Opcion(tr("Disparar con una pulsación en vez de mantener"), alternar("disparar"), tr("Una pulsación de Espacio empieza a disparar y otra para, sin mantenerla."), casilla=lambda: "disparar" in (cfg.obtener("controles.alternar", []) or [])),
			ajuste(tr("Ignorar pulsaciones repetidas sin querer"), [(0, tr("no")), (150, "150 ms"), (250, "250 ms"), (350, "350 ms"), (500, "500 ms")],
				   cfg.obtener("controles.antirrebote_ms", 0), poner("controles.antirrebote_ms"), tr("Para el temblor: la misma tecla dentro de ese tiempo no cuenta.")),
			ajuste(tr("Tiempo que hay que mantener una tecla para que cuente"), [(0, tr("nada")), (80, "80 ms"), (150, "150 ms"), (250, "250 ms"), (400, "400 ms")],
				   cfg.obtener("controles.retardo_aceptacion_ms", 0), poner("controles.retardo_aceptacion_ms"), tr("Una tecla tiene que estar pulsada al menos ese tiempo para contar. Evita pulsaciones sin querer al rozar el teclado.")),
			ajuste(tr("Repetición de teclas: espera"), [(v, f"{v} ms") for v in (250, 400, 600, 800, 1000, 1500)], cfg.obtener("controles.repeticion_retardo_ms", 400),
				   poner("controles.repeticion_retardo_ms"), tr("Al mantener una tecla en los menús, cuánto tarda en empezar a repetirse.")),
			ajuste(tr("Repetición de teclas: ritmo"), [(v, f"{v} ms") for v in (30, 45, 80, 120, 200, 300)], cfg.obtener("controles.repeticion_intervalo_ms", 45),
				   poner("controles.repeticion_intervalo_ms"), tr("Al mantener una tecla, cada cuánto se repite. Más tiempo, más despacio.")),
			casilla(tr("Modificadores pegajosos: Mayúsculas, Control y Alt se pulsan y se sueltan antes de la tecla"), "controles.modificadores_pegajosos", tr("Para jugar con una mano: pulsas y sueltas Mayúsculas, Control o Alt y se aplica a la siguiente tecla.")),
			casilla(tr("Flechas reenviadas por el lector de pantalla"), "controles.flechas_lector", tr("JAWS no deja las flechas pulsadas dentro del juego: las manda pulsadas y soltadas una y otra vez, y así no se gira. Con JAWS el juego ya lo arregla solo; marca esta casilla si te pasa lo mismo con otro lector. Mientras mantienes la flecha, giras; al soltarla, paras.")),
			ajuste(tr("Esquema de teclado"), [("completo", tr("completo")), ("mano_derecha", tr("mano derecha: teclado numérico")),
											  ("mano_izquierda", tr("mano izquierda: alrededor de W A S D")), ("sencillo", tr("sencillo: el acento abre la lista de acciones"))],
				   cfg.obtener("controles.esquema_teclado", "completo"), poner("controles.esquema_teclado"),
				   tr("Dónde están las teclas de la partida. Con una mano, las importantes se juntan en un lado; el sencillo abre con el acento una lista de todas las acciones.")),
			ajuste(tr("Confirmar reaparecer"), [("doble", tr("pulsando dos veces")), ("menu", tr("con una pregunta"))], cfg.obtener("controles.confirmar_peligrosas", "doble"),
				   poner("controles.confirmar_peligrosas"), tr("Cómo se confirma abandonar el cuerpo con F11: pulsando dos veces o con una pregunta de sí o no.")),
			casilla(tr("Protección contra caídas y agua profunda"), "juego.proteccion_caidas", tr("A pie, no te deja bajar un desnivel peligroso ni entrar en agua profunda sin insistir: vuelve a pulsar la tecla para pasar.")),
			casilla(tr("Recoger la munición de los caídos al pasar"), "juego.recogida_automatica", tr("Al pasar junto al equipo de un caído recoges su munición sin pulsar nada.")),
			casilla(tr("Sonido del equipo de los caídos"), "juego.sonido_equipo_caidos", tr("El equipo de los caídos que hay a menos de 25 metros suena cada 3 segundos, para encontrarlo de oído. El radar y la baliza lo siguen encontrando aunque lo quites.")),
			casilla(tr("Recargar solo"), "juego.recarga_automatica", tr("Recargas solo cuando queda poco en el cargador y no estás disparando.")),
			casilla(tr("Cambiar de arma solo al quedarte sin munición"), "juego.cambio_arma_automatico", tr("Al agotar la munición de un arma pasas solo a la siguiente que tenga.")),
		]

	def pantalla():
		return [
			ajuste(tr("Tamaño de la letra"), [(t, str(t)) for t in (20, 30, 40, 48, 60, 72, 96, 120)], cfg.obtener("pantalla.tamano_letra", 30), poner("pantalla.tamano_letra"), tr("El tamaño de las letras en la ventana del juego, para quien ve algo.")),
			ajuste(tr("Colores"), [("normal", tr("normales")), ("alto", tr("alto contraste")), ("amarillo_negro", tr("amarillo sobre negro")), ("invertido", tr("negro sobre blanco"))],
				   cfg.obtener("pantalla.contraste", "normal"), poner("pantalla.contraste"), tr("Los colores de la ventana: alto contraste, amarillo sobre negro o negro sobre blanco.")),
			casilla(tr("Pantalla completa"), "pantalla.completa", tr("La ventana ocupa toda la pantalla.")),
			casilla(tr("Escribir en pantalla lo que dice la voz"), "pantalla.subtitulos", tr("Muestra en grande el último mensaje de la voz.")),
			casilla(tr("Flechas grandes hacia los sonidos importantes"), "pantalla.indicador_sonidos", tr("Para quien ve algo y oye poco: una flecha y una palabra grandes señalan de dónde viene un disparo o un peligro.")),
			casilla(tr("Mapa sencillo de alto contraste en la partida"), "pantalla.mapa_visual", tr("Dibuja un mapa con las banderas, los enemigos a la vista y tu flecha, en colores fuertes.")),
			casilla(tr("Sin destellos ni parpadeos"), "pantalla.sin_destellos", tr("Nada parpadea ni destella en la ventana.")),
			ajuste(tr("Tono de las señales de orientación"), [(0.6, tr("muy grave")), (0.75, tr("grave")), (0.9, tr("algo grave")), (1.0, tr("normal")), (1.2, tr("agudo"))],
				   cfg.obtener("audio.tono_senales", 1.0), poner("audio.tono_senales"), tr("Más grave si pierdes audición en los agudos.")),
		]

	ops = [Opcion(lambda: tr("Perfil de jugador: {p}").format(p=_nombre_perfil(cfg)), lambda: app.poner(MenuPerfiles(app)),
				  tr("Un conjunto de opciones pensado para ti: primera vez, ciego con experiencia, realismo total, baja visión, audición reducida, una mano...")),
		   Opcion(tr("Asistente de configuración inicial"), lambda: _abrir_asistente(app),
				  tr("Vuelve a abrir el asistente de la primera vez: idioma, perfil, sonido, voz, ayudas y controles, paso a paso y con F1 en cada opción.")),
		   sub(tr("General"), general, tr("Idioma, tu nombre, cuánto habla el juego, la voz y cómo se comportan los menús.")),
		   sub(tr("Sonido y música"), audio, tr("Volúmenes, música, pack de sonidos, sonido envolvente, ecualización y ayudas para quien oye por un oído.")),
		   sub(tr("Juego y ayudas"), juego, tr("Dificultad, ayudas de puntería y de navegación, velocidad del juego y valores por defecto de las partidas.")),
		   sub(tr("Avisos"), avisos, tr("Qué avisos da el juego y cómo: objetivo, vida, munición, pistas, direcciones, distancias y braille.")), sub(tr("Orientación y combate"), orientacion_y_combate, tr("Zonas, bordes, radar, bastón y escáner, y los avisos de combate.")), sub(tr("El enemigo"), enemigo, tr("La reacción, la puntería y la agresividad del enemigo, y la dificultad adaptativa. Solo sin conexión.")), sub(tr("Mando, logística y clima"), _opciones_frente(app), tr("Comandante, bots comandantes, camiones y obras, destrucción, clima cambiante, campeón, secretos y aniversarios.")),
		   sub(tr("Controles y automatismos"), controles, tr("Para jugar con una mano o con temblor: pulsaciones en vez de mantener, repetición de teclas, esquemas y automatismos.")), sub(tr("Pantalla"), pantalla, tr("Para quien ve algo: tamaño de letra, colores, subtítulos y mapa sencillo.")),


		   Opcion(tr("Red y comunidad"), lambda: app.poner(Menu(app, tr("Red y comunidad"), lambda: __import__("juego.interfaz.pantallas_red", fromlist=["x"]).opciones_red(app))),
				  tr("Chat de voz y de texto, micrófono, voces de cada canal, jugadores silenciados, listado de servidores y repeticiones.")),
		   Opcion(tr("Teclas"), lambda: app.poner(MenuTeclas(app)), tr("Todas las teclas de la partida: cámbialas y comprueba que no chocan.")),
		   Opcion(tr("Mando"), lambda: app.poner(MenuMando(app)), tr("El mando: botones de cada situación, palancas, gatillos y vibración.")),
		   sub(tr("Actualizaciones"), actualizaciones, tr("Buscar versiones nuevas al abrir el juego y desde dónde.")),
		   Opcion(tr("Volver a las opciones de fábrica"), fabrica, tr("Pone todas las opciones como venían. Tu perfil con estadísticas y medallas se conserva. Pregunta antes."))]
	app.poner(Menu(app, tr("Opciones"), ops))


def _abrir_asistente(app) -> None:
	from .pantallas_aprender import abrir_asistente
	abrir_asistente(app)


def _reactivar_ayudas(app) -> None:
	from .pantallas_aprender import reactivar_ayudas
	reactivar_ayudas(app)


def _alternar_registro_pruebas(app) -> None:
	from ..nucleo import registro_pruebas
	activo = not app.cfg.obtener("general.registro_pruebas", False)
	app.cfg.poner("general.registro_pruebas", activo)
	registro_pruebas.activar(activo)
	app.voz.decir(tr("Registro para probadores activado. El archivo está en data, logs.") if activo else tr("Registro para probadores desactivado."), False)


def _abrir_carpeta_logs(app) -> None:
	import os
	carpeta = rutas.logs()
	try:
		if app.pruebas:
			app.voz.decir(str(carpeta), True)
			return
		os.startfile(str(carpeta))
		app.voz.decir(tr("Abriendo la carpeta de los registros."), True)
	except Exception:
		app.fallo("abrir la carpeta de los registros")


# ---------------------------------------------------------------------- mezcla y audio técnico (1.4.0)
def _volumenes_accesibles(app) -> None:
	"""El botón «Restablecer volúmenes accesibles» del mezclador: los valores de data/datos/mezcla.json."""
	from ..audio import mezcla
	for clave, valor in mezcla.volumenes_accesibles().items():
		app.cfg.poner(clave, valor)
	if getattr(app, "musica", None) is not None:
		app.musica.poner_volumen(float(app.cfg.obtener("audio.volumen_musica", 0.25)))
	app.aplicar_volumenes()
	app.voz.decir(tr("Volúmenes accesibles puestos."), True)


def _db_oido(v: float) -> str:
	if v == 0:
		return tr("sin cambio")
	return (tr("más {v} decibelios") if v > 0 else tr("menos {v} decibelios")).format(v=abs(int(v)))


def _opciones_mezcla(app) -> list:
	cfg = app.cfg

	def poner(clave):
		return lambda v: cfg.poner(clave, v)

	def casilla(texto, clave, ayuda):
		return Opcion(texto, lambda: cfg.poner(clave, not cfg.obtener(clave)), ayuda, casilla=lambda: bool(cfg.obtener(clave)))
	agudos = [(float(v), _db_oido(v)) for v in (-12, -9, -6, -3, 0, 3, 6, 9, 12)]
	ganancia = [(float(v), _db_oido(v)) for v in (-12, -9, -6, -3, 0, 3, 6)]
	return [
		ajuste(tr("Apartar lo menos importante cuando suena lo crítico"), [(0.0, tr("nada")), (0.25, tr("poco")), (0.5, tr("medio")), (0.75, tr("bastante")), (1.0, tr("mucho"))],
			   cfg.obtener("audio.mezcla_ducking", 0.75), poner("audio.mezcla_ducking"),
			   tr("Orden de importancia: la voz y los avisos de peligro, después las voces de radio y el chat de voz, los disparos y explosiones cercanos, los vehículos y por último el ambiente y la música. Cuando suena algo importante, lo de menos importancia baja esto. Las señales de orientación nunca bajan.")),
		casilla(tr("Limitador de picos"), "audio.mezcla_limitador",
				tr("Evita que la suma de muchos disparos y explosiones sature y distorsione: baja un instante el conjunto lo justo. La voz, los avisos y las señales no bajan. Recomendado.")),
		casilla(tr("Sonido que rodea las paredes"), "audio.propagacion",
				tr("Un disparo detrás de una esquina o dentro de una casa se oye llegar por la puerta o por la esquina, no a través de la pared. Necesita «Sonidos tapados por paredes y relieve». Quítalo si prefieres oír la dirección en línea recta.")),
		ajuste(tr("Supresión: el sonido se cierra cuando te pasan balas cerca"), [(0.0, tr("desactivada")), (0.25, tr("poca")), (0.5, tr("media")), (0.75, tr("bastante")), (1.0, tr("mucha"))],
			   cfg.obtener("audio.supresion_intensidad", 0.6), poner("audio.supresion_intensidad"),
			   tr("Bajo fuego, los disparos y el ambiente se apagan y se oyen tu respiración y tu latido. Da sensación de peligro, pero tapa información: desactívala si oyes con dificultad. La voz, los avisos y las señales nunca se cierran.")),
		ajuste(tr("Agudos del oído izquierdo"), agudos, float(cfg.obtener("audio.eq_izquierdo_db", 0.0)), poner("audio.eq_izquierdo_db"),
			   tr("Para quien oye distinto por cada oído: realza (más) o suaviza (menos) los agudos de lo que suena a tu izquierda. Se suma a la ecualización general. Con auriculares y sonido envolvente se reparte según el lado de cada sonido.")),
		ajuste(tr("Agudos del oído derecho"), agudos, float(cfg.obtener("audio.eq_derecho_db", 0.0)), poner("audio.eq_derecho_db"),
			   tr("Lo mismo para el oído derecho: más realza los agudos, menos los suaviza.")),
		ajuste(tr("Volumen del oído izquierdo"), ganancia, float(cfg.obtener("audio.ganancia_izquierda_db", 0.0)), poner("audio.ganancia_izquierda_db"),
			   tr("Sube o baja lo que suena por el oído izquierdo. A diferencia del equilibrio, no mueve los sonidos de sitio.")),
		ajuste(tr("Volumen del oído derecho"), ganancia, float(cfg.obtener("audio.ganancia_derecha_db", 0.0)), poner("audio.ganancia_derecha_db"),
			   tr("Sube o baja lo que suena por el oído derecho. A diferencia del equilibrio, no mueve los sonidos de sitio.")),
		ajuste(tr("Realce de detrás"), [(0.0, tr("sin realce")), (0.25, tr("suave")), (0.5, tr("medio")), (0.8, tr("fuerte"))],
			   float(cfg.obtener("audio.realce_detras", 0.5)), poner("audio.realce_detras"),
			   tr("Lo que suena a tu espalda llega más apagado, con menos agudos, como pasa con la oreja de verdad. Ayuda mucho a distinguir delante y detrás, que con auriculares se confunden fácilmente. Si aun así te cuesta, súbelo; si lo de detrás te suena demasiado sordo, bájalo.")),
		ajuste(tr("Realce de arriba y abajo"), [(0.0, tr("sin realce")), (0.03, tr("suave")), (0.06, tr("fuerte"))],
			   float(cfg.obtener("audio.realce_altura", 0.03)), poner("audio.realce_altura"),
			   tr("Lo que está por encima de ti suena una pizca más agudo y lo que está por debajo, más grave: un avión sobre tu cabeza o un enemigo en el piso de abajo. El sonido envolvente apenas marca la altura con muchos auriculares; esto la hace notar. El cambio es tan pequeño que cada arma se sigue reconociendo.")),
		Opcion(lambda: tr("Tipo de cabeza (HRTF): {h}").format(h=nombre_hrtf(app.motor.hrtf_actual()) if app.motor.hrtf_actual() else tr("no disponible") + ": " + app.motor.motivo_hrtf()),
			   lambda: app.poner(MenuHRTF(app)),
			   tr("El perfil de cabeza con que se calcula el sonido envolvente. Ábrelo para escuchar cada uno dando la vuelta a tu cabeza y quedarte con el que mejor te sitúa delante y detrás.")),
	]


def _opciones_realismo(app) -> list:
	"""1.4.9: el realismo del sonido 3D, cada parte con su casilla y su ayuda."""
	cfg = app.cfg

	def poner(clave):
		return lambda v: cfg.poner(clave, v)

	def casilla(texto, clave, ayuda):
		return Opcion(texto, lambda: cfg.poner(clave, not cfg.obtener(clave)), ayuda, casilla=lambda: bool(cfg.obtener(clave)))
	tecla = app.teclado.texto_teclas("escuchar") if "escuchar" in app.teclado.acciones else ""
	return [
		ajuste(tr("Perfil de mezcla"), [("tactico", tr("táctico: máxima claridad")), ("realista", tr("realista: contraste dinámico")),
										("cintas", tr("cintas de guerra: compresión y saturación"))],
			   cfg.obtener("audio.perfil_mezcla", "tactico"), poner("audio.perfil_mezcla"),
			   tr("Táctico, el de fábrica: todo se oye claro, pensado para jugar. Realista: una explosión grande cercana o un cañonazo empujan un instante todo lo demás hacia abajo, como el oído de verdad, con mucho contraste entre el silencio y el estruendo. Cintas de guerra: como una grabación de época, con compresión que acerca lo flojo y una saturación suave en los picos. La voz, los avisos y las señales de orientación no cambian con ningún perfil.")),
		casilla(tr("Efecto Doppler"), "audio.doppler",
				tr("El tono de lo que se mueve deprisa sube mientras se acerca y baja al alejarse, como en la realidad: un caza que pasa rozando, un obús que cae, un jeep que te adelanta o una bala que rebota. Te dice de oído si algo viene hacia ti o se va.")),
		casilla(tr("Los agudos se pierden con la distancia"), "audio.absorcion_aire",
				tr("El aire se come los agudos poco a poco: un fusil a 20 metros suena seco y cortante, a 200 pierde el brillo y a un kilómetro es un golpe grave. Con lluvia, niebla o nieve se pierden antes. El disparo cercano se funde con el lejano sin el salto brusco que había a los 350 metros.")),
		casilla(tr("El oído sigue la mira y el avión (cabeceo y alabeo)"), "audio.orientacion_3d",
				tr("Al mirar arriba, lo que tienes encima pasa a sonar delante; al alabear un caza, el horizonte se inclina en tus oídos. Quítalo si prefieres que el sonido gire solo con el rumbo.")),
		casilla(tr("Eco realista según el sitio"), "audio.reverb_realista",
				tr("Cada sonido tiene el eco del lugar donde suena: un disparo dentro de una iglesia retumba como en la iglesia aunque tú estés fuera, y al cruzar una puerta el eco cambia con un fundido suave en vez de un corte. Dentro de un tanque o de un avión, el eco corto y metálico de la cabina. Las primeras reflexiones llegan del lado de la pared cercana.")),
		casilla(tr("Ecos de las paredes cercanas"), "audio.ecos_paredes",
				tr("Tus pasos, tus disparos, el chasquido del bastón (Alt+Q) y las voces de al lado vuelven desde las paredes que tienes a menos de 15 metros, con un retraso de milésimas y más o menos apagados según el material: notas una pared al pasar junto a ella, un callejón estrecho, el techo de una sala o el tablero de un puente, y una puerta abierta es un hueco del que no vuelve nada. Es la ecolocalización que usan muchas personas ciegas.")),
		Opcion(lambda: tr("Eco grabado en lugares reales (convolución): {e}").format(e=_estado_convolucion(app)),
			   lambda: app.cfg.poner("audio.convolucion", not app.cfg.obtener("audio.convolucion", True)),
			   tr("En vez del eco calculado, el eco grabado de verdad en una iglesia, un búnker, un túnel, un bosque o un interior metálico, si el juego trae esas grabaciones (respuestas al impulso) en la carpeta data, sonidos, ir. Donde no hay grabación, o si tu equipo no lo permite, se usa el eco calculado de siempre."),
			   casilla=lambda: bool(app.cfg.obtener("audio.convolucion", True))),
		casilla(tr("Cabina y blindaje"), "audio.cabina",
				tr("Dentro de un tanque, de un blindado o de la cabina cerrada de un avión, lo de fuera llega más bajo y apagado a través del metal, como en la realidad. Si vas en un puesto expuesto, como la ametralladora del techo, se oye todo. La voz, los avisos y las señales de orientación nunca se apagan.")),
		casilla(tr("Fuentes grandes y bocas de fuego que apuntan"), "audio.fuentes_grandes",
				tr("Un incendio, el motor de un tanque, un portaaviones o la orilla del mar ocupan espacio en vez de ser un punto. Un disparo suena más fuerte y agresivo si el arma te apunta que si dispara hacia otro lado, y un grito de espaldas suena más apagado.")),
		casilla(tr("Lo que tapa depende del material"), "audio.oclusion_materiales",
				tr("Un seto o un árbol casi no tapan; una pared de madera deja pasar los graves y algo de los medios; el ladrillo y la piedra, solo los graves; el hormigón y una colina, casi nada. Necesita «Sonidos tapados por paredes y relieve».")),
		casilla(tr("Ambientes en su sitio del mundo"), "audio.ambientes_anclados",
				tr("El oleaje suena en la orilla de verdad, las hojas arriba en las copas, la batalla lejana desde donde se combate y la lluvia según dónde estés: al raso, bajo los árboles, en el tejado si estás dentro o en el metal si vas en un vehículo. Las camas de ambiente estéreo se quedan quietas al girarte, sin girar contigo.")),
		casilla(tr("Fauna que se calla con los disparos"), "audio.fauna",
				tr("Pájaros de día, grillos de noche y cigarras en Vietnam, a tu alrededor. Cuando hay disparos o explosiones cerca se callan de golpe durante 20 o 30 segundos y vuelven poco a poco: ese silencio te avisa.")),
		casilla(tr("Balas que pasan: chasquido o silbido"), "audio.balistica",
				tr("Una bala supersónica de fusil o ametralladora que pasa cerca da un chasquido seco justo por donde pasa, a tu izquierda, a tu derecha o por encima, y el estampido del arma llega después desde donde disparan: por la diferencia sabes de dónde y a qué distancia te tiran. Las subsónicas, de pistola o subfusil, silban al cruzar.")),
		casilla(tr("Explosiones por capas"), "audio.explosiones_capas",
				tr("Una explosión cercana ya no es un solo sonido: el golpe grave de la onda, la detonación, la metralla silbando alrededor y la tierra y los cascotes que caen después, también sobre el tejado si estás dentro. Los vehículos que arden hacen estallar su munición a ratos durante 10 a 20 segundos.")),
		casilla(tr("Detalles de las armas"), "audio.detalles_armas",
				tr("Las ametralladoras suenan a su cadencia exacta, sin el ritmo irregular de antes; las últimas balas del cargador tienen un timbre metálico para que notes que se acaba; el cañón de una ametralladora de nido sisea cuando se calienta, y más si llueve; y los casquillos suenan distinto en piedra, metal, madera, tierra, nieve o barro.")),
		casilla(tr("Detalles de los vehículos"), "audio.detalles_vehiculos",
				tr("El giro de la torreta suena según lo deprisa que gira; un motor muy dañado tose y petardea; pilotando, el aire sobre el fuselaje sube con la velocidad y el avión traquetea al acercarse a la pérdida, antes de que suene la alarma.")),
		casilla(tr("Pasos en barro, ropa y cuerpo a tierra"), "audio.foley",
				tr("Con barro o con lluvia, los pasos en tierra y hierba chapotean; la ropa y el equipo rozan al echar a correr, al girar deprisa y al cambiar de arma; y tirarse cuerpo a tierra suena distinto en hierba, nieve, barro o piedra.")),
		casilla(tr("Conmoción tras una explosión muy cercana"), "audio.conmocion",
				tr("Si estalla algo grande a pocos metros, el oído se apaga unos segundos, como un zumbido sordo, y vuelve poco a poco. La voz, los avisos y las señales de orientación no se apagan nunca. Quítalo si te molesta perder información.")),
		casilla(tr("Pitido en los oídos tras la explosión"), "audio.acufeno",
				tr("Además de la conmoción, un pitido agudo y muy suave que se apaga en dos o tres segundos. Desactivado de fábrica: a algunas personas los tonos agudos les molestan o les hacen daño.")),
		Opcion(tr("Modo escucha: tecla {t}").format(t=tecla or tr("sin tecla")), None,
			   tr("En la partida, mantén esta tecla quieto y agachado o cuerpo a tierra: contienes la respiración, el ambiente y el combate lejano bajan y los pasos, recargas y roces cercanos suben y se oyen más nítidos. Con el mando, ponlo en un botón en Opciones, Mando, Botones a pie; se mantiene igual que la tecla.")),
	]


def _estado_convolucion(app) -> str:
	"""Qué eco grabado hay disponible (para decirlo en la opción)."""
	from ..audio import motor as motor_audio
	m = app.motor
	if not getattr(m, "ext", {}).get("convolucion"):
		return tr("no disponible con este motor de sonido")
	irs = motor_audio.buscar_irs()
	if not irs:
		return tr("sin grabaciones instaladas, se usa el eco calculado")
	nombres = {"iglesia": tr("iglesia"), "hormigon": tr("búnker"), "tunel": tr("túnel"), "bosque": tr("bosque"), "metal": tr("interior metálico")}
	return ", ".join(nombres.get(t, t) for t in irs)


def _opciones_cabeza(app) -> list:
	"""1.4.9: seguimiento de cabeza con OpenTrack (UDP)."""
	cfg = app.cfg
	from ..audio import seguimiento_cabeza

	def estado():
		seg = seguimiento_cabeza.seguidor()
		if not cfg.obtener("audio.seguimiento_cabeza", False) or seg is None:
			return tr("Estado: desactivado.")
		if seg.error:
			return tr("Estado: no se puede escuchar en el puerto {p}: {e}").format(p=seg.puerto, e=seg.error)
		if seg.activo():
			y, p, r = seg.angulos()
			return tr("Estado: recibiendo. Giro {y} grados, cabeceo {p}, inclinación {r}.").format(y=round(y), p=round(p), r=round(r))
		return tr("Estado: esperando datos de OpenTrack en el puerto {p}.").format(p=seg.puerto)

	return [
		Opcion(tr("Seguimiento de cabeza (OpenTrack)"), lambda: cfg.poner("audio.seguimiento_cabeza", not cfg.obtener("audio.seguimiento_cabeza", False)),
			   tr("Con OpenTrack, un programa libre y gratuito, giras la cabeza de verdad y el sonido del juego gira con ella: solo el oído, sin mover el arma ni el soldado. Es lo que mejor resuelve la confusión entre delante y detrás: al girar un poco la cabeza sabes al momento si un sonido está delante o detrás. Sirve una webcam corriente (en OpenTrack, el rastreador «neuralnet tracker») o unos auriculares con giróscopo y su programa puente. En OpenTrack, elige la salida «UDP over network», pon la dirección 127.0.0.1 y el puerto de aquí abajo, pulsa Start y mira al frente para centrar. Si no llega nada el juego no espera ni se para: el oído se queda recto. Desactivado de fábrica."),
			   casilla=lambda: bool(cfg.obtener("audio.seguimiento_cabeza", False))),
		ajuste(tr("Puerto de OpenTrack"), [(v, str(v)) for v in (4242, 4243, 4244, 5005, 6000)], int(cfg.obtener("audio.cabeza_puerto", 4242)),
			   lambda v: cfg.poner("audio.cabeza_puerto", v),
			   tr("El puerto en el que el juego escucha a OpenTrack, en este mismo ordenador. Tiene que ser el mismo que pongas en OpenTrack, en la salida «UDP over network». El de fábrica, 4242, es el de OpenTrack. Se aplica al momento.")),
		Opcion(tr("Invertir el giro de la cabeza"), lambda: cfg.poner("audio.cabeza_invertir", not cfg.obtener("audio.cabeza_invertir", False)),
			   tr("Si al girar la cabeza a la derecha los sonidos se mueven hacia el lado equivocado, márcalo."),
			   casilla=lambda: bool(cfg.obtener("audio.cabeza_invertir", False))),
		Opcion(lambda: estado(), None, tr("Solo informa: si llegan datos de OpenTrack y los ángulos que recibe el juego. Pulsa Intro o muévete por el menú para volver a leerlo.")),
	]


def nombre_hrtf(nombre: str) -> str:
	"""Nombre para decir de un HRTF de OpenAL Soft."""
	conocidos = {"Built-In HRTF": tr("predeterminado, medido en una persona (SADIE II)"),
				 "Frente Sonoro cabeza pequena": tr("cabeza pequeña, modelo calculado"),
				 "Frente Sonoro cabeza mediana": tr("cabeza mediana, modelo calculado"),
				 "Frente Sonoro cabeza grande": tr("cabeza grande, modelo calculado")}
	return conocidos.get(nombre, nombre)


def _nombre_perfil(cfg) -> str:
	from ..nucleo import perfiles
	ident = cfg.obtener("general.perfil_activo", "personalizado")
	return next((p["nombre"] for p in perfiles.listar() if p["id"] == ident), tr("Personalizado"))


class MenuPerfiles(Menu):
	"""Elegir el perfil de jugador y, después, los complementos (mano, mando adaptativo, un oído...)."""

	def __init__(self, app, primera_vez: bool = False, al_terminar=None):
		from ..nucleo import perfiles
		self.perfiles = perfiles
		self.primera_vez = primera_vez
		self.al_terminar = al_terminar
		intro = tr("¿Cómo quieres jugar? Elige el perfil que más se parezca a ti: cambia muchas opciones a la vez y luego puedes ajustar cada una. "
				   "Las flechas recorren los perfiles y F1 dice qué hace cada uno.") if primera_vez else ""
		super().__init__(app, tr("Perfil de jugador"), self._ops, intro=intro, al_escape=self._salir)

	def _salir(self):
		self.cerrar()
		if self.al_terminar:
			self.al_terminar()

	def _ops(self):
		from .pantallas_aprender import ayuda_perfil
		ops = [Opcion(p["nombre"], lambda p=p: self._elegido(p), ayuda_perfil(p)) for p in self.perfiles.listar()]
		return ops

	def _elegido(self, p):
		extras: list = []
		comps = self.perfiles.complementos()

		def aplicar():
			n = self.perfiles.aplicar(self.app.cfg, p["id"], extras)
			self.app.aplicar_volumenes()
			self.app.voz.decir(tr("Perfil {p} aplicado: {n} opciones cambiadas. Puedes ajustar cada una en Opciones.").format(p=p["nombre"], n=n), True)
			self.app.quitar(self.app.pila[-1])
			self.cerrar()
			if self.al_terminar:
				self.al_terminar()

		def alternar(c):
			return lambda: extras.remove(c["id"]) if c["id"] in extras else extras.append(c["id"])
		from .pantallas_aprender import ayuda_complemento
		ops = [Opcion(c["nombre"], alternar(c), ayuda_complemento(c), casilla=lambda c=c: c["id"] in extras) for c in comps]
		ops.append(Opcion(tr("Aplicar el perfil {p}").format(p=p["nombre"]), aplicar,
						  tr("Pone a la vez todas las opciones del perfil y de los complementos marcados. No toca tu idioma, tu nombre, tus teclas ni tus "
							 "estadísticas. Luego puedes ajustar cada opción en Opciones.")))
		self.app.poner(Menu(self.app, tr("Complementos para {p}").format(p=p["nombre"]), ops,
							intro=tr("Marca lo que necesites además del perfil (con Intro) y elige Aplicar."),
							ayuda=tr("Los complementos se suman al perfil: marca con Intro los que necesites y elige Aplicar. Escape vuelve a la lista de perfiles.")))


def _cambiar_idioma(app):

	def f(v):
		app.cfg.poner("general.idioma", v)
		# Se aplica ya (foro en inglés, 1.4.7: tras cambiarlo seguían saliendo menús en español hasta reiniciar). Lo que
		# ya estaba abierto se rehace al volver a él; algún texto cargado al arrancar puede esperar a reabrir el juego.
		i18n.cargar(v)
		try:
			from ..mundo import catalogo
			catalogo._generar_cache.cache_clear()
		except Exception:
			pass
		app.voz.decir(tr("Idioma cambiado. Algunos textos cambiarán del todo al volver a abrir el juego."), False)
	return f


def _cambiar_pack(app):
	def f(v):
		# 1.4.9: el pack se carga en segundo plano (App._revisar_sonidos): el menú sigue respondiendo y la voz avisa
		# al empezar, cada 25 % y al acabar.
		app.cfg.poner("audio.pack_sonidos", v)
	return f


class MenuMando(Menu):
	"""Opciones del mando y asignación de botones por contexto."""

	def __init__(self, app):
		from .mando import NOMENCLATURAS
		cfg = app.cfg
		self.md = app.mando

		def casilla(texto, clave, ayuda=""):
			return Opcion(texto, lambda: cfg.poner(clave, not cfg.obtener(clave)), ayuda, casilla=lambda: bool(cfg.obtener(clave)))
		ops = [
			Opcion(lambda: tr("Mando conectado: {n}").format(n=self.md.nombre) if self.md.control is not None else tr("No hay ningún mando conectado."), None,
				   tr("Conecta un mando de Xbox, PlayStation, Nintendo o compatible en cualquier momento.")),
			casilla(tr("Usar el mando"), "mando.activo", tr("Si lo quitas, el juego no hace caso al mando aunque esté conectado.")),
			ajuste(tr("Nombres de los botones"), [(k, tr(v)) for k, v in NOMENCLATURAS], cfg.obtener("mando.nombres"), lambda v: cfg.poner("mando.nombres", v),
				   tr("Cómo se dicen los botones: según el mando que tengas, como en Xbox, PlayStation o Nintendo, o por su posición.")),
			ajuste(tr("Zona muerta de las palancas"), [(v / 100, f"{v} %") for v in range(5, 45, 5)], cfg.obtener("mando.zona_muerta"), lambda v: cfg.poner("mando.zona_muerta", v),
				   tr("Cuánto hay que mover la palanca para que cuente. Súbelo si tu personaje se mueve solo.")),
			ajuste(tr("Sensibilidad de giro y puntería"), [(v / 100, f"{v} %") for v in (50, 75, 100, 125, 150, 200)], cfg.obtener("mando.sensibilidad"),
				   lambda v: cfg.poner("mando.sensibilidad", v), tr("Lo deprisa que giras y apuntas con la palanca derecha.")),
			casilla(tr("Invertir el eje vertical de la mira"), "mando.invertir_y", tr("Palanca derecha arriba baja la mira, como en los simuladores.")),
			casilla(tr("Invertir la palanca del avión (hacia delante baja el morro)"), "mando.invertir_avion",
					tr("Como en los simuladores de vuelo: palanca izquierda hacia delante baja el morro y hacia atrás lo sube. Sin marcar, hacia delante "
					   "lo sube. Es aparte de la opción de las flechas del teclado.")),
			casilla(tr("Al elegir blanco con la cruceta, encararlo"), "mando.encarar_al_elegir",
					tr("Con el teclado eliges el blanco con el Tabulador y lo encaras con la T. Con el mando, cruceta arriba elige el "
					   "siguiente enemigo a la vista y, con esta casilla marcada, te gira hacia él y sube o baja la mira a su altura; "
					   "solo te queda disparar. Si no hay ningún blanco, la mira vuelve a la horizontal.")),
			casilla(tr("Vibración"), "mando.vibracion", tr("El mando vibra al recibir daño o con explosiones cercanas.")),
			casilla(tr("Vibración como aviso: granada, disparos, daño, vida baja y banderas"), "mando.vibracion_avisos", tr("Patrones de vibración distintos para una granada cerca, disparos, daño, vida baja y banderas.")),
			casilla(tr("Vibración direccional: vibra más el lado de la amenaza"), "mando.vibracion_direccional", tr("El motor del lado de donde viene la amenaza vibra más fuerte.")),
			casilla(tr("Vibración del entorno: balas que rozan, rebotes, onda expansiva y tanques cerca"), "mando.vibracion_entorno",
					tr("Además de la vibración de siempre, el mando vibra cuando una bala te roza (más por el lado por el que pasa), cuando un proyectil rebota en tu blindaje, con la onda expansiva de una explosión, en los baches y choques de tu vehículo, cuando tu avión traquetea antes de entrar en pérdida y con un temblor grave cuando un tanque enemigo se acerca a menos de 50 metros.")),
			ajuste(tr("Fuerza de la vibración"), [(v / 100, f"{v} %") for v in (25, 50, 75, 100)], cfg.obtener("mando.vibracion_intensidad", 1.0),
				   lambda v: cfg.poner("mando.vibracion_intensidad", v), tr("Lo fuerte que vibra el mando.")),
			casilla(tr("Andar y girar con la cruceta, sin palancas"), "mando.movimiento_digital",
					tr("Para mandos adaptativos o pulsadores: cruceta arriba y abajo andan, izquierda y derecha giran. Sus acciones pasan a la lista de todas las acciones.")),
			casilla(tr("Intercambiar las palancas"), "mando.intercambiar_palancas", tr("La palanca derecha anda y la izquierda gira y apunta.")),
			ajuste(tr("Zona muerta de los gatillos"), [(v / 100, f"{v} %") for v in (5, 15, 30, 50, 70, 90)], cfg.obtener("mando.zona_muerta_gatillos", 0.3),
				   lambda v: cfg.poner("mando.zona_muerta_gatillos", v), tr("Lo que hay que apretar un gatillo antes de que empiece a contar.")),
			ajuste(tr("Cuánto hay que apretar los gatillos"), [(v / 100, f"{v} %") for v in (10, 25, 50, 75, 90)], cfg.obtener("mando.umbral_gatillo", 0.5),
				   lambda v: cfg.poner("mando.umbral_gatillo", v), tr("Cuánto hay que apretar el gatillo para disparar o correr. Menos, si te cuesta apretar.")),
			casilla(tr("Modificador pegajoso: pulsar y soltar Vista activa la segunda capa para el siguiente botón"), "mando.modificador_pegajoso", tr("No hace falta mantener Vista: lo pulsas y lo sueltas y el siguiente botón hace su segunda acción.")),
			casilla(tr("Aceptar varios mandos a la vez (copiloto)"), "mando.varios_mandos", tr("Otra persona puede ayudarte con un segundo mando a la vez que tú.")),
			ajuste(tr("Esquema del mando"), [("estandar", tr("estándar")), ("zurdo", tr("zurdo: palancas y gatillos cambiados")),
											 ("una_mano_izquierda", tr("una mano izquierda: la palanca izquierda anda y gira")),
											 ("una_mano_derecha", tr("una mano derecha: la palanca derecha anda y gira")), ("digital", tr("digital: cruceta, sin palancas"))],
				   cfg.obtener("mando.esquema", "estandar"), lambda v: cfg.poner("mando.esquema", v),
				   tr("Cómo se reparten las acciones: estándar, para zurdos, con una sola mano o sin palancas.")),
			ajuste(tr("Respuesta de la palanca de giro"), [("lineal", tr("lineal")), ("cuadratica", tr("cuadrática: fina en el centro")), ("suave", tr("suave: muy fina en el centro"))],
				   cfg.obtener("mando.curva", "cuadratica"), lambda v: cfg.poner("mando.curva", v),
				   tr("Cómo responde el giro a la palanca: lineal, o más fina cerca del centro para apuntar con precisión.")),
			ajuste(tr("Repetición en los menús: espera"), [(v, f"{v} ms") for v in (250, 450, 700, 1000, 1500)], cfg.obtener("mando.repeticion_retardo_ms", 450),
				   lambda v: cfg.poner("mando.repeticion_retardo_ms", v), tr("Al mantener la cruceta en un menú, cuánto tarda en empezar a repetirse.")),
			ajuste(tr("Repetición en los menús: ritmo"), [(v, f"{v} ms") for v in (60, 120, 200, 300, 500)], cfg.obtener("mando.repeticion_intervalo_ms", 120),
				   lambda v: cfg.poner("mando.repeticion_intervalo_ms", v), tr("Al mantener la cruceta en un menú, cada cuánto se repite.")),
			Opcion(tr("Botones a pie"), lambda: app.poner(MenuBotones(app, "pie")), tr("Qué hace cada botón cuando vas a pie. Intro sobre un botón para cambiarlo.")),
			Opcion(tr("Botones en vehículos"), lambda: app.poner(MenuBotones(app, "vehiculo")), tr("Qué hace cada botón en un vehículo, una torreta o un barco.")),
			Opcion(tr("Botones pilotando"), lambda: app.poner(MenuBotones(app, "avion")), tr("Qué hace cada botón pilotando un avión o un helicóptero.")),
			Opcion(tr("Segunda capa: manteniendo Vista o Share"), lambda: app.poner(MenuBotones(app, "segunda")),
				   tr("La segunda acción de cada botón, que se hace manteniendo Vista o Share: dónde estoy, brújula, banderas, radio...")),
			Opcion(tr("Probar el mando"), lambda: app.poner(PruebaMando(app)), tr("Pulsa botones y oirás su nombre y lo que hacen a pie.")),
			Opcion(tr("Botones de fábrica"), lambda: confirmar(app, tr("¿Volver a la asignación de fábrica de todos los botones?"), lambda: (self.md.de_fabrica(), app.voz.decir(tr("Botones de fábrica."), True))),
				   tr("Vuelve a poner todos los botones como venían. Pregunta antes.")),
			Opcion(tr("Cómo se usa el mando"), ayuda=tr("Explica, línea a línea, cómo se usa el mando en los menús, a pie, en vehículos y pilotando."), accion=lambda: app.poner(Dialogo(app, tr("El mando"), [
				tr("En los menús: cruceta o palanca izquierda para moverte, A para aceptar, B para volver, Y para la ayuda, X repite, LB y RB saltan de diez en diez."),
				tr("A pie: palanca izquierda para andar, palanca derecha para girar y apuntar, gatillo derecho dispara y gatillo izquierdo corre."),
				tr("En vehículos: palanca izquierda acelera, frena y gira; la derecha mueve la torreta o el arma."),
				tr("Pilotando: palanca izquierda para alabeo y cabeceo, palanca derecha para acelerador y timón."),
				tr("Vista o Share pulsado solo dice tu estado; mantenido con otro botón hace la segunda acción de ese botón."),
				tr("Todos los botones se pueden cambiar en estas opciones.")]))),
		]
		super().__init__(app, tr("Mando"), ops)


class MenuBotones(Menu):
	def __init__(self, app, contexto):
		from .mando import BOTONES
		self.md = app.mando
		self.ctx = contexto
		self.botones = [b for b in BOTONES if b != "back"] if contexto == "segunda" else [b for b in BOTONES if b != "back"]
		titulo = {"pie": tr("Botones a pie"), "vehiculo": tr("Botones en vehículos"), "avion": tr("Botones pilotando"), "segunda": tr("Segunda capa")}[contexto]
		super().__init__(app, titulo, self._ops, ayuda=tr("Intro sobre un botón para elegir qué hace."))

	def _desc(self, a):
		if not a:
			return tr("nada")
		if a == "arma_sig":
			return tr("Siguiente arma")
		acc = self.app.teclado.acciones.get(a)
		return tr(acc.descripcion) if acc else a

	def _ops(self):
		mapa = self.md.asignacion(self.ctx)
		return [Opcion(f"{self.md.nombre_boton(b)}: {self._desc(mapa.get(b))}", self._elegir(b)) for b in self.botones]

	def _elegir(self, b):
		def f():
			acciones = [("", tr("nada")), ("arma_sig", tr("Siguiente arma"))] + [(aid, desc) for aid, desc, _ in self.app.teclado.lista(None)
																					if not self.app.teclado.acciones[aid].mantener or aid == "escuchar"]

			def poner(aid):
				def g():
					self.md.asignar(self.ctx, b, aid or None)
					self.app.quitar(m)
					self.decir(tr("{b}: {a}.").format(b=self.md.nombre_boton(b), a=self._desc(aid)))
				return g
			m = Menu(self.app, tr("¿Qué hace {b}?").format(b=self.md.nombre_boton(b)),
					 [Opcion(t, poner(a), tr("Intro pone esta acción en el botón. Si estaba en otro botón, se quita de allí.")) for a, t in acciones])
			self.app.poner(m)
		return f


class PruebaMando(Pantalla):
	"""Cada botón del mando dice su nombre y su acción a pie. Escape (o B dos veces seguidas) sale."""

	def __init__(self, app):
		super().__init__(app)
		self._ultimo = None

	def al_entrar(self):
		self.decir(tr("Prueba del mando. Pulsa botones. Escape en el teclado, o B dos veces seguidas, para salir."))
		self._armar()

	def _armar(self):
		self.app.mando.captura = self._boton

	def _boton(self, b):
		if b == "b" and self._ultimo == "b":
			self.app.mando.captura = None
			self.cerrar()
			return
		self._ultimo = b
		mapa = self.app.mando.asignacion("pie")
		base = b.split("+")[-1]
		accion = self.app.mando.asignacion("segunda").get(base) if b.startswith("back+") else mapa.get(b)
		desc = tr("Siguiente arma") if accion == "arma_sig" else tr(self.app.teclado.acciones[accion].descripcion) if accion in self.app.teclado.acciones else tr("nada")
		self.decir(f"{self.app.mando.nombre_boton(b)}: {desc}")
		self._armar()

	def tecla(self, ev):
		if ev.key == pygame.K_ESCAPE and not getattr(ev, "mando", False):
			self.app.mando.captura = None
			self.cerrar()

	def al_salir(self):
		self.app.mando.captura = None


class MenuTeclas(Menu):
	def __init__(self, app):
		self.tk = app.teclado
		super().__init__(app, tr("Teclas de la partida"), self._ops, ayuda=tr("Intro sobre una acción para cambiar su tecla. Las de los menús son fijas."))

	def _ops(self):
		ops = []
		for aid, desc, teclas in self.tk.lista(None):
			ops.append(Opcion(f"{desc}: {teclas}", self._cambiar(aid)))
		ops.append(Opcion(tr("Volver todas a las de fábrica"), lambda: confirmar(self.app, tr("¿Todas las teclas de fábrica?"), self._fabrica)))
		return ops

	def _fabrica(self):
		self.tk.de_fabrica()
		self.decir(tr("Teclas de fábrica."))

	def _cambiar(self, aid):
		return lambda: self.app.poner(CapturaTecla(self.app, aid))


class CapturaTecla(Pantalla):
	repetir_teclas = False

	def __init__(self, app, aid):
		super().__init__(app)
		self.aid = aid

	def al_entrar(self):
		a = self.app.teclado.acciones[self.aid]
		self.decir(tr("Pulsa la nueva tecla para «{d}». Escape cancela.").format(d=tr(a.descripcion)))

	def tecla(self, ev):
		if ev.key == pygame.K_ESCAPE:
			self.decir(tr("Cancelado."))
			self.cerrar()
			return
		if ev.key in (pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_LALT, pygame.K_RALT) or ev.key == pygame.K_F1:
			return
		tk = self.app.teclado
		mods = tk.mods_de(ev.mod) if ev.key not in (pygame.K_LSHIFT, pygame.K_RSHIFT) else ""
		choques = tk.conflictos(self.aid, ev.key, mods)
		nombre = tk.nombre_tecla(ev.key, mods)
		self.cerrar()
		if choques:
			otras = ", ".join(tr(tk.acciones[c].descripcion) for c in choques)

			def si():
				for c in choques:
					tk._base[c] = [x for x in tk._base.get(c, tk.acciones[c].combos) if x != (ev.key, mods)]
				tk.asignar(self.aid, ev.key, mods)

				self.app.voz.decir(tr("Asignada {t}.").format(t=nombre), True)
			confirmar(self.app, tr("{t} ya se usa para: {o}. ¿Quitársela y asignarla aquí?").format(t=nombre, o=otras), si)
		else:
			tk.asignar(self.aid, ev.key, mods)
			self.app.voz.decir(tr("Asignada {t}.").format(t=nombre), True)


# ====================================================================== laboratorio 3D
DIRECCIONES = [(0, "delante"), (45, "delante a la derecha"), (90, "a la derecha"), (135, "detrás a la derecha"), (180, "detrás"), (225, "detrás a la izquierda"),
			   (270, "a la izquierda"), (315, "delante a la izquierda")]
ELEVACIONES = [(-35, "abajo"), (0, "a la altura de la cabeza"), (40, "arriba")]


class MenuLaboratorio(Menu):
	def __init__(self, app):
		ops = [Opcion(tr("Recorrido guiado: ocho direcciones y tres alturas"), self._recorrido, tr("Suena un tono desde cada dirección y se dice cuál es.")),
			   Opcion(tr("Prueba: adivina la dirección"), lambda: app.poner(PruebaDireccion(app)), tr("Diez sonidos desde direcciones al azar. Tú eliges de dónde vienen.")),
			   Opcion(tr("Distancias: cerca, media y lejos"), self._distancias, tr("La misma señal desde muy cerca hasta muy lejos, para aprender cómo cambia el sonido con la distancia.")),
			   Opcion(tr("Elegir el tipo de cabeza (HRTF)"), lambda: app.poner(MenuHRTF(app)),
					  tr("Prueba cada perfil de sonido envolvente con un sonido que da la vuelta a tu cabeza y guarda el que mejor te sitúe delante y detrás.")),
			   Opcion(tr("Señales de orientación"), lambda: app.poner(MenuAprenderSonidos(app, solo_grupo="Orientación (señales fijas)")),
					  tr("Las señales fijas que te orientan: baliza, radar, puertas, escaleras, bordes y tonos de puntería. Intro hace sonar cada una.")),
			   Opcion(lambda: tr("Motor: {m}, binaural {b}").format(m=app.motor.nombre, b=tr("sí") if app.motor.binaural else tr("no") + " (" + app.motor.motivo_hrtf() + ")")
					  + (", " + tr("calculado por el juego") if getattr(app.motor, "por_el_juego", False) else ""), None,
					  tr("Solo informa: el motor de sonido en uso y si da sonido envolvente. Se cambia en Opciones, Sonido y música."))]
		super().__init__(app, tr("Laboratorio de sonido 3D"), ops, intro=tr("Ponte auriculares."))
		self._cola = []

	def _poner(self, rumbo, elev, dist=3.0):
		r = math.radians(rumbo)
		e = math.radians(elev)
		return (math.sin(r) * math.cos(e) * dist, math.cos(r) * math.cos(e) * dist, math.sin(e) * dist)

	def _recorrido(self):
		self._cola = []
		t = time.monotonic() + 1.0
		for elev, en in ELEVACIONES:
			for rumbo, dn in DIRECCIONES:
				self._cola.append((t, rumbo, elev, f"{tr(dn)}, {tr(en)}"))
				t += 1.6
		self.decir(tr("Escucha. Escape para parar."))

	def _distancias(self):
		self._cola = []
		t = time.monotonic() + 0.8
		for d, n in ((1.5, "muy cerca"), (8, "cerca"), (40, "a media distancia"), (150, "lejos"), (500, "muy lejos")):
			self._cola.append((t, 0, 0, tr(n), d))
			t += 2.0

	def actualizar(self, dt):
		ahora = time.monotonic()
		while self._cola and self._cola[0][0] <= ahora:
			item = self._cola.pop(0)
			dist = item[4] if len(item) > 4 else 3.0
			self.app.motor.reproducir("radar_bandera", self._poner(item[1], item[2], dist), "navegacion", 1.0, relativo=True, ref=3.0, maximo=2000.0)
			self.app.voz.decir(item[3], True, 3)

	def al_salir(self):
		self._cola = []


class MenuHRTF(Menu):
	"""Elegir el HRTF (el perfil de cabeza del sonido envolvente) escuchando un golpe que da la vuelta a la cabeza.
	Intro en un HRTF lo pone a prueba (alcResetDeviceSOFT, sin cortar lo que suena) y hace el giro; «Guardar» lo deja
	en audio.hrtf_nombre. Al salir sin guardar vuelve el guardado."""
	PASOS = 16

	def __init__(self, app):
		self.lista = app.motor.hrtfs()
		self.guardado = app.cfg.obtener("audio.hrtf_nombre", "") or ""
		self._cola: list = []
		super().__init__(app, tr("Elegir el HRTF"), self._ops,
						 intro=tr("Ponte auriculares. Pulsa Intro en un HRTF: sonará un golpe que da una vuelta a tu cabeza, empezando delante y girando hacia la derecha. Quédate con el que mejor te sitúe delante y detrás."))

	def _ops(self):
		ayuda_carpeta = tr("Puedes añadir otros HRTF: copia archivos .mhr en la carpeta data, hrtf del juego y vuelve a abrirlo. Hay bases libres de HRTF medidos, como SADIE II, que se convierten a .mhr con la herramienta makemhr de OpenAL Soft.")
		if not self.lista:
			return [Opcion(tr("No disponible: {m}.").format(m=self.app.motor.motivo_hrtf() or tr("hace falta el motor envolvente con OpenAL y el HRTF binaural activado en Opciones, Sonido")), None, ayuda_carpeta)]
		n = len(self.lista)
		ops = []
		for i, h in enumerate(self.lista):
			def texto(i=i, h=h):
				t = tr("HRTF {i} de {n}: {h}").format(i=i + 1, n=n, h=nombre_hrtf(h))
				if h == self.app.motor.hrtf_actual():
					t += ", " + tr("en prueba")
				if h == (self.guardado or "Built-In HRTF"):
					t += ", " + tr("guardado")
				return t
			ops.append(Opcion(texto, self._probar(h), tr("Intro lo pone a prueba y hace sonar el giro alrededor de tu cabeza.")))
		ops += [Opcion(tr("Repetir el giro"), self._giro, tr("Vuelve a sonar la vuelta alrededor de tu cabeza con el HRTF en prueba.")),
				Opcion(tr("Guardar el HRTF en prueba"), self._guardar, tr("Se queda el HRTF que estás probando; se pone solo cada vez que abras el juego.")),
				Opcion(tr("Cómo añadir más HRTF"), lambda: self.decir(ayuda_carpeta), ayuda_carpeta)]
		return ops

	def _probar(self, h):
		def f():
			if not self.app.motor.elegir_hrtf(h):
				m = self.app.motor.motivo_hrtf()
				self.decir(tr("No se ha podido poner ese HRTF.") + (" " + tr("Motivo: {m}.").format(m=m) if m else ""))
				return
			self.decir(tr("{h}. Escucha el giro. ¿Lo oyes bien delante y detrás?").format(h=nombre_hrtf(h)))
			self._giro(hablar=False)
		return f

	def _giro(self, hablar: bool = True):
		if hablar:
			self.decir(tr("Escucha el giro."))
		t = max(time.monotonic() + 0.6, getattr(self.app.voz, "ocupada_hasta", 0.0) + 0.3)
		self._cola = []
		for i in range(self.PASOS + 1):
			self._cola.append((t, 360.0 * i / self.PASOS))
			t += 0.28

	def actualizar(self, dt):
		ahora = time.monotonic()
		while self._cola and self._cola[0][0] <= ahora:
			_, rumbo = self._cola.pop(0)
			r = math.radians(rumbo)
			self.app.motor.reproducir("prueba_hrtf", (math.sin(r) * 2.0, math.cos(r) * 2.0, 0.0), "navegacion", 0.9, relativo=True, ref=3.0, maximo=2000.0)

	def _guardar(self):
		actual = self.app.motor.hrtf_actual()
		if not actual:
			self.decir(tr("No hay ningún HRTF en prueba."))
			return
		self.guardado = "" if actual == "Built-In HRTF" else actual
		self.app.cfg.poner("audio.hrtf_nombre", self.guardado)
		self.decir(tr("Guardado: {h}.").format(h=nombre_hrtf(actual)))

	def al_salir(self):
		self._cola = []
		if self.lista and self.app.motor.hrtf_actual() != (self.guardado or "Built-In HRTF"):
			self.app.motor.elegir_hrtf(self.guardado)      # se probó otro sin guardarlo: vuelve el guardado


class PruebaDireccion(Menu):
	def __init__(self, app):
		self.ronda = 0
		self.aciertos = 0
		self.actual = None
		ops = [Opcion(tr(n), self._responder(r), tr("Responde que el sonido venía {d}.").format(d=tr(n))) for r, n in DIRECCIONES] + \
			[Opcion(tr("Repetir el sonido"), self._sonar, tr("Vuelve a tocar el sonido de esta ronda desde el mismo sitio."))]
		super().__init__(app, tr("Prueba de dirección"), ops, intro=tr("Escucha y elige de dónde viene el sonido."))

	def al_entrar(self):
		super().al_entrar()
		self._nueva()

	def _nueva(self):
		self.ronda += 1
		self.actual = random.choice(DIRECCIONES)[0]
		self._t = time.monotonic() + 1.2

	def _sonar(self):
		r = math.radians(self.actual)
		self.app.motor.reproducir("radar_enemigo", (math.sin(r) * 3, math.cos(r) * 3, 0), "navegacion", 1.0, relativo=True)

	def actualizar(self, dt):
		if getattr(self, "_t", None) and time.monotonic() >= self._t:
			self._t = None
			self._sonar()

	def _responder(self, r):
		def f():
			bien = r == self.actual
			self.aciertos += bien
			nombre = dict(DIRECCIONES)[self.actual]
			self.decir((tr("Correcto.") if bien else tr("No: venía {d}.").format(d=tr(nombre))) + " ")
			if self.ronda >= 10:
				p = self.app.cfg.obtener("perfil", {})
				p["laboratorio_aciertos"] = self.aciertos
				self.app.cfg.poner("perfil", p)
				self.app.voz.decir(tr("Fin de la prueba: {a} aciertos de 10.").format(a=self.aciertos) + (" " + tr("Si fallas mucho delante y detrás, prueba a activar «Decir también de dónde vienen los disparos» en Opciones, Sonido.") if self.aciertos < 7 else ""), False)
				self.cerrar()
			else:
				self._nueva()
		return f


# ====================================================================== aprender sonidos
class MenuArsenal(Menu):
	"""El arsenal de cada ejército: sus armas y vehículos, con su descripción, sus datos y su sonido (Intro lo hace sonar)."""

	def __init__(self, app, era: str | None = None, nacion: str | None = None):
		self.era, self.nacion = era, nacion
		if nacion:
			titulo = datos.nacion(nacion).get("nombre", nacion)
		elif era:
			titulo = tr(datos.eras().get(era, era))
		else:
			titulo = tr("Arsenal")
		super().__init__(app, titulo, self._ops, ayuda=tr("Intro hace sonar el arma o el motor; F1 o al moverte se dice qué es."))

	def _ops(self):
		if self.era is None:
			return [Opcion(tr(nombre), lambda e=e: self.app.poner(MenuArsenal(self.app, e)), tr("Los ejércitos de {g}: elige uno para oír sus armas y sus vehículos.").format(g=tr(nombre)))
					for e, nombre in datos.eras().items() if datos.naciones_de_era(e)]
		if self.nacion is None:
			return [Opcion(datos.nacion(n).get("nombre", n), lambda n=n: self.app.poner(MenuArsenal(self.app, self.era, n)), datos.nacion(n).get("descripcion", ""))
					for n in datos.naciones_de_era(self.era)]
		n = datos.nacion(self.nacion)
		armas, vistas = [], set()
		for lista in n.get("armas", {}).values():
			for a in lista or []:
				if a not in vistas:
					vistas.add(a)
					armas.append(a)
		vehs = [v for v in dict.fromkeys(x for x in n.get("vehiculos", {}).values() if x)]
		ops = [Opcion(lambda a=a: self._texto_arma(a), self._sonar(datos.arma(a).get("sonido", "")), lambda a=a: datos.arma(a).get("descripcion", ""))
			   for a in armas]
		ops += [Opcion(lambda v=v: self._texto_vehiculo(v), self._sonar(datos.vehiculos().get(v, {}).get("motor", ""), bucle=True),
					   lambda v=v: datos.vehiculos().get(v, {}).get("descripcion", "")) for v in vehs]
		return ops

	@staticmethod
	def _texto_arma(a: str) -> str:
		d = datos.arma(a)
		partes = [d.get("nombre", a)]
		if d.get("modo") == "bala":
			partes.append(tr("daño {d}, {c} balas, alcance {r} metros").format(d=d.get("daño", 0), c=d.get("cargador", 0), r=d.get("alcance", 0)))
		return ", ".join(partes)

	@staticmethod
	def _texto_vehiculo(v: str) -> str:
		d = datos.vehiculos().get(v, {})
		kmh = int(float(d.get("velocidad_max", 0)) * 3.6)
		blind = {0: tr("sin blindaje"), 1: tr("blindaje medio"), 2: tr("blindaje pesado")}.get(int(d.get("blindaje", 0)), "")
		return f"{d.get('nombre', v)}, {tr('vehículo')}, {kmh} km/h, {blind}"

	def _sonar(self, clave: str, bucle: bool = False):
		def f():
			if not clave:
				return
			m = self.app.motor
			if bucle:
				h = m.reproducir(self.app.banco.clave(clave), (0, 6, 0), "vehiculos", 1.0, bucle=True, relativo=True)
				threading.Timer(4.0, lambda: m.parar(h)).start()
			else:
				m.reproducir(self.app.banco.clave(clave), (0, 6, 0), "efectos", 1.0, relativo=True)
		return f


class MenuAprenderSonidos(Menu):
	def __init__(self, app, solo_grupo: str | None = None):
		self.solo = solo_grupo
		grupos = app.banco.grupos()
		if solo_grupo:
			ops = self._ops_grupo(grupos.get(solo_grupo, []))
			titulo = tr(solo_grupo)
		else:
			ops = [Opcion(f"{tr(g)}, {len(l)}", self._abrir(g, l), tr("Abre el grupo {g}: {n} sonidos. En cada uno, Intro lo hace sonar y F1 dice qué significa.").format(g=tr(g), n=len(l)))
				   for g, l in grupos.items()]
			ops.append(Opcion(tr("Buscar un sonido"), lambda: app.poner(EntradaTexto(app, tr("Palabra a buscar"), self._buscar)),
							  tr("Escribe una palabra, como tanque o granada, y se listan los sonidos que la tienen en su descripción.")))
			titulo = tr("Aprender los sonidos")
		super().__init__(app, titulo, ops, ayuda=tr("Intro reproduce el sonido; F1 o al moverte se dice qué significa."))

	def _ops_grupo(self, lista):
		return [Opcion(lambda e=e: self.app.banco.descripcion(e["clave"]), self._tocar(e), lambda e=e: self.app.banco.descripcion(e["clave"])) for e in lista]

	def _abrir(self, g, lista):
		return lambda: self.app.poner(Menu(self.app, tr(g), self._ops_grupo(lista)))

	def _tocar(self, e):
		def f():
			m = self.app.motor
			if e.get("bucle"):
				h = m.reproducir(self.app.banco.clave(e["clave"]), (0, 4, 0), e.get("categoria", "efectos"), 1.0, bucle=True, relativo=True)
				threading.Timer(4.0, lambda: m.parar(h)).start()
			else:
				m.reproducir(self.app.banco.clave(e["clave"]), (0, 4, 0), e.get("categoria", "efectos"), 1.0, relativo=True)
		return f

	def _buscar(self, texto):
		texto = (texto or "").lower()
		res = [e for e in self.app.banco.entradas.values() if texto in self.app.banco.descripcion(e["clave"]).lower() or texto in e["clave"]]
		if not res:
			self.app.voz.decir(tr("No hay sonidos con esa palabra."), True)
			return
		self.app.poner(Menu(self.app, tr("Resultados: {n}").format(n=len(res)), self._ops_grupo(res)))


# ====================================================================== perfil, ayuda y acerca de
def mostrar_perfil(app) -> None:
	p = app.cfg.obtener("perfil", {})
	lineas = [tr("Partidas: {n}. Victorias: {v}. Derrotas: {d}.").format(n=p.get("partidas", 0), v=p.get("victorias", 0), d=p.get("derrotas", 0)),
			  tr("Bajas: {b}. Caídas: {m}. Capturas: {c}.").format(b=p.get("bajas", 0), m=p.get("muertes", 0), c=p.get("capturas", 0)),
			  tr("Minutos jugados: {m}.").format(m=p.get("minutos", 0)),
			  tr("Tutoriales hechos: {n}.").format(n=len(p.get("tutoriales_hechos", []))),
			  tr("Misiones cumplidas: {n}.").format(n=len(p.get("misiones_hechas", []) or []))]
	if "laboratorio_aciertos" in p:
		lineas.append(tr("Última prueba de dirección: {a} de 10.").format(a=p["laboratorio_aciertos"]))
	from ..simulacion import campanas
	for c in campanas.listar():
		hechas = campanas.progreso(app.cfg, c["id"])
		lineas.append(tr("Campaña {n}: {h} de {t} misiones.").format(n=campanas.texto(c.get("nombre")), h=min(hechas, len(c["misiones"])), t=len(c["misiones"])))
	medallas = p.get("medallas", {}) or {}
	if medallas:
		for k, (nombre, desc) in campanas.MEDALLAS.items():
			if medallas.get(k):
				lineas.append(tr("{m}, {n} veces: {d}").format(m=tr(nombre), n=medallas[k], d=tr(desc)))
	else:
		lineas.append(tr("Todavía no tienes medallas: se ganan en las campañas."))
	app.poner(Dialogo(app, tr("Tu perfil"), lineas))


class MenuAyuda(Menu):
	def __init__(self, app):
		ops = [Opcion(tr("Abrir el manual en el navegador"), lambda: self._abrir_doc("manual.html"),
					  tr("Abre el manual completo en tu navegador, con encabezados para saltar entre los apartados.")),
			   Opcion(tr("Lista de teclas"), self._teclas, tr("Todas las teclas de la partida, por situación, para leer aquí línea a línea.")),
			   Opcion(tr("Novedades de esta versión"), lambda: self._abrir_doc("novedades.html"), tr("Lo nuevo de esta versión, en el navegador.")),
			   Opcion(tr("Guía de packs de sonidos y de música"), lambda: self._abrir_doc("packs.html"), tr("Cómo cambiar los sonidos y la música del juego con packs, en el navegador.")),
			   Opcion(tr("Guía de los generadores de mapas y misiones"), lambda: self._abrir_doc("generadores.html"), tr("Cómo crear mapas y misiones nuevos, en el navegador.")),
			   Opcion(tr("Guía de los mods: instalarlos, activarlos y los de ejemplo"), lambda: self._abrir_doc("mods.html"), tr("Qué son los mods y cómo se usan, en el navegador.")),
			   Opcion(tr("Abrir la carpeta del registro de errores"), lambda: app.abrir_web(rutas.logs().as_uri()),
					  tr("Abre data, logs, donde están el registro de la sesión y, si lo activas, el registro para probadores. Útil para mandar un fallo."))]
		super().__init__(app, tr("Manual y ayuda"), ops)

	def _abrir_doc(self, nombre):
		# 1.4.8: el manual en el idioma del juego; si no lo hay, en inglés; y al final el español, el original.
		cand = [rutas.docs() / (nombre if c == i18n.ORIGEN else nombre.replace(".html", f"_{c}.html")) for c in i18n.cadena()]
		for c in cand:
			if c.exists():
				self.app.abrir_web(c.as_uri())
				return
		self.decir(tr("No se encuentra el documento."))

	def _teclas(self):
		lineas = []
		for ctx in ("general", "pie", "vehiculo", "avion"):
			lineas.append(tr(CONTEXTOS[ctx]))
			for aid, desc, teclas in self.app.teclado.lista(None):
				if self.app.teclado.acciones[aid].contexto == ctx:
					lineas.append(f"{teclas}: {desc}")
		self.app.poner(Dialogo(self.app, tr("Lista de teclas"), lineas))


class MenuAcerca(Menu):
	def __init__(self, app):
		ops = [Opcion(f"{NOMBRE} {VERSION}", None, tr("Audiojuego bélico 3D de armas combinadas, accesible para personas ciegas.")),
			   Opcion(tr("Autor: {a}").format(a=AUTOR), None, tr("Quién ha hecho el juego.")),
			   Opcion(tr("Invítame a un café"), lambda: app.abrir_web(CAFE), tr("Si te gusta el juego y quieres apoyar su desarrollo, abre la página de donativos.")),
			   Opcion(tr("Página del proyecto en GitHub"), lambda: app.abrir_web(WEB), tr("Abre en el navegador la página del proyecto, con el código y las versiones.")),
			   Opcion(tr("Avisar de un fallo o proponer una idea"), lambda: app.abrir_web(FALLOS), tr("Abre en el navegador la página para contar un fallo o una idea.")),
			   Opcion(tr("Mastodon del autor"), lambda: app.abrir_web(MASTODON), tr("Abre en el navegador la cuenta de Mastodon del autor, con las novedades.")),
			   Opcion(tr("Buscar actualizaciones"), lambda: buscar_actualizaciones(app, manual=True), tr("Mira si hay una versión nueva y pregunta antes de instalarla.")),
			   Opcion(tr("Licencias y créditos"), self._licencias, tr("Las licencias del juego, de las bibliotecas y de los sonidos, voces y música, línea a línea.")),
			   Opcion(f"© {ANIO} {AUTOR}. " + tr("Licencia no comercial: PolyForm Noncommercial 1.0.0 para el código y CC BY-NC-SA 4.0 para los contenidos."), None,
					  tr("Puedes usar, copiar, modificar y repartir el juego sin fines comerciales, nombrando al proyecto Frente Sonoro y a sus autores. No se permite venderlo."))]
		super().__init__(app, tr("Acerca de {n} y actualizaciones").format(n=NOMBRE), ops)

	def _licencias(self):
		r = rutas.base() / "LICENCIAS.md"
		for codigo in i18n.cadena():                            # 1.4.8: la de tu idioma, o la inglesa, o la española
			otra = rutas.base() / f"LICENSES_{codigo}.md"
			if codigo != i18n.ORIGEN and otra.exists():
				r = otra
				break
			if codigo == i18n.ORIGEN:
				break
		try:
			lineas = [x.strip("# ").strip() for x in r.read_text(encoding="utf-8").splitlines() if x.strip()]
		except OSError:
			lineas = [tr("No se encuentra el archivo de licencias.")]
		self.app.poner(Dialogo(self.app, tr("Licencias y créditos"), lineas))


# ====================================================================== actualizaciones
def _fuentes_actualizacion(app) -> list[tuple[str, str]]:
	"""(nombre, dirección) de cada sitio donde buscar, según la opción elegida."""
	from .. import URL_GITHUB, URL_SERVIDOR
	fuente = app.cfg.obtener("general.fuente_actualizaciones", "servidor")
	if fuente == "github":
		return [("GitHub", URL_GITHUB)]
	if fuente == "ambas":
		return [(tr("el servidor del juego"), URL_SERVIDOR), ("GitHub", URL_GITHUB)]
	if fuente == "personalizada":
		url = (app.cfg.obtener("general.url_actualizaciones", "") or "").strip()
		return [(tr("la dirección personalizada"), url)] if url else [(tr("el servidor del juego"), URL_SERVIDOR)]
	return [(tr("el servidor del juego"), URL_SERVIDOR)]


def _config_actualizador(app, url: str | None = None):
	from .. import VERSION as V
	from ..servicios import actualizador as act
	cfg = act.configuracion_por_defecto(V)
	cfg.url_manifiesto = url or _fuentes_actualizacion(app)[0][1]
	return cfg


def buscar_actualizaciones(app, manual: bool = False) -> None:
	from ..servicios import actualizador as act
	if manual:
		app.voz.decir(tr("Buscando actualizaciones..."), True)
	resultado = {}

	def trabajo():
		# Se consultan todas las fuentes elegidas; gana la versión más nueva y, si una falla, vale la otra.
		mejor, errores = None, []
		for nombre, url in _fuentes_actualizacion(app):
			try:
				info = act.comprobar(_config_actualizador(app, url), url, respetar_omitida=not manual)
			except Exception as e:
				errores.append(f"{nombre}: {e}")
				continue
			if info is not None and (mejor is None or act.es_mas_nueva(info.version, mejor[0].version)):
				mejor = (info, url)
		if mejor is not None:
			resultado["info"], resultado["url"] = mejor
		elif errores and len(errores) == len(_fuentes_actualizacion(app)):
			resultado["error"] = "; ".join(errores)

	h = threading.Thread(target=trabajo, daemon=True, name="actualizaciones")
	h.start()
	app.poner(EsperaHilo(app, h, lambda: _resultado_actualizacion(app, resultado, manual), silenciosa=not manual))


class EsperaHilo(Pantalla):
	"""Espera a que acabe un hilo sin bloquear el juego, y luego llama a «despues». Escape la deja en segundo plano."""
	no_pausa = True

	def __init__(self, app, hilo, despues, silenciosa=False, estado=None, cancelar=None):
		super().__init__(app)
		self.hilo = hilo
		self.despues = despues
		self.silenciosa = silenciosa
		self.siempre_activa = True
		self.estado = estado          # si lo hay, cualquier tecla dice cómo va (como en Puerto Bravo)
		self.cancelar = cancelar      # si lo hay, Escape cancela y se espera a que el hilo lo note
		self.cancelando = False

	def actualizar(self, dt):
		if not self.hilo.is_alive():
			self.app.quitar(self)
			self.despues()

	def tecla(self, ev):
		if ev.key == pygame.K_ESCAPE:
			if self.cancelar is None:
				self.app.quitar(self)
			elif not self.cancelando:
				self.cancelando = True
				self.cancelar()
				self.app.voz.decir(tr("Cancelando la descarga..."), True)
			return
		if self.estado is not None:
			try:
				texto = self.estado()
			except Exception:
				texto = ""
			self.app.voz.decir(texto or tr("Preparando la descarga..."), True)

	def al_entrar(self):
		pass

	def al_volver(self):
		pass


def reiniciar_juego(app) -> None:
	"""Vuelve a abrir el juego compilado y cierra este (el nuevo espera a que este se cierre: main.py)."""
	import os
	import subprocess
	import sys as _sys
	args = [a for a in _sys.argv[1:] if not a.startswith("--tras-completar=")]
	subprocess.Popen([_sys.executable, *args, f"--tras-completar={os.getpid()}"], cwd=str(Path(_sys.executable).parent))


def completar_recursos(app, automatico: bool = False) -> None:
	"""1.4.9: descarga de la versión instalada lo que la actualización automática no copió (juego/servicios/recursos.py).
	1.4.10: también sola al arrancar la versión nueva («automatico»), y al acabar reinicia el juego para cargarlo todo."""
	from ..servicios import actualizador as act
	from ..servicios import recursos
	faltan = dict(getattr(app, "recursos_faltan", None) or {})
	if not faltan:
		app.voz.decir(tr("No falta nada: tienes todos los archivos de esta versión."), True)
		return
	cfg = _config_actualizador(app)
	if not act.puede_instalar(cfg):
		app.voz.decir(tr("Desde el código fuente no se instala: descarga la versión nueva desde GitHub."), True)
		return
	prog = {"ultimo": -1, "texto": "", "cancelada": False}

	def progreso(fase, hecho, total):
		prog["texto"] = texto_progreso(fase, hecho, total)
		if fase != "descarga":
			return
		hito = int(4 * hecho / total) if total else 0
		if hito > prog["ultimo"] and 0 < hito < 4:
			app.voz.aviso(tr("{p} por ciento.").format(p=hito * 25), 2, 4)
		prog["ultimo"] = max(prog["ultimo"], hito)

	res = {}

	def trabajo():
		try:
			res["hecho"] = recursos.completar(cfg, faltan, progreso, lambda: prog["cancelada"])
		except Exception as e:
			res["error"] = e

	def despues():
		if "error" in res:
			if isinstance(res["error"], act.ErrorCancelado):
				app.voz.decir(tr("Descarga cancelada. Se terminará al volver a abrir el juego, o en el menú principal con «Completar la actualización»."), True)
			else:
				app.voz.decir(tr("No se ha podido terminar la actualización: {e}. Se volverá a intentar al abrir el juego, o en el menú principal con «Completar la actualización».").format(e=res["error"]), True)
			return
		quedan = recursos.que_falta()
		app.recursos_faltan = quedan or None
		if not quedan:
			app.cfg.poner("general.recursos_comprobados", VERSION)
		app.cfg.guardar()
		app.voz.decir(tr("Actualización completa: ya tienes todos los archivos de la versión {v}. El juego se reinicia para cargarlo todo.").format(v=VERSION), True)
		app.poner(EsperaCierre(app, lambda: reiniciar_juego(app)))

	h = threading.Thread(target=trabajo, daemon=True, name="completar-recursos")
	h.start()
	if automatico:
		app.voz.decir(tr("Terminando la actualización a la versión {v}: faltan {n} archivos, unos {m} megas. Se descargan ahora; pulsa cualquier tecla "
						 "para saber cómo va, Escape lo deja para más tarde.").format(v=VERSION, n=len(faltan), m=megas(recursos.tamano(faltan)) or 1), True)
	else:
		app.voz.decir(tr("Descargando lo que falta de la versión {v}: {n} archivos. Pulsa cualquier tecla para saber cómo va; Escape la cancela.").format(
			v=VERSION, n=len(faltan)), True)
	app.poner(EsperaHilo(app, h, despues, estado=lambda: prog["texto"], cancelar=lambda: prog.__setitem__("cancelada", True)))


class EsperaCierre(Pantalla):
	"""Antes de cerrar para actualizar: deja que el lector termine el aviso (antes se cortaba al cerrar el juego en el
	mismo instante) y luego lanza el instalador y cierra. Como en Puerto Bravo."""
	no_pausa = True
	MINIMO, MAXIMO = 3.0, 12.0

	def __init__(self, app, lanzar):
		super().__init__(app)
		self.lanzar = lanzar
		self.t = 0.0
		self.hecho = False
		self.siempre_activa = True

	def actualizar(self, dt):
		self.t += dt
		if self.hecho:
			return
		hablando = time.monotonic() < getattr(self.app.voz, "ocupada_hasta", 0.0)
		if self.t >= self.MAXIMO or (self.t >= self.MINIMO and not hablando):
			self.hecho = True
			try:
				self.lanzar()
			except Exception as e:
				log.exception("No se pudo lanzar la instalación")
				self.app.quitar(self)
				self.app.voz.decir(tr("No se ha podido actualizar: {e}").format(e=e), True)
				return
			self.app.salir()

	def tecla(self, ev):
		pass                                    # ya está todo decidido: ninguna tecla corta el aviso

	def al_entrar(self):
		pass

	def al_volver(self):
		pass


def megas(n: int) -> str:
	return str(max(0, round(n / 2 ** 20)))


def texto_progreso(fase: str, hecho: int, total: int) -> str:
	"""Lo que se oye al pulsar una tecla mientras se descarga: «42 por ciento: 180 de 430 megas.»"""
	if fase == "descarga":
		if not total:
			return tr("{m} megas descargados.").format(m=megas(hecho))
		return tr("{p} por ciento: {m} de {t} megas.").format(p=int(100 * hecho / total), m=megas(hecho), t=megas(total))
	if fase == "verificacion":
		return tr("Descarga completa. Comprobando que el archivo está bien.")
	if fase == "extraccion":
		return tr("Descarga comprobada. Descomprimiendo: {p} por ciento.").format(p=int(100 * hecho / total) if total else 0)
	return tr("Preparando la instalación.")


def _resultado_actualizacion(app, r: dict, manual: bool) -> None:
	from ..servicios import actualizador as act
	if "error" in r:
		if manual:
			app.voz.decir(tr("No se ha podido comprobar: {e}").format(e=r["error"]), True)
		return
	info = r.get("info")
	if info is None:
		if manual:
			app.voz.decir(tr("Tienes la última versión, la {v}.").format(v=VERSION), True)
		return
	cfg = _config_actualizador(app, r.get("url"))

	def instalar():
		app.quitar(m)
		if not act.puede_instalar(cfg):
			app.voz.decir(tr("Desde el código fuente no se instala: descarga la versión nueva desde GitHub."), True)
			return
		prog = {"ultimo": -1, "texto": "", "cancelada": False}

		def progreso(fase, hecho, total):
			prog["texto"] = texto_progreso(fase, hecho, total)
			if fase != "descarga":
				return
			hito = int(4 * hecho / total) if total else 0
			if hito > prog["ultimo"] and 0 < hito < 4:
				app.voz.aviso(tr("{p} por ciento.").format(p=hito * 25), 2, 4)
			prog["ultimo"] = max(prog["ultimo"], hito)

		res = {}

		def trabajo():
			try:
				res["bat"] = act.descargar_y_preparar(cfg, info, progreso, lambda: prog["cancelada"])
			except Exception as e:
				res["error"] = e

		def despues():
			if "error" in res:
				if isinstance(res["error"], act.ErrorCancelado):
					app.voz.decir(tr("Descarga cancelada. La próxima vez seguirá donde se quedó."), True)
				else:
					app.voz.decir(tr("No se ha podido actualizar: {e}").format(e=res["error"]), True)
				return
			app.voz.decir(tr("Todo listo. El juego se cierra, se actualiza a la versión {v} y vuelve a abrirse solo en unos segundos. "
							 "Tus opciones, tu perfil y tus mapas no se tocan.").format(v=info.version), True)
			app.poner(EsperaCierre(app, lambda: act.lanzar_sustitucion(res["bat"])))

		h = threading.Thread(target=trabajo, daemon=True)
		h.start()
		app.voz.decir(tr("Descargando la versión {v}, {m} megas. Pulsa cualquier tecla para saber cómo va; Escape la cancela.").format(
			v=info.version, m=megas(info.tamano)), True)
		app.poner(EsperaHilo(app, h, despues, estado=lambda: prog["texto"], cancelar=lambda: prog.__setitem__("cancelada", True)))

	def omitir():
		act.omitir_version(cfg, info.version)
		app.quitar(m)
		app.voz.decir(tr("No te volveré a avisar de esta versión."), True)

	m = Menu(app, tr("Hay una versión nueva: la {v}").format(v=info.version), con_volver=False, opciones=[
		Opcion(tr("Novedades"), lambda: app.poner(Dialogo(app, tr("Novedades"), info.novedades or tr("Sin notas.")))),
		Opcion(tr("Actualizar ahora"), instalar),
		Opcion(tr("Más tarde"), lambda: app.quitar(m)),
		Opcion(tr("Omitir esta versión"), omitir)])
	app.poner(m)
