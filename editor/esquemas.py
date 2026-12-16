"""Reglas de los archivos de datos nuevos o ampliados: ejércitos (naciones), inteligencia de los bots (ia), perfiles de
jugador, fichas de mod (mod.json), partituras de música, y los campos nuevos de armas, vehículos y mapas.

Cada regla devuelve errores legibles, uno por línea, como ``modelo.validar``. Aquí están también las ayudas de cada
campo (lo que se lee en «Información» y con Ctrl+H) y las listas de valores posibles de los campos nuevos.

Sin wx: todo se prueba con pytest.
"""
from __future__ import annotations

import logging
import math
import re
from pathlib import Path

from juego.nucleo import cifrado
from juego.nucleo.cifrado import LEGIBLE

# 1.4.11: papeles de vehículo que solo tienen algunos ejércitos y no tienen genérico (como juego.simulacion.datos.OPCIONALES).
PAPELES_OPCIONALES = ("moto", "antiaereo_ligero")

log = logging.getLogger("frente.editor.esquemas")

NACIONES = "naciones"
IA = "ia"
PERFILES = "perfiles"
FICHA_MOD = "ficha_mod"
PARTITURA = "partitura"

PAISAJES = ("", "nieve", "ruinas", "selva", "volcan", "bocage", "estepa", "montana", "tropical")
ERAS = {"segunda_guerra": "Segunda Guerra Mundial", "vietnam": "Guerra de Vietnam"}
MUSICA_MOD = ("sumar", "sustituir")
CIRCUNSTANCIAS_MUSICA = ("menu", "carga", "briefing", "entrenamiento", "combate_calma", "combate_tension", "combate_intenso", "aire", "mar",
						 "victoria", "derrota", "creditos", "generador", "sigilo")
MODOS_MUSICA = ("EOLIO", "DORICO", "FRIGIO", "JONICO", "LIDIO", "MIXOLIDIO")
EQUIPO_VEHICULO_MAPA = ("neutral", "A", "B", "bandera")
_ID = re.compile(r"^[a-z0-9_]+$")
_VERSION = re.compile(r"^\d+(\.\d+){0,3}$")

# Opciones que un perfil no cambia nunca (juego/nucleo/perfiles.py INTOCABLES).
INTOCABLES = ("general.idioma", "general.nombre_jugador", "general.comprobar_actualizaciones", "general.fuente_actualizaciones",
			  "general.url_actualizaciones", "teclas", "mando.asignacion", "perfil")

# Parámetros de un nivel de dificultad de ia.json: (mínimo, máximo, explicación).
PARAMETROS_IA: dict[str, tuple[float, float, str]] = {
	"reaccion_s": (0, 10, "Segundos que tarda el bot en reaccionar al ver u oír a un enemigo."),
	"sorpresa_extra_s": (0, 10, "Segundos de más que tarda si lo pillan por sorpresa (por detrás o de cerca)."),
	"tiempo_deteccion_s": (0, 20, "Segundos que tarda en reconocer a alguien como enemigo."),
	"campo_vision_grados": (1, 360, "Ancho de lo que ve, en grados (360 es ver hacia todos lados)."),
	"vista": (0, 3, "Multiplicador de la distancia a la que ve (1 es normal)."),
	"oido": (0, 3, "Multiplicador de la distancia a la que oye (1 es normal)."),
	"memoria_s": (0, 300, "Segundos que recuerda dónde vio u oyó a un enemigo."),
	"error_inicial_grados": (0, 90, "Error de puntería del primer disparo, en grados."),
	"error_minimo_grados": (0, 90, "Error de puntería más pequeño al que llega corrigiendo, en grados."),
	"correccion_por_s": (0, 10, "Cuánto corrige la puntería cada segundo (más: tarda más en afinar)."),
	"seguimiento": (0, 5, "Lo que le cuesta seguir a un blanco que se mueve."),
	"temblor_grados": (0, 45, "Temblor del pulso al apuntar, en grados."),
	"giro_grados_s": (1, 1080, "Grados por segundo a los que gira para encarar a un enemigo."),
	"primer_disparo_aviso": (0, 1, "Probabilidad de que el primer disparo falle a propósito, como aviso (de 0 a 1)."),
	"intervalo_impacto_s": (0, 30, "Segundos mínimos entre dos impactos al jugador."),
	"tiradores_con_ficha": (0, 50, "Cuántos enemigos pueden disparar a la vez al jugador."),
	"recarga_factor": (0.1, 10, "Multiplicador del tiempo de recarga (más: recarga más despacio)."),
	"coordinacion": (0, 1, "Lo bien que se coordinan entre ellos (de 0 a 1)."),
	"retardo_radio_s": (0, 60, "Segundos que tarda un aviso por radio en llegar a los demás."),
	"artilleria_error_m": (0, 500, "Error en metros de la artillería que piden."),
	"artilleria_retardo_s": (0, 600, "Segundos que tarda en caer la artillería que piden."),
	"proporcion_bots": (0.1, 5, "Multiplicador del número de bots enemigos."),
	"gracia_jugador_s": (0, 30, "Segundos de gracia antes de que puedan herir al jugador al descubrirlo."),
	"agresividad": (0, 1, "Ganas de avanzar y atacar (de 0 a 1)."),
	"prudencia": (0, 1, "Cuánto buscan cobertura y evitan exponerse (de 0 a 1)."),
	"flanqueo": (0, 1, "Probabilidad de intentar rodear (de 0 a 1)."),
	"granadas": (0, 1, "Probabilidad de lanzar granadas (de 0 a 1)."),
	"moral_base": (0, 1, "Moral al empezar (de 0 a 1)."),
	"umbral_retirada": (0, 1, "Moral por debajo de la cual se retiran (de 0 a 1)."),
	"recuperacion_supresion": (0, 5, "Lo rápido que se recuperan cuando les disparan cerca."),
}
PARES_IA = {"rafaga_s": "Duración de una ráfaga, en segundos: [mínimo, máximo].",
			"pausa_s": "Pausa entre ráfagas, en segundos: [mínimo, máximo]."}
PROBABILIDADES_PELOTON = ("iniciativa", "obediencia", "letalidad", "acertar_si_jugador_no_lo_oye", "proteger_al_jugador")


def _num(v) -> bool:
	return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _par(v) -> bool:
	return isinstance(v, list) and len(v) == 2 and all(_num(x) for x in v) and v[0] <= v[1]


def _sin_doc(d: dict) -> dict:
	return {k: v for k, v in d.items() if not str(k).startswith("_")} if isinstance(d, dict) else {}


# ------------------------------------------------------------------ dónde está un archivo y qué conoce
def raiz_mod(ruta) -> Path | None:
	"""La carpeta del mod (data/mods/<id>) a la que pertenece un archivo, o None."""
	if ruta is None:
		return None
	r = Path(ruta)
	for p in [r, *r.parents]:
		if p.parent.name.lower() == "mods" and p != r:
			return p
	return None


def es_de_usuario(ruta) -> bool:
	return ruta is not None and Path(ruta).parent.name.lower() in ("mapas_usuario", "misiones_usuario")


def leer(r: Path):
	"""Un archivo de datos en la forma que exista, o None si no está o no se puede leer."""
	from editor import modelo
	r = cifrado.ruta(Path(r))
	if not r.is_file():
		return None
	try:
		return modelo.leer_archivo(r)
	except (OSError, ValueError):
		log.warning("No se pudo leer %s", r, exc_info=True)
		return None


def carpetas_mod(data: Path | None) -> list[Path]:
	base = Path(data) / "mods" if data else None
	return sorted(d for d in base.iterdir() if d.is_dir()) if base is not None and base.is_dir() else []


def ids_conocidos(data: Path | None, nombre: str, ruta=None, todos_los_mods: bool = False) -> set[str] | None:
	"""Identificadores de armas, vehículos o naciones que puede usar un archivo: los de serie, los de su mod y, con
	``todos_los_mods`` o en tus mapas y misiones, los de todos los mods instalados. None si no hay datos de serie."""
	if data is None:
		return None
	serie = leer(Path(data) / "datos" / f"{nombre}{LEGIBLE}")
	if not isinstance(serie, dict):
		return None
	salida = set(_sin_doc(serie))
	mods = carpetas_mod(data) if todos_los_mods or es_de_usuario(ruta) else [m for m in [raiz_mod(ruta)] if m is not None]
	for m in mods:
		extra = leer(m / "datos" / f"{nombre}{LEGIBLE}")
		if isinstance(extra, dict):
			salida |= set(_sin_doc(extra))
	return salida


