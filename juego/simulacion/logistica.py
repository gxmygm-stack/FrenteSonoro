"""Logística y equipo táctico (1.4.0): puntos de reunión, camiones, puestos avanzados, obras en puntos fijos, bengala y
detector de minas. Los números están en data/datos/comandante.json («reunion») y data/datos/logistica.json.

- Punto de reunión (Squad): lo coloca el jefe de escuadra (la persona que juega, con su pelotón); no se puede poner con
  enemigos a menos de 50 m y se pierde si un enemigo llega a 30 m. Sirve para reaparecer en oleadas. El aviso «Punto de
  reunión perdido» es información: hay enemigos cerca de él.
- Camiones de suministro (Squad, Hell Let Loose, Arma Reforger): cargan en la base, se descargan solos al pararse junto a
  un puesto avanzado y dan puntos a quien conduce. Un puesto con suministro es un punto de aparición de su equipo hasta que
  el enemigo lo sabotea quedándose al lado sin oposición.
- Obras (Battlefield V): sacos terreros, alambradas, nidos y búnkeres en puntos fijos del mapa. Las construye el
  ingeniero quieto junto al punto («construir»), con el sonido de la pala o el martillo y un tono de progreso. Cuestan
  suministro del puesto propio más cercano o de la reserva de la base. Los bots ingenieros también construyen.
- Bengala: revela unos segundos a los enemigos de una zona, pero delata a quien la lanza.
- Detector de minas del ingeniero: pita más deprisa cuanto más cerca está una mina enemiga; su zumbido se oye.
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from ..mundo.mapa import Obstaculo
from ..nucleo.i18n import tr
from .entidades import distancia
from .frente import ajustes

EQUIPOS = ("A", "B")


class Logistica:
	def __init__(self, frente):
		self.f = frente
		self.sim = frente.sim
		self.c = ajustes("logistica")
		self.cr = ajustes("comandante").get("reunion", {})
		self.reuniones: dict = {}                 # (equipo, escuadra) -> punto de reunión
		self.t_reunion: dict = {}                 # id de soldado -> cuándo colocó el último
		self.pendientes: dict = {}                # id de soldado -> (punto, clase, principal): esperan la oleada
		self.t_oleada = float(self.cr.get("oleada_s", 20))
		self._oleada = False
		rb = self.c.get("reserva_base", {})
		self.reserva = {eq: float(rb.get("inicial", 300)) for eq in EQUIPOS}
		self.puestos: list[dict] = []
		self.obras: list[dict] = []
		self.camiones: dict = {}                  # id de vehículo -> suministro que lleva
		self.objetivo_camion: dict = {}           # id de vehículo -> id del puesto al que lo lleva un bot
		self.trabajando: dict = {}                # id de soldado -> id de obra
		self.bots_obra: dict = {}                 # id de bot -> id de obra
		self.bengalas: dict = {}                  # id de soldado -> usadas en esta vida
		self.bengalas_vuelo: list[dict] = []
		self.detector: set = set()
		self._t_det = 0.0
		self._t_prog: dict = {}
		self._t_equipo: dict = {}                 # id de soldado -> cuándo usó por última vez el equipo táctico

	def activo(self) -> bool:
		return self.f.op.get("logistica", True) and self.f.con_mando()

	# ------------------------------------------------------------------ inicio
	def iniciar(self) -> None:
		sim = self.sim
		m = sim.mapa
		self.puestos = [dict(p, suministro=0.0, equipo="", t_sabotaje=0.0) for p in getattr(m, "puestos", [])]
		self.obras = [dict(o, progreso=0.0, hecha=False, pagada="") for o in getattr(m, "obras", [])]
		if not self.activo():
			return
		cc = self.c.get("camion", {})
		tipo = cc.get("tipo", "camion_suministro")
		from . import datos
		if tipo not in datos.vehiculos():
			return
		for eq in EQUIPOS:
			base = m.bases.get(eq)
			if not base or eq == "A" and any(v.tipo == "portaaviones" for v in sim.vehiculos.values()):
				continue                                  # sin base en tierra (desembarco): sin camión
			for k in range(int(cc.get("por_equipo", 1))):
				x, y = base["pos"][0] + 18 + k * 8, base["pos"][1] + (10 if eq == "A" else -10)
				if not m.dentro_mapa(x, y, 10) or m.es_agua(x, y) or m.edificio_en(x, y) is not None:
					continue
				rumbo = 0.0 if eq == "A" else 180.0
				v = sim.crear_vehiculo({"tipo": tipo, "equipo": eq, "pos": [x, y], "rumbo": rumbo})
				if v is not None:
					self.camiones[v.id] = float(cc.get("carga", 800))

	# ------------------------------------------------------------------ acciones
	def accion(self, s, nombre: str, partes: list) -> None:
		if nombre == "reunion":
			self.colocar_reunion(s)
		elif nombre == "construir":
			self.construir(s)
		elif nombre == "bengala":
			self.bengala(s)
		elif nombre == "detector":
			self.alternar_detector(s)
		elif nombre == "logistica":
			self.informe(s)

	def _aviso(self, s, motivo: str, **d) -> None:
		self.sim.evento("logistica_aviso", para=s.id, motivo=motivo, **d)

	# ------------------------------------------------------------------ puntos de reunión
	def colocar_reunion(self, s) -> bool:
		sim = self.sim
		if not self.activo():
			self._aviso(s, "no_disponible")
			return False
		if not s.vivo or s.vehiculo is not None or s.nadando:
			self._aviso(s, "reunion_no_aqui")
			return False
		if not s.escuadra:
			self._aviso(s, "sin_escuadra")
			return False
		espera = float(self.cr.get("enfriamiento_s", 60)) - (sim.t - self.t_reunion.get(s.id, -999))
		if espera > 0:
			self._aviso(s, "reunion_espera", segundos=math.ceil(espera))
			return False
		lejos = float(self.cr.get("distancia_enemigo_colocar", 50))
		if any(o.vivo and o.equipo != s.equipo and distancia(o.pos, s.pos) < lejos for o in sim.soldados.values()):
			self._aviso(s, "reunion_enemigos", metros=int(lejos))
			return False
		clave = (s.equipo, s.escuadra)
		self.reuniones[clave] = {"id": f"reunion{s.escuadra}", "equipo": s.equipo, "escuadra": s.escuadra, "pos": [round(v, 2) for v in s.pos],
								 "usos": int(self.cr.get("usos", 12)), "de": s.id}
		self.t_reunion[s.id] = sim.t
		self._a_escuadra(s.equipo, s.escuadra, "reunion_colocada", pos=[round(v, 1) for v in s.pos], quien=s.id, nombre=s.nombre)
		return True

	def _a_escuadra(self, eq: str, esc: int, tipo: str, **d) -> None:
		for o in self.f.humanos(eq):
			if o.escuadra == esc:
				self.sim.evento(tipo, para=o.id, **d)

	def _perder_reunion(self, clave, motivo: str) -> None:
		r = self.reuniones.pop(clave, None)
		if r is None:
			return
		self._a_escuadra(r["equipo"], r["escuadra"], "reunion_perdida", pos=r["pos"], motivo=motivo)
		for sid in [sid for sid, p in self.pendientes.items() if p[0] == r["id"] and self.sim.soldados.get(sid) and self.sim.soldados[sid].equipo == r["equipo"]]:
			del self.pendientes[sid]

	def puntos_aparicion(self, equipo: str) -> list[dict]:
		out = []
		for (eq, esc), r in sorted(self.reuniones.items()):
			if eq == equipo:
				out.append({"id": r["id"], "nombre": tr("Punto de reunión de tu escuadra"), "pos": list(r["pos"]), "escuadra": esc})
		minimo = float(self.c.get("puestos", {}).get("aparicion_minimo", 100))
		for p in self.puestos:
			if p["equipo"] == equipo and p["suministro"] >= minimo:
				out.append({"id": "puesto_" + p["id"], "nombre": p["nombre"], "pos": list(p["pos"])})
		return out

	def filtrar_aparicion(self, s, elegido: dict, puntos: list) -> dict | None:
		pid = elegido.get("id", "")
		otros = [p for p in puntos if not p["id"].startswith(("reunion", "puesto_"))] or puntos
		ep = elegido.get("pos") or [0, 0]
		otros = sorted(otros, key=lambda p: math.hypot(p["pos"][0] - ep[0], p["pos"][1] - ep[1]))      # el más cercano al elegido
		if pid.startswith("reunion"):
			r = self.reuniones.get((s.equipo, s.escuadra))
			if r is None or r["id"] != pid:
				return otros[0] if otros and otros[0] is not elegido else None
			if self._oleada:
				r["usos"] -= 1
				if r["usos"] <= 0:
					self._perder_reunion((s.equipo, s.escuadra), "agotado")
				return elegido
			self.pendientes[s.id] = (pid, s.quiere_clase, "")
			self.sim.evento("reunion_oleada", para=s.id, segundos=max(1, math.ceil(self.t_oleada - self.sim.t)))
			return None
		if pid.startswith("puesto_"):
			p = next((x for x in self.puestos if "puesto_" + x["id"] == pid), None)
			coste = float(self.c.get("puestos", {}).get("aparicion_coste", 10))
			if p is None or p["equipo"] != s.equipo or p["suministro"] < coste:
				return otros[0] if otros else None
			p["suministro"] -= coste
		return elegido

	def al_aparecer(self, sid, t: float = 0.0) -> None:
		"""Vida nueva: bengalas nuevas y detector apagado (salvo lo que se encendió después de aparecer)."""
		self.pendientes.pop(sid, None)
		if self._t_equipo.get(sid, -1.0) < t:
			self.bengalas.pop(sid, None)
			self.detector.discard(sid)
			self.trabajando.pop(sid, None)

	# ------------------------------------------------------------------ suministro
	def añadir_suministro(self, eq: str, pos, cantidad: float) -> None:
		"""Suministro que llega (caja del comandante): al puesto propio o libre más cercano a 80 m, o a la reserva de la base."""
		maximo = float(self.c.get("puestos", {}).get("maximo", 2000))
		cerca = [p for p in self.puestos if p["equipo"] in ("", eq) and math.hypot(p["pos"][0] - pos[0], p["pos"][1] - pos[1]) < 80]
		if cerca:
			p = min(cerca, key=lambda p: math.hypot(p["pos"][0] - pos[0], p["pos"][1] - pos[1]))
			p["equipo"] = eq
			p["suministro"] = min(maximo, p["suministro"] + cantidad)
		else:
			rb = self.c.get("reserva_base", {})
			self.reserva[eq] = min(float(rb.get("maximo", 1000)), self.reserva[eq] + cantidad)

	def _pagar(self, eq: str, pos, coste: float) -> bool:
		radio = float(self.c.get("reserva_base", {}).get("radio_puesto", 220))
		cerca = [p for p in self.puestos if p["equipo"] == eq and p["suministro"] >= coste and math.hypot(p["pos"][0] - pos[0], p["pos"][1] - pos[1]) < radio]
		if cerca:
			p = min(cerca, key=lambda p: math.hypot(p["pos"][0] - pos[0], p["pos"][1] - pos[1]))
			p["suministro"] -= coste
			return True
		if self.reserva[eq] >= coste:
			self.reserva[eq] -= coste
			return True
		return False

	def _suministro_disponible(self, eq: str, pos) -> float:
		radio = float(self.c.get("reserva_base", {}).get("radio_puesto", 220))
		cerca = [p["suministro"] for p in self.puestos if p["equipo"] == eq and math.hypot(p["pos"][0] - pos[0], p["pos"][1] - pos[1]) < radio]
		return max(cerca + [self.reserva[eq]])

	# ------------------------------------------------------------------ obras
	def obra_cercana(self, pos, solo_pendientes: bool = True):
		lista = [o for o in self.obras if not (solo_pendientes and o["hecha"])]
		if not lista:
			return None, 1e9
		o = min(lista, key=lambda o: math.hypot(o["pos"][0] - pos[0], o["pos"][1] - pos[1]))
		return o, math.hypot(o["pos"][0] - pos[0], o["pos"][1] - pos[1])

	def construir(self, s) -> bool:
		co = self.c.get("obras", {})
		if not self.activo():
			self._aviso(s, "no_disponible")
			return False
		if s.clase not in co.get("clases", ["ingeniero"]):
			self._aviso(s, "obra_clase")
			return False
		if not s.vivo or s.vehiculo is not None:
			return False
		radio = float(co.get("radio_trabajo", 4.0))
		o, d = self._obra_de(s, radio)
		if o is None:
			self._aviso(s, "obra_ninguna")
			return False
		if d > radio + 1.5:
			self._aviso(s, "obra_lejos", nombre=o["nombre"], obra=o["tipo"], pos=list(o["pos"]), metros=round(d))
			return False
		return self._empezar(s, o)

	def _obra_de(self, s, radio: float):
		"""1.4.11 (foro, Def-Leppard): la obra que se le dijo a esta persona se mantiene hasta que se construye, en vez de
		cambiar a la que quede más cerca al ir hacia ella (con varias juntas, al acercarse a una «te mandaba a otro lado»).
		Si ya estás junto a otra pendiente, vale esa. Al elegir, mejor una de tu lado del frente que una junto a una
		bandera enemiga."""
		elegida = next((x for x in self.obras if x["id"] == s.__dict__.get("obra_elegida") and not x["hecha"]), None)
		junto, dj = self.obra_cercana(s.pos)
		if junto is not None and dj <= radio + 1.5:
			s.__dict__["obra_elegida"] = junto["id"]
			return junto, dj
		if elegida is not None:
			return elegida, math.hypot(elegida["pos"][0] - s.pos[0], elegida["pos"][1] - s.pos[1])
		pendientes = [x for x in self.obras if not x["hecha"]]
		if not pendientes:
			return None, 1e9
		sim = self.sim

		def enemiga(o) -> bool:
			if not sim.banderas:
				return False
			b = min(sim.banderas, key=lambda b: math.hypot(b["pos"][0] - o["pos"][0], b["pos"][1] - o["pos"][1]))
			return b["dueño"] not in (s.equipo, "neutral", "")

		tomadas = set(self.bots_obra.values())
		o = min(pendientes, key=lambda o: (enemiga(o), o["id"] in tomadas, math.hypot(o["pos"][0] - s.pos[0], o["pos"][1] - s.pos[1])))
		s.__dict__["obra_elegida"] = o["id"]
		return o, math.hypot(o["pos"][0] - s.pos[0], o["pos"][1] - s.pos[1])

	def _empezar(self, s, o: dict) -> bool:
		tipo = self.c.get("obras", {}).get("tipos", {}).get(o["tipo"], {})
		if o["pagada"] != s.equipo:
			coste = float(tipo.get("coste", 50))
			if not self._pagar(s.equipo, o["pos"], coste):
				if not s.es_bot:
					self._aviso(s, "obra_sin_suministro", coste=int(coste), disponible=int(self._suministro_disponible(s.equipo, o["pos"])))
				return False
			o["pagada"] = s.equipo
			o["progreso"] = 0.0
		self.trabajando[s.id] = o["id"]
		self._t_equipo[s.id] = self.sim.t
		if not s.es_bot:
			self.sim.evento("obra_empieza", para=s.id, nombre=o["nombre"], obra=o["tipo"], progreso=round(o["progreso"], 2),
							segundos=float(tipo.get("segundos", 6)), pos=list(o["pos"]))
		return True

	def _paso_obras(self, dt: float) -> None:
		sim = self.sim
		co = self.c.get("obras", {})
		radio = float(co.get("radio_trabajo", 4.0))
		for sid, oid in list(self.trabajando.items()):
			s = sim.soldados.get(sid)
			o = next((x for x in self.obras if x["id"] == oid), None)
			if s is None or o is None or o["hecha"]:
				self.trabajando.pop(sid, None)
				continue
			if not s.vivo or s.vehiculo is not None or distancia(s.pos, o["pos"]) > radio + 0.5 or s.velocidad > 0.6:
				self.trabajando.pop(sid, None)
				if s.vivo and not s.es_bot:
					sim.evento("obra_pausa", para=s.id, nombre=o["nombre"], progreso=round(o["progreso"], 2))
				continue
			tipo = co.get("tipos", {}).get(o["tipo"], {})
			o["progreso"] = min(1.0, o["progreso"] + dt / max(0.5, float(tipo.get("segundos", 6))))
			if sim.t - self._t_prog.get(sid, -9) >= 1.0:
				self._t_prog[sid] = sim.t
				sim.evento("obra_sonido", pos=list(o["pos"]), obra=o["tipo"], sonido=tipo.get("sonido", "pala_cavar"), quien=sid)
				if not s.es_bot:
					sim.evento("obra_progreso", para=s.id, progreso=round(o["progreso"], 2))
			if o["progreso"] >= 1.0:
				self._terminar(o, s)

	def _terminar(self, o: dict, s) -> None:
		sim = self.sim
		m = sim.mapa
		tipo = self.c.get("obras", {}).get("tipos", {}).get(o["tipo"], {})
		o["hecha"] = True
		o["equipo"] = s.equipo
		x, y = o["pos"][0], o["pos"][1]
		z = m.altura(x, y)
		obst = None
		if tipo.get("vehiculo"):
			otro = "B" if s.equipo == "A" else "A"
			base = m.bases.get(otro, {}).get("pos", [x, y + 1])
			v = sim.crear_vehiculo({"tipo": tipo["vehiculo"], "equipo": s.equipo, "pos": [x, y], "rumbo": geo.rumbo_hacia(x, y, base[0], base[1])})
			o["vehiculo"] = v.id if v is not None else None
		else:
			ident = "obra_" + o["id"]
			obst = {"x": x, "y": y, "radio": float(tipo.get("radio", 1.3)), "alto": float(tipo.get("alto", 1.1)), "tipo": o["tipo"], "z": z, "ident": ident}
			m.poner_obstaculo(Obstaculo(x, y, obst["radio"], obst["alto"], o["tipo"], z, "tierra", ident))
			vida = float(self.c.get("destruccion", {}).get("vida_obra", 200))
			m.destructibles = [d for d in m.destructibles if d.get("id") != ident]
			m.destructibles.append({"id": ident, "tipo": "muro", "pos": [x, y, z], "vida": vida, "nombre": o["nombre"], "obra": o["id"]})
			self.f.destruccion.navegacion_cambiada(campos=False)
		s.puntos += 2
		for sid in [k for k, v in self.trabajando.items() if v == o["id"]]:
			self.trabajando.pop(sid, None)
		for b, oid in list(self.bots_obra.items()):
			if oid == o["id"]:
				bot = sim.soldados.get(b)
				if bot is not None and bot.orden and bot.orden.get("obra"):
					bot.orden = None
				self.bots_obra.pop(b, None)
		self.f.a_todos("obra_terminada", id=o["id"], nombre=o["nombre"], obra=o["tipo"], equipo=s.equipo, quien=s.id, pos=[x, y, z], obstaculo=obst)

	def obra_destruida(self, d: dict) -> None:
		"""Una obra construida que vuela: vuelve a estar pendiente (se puede reconstruir)."""
		o = next((x for x in self.obras if x["id"] == d.get("obra")), None)
		if o is not None:
			o["hecha"] = False
			o["pagada"] = ""
			o["progreso"] = 0.0

	def _bots_construyen(self) -> None:
		"""Los ingenieros bots que no tienen nada mejor que hacer van a la obra pendiente más cercana de su lado."""
		sim = self.sim
		co = self.c.get("obras", {})
		radio_bots = float(co.get("bots_radio", 60))
		radio = float(co.get("radio_trabajo", 4.0))
		escuadras_humanas = {(h.equipo, h.escuadra) for h in self.f.humanos() if h.escuadra}
		for s in sim.soldados.values():
			if not s.es_bot or not s.vivo or s.vehiculo is not None or s.clase not in co.get("clases", ["ingeniero"]) or s.papel:
				continue
			oid = self.bots_obra.get(s.id)
			if oid is not None:
				o = next((x for x in self.obras if x["id"] == oid), None)
				if o is None or o["hecha"] or not (s.orden and s.orden.get("obra")):
					self.bots_obra.pop(s.id, None)
					continue
				if distancia(s.pos, o["pos"]) <= radio and s.id not in self.trabajando:
					self._empezar(s, o)
				continue
			if (s.equipo, s.escuadra) in escuadras_humanas or s.orden is not None or sim.t - s.ultimo_daño < 8:
				continue
			o, d = self.obra_cercana(s.pos)
			if o is None or d > radio_bots or any(v == o["id"] for v in self.bots_obra.values()):
				continue
			if any(not p.es_bot and p.__dict__.get("obra_elegida") == o["id"] for p in sim.soldados.values()):
				continue                                  # esa la va a hacer la persona (1.4.11)
			if o["pagada"] not in ("", s.equipo):
				continue
			b = min(sim.banderas, key=lambda b: math.hypot(b["pos"][0] - o["pos"][0], b["pos"][1] - o["pos"][1])) if sim.banderas else None
			if b is not None and b["dueño"] not in (s.equipo, "neutral", ""):
				continue
			coste = float(co.get("tipos", {}).get(o["tipo"], {}).get("coste", 50))
			if o["pagada"] != s.equipo and self._suministro_disponible(s.equipo, o["pos"]) < coste:
				continue
			self.bots_obra[s.id] = o["id"]
			s.orden = {"tipo": "defender", "pos": list(o["pos"]), "exacto": True, "t": sim.t, "de": s.id, "dato": "", "obra": True}

	# ------------------------------------------------------------------ camiones y puestos
	def al_subir(self, e: dict) -> None:
		v = self.sim.vehiculos.get(e.get("vehiculo"))
		if v is not None and v.id in self.camiones and e.get("asiento") == 0:
			s = self.sim.soldados.get(e.get("quien"))
			if s is not None and not s.es_bot:
				self.sim.evento("camion_carga", para=s.id, carga=int(self.camiones[v.id]))

	def _paso_camiones(self, dt: float) -> None:
		sim = self.sim
		cc = self.c.get("camion", {})
		cp = self.c.get("puestos", {})
		maximo = float(cp.get("maximo", 2000))
		for vid in list(self.camiones):
			v = sim.vehiculos.get(vid)
			if v is None:
				del self.camiones[vid]
				continue
			if v.destruido:
				self.camiones[vid] = 0.0
				continue
			conductor = sim.soldados.get(v.asientos[0].ocupante) if v.asientos and v.asientos[0].ocupante is not None else None
			parado = abs(v.velocidad) < 1.5
			base = sim.mapa.bases.get(v.equipo)
			lleno = float(cc.get("carga", 800))
			if base and parado and math.hypot(v.pos[0] - base["pos"][0], v.pos[1] - base["pos"][1]) < float(cc.get("radio_carga_base", 60)):
				if self.camiones[vid] < lleno:
					self.camiones[vid] = lleno
					if conductor is not None and not conductor.es_bot:
						sim.evento("camion_carga", para=conductor.id, carga=int(lleno), cargado=True)
				continue
			if self.camiones[vid] <= 0 or not parado:
				continue
			cerca = [p for p in self.puestos if p["equipo"] in ("", v.equipo) and p["suministro"] < maximo
					 and math.hypot(p["pos"][0] - v.pos[0], p["pos"][1] - v.pos[1]) < float(cc.get("radio_descarga", 25))]
			if not cerca:
				continue
			p = cerca[0]
			antes = p["suministro"]
			n = min(self.camiones[vid], float(cc.get("descarga_por_segundo", 100)) * dt, maximo - p["suministro"])
			self.camiones[vid] -= n
			p["suministro"] += n
			nuevo = p["equipo"] != v.equipo
			p["equipo"] = v.equipo
			if conductor is not None and int(p["suministro"] // 100) > int(antes // 100):
				conductor.puntos += int(cc.get("puntos_por_100", 2))
				if not conductor.es_bot:
					sim.evento("suministro_descarga", para=conductor.id, puesto=p["nombre"], suministro=int(p["suministro"]), carga=int(self.camiones[vid]))
			minimo = float(cp.get("aparicion_minimo", 100))
			if antes < minimo <= p["suministro"] or nuevo and p["suministro"] >= minimo:
				self.f.a_equipo(v.equipo, "puesto_activo", nombre=p["nombre"], pos=list(p["pos"]), suministro=int(p["suministro"]))

	def _paso_puestos(self) -> None:
		sim = self.sim
		cp = self.c.get("puestos", {})
		r = float(cp.get("radio_enemigo", 15))
		for p in self.puestos:
			if not p["equipo"]:
				continue
			enemigos = any(o.vivo and o.equipo != p["equipo"] and distancia(o.pos, p["pos"]) < r for o in sim.soldados.values())
			amigos = any(o.vivo and o.equipo == p["equipo"] and distancia(o.pos, p["pos"]) < r for o in sim.soldados.values())
			if enemigos and not amigos:
				p["t_sabotaje"] += 1.0
				if p["t_sabotaje"] >= float(cp.get("segundos_sabotaje", 10)):
					antiguo = p["equipo"]
					p["equipo"], p["suministro"], p["t_sabotaje"] = "", 0.0, 0.0
					self.f.a_todos("puesto_perdido", nombre=p["nombre"], pos=list(p["pos"]), equipo=antiguo)
			else:
				p["t_sabotaje"] = 0.0

	# ------------------------------------------------------------------ bengala y detector
	def bengala(self, s) -> bool:
		sim = self.sim
		cb = self.c.get("equipo", {}).get("bengala", {})
		if not s.vivo or s.vehiculo is not None:
			return False
		usadas = self.bengalas.get(s.id, 0)
		if usadas >= int(cb.get("por_vida", 2)):
			self._aviso(s, "sin_bengalas")
			return False
		self.bengalas[s.id] = usadas + 1
		self._t_equipo[s.id] = sim.t
		dx, dy, _ = geo.direccion(s.rumbo)
		d = float(cb.get("distancia", 80))
		x = geo.limitar(s.pos[0] + dx * d, 3, sim.mapa.tamano - 3)
		y = geo.limitar(s.pos[1] + dy * d, 3, sim.mapa.tamano - 3)
		destino = [round(x, 1), round(y, 1), round(sim.mapa.altura(x, y) + 60, 1)]
		# El coste: quien la lanza queda delatado unos segundos y se le oye de lejos.
		s.marcado_hasta = max(s.marcado_hasta, sim.t + float(cb.get("delata_s", 6)))
		s.revelado_hasta = max(s.revelado_hasta, sim.t + float(cb.get("delata_s", 6)))
		s.ruido = max(s.ruido, float(cb.get("ruido_lanzador", 150)))
		sim.evento("bengala_disparo", quien=s.id, equipo=s.equipo, pos=[round(v, 1) for v in s.pos], destino=destino, quedan=int(cb.get("por_vida", 2)) - usadas - 1)
		self.bengalas_vuelo.append({"t": sim.t + float(cb.get("vuelo_s", 2.0)), "pos": destino, "equipo": s.equipo, "sid": s.id})
		return True

	def _paso_bengalas(self) -> None:
		sim = self.sim
		cb = self.c.get("equipo", {}).get("bengala", {})
		for b in [b for b in self.bengalas_vuelo if b["t"] <= sim.t]:
			self.bengalas_vuelo.remove(b)
			radio = float(cb.get("radio", 40))
			hasta = sim.t + float(cb.get("revela_s", 8))
			contactos = []
			for o in sim.soldados.values():
				if o.vivo and o.equipo != b["equipo"] and math.hypot(o.pos[0] - b["pos"][0], o.pos[1] - b["pos"][1]) < radio:
					o.marcado_hasta = max(o.marcado_hasta, hasta)
					contactos.append([round(o.pos[0], 1), round(o.pos[1], 1), round(o.pos[2], 1)])
			sim.evento("bengala_luz", pos=b["pos"], radio=radio, duracion=float(cb.get("revela_s", 8)), equipo=b["equipo"])
			self.f.a_equipo(b["equipo"], "bengala_contactos", pos=b["pos"], contactos=contactos)

	def alternar_detector(self, s) -> None:
		cd = self.c.get("equipo", {}).get("detector", {})
		if s.clase not in cd.get("clases", ["ingeniero"]):
			self._aviso(s, "detector_clase")
			return
		if s.id in self.detector:
			self.detector.discard(s.id)
			self.sim.evento("detector", para=s.id, activo=False)
		elif s.vivo and s.vehiculo is None:
			self.detector.add(s.id)
			self._t_equipo[s.id] = self.sim.t
			self.sim.evento("detector", para=s.id, activo=True)

	def _paso_detector(self) -> None:
		sim = self.sim
		cd = self.c.get("equipo", {}).get("detector", {})
		alcance = float(cd.get("alcance", 20))
		for sid in list(self.detector):
			s = sim.soldados.get(sid)
			if s is None or not s.vivo or s.vehiculo is not None:
				self.detector.discard(sid)
				continue
			s.revelado_hasta = max(s.revelado_hasta, sim.t + 0.6)          # el zumbido del detector se oye
			s.ruido = max(s.ruido, float(cd.get("ruido", 25)))
			minas = [m for m in sim.minas.values() if m.equipo != s.equipo and distancia(m.pos, s.pos) < alcance]
			if minas:
				m = min(minas, key=lambda m: distancia(m.pos, s.pos))
				sim.evento("detector_mina", para=s.id, metros=round(distancia(m.pos, s.pos), 1), pos=list(m.pos), alcance=alcance)

	# ------------------------------------------------------------------ informe
	def informe(self, s) -> None:
		"""Lo que se le cuenta al jugador con la tecla del parte: suministro, puestos, camión, obras y punto de reunión."""
		sim = self.sim
		puestos = [{"nombre": p["nombre"], "pos": list(p["pos"]), "suministro": int(p["suministro"]), "equipo": p["equipo"]} for p in self.puestos]
		obras = sorted((o for o in self.obras), key=lambda o: distancia(o["pos"], s.pos))[:3]
		v = sim.vehiculos.get(s.vehiculo) if s.vehiculo is not None else None
		r = self.reuniones.get((s.equipo, s.escuadra))
		rotos = [d for d in sim.mapa.destructibles if d.get("roto")]
		sim.evento("logistica_estado", para=s.id, activo=self.activo(), reserva=int(self.reserva[s.equipo]), puestos=puestos,
				   obras=[{"nombre": o["nombre"], "tipo": o["tipo"], "pos": list(o["pos"]), "hecha": o["hecha"], "progreso": round(o["progreso"], 2)} for o in obras],
				   camion=int(self.camiones[v.id]) if v is not None and v.id in self.camiones else None,
				   reunion=list(r["pos"]) if r else None, rotos=[d["nombre"] for d in rotos][-5:],
				   clima=self.f.clima.resumen())

	# ------------------------------------------------------------------ bots: camioneros, escoltas y jefes de escuadra
	def puesto_necesitado(self, eq: str, desde) -> dict | None:
		"""El puesto avanzado propio o libre que más suministro necesita (a igualdad, el más cercano)."""
		maximo = float(self.c.get("puestos", {}).get("maximo", 2000))
		lista = [p for p in self.puestos if p["equipo"] in ("", eq) and p["suministro"] < maximo * 0.8]
		if not lista:
			return None
		return min(lista, key=lambda p: (round(p["suministro"] / 200), math.hypot(p["pos"][0] - desde[0], p["pos"][1] - desde[1])))

	def destino_camion(self, s, v) -> tuple | None:
		"""Adónde lleva un bot el camión de suministro: lleno, al puesto que lo necesita; vacío, a la base a cargar.
		Devuelve (x, y, metros a los que se para) o None si no es un camión o no hay nada que hacer (va a las banderas)."""
		if v.id not in self.camiones or not s.es_bot or v.equipo != s.equipo or not self.activo():
			return None
		base = self.sim.mapa.bases.get(v.equipo)
		if self.camiones[v.id] > 0:
			# El puesto elegido se mantiene hasta vaciar el camión (si sigue siendo propio o libre y no está lleno).
			maximo = float(self.c.get("puestos", {}).get("maximo", 2000))
			p = next((x for x in self.puestos if x["id"] == self.objetivo_camion.get(v.id)), None)
			if p is None or p["equipo"] not in ("", v.equipo) or p["suministro"] >= maximo:
				p = self.puesto_necesitado(v.equipo, v.pos)
			if p is not None:
				self.objetivo_camion[v.id] = p["id"]
				return (p["pos"][0], p["pos"][1], 12.0)
			return None
		self.objetivo_camion.pop(v.id, None)
		if base:
			return (base["pos"][0], base["pos"][1], 40.0)
		return None

	def _asignar_conductores(self) -> None:
		"""Un camión sin conductor y con trabajo: el bot libre más cercano de su equipo va a por él y se sube; dos más lo
		escoltan (le siguen y, si hay sitio, suben a la caja)."""
		sim = self.sim
		escuadras_humanas = {(h.equipo, h.escuadra) for h in self.f.humanos() if h.escuadra}
		for vid in list(self.camiones):
			v = sim.vehiculos.get(vid)
			if v is None or v.destruido or not v.equipo:
				continue
			conductor = sim.soldados.get(v.asientos[0].ocupante) if v.asientos and v.asientos[0].ocupante is not None else None
			if conductor is not None:
				if conductor.es_bot:
					self._escoltar(conductor, v, escuadras_humanas)
				continue
			if self.camiones[vid] > 0 and self.puesto_necesitado(v.equipo, v.pos) is None:
				continue
			asignado = next((b for b in sim.soldados.values() if b.orden and b.orden.get("camion") == vid), None)
			if asignado is not None:
				if not asignado.vivo or asignado.vehiculo is not None or sim.t - asignado.orden.get("t", 0) > 90:
					asignado.orden = None
				elif distancia(asignado.pos, v.pos) < float(v.datos.get("radio", 3)) + 3.0:
					asignado.orden = None
					sim._subir(asignado, v, 0)
				continue
			libres = [b for b in sim.soldados.values() if b.es_bot and b.vivo and b.equipo == v.equipo and b.vehiculo is None and not b.papel
					  and b.orden is None and (b.equipo, b.escuadra) not in escuadras_humanas and sim.t - b.ultimo_daño > 10
					  and distancia(b.pos, v.pos) < 150]
			if libres:
				b = min(libres, key=lambda b: distancia(b.pos, v.pos))
				b.orden = {"tipo": "defender", "pos": list(v.pos), "exacto": True, "t": sim.t, "de": b.id, "dato": "", "camion": vid}

	def _escoltar(self, conductor, v, escuadras_humanas) -> None:
		sim = self.sim
		escoltas = [b for b in sim.soldados.values() if b.orden and b.orden.get("escolta") == v.id and b.vivo]
		for b in escoltas:
			b.orden["t"] = sim.t                                  # la orden no caduca mientras dure el viaje
		if len(escoltas) >= 2:
			return
		libres = [b for b in sim.soldados.values() if b.es_bot and b.vivo and b.equipo == v.equipo and b.vehiculo is None and not b.papel
				  and b.orden is None and (b.equipo, b.escuadra) not in escuadras_humanas and distancia(b.pos, v.pos) < 250]
		for b in sorted(libres, key=lambda b: distancia(b.pos, v.pos))[:2 - len(escoltas)]:
			b.orden = {"tipo": "seguidme", "de": conductor.id, "t": sim.t, "dato": "", "escolta": v.id}

	def _soltar_escoltas(self) -> None:
		sim = self.sim
		for b in sim.soldados.values():
			o = b.orden
			if o and o.get("escolta") is not None:
				v = sim.vehiculos.get(o["escolta"])
				cond = sim.soldados.get(v.asientos[0].ocupante) if v is not None and v.asientos and v.asientos[0].ocupante is not None else None
				if v is None or v.destruido or cond is None or cond.id != o.get("de"):
					b.orden = None

	def _reuniones_bots(self) -> None:
		"""Los jefes de las escuadras de bots (sin persona) ponen su punto de reunión cerca del frente, en un sitio sin
		enemigos a la vista, y lo vuelven a poner cuando lo pierden (tras la espera de siempre)."""
		sim = self.sim
		self._soltar_escoltas()
		escuadras = {}
		for b in sim.soldados.values():
			if b.escuadra and b.equipo in EQUIPOS:
				escuadras.setdefault((b.equipo, b.escuadra), []).append(b)
		for clave, miembros in escuadras.items():
			if any(not m.es_bot for m in miembros) or clave in self.reuniones:
				continue
			# El jefe: el bot más antiguo de la escuadra que está vivo y a pie (si el primero va en un vehículo, lo pone otro).
			vivos = sorted((m for m in miembros if m.vivo and not m.papel and m.vehiculo is None and not m.nadando), key=lambda m: m.id)
			if not vivos:
				continue
			jefe = vivos[0]
			if sim.t - jefe.ultimo_daño < 5:
				continue
			eq = jefe.equipo
			if sim.t - self.t_reunion.get(clave, -999) < float(self.cr.get("enfriamiento_s", 60)):
				continue
			ajenas = [b for b in sim.banderas if b["dueño"] != eq]
			if ajenas:
				d = min(math.hypot(b["pos"][0] - jefe.pos[0], b["pos"][1] - jefe.pos[1]) for b in ajenas)
				if d > 300:
					continue                                       # en la retaguardia no: cerca del frente
			lejos = float(self.cr.get("distancia_enemigo_colocar", 50)) * 1.5
			if any(o.vivo and o.equipo != eq and (distancia(o.pos, jefe.pos) < lejos or sim.detectado(eq, o.id) and distancia(o.pos, jefe.pos) < 120)
				   for o in sim.soldados.values()):
				continue
			self.t_reunion.pop(jefe.id, None)
			if self.colocar_reunion(jefe):
				self.t_reunion[clave] = sim.t

	# ------------------------------------------------------------------ cada paso
	def paso(self, dt: float) -> None:
		sim = self.sim
		if self.trabajando:
			self._paso_obras(dt)
		if self.bengalas_vuelo:
			self._paso_bengalas()
		if self.detector and sim.t - self._t_det >= float(self.c.get("equipo", {}).get("detector", {}).get("intervalo_s", 0.4)):
			self._t_det = sim.t
			self._paso_detector()
		if not self.activo():
			return
		if self.camiones:
			self._paso_camiones(dt)
		rb = self.c.get("reserva_base", {})
		for eq in EQUIPOS:
			self.reserva[eq] = min(float(rb.get("maximo", 1000)), self.reserva[eq] + float(rb.get("por_segundo", 1.0)) * dt)
		if sim.ticks % 15 == 0 and self.reuniones:
			d = float(self.cr.get("distancia_destruir", 30))
			for clave, r in list(self.reuniones.items()):
				if any(o.vivo and o.equipo != r["equipo"] and distancia(o.pos, r["pos"]) < d for o in sim.soldados.values()):
					self._perder_reunion(clave, "enemigos")
		if sim.ticks % 30 == 0:
			self._paso_puestos()
		if sim.ticks % 60 == 0:
			self._bots_construyen()
			self._asignar_conductores()
		if sim.ticks % 150 == 75:
			self._reuniones_bots()
		if sim.t >= self.t_oleada:
			self.t_oleada = sim.t + float(self.cr.get("oleada_s", 20))
			self._oleada_reunion()

	def _oleada_reunion(self) -> None:
		sim = self.sim
		self._oleada = True
		try:
			for sid, (punto, clase, principal) in list(self.pendientes.items()):
				s = sim.soldados.get(sid)
				self.pendientes.pop(sid, None)
				if s is None or s.vivo:
					continue
				sim.aparecer(s, punto, clase, principal)
		finally:
			self._oleada = False
