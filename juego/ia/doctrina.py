"""Doctrina de cada ejército (1.4.0): lo que hace distinto a un alemán, un soviético, un japonés o un guerrillero del
Viet Cong. Todo sale de la sección «doctrina» de data/datos/ia.json (con los niveles de dificultad encima) y de la
investigación adjuntos/investigacion_ia_enemiga.md (apartados 1.5 a 1.15, 2 y 4.6 a 4.13).

``bots.Comandante`` crea una ``Doctrina`` y la llama desde unos pocos sitios:

- ``paso``: cada paso (coraje ante la supresión) y cada medio segundo el estado de las escuadras (fuego y movimiento,
  golpe y retirada), las oleadas, las banderas perdidas (contraataque), los avisos por radio con retardo y la petición
  de artillería de los observadores.
- ``decidir``: papeles de cada vida (francotirador apostado, zapador, segunda línea de la defensa en profundidad) y las
  trampas.
- ``combate``, ``retener_fuego``, ``companero``...: lo que cambia en cada paso de un bot que combate.

Reglas de justicia para quien juega de oído (ia.json, «justicia», e investigación 4.13): ningún comportamiento nuevo
hiere sin aviso. La artillería llega con error, retardo y silbido; las trampas son de estacas (hieren, no matan con la
vida llena); el fuego de supresión contra una persona pasa silbando cerca, no encima; las oleadas, las cargas y las
retiradas se gritan; el que se infiltra hace ruido de pasos al moverse; y quien no ha sido oído por la persona solo
dispara avisos durante ``retardo_ficha_si_jugador_no_conoce_al_tirador``.
"""
from __future__ import annotations

import math
import zlib

from ..mundo import geometria as geo
from ..simulacion import datos
from ..simulacion.entidades import distancia
from . import tactica

ARBOLES = ("arbol", "palmera", "bambu", "abeto")
EQUIPOS = ("A", "B")
HORA_NOCHE = {"noche": 1.0, "atardecer": 0.5, "amanecer": 0.5}


def num(p: dict, k: str, d: float = 0.0) -> float:
	"""Un número de la doctrina (los sí/no cuentan como 1/0)."""
	v = p.get(k, d)
	if isinstance(v, bool):
		return 1.0 if v else 0.0
	try:
		return float(v)
	except (TypeError, ValueError):
		return float(d)


def par(p: dict, k: str, d: tuple) -> tuple[float, float]:
	v = p.get(k)
	if isinstance(v, (list, tuple)) and len(v) >= 2:
		return float(v[0]), float(v[1])
	return d


def postura_hacia(actual: str, quiero: str) -> str | None:
	"""La acción que lleva de una postura a otra (agachar y tumbar alternan con «de pie»)."""
	if actual == quiero:
		return None
	if quiero == "pie":
		return "agachar" if actual == "agachado" else "tumbar"
	return "agachar" if quiero == "agachado" else "tumbar"


