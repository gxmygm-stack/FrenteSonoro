"""Modelo del editor de contenidos: archivos de datos, documento abierto, deshacer y validación.

No depende de wx: así se prueba con pytest sin abrir ventanas. La ventana (ventana.py) solo llama a estas funciones y
muestra lo que devuelven.

Formas de un archivo de datos (ver juego/nucleo/cifrado.py): «nombre.json» legible y «nombre.fsd» protegido (cifrado y
firmado). Cada archivo existe en una sola de las dos formas; al guardar con la otra, la anterior desaparece. El editor
abre las dos de forma transparente y, al guardar, conserva la forma del archivo salvo que se pida otra.

Una «ruta» dentro de un documento es una tupla de claves (en los objetos) e índices (en las listas), desde la raíz:
``("fusil", "daño")`` o ``("objetivos", 2, "tipo")``. La raíz es la tupla vacía.
"""
from __future__ import annotations

import copy
import json
import logging
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from editor import esquemas
from juego.nucleo import cifrado, rutas
from juego.nucleo.cifrado import EXT, LEGIBLE, MARCA, esta_cifrado

log = logging.getLogger("frente.editor.modelo")

# ------------------------------------------------------------------ categorías y tipos
ARMAS = "armas"
CLASES = "clases"
VEHICULOS = "vehiculos"
MAPA = "mapa"
MISION = "mision"
SONIDOS = "sonidos"
PACK = "pack"
VOCES = "voces"
IDIOMA = "idioma"
CAMPANA = "campana"
NACIONES = esquemas.NACIONES
IA = esquemas.IA
PERFILES = esquemas.PERFILES
FICHA_MOD = esquemas.FICHA_MOD
PARTITURA = esquemas.PARTITURA
OTRO = "otro"
DATOS_DE_SERIE = ("armas", "clases", "vehiculos", "naciones", "ia", "perfiles")

CATEGORIAS = (
	("armas", "Armas"),
	("clases", "Clases"),
	("vehiculos", "Vehículos"),
	("naciones", "Ejércitos (naciones)"),
	("ia", "Inteligencia de los bots"),
	("perfiles", "Perfiles de jugador"),
	("mapas", "Mapas de serie"),
	("mapas_usuario", "Tus mapas"),
	("misiones", "Misiones de serie"),
	("misiones_usuario", "Tus misiones"),
	("campanas", "Campañas"),
	("sonidos", "Sonidos"),
	("packs", "Packs de sonidos"),
	("voces", "Voces"),
	("idiomas", "Idiomas"),
	("mods", "Mods"),
)
NOMBRES_CATEGORIA = dict(CATEGORIAS)

COMODIN_DATOS = f"*{EXT};*{LEGIBLE}"
FILTRO_ABRIR = (f"Datos de Frente Sonoro (*{EXT};*{LEGIBLE})|{COMODIN_DATOS}|Datos de Frente Sonoro protegidos (*{EXT})|*{EXT}|"
				f"JSON legible (*{LEGIBLE})|*{LEGIBLE}|Todos los archivos (*.*)|*.*")
FILTRO_GUARDAR = f"JSON legible (*{LEGIBLE})|*{LEGIBLE}|Datos de Frente Sonoro protegidos (*{EXT})|*{EXT}"

# Enumeraciones conocidas (las del juego se cargan perezosamente para no importar numpy al arrancar).
MODOS_ARMA = ("bala", "proyectil", "lanzar", "colocar", "herramienta", "observar", "cuerpo", "carga", "llama", "mortero", "torpedo",
			  "carga_profundidad")             # 1.4.11: los del submarino y del destructor
CATEGORIAS_VEHICULO = ("tierra", "aire", "agua", "fijo")
LOCOMOCIONES = ("rueda", "oruga", "aire", "helicoptero", "agua", "agua_profunda", "submarino", "fijo")
EQUIPOS = ("A", "B")
DUEÑOS = ("neutral", "A", "B")
DIFICULTADES = ("facil", "normal", "dificil")
CATEGORIAS_SONIDO = ("efectos", "interfaz", "navegacion", "vehiculos", "ambiente")
GRUPOS_FRASE = ("radio", "orden", "grito", "mando")
HORAS = ("dia", "atardecer", "noche")
CLIMAS = ("despejado", "niebla", "lluvia", "tormenta", "viento", "nieve")


def climas_de_mods(data: Path) -> tuple:
	"""Los estados del tiempo que añaden los mods en datos/clima.json («humo_incendios» de Varsovia): también valen."""
	out = []
	for c in sorted((Path(data) / "mods").glob("*/datos/clima.json")) if (Path(data) / "mods").is_dir() else []:
		try:
			out += [k for k in (cifrado.leer_json(c).get("estados") or {}) if k not in CLIMAS and k not in out]
		except (OSError, ValueError):
			continue
	return tuple(out)
ALARMAS = ("refuerzos", "falla")
# Objetivos que necesitan un lugar: una bandera, una zona (solo sigilo y llegar) o una posición [x, y].
CON_LUGAR = ("llegar", "sigilo", "eliminar_oficial", "rescatar", "recoger", "puesto_tirador", "contener", "contrafrancotirador")
CON_ZONA = ("llegar", "sigilo")
# Campos de la misión que no son del generador básico, con su valor por defecto.
CAMPOS_MISION = {"hora": "dia", "clima": "despejado", "sigilo": False, "guardias": False, "alarma": "refuerzos", "refuerzos": 4,
				 "clase_recomendada": "asalto", "tiempo_limite": 0}
HUECO = re.compile(r"\{[^{}]*\}")


def biomas() -> tuple[str, ...]:
	from juego.mundo import generador
	return tuple(generador.BIOMAS)


def tipos_objetivo() -> tuple[str, ...]:
	from juego.simulacion import modos
	return tuple(modos.TIPOS_OBJETIVO)


def plantillas_mision() -> dict[str, str]:
	"""Identificador de plantilla -> nombre legible."""
	from juego.simulacion import generador_misiones
	return {k: v[0] for k, v in generador_misiones.PLANTILLAS.items()}


def clases_objetivo() -> dict[str, str]:
	from juego.simulacion import generador_misiones
	return dict(generador_misiones.CLASES_OBJETIVO)


# ------------------------------------------------------------------ lectura y escritura exactas
def leer_archivo(ruta):
	"""Lee exactamente ese archivo, protegido o legible (sin buscar la otra forma). Lanza OSError o ValueError."""
	with open(ruta, "rb") as f:
		datos = f.read()
	if datos.startswith(MARCA):
		return cifrado.descifrar(datos)
	return json.loads(datos.decode("utf-8-sig"))


def escribir_copia(destino, objeto, protegido: bool) -> Path:
	"""Escribe una copia en ``destino`` sin tocar ningún otro archivo (exportar). Un protegido siempre lleva .fsd."""
	destino = Path(destino)
	if protegido and destino.suffix.lower() != EXT:
		destino = destino.with_suffix(EXT)
	datos = cifrado.cifrar(objeto) if protegido else json.dumps(objeto, ensure_ascii=False, indent=1).encode("utf-8")
	tmp = destino.with_name(destino.name + ".tmp")
	tmp.write_bytes(datos)
	os.replace(tmp, destino)
	return destino


def es_protegido(ruta: Path) -> bool:
	return Path(ruta).suffix.lower() == EXT or esta_cifrado(ruta)


# ------------------------------------------------------------------ archivos de data
@dataclass
class EntradaArchivo:
	"""Un archivo de datos editable, con su categoría y su forma (protegido o legible)."""
	ruta: Path
	categoria: str
	tipo: str
	protegido: bool
	etiqueta: str = ""

	@property
	def estado(self) -> str:
		return "protegido" if self.protegido else "legible"

	def texto(self) -> str:
		"""Lo que se lee en la lista: nombre y estado."""
		return f"{self.etiqueta or self.ruta.name}, {self.estado}"


