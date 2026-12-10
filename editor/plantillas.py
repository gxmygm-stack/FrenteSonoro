"""Plantillas para crear contenido nuevo: armas y vehículos (con su familia y su nación), clases, asientos, ejércitos y
sus tablas de armas y vehículos, doctrinas y niveles de la IA, perfiles de jugador y sus opciones, banderas, vehículos,
ejércitos y campos nuevos de un mapa, objetivos de misión, sonidos del catálogo, frases y voces, textos traducidos y
cambios de un mod.

Cada plantilla dice dónde se añade (``destino``), qué hay que preguntar (``campos``, que la ventana convierte en un
diálogo con una etiqueta por campo) y cómo se construye el elemento con las respuestas (``construir``). Así la lógica
se prueba sin ventanas y el diálogo es siempre el mismo.

``plantillas_para(doc, ruta)`` da las que tienen sentido en el archivo abierto y en el elemento elegido.
"""
from __future__ import annotations

import copy
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from juego.nucleo import rutas
from juego.nucleo.cifrado import LEGIBLE

from editor import modelo
from editor.modelo import ErrorEdicion

log = logging.getLogger("frente.editor.plantillas")

_ID = re.compile(r"^[a-z0-9_]+$")
NINGUNA = ""


@dataclass
class Campo:
	"""Una pregunta del diálogo. tipo: texto, largo (varias líneas), id, entero, decimal, bool, eleccion o combo."""
	clave: str
	etiqueta: str
	tipo: str = "texto"
	opciones: list = field(default_factory=list)   # eleccion: [(valor, texto)]; combo: [texto]
	defecto: object = None
	ayuda: str = ""


@dataclass
class Plantilla:
	id: str
	nombre: str
	descripcion: str
	destino: tuple
	campos: list[Campo]
	construir: Callable[[dict], tuple]   # valores -> (clave o None, valor)
	vacio: object = None                 # si el destino falta, se crea con esta lista u objeto vacío
	despues_de: object = None


def comprobar_id(texto: str, que: str = "El identificador") -> str:
	t = (texto or "").strip()
	if not _ID.match(t):
		raise ErrorEdicion(f"{que} solo puede llevar minúsculas sin tilde, números y guion bajo, sin espacios: por ejemplo «fusil_largo».")
	return t


def aplicar(doc: modelo.Documento, plantilla: Plantilla, valores: dict) -> tuple:
	"""Construye el elemento y lo añade al documento en un solo paso de deshacer. Devuelve su ruta."""
	completos = {c.clave: valores.get(c.clave, c.defecto) for c in plantilla.campos}
	clave, valor = plantilla.construir(completos)
	with doc.orden():
		if plantilla.vacio is not None:
			doc.asegurar_contenedor(plantilla.destino, plantilla.vacio)
		cont = doc.obtener(plantilla.destino)
		if isinstance(cont, list) and isinstance(valor, dict) and "clave" in valor:
			if any(isinstance(x, dict) and x.get("clave") == valor["clave"] for x in cont):
				raise ErrorEdicion(f"Ya existe la clave «{valor['clave']}».")
		despues = plantilla.despues_de
		if isinstance(cont, list) and despues is not None and not (isinstance(despues, int) and 0 <= despues < len(cont)):
			despues = None
		if isinstance(cont, dict) and despues not in cont:
			despues = None
		return doc.anadir(plantilla.destino, valor, clave=clave, despues_de=despues)


# ------------------------------------------------------------------ datos de apoyo
def _data(doc: modelo.Documento) -> Path:
	return modelo.data_de(doc.ruta) or rutas.data()


def _base(doc: modelo.Documento, nombre: str) -> dict:
	"""Los datos de serie de armas, clases o vehículos (con los del propio documento si es de ese tipo)."""
	salida = {}
	try:
		d = modelo.leer_archivo(modelo.archivo_datos(_data(doc), nombre))
		salida = {k: v for k, v in d.items() if not k.startswith("_")} if isinstance(d, dict) else {}
	except (OSError, ValueError):
		log.warning("No se pudo leer %s de serie", nombre, exc_info=True)
	if doc.tipo == nombre and isinstance(doc.datos, dict):
		for k, v in doc.datos.items():
			if not k.startswith("_"):
				salida[k] = {**salida.get(k, {}), **v} if isinstance(v, dict) and isinstance(salida.get(k), dict) else v
	return salida


def _opciones_ids(datos: dict, vacia: str | None = None) -> list:
	ops = [(NINGUNA, vacia)] if vacia else []
	for k, v in datos.items():
		nombre = v.get("nombre", "") if isinstance(v, dict) else ""
		ops.append((k, f"{k}, {nombre}" if nombre else k))
	return ops


def _primero(datos: dict, campo: str, valor) -> dict | None:
	for v in datos.values():
		if isinstance(v, dict) and v.get(campo) == valor:
			return copy.deepcopy(v)
	return None


def _despues(ruta: tuple, destino: tuple):
	"""Si el elemento elegido está dentro del destino, el nuevo va justo detrás de él."""
	if len(ruta) > len(destino) and tuple(ruta[:len(destino)]) == tuple(destino):
		return ruta[len(destino)]
	return None


def _dentro(ruta: tuple, n: int):
	return ruta[n] if len(ruta) > n else None


# ------------------------------------------------------------------ armas, clases y vehículos
ARMA_VACIA = {
	"bala": {"arquetipo": "fusil", "daño": 30, "alcance": 150, "cadencia": 2.0, "cargador": 10, "reserva": 60, "recarga": 2.5, "dispersion": 1.0,
			 "daño_vehiculo": 5, "blindaje_1": 0.1, "blindaje_2": 0.0, "sonido": "disparo_fusil", "sonido_recarga": "recarga_fusil", "caida": 0.5},
	"proyectil": {"arquetipo": "antitanque", "daño": 100, "alcance": 200, "cadencia": 0.3, "cargador": 1, "reserva": 5, "recarga": 4.0,
				  "velocidad": 80, "radio": 4, "daño_vehiculo": 300, "blindaje_1": 1.0, "blindaje_2": 0.8},
	"lanzar": {"arquetipo": "granada", "daño": 100, "alcance": 30, "cadencia": 1.0, "cargador": 1, "reserva": 2, "mecha": 3.0, "radio": 6},
	"colocar": {"arquetipo": "mina", "daño": 400, "cargador": 1, "reserva": 3, "radio": 3},
	"herramienta": {"arquetipo": "reparacion", "alcance": 3, "cadencia": 1.0, "potencia": 20},
	"observar": {"arquetipo": "observar", "alcance": 600},
	"cuerpo": {"arquetipo": "cuchillo", "daño": 55, "daño_sigilo": 200, "alcance": 2.2, "cadencia": 1.4, "sonido": "cuchillo_tajo", "silencioso": True},
	"carga": {"arquetipo": "explosivo", "daño": 260, "radio": 11, "mecha": 10.0, "cargador": 1, "reserva": 1, "daño_vehiculo": 1100,
			  "blindaje_1": 1.0, "blindaje_2": 1.0, "sonido": "carga_colocar", "sonido_explosion": "explosion_carga"},
	"llama": {"arquetipo": "lanzallamas", "daño": 9, "alcance": 25, "cono": 9, "cadencia": 10, "cargador": 80, "reserva": 80, "recarga": 5.0,
			  "dispersion": 0, "daño_vehiculo": 3, "blindaje_1": 0.3, "blindaje_2": 0.05, "automatica": True, "sonido": "lanzallamas"},
	"mortero": {"arquetipo": "mortero", "daño": 150, "radio": 9, "alcance": 320, "alcance_min": 40, "cadencia": 0.45, "cargador": 1, "reserva": 12,
				"recarga": 2.0, "dispersion": 6, "velocidad": 0, "gravedad": 1.0, "daño_vehiculo": 220, "blindaje_1": 0.7, "blindaje_2": 0.25,
				"sonido": "disparo_mortero", "sonido_explosion": "explosion_mortero"},
}
SIN_FAMILIA = "(ninguna: arma genérica)"
LOCOMOCION_POR_CATEGORIA = {"tierra": "rueda", "aire": "aire", "agua": "agua", "fijo": "fijo"}
CAMPOS_MAPA_NUEVOS = {"paisaje": "", "guerra": "segunda_guerra", "historico": False, "orden_banderas": False, "nombres_banderas": [],
					  "nombre_volcan": "", "helicopteros": False}