def datos_conocidos(data: Path | None, nombre: str, ruta=None) -> dict:
	"""Los elementos de serie con los de su mod encima (para copiar una familia o una nación)."""
	salida = dict(_sin_doc(leer(Path(data) / "datos" / f"{nombre}{LEGIBLE}") or {})) if data else {}
	m = raiz_mod(ruta)
	if m is not None:
		for k, v in _sin_doc(leer(m / "datos" / f"{nombre}{LEGIBLE}") or {}).items():
			salida[k] = {**salida[k], **v} if isinstance(v, dict) and isinstance(salida.get(k), dict) else v
	return salida


def claves_sonido(data: Path | None, ruta=None) -> set[str] | None:
	"""Claves de sonido que puede usar un archivo: las del catálogo de serie y, en un mod, las de su catálogo y los
	archivos de su carpeta de sonidos."""
	if data is None:
		return None
	cat = leer(Path(data) / "sonidos" / f"catalogo{LEGIBLE}")
	if not isinstance(cat, dict):
		return None
	claves = {s.get("clave") for s in cat.get("sonidos", []) if isinstance(s, dict)}
	m = raiz_mod(ruta)
	if m is not None:
		propio = leer(m / "sonidos" / f"catalogo{LEGIBLE}")
		if isinstance(propio, dict):
			claves |= {s.get("clave") for s in propio.get("sonidos", []) if isinstance(s, dict)}
		carpeta = m / "sonidos"
		if carpeta.is_dir():
			for p in carpeta.iterdir():
				if p.suffix.lower() in (".ogg", ".wav", ".flac", ".mp3"):
					claves.add(p.stem.split("__")[0] if "__" in p.stem and p.stem.rsplit("__", 1)[1].isdigit() else p.stem)
	return claves


def niveles_ia(data: Path | None, ruta=None) -> set[str]:
	"""Niveles de dificultad que puede usar una misión: los del menú y los de ia.json (de serie y de su mod)."""
	salida = {"facil", "normal", "dificil", "elite", "personalizado"}
	fuentes = [Path(data) / "datos" / f"ia{LEGIBLE}"] if data else []
	m = raiz_mod(ruta)
	if m is not None:
		fuentes.append(m / "datos" / f"ia{LEGIBLE}")
	for f in fuentes:
		d = leer(f)
		if isinstance(d, dict):
			salida |= set(_sin_doc(d.get("dificultad") or {})) | set(_sin_doc(d.get("niveles_juego") or {}))
	return salida


def eras_conocidas(data: Path | None) -> dict[str, str]:
	"""Épocas con ejércitos: las de serie y las que traen las naciones de serie y de los mods («era_nombre»)."""
	salida = dict(ERAS)
	fuentes = [Path(data) / "datos" / f"naciones{LEGIBLE}"] if data else []
	fuentes += [m / "datos" / f"naciones{LEGIBLE}" for m in carpetas_mod(data)]
	for f in fuentes:
		for v in _sin_doc(leer(f) or {}).values():
			if isinstance(v, dict) and isinstance(v.get("era"), str) and v["era"] and v["era"] not in salida:
				salida[v["era"]] = v.get("era_nombre") if isinstance(v.get("era_nombre"), str) and v.get("era_nombre") else v["era"]
	return salida


# ------------------------------------------------------------------ naciones
def validar_naciones(datos, ruta: Path | None, data: Path | None) -> list[str]:
	if not isinstance(datos, dict):
		return ["El archivo de ejércitos debe ser un objeto con un ejército por identificador."]
	parcial = raiz_mod(ruta) is not None
	armas = ids_conocidos(data, "armas", ruta)
	vehiculos = ids_conocidos(data, "vehiculos", ruta)
	naciones = (ids_conocidos(data, "naciones", ruta) or set()) | set(_sin_doc(datos))
	errores = []
	for ident, n in _sin_doc(datos).items():
		if not _ID.match(str(ident)):
			errores.append(f"El identificador «{ident}» solo puede llevar minúsculas sin tilde, números y guion bajo.")
		if not isinstance(n, dict):
			errores.append(f"«{ident}» debe ser un objeto con sus campos.")
			continue
		nuevo = not parcial or ident not in (ids_conocidos(data, "naciones") or set())
		obligatorios = ("nombre", "ejercito", "gentilicio") if nuevo and "copia" not in n else ()
		for c in obligatorios:
			if not str(n.get(c, "")).strip():
				errores.append(f"El ejército «{ident}» necesita «{c}».")
		for c in ("nombre", "ejercito", "gentilicio", "descripcion", "grito", "bando", "era_nombre", "idioma_gritos"):
			if c in n and not isinstance(n[c], str):
				errores.append(f"El ejército «{ident}»: «{c}» debe ser un texto.")
		if "era" in n and not (isinstance(n["era"], str) and n["era"].strip()):
			errores.append(f"El ejército «{ident}»: «era» debe ser un texto, por ejemplo «segunda_guerra» o «vietnam».")
		elif nuevo and "era" not in n and "copia" not in n:
			errores.append(f"El ejército «{ident}» no dice su era (por ejemplo «segunda_guerra»).")
		if "tuneles" in n and (not isinstance(n["tuneles"], int) or isinstance(n["tuneles"], bool) or n["tuneles"] < 0):
			errores.append(f"El ejército «{ident}»: «tuneles» debe ser un número entero igual o mayor que cero.")
		if "copia" in n and n["copia"] not in naciones:
			errores.append(f"El ejército «{ident}» copia de «{n['copia']}», que no existe.")
		if "armas" in n:
			if not isinstance(n["armas"], dict):
				errores.append(f"El ejército «{ident}»: «armas» debe ser un objeto «familia: lista de armas».")
			else:
				for familia, lista in n["armas"].items():
					if armas is not None and familia not in armas:
						errores.append(f"El ejército «{ident}»: la familia «{familia}» no es un arma que exista.")
					if not isinstance(lista, list) or any(not isinstance(a, str) for a in lista):
						errores.append(f"El ejército «{ident}»: las armas de «{familia}» deben ser una lista de identificadores (vacía si no la tiene).")
						continue
					for a in lista:
						if armas is not None and a not in armas:
							errores.append(f"El ejército «{ident}» usa en «{familia}» el arma «{a}», que no existe.")
		if "vehiculos" in n:
			if not isinstance(n["vehiculos"], dict):
				errores.append(f"El ejército «{ident}»: «vehiculos» debe ser un objeto «tipo genérico: vehículo o vacío».")
			else:
				for tipo, veh in n["vehiculos"].items():
					if vehiculos is not None and tipo not in vehiculos and tipo not in PAPELES_OPCIONALES:
						errores.append(f"El ejército «{ident}»: el tipo de vehículo «{tipo}» no existe.")
					if veh is None or veh == "":          # vacío: ese ejército no lo tiene
						continue
					if not isinstance(veh, str):
						errores.append(f"El ejército «{ident}»: el vehículo de «{tipo}» debe ser un identificador o vacío (null).")
					elif vehiculos is not None and veh not in vehiculos:
						errores.append(f"El ejército «{ident}» usa como «{tipo}» el vehículo «{veh}», que no existe.")
	return errores


# ------------------------------------------------------------------ ia
def _rango(nombre: str, v, minimo: float, maximo: float, donde: str) -> list[str]:
	if not _num(v):
		return [f"{donde}: «{nombre}» debe ser un número."]
	if not minimo <= v <= maximo:
		return [f"{donde}: «{nombre}» vale {v}; debe estar entre {minimo:g} y {maximo:g}."]
	return []


def _validar_parametros_nivel(valores: dict, donde: str) -> list[str]:
	errores = []
	for k, v in valores.items():
		if str(k).startswith("_"):
			continue
		if k in PARAMETROS_IA:
			mn, mx, _ = PARAMETROS_IA[k]
			errores += _rango(k, v, mn, mx, donde)
		elif k in PARES_IA:
			if not _par(v) or v[0] < 0:
				errores.append(f"{donde}: «{k}» debe ser [mínimo, máximo] con dos números iguales o mayores que cero, el primero menor.")
		elif isinstance(v, bool) or isinstance(v, str):
			continue
		elif _num(v):
			if v < 0:
				errores.append(f"{donde}: «{k}» no puede ser negativo.")
		elif isinstance(v, list):
			if not _par(v):
				errores.append(f"{donde}: «{k}» debe ser [mínimo, máximo].")
		else:
			errores.append(f"{donde}: «{k}» tiene un valor que no se entiende.")
	if _num(valores.get("error_minimo_grados")) and _num(valores.get("error_inicial_grados")) and valores["error_minimo_grados"] > valores["error_inicial_grados"]:
		errores.append(f"{donde}: «error_minimo_grados» no puede ser mayor que «error_inicial_grados».")
	return errores