def tipo_por_ruta(ruta: Path) -> str:
	"""Qué contiene un archivo, deducido de su nombre y su carpeta (sirve también dentro de los mods)."""
	ruta = Path(ruta)
	nombre = ruta.stem.lower()
	carpeta = ruta.parent.name.lower()
	if nombre in DATOS_DE_SERIE and carpeta == "datos":
		return nombre
	if nombre == "mod" and ruta.parent.parent.name.lower() == "mods":
		return FICHA_MOD
	if carpeta == "partituras":
		return PARTITURA
	if carpeta in ("mapas", "mapas_usuario"):
		return MAPA
	if carpeta in ("misiones", "misiones_usuario"):
		return MISION
	if carpeta == "campanas":
		return CAMPANA
	if carpeta == "sonidos" and nombre == "catalogo":
		return SONIDOS
	if nombre == "pack" and ruta.parent.parent.name.lower() == "packs":
		return PACK
	if carpeta == "voces":
		return VOCES
	if ruta.parent.parent.name.lower() == "idiomas":
		return IDIOMA
	return OTRO


def es_de_mod(ruta: Path) -> bool:
	return "mods" in [p.lower() for p in Path(ruta).parts]


def data_de(ruta: Path) -> Path | None:
	"""La carpeta data a la que pertenece un archivo (o None si no está dentro de ninguna)."""
	ruta = Path(ruta).resolve()
	for p in ruta.parents:
		if p.name.lower() == "data" and (p / "datos").is_dir():
			return p
	return None


def _datos(carpeta: Path, recursivo: bool = False, patron: str = "*") -> list[Path]:
	"""Archivos de datos (.json o .fsd, uno por nombre) de una carpeta y, si se pide, de sus subcarpetas."""
	if not carpeta.is_dir():
		return []
	carpetas = [carpeta]
	if recursivo:
		carpetas += sorted((d for d in carpeta.rglob("*") if d.is_dir()), key=lambda p: str(p).lower())
	salida = []
	for c in carpetas:
		salida.extend(cifrado.buscar(c, patron))
	return salida


def archivo_datos(data: Path, nombre: str) -> Path:
	"""data/datos/<nombre> en la forma que exista (o la ruta .json si no existe ninguna)."""
	return cifrado.ruta(Path(data) / "datos" / f"{nombre}{LEGIBLE}")


def listar_archivos(data: Path | None = None) -> list[EntradaArchivo]:
	"""Todos los archivos editables de data, por categorías y en el orden de ``CATEGORIAS``."""
	data = Path(data) if data else rutas.data()
	packs = data / "sonidos" / "packs"
	grupos: list[tuple[str, list[Path], Path | None]] = [
		("armas", [archivo_datos(data, "armas")], None),
		("clases", [archivo_datos(data, "clases")], None),
		("vehiculos", [archivo_datos(data, "vehiculos")], None),
		("naciones", [archivo_datos(data, "naciones")], None),
		("ia", [archivo_datos(data, "ia")], None),
		("perfiles", [archivo_datos(data, "perfiles")], None),
		("mapas", _datos(data / "mapas"), None),
		("mapas_usuario", _datos(data / "mapas_usuario"), None),
		("misiones", _datos(data / "misiones"), None),
		("misiones_usuario", _datos(data / "misiones_usuario"), None),
		("campanas", _datos(data / "campanas"), None),
		("sonidos", _datos(data / "sonidos"), None),
		("packs", [r for d in (sorted(p for p in packs.iterdir() if p.is_dir()) if packs.is_dir() else []) for r in cifrado.buscar(d, "pack")], packs),
		("voces", _datos(data / "voces", recursivo=True), data / "voces"),
		("idiomas", _datos(data / "idiomas", recursivo=True), data / "idiomas"),
		("mods", _datos(data / "mods", recursivo=True), data / "mods"),
	]
	salida = []
	for categoria, archivos, relativo_a in grupos:
		for r in archivos:
			if not r.is_file():
				continue
			etiqueta = r.relative_to(relativo_a).as_posix() if relativo_a else r.name
			salida.append(EntradaArchivo(r, categoria, tipo_por_ruta(r), es_protegido(r), etiqueta))
	return salida


def entradas_protegibles(data: Path | None = None) -> list[EntradaArchivo]:
	"""Los archivos que «Proteger todos» cifra: los de contenido. Nunca config, partidas ni registros."""
	return listar_archivos(data)


# ------------------------------------------------------------------ descripción de valores
def nombre_tipo(valor) -> str:
	if isinstance(valor, bool):
		return "sí o no"
	if isinstance(valor, int):
		return "número entero"
	if isinstance(valor, float):
		return "número decimal"
	if isinstance(valor, str):
		return "texto"
	if isinstance(valor, list):
		return "lista"
	if isinstance(valor, dict):
		return "objeto"
	if valor is None:
		return "vacío"
	return type(valor).__name__


def resumir(valor, maximo: int = 60) -> str:
	"""Valor corto para la etiqueta del árbol."""
	if isinstance(valor, bool):
		return "sí" if valor else "no"
	if valor is None:
		return "vacío"
	if isinstance(valor, list):
		return f"lista de {len(valor)} elemento{'s' if len(valor) != 1 else ''}"
	if isinstance(valor, dict):
		nombre = None
		for c in ("nombre", "clave", "tipo"):
			if isinstance(valor.get(c), str) and valor.get(c):
				nombre = valor[c]
				break
		n = len(valor)
		base = f"objeto con {n} campo{'s' if n != 1 else ''}"
		return f"{nombre}, {base}" if nombre else base
	texto = str(valor).replace("\n", " ")
	return texto if len(texto) <= maximo else texto[:maximo - 1] + "…"


def etiqueta_nodo(clave, valor) -> str:
	"""«clave: valor resumido, tipo» tal y como lo lee el árbol."""
	nombre = f"elemento {clave + 1}" if isinstance(clave, int) else str(clave)
	if isinstance(valor, (dict, list)):
		return f"{nombre}: {resumir(valor)}"
	if isinstance(valor, str) and valor == "":
		return f"{nombre}: vacío, texto"
	return f"{nombre}: {resumir(valor)}, {nombre_tipo(valor)}"


def convertir_texto(texto: str, anterior):
	"""Convierte lo escrito en un campo al tipo del valor anterior. Lanza ValueError con un mensaje claro."""
	t = texto.strip()
	if isinstance(anterior, bool):
		if t.lower() in ("sí", "si", "true", "1", "verdadero"):
			return True
		if t.lower() in ("no", "false", "0", "falso"):
			return False
		raise ValueError("Escribe sí o no.")
	if isinstance(anterior, int):
		try:
			return int(t)
		except ValueError:
			try:
				f = float(t.replace(",", "."))
			except ValueError:
				raise ValueError("Escribe un número.") from None
			return int(f) if f.is_integer() else f
	if isinstance(anterior, float):
		try:
			return float(t.replace(",", "."))
		except ValueError:
			raise ValueError("Escribe un número (los decimales con punto o coma).") from None
	if anterior is None:
		return None if t == "" else texto
	return texto


def ids_de(data: Path | None, nombre: str) -> tuple[str, ...]:
	"""Identificadores de armas, clases o vehículos de serie."""
	d = _leer_vecino(Path(data) if data else rutas.data(), nombre) or {}
	return tuple(k for k in d if not k.startswith("_"))


def ids_de_voces(data: Path | None) -> tuple[str, ...]:
	r = cifrado.ruta((Path(data) if data else rutas.data()) / "voces" / f"frases{LEGIBLE}")
	try:
		d = leer_archivo(r) if r.is_file() else {}
	except (OSError, ValueError):
		log.warning("No se pudo leer %s", r, exc_info=True)
		return ()
	return tuple((d.get("voces") or {}).keys()) if isinstance(d, dict) else ()