def _genericos(datos: dict) -> dict:
	"""Las armas o los vehículos genéricos (sin «base»): las familias de las que salen los históricos."""
	return {k: v for k, v in datos.items() if isinstance(v, dict) and "base" not in v}


def _opciones_naciones(doc) -> list:
	naciones = _naciones(doc)
	return [(NINGUNA, "(ninguna)")] + [(k, f"{k}, {v.get('nombre', '')}" if isinstance(v, dict) and v.get("nombre") else k) for k, v in naciones.items()]


def _naciones(doc) -> dict:
	from editor import esquemas
	salida = esquemas.datos_conocidos(_data(doc), "naciones", doc.ruta)
	for m in esquemas.carpetas_mod(_data(doc)):
		for k, v in (esquemas.leer(m / "datos" / f"naciones{LEGIBLE}") or {}).items():
			if not str(k).startswith("_") and k not in salida:
				salida[k] = v
	if doc.tipo == modelo.NACIONES and isinstance(doc.datos, dict):
		salida.update({k: v for k, v in doc.datos.items() if not str(k).startswith("_")})
	return salida


def _plantilla_arma(doc, ruta) -> Plantilla:
	destino = ()
	base = _base(doc, modelo.ARMAS)
	familias = _genericos(base)

	def construir(v):
		ident = comprobar_id(v["id"])
		familia = v.get("base") or NINGUNA
		modo = v.get("modo") or NINGUNA
		if familia:
			if familia not in familias:
				raise ErrorEdicion(f"La familia «{familia}» no es un arma genérica.")
			arma = copy.deepcopy(familias[familia])
			arma.pop("descripcion", None)
			arma["base"] = familia
			modo = modo or arma.get("modo", "bala")
		else:
			modo = modo or "bala"
			arma = _primero(base, "modo", modo) or copy.deepcopy(ARMA_VACIA.get(modo, {}))
		arma.update({"nombre": v["nombre"].strip() or ident, "modo": modo})
		if v.get("nacion"):
			arma["nacion"] = v["nacion"]
		else:
			arma.pop("nacion", None)
		return ident, arma
	return Plantilla(
		"arma", "Arma nueva", "Crea un arma copiando su familia genérica (o, sin familia, una del mismo modo), para cambiar después sus valores.", destino,
		[Campo("id", "Identificador", "id", defecto="arma_nueva", ayuda="Nombre interno, sin espacios ni tildes. Las clases, los vehículos y los ejércitos usan este identificador."),
		 Campo("nombre", "Nombre", defecto="Arma nueva", ayuda="Nombre que se dice en el juego."),
		 Campo("base", "Familia (base)", "eleccion", [(NINGUNA, SIN_FAMILIA)] + _opciones_ids(familias), NINGUNA,
			   "Arma genérica de la que sale: fusil, subfusil, mortero, lanzallamas... Se copian sus valores y cada ejército la usa en lugar de "
			   "la genérica. Elige «ninguna» para crear un arma genérica nueva."),
		 Campo("nacion", "Ejército (nación)", "eleccion", _opciones_naciones(doc), NINGUNA, "Ejército al que pertenece el arma (informativo)."),
		 Campo("modo", "Modo de disparo", "eleccion", [(NINGUNA, "(el de la familia; sin familia, bala)")] + [(m, m) for m in modelo.MODOS_ARMA], NINGUNA,
			   "bala: impacto inmediato; proyectil: vuela y cae; lanzar: granada; colocar: mina; herramienta: reparar o curar; observar: prismáticos; "
			   "cuerpo: cuchillo; carga: explosivo; llama: lanzallamas; mortero: tiro en parábola.")],
		construir, despues_de=_dentro(ruta, 0))


def _plantilla_clase(doc, ruta) -> Plantilla:
	base = _base(doc, modelo.CLASES)
	armas = _base(doc, modelo.ARMAS)
	modelo_clase = next((copy.deepcopy(v) for v in base.values() if isinstance(v, dict)), {})
	ranuras = list(modelo_clase.get("armas", []))[:5]
	campos = [Campo("id", "Identificador", "id", defecto="clase_nueva", ayuda="Nombre interno de la clase, sin espacios ni tildes."),
			  Campo("nombre", "Nombre", defecto="Clase nueva"),
			  Campo("descripcion", "Descripción", "largo", defecto="", ayuda="Lo que se lee al elegir la clase.")]
	for i in range(5):
		campos.append(Campo(f"ranura{i + 1}", f"Ranura {i + 1}", "eleccion", _opciones_ids(armas, "(vacía)"), ranuras[i] if i < len(ranuras) else NINGUNA,
							f"Arma de la ranura {i + 1}: se elige en el juego con la tecla {i + 1}."))
	campos.append(Campo("principales", "Otras armas principales permitidas (separadas por comas)", defecto=", ".join(modelo_clase.get("principales", [])),
						ayuda="Armas que se pueden elegir en la ranura 1 antes de la partida, por su identificador. Vacío: solo la de la ranura 1."))
	campos += [Campo("granadas", "Granadas", "entero", defecto=int(modelo_clase.get("granadas", 1))),
			   Campo("vida", "Vida", "entero", defecto=int(modelo_clase.get("vida", 100))),
			   Campo("velocidad", "Velocidad (1 es normal)", "decimal", defecto=float(modelo_clase.get("velocidad", 1.0)))]

	def construir(v):
		ident = comprobar_id(v["id"])
		elegidas = [v[f"ranura{i + 1}"] for i in range(5) if v.get(f"ranura{i + 1}")]
		if not elegidas:
			raise ErrorEdicion("La clase necesita al menos un arma.")
		principales = [a.strip() for a in (v.get("principales") or "").split(",") if a.strip()]
		malas = [a for a in principales if a not in armas]
		if malas:
			raise ErrorEdicion(f"Estas armas principales no existen: {', '.join(malas)}.")
		if v.get("ranura1") and principales and v["ranura1"] not in principales:
			principales.insert(0, v["ranura1"])
		clase = {"nombre": v["nombre"].strip() or ident, "descripcion": v["descripcion"], "armas": elegidas,
				 "granadas": int(v["granadas"]), "vida": int(v["vida"]), "velocidad": float(v["velocidad"])}
		if principales:
			clase["principales"] = principales
		return ident, clase
	return Plantilla("clase", "Clase nueva", "Crea una clase de soldado con sus armas en las ranuras 1 a 5.", (), campos, construir,
					 despues_de=_dentro(ruta, 0))


def _plantilla_vehiculo(doc, ruta) -> Plantilla:
	base = _base(doc, modelo.VEHICULOS)
	armas = _base(doc, modelo.ARMAS)
	familias = {k: x for k, x in _genericos(base).items() if x.get("base") is not True}

	def construir(v):
		ident = comprobar_id(v["id"])
		familia = v.get("base") or NINGUNA
		cat = v.get("categoria") or NINGUNA
		if familia:
			if familia not in familias:
				raise ErrorEdicion(f"La familia «{familia}» no es un vehículo genérico.")
			veh = copy.deepcopy(familias[familia])
			veh.pop("descripcion", None)
			veh["base"] = familia
			veh["modelo"] = familia
			cat = cat or veh.get("categoria", "tierra")
			if cat != veh.get("categoria"):
				veh["locomocion"] = LOCOMOCION_POR_CATEGORIA[cat]
		else:
			cat = cat or "tierra"
			veh = _primero(base, "categoria", cat) or {"locomocion": LOCOMOCION_POR_CATEGORIA[cat], "vida": 300, "blindaje": 0, "velocidad_max": 10,
													 "asientos": [{"nombre": "conductor", "armas": []}]}
		veh.update({"nombre": v["nombre"].strip() or ident, "categoria": cat})
		if v.get("nacion"):
			veh["nacion"] = v["nacion"]
		else:
			veh.pop("nacion", None)
		asientos = veh.get("asientos")
		if not isinstance(asientos, list) or not asientos:
			veh["asientos"] = asientos = [{"nombre": "conductor" if cat != "fijo" else "artillero", "armas": []}]
		if v.get("arma"):
			asientos[0]["armas"] = [v["arma"]]
		return ident, veh
	return Plantilla(
		"vehiculo", "Vehículo nuevo", "Crea un vehículo copiando su familia genérica (o, sin familia, uno de la misma categoría), con sus asientos y sus armas.", (),
		[Campo("id", "Identificador", "id", defecto="vehiculo_nuevo", ayuda="Nombre interno, sin espacios ni tildes. Los mapas y los ejércitos lo usan como tipo."),
		 Campo("nombre", "Nombre", defecto="Vehículo nuevo"),
		 Campo("base", "Familia (base)", "eleccion", [(NINGUNA, "(ninguna: vehículo genérico)")] + _opciones_ids(familias), NINGUNA,
			   "Vehículo genérico del que sale: jeep, tanque, caza, helicoptero... Se copian sus valores y cada ejército lo pone donde el mapa "
			   "pone ese genérico. Elige «ninguna» para crear un genérico nuevo."),
		 Campo("nacion", "Ejército (nación)", "eleccion", _opciones_naciones(doc), NINGUNA, "Ejército al que pertenece el vehículo."),
		 Campo("categoria", "Categoría", "eleccion", [(NINGUNA, "(la de la familia; sin familia, tierra)")] + [(c, c) for c in modelo.CATEGORIAS_VEHICULO], NINGUNA,
			   "tierra, aire, agua o fijo (emplazamientos como el antiaéreo). Un helicóptero es de aire con locomoción helicoptero."),
		 Campo("arma", "Arma del primer asiento", "eleccion", _opciones_ids(armas, "(la del vehículo copiado)"), NINGUNA,
			   "Arma de quien conduce. Los demás asientos se añaden después con la plantilla «Asiento».")],
		construir, despues_de=_dentro(ruta, 0))


