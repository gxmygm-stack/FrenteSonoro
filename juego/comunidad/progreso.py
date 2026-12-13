"""Estadísticas, experiencia, rangos por ejército, insignias, clanes, campeón de la ronda y eventos de la comunidad.

- La experiencia sale de los eventos de la simulación: bajas, capturas, curar, reparar, abastecer, arrastrar heridos,
  reanimar, victorias. Da rangos históricos por ejército e insignias: nunca ventajas (progresión horizontal).
- ``Registro`` guarda las estadísticas por jugador (y suma las de su clan) en un JSON: el servidor en
  data/servidor/estadisticas.json y el juego sin conexión en data/config/progreso.json (perfil local).
- ``Contador`` escucha los eventos de una partida, lleva las rachas (campeón) y al final lo pasa al registro.
- Eventos de la comunidad (data/datos/eventos.json): fines de semana de puntos dobles, aniversarios con su batalla.
- Variantes de época de las armas (data/datos/progresion.json, «variantes»): solo cambian el nombre que se oye.
"""
from __future__ import annotations

import copy
import datetime
import json
import os
import threading

from ..nucleo import cifrado, i18n, registro, rutas
from ..nucleo.i18n import tr

log = registro.log("progreso")
CONTADORES = ("partidas", "victorias", "derrotas", "bajas", "muertes", "capturas", "curas", "reparaciones", "abastecimientos", "arrastres",
			  "reanimaciones", "experiencia", "puntos", "mejor_racha", "campeonatos", "campeones_abatidos", "minutos")
_cache: dict = {}


def _leer_datos(nombre: str) -> dict:
	if nombre not in _cache:
		try:
			from ..simulacion import datos as _datos         # 1.4.0: con lo que añadan los mods (rangos, eventos)
			_cache[nombre] = _datos._leer(nombre.removesuffix(".json"))
		except Exception:
			log.warning("No se pudo leer %s", nombre, exc_info=True)
			_cache[nombre] = {}
	return _cache[nombre]


def config_progresion() -> dict:
	return _leer_datos("progresion.json")


def texto(v) -> str:
	if isinstance(v, dict):
		return v.get(i18n.actual()) or v.get("es") or next(iter(v.values()), "")
	return str(v or "")


# ====================================================================== rangos e insignias
def indice_rango(xp: float) -> int:
	umbrales = config_progresion().get("umbrales", [0])
	i = 0
	for n, u in enumerate(umbrales):
		if xp >= u:
			i = n
	return i


def nombre_rango(xp: float, nacion: str = "") -> str:
	r = config_progresion().get("rangos", {})
	lista = r.get(nacion) or r.get("generico") or ["Soldado"]
	return tr(lista[min(indice_rango(xp), len(lista) - 1)])


def siguiente_rango(xp: float) -> int | None:
	"""Experiencia que falta para el siguiente rango (None si ya está en el último)."""
	umbrales = config_progresion().get("umbrales", [0])
	for u in umbrales:
		if xp < u:
			return int(u - xp)
	return None


def insignias_de(est: dict) -> list[dict]:
	return [i for i in config_progresion().get("insignias", []) if est.get(i.get("contador"), 0) >= i.get("minimo", 1)]


def variantes_desbloqueadas(est: dict) -> dict:
	"""arma -> [variantes que ya puedes elegir] según tu mejor rango."""
	mejor = max([indice_rango(x) for x in (est.get("por_nacion") or {}).values()] + [indice_rango(est.get("experiencia", 0))])
	out = {}
	for arma, vs in config_progresion().get("variantes", {}).items():
		ok = [v for v in vs if int(v.get("rango", 0)) <= mejor]
		if ok:
			out[arma] = ok
	return out


def aplicar_variantes(elegidas: dict) -> dict:
	"""Pone en memoria los nombres de época elegidos (arma -> id de variante). Devuelve lo que había para deshacerlo.
	Solo cambia el nombre que se oye: el rendimiento del arma es el mismo."""
	from ..simulacion import datos
	previo = {}
	todas = config_progresion().get("variantes", {})
	for arma, vid in (elegidas or {}).items():
		v = next((x for x in todas.get(arma, []) if x.get("id") == vid), None)
		ficha = datos.armas().get(arma)
		if v and ficha is not None:
			previo[arma] = ficha.get("nombre")
			ficha["nombre"] = tr(v["nombre"])
	return previo


def deshacer_variantes(previo: dict) -> None:
	from ..simulacion import datos
	for arma, nombre in (previo or {}).items():
		if arma in datos.armas() and nombre is not None:
			datos.armas()[arma]["nombre"] = nombre