def enumeracion_para(tipo_doc: str, ruta: tuple, data: Path | None = None, archivo: Path | None = None) -> tuple[str, ...] | None:
	"""Valores permitidos para el campo de esa ruta, si es una enumeración conocida.

	``data`` sirve para las listas que salen de otros archivos (armas de una clase, clase recomendada, voces, ejércitos);
	``archivo`` es la ruta del documento, para sumar lo que trae su mod.
	"""
	if not ruta:
		return None
	try:
		nueva = esquemas.enumeracion(tipo_doc, tuple(ruta), Path(data) if data else rutas.data(), archivo)
	except Exception:
		log.warning("No se pudieron calcular los valores posibles de %s", ruta, exc_info=True)
		nueva = None
	if nueva is not None:
		return nueva
	if tipo_doc == CAMPANA:
		if len(ruta) > 2 and ruta[0] == "misiones" and isinstance(ruta[1], int):
			return enumeracion_para(MISION, ruta[2:], data)
		if ruta[-1] == "equipo":
			return EQUIPOS
		if ruta[-1] == "voz" and "personajes" in ruta:
			return ids_de_voces(data) or None
		return None
	if tipo_doc == CLASES and len(ruta) == 3 and ruta[1] in ("armas", "principales") and isinstance(ruta[2], int):
		return ids_de(data, ARMAS) or None
	if tipo_doc == VEHICULOS and len(ruta) == 5 and ruta[1] == "asientos" and ruta[3] == "armas":
		return ids_de(data, ARMAS) or None
	if not isinstance(ruta[-1], str):
		return None
	clave = ruta[-1]
	if tipo_doc == MISION and len(ruta) == 1:
		if clave == "hora":
			return HORAS
		if clave == "clima":
			return CLIMAS
		if clave == "alarma":
			return ALARMAS
		if clave == "clase_recomendada":
			return ids_de(data, CLASES) or None
		if clave == "dificultad":
			return tuple(sorted(esquemas.niveles_ia(Path(data) if data else rutas.data(), archivo)))
	try:
		if clave == "bioma" and tipo_doc in (MAPA, MISION):
			return biomas()
		if clave == "tipo" and tipo_doc == MISION and "objetivos" in ruta:
			return tipos_objetivo()
		if clave == "plantilla" and tipo_doc == MISION:
			return tuple(plantillas_mision())
		if clave == "clase_objetivo" and tipo_doc == MISION:
			return tuple(clases_objetivo())
	except Exception:
		log.warning("No se pudo cargar una enumeración del juego para %s", clave, exc_info=True)
		return None
	if clave == "modo" and tipo_doc == ARMAS:
		return MODOS_ARMA
	if clave == "categoria" and tipo_doc == VEHICULOS:
		return CATEGORIAS_VEHICULO
	if clave == "locomocion" and tipo_doc == VEHICULOS:
		return LOCOMOCIONES
	if clave == "categoria" and tipo_doc == SONIDOS:
		return CATEGORIAS_SONIDO
	if clave == "grupo" and tipo_doc == VOCES and "frases" in ruta:
		return GRUPOS_FRASE
	if clave == "dueño":
		return DUEÑOS
	if clave == "equipo" and tipo_doc in (MAPA, MISION):
		return DUEÑOS
	if clave in ("equipo", "equipo_jugador"):
		return EQUIPOS
	if clave == "dificultad":
		return DIFICULTADES
	return None


# ------------------------------------------------------------------ validación
def _leer_vecino(data: Path | None, nombre: str) -> dict | None:
	if data is None:
		return None
	r = archivo_datos(data, nombre)
	try:
		d = leer_archivo(r) if r.is_file() else None
		return d if isinstance(d, dict) else None
	except (OSError, ValueError):
		log.warning("No se pudo leer %s para comprobar referencias", r, exc_info=True)
		return None


def _num(v) -> bool:
	return isinstance(v, (int, float)) and not isinstance(v, bool)


def _validar_datos(tipo: str, datos, ruta: Path | None) -> list[str]:
	errores = []
	if not isinstance(datos, dict):
		return ["El archivo debe ser un objeto con un elemento por identificador."]
	# Un mod solo trae lo que cambia («fusil»: {"daño": 60}): no se exigen todos los campos.
	parcial = ruta is not None and es_de_mod(ruta)
	data = data_de(ruta) if ruta is not None else None
	armas_conocidas: set[str] | None = None
	if tipo in (CLASES, VEHICULOS):
		armas_conocidas = esquemas.ids_conocidos(data, "armas", ruta)
	sonidos = esquemas.claves_sonido(data, ruta) if tipo in (ARMAS, VEHICULOS) else None
	propios = {k for k in datos if not str(k).startswith("_")}
	ref_armas = ref_vehiculos = ref_naciones = None
	if tipo in (ARMAS, VEHICULOS) and data is not None:
		ref_armas = (esquemas.ids_conocidos(data, "armas", ruta) or set()) | (propios if tipo == ARMAS else set())
		ref_vehiculos = (esquemas.ids_conocidos(data, "vehiculos", ruta) or set()) | (propios if tipo == VEHICULOS else set())
		ref_naciones = esquemas.ids_conocidos(data, "naciones", ruta, todos_los_mods=True)
	for ident, v in datos.items():
		if ident.startswith("_"):
			continue
		if not isinstance(v, dict):
			errores.append(f"«{ident}» debe ser un objeto con sus campos.")
			continue
		if not str(v.get("nombre", "")).strip() and not (parcial and "nombre" not in v):
			errores.append(f"«{ident}» no tiene nombre.")
		if tipo == ARMAS and v.get("modo") not in MODOS_ARMA and not (parcial and "modo" not in v):
			errores.append(f"El arma «{ident}» tiene un modo desconocido: {v.get('modo')}.")
		if tipo == VEHICULOS and v.get("categoria") not in CATEGORIAS_VEHICULO and not (parcial and "categoria" not in v):
			errores.append(f"El vehículo «{ident}» tiene una categoría desconocida: {v.get('categoria')}.")
		if tipo == VEHICULOS and "asientos" in v:
			if not isinstance(v["asientos"], list) or any(not isinstance(a, dict) for a in v["asientos"]):
				errores.append(f"El vehículo «{ident}»: «asientos» debe ser una lista de objetos (el primero conduce).")
		for c in ("daño", "alcance", "cadencia", "cargador", "reserva", "recarga", "vida", "velocidad", "velocidad_max", "granadas"):
			if c in v and (not _num(v[c]) or v[c] < 0):
				errores.append(f"«{ident}»: «{c}» debe ser un número igual o mayor que cero.")
		if armas_conocidas is not None:
			if tipo == CLASES:
				usadas = v.get("armas", [])
				if not isinstance(usadas, list):
					errores.append(f"«{ident}»: «armas» debe ser una lista.")
					usadas = []
				if len(usadas) > 6:
					errores.append(f"La clase «{ident}» tiene {len(usadas)} armas; caben 6 ranuras (teclas 1 a 6).")
			else:
				usadas = [a for asiento in v.get("asientos", []) if isinstance(asiento, dict) for a in asiento.get("armas", [])]
			for a in usadas:
				if a not in armas_conocidas:
					errores.append(f"«{ident}» usa el arma «{a}», que no está en armas.")
			if tipo == CLASES and "principales" in v:
				if not isinstance(v["principales"], list):
					errores.append(f"«{ident}»: «principales» debe ser una lista de armas.")
				else:
					for a in v["principales"]:
						if a not in armas_conocidas:
							errores.append(f"La clase «{ident}» permite como principal el arma «{a}», que no está en armas.")
		if sonidos is not None:
			for c in esquemas.CAMPOS_SONIDO:
				if isinstance(v.get(c), str) and v[c] and v[c] not in sonidos:
					errores.append(f"«{ident}»: el sonido «{v[c]}» de «{c}» no está en el catálogo de sonidos.")
		if tipo in (ARMAS, VEHICULOS):
			errores += esquemas.validar_elemento(tipo, ident, v, ref_armas, ref_vehiculos, ref_naciones)
	return errores


