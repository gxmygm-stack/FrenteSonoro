"""Carga de los datos de juego (data/datos/*.json): armas, clases y vehículos, con sus nombres traducidos.

Los mods de datos van en data/mods/<nombre>/datos/*.json y se ponen encima por identificador.
"""
from __future__ import annotations

import copy
import json

from ..nucleo import registro, rutas
from ..nucleo.cifrado import existe, leer_json
from ..nucleo.i18n import tr

log = registro.log("datos")
_cache: dict = {}
CAMPOS_TRADUCIBLES = ("nombre", "descripcion", "ejercito", "gentilicio")


# 1.4.0: los datos de los sistemas nuevos se mezclan «en profundidad» con los de los mods: un mod añade una habilidad,
# un tipo de obra, un estado del tiempo, los rangos de su ejército o un término del glosario sin repetir lo de serie.
PROFUNDOS = ("comandante", "logistica", "clima", "eventos", "progresion", "reglas", "glosario", "retos", "heridas")


def _mezclar(base, extra):
	"""Mezcla en profundidad: los diccionarios por clave; las listas de diccionarios con «id», por id (el del mod
	cambia o añade); cualquier otro valor del mod sustituye al de serie."""
	if isinstance(base, dict) and isinstance(extra, dict):
		out = dict(base)
		for k, v in extra.items():
			out[k] = _mezclar(base[k], v) if k in base else v
		return out
	if isinstance(base, list) and isinstance(extra, list) and extra and all(isinstance(x, dict) and x.get("id") for x in extra) \
			and all(isinstance(x, dict) for x in base):
		out = list(base)
		for x in extra:
			i = next((n for n, b in enumerate(out) if b.get("id") == x["id"]), None)
			if i is None:
				out.append(x)
			else:
				out[i] = _mezclar(out[i], x)
		return out
	return extra


def _leer(nombre: str) -> dict:
	out = {}
	profundo = nombre in PROFUNDOS
	ruta = rutas.datos() / f"{nombre}.json"
	try:
		out = leer_json(ruta)
	except (OSError, ValueError):
		log.exception("No se pudo leer %s", ruta)
	from ..nucleo import mods as _mods
	for carpeta in _mods.carpetas("datos"):
		r = carpeta / f"{nombre}.json"
		if existe(r):
			try:
				extra = leer_json(r)
				for k, v in extra.items():
					if k in ("_info", "_ayuda"):
						continue
					if profundo:
						out[k] = _mezclar(out[k], v) if k in out else v
					elif isinstance(v, dict) and isinstance(out.get(k), dict):
						mezcla = {**out[k], **v}
						for sub in ("armas", "vehiculos"):           # naciones: se mezclan también sus tablas
							if isinstance(out[k].get(sub), dict) and isinstance(v.get(sub), dict):
								mezcla[sub] = {**out[k][sub], **v[sub]}
						out[k] = mezcla
					else:
						out[k] = v
				log.info("Mod de datos aplicado: %s/%s", carpeta.parent.name, nombre)
			except (OSError, ValueError):
				log.exception("Mod ilegible: %s", r)
	out.pop("_info", None)
	for v in out.values():
		if isinstance(v, dict):
			for c in CAMPOS_TRADUCIBLES:
				if isinstance(v.get(c), str):
					v[c] = tr(v[c])
			for a in v.get("asientos", []):
				if isinstance(a.get("nombre"), str):
					a["nombre"] = tr(a["nombre"])
	return out


def _resolver_copias(ns: dict) -> dict:
	"""Un ejército con «copia» parte de otro y cambia solo lo que diga (sus tablas de armas y vehículos se mezclan)."""
	for _ in range(3):
		for k, v in list(ns.items()):
			if isinstance(v, dict) and v.get("copia") in ns and isinstance(ns[v["copia"]], dict):
				base = copy.deepcopy(ns[v["copia"]])
				base.pop("copia", None)
				nuevo = {**base, **{c: x for c, x in v.items() if c not in ("armas", "vehiculos", "copia")}}
				nuevo["armas"] = {**base.get("armas", {}), **v.get("armas", {})}
				nuevo["vehiculos"] = {**base.get("vehiculos", {}), **v.get("vehiculos", {})}
				ns[k] = nuevo
	return ns