def _plantilla_asiento(doc, vehiculo: str, ruta) -> Plantilla:
	armas = _base(doc, modelo.ARMAS)
	destino = (vehiculo, "asientos")

	def construir(v):
		asiento = {"nombre": v["nombre"].strip() or "pasajero", "armas": [v["arma"]] if v.get("arma") else []}
		if v.get("torreta"):
			asiento["torreta"] = True
		if v.get("propias"):
			asiento["propias"] = True
		return None, asiento
	return Plantilla(
		"asiento", f"Asiento para {vehiculo}", "Añade un asiento al vehículo. El primero de la lista es el de quien conduce.", destino,
		[Campo("nombre", "Nombre del asiento", defecto="pasajero"),
		 Campo("arma", "Arma", "eleccion", _opciones_ids(armas, "(sin arma)"), NINGUNA),
		 Campo("torreta", "El arma gira con las flechas (torreta)", "bool", defecto=False),
		 Campo("propias", "Puede usar sus propias armas", "bool", defecto=False)],
		construir, vacio=[], despues_de=_despues(ruta, destino))


def _plantilla_arma_en_lista(doc, destino: tuple, ruta, que: str) -> Plantilla:
	armas = _base(doc, modelo.ARMAS)

	def construir(v):
		if not v.get("arma"):
			raise ErrorEdicion("Elige un arma.")
		return None, v["arma"]
	return Plantilla("arma_lista", f"Arma para {que}", "Añade un arma existente a la lista.", destino,
					 [Campo("arma", "Arma", "eleccion", _opciones_ids(armas), next(iter(armas), NINGUNA))], construir, vacio=[],
					 despues_de=_despues(ruta, destino))


def _plantilla_sobrescribir(doc, ruta) -> Plantilla:
	"""En un mod: copia un elemento de serie para cambiar lo que se quiera."""
	data = _data(doc)
	try:
		d = modelo.leer_archivo(modelo.archivo_datos(data, doc.tipo))
		serie = {k: v for k, v in d.items() if not k.startswith("_")}
	except (OSError, ValueError):
		log.warning("No se pudieron leer los datos de serie para el mod", exc_info=True)
		serie = {}

	def construir(v):
		ident = v.get("id")
		if not ident:
			raise ErrorEdicion("Elige qué elemento de serie quieres cambiar.")
		if v.get("solo"):
			campos = [c.strip() for c in v["solo"].split(",") if c.strip()]
			faltan = [c for c in campos if c not in serie.get(ident, {})]
			if faltan:
				raise ErrorEdicion(f"«{ident}» no tiene estos campos: {', '.join(faltan)}.")
			return ident, {c: copy.deepcopy(serie[ident][c]) for c in campos}
		return ident, copy.deepcopy(serie.get(ident, {}))
	return Plantilla(
		"sobrescribir", "Cambiar un elemento de serie", "Copia al mod un elemento de serie. El mod solo necesita lo que cambia: "
		"escribe los campos que quieres cambiar, separados por comas, o déjalo vacío para copiarlo entero.", (),
		[Campo("id", "Elemento de serie", "eleccion", _opciones_ids(serie), next(iter(serie), NINGUNA)),
		 Campo("solo", "Solo estos campos (separados por comas)", defecto="", ayuda="Por ejemplo: daño, alcance. Vacío copia todos los campos.")],
		construir, despues_de=_dentro(ruta, 0))


