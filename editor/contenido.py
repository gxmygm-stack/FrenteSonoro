"""Contenido que no es un único archivo: packs de sonidos, mods e idiomas nuevos.

- Un pack vive en data/sonidos/packs/<id>/ con su ficha pack.json (o pack.fsd) y archivos <clave>.ogg (y variantes
  <clave>__2.ogg...). Lo que no trae sale de serie (data/sonidos/serie).
- Un mod vive en data/mods/<id>/ con su ficha mod.json y las subcarpetas que necesite (datos, mapas, misiones,
  campanas, fuentes, sonidos, packs, musica/partituras, voces, idiomas; ver docs/mods.md). Qué mods están activos se
  guarda en data/config/mods.json, igual que en el menú Mods del juego.
- Un idioma vive en data/idiomas/<código>/ con textos (catálogo «texto en español: traducción») e idioma (su nombre).

Sin wx: todo se prueba con pytest.
"""
from __future__ import annotations

import importlib.util
import json
import logging
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from juego.nucleo import cifrado, rutas
from juego.nucleo.cifrado import LEGIBLE

from editor import modelo
from editor.modelo import ErrorEdicion

log = logging.getLogger("frente.editor.contenido")

EXTENSIONES_AUDIO = (".ogg", ".wav", ".flac", ".mp3")
FILTRO_AUDIO = "Sonidos (*.ogg;*.wav;*.flac;*.mp3)|*.ogg;*.wav;*.flac;*.mp3|Todos los archivos (*.*)|*.*"
_ID = re.compile(r"^[a-z0-9_]+$")


def identificador(texto: str, base: str = "nuevo") -> str:
	"""Un identificador válido (minúsculas, números y guion bajo) a partir de un nombre."""
	return modelo.nombre_archivo(texto, base)


def _data(data) -> Path:
	return Path(data) if data else rutas.data()


# ------------------------------------------------------------------ catálogo de sonidos
def catalogo_sonidos(data=None) -> list[dict]:
	r = cifrado.ruta(_data(data) / "sonidos" / f"catalogo{LEGIBLE}")
	try:
		d = modelo.leer_archivo(r)
	except (OSError, ValueError):
		log.warning("No se pudo leer el catálogo de sonidos %s", r, exc_info=True)
		return []
	return [s for s in d.get("sonidos", []) if isinstance(s, dict) and s.get("clave")] if isinstance(d, dict) else []


def archivos_de_clave(carpeta: Path, clave: str) -> list[Path]:
	"""Archivos de sonido de una clave en una carpeta: <clave>.ext y sus variantes <clave>__N.ext, en orden."""
	if not carpeta.is_dir():
		return []
	salida = []
	for p in carpeta.iterdir():
		if p.suffix.lower() not in EXTENSIONES_AUDIO or not p.is_file():
			continue
		if p.stem == clave or (p.stem.startswith(clave + "__") and p.stem[len(clave) + 2:].isdigit()):
			salida.append(p)

	def orden(p: Path):
		resto = p.stem[len(clave) + 2:]
		return int(resto) if resto.isdigit() else 1
	return sorted(salida, key=orden)


def sonido_de_serie(clave: str, data=None) -> Path | None:
	arch = archivos_de_clave(_data(data) / "sonidos" / "serie", clave)
	return arch[0] if arch else None


# ------------------------------------------------------------------ packs
@dataclass
class EstadoSonido:
	"""Cómo queda una clave del catálogo con un pack: si el pack la trae, si sale de serie o si falta."""
	clave: str
	grupo: str = ""
	descripcion: str = ""
	en_pack: list[Path] = field(default_factory=list)
	de_serie: list[Path] = field(default_factory=list)
	sintetico: bool = False

	@property
	def estado(self) -> str:
		if self.sintetico:
			return "sintético, lo genera el juego"
		if self.en_pack:
			n = len(self.en_pack)
			return f"en el pack ({n} variante{'s' if n != 1 else ''})"
		if self.de_serie:
			return "de serie"
		return "falta"

	def texto(self) -> str:
		return f"{self.clave}, {self.estado}, {self.grupo}: {self.descripcion}".rstrip(": ")


def carpeta_packs(data=None) -> Path:
	return _data(data) / "sonidos" / "packs"


def listar_packs(data=None) -> list[Path]:
	c = carpeta_packs(data)
	if not c.is_dir():
		return []
	return [d for d in sorted(c.iterdir()) if d.is_dir() and cifrado.existe(d / f"pack{LEGIBLE}")]


