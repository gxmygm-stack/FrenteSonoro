"""Mando, logística, destrucción, clima y eventos de la ronda (1.4.0): lo que se suma a la simulación desde un solo punto.

``Simulacion`` crea un ``Frente`` al arrancar y lo llama en cuatro sitios: cada paso (``paso``), con las acciones que no
conoce (``accion``), al listar dónde aparecer (``puntos_aparicion``) y al aparecer (``filtrar_aparicion``). Todo lo demás
lo descubre leyendo los eventos que la propia simulación emite (explosiones, muertes, vehículos destruidos): así no hace
falta tocar armas, entidades ni bots.

Sistemas:
- ``comandante.Mando``: comandante por radio con habilidades de coste y recarga (también los bots comandantes).
- ``logistica.Logistica``: puntos de reunión, camiones, puestos avanzados, obras en puntos fijos, bengala y detector.
- ``destruccion.Destruccion``: paredes y muros que se rompen con explosivos o cañón.
- ``clima.Clima``: tiempo que cambia durante la partida, con parte por radio.
- campeón de la ronda y secretos del mapa (aquí mismo).
- refuerzo de las operaciones encadenadas (``operaciones.Refuerzo``).

Todos los eventos nuevos llevan datos, no frases: el cliente (``juego/interfaz/frente_cliente.py``) los convierte en voz.
Los que solo son para un equipo se mandan uno por jugador humano con ``para`` (así funcionan igual en red).
"""
from __future__ import annotations

import math

from ..nucleo import registro
from . import datos

log = registro.log("frente")

MODOS_MANDO = ("conquista", "equipos")       # el comandante, la logística y los puntos de reunión: no en misiones ni entrenamiento


def ajustes(nombre: str) -> dict:
	"""data/datos/<nombre>.json (comandante, logistica, clima, eventos), con los mods encima. En caché."""
	cache = _CACHE
	if nombre not in cache:
		try:
			cache[nombre] = datos._leer(nombre)
		except Exception:
			log.exception("No se pudo leer %s.json", nombre)
			cache[nombre] = {}
	return cache[nombre]


_CACHE: dict = {}