def _validar_ficha_mapa(ficha: dict, ruta: Path | None) -> list[str]:
	from juego.mundo import generador
	errores = list(generador.validar_ficha(ficha))
	for c in ("relieve", "vegetacion"):
		if c in ficha and (not _num(ficha[c]) or not 0 <= ficha[c] <= 1):
			errores.append(f"«{c}» debe estar entre 0 y 1.")
	if "num_pueblos" in ficha and (not isinstance(ficha["num_pueblos"], int) or not 0 <= ficha["num_pueblos"] <= 6):
		errores.append("Debe haber entre 0 y 6 pueblos.")
	if "semilla" in ficha and not isinstance(ficha["semilla"], int):
		errores.append("La semilla debe ser un número entero.")
	for c in ("aviacion", "armada", "blindados"):
		if c in ficha and not isinstance(ficha[c], bool):
			errores.append(f"«{c}» debe ser sí o no.")
	t = ficha.get("tamano", 1000) if _num(ficha.get("tamano", 1000)) else 1000
	eqs = ficha.get("equipos", {})
	if not isinstance(eqs, dict) or any(not str((eqs.get(e) or {}).get("nombre", "")).strip() for e in EQUIPOS):
		errores.append("Los equipos A y B necesitan un nombre.")
	banderas = ficha.get("banderas")
	if banderas is not None:
		if not isinstance(banderas, list) or not 1 <= len(banderas) <= 10:
			errores.append("La lista de banderas debe tener entre 1 y 10.")
		else:
			for i, b in enumerate(banderas, 1):
				if not isinstance(b, dict) or not isinstance(b.get("pos"), list) or len(b["pos"]) < 2 or not all(_num(c) for c in b["pos"][:2]):
					errores.append(f"La bandera {i} necesita una posición [x, y].")
					continue
				if not all(0 <= c <= t for c in b["pos"][:2]):
					errores.append(f"La bandera {i} está fuera del mapa (de 0 a {t:.0f} metros).")
				if b.get("dueño", "neutral") not in DUEÑOS:
					errores.append(f"La bandera {i} tiene un dueño desconocido: {b.get('dueño')}.")
	vehiculos = ficha.get("vehiculos")
	if vehiculos is not None:
		data = data_de(ruta) if ruta is not None else rutas.data()
		tipos = esquemas.ids_conocidos(data, "vehiculos", ruta)
		if not isinstance(vehiculos, list):
			errores.append("«vehiculos» debe ser una lista.")
		else:
			for i, v in enumerate(vehiculos, 1):
				if not isinstance(v, dict):
					errores.append(f"El vehículo {i} debe ser un objeto.")
					continue
				if tipos is not None and v.get("tipo") not in tipos:
					errores.append(f"El vehículo {i} es de un tipo que no existe: {v.get('tipo')}.")
				if v.get("equipo", "neutral") not in esquemas.EQUIPO_VEHICULO_MAPA:
					errores.append(f"El vehículo {i} tiene un equipo desconocido: {v.get('equipo')}.")
				p = v.get("pos")
				if not isinstance(p, list) or len(p) < 3 or not all(_num(c) for c in p[:3]):
					errores.append(f"El vehículo {i} necesita una posición [x, y, z].")
				elif not all(0 <= c <= t for c in p[:2]):
					errores.append(f"El vehículo {i} está fuera del mapa.")
	errores += esquemas.validar_mapa(ficha, ruta, data_de(ruta) if ruta is not None else rutas.data())
	return errores


def numero_banderas(ficha_mapa: dict) -> int:
	"""Cuántas banderas tendrá de verdad el mapa (generándolo; si falla, lo que dice la ficha)."""
	try:
		from juego.mundo import catalogo
		return len(catalogo.construir({k: v for k, v in ficha_mapa.items() if not str(k).startswith("_")}).banderas)
	except Exception:
		log.warning("No se pudo generar el mapa para contar sus banderas", exc_info=True)
		b = ficha_mapa.get("banderas")
		return len(b) if isinstance(b, list) and b else int(ficha_mapa.get("num_banderas", 5))


def _validar_mision(ficha: dict, ruta: Path | None) -> list[str]:
	from juego.simulacion import generador_misiones
	errores = list(generador_misiones.validar(ficha))
	mapa = ficha.get("ficha_mapa")
	if isinstance(mapa, dict):
		errores += [f"Mapa de la misión: {e}" for e in _validar_ficha_mapa(mapa, ruta)]
	if ficha.get("equipo_jugador", "A") not in EQUIPOS:
		errores.append("El equipo del jugador debe ser A o B.")
	if ficha.get("dificultad", "normal") not in DIFICULTADES and ficha.get("dificultad") not in esquemas.niveles_ia(
			data_de(ruta) if ruta is not None else rutas.data(), ruta):
		errores.append(f"Dificultad desconocida: {ficha.get('dificultad')}.")
	for c in ("tickets", "bots"):
		v = ficha.get(c)
		if v is not None and (not isinstance(v, dict) or any(not _num(v.get(e, 0)) or v.get(e, 0) < 0 for e in EQUIPOS)):
			errores.append(f"«{c}» debe tener un número para A y otro para B.")
	objetivos = ficha.get("objetivos", [])
	if isinstance(mapa, dict) and isinstance(objetivos, list) and any(isinstance(o, dict) and "bandera" in o for o in objetivos):
		nb = numero_banderas(mapa)
		for i, o in enumerate(objetivos, 1):
			if not isinstance(o, dict):
				errores.append(f"El objetivo {i} debe ser un objeto.")
				continue
			if "bandera" in o and (not isinstance(o["bandera"], int) or not 0 <= o["bandera"] < nb):
				errores.append(f"El objetivo {i} usa la bandera {o['bandera']}, pero el mapa tiene {nb} (de 0 a {nb - 1}).")
	t = mapa.get("tamano", 1000) if isinstance(mapa, dict) and _num(mapa.get("tamano", 1000)) else 1000
	zonas = None
	for i, o in enumerate(objetivos if isinstance(objetivos, list) else [], 1):
		if not isinstance(o, dict):
			continue
		tipo = o.get("tipo")
		for c in ("segundos", "cantidad", "vida", "radio", "oleada", "cada", "abandono", "limite"):
			minimo_cero = (c == "segundos" and tipo == "contener") or c == "limite"
			if c in o and (not _num(o[c]) or (o[c] < 0 if minimo_cero else o[c] <= 0)):
				errores.append(f"El objetivo {i}: «{c}» debe ser un número {'igual o ' if minimo_cero else ''}mayor que cero.")
		if "pos" in o:
			p = o["pos"]
			if not isinstance(p, list) or len(p) < 2 or not all(_num(c) for c in p[:2]):
				errores.append(f"El objetivo {i}: «pos» debe ser una posición [x, y].")
			elif not all(0 <= c <= t for c in p[:2]):
				errores.append(f"El objetivo {i} está fuera del mapa (de 0 a {t:.0f} metros).")
		if tipo in CON_LUGAR and not any(k in o for k in ("bandera", "pos")) and not (tipo in CON_ZONA and o.get("zona")):
			lugares = "una bandera, una zona o una posición" if tipo in CON_ZONA else "una bandera o una posición"
			errores.append(f"El objetivo {i} ({tipo}) necesita {lugares}.")
		n = o.get("nombre_objetivo")
		if n is not None and not isinstance(n, str) and not (isinstance(n, dict) and all(isinstance(x, str) for x in n.values())):
			errores.append(f"El objetivo {i}: «nombre_objetivo» debe ser un texto o un texto por idioma.")
		for c in ("zona", "extraccion"):
			if o.get(c) and isinstance(mapa, dict):
				if zonas is None:
					try:
						zonas = set(info_mapa(mapa)[1])
					except Exception:
						log.warning("No se pudo generar el mapa para comprobar las zonas", exc_info=True)
						zonas = set()
				if zonas and o[c] not in zonas:
					errores.append(f"El objetivo {i}: la zona «{o[c]}» no existe en el mapa.")
	climas = CLIMAS + climas_de_mods(data_de(ruta) if ruta is not None else rutas.data())
	for c, valores in (("hora", HORAS), ("clima", climas), ("alarma", ALARMAS)):
		if c in ficha and ficha[c] not in valores:
			errores.append(f"«{c}» debe ser uno de estos: {', '.join(valores)}.")
	for c in ("sigilo", "guardias"):
		if c in ficha and not isinstance(ficha[c], bool):
			errores.append(f"«{c}» debe ser sí o no.")
	for c in ("refuerzos", "tiempo_limite"):
		if c in ficha and (not _num(ficha[c]) or ficha[c] < 0):
			errores.append(f"«{c}» debe ser un número igual o mayor que cero.")
	if ficha.get("clase_recomendada"):
		data = data_de(ruta) if ruta is not None else rutas.data()
		clases = ids_de(data, CLASES) if data is not None else ()
		if clases and ficha["clase_recomendada"] not in clases:
			errores.append(f"La clase recomendada «{ficha['clase_recomendada']}» no existe.")
	return errores


def _es_texto_idiomas(v, obligatorio: bool = True) -> bool:
	if isinstance(v, str):
		return bool(v.strip()) or not obligatorio
	return isinstance(v, dict) and all(isinstance(x, str) for x in v.values()) and (not obligatorio or bool(str(v.get("es", "")).strip()))


