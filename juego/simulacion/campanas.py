"""Campañas con historia: misiones encadenadas, narración, personajes, progreso y medallas.

Cada campaña es un archivo de data/campanas (``.json`` en el código fuente, ``.fsd`` protegido en el juego compilado):

	{"formato": 1, "id": "...", "orden": 1, "nombre": {"es": "...", "en": "..."}, "descripcion": {...},
	 "etiqueta": {"es": "China (1937-1945)", "en": "China (1937-1945)"}, "equipo": "A",
	 "personajes": [{"id": "ramos", "nombre": "Sargento Ramos", "voz": "aliado_1", "descripcion": {...}}],
	 "prologo": {...}, "epilogo": {...},
	 "misiones": [ {ficha de misión completa + "capitulo": {...}, "narracion_inicio": {...}, "narracion_fin": {...}} ]}

Los textos pueden ser un diccionario por idioma ({"es": ..., "en": ...}) o un texto en español, que se traduce con el
catálogo. ``etiqueta`` es opcional: es lo que la lista de campañas pone detrás del nombre, donde si falta va el nombre
del ejército. Se usa cuando el nombre del ejército no dice el periodo de la historia (incidencia 10 y PR 11, de
gxmygm-stack: el ejército chino se llamaba «China (1937-1942)» por su equipo, y «Ocho años» llega hasta 1945). La narración grabada, si existe, está en
data/voces/<idioma>/narrador/<campaña>_<n>_inicio.ogg (y _fin, y <campaña>_prologo, <campaña>_epilogo); si no, la lee
la voz del juego.
"""
from __future__ import annotations

from ..nucleo import cifrado, i18n, registro, rutas
from ..nucleo.i18n import tr
from . import generador_misiones

log = registro.log("campanas")
MEDALLAS = {
	"valor": ("Medalla al Valor", "Cumplir una misión de campaña."),
	"fantasma": ("Medalla Fantasma", "Cumplir una misión de sigilo sin que salte la alarma."),
	"intocable": ("Cruz del Intocable", "Cumplir una misión sin caer ni una vez."),
	"tirador": ("Distintivo de Tirador", "Abatir a diez enemigos o más en una misión."),
	"campana": ("Estrella de Campaña", "Terminar una campaña entera."),
}


def texto(v) -> str:
	"""Un texto de campaña en el idioma del juego."""
	if isinstance(v, dict):
		return i18n.de_dict(v)
	return tr(v) if isinstance(v, str) else ""


def carpeta():
	return rutas.data() / "campanas"


def listar() -> list[dict]:
	from ..nucleo import mods
	out = []
	rutas_c = list(cifrado.buscar(carpeta())) if carpeta().is_dir() else []
	for c_mod in mods.carpetas("campanas"):
		rutas_c += list(cifrado.buscar(c_mod))
	for r in rutas_c:

		try:
			c = cifrado.leer_json(r)
		except (OSError, ValueError):
			log.warning("Campaña ilegible: %s", r, exc_info=True)
			continue
		if not isinstance(c, dict) or not c.get("misiones"):
			continue
		for i, m in enumerate(c["misiones"]):
			m.setdefault("id", f"{c.get('id', r.stem)}_{i + 1}")
			m["_campana"] = c.get("id", r.stem)
			m["_indice"] = i
			m["nombre"] = texto(m.get("nombre", ""))
			if m.get("briefing"):
				m["briefing"] = texto(m["briefing"])
			for o in m.get("objetivos", []):
				if isinstance(o.get("nombre_objetivo"), dict):
					o["nombre_objetivo"] = texto(o["nombre_objetivo"])
		out.append(c)
	out.sort(key=lambda c: (c.get("orden", 50), texto(c.get("nombre", ""))))
	return out


def validar(c: dict) -> list[str]:
	errores = []
	if not c.get("id"):
		errores.append(tr("La campaña no tiene identificador."))
	for i, m in enumerate(c.get("misiones", [])):
		for e in generador_misiones.validar(m):
			errores.append(tr("Misión {n}: {e}").format(n=i + 1, e=e))
	return errores


def progreso(cfg, cid: str) -> int:
	"""Cuántas misiones de la campaña están cumplidas (la siguiente es la que se puede jugar)."""
	return int((cfg.obtener("perfil", {}) or {}).get("campanas", {}).get(cid, 0))


def completar(cfg, cid: str, indice: int, total: int) -> bool:
	"""Apunta una misión cumplida. Devuelve True si con ella se termina la campaña."""
	p = cfg.obtener("perfil", {}) or {}
	c = dict(p.get("campanas", {}))
	c[cid] = max(int(c.get(cid, 0)), indice + 1)
	p["campanas"] = c
	cfg.poner("perfil", p)
	return c[cid] >= total


def clave_narracion(cid: str, indice: int | None, parte: str) -> str:
	return f"{cid}_{parte}" if indice is None else f"{cid}_{indice + 1}_{parte}"


def dar_medallas(cfg, ganadas: list[str]) -> list[str]:
	"""Suma las medallas al perfil y devuelve las que se han ganado por primera vez."""
	p = cfg.obtener("perfil", {}) or {}
	med = dict(p.get("medallas", {}))
	nuevas = []
	for m in ganadas:
		if not med.get(m):
			nuevas.append(m)
		med[m] = int(med.get(m, 0)) + 1
	p["medallas"] = med
	cfg.poner("perfil", p)
	return nuevas