# ------------------------------------------------------------------ mapas
def _plantillas_mapa(doc, ruta, p: tuple) -> list[Plantilla]:
	from juego.mundo import generador
	ficha = doc.obtener(p) if doc.existe(p) else {}
	if not isinstance(ficha, dict):
		return []
	t = float(ficha.get("tamano", 1000)) if modelo._num(ficha.get("tamano", 1000)) else 1000.0
	vehiculos = _base(doc, modelo.VEHICULOS)
	salida = []

	def bandera(v):
		if not v["nombre"].strip():
			raise ErrorEdicion("La bandera necesita un nombre.")
		return None, {"nombre": v["nombre"].strip(), "pos": [float(v["x"]), float(v["y"])], "dueño": v["dueño"], "radio": int(v["radio"])}
	d = p + ("banderas",)
	salida.append(Plantilla(
		"bandera", "Bandera colocada a mano", "Al poner la primera bandera a mano, el mapa deja de generar las suyas y usa solo las de "
		f"esta lista (de 1 a 10). Las posiciones van en metros, de 0 a {t:.0f}.", d,
		[Campo("nombre", "Nombre", defecto="Bandera nueva"),
		 Campo("x", "Posición este-oeste (x, metros)", "decimal", defecto=round(t / 2)),
		 Campo("y", "Posición norte-sur (y, metros)", "decimal", defecto=round(t / 2)),
		 Campo("dueño", "Dueño al empezar", "eleccion", [(e, e) for e in modelo.DUEÑOS], "neutral"),
		 Campo("radio", "Radio de captura (metros)", "entero", defecto=14)],
		bandera, vacio=[], despues_de=_despues(ruta, d)))

	def vehiculo(v):
		if not v.get("tipo"):
			raise ErrorEdicion("Elige el tipo de vehículo.")
		return None, {"tipo": v["tipo"], "equipo": v["equipo"], "pos": [float(v["x"]), float(v["y"]), float(v["z"])], "rumbo": float(v["rumbo"])}
	d = p + ("vehiculos",)
	salida.append(Plantilla(
		"vehiculo_mapa", "Vehículo colocado a mano", "Al poner el primer vehículo a mano, el mapa deja de colocar los suyos y usa solo los de "
		"esta lista. z es la altura: 0 en el agua; en tierra, la del suelo.", d,
		[Campo("tipo", "Tipo de vehículo", "eleccion", _opciones_ids(vehiculos), next(iter(vehiculos), NINGUNA)),
		 Campo("equipo", "Equipo", "eleccion", [(e, e) for e in modelo.DUEÑOS], "A"),
		 Campo("x", "Posición este-oeste (x, metros)", "decimal", defecto=round(t / 2)),
		 Campo("y", "Posición norte-sur (y, metros)", "decimal", defecto=round(t / 2)),
		 Campo("z", "Altura (z, metros)", "decimal", defecto=0.0),
		 Campo("rumbo", "Rumbo (grados, 0 es norte)", "decimal", defecto=0.0)],
		vehiculo, vacio=[], despues_de=_despues(ruta, d)))

	def base(v):
		return v["equipo"], {"pos": [float(v["x"]), float(v["y"])]}
	salida.append(Plantilla(
		"base", "Posición fija de una base", "Fija dónde está la base de un equipo, en vez de dejar que el mapa la ponga al norte o al sur.",
		p + ("bases",),
		[Campo("equipo", "Equipo", "eleccion", [(e, e) for e in modelo.EQUIPOS], "A"),
		 Campo("x", "Posición este-oeste (x, metros)", "decimal", defecto=round(t / 2)),
		 Campo("y", "Posición norte-sur (y, metros)", "decimal", defecto=round(0.08 * t))],
		base, vacio={}))
	for id_, nombre, lista, que in (("nombre_bandera", "Nombre propio para las banderas", "nombres_banderas", "las banderas que genera el mapa"),
									("nombre_pueblo", "Nombre propio para los pueblos", "nombres_pueblos", "los pueblos")):
		d = p + (lista,)

		def nombre_f(v, _que=que):
			if not v["nombre"].strip():
				raise ErrorEdicion("Escribe el nombre.")
			return None, v["nombre"].strip()
		salida.append(Plantilla(id_, nombre, f"Añade un nombre a la lista de nombres que se usan para {que}, en vez de los de serie.", d,
								[Campo("nombre", "Nombre", defecto="")], nombre_f, vacio=[], despues_de=_despues(ruta, d)))
	equipos = ficha.get("equipos") if isinstance(ficha.get("equipos"), dict) else {}
	for e in modelo.EQUIPOS:
		eq = equipos.get(e)
		if not isinstance(eq, dict):
			continue
		if "nacion" not in eq:
			def nacion(v):
				if not v.get("nacion"):
					raise ErrorEdicion("Elige el ejército del equipo.")
				return "nacion", v["nacion"]
			salida.append(Plantilla(f"nacion_{e}", f"Ejército del equipo {e}", "Dice qué ejército es el equipo: sus armas y vehículos "
									"genéricos se cambian por los de ese ejército.", p + ("equipos", e),
									[Campo("nacion", "Ejército", "eleccion", _opciones_naciones(doc)[1:], next(iter(_naciones(doc)), NINGUNA))], nacion))
		d = p + ("equipos", e, "vehiculos")

		def cambio(v):
			if not v.get("tipo") or not v.get("vehiculo"):
				raise ErrorEdicion("Elige el tipo genérico y el vehículo que lo sustituye.")
			return v["tipo"], v["vehiculo"]
		genericos = _genericos(vehiculos)
		salida.append(Plantilla(f"vehiculo_equipo_{e}", f"Vehículo propio del equipo {e}", "Cambia, solo para este equipo, un vehículo genérico "
								"del mapa por otro (por ejemplo tanque por panzer_iii).", d,
								[Campo("tipo", "Tipo genérico", "eleccion", _opciones_ids(genericos), next(iter(genericos), NINGUNA)),
								 Campo("vehiculo", "Vehículo que lo sustituye", "eleccion", _opciones_ids(vehiculos), next(iter(vehiculos), NINGUNA))],
								cambio, vacio={}))
	defecto = generador.ficha_por_defecto(ficha.get("bioma", "campo") if ficha.get("bioma") in generador.BIOMAS else "campo")
	defecto = {**CAMPOS_MAPA_NUEVOS, **defecto}
	faltan = [k for k in defecto if k not in ficha]
	if faltan:
		def campo(v):
			return v["campo"], copy.deepcopy(defecto[v["campo"]])
		salida.append(Plantilla("campo_mapa", "Campo del mapa que falta", "Añade un campo de la ficha con su valor por defecto.", p,
								[Campo("campo", "Campo", "eleccion", [(k, f"{k}: {modelo.resumir(defecto[k])}") for k in faltan], faltan[0])], campo))
	return salida


# ------------------------------------------------------------------ misiones
OBJETIVOS = {
	"capturar": ("Objetivo: capturar una bandera", ["bandera"]),
	"defender": ("Objetivo: defender una bandera", ["bandera", "segundos"]),
	"destruir": ("Objetivo: destruir un objetivo", ["bandera", "vida", "clase_objetivo", "nombre_objetivo"]),
	"proteger": ("Objetivo: proteger un objetivo propio", ["bandera", "segundos", "vida", "clase_objetivo", "nombre_objetivo"]),
	"eliminar": ("Objetivo: abatir enemigos", ["cantidad"]),
	"llegar": ("Objetivo: llegar a un lugar", ["bandera_opcional", "zona", "pos", "radio"]),
	"sobrevivir": ("Objetivo: aguantar un tiempo", ["segundos"]),
	"destruir_vehiculos": ("Objetivo: destruir vehículos enemigos", ["cantidad"]),
	"sigilo": ("Objetivo: llegar sin que te descubran", ["bandera_opcional", "zona", "pos", "radio"]),
	"eliminar_oficial": ("Objetivo: eliminar a un oficial", ["bandera_opcional", "pos", "nombre_objetivo"]),
	"rescatar": ("Objetivo: rescatar a un prisionero", ["bandera_opcional", "pos", "nombre_objetivo", "radio", "extraccion"]),
	"recoger": ("Objetivo: recoger documentos u objetos", ["bandera_opcional", "pos", "nombre_objetivo"]),
	"puesto_tirador": ("Objetivo: subir a un puesto de tirador", ["bandera_opcional", "pos", "nombre_objetivo"]),
	"contener": ("Objetivo: contener oleadas desde tu puesto", ["bandera_opcional", "pos", "cantidad", "oleada", "cada", "segundos_opcional", "abandono"]),
	"contrafrancotirador": ("Objetivo: cazar francotiradores", ["bandera_opcional", "pos", "cantidad"]),
}
DEFECTOS_OBJETIVO = {"segundos": 120, "cantidad": 10, "vida": 500, "radio": 30, "oleada": 5, "cada": 30, "abandono": 45, "segundos_opcional": 0}
DEFECTOS_POR_TIPO = {("sigilo", "radio"): 20, ("contener", "cantidad"): 8, ("contrafrancotirador", "cantidad"): 3, ("llegar", "radio"): 30}
ETIQUETAS_NUMERO = {"segundos": "Segundos", "cantidad": "Cantidad", "vida": "Vida del objetivo", "radio": "Radio (metros)",
					"oleada": "Enemigos por oleada", "cada": "Segundos entre oleadas", "abandono": "Segundos fuera del puesto antes de fallar",
					"segundos_opcional": "Segundos que hay que aguantar (0 para no contar el tiempo)"}
AYUDAS_NOMBRE = {
	"eliminar_oficial": "Nombre del oficial, por ejemplo «el coronel Weber». Vacío usa «el oficial enemigo».",
	"rescatar": "Nombre del prisionero, por ejemplo «el piloto Martín». Vacío usa «el prisionero».",
	"recoger": "Lo que se recoge, por ejemplo «los planos del puente». Vacío usa «los documentos secretos».",
	"puesto_tirador": "Opcional: el juego elige el edificio más alto cerca del punto y lo nombra solo.",
}


def _pos_de_texto(texto: str) -> list[float] | None:
	t = (texto or "").strip()
	if not t:
		return None
	t = t.replace(";", " ").replace(", ", " ")
	partes = t.split()
	if len(partes) == 1 and t.count(",") == 1:
		partes = t.split(",")
	try:
		valores = [float(p.replace(",", ".")) for p in partes]
	except ValueError:
		raise ErrorEdicion("Escribe la posición como dos números separados por un espacio: x y (por ejemplo «550 300»).") from None
	if len(valores) != 2:
		raise ErrorEdicion("La posición necesita dos números: x (este-oeste) e y (norte-sur).")
	return valores