def cargar(forzar: bool = False) -> dict:

	if forzar or not _cache:
		_cache.clear()
		_cache["armas"] = _leer("armas")
		_cache["clases"] = _leer("clases")
		_cache["vehiculos"] = _leer("vehiculos")
		_cache["naciones"] = _resolver_copias(_leer("naciones"))
		_cache["ia"] = _leer("ia")

	return _cache


def armas() -> dict:
	return cargar()["armas"]


def clases() -> dict:
	return cargar()["clases"]


def vehiculos() -> dict:
	return cargar()["vehiculos"]


def arma(id_arma: str) -> dict:
	return armas().get(id_arma, {})


def copia() -> dict:
	return copy.deepcopy(cargar())


ORDEN_CLASES = ("asalto", "reconocimiento", "medico", "ingeniero", "antitanque", "apoyo", "comando")


def orden_clases(id_nacion: str = "") -> list[str]:
	"""Las clases que se pueden elegir: las de serie y las que traigan los mods. Una clase con «naciones» (lista) solo
	la tienen esos ejércitos."""
	out = [c for c in ORDEN_CLASES if c in clases()] + [c for c in clases() if c not in ORDEN_CLASES and isinstance(clases()[c], dict)]
	return [c for c in out if not clases()[c].get("naciones") or id_nacion in clases()[c]["naciones"]]



# ------------------------------------------------------------------ naciones
def ia() -> dict:
	return cargar().get("ia", {})


def perfil_ia(dificultad: str, id_nacion: str = "") -> dict:
	"""Los parámetros de un bot: los del nivel de dificultad («facil», «normal», «dificil», «elite», «personalizado» o
	directamente «recluta»...) con la doctrina de su ejército encima (los números comunes se suman)."""
	d = ia()
	niveles = d.get("dificultad", {})
	nivel = d.get("niveles_juego", {}).get(dificultad, dificultad)
	base = niveles.get(nivel) or niveles.get("regular") or {}
	if "base" in base:                                   # personalizado
		p = dict(niveles.get(base["base"], {}))
		p.update(base.get("cambios", {}))
	else:
		p = dict(base)
	doc = dict(d.get("doctrina", {}).get("generica", {}))
	doc.update(d.get("doctrina", {}).get(id_nacion or "", {}))
	for k, v in doc.items():
		if k in p and isinstance(v, (int, float)) and not isinstance(v, bool) and isinstance(p[k], (int, float)):
			p[k] = p[k] + v
		else:
			p[k] = v
	p["_justicia"] = d.get("justicia", {})
	p["_peloton"] = d.get("peloton", {})
	return p


def naciones() -> dict:

	return cargar().get("naciones", {})


def nacion(id_nacion: str) -> dict:
	return naciones().get(id_nacion or "", {})


def generico(id_arma: str) -> str:
	"""La familia de un arma: «kar98k» -> «fusil». Las genéricas devuelven su propio identificador."""
	return armas().get(id_arma, {}).get("base", id_arma)


def tipo_base(tipo: str) -> str:
	"""La familia de un vehículo: «tiger_i» -> «tanque», «m4_sherman» -> «tanque», «jeep» -> «jeep»."""
	return vehiculos().get(tipo, {}).get("base", tipo)


def modelo(tipo: str) -> str:
	"""El genérico del que sale un vehículo histórico («tiger_i» -> «tanque_pesado»)."""
	d = vehiculos().get(tipo, {})
	return d.get("modelo", d.get("base", tipo))


def variantes_arma(id_generico: str, id_nacion: str) -> list[str]:
	"""Las armas de una nación para una familia: la primera es la de serie. Sin nación, la genérica.
	Una lista vacía en la nación quiere decir que no la tiene."""
	n = nacion(id_nacion)
	if not n:
		return [id_generico] if id_generico in armas() else []
	lista = n.get("armas", {}).get(id_generico)
	if lista is None:
		return [id_generico] if id_generico in armas() else []
	return [a for a in lista if a in armas()]


