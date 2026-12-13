"""Generadores accesibles de mapas y de misiones, dentro del juego.

Todo con menús hablados: cada ajuste se cambia con izquierda y derecha, los nombres se escriben, y antes de guardar
se puede oír una descripción completa del resultado y recorrerlo con el explorador del mapa.
"""
from __future__ import annotations

import math
import random

from ..mundo import catalogo, generador
from ..mundo import geometria as geo
from ..nucleo.i18n import tr
from ..simulacion import datos, generador_misiones
from ..simulacion.modos import TIPOS_OBJETIVO, describir_objetivo
from . import ayudas, partida
from .menus import Dialogo, EntradaTexto, Menu, Opcion, ajuste, confirmar
from .pantallas_partida import ExploradorMapa

PAISAJES = [("", "el del bioma"), ("nieve", "nieve"), ("ruinas", "ciudad en ruinas"), ("selva", "selva"), ("volcan", "isla volcánica"),
			("bocage", "bocage: campos con setos altos"), ("estepa", "estepa llana"), ("montana", "montaña"), ("tropical", "trópico")]


BIOMAS = [("campo", "campo y pueblos"), ("desierto", "desierto"), ("costa", "costa con desembarco"), ("islas", "islas"), ("puerto", "ciudad portuaria")]


def describir_mapa(mapa) -> list[str]:
	"""Una descripción hablada y completa de un mapa generado."""
	T = mapa.tamano
	centro = (T / 2, T / 2)
	lineas = [mapa.resumen()]
	lineas.append(tr("Bioma: {b}.").format(b=tr(dict(BIOMAS).get(mapa.bioma, mapa.bioma))))
	for eq, b in mapa.bases.items():
		lineas.append(tr("{n}: {d} del centro, cuadrícula {c}.").format(n=b["nombre"], d=ayudas.absoluta(centro, b["pos"]), c=ayudas.cuadricula(*b["pos"][:2])))
	for b in mapa.banderas:
		dueño = {"A": tr("de los Aliados"), "B": tr("del Eje")}.get(b.get("dueño"), tr("neutral"))
		lineas.append(tr("Bandera {n}, {d}: {p} del centro, cuadrícula {c}, altura {h}.").format(
			n=b["nombre"], d=dueño, p=ayudas.absoluta(centro, b["pos"]), c=ayudas.cuadricula(*b["pos"][:2]), h=geo.metros(mapa.altura(*b["pos"][:2]))))
	for t in getattr(mapa, "towns", []):
		casas = sum(1 for e in mapa.edificios if math.dist(e.centro(), t["pos"]) < t["radio"])
		lineas.append(tr("Pueblo {n}, con {c} edificios, {p} del centro.").format(n=t["nombre"], c=casas, p=ayudas.absoluta(centro, t["pos"])))
	for p in mapa.pistas:
		lineas.append(tr("{n}, de {l} de largo.").format(n=p["nombre"], l=geo.metros(p["largo"])))
	agua = sum(1 for h in mapa.alturas if h < 0) / max(1, len(mapa.alturas))
	lineas.append(tr("Agua: {p} por ciento del mapa.").format(p=int(agua * 100)))
	cuenta: dict = {}
	for v in mapa.vehiculos:
		n = datos.vehiculos().get(v["tipo"], {}).get("nombre", v["tipo"])
		cuenta[n] = cuenta.get(n, 0) + 1
	if cuenta:
		lineas.append(tr("Vehículos: {l}.").format(l=", ".join(f"{c} {n}" for n, c in cuenta.items())))
	lineas.append(tr("Obstáculos y vegetación: {n}.").format(n=len(mapa.obstaculos)))
	return lineas