def _validar_campana(c, ruta: Path | None) -> list[str]:
	from juego.simulacion import campanas
	if not isinstance(c, dict):
		return ["Una campaña debe ser un objeto."]
	errores = list(campanas.validar(c))
	if c.get("id") and not re.fullmatch(r"[a-z0-9_]+", str(c["id"])):
		errores.append("El identificador de la campaña solo puede llevar minúsculas sin tilde, números y guion bajo.")
	if "orden" in c and not _num(c["orden"]):
		errores.append("«orden» debe ser un número.")
	if c.get("equipo", "A") not in EQUIPOS:
		errores.append("El equipo de la campaña debe ser A o B.")
	if not _es_texto_idiomas(c.get("nombre")):
		errores.append("La campaña necesita un nombre, al menos en español («es»).")
	for k in ("descripcion", "prologo", "epilogo"):
		if k in c and not _es_texto_idiomas(c[k], obligatorio=False):
			errores.append(f"«{k}» debe ser un texto o un texto por idioma.")
	vistos = set()
	for i, p in enumerate(c.get("personajes", []) or [], 1):
		if not isinstance(p, dict) or not p.get("id"):
			errores.append(f"El personaje {i} necesita un identificador.")
			continue
		if p["id"] in vistos:
			errores.append(f"El personaje «{p['id']}» está repetido.")
		vistos.add(p["id"])
		if not _es_texto_idiomas(p.get("nombre")):
			errores.append(f"El personaje «{p['id']}» necesita un nombre.")
	misiones = c.get("misiones")
	if not isinstance(misiones, list) or not misiones:
		errores.append("La campaña necesita al menos una misión; sin misiones el juego no la muestra.")
		return errores
	for i, m in enumerate(misiones, 1):
		if not isinstance(m, dict):
			errores.append(f"Misión {i}: debe ser un objeto.")
			continue
		for k in ("capitulo", "narracion_inicio", "narracion_fin"):
			if k in m and not _es_texto_idiomas(m[k], obligatorio=False):
				errores.append(f"Misión {i}: «{k}» debe ser un texto o un texto por idioma.")
		propios = [e for e in _validar_mision(m, ruta) if e not in generador_errores(m)]
		errores += [f"Misión {i}: {e}" for e in propios]
	return errores


def generador_errores(m: dict) -> list[str]:
	"""Los errores que ya da el juego (para no repetirlos en las campañas, que los incluyen con campanas.validar)."""
	from juego.simulacion import generador_misiones
	try:
		return list(generador_misiones.validar(m))
	except Exception:
		log.debug("generador_misiones.validar falló", exc_info=True)
		return []


def _validar_sonidos(datos) -> list[str]:
	if not isinstance(datos, dict) or not isinstance(datos.get("sonidos"), list):
		return ["El catálogo de sonidos necesita una lista «sonidos»."]
	errores, vistas = [], set()
	for i, s in enumerate(datos["sonidos"], 1):
		if not isinstance(s, dict) or not s.get("clave"):
			errores.append(f"El sonido {i} no tiene clave.")
			continue
		if s["clave"] in vistas:
			errores.append(f"La clave «{s['clave']}» está repetida.")
		vistas.add(s["clave"])
		if s.get("categoria") not in CATEGORIAS_SONIDO:
			errores.append(f"«{s['clave']}» tiene una categoría desconocida: {s.get('categoria')}.")
		if "bucle" in s and not isinstance(s["bucle"], bool):
			errores.append(f"«{s['clave']}»: «bucle» debe ser sí o no.")
	return errores


def _validar_voces(datos) -> list[str]:
	if not isinstance(datos, dict) or not isinstance(datos.get("frases"), dict):
		return ["El archivo de voces necesita un objeto «frases»."]
	errores = []
	for k, f in datos["frases"].items():
		if k.startswith("_"):
			continue
		if not isinstance(f, dict) or not str(f.get("es", "")).strip():
			errores.append(f"La frase «{k}» no tiene texto en español.")
	for k, v in (datos.get("voces") or {}).items():
		if isinstance(v, dict) and v.get("equipo") not in ("aliados", "eje", "ambos", None):
			errores.append(f"La voz «{k}» tiene un equipo desconocido: {v.get('equipo')}.")
	return errores


def _validar_idioma(datos, ruta: Path | None) -> list[str]:
	if ruta is not None and ruta.stem == "idioma":
		if not isinstance(datos, dict) or not str(datos.get("nombre", "")).strip():
			return ["El idioma necesita un nombre."]
		return []
	textos = datos.get("textos", datos) if isinstance(datos, dict) else None
	if not isinstance(textos, dict):
		return ["Un catálogo de traducción debe ser un objeto «texto de origen: traducción»."]
	errores = []
	for k, v in textos.items():
		if k.startswith("_"):
			continue
		if not isinstance(v, str):
			errores.append(f"La traducción de «{k}» no es un texto.")
		elif v and sorted(HUECO.findall(k)) != sorted(HUECO.findall(v)):
			errores.append(f"La traducción de «{k}» no conserva los huecos {', '.join(HUECO.findall(k)) or 'del original'}.")
	return errores


def validar(tipo: str, datos, ruta: Path | None = None) -> list[str]:
	"""Errores legibles del contenido según su tipo (lista vacía si está bien)."""
	try:
		if tipo == MAPA:
			if not isinstance(datos, dict):
				return ["Un mapa debe ser un objeto."]
			return _validar_ficha_mapa(datos, ruta)
		if tipo == MISION:
			if not isinstance(datos, dict):
				return ["Una misión debe ser un objeto."]
			return _validar_mision(datos, ruta)
		if tipo == CAMPANA:
			return _validar_campana(datos, ruta)
		if tipo in (ARMAS, CLASES, VEHICULOS):
			return _validar_datos(tipo, datos, ruta)
		if tipo == IDIOMA:
			return _validar_idioma(datos, ruta)
		if tipo == SONIDOS:
			return _validar_sonidos(datos)
		if tipo == VOCES and ruta is not None and ruta.stem == "frases":
			return _validar_voces(datos)
		if tipo == PACK:
			if not isinstance(datos, dict) or not str(datos.get("nombre", "")).strip():
				return ["El pack necesita un nombre."]
		if tipo == NACIONES:
			return esquemas.validar_naciones(datos, ruta, data_de(ruta) if ruta is not None else None)
		if tipo == IA:
			return esquemas.validar_ia(datos, ruta, data_de(ruta) if ruta is not None else None)
		if tipo == PERFILES:
			return esquemas.validar_perfiles(datos)
		if tipo == FICHA_MOD:
			return esquemas.validar_ficha_mod(datos, ruta)
		if tipo == PARTITURA:
			return esquemas.validar_partitura(datos)
	except Exception as e:
		log.error("Fallo al validar un archivo de tipo %s", tipo, exc_info=True)
		return [f"No se pudo validar: {e}"]
	return []


# ------------------------------------------------------------------ documento abierto
class ErrorEdicion(ValueError):
	"""Operación no válida sobre la estructura (el mensaje se muestra tal cual)."""


MAX_DESHACER = 50