def validar_ia(datos, ruta: Path | None, data: Path | None) -> list[str]:
	if not isinstance(datos, dict):
		return ["El archivo de inteligencia debe ser un objeto."]
	errores = []
	parcial = raiz_mod(ruta) is not None
	if not parcial:
		for c in ("dificultad", "doctrina", "niveles_juego"):
			if c not in datos:
				errores.append(f"Falta la sección «{c}».")
	if "version" in datos and (not isinstance(datos["version"], int) or isinstance(datos["version"], bool)):
		errores.append("«version» debe ser un número entero.")
	serie = leer(Path(data) / "datos" / f"ia{LEGIBLE}") if (data and parcial) else None
	niveles_serie = set(_sin_doc((serie or {}).get("dificultad") or {})) if isinstance(serie, dict) else set()
	dificultad = datos.get("dificultad", {})
	niveles = set(niveles_serie)
	conocidos = set(PARAMETROS_IA) | set(PARES_IA)
	if not isinstance(dificultad, dict):
		errores.append("«dificultad» debe ser un objeto con un nivel por nombre.")
		dificultad = {}
	niveles |= set(_sin_doc(dificultad))
	for nivel, valores in _sin_doc(dificultad).items():
		if not isinstance(valores, dict):
			errores.append(f"El nivel «{nivel}» debe ser un objeto con sus parámetros.")
			continue
		if "base" in valores:
			if valores["base"] not in niveles or valores["base"] == nivel:
				errores.append(f"El nivel «{nivel}» parte del nivel «{valores['base']}», que no existe.")
			cambios = valores.get("cambios", {})
			if not isinstance(cambios, dict):
				errores.append(f"El nivel «{nivel}»: «cambios» debe ser un objeto «parámetro: valor».")
				continue
			for k in cambios:
				if k not in conocidos:
					errores.append(f"El nivel «{nivel}» cambia «{k}», que no es un parámetro de dificultad.")
			errores += _validar_parametros_nivel(cambios, f"Nivel {nivel}")
		else:
			errores += _validar_parametros_nivel(valores, f"Nivel {nivel}")
	doctrina = datos.get("doctrina", {})
	if not isinstance(doctrina, dict):
		errores.append("«doctrina» debe ser un objeto con un ejército por nombre.")
		doctrina = {}
	naciones = (ids_conocidos(data, "naciones", ruta, todos_los_mods=True) or set()) | {"generica"}
	for nacion, d in _sin_doc(doctrina).items():
		donde = f"Doctrina de {nacion}"
		if data is not None and nacion not in naciones:
			errores.append(f"Hay doctrina para «{nacion}», que no es un ejército de naciones.")
		if not isinstance(d, dict):
			errores.append(f"{donde}: debe ser un objeto.")
			continue
		for k, v in d.items():
			if str(k).startswith("_") or isinstance(v, (bool, str)):
				continue
			if k in PARAMETROS_IA and _num(v):
				mx = PARAMETROS_IA[k][1]
				if not -mx <= v <= mx:
					errores.append(f"{donde}: «{k}» se suma al nivel y vale {v}; debe estar entre {-mx:g} y {mx:g}.")
			elif _num(v):
				if v < 0:
					errores.append(f"{donde}: «{k}» no puede ser negativo.")
			elif isinstance(v, list):
				if not _par(v) or v[0] < 0:
					errores.append(f"{donde}: «{k}» debe ser [mínimo, máximo] con números iguales o mayores que cero.")
			else:
				errores.append(f"{donde}: «{k}» tiene un valor que no se entiende.")
	justicia = datos.get("justicia")
	if justicia is not None:
		if not isinstance(justicia, dict):
			errores.append("«justicia» debe ser un objeto.")
		else:
			for k, v in _sin_doc(justicia).items():
				if not isinstance(v, bool) and not (_num(v) and v >= 0):
					errores.append(f"Justicia: «{k}» debe ser sí o no, o un número igual o mayor que cero.")
	ajuste = datos.get("ajuste_dinamico")
	if ajuste is not None:
		if not isinstance(ajuste, dict):
			errores.append("«ajuste_dinamico» debe ser un objeto.")
		else:
			for k in ("activo", "solo_en_calma"):
				if k in ajuste and not isinstance(ajuste[k], bool):
					errores.append(f"Ajuste dinámico: «{k}» debe ser sí o no.")
			for k, mn, mx in (("margen", 0, 1), ("paso", 0, 1), ("ventana_s", 1, 3600)):
				if k in ajuste:
					errores += _rango(k, ajuste[k], mn, mx, "Ajuste dinámico")
			if "objetivo_muertes_por_10_min" in ajuste and not _par(ajuste["objetivo_muertes_por_10_min"]):
				errores.append("Ajuste dinámico: «objetivo_muertes_por_10_min» debe ser [mínimo, máximo].")
			afecta = ajuste.get("afecta", [])
			if not isinstance(afecta, list):
				errores.append("Ajuste dinámico: «afecta» debe ser una lista de parámetros.")
			else:
				for k in afecta:
					if k not in conocidos:
						errores.append(f"Ajuste dinámico: «{k}» no es un parámetro de dificultad.")
	peloton = datos.get("peloton")
	if peloton is not None:
		errores += _validar_peloton(peloton, "Pelotón")
	niveles_juego = datos.get("niveles_juego")
	if niveles_juego is not None:
		if not isinstance(niveles_juego, dict):
			errores.append("«niveles_juego» debe ser un objeto «dificultad del menú: nivel».")
		else:
			for k, v in _sin_doc(niveles_juego).items():
				if v not in niveles:
					errores.append(f"La dificultad del menú «{k}» usa el nivel «{v}», que no existe en «dificultad».")
	return errores


def _validar_peloton(v, donde: str) -> list[str]:
	if not isinstance(v, dict):
		return [f"{donde}: debe ser un objeto."]
	errores = []
	for k, x in v.items():
		if str(k).startswith("_") or isinstance(x, (bool, str)):
			continue
		if isinstance(x, dict):
			errores += _validar_peloton(x, f"{donde}, {k}")
		elif isinstance(x, list):
			if not _par(x) or x[0] < 0:
				errores.append(f"{donde}: «{k}» debe ser [mínimo, máximo].")
		elif _num(x):
			if k in PROBABILIDADES_PELOTON:
				errores += _rango(k, x, 0, 1, donde)
			elif x < 0:
				errores.append(f"{donde}: «{k}» no puede ser negativo.")
		else:
			errores.append(f"{donde}: «{k}» tiene un valor que no se entiende.")
	return errores


# ------------------------------------------------------------------ perfiles
def opciones_config() -> dict[str, object]:
	"""Todas las opciones «seccion.clave» del juego con su valor de fábrica (juego/nucleo/config.py POR_DEFECTO)."""
	from juego.nucleo.config import POR_DEFECTO
	salida = {}
	for seccion, claves in POR_DEFECTO.items():
		if isinstance(claves, dict):
			for clave, valor in claves.items():
				salida[f"{seccion}.{clave}"] = valor
	return salida


def intocable(clave: str) -> bool:
	return any(clave == x or clave.startswith(x + ".") for x in INTOCABLES)


def _tipo_cuadra(defecto, valor) -> bool:
	if isinstance(defecto, bool):
		return isinstance(valor, bool)
	if isinstance(defecto, (int, float)):
		return _num(valor)
	if isinstance(defecto, str):
		return isinstance(valor, str)
	if isinstance(defecto, list):
		return isinstance(valor, list)
	if isinstance(defecto, dict):
		return isinstance(valor, dict)
	return True


def nombre_tipo_opcion(defecto) -> str:
	from editor import modelo
	return "número" if _num(defecto) else modelo.nombre_tipo(defecto)