class GeneradorMapas(Menu):
	musica = "generador"

	def __init__(self, app, ficha: dict | None = None):
		self.f = dict(ficha) if ficha else generador.ficha_por_defecto("campo", random.randrange(1, 99999))
		if not ficha:
			self.f["nombre"] = tr("Mi mapa")
		self.mapa = None
		super().__init__(app, tr("Generador de mapas"), self._ops, ayuda=tr("Elige los ajustes, genera y escucha la descripción, explóralo y guárdalo para jugarlo."))

	def _poner(self, clave):
		def f(v):
			self.f[clave] = v
			self.mapa = None
		return f

	def _ops(self):
		f = self.f
		return [
			Opcion(lambda: tr("Nombre: {n}").format(n=f.get("nombre", "")), lambda: self.app.poner(EntradaTexto(self.app, tr("Nombre del mapa"), lambda v: v and self._poner("nombre")(v), f.get("nombre", ""), 40)),
				   tr("El nombre con el que aparecerá el mapa en las listas. Intro para escribirlo.")),
			Opcion(lambda: tr("Descripción: {d}").format(d=f.get("descripcion") or tr("ninguna")),
				   lambda: self.app.poner(EntradaTexto(self.app, tr("Descripción"), self._poner("descripcion"), f.get("descripcion", ""), 200)),
				   tr("Una frase que se dice al elegir el mapa. Intro para escribirla.")),
			ajuste(tr("Bioma"), [(b, tr(n)) for b, n in BIOMAS], f["bioma"], self._bioma,
				   tr("Campo: valles y ríos. Desierto: dunas. Costa: desembarco desde un portaaviones. Islas: solo por mar y aire. Puerto: muelles y bahía.")),
			ajuste(tr("Paisaje"), [(p, tr(n)) for p, n in PAISAJES], f.get("paisaje", ""), self._poner("paisaje"),
				   tr("Cambia la vegetación, el suelo, los pasos, el ambiente y el eco: nieve, ruinas, selva, volcán, bocage, estepa, montaña o trópico.")),
			ajuste(tr("Ejército del primer bando"), self._ejercitos(), f.get("equipos", {}).get("A", {}).get("nacion", ""), self._nacion("A"),
				   lambda: datos.nacion(f.get("equipos", {}).get("A", {}).get("nacion", "")).get("descripcion", "") or tr("Armas y vehículos genéricos.")),
			ajuste(tr("Ejército del segundo bando"), self._ejercitos(), f.get("equipos", {}).get("B", {}).get("nacion", ""), self._nacion("B"),
				   lambda: datos.nacion(f.get("equipos", {}).get("B", {}).get("nacion", "")).get("descripcion", "") or tr("Armas y vehículos genéricos.")),
			ajuste(tr("Helipuertos"), [(False, tr("no")), (True, tr("sí"))], bool(f.get("helicopteros", False)), self._poner("helicopteros"),
				   tr("Helicópteros en las bases, para los ejércitos que los tienen (Vietnam, Corea).")),
			ajuste(tr("Tamaño"), [(t, tr("{t} metros de lado").format(t=t)) for t in (600, 800, 1000, 1200, 1500, 1800, 2200, 2800, 3400, 4000)], f["tamano"], self._poner("tamano"),
				   tr("Los mapas de costa y de islas tienen como mínimo 1000 metros: el portaaviones necesita mar abierto.")),
			ajuste(tr("Relieve"), [(v / 10, tr("{p} por ciento").format(p=v * 10)) for v in range(0, 11)], f["relieve"], self._poner("relieve"), tr("Cuánto suben y bajan las colinas.")),
			ajuste(tr("Banderas"), [(n, str(n)) for n in range(1, 11)], f["num_banderas"], self._poner("num_banderas"), tr("Cuántas banderas se disputan. Más banderas, partidas más largas y repartidas.")),
			ajuste(tr("Pueblos"), [(n, str(n)) for n in range(0, 7)], f["num_pueblos"], self._poner("num_pueblos"), tr("Cuántos pueblos con casas, calles y plantas hay. En ellos el escáner y las puertas ayudan a moverse.")),
			ajuste(tr("Vegetación"), [(v / 10, tr("{p} por ciento").format(p=v * 10)) for v in range(0, 11)], f["vegetacion"], self._poner("vegetacion"), tr("Cuántos árboles, setos y matorrales hay. Tapan la vista y amortiguan el sonido.")),
			ajuste(tr("Aviación"), [(True, tr("sí")), (False, tr("no"))], f["aviacion"], self._poner("aviacion"), tr("Pistas, cazas y bombarderos.")),
			ajuste(tr("Blindados"), [(True, tr("sí")), (False, tr("no"))], f["blindados"], self._poner("blindados"), tr("Jeeps, transportes y tanques.")),
			ajuste(tr("Armada"), [(True, tr("sí")), (False, tr("no"))], f["armada"], self._poner("armada"), tr("Lanchas y destructores donde haya agua.")),
			Opcion(lambda: tr("Semilla: {s}").format(s=f["semilla"]), lambda: self.app.poner(EntradaTexto(self.app, tr("Semilla (un número)"), self._semilla, str(f["semilla"]), 9, numerico=True)),
				   tr("Con la misma semilla y los mismos ajustes sale siempre el mismo mapa.")),
			Opcion(tr("Otra semilla al azar"), self._azar, tr("Cambia la semilla por otra al azar: con los mismos ajustes saldrá un mapa distinto.")),
			Opcion(tr("Generar y describir"), self._generar, tr("Crea el mapa con estos ajustes y describe por voz cómo es: tamaño, banderas, pueblos, agua y bases.")),
			Opcion(tr("Explorar el mapa"), self._explorar, tr("Recorre el mapa generado con las flechas sin jugar: se dice qué hay en cada casilla.")),
			Opcion(tr("Guardar el mapa"), self._guardar, tr("Guarda el mapa entre tus mapas para jugarlo en la partida rápida y en el generador de misiones.")),
			Opcion(tr("Guardar y jugar una partida rápida"), self._jugar, tr("Guarda el mapa y empieza una partida rápida en él.")),
			Opcion(tr("Abrir uno de tus mapas para cambiarlo"), self._abrir, tr("Elige uno de los mapas que has guardado para cambiar sus ajustes o borrarlo.")),
		]

	@staticmethod
	def _ejercitos():
		out = [("", tr("genérico"))]
		for era, nombre in datos.eras().items():
			for n in datos.naciones_de_era(era):
				out.append((n, tr("{n} ({e})").format(n=datos.nacion(n).get('nombre', n), e=tr(nombre))))
		return out

	def _nacion(self, eq):
		def f(v):
			eqs = self.f.setdefault("equipos", {})
			nombre = datos.nacion(v).get("nombre") if v else (tr("Aliados") if eq == "A" else tr("Eje"))
			eqs[eq] = {"nombre": nombre, **({"nacion": v} if v else {})}
			if datos.nacion(v).get("vehiculos", {}).get("helicoptero"):
				self.f["helicopteros"] = True
			self.mapa = None
		return f

	def _bioma(self, v):

		self.f["bioma"] = v
		self.f["armada"] = v in ("costa", "islas", "puerto")
		self.mapa = None

	def _semilla(self, v):
		try:
			self.f["semilla"] = int(v)
			self.mapa = None
		except ValueError:
			self.app.sonar("ui_error")

	def _azar(self):
		self.f["semilla"] = random.randrange(1, 999999)
		self.mapa = None
		self.decir(tr("Semilla {s}.").format(s=self.f["semilla"]))

	def _construir(self):
		errores = generador.validar_ficha(self.f)
		if errores:
			self.app.poner(Dialogo(self.app, tr("Hay que corregir"), errores))
			return None
		if self.mapa is None:
			self.app.voz.decir(tr("Generando..."), True)
			self.f["id"] = self.f.get("id") or "u_nuevo"
			self.mapa = catalogo.construir(self.f)
		return self.mapa

	def _generar(self):
		m = self._construir()
		if m is not None:
			self.app.poner(Dialogo(self.app, tr("Mapa generado"), describir_mapa(m)))

	def _explorar(self):
		m = self._construir()
		if m is not None:
			centro = (m.tamano / 2, m.tamano / 2, m.altura(m.tamano / 2, m.tamano / 2))
			self.app.poner(ExploradorMapa(self.app, m, centro, 0.0))

	def _guardar(self) -> str | None:
		if self._construir() is None:
			return None
		mid = catalogo.guardar_usuario(self.f)
		self.f["id"] = mid
		self.decir(tr("Mapa guardado como {n}. Ya aparece en Partida rápida y en el generador de misiones.").format(n=self.f["nombre"]))
		return mid

	def _jugar(self):
		mid = self._guardar()
		if mid:
			partida.iniciar_local(self.app, catalogo.ficha(mid) or self.f, "conquista")

	def _abrir(self):
		mias = [f for f in catalogo.fichas() if f.get("_usuario")]
		if not mias:
			self.decir(tr("Todavía no has guardado ningún mapa."))
			return

		def abrir(f):
			def g():
				self.app.quitar(m)
				self.f = {k: v for k, v in f.items() if not k.startswith("_")}
				self.mapa = None
				self.decir(tr("Abierto {n}.").format(n=f["nombre"]))
			return g

		def borrar(f):
			def g():
				confirmar(self.app, tr("¿Borrar el mapa {n}?").format(n=f["nombre"]), lambda: (catalogo.borrar_usuario(f), self.app.quitar(m), self.decir(tr("Borrado."))))
			return g
		ops = []
		for f in mias:
			ops.append(Opcion(f["nombre"], abrir(f), tr("Carga los ajustes de este mapa en el generador para cambiarlo.")))
			ops.append(Opcion(tr("Borrar {n}").format(n=f["nombre"]), borrar(f), tr("Borra este mapa de tus mapas. Pregunta antes.")))
		m = Menu(self.app, tr("Tus mapas"), ops)
		self.app.poner(m)