def _plantillas_mision(doc, ruta, prefijo: tuple = ()) -> list[Plantilla]:
	ficha = doc.obtener(prefijo) if doc.existe(prefijo) else {}
	ficha_mapa = ficha.get("ficha_mapa") if isinstance(ficha, dict) else None
	banderas, zonas = [], []
	if isinstance(ficha_mapa, dict):
		try:
			banderas, zonas = modelo.info_mapa(ficha_mapa)
		except Exception:
			log.warning("No se pudo generar el mapa de la misión para las plantillas", exc_info=True)
	op_banderas = [(i, f"{i}: {n}") for i, n in enumerate(banderas)] or [(0, "0")]
	clases = modelo.clases_objetivo()
	destino = prefijo + ("objetivos",)
	salida = []
	for tipo in modelo.tipos_objetivo():
		nombre, params = OBJETIVOS.get(tipo, (f"Objetivo: {tipo}", []))
		campos = []
		for prm in params:
			if prm == "bandera":
				campos.append(Campo("bandera", "Bandera", "eleccion", op_banderas, op_banderas[0][0], "Bandera del mapa, por su número y su nombre."))
			elif prm == "bandera_opcional":
				campos.append(Campo("bandera", "Bandera", "eleccion", [(None, "(ninguna)")] + op_banderas,
									None if tipo in modelo.CON_ZONA else op_banderas[0][0],
									"Lugar del objetivo: una bandera del mapa. Elige «(ninguna)» si usas una zona o una posición."))
			elif prm == "zona":
				campos.append(Campo("zona", "Zona", "combo", [""] + zonas, "", "Nombre de una zona del mapa (pueblo, playa, base...). Vacío si usas una bandera o una posición."))
			elif prm == "pos":
				campos.append(Campo("pos", "Posición x y (opcional)", defecto="",
									ayuda="Dos números en metros separados por un espacio: este-oeste y norte-sur. Si la escribes, manda sobre la bandera."))
			elif prm == "extraccion":
				campos.append(Campo("extraccion", "Zona de extracción (opcional)", "combo", [""] + zonas, "",
									"Adónde hay que llevar al prisionero. Vacío: a tu base."))
			elif prm == "clase_objetivo":
				campos.append(Campo("clase_objetivo", "Clase de objetivo", "eleccion", [(k, f"{k}: {v}") for k, v in clases.items()], next(iter(clases), "deposito")))
			elif prm == "nombre_objetivo":
				campos.append(Campo("nombre_objetivo", "Nombre que se dice", defecto="",
									ayuda=AYUDAS_NOMBRE.get(tipo, "Por ejemplo «El depósito enemigo». Vacío usa el de la clase.")))
			else:
				campos.append(Campo(prm, ETIQUETAS_NUMERO[prm], "entero", defecto=DEFECTOS_POR_TIPO.get((tipo, prm), DEFECTOS_OBJETIVO[prm])))

		def construir(v, _tipo=tipo, _params=params):
			o = {"tipo": _tipo}
			for prm in _params:
				clave = {"bandera_opcional": "bandera", "segundos_opcional": "segundos"}.get(prm, prm)
				val = v.get(clave)
				if prm == "pos":
					val = _pos_de_texto(val)
				if prm == "segundos_opcional" and not val:
					continue
				if val is None or val == "":
					continue
				o[clave] = val.strip() if isinstance(val, str) else val
			if _tipo in modelo.CON_LUGAR and not any(k in o for k in ("bandera", "pos", "zona")):
				raise ErrorEdicion("Indica dónde: una bandera" + (", una zona" if _tipo in modelo.CON_ZONA else "") + " o una posición.")
			return None, o
		salida.append(Plantilla(f"objetivo_{tipo}", nombre, "Añade un objetivo a la misión. Se cumplen en orden; muévelo con Subir y Bajar.",
								destino, campos, construir, vacio=[], despues_de=_despues(ruta, destino)))
	if isinstance(ficha, dict):
		faltan = [k for k in modelo.CAMPOS_MISION if k not in ficha]
		if faltan:
			def campo(v):
				return v["campo"], copy.deepcopy(modelo.CAMPOS_MISION[v["campo"]])
			salida.append(Plantilla(
				"campo_mision", "Campo de la misión que falta", "Añade a la misión un ajuste con su valor por defecto: hora, clima, sigilo, guardias, "
				"alarma, refuerzos, clase recomendada o tiempo límite. Después se cambia en la estructura.", prefijo,
				[Campo("campo", "Campo", "eleccion", [(k, f"{k}: {modelo.resumir(modelo.CAMPOS_MISION[k])}") for k in faltan], faltan[0])], campo))
	return salida


# ------------------------------------------------------------------ campañas
def _texto_idiomas(es: str, en: str) -> dict:
	d = {"es": es.strip()}
	if en.strip():
		d["en"] = en.strip()
	return d


def _misiones_disponibles(doc) -> list[modelo.EntradaArchivo]:
	return [e for e in modelo.listar_archivos(_data(doc)) if e.tipo == modelo.MISION]


def _mapas_disponibles(doc) -> list[modelo.EntradaArchivo]:
	return [e for e in modelo.listar_archivos(_data(doc)) if e.tipo == modelo.MAPA]


def _campos_capitulo() -> list[Campo]:
	return [Campo("capitulo_es", "Título del capítulo en español", defecto=""),
			Campo("capitulo_en", "Título del capítulo en inglés", defecto=""),
			Campo("inicio_es", "Narración al empezar, en español", "largo", defecto=""),
			Campo("inicio_en", "Narración al empezar, en inglés", "largo", defecto=""),
			Campo("fin_es", "Narración al terminar, en español", "largo", defecto=""),
			Campo("fin_en", "Narración al terminar, en inglés", "largo", defecto="")]


def _poner_capitulo(m: dict, v: dict) -> dict:
	for clave, base in (("capitulo", "capitulo"), ("narracion_inicio", "inicio"), ("narracion_fin", "fin")):
		if v.get(f"{base}_es", "").strip() or v.get(f"{base}_en", "").strip():
			m[clave] = _texto_idiomas(v.get(f"{base}_es", ""), v.get(f"{base}_en", ""))
	return m


def _plantillas_campana(doc, ruta) -> list[Plantilla]:
	salida = []
	destino = ("misiones",)
	despues = _despues(ruta, destino)
	misiones = _misiones_disponibles(doc)
	if misiones:
		def copiar(v):
			r = v.get("mision")
			if not r:
				raise ErrorEdicion("Elige la misión que quieres copiar.")
			try:
				m = modelo.leer_archivo(r)
			except (OSError, ValueError) as e:
				raise ErrorEdicion(f"No se pudo leer {Path(r).name}: {e}") from None
			m = {k: val for k, val in m.items() if not str(k).startswith("_")}
			return None, _poner_capitulo(m, v)
		salida.append(Plantilla(
			"mision_copia", "Misión copiada de un archivo", "Copia en la campaña una misión de serie o tuya, con su mapa y sus objetivos, "
			"y le añade el capítulo y la narración.", destino,
			[Campo("mision", "Misión", "eleccion", [(e.ruta, f"{modelo.NOMBRES_CATEGORIA[e.categoria]}: {e.etiqueta}") for e in misiones], misiones[0].ruta)]
			+ _campos_capitulo(), copiar, vacio=[], despues_de=despues))
	mapas = _mapas_disponibles(doc)
	if mapas:
		equipo = doc.datos.get("equipo", "A") if isinstance(doc.datos, dict) else "A"

		def generar(v):
			try:
				ficha_mapa = modelo.leer_archivo(v["mapa"])
			except (OSError, ValueError) as e:
				raise ErrorEdicion(f"No se pudo leer el mapa: {e}") from None
			from juego.simulacion import generador_misiones
			ficha_mapa = {k: val for k, val in ficha_mapa.items() if not str(k).startswith("_")}
			nueva = generador_misiones.generar(ficha_mapa, plantilla=v["plantilla"], equipo=v["equipo"], dificultad=v["dificultad"],
											   semilla=int(v["semilla"]) or None, nombre=v["nombre"].strip())
			return None, _poner_capitulo({k: val for k, val in nueva.items() if k != "id"}, v)
		planes = modelo.plantillas_mision()
		salida.append(Plantilla(
			"mision_generada", "Misión generada", "Genera una misión nueva con el generador del juego y la añade a la campaña.", destino,
			[Campo("mapa", "Mapa", "eleccion", [(e.ruta, f"{modelo.NOMBRES_CATEGORIA[e.categoria]}: {e.etiqueta}") for e in mapas], mapas[0].ruta),
			 Campo("plantilla", "Plantilla", "eleccion", list(planes.items()), next(iter(planes))),
			 Campo("equipo", "Equipo del jugador", "eleccion", [(e, e) for e in modelo.EQUIPOS], equipo),
			 Campo("dificultad", "Dificultad", "eleccion", [(d, d) for d in modelo.DIFICULTADES], "normal"),
			 Campo("nombre", "Nombre de la operación (vacío al azar)", defecto=""),
			 Campo("semilla", "Semilla (0 al azar)", "entero", defecto=0)] + _campos_capitulo(),
			generar, vacio=[], despues_de=despues))
	voces = modelo.ids_de_voces(_data(doc))

	def personaje(v):
		ident = comprobar_id(v["id"])
		existentes = {p.get("id") for p in (doc.datos.get("personajes") or []) if isinstance(p, dict)}
		if ident in existentes:
			raise ErrorEdicion(f"Ya hay un personaje «{ident}».")
		if not v["nombre"].strip():
			raise ErrorEdicion("El personaje necesita un nombre.")
		p = {"id": ident, "nombre": v["nombre"].strip()}
		if v.get("voz"):
			p["voz"] = v["voz"]
		p["descripcion"] = _texto_idiomas(v["descripcion_es"], v["descripcion_en"])
		return None, p
	d = ("personajes",)
	salida.append(Plantilla(
		"personaje", "Personaje", "Añade un personaje a la historia: quien habla en la narración o acompaña al jugador.", d,
		[Campo("id", "Identificador", "id", defecto="personaje"),
		 Campo("nombre", "Nombre", defecto="", ayuda="Por ejemplo «Sargento Ramos»."),
		 Campo("voz", "Voz", "eleccion", [("", "(la del narrador)")] + [(x, x) for x in voces], ""),
		 Campo("descripcion_es", "Descripción en español", "largo", defecto=""),
		 Campo("descripcion_en", "Descripción en inglés", "largo", defecto="")],
		personaje, vacio=[], despues_de=_despues(ruta, d)))
	return salida