class Doctrina:
	def __init__(self, cmd):
		self.cmd = cmd
		self.sim = cmd.sim
		self.rng = cmd.rng
		self.escuadras: dict = {}                 # (equipo, escuadra) -> estado del combate de la escuadra
		self.salida_oleada = {eq: -99.0 for eq in EQUIPOS}
		self.prox_oleada = {eq: 0.0 for eq in EQUIPOS}
		self.grito_oleada = {eq: -99.0 for eq in EQUIPOS}
		self.dueños: dict = {}                    # bandera -> dueño la última vez que se miró
		self.perdidas: dict = {}                  # bandera -> (equipo que la perdió, segundo)
		self.vistos: dict = {eq: {} for eq in EQUIPOS}   # id enemigo -> segundo en que su equipo lo detectó
		self.lideres: dict = {}                   # (equipo, escuadra) -> id de la persona que la manda
		self.t_lento = 0.0
		self.t_art = {eq: 8.0 for eq in EQUIPOS}
		self._apoyo: dict = {}
		# Contadores para las pruebas y el registro.
		self.peticiones_artilleria = 0
		self.trampas_puestas = 0
		self.retiradas = 0
		self.oleadas = 0

	# ------------------------------------------------------------------ utilidades
	def p(self, eq: str) -> dict:
		return self.cmd.perfil(eq)

	def noche(self) -> float:
		return HORA_NOCHE.get(str(self.sim.opciones.get("hora", "dia")), 0.0)

	@staticmethod
	def azar(s, clave: str) -> float:
		"""Un número de 0 a 1 fijo para este soldado en esta vida (así un papel no cambia a cada decisión)."""
		return zlib.crc32(f"{s.id}:{clave}:{s.t_aparicion:.2f}".encode()) / 4294967296.0

	def grito(self, s, clave: str) -> None:
		"""Un grito de combate en 3D desde el bot (el cliente lo dice con su voz si está cerca)."""
		self.sim.evento("bot_grita", clave=clave, quien=s.id, equipo=s.equipo, pos=[round(v, 1) for v in s.pos])

	def lider_humano(self, s):
		"""La persona que manda el pelotón de este bot (sus compañeros), o None."""
		if not s.es_bot or not s.escuadra:
			return None
		hid = self.lideres.get((s.equipo, s.escuadra))
		return self.sim.soldados.get(hid) if hid is not None else None

	def conocido(self, eq: str, sid: int) -> bool:
		"""¿El equipo sabe de este enemigo por radio? Lo que ve un compañero tarda «retardo_radio_s» en llegar a los demás."""
		sim = self.sim
		if not sim.detectado(eq, sid):
			return False
		t0 = self.vistos.get(eq, {}).get(sid)
		if t0 is None:
			return False
		return sim.t - t0 >= num(self.p(eq), "retardo_radio_s", 0.0)

	def _rival(self, eq: str) -> str:
		return "B" if eq == "A" else "A"

	@staticmethod
	def _ir(s, e, punto, correr: bool = False, fuerza: float = 1.0) -> None:
		"""Moverse hacia un punto sin dejar de mirar hacia donde se mira (avanzar y desplazarse de lado)."""
		rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], punto[0], punto[1]))
		e.adelante = math.cos(math.radians(rel)) * fuerza
		e.lateral = math.sin(math.radians(rel)) * fuerza
		e.correr = correr

	@staticmethod
	def _rumbo(s, e, rumbo: float, fuerza: float = 1.0) -> None:
		rel = geo.dif_angulo(s.rumbo, rumbo)
		e.adelante = math.cos(math.radians(rel)) * fuerza
		e.lateral = math.sin(math.radians(rel)) * fuerza

	def _postura(self, s, c, e, quiero: str) -> None:
		a = postura_hacia(s.postura, quiero)
		if a and self.sim.t - getattr(c, "_t_postura", -9.0) > 1.0:
			c._t_postura = self.sim.t
			e.acciones.append(a)

	def _valido(self, x: float, y: float) -> bool:
		m = self.sim.mapa
		return m.dentro_mapa(x, y, 6) and not m.es_agua(x, y) and m.edificio_en(x, y) is None and \
			m.choque_obstaculo(x, y, m.altura(x, y)) is None

	# ------------------------------------------------------------------ cada paso
	def paso(self, dt: float) -> None:
		sim = self.sim
		# Coraje (recuperacion_supresion, el «courage» de Arma): la simulación baja la supresión 0,3 por segundo; cada
		# nivel se recupera más deprisa o más despacio que eso.
		for sid in self.cmd.cerebros:
			s = sim.soldados.get(sid)
			if s is None or not s.vivo or s.supresion <= 0:
				continue
			r = num(self.p(s.equipo), "recuperacion_supresion", 0.5)
			s.supresion = min(1.0, max(0.0, s.supresion - 0.3 * (r - 0.5) * dt))
		if sim.t < self.t_lento:
			return
		self.t_lento = sim.t + 0.5
		self._apoyo.clear()
		self._lideres()
		self._radio()
		self._banderas()
		self._oleadas()
		self._escuadras()
		self._rescates()
		for eq in EQUIPOS:
			if sim.t >= self.t_art[eq]:
				self.t_art[eq] = sim.t + 4.0
				try:
					self._artilleria(eq)
				except Exception:
					from ..nucleo import registro
					registro.log("bots").exception("Fallo al pedir artillería")

	def _lideres(self) -> None:
		self.lideres = {(s.equipo, s.escuadra): s.id for s in self.sim.soldados.values() if not s.es_bot and s.escuadra}

	def _radio(self) -> None:
		sim = self.sim
		for eq in EQUIPOS:
			det = sim.detectados.get(eq, {})
			v = self.vistos[eq]
			for k, hasta in det.items():
				if hasta > sim.t and k not in v:
					v[k] = sim.t
			for k in [k for k in v if det.get(k, 0) <= sim.t]:
				del v[k]

	def _banderas(self) -> None:
		for i, b in enumerate(self.sim.banderas):
			antes = self.dueños.get(i)
			if antes in EQUIPOS and antes != b["dueño"]:
				self.perdidas[i] = (antes, self.sim.t)
			self.dueños[i] = b["dueño"]

	def bonus_bandera(self, s, i: int) -> float:
		"""Contraataque: una bandera que su equipo acaba de perder atrae a los que están cerca (alemanes sobre todo)."""
		pd = self.perdidas.get(i)
		if not pd or pd[0] != s.equipo or self.sim.t - pd[1] > 90:
			return 0.0
		ca = num(self.p(s.equipo), "contraataque", 0.0)
		b = self.sim.banderas[i]
		if ca <= 0 or math.hypot(b["pos"][0] - s.pos[0], b["pos"][1] - s.pos[1]) > 300:
			return 0.0
		return 900.0 * ca if self.azar(s, f"ca{i}") < ca else 0.0

	# ------------------------------------------------------------------ oleadas (URSS, Japón)
	def _oleadas(self) -> None:
		sim = self.sim
		for eq in EQUIPOS:
			p = self.p(eq)
			if not p.get("oleadas"):
				continue
			if sim.t >= self.prox_oleada[eq]:
				self.salida_oleada[eq] = sim.t
				self.prox_oleada[eq] = sim.t + max(5.0, num(p, "oleada_intervalo_s", 20.0))

	def esperar_oleada(self, s) -> bool:
		"""Con «oleadas», los caídos no vuelven uno a uno: esperan a la siguiente oleada y salen todos juntos."""
		p = self.p(s.equipo)
		if not p.get("oleadas") or s.muertes == 0 or s.papel or self.lider_humano(s) is not None:
			return False                                   # el pelotón de una persona vuelve con ella, no en oleada
		return self.sim.t - self.salida_oleada.get(s.equipo, -99.0) > 3.0

	def tras_aparecer(self, s, c) -> None:
		sim = self.sim
		p = self.p(s.equipo)
		if p.get("oleadas") and s.muertes > 0 and sim.t - self.salida_oleada.get(s.equipo, -99.0) <= 3.5:
			c.oleada_hasta = sim.t + num(p, "oleada_carga_s", 40.0)
			if self.grito_oleada[s.equipo] < self.salida_oleada[s.equipo]:
				self.grito_oleada[s.equipo] = sim.t
				self.oleadas += 1
				sim.evento("carga", pos=list(s.pos), equipo=s.equipo, quien=s.id, oleada=True)

	# ------------------------------------------------------------------ escuadras: fuego y movimiento, golpe y retirada
	def _escuadras(self) -> None:
		sim = self.sim
		grupos: dict = {}
		for sid, c in self.cmd.cerebros.items():
			s = sim.soldados.get(sid)
			if s is None or not s.escuadra or s.equipo not in EQUIPOS or (s.equipo, s.escuadra) in self.lideres:
				continue                                  # el pelotón de una persona lo manda ella
			grupos.setdefault((s.equipo, s.escuadra), []).append((s, c))
		for k in [k for k in self.escuadras if k not in grupos]:
			del self.escuadras[k]
		for k, miembros in grupos.items():
			self._escuadra(k, miembros)

	def _escuadra(self, k, miembros) -> None:
		sim = self.sim
		p = self.p(k[0])
		st = self.escuadras.setdefault(k, {"t_contacto": None, "ids": set(), "fym": False, "fase": 0, "t_fase": 0.0, "dur": 4.0,
										   "fuego": False, "t_calma": 0.0, "descanso": 0.0, "orden": [], "iniciativa": False})
		vivos = [(s, c) for s, c in miembros if s.vivo and s.vehiculo is None and not s.incapacitado]
		st["orden"] = sorted(s.id for s, _ in vivos)
		en_combate = [1 for s, c in vivos if c.enemigo is not None and sim.t - c.t_visto < 3]
		if en_combate:
			st["t_calma"] = sim.t
			if st["t_contacto"] is None:
				st.update(t_contacto=sim.t, ids={s.id for s, _ in vivos}, fuego=False, fase=0, t_fase=sim.t, dur=self.rng.uniform(3, 5),
						  iniciativa=False)
				coord = num(p, "coordinacion", 0.5)
				st["fym"] = len(vivos) >= 2 and self.rng.random() < num(p, "fuego_y_movimiento", 0.0) * (0.4 + 0.6 * coord)
		elif st["t_contacto"] is not None and sim.t - st["t_calma"] > 15:
			st["t_contacto"] = None
			st["fym"] = False
		if st["t_contacto"] is None or not vivos:
			return
		if any(sim.t - getattr(c, "t_disparo", -99.0) < 1.0 for _, c in vivos):
			st["fuego"] = True
		# Fuego y movimiento: dos grupos que se turnan cada 3 a 5 segundos; uno dispara mientras el otro avanza.
		if st["fym"] and len(vivos) >= 2 and sim.t - st["t_fase"] > st["dur"]:
			st["fase"] = 1 - st["fase"]
			st["t_fase"] = sim.t
			st["dur"] = self.rng.uniform(3, 5)
			mueven = [sid for i, sid in enumerate(st["orden"]) if i % 2 == st["fase"]]
			if mueven:
				self.grito(sim.soldados[mueven[0]], "grito_vamos")
		# Golpe y retirada (Viet Cong): tras «golpe_y_retirada_s» de combate o al perder «bajas_para_retirada» de la
		# escuadra, se retiran. «iniciativa»: si les atacan antes de que ellos abran fuego, rompen el contacto.
		golpe = num(p, "golpe_y_retirada_s", 0.0)
		ini = num(p, "iniciativa", 0.0)
		if (golpe <= 0 and ini <= 0) or sim.t < st["descanso"]:
			return
		t0 = st["t_contacto"]
		caidos = sum(1 for sid in st["ids"] if (o := sim.soldados.get(sid)) is None or not o.vivo or o.incapacitado)
		motivo = ""
		if golpe > 0 and sim.t - t0 > golpe:
			motivo = "tiempo"
		elif golpe > 0 and caidos and caidos / max(1, len(st["ids"])) >= num(p, "bajas_para_retirada", 0.2):
			motivo = "bajas"
		elif ini > 0 and not st["fuego"] and not st["iniciativa"] and any(s.ultimo_daño > t0 for s, _ in vivos):
			st["iniciativa"] = True
			if self.rng.random() < ini * 0.6:
				motivo = "iniciativa"
		if motivo:
			self._retirada_escuadra(vivos, p, st, motivo)

	def papel_fym(self, s, c) -> str | None:
		"""En fuego y movimiento: «mueve» (avanza sin disparar) o «fuego» (base de fuego quieta). None si no."""
		st = self.escuadras.get((s.equipo, s.escuadra))
		if not st or not st["fym"] or st["t_contacto"] is None or s.id not in st["orden"]:
			return None
		return "mueve" if st["orden"].index(s.id) % 2 == st["fase"] else "fuego"

	def _retirada_escuadra(self, vivos, p, st, motivo: str) -> None:
		sim = self.sim
		st["descanso"] = sim.t + 45
		st["t_contacto"] = None
		st["fym"] = False
		self.retiradas += 1
		heridas_activas = bool(sim.opciones.get("heridas", False))
		primero = True
		for s, c in vivos:
			if not s.es_bot:
				continue
			dest = self._punto_retirada(s, c, p)
			c.dest_retirada = dest
			c.motivo_retirada = motivo
			c.retirada_hasta = sim.t + 25
			c.recoger = None
			if p.get("recuperar_caidos") and heridas_activas:
				caido = min((o for o in sim.soldados.values() if o.equipo == s.equipo and o.vivo and o.incapacitado and o.arrastrado_por is None
							 and distancia(o.pos, s.pos) < 20), key=lambda o: distancia(o.pos, s.pos), default=None)
				if caido is not None and not any(getattr(cc, "recoger", None) == caido.id for cc in self.cmd.cerebros.values()):
					c.recoger = caido.id
			self.cmd._fijar(c, ("retirada", 0), dest)
			if primero:
				primero = False
				sim.evento("retirada", pos=list(s.pos), equipo=s.equipo, quien=s.id, motivo=motivo)

	def _punto_retirada(self, s, c, p) -> tuple:
		"""A una entrada de túnel propia si hay una cerca (Viet Cong, Vietnam del Norte); si no, lejos del enemigo y hacia
		su base."""
		sim = self.sim
		if p.get("tuneles"):
			tun = [t for t in getattr(sim, "tuneles", []) if t.get("equipo") == s.equipo and not t.get("destruido")]
			if tun:
				t = min(tun, key=lambda t: math.hypot(t["pos"][0] - s.pos[0], t["pos"][1] - s.pos[1]))
				if math.hypot(t["pos"][0] - s.pos[0], t["pos"][1] - s.pos[1]) < 400:
					return (t["pos"][0], t["pos"][1])
		vx = vy = 0.0
		if c.ultima_pos is not None:
			vx, vy = s.pos[0] - c.ultima_pos[0], s.pos[1] - c.ultima_pos[1]
			n = math.hypot(vx, vy) or 1.0
			vx, vy = vx / n, vy / n
		base = sim.mapa.bases.get(s.equipo, {}).get("pos")
		if base is not None:
			bx, by = base[0] - s.pos[0], base[1] - s.pos[1]
			n = math.hypot(bx, by) or 1.0
			vx, vy = vx + bx / n, vy + by / n
		n = math.hypot(vx, vy)
		if n < 1e-6:
			a = self.rng.uniform(0, math.tau)
			vx, vy, n = math.cos(a), math.sin(a), 1.0
		T = sim.mapa.tamano
		return (geo.limitar(s.pos[0] + vx / n * 110, 10, T - 10), geo.limitar(s.pos[1] + vy / n * 110, 10, T - 10))

	def en_retirada(self, s, c) -> None:
		"""Mientras se retira: primero a por el compañero caído (si lo hay, para arrastrarlo) y luego al punto de retirada."""
		sim = self.sim
		rid = getattr(c, "recoger", None)
		if rid is not None:
			h = sim.soldados.get(rid)
			if h is None or not h.vivo or not h.incapacitado or s.arrastrando == rid or h.arrastrado_por not in (None, s.id):
				c.recoger = None
			else:
				if distancia(h.pos, s.pos) < 1.8:
					c.pendiente_usar = True                   # agarrarlo y arrastrarlo
					s.agarrar_a = h.id
					c.recoger = None
				else:
					self.cmd._fijar(c, ("recoger", rid), (h.pos[0], h.pos[1]))
				return
		dest = getattr(c, "dest_retirada", None)
		if dest is not None:
			self.cmd._fijar(c, ("retirada", 0), dest)

	# ------------------------------------------------------------------ papeles de cada vida
	def al_aparecer(self, s, c) -> None:
		c._t_vida = s.t_aparicion
		c.rol = ""
		c.puesto = None
		c.zap_obj = None
		c.t_rol = 0.0
		c.recoger = None
		c.dest_retirada = None
		c.t_fuego0 = None
		c.reubicar_hasta = 0.0
		c.cebos = 0
		c.colocar_carga = False
		if s.papel or self.lider_humano(s) is not None or self.sim.t < getattr(c, "oleada_hasta", 0.0):
			return
		sim = self.sim
		p = self.p(s.equipo)
		noche = self.noche()
		if s.clase == "reconocimiento" and (p.get("francotirador_arbol") is True or self.azar(s, "tirador") < num(p, "francotiradores", 0.0)):
			c.rol = "francotirador"
		elif p.get("zapadores") and s.clase in ("ingeniero", "comando") and self.azar(s, "zapador") < 0.3 + 0.5 * noche:
			c.rol = "zapador"
		elif s.clase != "medico" and self.azar(s, "infiltrar") < num(p, "infiltracion", 0.0) * (0.35 + 0.65 * noche):
			c.rol = "infiltrador"
		elif s.clase != "medico" and sim.banderas and self.azar(s, "profundidad") < num(p, "defensa_profundidad", 0.0) * 0.25:
			c.rol = "profundidad"

	def decidir(self, s, c) -> bool:
		"""Tareas de la doctrina. True si ha fijado la tarea de este bot (las de siempre no se miran)."""
		sim = self.sim
		if getattr(c, "_t_vida", None) != s.t_aparicion:
			self.al_aparecer(s, c)
		if sim.t >= c.retirada_hasta:
			c.dest_retirada = None
			if s.arrastrando is not None:
				c.pendiente_usar = True                   # ya a salvo: lo suelta
				return True
		p = self.p(s.equipo)
		combate = c.enemigo is not None and sim.t - c.t_visto < 3
		if c.rol == "zapador" and self._zapador(s, c):
			return True
		if c.rol == "francotirador" and self._francotirador(s, c, p):
			return True
		if c.rol == "profundidad" and self._profundidad(s, c, p):
			return True
		if not combate and self._trampas(s, c, p):
			return True
		return False

	def _frente(self, eq: str):
		"""La bandera propia más adelantada y la enemiga que tiene delante (o las bases si no hay)."""
		sim = self.sim
		propias = [b["pos"] for b in sim.banderas if b["dueño"] == eq]
		ajenas = [b["pos"] for b in sim.banderas if b["dueño"] != eq]
		base = sim.mapa.bases.get(eq, {}).get("pos")
		base_e = sim.mapa.bases.get(self._rival(eq), {}).get("pos")
		if not ajenas and base_e is not None:
			ajenas = [base_e]
		if not ajenas:
			return None
		if not propias:
			if base is None:
				return None
			propias = [base]
		propia = min(propias, key=lambda q: min(math.hypot(q[0] - a[0], q[1] - a[1]) for a in ajenas))
		ajena = min(ajenas, key=lambda a: math.hypot(propia[0] - a[0], propia[1] - a[1]))
		return (propia[0], propia[1]), (ajena[0], ajena[1]), base

	def _francotirador(self, s, c, p) -> bool:
		"""Francotirador apostado (Japón: en los árboles junto a los senderos; Viet Cong: pantallas que retrasan): un
		puesto fijo delante de sus líneas, quieto y oculto, que no dispara hasta tener al enemigo cerca."""
		if c.puesto is None or self.sim.t > c.t_rol:
			c.t_rol = self.sim.t + 120
			c.puesto = self._buscar_puesto(s, p)
		if c.puesto is None:
			c.rol = ""
			return False
		self.cmd._fijar(c, ("apostado", 0), c.puesto)
		return True

	def _buscar_puesto(self, s, p):
		fr = self._frente(s.equipo)
		if fr is None:
			return None
		(px, py), (ax, ay), _ = fr
		dx, dy = ax - px, ay - py
		total = math.hypot(dx, dy) or 1.0
		ux, uy = dx / total, dy / total
		libre = None
		for _ in range(8):
			avance = min(self.rng.uniform(40, 110), total * 0.45)
			lado = self.rng.uniform(-40, 40)
			ix, iy = px + ux * avance - uy * lado, py + uy * avance + ux * lado
			# Un árbol cerca (hasta unos 50 metros): el tirador se pone al otro lado del tronco, mirando al enemigo.
			mejor, md = None, 1e9
			for gx in range(-48, 49, 16):
				for gy in range(-48, 49, 16):
					for o in self.sim.mapa.obstaculos_cerca(ix + gx, iy + gy):
						if o.tipo in ARBOLES:
							d = math.hypot(o.x - ix, o.y - iy)
							if d < md:
								mejor, md = o, d
			if mejor is not None:
				x, y = mejor.x - ux * (mejor.radio + 0.7), mejor.y - uy * (mejor.radio + 0.7)
				if self._valido(x, y):
					return (x, y)
			if libre is None and self._valido(ix, iy):
				libre = (ix, iy)                              # sin árboles cerca: en el suelo, en ese punto
		return libre

	def _profundidad(self, s, c, p) -> bool:
		"""Defensa en profundidad (Alemania, URSS, Vietnam del Norte): una segunda línea 40 a 100 metros por detrás de la
		bandera más adelantada, agachada y esperando. Si la primera cae, contraataca."""
		sim = self.sim
		for i, (eq, t) in self.perdidas.items():
			if eq == s.equipo and sim.t - t < 90 and self.azar(s, f"ca{i}") < max(0.35, num(p, "contraataque", 0.0)):
				c.rol = ""                                    # contraataque: la lógica de banderas la elige (bonus_bandera)
				c.puesto = None
				return False
		if c.puesto is None or sim.t > c.t_rol:
			c.t_rol = sim.t + 60
			fr = self._frente(s.equipo)
			if fr is None:
				c.rol = ""
				return False
			(px, py), (ax, ay), base = fr
			if base is not None and math.hypot(base[0] - px, base[1] - py) > 30:
				bx, by = base[0] - px, base[1] - py
			else:
				bx, by = px - ax, py - ay
			n = math.hypot(bx, by) or 1.0
			bx, by = bx / n, by / n
			c.puesto = None
			for _ in range(6):
				d, lado = self.rng.uniform(40, 100), self.rng.uniform(-25, 25)
				x, y = px + bx * d - by * lado, py + by * d + bx * lado
				if self._valido(x, y):
					c.puesto = (x, y)
					break
			if c.puesto is None:
				c.rol = ""
				return False
		self.cmd._fijar(c, ("profundidad", 0), c.puesto)
		return True

	def en_puesto(self, s, c) -> bool:
		pu = getattr(c, "puesto", None)
		return pu is not None and c.rol in ("francotirador", "profundidad") and math.hypot(pu[0] - s.pos[0], pu[1] - s.pos[1]) < 3.5

	def _zapador(self, s, c) -> bool:
		"""Zapadores (Vietnam del Norte): se infiltran, sobre todo de noche, hasta un arma fija o un objetivo enemigo y le
		ponen una carga (la carga suena al ponerla y tarda 10 segundos en estallar)."""
		sim = self.sim
		if not any(tactica.es_familia(r.arma, "explosivo") and r.cargador + r.reserva > 0 for r in s.ranuras):
			c.rol = ""
			return False
		if c.zap_obj is None or sim.t > c.t_rol:
			c.t_rol = sim.t + 20
			c.zap_obj = self._blanco_sabotaje(s)
		if c.zap_obj is None:
			return False
		pos = self._pos_sabotaje(c.zap_obj)
		if pos is None:
			c.zap_obj = None
			return False
		if math.hypot(pos[0] - s.pos[0], pos[1] - s.pos[1]) < 3.2:
			c.colocar_carga = True
		self.cmd._fijar(c, ("sabotaje", c.zap_obj[1]), (pos[0], pos[1]))
		return True

	def _blanco_sabotaje(self, s):
		"""Armas fijas enemigas (nidos de ametralladora, antiaéreos, artillería: se ven en el mapa) y objetivos de misión."""
		sim = self.sim
		mejor, md = None, 500.0
		for v in sim.vehiculos.values():
			if v.destruido or v.categoria != "fijo" or not v.equipo or v.equipo == s.equipo or v.tipo == "portaaviones":
				continue
			d = math.hypot(v.pos[0] - s.pos[0], v.pos[1] - s.pos[1])
			if d < md:
				mejor, md = ("v", v.id), d
		for ob in sim.objetivos.values():
			if ob.destruido or ob.equipo == s.equipo or ob.tipo == "diana":
				continue
			d = math.hypot(ob.pos[0] - s.pos[0], ob.pos[1] - s.pos[1])
			if d < md:
				mejor, md = ("o", ob.id), d
		return mejor

	def _pos_sabotaje(self, obj):
		sim = self.sim
		if obj[0] == "v":
			v = sim.vehiculos.get(obj[1])
			return v.pos if v is not None and not v.destruido else None
		ob = sim.objetivos.get(obj[1])
		return ob.pos if ob is not None and not ob.destruido else None

	def actuar_previo(self, s, c, e) -> bool:
		"""Acciones de un paso que van antes que todo (curar al herido rescatado, poner la carga del zapador). True: la
		entrada ya está hecha."""
		if self._curar_rescatado(s, c, e):
			return True
		if not getattr(c, "colocar_carga", False) or c.rol != "zapador":
			return False
		sim = self.sim
		r = s.ranura
		if r is not None and tactica.es_familia(r.arma, "explosivo") and r.cargador > 0:
			e.disparo = True
			c.colocar_carga = False
			pos = self._pos_sabotaje(c.zap_obj) if c.zap_obj else None
			c.zap_obj = None
			c.t_rol = sim.t + 30
			# Y a correr: lejos de la carga.
			if pos is not None:
				vx, vy = s.pos[0] - pos[0], s.pos[1] - pos[1]
				n = math.hypot(vx, vy) or 1.0
				T = sim.mapa.tamano
				dest = (geo.limitar(s.pos[0] + vx / n * 60, 10, T - 10), geo.limitar(s.pos[1] + vy / n * 60, 10, T - 10))
				c.dest_retirada = dest
				c.retirada_hasta = sim.t + 15
				self.cmd._fijar(c, ("retirada", 0), dest)
			return True
		if not self.cmd._poner_arma(s, "explosivo", e):
			c.colocar_carga = False
			return False
		return True

	def _trampas(self, s, c, p) -> bool:
		"""Trampas (Viet Cong): en calma, algunos ponen trampas de estacas en los accesos a sus banderas, hacia el enemigo.
		Solo trampas que hieren sin matar (justicia) y un número limitado por equipo."""
		sim = self.sim
		tr = num(p, "trampas", 0.0)
		if tr <= 0 or not sim.banderas:
			return False
		if c.tarea and c.tarea[0] == "trampa":
			if sim.t > getattr(c, "t_trampa_fin", 0.0):
				c.tarea = None                                 # no se llega: otra vez será
				return False
			if c.destino is not None and math.hypot(c.destino[0] - s.pos[0], c.destino[1] - s.pos[1]) < 3.4:
				arma = self._arma_trampa(s)
				if arma:
					from ..simulacion import armas_sim
					armas_sim._colocar_mina(sim, s, arma)
					self.trampas_puestas += 1
				c.tarea = None
				c.t_trampa = sim.t + 60
				return False
			return True
		if sim.t < getattr(c, "t_trampa", 0.0) or self.rng.random() > tr * 0.02:
			return False
		c.t_trampa = sim.t + 30
		arma = self._arma_trampa(s)
		if not arma:
			return False
		puestas = sum(1 for m in sim.minas.values() if m.equipo == s.equipo and datos.generico(m.arma) == "trampa")
		if puestas >= int(round(2 + 6 * tr)):
			return False
		punto = self._punto_trampa(s)
		if punto is None:
			return False
		self.cmd._fijar(c, ("trampa", 0), punto)
		c.t_trampa_fin = sim.t + 45.0
		return True

	def _arma_trampa(self, s) -> str | None:
		v = datos.variantes_arma("trampa", self.sim.nacion(s.equipo))
		v = [a for a in v if datos.arma(a).get("sin_explosion")]       # solo las que hieren sin estallar
		return v[0] if v else None

	def _punto_trampa(self, s):
		sim = self.sim
		propias = [b for b in sim.banderas if b["dueño"] == s.equipo and math.hypot(b["pos"][0] - s.pos[0], b["pos"][1] - s.pos[1]) < 200]
		if not propias:
			return None
		b = min(propias, key=lambda b: math.hypot(b["pos"][0] - s.pos[0], b["pos"][1] - s.pos[1]))
		fr = [q["pos"] for q in sim.banderas if q["dueño"] != s.equipo]
		base_e = sim.mapa.bases.get(self._rival(s.equipo), {}).get("pos")
		if not fr and base_e is not None:
			fr = [base_e]
		if not fr:
			return None
		a = min(fr, key=lambda q: math.hypot(q[0] - b["pos"][0], q[1] - b["pos"][1]))
		dx, dy = a[0] - b["pos"][0], a[1] - b["pos"][1]
		n = math.hypot(dx, dy) or 1.0
		ux, uy = dx / n, dy / n
		for _ in range(5):
			d, lado = self.rng.uniform(15, 45), self.rng.uniform(-12, 12)
			x, y = b["pos"][0] + ux * d - uy * lado, b["pos"][1] + uy * d + ux * lado
			if self._valido(x, y) and all(m.equipo != s.equipo or math.hypot(m.pos[0] - x, m.pos[1] - y) > 6 for m in sim.minas.values()):
				return (x, y)
		return None

	# ------------------------------------------------------------------ moverse sin delatarse
	def sigiloso(self, s, c) -> bool:
		"""Infiltrados y zapadores: cerca del objetivo andan agachados, sin correr ni disparar de lejos."""
		if getattr(c, "rol", "") not in ("infiltrador", "zapador") or c.destino is None:
			return False
		if c.rol == "zapador" and c.tarea and c.tarea[0] == "sabotaje":
			return math.hypot(c.destino[0] - s.pos[0], c.destino[1] - s.pos[1]) < 200
		if c.tarea and c.tarea[0] == "bandera" and self.sim.banderas:
			b = self.sim.banderas[c.tarea[1] % len(self.sim.banderas)]
			if b["dueño"] == s.equipo:
				return False
		return math.hypot(c.destino[0] - s.pos[0], c.destino[1] - s.pos[1]) < 160

	def postura(self, s, c) -> str | None:
		"""La postura que quiere la doctrina fuera de combate, o None para la de siempre."""
		if self.sigiloso(s, c):
			return "agachado"
		if self.en_puesto(s, c):
			return "agachado"
		return None

	def sin_cobertura(self, s, c) -> bool:
		"""Los que no buscan cobertura: la oleada que avanza, el infiltrado que se acerca, el apostado (ya está a
		cubierto) y el grupo que avanza en fuego y movimiento (busca su propio salto)."""
		sim = self.sim
		if sim.t < getattr(c, "oleada_hasta", 0.0) or self.en_puesto(s, c):
			return True
		if getattr(c, "rol", "") in ("infiltrador", "zapador") and not self._me_conocen(s, c):
			return True
		return self.papel_fym(s, c) == "mueve"

	def _me_conocen(self, s, c) -> bool:
		o = self.sim.soldados.get(c.enemigo) if isinstance(c.enemigo, int) else None
		eq = o.equipo if o is not None else self._rival(s.equipo)
		return self.sim.detectado(eq, s.id) or self.sim.t - s.ultimo_daño < 5

	# ------------------------------------------------------------------ combate
	def _apoyo_de_fuego(self, eq: str) -> bool:
		"""¿Ese equipo tiene artillería o aviación? (para «agarrarse al cinturón»: pegarse a él la deja sin uso)."""
		if eq in self._apoyo:
			return self._apoyo[eq]
		sim = self.sim
		si = False
		f = getattr(sim, "frente", None)
		if f is not None and f.mando.activo() and any(h for h in f.mando.habs(eq).values()):
			si = True
		if not si:
			for v in sim.vehiculos.values():
				if v.equipo == eq and not v.destruido and (v.categoria == "aire" or datos.tipo_base(v.tipo) in ("tanque", "artilleria", "destructor")):
					si = True
					break
		self._apoyo[eq] = si
		return si

	def _salto(self, s, c, obj_pos, dmin: float):
		"""El siguiente salto del que avanza: una cobertura unos 12 metros más cerca del enemigo."""
		sim = self.sim
		if getattr(c, "salto", None) is None or sim.t > getattr(c, "t_salto", 0.0):
			c.t_salto = sim.t + 3.0
			dx, dy = obj_pos[0] - s.pos[0], obj_pos[1] - s.pos[1]
			n = math.hypot(dx, dy) or 1.0
			paso = min(12.0, max(0.0, n - dmin))
			centro = (s.pos[0] + dx / n * paso, s.pos[1] + dy / n * paso)
			c.salto = tactica.puntos_cobertura(sim, s, obj_pos, self.rng, n=8, centro=centro, distancia_ideal=max(dmin, n - paso)) or centro
		return c.salto

	def combate(self, s, c, e, obj_pos, obj_veh, d: float, quiero_rumbo, dt: float) -> None:
		"""Lo que la doctrina cambia en el movimiento de un bot que combate (después de la lógica de siempre)."""
		sim = self.sim
		if getattr(c, "rescate", None) is not None and c.destino is not None:
			# Rescatando a un herido: ni cubrirse ni disparar; ir a él o arrastrarlo a cubierto.
			self._ir(s, e, c.destino, getattr(c, "fase_rescate", "") == "ir")
			e.disparo = False
			return
		if sim.t < c.retirada_hasta or sim.t < c.banzai_hasta:
			return
		p = self.p(s.equipo)
		oleada = sim.t < getattr(c, "oleada_hasta", 0.0)
		# Supresión: por encima de 0,5 + 0,3 × moral no se asoma; se agacha y espera (investigación 4.7).
		moral = c.moral if c.moral is not None else 0.7
		if s.supresion > 0.5 + 0.3 * moral and not oleada:
			c.no_asoma_hasta = sim.t + 0.5
			if s.postura == "pie":
				self._postura(s, c, e, "agachado")
			return
		if oleada:
			# La oleada no se para a cubrirse: avanza a paso ligero disparando sobre la marcha.
			if quiero_rumbo is not None:
				self._rumbo(s, e, quiero_rumbo)
				e.correr = d > 25
			return
		rol = getattr(c, "rol", "")
		me_conocen = self._me_conocen(s, c)
		if rol in ("infiltrador", "zapador") and obj_veh is None and not me_conocen and d > 25:
			self._ir(s, e, obj_pos, False, 0.8)
			self._postura(s, c, e, "agachado")
			return
		if self.en_puesto(s, c):
			e.adelante = e.lateral = 0.0
			e.correr = False
			self._postura(s, c, e, "agachado")
			return
		dmin, dmax = par(p, "distancia_preferida_m", (40.0, 150.0))
		papel = self.papel_fym(s, c)
		if papel == "mueve" and obj_veh is None:
			if d > dmin + 5:
				self._ir(s, e, self._salto(s, c, obj_pos, dmin), True)
			return
		if papel == "fuego":
			e.adelante = 0.0
			e.lateral = 0.0
			e.correr = False
			return
		ag = num(p, "agarrar_cinturon_m", 0.0)
		o = sim.soldados.get(c.enemigo) if isinstance(c.enemigo, int) else None
		if ag > 0 and obj_veh is None and o is not None and d > ag and self._apoyo_de_fuego(o.equipo):
			# Agarrarse al cinturón: pegarse al enemigo para que su artillería y su aviación no puedan actuar.
			self._ir(s, e, obj_pos, not me_conocen or d > ag * 2, 1.0)
			self._postura(s, c, e, "agachado")
			return
		if sim.t < getattr(c, "reubicar_hasta", 0.0):
			return
		cp = p.get("cambio_posicion_s")
		if p.get("fuego_sorpresa") and isinstance(cp, (list, tuple)) and c.t_fuego0 is not None and sim.t - c.t_fuego0 > getattr(c, "dur_pos", 8.0):
			# Fuego por sorpresa (manual alemán de 1943): disparar poco y bien y cambiar de posición a cubierto.
			c.t_fuego0 = None
			nueva = tactica.puntos_cobertura(sim, s, obj_pos, self.rng, minimo=5.0)
			if nueva is not None:
				c.cobertura = nueva
				c.t_cobertura = sim.t + 6.0
				c.reubicar_hasta = sim.t + 5.0
			return
		if obj_veh is None and d > dmax + 10 and c.cobertura is None:
			self._ir(s, e, obj_pos, d > dmax * 1.5, 0.8)        # demasiado lejos para su manera de combatir: acercarse
		elif obj_veh is None and d < dmin - 5 and rol == "profundidad":
			self._rumbo(s, e, geo.rumbo_hacia(obj_pos[0], obj_pos[1], s.pos[0], s.pos[1]), 0.6)   # la segunda línea no se deja pegar

	def al_disparar(self, s, c) -> None:
		sim = self.sim
		c.t_disparo = sim.t
		if getattr(c, "t_fuego0", None) is None:
			c.t_fuego0 = sim.t
			cp = self.p(s.equipo).get("cambio_posicion_s")
			lo, hi = (float(cp[0]), float(cp[1])) if isinstance(cp, (list, tuple)) and len(cp) >= 2 else (5.0, 10.0)
			c.dur_pos = self.rng.uniform(lo, hi)

	def factor_rafaga(self, s) -> float:
		"""Disciplina de fuego: ráfagas más cortas (y con fuego por sorpresa, más todavía)."""
		p = self.p(s.equipo)
		f = 1.15 - 0.4 * num(p, "disciplina_fuego", 0.5)
		if p.get("fuego_sorpresa"):
			f *= 0.8
		return max(0.3, f)

	def retener_fuego(self, s, c, blanco, dist: float) -> bool:
		"""¿Debe aguantar el fuego ahora? (el resto de reglas de siempre se miran aparte)."""
		sim = self.sim
		if sim.t < getattr(c, "no_asoma_hasta", 0.0):
			return True                                    # suprimido: no se asoma
		if self.papel_fym(s, c) == "mueve":
			return True                                    # una pierna en el suelo: el que se mueve no dispara
		if sim.t < getattr(c, "reubicar_hasta", 0.0):
			return True
		if blanco is None:
			return False
		lider = self.lider_humano(s)
		if lider is not None:
			return self._permiso_companero(s, c, blanco, lider, dist)
		herido = sim.t - s.ultimo_daño < 5
		if herido or sim.detectado(blanco.equipo, s.id):
			return False
		p = self.p(s.equipo)
		rol = getattr(c, "rol", "")
		if rol == "infiltrador" and dist > 25:
			return True                                    # Japón: no devuelven el fuego; granada y bayoneta de cerca
		if rol == "zapador" and dist > 15:
			return True
		if rol == "francotirador" and dist > num(p, "distancia_disparo_emboscada_m", 35.0):
			return True                                    # el apostado espera a tenerlo cerca
		ag = num(p, "agarrar_cinturon_m", 0.0)
		if ag > 0 and dist > ag and self._apoyo_de_fuego(blanco.equipo):
			return True                                    # primero pegarse, luego disparar
		dmin, dmax = par(p, "distancia_preferida_m", (40.0, 150.0))
		if dist > dmax and self.azar(s, "disciplina") < num(p, "disciplina_fuego", 0.0):
			return True                                    # disciplina: no se delata disparando de lejos
		return False

	# ------------------------------------------------------------------ el pelotón de la persona
	def _comp(self, s) -> dict:
		return self.p(s.equipo).get("_peloton", {}).get("compañeros", {}) or {}

	def _permiso_companero(self, s, c, blanco, lider, dist: float) -> bool:
		"""«permiso_fuego»: «libre» (siempre), «si_descubiertos» (no abren fuego mientras el enemigo no sepa de vosotros,
		salvo de muy cerca o si la persona dispara) o «si_disparan» (solo responden)."""
		sim = self.sim
		modo = str(self._comp(s).get("permiso_fuego", "libre"))
		if modo == "libre":
			return False
		eq = blanco.equipo
		atacados = sim.t - s.ultimo_daño < 5 or sim.t - lider.ultimo_daño < 5
		if modo == "si_disparan":
			return not atacados
		descubiertos = atacados or lider.revelado_hasta > sim.t or sim.detectado(eq, lider.id) or sim.detectado(eq, s.id) or dist < 20
		return not descubiertos

	def factor_foco(self, s, blanco) -> float:
		"""Compañeros de la persona: «letalidad» (aciertan algo menos que un enemigo igual, para que la persona cuente) y
		«acertar_si_jugador_no_lo_oye» (al enemigo que la persona no oye le aciertan peor: no se lo quitan sin que se entere)."""
		lider = self.lider_humano(s)
		if lider is None or blanco is None:
			return 1.0
		comp = self._comp(s)
		f = 1.0 / max(0.2, num(comp, "letalidad", 1.0))
		if lider.vivo:
			oye = math.hypot(blanco.pos[0] - lider.pos[0], blanco.pos[1] - lider.pos[1]) <= max(25.0, tactica.ruido_de(self.sim, blanco))
			if not oye:
				f /= max(0.2, num(comp, "acertar_si_jugador_no_lo_oye", 1.0))
		return f

	def prioridad(self, s, o) -> float:
		"""Metros que se restan a un enemigo al elegir blanco: «proteger_al_jugador» prefiere al que está cerca de la persona."""
		lider = self.lider_humano(s)
		if lider is None or not lider.vivo:
			return 0.0
		if math.hypot(o.pos[0] - lider.pos[0], o.pos[1] - lider.pos[1]) < 50:
			return 80.0 * num(self._comp(s), "proteger_al_jugador", 0.0)
		return 0.0

	def cobertura_valida(self, s, punto) -> bool:
		"""«radio_cobertura_alrededor_lider_m»: los compañeros se cubren cerca de la persona, no en cualquier sitio."""
		lider = self.lider_humano(s)
		if lider is None or punto is None:
			return True
		r = num(self._comp(s), "radio_cobertura_alrededor_lider_m", 0.0)
		return r <= 0 or math.hypot(punto[0] - lider.pos[0], punto[1] - lider.pos[1]) <= r

	def companero(self, s, c, e, combate: bool) -> None:
		"""Compañeros del pelotón de una persona: huir de una granada, agacharse ante un francotirador, no ponerse en su
		línea de tiro (cono libre delante), volver si se quedan lejos y copiar su postura."""
		lider = self.lider_humano(s)
		if lider is None or not lider.vivo or s.vehiculo is not None or getattr(c, "rescate", None) is not None:
			return
		sim = self.sim
		comp = self._comp(s)
		# Granada cerca: correr lejos de ella.
		r = num(comp, "huir_de_granada_m", 0.0)
		if r > 0:
			for pr in sim.proyectiles.values():
				if datos.generico(pr.arma) == "granada" and math.hypot(pr.pos[0] - s.pos[0], pr.pos[1] - s.pos[1]) < r:
					self._rumbo(s, e, geo.rumbo_hacia(pr.pos[0], pr.pos[1], s.pos[0], s.pos[1]))
					e.correr = True
					e.disparo = False
					return
		# Francotirador enemigo: agacharse unos segundos tras su disparo.
		ag = comp.get("agacharse_francotirador_s")
		if isinstance(ag, (list, tuple)) and len(ag) >= 2:
			at = sim.soldados.get(s.ultimo_atacante) if s.ultimo_atacante is not None else None
			if at is not None and at.equipo != s.equipo and sim.t - s.ultimo_daño < 0.3 and at.ranura is not None \
					and datos.generico(at.ranura.arma) == "precision":
				c.agachado_hasta = sim.t + self.rng.uniform(float(ag[0]), float(ag[1]))
			if sim.t < getattr(c, "agachado_hasta", 0.0):
				self._postura(s, c, e, "tumbado")
				e.adelante = e.lateral = 0.0
				e.disparo = False
				return
		dl = math.hypot(lider.pos[0] - s.pos[0], lider.pos[1] - s.pos[1])
		# Muy lejos de la persona: volver corriendo sin entretenerse.
		lejos = num(comp, "recolocar_si_lejos_m", 0.0)
		if lejos > 0 and dl > lejos:
			self._ir(s, e, lider.pos, True)
			e.disparo = False
			return
		# Cono libre delante de la persona: si está en su línea de tiro, apartarse de lado.
		cono = num(comp, "cono_libre_delante_lider_grados", 0.0)
		if cono > 0 and 1.0 < dl < 60:
			rel = geo.dif_angulo(lider.rumbo, geo.rumbo_hacia(lider.pos[0], lider.pos[1], s.pos[0], s.pos[1]))
			if abs(rel) < cono / 2 + 3:
				self._rumbo(s, e, lider.rumbo + (90 if rel >= 0 else -90))
				e.correr = False
				return
		# Fuera de combate: la misma postura que la persona, poco después de que cambie.
		if not combate:
			if getattr(c, "postura_lider", None) != lider.postura:
				c.postura_lider = lider.postura
				c.t_postura_lider = sim.t
			if sim.t - getattr(c, "t_postura_lider", sim.t) >= num(comp, "seguir_postura_lider_s", 0.7):
				self._postura(s, c, e, lider.postura)

	def mantiene_postura(self, s, c) -> bool:
		"""True si no debe ponerse de pie solo (compañero que copia la postura, infiltrado, apostado)."""
		return self.lider_humano(s) is not None or self.postura(s, c) is not None

	# ------------------------------------------------------------------ pelotón: iniciativa y reanimación
	def seguir_por_iniciativa(self, s, c) -> bool:
		"""«iniciativa» (peloton.compañeros): sin una orden de la persona, cada compañero actúa por su cuenta con esa
		probabilidad (fija para su vida); los demás se quedan con ella, en su hueco de la cuña, como con «Seguidme»."""
		lider = self.lider_humano(s)
		if lider is None or not lider.vivo or lider.vehiculo is not None or s.vehiculo is not None:
			return False
		sim = self.sim
		o = s.orden
		if o and (sim.t - o.get("t", 0) < 180 or o.get("permanente")):
			return False                                   # la persona ya ha mandado algo (también «Libres»)
		if self.azar(s, "iniciativa") < num(self._comp(s), "iniciativa", 0.5):
			return False
		if c.tarea and c.tarea[0] in ("curar", "reparar", "vehiculo"):
			return False
		if s.clase == "medico" and self.cmd._compañero(s, 30, lambda h: h.incapacitado or (h.vida < num(self._comp(s), "curar_umbral_vida", 65)
																		   and h.vehiculo is None)) is not None:
			return False                                   # el médico atiende antes a los heridos
		hueco = self.cmd._hueco_formacion(s, lider)
		if c.tarea == ("seguir", lider.id) and c.destino is not None and math.hypot(hueco[0] - c.destino[0], hueco[1] - c.destino[1]) < 12:
			c.destino = hueco
		else:
			self.cmd._fijar(c, ("seguir", lider.id), hueco)
		return True

	def _reanimacion(self, eq: str) -> dict:
		return self.p(eq).get("_peloton", {}).get("compañeros", {}).get("reanimacion", {}) or {}

	def _rescates(self) -> None:
		"""«reanimacion»: en cada pelotón de una persona, los heridos graves (ella la primera) reciben a
		«reanimadores_por_caido» compañeros a menos de «radio_m» (mejor un médico)."""
		sim = self.sim
		from ..simulacion import heridas
		if not heridas.activas(sim):
			return
		for k in [k for k in self.rescatados if not ((o := sim.soldados.get(k)) is not None and o.incapacitado)]:
			del self.rescatados[k]                         # ya curado (o caído): la próxima vez empieza de cero
		for (eq, esc), _hid in self.lideres.items():
			re = self._reanimacion(eq)
			if not re.get("activa"):
				continue
			miembros = [o for o in sim.soldados.values() if o.vivo and o.equipo == eq and o.escuadra == esc]
			heridos = sorted((o for o in miembros if o.incapacitado), key=lambda h: h.es_bot)        # la persona primero
			libres = [(o, self.cmd.cerebros[o.id]) for o in miembros if o.es_bot and not o.incapacitado and o.vehiculo is None
					  and o.id in self.cmd.cerebros]
			radio = num(re, "radio_m", 60.0)
			for h in heridos:
				ya = sum(1 for _, c in libres if getattr(c, "rescate", None) == h.id)
				falta = int(num(re, "reanimadores_por_caido", 1)) - ya
				if falta <= 0:
					continue
				a_cubierto = h.id in self.rescatados
				cand = [(o, c) for o, c in libres if getattr(c, "rescate", None) is None and distancia(o.pos, h.pos) < radio
						and (not a_cubierto or o.clase == "medico")]
				cand.sort(key=lambda oc: distancia(oc[0].pos, h.pos) - (25 if oc[0].clase == "medico" else 0))
				for o, c in cand[:falta]:
					c.rescate = h.id
					c.fase_rescate = "curar" if a_cubierto else "ir"
					c.t_rescate = sim.t

	@property
	def rescatados(self) -> dict:
		"""Heridos graves que ya están a cubierto (id -> segundo): ya no se arrastran más, solo los cura un médico."""
		return self.__dict__.setdefault("_rescatados", {})

	def _enemigo_de(self, s, c, h):
		sim = self.sim
		if c.ultima_pos is not None and sim.t - c.t_ultima < 30:
			return c.ultima_pos
		at = sim.soldados.get(h.ultimo_atacante) if h.ultimo_atacante is not None else None
		return list(at.pos) if at is not None else None

	def _a_cubierto(self, s, c, h):
		"""A dónde arrastrar al herido: unos 10 metros más lejos del enemigo, detrás de algo si se puede."""
		enemigo = self._enemigo_de(s, c, h)
		if enemigo is None:
			return (h.pos[0], h.pos[1])
		vx, vy = h.pos[0] - enemigo[0], h.pos[1] - enemigo[1]
		n = math.hypot(vx, vy) or 1.0
		centro = (h.pos[0] + vx / n * 10, h.pos[1] + vy / n * 10)
		punto = tactica.puntos_cobertura(self.sim, s, enemigo, self.rng, n=8, centro=centro, distancia_ideal=n + 10)
		return punto if punto is not None and self._valido(*punto) else centro

	def rescate(self, s, c) -> bool:
		"""Un compañero con un herido asignado: ir a él, agarrarlo («usar»), arrastrarlo a cubierto durante
		«tiempo_reanimar_s» como mucho, soltarlo y, si es médico, curarlo con el botiquín. True mientras dure."""
		hid = getattr(c, "rescate", None)
		if hid is None:
			return False
		sim = self.sim
		h = sim.soldados.get(hid)
		if h is None or not h.vivo or not h.incapacitado or not s.vivo:
			c.rescate = None
			c.fase_rescate = ""
			if s.arrastrando is not None:
				c.pendiente_usar = True                        # soltarlo
				return True
			return False
		re = self._reanimacion(s.equipo)
		if s.arrastrando == h.id:
			if c.fase_rescate != "arrastrar":
				c.fase_rescate = "arrastrar"
				c.t_rescate = sim.t
				c.dest_rescate = self._a_cubierto(s, c, h)
			llegado = math.hypot(c.dest_rescate[0] - s.pos[0], c.dest_rescate[1] - s.pos[1]) < 2.5
			if llegado or sim.t - c.t_rescate >= num(re, "tiempo_reanimar_s", 4.0):
				c.pendiente_usar = True                        # lo suelta a cubierto
				self.rescatados[h.id] = sim.t
				if s.clase == "medico":
					c.fase_rescate = "curar"
				else:
					c.rescate = None
					c.fase_rescate = ""
				return True
			self.cmd._fijar(c, ("rescate", h.id), c.dest_rescate)
			return True
		if c.fase_rescate == "curar":
			self.cmd._fijar(c, ("rescate", h.id), (h.pos[0], h.pos[1]))
			return True
		if h.arrastrado_por is not None:
			c.rescate = None                                   # otro ya lo lleva
			c.fase_rescate = ""
			return False
		if distancia(h.pos, s.pos) < 1.8 and s.arrastrando is None:
			c.pendiente_usar = True                            # agarrarlo
			s.agarrar_a = h.id
			c.fase_rescate = "agarrar"
			return True
		c.fase_rescate = "ir"
		self.cmd._fijar(c, ("rescate", h.id), (h.pos[0], h.pos[1]))
		return True

	def _curar_rescatado(self, s, c, e) -> bool:
		"""El médico junto al herido ya a cubierto: botiquín en la mano y curarlo (lo levanta)."""
		if getattr(c, "fase_rescate", "") != "curar" or getattr(c, "rescate", None) is None:
			return False
		h = self.sim.soldados.get(c.rescate)
		if h is None or not h.incapacitado or distancia(h.pos, s.pos) > 2.6:
			return False
		e.adelante = e.lateral = 0.0
		if self.cmd._poner_arma(s, "botiquin", e):
			e.disparo = s.ranura is not None and tactica.es_familia(s.ranura.arma, "botiquin")
		else:
			c.rescate = None                                   # sin botiquín no puede curarlo
			c.fase_rescate = ""
		return True

	# ------------------------------------------------------------------ sin contacto: cebo y supresión
	def cebo(self, s, c, e, dt: float) -> bool:
		"""«cebo_para_localizar» (Japón): perdido el enemigo, uno se levanta y dispara al aire hacia donde estaba para que
		responda y se delate (las armas que disparan se oyen de lejos)."""
		sim = self.sim
		p = self.p(s.equipo)
		if not p.get("cebo_para_localizar") or c.ultima_pos is None:
			return False
		if sim.t < getattr(c, "cebo_hasta", 0.0):
			if s.postura != "pie":
				self._postura(s, c, e, "pie")
			rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], c.ultima_pos[0], c.ultima_pos[1]))
			g = float(p.get("giro_grados_s", 200)) * dt
			e.giro_delta = geo.limitar(rel, -g, g)
			e.cabeceo_delta = geo.limitar(20.0 - s.cabeceo, -g, g)
			e.adelante = 0.0
			e.disparo = abs(rel) < 12 and s.cabeceo > 12 and int(sim.t * 2) % 2 == 0
			return True
		if sim.t - c.t_visto < 1.0:
			c.cebos = 0
		if not (4.0 < sim.t - c.t_visto and sim.t - c.t_ultima < 25.0) or getattr(c, "cebos", 0) >= 3 or sim.t < getattr(c, "t_cebo", 0.0):
			return False
		st = self.escuadras.get((s.equipo, s.escuadra))
		if st and st["orden"] and st["orden"][0] != s.id:
			return False                                   # solo uno de la escuadra hace de cebo
		arma = s.ranura
		if arma is None or arma.datos.get("modo") != "bala" or arma.cargador + arma.reserva <= 0:
			return False
		c.cebo_hasta = sim.t + 2.5
		c.t_cebo = sim.t + 12.0
		c.cebos = getattr(c, "cebos", 0) + 1
		return True

	def suprime_base(self, s, c) -> bool:
		"""¿Es la base de fuego de su escuadra (suprime la última posición conocida aunque no lleve ametralladora)?"""
		return self.papel_fym(s, c) == "fuego"

	# ------------------------------------------------------------------ justicia con la persona
	def aviso_a_persona(self, s, c, o, p: dict) -> None:
		"""Un bot acaba de descubrir a una persona: grita (aviso sonoro) y no puede herirla hasta «gracia_jugador_s»
		después; antes, sus disparos pasan cerca, silbando."""
		sim = self.sim
		just = p.get("_justicia", {})
		if self.rng.random() < float(p.get("primer_disparo_aviso", 0.9)):
			c.aviso_hasta = c.t_reaccion + 0.5
		if just.get("aviso_antes_de_disparar", True):
			c.aviso_hasta = max(c.aviso_hasta, sim.t + num(p, "gracia_jugador_s", 1.0))
			if sim.t - getattr(c, "t_grito_contacto", -99.0) > 10:
				c.t_grito_contacto = sim.t
				self.grito(s, "grito_contacto")

	def ficha_desconocido(self, s, c, blanco, p: dict) -> None:
		"""«retardo_ficha_si_jugador_no_conoce_al_tirador»: si la persona no sabe de este tirador (su equipo no lo ha oído
		ni visto), sus primeros segundos de fuego son avisos. Al disparar se delata y deja de ser desconocido."""
		ret = num(p.get("_justicia", {}), "retardo_ficha_si_jugador_no_conoce_al_tirador", 0.0)
		if ret <= 0:
			return
		sim = self.sim
		if sim.detectado(blanco.equipo, s.id):
			c.t_desconocido = None
			return
		if getattr(c, "t_desconocido", None) is None or getattr(c, "desconocido_para", None) != blanco.id:
			c.t_desconocido = sim.t
			c.desconocido_para = blanco.id
		c.aviso_hasta = max(c.aviso_hasta, c.t_desconocido + ret)

	# ------------------------------------------------------------------ artillería con observador
	def distancia_seguridad(self, eq: str) -> float:
		return num(self.p(eq), "distancia_seguridad_artilleria_m", 100.0)

	def ajustar_artilleria(self, eq: str, x: float, y: float, retraso_hab: float) -> tuple[float, float, float]:
		"""El error del primer disparo y el retardo de la batería según el nivel («artilleria_error_m»,
		«artilleria_retardo_s» por «artilleria_retardo_mult» de la doctrina). Nunca precisa a la primera."""
		p = self.p(eq)
		err = num(p, "artilleria_error_m", 45.0)
		a = self.rng.uniform(0, math.tau)
		r = err * (0.5 + 0.5 * self.rng.random())
		T = self.sim.mapa.tamano
		x = geo.limitar(x + math.cos(a) * r, 5, T - 5)
		y = geo.limitar(y + math.sin(a) * r, 5, T - 5)
		retardo = num(p, "artilleria_retardo_s", 35.0) * num(p, "artilleria_retardo_mult", 1.0)
		return x, y, max(0.0, retardo - retraso_hab)

	def _artilleria(self, eq: str) -> None:
		"""«llamar_artilleria»: un bot que ve un grupo de enemigos lo pide por radio a la batería del comandante (si no
		manda una persona). No se pide si hay propios a menos de «distancia_seguridad_artilleria_m» del blanco: por eso
		funciona agarrarse al cinturón."""
		sim = self.sim
		f = getattr(sim, "frente", None)
		if f is None or not f.mando.activo():
			return
		m = f.mando
		jefe = sim.soldados.get(m.jefe.get(eq)) if m.jefe.get(eq) is not None else None
		if jefe is not None and not jefe.es_bot:
			return                                         # manda una persona: los recursos son suyos
		p = self.p(eq)
		llamar = num(p, "llamar_artilleria", 0.0)
		if llamar <= 0 or any(pt["equipo"] == eq for pt in m.peticiones):
			return
		hid = m._hid(eq, "artilleria")
		h = m.habs(eq).get(hid)
		if h is None or m.listo[eq].get(hid, 0) > sim.t or m.recursos[eq] < float(h.get("coste", 0)):
			return
		if self.rng.random() > llamar * (0.5 + 0.5 * num(p, "coordinacion", 0.5)):
			return
		otro = self._rival(eq)
		vistos = [o for o in sim.soldados.values() if o.vivo and o.equipo == otro and self.conocido(eq, o.id)]
		if not vistos:
			return
		mejor = max(vistos, key=lambda o: sum(1 for q in vistos if distancia(q.pos, o.pos) < 30))
		n = sum(1 for q in vistos if distancia(q.pos, mejor.pos) < 30)
		if n < max(2, int(round(3 - 1.5 * llamar))):
			return
		seg = self.distancia_seguridad(eq)
		if any(q.vivo and q.equipo == eq and distancia(q.pos, mejor.pos) < seg for q in sim.soldados.values()):
			return                                         # demasiado cerca de los nuestros
		obs = [b for b in sim.soldados.values() if b.es_bot and b.vivo and b.equipo == eq and b.vehiculo is None and not b.incapacitado
			   and distancia(b.pos, mejor.pos) < 450 and sim.visible_para(b, mejor)]
		if not obs:
			return
		ob = min(obs, key=lambda b: (b.clase != "reconocimiento", distancia(b.pos, mejor.pos)))
		x, y, extra = self.ajustar_artilleria(eq, mejor.pos[0], mejor.pos[1], float(h.get("retraso", 0)))
		if m.pedir(ob, hid, x, y, retraso_extra=extra):
			self.peticiones_artilleria += 1
			self.grito(ob, "grito_artilleria")