# ====================================================================== eventos de la comunidad
def eventos_activos(hoy: datetime.date | None = None) -> list[dict]:
	hoy = hoy or datetime.date.today()
	d = _leer_datos("eventos.json")
	out = []
	for e in d.get("eventos", []):
		try:
			if e.get("desde") and hoy < datetime.date.fromisoformat(e["desde"]):
				continue
			if e.get("hasta") and hoy > datetime.date.fromisoformat(e["hasta"]):
				continue
		except ValueError:
			continue
		if "dias_semana" in e and hoy.weekday() not in e["dias_semana"]:
			continue
		if "fecha" in e and hoy.strftime("%m-%d") != e["fecha"]:
			continue
		out.append(e)
	return out


def multiplicador(hoy=None) -> float:
	m = 1.0
	for e in eventos_activos(hoy):
		m = max(m, float(e.get("multiplicador", 1.0)))
	return m


def mapas_destacados(hoy=None) -> list[str]:
	return [e["mapa"] for e in eventos_activos(hoy) if e.get("mapa")]


def texto_eventos(hoy=None) -> str:
	ev = eventos_activos(hoy)
	if not ev:
		return ""
	return tr("Eventos de hoy: {e}.").format(e=", ".join(texto(e.get("nombre")) for e in ev))


def config_campeon() -> dict:
	"""Los ajustes del campeón (data/datos/eventos.json). Las rachas y sus anuncios los lleva la simulación
	(juego/simulacion/frente.py); aquí solo se usa la experiencia extra por abatirle."""
	return _leer_datos("eventos.json").get("campeon", {}) or {}


# ====================================================================== registro persistente
class Registro:
	"""Estadísticas por jugador y por clan en un JSON. Seguro entre hilos; escritura atómica."""

	def __init__(self, ruta=None):
		self.ruta = ruta
		self._candado = threading.RLock()
		self.datos = {"jugadores": {}, "clanes": {}}
		if ruta is not None:
			try:
				d = cifrado.leer_json(ruta)
				if isinstance(d, dict):
					self.datos["jugadores"] = dict(d.get("jugadores", {}))
					self.datos["clanes"] = dict(d.get("clanes", {}))
			except FileNotFoundError:
				pass
			except (OSError, ValueError):
				log.warning("Estadísticas ilegibles en %s; se empieza de cero", ruta, exc_info=True)

	@staticmethod
	def local():
		return Registro(rutas.config() / "progreso.json")

	@staticmethod
	def servidor():
		return Registro(rutas.data() / "servidor" / "estadisticas.json")

	def jugador(self, nombre: str) -> dict:
		with self._candado:
			j = self.datos["jugadores"].setdefault(nombre, {})
			for c in CONTADORES:
				j.setdefault(c, 0)
			j.setdefault("por_nacion", {})
			j.setdefault("clan", "")
			return j

	def sumar(self, nombre: str, cambios: dict, clan: str = "", nacion: str = "") -> dict:
		"""Suma los contadores de una partida. Devuelve las insignias nuevas."""
		with self._candado:
			j = self.jugador(nombre)
			antes = {i["id"] for i in insignias_de(j)}
			for k, v in cambios.items():
				if k == "mejor_racha":
					j[k] = max(j.get(k, 0), v)
				elif k in CONTADORES:
					j[k] = j.get(k, 0) + v
			if nacion and cambios.get("experiencia"):
				j["por_nacion"][nacion] = j["por_nacion"].get(nacion, 0) + cambios["experiencia"]
			if clan:
				j["clan"] = clan
				c = self.datos["clanes"].setdefault(clan, {k: 0 for k in CONTADORES})
				c.setdefault("miembros", [])
				if nombre not in c["miembros"]:
					c["miembros"].append(nombre)
				for k, v in cambios.items():
					if k in CONTADORES and k != "mejor_racha":
						c[k] = c.get(k, 0) + v
			return [i for i in insignias_de(j) if i["id"] not in antes]

	def clasificacion(self, orden: str = "experiencia", clanes: bool = False, maximo: int = 50) -> list[dict]:
		with self._candado:
			fuente = self.datos["clanes"] if clanes else self.datos["jugadores"]
			lista = [dict(v, nombre=k) for k, v in fuente.items()]
		lista.sort(key=lambda x: -float(x.get(orden, 0) or 0))
		return [{k: v for k, v in x.items() if k != "miembros"} | ({"miembros": len(x.get("miembros", []))} if clanes else {}) for x in lista[:maximo]]

	def guardar(self) -> None:
		if self.ruta is None:
			return
		with self._candado:
			d = copy.deepcopy(self.datos)
		try:
			self.ruta.parent.mkdir(parents=True, exist_ok=True)
			cifrado.escribir_json(self.ruta, d)
		except OSError:
			log.exception("No se pudieron guardar las estadísticas")