def _plantilla_traduccion(doc, ruta) -> Plantilla | None:
	"""Con un texto por idioma elegido ({"es": ..., "en": ...}), añade ese texto en otro idioma."""
	destino = None
	for n in range(len(ruta), 0, -1):
		v = doc.obtener(ruta[:n]) if doc.existe(ruta[:n]) else None
		if isinstance(v, dict) and "es" in v and all(isinstance(x, str) for x in v.values()):
			destino = ruta[:n]
			break
	if destino is None:
		return None

	def construir(v):
		codigo = v["codigo"].strip().lower()
		if not re.fullmatch(r"[a-z]{2,3}(_[a-z]{2})?", codigo):
			raise ErrorEdicion("El código del idioma debe ser de dos o tres letras, como «fr».")
		return codigo, v["texto"]
	return Plantilla("traduccion", "Texto en otro idioma", f"Añade una traducción a «{destino[-1]}».", destino,
					 [Campo("codigo", "Código del idioma", defecto="fr"), Campo("texto", "Texto", "largo", defecto="")], construir)


# ------------------------------------------------------------------ sonidos, voces e idiomas
def _plantilla_sonido(doc, ruta) -> Plantilla:
	sonidos = doc.datos.get("sonidos", []) if isinstance(doc.datos, dict) else []
	grupos = sorted({s.get("grupo", "") for s in sonidos if isinstance(s, dict) and s.get("grupo")})

	def construir(v):
		clave = comprobar_id(v["clave"], "La clave")
		s = {"clave": clave, "categoria": v["categoria"], "grupo": v["grupo"].strip(), "bucle": bool(v["bucle"]), "descripcion": v["descripcion"].strip()}
		if v.get("receta", "").strip():
			s["receta"] = v["receta"].strip()
		if int(v.get("variantes") or 1) > 1:
			s["variantes"] = int(v["variantes"])
		return None, s
	destino = ("sonidos",)
	return Plantilla(
		"sonido", "Sonido nuevo del catálogo", "Añade una clave al catálogo. El juego busca su archivo en data/sonidos/serie/<clave>.ogg "
		"y en los packs.", destino,
		[Campo("clave", "Clave", "id", defecto="sonido_nuevo", ayuda="Nombre del archivo, sin extensión: minúsculas, números y guion bajo."),
		 Campo("categoria", "Categoría", "eleccion", [(c, c) for c in modelo.CATEGORIAS_SONIDO], "efectos"),
		 Campo("grupo", "Grupo", "combo", grupos, grupos[0] if grupos else "", "Grupo con el que aparece en la prueba de sonidos del juego."),
		 Campo("bucle", "Suena en bucle", "bool", defecto=False),
		 Campo("descripcion", "Descripción", "largo", defecto="", ayuda="Lo que se oye; se lee en la prueba de sonidos."),
		 Campo("receta", "Receta del generador (opcional)", defecto="", ayuda="Receta de herramientas/generar_sonidos.py, si se genera."),
		 Campo("variantes", "Variantes", "entero", defecto=1, ayuda="Cuántas versiones distintas tiene (clave__2, clave__3...).")],
		construir, vacio=[], despues_de=_despues(ruta, destino))


def _plantilla_frase(doc, ruta) -> Plantilla:
	frases = doc.datos.get("frases", {}) if isinstance(doc.datos, dict) else {}
	grupos = list(modelo.GRUPOS_FRASE) + sorted({f.get("grupo") for f in frases.values() if isinstance(f, dict) and f.get("grupo")} - set(modelo.GRUPOS_FRASE))

	def construir(v):
		clave = comprobar_id(v["clave"], "La clave")
		if not v["es"].strip():
			raise ErrorEdicion("La frase necesita el texto en español.")
		return clave, {"es": v["es"].strip(), "en": v["en"].strip(), "grupo": v["grupo"]}
	destino = ("frases",)
	return Plantilla(
		"frase", "Frase de voz nueva", "Añade una frase. Los clips se generan con herramientas/generar_voces.py; mientras falte, el juego la dice con el lector.",
		destino,
		[Campo("clave", "Clave", "id", defecto="frase_nueva"),
		 Campo("es", "Texto en español", defecto=""),
		 Campo("en", "Texto en inglés", defecto=""),
		 Campo("grupo", "Grupo", "eleccion", [(g, g) for g in grupos], "radio", "radio, orden, grito o mando.")],
		construir, vacio={}, despues_de=_despues(ruta, destino))


def _plantilla_voz(doc, ruta) -> Plantilla:
	def construir(v):
		clave = comprobar_id(v["clave"], "La clave")
		voz = {"equipo": v["equipo"], "genero": v["genero"], "descripcion": v["descripcion"].strip()}
		if v["phonon_es"].strip() or v["phonon_en"].strip():
			voz["phonon"] = {"es": v["phonon_es"].strip(), "en": v["phonon_en"].strip()}
		return clave, voz
	destino = ("voces",)
	return Plantilla(
		"voz", "Voz nueva", "Añade un juego de voces que dice las frases. Sus clips van en data/voces/<idioma>/<clave>.", destino,
		[Campo("clave", "Clave", "id", defecto="voz_nueva"),
		 Campo("equipo", "Equipo", "eleccion", [("aliados", "aliados"), ("eje", "eje"), ("ambos", "ambos")], "aliados"),
		 Campo("genero", "Género", "eleccion", [("h", "hombre"), ("m", "mujer")], "h"),
		 Campo("descripcion", "Descripción", defecto=""),
		 Campo("phonon_es", "Voz del generador en español", defecto=""),
		 Campo("phonon_en", "Voz del generador en inglés", defecto="")],
		construir, vacio={}, despues_de=_despues(ruta, destino))


def _plantilla_texto(doc, ruta) -> Plantilla:
	destino = ("textos",) if isinstance(doc.datos, dict) and isinstance(doc.datos.get("textos"), dict) else ()

	def construir(v):
		if not v["origen"].strip():
			raise ErrorEdicion("Escribe el texto en español.")
		return v["origen"], v["traduccion"]
	return Plantilla(
		"texto", "Texto traducido", "Añade un texto al catálogo: el original en español y su traducción. Conserva los huecos {..}.", destino,
		[Campo("origen", "Texto en español (original)", defecto=""), Campo("traduccion", "Traducción", defecto="")],
		construir, despues_de=_despues(ruta, destino))