def crear_pack(identificador_pack: str, nombre: str, autor: str = "", version: str = "1.0", descripcion: str = "",
			   licencia: str = "", data=None, protegido: bool | None = None) -> Path:
	"""Crea data/sonidos/packs/<id>/pack y devuelve la ruta escrita."""
	ident = identificador_pack.strip()
	if not _ID.match(ident):
		raise ErrorEdicion("El identificador del pack solo puede llevar minúsculas sin tilde, números y guion bajo.")
	if not nombre.strip():
		raise ErrorEdicion("El pack necesita un nombre.")
	carpeta = carpeta_packs(data) / ident
	if carpeta.exists():
		raise ErrorEdicion(f"Ya existe un pack con el identificador «{ident}».")
	carpeta.mkdir(parents=True)
	info = {"nombre": nombre.strip(), "autor": autor.strip(), "version": version.strip() or "1.0",
			"descripcion": descripcion.strip(), "licencia": licencia.strip()}
	return Path(cifrado.escribir_json(carpeta / f"pack{LEGIBLE}", info, cifrado=cifrado.COMPILADO if protegido is None else protegido))


def cobertura_pack(carpeta_pack: Path, data=None) -> list[EstadoSonido]:
	"""El estado de cada clave del catálogo con este pack, en el orden del catálogo."""
	serie = _data(data) / "sonidos" / "serie"
	salida = []
	for s in catalogo_sonidos(data):
		clave = s["clave"]
		salida.append(EstadoSonido(clave, s.get("grupo", ""), s.get("descripcion", ""), archivos_de_clave(Path(carpeta_pack), clave),
								   archivos_de_clave(serie, clave), bool(s.get("sintetico"))))
	return salida


def archivos_sobrantes(carpeta_pack: Path, data=None) -> list[Path]:
	"""Sonidos del pack que no corresponden a ninguna clave del catálogo (el juego no los usa)."""
	claves = {s["clave"] for s in catalogo_sonidos(data)}
	salida = []
	for p in sorted(Path(carpeta_pack).iterdir()) if Path(carpeta_pack).is_dir() else []:
		if p.suffix.lower() not in EXTENSIONES_AUDIO:
			continue
		base = p.stem.split("__")[0] if "__" in p.stem and p.stem.rsplit("__", 1)[1].isdigit() else p.stem
		if base not in claves:
			salida.append(p)
	return salida


def resumen_pack(carpeta_pack: Path, data=None) -> str:
	estados = cobertura_pack(carpeta_pack, data)
	usables = [e for e in estados if not e.sintetico]
	en_pack = [e for e in usables if e.en_pack]
	faltan = [e for e in usables if not e.en_pack]
	L = [f"Pack {Path(carpeta_pack).name}: trae {len(en_pack)} de {len(usables)} sonidos que se pueden cambiar.", ""]
	L.append(f"Sonidos que trae el pack: {len(en_pack)}.")
	L.extend(f"- {e.clave}: {len(e.en_pack)} variante{'s' if len(e.en_pack) != 1 else ''}." for e in en_pack)
	L.append("")
	L.append(f"Sonidos que no trae (salen de serie): {len(faltan)}.")
	L.extend(f"- {e.clave}, {e.grupo}: {e.descripcion}" for e in faltan)
	sobran = archivos_sobrantes(carpeta_pack, data)
	if sobran:
		L.append("")
		L.append(f"Archivos que no corresponden a ninguna clave del catálogo (el juego no los usa): {len(sobran)}.")
		L.extend(f"- {p.name}" for p in sobran)
	return "\n".join(L)


def poner_sonido(carpeta_pack: Path, clave: str, origen, sustituir: bool = True) -> Path:
	"""Copia un archivo de sonido al pack con el nombre de la clave.

	Con ``sustituir`` quita antes las variantes que hubiera de esa clave; si no, se añade como variante nueva
	(<clave>__N). Devuelve la ruta copiada.
	"""
	origen = Path(origen)
	ext = origen.suffix.lower()
	if ext not in EXTENSIONES_AUDIO:
		raise ErrorEdicion(f"El archivo debe ser de sonido: {', '.join(EXTENSIONES_AUDIO)}.")
	if not origen.is_file():
		raise ErrorEdicion(f"No se encuentra {origen}.")
	carpeta_pack = Path(carpeta_pack)
	existentes = archivos_de_clave(carpeta_pack, clave)
	if sustituir:
		for p in existentes:
			if p.resolve() != origen.resolve():
				p.unlink()
		destino = carpeta_pack / f"{clave}{ext}"
	else:
		n = len(existentes) + 1
		destino = carpeta_pack / (f"{clave}{ext}" if n == 1 else f"{clave}__{n}{ext}")
		while destino.exists():
			n += 1
			destino = carpeta_pack / f"{clave}__{n}{ext}"
	if destino.resolve() != origen.resolve():
		shutil.copy2(origen, destino)
	log.info("Sonido %s copiado al pack como %s", origen, destino)
	return destino