# ====================================================================== misiones
class GeneradorMisiones(Menu):
	musica = "generador"

	def __init__(self, app):
		self.fichas = catalogo.fichas()
		self.mapa_id = self.fichas[0]["id"]
		self.plantilla = "asalto"
		self.equipo = "A"
		self.dificultad = "normal"
		self.bots = 10
		self.tickets = 150
		self.semilla = random.randrange(1, 999999)
		self.nombre = ""
		self.mision: dict | None = None
		super().__init__(app, tr("Generador de misiones"), self._ops,
						 ayuda=tr("Elige mapa y plantilla, genera, escucha el briefing, cambia los objetivos si quieres y guárdala o juégala."))

	def _set(self, clave):
		def f(v):
			setattr(self, clave, v)
			self.mision = None
		return f

	def _ops(self):
		ops = [
			ajuste(tr("Mapa"), [(f["id"], f["nombre"] + (tr(" (tuyo)") if f.get("_usuario") else "")) for f in self.fichas], self.mapa_id, self._set("mapa_id"), tr("El mapa donde ocurre la misión, de serie o tuyo.")),
			ajuste(tr("Plantilla"), [(k, tr(v[0])) for k, v in generador_misiones.PLANTILLAS.items()], self.plantilla, self._set("plantilla"),
				   lambda: tr(generador_misiones.PLANTILLAS[self.plantilla][1])),
			ajuste(tr("Tu equipo"), [("A", tr("Aliados")), ("B", tr("Eje"))], self.equipo, self._set("equipo"), tr("El bando con el que juegas la misión.")),
			ajuste(tr("Dificultad"), [("facil", tr("fácil (recluta)")), ("normal", tr("normal (regular)")), ("dificil", tr("difícil (veterano)")), ("elite", tr("élite")), ("personalizado", tr("personalizado (data, datos, ia.json)"))], self.dificultad, self._set("dificultad"), tr("Lo bien que juegan los enemigos de la misión.")),
			ajuste(tr("Soldados por equipo"), [(n, str(n)) for n in (4, 6, 8, 10, 12, 16, 20)], self.bots, self._set("bots"), tr("Cuántos soldados tiene cada bando.")),
			ajuste(tr("Tickets"), [(n, str(n)) for n in (50, 100, 150, 200, 300)], self.tickets, self._set("tickets"), tr("Los tickets de cada equipo: si el tuyo se queda sin ellos, la misión fracasa.")),
			Opcion(lambda: tr("Nombre: {n}").format(n=self.nombre or tr("automático")),
				   lambda: self.app.poner(EntradaTexto(self.app, tr("Nombre de la misión (vacío: automático)"), self._set("nombre"), self.nombre, 60)),
				   tr("El nombre de la misión. Si lo dejas vacío, se inventa uno.")),
			Opcion(lambda: tr("Semilla: {s}").format(s=self.semilla), lambda: self._set("semilla")(random.randrange(1, 999999)) or self.decir(tr("Semilla {s}.").format(s=self.semilla)),
				   tr("Intro cambia la semilla al azar: otra variante de la misma plantilla.")),
			Opcion(tr("Generar y oír el briefing"), self._generar, tr("Crea la misión con estos ajustes y lee su briefing: qué pasa y qué hay que hacer.")),
			Opcion(tr("Editar los objetivos"), self._editar, tr("Cambia, ordena, quita o añade objetivos a la misión generada."), visible=lambda: self.mision is not None),
			Opcion(tr("Jugar"), self._jugar, tr("Juega ahora la misión generada."), visible=lambda: self.mision is not None),
			Opcion(tr("Guardar"), self._guardar, tr("Guarda la misión en Misiones para jugarla cuando quieras."), visible=lambda: self.mision is not None),
		]
		return ops

	def _generar(self):
		f = catalogo.ficha(self.mapa_id)
		if f is None:
			return
		self.app.voz.decir(tr("Generando..."), True)
		self.mision = generador_misiones.generar(f, self.plantilla, self.equipo, self.dificultad, self.semilla, self.bots, self.tickets, self.nombre)
		self.app.poner(Dialogo(self.app, tr("Briefing"), self.mision["briefing"].replace(". ", ".\n").replace(": ", ":\n")))

	def _rehacer_briefing(self):
		self.mision["briefing"] = generador_misiones.briefing(self.mision)

	def _editar(self):
		self.app.poner(EditorObjetivos(self.app, self))

	def _jugar(self):
		m = self.mision
		partida.iniciar_local(self.app, m["ficha_mapa"], "mision", dificultad=m["dificultad"], equipo=m["equipo_jugador"], mision=m)

	def _guardar(self):
		errores = generador_misiones.validar(self.mision)
		if errores:
			self.app.poner(Dialogo(self.app, tr("Hay que corregir"), errores))
			return
		generador_misiones.guardar_usuario(self.mision)
		self.decir(tr("Misión guardada. La tienes en el menú Misiones."))