# ------------------------------------------------------------------ ejércitos (naciones)
def _plantillas_naciones(doc, ruta) -> list[Plantilla]:
	from editor import esquemas
	salida = []
	armas = _base(doc, modelo.ARMAS)
	vehiculos = _base(doc, modelo.VEHICULOS)
	naciones = _naciones(doc)
	nacion = _dentro(ruta, 0)
	if nacion and isinstance(doc.datos.get(nacion), dict):
		if len(ruta) >= 3 and ruta[1] == "armas" and isinstance(doc.obtener(ruta[:3]) if doc.existe(ruta[:3]) else None, list):
			salida.append(_plantilla_arma_en_lista(doc, ruta[:3], ruta, f"la familia {ruta[2]} de {nacion}"))
		familias = _genericos(armas)
		d = (nacion, "armas")

		def familia(v):
			if not v.get("familia"):
				raise ErrorEdicion("Elige la familia.")
			return v["familia"], [v["arma"]] if v.get("arma") else []
		salida.append(Plantilla(
			"familia_nacion", f"Armas de una familia para {nacion}", "Dice qué arma usa este ejército en lugar de una genérica. Sin arma, "
			"el ejército no la tiene. Para añadir más armas a la familia, elígela en la estructura y usa otra vez las plantillas.", d,
			[Campo("familia", "Familia genérica", "eleccion", _opciones_ids(familias), next(iter(familias), NINGUNA)),
			 Campo("arma", "Arma del ejército", "eleccion", _opciones_ids(armas, "(ninguna: no la tiene)"), NINGUNA)],
			familia, vacio={}, despues_de=_despues(ruta, d)))
		d = (nacion, "vehiculos")
		genericos = _genericos(vehiculos)

		def vehiculo(v):
			if not v.get("tipo"):
				raise ErrorEdicion("Elige el tipo genérico.")
			return v["tipo"], v.get("vehiculo") or None
		salida.append(Plantilla(
			"vehiculo_nacion", f"Vehículo de {nacion}", "Dice qué vehículo pone este ejército donde los mapas ponen uno genérico. "
			"Sin vehículo (vacío), el ejército no lo tiene y no se pone.", d,
			[Campo("tipo", "Tipo genérico", "eleccion", _opciones_ids(genericos), next(iter(genericos), NINGUNA)),
			 Campo("vehiculo", "Vehículo del ejército", "eleccion", _opciones_ids(vehiculos, "(ninguno: no lo tiene)"), NINGUNA)],
			vehiculo, vacio={}, despues_de=_despues(ruta, d)))
	eras = esquemas.eras_conocidas(_data(doc))

	def nueva(v):
		ident = comprobar_id(v["id"])
		if not v["nombre"].strip():
			raise ErrorEdicion("El ejército necesita un nombre.")
		era = (v.get("era") or "").strip()
		if not era:
			raise ErrorEdicion("Escribe la era: segunda_guerra, vietnam u otra nueva.")
		origen = naciones.get(v.get("copiar") or "") if v.get("copiar") else None
		n = {"nombre": v["nombre"].strip(), "ejercito": v["ejercito"].strip() or v["nombre"].strip(),
			 "gentilicio": v["gentilicio"].strip(), "bando": v["bando"], "descripcion": v["descripcion"].strip(), "era": era}
		if era not in esquemas.ERAS and v.get("era_nombre", "").strip():
			n["era_nombre"] = v["era_nombre"].strip()
		if isinstance(origen, dict):
			n["armas"] = copy.deepcopy(origen.get("armas", {}))
			n["vehiculos"] = copy.deepcopy(origen.get("vehiculos", {}))
		else:
			n["armas"] = {}
			n["vehiculos"] = {}
		if not n["gentilicio"]:
			raise ErrorEdicion("Escribe el gentilicio, en plural: por ejemplo «finlandeses».")
		return ident, n
	salida.append(Plantilla(
		"nacion", "Ejército nuevo", "Crea un ejército (una nación) con su era. Si copias las tablas de otro ejército, después solo cambias "
		"las armas y los vehículos que sean distintos.", (),
		[Campo("id", "Identificador", "id", defecto="ejercito_nuevo", ayuda="Nombre interno: minúsculas sin tilde, números y guion bajo. Los mapas lo usan en «nacion»."),
		 Campo("nombre", "Nombre", defecto="", ayuda="Nombre corto, por ejemplo «Finlandia»."),
		 Campo("ejercito", "Nombre del ejército", defecto="", ayuda="Por ejemplo «Ejército finlandés». Vacío usa el nombre."),
		 Campo("gentilicio", "Gentilicio en plural", defecto="", ayuda="Cómo se llama a sus soldados: «finlandeses»."),
		 Campo("bando", "Bando", "eleccion", [("aliados", "aliados"), ("eje", "eje")], "aliados"),
		 Campo("era", "Era", "combo", list(eras), "segunda_guerra", "Época del ejército. Puedes escribir una nueva, por ejemplo «corea»."),
		 Campo("era_nombre", "Nombre de la era nueva", defecto="", ayuda="Solo para una era nueva: cómo se dice en el juego, por ejemplo «Guerra de Corea»."),
		 Campo("descripcion", "Descripción", "largo", defecto=""),
		 Campo("copiar", "Copiar armas y vehículos de", "eleccion", [(NINGUNA, "(ninguno: tablas vacías)")] + _opciones_ids(naciones), NINGUNA,
			   "Ejército del que se copian las tablas de armas y vehículos, para cambiar solo lo distinto.")],
		nueva, despues_de=_dentro(ruta, 0)))
	return salida


# ------------------------------------------------------------------ inteligencia de los bots (ia)
def _plantillas_ia(doc, ruta) -> list[Plantilla]:
	from editor import esquemas
	datos = doc.datos if isinstance(doc.datos, dict) else {}
	niveles = {k: v for k, v in (datos.get("dificultad") or {}).items() if not str(k).startswith("_") and isinstance(v, dict) and "base" not in v}
	if not niveles:
		serie = esquemas.leer(_data(doc) / "datos" / f"ia{LEGIBLE}") or {}
		niveles = {k: v for k, v in (serie.get("dificultad") or {}).items() if isinstance(v, dict) and "base" not in v}
	doctrinas = datos.get("doctrina") if isinstance(datos.get("doctrina"), dict) else {}
	naciones = [k for k in _naciones(doc) if k not in doctrinas]
	salida = []

	def doctrina(v):
		if not v.get("nacion"):
			raise ErrorEdicion("Elige el ejército.")
		return v["nacion"], {"agresividad": float(v["agresividad"]), "prudencia": float(v["prudencia"]), "flanqueo": 0.0, "granadas": 0.0,
							 "distancia_preferida_m": [int(v["cerca"]), int(v["lejos"])]}
	salida.append(Plantilla(
		"doctrina", "Doctrina de un ejército", "Estilo de combate de un ejército. Los números que también están en la dificultad "
		"(agresividad, prudencia...) se suman al nivel elegido: usa valores pequeños, de -0,3 a 0,3.", ("doctrina",),
		[Campo("nacion", "Ejército", "eleccion", [(k, k) for k in naciones], naciones[0] if naciones else NINGUNA,
			   "Ejércitos que aún no tienen doctrina en este archivo."),
		 Campo("agresividad", "Agresividad (se suma)", "decimal", defecto=0.0),
		 Campo("prudencia", "Prudencia (se suma)", "decimal", defecto=0.0),
		 Campo("cerca", "Distancia preferida mínima (metros)", "entero", defecto=40),
		 Campo("lejos", "Distancia preferida máxima (metros)", "entero", defecto=150)],
		doctrina, vacio={}, despues_de=_despues(ruta, ("doctrina",))))

	def nivel(v):
		ident = comprobar_id(v["id"])
		origen = niveles.get(v.get("copiar"))
		if not isinstance(origen, dict):
			raise ErrorEdicion("Elige el nivel del que se parte.")
		return ident, copy.deepcopy(origen)
	salida.append(Plantilla(
		"nivel_ia", "Nivel de dificultad", "Crea un nivel de dificultad copiando otro, para cambiar después sus parámetros. "
		"Para usarlo en el menú, añádelo también a «niveles_juego»; una misión lo usa con «dificultad».", ("dificultad",),
		[Campo("id", "Identificador", "id", defecto="nivel_nuevo"),
		 Campo("copiar", "Copiar del nivel", "eleccion", [(k, k) for k in niveles], next(iter(niveles), NINGUNA))],
		nivel, vacio={}, despues_de=_despues(ruta, ("dificultad",))))

	def nivel_juego(v):
		if not v["dificultad"].strip():
			raise ErrorEdicion("Escribe la dificultad del menú o de la misión.")
		return v["dificultad"].strip(), v["nivel"]
	todos = sorted(esquemas._niveles_de(_data(doc), doc.ruta) | set(niveles))
	salida.append(Plantilla(
		"nivel_juego", "Dificultad del menú o de una misión", "Dice qué nivel usa una dificultad (facil, normal, dificil o la que pongas en una misión).",
		("niveles_juego",),
		[Campo("dificultad", "Dificultad", defecto="", ayuda="Nombre que se usa en el menú o en «dificultad» de una misión."),
		 Campo("nivel", "Nivel", "eleccion", [(k, k) for k in todos], todos[0] if todos else NINGUNA)],
		nivel_juego, vacio={}))
	return salida