def validar_perfiles(datos) -> list[str]:
	if not isinstance(datos, dict):
		return ["El archivo de perfiles debe ser un objeto con «perfiles» y «complementos»."]
	opciones = opciones_config()
	errores = []
	for seccion, que in (("perfiles", "El perfil"), ("complementos", "El complemento")):
		lista = datos.get(seccion, [])
		if seccion == "perfiles" and not isinstance(datos.get("perfiles"), list):
			errores.append("Falta la lista «perfiles».")
			continue
		if not isinstance(lista, list):
			errores.append(f"«{seccion}» debe ser una lista.")
			continue
		vistos: set[str] = set()
		for i, p in enumerate(lista, 1):
			if not isinstance(p, dict):
				errores.append(f"{que} {i} debe ser un objeto.")
				continue
			ident = p.get("id")
			nombre = f"{que} «{ident}»" if ident else f"{que} {i}"
			if not isinstance(ident, str) or not _ID.match(ident):
				errores.append(f"{que} {i} necesita un identificador de minúsculas sin tilde, números y guion bajo.")
			elif ident in vistos:
				errores.append(f"{nombre} está repetido.")
			vistos.add(ident)
			if not str(p.get("nombre", "")).strip():
				errores.append(f"{nombre} no tiene nombre.")
			if "descripcion" in p and not isinstance(p["descripcion"], str):
				errores.append(f"{nombre}: «descripcion» debe ser un texto.")
			if "orden" in p and not _num(p["orden"]):
				errores.append(f"{nombre}: «orden» debe ser un número.")
			valores = p.get("valores", {})
			if not isinstance(valores, dict):
				errores.append(f"{nombre}: «valores» debe ser un objeto «seccion.clave: valor».")
				continue
			for clave, v in valores.items():
				if str(clave).startswith("_"):
					continue
				if clave not in opciones:
					errores.append(f"{nombre}: la opción «{clave}» no existe en las opciones del juego.")
				elif intocable(clave):
					errores.append(f"{nombre}: la opción «{clave}» no la cambia nunca un perfil; quítala.")
				elif not _tipo_cuadra(opciones[clave], v):
					errores.append(f"{nombre}: «{clave}» debe ser {nombre_tipo_opcion(opciones[clave])}, como su valor de fábrica ({opciones[clave]!r}).")
	return errores


# ------------------------------------------------------------------ ficha de un mod y partituras
def validar_ficha_mod(datos, ruta: Path | None) -> list[str]:
	if not isinstance(datos, dict):
		return ["La ficha del mod debe ser un objeto."]
	errores = []
	ident = datos.get("id")
	if not isinstance(ident, str) or not _ID.match(ident):
		errores.append("El mod necesita un «id» de minúsculas sin tilde, números y guion bajo.")
	elif ruta is not None and Path(ruta).parent.name != ident:
		errores.append(f"El «id» del mod ({ident}) debe ser el nombre de su carpeta ({Path(ruta).parent.name}).")
	if not str(datos.get("nombre", "")).strip():
		errores.append("El mod necesita un nombre.")
	for c in ("autor", "descripcion", "licencia", "version"):
		if c in datos and not isinstance(datos[c], str):
			errores.append(f"«{c}» debe ser un texto.")
	if "activo_por_defecto" in datos and not isinstance(datos["activo_por_defecto"], bool):
		errores.append("«activo_por_defecto» debe ser sí o no.")
	if datos.get("requiere_version") and not (isinstance(datos["requiere_version"], str) and _VERSION.match(datos["requiere_version"])):
		errores.append("«requiere_version» debe ser una versión como «1.3.0».")
	if "musica" in datos and datos["musica"] not in MUSICA_MOD:
		errores.append("«musica» debe ser «sumar» o «sustituir».")
	return errores


def _validar_pieza(p, donde: str) -> list[str]:
	if not isinstance(p, dict):
		return [f"{donde}: debe ser un objeto."]
	errores = []
	circ = p.get("circunstancia")
	if not isinstance(circ, str) or not any(circ == c or circ.startswith(c + "_") for c in CIRCUNSTANCIAS_MUSICA):
		errores.append(f"{donde}: la circunstancia «{circ}» no existe; empieza por una de estas: {', '.join(CIRCUNSTANCIAS_MUSICA)}.")
	if not str(p.get("nombre", "")).strip():
		errores.append(f"{donde}: necesita un nombre (el del archivo de música).")
	errores += _rango("tempo", p.get("tempo"), 20, 300, donde)
	errores += _rango("tonica", p.get("tonica"), 0, 127, donde)
	if "modo" in p and p["modo"] not in MODOS_MUSICA:
		errores.append(f"{donde}: el modo «{p['modo']}» no existe; puede ser {', '.join(MODOS_MUSICA)}.")
	if "compas" in p:
		errores += _rango("compas", p["compas"], 1, 16, donde)
	pasos = p.get("pasos")
	if not isinstance(pasos, list) or not pasos:
		errores.append(f"{donde}: necesita una lista «pasos».")
	else:
		for i, paso in enumerate(pasos, 1):
			if not isinstance(paso, list) or not paso or not isinstance(paso[0], str):
				errores.append(f"{donde}: el paso {i} debe ser [método, argumentos, argumentos con nombre].")
	return errores


def validar_partitura(datos) -> list[str]:
	if isinstance(datos, dict) and isinstance(datos.get("piezas"), list):
		return [e for i, p in enumerate(datos["piezas"], 1) for e in _validar_pieza(p, f"Pieza {i}")]
	return _validar_pieza(datos, "La partitura")


# ------------------------------------------------------------------ campos nuevos de armas y vehículos
CAMPOS_SI_NO = ("emplazada", "antipersona", "direccional", "sin_explosion", "silenciada", "silencioso", "automatica", "punto_aparicion")
CAMPOS_SONIDO = ("sonido", "sonido_recarga", "motor", "sonido_explosion", "sonido_vacio", "sirena", "sonido_acierto")


def validar_elemento(tipo: str, ident: str, v: dict, armas: set | None, vehiculos: set | None, naciones: set | None) -> list[str]:
	"""Los campos nuevos de un arma o un vehículo (base, nacion, modelo, napalm...)."""
	from editor import modelo
	errores = []
	if "base" in v:
		b = v["base"]
		conocidos = armas if tipo == modelo.ARMAS else vehiculos
		if isinstance(b, str):
			if b == ident:
				errores.append(f"«{ident}»: «base» no puede ser él mismo.")
			elif conocidos is not None and b not in conocidos:
				errores.append(f"«{ident}»: la familia «{b}» de «base» no existe.")
		elif not (tipo == modelo.VEHICULOS and isinstance(b, bool)):
			errores.append(f"«{ident}»: «base» debe ser el identificador de la familia genérica.")
	if "modelo" in v and tipo == modelo.VEHICULOS:
		if not isinstance(v["modelo"], str) or (vehiculos is not None and v["modelo"] not in vehiculos):
			errores.append(f"«{ident}»: el modelo «{v['modelo']}» no es un vehículo que exista.")
	if "nacion" in v and v["nacion"] is not None:
		if not isinstance(v["nacion"], str) or (naciones is not None and v["nacion"] not in naciones):
			errores.append(f"«{ident}»: la nación «{v['nacion']}» no existe en naciones.")
	for c in CAMPOS_SI_NO:
		if c in v and not isinstance(v[c], bool):
			errores.append(f"«{ident}»: «{c}» debe ser sí o no.")
	if "perdigones" in v and (not isinstance(v["perdigones"], int) or isinstance(v["perdigones"], bool) or v["perdigones"] < 1):
		errores.append(f"«{ident}»: «perdigones» debe ser un número entero de 1 en adelante.")
	for c in ("ruido", "activacion", "alcance_min", "subida", "mecha", "radio", "gravedad", "proximidad", "techo", "giro", "aceleracion"):
		if c in v and (not _num(v[c]) or v[c] < 0):
			errores.append(f"«{ident}»: «{c}» debe ser un número igual o mayor que cero.")
	if "zoom" in v and not isinstance(v["zoom"], bool) and (not _num(v["zoom"]) or v["zoom"] < 0):
		errores.append(f"«{ident}»: «zoom» debe ser sí o no, o el aumento de la mira.")
	if "cono" in v and (not _num(v["cono"]) or not 0 <= v["cono"] <= 180):
		errores.append(f"«{ident}»: «cono» debe ser un ángulo entre 0 y 180 grados.")
	if _num(v.get("alcance_min")) and _num(v.get("alcance")) and v["alcance_min"] > v["alcance"]:
		errores.append(f"«{ident}»: «alcance_min» no puede ser mayor que «alcance».")
	if "napalm" in v:
		n = v["napalm"]
		if not isinstance(n, dict):
			errores.append(f"«{ident}»: «napalm» debe ser un objeto con radio, duracion y daño.")
		else:
			for c in ("radio", "duracion", "daño"):
				if c not in n:
					errores.append(f"«{ident}»: a «napalm» le falta «{c}».")
				elif not _num(n[c]) or n[c] < 0:
					errores.append(f"«{ident}»: «napalm», «{c}» debe ser un número igual o mayor que cero.")
	if tipo == modelo.VEHICULOS and "locomocion" in v and v["locomocion"] not in modelo.LOCOMOCIONES:
		errores.append(f"El vehículo «{ident}» tiene una locomoción desconocida: {v['locomocion']}.")
	if tipo == modelo.VEHICULOS and v.get("locomocion") == "helicoptero" and v.get("categoria", "aire") != "aire":
		errores.append(f"El vehículo «{ident}» es un helicóptero: su categoría debe ser «aire».")
	if "blindaje" in v and tipo == modelo.VEHICULOS and v["blindaje"] not in (0, 1, 2):
		errores.append(f"El vehículo «{ident}»: «blindaje» debe ser 0 (ligero), 1 (medio) o 2 (pesado).")
	return errores


