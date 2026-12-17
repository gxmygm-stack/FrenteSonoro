"""La simulación autoritativa de una partida: el mismo código en el juego sin conexión y en el servidor dedicado.

- Paso fijo (``PASO`` = 1/30 s). Cada paso: entradas -> bots -> soldados -> vehículos -> armas y proyectiles -> minas
  -> modo de juego (banderas, tickets, objetivos) -> reapariciones -> percepción.
- Nada de sonido, ventana ni teclado aquí: la simulación emite **eventos semánticos** (disparo, impacto, captura...)
  que el cliente convierte en sonido y voz, y que el servidor reparte a cada jugador según lo que puede saber.
- Los clientes mandan intenciones (``Entrada``); la simulación valida movimiento, daño, munición, cadencia, captura,
  tickets y ocupación de asientos.
- Azar con semilla propia: misma semilla y mismas entradas, misma partida. La física realista (1.4.8: balística,
  subsistemas, cráteres, viento) tira de otro generador con semilla, ``rng_fisica``, para no cambiar el azar del resto.
- Las balas son proyectiles de verdad (``balas``, ver armas_sim.paso_balas y balistica.py): vuelan con su velocidad,
  caen, frenan con el aire y se las lleva el viento (``viento``: [rumbo de donde viene, m/s], ver clima.py).
"""
from __future__ import annotations

import math
import random

from ..mundo import geometria as geo
from ..mundo.mapa import NIVEL_MAR, Mapa
from ..mundo.navegacion import Navegacion
from ..nucleo import registro
from ..nucleo.i18n import tr
from . import armas_sim, clima, datos, heridas, pistas, submarinos, vehiculos_fisica
from .entidades import (ALTURA_PECHO, EstadoAsiento, Entrada, Kit, Ranura, Soldado, Vehiculo, distancia, ranuras_de_clase)

log = registro.log("simulacion")
PASO = 1.0 / 30.0
GRAVEDAD = 9.81
VELOCIDADES = {"pie": 3.3, "correr": 5.6, "agachado": 1.7, "tumbado": 0.8, "nadar": 1.4}
REAPARICION_MIN = 6.0
RANGO_VISTA = {"pie": 260.0, "agachado": 170.0, "tumbado": 70.0}
# Lo que se ve y lo que se oye según la hora y el tiempo.
VISTA_HORA = {"dia": 1.0, "atardecer": 0.7, "noche": 0.3}
VISTA_CLIMA = {"despejado": 1.0, "niebla": 0.45, "lluvia": 0.8, "tormenta": 0.65, "viento": 0.95, "nieve": 0.6}
OIDO_CLIMA = {"despejado": 1.0, "niebla": 1.0, "lluvia": 0.8, "tormenta": 0.6, "viento": 0.8, "nieve": 0.85}
RUIDO_POSTURA = {"pie": 15.0, "agachado": 6.0, "tumbado": 3.0}
VEHICULOS_PERMITIDOS = {"todos": None, "sin_aviones": {"caza", "bombardero"}, "sin_blindados": {"tanque", "blindado"},
						"solo_infanteria": {"jeep", "blindado", "tanque", "caza", "bombardero", "lancha", "destructor", "antiaereo", "artilleria", "ametralladora_fija"}}
EQUIPOS = ("A", "B")


def otro(eq: str) -> str:
	return "B" if eq == "A" else "A"


KIT_DURACION = 150.0     # segundos que el equipo de un caído se queda en el suelo (1.4.11, issue 19; antes 45)