@dataclass
class Documento:
	ruta: Path
	datos: object
	protegido: bool
	tipo: str = OTRO
	modificado: bool = False
	_deshacer: list = field(default_factory=list)
	_rehacer: list = field(default_factory=list)
	_anidado: int = 0

	@classmethod
	def abrir(cls, ruta) -> Documento:
		ruta = Path(ruta)
		datos = leer_archivo(ruta)
		return cls(ruta=ruta, datos=datos, protegido=es_protegido(ruta), tipo=tipo_por_ruta(ruta))

	@classmethod
	def nuevo(cls, ruta, datos, protegido: bool = False, tipo: str | None = None) -> Documento:
		ruta = Path(ruta)
		return cls(ruta=ruta, datos=datos, protegido=protegido, tipo=tipo or tipo_por_ruta(ruta), modificado=True)

	@property
	def es_mod(self) -> bool:
		return es_de_mod(self.ruta)

	# --- deshacer
	def instantanea(self) -> None:
		"""Guarda el estado antes de un cambio (solo en la orden exterior, no en las que llama por dentro)."""
		if self._anidado:
			return
		self._deshacer.append(copy.deepcopy(self.datos))
		del self._deshacer[:-MAX_DESHACER]
		self._rehacer.clear()

	def puede_deshacer(self) -> bool:
		return bool(self._deshacer)

	def puede_rehacer(self) -> bool:
		return bool(self._rehacer)

	def deshacer(self) -> None:
		if not self._deshacer:
			raise ErrorEdicion("No hay nada que deshacer.")
		self._rehacer.append(self.datos)
		self.datos = self._deshacer.pop()
		self.modificado = True

	def rehacer(self) -> None:
		if not self._rehacer:
			raise ErrorEdicion("No hay nada que rehacer.")
		self._deshacer.append(self.datos)
		self.datos = self._rehacer.pop()
		self.modificado = True

	class _Orden:
		def __init__(self, doc):
			self.doc = doc

		def __enter__(self):
			self.doc.instantanea()
			self.doc._anidado += 1
			self._previo = self.doc._deshacer[-1] if self.doc._deshacer and self.doc._anidado == 1 else None

		def __exit__(self, tipo, valor, traza):
			self.doc._anidado -= 1
			if tipo is not None and self.doc._anidado == 0 and self._previo is not None and self.doc._deshacer and self.doc._deshacer[-1] is self._previo:
				# La orden falló: no se cambió nada, así que no se deja un paso de deshacer vacío.
				self.doc._deshacer.pop()
			return False

	def orden(self):
		"""``with doc.orden():`` agrupa varios cambios en un único paso de deshacer."""
		return Documento._Orden(self)

	# --- acceso
	def obtener(self, ruta: tuple):
		v = self.datos
		for paso in ruta:
			v = v[paso]
		return v

	def existe(self, ruta: tuple) -> bool:
		try:
			self.obtener(ruta)
			return True
		except (KeyError, IndexError, TypeError):
			return False

	def _padre(self, ruta: tuple):
		if not ruta:
			raise ErrorEdicion("La raíz del archivo no se puede cambiar así.")
		return self.obtener(ruta[:-1]), ruta[-1]

	def _cambio(self) -> None:
		self.modificado = True

	# --- edición
	def fijar(self, ruta: tuple, valor) -> None:
		with self.orden():
			if not ruta:
				self.datos = valor
			else:
				padre, clave = self._padre(ruta)
				padre[clave] = valor
			self._cambio()

	def asegurar_contenedor(self, ruta: tuple, vacio) -> None:
		"""Crea los objetos y la lista o el objeto final de una ruta si faltan (p. ej. «banderas» en un mapa)."""
		with self.orden():
			v = self.datos
			for i, paso in enumerate(ruta):
				if isinstance(v, dict) and paso not in v:
					v[paso] = copy.deepcopy(vacio) if i == len(ruta) - 1 else {}
					self._cambio()
				v = v[paso]

	def anadir(self, ruta_contenedor: tuple, valor, clave: str | None = None, despues_de=None) -> tuple:
		"""Añade un valor a una lista (tras ``despues_de`` o al final) o a un objeto (con ``clave``). Devuelve su ruta."""
		with self.orden():
			cont = self.obtener(ruta_contenedor)
			if isinstance(cont, list):
				pos = len(cont) if despues_de is None else int(despues_de) + 1
				cont.insert(pos, valor)
				self._cambio()
				return ruta_contenedor + (pos,)
			if isinstance(cont, dict):
				clave = (clave or "").strip()
				if not clave:
					raise ErrorEdicion("Falta el nombre de la clave.")
				if clave in cont:
					raise ErrorEdicion(f"Ya existe la clave «{clave}».")
				if despues_de is None or despues_de not in cont:
					cont[clave] = valor
				else:
					elementos = list(cont.items())
					i = [k for k, _ in elementos].index(despues_de) + 1
					elementos.insert(i, (clave, valor))
					cont.clear()
					cont.update(elementos)
				self._cambio()
				return ruta_contenedor + (clave,)
			raise ErrorEdicion("Solo se pueden añadir elementos a una lista o a un objeto.")

	def valor_para_anadir(self, ruta_contenedor: tuple):
		"""Valor sugerido para un elemento nuevo: copia de un hermano (sin documentación) o texto vacío."""
		cont = self.obtener(ruta_contenedor)
		hermanos = cont if isinstance(cont, list) else [v for k, v in cont.items() if not str(k).startswith("_")] if isinstance(cont, dict) else []
		if hermanos:
			return copy.deepcopy(hermanos[-1])
		return ""

	def clave_libre(self, ruta_contenedor: tuple, base: str) -> str:
		cont = self.obtener(ruta_contenedor)
		if not isinstance(cont, dict) or base not in cont:
			return base
		n = 2
		while f"{base}_{n}" in cont:
			n += 1
		return f"{base}_{n}"

	def duplicar(self, ruta: tuple) -> tuple:
		with self.orden():
			padre, clave = self._padre(ruta)
			copia = copy.deepcopy(padre[clave])
			if isinstance(padre, list):
				if isinstance(copia, dict) and isinstance(copia.get("clave"), str):
					claves = {x.get("clave") for x in padre if isinstance(x, dict)}
					base, n = f"{copia['clave']}_copia", 2
					nueva = base
					while nueva in claves:
						nueva, n = f"{base}_{n}", n + 1
					copia["clave"] = nueva
				return self.anadir(ruta[:-1], copia, despues_de=clave)
			nueva = self.clave_libre(ruta[:-1], f"{clave}_copia")
			if isinstance(copia, dict) and isinstance(copia.get("id"), str):
				copia["id"] = nueva
			return self.anadir(ruta[:-1], copia, clave=nueva, despues_de=clave)

	def borrar(self, ruta: tuple) -> tuple | None:
		"""Borra y devuelve la ruta del vecino que debe recibir el foco (o la del padre)."""
		with self.orden():
			padre, clave = self._padre(ruta)
			if isinstance(padre, list):
				del padre[clave]
				self._cambio()
				if padre:
					return ruta[:-1] + (min(clave, len(padre) - 1),)
				return ruta[:-1]
			claves = list(padre)
			i = claves.index(clave)
			del padre[clave]
			self._cambio()
			if len(claves) > 1:
				return ruta[:-1] + (claves[i + 1] if i + 1 < len(claves) else claves[i - 1],)
			return ruta[:-1]

	def mover(self, ruta: tuple, delta: int) -> tuple:
		"""Sube (-1) o baja (+1) un elemento de una lista o de un objeto. Devuelve su nueva ruta."""
		padre, clave = self._padre(ruta)
		if isinstance(padre, list):
			nuevo = clave + delta
			if not 0 <= nuevo < len(padre):
				raise ErrorEdicion("Ya está al principio." if delta < 0 else "Ya está al final.")
			with self.orden():
				padre[clave], padre[nuevo] = padre[nuevo], padre[clave]
				self._cambio()
			return ruta[:-1] + (nuevo,)
		elementos = list(padre.items())
		i = [k for k, _ in elementos].index(clave)
		j = i + delta
		if not 0 <= j < len(elementos):
			raise ErrorEdicion("Ya está al principio." if delta < 0 else "Ya está al final.")
		with self.orden():
			elementos[i], elementos[j] = elementos[j], elementos[i]
			padre.clear()
			padre.update(elementos)
			self._cambio()
		return ruta

	def renombrar(self, ruta: tuple, nueva: str) -> tuple:
		padre, clave = self._padre(ruta)
		if not isinstance(padre, dict):
			raise ErrorEdicion("Los elementos de una lista no tienen nombre: se ordenan con Subir y Bajar.")
		nueva = (nueva or "").strip()
		if not nueva:
			raise ErrorEdicion("La clave no puede quedar vacía.")
		if nueva == clave:
			return ruta
		if nueva in padre:
			raise ErrorEdicion(f"Ya existe la clave «{nueva}».")
		with self.orden():
			elementos = [(nueva if k == clave else k, v) for k, v in padre.items()]
			padre.clear()
			padre.update(elementos)
			if isinstance(padre[nueva], dict) and padre[nueva].get("id") == clave:
				padre[nueva]["id"] = nueva
			self._cambio()
		return ruta[:-1] + (nueva,)

	def referencias(self, clave: str) -> list[str]:
		"""Dónde se usa un identificador en el resto de datos (para avisar antes de renombrar o borrar un arma o un sonido)."""
		data = data_de(self.ruta)
		if data is None or self.tipo not in (ARMAS, VEHICULOS):
			return []
		usos = []
		if self.tipo == ARMAS:
			for nombre in ("clases", "vehiculos"):
				d = _leer_vecino(data, nombre) or {}
				for k, v in d.items():
					if not isinstance(v, dict):
						continue
					armas = v.get("armas", []) if nombre == "clases" else [a for s in v.get("asientos", []) if isinstance(s, dict) for a in s.get("armas", [])]
					if clave in armas:
						usos.append(f"{nombre}: {k}")
		return usos

	# --- búsqueda
	def buscar(self, texto: str) -> list[tuple]:
		"""Rutas cuyo nombre de clave o valor contiene el texto (sin distinguir mayúsculas)."""
		t = texto.strip().lower()
		salida: list[tuple] = []
		if not t:
			return salida

		def recorrer(v, ruta):
			if isinstance(v, dict):
				for k, h in v.items():
					r = ruta + (k,)
					if t in str(k).lower() or (not isinstance(h, (dict, list)) and t in resumir(h, 10_000).lower()):
						salida.append(r)
					recorrer(h, r)
			elif isinstance(v, list):
				for i, h in enumerate(v):
					r = ruta + (i,)
					if not isinstance(h, (dict, list)) and t in resumir(h, 10_000).lower():
						salida.append(r)
					recorrer(h, r)
		recorrer(self.datos, ())
		return salida

	def sin_traducir(self) -> list[tuple]:
		"""Rutas de los textos vacíos de un catálogo de traducción."""
		textos = self.datos.get("textos") if isinstance(self.datos, dict) and isinstance(self.datos.get("textos"), dict) else self.datos
		prefijo = ("textos",) if textos is not self.datos else ()
		if not isinstance(textos, dict):
			return []
		return [prefijo + (k,) for k, v in textos.items() if not k.startswith("_") and v == ""]

	# --- validación y guardado
	def validar(self) -> list[str]:
		return validar(self.tipo, self.datos, self.ruta)

	def guardar(self, protegido: bool | None = None, ruta=None) -> Path:
		"""Escribe de forma atómica con copia .bak del archivo anterior. ``protegido=None`` conserva la forma actual.

		Protegido se escribe como «nombre.fsd» y legible como «nombre.json»; la otra forma, si existía, desaparece
		(su contenido queda en la copia .bak).
		"""
		destino = Path(ruta) if ruta else self.ruta
		cifrar = self.protegido if protegido is None else bool(protegido)
		destino.parent.mkdir(parents=True, exist_ok=True)
		anterior = destino if destino.exists() else cifrado.ruta(destino)
		if anterior.exists():
			shutil.copy2(anterior, anterior.with_name(anterior.name + ".bak"))
		escrito = Path(cifrado.escribir_json(destino, self.datos, cifrado=cifrar))
		log.info("Guardado %s (%s)", escrito, "protegido" if cifrar else "legible")
		self.ruta = escrito
		self.protegido = cifrar
		if self.tipo == OTRO:
			self.tipo = tipo_por_ruta(escrito)
		self.modificado = False
		return escrito

	def exportar(self, destino, protegido: bool = False) -> Path:
		destino = escribir_copia(destino, self.datos, protegido)
		log.info("Exportado %s a %s", self.ruta, destino)
		return destino

	def exportar_legible(self, destino) -> Path:
		return self.exportar(destino, protegido=False)

	def importar(self, origen) -> None:
		"""Sustituye el contenido por el de otro archivo (legible o protegido). Se puede deshacer."""
		nuevo = leer_archivo(origen)
		with self.orden():
			self.datos = nuevo
			self._cambio()


