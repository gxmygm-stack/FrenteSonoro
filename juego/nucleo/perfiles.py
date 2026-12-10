"""Perfiles de jugador (data/datos/perfiles.json): un conjunto de opciones para cada tipo de persona.

Al aplicar un perfil se ponen sus valores encima de las opciones actuales; nunca se tocan el idioma, el nombre, la red,
las actualizaciones, las estadísticas ni las teclas y botones reasignados. Cambiar una opción suelta después deja el
perfil como «personalizado» (lo hace el menú de Opciones).
"""
from __future__ import annotations

from . import registro, rutas
from .cifrado import leer_json
from .i18n import tr

log = registro.log("perfiles")
APLICANDO = False                     # mientras se aplica un perfil, sus cambios no lo convierten en «personalizado»
INTOCABLES = ("general.idioma", "general.nombre_jugador", "general.comprobar_actualizaciones", "general.fuente_actualizaciones",
			  "general.url_actualizaciones", "teclas", "mando.asignacion", "perfil")


def _leer() -> dict:
	try:
		d = leer_json(rutas.datos() / "perfiles.json")
		return d if isinstance(d, dict) else {}
	except (OSError, ValueError):
		log.warning("No se pudo leer perfiles.json", exc_info=True)
		return {}


def listar() -> list[dict]:
	return [dict(p, nombre=tr(p.get("nombre", p["id"])), descripcion=tr(p.get("descripcion", ""))) for p in _leer().get("perfiles", [])]


def complementos() -> list[dict]:
	return [dict(c, nombre=tr(c.get("nombre", c["id"])), descripcion=tr(c.get("descripcion", ""))) for c in _leer().get("complementos", [])]


def aplicar(cfg, ident: str, extras: list[str] | None = None) -> int:
	"""Aplica un perfil (y sus complementos) a la configuración. Devuelve cuántas opciones ha cambiado."""
	datos = _leer()
	perfil = next((p for p in datos.get("perfiles", []) if p["id"] == ident), None)
	if perfil is None:
		return 0
	valores = dict(perfil.get("valores", {}))
	for c in datos.get("complementos", []):
		if c["id"] in (extras or []):
			valores.update(c.get("valores", {}))
	global APLICANDO
	APLICANDO = True
	try:
		n = _poner_valores(cfg, ident, valores)
	finally:
		APLICANDO = False
	cfg.poner("general.perfil_activo", ident)
	return n


def _poner_valores(cfg, ident: str, valores: dict) -> int:
	n = 0
	for clave, v in valores.items():

		if any(clave == x or clave.startswith(x + ".") for x in INTOCABLES):
			continue
		actual = cfg.obtener(clave, None)
		if actual is None:
			log.info("Perfil %s: opción desconocida %s", ident, clave)
			continue
		if isinstance(actual, bool) != isinstance(v, bool):
			continue
		if actual != v:
			cfg.poner(clave, v)
			n += 1
	cfg.poner("general.perfil_activo", ident)
	return n