# ------------------------------------------------------------------ campos nuevos de los mapas
def validar_mapa(ficha: dict, ruta: Path | None, data: Path | None) -> list[str]:
	errores = []
	if "guerra" in ficha and not (isinstance(ficha["guerra"], str) and ficha["guerra"].strip()):
		errores.append("«guerra» debe ser el texto de una época, por ejemplo «segunda_guerra» o «vietnam».")
	for c in ("historico", "orden_banderas", "helicopteros"):
		if c in ficha and not isinstance(ficha[c], bool):
			errores.append(f"«{c}» debe ser sí o no.")
	for c in ("nombres_banderas", "nombres_pueblos"):
		if c in ficha and (not isinstance(ficha[c], list) or any(not isinstance(x, str) or not x.strip() for x in ficha[c])):
			errores.append(f"«{c}» debe ser una lista de nombres, sin vacíos.")
	if isinstance(ficha.get("nombres_banderas"), list) and len(ficha["nombres_banderas"]) > 10:
		errores.append("«nombres_banderas» tiene más de 10 nombres; un mapa tiene como mucho 10 banderas.")
	if ficha.get("orden_banderas") and not ficha.get("nombres_banderas"):
		errores.append("«orden_banderas» necesita la lista «nombres_banderas», en orden de una base a la otra.")
	if "nombre_volcan" in ficha and not isinstance(ficha["nombre_volcan"], str):
		errores.append("«nombre_volcan» debe ser un texto.")
	if "zonas" in ficha:
		if not isinstance(ficha["zonas"], list):
			errores.append("«zonas» debe ser una lista de zonas con nombre, x, y, radio y descripción.")
		else:
			for i, z in enumerate(ficha["zonas"], 1):
				if not isinstance(z, dict) or not str(z.get("nombre", "")).strip():
					errores.append(f"«zonas», zona {i}: necesita un «nombre».")
					continue
				if "x" in z or "y" in z:
					if not (_num(z.get("x")) and _num(z.get("y"))):
						errores.append(f"«zonas», «{z['nombre']}»: «x» e «y» deben ser números (metros desde la esquina del mapa).")
					if "radio" in z and (not _num(z["radio"]) or z["radio"] <= 0):
						errores.append(f"«zonas», «{z['nombre']}»: «radio» debe ser un número mayor que cero.")
				if "descripcion" in z and not isinstance(z["descripcion"], str):
					errores.append(f"«zonas», «{z['nombre']}»: «descripcion» debe ser un texto.")

	equipos = ficha.get("equipos")
	if isinstance(equipos, dict):
		naciones = ids_conocidos(data, "naciones", ruta)
		vehiculos = ids_conocidos(data, "vehiculos", ruta)
		for e, eq in equipos.items():
			if not isinstance(eq, dict):
				continue
			if "nacion" in eq and eq["nacion"] not in (None, "") and (not isinstance(eq["nacion"], str) or (naciones is not None and eq["nacion"] not in naciones)):
				errores.append(f"El equipo {e} es de la nación «{eq['nacion']}», que no existe.")
			if "tuneles" in eq and (not isinstance(eq["tuneles"], int) or isinstance(eq["tuneles"], bool) or eq["tuneles"] < 0):
				errores.append(f"El equipo {e}: «tuneles» debe ser un número entero igual o mayor que cero.")
			if "vehiculos" in eq:
				if not isinstance(eq["vehiculos"], dict):
					errores.append(f"El equipo {e}: «vehiculos» debe ser un objeto «tipo genérico: vehículo».")
				else:
					for tipo, veh in eq["vehiculos"].items():
						if vehiculos is not None and tipo not in vehiculos and tipo not in PAPELES_OPCIONALES:
							errores.append(f"El equipo {e} cambia el tipo de vehículo «{tipo}», que no existe.")
						if veh is not None and veh != "" and (not isinstance(veh, str) or (vehiculos is not None and veh not in vehiculos)):
							errores.append(f"El equipo {e} usa como «{tipo}» el vehículo «{veh}», que no existe.")
	return errores


# ------------------------------------------------------------------ valores posibles
def enumeracion(tipo: str, ruta: tuple, data: Path | None, archivo: Path | None = None) -> tuple[str, ...] | None:
	"""Valores posibles de los campos nuevos, o None si no es uno de ellos."""
	from editor import modelo
	if not ruta:
		return None
	clave = ruta[-1]

	def ids(nombre: str, todos: bool = False) -> tuple[str, ...] | None:
		s = ids_conocidos(data, nombre, archivo, todos_los_mods=todos)
		return tuple(sorted(s)) if s else None
	if tipo == NACIONES:
		if len(ruta) == 4 and ruta[1] == "armas" and isinstance(ruta[3], int):
			return ids("armas")
		if len(ruta) == 3 and ruta[1] == "vehiculos":
			return ids("vehiculos")
		if len(ruta) == 2 and clave == "era":
			return tuple(eras_conocidas(data))
		if len(ruta) == 2 and clave == "copia":
			return ids("naciones")
		if len(ruta) == 2 and clave == "bando":
			return ("aliados", "eje")
		return None
	if tipo == IA:
		if len(ruta) == 2 and ruta[0] == "niveles_juego":
			return tuple(sorted(_niveles_de(data, archivo)))
		if len(ruta) == 3 and ruta[0] == "dificultad" and clave == "base":
			return tuple(sorted(_niveles_de(data, archivo)))
		if len(ruta) == 3 and ruta[:2] == ("ajuste_dinamico", "afecta"):
			return tuple(PARAMETROS_IA) + tuple(PARES_IA)
		return None
	if tipo == FICHA_MOD and ruta == ("musica",):
		return MUSICA_MOD
	if tipo == PARTITURA and clave == "modo":
		return MODOS_MUSICA
	if tipo in (modelo.MAPA, modelo.MISION):
		if clave == "paisaje":
			return PAISAJES
		if clave == "guerra":
			return tuple(eras_conocidas(data))
		if clave == "nacion" and "equipos" in ruta:
			return ids("naciones", True)
		if len(ruta) >= 2 and ruta[-2] == "vehiculos" and "equipos" in ruta and isinstance(clave, str):
			return ids("vehiculos", True)
		if clave == "equipo" and "vehiculos" in ruta and len(ruta) >= 3 and isinstance(ruta[-2], int):
			return EQUIPO_VEHICULO_MAPA
		return None
	if tipo in (modelo.ARMAS, modelo.VEHICULOS) and len(ruta) == 2:
		nombre = "armas" if tipo == modelo.ARMAS else "vehiculos"
		if clave == "base":
			return ids(nombre)
		if clave == "modelo" and tipo == modelo.VEHICULOS:
			return ids("vehiculos")
		if clave == "nacion":
			return ids("naciones", True)
	return None


def _niveles_de(data: Path | None, archivo: Path | None) -> set[str]:
	salida = set()
	fuentes = [Path(data) / "datos" / f"ia{LEGIBLE}"] if data else []
	if archivo is not None:
		fuentes.append(Path(archivo).with_suffix(LEGIBLE))
	m = raiz_mod(archivo)
	if m is not None:
		fuentes.append(m / "datos" / f"ia{LEGIBLE}")
	for f in fuentes:
		d = leer(f)
		if isinstance(d, dict):
			salida |= set(_sin_doc(d.get("dificultad") or {}))
	return salida


