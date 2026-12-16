"""Modos de juego: Conquista, Combate por equipos, Entrenamiento y Misión.

Cada modo decide cuándo se gana: tickets y banderas en Conquista, bajas en Combate por equipos, objetivos en orden
en una Misión. Ninguno sabe nada de sonido ni de teclado: solo emite eventos.
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from ..nucleo.i18n import tr
from . import datos
from .entidades import Objetivo

VEL_CAPTURA = 0.07          # por segundo y por soldado de ventaja (hasta 3): unos 14 s con uno solo, desde neutral
SANGRADO = 12.0             # segundos por ticket y bandera de diferencia (hasta dos banderas de diferencia)
AVISOS_TICKETS = (100, 50, 25, 10)


class Modo:
	id = "base"
	usa_tickets = True
	usa_banderas = True

	@property
	def nombre(self) -> str:
		return self.id

	def iniciar(self, sim) -> None:
		self._avisados = {"A": set(), "B": set()}

	def paso(self, sim, dt: float) -> None:
		pass

	def al_morir(self, sim, s, atacante) -> None:
		if self.usa_tickets:
			self.quitar_ticket(sim, s.equipo, 1)

	def quitar_ticket(self, sim, eq: str, n: int) -> None:
		if eq not in sim.tickets:
			return
		sim.tickets[eq] = max(0, sim.tickets[eq] - n)
		for umbral in AVISOS_TICKETS:
			if sim.tickets[eq] <= umbral and umbral not in self._avisados[eq] and sim.tickets[eq] > 0:
				self._avisados[eq].add(umbral)
				sim.evento("tickets_bajos", equipo=eq, quedan=sim.tickets[eq])
		if sim.tickets[eq] <= 0 and not sim.terminada:
			self.terminar(sim, "B" if eq == "A" else "A", "tickets")

	def terminar(self, sim, ganador: str, motivo: str) -> None:
		if sim.terminada:
			return
		sim.terminada = True
		sim.ganador = ganador
		sim.motivo_fin = motivo
		sim.evento("fin", ganador=ganador, motivo=motivo)

	def comprobar_tiempo(self, sim) -> None:
		limite = float(sim.opciones.get("tiempo_limite", 0) or 0)
		if limite and sim.t >= limite and not sim.terminada:
			a, b = sim.tickets["A"], sim.tickets["B"]
			self.terminar(sim, "A" if a > b else "B" if b > a else "", "tiempo")

	def describir(self, sim) -> str:
		return ""


class Conquista(Modo):
	id = "conquista"

	@property
	def nombre(self) -> str:
		return tr("Conquista")

	def iniciar(self, sim) -> None:
		super().iniciar(sim)
		self._sangrado = {"A": 0.0, "B": 0.0}

	def paso(self, sim, dt: float) -> None:
		paso_banderas(sim, dt)
		fa = sum(1 for b in sim.banderas if b["dueño"] == "A")
		fb = sum(1 for b in sim.banderas if b["dueño"] == "B")
		if fa != fb and sim.banderas:
			perdedor = "B" if fa > fb else "A"
			# Solo sangra quien tiene menos banderas y el otro tiene al menos la mitad.
			if max(fa, fb) * 2 >= len(sim.banderas):
				self._sangrado[perdedor] += min(2, abs(fa - fb)) * dt / SANGRADO
				if self._sangrado[perdedor] >= 1:
					n = int(self._sangrado[perdedor])
					self._sangrado[perdedor] -= n
					self.quitar_ticket(sim, perdedor, n)
		self.comprobar_tiempo(sim)

	def describir(self, sim) -> str:
		return tr("Captura y mantén las banderas. Cada baja cuesta un ticket, y el equipo con menos banderas pierde tickets poco a poco. Gana quien deje al otro sin tickets.")


class CombateEquipos(Modo):
	id = "equipos"
	usa_banderas = False

	@property
	def nombre(self) -> str:
		return tr("Combate por equipos")

	def iniciar(self, sim) -> None:
		super().iniciar(sim)
		sim.banderas = []
		limite = int(sim.opciones.get("tickets", 100))
		sim.tickets = {"A": limite, "B": limite}

	def paso(self, sim, dt: float) -> None:
		self.comprobar_tiempo(sim)

	def describir(self, sim) -> str:
		return tr("Sin banderas: cada baja resta un ticket a su equipo. Gana el que aguante.")


class Entrenamiento(Modo):
	id = "entrenamiento"
	usa_tickets = False

	@property
	def nombre(self) -> str:
		return tr("Entrenamiento libre")

	def iniciar(self, sim) -> None:
		super().iniciar(sim)
		sim.tickets = {"A": 9999, "B": 9999}
		self._dianas_t: dict = {}
		self.poner_dianas(sim)
		self.poner_nido(sim)

	def poner_nido(self, sim) -> None:
		"""Un nido de ametralladora en la base del jugador, para practicar (el tutorial «Armas fijas» lo pide): en los
		mapas generados los nidos están junto a las banderas, lejos, y en el campo de instrucción no había ninguno cerca
		(foro, 1.4.7). Detrás de la base, a unos 25 metros, sin tapar las dianas; mira hacia el enemigo."""
		base = sim.mapa.bases.get("A")
		if not base or any(v.equipo == "A" and datos.tipo_base(v.tipo) == "ametralladora_fija" and
						   math.dist(v.pos[:2], base["pos"][:2]) < 120 for v in sim.vehiculos.values()):
			return
		bx, by = base["pos"][:2]
		obj = sim._bandera_objetivo("A", (bx, by))
		frente = geo.rumbo_hacia(bx, by, *obj["pos"]) if obj else 0.0
		for giro in (180, 150, 210, 120, 240, 90, 270):
			dx, dy, _ = geo.direccion((frente + giro) % 360)
			x, y = bx + dx * 25, by + dy * 25
			if sim.mapa.edificio_en(x, y) is not None or sim.mapa.es_agua(x, y) or \
					any(math.dist((x, y), v.pos[:2]) < 8 for v in sim.vehiculos.values()):
				continue
			sim.crear_vehiculo({"tipo": "ametralladora_fija", "equipo": "A", "pos": [x, y], "rumbo": frente})
			return

	def poner_dianas(self, sim) -> None:
		"""Dianas de práctica cerca de la base del jugador: a 15, 30, 60 y 120 metros, a distintos rumbos."""
		base = sim.mapa.bases.get("A")
		if not base:
			return
		bx, by = base["pos"]
		self._dianas_frente: list = []
		if sim.mapa.plataformas and sim.mapa.plataforma_en(bx, by) is not None:
			return
		for i, (dist, rumbo) in enumerate(((15, 0), (30, 40), (60, 320), (120, 0), (45, 90), (45, 270))):
			dx, dy, _ = geo.direccion(rumbo)
			x, y = bx + dx * dist, by + dy * dist
			if sim.mapa.edificio_en(x, y) is not None or sim.mapa.es_agua(x, y):
				continue
			z = sim.mapa.altura(x, y) + 1.2
			o = Objetivo(sim.nuevo_id(), tr("Diana a {d} metros").format(d=dist), "diana", [x, y, z], 6.0, 6.0, "B", radio=0.6)
			sim.objetivos[o.id] = o
			if dist != 45:
				self._dianas_frente.append(o.id)     # las de delante; las dos de 45 están a los lados

	def aparicion_buena(self, sim, equipo: str, p) -> bool:
		"""Desde este punto de aparición de la base, ¿quedan delante (a menos de 70 grados de hacia donde se mira al
		aparecer), a la vista y a más de 10 metros las dianas de 15, 30, 60 y 120 metros? Las apariciones forman un anillo
		alrededor del centro y desde algunas la de 15 quedaba a un lado o pegada, y el Tabulador no la elegía (foro, 1.4.7)."""
		if equipo != "A":
			return True
		x, y = p[0], p[1]
		obj = sim._bandera_objetivo(equipo, (x, y))
		if obj is None:
			return True
		rumbo = geo.rumbo_hacia(x, y, *obj["pos"])
		ojos = (x, y, sim.mapa.altura(x, y) + 1.6)
		for oid in getattr(self, "_dianas_frente", ()):
			o = sim.objetivos.get(oid)
			if o is None:
				continue
			if abs(geo.dif_angulo(rumbo, geo.rumbo_hacia(x, y, o.pos[0], o.pos[1]))) > 70 or math.dist(ojos, o.pos) < 10 \
					or not sim.mapa.vision(ojos, o.pos):
				return False
		return True

	def paso(self, sim, dt: float) -> None:
		for o in sim.objetivos.values():
			if o.tipo == "diana" and o.destruido:
				self._dianas_t.setdefault(o.id, sim.t)
				if sim.t - self._dianas_t[o.id] > 4:
					o.destruido = False
					o.vida = o.vida_max
					del self._dianas_t[o.id]
					sim.evento("diana_vuelve", objetivo=o.id, pos=list(o.pos))
		paso_banderas(sim, dt)

	def al_morir(self, sim, s, atacante) -> None:
		pass


# ------------------------------------------------------------------ banderas
def paso_banderas(sim, dt: float) -> None:
	vivos = [s for s in sim.soldados.values() if s.vivo]
	for i, b in enumerate(sim.banderas):
		bz = sim.mapa.altura(b["pos"][0], b["pos"][1])
		pres = {"A": [], "B": []}
		for s in vivos:
			if s.vehiculo is not None:
				v = sim.vehiculos.get(s.vehiculo)
				if v is None or v.categoria in ("aire", "agua") or v.tipo == "portaaviones":
					continue
			if abs(s.pos[2] - bz) > 12:
				continue
			if math.hypot(s.pos[0] - b["pos"][0], s.pos[1] - b["pos"][1]) <= b.get("radio", 14):
				pres[s.equipo].append(s)
		na, nb = len(pres["A"]), len(pres["B"])
		antes_disputa = b.get("disputa", False)
		b["presentes"] = {"A": na, "B": nb}
		diff = na - nb
		dueño = b["dueño"]
		disputa = (dueño == "A" and nb > 0) or (dueño == "B" and na > 0)
		if disputa and not antes_disputa:
			sim.evento("bandera", indice=i, nombre=b["nombre"], estado="disputa", equipo=dueño, pos=list(b["pos"]) + [bz])
		b["disputa"] = disputa
		if diff == 0:
			continue
		paso_p = VEL_CAPTURA * min(abs(diff), 3) * dt * (1 if diff > 0 else -1)
		p0 = b["progreso"]
		p1 = max(-1.0, min(1.0, p0 + paso_p))
		b["progreso"] = p1
		# Neutralizar: el dueño pierde la bandera al cruzar el cero.
		if dueño == "A" and p1 <= 0 < p0 or dueño == "B" and p1 >= 0 > p0:
			b["dueño"] = "neutral"
			sim.evento("bandera", indice=i, nombre=b["nombre"], estado="neutral", equipo=dueño, pos=list(b["pos"]) + [bz])
		if p1 >= 1.0 and b["dueño"] != "A":
			_capturar(sim, i, b, "A", pres["A"], bz)
		elif p1 <= -1.0 and b["dueño"] != "B":
			_capturar(sim, i, b, "B", pres["B"], bz)


def _capturar(sim, i, b, eq, presentes, bz) -> None:
	b["dueño"] = eq
	b["disputa"] = False
	for s in presentes:
		s.capturas += 1
		s.puntos += 3
	sim.evento("bandera", indice=i, nombre=b["nombre"], estado="capturada", equipo=eq, pos=list(b["pos"]) + [bz], quienes=[s.id for s in presentes])


# ------------------------------------------------------------------ misión
TIPOS_OBJETIVO = ("capturar", "defender", "destruir", "eliminar", "llegar", "sobrevivir", "proteger", "destruir_vehiculos",
				  "sigilo", "eliminar_oficial", "rescatar", "recoger", "puesto_tirador", "contener", "contrafrancotirador")
SIN_PUNTO = ("eliminar", "sobrevivir", "destruir_vehiculos")
LEJOS_DE_LA_SALIDA = 200.0      # metros: en sigilo, ni guardias ni sus apariciones cerca de donde empieza el jugador


class Mision(Modo):
	"""Una misión: objetivos en orden, para el equipo de quien juega. Se gana al cumplirlos todos."""
	id = "mision"

	def __init__(self, ficha: dict):
		self.ficha = ficha
		self.objetivos = [dict(o) for o in ficha.get("objetivos", [])]
		# Las banderas solo existen si algún objetivo es tomarlas o defenderlas. En un rescate, un sabotaje o una
		# infiltración los puntos del mapa son solo lugares: nadie las captura ni se anuncian (1.4.5, foro).
		self.usa_banderas = any(o.get("tipo") in ("capturar", "defender") for o in self.objetivos)
		self.actual = 0
		self.equipo = ficha.get("equipo_jugador", "A")
		self.jugador_id = None
		self._t_obj = 0.0
		self._bajas = 0
		self._vehiculos = 0
		self._fallo = ""
		self.sigilo = bool(ficha.get("sigilo"))
		self.alarma = False
		self._personaje = None           # id del oficial o del prisionero del objetivo actual
		self._bajas_jugador = 0
		self._edificio = None            # el puesto de tirador elegido (Edificio)
		self._tiradores: list[int] = []  # francotiradores enemigos del objetivo actual
		self._t_oleada = 0.0
		self._fuera_puesto = 0.0
		self.sospecha = 0.0              # 0..1: cuánto se han dado cuenta los guardias; en 1 salta la alarma
		self._aviso_sospecha = False
		# 1.4.11 (GitHub, issue 18, MichalBrajer123): misión de soldado raso. Manda un bot con nombre (el jefe de la
		# campaña), que va hacia cada objetivo y da las órdenes; quien juega le sigue y no manda la escuadra.
		self.raso = ficha.get("soldado_raso") if isinstance(ficha.get("soldado_raso"), dict) else None
		self.jefe_id: int | None = None
		self._obj_jefe = -1
		self._t_raso = 0.0

	@property
	def nombre(self) -> str:
		return self.ficha.get("nombre", tr("Misión"))

	def iniciar(self, sim) -> None:
		super().iniciar(sim)
		t = self.ficha.get("tickets", {})
		if isinstance(t, dict):
			sim.tickets = {"A": int(t.get("A", 150)), "B": int(t.get("B", 150))}
		if float(self.ficha.get("tiempo_limite", 0) or 0) > 0:
			sim.opciones["tiempo_limite"] = float(self.ficha["tiempo_limite"])
		for clave in ("hora", "clima"):
			if self.ficha.get(clave):
				sim.opciones[clave] = self.ficha[clave]
		if self.ficha.get("guardias"):
			self._poner_guardias(sim)
		self._preparar(sim)

	def _poner_guardias(self, sim) -> None:
		"""Los enemigos vigilan los puntos de los objetivos en lugar de lanzarse a por las banderas."""
		enemigo = "B" if self.equipo == "A" else "A"
		# El punto de encuentro de la infiltración (tipo «sigilo») no se vigila: es el camino; se vigila lo que hay que hacer.
		puntos = [self._punto(sim, o) for o in self.objetivos if o["tipo"] not in SIN_PUNTO + ("sigilo", "llegar")] or 			[self._punto(sim, o) for o in self.objetivos if o["tipo"] not in SIN_PUNTO] or [self._punto(sim, {})]
		guardias = [s for s in sim.soldados.values() if s.equipo == enemigo and s.es_bot]
		salidas = [pt["pos"] for pt in sim.puntos_aparicion(self.equipo)]
		for i, g in enumerate(guardias):
			p = puntos[i % len(puntos)]
			for _ in range(12):
				ang = sim.rng.uniform(0, math.tau)
				r = sim.rng.uniform(8, 45)
				pos = [p[0] + math.cos(ang) * r, p[1] + math.sin(ang) * r, p[2]]
				if all(math.hypot(pos[0] - q[0], pos[1] - q[1]) > LEJOS_DE_LA_SALIDA for q in salidas):
					break                            # ningún puesto de guardia encima de donde empieza el jugador
			g.papel = g.papel or "guardia"
			g.orden = {"tipo": "defender", "dato": "", "de": g.id, "pos": pos, "t": 0, "permanente": True}


	def jefe_sigue(self) -> bool:
		"""En una misión de soldado raso, ¿el objetivo actual es seguir al jefe? Lo dice el objetivo con «seguir_jefe»; si
		no lo dice, se le sigue en los de llegar (ir a un sitio) y en los de sigilo."""
		o = self.objetivo_actual()
		if self.raso is None or o is None or self.jefe_id is None:
			return False
		return bool(o.get("seguir_jefe", o["tipo"] in ("llegar", "sigilo")))

	def _soldado_raso(self, sim) -> None:
		"""El jefe bot: se elige (o se releva si cae), va hacia el objetivo actual y espera a quien juega si se queda atrás;
		los demás de la escuadra le siguen a él. Al empezar cada objetivo dice su orden. La misión no depende del jefe:
		los objetivos se cumplen igual aunque caiga o se atasque, y siempre hay otro que toma el mando."""
		if sim.t < self._t_raso:
			return
		self._t_raso = sim.t + 1.0
		j = sim.soldados.get(self.jugador_id) if self.jugador_id is not None else None
		if j is None:
			return
		jefe = sim.soldados.get(self.jefe_id) if self.jefe_id is not None else None
		if jefe is None or not jefe.vivo or getattr(jefe, "incapacitado", False):
			cand = [b for b in sim.soldados.values() if b.equipo == self.equipo and b.es_bot and b.vivo and not getattr(b, "incapacitado", False)
					and b.papel not in ("prisionero",)]
			if not cand:
				return
			cand.sort(key=lambda b: (b.escuadra != j.escuadra, math.hypot(b.pos[0] - j.pos[0], b.pos[1] - j.pos[1])))
			nuevo = cand[0]
			caido = jefe.nombre if jefe is not None else ""
			if self.jefe_id is None and self.raso.get("jefe"):
				nuevo.nombre = str(self.raso["jefe"])
			self.jefe_id = nuevo.id
			nuevo.papel = nuevo.papel or "jefe"
			sim.evento("jefe", para=j.id, quien=nuevo.id, nombre=nuevo.nombre, caido=caido, pos=list(nuevo.pos))
			jefe = nuevo
			self._obj_jefe = -1                          # el nuevo jefe repite la orden del objetivo actual
		o = self.objetivo_actual()
		if o is None:
			return
		if self._obj_jefe != self.actual:
			self._obj_jefe = self.actual
			if o.get("orden_jefe"):
				sim.evento("orden_jefe", para=j.id, quien=jefe.id, nombre=jefe.nombre, texto=o["orden_jefe"], pos=list(jefe.pos))
		# Adónde va el jefe: al punto del objetivo (los de sin punto, donde está); si quien juega se ha quedado atrás, le espera.
		destino = list(jefe.pos) if o["tipo"] in SIN_PUNTO else self._punto(sim, o)
		lejos = j.vivo and math.hypot(j.pos[0] - jefe.pos[0], j.pos[1] - jefe.pos[1]) > float(self.raso.get("espera_m", 35))
		if lejos and self.jefe_sigue():
			destino = list(jefe.pos)
		jefe.orden = {"tipo": "defender", "dato": "", "de": jefe.id, "pos": destino, "t": sim.t, "permanente": True,
					  **({"sigilo": True} if o["tipo"] == "sigilo" or self.sigilo else {})}
		for b in sim.soldados.values():
			if b.equipo == self.equipo and b.es_bot and b.escuadra == j.escuadra and b.id != jefe.id and b.vivo:
				b.orden = {"tipo": "seguidme", "dato": "", "de": jefe.id, "pos": list(jefe.pos), "t": sim.t, "permanente": True}

	def _pilotos(self, sim) -> None:
		"""1.4.11 (foro, Def-Leppard: «no encuentro enemigos ni a tiros» en «Los del 303»): en una intercepción, los bots de
		cada bando van a los cazas y bombarderos que su bando tiene libres en la pista y despegan. Antes los bots solo cogían
		un avión por casualidad (uno de cada tres, si al salir le quedaba cerca) y en la batalla de Inglaterra se iban todos
		a pie hacia las banderas: no despegaba ni un avión, de ningún bando. Los soldados de la escuadra de quien juega no
		se tocan: siguen sus órdenes."""
		if sim.t < getattr(self, "_t_pilotos", 0.0):
			return
		self._t_pilotos = sim.t + 4.0
		ia = getattr(sim, "ia", None)
		if ia is None or not hasattr(ia, "cerebros") or not hasattr(ia, "_fijar"):
			return
		from . import pistas
		yendo = {c.tarea[1] for c in ia.cerebros.values() if c.tarea and c.tarea[0] == "vehiculo"}
		for eq in ("A", "B"):
			aviones = [v for v in sim.vehiculos.values() if v.equipo == eq and not v.destruido and v.categoria == "aire" and v.en_suelo
					   and datos.tipo_base(v.tipo) in ("caza", "bombardero") and v.asientos and v.asientos[0].ocupante is None
					   and v.id not in yendo and not pistas.cerrada_en(sim, v.pos)]
			if not aviones:
				continue
			libres = [b for b in sim.soldados.values() if b.equipo == eq and b.es_bot and b.vivo and b.vehiculo is None
					  and not getattr(b, "incapacitado", False) and not (eq == self.equipo and b.escuadra == 1)
					  and (c := ia.cerebros.get(b.id)) is not None and not (c.tarea and c.tarea[0] in ("vehiculo", "curar", "reparar"))]
			for v in aviones:
				cerca = [b for b in libres if math.hypot(b.pos[0] - v.pos[0], b.pos[1] - v.pos[1]) < 1200]
				if not cerca:
					continue
				b = min(cerca, key=lambda o: math.hypot(o.pos[0] - v.pos[0], o.pos[1] - v.pos[1]))
				libres.remove(b)
				if sim.t < 20 and hasattr(sim, "_subir"):
					# Al empezar, los pilotos ya están en la cabina (los mecánicos tenían los aviones calientes): despegan sin
					# tener que cruzar el aeródromo a pie.
					b.pos = list(v.pos)
					sim._subir(b, v, 0)
				else:
					ia._fijar(ia.cerebros[b.id], ("vehiculo", v.id), (v.pos[0], v.pos[1]))

	def objetivo_actual(self) -> dict | None:
		return self.objetivos[self.actual] if self.actual < len(self.objetivos) else None

	def _preparar(self, sim) -> None:
		o = self.objetivo_actual()
		if o is None:
			return
		self._t_obj = sim.t
		self._bajas = 0
		self._bajas_jugador = 0
		self._vehiculos = 0
		enemigo = "B" if self.equipo == "A" else "A"
		if o["tipo"] == "puesto_tirador" or (o["tipo"] == "contener" and self._edificio is None):
			self._edificio = self._buscar_puesto(sim, self._punto(sim, o))
			if self._edificio is not None:
				e = self._edificio
				o["_pos_puesto"] = list(puerta_fuera(e)) + [e.z]            # la baliza lleva a la puerta; dentro, a la escalera
				if not o.get("nombre_objetivo"):
					o["nombre_objetivo"] = (tr("el campanario de {n}") if e.tipo == "iglesia" else "{n}").format(n=e.nombre)
		if o["tipo"] == "contener":
			self._t_oleada = sim.t + 8
		if o["tipo"] == "contrafrancotirador":
			self._tiradores = self._poner_tiradores(sim, enemigo, int(o.get("cantidad", 3)), self._punto(sim, o))
		if o["tipo"] in ("destruir", "proteger"):
			pos = self._punto(sim, o)
			dueño = enemigo if o["tipo"] == "destruir" else self.equipo
			vida = float(o.get("vida", 600))
			ob = Objetivo(sim.nuevo_id(), _nombre_objetivo(o) or tr("Depósito de munición"), o.get("clase_objetivo", "deposito"), pos, vida, vida, dueño, 5.0)
			sim.objetivos[ob.id] = ob
			o["_objetivo"] = ob.id
		if o["tipo"] == "eliminar_oficial":
			self._personaje = self._crear_personaje(sim, enemigo, "oficial", _nombre_objetivo(o) or tr("Oficial enemigo"), self._punto(sim, o), "reconocimiento")
		elif o["tipo"] == "rescatar":
			self._personaje = self._crear_personaje(sim, self.equipo, "prisionero", _nombre_objetivo(o) or tr("Prisionero"), self._punto(sim, o), "")
		elif o["tipo"] == "recoger":
			pos = self._punto(sim, o)
			ob = Objetivo(sim.nuevo_id(), _nombre_objetivo(o) or tr("Documentos secretos"), "documentos", pos, 1.0, 1.0, enemigo, 1.0)
			sim.objetivos[ob.id] = ob
			o["_objetivo"] = ob.id
		sim.evento("mision_objetivo", indice=self.actual, total=len(self.objetivos), descripcion=describir_objetivo(sim, o),
				   pos=self._punto(sim, o) if o["tipo"] not in SIN_PUNTO else None)

	def _crear_personaje(self, sim, equipo: str, papel: str, nombre: str, pos, clase: str):
		"""Un personaje de la misión: no reaparece. El oficial vigila su puesto; el prisionero espera desarmado."""
		s = sim.añadir_soldado(nombre, equipo, True, clase or "asalto")
		s.papel = papel
		s.no_reaparece = True
		s.vivo = True
		s.vida = 100.0
		s.ranuras = [] if papel == "prisionero" else s.ranuras
		x, y = pos[0], pos[1]
		s.pos = [x, y, sim.mapa.suelo(x, y)[0]]
		if papel == "oficial":
			s.orden = {"tipo": "defender", "dato": "", "de": s.id, "pos": list(s.pos), "t": 0, "permanente": True}
		if sim.ia is not None:
			from ..ia.bots import Cerebro
			sim.ia.cerebros[s.id] = Cerebro(s, sim.ia.rng)
		sim.evento("personaje", quien=s.id, papel=papel, nombre=nombre, pos=list(s.pos), equipo=equipo)
		return s.id

	def _buscar_puesto(self, sim, cerca):
		"""El edificio más alto cerca del punto (un campanario, un faro, una torre): el puesto del tirador."""
		cands = [e for e in sim.mapa.edificios if e.plantas >= 2]
		if not cands:
			cands = list(sim.mapa.edificios)
		if not cands:
			return None
		return max(cands, key=lambda e: e.plantas * 120 - math.dist(e.centro(), cerca[:2]))

	def _poner_tiradores(self, sim, equipo: str, n: int, cerca) -> list[int]:
		"""Francotiradores enemigos en lo alto de los edificios más altos (o en lomas), quietos y vigilando."""
		jug = sim.soldados.get(self.jugador_id) if self.jugador_id else None
		base = sim.mapa.bases.get(self.equipo, {"pos": cerca[:2]})["pos"]
		altos = sorted((e for e in sim.mapa.edificios if e.plantas >= 2 and math.dist(e.centro(), base) > 200),
					   key=lambda e: (-e.plantas, math.dist(e.centro(), cerca[:2])))
		ids = []
		for i in range(n):
			if i < len(altos):
				e = altos[i]
				x, y = e.escalera if e.escalera != (0.0, 0.0) else e.centro()
				z = e.suelo_planta(e.plantas - 1)
			else:
				ang = sim.rng.uniform(0, math.tau)
				x = max(30, min(sim.mapa.tamano - 30, cerca[0] + math.cos(ang) * sim.rng.uniform(150, 300)))
				y = max(30, min(sim.mapa.tamano - 30, cerca[1] + math.sin(ang) * sim.rng.uniform(150, 300)))
				z = sim.mapa.suelo(x, y)[0]
			sid = self._crear_personaje(sim, equipo, "francotirador", tr("Francotirador enemigo"), [x, y, z], "reconocimiento")
			s = sim.soldados[sid]
			s.pos = [x, y, z]
			s.postura = "agachado"
			s.orden = {"tipo": "defender", "dato": "", "de": s.id, "pos": list(s.pos), "t": 0, "permanente": True}
			ids.append(sid)
		del jug
		return ids

	def _en_puesto(self, jugador) -> bool:
		e = self._edificio
		if e is None or jugador is None or not jugador.vivo:
			return False
		return e.dentro(jugador.pos[0], jugador.pos[1], -1.5) and e.planta_de(jugador.pos[2]) >= max(1, e.plantas - 1)

	def _punto(self, sim, o) -> list:
		if "_pos_puesto" in o:
			return list(o["_pos_puesto"])
		if "pos" in o:
			x, y = o["pos"][:2]
			return [x, y, sim.mapa.altura(x, y) + 1]
		if "bandera" in o and sim.banderas:
			b = sim.banderas[int(o["bandera"]) % len(sim.banderas)]
			x, y = b["pos"][0] + 15, b["pos"][1] + 10
			return [x, y, sim.mapa.altura(x, y) + 1]
		if "zona" in o:
			for z in sim.mapa.zonas:
				if z.nombre == o["zona"]:
					return [z.x, z.y, sim.mapa.altura(z.x, z.y) + 1]
		base = sim.mapa.bases.get("B" if self.equipo == "A" else "A", {"pos": [sim.mapa.tamano / 2, sim.mapa.tamano / 2]})
		return [base["pos"][0], base["pos"][1], sim.mapa.altura(*base["pos"]) + 1]

	def al_morir(self, sim, s, atacante) -> None:
		super().al_morir(sim, s, atacante)
		if atacante is not None and atacante.equipo == self.equipo and s.equipo != self.equipo:
			self._bajas += 1
			if atacante.id == self.jugador_id:
				self._bajas_jugador += 1

	def paso(self, sim, dt: float) -> None:
		if self.usa_banderas:
			paso_banderas(sim, dt)
		limite = float(sim.opciones.get("tiempo_limite", 0) or 0)
		if limite and sim.t >= limite and not sim.terminada:
			self._fallar(sim, tr("Se ha acabado el tiempo de la misión."))
			return
		self._vigilar_alarma(sim, dt)
		if sim.terminada:
			return
		if self.ficha.get("plantilla") == "intercepcion" or self.ficha.get("pilotos"):
			self._pilotos(sim)
		if self.raso is not None:
			self._soldado_raso(sim)
		o = self.objetivo_actual()
		if o is None:
			return
		hecho = False
		tipo = o["tipo"]
		jugador = sim.soldados.get(self.jugador_id) if self.jugador_id else None
		if tipo == "capturar":
			b = sim.banderas[int(o.get("bandera", 0)) % len(sim.banderas)] if sim.banderas else None
			hecho = b is not None and b["dueño"] == self.equipo
		elif tipo == "defender":
			b = sim.banderas[int(o.get("bandera", 0)) % len(sim.banderas)] if sim.banderas else None
			if b is None or b["dueño"] != self.equipo:
				self._t_obj = sim.t
			hecho = sim.t - self._t_obj >= float(o.get("segundos", 120))
		elif tipo == "destruir":
			ob = sim.objetivos.get(o.get("_objetivo"))
			hecho = ob is None or ob.destruido
		elif tipo == "proteger":
			ob = sim.objetivos.get(o.get("_objetivo"))
			if ob is not None and ob.destruido:
				self._fallar(sim, tr("Han destruido {n}.").format(n=ob.nombre))
				return
			hecho = sim.t - self._t_obj >= float(o.get("segundos", 120))
		elif tipo == "eliminar":
			hecho = self._bajas >= int(o.get("cantidad", 10))
		elif tipo == "llegar":
			p = self._punto(sim, o)
			hecho = jugador is not None and jugador.vivo and math.hypot(jugador.pos[0] - p[0], jugador.pos[1] - p[1]) < float(o.get("radio", 15))
		elif tipo == "sobrevivir":
			hecho = sim.t - self._t_obj >= float(o.get("segundos", 180))
		elif tipo == "destruir_vehiculos":
			hecho = self._vehiculos >= int(o.get("cantidad", 2))
		elif tipo == "sigilo":
			p = self._punto(sim, o)
			hecho = jugador is not None and jugador.vivo and math.hypot(jugador.pos[0] - p[0], jugador.pos[1] - p[1]) < float(o.get("radio", 20))
			if self.alarma:
				self._fallar(sim, tr("Te han descubierto antes de llegar."))
				return
		elif tipo == "eliminar_oficial":
			of = sim.soldados.get(self._personaje)
			hecho = of is None or not of.vivo
		elif tipo == "rescatar":
			pr = sim.soldados.get(self._personaje)
			if pr is None or not pr.vivo:
				self._fallar(sim, tr("El prisionero ha muerto."))
				return
			if jugador is not None and jugador.vivo and pr.orden is None and math.dist(jugador.pos[:2], pr.pos[:2]) < 4:
				pr.orden = {"tipo": "seguidme", "dato": "", "de": jugador.id, "pos": list(jugador.pos), "t": sim.t, "permanente": True}
				sim.evento("prisionero", quien=pr.id, estado="liberado", pos=list(pr.pos))
			if pr.orden is not None and jugador is not None:
				pr.orden["de"] = jugador.id
			destino = o.get("extraccion")
			ext = self._extraccion(sim, destino)
			hecho = pr.orden is not None and math.dist(pr.pos[:2], ext[:2]) < float(o.get("radio", 30))
		elif tipo == "recoger":
			ob = sim.objetivos.get(o.get("_objetivo"))
			hecho = ob is None or ob.destruido
		elif tipo == "puesto_tirador":
			hecho = self._en_puesto(jugador) if self._edificio is not None else jugador is not None and jugador.vivo and \
				math.dist(jugador.pos[:2], self._punto(sim, o)[:2]) < 15
		elif tipo == "contener":
			# Desde lo alto: abatir a los que vienen en oleadas hacia el puesto. Si lo abandonas mucho rato, fracasa.
			enemigo = "B" if self.equipo == "A" else "A"
			if sim.t >= self._t_oleada:
				self._t_oleada = sim.t + float(o.get("cada", 30))
				p = self._punto(sim, o)
				atacantes = [g for g in sim.soldados.values() if g.equipo == enemigo and g.es_bot and g.vivo and g.papel == ""]
				for g in atacantes[: int(o.get("oleada", 5))]:
					g.orden = {"tipo": "atacar_pos", "dato": "", "de": g.id, "pos": list(p), "t": sim.t}
				sim.evento("oleada", equipo=enemigo, pos=list(p))
			if self._edificio is not None and jugador is not None and not jugador.vivo:
				self._fuera_puesto = -90.0                # si caes, tienes tiempo de volver a subir
			elif self._edificio is not None and jugador is not None:
				self._fuera_puesto = min(0.0, self._fuera_puesto) if self._en_puesto(jugador) else self._fuera_puesto + dt
				if self._en_puesto(jugador):
					self._fuera_puesto = 0.0
				if self._fuera_puesto > float(o.get("abandono", 45)):
					self._fallar(sim, tr("Has abandonado el puesto de tirador."))
					return
			hecho = self._bajas_jugador >= int(o.get("cantidad", 8)) or (o.get("segundos") and sim.t - self._t_obj >= float(o["segundos"])
																		 and self._bajas_jugador >= int(o.get("cantidad", 8)) // 2)
		elif tipo == "contrafrancotirador":
			hecho = all(not (sim.soldados.get(i) and sim.soldados[i].vivo) for i in self._tiradores)
		limite = float(o.get("limite", 0) or 0)
		if not hecho and limite and sim.t - self._t_obj > limite:
			self._fallar(sim, tr("Se ha acabado el tiempo del objetivo."))
			return
		if hecho:
			sim.evento("mision_hecho", indice=self.actual, descripcion=describir_objetivo(sim, o))
			self.actual += 1
			if self.actual >= len(self.objetivos):
				self.terminar(sim, self.equipo, "mision")
			else:
				self._preparar(sim)

	def _extraccion(self, sim, zona) -> list:
		if zona:
			for z in sim.mapa.zonas:
				if z.nombre == zona:
					return [z.x, z.y, 0.0]
		base = sim.mapa.bases.get(self.equipo)
		return [base["pos"][0], base["pos"][1], 0.0] if base else [0.0, 0.0, 0.0]

	def _vigilar_alarma(self, sim, dt: float = 1 / 30) -> None:
		"""Sigilo: si el enemigo ve u oye al jugador, la sospecha sube (más deprisa cuanto más cerca está el guardia);
		si llega al máximo salta la alarma (una vez). Al perderle de vista, baja poco a poco."""
		if self.alarma or not self.sigilo or self.jugador_id is None:
			return
		j = sim.soldados.get(self.jugador_id)
		enemigo = "B" if self.equipo == "A" else "A"
		if j is None or not j.vivo:
			return
		if sim.detectado(enemigo, j.id) or j.revelado_hasta > sim.t:
			cerca = min((math.dist(g.pos[:2], j.pos[:2]) for g in sim.soldados.values() if g.equipo == enemigo and g.vivo), default=999.0)
			ritmo = 1.2 if cerca < 12 else 0.4 if cerca < 35 else 0.15
			if j.revelado_hasta > sim.t:
				ritmo *= 2.5                         # ha disparado sin silenciador o ha explotado algo: mucho más rápido
			self.sospecha = min(1.0, self.sospecha + ritmo * dt)
			if self.sospecha > 0.3 and not self._aviso_sospecha:
				self._aviso_sospecha = True
				g = min((g for g in sim.soldados.values() if g.equipo == enemigo and g.vivo), key=lambda g: math.dist(g.pos[:2], j.pos[:2]), default=None)
				sim.evento("sospecha", equipo=enemigo, quien=g.id if g else None, pos=list(g.pos) if g else list(j.pos), para=j.id)
		else:
			self.sospecha = max(0.0, self.sospecha - 0.12 * dt)
			if self.sospecha < 0.1:
				self._aviso_sospecha = False
		if self.sospecha >= 1.0:
			self.alarma = True
			sim.evento("alarma", equipo=enemigo, pos=list(j.pos))
			modo = self.ficha.get("alarma", "refuerzos")
			if modo == "falla" and self.objetivo_actual() and self.objetivo_actual()["tipo"] != "sigilo":
				self._fallar(sim, tr("Te han descubierto: la misión de infiltración ha fracasado."))
				return
			# Los guardias dejan sus puestos y van a por el intruso; si hay refuerzos, llegan más.
			for g in sim.soldados.values():
				if g.equipo == enemigo and g.es_bot and g.papel != "oficial":
					g.orden = {"tipo": "atacar_pos", "dato": "", "de": g.id, "pos": list(j.pos), "t": sim.t}
			if modo == "refuerzos" and sim.ia is not None:
				sim.ia.crear_bots(enemigo, int(self.ficha.get("refuerzos", 4)))

	def contar_vehiculo_destruido(self, v, atacante) -> None:
		if atacante is not None and atacante.equipo == self.equipo and v.equipo and v.equipo != self.equipo:
			self._vehiculos += 1

	def _fallar(self, sim, motivo: str) -> None:
		self._fallo = motivo
		sim.evento("mision_fallida", motivo=motivo)
		self.terminar(sim, "B" if self.equipo == "A" else "A", "mision_fallida")

	def describir(self, sim) -> str:
		return self.ficha.get("briefing", "")


def puerta_fuera(e, metros: float = 2.5) -> tuple[float, float]:
	"""Un punto en la calle, justo delante de la puerta del edificio (adonde puede llevar la ruta)."""
	if not e.puertas:
		cx, cy = e.centro()
		return (cx, e.y0 - metros)
	px, py = e.puertas[0]
	if abs(px - e.x0) < 0.3:
		return (px - metros, py)
	if abs(px - e.x1) < 0.3:
		return (px + metros, py)
	if abs(py - e.y0) < 0.3:
		return (px, py - metros)
	return (px, py + metros)


def describir_objetivo(sim, o: dict) -> str:
	"""El texto hablado de un objetivo de misión, en el idioma del juego."""
	if isinstance(o.get("nombre_objetivo"), str) and o["nombre_objetivo"]:
		o = dict(o, nombre_objetivo=tr(o["nombre_objetivo"]))     # 1.4.7: las misiones sueltas también se traducen
	if isinstance(o.get("nombre_objetivo"), dict):
		from ..nucleo import i18n
		o = dict(o, nombre_objetivo=i18n.de_dict(o["nombre_objetivo"]))
	tipo = o.get("tipo")
	nb = ""
	if "bandera" in o and sim.banderas:
		nb = sim.banderas[int(o["bandera"]) % len(sim.banderas)]["nombre"]
	if tipo == "capturar":
		return tr("Captura la bandera de {b}.").format(b=nb)
	if tipo == "defender":
		return tr("Defiende {b} durante {s} segundos.").format(b=nb, s=int(o.get("segundos", 120)))
	if tipo == "destruir":
		return tr("Destruye {n}.").format(n=o.get("nombre_objetivo") or tr("el depósito de munición enemigo"))
	if tipo == "proteger":
		return tr("Protege {n} durante {s} segundos.").format(n=o.get("nombre_objetivo") or tr("el depósito de munición"), s=int(o.get("segundos", 120)))
	if tipo == "eliminar":
		return tr("Tu equipo debe abatir a {n} enemigos.").format(n=int(o.get("cantidad", 10)))
	if tipo == "llegar":
		return tr("Llega a {z}.").format(z=tr(o["zona"]) if o.get("zona") else (nb or tr("el punto marcado")))
	if tipo == "sobrevivir":
		return tr("Aguanta {s} segundos.").format(s=int(o.get("segundos", 180)))
	if tipo == "destruir_vehiculos":
		return tr("Destruye {n} vehículos enemigos.").format(n=int(o.get("cantidad", 2)))
	if tipo == "sigilo":
		return tr("Llega a {z} sin que te descubran.").format(z=tr(o["zona"]) if o.get("zona") else (nb or tr("el punto marcado")))
	if tipo == "eliminar_oficial":
		return tr("Elimina a {n}. Mejor en silencio, con el cuchillo por la espalda.").format(n=o.get("nombre_objetivo") or tr("el oficial enemigo"))
	if tipo == "rescatar":
		return tr("Rescata a {n}: acércate para liberarlo y llévalo a {z}.").format(n=o.get("nombre_objetivo") or tr("el prisionero"),
																						 z=tr(o["extraccion"]) if o.get("extraccion") else tr("tu base"))
	if tipo == "recoger":
		return tr("Recoge {n} con la tecla E.").format(n=o.get("nombre_objetivo") or tr("los documentos secretos"))
	if tipo == "puesto_tirador":
		return tr("Sube a lo más alto de {n}: por la escalera, con Inicio. Desde allí verás todo el valle.").format(
			n=o.get("nombre_objetivo") or tr("el campanario"))
	if tipo == "contener":
		return tr("Desde tu puesto, abate a {n} enemigos que vienen hacia ti. No bajes de ahí.").format(n=int(o.get("cantidad", 8)))
	if tipo == "contrafrancotirador":
		return tr("Hay {n} francotiradores enemigos escondidos en lo alto. Escucha de dónde vienen sus disparos, encuéntralos y neutralízalos. "
				  "Mayúsculas+T te gira hacia el último que te disparó.").format(n=int(o.get("cantidad", 3)))
	return tr("Objetivo desconocido.")


def crear(id_modo: str, ficha_mision: dict | None = None) -> Modo:
	if id_modo == "mision" and ficha_mision is not None:
		return Mision(ficha_mision)
	return {"conquista": Conquista, "equipos": CombateEquipos, "entrenamiento": Entrenamiento}.get(id_modo, Conquista)()


MODOS = ("conquista", "equipos", "entrenamiento")


def _nombre_objetivo(o: dict) -> str:
	"""El nombre de un objetivo de misión en el idioma del juego: texto (se traduce) o {es, en} (las campañas)."""
	n = o.get("nombre_objetivo")
	if isinstance(n, dict):
		from ..nucleo import i18n
		return n.get(i18n.actual()) or n.get("es", "")
	return tr(n) if isinstance(n, str) and n else ""
