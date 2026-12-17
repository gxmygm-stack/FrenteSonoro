"""Los bots: soldados de la simulación que deciden solos, con la misma información y las mismas reglas que un jugador.

- Percepción limitada: solo atacan lo que ven (línea de visión, distancia, postura) y se guían por lo que su equipo
  ha marcado. No leen posiciones ocultas.
- Cada bot decide unas cuatro veces por segundo y en cada paso convierte su decisión en una Entrada (andar, girar,
  apuntar, disparar), igual que el teclado de un jugador. Puntería con error y tiempo de reacción según la dificultad.
- Tareas de equipo: capturar y defender banderas, curar (médico), reparar (ingeniero), marcar enemigos
  (reconocimiento), atacar blindados (antitanque) y seguir las órdenes de radio de su jefe de escuadra.
- Vehículos: conducen jeeps, blindados y tanques por rutas de vehículo, llevan lanchas a la playa, despegan y
  atacan con aviones y manejan cañones antiaéreos y artillería.
"""
from __future__ import annotations

import math
import random

from ..mundo import geometria as geo  # noqa: F401
from ..nucleo import registro
from ..nucleo.i18n import tr
from ..simulacion import armas_sim, balistica, clima, datos, pistas, submarinos
from ..simulacion.entidades import Entrada, Soldado, distancia
from ..simulacion.vehiculos_fisica import APLASTA_ORUGA, LIMITES_ELEVACION
from . import tactica

log = registro.log("bots")
DIFICULTAD = {
	"facil": {"error": 3.5, "reaccion": 0.9, "giro": 140.0, "vista": 0.7},
	"normal": {"error": 2.0, "reaccion": 0.55, "giro": 200.0, "vista": 0.85},
	"dificil": {"error": 1.0, "reaccion": 0.3, "giro": 280.0, "vista": 1.0},
}
NOMBRES = ["García", "Martín", "López", "Sánchez", "Pérez", "Gómez", "Ruiz", "Díaz", "Moreno", "Muñoz", "Álvarez", "Romero", "Navarro", "Torres",
		   "Domínguez", "Vázquez", "Ramos", "Gil", "Serrano", "Blanco", "Molina", "Morales", "Suárez", "Ortega", "Delgado", "Castro", "Ortiz", "Rubio",
		   "Marín", "Sanz", "Iglesias", "Núñez", "Medina", "Garrido", "Cortés", "Castillo", "Santos", "Lozano", "Guerrero", "Cano"]
RANGOS = ["Soldado", "Cabo", "Sargento", "Soldado", "Soldado", "Cabo"]


class Cerebro:
	def __init__(self, s: Soldado, rng: random.Random):
		self.id = s.id
		self.rng = rng
		self.tarea = None                 # ("bandera", i), ("seguir", sid), ("defender", pos), ("vehiculo", vid), ("curar", sid), ("reparar", vid)
		self.destino = None               # (x, y)
		self.ruta: list = []
		self.loc = "pie"
		self.t_ruta = -99.0
		self.t_decidir = rng.uniform(0, 0.25)
		self.enemigo = None               # id de soldado, o ("v", id de vehículo), o ("o", id de objetivo)
		self.t_visto = -99.0
		self.t_reaccion = 0.0
		self.rafaga_hasta = 0.0
		self.pausa_hasta = 0.0
		self.atasco_pos = None
		self.t_atasco = 0.0
		self.desatascar_hasta = 0.0
		self.lado = 1
		self.t_lado = 0.0
		self.t_aparecer = 0.0
		self.error = (0.0, 0.0)
		self.t_error = 0.0
		self.fase_avion = ""
		self.t_parado = 0.0
		# Percepción, memoria, puntería y moral (ver tactica.py).
		self.deteccion: dict = {}         # id de enemigo -> 0..1 (1 = se ha dado cuenta)
		self.ultima_pos = None            # última posición conocida del enemigo
		self.t_ultima = -99.0
		self.oido_pos = None              # de dónde ha oído algo
		self.t_oido = -99.0
		self.foco = 4.0                   # error de puntería actual, en grados
		self.aviso_hasta = 0.0            # primer disparo de aviso contra una persona
		self.moral = None
		self.retirada_hasta = 0.0
		self.banzai_hasta = 0.0
		self.cobertura = None
		self.t_cobertura = 0.0
		self.t_granada = 0.0
		self.suprimir_hasta = 0.0
		# Doctrina de su ejército (doctrina.py): papel de esta vida, puesto, oleada, fuego por sorpresa...
		self.rol = ""
		self.puesto = None
		self.oleada_hasta = 0.0
		self.t_fuego0 = None
		self.motivo_retirada = ""


