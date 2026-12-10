"""Aprender jugando: el glosario militar, las pistas contextuales y las ayudas que se retiran solas.

Datos: data/datos/glosario.json (término, definición y ejemplo por idioma) y data/datos/aprendizaje.json (textos de las
pistas, reglas de retirada de ayudas y sus avisos). Aquí solo hay lógica sin sonido ni teclado, para poder probarla.
"""
from __future__ import annotations

from ..nucleo import registro, rutas
from ..nucleo.cifrado import leer_json
from .retos import texto

log = registro.log("aprendizaje")
CAMPOS = {"termino": ("termino", "term"), "definicion": ("definicion", "definition"), "ejemplo": ("ejemplo", "example")}


def _leer(nombre: str) -> dict:
	try:
		d = leer_json(rutas.datos() / nombre)
		return d if isinstance(d, dict) else {}
	except (OSError, ValueError):
		log.warning("No se pudo leer %s", nombre, exc_info=True)
		return {}


# ------------------------------------------------------------------ glosario
def glosario() -> list[dict]:
	"""Los términos en el idioma del juego, por orden alfabético: [{"id", "termino", "definicion", "ejemplo"}]."""
	from ..nucleo.i18n import actual
	idioma = actual()
	out = []
	from . import datos as _datos                      # 1.4.0: los mods pueden añadir términos (datos/glosario.json)
	for t in _datos._leer("glosario").get("terminos", []):
		fuente = t.get(idioma) or t.get("es") or {}
		base = t.get("es") or {}
		e = {"id": t.get("id", "")}
		for campo, nombres in CAMPOS.items():
			e[campo] = next((fuente[n] for n in nombres if fuente.get(n)), "") or next((base[n] for n in nombres if base.get(n)), "")
		if e["termino"]:
			out.append(e)
	import unicodedata

	def clave(e):
		return "".join(c for c in unicodedata.normalize("NFD", e["termino"].lower()) if unicodedata.category(c) != "Mn")
	return sorted(out, key=clave)


def buscar(palabra: str) -> list[dict]:
	p = (palabra or "").strip().lower()
	if not p:
		return []
	return [e for e in glosario() if p in e["termino"].lower() or p in e["definicion"].lower()]


# ------------------------------------------------------------------ pistas
def pista(clave: str, **huecos) -> str:
	t = texto(_leer("aprendizaje.json").get("pistas", {}).get(clave, ""))
	try:
		return t.format(**huecos)
	except (KeyError, IndexError, ValueError):
		return t


def aviso_adaptativa(tipo: str) -> str:
	return texto(_leer("aprendizaje.json").get("aviso_adaptativa", {}).get(tipo, ""))


# ------------------------------------------------------------------ ayudas que se retiran
def reglas() -> list[dict]:
	return list(_leer("aprendizaje.json").get("ayudas_retiradas", []))


def _activa(regla: dict, valor) -> bool:
	if "si_igual" in regla:
		return valor == regla["si_igual"]
	if "si_minimo" in regla:
		try:
			return float(valor) >= float(regla["si_minimo"])
		except (TypeError, ValueError):
			return False
	return bool(valor)


def _cumple(regla: dict, resultado: dict) -> bool:
	c = regla.get("condicion")
	if c == "victorias_seguidas":
		return bool(resultado.get("victoria"))
	if c == "bajas_por_partida":
		return int(resultado.get("bajas", 0)) >= int(regla.get("bajas", 8))
	if c == "partidas_sin_caidas":
		return int(resultado.get("caidas", 0)) == 0
	return False


def tras_partida(cfg, resultado: dict) -> list[str]:
	"""Cuenta la partida para cada regla y retira las ayudas que toque. ``resultado``: victoria (bool), bajas y caidas.
	Devuelve los avisos que hay que decir (vacío si la opción está apagada)."""
	if not cfg.obtener("juego.retirar_ayudas", False):
		return []
	d = _leer("aprendizaje.json")
	perfil = cfg.obtener("perfil", {}) or {}
	progreso = dict(perfil.get("progreso_ayudas", {}) or {})
	retiradas = dict(perfil.get("ayudas_retiradas", {}) or {})
	avisos, cambios = [], []
	for r in d.get("ayudas_retiradas", []):
		rid, opcion = r.get("id", r.get("opcion")), r.get("opcion", "")
		valor = cfg.obtener(opcion, None)
		if valor is None or not _activa(r, valor):
			progreso.pop(rid, None)
			continue
		n = int(progreso.get(rid, 0)) + 1 if _cumple(r, resultado) else 0
		progreso[rid] = n
		if n >= int(r.get("partidas", 3)):
			progreso[rid] = 0
			retiradas[opcion] = valor
			cambios.append((opcion, r.get("poner")))
			motivo = texto(d.get("motivos", {}).get(r.get("condicion"), "")).format(n=n, b=r.get("bajas", 0))
			avisos.append(texto(d.get("aviso_retirada", "")).format(motivo=motivo, ayuda=texto(r.get("nombre", opcion))))
	perfil["progreso_ayudas"] = progreso
	perfil["ayudas_retiradas"] = retiradas
	cfg.poner("perfil", perfil)
	for opcion, valor in cambios:
		cfg.poner(opcion, valor)
	return avisos


def reactivar(cfg) -> int:
	"""Vuelve a poner las ayudas retiradas como estaban. Devuelve cuántas."""
	perfil = cfg.obtener("perfil", {}) or {}
	retiradas = dict(perfil.get("ayudas_retiradas", {}) or {})
	for opcion, valor in retiradas.items():
		cfg.poner(opcion, valor)
	perfil["ayudas_retiradas"] = {}
	perfil["progreso_ayudas"] = {}
	cfg.poner("perfil", perfil)
	return len(retiradas)


def nombres_retiradas(cfg) -> list[str]:
	retiradas = (cfg.obtener("perfil", {}) or {}).get("ayudas_retiradas", {}) or {}
	por_opcion = {r.get("opcion"): texto(r.get("nombre", "")) for r in reglas()}
	return [por_opcion.get(o, o) for o in retiradas]


# ------------------------------------------------------------------ niveles de ayuda del asistente
def niveles_ayuda() -> list[dict]:
	"""[{"id", "nombre", "descripcion", "valores"}] con los textos en el idioma del juego."""
	return [dict(n, nombre=texto(n.get("nombre", n.get("id", ""))), descripcion=texto(n.get("descripcion", "")))
			for n in _leer("aprendizaje.json").get("niveles_ayuda", [])]


def aplicar_nivel_ayuda(cfg, ident: str) -> int:
	"""Pone los valores de un nivel de ayudas. Devuelve cuántas opciones ha cambiado."""
	nivel = next((n for n in _leer("aprendizaje.json").get("niveles_ayuda", []) if n.get("id") == ident), None)
	if nivel is None:
		return 0
	n = 0
	for clave, v in (nivel.get("valores") or {}).items():
		actual = cfg.obtener(clave, None)
		if actual is None or isinstance(actual, bool) != isinstance(v, bool):
			continue
		if actual != v:
			cfg.poner(clave, v)
			n += 1
	return n
