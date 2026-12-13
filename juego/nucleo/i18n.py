"""Traducción de los textos del juego.

- ``tr("texto")`` traduce al idioma del juego un texto escrito en español (el idioma de origen).
- ``es("texto")`` solo marca un texto para que la herramienta de extracción lo recoja; se traduce después con ``tr``.
- Los catálogos son JSON planos en ``data/idiomas/<código>/textos.json``: {"texto de origen": "traducción"}.
  Lo que falta en un idioma sale en inglés y, si tampoco está en inglés, en español (el origen, que siempre está
  completo): una traducción a medias nunca rompe el juego ni mezcla tres idiomas sin necesidad. ``cadena()`` da ese
  orden y ``de_dict()`` lo aplica a los textos de datos que vienen como {"es": ..., "en": ..., "zh": ...}.
- Los huecos ``{nombre}`` se rellenan con ``.format`` después de traducir; la traducción debe conservarlos.
- Nunca se traduce lo que el programa compara: identificadores, claves de datos, nombres de archivo o del protocolo.

Para añadir un idioma: ``herramientas/i18n.py extraer --idioma xx``, traducir ``data/idiomas/xx/textos.json`` y
escribir su nombre en ``data/idiomas/xx/idioma.json``. Detalles en docs/traducir.md.

Qué idioma se usa (como Puerto Bravo): la opción ``general.idioma`` vale «auto» de fábrica, y entonces en cada
arranque se mira el idioma de Windows. Cualquier español (es, es_ES, es_MX, es_US, es-419...) arranca en español;
otro idioma arranca en él si hay su carpeta con su catálogo; si no la hay, en inglés. Los idiomas no se apuntan en
ningún sitio: los que hay son las carpetas de ``data/idiomas`` (y de los mods) que traen ``textos.json``, así que
basta con añadir una carpeta para que el juego la encuentre y la elija sola. Si el jugador elige un idioma en
Opciones, ese manda. ``FRENTE_IDIOMA`` (variable de entorno) manda sobre «auto», para las pruebas.
"""
from __future__ import annotations

import os
import re

from . import rutas
from .cifrado import existe, leer_json

ORIGEN = "es"
AUTO = "auto"
RESERVA = "en"          # el idioma cuando el de Windows no está traducido
_estado: dict = {"idioma": None, "catalogo": {}, "elegido_solo": False}

# El nombre de cada idioma en su propia lengua, por su código: así una carpeta nueva sale con su nombre aunque no
# traiga idioma.json. Las variantes (pt_BR, zh_TW...) usan el suyo y, si no está aquí, el de su idioma.
NOMBRES_IDIOMAS = {"es": "Español", "en": "English", "it": "Italiano", "fr": "Français", "pt": "Português", "pt_br": "Português do Brasil",
		   "de": "Deutsch", "ca": "Català", "eu": "Euskara", "gl": "Galego", "nl": "Nederlands", "pl": "Polski", "ru": "Русский",
		   "uk": "Українська", "tr": "Türkçe", "ro": "Română", "sv": "Svenska", "da": "Dansk", "no": "Norsk", "nb": "Norsk bokmål",
		   "fi": "Suomi", "cs": "Čeština", "sk": "Slovenčina", "hu": "Magyar", "el": "Ελληνικά", "ar": "العربية", "he": "עברית",
		   "hi": "हिन्दी", "ja": "日本語", "ko": "한국어", "zh": "简体中文", "zh_tw": "繁體中文", "vi": "Tiếng Việt",
		   "id": "Bahasa Indonesia", "eo": "Esperanto", "hr": "Hrvatski", "sr": "Српски", "bg": "Български", "sl": "Slovenščina",
		   "lt": "Lietuvių", "lv": "Latviešu", "et": "Eesti", "fa": "فارسی", "th": "ไทย", "ms": "Bahasa Melayu", "is": "Íslenska",
		   "ga": "Gaeilge", "cy": "Cymraeg", "af": "Afrikaans", "sw": "Kiswahili", "ast": "Asturianu"}


def es(texto: str) -> str:
	return texto


def _normal(codigo: str) -> str:
	"""Un código de idioma en minúsculas y con guion bajo: «es-MX», «es_MX.UTF-8» y «ES_mx» son «es_mx»."""
	return (codigo or "").split(".")[0].split("@")[0].replace("-", "_").strip().lower()


def nombre_de(codigo: str) -> str:
	"""El nombre de un idioma en su propia lengua, por su código, aunque no esté instalado."""
	c = _normal(codigo)
	return NOMBRES_IDIOMAS.get(c) or NOMBRES_IDIOMAS.get(c.split("_")[0]) or codigo


def disponibles() -> list[tuple[str, str]]:
	"""Los idiomas instalados: (código, nombre en su idioma). El español siempre está."""
	from . import mods
	out = [(ORIGEN, "Español")]
	carpeta = rutas.idiomas()
	candidatas = sorted(carpeta.iterdir()) if carpeta.is_dir() else []
	for c in mods.carpetas("idiomas"):
		candidatas += sorted(c.iterdir())
	if candidatas:
		for d in candidatas:
			if any(c == d.name for c, _ in out):
				continue
			if d.is_dir() and d.name != ORIGEN and existe(d / "textos.json"):
				nombre = nombre_de(d.name)
				try:
					nombre = leer_json(d / "idioma.json").get("nombre") or nombre
				except (OSError, ValueError):
					pass
				out.append((d.name, nombre))
	return out