class Comandante:
	"""Lleva a todos los bots de una simulación."""

	def __init__(self, sim, dificultad: str = "normal", semilla: int = 7):
		self.sim = sim
		self.rng = random.Random(semilla)
		self.p = DIFICULTAD.get(dificultad, DIFICULTAD["normal"])
		self.dificultad = dificultad
		self._perfiles: dict = {}
		self.fichas: dict = {}            # id de persona -> {id de bot: hasta}: quién puede dispararle ahora
		self.cerebros: dict[int, Cerebro] = {}
		self._rutas_en_paso = 0
		sim.ia = self
		from .doctrina import Doctrina
		self.doctrina = Doctrina(self)     # 1.4.0: oleadas, artillería, infiltración, trampas... (doctrina.py)
		# Dificultad adaptativa (opción ia.adaptativa, o ia.json ajuste_dinamico.activo): ver adaptativa.py.
		self.adaptativa = None
		aj = (getattr(sim, "opciones", None) or {}).get("ia_ajustes") or {}
		if aj.get("adaptativa") or (datos.ia().get("ajuste_dinamico", {}) or {}).get("activo"):
			from .adaptativa import AjusteDinamico
			self.adaptativa = AjusteDinamico(self, float(aj.get("ajuste_ia_inicial", 0.0) or 0.0))

	def tras_cambio(self, b: Soldado) -> None:
		"""El bot que se queda con el cuerpo que ha dejado la persona: empieza de cero, sigue un momento en su sitio
		cubriendo (lo que hacía la persona) y luego vuelve a su orden."""
		c = self.cerebros.get(b.id)
		if c is None:
			c = Cerebro(b, self.rng)
			self.cerebros[b.id] = c
		c.tarea = None
		c.ruta = []
		c.enemigo = None
		c.deteccion.clear()
		c.cobertura = None
		segundos = float(self.perfil(b.equipo).get("_peloton", {}).get("cambio_personaje", {}).get("mantener_accion_al_soltar_s", 4.0))
		c.t_decidir = self.sim.t + segundos
		self._fijar(c, ("defender", (round(b.pos[0], 1), round(b.pos[1], 1))), (b.pos[0], b.pos[1]))

	def perfil(self, equipo: str) -> dict:

		"""Los parámetros de IA de un equipo: dificultad con la doctrina de su ejército (data/datos/ia.json)."""
		p = self._perfiles.get(equipo)
		if p is None:
			p = datos.perfil_ia(self.dificultad, self.sim.nacion(equipo))
			# Ajustes del jugador (Opciones, sección ia; solo sin conexión): multiplican la dificultad, salvo para su pelotón.
			aj = self.sim.opciones.get("ia_ajustes") or {}
			jugadores = {s.equipo for s in self.sim.soldados.values() if not s.es_bot}
			if aj and equipo not in jugadores:
				r = float(aj.get("reaccion", 1.0))
				for k in ("reaccion_s", "sorpresa_extra_s", "tiempo_deteccion_s"):
					if k in p:
						p[k] = float(p[k]) * r
				pr = max(0.1, float(aj.get("precision", 1.0)))
				for k in ("error_inicial_grados", "error_minimo_grados"):
					if k in p:
						p[k] = float(p[k]) / pr
				p["agresividad"] = float(p.get("agresividad", 0.5)) * float(aj.get("agresividad", 1.0))
				if not aj.get("flanqueo", True):
					p["flanqueo"] = 0.0
			# Doctrina nocturna: los ejércitos que atacaban de noche son más agresivos sin luz.
			if self.sim.opciones.get("hora") == "noche" and float(p.get("ataque_nocturno", 0) or 0) > 0:
				p["agresividad"] = float(p.get("agresividad", 0.5)) + 0.3 * float(p["ataque_nocturno"])
				p["prudencia"] = float(p.get("prudencia", 0.5)) - 0.1 * float(p["ataque_nocturno"])
			if self.adaptativa is not None and equipo not in {s.equipo for s in self.sim.soldados.values() if not s.es_bot}:
				from .adaptativa import aplicar
				aplicar(p, self.adaptativa.nivel, self.adaptativa.p.get("afecta", []))
			self._perfiles[equipo] = p
		return p


	# ------------------------------------------------------------------ altas

	def crear_bots(self, equipo: str, cantidad: int, escuadra_jugador: int = 0, con_jugador: int | None = None, peloton: int = 3) -> list[Soldado]:
		creados = []
		usados = {s.nombre for s in self.sim.soldados.values()}
		# «proporcion_bots» del nivel: más o menos enemigos que los del escenario, en el bando sin personas y solo al
		# preparar la partida (los refuerzos de las misiones y las oleadas del cooperativo traen su número).
		humanos = {s.equipo for s in self.sim.soldados.values() if not s.es_bot}
		if con_jugador is None and cantidad > 0 and humanos and equipo not in humanos and self.sim.t < 1.0 \
				and getattr(self.sim.modo, "id", "") != "oleadas":
			cantidad = max(1, round(cantidad * float(self.perfil(equipo).get("proporcion_bots", 1.0) or 1.0)))
		aliadas = self._escuadras_aliadas(equipo, cantidad, escuadra_jugador if con_jugador is not None else 0)
		for i in range(cantidad):
			escuadra = 1 + i // 4 if equipo != "" else 0
			nac = aliadas.get(escuadra, "") if not (con_jugador is not None and i < peloton) else ""
			ficha_nac = datos.nacion(nac) if nac else {}
			# 1.4.10 (foro, miguelo): los apellidos del ejército de su bando, no siempre españoles.
			ficha_bando = ficha_nac or (datos.nacion(self.sim.nacion(equipo)) if equipo and self.sim.nacion(equipo) else {})
			rangos = ficha_nac.get("rangos_bot") or RANGOS
			nombres = ficha_bando.get("nombres_bot") or NOMBRES
			nombre = None
			for _ in range(50):
				n = f"{tr(self.rng.choice(rangos))} {self.rng.choice(nombres)}"
				if n not in usados:
					nombre = n
					break
			nombre = nombre or tr("Bot {n}").format(n=self.sim._id + 1)
			usados.add(nombre)
			s = self.sim.añadir_soldado(nombre, equipo, True, self._clase_para(equipo, i), nacion=nac)
			s.__dict__["factor_recarga"] = float(self.perfil(equipo).get("recarga_factor", 1.0) or 1.0)
			s.escuadra = 1 + i // 4 if equipo != "" else 0
			if equipo != "" and i % 4 == 0 and not (con_jugador is not None and s.escuadra == escuadra_jugador):
				s.__dict__["jefe_escuadra"] = True           # 1.4.11: el primero de cada escuadra la manda
			if con_jugador is not None and i < peloton:
				s.escuadra = escuadra_jugador
			elif escuadra_jugador and s.escuadra == escuadra_jugador:
				s.escuadra += 10
			self.cerebros[s.id] = Cerebro(s, self.rng)
			creados.append(s)
		return creados

	def _escuadras_aliadas(self, equipo: str, cantidad: int, escuadra_jugador: int) -> dict[int, str]:
		"""Qué escuadras del equipo son de otro ejército (equipos.X.aliados en la ficha del mapa): {escuadra: nación}.
		Se toman las últimas escuadras, nunca la del jugador, y al menos una por aliado si caben."""
		aliados = self.sim.aliados_de(equipo) if hasattr(self.sim, "aliados_de") else []
		if not aliados or cantidad <= 0:
			return {}
		total = max(1, (cantidad + 3) // 4)
		libres = [e for e in range(total, 0, -1) if e != escuadra_jugador]
		out: dict[int, str] = {}
		for a in aliados:
			n = max(1, round(total * float(a.get("proporcion", 0.3) or 0.3)))
			for _ in range(n):
				if not libres:
					break
				out[libres.pop(0)] = str(a["nacion"])
		return out

	def _clase_para(self, equipo: str, i: int) -> str:
		orden = ["asalto", "medico", "antitanque", "ingeniero", "reconocimiento", "apoyo", "asalto", "medico", "comando", "antitanque", "asalto", "ingeniero",
				 "reconocimiento", "apoyo"]
		return orden[i % len(orden)]

	# ------------------------------------------------------------------ cada paso
	def paso(self, dt: float) -> None:
		if self.adaptativa is not None:
			self.adaptativa.paso(dt)
		self.doctrina.paso(dt)
		self._rutas_en_paso = 0
		self._campos_en_paso = 0
		sim = self.sim
		for sid, c in list(self.cerebros.items()):
			s = sim.soldados.get(sid)
			if s is None:
				del self.cerebros[sid]
				continue
			if not s.vivo:
				self._muerto(s, c)
				continue
			if s.__dict__.get("rendido") is not None:
				continue                                 # 1.4.11: rendido, espera a que lo hagan prisionero
			try:
				if sim.t >= c.t_decidir:
					c.t_decidir = sim.t + 0.25
					self._decidir(s, c)
				e = self._actuar(s, c, dt)
				sim.entrada(s.id, e)
			except Exception:
				log.exception("Fallo en el bot %s", s.nombre)

	def _muerto(self, s: Soldado, c: Cerebro) -> None:
		sim = self.sim
		if s.no_reaparece:
			return
		c.ruta = []
		c.enemigo = None
		c.tarea = None
		if sim.t - s.t_muerte < 7 + self.rng.uniform(0, 3):
			return
		if self.doctrina.esperar_oleada(s):
			return                                   # oleadas: se sale todos juntos
		if sim.t < c.t_aparecer:
			return
		c.t_aparecer = sim.t + 2.0
		# 1.4.11: los submarinos son para las personas: un bot no aparece dentro (el robot encontró uno al timón).
		puntos = [p for p in sim.puntos_aparicion(s.equipo) if p.get("tipo") != "submarino"]
		if not puntos:
			return
		if s.papel == "guardia" and getattr(sim.modo, "sigilo", False):
			# Sigilo: los guardias no aparecen al lado de donde empieza el jugador (le descubrirían nada más llegar).
			from ..simulacion.modos import LEJOS_DE_LA_SALIDA
			otro = "A" if s.equipo == "B" else "B"
			salidas = [p["pos"] for p in sim.puntos_aparicion(otro)]
			lejos = [p for p in puntos if all(math.hypot(p["pos"][0] - q[0], p["pos"][1] - q[1]) > LEJOS_DE_LA_SALIDA for q in salidas)]
			puntos = lejos or puntos
		obj = self._bandera_deseada(s)
		if obj is not None and self.rng.random() < 0.7:
			b = sim.banderas[obj]
			elegido = min(puntos, key=lambda p: math.hypot(p["pos"][0] - b["pos"][0], p["pos"][1] - b["pos"][1]))
		else:
			elegido = self.rng.choice(puntos)

		clase = s.clase
		if self.rng.random() < 0.25:
			clase = self._clase_necesaria(s.equipo)
		if sim.aparecer(s, elegido["id"], clase):
			self.doctrina.tras_aparecer(s, c)

	def _clase_necesaria(self, eq: str) -> str:
		cuenta = {c: 0 for c in datos.ORDEN_CLASES}
		for s in self.sim.soldados.values():
			if s.equipo == eq:
				cuenta[s.clase] = cuenta.get(s.clase, 0) + 1
		enemigos_blindados = sum(1 for v in self.sim.vehiculos.values() if v.equipo and v.equipo != eq and v.ocupantes() and v.datos.get("blindaje", 0) >= 1)
		if enemigos_blindados and cuenta["antitanque"] < 3:
			return "antitanque"
		return min(cuenta, key=lambda k: cuenta[k] + (0.5 if k == "reconocimiento" else 0))

	# ------------------------------------------------------------------ decidir
	def _bandera_deseada(self, s: Soldado) -> int | None:
		sim = self.sim
		if not sim.banderas:
			return None
		mejor, mv = None, -1e18
		for i, b in enumerate(sim.banderas):
			d = math.hypot(b["pos"][0] - s.pos[0], b["pos"][1] - s.pos[1])
			valor = -d
			if b["dueño"] != s.equipo:
				valor += 600
			elif b.get("disputa"):
				valor += 500
			else:
				valor -= 300
			# Repartirse: menos atractiva si ya van muchos compañeros.
			van = sum(1 for c in self.cerebros.values() if c.tarea == ("bandera", i) and sim.soldados.get(c.id) and sim.soldados[c.id].equipo == s.equipo)
			valor -= van * 90
			valor += (hash((s.id, i)) % 100)
			valor += self.doctrina.bonus_bandera(s, i)        # contraataque a la bandera recién perdida
			if b["dueño"] != s.equipo and self._sin_camino_a_pie(s, i) and not (sim.mapa.plataforma_en(s.pos[0], s.pos[1], s.pos[2]) is not None):
				valor -= 450                            # mejor una a la que se llega andando
			m = sim.modo
			if getattr(m, "id", "") == "mision" and s.equipo == m.equipo:
				o = m.objetivo_actual()
				if o and o.get("tipo") in ("capturar", "defender") and int(o.get("bandera", -1)) % len(sim.banderas) == i:
					valor += 2500                       # el objetivo de la misión es de todo el equipo
			if valor > mv:
				mejor, mv = i, valor
		return mejor

	def _moral(self, s: Soldado, c: Cerebro) -> None:
		"""La moral baja con las bajas cercanas, las heridas y el fuego encima; se recupera con calma. Por debajo del umbral,
		retirada a la bandera propia más cercana; los ejércitos con carga banzai cargan en vez de retirarse."""
		sim = self.sim
		p = self.perfil(s.equipo)
		base = float(p.get("moral_base", 0.7))
		if c.moral is None:
			c.moral = base
		bajas = tactica.bajas_cercanas(sim, s)
		c.moral -= 0.12 * bajas + 0.008 * s.supresion
		if s.vida < 40 and sim.t - s.ultimo_daño < 0.3:
			c.moral -= 0.1
		if c.enemigo is None and s.supresion < 0.1:
			c.moral = min(base, c.moral + 0.01)
		if sim.t < c.retirada_hasta or sim.t < c.banzai_hasta or not s.es_bot:
			return
		if self._rendirse(s, c, p):
			return
		if s.escuadra and any(not o.es_bot and o.escuadra == s.escuadra and o.equipo == s.equipo for o in sim.soldados.values()):
			umbral = float(p.get("umbral_retirada", 0.35)) - 0.15 * float(p.get("_peloton", {}).get("compañeros", {}).get("obediencia", 0.75))
		else:
			umbral = float(p.get("umbral_retirada", 0.35))
		if c.moral < umbral and c.enemigo is not None:
			if p.get("carga_banzai") and c.moral < float(p.get("umbral_banzai", 0.2)) + umbral:
				c.banzai_hasta = sim.t + 25
				sim.evento("carga", pos=list(s.pos), equipo=s.equipo, quien=s.id)
				return
			propias = [b for b in sim.banderas if b["dueño"] == s.equipo]
			base_pos = sim.mapa.bases.get(s.equipo, {}).get("pos")
			lugares = [b["pos"] for b in propias] + ([base_pos] if base_pos else [])
			if lugares:
				destino = min(lugares, key=lambda q: math.hypot(q[0] - s.pos[0], q[1] - s.pos[1]))
				c.retirada_hasta = sim.t + 12
				self._fijar(c, ("retirada", 0), (destino[0] + self.rng.uniform(-8, 8), destino[1] + self.rng.uniform(-8, 8)))
				sim.evento("retirada", pos=list(s.pos), equipo=s.equipo, quien=s.id)
				c.moral = base * 0.8

	def prioridad_mando(self, o: Soldado) -> float:
		"""1.4.11 (foro, tyrion-lannister), opción «Los enemigos buscan a los mandos»: metros que se restan al elegir blanco.
		El jefe de cada escuadra (las personas siempre lo son de la suya) vale 30 m más y cada rango de experiencia de la
		persona, 8 m más: un capitán (rango 7) atrae casi como si estuviera 90 metros más cerca."""
		if not self.sim.opciones.get("buscan_mandos"):
			return 0.0
		jefe = 30.0 if (not o.es_bot or o.__dict__.get("jefe_escuadra")) else 0.0
		return jefe + 8.0 * float(o.__dict__.get("rango", 0) or 0)

	PERIODO_PRISMATICOS = 40.0

	def _observar(self, s: Soldado, c: Cerebro) -> None:
		"""1.4.11 (foro, Def-Leppard): el bot que lleva prismáticos marca al enemigo que ve a más de 100 metros, cada
		40 segundos como mucho, y así hace de observador para los morteros de su equipo (armas_sim._disparar_mortero)."""
		sim = self.sim
		if s.vehiculo is not None or not isinstance(c.enemigo, int) or sim.t < c.__dict__.get("t_prismaticos", 0.0):
			return
		if not any(datos.generico(r.arma) == "prismaticos" for r in s.ranuras):
			return
		o = sim.soldados.get(c.enemigo)
		if o is None or not o.vivo or distancia(o.pos, s.pos) < 100:
			return
		c.__dict__["t_prismaticos"] = sim.t + self.PERIODO_PRISMATICOS
		previo = s.rumbo
		s.rumbo = geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1])
		armas_sim.marcar_enemigos(sim, s, 5.0, 600.0, "prismaticos")
		s.rumbo = previo

	def _rendirse(self, s: Soldado, c: Cerebro, p: dict) -> bool:
		"""1.4.11 (foro, tyrion-lannister): con la moral por los suelos, herido o solo, y un enemigo que lo ve a menos de
		25 metros, un soldado puede rendirse (un 2 % cada vez que decide, unas cuatro por segundo). Los ejércitos con
		carga banzai no se rinden, ni nadie en un vehículo o en las misiones que lo quitan («prisioneros»: no)."""
		sim = self.sim
		if not sim.opciones.get("prisioneros", True) or p.get("carga_banzai") or s.vehiculo is not None:
			return False
		if c.moral is None or c.moral >= float(p.get("umbral_retirada", 0.35)) * 0.5:
			return False
		solo = not any(o is not s and o.vivo and o.equipo == s.equipo and distancia(o.pos, s.pos) < 30 for o in sim.soldados.values())
		if not (s.vida < 50 or solo):
			return False
		if not any(o.vivo and o.equipo != s.equipo and o.__dict__.get("rendido") is None and distancia(o.pos, s.pos) < 25
				   and sim.visible_para(o, s) for o in sim.soldados.values()):
			return False
		if self.rng.random() >= 0.02:
			return False
		sim.rendirse(s)
		return True

	def _decidir(self, s: Soldado, c: Cerebro) -> None:
		sim = self.sim
		v = sim.vehiculos.get(s.vehiculo) if s.vehiculo is not None else None
		self._buscar_enemigo(s, c, v)
		self._observar(s, c)
		if v is not None:
			self._decidir_en_vehiculo(s, c, v)
			return
		self._moral(s, c)
		# 1.4.10: «Subid», «Conduce tú», «Reagrupaos» y «Seguidme» mandan más que el repliegue por moral: el sitio más
		# seguro es junto al jefe (en el foro, unos venían y otros se quedaban quietos).
		if self._ordenes_de_jefe(s, c):
			return
		if sim.t < c.retirada_hasta:
			self.doctrina.en_retirada(s, c)
			return                                   # replegándose: no cambia de idea
		if sim.t < c.banzai_hasta:
			o = sim.soldados.get(c.enemigo) if isinstance(c.enemigo, int) else None
			if o is not None and o.vivo:
				self._fijar(c, ("banzai", o.id), (o.pos[0], o.pos[1]))
				return
			c.banzai_hasta = 0.0
		# Pelotón de una persona: ir a por el herido grave, arrastrarlo a cubierto y curarlo (reanimacion, doctrina.py).
		if self.doctrina.rescate(s, c):
			return

		# Órdenes de la escuadra.
		if s.orden and (sim.t - s.orden.get("t", 0) < 180 or s.orden.get("permanente")):
			o = s.orden
			if o["tipo"] in ("seguidme", "cubridme"):
				jefe = sim.soldados.get(o["de"])
				if jefe and jefe.vivo:
					hueco = self._hueco_formacion(s, jefe)
					if c.tarea == ("seguir", jefe.id) and c.destino is not None and math.hypot(hueco[0] - c.destino[0], hueco[1] - c.destino[1]) < 12:
						c.destino = hueco                # el hueco se mueve con el jefe: sin recalcular la ruta
					else:
						self._fijar(c, ("seguir", jefe.id), hueco)
					return

			elif o["tipo"] == "defender":
				if c.tarea and c.tarea[0] == "defender" and c.tarea[1] == tuple(o["pos"][:2]):
					return
				j = 0.0 if o.get("exacto") else 6.0           # exacto: ir justo al punto (una escalera, una puerta)
				self._fijar(c, ("defender", tuple(o["pos"][:2])), (o["pos"][0] + self.rng.uniform(-j, j), o["pos"][1] + self.rng.uniform(-j, j)))
				return
			elif o["tipo"] == "flanquear" and o.get("dato", "").isdigit() and sim.banderas:
				# Rodear: llegar a la bandera por un costado, a 60 metros de la línea recta.
				b = sim.banderas[int(o["dato"]) % len(sim.banderas)]
				jefe = sim.soldados.get(o["de"])
				desde = jefe.pos if jefe else s.pos
				r = geo.rumbo_hacia(desde[0], desde[1], b["pos"][0], b["pos"][1]) + (90 if s.id % 2 else -90)
				dx, dy, _ = geo.direccion(r)
				medio = ((desde[0] + b["pos"][0]) / 2 + dx * 60, (desde[1] + b["pos"][1]) / 2 + dy * 60)
				if math.hypot(medio[0] - s.pos[0], medio[1] - s.pos[1]) > 15 and not getattr(c, "_flanco_hecho", False):
					self._fijar(c, ("flanco", int(o["dato"])), medio)
				else:
					c._flanco_hecho = True
					self._fijar(c, ("bandera", int(o["dato"]) % len(sim.banderas)), tuple(b["pos"]))
				return
			elif o["tipo"] == "atacar_pos":
				self._fijar(c, ("cazar", 0), (o["pos"][0], o["pos"][1]))
				return
			elif o["tipo"] == "atacar" and o.get("dato", "").isdigit() and sim.banderas:
				i = int(o["dato"]) % len(sim.banderas)
				self._fijar(c, ("bandera", i), tuple(sim.banderas[i]["pos"]))
				return
		# Doctrina de su ejército: francotirador apostado, zapador, segunda línea, trampas (doctrina.py).
		if self.doctrina.decidir(s, c):
			return
		# Pelotón sin órdenes: según su «iniciativa», unos actúan por su cuenta y otros siguen a la persona.
		if self.doctrina.seguir_por_iniciativa(s, c):
			return
		# Tareas de clase cuando no hay combate.
		if c.enemigo is None or sim.t - c.t_visto > 3:
			if s.clase == "medico":
				umbral_cura = float(self.perfil(s.equipo).get("_peloton", {}).get("compañeros", {}).get("curar_umbral_vida", 65))
				herido = self._compañero(s, 45, lambda o: o.incapacitado) \
					or self._compañero(s, 30, lambda o: (o.vida < umbral_cura or o.sangrado > 0) and o.vehiculo is None)

				if herido is not None:
					self._fijar(c, ("curar", herido.id), (herido.pos[0], herido.pos[1]))
					return
			if s.clase == "ingeniero":
				roto = None
				for veh in sim.vehiculos.values():
					if not veh.destruido and veh.equipo == s.equipo and veh.vida < veh.vida_max * 0.7 and abs(veh.velocidad) < 1 and distancia(veh.pos, s.pos) < 45:
						roto = veh
						break
				if roto is not None:
					self._fijar(c, ("reparar", roto.id), (roto.pos[0], roto.pos[1]))
					return
			# Subir a un vehículo cercano si el objetivo está lejos.
			if c.tarea is None or c.tarea[0] == "bandera":
				obj = self._bandera_deseada(s)
				lejos = obj is not None and math.hypot(sim.banderas[obj]["pos"][0] - s.pos[0], sim.banderas[obj]["pos"][1] - s.pos[1]) > 170
				isla = self._sin_camino_a_pie(s, obj)
				veh = self._vehiculo_cercano(s, lejos, isla)
				if veh is not None and s.nadando and math.hypot(veh.pos[0] - s.pos[0], veh.pos[1] - s.pos[1]) > 60:
					veh = None                               # nadando no se persigue un barco lejano: a tierra
				if veh is not None:
					self._fijar(c, ("vehiculo", veh.id), (veh.pos[0], veh.pos[1]))
					return
		if c.tarea and c.tarea[0] == "vehiculo":
			veh = sim.vehiculos.get(c.tarea[1])
			if veh is not None and not veh.destruido and veh.libre() is not None:
				d_veh = distancia(veh.pos, s.pos) if veh.categoria != "agua" else math.hypot(veh.pos[0] - s.pos[0], veh.pos[1] - s.pos[1])
				if d_veh < sim.alcance_usar(s, veh) - 0.2:
					c.pendiente_usar = True
				else:
					c.destino = (veh.pos[0], veh.pos[1])
				return
			c.tarea = None
		if c.tarea and c.tarea[0] in ("curar", "reparar"):
			return
		obj = self._bandera_deseada(s)
		if obj is not None:
			b = sim.banderas[obj]
			if c.tarea != ("bandera", obj):
				ang = self.rng.uniform(0, math.tau)
				r = self.rng.uniform(0, b.get("radio", 14) * 0.7)
				self._fijar(c, ("bandera", obj), (b["pos"][0] + math.cos(ang) * r, b["pos"][1] + math.sin(ang) * r))
		elif c.tarea is None or c.tarea[0] in ("patrulla", "cazar") and (
				c.destino is None or math.hypot(c.destino[0] - s.pos[0], c.destino[1] - s.pos[1]) < 15 or sim.t - getattr(c, "t_tarea", 0) > 40):
			# Sin banderas (combate por equipos): ir hacia donde se oye o se ha marcado al enemigo, o al centro.
			c.t_tarea = sim.t
			c.tarea = None
			en_cubierta = (p := sim.mapa.plataforma_en(s.pos[0], s.pos[1], s.pos[2])) is not None and p.alto > 5
			veh = self._vehiculo_cercano(s, True, en_cubierta or s.id % 3 == 0)
			if veh is not None and not (s.nadando and math.hypot(veh.pos[0] - s.pos[0], veh.pos[1] - s.pos[1]) > 60):
				self._fijar(c, ("vehiculo", veh.id), (veh.pos[0], veh.pos[1]))
				return
			det = [sim.soldados[k] for k in sim.detectados.get(s.equipo, {}) if isinstance(k, int) and k in sim.soldados and sim.soldados[k].vivo
				   and self.doctrina.conocido(s.equipo, k)]
			if det:
				t = min(det, key=lambda o: distancia(o.pos, s.pos))
				self._fijar(c, ("cazar", t.id), (t.pos[0], t.pos[1]))
			else:
				# Sin noticias del enemigo: la mitad avanza hacia su base y la otra mitad ocupa el centro.
				T = sim.mapa.tamano
				enemiga = sim.mapa.bases.get("B" if s.equipo == "A" else "A")
				if enemiga and s.id % 2 == 0:
					destino = (enemiga["pos"][0] + self.rng.uniform(-80, 80), enemiga["pos"][1] + self.rng.uniform(-80, 80))
				else:
					destino = (T * self.rng.uniform(0.35, 0.65), T * self.rng.uniform(0.35, 0.65))
				self._fijar(c, ("patrulla", 0), destino)

	# ------------------------------------------------------------------ órdenes que dependen del jefe (1.4.10)
	ORDENES_JEFE = ("subid", "conducir", "reagrupar", "seguidme", "cubridme")

	def _orden_vigente(self, s: Soldado) -> dict | None:
		"""La orden de la persona que sigue en pie: «Subid» y «Conduce tú» duran mientras el jefe siga en el vehículo;
		las demás, tres minutos (o siempre, si son permanentes)."""
		o = s.orden
		if not o:
			return None
		if o.get("permanente") or self.sim.t - o.get("t", 0) < 180:
			return o
		jefe = self.sim.soldados.get(o.get("de"))
		if o.get("tipo") in ("subid", "conducir") and jefe is not None and jefe.vivo and jefe.vehiculo is not None:
			return o                                  # mientras el jefe siga en un vehículo
		return None

	@staticmethod
	def _asiento_para(v, conducir: bool) -> int | None:
		"""El asiento que toca: el del conductor si se le manda conducir; si no, uno de pasajero (nunca el volante:
		así nadie se pone a conducir por su cuenta el vehículo de la persona)."""
		if not v.asientos:
			return None
		if conducir:
			return 0 if v.asientos[0].ocupante is None else None
		for i, a in enumerate(v.asientos):
			if i > 0 and a.ocupante is None:
				return i
		return None

	def _puede_subir(self, c: Cerebro, v) -> bool:
		"""Sin idas y venidas: el que acaba de bajarse de un vehículo no vuelve a subir a él en unos segundos."""
		return not (getattr(c, "no_subir_veh", None) == v.id and self.sim.t < getattr(c, "no_subir_hasta", 0.0))

	def _ir_al_vehiculo(self, s: Soldado, c: Cerebro, v, conducir: bool) -> bool:
		"""Andar hasta el vehículo del jefe y subir justo a él (no al más cercano, que puede ser otro atravesado)."""
		sim = self.sim
		if v is None or v.destruido or not self._puede_subir(c, v):
			return False
		if v.categoria == "aire" and not v.en_suelo:
			return False
		asiento = self._asiento_para(v, conducir)
		if asiento is None:
			return False
		d = distancia(v.pos, s.pos) if v.categoria != "agua" else math.hypot(v.pos[0] - s.pos[0], v.pos[1] - s.pos[1])
		if d > 250:
			return False
		if d < sim.alcance_usar(s, v) - 0.2:
			c.subir_a = (v.id, asiento)
			return True
		self._fijar(c, ("al_vehiculo", v.id), (v.pos[0], v.pos[1]))
		return True

	def _ordenes_de_jefe(self, s: Soldado, c: Cerebro) -> bool:
		"""A pie: las órdenes que se cumplen junto al jefe. Devuelve True si se encarga."""
		sim = self.sim
		o = self._orden_vigente(s)
		if o is None or o.get("tipo") not in self.ORDENES_JEFE:
			return False
		jefe = sim.soldados.get(o.get("de"))
		if jefe is None or not jefe.vivo:
			return False
		tipo = o["tipo"]
		jv = sim.vehiculos.get(jefe.vehiculo) if jefe.vehiculo is not None else None
		if jv is not None:
			if tipo == "conducir" and o.get("conductor") == s.id:
				if self._ir_al_vehiculo(s, c, jv, True):
					return True
			elif tipo in ("subid", "conducir", "seguidme"):
				if self._ir_al_vehiculo(s, c, jv, False):
					return True
				if tipo != "seguidme":
					return False                          # no cabe o está lejos: a lo suyo
		if jv is None and tipo in ("subid", "conducir"):
			# El jefe va a pie: se le sigue como con «Seguidme».
			tipo = "seguidme"
		if tipo == "reagrupar":
			if c.tarea != ("seguir", jefe.id) or c.destino is None or math.hypot(jefe.pos[0] - c.destino[0], jefe.pos[1] - c.destino[1]) > 8:
				self._fijar(c, ("seguir", jefe.id), (jefe.pos[0] + self.rng.uniform(-3, 3), jefe.pos[1] + self.rng.uniform(-3, 3)))
			return True
		if tipo == "seguidme" and jv is None:
			return False                                  # lo hace la rama de siempre (la cuña detrás del jefe)
		return False

	def _a_bordo_y_jefe(self, s: Soldado, c: Cerebro, v) -> bool:
		"""En un vehículo: obedecer al jefe. Devuelve True si se encarga."""
		sim = self.sim
		o = self._orden_vigente(s)
		jefe = sim.soldados.get(o.get("de")) if o else None
		if o is None or jefe is None or not jefe.vivo or o.get("tipo") not in self.ORDENES_JEFE:
			c.con_jefe_en = None
			return False
		tipo = o["tipo"]
		if jefe.vehiculo == v.id:
			c.con_jefe_en = v.id
			if v.vida < v.vida_max * 0.15 and v.categoria in ("tierra", "agua"):
				c.pendiente_usar = True                   # se quema: abajo todos
				return True
			if s.asiento == 0 and v.categoria != "fijo":
				self._llevar_al_jefe(s, c, v, o)
			else:
				c.llegado = False                         # pasajero: quieto en su asiento mientras vaya el jefe
			return True
		if getattr(c, "con_jefe_en", None) == v.id and jefe.vehiculo is None:
			# El jefe se ha bajado: abajo también (si se puede) y a seguirle a pie.
			c.con_jefe_en = None
			if v.categoria != "aire" or v.en_suelo:
				c.pendiente_usar = True
			s.orden = dict(o, tipo="seguidme", t=sim.t)
			return True
		if tipo == "cubridme":
			return False
		# En otro vehículo: el conductor lo lleva hasta el jefe; los pasajeros se bajan cuando para.
		if v.categoria == "aire" and not v.en_suelo:
			return False
		if v.categoria == "fijo":
			c.pendiente_usar = True
			return True
		destino = jefe.pos
		d = math.hypot(destino[0] - v.pos[0], destino[1] - v.pos[1])
		if s.asiento == 0:
			if d > 25 and v.categoria in ("tierra", "agua"):
				self._fijar(c, ("al_jefe", jefe.id), (destino[0], destino[1]))
				c.llegado = False
				c.t_parado = 0.0
				if self._atascado(c, v):
					c.pendiente_usar = True
				return True
			c.llegado = True
			if abs(v.velocidad) < 0.5:
				c.pendiente_usar = True
			return True
		conductor = sim.soldados.get(v.asientos[0].ocupante) if v.asientos and v.asientos[0].ocupante is not None else None
		if conductor is None or abs(v.velocidad) < 0.5 and (d < 40 or not conductor.es_bot):
			c.pendiente_usar = True
		return True

	def _llevar_al_jefe(self, s: Soldado, c: Cerebro, v, o: dict) -> None:
		"""Conductor o piloto con el jefe a bordo: va adonde mandó la persona; al llegar para y espera (no se baja)."""
		sim = self.sim
		dest = o.get("destino") if o.get("tipo") == "conducir" else None
		if dest == "alto":
			c.llegado = True
			c.destino = (v.pos[0], v.pos[1])
			return
		if not isinstance(dest, (list, tuple)):
			obj = self._bandera_deseada(s)
			b = sim.banderas[obj] if obj is not None else self._blanco_sin_banderas(s)
			dest = (b["pos"][0], b["pos"][1]) if b is not None else (v.pos[0], v.pos[1])
		if v.categoria == "aire":
			c.destino = (dest[0], dest[1])
			c.heli_volver = False
			c.heli_ir = True
			return
		self._fijar(c, ("llevar", o.get("de")), (dest[0], dest[1]))
		c.llegado = math.hypot(dest[0] - v.pos[0], dest[1] - v.pos[1]) < 25
		c.t_parado = 0.0

	def _hueco_formacion(self, s: Soldado, jefe: Soldado):
		"""El sitio de este soldado en la cuña detrás del jefe: cada uno siempre el mismo hueco, sin cortarle la línea de
		tiro (nadie delante en un cono de 20 grados). Más abierta en combate, más cerrada dentro de un edificio."""
		sim = self.sim
		comp = self.perfil(s.equipo).get("_peloton", {}).get("compañeros", {})
		dist = comp.get("distancia_formacion_m", {})
		en_combate = sim.t - max(jefe.ultimo_daño, s.ultimo_daño) < 15 or bool(sim.detectados.get(s.equipo))
		interior = sim.mapa.edificio_en(jefe.pos[0], jefe.pos[1]) is not None
		lo, hi = dist.get("interior" if interior else "combate" if en_combate else "calma", [4, 8])
		grupo = sorted(o.id for o in sim.soldados.values() if o.es_bot and o.vivo and o.equipo == s.equipo and o.escuadra == s.escuadra)
		k = grupo.index(s.id) if s.id in grupo else 0
		lado = -1 if k % 2 == 0 else 1
		fila = k // 2
		angulo = jefe.rumbo + 180 + lado * (30 + 12 * fila)
		r = lo + (hi - lo) * min(1.0, fila / 3.0)
		dx, dy, _ = geo.direccion(angulo)
		return (jefe.pos[0] + dx * r, jefe.pos[1] + dy * r)

	def _fijar(self, c: Cerebro, tarea, destino) -> None:

		if c.tarea != tarea or c.destino is None or math.hypot(destino[0] - c.destino[0], destino[1] - c.destino[1]) > 12:
			c.tarea = tarea
			c.destino = destino
			c.ruta = []
			c.t_ruta = -99.0

	def _compañero(self, s: Soldado, radio: float, condicion):
		mejor, md = None, radio
		for o in self.sim.soldados.values():
			if o is s or not o.vivo or o.equipo != s.equipo or not condicion(o):
				continue
			d = distancia(o.pos, s.pos)
			if d < md:
				mejor, md = o, d
		return mejor

	def _reservado(self, s: Soldado, v) -> bool:
		"""¿Otro bot va ya a por el asiento del conductor de este vehículo?"""
		return any(c.tarea == ("vehiculo", v.id) and c.id != s.id for c in self.cerebros.values()) and v.asientos[0].ocupante is None

	def _sin_camino_a_pie(self, s: Soldado, i: int | None) -> bool:
		"""¿La bandera está al otro lado del agua (o no se llega andando)?"""
		if i is None or not self.sim.banderas:
			return False
		sim = self.sim
		dist = sim.nav.campo(sim.banderas[i]["pos"], "pie")
		ix, iy = sim.nav.celda(s.pos[0], s.pos[1])
		coste = dist[iy * sim.nav.n + ix]
		recta = math.hypot(sim.banderas[i]["pos"][0] - s.pos[0], sim.banderas[i]["pos"][1] - s.pos[1]) / sim.nav.c
		en_cubierta = (p := sim.mapa.plataforma_en(s.pos[0], s.pos[1], s.pos[2])) is not None and p.alto > 5
		return en_cubierta or coste == float("inf") or coste > recta * 3.0

	def _vehiculo_cercano(self, s: Soldado, lejos: bool, isla: bool = False):
		sim = self.sim
		mejor, md = None, 1e9
		for v in sim.vehiculos.values():
			if v.destruido or not v.asientos or v.libre() is None:
				continue
			if v.equipo and v.equipo != s.equipo:
				continue
			if submarinos.es_submarino(v):
				continue                                    # 1.4.11: los submarinos son para las personas
			c = self.cerebros.get(s.id)
			if c is not None and not self._puede_subir(c, v):
				continue
			if v.categoria == "aire" and v.en_suelo and v.datos.get("locomocion") != "helicoptero" and pistas.cerrada_en(sim, v.pos):
				continue                                    # 1.4.10: la pista está llena de cráteres, no se despega
			d = distancia(v.pos, s.pos) if v.categoria != "agua" else math.hypot(v.pos[0] - s.pos[0], v.pos[1] - s.pos[1])
			cat = v.categoria
			radio = 45.0
			if cat == "aire":
				radio = 400.0
			elif cat == "agua" and isla:
				radio = 600.0
			if d > radio or d > md:
				continue
			cat = v.categoria
			conductor = v.asientos[0].ocupante
			if cat == "fijo":
				if datos.tipo_base(v.tipo) == "antiaereo" and self._aviones_enemigos_cerca(s, 800):
					mejor, md = v, d
				elif datos.tipo_base(v.tipo) == "artilleria" and self.rng.random() < 0.08:
					mejor, md = v, d
				elif datos.tipo_base(v.tipo) == "ametralladora_fija" and c_defiende(sim, s, v):
					mejor, md = v, d
				continue
			if cat == "aire":
				# Pocos bots pilotan: uno de cada tres, solo con el avión en tierra y si nadie más va ya a por él. (Uno de cada
				# dos dejaba las banderas sin gente y las partidas no acababan.)
				if conductor is None and v.en_suelo and (s.id % 3 == 0 or isla) and not self._reservado(s, v):
					mejor, md = v, d
				elif conductor is not None and v.en_suelo and v.datos.get("locomocion") == "helicoptero" and (lejos or isla) and d < 150 \
						and sim.soldados.get(conductor) is not None and sim.soldados[conductor].equipo == s.equipo \
						and self.doctrina.azar(s, "helicoptero") < float(self.perfil(s.equipo).get("apoyo_helicoptero", 0) or 0):
					mejor, md = v, d                     # «apoyo_helicoptero»: subir al helicóptero de los suyos
				continue
			if cat == "agua" and conductor is None and self._reservado(s, v) and not isla:
				continue
			if cat == "agua" and v.varado and conductor is not None:
				continue                                    # varada y con piloto: va a desembarcar, no a salir
			if conductor is None:
				if lejos or cat == "agua":
					mejor, md = v, d
			else:
				cond = sim.soldados.get(conductor)
				if cond is not None and cond.equipo == s.equipo and (lejos or cat == "agua") and abs(v.velocidad) < 2:
					mejor, md = v, d
		return mejor

	def _aviones_enemigos_cerca(self, s: Soldado, radio: float) -> bool:
		for v in self.sim.vehiculos.values():
			if v.categoria == "aire" and not v.destruido and not v.en_suelo and v.equipo and v.equipo != s.equipo and distancia(v.pos, s.pos) < radio:
				return True
		return False

	def _buscar_enemigo(self, s: Soldado, c: Cerebro, v) -> None:
		"""Elige a quién disparar entre lo que este bot ve de verdad ahora: dentro de su campo de visión, con la detección
		acumulada (ver no es darse cuenta) y con memoria de la última posición conocida. Lo que oye le hace girarse."""
		sim = self.sim
		p = self.perfil(s.equipo)
		alcance = 260.0 * float(p.get("vista", 1.0)) * sim.factor_vista()
		if v is not None and v.categoria in ("aire", "fijo", "agua") or v is not None and datos.tipo_base(v.tipo) == "tanque":
			alcance = 700.0
		candidatos = []
		aa = float(p.get("antiaereo_ligero", 0) or 0)
		for o in sim.soldados.values():
			if not o.vivo or o.equipo == s.equipo:
				continue
			if o.papel == "prisionero" and o.orden is None:
				continue                                 # retenido y desarmado: no se le dispara
			if o.incapacitado:
				continue                                 # herido grave en el suelo: ya no es una amenaza
			if o.__dict__.get("rendido") is not None:
				continue                                 # 1.4.11: se ha rendido, con las manos en alto
			d = distancia(o.pos, s.pos)
			ov = sim.vehiculos.get(o.vehiculo) if o.vehiculo is not None else None
			if ov is not None and submarinos.sumergido(ov):
				continue                                 # 1.4.11: sumergido no se le ve ni se le alcanza
			en_el_aire = ov is not None and ov.categoria == "aire" and not ov.en_suelo
			if d > alcance + (300.0 * aa if en_el_aire and v is None else 0.0):
				continue
			if ov is not None and v is not None and ov.datos.get("blindaje", 0) >= 1 and \
					(v.datos.get("base") or v.tipo) in ("ametralladora_fija", "jeep", "antiaereo"):
				continue                                 # 1.4.8: un nido o un jeep no gasta balas contra un carro: rebotan
			if ov is not None and v is None:
				if ov.datos.get("blindaje", 0) >= 1 and not any(datos.generico(r.arma) == "antitanque" and r.cargador + r.reserva > 0 for r in s.ranuras):
					continue
				if en_el_aire and self.doctrina.azar(s, "antiaereo") >= aa:
					continue                             # sin antiaéreo ligero en su doctrina: a un avión no se le dispara con el fusil
			conocido = self.doctrina.conocido(s.equipo, o.id)
			# 1.4.11 (foro, miguelo: «persecuciones de vehículos, combate de tanques, helicópteros y aviones»): en un caza,
			# los aviones enemigos van primero; en un carro, los carros enemigos.
			duelo = 0.0
			if v is not None and ov is not None:
				mio = datos.tipo_base(v.tipo)
				if mio == "caza" and en_el_aire:
					duelo = 400.0
				elif mio in ("tanque", "tanque_pesado") and ov.datos.get("blindaje", 0) >= 1:
					duelo = 150.0
			candidatos.append((d - (40 if conocido else 0) - (60 if o.id == c.enemigo else 0) - self.doctrina.prioridad(s, o) - duelo
							   - self.prioridad_mando(o), o))
		candidatos.sort(key=lambda x: x[0])
		visto = None
		paso = 0.25                                      # se decide cuatro veces por segundo
		vistos_ahora = set()
		for _, o in candidatos[:5]:
			if not tactica.en_campo(s, o, p) and o.id != c.enemigo:
				continue                                 # a su espalda no ve nada
			if sim.visible_para(s, o) or (o.vehiculo is not None and sim.mapa.vision(s.ojos, (o.pos[0], o.pos[1], o.pos[2] + 1.5))):
				vistos_ahora.add(o.id)
				c.deteccion[o.id] = min(1.5, c.deteccion.get(o.id, 0.0) + tactica.ritmo_deteccion(sim, s, o, p, self.doctrina.conocido(s.equipo, o.id)) * paso)
				gracia = not o.es_bot and sim.t - o.t_aparicion < float(p.get("_justicia", {}).get("gracia_reaparicion_s", 6))
				if c.deteccion[o.id] >= 1.0 and not gracia:

					visto = o
					break
		for k in list(c.deteccion):
			if k not in vistos_ahora:
				c.deteccion[k] -= paso * 0.35            # se va olvidando poco a poco
				if c.deteccion[k] <= 0:
					del c.deteccion[k]
		# El oído: un disparo, unos pasos, un motor cerca, sin verlo. Le hace mirar hacia allí.
		if visto is None:
			oido = float(p.get("oido", 1.0)) * sim.factor_oido()
			# Simetría: a una persona no se la oye desde más lejos de lo que ella oiría a este bot.
			oido_persona = min(float(p.get("oido", 1.0)), 1.0) * sim.factor_oido() if p.get("_justicia", {}).get("no_detectar_mas_alla_de_lo_audible", True) else oido
			for _, o in candidatos:
				r = tactica.ruido_de(sim, o) * (oido if o.es_bot else oido_persona)
				d = distancia(o.pos, s.pos)
				if r > 0 and d <= r:
					err = d * 0.12
					c.oido_pos = (o.pos[0] + self.rng.gauss(0, err), o.pos[1] + self.rng.gauss(0, err), o.pos[2])
					c.t_oido = sim.t
					break
		if visto is None and s.clase == "ingeniero" or visto is None:
			# Objetivos de misión enemigos a la vista.
			for ob in sim.objetivos.values():
				if not ob.destruido and ob.equipo != s.equipo and ob.tipo != "diana" and distancia(ob.pos, s.pos) < 120 and sim.mapa.vision(s.ojos, ob.pos):
					if c.enemigo != ("o", ob.id):
						c.t_reaccion = sim.t + float(p.get("reaccion_s", 0.7))

					c.enemigo = ("o", ob.id)
					c.t_visto = sim.t
					return
		if visto is not None:
			if c.enemigo != visto.id:
				sorpresa = float(p.get("sorpresa_extra_s", 0.5)) if sim.t - c.t_visto > 10 and sim.t - s.ultimo_daño > 10 else 0.0
				c.t_reaccion = sim.t + (float(p.get("reaccion_s", 0.7)) + sorpresa) * self.rng.uniform(0.8, 1.3)
				c.foco = tactica.foco_inicial(p)
				if not visto.es_bot:
					self.doctrina.aviso_a_persona(s, c, visto, p)   # grito, gracia y primer disparo que pasa silbando
			c.enemigo = visto.id
			c.t_visto = sim.t
			c.ultima_pos = (visto.pos[0], visto.pos[1], visto.pos[2])
			c.t_ultima = sim.t
		elif c.enemigo is not None and sim.t - c.t_visto > float(p.get("memoria_s", 12)):
			c.enemigo = None


	def _posicion_enemigo(self, c: Cerebro):
		sim = self.sim
		if isinstance(c.enemigo, tuple):
			ob = sim.objetivos.get(c.enemigo[1])
			return (ob.pos, None) if ob and not ob.destruido else (None, None)
		o = sim.soldados.get(c.enemigo) if c.enemigo is not None else None
		if o is None or not o.vivo:
			return None, None
		if o.vehiculo is not None:
			v = sim.vehiculos.get(o.vehiculo)
			if v is not None:
				return [v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.5], v
		return list(o.pecho), None

	# ------------------------------------------------------------------ actuar a pie
	def _actuar(self, s: Soldado, c: Cerebro, dt: float) -> Entrada:
		sim = self.sim
		if s.vehiculo is not None:
			v = sim.vehiculos.get(s.vehiculo)
			if v is not None:
				return self._actuar_vehiculo(s, c, v, dt)
		e = Entrada()
		if s.cayendo:
			return e
		if getattr(c, "subir_a", None):
			vid, asiento = c.subir_a
			c.subir_a = None
			c.tarea = None
			e.acciones.append(f"subir_a:{vid}:{asiento}")    # a ese vehículo y ese asiento, no al más cercano (1.4.10)
			return e
		if getattr(c, "pendiente_usar", False):
			c.pendiente_usar = False
			e.acciones.append("usar")
			c.tarea = None
			return e
		if self.doctrina.actuar_previo(s, c, e):
			return e
		objetivo_pos, objetivo_veh = self._posicion_enemigo(c)
		combate = objetivo_pos is not None and sim.t - c.t_visto < 2.5
		# Movimiento.
		mover_a = self._siguiente_punto(s, c)
		quiero_rumbo = None
		if mover_a is not None:
			quiero_rumbo = geo.rumbo_hacia(s.pos[0], s.pos[1], mover_a[0], mover_a[1])
		if combate:
			apuntar = geo.rumbo_hacia(s.pos[0], s.pos[1], objetivo_pos[0], objetivo_pos[1])
			d_obj = math.hypot(objetivo_pos[0] - s.pos[0], objetivo_pos[1] - s.pos[1])
			self._apuntar(s, c, e, objetivo_pos, objetivo_veh, dt)
			# Elegir arma: antitanque contra blindados, la principal contra infantería.
			self._elegir_arma(s, objetivo_veh, d_obj, e)
			if s.supresion > 0.6 and s.postura == "pie" and self.rng.random() < 0.3:
				e.acciones.append("tumbar")             # bajo fuego intenso: al suelo
			if sim.t > c.t_lado:
				c.t_lado = sim.t + self.rng.uniform(0.8, 2.2)
				c.lado = self.rng.choice((-1, 0, 1))
				if s.postura == "pie" and self.rng.random() < 0.15 and d_obj > 30:
					e.acciones.append("agachar")
				elif s.postura != "pie" and self.rng.random() < 0.3:
					e.acciones.append("agachar" if s.postura == "agachado" else "tumbar")
			e.lateral = c.lado * 0.8
			o_jefe = self._orden_vigente(s)
			con_jefe = o_jefe is not None and o_jefe.get("tipo") in ("subid", "conducir", "reagrupar", "seguidme")
			if quiero_rumbo is not None and (d_obj > 60 or con_jefe):     # con una orden de ir al jefe, se mueve disparando
				rel = geo.dif_angulo(s.rumbo, quiero_rumbo)
				e.adelante = math.cos(math.radians(rel)) * 0.8
				e.lateral += math.sin(math.radians(rel)) * 0.8
			p = self.perfil(s.equipo)
			if d_obj < 30 and 8 < d_obj and objetivo_veh is None and sim.t > c.t_granada:
				c.t_granada = sim.t + 4.0
				oculto = not sim.mapa.vision(s.ojos, objetivo_pos)
				if self.rng.random() < float(p.get("granadas", 0.45)) * (0.6 if oculto else 0.25):
					e.acciones.append("granada:%.1f:%.1f:%.1f" % (objetivo_pos[0], objetivo_pos[1], sim.mapa.altura(objetivo_pos[0], objetivo_pos[1])))  # hacia él (mejor contra quien se esconde)
			if d_obj < 2.3 and objetivo_veh is None:
				# Cuerpo a cuerpo: el cuchillo es más rápido que apuntar; con el arma vacía o recargando, a veces la culata (1.4.10).
				r = s.ranura
				sin_balas = r is None or r.cargador <= 0
				if d_obj < 1.8 and (sin_balas or self.rng.random() < 0.3) and armas_sim.arma_larga(s):
					e.acciones.append("culata")
				else:
					e.acciones.append("cuchillo")
			if sim.t < c.banzai_hasta or sim.t < c.retirada_hasta:
				# Carga o repliegue: corriendo, sin buscar cobertura.
				if quiero_rumbo is not None:
					rel = geo.dif_angulo(s.rumbo, quiero_rumbo)
					e.adelante = math.cos(math.radians(rel))
					e.lateral = math.sin(math.radians(rel))
				e.correr = True
				if s.postura != "pie" and sim.t - getattr(c, "_t_postura", -9) > 1.5:
					c._t_postura = sim.t
					e.acciones.append("agachar" if s.postura == "agachado" else "tumbar")
			elif objetivo_veh is None and d_obj > 15 and not (s.orden and s.orden.get("tipo") in ("seguidme", "reagrupar")):
				self._cubrirse(s, c, e, objetivo_pos, p)
			self.doctrina.combate(s, c, e, objetivo_pos, objetivo_veh, d_obj, quiero_rumbo, dt)
			self.doctrina.companero(s, c, e, True)
		else:
			quiero_postura = self.doctrina.postura(s, c)
			if quiero_postura is not None:
				self.doctrina._postura(s, c, e, quiero_postura)
			elif s.postura != "pie" and self.rng.random() < 0.05 and not (s.orden and s.orden.get("sigilo")) and not self.doctrina.mantiene_postura(s, c):
				e.acciones.append("agachar" if s.postura == "agachado" else "tumbar")
			if quiero_rumbo is not None:
				rel = geo.dif_angulo(s.rumbo, quiero_rumbo)
				giro = float(self.perfil(s.equipo).get("giro_grados_s", 200)) * dt
				e.giro_delta = geo.limitar(rel, -giro, giro)
				e.cabeceo_delta = geo.limitar(-s.cabeceo, -30 * dt, 30 * dt)
				e.adelante = 1.0 if abs(rel) < 50 else 0.3
				lejos = math.hypot(mover_a[0] - s.pos[0], mover_a[1] - s.pos[1]) > 25
				e.correr = lejos
				if (s.orden and s.orden.get("sigilo")) or self.doctrina.sigiloso(s, c):
					e.correr = False                  # infiltrándose: andando y agachado
					if s.postura == "pie" and sim.t - getattr(c, "_t_agachar", -9) > 3.0:
						c._t_agachar = sim.t
						e.acciones.append("agachar")
			self._tarea_de_clase(s, c, e)
			self._sin_contacto(s, c, e, dt)
			self.doctrina.companero(s, c, e, False)
		# Desatascar.
		if sim.t < c.desatascar_hasta:
			e.lateral = c.lado or 1
			e.adelante = -0.6 if getattr(c, "atasco_largo", False) else 0.4
		elif e.adelante > 0.2 or abs(e.lateral) > 0.2:
			# Sin avanzar hacia el destino en 6 segundos (una esquina, un muro): rodear de verdad, hacia atrás y de lado.
			if c.destino is not None and not combate:
				dd = math.hypot(c.destino[0] - s.pos[0], c.destino[1] - s.pos[1])
				if getattr(c, "prog_dest", None) != tuple(c.destino) or dd < getattr(c, "prog_d", 1e9) - 2.0:
					c.prog_dest, c.prog_d, c.t_prog = tuple(c.destino), dd, sim.t
				elif dd > 4 and sim.t - c.t_prog > 6.0:
					c.desatascar_hasta = sim.t + 2.5
					c.atasco_largo = True
					c.lado = self.rng.choice((-1, 1))
					c.t_prog = sim.t
					c.prog_d = dd
					e.acciones.append("saltar")
					return e
			c.atasco_largo = False
			if c.atasco_pos is None or sim.t - c.t_atasco > 2.0:
				if c.atasco_pos is not None and math.hypot(s.pos[0] - c.atasco_pos[0], s.pos[1] - c.atasco_pos[1]) < 0.8 and not combate:
					c.desatascar_hasta = sim.t + 1.2
					c.lado = self.rng.choice((-1, 1))
					e.acciones.append("saltar")
					c.ruta = []
					c.t_ruta = -99
				c.atasco_pos = list(s.pos)
				c.t_atasco = sim.t
		return e

	def _cubrirse(self, s: Soldado, c: Cerebro, e: Entrada, enemigo_pos, p: dict) -> None:
		"""Buscar una cobertura cercana (algo entre el enemigo y el bot), ir a ella y agacharse allí. Los prudentes la
		buscan siempre; los agresivos siguen avanzando."""
		sim = self.sim
		if self.doctrina.sin_cobertura(s, c):
			c.cobertura = None
			return
		if sim.t > c.t_cobertura:
			c.t_cobertura = sim.t + self.rng.uniform(2.5, 4.5)
			if self.rng.random() < float(p.get("prudencia", 0.5)):
				dmin, dmax = p.get("distancia_preferida_m", [40, 150])
				c.cobertura = tactica.puntos_cobertura(sim, s, enemigo_pos, self.rng, distancia_ideal=(float(dmin) + float(dmax)) / 2)
				if not self.doctrina.cobertura_valida(s, c.cobertura):
					c.cobertura = None                   # compañero: a cubierto, pero cerca de la persona
			else:
				c.cobertura = None
		if c.cobertura is None:
			return
		dx, dy = c.cobertura[0] - s.pos[0], c.cobertura[1] - s.pos[1]
		dist = math.hypot(dx, dy)
		if dist > 1.2:
			rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], c.cobertura[0], c.cobertura[1]))
			e.adelante = math.cos(math.radians(rel))
			e.lateral = math.sin(math.radians(rel))
			e.correr = dist > 4
		else:
			e.adelante = e.lateral = 0.0
			if s.postura == "pie" and sim.t - getattr(c, "_t_postura", -9) > 1.5:
				c._t_postura = sim.t
				e.acciones.append("agachar")

	def _sin_contacto(self, s: Soldado, c: Cerebro, e: Entrada, dt: float) -> None:
		"""Sin enemigo a la vista: girarse hacia lo que se ha oído y, con ametralladora, batir la última posición conocida
		(fuego de supresión) unos segundos."""
		sim = self.sim
		p = self.perfil(s.equipo)
		orden = s.orden or {}
		if orden.get("tipo") == "alto_el_fuego" or orden.get("sigilo") or self.doctrina.sigiloso(s, c) or self.doctrina.en_puesto(s, c):
			return
		if self.doctrina.cebo(s, c, e, dt):
			return                                   # cebo: se deja ver y dispara al aire para que el enemigo se delate
		reciente = c.ultima_pos is not None and sim.t - c.t_ultima < 5.0
		arma = s.ranura
		ametralladora = arma is not None and datos.generico(arma.arma) in ("ametralladora", "ametralladora_apoyo") and arma.cargador + arma.reserva > 0
		base_fuego = arma is not None and arma.datos.get("modo") == "bala" and arma.cargador + arma.reserva > 0 and self.doctrina.suprime_base(s, c)
		if reciente and (ametralladora and self.rng.random() < float(p.get("eje_ametralladora", 0.5)) * 0.25 or base_fuego) and sim.t > c.suprimir_hasta + 6:
			c.suprimir_hasta = sim.t + self.rng.uniform(2.0, 4.0)
		if sim.t < c.suprimir_hasta and c.ultima_pos is not None:
			pos = [c.ultima_pos[0] + self.rng.gauss(0, 2), c.ultima_pos[1] + self.rng.gauss(0, 2), c.ultima_pos[2] + 1.0]
			blanco = sim.soldados.get(c.enemigo) if isinstance(c.enemigo, int) else None
			if blanco is not None and not blanco.es_bot:
				# Justicia: el fuego de supresión contra una persona pasa silbando a un lado, no encima.
				r = geo.rumbo_hacia(s.pos[0], s.pos[1], pos[0], pos[1]) + 90
				dx, dy, _ = geo.direccion(r)
				lado = 1 if s.id % 2 else -1
				pos = [pos[0] + dx * 3.5 * lado, pos[1] + dy * 3.5 * lado, pos[2]]
			rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], pos[0], pos[1]))
			g = float(p.get("giro_grados_s", 200)) * dt
			e.giro_delta = geo.limitar(rel, -g, g)
			e.cabeceo_delta = geo.limitar(geo.cabeceo_hacia(s.ojos, pos) - s.cabeceo, -g, g)
			e.disparo = abs(rel) < 6 and int(sim.t * 3) % 2 == 0
			e.adelante = 0.0
			return
		if sim.t - c.t_oido < 2.5 and c.oido_pos is not None and e.adelante < 0.5:
			rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], c.oido_pos[0], c.oido_pos[1]))
			g = float(p.get("giro_grados_s", 200)) * dt * 0.7
			e.giro_delta = geo.limitar(rel, -g, g)

	def _tarea_de_clase(self, s: Soldado, c: Cerebro, e: Entrada) -> None:

		sim = self.sim
		if s.sangrado > 0 and (c.enemigo is None or sim.t - c.t_visto > 3):
			if s.vendando_hasta <= 0:
				e.acciones.append("vendar")              # sangra y no hay combate: se para a vendarse
			e.adelante = 0
			e.lateral = 0
			return
		if not c.tarea:
			return

		if c.tarea[0] == "curar":
			o = sim.soldados.get(c.tarea[1])
			if o is None or not o.vivo or (o.vida >= 95 and not o.incapacitado and o.sangrado <= 0):
				c.tarea = None
				return

			if distancia(o.pos, s.pos) < 2.6:
				self._poner_arma(s, "botiquin", e)
				e.adelante = 0
				e.disparo = s.ranura is not None and s.ranura.arma == "botiquin"
			else:
				c.destino = (o.pos[0], o.pos[1])
		elif c.tarea[0] == "reparar":
			v = sim.vehiculos.get(c.tarea[1])
			if v is None or v.destruido or v.vida >= v.vida_max * 0.98:
				c.tarea = None
				return
			if distancia(v.pos, s.pos) - float(v.datos.get("radio", 2)) < 5:
				self._poner_arma(s, "reparacion", e)
				e.adelante = 0
				e.disparo = s.ranura is not None and s.ranura.arma == "reparacion"
			else:
				c.destino = (v.pos[0], v.pos[1])
		elif c.tarea[0] == "bandera" and s.clase == "reconocimiento" and self.rng.random() < 0.01:
			e.acciones.append("marcar")
		elif c.tarea[0] == "bandera" and s.clase == "ingeniero" and self.rng.random() < 0.002:
			b = sim.banderas[c.tarea[1]]
			if b["dueño"] == s.equipo and math.hypot(b["pos"][0] - s.pos[0], b["pos"][1] - s.pos[1]) < 40:
				if self._poner_arma(s, "mina", e):
					e.disparo = True

	def _poner_arma(self, s: Soldado, arma: str, e: Entrada) -> bool:
		for i, r in enumerate(s.ranuras):
			if tactica.es_familia(r.arma, arma):
				if s.arma_actual != i:
					e.acciones.append(f"arma:{i + 1}")
				return True
		return False

	def _elegir_arma(self, s: Soldado, objetivo_veh, d: float, e: Entrada) -> None:
		"""La mejor arma para ese blanco, y solo se cambia si no es la que ya lleva."""
		def con_municion(r):
			return r.cargador + r.reserva > 0

		quiero = None
		blindado = objetivo_veh is not None and objetivo_veh.datos.get("blindaje", 0) >= 1
		familias = [datos.generico(r.arma) for r in s.ranuras]
		for i, r in enumerate(s.ranuras):
			if familias[i] == "antitanque" and con_municion(r) and (blindado or objetivo_veh is not None or d > 18):
				quiero = i
				break
		if quiero is None and objetivo_veh is None:
			for i, r in enumerate(s.ranuras):
				modo = r.datos.get("modo")
				if modo == "mortero" and con_municion(r) and 110 < d < float(r.datos.get("alcance", 300)):
					quiero = i                  # de lejos, el mortero por encima de la cobertura
					break
				if modo == "llama" and con_municion(r) and d < float(r.datos.get("alcance", 25)) - 3:
					quiero = i
					break
		if quiero is None:
			for i, r in enumerate(s.ranuras):
				if r.datos.get("modo") == "bala" and familias[i] != "pistola" and con_municion(r) and \
						(familias[i] != "escopeta" or d < 35) and (familias[i] != "antitanque" or objetivo_veh is not None):
					quiero = i
					break
		if quiero is None:
			for i, r in enumerate(s.ranuras):
				if familias[i] == "pistola" and con_municion(r):
					quiero = i
					break

		if quiero is not None and quiero != s.arma_actual:
			e.acciones.append(f"arma:{quiero + 1}")

	def _mira_balistica(self, s: Soldado, c: Cerebro, o, objetivo, veh) -> list:
		"""1.4.8: las balas vuelan con su velocidad, caen y se las lleva el viento. Con un arma de bala, el bot apunta
		donde hay que apuntar (balistica.punto_de_mira): más alto de lejos, por delante del que corre y contra el viento.
		Su error de puntería se suma después, como siempre."""
		sim = self.sim
		d = None
		vt = (0.0, 0.0, 0.0)
		if s.vehiculo is None:
			d = s.ranura.datos if s.ranura is not None else None
		else:
			v = sim.vehiculos.get(s.vehiculo)
			if v is not None and s.asiento < len(v.asientos) and v.asientos[s.asiento].ranura is not None:
				d = v.asientos[s.asiento].ranura.datos
				dx, dy, dz = geo.direccion(v.rumbo, v.cabeceo)
				vt = (dx * v.velocidad, dy * v.velocidad, dz * v.velocidad + v.vz)
		if not d or d.get("modo") != "bala":
			return objetivo
		if veh is not None:
			dx, dy, dz = geo.direccion(veh.rumbo, veh.cabeceo)
			vb = (dx * veh.velocidad, dy * veh.velocidad, dz * veh.velocidad + veh.vz)
		else:
			blanco = sim.soldados.get(c.enemigo) if isinstance(c.enemigo, int) else None
			vb = (blanco.vel_xy[0], blanco.vel_xy[1], 0.0) if blanco is not None and blanco.vehiculo is None and blanco.moviendose else (0.0, 0.0, 0.0)
		try:
			mira = list(balistica.punto_de_mira(d, o, objetivo, vb, clima.vector_viento(sim), vt)[0])
		except (ValueError, ZeroDivisionError, OverflowError):
			return objetivo
		# 1.4.10: con un blanco fuera del alcance de la bala (una pistola contra algo muy alto o muy lejos) el cálculo no
		# converge y daba puntos a 10^160 metros, que desbordaban las cuentas del bot (robot, misión 12 de Vietnam).
		try:
			lejos = math.dist(mira, objetivo) > 25.0 + 0.6 * math.dist(o, objetivo)
		except (OverflowError, ValueError):
			lejos = True
		if lejos or not all(math.isfinite(x) for x in mira):
			return objetivo
		return mira

	def _apuntar(self, s: Soldado, c: Cerebro, e: Entrada, pos, veh, dt: float, origen=None, rumbo_actual=None, cabeceo_actual=None,
				 velocidad_bala: float = 0.0, gravedad: float = 0.0) -> None:
		sim = self.sim
		o = origen or s.ojos
		objetivo = list(pos)
		if veh is not None and velocidad_bala > 0:
			t = distancia(o, objetivo) / velocidad_bala
			dx, dy, dz = geo.direccion(veh.rumbo, veh.cabeceo)
			objetivo = [objetivo[0] + dx * veh.velocidad * t, objetivo[1] + dy * veh.velocidad * t, objetivo[2] + dz * veh.velocidad * t]
		elif velocidad_bala <= 0:
			objetivo = self._mira_balistica(s, c, o, objetivo, veh)
		p = self.perfil(s.equipo)
		blanco = sim.soldados.get(c.enemigo) if isinstance(c.enemigo, int) else None
		foco = tactica.afinar_foco(c, p, dt, s.moviendose, bool(blanco and blanco.moviendose) or veh is not None, s.supresion)
		foco *= self.doctrina.factor_foco(s, blanco)
		if blanco is not None and not blanco.es_bot:
			self.doctrina.ficha_desconocido(s, c, blanco, p)   # al tirador que la persona no conoce: primero avisos
		if sim.t > c.t_error:
			c.t_error = sim.t + self.rng.uniform(0.3, 0.7)
			temblor = float(p.get("temblor_grados", 0.5))
			c.error = (self.rng.gauss(0, foco) + self.rng.gauss(0, temblor), self.rng.gauss(0, foco * 0.6) + self.rng.gauss(0, temblor * 0.6))
		aviso = 4.0 if sim.t < c.aviso_hasta else 0.0     # el disparo de aviso pasa cerca, silbando
		quiero_r = geo.rumbo_hacia(o[0], o[1], objetivo[0], objetivo[1]) + c.error[0] + aviso
		quiero_c = geo.cabeceo_hacia(o, objetivo) + c.error[1]
		if gravedad > 0 and velocidad_bala > 0:
			dh = math.hypot(objetivo[0] - o[0], objetivo[1] - o[1])
			arg = 9.81 * gravedad * dh / (velocidad_bala ** 2)
			if arg < 1:
				quiero_c += math.degrees(0.5 * math.asin(arg))
		ra = s.rumbo if rumbo_actual is None else rumbo_actual
		ca = s.cabeceo if cabeceo_actual is None else cabeceo_actual
		rel = geo.dif_angulo(ra, quiero_r)
		relc = quiero_c - ca
		g = float(p.get("giro_grados_s", 200)) * dt
		e.giro_delta = geo.limitar(rel, -g, g)
		e.cabeceo_delta = geo.limitar(relc, -g, g)
		if sim.t < c.t_reaccion:
			return
		if blanco is not None and not tactica.puede_tirar_al_jugador(self, s, blanco, p):
			return                                   # ya le disparan bastantes: espera su turno apuntando
		if blanco is not None and float(p.get("emboscada", 0) or 0) >= 0.6 and not sim.detectado(blanco.equipo, s.id) \
				and sim.t - s.ultimo_daño > 5 and distancia(o, objetivo) > float(p.get("distancia_disparo_emboscada_m", 35)):
			return                                   # emboscada: no se delata hasta tener al enemigo encima
		if s.vehiculo is None and self.doctrina.retener_fuego(s, c, blanco, distancia(o, objetivo)):
			return                                   # doctrina: disciplina, infiltración, apostado, fuego y movimiento...


		arma = None
		if s.vehiculo is None:
			arma = s.ranura
		else:
			veh = sim.vehiculos.get(s.vehiculo)
			if veh is not None and s.asiento < len(veh.asientos):
				arma = veh.asientos[s.asiento].ranura
		if arma is not None and distancia(o, objetivo) > float(arma.datos.get("alcance", 200)) * 1.05:
			return
		orden = sim.soldados[c.id].orden if c.id in sim.soldados else None
		if orden and orden.get("tipo") == "alto_el_fuego" and sim.t - s.ultimo_daño > 6 and sim.t - orden.get("t", 0) < 300:
			return                                   # alto el fuego: solo responden si les disparan
		if orden and orden.get("sigilo") and sim.t - s.ultimo_daño > 6 and distancia(o, objetivo) > 12 and not 				(s.ranura is not None and s.ranura.datos.get("silenciada") and distancia(o, objetivo) < 40):
			return                                   # infiltrándose: no delatarse disparando de lejos
		if s.vehiculo is None and s.ranura is not None and s.ranura.cargador + s.ranura.reserva <= 0:
			return                                   # sin balas en esta arma: no aprieta el gatillo en vacío
		if abs(rel) < 5 and abs(relc) < 6:
			auto = s.ranura is not None and s.ranura.datos.get("automatica") if s.vehiculo is None else True

			if auto:
				if sim.t > c.pausa_hasta:
					if c.rafaga_hasta < sim.t:
						r0, r1 = p.get("rafaga_s", [0.3, 0.9])
						p0, p1 = p.get("pausa_s", [0.35, 0.9])
						c.rafaga_hasta = sim.t + self.rng.uniform(r0, r1) * self.doctrina.factor_rafaga(s)
						c.pausa_hasta = c.rafaga_hasta + self.rng.uniform(p0, p1)

				e.disparo = sim.t < c.rafaga_hasta
			else:
				e.disparo = self.rng.random() < 0.5
			if e.disparo:
				self.doctrina.al_disparar(s, c)

	def _siguiente_punto(self, s: Soldado, c: Cerebro, loc: str = "pie"):
		"""El siguiente punto hacia el destino: campo de flujo para lo lejano y las banderas, línea recta para lo cercano."""
		sim = self.sim
		if c.destino is None:
			return None
		d = math.hypot(c.destino[0] - s.pos[0], c.destino[1] - s.pos[1])
		exacto = bool(s.orden and s.orden.get("exacto")) or bool(c.tarea and c.tarea[0] == "rescate")   # al herido: hasta tocarlo
		if d < (0.8 if exacto else 3.0 if loc == "pie" else 10.0):
			return None
		if loc == "pie":
			salida = self._salida_de_edificio(s, c.destino)
			if salida is not None:
				return salida
		if d < 22 and sim.t >= c.desatascar_hasta:
			return c.destino
		if c.tarea and c.tarea[0] == "bandera" and sim.banderas:
			hacia = tuple(sim.banderas[c.tarea[1]]["pos"])
		elif d < 110 and (loc == "pie" or sim.nav.recta_libre((s.pos[0], s.pos[1]), c.destino, loc)):
			return c.destino
		elif d < 110:
			# 1.4.7: un vehículo (el camión que va al puesto, la lancha a la orilla) ya no cruza en línea recta el pueblo
			# o el bosque que tiene delante: sigue el campo de flujo hasta el mismo destino.
			hacia = (c.destino[0], c.destino[1])
			if not sim.nav.tiene_campo(hacia, loc):
				if self._campos_en_paso >= 1:
					return c.destino
				self._campos_en_paso += 1
		else:
			hacia = (round(c.destino[0] / 150) * 150, round(c.destino[1] / 150) * 150)
			if not sim.nav.tiene_campo(hacia, loc):
				if self._campos_en_paso >= 1:
					return c.destino                  # este paso ya se ha calculado un campo nuevo: de momento, en línea recta
				self._campos_en_paso += 1
		if loc == "pie":
			p = sim.nav.paso_campo(s.pos[0], s.pos[1], hacia, loc, adelanto=3)
		else:
			p = sim.nav.paso_campo_recto(s.pos[0], s.pos[1], hacia, loc, adelanto=4)   # sin recortar esquinas (1.4.7)
		return p if p is not None else c.destino

	def _salida_de_edificio(self, s: Soldado, destino):
		"""Dentro de un edificio y con el destino fuera: primero a la puerta (por dentro), luego cruzarla.
		Al revés, fuera y con el destino dentro: primero a la puerta por fuera."""
		mapa = self.sim.mapa
		e = mapa.edificio_en(s.pos[0], s.pos[1])
		ed = mapa.edificio_en(destino[0], destino[1])
		if e is not None and e is not ed and e.puertas:
			px, py = min(e.puertas, key=lambda p: math.hypot(p[0] - s.pos[0], p[1] - s.pos[1]))
			cx, cy = e.centro()
			# Un punto un poco por dentro de la puerta y otro por fuera, sobre la normal de su pared.
			nx, ny = (-1 if abs(px - e.x0) < 0.3 else 1 if abs(px - e.x1) < 0.3 else 0), (-1 if abs(py - e.y0) < 0.3 else 1 if abs(py - e.y1) < 0.3 else 0)
			if nx == 0 and ny == 0:
				nx, ny = (1 if px > cx else -1), 0
			dentro = (px - nx * 1.2, py - ny * 1.2)
			fuera = (px + nx * 2.5, py + ny * 2.5)
			if math.hypot(dentro[0] - s.pos[0], dentro[1] - s.pos[1]) > 0.8 and abs((s.pos[0] - px) * nx + (s.pos[1] - py) * ny) > 1.0:
				return dentro
			return fuera
		if e is None and ed is not None and ed.puertas:
			from ..simulacion.modos import puerta_fuera
			f = puerta_fuera(ed)
			if math.hypot(f[0] - s.pos[0], f[1] - s.pos[1]) > 1.5:
				return f if math.hypot(f[0] - s.pos[0], f[1] - s.pos[1]) < 22 else None
			return ed.puertas[0]
		return None

	# ------------------------------------------------------------------ vehículos
	def _decidir_en_vehiculo(self, s: Soldado, c: Cerebro, v) -> None:
		sim = self.sim
		if self._a_bordo_y_jefe(s, c, v):
			return
		if s.asiento != 0:
			conductor = sim.soldados.get(v.asientos[0].ocupante) if v.asientos and v.asientos[0].ocupante is not None else None
			persona_a_bordo = any(sim.soldados.get(a.ocupante) is not None and not sim.soldados[a.ocupante].es_bot for a in v.asientos if a.ocupante is not None)
			if conductor is None and v.categoria in ("tierra", "agua") and v.asientos and not v.varado and not getattr(c, "llegado", False) \
					and not persona_a_bordo:                 # con una persona a bordo, al volante solo si ella lo manda (1.4.10)
				c.cambiar_a_conductor = True             # nadie conduce: pasarse al asiento del conductor
				return
			# Pasajero: bajar cuando el vehículo está parado cerca del destino o si no hay conductor.
			if v.categoria in ("tierra", "agua") and (conductor is None or (abs(v.velocidad) < 0.5 and (v.varado or conductor.es_bot and getattr(sim.ia.cerebros.get(conductor.id), "llegado", False)))):
				if not v.datos.get("asientos", [{}])[s.asiento].get("armas") or conductor is None or v.varado:
					c.pendiente_usar = True
			# Pasajero de helicóptero: saltar a tierra en cuanto se posa cerca del objetivo.
			if v.datos.get("locomocion") == "helicoptero" and v.en_suelo and conductor is not None and \
					getattr(sim.ia.cerebros.get(conductor.id), "llegado", False) and not v.datos.get("asientos", [{}])[s.asiento].get("armas"):
				c.pendiente_usar = True
			return
		if v.categoria == "fijo":
			if c.enemigo is None and sim.t - c.t_visto > 25 and datos.tipo_base(v.tipo) != "artilleria":
				c.pendiente_usar = True
			return
		if v.vida < v.vida_max * 0.2 and v.categoria == "aire" and not v.en_suelo and not (
				v.datos.get("locomocion") == "helicoptero" and v.pos[2] - sim.mapa.altura(v.pos[0], v.pos[1]) < 15):
			c.pendiente_usar = True                   # saltar en paracaídas (un helicóptero casi en el suelo se posa, 1.4.7)
			return
		if v.vida < v.vida_max * 0.15 and v.categoria == "tierra":
			c.pendiente_usar = True
			return
		f = getattr(sim, "frente", None)
		if v.categoria == "tierra" and f is not None:
			# 1.4.0: el camión de suministro va al puesto avanzado que lo necesita o vuelve a la base a cargar.
			dest = f.logistica.destino_camion(s, v)
			if dest is not None:
				self._fijar(c, ("camion", v.id), (dest[0], dest[1]))
				c.llegado = math.hypot(dest[0] - v.pos[0], dest[1] - v.pos[1]) < dest[2]
				c.t_parado = 0
				if self._atascado(c, v):
					c.pendiente_usar = True              # el camión no pasa: se baja y sigue a pie (si no, su escuadra lo esperaba siempre)
				return
		obj = self._bandera_deseada(s)
		if v.categoria == "tierra":
			b = sim.banderas[obj] if obj is not None else self._blanco_sin_banderas(s)
			if b is not None:
				self._fijar(c, ("bandera", obj), (b["pos"][0], b["pos"][1]))
				d = math.hypot(b["pos"][0] - v.pos[0], b["pos"][1] - v.pos[1])
				c.llegado = d < 30
				if self._atascado(c, v):
					c.pendiente_usar = True
				elif c.llegado and datos.tipo_base(v.tipo) != "tanque":
					c.t_parado += 0.25
					if c.t_parado > 2.5:
						c.pendiente_usar = True
						c.t_parado = 0
				else:
					c.t_parado = 0
		elif v.categoria == "agua":
			b = sim.banderas[obj] if obj is not None else self._blanco_sin_banderas(s)
			if b is not None:
				if c.tarea != ("playa", obj):
					orilla = self._orilla_cerca(b["pos"], v)
					c.tarea = ("playa", obj)
					c.destino = orilla
					c.ruta = []
				c.t_quieto = getattr(c, "t_quieto", 0.0) + 0.25 if abs(v.velocidad) < 0.5 else 0.0
				cerca_bandera = math.hypot(b["pos"][0] - v.pos[0], b["pos"][1] - v.pos[1]) < 350
				c.llegado = (v.varado and cerca_bandera) or (c.destino and math.hypot(c.destino[0] - v.pos[0], c.destino[1] - v.pos[1]) < 20) or (
					c.t_quieto > 8 and sim.mapa.profundidad(v.pos[0], v.pos[1]) < 4 and cerca_bandera)
				if c.llegado and abs(v.velocidad) < 0.5:
					c.t_parado += 0.25
					if c.t_parado > 3 and datos.tipo_base(v.tipo) == "lancha":
						c.pendiente_usar = True
						c.t_parado = 0
		elif v.categoria == "aire" and v.datos.get("locomocion") == "helicoptero":
			# Con tropas (o con armas) va a la bandera; vacío y sin armas vuelve a la base a por más. Antes esto ponía la
			# bandera cada cuarto de segundo y el piloto, vacío, volvía a la base a 200 metros de ella: el helicóptero
			# iba y venía en zigzag delante de la bandera (1.4.7).
			c.heli_volver = not self._tropas_a_bordo(v) and not v.asientos[0].ranuras and not getattr(c, "heli_ir", False)
			base = sim.mapa.bases.get(s.equipo)
			if c.heli_volver and base is not None:
				c.destino = (base["pos"][0], base["pos"][1])
			else:
				b = sim.banderas[obj] if obj is not None else self._blanco_sin_banderas(s)
				if b is not None:
					c.destino = (b["pos"][0], b["pos"][1])
		elif v.categoria == "aire":
			if obj is not None:
				b = sim.banderas[obj]
				c.destino = (b["pos"][0], b["pos"][1])
			else:
				T = sim.mapa.tamano
				c.destino = (T / 2, T / 2)

	ATASCO_S = 20.0

	def _atascado(self, c: Cerebro, v) -> bool:
		"""Un vehículo de tierra que quiere ir a un sitio y lleva ATASCO_S segundos sin moverse (una cuesta, un edificio,
		otro vehículo) está atascado: su conductor se baja. Antes se quedaba sentado para siempre, y si era jefe de
		escuadra, sus hombres lo esperaban sin ir a por la bandera. Cuenta con el reloj de la simulación."""
		t = self.sim.t
		# 1.4.7: cuenta lo que se ha alejado de verdad, no la velocidad: ir y venir marcha atrás contra el mismo árbol ya
		# no vuelve a poner el reloj a cero. (Con su propio reloj: el de la maniobra de marcha atrás es otro.)
		pos = getattr(v, "pos", None)
		ref = getattr(c, "pos_atasco_veh", None)
		if pos is None:
			en_marcha = abs(v.velocidad) >= 0.5
		else:
			en_marcha = ref is None or math.hypot(pos[0] - ref[0], pos[1] - ref[1]) > 4.0
		if getattr(c, "llegado", False) or en_marcha or getattr(c, "atasco_veh", None) != v.id:
			c.t_atasco_veh = t                    # en marcha, llegado o recién subido: empieza a contar de nuevo
			c.atasco_veh = v.id
			c.pos_atasco_veh = list(pos[:2]) if pos is not None else None
			return False
		if t - getattr(c, "t_atasco_veh", t) >= self.ATASCO_S:
			c.t_atasco_veh = t
			c.atasco_veh = None
			return True
		return False

	def _blanco_sin_banderas(self, s: Soldado) -> dict | None:
		"""Sin banderas (combate por equipos): el enemigo detectado más cercano o, si no, su base."""
		sim = self.sim
		det = [sim.soldados[k] for k in sim.detectados.get(s.equipo, {}) if isinstance(k, int) and k in sim.soldados and sim.soldados[k].vivo
			   and self.doctrina.conocido(s.equipo, k)]
		if det:
			o = min(det, key=lambda o: distancia(o.pos, s.pos))
			return {"pos": [o.pos[0], o.pos[1]]}
		base = sim.mapa.bases.get("B" if s.equipo == "A" else "A")
		return {"pos": list(base["pos"][:2])} if base else None

	def _orilla_cerca(self, pos, v):
		"""Un punto de agua navegable cerca de la costa más próxima a una posición."""
		m = self.sim.mapa
		loc = "agua" if v.datos.get("locomocion") == "agua" else "agua_profunda"
		mejor = None
		for r in range(10, 600, 15):
			for k in range(24):
				a = math.tau * k / 24
				x, y = pos[0] + math.cos(a) * r, pos[1] + math.sin(a) * r
				if m.dentro_mapa(x, y, 20) and self.sim.nav.transitable(x, y, loc):
					if loc == "agua_profunda":
						return (x, y)
					mejor = (x, y)
					return mejor
		return (v.pos[0], v.pos[1])

	def _actuar_vehiculo(self, s: Soldado, c: Cerebro, v, dt: float) -> Entrada:
		sim = self.sim
		e = Entrada()
		if getattr(c, "pendiente_usar", False):
			c.pendiente_usar = False
			e.acciones.append("usar")
			c.tarea = None
			c.llegado = False
			c.no_subir_veh = v.id                       # sin subir y bajar en bucle (1.4.10)
			c.no_subir_hasta = sim.t + 10.0
			return e
		if getattr(c, "cambiar_a_conductor", False):
			c.cambiar_a_conductor = False
			e.acciones.append("asiento:0")
			return e
		ads = v.datos.get("asientos", [])
		ad = ads[s.asiento] if s.asiento < len(ads) else {}
		a = v.asientos[s.asiento]
		objetivo_pos, objetivo_veh = self._posicion_enemigo(c)
		if v.categoria == "aire" and s.asiento == 0:
			return self._pilotar(s, c, v, e, dt, objetivo_pos, objetivo_veh)
		# Torreta o arma del asiento.
		if a.ranuras and objetivo_pos is not None and sim.t - c.t_visto < 2.5:
			r = a.ranura
			d = r.datos if r else {}
			origen = (v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.75)
			if ad.get("torreta"):
				# Elegir el cañón contra vehículos y la ametralladora contra infantería.
				if len(a.ranuras) > 1:
					quiere = 0 if objetivo_veh is not None else 1
					if a.arma_actual != quiere:
						e.acciones.append(f"arma:{quiere + 1}")
				self._apuntar(s, c, e, objetivo_pos, objetivo_veh, dt, origen, a.rumbo, a.cabeceo, float(d.get("velocidad", 0) or 0),
							  float(d.get("gravedad", 0) or 0) if d.get("modo") == "proyectil" else 0.0)
			elif s.asiento == 0 and v.categoria == "tierra":
				rel = geo.dif_angulo(v.rumbo, geo.rumbo_hacia(v.pos[0], v.pos[1], objetivo_pos[0], objetivo_pos[1]))
				e.disparo = abs(rel) < 6
		elif datos.tipo_base(v.tipo) == "artilleria" and a.ranuras:
			self._artilleria(s, c, v, a, e, dt)
		elif datos.tipo_base(v.tipo) == "destructor" and s.asiento == 0 and a.ranuras:
			self._artilleria(s, c, v, a, e, dt, naval=True)
		if s.asiento != 0 or v.categoria == "fijo":
			return e
		# Conducir.
		loc = v.datos.get("locomocion", "rueda")
		if loc == "submarino":
			loc = "agua_profunda"                        # 1.4.11: si un bot lo lleva («Conduce tú»), navega en superficie
		pv = getattr(c, "punto_veh", None)
		if pv is None or sim.t - pv[0] > 0.2 or pv[2] != c.destino:
			punto = self._siguiente_punto(s, c, loc)        # cinco veces por segundo basta para el rumbo
			c.punto_veh = (sim.t, punto, c.destino)
		else:
			punto = pv[1]
		if punto is None or getattr(c, "llegado", False):
			e.adelante = -0.3 if v.velocidad > 0.5 else 0.0
			return e
		self._conducir(c, v, e, punto)
		return e

	def _hueco(self, v, rumbo: float, largo: float, cerca: list | None = None):
		"""Metros libres delante del vehículo en ese rumbo (hasta «largo»), lo que lo corta y, si es otro vehículo, cuál.

		Barre el camino con la anchura del vehículo, con las mismas reglas que su física: edificios, obstáculos (lo que un
		tanque tumba no cuenta), agua honda, cuestas que no sube, el borde del mapa y los demás vehículos."""
		sim = self.sim
		m = sim.mapa
		d = v.datos
		r = float(d.get("radio", 2))
		agua = v.categoria == "agua"
		oruga = d.get("locomocion") == "oruga"
		cuesta = math.tan(math.radians(float(d.get("pendiente_max", 30))))
		dx, dy, _ = geo.direccion(rumbo)
		x0, y0, z = v.pos
		otros = []
		for o in (self._vehiculos_cerca(v, largo) if cerca is None else cerca):
			ox, oy = o.pos[0] - x0, o.pos[1] - y0
			if ox * dx + oy * dy > 0:                                              # solo lo que queda por delante
				otros.append((o, (r + float(o.datos.get("radio", 2))) * 0.75 + 1.2))
		paso = 2.0
		dist = paso
		while dist <= largo + 1e-6:
			x, y = x0 + dx * dist, y0 + dy * dist
			libre = dist - paso
			if not m.dentro_mapa(x, y, 10 if agua else 8):
				return libre, "limite", None
			if agua:
				if m.plataforma_en(x, y, 1.0) is not None:
					return libre, "muelle", None
			else:
				if m.profundidad(x, y) > 0.8 and m.plataforma_en(x, y, z) is None:
					return libre, "agua", None
				px, py = -dy * r * 0.7, dx * r * 0.7
				if m.edificio_en(x, y) is not None or m.edificio_en(x + px, y + py) is not None or m.edificio_en(x - px, y - py) is not None:
					return libre, "edificio", None
				ob = m.choque_obstaculo(x, y, z, r * 0.6 + 0.6)
				if ob is not None and not (oruga and ob.tipo in APLASTA_ORUGA):
					return libre, ob.tipo, None
				suelo = m.suelo(x, y, z + 1.5)[0]
				if (suelo - z) / paso > cuesta:
					return libre, "cuesta", None
				z = suelo
			for o, minimo in otros:
				if math.hypot(o.pos[0] - x, o.pos[1] - y) < minimo:
					return libre, "vehiculo", o
			dist += paso
		return largo, "", None

	def _vehiculos_cerca(self, v, largo: float) -> list:
		"""Los vehículos en tierra o en el agua con los que este podría chocar en los próximos «largo» metros."""
		r = float(v.datos.get("radio", 2))
		x0, y0, z = v.pos
		return [o for o in self.sim.vehiculos.values() if o is not v and not o.destruido and not (o.categoria == "aire" and not o.en_suelo)
				and o.tipo != "portaaviones" and abs(o.pos[2] - z) <= 4 and math.hypot(o.pos[0] - x0, o.pos[1] - y0) < largo + r + 12]

	def _conducir(self, c: Cerebro, v, e: Entrada, punto) -> None:
		"""Volante y acelerador hacia el punto, mirando por delante (1.4.7). Antes iban a fondo hacia el punto y solo
		frenaban cerca del destino: se estrellaban contra árboles, casas y los demás vehículos.

		- Mira por delante una distancia que crece con la velocidad (la de frenada y un margen) y frena para no llegar a
		  tocar lo que haya; si el camino está cortado, prueba rumbos a 20, 40, 60 y 90 grados y recuerda el rodeo.
		- Frena para girar: cuanto más cerrada la curva, más despacio.
		- Guarda distancia con el vehículo de delante: si va en su misma dirección, le sigue a su velocidad; si se cruzan,
		  cede el paso el de número más bajo y el otro lo rodea.
		- Atascado (no avanza en 3 segundos): marcha atrás suave solo si detrás hay sitio y, después, un rodeo."""
		sim = self.sim
		d = v.datos
		r = float(d.get("radio", 2))
		vmax = max(float(d.get("velocidad_max", 10)), 1.0)
		acel = max(float(d.get("aceleracion", 3)), 0.5)
		directo = geo.rumbo_hacia(v.pos[0], v.pos[1], punto[0], punto[1])
		quiero = c.rodeo_rumbo if sim.t < getattr(c, "rodeo_hasta", 0.0) else directo
		vel = max(v.velocidad, 0.0)
		largo = geo.limitar(vel * vel / (4 * acel) + vel * 0.4 + r + 5, r + 7, 40.0)
		# Mirar por delante cuesta: se hace cada tres pasos (una décima de segundo) y entre medias se usa lo último visto.
		vista = getattr(c, "vista_veh", None)
		if vista is None or vista[0] != v.id or (sim.ticks + v.id) % 3 == 0:
			cerca = self._vehiculos_cerca(v, largo)
			hasta_punto = math.hypot(punto[0] - v.pos[0], punto[1] - v.pos[1])
			libre, motivo, otro = self._hueco(v, quiero, largo, cerca)
			ceder = False
			limite_vel = vmax
			if libre < min(largo, hasta_punto + r):
				sigue = None
				if otro is not None and abs(otro.velocidad) > 1.0:
					misma = abs(geo.dif_angulo(otro.rumbo, quiero)) < 60 and otro.velocidad > 0
					if misma:
						sigue = otro                          # va hacia el mismo lado: detrás de él, a su paso
					elif v.id < otro.id:
						ceder = True                          # se cruzan: cede el de número más bajo
				if sigue is not None:
					limite_vel = max(0.0, sigue.velocidad * 0.9) + math.sqrt(max(0.0, 4 * acel * (libre - 1.5)))
				elif not ceder:
					mejor = None
					for delta in (20, 40, 60, 90):
						for lado in (c.lado, -c.lado):
							rr = geo.norm_rumbo(directo + delta * lado)
							if self._hueco(v, rr, largo, cerca)[0] >= largo - 0.01:
								mejor = (rr, lado)
								break
						if mejor:
							break
					if mejor is not None:
						c.rodeo_rumbo, c.lado = mejor
						c.rodeo_hasta = sim.t + 1.5
						quiero = mejor[0]
			# Lo que queda libre en la dirección en que se mueve de verdad: no pasar de la velocidad a la que aún se para.
			libre_ya = libre if abs(geo.dif_angulo(v.rumbo, quiero)) < 8 else self._hueco(v, v.rumbo, largo, cerca)[0]
			limite_vel = min(limite_vel, math.sqrt(max(0.0, 4 * acel * (libre_ya - 1.5))))
			c.vista_veh = vista = (v.id, limite_vel, ceder, libre_ya)
		_, limite_vel, ceder, libre_ya = vista
		rel = geo.dif_angulo(v.rumbo, quiero)
		e.lateral = geo.limitar(rel / 30.0, -1, 1)
		e.adelante = geo.limitar(1.0 - abs(rel) / 60.0, 0.15, 1.0)  # frenar para girar
		lejos = math.hypot(c.destino[0] - v.pos[0], c.destino[1] - v.pos[1]) if c.destino else 0
		if lejos < 40:
			e.adelante = min(e.adelante, 0.4)
		if ceder:
			limite_vel = 0.0
		e.adelante = min(e.adelante, limite_vel / vmax)
		if e.adelante < 0.05 and libre_ya < r + 3 and abs(rel) > 30 and d.get("locomocion") == "oruga":
			e.adelante = 0.0                                   # un tanque gira sobre sí mismo hacia el rodeo
		# Atasco de vehículo: marcha atrás suave (no tan deprisa como para chocar) y después un rodeo.
		if sim.t < c.desatascar_hasta:
			e.adelante = -0.6 if self._hueco(v, v.rumbo + 180, r + 4)[0] >= r + 3.9 else 0.0
			e.lateral = -c.lado
			return
		if c.atasco_pos is None or sim.t - c.t_atasco > 3.0:
			if c.atasco_pos is not None and not ceder and math.hypot(v.pos[0] - c.atasco_pos[0], v.pos[1] - c.atasco_pos[1]) < 1.0:
				atras = self._hueco(v, v.rumbo + 180, r + 6)[0]
				c.lado = -c.lado if sim.t - getattr(c, "rodeo_hasta", -99.0) < 4.0 else self.rng.choice((-1, 1))
				if atras >= r + 3:
					c.desatascar_hasta = sim.t + 1.5
				c.rodeo_rumbo = geo.norm_rumbo(directo + 60 * c.lado)
				c.rodeo_hasta = sim.t + (1.5 if atras >= r + 3 else 0.0) + 2.5
			c.atasco_pos = list(v.pos)
			c.t_atasco = sim.t

	def _artilleria(self, s, c, v, a, e, dt, naval=False) -> None:
		"""Artillería y cañón naval: elevación por la fórmula balística hacia una bandera enemiga a tiro."""
		sim = self.sim
		r = a.ranura
		if r is None:
			return
		d = r.datos
		vel = float(d.get("velocidad", 140))
		grav = 9.81 * float(d.get("gravedad", 1))
		alcance_max = vel * vel / grav * 0.95
		blanco = None
		for b in sim.banderas:
			if b["dueño"] != s.equipo:
				dist = math.hypot(b["pos"][0] - v.pos[0], b["pos"][1] - v.pos[1])
				if 150 < dist < min(alcance_max, float(d.get("alcance", 1500))):
					blanco = b
					break
		if blanco is None:
			if naval:
				return
			c.pendiente_usar = sim.t - c.t_visto > 30
			return
		dist = math.hypot(blanco["pos"][0] - v.pos[0], blanco["pos"][1] - v.pos[1])
		elev = math.degrees(0.5 * math.asin(min(1.0, grav * dist / (vel * vel))))
		lo, hi = LIMITES_ELEVACION.get(d.get("arquetipo", "artilleria"), (3, 65))
		elev = geo.limitar(elev, lo, hi)
		quiero = geo.rumbo_hacia(v.pos[0], v.pos[1], blanco["pos"][0], blanco["pos"][1]) + self.rng.gauss(0, 1.0)
		g = 60 * dt
		e.giro_delta = geo.limitar(geo.dif_angulo(a.rumbo, quiero), -g, g)
		e.cabeceo_delta = geo.limitar(elev - a.cabeceo, -g, g)
		e.disparo = abs(geo.dif_angulo(a.rumbo, quiero)) < 2 and abs(elev - a.cabeceo) < 1.5

	@staticmethod
	def _tropas_a_bordo(v) -> int:
		"""Pasajeros que van a saltar a tierra: los de los asientos sin armas (los artilleros de las puertas se quedan)."""
		ads = v.datos.get("asientos", [])
		return sum(1 for k, a in enumerate(v.asientos) if k > 0 and a.ocupante is not None and not (k < len(ads) and ads[k].get("armas")))

	def _sitio_para_posarse(self, v, x: float, y: float) -> bool:
		"""Llano, seco, dentro del mapa y sin casas, árboles ni otros vehículos en el giro del rotor."""
		m = self.sim.mapa
		r = float(v.datos.get("radio", 6))
		if not m.dentro_mapa(x, y, 25):
			return False
		for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
			if m.es_agua(x + dx, y + dy) or m.pendiente(x + dx, y + dy) > 9:
				return False
		hueco = r + 5
		for k in range(8):
			a = math.tau * k / 8
			if m.edificio_en(x + math.cos(a) * hueco, y + math.sin(a) * hueco) is not None:
				return False
		if m.edificio_en(x, y) is not None:
			return False
		vistos = set()
		for dx, dy in ((0, 0), (hueco, hueco), (-hueco, hueco), (hueco, -hueco), (-hueco, -hueco)):
			for o in m.obstaculos_cerca(x + dx, y + dy):
				if id(o) not in vistos:
					vistos.add(id(o))
					if math.hypot(o.x - x, o.y - y) < o.radio + r + 2:
						return False
		for o in self.sim.vehiculos.values():
			if o is not v and not o.destruido and (o.categoria != "aire" or o.en_suelo) and math.hypot(o.pos[0] - x, o.pos[1] - y) < r + 12:
				return False
		for cc in self.cerebros.values():                  # ni donde va a posarse otro helicóptero
			lz = getattr(cc, "heli_lz", None)
			if lz is not None and getattr(cc, "heli_de", None) != v.id and math.hypot(lz[0] - x, lz[1] - y) < 2 * r + 10:
				return False
		return True

	def _zona_aterrizaje(self, v, centro, radio_max: float = 160.0):
		"""El sitio más cercano a «centro» donde posarse sin peligro (anillos cada 12 metros). None si no hay ninguno."""
		for dist in range(0, int(radio_max) + 1, 12):
			n = 1 if dist == 0 else max(8, int(math.tau * dist / 14))
			giro = self.rng.random() * math.tau
			for k in range(n):
				a = giro + math.tau * k / n
				x, y = centro[0] + math.cos(a) * dist, centro[1] + math.sin(a) * dist
				if self._sitio_para_posarse(v, x, y):
					return (x, y)
		return None

	def _techo_delante(self, v, rumbo: float, largo: float) -> float:
		"""Lo más alto (terreno, tejados y copas de los árboles) en el camino del helicóptero, desde donde está hasta «largo»."""
		m = self.sim.mapa
		dx, dy, _ = geo.direccion(rumbo)
		alto = -1e9
		dist = 0.0
		while dist <= largo:
			x, y = v.pos[0] + dx * dist, v.pos[1] + dy * dist
			h = m.altura(x, y)
			e = m.edificio_en(x, y)
			if e is not None:
				h = max(h, e.techo)
			for o in m.obstaculos_cerca(x, y):
				h = max(h, o.z + o.alto)
			alto = max(alto, h)
			dist += 10.0
		return alto

	def _pilotar_helicoptero(self, s, c, v, e: Entrada, dt, objetivo_pos) -> Entrada:
		"""Helicóptero (1.4.7): despega en vertical hasta unos 20 metros, vuela a unos 45 metros sobre lo más alto que tenga
		delante (terreno, tejados y copas), elige una vez un sitio llano, seco y despejado cerca de la bandera, se para
		encima y baja despacio; espera a que salten los pasajeros y vuelve a la base a por más. Vacío y sin armas espera en
		la base a que suba alguien (si en 20 segundos no sube nadie, va a la bandera de todos modos). Si lleva armas, dispara a lo que vea de camino.
		Antes salía a toda velocidad a ras de los árboles, solo miraba el suelo de debajo y se posaba donde estuviera:
		en cuestas, entre árboles o al lado de una casa."""
		sim = self.sim
		m = sim.mapa
		d = v.datos
		vmax = max(float(d.get("velocidad_max", 55)), 1.0)
		suelo = m.suelo(v.pos[0], v.pos[1], v.pos[2] + 1)[0]
		agl = v.pos[2] - suelo
		destino = c.destino or (m.tamano / 2, m.tamano / 2)
		dist = math.hypot(destino[0] - v.pos[0], destino[1] - v.pos[1])
		tropas = self._tropas_a_bordo(v)
		volver = bool(getattr(c, "heli_volver", False))
		if v.en_suelo:
			c.t_posado = getattr(c, "t_posado", 0.0) + dt
			c.llegado = dist < 160
			c.heli_lz = c.heli_lz_de = None                 # posado: el sitio queda libre; al despegar se elige otro
			vienen = any(cc.tarea == ("vehiculo", v.id) and cc.id != s.id for cc in self.cerebros.values())
			if volver and c.llegado:
				if c.t_posado > (45 if vienen else 20):
					c.heli_ir = True                    # en la base y no sube nadie: va a la bandera de todos modos
					c.heli_volver = False
					e.cabeceo = 1.0
					c.t_posado = 0.0
					c.heli_despega = True
				return e
			if getattr(c, "heli_ir", False) and c.llegado:
				c.heli_ir = False                       # ya está en la bandera: desde aquí, de vuelta a la base
			if c.t_posado > (14 if c.llegado and tropas else 12 if vienen else 3) or (c.llegado and tropas == 0 and c.t_posado > 6):
				e.cabeceo = 1.0
				c.t_posado = 0.0
				c.heli_despega = True
			return e
		c.llegado = False
		posarse = volver or tropas > 0 or getattr(c, "heli_ir", False)
		# El sitio donde posarse: se elige una vez por destino (y otra si se ocupa).
		clave = (round(destino[0]), round(destino[1]))
		if posarse and dist < 500 and (getattr(c, "heli_lz_de", None) != clave or (c.heli_lz is not None and dist > 30
				and math.hypot(c.heli_lz[0] - v.pos[0], c.heli_lz[1] - v.pos[1]) < 60 and sim.ticks % 30 == 0
				and not self._sitio_para_posarse(v, *c.heli_lz))):
			c.heli_lz_de = clave
			c.heli_de = v.id
			c.heli_lz = None
			c.heli_lz = self._zona_aterrizaje(v, destino, 160.0) or self._zona_aterrizaje(v, destino, 320.0)
		lz = getattr(c, "heli_lz", None) if posarse and getattr(c, "heli_lz_de", None) == clave else None
		meta = lz if lz is not None else destino
		dmeta = math.hypot(meta[0] - v.pos[0], meta[1] - v.pos[1])
		quiero = geo.rumbo_hacia(v.pos[0], v.pos[1], meta[0], meta[1])
		armado = bool(v.asientos[0].ranuras)
		if armado and not posarse and objetivo_pos is not None and sim.t - c.t_visto < 2:
			quiero = geo.rumbo_hacia(v.pos[0], v.pos[1], objetivo_pos[0], objetivo_pos[1])   # encarar al enemigo para tirarle
		rel = geo.dif_angulo(v.rumbo, quiero)
		e.lateral = geo.limitar(rel / 25.0, -1, 1)
		# Altura segura: 45 metros sobre el suelo y 30 sobre lo más alto que tenga delante.
		vista = max(60.0, abs(v.velocidad) * 5)
		alto_delante = self._techo_delante(v, v.rumbo, vista)
		if abs(rel) > 20:
			alto_delante = max(alto_delante, self._techo_delante(v, quiero, vista))
		z_crucero = max(suelo + 45, alto_delante + 30)
		if getattr(c, "heli_despega", False):
			if agl < 18:
				e.adelante = 0.0                          # recién despegado: primero arriba, en vertical
				e.cabeceo = 1.0
				return e
			c.heli_despega = False
		if posarse and lz is not None and dmeta < 260:
			# Aproximación: cada vez más despacio y más bajo hasta pararse encima del sitio; después, bajar despacio.
			e.adelante = min(1.0, 0.3 * dmeta / vmax) if abs(rel) < 45 else 0.0
			if dmeta < 10 and abs(v.velocidad) < 5:
				e.cabeceo = -0.6 if agl > 12 else -0.35
				e.adelante = min(e.adelante, 0.05)
			else:
				suelo_lz = m.suelo(lz[0], lz[1])[0]
				z_quiero = max(min(z_crucero, suelo_lz + max(12.0, dmeta * 0.35)), alto_delante + 10)
				e.cabeceo = geo.limitar((z_quiero - v.pos[2]) / 8.0, -0.6, 1.0)
		else:
			if armado and not posarse:
				e.adelante = geo.limitar((dist - 50) / 80.0, 0.0, 1.0) if abs(rel) < 30 else 0.1
			else:
				e.adelante = 1.0 if abs(rel) < 30 else 0.2
			e.cabeceo = geo.limitar((z_crucero - v.pos[2]) / 10.0, -0.6, 1.0)
		if z_crucero - v.pos[2] > 15 or alto_delante + 8 > v.pos[2]:
			e.adelante = min(e.adelante, 0.25)            # una loma o un tejado delante: subir antes de seguir
		if objetivo_pos is not None and v.asientos[0].ranuras and sim.t - c.t_visto < 2:
			e.disparo = abs(geo.dif_angulo(v.rumbo, geo.rumbo_hacia(v.pos[0], v.pos[1], objetivo_pos[0], objetivo_pos[1]))) < 5
		return e

	def _pilotar(self, s, c, v, e: Entrada, dt, objetivo_pos, objetivo_veh) -> Entrada:
		"""Despegar, volar a altura de crucero hacia el objetivo y atacar en picado; sin aterrizar."""
		sim = self.sim
		if v.datos.get("locomocion") == "helicoptero":
			return self._pilotar_helicoptero(s, c, v, e, dt, objetivo_pos)

		m = sim.mapa
		suelo = m.suelo(v.pos[0], v.pos[1], v.pos[2] + 1)[0]
		agl = v.pos[2] - suelo
		d = v.datos
		if v.en_suelo:
			e.adelante = 1.0
			e.lateral = 0.0
			if v.velocidad > float(d.get("despegue", 42)) + 4:
				e.cabeceo = 0.8
			return e
		# Velocidad de crucero (0,6 de la máxima, 0,85 al atacar): a toda velocidad el círculo de giro de un caza pasa del
		# kilómetro y no cabe en el mapa.
		crucero = 0.85 if (objetivo_pos is not None and sim.t - c.t_visto < 3) else 0.6
		e.adelante = 1.0 if v.velocidad < float(d.get("velocidad_max", 120)) * crucero else 0.0
		destino = c.destino or (m.tamano / 2, m.tamano / 2)
		ataque = False
		if objetivo_pos is not None and sim.t - c.t_visto < 3:
			destino = (objetivo_pos[0], objetivo_pos[1])
			dh = math.hypot(objetivo_pos[0] - v.pos[0], objetivo_pos[1] - v.pos[1])
			ataque = dh < 650
		altura_deseada = 160.0
		if ataque:
			quiero_cab = geo.cabeceo_hacia(v.pos, objetivo_pos)
			quiero_cab = max(quiero_cab, -45)
			if agl < 70:
				quiero_cab = 20.0
				ataque = False
		else:
			quiero_cab = geo.limitar((altura_deseada - agl) * 0.15, -15, 25)
		if agl < 45:
			quiero_cab = max(quiero_cab, 18.0)
		quiero_r = geo.rumbo_hacia(v.pos[0], v.pos[1], destino[0], destino[1])
		# 1.4.11 (foro, Def-Leppard, «Los del 303»): si dentro de unos segundos se saldría del mapa, vira hacia el centro.
		# Antes pasaba de largo el destino y se iba a dos o tres kilómetros fuera, y quien lo buscaba no lo encontraba.
		va = geo.direccion(v.rumbo)
		if not m.dentro_mapa(v.pos[0] + va[0] * max(350.0, v.velocidad * 8), v.pos[1] + va[1] * max(350.0, v.velocidad * 8), 60) and not ataque:
			quiero_r = geo.rumbo_hacia(v.pos[0], v.pos[1], m.tamano / 2, m.tamano / 2)
		rel = geo.dif_angulo(v.rumbo, quiero_r)
		alabeo_q = geo.limitar(rel * 1.4, -55, 55) if agl > 30 else geo.limitar(rel, -20, 20)
		e.giro = geo.limitar((alabeo_q - v.alabeo) / 25.0, -1, 1)
		e.cabeceo = geo.limitar((quiero_cab - v.cabeceo) / 12.0, -1, 1)
		if ataque and abs(rel) < 4 and abs(geo.cabeceo_hacia(v.pos, objetivo_pos) - v.cabeceo) < 4:
			e.disparo = True
			if objetivo_veh is not None and v.asientos[0].ranuras and len(v.asientos[0].ranuras) > 1 and agl < 250 and self.rng.random() < 0.05:
				e.acciones.append("arma:2")
		elif v.asientos[0].arma_actual != 0 and self.rng.random() < 0.1:
			e.acciones.append("arma:1")
		return e


def c_defiende(sim, s, v) -> bool:
	"""¿Tiene sentido ocupar este nido de ametralladora? Si está en una bandera propia en disputa o con enemigos cerca."""
	for b in sim.banderas:
		if b["dueño"] == s.equipo and math.hypot(b["pos"][0] - v.pos[0], b["pos"][1] - v.pos[1]) < 40:
			return b.get("disputa") or sim.rng.random() < 0.05
	return False