# ------------------------------------------------------------------ perfiles de jugador
def _plantillas_perfiles(doc, ruta) -> list[Plantilla]:
	from editor import esquemas
	datos = doc.datos if isinstance(doc.datos, dict) else {}
	salida = []
	opciones = esquemas.opciones_config()
	permitidas = {k: v for k, v in opciones.items() if not esquemas.intocable(k)}
	if len(ruta) >= 2 and ruta[0] in ("perfiles", "complementos") and isinstance(ruta[1], int) and doc.existe(ruta[:2]):
		perfil = doc.obtener(ruta[:2])
		if isinstance(perfil, dict):
			usadas = perfil.get("valores") if isinstance(perfil.get("valores"), dict) else {}
			libres = [k for k in permitidas if k not in usadas]
			d = ruta[:2] + ("valores",)

			def valor(v):
				clave = v.get("opcion")
				if clave not in permitidas:
					raise ErrorEdicion("Elige una opción del juego.")
				return clave, copy.deepcopy(permitidas[clave])
			salida.append(Plantilla(
				"valor_perfil", f"Opción para {perfil.get('id', 'el perfil')}", "Añade una opción del juego al perfil con su valor de fábrica; "
				"después la cambias en la estructura.", d,
				[Campo("opcion", "Opción", "eleccion", [(k, f"{k}, de fábrica {permitidas[k]!r}") for k in libres], libres[0] if libres else NINGUNA)],
				valor, vacio={}, despues_de=_despues(ruta, d)))
	perfiles = [p for p in (datos.get("perfiles") or []) if isinstance(p, dict) and p.get("id")]
	ids = {p.get("id") for lista in ("perfiles", "complementos") for p in (datos.get(lista) or []) if isinstance(p, dict)}

	def construir(v, lista):
		ident = comprobar_id(v["id"])
		if ident in ids:
			raise ErrorEdicion(f"Ya hay un perfil o complemento «{ident}».")
		if not v["nombre"].strip():
			raise ErrorEdicion("Necesita un nombre.")
		p = {"id": ident}
		if lista == "perfiles":
			p["orden"] = max([q.get("orden", 0) for q in perfiles if modelo._num(q.get("orden"))], default=0) + 1
		p.update({"nombre": v["nombre"].strip(), "descripcion": v["descripcion"].strip()})
		origen = next((q for q in perfiles if q.get("id") == v.get("copiar")), None)
		p["valores"] = copy.deepcopy(origen.get("valores", {})) if origen else {}
		return None, p
	for lista, nombre, texto in (("perfiles", "Perfil de jugador", "Un perfil es un conjunto de opciones para un tipo de persona; se elige "
								  "en la primera ejecución y en Opciones."),
								 ("complementos", "Complemento de perfil", "Un complemento se suma al perfil elegido (una mano, un oído, braille...).")):
		salida.append(Plantilla(
			"perfil" if lista == "perfiles" else "complemento", nombre, texto, (lista,),
			[Campo("id", "Identificador", "id", defecto="perfil_nuevo" if lista == "perfiles" else "complemento_nuevo"),
			 Campo("nombre", "Nombre", defecto=""),
			 Campo("descripcion", "Descripción", "largo", defecto="", ayuda="Lo que dice F1 sobre él en el juego."),
			 Campo("copiar", "Copiar las opciones del perfil", "eleccion", [(NINGUNA, "(ninguno: sin opciones)")] + [(q["id"], f"{q['id']}, {q.get('nombre', '')}") for q in perfiles],
				   NINGUNA)],
			lambda v, _l=lista: construir(v, _l), vacio=[], despues_de=_despues(ruta, (lista,))))
	return salida


# ------------------------------------------------------------------ selección
def plantillas_para(doc: modelo.Documento | None, ruta: tuple | None = None) -> list[Plantilla]:
	"""Las plantillas que tienen sentido en el archivo abierto, empezando por las del elemento elegido."""
	if doc is None:
		return []
	ruta = tuple(ruta or ())
	t = doc.tipo
	salida: list[Plantilla] = []
	try:
		if t == modelo.ARMAS:
			salida.append(_plantilla_arma(doc, ruta))
		elif t == modelo.CLASES:
			clase = _dentro(ruta, 0)
			if clase and isinstance(doc.datos.get(clase), dict):
				salida.append(_plantilla_arma_en_lista(doc, (clase, "armas"), ruta, f"la clase {clase}"))
				p = _plantilla_arma_en_lista(doc, (clase, "principales"), ruta, f"las principales de {clase}")
				p.id, p.nombre = "principal", f"Arma principal permitida para {clase}"
				p.descripcion = "Añade un arma a las que se pueden elegir en la ranura 1 antes de la partida."
				salida.append(p)
			salida.append(_plantilla_clase(doc, ruta))
		elif t == modelo.VEHICULOS:
			veh = _dentro(ruta, 0)
			if veh and isinstance(doc.datos.get(veh), dict):
				if len(ruta) >= 3 and ruta[1] == "asientos" and isinstance(ruta[2], int):
					salida.append(_plantilla_arma_en_lista(doc, (veh, "asientos", ruta[2], "armas"), ruta, f"el asiento {ruta[2] + 1} de {veh}"))
				salida.append(_plantilla_asiento(doc, veh, ruta))
			salida.append(_plantilla_vehiculo(doc, ruta))
		elif t == modelo.MAPA:
			salida.extend(_plantillas_mapa(doc, ruta, ()))
		elif t in (modelo.MISION, modelo.CAMPANA):
			if t == modelo.CAMPANA:
				salida.extend(_plantillas_campana(doc, ruta))
			hallada = modelo.mision_en(doc, ruta)
			if hallada is not None:
				prefijo, ficha = hallada
				previo = f"Misión {prefijo[1] + 1}: " if prefijo else ""
				for p in _plantillas_mision(doc, ruta, prefijo):
					p.nombre = previo + p.nombre
					salida.append(p)
				if isinstance(ficha.get("ficha_mapa"), dict):
					for p in _plantillas_mapa(doc, ruta, prefijo + ("ficha_mapa",)):
						p.nombre = f"{previo}Mapa de la misión: {p.nombre}"
						salida.append(p)
			traduccion = _plantilla_traduccion(doc, ruta)
			if traduccion is not None:
				salida.insert(0, traduccion)
		elif t == modelo.NACIONES:
			salida.extend(_plantillas_naciones(doc, ruta))
		elif t == modelo.IA:
			salida.extend(_plantillas_ia(doc, ruta))
		elif t == modelo.PERFILES:
			salida.extend(_plantillas_perfiles(doc, ruta))
		elif t == modelo.SONIDOS:
			salida.append(_plantilla_sonido(doc, ruta))
		elif t == modelo.VOCES and isinstance(doc.datos, dict) and "frases" in doc.datos:
			salida += [_plantilla_frase(doc, ruta), _plantilla_voz(doc, ruta)]
		elif t == modelo.IDIOMA and doc.ruta.stem == "textos":
			salida.append(_plantilla_texto(doc, ruta))
		if doc.es_mod and t in (modelo.ARMAS, modelo.CLASES, modelo.VEHICULOS, modelo.NACIONES):
			salida.insert(0, _plantilla_sobrescribir(doc, ruta))
	except Exception:
		log.error("No se pudieron preparar las plantillas de %s", doc.ruta, exc_info=True)
	return salida


def plantilla(doc: modelo.Documento, id_plantilla: str, ruta: tuple | None = None) -> Plantilla | None:
	return next((p for p in plantillas_para(doc, ruta) if p.id == id_plantilla), None)