def idioma_del_sistema() -> str:
	"""El idioma de Windows (el de la interfaz del usuario), como «es_es» o «en_us». Cadena vacía si no se sabe."""
	try:
		import ctypes
		import locale
		lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
		nombre = locale.windows_locale.get(lcid, "")
		if nombre:
			return _normal(nombre)
	except Exception:
		pass
	try:
		import locale
		return _normal(locale.getlocale()[0] or os.environ.get("LANG", ""))
	except Exception:
		return ""


def elegir(pedido: str | None = None, sistema: str | None = None) -> str:
	"""El idioma que toca. Uno pedido que está instalado, tal cual. «auto» (o nada): FRENTE_IDIOMA si está puesta; si no,
	el de Windows: cualquier español en español; otro, si está su carpeta (la variante exacta, pt_br, o su idioma, pt);
	y si no está, en inglés. Un idioma pedido que ya no está (se borró su carpeta) se elige como «auto»."""
	hay = [c for c, _ in disponibles()]
	por_codigo = {_normal(c): c for c in hay}
	p = _normal(pedido or "")
	if p and p != AUTO:
		if p in por_codigo:
			return por_codigo[p]
		p = ""
	entorno = _normal(os.environ.get("FRENTE_IDIOMA", ""))
	if entorno and entorno != AUTO:
		return por_codigo.get(entorno, entorno if entorno == ORIGEN else ORIGEN)
	s = _normal(idioma_del_sistema() if sistema is None else sistema)
	if not s:
		return ORIGEN                     # no se sabe: el idioma en que está hecho el juego
	base = s.split("_")[0]
	if base == ORIGEN:
		return ORIGEN                     # es, es_es, es_mx, es_us, es_419...
	if s in por_codigo:
		return por_codigo[s]
	if base in por_codigo:
		return por_codigo[base]
	for n, c in por_codigo.items():       # pt_pt en Windows y solo hay pt_br: mejor eso que inglés
		if n.split("_")[0] == base:
			return c
	return por_codigo.get(RESERVA, ORIGEN)


def elegido_solo() -> bool:
	"""Si el idioma de ahora lo ha elegido el juego mirando el de Windows (la opción está en «auto»)."""
	return bool(_estado.get("elegido_solo"))


def cadena(idioma: str | None = None) -> list[str]:
	"""En qué orden se buscan los textos: el idioma del juego, luego el inglés y al final el español (el origen)."""
	idioma = idioma or actual()
	out = []
	for c in (idioma, RESERVA, ORIGEN):
		if c and c not in out:
			out.append(c)
	return out


def de_dict(d, defecto: str = "") -> str:
	"""El texto de un dato por idiomas ({"es": ..., "en": ...}) en el idioma del juego; lo que falte, en inglés y
	después en español. Un texto suelto se traduce con ``tr``."""
	if isinstance(d, str):
		return tr(d)
	if not isinstance(d, dict):
		return defecto if d is None else str(d)
	for c in cadena():
		v = d.get(c)
		if isinstance(v, str) and v:
			return v
	return next((v for v in d.values() if isinstance(v, str) and v), defecto)


def _catalogo_de(idioma: str) -> dict:
	"""El catálogo de un idioma, con lo que traen los mods. Vacío para el español o si no hay."""
	if idioma == ORIGEN:
		return {}
	catalogo: dict = {}
	try:
		datos = leer_json(rutas.idiomas() / idioma / "textos.json")
		catalogo = datos.get("textos", datos) if isinstance(datos, dict) else {}
		catalogo = {k: v for k, v in catalogo.items() if isinstance(v, str) and v}
	except (OSError, ValueError):
		catalogo = {}
	from . import mods
	for c in mods.carpetas("idiomas", idioma):         # los mods traen sus propias traducciones
		try:
			extra = leer_json(c / "textos.json")
			extra = extra.get("textos", extra) if isinstance(extra, dict) else {}
			catalogo.update({k: v for k, v in extra.items() if isinstance(v, str) and v})
		except (OSError, ValueError):
			pass
	return catalogo


def cargar(idioma: str | None = None) -> str:
	auto = not idioma or _normal(idioma) == AUTO
	idioma = elegir(idioma)
	catalogo: dict = {}
	# 1.4.8: lo que falte en el idioma elegido sale en inglés, no en español. Se carga primero el inglés y encima el
	# idioma elegido; el español no necesita catálogo porque es el texto de origen.
	for cod in reversed(cadena(idioma)[:-1]):
		catalogo.update(_catalogo_de(cod))
	_estado.update(idioma=idioma, catalogo=catalogo, elegido_solo=auto)

	return idioma


def actual() -> str:
	if _estado["idioma"] is None:
		cargar()
	return _estado["idioma"]


def tr(texto):
	"""El texto en el idioma del juego, o tal cual si no está traducido."""
	if _estado["idioma"] is None:
		cargar()
	if not isinstance(texto, str):
		return texto
	return _estado["catalogo"].get(texto) or texto


def trf(texto: str, **huecos) -> str:
	"""Traduce y rellena los huecos. Si la traducción rompe un hueco, usa el original para no fallar."""
	t = tr(texto)
	try:
		return t.format(**huecos)
	except (KeyError, IndexError, ValueError):
		return texto.format(**huecos)


def huecos(texto: str) -> set[str]:
	return set(re.findall(r"\{[^{}]*\}", texto or ""))