# ------------------------------------------------------------------ herramientas de archivos
def proteger(ruta) -> Path | None:
	"""Protege un archivo: deja «nombre.fsd» y quita la forma legible. None si ya lo estaba."""
	ruta = Path(ruta)
	if not cifrado.cifrar_archivo(ruta):
		return None
	return ruta.with_suffix(EXT)


def desproteger(ruta) -> Path | None:
	"""Deja legible («nombre.json») un archivo protegido. None si ya era legible."""
	ruta = Path(ruta)
	if not cifrado.descifrar_archivo(ruta):
		return None
	return ruta.with_suffix(LEGIBLE)


def proteger_todos(data: Path | None = None) -> tuple[int, list[str]]:
	"""Protege los archivos de contenido aún legibles. Devuelve (cuántos, errores)."""
	n, errores = 0, []
	for e in entradas_protegibles(data):
		if e.protegido and e.ruta.suffix.lower() == EXT:
			continue
		try:
			if proteger(e.ruta):
				n += 1
		except (OSError, ValueError) as ex:
			log.error("No se pudo proteger %s", e.ruta, exc_info=True)
			errores.append(f"{e.ruta.name}: {ex}")
	return n, errores


def validar_todo(data: Path | None = None) -> list[str]:
	"""Informe: una línea por archivo que no se puede leer o no es válido."""
	lineas = []
	for e in listar_archivos(data):
		try:
			datos = leer_archivo(e.ruta)
		except (OSError, ValueError) as ex:
			log.warning("No se puede leer %s", e.ruta, exc_info=True)
			lineas.append(f"{NOMBRES_CATEGORIA[e.categoria]}, {e.etiqueta}: no se puede leer. {ex}")
			continue
		for err in validar(e.tipo, datos, e.ruta):
			lineas.append(f"{NOMBRES_CATEGORIA[e.categoria]}, {e.etiqueta}: {err}")
	return lineas


def nombre_archivo(nombre: str, base: str = "archivo") -> str:
	limpio = re.sub(r"[^a-z0-9_]+", "_", nombre.lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))).strip("_")
	return (limpio or base)[:40]


def ruta_libre(carpeta: Path, base: str) -> Path:
	"""«carpeta/base.json» o, si ya existe en cualquiera de sus formas, «base_2.json», «base_3.json»..."""
	carpeta.mkdir(parents=True, exist_ok=True)
	r, n = carpeta / f"{base}{LEGIBLE}", 1
	while cifrado.existe(r):
		n += 1
		r = carpeta / f"{base}_{n}{LEGIBLE}"
	return r


def nuevo_mapa(nombre: str, bioma: str = "campo", semilla: int = 1, carpeta: Path | None = None, protegido: bool | None = None) -> Documento:
	"""Ficha nueva con todos los campos del generador, sin guardar todavía."""
	from juego.mundo import generador
	ficha = generador.ficha_por_defecto(bioma, semilla)
	carpeta = carpeta or rutas.data() / "mapas_usuario"
	r = ruta_libre(carpeta, nombre_archivo(nombre, "mapa"))
	ficha["nombre"] = nombre
	ficha["id"] = "u_" + r.stem
	return Documento.nuevo(r, ficha, protegido=cifrado.COMPILADO if protegido is None else protegido, tipo=MAPA)


def nueva_mision(ficha_mapa: dict, plantilla: str = "asalto", equipo: str = "A", dificultad: str = "normal",
				 semilla: int | None = None, nombre: str = "", carpeta: Path | None = None, protegido: bool | None = None) -> Documento:
	from juego.simulacion import generador_misiones
	ficha_mapa = {k: v for k, v in ficha_mapa.items() if not str(k).startswith("_")}
	ficha = generador_misiones.generar(ficha_mapa, plantilla=plantilla, equipo=equipo, dificultad=dificultad, semilla=semilla, nombre=nombre)
	carpeta = carpeta or rutas.data() / "misiones_usuario"
	r = ruta_libre(carpeta, nombre_archivo(ficha.get("nombre", "mision"), "mision"))
	ficha["id"] = "u_" + r.stem
	return Documento.nuevo(r, ficha, protegido=cifrado.COMPILADO if protegido is None else protegido, tipo=MISION)


# ------------------------------------------------------------------ probar mapas y misiones
def _pos(p) -> str:
	return ", ".join(f"{float(c):.0f}" for c in list(p)[:2])


def info_mapa(ficha: dict) -> tuple[list[str], list[str]]:
	"""(nombres de las banderas en orden, nombres de las zonas) del mapa de una ficha."""
	from juego.mundo import catalogo
	mapa = catalogo.construir({k: v for k, v in ficha.items() if not str(k).startswith("_")})
	return [b.get("nombre", "") for b in mapa.banderas], [z.nombre for z in mapa.zonas]