class EditorObjetivos(Menu):
	def __init__(self, app, gen: GeneradorMisiones):
		self.gen = gen
		self.mapa = catalogo.construir(gen.mision["ficha_mapa"])
		super().__init__(app, tr("Objetivos de la misión"), self._ops, ayuda=tr("Intro sobre un objetivo para cambiarlo, moverlo o quitarlo."))

	def _sim(self):
		class S:
			pass
		s = S()
		s.banderas = self.mapa.banderas
		return s

	def _ops(self):
		objs = self.gen.mision["objetivos"]
		ops = [Opcion(f"{i + 1}. {describir_objetivo(self._sim(), o)}", self._uno(i), tr("Intro para ajustar este objetivo, moverlo o quitarlo.")) for i, o in enumerate(objs)]
		ops.append(Opcion(tr("Añadir un objetivo"), self._añadir, tr("Elige un tipo de objetivo y se añade al final de la misión.")))
		return ops

	def _uno(self, i):
		def f():
			objs = self.gen.mision["objetivos"]
			o = objs[i]
			ops = []
			if "bandera" in o or o["tipo"] in ("capturar", "defender", "destruir", "proteger", "sigilo", "eliminar_oficial", "rescatar", "recoger",
												 "puesto_tirador", "contener", "contrafrancotirador"):
				ops.append(ajuste(tr("Bandera"), [(k, b["nombre"]) for k, b in enumerate(self.mapa.banderas)], o.get("bandera", 0), lambda v: o.__setitem__("bandera", v), tr("La bandera o el lugar donde se cumple este objetivo.")))
			if "segundos" in o or o["tipo"] in ("defender", "proteger", "sobrevivir"):
				ops.append(ajuste(tr("Segundos"), [(s, str(s)) for s in (30, 60, 90, 120, 180, 240, 300, 600)], o.get("segundos", 120), lambda v: o.__setitem__("segundos", v), tr("Cuántos segundos hay que aguantar.")))
			if o["tipo"] in ("eliminar", "destruir_vehiculos", "contener", "contrafrancotirador"):
				ops.append(ajuste(tr("Cantidad"), [(n, str(n)) for n in (1, 2, 3, 5, 8, 10, 15, 20, 30)], o.get("cantidad", 5), lambda v: o.__setitem__("cantidad", v), tr("Cuántos enemigos o vehículos hay que abatir.")))
			if o["tipo"] == "llegar":
				zonas = [z.nombre for z in self.mapa.zonas]
				ops.append(ajuste(tr("Lugar"), [(z, z) for z in zonas], o.get("zona", zonas[0] if zonas else ""), lambda v: (o.__setitem__("zona", v), o.pop("bandera", None)), tr("La zona del mapa a la que hay que llegar.")))
			ops.append(Opcion(tr("Subir"), lambda: self._mover(i, -1), tr("Pone este objetivo antes que el anterior.")))
			ops.append(Opcion(tr("Bajar"), lambda: self._mover(i, 1), tr("Pone este objetivo después del siguiente.")))
			ops.append(Opcion(tr("Quitar"), lambda: self._quitar(i), tr("Quita este objetivo de la misión.")))
			ops.append(Opcion(tr("Listo"), lambda: (self.gen._rehacer_briefing(), self.app.quitar(sub)), tr("Guarda los cambios del objetivo, rehace el briefing y vuelve a la lista.")))
			sub = Menu(self.app, describir_objetivo(self._sim(), o), ops, al_escape=lambda: (self.gen._rehacer_briefing(), self.app.quitar(sub)))
			self.app.poner(sub)
		return f

	def _mover(self, i, d):
		objs = self.gen.mision["objetivos"]
		j = i + d
		if 0 <= j < len(objs):
			objs[i], objs[j] = objs[j], objs[i]
			self.gen._rehacer_briefing()
			self.app.quitar(self.app.pila[-1])
			self.decir(tr("Movido."))
		else:
			self.app.sonar("ui_borde")

	def _quitar(self, i):
		objs = self.gen.mision["objetivos"]
		if len(objs) <= 1:
			self.decir(tr("La misión necesita al menos un objetivo."))
			return
		objs.pop(i)
		self.gen._rehacer_briefing()
		self.app.quitar(self.app.pila[-1])
		self.decir(tr("Quitado."))

	def _añadir(self):
		nombres = {"capturar": tr("Capturar una bandera"), "defender": tr("Defender una bandera"), "destruir": tr("Destruir un depósito"),
				   "eliminar": tr("Abatir enemigos"), "llegar": tr("Llegar a un lugar"), "sobrevivir": tr("Aguantar un tiempo"),
				   "proteger": tr("Proteger un depósito propio"), "destruir_vehiculos": tr("Destruir vehículos"),
				   "sigilo": tr("Llegar sin ser visto"), "eliminar_oficial": tr("Eliminar a un oficial"), "rescatar": tr("Rescatar a un prisionero"),
				   "recoger": tr("Recoger documentos"), "puesto_tirador": tr("Subir a un puesto de tirador"),
				   "contener": tr("Contener al enemigo desde lo alto"), "contrafrancotirador": tr("Cazar francotiradores")}
		con_bandera = ("capturar", "defender", "destruir", "proteger", "sigilo", "eliminar_oficial", "rescatar", "recoger", "puesto_tirador",
					   "contener", "contrafrancotirador")

		def añadir(t):
			def f():
				o = {"tipo": t}
				if t in con_bandera:
					o["bandera"] = 0
				if t == "sigilo":
					o["radio"] = 30
				if t == "rescatar":
					o["radio"] = 35
				if t == "contener":
					o.update(cantidad=8, oleada=4, cada=30, segundos=420)
				if t == "contrafrancotirador":
					o["cantidad"] = 3
				if t in ("defender", "proteger", "sobrevivir"):
					o["segundos"] = 120
				if t in ("eliminar", "destruir_vehiculos"):
					o["cantidad"] = 5 if t == "eliminar" else 2
				if t in ("destruir", "proteger"):
					o["vida"] = 600
				if t == "llegar":
					o["zona"] = self.mapa.zonas[0].nombre if self.mapa.zonas else ""
				self.gen.mision["objetivos"].append(o)
				self.gen._rehacer_briefing()
				self.app.quitar(m)
				self.decir(tr("Añadido al final. Intro sobre él para ajustarlo."))
			return f
		m = Menu(self.app, tr("Tipo de objetivo"), [Opcion(nombres[t], añadir(t), tr("Añade al final un objetivo de este tipo; luego puedes ajustarlo.")) for t in TIPOS_OBJETIVO])
		self.app.poner(m)