def quitar_sonido(carpeta_pack: Path, clave: str) -> int:
	"""Quita del pack todos los archivos de una clave (volverá a sonar el de serie). Devuelve cuántos."""
	n = 0
	for p in archivos_de_clave(Path(carpeta_pack), clave):
		p.unlink()
		n += 1
	return n


# ------------------------------------------------------------------ voces
def clip_de_voz(clave: str, data=None, idioma: str = "es") -> Path | None:
	"""El primer clip grabado de una frase en cualquier voz del idioma (para escucharlo)."""
	base = _data(data) / "voces" / idioma
	if not base.is_dir():
		return None
	for voz in sorted(d for d in base.iterdir() if d.is_dir()):
		arch = archivos_de_clave(voz, clave)
		if arch:
			return arch[0]
	return None


# ------------------------------------------------------------------ mods
ARCHIVOS_MOD = ("armas", "clases", "vehiculos", "naciones", "ia")
EXTRAS_MOD = ("catalogo", "frases")
SUBCARPETAS_MOD = ("datos", "mapas", "misiones", "campanas", "fuentes", "sonidos", "packs", "musica/partituras", "voces", "idiomas")
INFO_DATOS_MOD = {
	"armas": "cambios sobre las armas de serie",
	"clases": "cambios sobre las clases de serie",
	"vehiculos": "cambios sobre los vehículos de serie",
	"naciones": "ejércitos nuevos o cambios: «armas» (familia: lista de armas) y «vehiculos» (tipo genérico: vehículo o null) se mezclan "
				"con los del ejército de serie",
	"ia": "doctrina de tus ejércitos («doctrina») o niveles de dificultad nuevos («dificultad» y «niveles_juego»)",
}


def _version_juego() -> str:
	try:
		from juego import VERSION
		return str(VERSION)
	except Exception:
		log.debug("No se pudo leer la versión del juego", exc_info=True)
		return "1.0.0"


def carpeta_mods(data=None) -> Path:
	return _data(data) / "mods"