def resumen_mapa(ficha: dict, data: Path | None = None) -> str:
	"""Genera el mapa y describe en texto lo que contiene (para leerlo línea a línea con el lector)."""
	from juego.mundo import generador
	from juego.mundo.mapa import NIVEL_MAR
	ficha = {k: v for k, v in ficha.items() if not str(k).startswith("_")}
	mapa = generador.generar(ficha)
	equipos = {k: v.get("nombre", k) for k, v in (mapa.equipos or {}).items()}

	def eq(e) -> str:
		return equipos.get(e, "neutral") if e in ("A", "B") else "neutral"

	L = [f"Mapa: {mapa.nombre}.", f"Bioma: {mapa.bioma}. Tamaño: {mapa.tamano:.0f} por {mapa.tamano:.0f} metros."]
	if mapa.descripcion:
		L.append(f"Descripción: {mapa.descripcion}")
	agua = sum(1 for h in mapa.alturas if h < NIVEL_MAR - 0.3)
	alturas = mapa.alturas
	L.append(f"Agua: {100 * agua / max(1, len(alturas)):.0f} por ciento del terreno. Altura mínima {min(alturas):.0f} m, máxima {max(alturas):.0f} m.")
	L.append(f"Equipos: {', '.join(f'{k}, {v}' for k, v in equipos.items()) or 'sin nombre'}.")
	L.append("")
	L.append(f"Banderas: {len(mapa.banderas)}" + (" (colocadas a mano)." if ficha.get("banderas") else "."))
	for i, b in enumerate(mapa.banderas):
		L.append(f"Bandera {i}: {b.get('nombre', '')}, de {eq(b.get('dueño'))}, en {_pos(b.get('pos', [0, 0]))}.")
	L.append("")
	L.append(f"Bases: {len(mapa.bases)}.")
	for e, b in mapa.bases.items():
		L.append(f"Base de {eq(e)}: {b.get('nombre', '')}, en {_pos(b.get('pos', [0, 0]))}, {len(b.get('apariciones', []))} puntos de aparición.")
	pueblos = getattr(mapa, "towns", []) or []
	L.append("")
	L.append(f"Pueblos: {len(pueblos)}.")
	for t in pueblos:
		L.append(f"{t.get('nombre', '')}, en {_pos(t.get('pos', [0, 0]))}.")
	tipos: dict[str, int] = {}
	for ed in mapa.edificios:
		tipos[ed.tipo] = tipos.get(ed.tipo, 0) + 1
	L.append("")
	L.append(f"Edificios: {len(mapa.edificios)}" + (": " + ", ".join(f"{n} {t}" for t, n in sorted(tipos.items())) if tipos else "") + ".")
	L.append(f"Obstáculos (árboles, rocas, fortificaciones): {len(mapa.obstaculos)}.")
	L.append(f"Zonas con nombre: {len(mapa.zonas)}" + (": " + ", ".join(z.nombre for z in mapa.zonas) if mapa.zonas else "") + ".")
	L.append("")
	L.append(f"Pistas de aterrizaje: {len(mapa.pistas)}.")
	for p in mapa.pistas:
		L.append(f"{p.get('nombre', 'Pista')}, de {eq(p.get('equipo'))}, empieza en {_pos(p.get('inicio', [0, 0]))}, {float(p.get('largo', 0)):.0f} m.")
	L.append("")
	nombres_vehiculo = {k: v.get("nombre", k) for k, v in (_leer_vecino(Path(data) if data else rutas.data(), "vehiculos") or {}).items() if isinstance(v, dict)}
	por_tipo: dict[tuple[str, str], int] = {}
	for v in mapa.vehiculos:
		t = str(v.get("tipo", "?"))
		k = (eq(v.get("equipo")), nombres_vehiculo.get(t, t))
		por_tipo[k] = por_tipo.get(k, 0) + 1
	L.append(f"Vehículos: {len(mapa.vehiculos)}" + (" (colocados a mano)." if isinstance(ficha.get("vehiculos"), list) else "."))
	for (e, t), n in sorted(por_tipo.items()):
		L.append(f"{e}: {n} {t}.")
	return "\n".join(L)


def resumen_mision(ficha: dict) -> str:
	"""Briefing y objetivos de una misión, tal y como los dirá el juego."""
	from juego.simulacion import generador_misiones
	from juego.simulacion.modos import describir_objetivo
	from juego.mundo import catalogo
	from juego.simulacion.campanas import texto
	errores = validar(MISION, ficha)
	ficha = dict(ficha, nombre=texto(ficha.get("nombre", "")))
	L = [f"Misión: {ficha['nombre']}."]
	if ficha.get("capitulo"):
		L.append(f"Capítulo: {texto(ficha['capitulo'])}")
	mapa_f = ficha.get("ficha_mapa")
	if not isinstance(mapa_f, dict):
		return "\n".join(L + ["La misión no tiene mapa."] + errores)
	mapa = catalogo.construir({k: v for k, v in mapa_f.items() if not str(k).startswith("_")})
	L.append(f"Mapa: {mapa.nombre}, {mapa.bioma}, {len(mapa.banderas)} banderas.")
	eq = ficha.get("equipo_jugador", "A")
	L.append(f"Juegas con el equipo {eq} ({mapa.equipos.get(eq, {}).get('nombre', eq)}). Dificultad: {ficha.get('dificultad', 'normal')}.")
	t, b = ficha.get("tickets", {}), ficha.get("bots", {})
	if isinstance(t, dict):
		L.append(f"Tickets: A {t.get('A', 0)}, B {t.get('B', 0)}.")
	if isinstance(b, dict):
		L.append(f"Soldados controlados por el ordenador: A {b.get('A', 0)}, B {b.get('B', 0)}.")
	if ficha.get("tiempo_limite"):
		L.append(f"Tiempo límite: {ficha['tiempo_limite']} segundos.")
	ambiente = [f"hora: {ficha.get('hora', 'dia')}", f"clima: {ficha.get('clima', 'despejado')}"]
	if ficha.get("sigilo"):
		ambiente.append("misión de sigilo")
	if ficha.get("guardias"):
		ambiente.append(f"con guardias; si salta la alarma: {ficha.get('alarma', 'refuerzos')}"
						+ (f" ({ficha.get('refuerzos', 4)} refuerzos)" if ficha.get("alarma", "refuerzos") == "refuerzos" else ""))
	if ficha.get("clase_recomendada"):
		ambiente.append(f"clase recomendada: {ficha['clase_recomendada']}")
	L.append("Ambiente: " + ", ".join(ambiente) + ".")
	if ficha.get("narracion_inicio"):
		L.append(f"Narración al empezar: {texto(ficha['narracion_inicio'])}")
	L.append("")

	class _Sim:
		banderas = mapa.banderas

	L.append("Objetivos, en orden:")
	if not ficha.get("objetivos"):
		L.append("Ninguno.")
	for i, o in enumerate(ficha.get("objetivos", []), 1):
		try:
			L.append(f"{i}. {describir_objetivo(_Sim, o)}")
		except Exception as e:
			log.warning("No se pudo describir el objetivo %s", i, exc_info=True)
			L.append(f"{i}. No se puede describir: {e}")
	L.append("")
	L.append("Briefing que se leerá al empezar:")
	try:
		L.append(generador_misiones.briefing(ficha, mapa))
	except Exception as e:
		log.warning("No se pudo componer el briefing", exc_info=True)
		L.append(f"No se pudo componer: {e}")
	guardado = ficha.get("briefing", "")
	if guardado and errores == [] and isinstance(guardado, str):
		try:
			if guardado != generador_misiones.briefing(ficha, mapa):
				L.append("")
				L.append("Aviso: el briefing guardado no coincide con los objetivos actuales. Usa «Rehacer el briefing de la misión».")
		except Exception:
			log.debug("No se pudo comparar el briefing", exc_info=True)
	if ficha.get("narracion_fin"):
		L.append("")
		L.append(f"Narración al terminar: {texto(ficha['narracion_fin'])}")
	if errores:
		L.append("")
		L.append("Errores:")
		L.extend(f"- {e}" for e in errores)
	return "\n".join(L)


def mision_en(doc, ruta: tuple | None) -> tuple[tuple, dict] | None:
	"""(prefijo, ficha) de la misión abierta: el archivo entero si es una misión, o la misión elegida de una campaña."""
	if doc is None or not isinstance(doc.datos, dict):
		return None
	if doc.tipo == MISION:
		return (), doc.datos
	if doc.tipo == CAMPANA:
		ruta = tuple(ruta or ())
		misiones = doc.datos.get("misiones")
		if len(ruta) >= 2 and ruta[0] == "misiones" and isinstance(ruta[1], int) and isinstance(misiones, list) and ruta[1] < len(misiones):
			m = misiones[ruta[1]]
			return (("misiones", ruta[1]), m) if isinstance(m, dict) else None
	return None


def ayuda_campo(tipo: str, ruta: tuple) -> str:
	"""Para qué sirve el campo de esa ruta (se lee en «Información» y con Ctrl+H); vacío si no hay ayuda."""
	try:
		return esquemas.ayuda_campo(tipo, tuple(ruta or ()))
	except Exception:
		log.warning("No se pudo componer la ayuda de %s", ruta, exc_info=True)
		return ""