def arma_de_fecha(id_arma: str, fecha: str = "") -> str:
	"""1.4.11: la variante de un arma para la fecha de la batalla («AAAA-MM-DD»). «variantes_por_fecha» de la ficha dice
	desde qué fecha se usa otra (el M16A1 con cargador de 30 desde 1970). Sin fecha, la de siempre."""
	if not fecha:
		return id_arma
	d = armas().get(id_arma, {})
	# «variantes_antes_de»: hasta esa fecha se usaba otra (los marines, el M14 antes de abril de 1967).
	for hasta, otra in sorted((d.get("variantes_antes_de") or {}).items()):
		if str(fecha) < str(hasta) and otra in armas():
			return otra
	elegida = id_arma
	for desde, otra in sorted((d.get("variantes_por_fecha") or {}).items()):
		if str(fecha) >= str(desde) and otra in armas():
			elegida = otra
	return elegida


def arma_nacional(id_arma: str, id_nacion: str) -> str:
	if not id_nacion or armas().get(id_arma, {}).get("base"):
		return id_arma
	v = variantes_arma(id_arma, id_nacion)
	return v[0] if v else id_arma


def vehiculo_nacional(tipo: str, id_nacion: str, cambios: dict | None = None) -> str:
	"""El vehículo de una nación para un tipo genérico del mapa («tanque» -> «m4_sherman»). Los históricos no cambian."""
	if cambios and tipo in cambios and cambios[tipo] in vehiculos():
		return cambios[tipo]
	if cambios and tipo in cambios and not cambios[tipo]:
		return ""                       # 1.4.8: el mapa o la misión lo quita («tanque": ""), aunque el ejército lo tenga
	if tipo in OPCIONALES:
		t = nacion(id_nacion).get("vehiculos", {}).get(tipo) if id_nacion else None
		return t if t in vehiculos() else ""        # solo los ejércitos que lo tienen
	if not id_nacion or vehiculos().get(tipo, {}).get("nacion"):
		return tipo
	mapa = nacion(id_nacion).get("vehiculos", {})
	if tipo in mapa and not mapa[tipo]:
		return ""                       # ese ejército no tiene ese vehículo: no se pone
	t = mapa.get(tipo)
	return t if t in vehiculos() else tipo


# 1.4.11: papeles que solo tienen algunos ejércitos (la moto con sidecar alemana, la antiaérea ligera de Alemania y
# Estados Unidos, el submarino). El mapa los pone siempre y aquí se quitan a quien no los tenga: no hay un genérico para todos.
OPCIONALES = ("moto", "antiaereo_ligero", "submarino")


def naciones_de_era(era: str) -> list[str]:
	return [k for k, v in naciones().items() if isinstance(v, dict) and v.get("era", "segunda_guerra") == era]


ERAS = {"segunda_guerra": "Segunda Guerra Mundial", "vietnam": "Guerra de Vietnam"}


def eras() -> dict:
	"""Las épocas con ejércitos: las de serie y las que traigan los mods (cada ejército puede decir «era_nombre»)."""
	out = dict(ERAS)
	for n in naciones().values():
		if isinstance(n, dict) and n.get("era") and n["era"] not in out:
			out[n["era"]] = n.get("era_nombre", n["era"])
	return out




def principales(clase: str, id_nacion: str) -> list[str]:
	"""Las armas principales que puede elegir una clase con una nación, ya convertidas a las de esa nación."""
	out = []
	for g in clases().get(clase, {}).get("principales", []):
		for a in variantes_arma(g, id_nacion):
			if a not in out:
				out.append(a)
	return out


def armas_de_clase(clase: str, id_nacion: str, principal: str = "") -> list[str]:
	"""Las armas de las ranuras de una clase para una nación; «principal» sustituye a la de la ranura 1 si está permitida."""
	lista = []
	for g in clases().get(clase, {}).get("armas", []):
		v = variantes_arma(g, id_nacion)
		lista.append(v[0] if v else g)
	if principal and lista and principal in principales(clase, id_nacion):
		lista[0] = principal
	return lista