def crear_mod_completo(identificador_mod: str, nombre: str, autor: str = "", version: str = "1.0", descripcion: str = "", licencia: str = "",
					   activo_por_defecto: bool = True, requiere_version: str | None = None, musica: str = "sumar", archivos=(),
					   data=None, protegido: bool | None = None) -> Path:
	"""Crea data/mods/<id>/ con su ficha mod.json, un LEEME.txt, todas sus subcarpetas y los archivos pedidos (datos:
	armas, clases, vehiculos, naciones o ia; y además catalogo de sonidos y frases de voz). Devuelve la ruta de la ficha."""
	from editor import esquemas
	ident = (identificador_mod or "").strip()
	if not _ID.match(ident):
		raise ErrorEdicion("El identificador del mod solo puede llevar minúsculas sin tilde, números y guion bajo: es el nombre de su carpeta.")
	if not (nombre or "").strip():
		raise ErrorEdicion("El mod necesita un nombre.")
	if musica not in esquemas.MUSICA_MOD:
		raise ErrorEdicion("La música del mod debe sumarse a la de serie o sustituirla.")
	requiere = _version_juego() if requiere_version is None else requiere_version.strip()
	if requiere and not re.fullmatch(r"\d+(\.\d+){0,3}", requiere):
		raise ErrorEdicion("La versión del juego que necesita debe ser como 1.3.0.")
	malos = [a for a in archivos if a not in ARCHIVOS_MOD + EXTRAS_MOD]
	if malos:
		raise ErrorEdicion(f"Un mod no puede llevar estos archivos: {', '.join(malos)}.")
	carpeta = carpeta_mods(data) / ident
	if carpeta.exists():
		raise ErrorEdicion(f"Ya existe un mod con el identificador «{ident}».")
	for sub in SUBCARPETAS_MOD:
		(carpeta / sub).mkdir(parents=True, exist_ok=True)
	prot = cifrado.COMPILADO if protegido is None else protegido
	ficha = {"id": ident, "nombre": nombre.strip(), "autor": autor.strip(), "version": version.strip() or "1.0", "descripcion": descripcion.strip(),
			 "licencia": licencia.strip(), "activo_por_defecto": bool(activo_por_defecto), "requiere_version": requiere, "musica": musica}
	ruta_ficha = Path(cifrado.escribir_json(carpeta / f"mod{LEGIBLE}", ficha, cifrado=prot))
	leeme = [nombre.strip(), "", descripcion.strip() or "Describe aquí qué trae el mod y cómo está hecho.", ""]
	if autor.strip():
		leeme.append(f"Autor: {autor.strip()}.")
	if licencia.strip():
		leeme.append(f"Licencia: {licencia.strip()}.")
	(carpeta / "LEEME.txt").write_text("\n".join(leeme).rstrip() + "\n", encoding="utf-8")
	for a in archivos:
		if a in ARCHIVOS_MOD:
			info = {"_info": f"Mod «{nombre.strip()}»: {INFO_DATOS_MOD[a]}. Pon solo lo que cambia: el identificador y los campos nuevos "
							 "(por ejemplo «fusil»: {\"daño\": 60}). Un identificador nuevo añade un elemento completo."}
			cifrado.escribir_json(carpeta / "datos" / f"{a}{LEGIBLE}", info, cifrado=prot)
		elif a == "catalogo":
			cifrado.escribir_json(carpeta / "sonidos" / f"catalogo{LEGIBLE}",
								  {"_info": "Sonidos nuevos del mod. Pon los archivos <clave>.ogg en esta carpeta.", "sonidos": []}, cifrado=prot)
		elif a == "frases":
			cifrado.escribir_json(carpeta / "voces" / f"frases{LEGIBLE}",
								  {"_info": "Frases nuevas del mod. Las grabaciones van en voces/<idioma>/<voz>/<clave>.ogg.", "frases": {}}, cifrado=prot)
	log.info("Mod creado en %s", carpeta)
	return ruta_ficha


def crear_mod(nombre: str, archivos=("armas",), data=None, protegido: bool | None = None) -> list[Path]:
	"""Crea un mod de datos con su ficha y sus carpetas, y devuelve los archivos de datos creados (forma breve)."""
	ident = identificador(nombre, "mod")
	if not archivos:
		raise ErrorEdicion("Elige al menos un archivo para el mod.")
	for a in archivos:
		if a not in ARCHIVOS_MOD:
			raise ErrorEdicion(f"Un mod de datos no puede llevar «{a}».")
	if (carpeta_mods(data) / ident).exists():
		raise ErrorEdicion(f"Ya existe un mod llamado «{ident}».")
	crear_mod_completo(ident, nombre.strip() or ident, archivos=archivos, data=data, protegido=protegido)
	carpeta = carpeta_mods(data) / ident / "datos"
	return [cifrado.ruta(carpeta / f"{a}{LEGIBLE}") for a in archivos]


@dataclass
class InfoMod:
	"""Un mod instalado, como lo ve el menú Mods del juego."""
	ident: str
	nombre: str
	ruta: Path
	activo: bool
	ficha: dict = field(default_factory=dict)

	@property
	def ruta_ficha(self) -> Path:
		return cifrado.ruta(self.ruta / f"mod{LEGIBLE}")

	def texto(self) -> str:
		partes = [self.nombre, "activo" if self.activo else "desactivado"]
		if self.ficha.get("version"):
			partes.append(f"versión {self.ficha['version']}")
		if self.ficha.get("autor"):
			partes.append(f"de {self.ficha['autor']}")
		if not cifrado.existe(self.ruta / f"mod{LEGIBLE}"):
			partes.append("sin ficha mod.json")
		return ", ".join(partes)


def _config_mods(data=None) -> Path:
	return _data(data) / "config" / "mods.json"


def _leer_config_mods(data=None) -> dict:
	try:
		d = json.loads(_config_mods(data).read_text(encoding="utf-8"))
		return d if isinstance(d, dict) else {}
	except (OSError, ValueError):
		return {}