# ------------------------------------------------------------------ ayudas de cada campo
AYUDAS_ARMA = {
	"nombre": "Nombre del arma que se dice en el juego.",
	"descripcion": "Lo que se lee al elegir el arma.",
	"arquetipo": "Comportamiento general del arma para el sonido y los bots (fusil, subfusil, granada, mina...).",
	"modo": "Cómo dispara: bala (impacto inmediato), proyectil (vuela y cae), lanzar (granada con mecha), colocar (mina), "
			"herramienta (reparar o curar), observar (prismáticos), cuerpo (cuchillo), carga (explosivo), llama (lanzallamas: un chorro "
			"en cono a poca distancia) o mortero (tiro en parábola por encima de los muros).",
	"base": "Familia genérica de la que sale el arma (fusil, subfusil, ametralladora, mortero, lanzallamas...). Con ella el juego, los bots "
			"y el sonido saben qué es, y cada ejército la cambia por la suya. Las armas genéricas no la llevan.",
	"nacion": "Ejército al que pertenece el arma, por su identificador en naciones. Es informativo.",
	"daño": "Daño de cada impacto a un soldado (100 es la vida de un soldado normal).",
	"daño_vehiculo": "Daño contra vehículos sin blindaje; contra blindaje 1 y 2 se multiplica por blindaje_1 y blindaje_2.",
	"blindaje_1": "Multiplicador del daño contra vehículos de blindaje medio (de 0 a 1).",
	"blindaje_2": "Multiplicador del daño contra vehículos de blindaje pesado (de 0 a 1).",
	"alcance": "Distancia máxima útil, en metros.",
	"alcance_min": "Distancia mínima a la que puede disparar, en metros (morteros). Debe ser menor que el alcance.",
	"cadencia": "Disparos por segundo.",
	"cargador": "Balas o cargas en cada cargador.",
	"reserva": "Balas o cargas de reserva al aparecer.",
	"recarga": "Segundos que tarda en recargar.",
	"dispersion": "Error del disparo en grados.",
	"caida": "Cuánto cae la bala con la distancia.",
	"velocidad": "Velocidad del proyectil en metros por segundo.",
	"gravedad": "Cuánto le afecta la gravedad al proyectil (1 es normal).",
	"radio": "Radio de la explosión, en metros.",
	"mecha": "Segundos hasta que explota (granadas y cargas).",
	"automatica": "Sí: dispara mientras mantienes la tecla. No: un disparo por pulsación.",
	"zoom": "Sí: el arma tiene mira telescópica (fusiles de precisión).",
	"sonido": "Clave del catálogo de sonidos que suena al disparar.",
	"sonido_recarga": "Clave del catálogo de sonidos que suena al recargar.",
	"sonido_explosion": "Clave del catálogo de sonidos de la explosión.",
	"sonido_vacio": "Clave del catálogo de sonidos que suena al vaciar el cargador (por ejemplo el «ping» del Garand).",
	"sonido_acierto": "Clave del catálogo de sonidos que suena al acertar.",
	"perdigones": "Escopetas: cuántos perdigones salen en cada disparo (número entero de 1 en adelante).",
	"emplazada": "Sí: ametralladora que solo es precisa agachado o tumbado.",
	"silenciada": "Sí: el disparo apenas se oye.",
	"silencioso": "Sí: el arma no hace ruido (cuchillo).",
	"ruido": "A cuántos metros se oye el disparo. Si falta, lo decide el modo del arma.",
	"napalm": "Fuego que queda ardiendo en el suelo: objeto con radio (metros), duracion (segundos) y daño (por segundo).",
	"duracion": "Segundos que arde el napalm.",
	"antipersona": "Sí: mina o trampa contra soldados, no contra vehículos.",
	"direccional": "Sí: la explosión sale hacia delante en abanico (mina Claymore).",
	"activacion": "Distancia en metros a la que se activa la mina o la trampa al pasar alguien.",
	"sin_explosion": "Sí: la trampa hiere sin explotar (por ejemplo una trampa de estacas).",
	"cono": "Lanzallamas: ancho del chorro, en grados (de 0 a 180).",
	"potencia": "Herramientas: cuánta vida repara o cura cada vez.",
	"daño_sigilo": "Daño al atacar por la espalda sin ser visto.",
	"indirecto": "Sí: dispara en parábola, sin ver el blanco.",
	"hereda_velocidad": "Sí: el proyectil suma la velocidad de quien lo lanza (aviones).",
	"proximidad": "Espoleta de proximidad: explota a esa distancia del blanco, en metros.",
}
AYUDAS_VEHICULO = {
	"nombre": "Nombre del vehículo que se dice en el juego.",
	"descripcion": "Lo que se lee al elegir o subir al vehículo.",
	"categoria": "tierra, aire, agua o fijo (emplazamientos como el antiaéreo). Un helicóptero es de categoría aire.",
	"locomocion": "Cómo se mueve: rueda, oruga, aire (avión), helicoptero (vuela parado y sube y baja), agua, agua_profunda o fijo.",
	"base": "Familia genérica del vehículo (jeep, tanque, caza, helicoptero...). Los mapas ponen genéricos y cada ejército los cambia por "
			"los suyos. Los genéricos no la llevan.",
	"modelo": "Genérico concreto del que sale un vehículo histórico (por ejemplo «tanque_pesado» para el Tiger I).",
	"nacion": "Ejército al que pertenece el vehículo, por su identificador en naciones.",
	"vida": "Puntos de vida del vehículo.",
	"blindaje": "0 ligero, 1 medio o 2 pesado.",
	"velocidad_max": "Velocidad máxima en metros por segundo.",
	"velocidad_min": "Velocidad mínima en el aire, en metros por segundo (aviones).",
	"marcha_atras": "Velocidad máxima marcha atrás, en metros por segundo.",
	"aceleracion": "Metros por segundo que gana cada segundo.",
	"giro": "Grados por segundo a los que gira.",
	"subida": "Helicópteros: metros por segundo a los que sube o baja.",
	"techo": "Altura máxima de vuelo, en metros.",
	"despegue": "Velocidad para despegar, en metros por segundo.",
	"sirena": "Clave de sonido que suena al picar (la sirena del Stuka).",
	"motor": "Clave del catálogo de sonidos del motor.",
	"asientos": "Lista de asientos: el primero conduce. Cada uno con sus armas; torreta gira el arma con las flechas.",
	"punto_aparicion": "Sí: se puede aparecer en este vehículo.",
	"reaparicion": "Segundos que tarda en volver a aparecer tras ser destruido.",
	"radio": "Radio del vehículo para los choques, en metros.",
	"alto": "Alto del vehículo, en metros.",
	"pendiente_max": "Pendiente máxima que sube, en grados.",
	"calado": "Barcos: profundidad que necesita, en metros.",
	"varar": "Sí: puede llegar a la playa (lanchas de desembarco).",
}
AYUDAS_MAPA = {
	"paisaje": "Vegetación, suelo y sonido del mapa: nieve, ruinas, selva, volcan, bocage, estepa, montana, tropical o vacío (el del bioma).",
	"guerra": "Época del mapa: segunda_guerra, vietnam o la de un mod. Decide qué ejércitos se pueden elegir en él.",
	"historico": "Sí: el mapa sale en Batallas históricas.",
	"nombres_banderas": "Nombres propios de las banderas que genera el mapa, en vez de los de serie.",
	"orden_banderas": "Sí: los nombres de las banderas van en orden, de la base del equipo A a la del B.",
	"nombre_volcan": "Nombre del monte principal del mapa.",
	"zonas": "Zonas con nombre y descripción que el jugador oye al entrar y con Mayúsculas+L: lista de {nombre, x, y, radio, descripcion}. "
			 "Sin x ni y, solo pone la descripción a la zona generada que se llame así (un pueblo, una bandera, una playa).",
	"tipos_obra": "Obras que construyen los ingenieros en este mapa: lista de tipos de logistica.json (sacos, alambrada, nido, bunker o los de un mod).",

	"helicopteros": "Sí: pone helipuertos en las bases.",
	"nacion": "Ejército del equipo, por su identificador en naciones. Cambia las armas y los vehículos genéricos por los suyos.",
	"tuneles": "Cuántas entradas de túnel ocultas tiene el equipo para aparecer.",
	"bioma": "Forma del terreno y del agua: campo, desierto, costa, islas o puerto.",
	"tamano": "Lado del mapa, en metros (de 500 a 4000).",
	"relieve": "Lo montañoso que es el terreno (de 0 a 1).",
	"vegetacion": "Cantidad de árboles y matorrales (de 0 a 1).",
	"num_banderas": "Cuántas banderas genera el mapa (de 1 a 10).",
	"num_pueblos": "Cuántos pueblos genera el mapa (de 0 a 6).",
	"semilla": "Número que decide todo lo que la ficha no fija: la misma semilla da siempre el mismo mapa.",
	"aviacion": "Sí: el mapa tiene aviones.",
	"armada": "Sí: el mapa tiene barcos.",
	"blindados": "Sí: el mapa tiene carros de combate.",
	"orden": "Puesto del mapa en los menús (los mods, de 300 en adelante).",
}
AYUDAS_NACION = {
	"nombre": "Nombre corto del ejército, por ejemplo «Finlandia».",
	"ejercito": "Nombre completo del ejército, por ejemplo «Ejército finlandés».",
	"gentilicio": "Cómo se llama a sus soldados, en plural: «finlandeses».",
	"bando": "Bando del ejército: aliados o eje (u otro texto).",
	"era": "Época del ejército: segunda_guerra, vietnam o una nueva (por ejemplo «corea»). Es un texto.",
	"era_nombre": "Nombre de una época nueva tal y como se dice en el juego, por ejemplo «Guerra de Corea».",
	"descripcion": "Lo que se lee al elegir el ejército.",
	"grito": "Clave de sonido opcional que suena cuando un grupo de este ejército grita en combate.",
	"idioma_gritos": "Idioma de las voces de este ejército (es, en...).",
	"tuneles": "Número de entradas de túnel ocultas por las que aparece este ejército.",
	"copia": "Otro ejército del que se parte: solo se cambia lo que se escriba aquí.",
	"armas": "Familia genérica -> lista de armas del ejército. La primera es la de serie; las demás se eligen al aparecer. "
			 "Una lista vacía quiere decir que no tiene esa arma.",
	"vehiculos": "Vehículo genérico de los mapas -> el de este ejército. Vacío (null): no tiene ese vehículo y no se pone.",
}
AYUDAS_IA = {
	"version": "Versión del formato del archivo.",
	"dificultad": "Niveles de dificultad: cada uno con sus parámetros. «personalizado» parte de «base» y aplica «cambios».",
	"base": "Nivel del que parte este nivel personalizado.",
	"cambios": "Parámetros que cambian respecto al nivel de «base».",
	"doctrina": "Estilo de cada ejército: los números que también están en la dificultad se suman a ella; el resto se toman tal cual.",
	"justicia": "Reglas para que quien juega de oído no muera sin aviso.",
	"aviso_antes_de_disparar": "Sí: el enemigo se oye antes de disparar.",
	"gracia_reaparicion_s": "Segundos sin que te disparen al reaparecer.",
	"silbido_artilleria_s": "Segundos de silbido antes de que caiga la artillería.",
	"grito_granada": "Sí: se grita «¡granada!» cuando cae una cerca.",
	"ajuste_dinamico": "Ajuste automático de la dificultad según cómo te va.",
	"activo": "Sí: está activado.",
	"margen": "Cuánto puede cambiar la dificultad, de 0 a 1.",
	"ventana_s": "Segundos que se miran para decidir el ajuste.",
	"paso": "Cuánto cambia en cada ajuste, de 0 a 1.",
	"solo_en_calma": "Sí: solo se ajusta cuando no hay combate.",
	"objetivo_muertes_por_10_min": "Cuántas veces quieres morir cada 10 minutos: [mínimo, máximo].",
	"afecta": "Parámetros de dificultad que cambia el ajuste dinámico.",
	"peloton": "Cambio de soldado y cómo se portan tus compañeros.",
	"niveles_juego": "Qué nivel de dificultad usa cada dificultad del menú (facil, normal, dificil, elite, personalizado).",
	"distancia_preferida_m": "Distancia a la que prefieren combatir, en metros: [mínimo, máximo].",
	"eje_ametralladora": "Cuánto gira su táctica alrededor de la ametralladora (de 0 a 1).",
	"fuego_y_movimiento": "Cuánto avanzan cubriéndose unos a otros (de 0 a 1).",
	"disciplina_fuego": "Cuánto esperan a tener un buen blanco antes de disparar (de 0 a 1).",
	"llamar_artilleria": "Probabilidad de pedir artillería (de 0 a 1).",
	"ataque_nocturno": "Preferencia por atacar de noche (de 0 a 1).",
	"infiltracion": "Cuánto se infiltran entre tus líneas (de 0 a 1).",
	"emboscada": "Preferencia por las emboscadas (de 0 a 1).",
	"carga_banzai": "Sí: cargan en masa cuando la moral cae.",
	"francotirador_arbol": "Sí: ponen francotiradores en los árboles.",
	"trampas": "Cuántas trampas ponen (de 0 a 1).",
	"defensa_profundidad": "Cuánto se defienden en varias líneas (de 0 a 1).",
	"fuego_sorpresa": "Sí: disparan poco y bien, en ráfagas cortas, y cambian de posición (Alemania).",
	"cambio_posicion_s": "Segundos disparando desde el mismo sitio antes de cambiar a otra cobertura: [mínimo, máximo]. Solo con fuego por sorpresa.",
	"contraataque": "Probabilidad de acudir a recuperar una bandera recién perdida (de 0 a 1).",
	"oleadas": "Sí: los caídos no vuelven uno a uno, sino todos juntos en oleadas que cargan sin cubrirse.",
	"oleada_intervalo_s": "Segundos entre dos oleadas.",
	"oleada_carga_s": "Segundos que dura la carga de una oleada (avanzan sin cubrirse).",
	"umbral_banzai": "Moral (sumada al umbral de retirada) por debajo de la cual cargan en vez de retirarse, de 0 a 1.",
	"distancia_disparo_emboscada_m": "Metros a los que abren fuego los emboscados y los francotiradores apostados si no los han descubierto.",
	"cebo_para_localizar": "Sí: al perder al enemigo, uno se levanta y dispara al aire para que el enemigo responda y se delate.",
	"artilleria_retardo_mult": "Multiplica el retardo de la artillería que piden (menos de 1: llega antes).",
	"distancia_seguridad_artilleria_m": "No piden artillería si hay alguno de los suyos a menos de estos metros del blanco.",
	"apoyo_helicoptero": "Probabilidad de subirse a un helicóptero de los suyos para ir lejos (de 0 a 1).",
	"iniciativa": "En la doctrina: probabilidad de romper el contacto si les atacan antes de que ellos disparen. En el pelotón: probabilidad de que un compañero actúe por su cuenta cuando no le has dado ninguna orden (los demás te siguen). De 0 a 1.",
	"bajas_para_retirada": "Fracción de la escuadra caída (de 0 a 1) que la hace retirarse. Solo con golpe y retirada.",
	"golpe_y_retirada_s": "Segundos de combate tras los que la escuadra se retira (0: nunca).",
	"agarrar_cinturon_m": "Metros a los que se pegan al enemigo que tiene artillería o aviación antes de disparar (0: no lo hacen).",
	"tuneles": "Sí: al retirarse van a una entrada de túnel propia si hay una cerca.",
	"francotiradores": "Probabilidad de que un soldado de reconocimiento sea un francotirador apostado (de 0 a 1).",
	"recuperar_caidos": "Sí: al retirarse, uno arrastra al compañero herido grave.",
	"zapadores": "Sí: algunos ingenieros se infiltran, sobre todo de noche, y ponen cargas en armas fijas y objetivos.",
	"antiaereo_ligero": "Probabilidad de disparar con armas ligeras a aviones y helicópteros en vuelo (de 0 a 1).",
	"no_detectar_mas_alla_de_lo_audible": "Sí: un enemigo nunca te oye desde más lejos de lo que tú le oirías.",
	"retardo_ficha_si_jugador_no_conoce_al_tirador": "Segundos de disparos de aviso de un tirador al que todavía no has oído ni visto.",
	"cambio_personaje": "Cambiar de soldado dentro de tu pelotón: esperas, límites y qué se oye.",
	"enfriamiento_s": "Segundos de espera entre dos cambios de soldado.",
	"bloqueo_tras_daño_s": "Segundos sin poder cambiar de soldado tras recibir daño.",
	"permitir_bajo_fuego": "Sí: se puede cambiar de soldado bajo fuego.",
	"radio_maximo_m": "Metros a los que puede estar como mucho el soldado al que te cambias.",
	"desorientacion_s": "Segundos de desorientación tras cambiar de soldado.",
	"limite_por_minuto": "Cambios de soldado por minuto como mucho (0: sin límite).",
	"al_morir_ofrecer": "Sí: al caer se ofrece cambiar a otro soldado del pelotón.",
	"mantener_accion_al_soltar_s": "Segundos que el bot que se queda con tu cuerpo sigue haciendo lo que hacías.",
	"fundido_audio_s": "Segundos del fundido de sonido al cambiar de soldado.",
	"compañeros": "Cómo se portan los bots de tu pelotón.",
	"obediencia": "Cuánto aguantan sin retirarse si estás con ellos (de 0 a 1).",
	"distancia_formacion_m": "Metros a los que te siguen en la cuña: en calma, en interiores y en combate, cada uno [mínimo, máximo].",
	"calma": "Distancia en la formación cuando no hay combate: [mínimo, máximo] metros.",
	"interior": "Distancia en la formación dentro de un edificio: [mínimo, máximo] metros.",
	"combate": "Distancia en la formación en combate: [mínimo, máximo] metros.",
	"radio_cobertura_alrededor_lider_m": "Metros alrededor de ti en los que buscan cobertura tus compañeros.",
	"cono_libre_delante_lider_grados": "Grados delante de ti que dejan libres: si uno se mete en tu línea de tiro, se aparta.",
	"seguir_postura_lider_s": "Segundos que tardan en copiar tu postura (de pie, agachado o tumbado).",
	"permiso_fuego": "Cuándo abren fuego: libre (siempre), si_descubiertos (cuando el enemigo sabe de vosotros, si disparas tú o de muy cerca) o si_disparan (solo responden).",
	"letalidad": "Cuánto aciertan respecto a un enemigo del mismo nivel (de 0 a 1).",
	"acertar_si_jugador_no_lo_oye": "Cuánto aciertan al enemigo que tú no oyes (de 0 a 1): así no te quitan las bajas sin enterarte.",
	"proteger_al_jugador": "Preferencia por el enemigo que está cerca de ti al elegir a quién disparar (de 0 a 1).",
	"recolocar_si_lejos_m": "Metros a partir de los que un compañero deja lo que hace y vuelve corriendo contigo.",
	"reanimacion": "Rescate de heridos graves del pelotón: van a por él (a ti primero), lo arrastran a cubierto y, si es médico, lo curan. Necesita las heridas activadas.",
	"activa": "Sí: está activada.",
	"tiempo_reanimar_s": "Segundos que arrastran al herido hacia cubierto antes de soltarlo. La duración del herido grave está en heridas.json.",
	"reanimadores_por_caido": "Cuántos compañeros van a por cada herido grave.",
	"radio_m": "Metros hasta los que un compañero va a por un herido grave.",
	"curar_umbral_vida": "Vida por debajo de la cual el médico va a curar a un compañero.",
	"avisos": "Cómo avisan tus compañeros de un enemigo nuevo.",
	"intervalo_min_s": "Segundos mínimos entre dos avisos de contacto de tus compañeros.",
	"direccion": "Cómo dicen dónde está el enemigo: relativa (a tu derecha...), absoluta (punto cardinal) o ninguna.",
	"voces_nacionales": "Sí: si hay voces grabadas del ejército (carpetas <ejército>_1, <ejército>_2... en data/voces), se usan esas.",
	"susurro_en_sigilo": "Sí: en una misión de sigilo sin alarma los compañeros susurran y solo se les oye de cerca.",
	"huir_de_granada_m": "Metros: si cae una granada más cerca, el compañero se aparta corriendo.",
	"agacharse_francotirador_s": "Segundos que se tiran al suelo tras el disparo de un francotirador: [mínimo, máximo].",
}
AYUDAS_MOD = {
	"id": "Identificador del mod: minúsculas sin tilde, números y guion bajo. Es también el nombre de su carpeta en data/mods.",
	"nombre": "Nombre del mod que se oye en el menú Mods.",
	"autor": "Quién ha hecho el mod.",
	"version": "Versión del mod, por ejemplo 1.0.",
	"descripcion": "Una frase que se oye en el menú Mods.",
	"licencia": "Licencia del mod y de los sonidos, músicas o voces que no sean tuyos.",
	"activo_por_defecto": "Sí: el mod está activo al instalarlo. No: hay que activarlo en el menú Mods.",
	"requiere_version": "Versión del juego que necesita, por ejemplo 1.3.0.",
	"musica": "sumar: sus pistas se añaden a las de serie; sustituir: solo suenan las del mod donde traiga pistas.",
}
AYUDAS_PARTITURA = {
	"circunstancia": "Cuándo suena: menu, carga, briefing, entrenamiento, combate_calma, combate_tension, combate_intenso, aire, mar, victoria, "
					 "derrota, creditos, generador o sigilo; con «_época» al final suena solo en esa época.",
	"nombre": "Nombre del archivo de música que se genera.",
	"descripcion": "Cómo suena la pieza.",
	"tempo": "Negras por minuto (de 20 a 300).",
	"tonica": "Nota de la tónica en número MIDI (60 es el do central).",
	"modo": "Escala: EOLIO (menor), DORICO, FRIGIO, JONICO (mayor), LIDIO o MIXOLIDIO.",
	"compas": "Tiempos por compás.",
	"pasos": "Lista de pasos: [método, argumentos, argumentos con nombre]. Mira herramientas/generar_musica.py, función pieza_json.",
	"ajustes": "Ajustes del sonido final, por ejemplo la sonoridad.",
}


