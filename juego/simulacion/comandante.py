"""El comandante por radio (1.4.0): habilidades con coste y recarga que se piden por radio y se apuntan a un punto.

Inspirado en Hell Let Loose (el comandante gasta recursos en habilidades; el avión de reconocimiento revela enemigos en
una zona y esa información no se actualiza después), Insurgency: Sandstorm (la petición de fuego va por radio y se corta
si te hieren o te suprimen: la estación pide que la repitas) y Enlisted (la artillería dura unos segundos y tarda minutos
en volver a estar lista). Todo lo ajustable está en data/datos/comandante.json.

- Un comandante por equipo: el primer jugador humano que lo pide (acción «cmd_asumir»); en solitario el juego lo pide
  por ti si la opción está activada. Sin comandante humano, manda un bot (si la opción lo permite).
- Acciones: «cmd_asumir», «cmd_estado» (devuelve el evento privado «cmd_estado») y «cmd:<habilidad>:<x>:<y>».
- La petición tarda ``locucion_s``: si en ese tiempo te hieren, caes o la supresión pasa de ``corte_supresion``, se corta
  («cmd_cortado»: «Repita, cambio») y no se gasta nada.
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from . import armas_sim
from .entidades import distancia
from .frente import ajustes

EQUIPOS = ("A", "B")
TIPOS = ("artilleria", "humo", "reconocimiento", "suministros", "refuerzos")
MAX_CAJAS = 4             # 1.4.9: cajas de suministros que un bando puede tener a la vez en tierra (la más vieja se va)


def habilidades_de(nacion: str = "") -> dict:
	"""Las habilidades de un ejército (1.4.0, para los mods): las de serie («habilidades») con los cambios de su época
	(«por_era») y los de su ejército («por_nacion») encima. Un cambio null quita la habilidad; una habilidad nueva dice
	con «como» qué hace (artilleria, humo, reconocimiento, suministros o refuerzos). «sonido» cambia el sonido que se oye
	(la salida de la artillería, el avión, la caída de la caja o la llegada de los refuerzos) y «sonido_silbido», el del
	proyectil que llega."""
	c = ajustes("comandante")
	habs = {k: dict(v) for k, v in (c.get("habilidades") or {}).items() if isinstance(v, dict)}
	if nacion:
		from . import datos
		era = str(datos.nacion(nacion).get("era", "") or "")
		for tabla, clave in (("por_era", era), ("por_nacion", nacion)):
			for hid, cambio in ((c.get(tabla) or {}).get(clave) or {}).items():
				if cambio is None:
					habs.pop(hid, None)
				elif isinstance(cambio, dict):
					habs[hid] = {**habs.get(hid, {}), **cambio}
	return {k: v for k, v in habs.items() if como(k, v) in TIPOS}


def como(hid: str, h: dict | None) -> str:
	"""Qué hace una habilidad: la suya («como») o su propio identificador."""
	return str((h or {}).get("como") or hid)


class Mando:
	def __init__(self, frente):
		self.f = frente
		self.sim = frente.sim
		c = ajustes("comandante")
		self.c = c
		rec = c.get("recurso", {})
		self.recursos = {eq: float(rec.get("inicial", 80)) for eq in EQUIPOS}
		self.listo: dict = {eq: {} for eq in EQUIPOS}            # equipo -> habilidad -> segundo en que vuelve a estar lista
		self.avisado: dict = {eq: {} for eq in EQUIPOS}
		self.jefe: dict = {eq: None for eq in EQUIPOS}           # id del jugador humano al mando
		self.peticiones: list[dict] = []
		self.efectos: list[dict] = []                            # lo programado: impactos, humo, foto, caja...
		self.cajas: list[dict] = []                              # suministros lanzados que reponen munición
		self.fotos: dict = {eq: None for eq in EQUIPOS}
		self.t_bot = {eq: 20.0 for eq in EQUIPOS}

	@property
	def habilidades(self) -> dict:
		return self.c.get("habilidades", {})

	def habs(self, eq: str) -> dict:
		"""Las habilidades del bando, según su ejército (las de serie si el mapa no dice ejército)."""
		nac = self.sim.nacion(eq) if hasattr(self.sim, "nacion") else ""
		cache = self.__dict__.setdefault("_habs", {})
		if (eq, nac) not in cache:
			cache[(eq, nac)] = habilidades_de(nac)
		return cache[(eq, nac)]

	def _hid(self, eq: str, tipo: str) -> str:
		"""La habilidad del bando que hace «tipo» (para el bot comandante): la primera que esté lista y se pueda pagar
		(así el bot usa también las de los mods, como un napalm que hace de artillería), o la primera que haya."""
		todas = [(k, h) for k, h in self.habs(eq).items() if como(k, h) == tipo]
		listas = [k for k, h in todas if self.listo[eq].get(k, 0) <= self.sim.t and self.recursos[eq] >= float(h.get("coste", 0))]
		if listas:
			return listas[self.sim.rng.randrange(len(listas))] if len(listas) > 1 else listas[0]
		return todas[0][0] if todas else ""

	def activo(self) -> bool:
		return self.f.op.get("comandante", True) and self.f.con_mando()

	# ------------------------------------------------------------------ acciones de los jugadores
	def accion(self, s, nombre: str, partes: list) -> None:
		sim = self.sim
		if not self.activo():
			sim.evento("aviso", para=s.id, texto="cmd_no_disponible")
			sim.evento("cmd_aviso", para=s.id, motivo="no_disponible")
			return
		if nombre == "cmd_asumir":
			self.asumir(s)
		elif nombre == "cmd_estado":
			self.estado(s)
		elif nombre == "cmd" and len(partes) >= 2:
			x = y = None
			if len(partes) >= 4:
				try:
					x, y = float(partes[2]), float(partes[3])
				except ValueError:
					x = y = None
			self.pedir(s, partes[1], x, y)

	def asumir(self, s) -> bool:
		if s.es_bot:
			return False
		actual = self.sim.soldados.get(self.jefe.get(s.equipo)) if self.jefe.get(s.equipo) is not None else None
		if actual is not None and actual.id != s.id and not actual.es_bot:
			self.sim.evento("cmd_aviso", para=s.id, motivo="ya_hay_jefe", nombre=actual.nombre)
			return False
		self.jefe[s.equipo] = s.id
		self.sim.evento("cmd_jefe", para=s.id, equipo=s.equipo, recurso=round(self.recursos[s.equipo]))
		return True

	def es_jefe(self, s) -> bool:
		return self.jefe.get(s.equipo) == s.id

	def estado(self, s) -> None:
		eq = s.equipo
		habs = []
		for hid, h in self.habs(eq).items():
			habs.append({"id": hid, "coste": int(h.get("coste", 0)), "falta": max(0, math.ceil(self.listo[eq].get(hid, 0) - self.sim.t)),
						 "objetivo": bool(h.get("objetivo", True))})
		foto = self.fotos.get(eq)
		self.sim.evento("cmd_estado", para=s.id, recurso=int(self.recursos[eq]), maximo=int(self.c.get("recurso", {}).get("maximo", 300)),
						jefe=self.es_jefe(s), habilidades=habs, foto=foto)

	def pedir(self, s, hid: str, x, y, retraso_extra: float = 0.0) -> bool:
		"""Empieza una petición por radio. Devuelve False si no se puede (y avisa a quien la pide). «retraso_extra»: los
		segundos que la batería tarda de más (los bots según su nivel de dificultad, ver juego/ia/doctrina.py)."""
		sim = self.sim
		eq = s.equipo
		h = self.habs(eq).get(hid)
		if h is None or not s.vivo:
			return False
		if not s.es_bot:
			if self.jefe.get(eq) is None or self.sim.soldados.get(self.jefe[eq]) is None:
				self.asumir(s)
			if not self.es_jefe(s):
				sim.evento("cmd_aviso", para=s.id, motivo="no_eres_jefe")
				return False
		falta = self.listo[eq].get(hid, 0) - sim.t
		if falta > 0:
			sim.evento("cmd_aviso", para=s.id, motivo="recarga", habilidad=hid, falta=math.ceil(falta))
			return False
		coste = float(h.get("coste", 0))
		if self.recursos[eq] < coste:
			sim.evento("cmd_aviso", para=s.id, motivo="sin_recursos", habilidad=hid, coste=int(coste), recurso=int(self.recursos[eq]))
			return False
		if any(p["equipo"] == eq for p in self.peticiones):
			sim.evento("cmd_aviso", para=s.id, motivo="ocupado")
			return False
		if h.get("objetivo", True):
			if x is None or y is None:
				dx, dy, _ = geo.direccion(s.rumbo)
				x, y = s.pos[0] + dx * 150, s.pos[1] + dy * 150
			x = geo.limitar(x, 5, sim.mapa.tamano - 5)
			y = geo.limitar(y, 5, sim.mapa.tamano - 5)
		else:
			x, y = s.pos[0], s.pos[1]
		dur = float(self.c.get("locucion_s", 3.0))
		self.peticiones.append({"equipo": eq, "hab": hid, "sid": s.id, "x": x, "y": y, "t0": sim.t, "fin": sim.t + dur, "vida": s.vida,
								"retraso_extra": max(0.0, float(retraso_extra or 0.0))})
		sim.evento("cmd_locucion", para=s.id, habilidad=hid, segundos=dur, pos=[round(x, 1), round(y, 1), 0.0])
		return True

	# ------------------------------------------------------------------ cada paso
	def paso(self, dt: float) -> None:
		sim = self.sim
		if not self.activo():
			return
		rec = self.c.get("recurso", {})
		maximo = float(rec.get("maximo", 300))
		for eq in EQUIPOS:
			banderas = sum(1 for b in sim.banderas if b["dueño"] == eq)
			self.recursos[eq] = min(maximo, self.recursos[eq] + (float(rec.get("por_segundo", 0.5)) + banderas * float(rec.get("por_bandera", 0.12))) * dt)
			jefe = sim.soldados.get(self.jefe[eq]) if self.jefe[eq] is not None else None
			if self.jefe[eq] is not None and jefe is None:
				self.jefe[eq] = None                         # se fue de la partida
			# «Artillería lista»: aviso al comandante humano cuando una habilidad vuelve a estar disponible.
			if jefe is not None and sim.ticks % 30 == 0:
				for hid, t in self.listo[eq].items():
					if t <= sim.t and self.avisado[eq].get(hid) != t:
						self.avisado[eq][hid] = t
						sim.evento("cmd_listo", para=jefe.id, habilidad=hid)
		corte = float(self.c.get("corte_supresion", 0.6))
		for p in list(self.peticiones):
			s = sim.soldados.get(p["sid"])
			cortada = s is None or not s.vivo or s.ultimo_daño > p["t0"] or s.supresion >= corte
			if cortada:
				self.peticiones.remove(p)
				if s is not None:
					sim.evento("cmd_cortado", para=s.id, habilidad=p["hab"])
				continue
			if sim.t >= p["fin"]:
				self.peticiones.remove(p)
				self._confirmar(p, s)
		for e in [e for e in self.efectos if e["t"] <= sim.t]:
			self.efectos.remove(e)
			try:
				self._efecto(e)
			except Exception:
				from ..nucleo import registro
				registro.log("frente").exception("Fallo en un efecto del comandante")
		if sim.ticks % 60 == 0 and self.cajas:
			self._cajas()
		if self.f.op.get("comandante_bots", True):
			for eq in EQUIPOS:
				if self.jefe[eq] is None and sim.t >= self.t_bot[eq]:
					self.t_bot[eq] = sim.t + float(self.c.get("bots", {}).get("intervalo_s", 15))
					try:
						self._bot(eq)
					except Exception:
						from ..nucleo import registro
						registro.log("frente").exception("Fallo en el bot comandante")

	def _confirmar(self, p: dict, s) -> None:
		sim = self.sim
		eq, hid = p["equipo"], p["hab"]
		h = self.habs(eq)[hid]
		tipo = como(hid, h)
		self.recursos[eq] -= float(h.get("coste", 0))
		self.listo[eq][hid] = sim.t + float(h.get("recarga", 60))
		retraso = float(h.get("retraso", 0)) + float(p.get("retraso_extra", 0.0))
		pos = [round(p["x"], 1), round(p["y"], 1), round(sim.mapa.altura(p["x"], p["y"]), 1)]
		self.f.a_equipo(eq, "cmd_confirmado", habilidad=hid, retraso=retraso, pos=pos, quien=s.id, nombre=s.nombre)
		base = {"hab": hid, "equipo": eq, "sid": s.id, "pos": pos}
		if tipo == "artilleria":
			from . import datos
			# Justicia (ia.json): cada proyectil silba al menos «silbido_artilleria_s» antes de caer.
			silbido = max(1.6, float(datos.ia().get("justicia", {}).get("silbido_artilleria_s", 1.6) or 1.6))
			n = max(1, int(h.get("proyectiles", 10)))
			dur = float(h.get("duracion", 14))
			for i in range(n):
				t = sim.t + retraso + dur * i / n + sim.rng.uniform(0, dur / n * 0.6)
				a = sim.rng.uniform(0, math.tau)
				r = float(h.get("dispersion", 28)) * math.sqrt(sim.rng.random())
				x = geo.limitar(p["x"] + math.cos(a) * r, 3, sim.mapa.tamano - 3)
				y = geo.limitar(p["y"] + math.sin(a) * r, 3, sim.mapa.tamano - 3)
				z = sim.mapa.suelo(x, y)[0]
				self.efectos.append(dict(base, t=t - silbido, tipo="silbido", pos=[round(x, 1), round(y, 1), round(z, 1)]))
				self.efectos.append(dict(base, t=t, tipo="impacto", pos=[x, y, z]))
			self.efectos.append(dict(base, t=sim.t + max(0.0, retraso - 3), tipo="salida"))
		elif tipo == "refuerzos":
			# Como mucho «tickets», y nunca más de una fracción de los tickets de la partida (en partidas cortas, pocos).
			n = max(1, min(int(h.get("tickets", 20)), round(float(sim.opciones.get("tickets", 200)) * float(h.get("tickets_fraccion", 0.1)))))
			sim.tickets[eq] = sim.tickets.get(eq, 0) + n
			self.f.a_todos("cmd_refuerzos", equipo=eq, tickets=n, pos=list(s.pos), **self._sonido(h))
		else:
			self.efectos.append(dict(base, t=sim.t + retraso, tipo=tipo))
			if tipo == "reconocimiento":
				self.efectos.append(dict(base, t=sim.t + max(0.0, retraso - 4), tipo="avion"))

	def _atacante(self, e: dict):
		"""Quién «dispara» la artillería: quien la pidió o, si ya no está, cualquiera de su equipo (para que no dañe a los suyos)."""
		s = self.sim.soldados.get(e["sid"])
		if s is not None and s.equipo == e["equipo"]:
			return s
		return next((o for o in self.sim.soldados.values() if o.equipo == e["equipo"]), None)

	def _efecto(self, e: dict) -> None:
		sim = self.sim
		h = self.habs(e["equipo"]).get(e["hab"], {})
		tipo = e["tipo"]
		if tipo == "salida":
			sim.evento("cmd_salida", equipo=e["equipo"], pos=e["pos"], **self._sonido(h))
		elif tipo == "silbido":
			sim.evento("cmd_silbido", pos=e["pos"], equipo=e["equipo"], **self._sonido(h, "sonido_silbido"))
		elif tipo == "impacto":
			arma = str(h.get("arma", "explosion_artilleria"))
			from . import datos            # el arma entera: un napalm de un mod deja su fuego
			armas_sim.explosion(sim, e["pos"], float(h.get("radio", 9)), float(h.get("daño", 150)), float(h.get("daño_vehiculo", 170)),
								self._atacante(e), arma, {**datos.arma(arma), "radio": float(h.get("radio", 9))})
		elif tipo == "humo":
			x, y = e["pos"][0], e["pos"][1]
			dur = float(h.get("duracion", 45))
			sim.mapa.humos = [hm for hm in sim.mapa.humos if hm[3] > sim.t]
			sim.mapa.humos.append((x, y, float(h.get("radio", 22)), sim.t + dur))
			sim.evento("cmd_humo", pos=e["pos"], radio=float(h.get("radio", 22)), duracion=dur, equipo=e["equipo"], habilidad=e["hab"])
		elif tipo == "avion":
			sim.evento("cmd_avion", pos=[e["pos"][0], e["pos"][1], 250.0], equipo=e["equipo"], **self._sonido(h))
		elif tipo == "reconocimiento":
			self._foto(e, h)
		elif tipo == "suministros":
			# 1.4.9 (foro): «duracion» 0 o menos es una caja que se queda en tierra toda la partida (la de serie y las
			# de los mods); cada bando tiene como mucho MAX_CAJAS a la vez y la más vieja se retira.
			dur = float(h.get("duracion", 0) or 0)
			caja = {"pos": e["pos"], "equipo": e["equipo"], "hasta": sim.t + dur if dur > 0 else math.inf, "radio": float(h.get("radio", 12))}
			self.cajas.append(caja)
			propias = [c for c in self.cajas if c["equipo"] == e["equipo"]]
			for vieja in propias[:-MAX_CAJAS]:
				self.cajas.remove(vieja)
			self.f.logistica.añadir_suministro(e["equipo"], e["pos"], float(h.get("suministro", 300)))
			sim.evento("cmd_suministros", pos=e["pos"], equipo=e["equipo"], duracion=dur, habilidad=e["hab"], **self._sonido(h))

	@staticmethod
	def _sonido(h: dict, campo: str = "sonido") -> dict:
		"""El sonido propio de una habilidad de un mod, si lo tiene (el cliente usa el de serie si no)."""
		return {"sonido": str(h[campo])} if h.get(campo) else {}

	def _foto(self, e: dict, h: dict) -> None:
		"""La foto del avión: los enemigos que hay ahora en la zona. No se actualiza: envejece en la memoria del jugador."""
		sim = self.sim
		eq = e["equipo"]
		radio = float(h.get("radio", 160))
		hasta = sim.t + float(h.get("marcar_s", 8))
		contactos = []
		for o in sim.soldados.values():
			if not o.vivo or o.equipo == eq:
				continue
			if math.hypot(o.pos[0] - e["pos"][0], o.pos[1] - e["pos"][1]) > radio:
				continue
			if o.vehiculo is not None:
				v = sim.vehiculos.get(o.vehiculo)
				tipo = v.tipo if v is not None else "vehiculo"
				if any(c.get("vehiculo") == o.vehiculo for c in contactos):
					continue
				contactos.append({"tipo": tipo, "vehiculo": o.vehiculo, "pos": [round(o.pos[0], 1), round(o.pos[1], 1), round(o.pos[2], 1)]})
			else:
				contactos.append({"tipo": "infanteria", "pos": [round(o.pos[0], 1), round(o.pos[1], 1), round(o.pos[2], 1)]})
			sim.detectados[eq][o.id] = max(sim.detectados[eq].get(o.id, 0), hasta)
		for c in contactos:
			c.pop("vehiculo", None)
		foto = {"t": round(sim.t, 1), "pos": e["pos"], "radio": radio, "contactos": contactos}
		self.fotos[eq] = foto
		self.f.a_equipo(eq, "cmd_foto", foto=foto)

	def _cajas(self) -> None:
		sim = self.sim
		self.cajas = [c for c in self.cajas if c["hasta"] > sim.t]
		for c in self.cajas:
			for s in sim.soldados.values():
				if not s.vivo or s.equipo != c["equipo"] or s.vehiculo is not None or distancia(s.pos, c["pos"]) > c["radio"]:
					continue
				sim._reponer_en_caja(s, "suministros")      # el mismo ritmo y los mismos topes que las cajas de la base

	# ------------------------------------------------------------------ el bot comandante
	def _bot(self, eq: str) -> None:
		"""Un comandante bot usa la misma radio, con la información que tiene su equipo (nada de trampas)."""
		sim = self.sim
		cb = self.c.get("bots", {})
		radio = next((o for o in sim.soldados.values() if o.es_bot and o.vivo and o.equipo == eq and o.vehiculo is None), None)
		if radio is None or any(p["equipo"] == eq for p in self.peticiones):
			return
		otro = "B" if eq == "A" else "A"

		def puede(tipo):
			hid = self._hid(eq, tipo)
			h = self.habs(eq).get(hid)
			return h is not None and self.listo[eq].get(hid, 0) <= sim.t and self.recursos[eq] >= float(h.get("coste", 0))
		# Refuerzos si vamos perdiendo.
		if puede("refuerzos") and getattr(sim.modo, "usa_tickets", True) and sim.tickets.get(eq, 0) < sim.tickets.get(otro, 0) * float(cb.get("reserva_refuerzos", 0.7)):
			self.pedir(radio, self._hid(eq, "refuerzos"), None, None)
			return
		# Artillería sobre un grupo de enemigos que el equipo ve de verdad.
		vistos = [o for o in sim.soldados.values() if o.vivo and o.equipo == otro and sim.detectado(eq, o.id)]
		if puede("artilleria") and vistos:
			rg = float(cb.get("radio_grupo", 30))
			mejor = max(vistos, key=lambda o: sum(1 for q in vistos if distancia(q.pos, o.pos) < rg))
			n = sum(1 for q in vistos if distancia(q.pos, mejor.pos) < rg)
			# Distancia de seguridad: la de la doctrina del ejército (ia.json); con el enemigo «agarrado al cinturón» no hay
			# artillería. El error y el retardo de la batería salen del nivel de dificultad (juego/ia/doctrina.py).
			doc = getattr(getattr(sim, "ia", None), "doctrina", None)
			seguridad = max(rg * 1.5, doc.distancia_seguridad(eq)) if doc is not None else rg * 1.5
			propios = sum(1 for q in sim.soldados.values() if q.vivo and q.equipo == eq and distancia(q.pos, mejor.pos) < seguridad)
			if n >= int(cb.get("minimo_contactos_artilleria", 3)) and propios == 0:
				hid = self._hid(eq, "artilleria")
				x, y, extra = mejor.pos[0], mejor.pos[1], 0.0
				if doc is not None:
					x, y, extra = doc.ajustar_artilleria(eq, x, y, float(self.habs(eq).get(hid, {}).get("retraso", 0)))
				self.pedir(radio, hid, x, y, retraso_extra=extra)
				return
		# Banderas: la más disputada o la enemiga más cercana a lo nuestro.
		ajenas = [b for b in sim.banderas if b["dueño"] != eq]
		if puede("reconocimiento") and ajenas:
			b = min(ajenas, key=lambda b: min((math.hypot(b["pos"][0] - q["pos"][0], b["pos"][1] - q["pos"][1]) for q in sim.banderas if q["dueño"] == eq),
											  default=0.0))
			self.pedir(radio, self._hid(eq, "reconocimiento"), b["pos"][0], b["pos"][1])
			return
		atacadas = [b for b in sim.banderas if b["dueño"] != eq and b.get("presentes", {}).get(eq, 0) > 0]
		if puede("humo") and atacadas:
			b = atacadas[0]
			self.pedir(radio, self._hid(eq, "humo"), b["pos"][0], b["pos"][1])
			return
		propias = [b for b in sim.banderas if b["dueño"] == eq and b.get("disputa")]
		maximo = float(self.c.get("recurso", {}).get("maximo", 300))
		if puede("suministros") and propias and self.recursos[eq] > maximo * 0.6:
			b = propias[0]
			self.pedir(radio, self._hid(eq, "suministros"), b["pos"][0], b["pos"][1])