class Simulacion:
	def __init__(self, mapa: Mapa, modo=None, opciones: dict | None = None, semilla: int = 1):
		self.mapa = mapa
		self.nav = Navegacion(mapa)
		self.opciones = {"fuego_amigo": False, "dificultad": "normal", "tickets": 200, "tiempo_limite": 0, "daño_jugador": 1.0,
						 "vehiculos": True, "max_minas": 6, "reaparicion": REAPARICION_MIN, "hora": "dia", "clima": "despejado",
						 "permitidos": "todos"}
		self.opciones.update(opciones or {})
		# 1.4.11: la fecha de la batalla («AAAA-MM-DD»): elige variantes de época de las armas (el M16 con cargador de 30
		# desde 1970). De las opciones, o de la ficha del mapa histórico («fecha» o «aniversario»).
		ficha = getattr(mapa, "ficha", None) or {}
		fecha = str(self.opciones.get("fecha") or ficha.get("fecha") or ficha.get("aniversario") or "")
		self.fecha = fecha if len(fecha) >= 10 and fecha[4] == "-" else ""
		self.rng = random.Random(semilla)
		self.t = 0.0
		self.ticks = 0
		self._id = 0
		self.soldados: dict[int, Soldado] = {}
		self.vehiculos: dict[int, Vehiculo] = {}
		self.proyectiles: dict = {}
		self.balas: list = []                            # 1.4.8: balas en vuelo (armas_sim.Bala)
		self.rng_fisica = random.Random((int(semilla) * 2654435761 + 977) & 0xFFFFFFFF)
		self.viento = clima.viento_inicial(self)         # [rumbo de donde viene, m/s]
		self.minas: dict = {}
		self.incendios: list[dict] = []                 # napalm y fuegos: {"pos", "radio", "hasta", "dueño", "arma", "daño"}
		self.tuneles: list[dict] = []                   # entradas de túnel: puntos de aparición ocultos de algunos ejércitos
		self.kits: dict = {}
		self.objetivos: dict = {}
		self.eventos: list[dict] = []
		self.tickets = {"A": int(self.opciones["tickets"]), "B": int(self.opciones["tickets"])}
		self.banderas = [dict(b, progreso=(1.0 if b.get("dueño") == "A" else -1.0 if b.get("dueño") == "B" else 0.0), disputa=False, presentes={"A": 0, "B": 0})
						 for b in mapa.banderas]
		self.detectados: dict = {"A": {}, "B": {}}       # equipo -> {id de soldado o "v<id>": hasta}
		self.terminada = False
		self.ganador = ""
		self.motivo_fin = ""
		self.ia = None
		self.modo = None
		for spec in mapa.vehiculos:
			self.crear_vehiculo(spec)
		self._crear_tuneles()
		self.precalcular_rutas()
		self.frente = None                               # 1.4.0: mando, logística, destrucción, clima y eventos (frente.py)
		try:
			from .frente import Frente
			self.frente = Frente(self)
		except Exception:
			log.exception("No se pudo preparar el mando y la logística")
		if modo is not None:
			self.poner_modo(modo)

	def precalcular_rutas(self) -> None:
		"""Campos de flujo hacia cada bandera, a pie y en vehículo: así los bots no buscan rutas durante la partida."""
		for b in self.mapa.banderas:
			for loc in ("pie", "rueda", "oruga"):
				self.nav.campo(b["pos"], loc)

	# ------------------------------------------------------------------ utilidades
	def nuevo_id(self) -> int:
		self._id += 1
		return self._id

	def evento(self, tipo: str, **d) -> None:
		d["tipo"] = tipo
		d["t"] = round(self.t, 2)
		self.eventos.append(d)

	def sacar_eventos(self) -> list[dict]:
		ev, self.eventos = self.eventos, []
		return ev

	def poner_modo(self, modo) -> None:
		self.modo = modo
		modo.iniciar(self)

	def nombre_equipo(self, eq: str) -> str:
		return self.mapa.equipos.get(eq, {}).get("nombre", eq)

	def nacion(self, eq: str) -> str:
		"""La nación de un equipo («alemania», «eeuu»...) o "" si el mapa no dice ninguna (armas genéricas)."""
		return str(self.mapa.equipos.get(eq, {}).get("nacion", "") or "")

	def nacion_de(self, s) -> str:
		"""La nación de un soldado: la suya si la tiene (escuadras aliadas de otro ejército) o la de su equipo."""
		return str(getattr(s, "nacion", "") or "") or self.nacion(s.equipo)

	def aliados_de(self, eq: str) -> list[dict]:
		"""Las escuadras de otros ejércitos que luchan en un equipo (ficha del mapa: equipos.X.aliados), como
		[{"nacion": "polonia_oeste", "proporcion": 0.35}]. Solo las naciones que existen."""
		out = []
		for a in self.mapa.equipos.get(eq, {}).get("aliados") or []:
			if isinstance(a, dict) and datos.nacion(str(a.get("nacion", ""))):
				out.append(a)
		return out

	# ------------------------------------------------------------------ altas
	def añadir_soldado(self, nombre: str, equipo: str, es_bot: bool = True, clase: str = "asalto", nacion: str = "") -> Soldado:
		s = Soldado(self.nuevo_id(), nombre, equipo, clase, es_bot)
		s.nacion = nacion if nacion and nacion != self.nacion(equipo) else ""
		s.ranuras = ranuras_de_clase(clase, "", self.nacion_de(s), self.fecha)
		s.t_muerte = self.t - 999.0                       # puede aparecer ya
		self.soldados[s.id] = s
		return s

	def quitar_soldado(self, sid: int) -> None:
		s = self.soldados.pop(sid, None)
		if s is not None and s.vehiculo is not None:
			v = self.vehiculos.get(s.vehiculo)
			if v:
				for a in v.asientos:
					if a.ocupante == sid:
						a.ocupante = None

	def crear_vehiculo(self, spec: dict) -> Vehiculo | None:
		tipo = spec.get("tipo")
		eq = spec.get("equipo", "")
		if eq == "bandera":
			eq = ""
		# Los vehículos genéricos del mapa se convierten en los de la nación de su equipo (los de las banderas, en los
		# de quien tenga la bandera más cercana al empezar).
		dueño = eq or self._dueño_cercano(spec.get("pos", [0, 0]))
		if dueño:
			tipo = datos.vehiculo_nacional(tipo, self.nacion(dueño), self.mapa.equipos.get(dueño, {}).get("vehiculos"))
		if not tipo:
			return None
		d = datos.vehiculos().get(tipo)
		if not d:
			log.warning("Vehículo desconocido en el mapa: %s", tipo)
			return None
		if d.get("desde") and self.fecha and self.fecha < str(d["desde"]):
			return None                                 # 1.4.11: aún no existía en la fecha de esta batalla (la R75 desde 1941)

		quitar = VEHICULOS_PERMITIDOS.get(self.opciones.get("permitidos", "todos"))
		if quitar and datos.tipo_base(tipo) in quitar:
			return None
		x, y = spec["pos"][0], spec["pos"][1]
		z = spec["pos"][2] if len(spec["pos"]) > 2 else self.mapa.suelo(x, y)[0]
		v = Vehiculo(self.nuevo_id(), tipo, eq, [float(x), float(y), float(z)], float(spec.get("rumbo", 0.0)))
		v.vida = float(d.get("vida", 100))
		v.origen = dict(spec)
		v.en_suelo = True
		nac = self.nacion(dueño) if dueño else ""
		for a in d.get("asientos", []):
			armas = [datos.arma_nacional(w, d.get("nacion") or nac) for w in a.get("armas", [])]
			v.asientos.append(EstadoAsiento(None, v.rumbo, 8.0 if a.get("indirecto") else 0.0,
											[Ranura(w, int(datos.arma(w).get("cargador", 0)), int(datos.arma(w).get("reserva", 0))) for w in armas]))
		self.vehiculos[v.id] = v
		return v

	def _dueño_cercano(self, pos) -> str:
		if not pos:
			return ""
		bs = [b for b in getattr(self, "banderas", None) or self.mapa.banderas if b.get("dueño") in ("A", "B")]
		if bs:
			b = min(bs, key=lambda b: math.hypot(b["pos"][0] - pos[0], b["pos"][1] - pos[1]))
			if math.hypot(b["pos"][0] - pos[0], b["pos"][1] - pos[1]) < 60:
				return b["dueño"]
		# Bandera neutral: el modelo del ejército cuya base esté más cerca (el vehículo sigue siendo de quien lo coja).
		bases = [(eq, b["pos"]) for eq, b in self.mapa.bases.items() if eq in ("A", "B")]
		if not bases:
			return ""
		return min(bases, key=lambda e: math.hypot(e[1][0] - pos[0], e[1][1] - pos[1]))[0]


	# ------------------------------------------------------------------ aparición
	def puntos_aparicion(self, equipo: str) -> list[dict]:
		"""Dónde puede aparecer un equipo: su base, sus banderas y sus transportes blindados con sitio."""
		out = []
		base = self.mapa.bases.get(equipo)
		if base and base.get("apariciones") and not self._base_perdida(equipo):
			out.append({"id": "base", "nombre": base["nombre"], "pos": base["apariciones"][0]})
		for i, b in enumerate(self.banderas):
			if b["dueño"] == equipo:
				out.append({"id": f"bandera{i}", "nombre": b["nombre"], "pos": [b["pos"][0], b["pos"][1], self.mapa.altura(*b["pos"])]})
		for v in self.vehiculos.values():
			if v.equipo == equipo and not v.destruido and v.datos.get("punto_aparicion") and v.libre() is not None:
				# 1.4.11 (issue 17): el tipo base deja que el tutorial encuentre la lancha en cualquier idioma (en inglés se llama
				# «LCVP "Higgins boat"», sin «lancha», y el tutorial naval aparecía en el portaaviones)
				out.append({"id": f"vehiculo{v.id}", "nombre": tr("{v} aliado").format(v=v.datos.get("nombre", v.tipo)), "pos": list(v.pos),
							"tipo": datos.tipo_base(v.tipo)})
		for i, t in enumerate(self.tuneles):
			if t["equipo"] == equipo and not t.get("destruido"):
				out.append({"id": f"tunel{i}", "nombre": t["nombre"], "pos": list(t["pos"])})
		if getattr(self, "frente", None) is not None:
			out += self.frente.puntos_aparicion(equipo)          # puntos de reunión y puestos avanzados
		return out

	def _crear_tuneles(self) -> None:
		"""Los ejércitos con «tuneles» en su nación (o en su equipo del mapa) tienen entradas ocultas en su mitad del mapa,
		en la selva o junto a sus banderas: aparecen por ellas. Una explosión encima las derrumba."""
		rng = random.Random(int(self.mapa.ficha.get("semilla", 1)) * 31 + 7) if hasattr(self.mapa, "ficha") else random.Random(7)
		T = self.mapa.tamano
		for eq in EQUIPOS:
			info = self.mapa.equipos.get(eq, {})
			n = int(info.get("tuneles", datos.nacion(self.nacion(eq)).get("tuneles", 0)) or 0)
			if n <= 0:
				continue
			base = self.mapa.bases.get(eq, {}).get("pos", [T / 2, T / 2])
			propias = [b["pos"] for b in self.banderas if b.get("dueño") == eq] or [base[:2]]
			hechas = 0
			for _ in range(n * 40):
				if hechas >= n:
					break
				cx, cy = rng.choice(propias)
				a = rng.uniform(0, math.tau)
				r = rng.uniform(40, 160)
				x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
				if not self.mapa.dentro_mapa(x, y, 30) or self.mapa.es_agua(x, y) or self.mapa.edificio_en(x, y) is not None:
					continue
				if any(math.hypot(x - t["pos"][0], y - t["pos"][1]) < 60 for t in self.tuneles):
					continue
				z = self.mapa.suelo(x, y)[0]
				hechas += 1
				self.tuneles.append({"equipo": eq, "pos": [x, y, z], "nombre": tr("Entrada de túnel {n}").format(n=hechas), "destruido": False})

	def derrumbar_tuneles(self, pos, radio: float, atacante) -> None:
		for t in self.tuneles:
			if not t["destruido"] and math.hypot(t["pos"][0] - pos[0], t["pos"][1] - pos[1]) < max(3.0, radio * 0.5) and \
					(atacante is None or atacante.equipo != t["equipo"]):
				t["destruido"] = True
				self.evento("tunel_destruido", pos=list(t["pos"]), equipo=t["equipo"], nombre=t["nombre"], quien=atacante.id if atacante else None)
				if atacante is not None:
					atacante.puntos += 5


	def _base_perdida(self, equipo: str) -> bool:
		for v in self.vehiculos.values():
			if v.tipo == "portaaviones" and v.equipo == equipo and v.destruido:
				return True
		return False

	def espera_reaparicion(self) -> float:
		return float(self.opciones.get("reaparicion", REAPARICION_MIN))

	def factor_vista(self) -> float:
		c = self.opciones.get("clima", "despejado")
		if c not in VISTA_CLIMA:                       # 1.4.0: un estado del tiempo de un mod
			from . import clima
			return VISTA_HORA.get(self.opciones.get("hora", "dia"), 1.0) * clima.factor(c, "vista", VISTA_CLIMA)
		return VISTA_HORA.get(self.opciones.get("hora", "dia"), 1.0) * VISTA_CLIMA.get(c, 1.0)

	def factor_oido(self) -> float:
		c = self.opciones.get("clima", "despejado")
		if c not in OIDO_CLIMA:                        # 1.4.0: un estado del tiempo de un mod
			from . import clima
			return clima.factor(c, "oido", OIDO_CLIMA)
		return OIDO_CLIMA.get(c, 1.0)

	def aparecer(self, s: Soldado, punto: str = "", clase: str = "", principal: str = "") -> bool:
		if s.vivo or self.terminada or s.no_reaparece:
			return False
		if self.t - s.t_muerte < self.espera_reaparicion():
			return False
		if self.tickets.get(s.equipo, 1) <= 0 and self.modo is not None and getattr(self.modo, "usa_tickets", True):
			return False
		if clase and clase in datos.clases():
			s.clase = clase
		s.__dict__.pop("rendido", None)
		puntos = self.puntos_aparicion(s.equipo)
		if not puntos:
			return False
		elegido = next((p for p in puntos if p["id"] == punto), None) or puntos[0]
		if self.frente is not None:
			elegido = self.frente.filtrar_aparicion(s, elegido, puntos)
			if elegido is None:
				return False                                 # espera la oleada del punto de reunión
		if principal:
			s.principal = principal
		if s.principal not in datos.principales(s.clase, self.nacion_de(s)):
			s.principal = ""
		s.ranuras = ranuras_de_clase(s.clase, s.principal, self.nacion_de(s), self.fecha)
		s.arma_actual = 0
		s.vida = float(datos.clases().get(s.clase, {}).get("vida", 100))
		s.vivo = True
		s.postura = "pie"
		s.nadando = False
		s.cayendo = ""
		s.vz = 0.0
		s.dir_daño = None
		s.sangrado = 0.0
		s.incapacitado_hasta = 0.0
		s.vendando_hasta = 0.0
		s.arrastrando = None
		s.arrastrado_por = None

		s.recargando_hasta = 0.0
		s.t_aparicion = self.t
		if elegido["id"].startswith("vehiculo"):
			v = self.vehiculos.get(int(elegido["id"][8:]))
			if v and v.libre() is not None:
				s.pos = list(v.pos)
				self._subir(s, v, v.libre())
				self.evento("aparicion", quien=s.id, pos=list(s.pos), equipo=s.equipo, punto=elegido["nombre"])
				return True
		if elegido["id"].startswith("tunel"):
			p = elegido["pos"]
			a = self.rng.uniform(0, math.tau)
			x, y = p[0] + math.cos(a) * 1.5, p[1] + math.sin(a) * 1.5
		elif elegido["id"] == "base":

			base = self.mapa.bases[s.equipo]
			buenas = [q for q in base["apariciones"] if getattr(self.modo, "aparicion_buena", lambda *_: True)(self, s.equipo, q)]
			p = self.rng.choice(buenas or base["apariciones"])
			x, y = p[0] + self.rng.uniform(-1.5, 1.5), p[1] + self.rng.uniform(-1.5, 1.5)
		else:
			a = self.rng.uniform(0, math.tau)
			r = self.rng.uniform(6, 14)
			x, y = elegido["pos"][0] + math.cos(a) * r, elegido["pos"][1] + math.sin(a) * r
			for _ in range(12):
				if self.mapa.edificio_en(x, y) is None and not self.mapa.es_agua(x, y) and self.mapa.choque_obstaculo(x, y, self.mapa.altura(x, y)) is None:
					break
				a = self.rng.uniform(0, math.tau)
				x, y = elegido["pos"][0] + math.cos(a) * r, elegido["pos"][1] + math.sin(a) * r
		z = self.mapa.suelo(x, y, elegido["pos"][2] + 0.5 if len(elegido["pos"]) > 2 else None)[0]
		s.pos = [x, y, z]
		# Mirar hacia la bandera enemiga más cercana: así nadie aparece mirando a una pared.
		obj = self._bandera_objetivo(s.equipo, (x, y))
		if obj is not None:
			s.rumbo = geo.rumbo_hacia(x, y, *obj["pos"])
		s.cabeceo = 0.0
		self.evento("aparicion", quien=s.id, pos=list(s.pos), equipo=s.equipo, punto=elegido["nombre"])
		return True

	def _bandera_objetivo(self, equipo: str, pos) -> dict | None:
		ajenas = [b for b in self.banderas if b["dueño"] != equipo]
		if not ajenas:
			return None
		return min(ajenas, key=lambda b: math.hypot(b["pos"][0] - pos[0], b["pos"][1] - pos[1]))

	# ------------------------------------------------------------------ el paso
	def paso(self, dt: float = PASO) -> None:
		if self.terminada:
			self.t += dt
			return
		self.t += dt
		self.ticks += 1
		if self.ia is not None:
			try:
				self.ia.paso(dt)
			except Exception:
				log.exception("Fallo en la inteligencia de los bots")
		for s in list(self.soldados.values()):
			if not s.vivo:
				continue
			try:
				if heridas.paso(self, s, dt):
					continue                             # herido grave: no actúa
				if s.__dict__.get("rendido") is not None:
					self._paso_rendido(s)
					continue                             # 1.4.11: rendido, con las manos en alto
				self._paso_soldado(s, dt)

			except Exception:
				log.exception("Fallo en el paso de un soldado")
			s.entrada.acciones = []
			s.entrada.giro_delta = 0.0
			s.entrada.cabeceo_delta = 0.0
			if s.supresion > 0:
				s.supresion = max(0.0, s.supresion - 0.3 * dt)
		for v in list(self.vehiculos.values()):
			try:
				vehiculos_fisica.paso(self, v, dt)
			except Exception:
				log.exception("Fallo en el paso de un vehículo")
		armas_sim.paso_balas(self, dt)
		armas_sim.paso_proyectiles(self, dt)
		armas_sim.paso_minas(self)
		if self.incendios and self.ticks % 15 == 0:
			armas_sim.paso_incendios(self, 0.5)
		if self.ticks % 60 == 0:
			self._reabastecer()
			pistas.paso(self)
		if self.ticks % 15 == 0:
			submarinos.paso(self)                        # 1.4.11: cargas de profundidad, sonar y capitanes bots
		if self.ticks % 10 == 0:
			self._percepcion()
			# 1.4.11 (issue 19): 45 segundos no daban para llegar de oído y con cuidado bajo fuego.
			for k in [k for k, kit in self.kits.items() if self.t - kit.t > KIT_DURACION]:
				del self.kits[k]
		if self.modo is not None:
			try:
				self.modo.paso(self, dt)
			except Exception:
				log.exception("Fallo en el modo de juego")
		if self.frente is not None:
			try:
				self.frente.paso(dt)
			except Exception:
				log.exception("Fallo en el mando y la logística")

	def entrada(self, sid: int, e: Entrada) -> None:
		"""Guarda la entrada de un jugador o bot para el próximo paso (las acciones se acumulan)."""
		s = self.soldados.get(sid)
		if s is None:
			return
		acciones = s.entrada.acciones + list(e.acciones)
		gd = s.entrada.giro_delta + e.giro_delta
		cd = s.entrada.cabeceo_delta + e.cabeceo_delta
		s.entrada = e
		s.entrada.acciones = acciones[-16:]
		s.entrada.giro_delta = geo.limitar(gd, -180, 180)
		s.entrada.cabeceo_delta = geo.limitar(cd, -90, 90)
		if not s.vivo:
			hechas = []
			for a in e.acciones:
				if self.frente is not None and a.startswith(("cmd_asumir", "cmd_estado", "parte_meteo", "logistica")):
					self.frente.accion(s, a.split(":")[0], a.split(":"))
					hechas.append(a)
			for a in hechas:                     # ya hechas: que el paso del soldado no las repita (avisos dobles)
				if a in s.entrada.acciones:
					s.entrada.acciones.remove(a)
			for a in e.acciones:
				if a.startswith("cambiar_soldado"):
					partes = a.split(":")
					self.cambiar_soldado(s, int(partes[1]) if len(partes) > 1 and partes[1].isdigit() else None)
					s.entrada.acciones = []
					return
				if a.startswith("aparecer"):
					partes = a.split(":")
					s.quiere_aparicion = partes[1] if len(partes) > 1 else ""
					s.quiere_clase = partes[2] if len(partes) > 2 else ""
					self.aparecer(s, s.quiere_aparicion, s.quiere_clase, partes[3] if len(partes) > 3 else "")

	# ------------------------------------------------------------------ soldado a pie
	def _paso_soldado(self, s: Soldado, dt: float) -> None:
		e = s.entrada
		for a in e.acciones:
			self._accion(s, a)
		if not s.vivo:
			return
		if s.vehiculo is not None:
			v = self.vehiculos.get(s.vehiculo)
			if v is None or v.destruido:
				s.vehiculo = None
			else:
				s.pos = list(v.pos)
				s.velocidad = abs(v.velocidad)
				s.rumbo = v.asientos[s.asiento].rumbo if s.asiento < len(v.asientos) else v.rumbo
				vehiculos_fisica.apuntar(self, v, s, e, dt)
				armas_sim.paso_armas_soldado(self, s, dt)
				return
		m = self.mapa
		s.rumbo = geo.norm_rumbo(s.rumbo + e.giro_delta)
		s.cabeceo = geo.limitar(s.cabeceo + e.cabeceo_delta, -70, 70)
		# Caída libre y paracaídas.
		if s.cayendo:
			suelo, _ = m.suelo(s.pos[0], s.pos[1], s.pos[2])
			if s.cayendo == "libre":
				s.vz = max(s.vz - GRAVEDAD * dt, -55.0)
				if s.pos[2] - suelo < 90 and self.opciones.get("paracaidas_auto", True):
					self._abrir_paracaidas(s, auto=True)
			else:
				s.vz = -5.0
				dx, dy, _ = geo.direccion(s.rumbo)
				av = e.adelante * 4.0
				wx, wy = clima.vector_viento(self)              # 1.4.8: el viento se lleva el paracaídas
				s.pos[0] += (dx * av + wx * 0.9) * dt
				s.pos[1] += (dy * av + wy * 0.9) * dt
			s.pos[2] += s.vz * dt
			s.pos[0] = geo.limitar(s.pos[0], 5, m.tamano - 5)
			s.pos[1] = geo.limitar(s.pos[1], 5, m.tamano - 5)
			if s.pos[2] <= suelo:
				golpe = -s.vz
				s.pos[2] = suelo
				s.cayendo = ""
				s.vz = 0.0
				self.evento("aterriza", quien=s.id, pos=list(s.pos), fuerza=golpe)
				if golpe > 20:
					self.dañar_soldado(s, 200, None, "caida", None)
			armas_sim.paso_armas_soldado(self, s, dt)
			return
		# Postura y velocidad.
		prof = m.profundidad(s.pos[0], s.pos[1])
		plat = m.plataforma_en(s.pos[0], s.pos[1], s.pos[2])
		nadando = prof > 1.3 and plat is None and m.edificio_en(s.pos[0], s.pos[1]) is None
		if nadando != s.nadando:
			s.nadando = nadando
			s.postura = "pie"
			self.evento("agua", quien=s.id, pos=list(s.pos), dentro=nadando)
		if s.nadando:
			vmax = VELOCIDADES["nadar"]
		elif s.postura == "tumbado":
			vmax = VELOCIDADES["tumbado"]
		elif s.postura == "agachado":
			vmax = VELOCIDADES["agachado"]
		else:
			vmax = VELOCIDADES["correr"] if e.correr else VELOCIDADES["pie"]
		vmax *= float(datos.clases().get(s.clase, {}).get("velocidad", 1.0))
		if s.escopetado_hasta > self.t:
			vmax *= 0.5
		fwd = geo.limitar(e.adelante, -1, 1)
		lat = geo.limitar(e.lateral, -1, 1)
		if fwd < 0:
			fwd *= 0.7
		mag = math.hypot(fwd, lat)
		if mag > 1:
			fwd, lat = fwd / mag, lat / mag
		r = math.radians(s.rumbo)
		vx = (math.sin(r) * fwd + math.cos(r) * lat * 0.85) * vmax
		vy = (math.cos(r) * fwd - math.sin(r) * lat * 0.85) * vmax
		x0, y0, z0 = s.pos
		nx, ny = x0 + vx * dt, y0 + vy * dt
		nx = geo.limitar(nx, 3, m.tamano - 3)
		ny = geo.limitar(ny, 3, m.tamano - 3)
		bloqueado = None
		if (nx, ny) != (x0, y0):
			if m.cruza_pared(x0, y0, nx, ny, z0 + 0.5) is not None:
				bloqueado = "pared"
			elif m.choque_obstaculo(nx, ny, z0) is not None:
				bloqueado = "obstaculo"
			elif self._choque_vehiculo(nx, ny, z0) is not None:
				bloqueado = "vehiculo"
			elif self._barandilla(x0, y0, nx, ny, z0):
				bloqueado = "barandilla"
			else:
				suelo_n, _ = m.suelo(nx, ny, z0 + 0.6)
				if s.nadando:
					# En el agua la referencia es la superficie: se nada libre y se sale a una orilla baja.
					if suelo_n - NIVEL_MAR > 1.6:
						bloqueado = "escalon"
				elif suelo_n - z0 > 1.1 and not s.vz > 0:
					bloqueado = "escalon"
				elif suelo_n - z0 > 0.25 and math.hypot(nx - x0, ny - y0) > 0 and (suelo_n - z0) / math.hypot(nx - x0, ny - y0) > 1.4 and suelo_n - z0 > 0.6:
					bloqueado = "pendiente"
		if bloqueado:
			# Deslizar a lo largo de la pared: probar solo X o solo Y.
			for tx, ty in ((nx, y0), (x0, ny)):
				if (tx, ty) != (x0, y0) and m.cruza_pared(x0, y0, tx, ty, z0 + 0.5) is None and m.choque_obstaculo(tx, ty, z0) is None \
						and self._choque_vehiculo(tx, ty, z0) is None and m.suelo(tx, ty, z0 + 0.6)[0] - (NIVEL_MAR if s.nadando else z0) <= (1.6 if s.nadando else 1.1):
					nx, ny = tx, ty
					bloqueado = None
					break
			else:
				nx, ny = x0, y0
				if mag > 0.1 and s.velocidad > 0.2:
					self.evento("bloqueado", para=s.id, quien=s.id, motivo=bloqueado, pos=list(s.pos))
		s.velocidad = math.hypot(nx - x0, ny - y0) / dt
		s.vel_xy = ((nx - x0) / dt, (ny - y0) / dt)            # 1.4.8: para adelantar el tiro (bots y ayuda de puntería)
		s.moviendose = s.velocidad > 0.2
		s.pos[0], s.pos[1] = nx, ny
		# Gravedad y suelo.
		suelo, _ = m.suelo(nx, ny, s.pos[2] + 0.6)
		if s.nadando:
			s.pos[2] = NIVEL_MAR - 1.2
			s.vz = 0.0
		elif s.pos[2] > suelo + 0.05 or s.vz > 0:
			s.vz -= GRAVEDAD * dt
			s.pos[2] += s.vz * dt
			if s.pos[2] <= suelo:
				golpe = -s.vz
				s.pos[2] = suelo
				s.vz = 0.0
				if golpe > 4:
					self.evento("aterriza", quien=s.id, pos=list(s.pos), fuerza=golpe)
				if golpe > 10:
					self.dañar_soldado(s, (golpe - 10) * 14, None, "caida", None)
		else:
			s.pos[2] = suelo
		e_ed = m.edificio_en(nx, ny)
		s.planta = e_ed.planta_de(s.pos[2]) if e_ed else 0
		armas_sim.paso_armas_soldado(self, s, dt)

	def _barandilla(self, x0, y0, x1, y1, z) -> bool:
		"""Las plataformas altas (la cubierta del portaaviones) tienen barandilla: no se cae uno andando."""
		p = self.mapa.plataforma_en(x0, y0, z)
		return p is not None and p.alto > 6 and abs(z - p.alto) < 1.0 and not p.dentro(x1, y1)

	def _choque_vehiculo(self, x: float, y: float, z: float, ignorar: int | None = None):
		for v in self.vehiculos.values():
			if v.id == ignorar or v.destruido:
				continue
			r = float(v.datos.get("radio", 2.0))
			if v.tipo == "portaaviones":
				continue        # la cubierta es una plataforma del mapa
			if abs(v.pos[2] - z) < float(v.datos.get("alto", 2)) + 0.5 and math.hypot(v.pos[0] - x, v.pos[1] - y) < r * 0.8:
				return v
		return None

	# ------------------------------------------------------------------ acciones
	def _accion(self, s: Soldado, a: str) -> None:
		partes = a.split(":")
		nombre = partes[0]
		if nombre == "usar":
			if not heridas.usar(self, s):
				self._usar(s)
		elif nombre == "vendar":
			heridas.vendar(self, s)

		elif nombre == "asiento":
			self._cambiar_asiento(s, int(partes[1]) if len(partes) > 1 and partes[1].lstrip("-").isdigit() else None)
		elif nombre == "saltar":
			if s.vehiculo is None and not s.cayendo and not s.nadando and s.vz == 0 and s.postura == "pie":
				s.vz = 4.2
				self.evento("salto", quien=s.id, pos=list(s.pos))
			elif s.vehiculo is None and s.postura != "pie":
				s.postura = "pie"
				self.evento("postura", para=s.id, quien=s.id, postura=s.postura, pos=list(s.pos))
		elif nombre in ("agachar", "tumbar") and s.vehiculo is None and not s.nadando and not s.cayendo:
			objetivo = "agachado" if nombre == "agachar" else "tumbado"
			s.postura = "pie" if s.postura == objetivo else objetivo
			self.evento("postura", para=s.id, quien=s.id, postura=s.postura, pos=list(s.pos))
		elif nombre == "paracaidas":
			if s.cayendo == "libre":
				self._abrir_paracaidas(s)
		elif nombre in ("subir", "bajar"):
			self._escalera(s, 1 if nombre == "subir" else -1)
		elif nombre == "recargar":
			armas_sim.recargar(self, s)
		elif nombre == "arma":
			if len(partes) > 1 and partes[1].isdigit():
				armas_sim.cambiar_arma(self, s, int(partes[1]) - 1)
		elif nombre == "arma_sig":
			armas_sim.cambiar_arma(self, s, None)
		elif nombre == "granada":
			destino = None
			if len(partes) >= 4:
				try:
					destino = (float(partes[1]), float(partes[2]), float(partes[3]))   # el blanco elegido
				except ValueError:
					destino = None
			armas_sim.lanzar_granada_rapida(self, s, destino)
		elif nombre == "cuchillo":
			armas_sim.cuchillada(self, s)
		elif nombre == "culata":
			armas_sim.culatazo(self, s)
		elif nombre == "subir_a" and len(partes) >= 3:
			self._subir_a(s, partes[1], partes[2])
		elif nombre == "marcar":
			armas_sim.marcar_enemigos(self, s, 8.0, 450.0, "radio")
		elif nombre == "radio" and len(partes) > 1:
			self.radio(s, partes[1], partes[2] if len(partes) > 2 else "")
		elif nombre == "suicidio" and s.vivo:
			self.dañar_soldado(s, 999, None, "suicidio", None)
		elif nombre == "recoger_municion" and s.vivo:
			self._recoger_municion(s)
		elif nombre == "cambiar_soldado" and not s.es_bot:
			self.cambiar_soldado(s, int(partes[1]) if len(partes) > 1 and partes[1].isdigit() else None)
		elif self.frente is not None:
			self.frente.accion(s, nombre, partes)

	CAMPOS_CUERPO = ("pos", "vz", "rumbo", "cabeceo", "vida", "vivo", "postura", "nadando", "cayendo", "vehiculo", "asiento", "ranuras", "arma_actual",
					 "recargando_hasta", "prox_disparo", "t_muerte", "t_aparicion", "clase", "principal", "planta", "escopetado_hasta", "supresion",
					 "velocidad", "moviendose", "dir_daño", "ultimo_daño", "ultimo_atacante", "marcado_hasta", "revelado_hasta", "ruido")

	def _recoger_municion(self, s: Soldado) -> None:
		"""Recogida automática: la munición del equipo de un caído cercano, sin cambiar de clase (el equipo desaparece)."""
		for kid, k in list(self.kits.items()):
			if distancia(k.pos, s.pos) < 2.5:
				repuesto = [r.reponer() for r in s.ranuras]
				if not any(repuesto):
					return
				del self.kits[kid]
				self.evento("reabastecido", para=s.id, quien=s.id, pos=list(s.pos), donde="kit", lleno=all(r.llena for r in s.ranuras))
				return

	def companeros_cambiables(self, s: Soldado) -> list:

		"""Los soldados del pelotón que puede tomar una persona: bots vivos de su escuadra, a la distancia permitida."""
		p = datos.ia().get("peloton", {}).get("cambio_personaje", {})
		radio = float(p.get("radio_maximo_m", 300))
		out = []
		for b in self.soldados.values():
			if b is s or not b.es_bot or not b.vivo or b.equipo != s.equipo or not s.escuadra or b.escuadra != s.escuadra or b.no_reaparece or b.papel:
				continue
			if s.vivo and distancia(b.pos, s.pos) > radio:
				continue
			out.append(b)
		out.sort(key=lambda b: b.id)
		return out

	def cambiar_soldado(self, s: Soldado, destino: int | None = None) -> bool:
		"""Tomar el control de otro soldado del pelotón: la persona pasa a ese cuerpo (con su vida, su clase, sus armas y su
		sitio) y el bot se queda con el cuerpo que deja. Se puede hacer también al caer, para no esperar a reaparecer."""
		p = datos.ia().get("peloton", {}).get("cambio_personaje", {})
		if not p.get("activo", True) or s.es_bot:
			return False
		lista = self.companeros_cambiables(s)
		motivo = ""
		if not lista:
			motivo = "sin_companeros"
		elif s.vivo and self.t - s.__dict__.get("t_cambio", -999) < float(p.get("enfriamiento_s", 12)):
			motivo = "espera"
		elif s.vivo and not p.get("permitir_bajo_fuego", False) and self.t - s.ultimo_daño < float(p.get("bloqueo_tras_daño_s", 2)):
			motivo = "bajo_fuego"
		elif not s.vivo and not p.get("al_morir_ofrecer", True):
			motivo = "desactivado"
		if motivo:
			self.evento("aviso", para=s.id, texto="cambio_" + motivo)
			return False
		b = next((x for x in lista if x.id == destino), None)
		if b is None:
			ultimo = s.__dict__.get("ultimo_cambio", -1)
			b = next((x for x in lista if x.id > ultimo), lista[0])
		if s.vivo and self.t - b.ultimo_daño < float(p.get("bloqueo_tras_daño_s", 2)) and not p.get("permitir_bajo_fuego", False):
			self.evento("aviso", para=s.id, texto="cambio_bajo_fuego")
			return False
		for campo in self.CAMPOS_CUERPO:
			va, vb = getattr(s, campo), getattr(b, campo)
			setattr(s, campo, vb)
			setattr(b, campo, va)
		for quien in (s, b):
			if quien.vehiculo is not None:
				v = self.vehiculos.get(quien.vehiculo)
				if v is not None and quien.asiento < len(v.asientos):
					v.asientos[quien.asiento].ocupante = quien.id
		s.entrada = Entrada()
		b.entrada = Entrada()
		s.__dict__["t_cambio"] = self.t
		s.__dict__["ultimo_cambio"] = b.id
		s.t_aparicion = min(s.t_aparicion, self.t)
		if self.ia is not None and hasattr(self.ia, "tras_cambio"):
			self.ia.tras_cambio(b)
		self.evento("cambio_soldado", para=s.id, quien=s.id, cuerpo=b.nombre, clase=s.clase, vida=round(s.vida), postura=s.postura,
					vehiculo=s.vehiculo, pos=list(s.pos))
		self.evento("radio", quien=b.id, equipo=b.equipo, mensaje="te_cubro", dato="", pos=list(b.pos))
		return True


	def radio(self, s: Soldado, mensaje: str, dato: str = "") -> None:
		"""Un mensaje de radio: lo oye el equipo; si es una orden, la cumplen los bots de la escuadra."""
		self.evento("radio", quien=s.id, equipo=s.equipo, mensaje=mensaje, dato=dato, pos=list(s.pos))
		if mensaje == "enemigo_localizado":
			armas_sim.marcar_enemigos(self, s, 12.0, 450.0, "radio")
		if mensaje == "orden_conducir":
			self._orden_conducir(s, dato)
			return
		if mensaje.startswith("orden_"):
			respuesta = None
			for b in self.soldados.values():
				if b.es_bot and b.equipo == s.equipo and b.escuadra == s.escuadra and b.escuadra and b.id != s.id:
					b.orden = {"tipo": mensaje[6:], "dato": dato, "de": s.id, "pos": list(s.pos), "t": self.t}
					if respuesta is None and b.vivo:
						respuesta = b
			if respuesta is not None:
				self.evento("radio", quien=respuesta.id, equipo=s.equipo, mensaje="recibido_orden", dato="", pos=list(respuesta.pos))

	# ------------------------------------------------------------------ «Conduce tú» (1.4.10)
	def _subir_a(self, s: Soldado, vid: str, asiento: str) -> None:
		"""Un bot sube a un vehículo y asiento concretos (el del jefe), no al más cercano."""
		if s.vehiculo is not None or not s.vivo:
			return
		try:
			v = self.vehiculos.get(int(vid))
			i = int(asiento)
		except ValueError:
			return
		if v is None or v.destruido or not 0 <= i < len(v.asientos) or v.asientos[i].ocupante is not None:
			return
		d = distancia(v.pos, s.pos) if v.categoria != "agua" else math.hypot(v.pos[0] - s.pos[0], v.pos[1] - s.pos[1])
		if d > self.alcance_usar(s, v) + 0.5:
			return
		if v.equipo and v.equipo != s.equipo and any(self.soldados.get(o) and self.soldados[o].equipo != s.equipo for o in v.ocupantes()):
			return
		self._subir(s, v, i)

	def _intercambiar_asientos(self, v: Vehiculo, a: Soldado, b: Soldado) -> None:
		ia, ib = a.asiento, b.asiento
		v.asientos[ia].ocupante = b.id
		v.asientos[ib].ocupante = a.id
		a.asiento, b.asiento = ib, ia
		for x in (a, b):
			self.evento("asiento", quien=x.id, para=x.id, vehiculo=v.id, asiento=x.asiento, pos=list(v.pos))

	def _destino_orden(self, dato: str):
		"""«b3» -> la bandera 3; «p120.5,340» -> ese punto; «alto» -> parar aquí; vacío -> el objetivo del equipo."""
		dato = (dato or "").strip()
		if dato == "alto":
			return "alto"
		if dato.startswith("b") and dato[1:].isdigit() and self.banderas:
			b = self.banderas[int(dato[1:]) % len(self.banderas)]
			return [b["pos"][0], b["pos"][1]]
		if dato.startswith("p"):
			try:
				x, y = (float(t) for t in dato[1:].split(",")[:2])
				return [x, y]
			except ValueError:
				return None
		return None

	def _orden_conducir(self, s: Soldado, dato: str) -> None:
		"""«Conduce tú»: un soldado de la escuadra coge el volante (o los mandos) del vehículo de la persona y la lleva
		adonde diga; con «yo», la persona vuelve a conducir."""
		self.evento("radio", quien=s.id, equipo=s.equipo, mensaje="orden_conducir", dato=dato, pos=list(s.pos))
		v = self.vehiculos.get(s.vehiculo) if s.vehiculo is not None else None
		if v is None or v.categoria == "fijo" or not v.asientos:
			self.evento("aviso", para=s.id, texto="conducir_sin_vehiculo")
			return
		conductor = self.soldados.get(v.asientos[0].ocupante) if v.asientos[0].ocupante is not None else None
		if dato == "yo":
			if s.asiento == 0:
				self.evento("aviso", para=s.id, texto="ya_conduces")
			elif conductor is None:
				self._cambiar_asiento(s, 0)
			elif conductor.es_bot and conductor.equipo == s.equipo:
				self._intercambiar_asientos(v, s, conductor)
				conductor.orden = {"tipo": "subid", "dato": "", "de": s.id, "pos": list(s.pos), "t": self.t}
				self.evento("radio", quien=conductor.id, equipo=s.equipo, mensaje="recibido_orden", dato="", pos=list(conductor.pos))
			else:
				self.evento("aviso", para=s.id, texto="asiento_ocupado")
			return
		destino = self._destino_orden(dato)

		def mandar(b: Soldado) -> None:
			b.orden = {"tipo": "conducir", "dato": dato, "de": s.id, "conductor": b.id, "destino": destino, "pos": list(s.pos), "t": self.t}
			self.evento("radio", quien=b.id, equipo=s.equipo, mensaje="conduzco", dato="", pos=list(b.pos))

		if conductor is not None and conductor is not s:
			if conductor.es_bot and conductor.equipo == s.equipo:
				mandar(conductor)                      # ya conduce un bot: nuevo destino
			else:
				self.evento("aviso", para=s.id, texto="asiento_ocupado")
			return
		escuadra = [b for b in self.soldados.values() if b.es_bot and b.vivo and b.equipo == s.equipo and b.id != s.id
					and not b.incapacitado and (b.escuadra == s.escuadra and b.escuadra or b.vehiculo == v.id)]
		a_bordo = [b for b in escuadra if b.vehiculo == v.id]
		if a_bordo:
			b = a_bordo[0]
			if s.asiento == 0:
				self._intercambiar_asientos(v, s, b)
			else:
				self._cambiar_asiento(b, 0)
			mandar(b)
			return
		if v.categoria == "aire" and not v.en_suelo:
			self.evento("aviso", para=s.id, texto="nadie_a_bordo_conduce")
			return
		a_pie = [b for b in escuadra if b.vehiculo is None and math.hypot(b.pos[0] - v.pos[0], b.pos[1] - v.pos[1]) < 150]
		if not a_pie:
			self.evento("aviso", para=s.id, texto="nadie_para_conducir")
			return
		if s.asiento == 0:
			libre = next((i for i, a in enumerate(v.asientos) if i > 0 and a.ocupante is None), None)
			if libre is None:
				self.evento("aviso", para=s.id, texto="sin_sitio_conductor")
				return
			self._cambiar_asiento(s, libre)
		b = min(a_pie, key=lambda o: math.hypot(o.pos[0] - v.pos[0], o.pos[1] - v.pos[1]))
		mandar(b)

	def chat(self, s: Soldado, texto: str, equipo: bool = False) -> None:
		texto = str(texto)[:200].strip()
		if texto:
			self.evento("chat_equipo" if equipo else "chat", quien=s.id, equipo=s.equipo, texto=texto)

	def _escalera(self, s: Soldado, sentido: int) -> None:
		e = self.mapa.edificio_en(s.pos[0], s.pos[1])
		if e is None:
			self.evento("aviso", para=s.id, texto="no_escalera")
			return
		if math.hypot(e.escalera[0] - s.pos[0], e.escalera[1] - s.pos[1]) > 2.5:
			self.evento("aviso", para=s.id, texto="lejos_escalera", pos=[e.escalera[0], e.escalera[1], s.pos[2]])
			return
		planta = e.planta_de(s.pos[2]) + sentido
		if planta < 0 or planta > e.plantas:
			self.evento("aviso", para=s.id, texto="sin_planta")
			return
		s.pos[2] = e.suelo_planta(planta)
		s.vz = 0.0
		s.planta = planta
		self.evento("escalera", quien=s.id, planta=planta, tejado=planta == e.plantas, pos=list(s.pos))

	def _abrir_paracaidas(self, s: Soldado, auto: bool = False) -> None:
		s.cayendo = "paracaidas"
		s.vz = -5.0
		self.evento("paracaidas", quien=s.id, pos=list(s.pos), auto=auto)

	def alcance_usar(self, s: Soldado, v: Vehiculo) -> float:
		"""Hasta qué distancia se puede subir a un vehículo. Desde la cubierta del portaaviones se baja a las lanchas por
		la escala del costado, así que para los barcos el alcance es mayor."""
		r = float(v.datos.get("radio", 2)) + 2.5
		if v.categoria == "agua":
			p = self.mapa.plataforma_en(s.pos[0], s.pos[1], s.pos[2])
			if p is not None and p.alto > 5:
				r += 30.0
		return r

	# ------------------------------------------------------------------ prisioneros (1.4.11, foro, tyrion-lannister)
	RENDIDO_MAX_S = 180.0      # si nadie lo hace prisionero en este tiempo, vuelve a luchar
	CAPTURA_M = 2.5            # distancia para hacerlo prisionero con usar

	def rendirse(self, s: Soldado) -> None:
		"""El soldado tira el arma y levanta las manos: ni se mueve ni dispara hasta que lo hacen prisionero."""
		if not s.vivo or s.vehiculo is not None or s.__dict__.get("rendido") is not None:
			return
		s.__dict__["rendido"] = self.t
		s.entrada = Entrada()
		s.postura = "pie"
		self.evento("rendicion", quien=s.id, equipo=s.equipo, nombre=s.nombre, pos=[round(v, 1) for v in s.pos])

	def capturar(self, captor: Soldado, s: Soldado) -> None:
		"""Hace prisionero a un rendido: sale de la batalla como una baja de su bando (sin grito ni equipo en el suelo)."""
		s.__dict__.pop("rendido", None)
		captor.puntos += 3
		self.evento("prisionero", quien=captor.id, equipo=captor.equipo, prisionero=s.id, nombre=s.nombre, pos=[round(v, 1) for v in s.pos])
		self.matar(s, captor, "prisionero")
		for kid in [k for k, kit in self.kits.items() if kit.pos == s.pos and self.t - kit.t < 0.01]:
			del self.kits[kid]                       # se lo llevan con su equipo

	def _paso_rendido(self, s: Soldado) -> None:
		s.entrada = Entrada()
		if self.t - s.__dict__["rendido"] > self.RENDIDO_MAX_S:
			s.__dict__.pop("rendido", None)
			self.evento("rendido_huye", quien=s.id, equipo=s.equipo, pos=[round(v, 1) for v in s.pos])
			return
		if self.ticks % 15 == 0:                     # los bots enemigos que llegan a su lado lo hacen prisionero
			for o in self.soldados.values():
				if o.vivo and o.es_bot and o.equipo != s.equipo and o.vehiculo is None and o.__dict__.get("rendido") is None \
						and distancia(o.pos, s.pos) < self.CAPTURA_M + 0.5:
					self.capturar(o, s)
					return

	def _usar(self, s: Soldado) -> None:
		"""Usar: salir del vehículo, subir al más cercano, hacer prisionero a un rendido, recoger un equipo caído."""
		if s.vehiculo is not None:
			self.bajar(s)
			return
		for o in self.soldados.values():
			if o.vivo and o.equipo != s.equipo and o.__dict__.get("rendido") is not None and distancia(o.pos, s.pos) < self.CAPTURA_M:
				self.capturar(s, o)
				return
		mejor, md = None, 1e9
		for v in self.vehiculos.values():
			if v.destruido or not v.asientos:
				continue
			r = self.alcance_usar(s, v)
			d = distancia(v.pos, s.pos) if v.categoria != "agua" else math.hypot(v.pos[0] - s.pos[0], v.pos[1] - s.pos[1])
			if d < r and d < md and v.libre() is not None:
				if v.equipo and v.equipo != s.equipo and any(self.soldados.get(o) and self.soldados[o].equipo != s.equipo for o in v.ocupantes()):
					continue
				mejor, md = v, d
		if mejor is not None:
			conductor_libre = mejor.asientos and mejor.asientos[0].ocupante is None
			self._subir(s, mejor, 0 if conductor_libre else mejor.libre())
			return
		for ob in self.objetivos.values():
			if ob.tipo == "documentos" and not ob.destruido and distancia(ob.pos, s.pos) < 2.8 and ob.equipo != s.equipo:
				ob.destruido = True
				s.puntos += 3
				self.evento("recoger", quien=s.id, objetivo=ob.id, nombre=ob.nombre, pos=list(ob.pos))
				return
		for k in self.kits.values():
			if distancia(k.pos, s.pos) < 2.5:
				vieja = s.clase
				s.clase = k.clase
				s.ranuras = ranuras_de_clase(k.clase, "", self.nacion_de(s), self.fecha)
				s.arma_actual = 0
				k.clase = vieja
				k.t = self.t
				self.evento("kit", quien=s.id, para=s.id, clase=s.clase, pos=list(s.pos))
				return
		self.evento("aviso", para=s.id, texto="nada_que_usar")

	def _subir(self, s: Soldado, v: Vehiculo, asiento: int) -> None:
		v.asientos[asiento].ocupante = s.id
		if not v.asientos[asiento].ranuras:
			pass
		s.vehiculo = v.id
		s.asiento = asiento
		s.postura = "pie"
		s.nadando = False
		if v.equipo != s.equipo:
			robado = bool(v.equipo)
			v.equipo = s.equipo
			if robado:
				self.evento("vehiculo_robado", vehiculo=v.id, equipo=s.equipo, pos=list(v.pos))
		v.t_abandonado = 0.0
		v.asientos[asiento].rumbo = v.rumbo if not v.datos.get("asientos", [{}])[asiento].get("mira_atras") else geo.norm_rumbo(v.rumbo + 180)
		self.evento("vehiculo_entrar", quien=s.id, vehiculo=v.id, asiento=asiento, pos=list(v.pos))

	def bajar(self, s: Soldado, forzado: bool = False) -> None:
		v = self.vehiculos.get(s.vehiculo) if s.vehiculo is not None else None
		s.vehiculo = None
		if v is None:
			return
		for a in v.asientos:
			if a.ocupante == s.id:
				a.ocupante = None
		m = self.mapa
		if v.categoria == "aire" and not v.en_suelo:
			s.pos = [v.pos[0], v.pos[1], v.pos[2] - 3]
			s.cayendo = "libre"
			s.vz = -2.0
			s.rumbo = v.rumbo
			self.evento("vehiculo_salir", quien=s.id, vehiculo=v.id, pos=list(s.pos), salto=True)
			return
		# Buscar un hueco a los lados, detrás o delante.
		r = float(v.datos.get("radio", 2)) + 1.2
		for ang in (90, -90, 180, 0, 135, -135, 45, -45):
			dx, dy, _ = geo.direccion(v.rumbo + ang)
			x, y = v.pos[0] + dx * r, v.pos[1] + dy * r
			suelo, _ = m.suelo(x, y, v.pos[2] + 1)
			if m.cruza_pared(v.pos[0], v.pos[1], x, y, suelo + 0.5) is None and m.choque_obstaculo(x, y, suelo) is None and m.edificio_en(x, y) is None:
				if v.categoria == "fijo" or abs(suelo - v.pos[2]) < 3 or v.categoria == "agua":
					s.pos = [x, y, suelo]
					break
		else:
			s.pos = [v.pos[0], v.pos[1], m.suelo(v.pos[0], v.pos[1], v.pos[2] + 1)[0]]
		s.rumbo = v.rumbo
		s.vz = 0.0
		self.evento("vehiculo_salir", quien=s.id, vehiculo=v.id, pos=list(s.pos), salto=False)

	def _cambiar_asiento(self, s: Soldado, destino: int | None) -> None:
		v = self.vehiculos.get(s.vehiculo) if s.vehiculo is not None else None
		if v is None:
			return
		n = len(v.asientos)
		if destino is not None:
			if 0 <= destino < n and v.asientos[destino].ocupante is None:
				candidatos = [destino]
			else:
				self.evento("aviso", para=s.id, texto="asiento_ocupado")
				return
		else:
			candidatos = [(s.asiento + k) % n for k in range(1, n)]
		for i in candidatos:
			if v.asientos[i].ocupante is None:
				v.asientos[s.asiento].ocupante = None
				v.asientos[i].ocupante = s.id
				s.asiento = i
				self.evento("asiento", quien=s.id, para=s.id, vehiculo=v.id, asiento=i, pos=list(v.pos))
				if not s.es_bot and i != 0 and v.asientos[0].ocupante is None and v.categoria != "fijo":
					self.evento("aviso", para=s.id, texto="nadie_conduce")    # 1.4.10: cómo hacer que conduzca un soldado
				return
		self.evento("aviso", para=s.id, texto="sin_asiento")

	# ------------------------------------------------------------------ daño
	def dañar_soldado(self, s: Soldado, cantidad: float, atacante: Soldado | None, arma: str, desde) -> None:
		if not s.vivo or cantidad <= 0:
			return
		if atacante is not None and atacante.equipo == s.equipo and atacante.id != s.id and not self.opciones.get("fuego_amigo"):
			return
		if not s.es_bot:
			cantidad *= float(self.opciones.get("daño_jugador", 1.0))
		if s.vehiculo is not None and arma not in ("caida", "suicidio", "vehiculo"):
			v = self.vehiculos.get(s.vehiculo)
			if v is not None:
				asiento = v.datos.get("asientos", [])[s.asiento] if s.asiento < len(v.datos.get("asientos", [])) else {}
				if asiento.get("protegido"):
					return
		s.vida -= cantidad
		s.ultimo_daño = self.t
		if desde is not None:
			s.dir_daño = geo.rumbo_hacia(s.pos[0], s.pos[1], desde[0], desde[1])
		if atacante is not None:
			s.ultimo_atacante = atacante.id
		self.evento("daño", para=s.id, quien=s.id, cantidad=round(cantidad, 1), desde=list(desde) if desde else None, arma=arma, pos=list(s.pos),
					vida=round(max(0, s.vida), 1))
		aviso = atacante is not None and atacante.id != s.id
		if s.vida > 0:
			if aviso:
				self.evento("acierto", para=atacante.id, objetivo="soldado", mata=False, pos=list(s.pos))
			heridas.al_herir(self, s, cantidad, arma)
		elif heridas.evitar_muerte(self, s, cantidad, atacante, arma):
			# Herido grave en el suelo, no muerto: quien disparó lo sabe (antes sonaba como una baja y no lo era).
			if aviso:
				self.evento("acierto", para=atacante.id, objetivo="soldado", mata=False, derriba=True, pos=list(s.pos), victima=s.id)
		else:
			if aviso:
				self.evento("acierto", para=atacante.id, objetivo="soldado", mata=True, pos=list(s.pos))
			self.matar(s, atacante, arma)


	def matar(self, s: Soldado, atacante: Soldado | None, arma: str) -> None:
		if not s.vivo:
			return
		heridas.soltar(self, s)
		s.vivo = False
		s.vida = 0
		s.sangrado = 0.0
		s.incapacitado_hasta = 0.0
		s.vendando_hasta = 0.0
		s.muertes += 1
		s.t_muerte = self.t

		if s.vehiculo is not None:
			v = self.vehiculos.get(s.vehiculo)
			if v:
				for a in v.asientos:
					if a.ocupante == s.id:
						a.ocupante = None
			s.vehiculo = None
		s.cayendo = ""
		for mid in [k for k, mn in self.minas.items() if mn.dueño == s.id and False]:
			del self.minas[mid]
		kit = Kit(self.nuevo_id(), s.clase, list(s.pos), self.t)
		self.kits[kit.id] = kit
		if atacante is not None and atacante.id != s.id:
			if atacante.equipo != s.equipo:
				atacante.bajas += 1
				atacante.puntos += 2
			else:
				atacante.puntos -= 2
		if self.modo is not None:
			self.modo.al_morir(self, s, atacante)
		veh_asesino = ""
		if atacante is not None and atacante.vehiculo is not None and atacante.vehiculo in self.vehiculos:
			veh_asesino = self.vehiculos[atacante.vehiculo].tipo
		self.evento("muerte", victima=s.id, asesino=atacante.id if atacante else None, arma=arma, pos=list(s.pos), equipo=s.equipo,
					desde=[round(v, 1) for v in atacante.pos] if atacante is not None and atacante.id != s.id else None,
					clase_asesino=atacante.clase if atacante is not None else "", vehiculo_asesino=veh_asesino)


	def dañar_vehiculo(self, v: Vehiculo, cantidad: float, atacante: Soldado | None, arma: str, desde=None) -> None:
		if v.destruido or cantidad <= 0:
			return
		if submarinos.sumergido(v) and arma not in ("torpedo", "carga_profundidad", "choque"):
			return                                       # 1.4.11: sumergido solo le alcanzan torpedos y cargas de profundidad
		if atacante is not None and v.equipo == atacante.equipo and v.ocupantes() and not self.opciones.get("fuego_amigo") and arma != "choque":
			return
		v.vida -= cantidad
		if atacante is not None:
			v.ultimo_atacante = atacante.id
			if atacante.vehiculo != v.id:
				self.evento("acierto", para=atacante.id, objetivo="vehiculo", mata=v.vida <= 0, pos=list(v.pos))
		for o in v.ocupantes():
			self.evento("vehiculo_daño", para=o, vehiculo=v.id, cantidad=round(cantidad), vida=round(max(0, v.vida)), pos=list(v.pos),
						desde=list(desde) if desde else None)
		if not v.en_llamas and v.vida < v.vida_max * 0.25:
			v.en_llamas = True
			self.evento("vehiculo_llamas", vehiculo=v.id, pos=list(v.pos))
		if v.vida <= 0:
			self.destruir_vehiculo(v, atacante)

	def destruir_vehiculo(self, v: Vehiculo, atacante: Soldado | None = None) -> None:
		if v.destruido:
			return
		v.destruido = True
		v.vida = 0
		v.t_destruido = self.t
		v.velocidad = 0.0
		self.evento("vehiculo_destruido", vehiculo=v.id, tipo_vehiculo=v.tipo, pos=list(v.pos), equipo=v.equipo)
		if atacante is not None and atacante.equipo != v.equipo and v.equipo:
			atacante.puntos += 3
		if self.modo is not None and hasattr(self.modo, "contar_vehiculo_destruido"):
			self.modo.contar_vehiculo_destruido(v, atacante)
		for o in v.ocupantes():
			s = self.soldados.get(o)
			if s is not None:
				self.matar(s, atacante, "explosion_vehiculo")
		for a in v.asientos:
			a.ocupante = None
		armas_sim.explosion(self, v.pos, 8.0, 90.0, 120.0, atacante, "explosion_vehiculo", sin_evento=True, excluir_vehiculo=v.id)

	# Ritmo de las cajas de munición (antes, un cargador y una granada cada 2 segundos y sin decir nada: tirabas una
	# granada o recargabas junto a la base y al momento volvías a tenerlo todo, como si la munición no bajara).
	CAJA_CARGADOR_S = 4.0        # un cargador de cada arma de fuego
	CAJA_UN_USO_S = 10.0         # una granada, mina, carga o cohete

	def _reponer_en_caja(self, s: Soldado, donde: str) -> None:
		if not hasattr(s, "t_caja"):
			s.t_caja = {}
		repuso = False
		for i, r in enumerate(s.ranuras):
			if r.llena:
				continue
			espera = self.CAJA_UN_USO_S if (r.de_un_uso or int(r.datos.get("cargador", 1)) <= 1) else self.CAJA_CARGADOR_S
			ultimo = s.t_caja.get(i)
			if ultimo is None:                       # al llegar a la caja empieza a contar: no da nada al instante
				s.t_caja[i] = self.t
				continue
			if self.t - ultimo >= espera and r.reponer():
				s.t_caja[i] = self.t
				repuso = True
		if repuso and not s.es_bot:
			self.evento("reabastecido", para=s.id, quien=s.id, pos=list(s.pos), donde=donde, lleno=all(r.llena for r in s.ranuras))
		if all(r.llena for r in s.ranuras):
			s.t_caja = {}

	def _reabastecer(self) -> None:
		"""Las cajas de munición de las bases y de las banderas propias: munición poco a poco a quien está cerca,
		y reparación lenta de los vehículos aparcados en la base."""
		puntos = {"A": [], "B": []}
		for eq in EQUIPOS:
			b = self.mapa.bases.get(eq)
			if b:
				puntos[eq].append((b["pos"][0], b["pos"][1], 50.0))
		for b in self.banderas:
			if b["dueño"] in puntos:
				puntos[b["dueño"]].append((b["pos"][0], b["pos"][1], 18.0))
		for s in self.soldados.values():
			if not s.vivo or s.vehiculo is not None:
				continue
			for i, (x, y, r) in enumerate(puntos.get(s.equipo, [])):
				if math.hypot(s.pos[0] - x, s.pos[1] - y) < r:
					self._reponer_en_caja(s, "base" if i == 0 and self.mapa.bases.get(s.equipo) else "bandera")
					break
			else:
				s.t_caja = {}                            # lejos de las cajas: al volver, vuelve a empezar a contar
		for v in self.vehiculos.values():
			if v.destruido or v.categoria == "fijo" and v.tipo == "portaaviones":
				continue
			for x, y, r in puntos.get(v.equipo, [])[:1]:
				if math.hypot(v.pos[0] - x, v.pos[1] - y) < r * 1.5:
					v.vida = min(v.vida_max, v.vida + v.vida_max * 0.04)
					vehiculos_fisica.reabastecer(v)

	# ------------------------------------------------------------------ percepción
	def _percepcion(self) -> None:
		"""Qué enemigos tiene a la vista cada equipo. Solo con línea de visión, distancia y postura: nada de omnisciencia."""
		vivos = [s for s in self.soldados.values() if s.vivo]
		for eq in EQUIPOS:
			det = self.detectados[eq]
			for k in [k for k, hasta in det.items() if hasta < self.t]:
				del det[k]
			mios = [s for s in vivos if s.equipo == eq]
			for e in vivos:
				if e.equipo == eq:
					continue
				if e.papel == "prisionero" and e.orden is None:
					continue                             # un prisionero desarmado y retenido no es un blanco
				if e.marcado_hasta > self.t:
					det[e.id] = max(det.get(e.id, 0), min(e.marcado_hasta, self.t + 15))
					continue
				if e.vehiculo is not None:
					v = self.vehiculos.get(e.vehiculo)
					alcance = (900.0 if v and v.categoria == "aire" else 500.0) * max(0.5, self.factor_vista())
					ruido = 300.0
				else:
					alcance = RANGO_VISTA.get(e.postura, 260.0) * self.factor_vista()
					if getattr(self.modo, "sigilo", False) and not getattr(self.modo, "alarma", False):
						alcance *= 0.6                   # guardias de puesto, sin alerta: vigilan peor que en combate
					ruido = e.ruido if e.revelado_hasta > self.t else (RUIDO_POSTURA.get(e.postura, 15.0) * (2.3 if e.velocidad > 4 else 1.0) if e.moviendose else 0.0)
				ruido *= self.factor_oido()
				for m in mios:
					d = distancia(m.ojos, e.pecho)
					# Se le oye si hace ruido y está lo bastante cerca, sin necesidad de verle.
					if d <= ruido:
						det[e.id] = self.t + 2.0
						break
					if d > alcance:
						continue
					if self.mapa.vision(m.ojos, e.pecho):
						det[e.id] = self.t + 2.5
						break

	def visible_para(self, s: Soldado, objetivo: Soldado) -> bool:
		"""¿Este soldado puede ver ahora a ese otro? (distancia, postura y línea de visión)."""
		alcance = (RANGO_VISTA.get(objetivo.postura, 260.0) if objetivo.vehiculo is None else 600.0) * self.factor_vista()
		if distancia(s.ojos, objetivo.pecho) > alcance:
			return False
		return self.mapa.vision(s.ojos, objetivo.pecho)

	def detectado(self, equipo: str, sid: int) -> bool:
		return self.detectados.get(equipo, {}).get(sid, 0) > self.t

	# ------------------------------------------------------------------ estado
	def resumen_marcador(self) -> dict:
		eqs = {}
		for eq in EQUIPOS:
			ss = sorted((s for s in self.soldados.values() if s.equipo == eq), key=lambda s: -s.puntos)
			eqs[eq] = {"nombre": self.nombre_equipo(eq), "tickets": self.tickets.get(eq, 0),
					   "banderas": sum(1 for b in self.banderas if b["dueño"] == eq),
					   "jugadores": [{"id": s.id, "nombre": s.nombre, "puntos": s.puntos, "bajas": s.bajas, "muertes": s.muertes, "bot": s.es_bot,
									  "vivo": s.vivo, "clase": s.clase} for s in ss]}
		return eqs