def describir(est: dict, nacion: str = "") -> list[str]:
	"""Líneas habladas con las estadísticas de un jugador (para listas y diálogos)."""
	xp = est.get("experiencia", 0)
	lineas = [tr("{n}: {r}, {x} de experiencia.").format(n=est.get("nombre", ""), r=nombre_rango(xp, nacion), x=int(xp))]
	falta = siguiente_rango(xp)
	if falta:
		lineas.append(tr("Faltan {n} de experiencia para el siguiente rango.").format(n=falta))
	if est.get("clan"):
		lineas.append(tr("Clan: {c}.").format(c=est["clan"]))
	lineas.append(tr("{p} partidas, {v} victorias, {d} derrotas.").format(p=est.get("partidas", 0), v=est.get("victorias", 0), d=est.get("derrotas", 0)))
	lineas.append(tr("{b} bajas, {m} muertes, {c} banderas capturadas, mejor racha {r}.").format(
		b=est.get("bajas", 0), m=est.get("muertes", 0), c=est.get("capturas", 0), r=est.get("mejor_racha", 0)))
	lineas.append(tr("Apoyo: {c} curas, {r} reparaciones, {a} abastecimientos, {h} heridos arrastrados, {re} reanimaciones.").format(
		c=est.get("curas", 0), r=est.get("reparaciones", 0), a=est.get("abastecimientos", 0), h=est.get("arrastres", 0), re=est.get("reanimaciones", 0)))
	for nac, x in sorted((est.get("por_nacion") or {}).items(), key=lambda kv: -kv[1]):
		lineas.append(tr("Con {e}: {r}, {x} de experiencia.").format(e=_nombre_nacion(nac), r=nombre_rango(x, nac), x=int(x)))
	ins = insignias_de(est)
	lineas.append(tr("Insignias: {i}.").format(i=", ".join(texto(i["nombre"]) for i in ins)) if ins else tr("Todavía no tienes insignias."))
	return lineas


def _nombre_nacion(n: str) -> str:
	try:
		from ..simulacion import datos
		return datos.nacion(n).get("nombre", n) or n
	except Exception:
		return n