def listar_mods(data=None) -> list[InfoMod]:
	"""Los mods instalados, activos o no, por orden de carpeta (como juego/nucleo/mods.listar)."""
	base = carpeta_mods(data)
	if not base.is_dir():
		return []
	conf = _leer_config_mods(data)
	activados, desactivados = set(conf.get("activos", [])), set(conf.get("desactivados", []))
	salida = []
	for d in sorted(base.iterdir()):
		if not d.is_dir():
			continue
		ficha = {}
		if cifrado.existe(d / f"mod{LEGIBLE}"):
			try:
				leida = modelo.leer_archivo(cifrado.ruta(d / f"mod{LEGIBLE}"))
				ficha = leida if isinstance(leida, dict) else {}
			except (OSError, ValueError):
				log.warning("Ficha de mod ilegible: %s", d, exc_info=True)
		ident = str(ficha.get("id") or d.name)
		activo = ident in activados or (bool(ficha.get("activo_por_defecto", True)) and ident not in desactivados)
		salida.append(InfoMod(ident, str(ficha.get("nombre") or d.name), d, activo, ficha))
	return salida


def activar_mod(ident: str, si: bool, data=None) -> None:
	"""Activa o desactiva un mod en data/config/mods.json, igual que el menú Mods del juego (se aplica al reiniciarlo)."""
	conf = _leer_config_mods(data)
	act = [x for x in conf.get("activos", []) if x != ident]
	des = [x for x in conf.get("desactivados", []) if x != ident]
	(act if si else des).append(ident)
	conf.update(activos=act, desactivados=des)
	r = _config_mods(data)
	r.parent.mkdir(parents=True, exist_ok=True)
	tmp = r.with_suffix(".tmp")
	tmp.write_text(json.dumps(conf, ensure_ascii=False, indent=1), encoding="utf-8")
	os.replace(tmp, r)
	try:
		from juego.nucleo import mods
		mods.recargar()
	except Exception:
		log.debug("No se pudo vaciar la caché de mods del juego", exc_info=True)
	log.info("Mod %s %s", ident, "activado" if si else "desactivado")


def archivos_mod(carpeta_mod) -> list[Path]:
	"""Los archivos de datos (JSON o protegidos) de un mod, en orden de carpeta: ficha, datos, mapas, misiones..."""
	carpeta_mod = Path(carpeta_mod)
	salida = []
	for c in [carpeta_mod] + sorted((d for d in carpeta_mod.rglob("*") if d.is_dir()), key=lambda p: str(p).lower()):
		salida.extend(cifrado.buscar(c))
	return salida


def resumen_mod(info: InfoMod) -> str:
	"""Lo que trae un mod: su ficha y cuántos archivos hay en cada carpeta."""
	f = info.ficha
	L = [f"Mod {info.nombre} ({info.ident}), {'activo' if info.activo else 'desactivado'}.", f"Carpeta: {info.ruta}"]
	for clave, texto in (("autor", "Autor"), ("version", "Versión"), ("requiere_version", "Necesita el juego"), ("licencia", "Licencia"),
						 ("musica", "Música")):
		if f.get(clave):
			L.append(f"{texto}: {f[clave]}.")
	if f.get("descripcion"):
		L.append(f"Descripción: {f['descripcion']}")
	if "activo_por_defecto" in f:
		L.append("Activo al instalarlo." if f["activo_por_defecto"] else "Hay que activarlo en el menú Mods.")
	L.append("")
	L.append("Contenido:")
	for sub in SUBCARPETAS_MOD:
		c = info.ruta / sub
		if c.is_dir():
			datos = [p for p in c.rglob("*") if p.is_file() and not p.name.endswith((".bak", ".tmp"))]
			L.append(f"{sub}: {len(datos)} archivo{'s' if len(datos) != 1 else ''}.")
	return "\n".join(L)


# ------------------------------------------------------------------ idiomas
def _modulo_i18n():
	"""La herramienta de traducción (herramientas/i18n.py), si se puede cargar."""
	r = rutas.base() / "herramientas" / "i18n.py"
	if not r.is_file():
		return None
	try:
		spec = importlib.util.spec_from_file_location("frente_herramienta_i18n", r)
		mod = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(mod)
		return mod
	except Exception:
		log.warning("No se pudo cargar herramientas/i18n.py", exc_info=True)
		return None