def ayuda_campo(tipo: str, ruta: tuple) -> str:
	"""Para qué sirve el campo de esa ruta, o texto vacío si no hay ayuda."""
	from editor import modelo
	if not ruta:
		return ""
	clave = ruta[-1]
	if isinstance(clave, int):
		if tipo == NACIONES and len(ruta) == 4 and ruta[1] == "armas":
			return "Arma de este ejército para esa familia. La primera es la de serie; las demás se eligen al aparecer."
		return ""
	if tipo == modelo.ARMAS:
		return AYUDAS_ARMA.get(clave, "")
	if tipo == modelo.VEHICULOS:
		if "asientos" in ruta and clave in ("torreta", "protegido", "indirecto", "propias"):
			return {"torreta": "Sí: el asiento gira su arma con las flechas, aparte del casco.",
					"protegido": "Sí: no se le puede disparar desde fuera.",
					"indirecto": "Sí: el arma de este asiento dispara en parábola.",
					"propias": "Sí: puede usar sus propias armas desde el asiento."}[clave]
		return AYUDAS_VEHICULO.get(clave, "")
	if tipo in (modelo.MAPA, modelo.MISION):
		if len(ruta) >= 3 and ruta[-3] == "equipos":
			if clave == "vehiculos":
				return "Cambios de vehículos de este equipo: tipo genérico -> vehículo concreto (por ejemplo tanque -> panzer_iii)."
			if clave == "nombre":
				return "Nombre del equipo que se dice en el juego."
		if len(ruta) >= 2 and ruta[-2] == "vehiculos" and "equipos" in ruta:
			return f"Vehículo que pone este equipo donde el mapa pone un «{clave}» genérico."
		if clave == "equipo" and "vehiculos" in ruta:
			return "Equipo del vehículo: A, B, neutral o bandera (el de quien tenga la bandera más cercana al empezar)."
		return AYUDAS_MAPA.get(clave, "")
	if tipo == NACIONES:
		if len(ruta) == 3 and ruta[1] == "armas":
			return f"Armas de este ejército para la familia «{clave}». La primera es la de serie; lista vacía: no la tiene."
		if len(ruta) == 3 and ruta[1] == "vehiculos":
			return f"Vehículo de este ejército donde los mapas ponen un «{clave}». Vacío (null): no lo tiene."
		return AYUDAS_NACION.get(clave, "") if len(ruta) == 2 else ""
	if tipo == IA:
		if clave in PARAMETROS_IA:
			mn, mx, texto = PARAMETROS_IA[clave]
			if len(ruta) >= 2 and ruta[0] == "doctrina":
				return f"{texto} En la doctrina se suma al nivel de dificultad: de {-mx:g} a {mx:g}."
			return f"{texto} De {mn:g} a {mx:g}."
		if clave in PARES_IA:
			return PARES_IA[clave]
		if len(ruta) == 2 and ruta[0] == "dificultad":
			return f"Nivel de dificultad «{clave}» con sus parámetros."
		if len(ruta) == 2 and ruta[0] == "doctrina":
			return "Doctrina genérica: la base de todos los ejércitos." if clave == "generica" else f"Doctrina del ejército «{clave}»."
		if len(ruta) == 2 and ruta[0] == "niveles_juego":
			return f"Nivel de dificultad que usa la dificultad «{clave}» del menú."
		return AYUDAS_IA.get(clave, "")
	if tipo == PERFILES:
		if len(ruta) == 4 and ruta[2] == "valores" and isinstance(clave, str):
			opciones = opciones_config()
			if clave in opciones:
				return f"Opción «{clave}» del juego. Valor de fábrica: {opciones[clave]!r} ({nombre_tipo_opcion(opciones[clave])})."
			return f"«{clave}» no es una opción del juego: el perfil la ignora."
		return {"id": "Identificador del perfil: minúsculas sin tilde, números y guion bajo.",
				"nombre": "Nombre del perfil que se oye al elegirlo.", "descripcion": "Lo que dice F1 sobre este perfil.",
				"orden": "Puesto en la lista de perfiles.", "valores": "Opciones que cambia el perfil: «seccion.clave» -> valor.",
				"perfiles": "Perfiles de jugador: se elige uno en la primera ejecución y en Opciones.",
				"complementos": "Complementos que se suman al perfil (una mano, un oído, braille...)."}.get(clave, "")
	if tipo == FICHA_MOD:
		return AYUDAS_MOD.get(clave, "")
	if tipo == PARTITURA:
		return AYUDAS_PARTITURA.get(clave, "")
	return ""