# ====================================================================== contador de una partida
class Contador:
	"""Escucha los eventos crudos de la simulación (todos, sin filtrar) y lleva la cuenta de cada persona.

	- ``humanos``: función que devuelve {id de soldado: (nombre, clan)} de quienes cuentan (en local, el jugador; en
	  el servidor, las personas conectadas). Los bots solo cuentan para las rachas.
	- ``anunciar(texto, equipo=None)``: el mejor soldado de la ronda, por radio (solo lo usa el servidor).
	Las rachas y el campeón los anuncia la simulación (eventos «campeon» y «campeon_abatido»); aquí se cuentan.
	"""

	def __init__(self, sim, humanos, anunciar=None, multiplicador_xp: float | None = None):
		self.sim = sim
		self.humanos = humanos
		self.anunciar = anunciar or (lambda texto, equipo=None: None)
		self.mult = multiplicador(None) if multiplicador_xp is None else multiplicador_xp
		self.xp_tabla = config_progresion().get("experiencia", {})
		self.cuentas: dict[int, dict] = {}
		self.rachas: dict[int, int] = {}
		self._curador: dict[int, int] = {}
		self._campeones: set = set()
		self.cerrado = False
		self.recompensa_xp = float(config_campeon().get("recompensa_experiencia", 50))

	def _c(self, sid) -> dict | None:
		if sid is None or sid not in self.humanos():
			return None
		return self.cuentas.setdefault(sid, {k: 0 for k in CONTADORES})

	def _xp(self, c: dict | None, clave: str, n: float = 1.0) -> None:
		if c is not None:
			c["experiencia"] += float(self.xp_tabla.get(clave, 0)) * n * self.mult

	def _nombre(self, sid) -> str:
		s = self.sim.soldados.get(sid)
		return s.nombre if s else ""

	def eventos(self, lista: list[dict]) -> None:
		for e in lista:
			try:
				self._evento(e)
			except Exception:
				log.debug("Fallo al contar el evento %s", e.get("tipo"), exc_info=True)

	def _evento(self, e: dict) -> None:
		t = e.get("tipo")
		if t == "muerte":
			v, a = e.get("victima"), e.get("asesino")
			cv = self._c(v)
			if cv is not None:
				cv["muertes"] += 1
			self.rachas.pop(v, 0)
			sa = self.sim.soldados.get(a) if a is not None else None
			sv = self.sim.soldados.get(v)
			if sa is not None and sv is not None and sa.equipo != sv.equipo:
				ca = self._c(a)
				r = self.rachas.get(a, 0) + 1
				self.rachas[a] = r
				if ca is not None:
					ca["bajas"] += 1
					self._xp(ca, "baja")
					ca["mejor_racha"] = max(ca["mejor_racha"], r)
		elif t == "campeon":
			q = e.get("quien")
			if q not in self._campeones:
				self._campeones.add(q)
				c = self._c(q)
				if c is not None:
					c["campeonatos"] += 1
		elif t == "campeon_abatido":
			c = self._c(e.get("asesino"))
			if c is not None:
				c["campeones_abatidos"] += 1
				c["experiencia"] += self.recompensa_xp * self.mult
		elif t == "curar":
			c = self._c(e.get("quien"))
			if e.get("objetivo") is not None:
				self._curador[e["objetivo"]] = e.get("quien")
			if c is not None and e.get("objetivo") != e.get("quien"):
				c["curas"] += 1
				self._xp(c, "curar")
		elif t == "reanimado":
			c = self._c(self._curador.get(e.get("quien")))
			if c is not None:
				c["reanimaciones"] += 1
				self._xp(c, "reanimar")
		elif t == "reparar":
			c = self._c(e.get("quien"))
			if c is not None:
				c["reparaciones"] += 1
				self._xp(c, "reparar")
		elif t == "municion":
			if e.get("objetivo") is not None and e.get("objetivo") != e.get("quien"):
				c = self._c(e.get("quien"))
				if c is not None:
					c["abastecimientos"] += 1
					self._xp(c, "abastecer")
		elif t == "arrastre" and e.get("estado") == "agarra":
			c = self._c(e.get("quien"))
			if c is not None:
				c["arrastres"] += 1
				self._xp(c, "arrastre")
		elif t == "bandera" and e.get("estado") == "capturada":
			for q in e.get("quienes", []) or []:
				c = self._c(q)
				if c is not None:
					c["capturas"] += 1
					self._xp(c, "captura")
		elif t == "objetivo_cumplido" or t == "objetivo":
			for sid in self.humanos():
				s = self.sim.soldados.get(sid)
				if s is not None and s.equipo == e.get("equipo", s.equipo):
					self._xp(self._c(sid), "objetivo")

	def terminar(self, ganador: str, minutos: float) -> tuple[dict, str | None]:
		"""Cierra la partida: partidas, victorias, derrotas, puntos y minutos. Devuelve las cuentas y el campeón (nombre)."""
		if self.cerrado:
			return self.cuentas, None
		self.cerrado = True
		for sid in self.humanos():
			c = self._c(sid)
			s = self.sim.soldados.get(sid)
			if c is None or s is None:
				continue
			c["partidas"] += 1
			c["minutos"] += int(round(minutos))
			c["puntos"] += int(getattr(s, "puntos", 0))
			self._xp(c, "partida")
			if ganador:
				if s.equipo == ganador:
					c["victorias"] += 1
					self._xp(c, "victoria")
				else:
					c["derrotas"] += 1
		# El mejor soldado de la ronda: quien más puntos ha hecho (persona o bot).
		todos = [s for s in self.sim.soldados.values() if getattr(s, "puntos", 0) > 0]
		campeon = None
		if todos:
			mejor = max(todos, key=lambda s: (s.puntos, s.bajas))
			campeon = mejor.nombre
			self.anunciar(tr("Mejor soldado de la ronda: {n}, con {p} puntos y {b} bajas.").format(n=mejor.nombre, p=mejor.puntos, b=mejor.bajas))
		for c in self.cuentas.values():
			c["experiencia"] = int(round(c["experiencia"]))
		return self.cuentas, campeon


def nacion_de(sim, equipo: str) -> str:
	try:
		return sim.nacion(equipo)
	except Exception:
		return ""


def guardar_atomico(ruta, datos: dict) -> None:
	"""Para los JSON del servidor (sin cifrar): temporal y os.replace."""
	tmp = str(ruta) + ".tmp"
	with open(tmp, "w", encoding="utf-8") as f:
		json.dump(datos, f, ensure_ascii=False, indent=1)
	os.replace(tmp, ruta)