def textos_de_origen(data=None) -> list[str]:
	"""Los textos en español que se pueden traducir: los de la herramienta de traducción o, si no está, los que ya
	recogen los idiomas instalados."""
	i18n = _modulo_i18n()
	if i18n is not None:
		try:
			return sorted({**i18n.de_los_datos(), **i18n.del_codigo()})
		except Exception:
			log.warning("La extracción de textos falló; se usan los catálogos existentes", exc_info=True)
	textos: set[str] = set()
	carpeta = _data(data) / "idiomas"
	for d in sorted(carpeta.iterdir()) if carpeta.is_dir() else []:
		r = cifrado.ruta(d / f"textos{LEGIBLE}")
		if r.is_file():
			try:
				cat = modelo.leer_archivo(r)
				textos |= set((cat.get("textos", cat) if isinstance(cat, dict) else {}).keys())
			except (OSError, ValueError):
				log.warning("Catálogo ilegible: %s", r, exc_info=True)
	return sorted(k for k in textos if not k.startswith("_"))


def crear_idioma(codigo: str, nombre: str, data=None, protegido: bool | None = None, textos: list[str] | None = None) -> tuple[Path, Path]:
	"""Crea data/idiomas/<código>/ con textos (todo sin traducir) e idioma. Devuelve (textos, idioma)."""
	codigo = codigo.strip().lower()
	if not re.fullmatch(r"[a-z]{2,3}(_[a-z]{2})?", codigo):
		raise ErrorEdicion("El código del idioma debe ser de dos o tres letras, como «en», «fr» o «pt_br».")
	if codigo == "es":
		raise ErrorEdicion("El español es el idioma de origen: no necesita catálogo.")
	if not nombre.strip():
		raise ErrorEdicion("Escribe el nombre del idioma en ese idioma, por ejemplo «Français».")
	carpeta = _data(data) / "idiomas" / codigo
	if cifrado.existe(carpeta / f"textos{LEGIBLE}"):
		raise ErrorEdicion(f"Ya existe el idioma «{codigo}».")
	carpeta.mkdir(parents=True, exist_ok=True)
	origen = textos if textos is not None else textos_de_origen(data)
	prot = cifrado.COMPILADO if protegido is None else protegido
	cat = {"_info": "Catálogo de traducción. Clave: texto en español; valor: la traducción (vacío = sin traducir, sale en español). "
					"Conserva los huecos {..}.", "textos": {k: "" for k in origen}}
	r_textos = Path(cifrado.escribir_json(carpeta / f"textos{LEGIBLE}", cat, cifrado=prot))
	r_idioma = Path(cifrado.escribir_json(carpeta / f"idioma{LEGIBLE}", {"codigo": codigo, "nombre": nombre.strip()}, cifrado=prot))
	return r_textos, r_idioma


# ------------------------------------------------------------------ campañas
def crear_campana(identificador_campana: str, nombre_es: str, nombre_en: str = "", equipo: str = "A", descripcion_es: str = "",
				  data=None, protegido: bool | None = None) -> Path:
	"""Crea data/campanas/<id> con sus textos por idioma y sin misiones (se añaden después con las plantillas)."""
	ident = identificador_campana.strip()
	if not _ID.match(ident):
		raise ErrorEdicion("El identificador de la campaña solo puede llevar minúsculas sin tilde, números y guion bajo.")
	if not nombre_es.strip():
		raise ErrorEdicion("La campaña necesita un nombre en español.")
	if equipo not in modelo.EQUIPOS:
		raise ErrorEdicion("El equipo debe ser A o B.")
	carpeta = _data(data) / "campanas"
	carpeta.mkdir(parents=True, exist_ok=True)
	if cifrado.existe(carpeta / f"{ident}{LEGIBLE}"):
		raise ErrorEdicion(f"Ya existe la campaña «{ident}».")
	ordenes = []
	for r in cifrado.buscar(carpeta):
		try:
			c = modelo.leer_archivo(r)
			if isinstance(c, dict) and isinstance(c.get("orden"), (int, float)):
				ordenes.append(c["orden"])
		except (OSError, ValueError):
			log.warning("Campaña ilegible: %s", r, exc_info=True)

	def textos(es: str, en: str = "") -> dict:
		return {"es": es.strip(), "en": en.strip()}
	campana = {"formato": 1, "id": ident, "orden": int(max(ordenes, default=0)) + 1, "nombre": textos(nombre_es, nombre_en),
			   "descripcion": textos(descripcion_es), "equipo": equipo, "personajes": [], "prologo": textos(""), "epilogo": textos(""),
			   "misiones": []}
	return Path(cifrado.escribir_json(carpeta / f"{ident}{LEGIBLE}", campana, cifrado=cifrado.COMPILADO if protegido is None else protegido))