class Frente:
	def __init__(self, sim):
		from . import clima, comandante, destruccion, logistica
		self.sim = sim
		_CACHE.clear()                                # los datos se releen en cada partida (por si cambian los mods)
		o = sim.opciones
		# Opciones de la partida (el cliente local puede cambiarlas con «configurar» desde las opciones del jugador).
		self.op = {"comandante": True, "comandante_bots": True, "logistica": True, "destruccion": True, "clima_dinamico": "mapa",
				   "campeon": True, "secretos": True}
		for k in list(self.op):
			if "frente_" + k in o:
				self.op[k] = o["frente_" + k]
		try:
			sim.mapa.guardar_original()
		except Exception:
			log.exception("No se pudo guardar el estado original del mapa")
		self._lista = None
		self._idx = 0
		self.rachas: dict = {}
		self.campeones: set = set()
		self.secretos_hallados: dict = {}             # id de soldado -> {id de secreto}
		self.bajas_equipo = {"A": 0, "B": 0}          # caídos de cada bando en esta partida (para las operaciones)
		self.vehiculos_perdidos = {"A": 0, "B": 0}
		self.refuerzo = None
		self.mando = comandante.Mando(self)
		self.logistica = logistica.Logistica(self)
		self.destruccion = destruccion.Destruccion(self)
		self.clima = clima.Clima(self)
		self._iniciado = False

	# ------------------------------------------------------------------ utilidades
	@property
	def modo_id(self) -> str:
		return str(getattr(self.sim.modo, "id", "") or "")

	def con_mando(self) -> bool:
		"""El comandante, los camiones y los puntos de reunión solo en Conquista y Combate por equipos."""
		return self.modo_id in MODOS_MANDO

	def humanos(self, equipo: str | None = None) -> list:
		return [s for s in self.sim.soldados.values() if not s.es_bot and (equipo is None or s.equipo == equipo)]

	def a_equipo(self, equipo: str, tipo: str, **d) -> None:
		"""Un evento para cada jugador humano de un equipo (como un mensaje de radio de equipo)."""
		for s in self.humanos(equipo):
			self.sim.evento(tipo, para=s.id, **d)

	def a_todos(self, tipo: str, **d) -> None:
		for s in self.humanos():
			self.sim.evento(tipo, para=s.id, **d)

	def configurar(self, opciones: dict) -> None:
		"""El juego sin conexión pasa aquí las opciones del jugador (Opciones, Mando, logística y clima)."""
		for k, v in (opciones or {}).items():
			if k in self.op:
				self.op[k] = v
		self.clima.configurar()

	# ------------------------------------------------------------------ enganches con la simulación
	def _asegurar(self) -> None:
		"""Lo que necesita saber el modo de juego se prepara en el primer paso (o en la primera acción)."""
		if not self._iniciado:
			self._iniciado = True
			self.logistica.iniciar()
			self.clima.iniciar()

	def paso(self, dt: float) -> None:
		sim = self.sim
		self._asegurar()
		sim.mapa.t_humo = sim.t
		self._leer_eventos()
		for sistema in (self.mando, self.logistica, self.destruccion, self.clima):
			try:
				sistema.paso(dt)
			except Exception:
				log.exception("Fallo en %s", type(sistema).__name__)
		if self.refuerzo is not None:
			try:
				self.refuerzo.paso(dt)
			except Exception:
				log.exception("Fallo en el refuerzo de la operación")
		if sim.ticks % 30 == 0 and self.op.get("secretos", True):
			self._secretos()

	def accion(self, s, nombre: str, partes: list) -> bool:
		"""Las acciones nuevas de la 1.4.0. Devuelve True si era una de ellas."""
		self._asegurar()
		if nombre.startswith("cmd"):
			self.mando.accion(s, nombre, partes)
			return True
		if nombre in ("reunion", "construir", "bengala", "detector", "logistica"):
			self.logistica.accion(s, nombre, partes)
			return True
		if nombre == "parte_meteo":
			self.clima.parte(s)
			return True
		return False

	def puntos_aparicion(self, equipo: str) -> list[dict]:
		try:
			return self.logistica.puntos_aparicion(equipo)
		except Exception:
			log.exception("Fallo al listar los puntos de aparición nuevos")
			return []

	def filtrar_aparicion(self, s, elegido: dict, puntos: list) -> dict | None:
		"""Antes de aparecer: un punto de reunión de otra escuadra se cambia por otro punto; el de la propia escuadra
		espera a la siguiente oleada (devuelve None: ahora no aparece)."""
		try:
			return self.logistica.filtrar_aparicion(s, elegido, puntos)
		except Exception:
			log.exception("Fallo al filtrar la aparición")
			return elegido

	# ------------------------------------------------------------------ eventos de la simulación
	def _leer_eventos(self) -> None:
		ev = self.sim.eventos
		if ev is not self._lista:
			self._lista = ev
			self._idx = 0
		nuevos = ev[self._idx:]
		self._idx = len(ev)
		for e in nuevos:
			t = e.get("tipo")
			try:
				if t == "explosion":
					self.destruccion.explosion(e)
				elif t == "muerte":
					self._muerte(e)
				elif t == "vehiculo_destruido":
					eq = e.get("equipo")
					if eq in self.vehiculos_perdidos:
						self.vehiculos_perdidos[eq] += 1
				elif t == "aparicion":
					self.logistica.al_aparecer(e.get("quien"), float(e.get("t", 0)))
				elif t == "vehiculo_entrar":
					self.logistica.al_subir(e)
			except Exception:
				log.exception("Fallo al leer el evento %s", t)

	def _muerte(self, e: dict) -> None:
		sim = self.sim
		v = sim.soldados.get(e.get("victima"))
		a = sim.soldados.get(e.get("asesino")) if e.get("asesino") is not None else None
		if v is not None and v.equipo in self.bajas_equipo:
			self.bajas_equipo[v.equipo] += 1
		if not self.op.get("campeon", True) or v is None:
			return
		cfg = ajustes("eventos").get("campeon", {})
		racha_min = int(cfg.get("racha", 5))
		racha_v = self.rachas.pop(v.id, 0)
		if a is not None and a.equipo != v.equipo and a.id != v.id:
			if racha_v >= racha_min:
				# Han abatido al campeón: recompensa para quien lo consiga.
				a.puntos += int(cfg.get("recompensa", 5))
				self.campeones.discard(v.id)
				self.a_todos("campeon_abatido", victima=v.id, victima_nombre=v.nombre, asesino=a.id, asesino_nombre=a.nombre,
							 equipo=v.equipo, racha=racha_v, recompensa=int(cfg.get("recompensa", 5)))
			r = self.rachas.get(a.id, 0) + 1
			self.rachas[a.id] = r
			cada = max(1, int(cfg.get("anunciar_cada", 3)))
			if r == racha_min or (r > racha_min and (r - racha_min) % cada == 0):
				self.campeones.add(a.id)
				self.a_todos("campeon", quien=a.id, nombre=a.nombre, equipo=a.equipo, racha=r)
		else:
			self.campeones.discard(v.id)

	# ------------------------------------------------------------------ secretos del mapa
	def _secretos(self) -> None:
		sim = self.sim
		secretos = getattr(sim.mapa, "secretos", None)
		if not secretos or self.modo_id == "entrenamiento":
			return
		cfg = ajustes("eventos").get("secretos", {})
		for s in self.humanos():
			if not s.vivo or s.vehiculo is not None:
				continue
			hallados = self.secretos_hallados.setdefault(s.id, set())
			for sec in secretos:
				if sec["id"] in hallados:
					continue
				radio = float(cfg.get("radio_documento", 3.0) if sec.get("tipo") == "documento" else cfg.get("radio_lugar", 10.0))
				if math.hypot(sec["pos"][0] - s.pos[0], sec["pos"][1] - s.pos[1]) < radio and abs(sec["pos"][2] - s.pos[2]) < 3.5:
					hallados.add(sec["id"])
					s.puntos += int(cfg.get("puntos", 3))
					sim.evento("secreto", para=s.id, id=sec["id"], mapa=sim.mapa.id, clase=sec.get("tipo", "lugar"), nombre=sec.get("nombre", ""),
							   texto=sec.get("texto", ""), pos=list(sec["pos"]), total=len(secretos), hallados=len(hallados),
							   sonido=sec.get("sonido", ""))

	# ------------------------------------------------------------------ resumen para las operaciones
	def resumen(self) -> dict:
		sim = self.sim
		return {"ganador": sim.ganador, "tickets": dict(sim.tickets), "bajas": dict(self.bajas_equipo), "vehiculos_perdidos": dict(self.vehiculos_perdidos),
				"banderas": {eq: sum(1 for b in sim.banderas if b["dueño"] == eq) for eq in ("A", "B")}, "t": round(sim.t)}
