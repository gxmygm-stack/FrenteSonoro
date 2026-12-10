"""El mapa 3D: relieve, agua, superficies, edificios con plantas e interiores, obstáculos, plataformas y zonas.

Todo es geometría real en metros (ver geometria.py). Lo construye generador.py a partir de una ficha JSON; las
consultas de este módulo (altura, suelo, choque, línea de visión) las usan la simulación, los bots y las ayudas de
orientación por igual, de modo que lo que se oye y lo que pasa coinciden.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..nucleo.i18n import tr

ALTURA_PLANTA = 3.2
ANCHO_PUERTA = 1.0          # medio ancho: se cruza a menos de 1 m del centro de la puerta
NIVEL_MAR = 0.0

# Superficies del suelo: código -> (clave de sonido de pasos, nombre)
SUPERFICIES = {
	0: ("hierba", "hierba"),
	1: ("tierra", "tierra"),
	2: ("arena", "arena"),
	3: ("roca", "roca"),
	4: ("tierra", "camino"),
	5: ("piedra", "calle empedrada"),
	6: ("agua", "agua"),
	7: ("madera", "madera"),
	8: ("metal", "cubierta metálica"),
	9: ("hormigon", "hormigón"),
	10: ("nieve", "nieve"),
	11: ("barro", "barro"),
	12: ("escombros", "escombros"),
	13: ("arena", "arena volcánica"),
}


@dataclass
class Edificio:
	id: int
	nombre: str
	x0: float
	y0: float
	x1: float
	y1: float
	z: float
	plantas: int = 1
	material: str = "piedra"
	puertas: list = field(default_factory=list)       # [(x, y)] en las paredes, planta baja
	escalera: tuple = (0.0, 0.0)                      # dónde se sube y se baja dentro
	tipo: str = "casa"
	brechas: list = field(default_factory=list)      # [(x, y)] paredes abiertas por explosivos (1.4.0): se pasa y se ve por ellas

	def dentro(self, x: float, y: float, margen: float = 0.0) -> bool:
		return self.x0 + margen <= x <= self.x1 - margen and self.y0 + margen <= y <= self.y1 - margen

	@property
	def techo(self) -> float:
		return self.z + self.plantas * ALTURA_PLANTA

	def suelo_planta(self, planta: int) -> float:
		return self.z + max(0, min(planta, self.plantas)) * ALTURA_PLANTA

	def planta_de(self, z: float) -> int:
		return max(0, min(self.plantas, int(round((z - self.z) / ALTURA_PLANTA))))

	def centro(self) -> tuple[float, float]:
		return ((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2)

	def a_dict(self) -> dict:
		return {"id": self.id, "nombre": self.nombre, "caja": [self.x0, self.y0, self.x1, self.y1], "z": self.z, "plantas": self.plantas,
				"material": self.material, "puertas": self.puertas, "escalera": list(self.escalera), "tipo": self.tipo}


@dataclass
class Obstaculo:
	x: float
	y: float
	radio: float
	alto: float
	tipo: str            # arbol, palmera, abeto, roca, sacos, muro, ruina, escombros, seto, alambrada, erizo, bunker

	z: float = 0.0
	material: str = "madera"
	ident: str = ""      # 1.4.0: las estructuras destructibles y las obras construidas tienen identificador


@dataclass
class Plataforma:
	"""Superficie elevada transitable: muelles, pasarelas, la cubierta del portaaviones."""
	nombre: str
	x0: float
	y0: float
	x1: float
	y1: float
	alto: float           # z de la superficie
	superficie: int = 7
	grosor: float = 2.0

	def dentro(self, x: float, y: float) -> bool:
		return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1


@dataclass
class Zona:
	nombre: str
	x: float
	y: float
	radio: float
	ambiente: str = "campo"   # para el eco y los sonidos de ambiente
	descripcion: str = ""     # 1.4.0: lo que se dice con Mayúsculas+L (si está vacía, se describe sola)



class Mapa:
	def __init__(self, ficha: dict, tamano: float, celda: float, alturas: list, superficies: list):
		self.ficha = ficha
		self.id = ficha.get("id", "mapa")
		self.nombre = ficha.get("nombre", self.id)
		self.descripcion = ficha.get("descripcion", "")
		self.bioma = ficha.get("bioma", "campo")
		self.tamano = float(tamano)
		self.celda = float(celda)
		self.n = int(round(tamano / celda)) + 1
		self.alturas = alturas          # lista plana n*n, fila = y
		self.superficies = superficies  # lista plana n*n
		self.edificios: list[Edificio] = []
		self.obstaculos: list[Obstaculo] = []
		self.plataformas: list[Plataforma] = []
		self.zonas: list[Zona] = []
		self.banderas: list[dict] = []          # {"nombre", "pos": [x, y], "dueño", "radio"}
		self.bases: dict = {}                   # equipo -> {"nombre", "pos", "radio", "apariciones": [[x, y, z]]}
		self.vehiculos: list[dict] = []         # {"tipo", "equipo", "pos": [x, y, z], "rumbo"}
		self.pistas: list[dict] = []            # {"nombre", "equipo", "inicio": [x, y, z], "rumbo", "largo"}
		self.equipos: dict = {}                 # "A"/"B" -> {"nombre", ...}
		self._rejilla_ed: dict = {}
		self._rejilla_ob: dict = {}
		# 1.4.0: mando, logística y destrucción. Los pone el generador (o la ficha) y los cambia la partida.
		self.obras: list[dict] = []             # puntos fijos de construcción: {"id", "tipo", "nombre", "pos"}
		self.puestos: list[dict] = []           # puestos avanzados donde se descargan los camiones: {"id", "nombre", "pos"}
		self.destructibles: list[dict] = []     # paredes y muros que se rompen: {"id", "tipo", "nombre", "pos", "vida", ...}
		self.secretos: list[dict] = []          # documentos de inteligencia y lugares históricos: {"id", "tipo", "nombre", "texto", "pos"}
		self.humos: list[tuple] = []            # cortinas de humo: (x, y, radio, hasta) en segundos de la partida
		self.t_humo = 0.0                       # la hora de la partida para saber qué humo sigue en pie
		self._original = None                   # copia de lo que cambia la partida, para dejar el mapa como estaba
		self.ambiente_general = {"campo": "campo", "desierto": "desierto", "costa": "costa", "puerto": "puerto", "islas": "costa"}.get(self.bioma, "campo")
		self.paisaje = str(ficha.get("paisaje", "") or "")
		if self.paisaje in ("nieve", "selva", "ruinas", "montana", "volcan"):
			self.ambiente_general = self.paisaje
		if ficha.get("ambiente"):
			self.ambiente_general = str(ficha["ambiente"])   # un mapa (o un mod) puede elegir su ambiente: suena amb_<ambiente>


	# ------------------------------------------------------------------ índices
	def indexar(self) -> None:
		self._rejilla_ed.clear()
		self._rejilla_ob.clear()
		for e in self.edificios:
			for cx in range(int(e.x0 // 32), int(e.x1 // 32) + 1):
				for cy in range(int(e.y0 // 32), int(e.y1 // 32) + 1):
					self._rejilla_ed.setdefault((cx, cy), []).append(e)
		for o in self.obstaculos:
			for cx in range(int((o.x - o.radio) // 16), int((o.x + o.radio) // 16) + 1):
				for cy in range(int((o.y - o.radio) // 16), int((o.y + o.radio) // 16) + 1):
					self._rejilla_ob.setdefault((cx, cy), []).append(o)

	def edificios_cerca(self, x: float, y: float) -> list[Edificio]:
		return self._rejilla_ed.get((int(x // 32), int(y // 32)), [])

	def obstaculos_cerca(self, x: float, y: float) -> list[Obstaculo]:
		return self._rejilla_ob.get((int(x // 16), int(y // 16)), [])

	# ------------------------------------------------------------------ terreno
	def dentro_mapa(self, x: float, y: float, margen: float = 0.0) -> bool:
		return margen <= x <= self.tamano - margen and margen <= y <= self.tamano - margen

	def altura(self, x: float, y: float) -> float:
		"""Altura del terreno (interpolada). Fuera del mapa, la del borde."""
		n = self.n
		fx = min(max(x / self.celda, 0.0), n - 1.001)
		fy = min(max(y / self.celda, 0.0), n - 1.001)
		ix, iy = int(fx), int(fy)
		tx, ty = fx - ix, fy - iy
		a = self.alturas
		i = iy * n + ix
		h00, h10, h01, h11 = a[i], a[i + 1], a[i + n], a[i + n + 1]
		return (h00 * (1 - tx) + h10 * tx) * (1 - ty) + (h01 * (1 - tx) + h11 * tx) * ty

	def superficie_terreno(self, x: float, y: float) -> int:
		n = self.n
		ix = min(max(int(round(x / self.celda)), 0), n - 1)
		iy = min(max(int(round(y / self.celda)), 0), n - 1)
		return self.superficies[iy * n + ix]

	def profundidad(self, x: float, y: float) -> float:
		"""Metros de agua sobre el fondo (0 si es tierra)."""
		return max(0.0, NIVEL_MAR - self.altura(x, y))

	def es_agua(self, x: float, y: float) -> bool:
		return self.altura(x, y) < NIVEL_MAR - 0.3 and self.plataforma_en(x, y) is None

	def pendiente(self, x: float, y: float) -> float:
		"""Pendiente en grados en ese punto."""
		d = 2.0
		gx = (self.altura(x + d, y) - self.altura(x - d, y)) / (2 * d)
		gy = (self.altura(x, y + d) - self.altura(x, y - d)) / (2 * d)
		return math.degrees(math.atan(math.hypot(gx, gy)))

	def edificio_en(self, x: float, y: float) -> Edificio | None:
		for e in self.edificios_cerca(x, y):
			if e.dentro(x, y):
				return e
		return None

	def plataforma_en(self, x: float, y: float, z: float | None = None) -> Plataforma | None:
		mejor = None
		for p in self.plataformas:
			if p.dentro(x, y) and (z is None or z >= p.alto - p.grosor - 1.5):
				if mejor is None or p.alto > mejor.alto:
					mejor = p
		return mejor

	def suelo(self, x: float, y: float, z: float | None = None) -> tuple[float, int]:
		"""(altura del suelo bajo los pies, superficie). Tiene en cuenta plantas de edificios y plataformas.

		z es la altura actual: dentro de un edificio decide la planta; sobre una plataforma, si estás encima o debajo.
		"""
		h = self.altura(x, y)
		sup = self.superficie_terreno(x, y)
		if h < NIVEL_MAR:
			sup = 6
		p = self.plataforma_en(x, y, z)
		if p is not None and (z is None or z >= p.alto - 1.0):
			if p.alto > h:
				return p.alto, p.superficie
		e = self.edificio_en(x, y)
		if e is not None:
			planta = 0 if z is None else e.planta_de(z)
			planta = min(planta, e.plantas - 1) if z is None or z < e.techo - 0.5 else e.plantas
			return e.suelo_planta(planta), 7 if e.material == "madera" else 9 if planta > 0 else 5
		return max(h, NIVEL_MAR if sup == 6 else h), sup

	# ------------------------------------------------------------------ movimiento y choques
	def puerta_cerca(self, e: Edificio, x: float, y: float) -> tuple | None:
		for p in e.puertas:
			if math.hypot(p[0] - x, p[1] - y) <= ANCHO_PUERTA + 0.3:
				return p
		return None

	def cruza_pared(self, x0: float, y0: float, x1: float, y1: float, z: float) -> Edificio | None:
		"""El edificio cuya pared corta el paso de (x0,y0) a (x1,y1), o None si se puede pasar (o hay puerta)."""
		vistos = set()
		for e in self.edificios_cerca(x0, y0) + self.edificios_cerca(x1, y1):
			if id(e) in vistos:
				continue
			vistos.add(id(e))
			if z > e.techo + 0.3 or z < e.z - 2.0:
				continue
			a, b = e.dentro(x0, y0), e.dentro(x1, y1)
			if a == b:
				if not a and _segmento_corta_caja(x0, y0, x1, y1, e):
					return e
				continue
			if z > e.z + 1.0 and z < e.techo - 0.5:
				return e                      # desde un piso alto no se sale por la pared
			mx, my = (x0 + x1) / 2, (y0 + y1) / 2
			if self.puerta_cerca(e, mx, my) is None:
				return e
		return None

	def choque_obstaculo(self, x: float, y: float, z: float, radio: float = 0.35) -> Obstaculo | None:
		for o in self.obstaculos_cerca(x, y):
			if z < o.z + o.alto - 0.3 and math.hypot(o.x - x, o.y - y) < o.radio + radio:
				return o
		return None

	# ------------------------------------------------------------------ visión y disparos
	def rayo(self, p0, p1, paso: float = 2.0):
		"""Primer choque de un segmento 3D con el terreno, edificios u obstáculos.

		Devuelve (t, tipo, objeto) con t en [0, 1] o None si el segmento está libre. tipo: terreno, edificio, obstaculo, agua.
		"""
		dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
		largo = math.sqrt(dx * dx + dy * dy + dz * dz)
		if largo < 1e-6:
			return None
		mejor = None
		# Edificios: caja sólida hasta el techo, salvo que el rayo empiece dentro (interiores: se ve dentro de la sala).
		vistos = set()
		pasos_e = max(1, int(largo // 24) + 1)
		for i in range(pasos_e + 1):
			t = i / pasos_e
			for e in self.edificios_cerca(p0[0] + dx * t, p0[1] + dy * t):
				if id(e) in vistos:
					continue
				vistos.add(id(e))
				dentro0 = e.dentro(p0[0], p0[1]) and e.z - 0.5 <= p0[2] <= e.techo
				dentro1 = e.dentro(p1[0], p1[1]) and e.z - 0.5 <= p1[2] <= e.techo
				if dentro0 and dentro1:
					continue
				# Ventanas: en las plantas altas (y en lo alto de un campanario) se ve y se dispara hacia fuera, y desde
				# fuera se alcanza a quien está asomado. En la planta baja, las paredes tapan.
				if (dentro0 and p0[2] >= e.z + ALTURA_PLANTA - 0.6 and not dentro1) or (dentro1 and p1[2] >= e.z + ALTURA_PLANTA - 0.6 and not dentro0):
					continue
				th = _rayo_caja(p0, (dx, dy, dz), e.x0, e.y0, e.z - 5, e.x1, e.y1, e.techo, desde_dentro=dentro0)
				if th is not None and e.brechas and (dentro0 or dentro1):
					# Una pared abierta: si el rayo entra o sale por la brecha, no tapa.
					hx, hy, hz = p0[0] + dx * th, p0[1] + dy * th, p0[2] + dz * th
					if hz < e.z + ALTURA_PLANTA and any(math.hypot(hx - b[0], hy - b[1]) < 1.8 for b in e.brechas):
						continue
				if th is not None and (mejor is None or th < mejor[0]):
					mejor = (th, "edificio", e)
		# Obstáculos: cilindros.
		vistos.clear()
		pasos_o = max(1, int(largo // 12) + 1)
		for i in range(pasos_o + 1):
			t = i / pasos_o
			for o in self.obstaculos_cerca(p0[0] + dx * t, p0[1] + dy * t):
				if id(o) in vistos:
					continue
				vistos.add(id(o))
				th = _rayo_cilindro(p0, (dx, dy, dz), o)
				if th is not None and (mejor is None or th < mejor[0]):
					mejor = (th, "obstaculo", o)
		# Terreno y agua: muestreo a lo largo del rayo.
		n = max(2, int(largo / paso) + 1)
		limite = mejor[0] if mejor else 1.0
		for i in range(1, n + 1):
			t = i / n
			if t > limite:
				break
			x, y, z = p0[0] + dx * t, p0[1] + dy * t, p0[2] + dz * t
			h = self.altura(x, y)
			if z < h:
				return (t, "terreno", None)
			if z < NIVEL_MAR and h < NIVEL_MAR and self.plataforma_en(x, y) is None:
				return (t, "agua", None)
		return mejor

	def vision(self, p0, p1, humo: bool = True) -> bool:
		if humo and self.humos and self.cruza_humo(p0, p1):
			return False
		return self.rayo(p0, p1, paso=3.0) is None

	# ------------------------------------------------------------------ 1.4.0: humo, destrucción y obras
	def cruza_humo(self, p0, p1) -> bool:
		"""¿Pasa la línea por una cortina de humo? El humo tapa la vista, no el sonido."""
		dx, dy = p1[0] - p0[0], p1[1] - p0[1]
		l2 = dx * dx + dy * dy
		for (x, y, r, hasta) in self.humos:
			if hasta < self.t_humo:
				continue
			t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((x - p0[0]) * dx + (y - p0[1]) * dy) / l2))
			if math.hypot(p0[0] + dx * t - x, p0[1] + dy * t - y) < r:
				return True
		return False

	def guardar_original(self) -> None:
		"""Antes de una partida: recuerda los obstáculos y las puertas, o deja el mapa como estaba si otra partida lo cambió
		(los mapas se guardan en caché y se usan en varias partidas seguidas)."""
		if self._original is None:
			self._original = {"obstaculos": list(self.obstaculos), "puertas": {id(e): list(e.puertas) for e in self.edificios},
							  "destructibles": [dict(d) for d in self.destructibles]}
			return
		self.obstaculos = list(self._original["obstaculos"])
		for e in self.edificios:
			e.puertas = list(self._original["puertas"].get(id(e), e.puertas))
			e.brechas = []
		self.destructibles = [dict(d) for d in self._original["destructibles"]]
		self.humos = []
		self.indexar()

	def abrir_brecha(self, ident: str) -> dict | None:
		"""Rompe una estructura destructible: una pared se abre (se puede pasar y ver por ella) y un muro desaparece."""
		d = next((x for x in self.destructibles if x.get("id") == ident), None)
		if d is None or d.get("roto"):
			return None
		d["roto"] = True
		if d.get("tipo") == "pared":
			e = next((x for x in self.edificios if x.id == d.get("edificio")), None)
			if e is not None:
				p = (round(d["pos"][0], 2), round(d["pos"][1], 2))
				if p not in e.puertas:
					e.puertas.append(p)
				if p not in e.brechas:
					e.brechas.append(p)
		else:
			self.obstaculos = [o for o in self.obstaculos if o.ident != ident]
			self.indexar()
		return d

	def poner_obstaculo(self, o: Obstaculo) -> None:
		if o.ident and any(x.ident == o.ident for x in self.obstaculos):
			return
		self.obstaculos.append(o)
		self.indexar()

	def quitar_obstaculo(self, ident: str) -> None:
		antes = len(self.obstaculos)
		self.obstaculos = [o for o in self.obstaculos if o.ident != ident]
		if len(self.obstaculos) != antes:
			self.indexar()

	# ------------------------------------------------------------------ descripción
	def zona_de(self, x: float, y: float) -> Zona | None:
		mejor, md = None, 1e18
		for z in self.zonas:
			d = math.hypot(z.x - x, z.y - y)
			if d <= z.radio and d / z.radio < md:
				mejor, md = z, d / z.radio
		return mejor

	def nombre_lugar(self, x: float, y: float) -> str:
		z = self.zona_de(x, y)
		if z is not None:
			return z.nombre
		if self.es_agua(x, y):
			return tr("mar abierto")
		return tr("campo abierto")

	def ambiente(self, x: float, y: float, z: float) -> str:
		"""Ambiente acústico: interior, pueblo, bosque, playa, mar, desierto, puerto..."""
		e = self.edificio_en(x, y)
		if e is not None and z < e.techo - 0.3:
			return "interior"
		if self.es_agua(x, y) and self.plataforma_en(x, y) is None:
			return "mar"
		zona = self.zona_de(x, y)
		return zona.ambiente if zona else self.ambiente_general

	def resumen(self) -> str:
		return tr("{nombre}. {desc} Mide {lado} de lado, con {b} banderas y {e} edificios.").format(
			nombre=self.nombre, desc=self.descripcion, lado=f"{self.tamano:.0f} " + tr("metros"), b=len(self.banderas), e=len(self.edificios))


def _segmento_corta_caja(x0, y0, x1, y1, e: Edificio) -> bool:
	"""¿El segmento 2D atraviesa la caja (entrando y saliendo)? Para pasos largos de vehículos rápidos."""
	dx, dy = x1 - x0, y1 - y0
	tmin, tmax = 0.0, 1.0
	for p, d, lo, hi in ((x0, dx, e.x0, e.x1), (y0, dy, e.y0, e.y1)):
		if abs(d) < 1e-9:
			if p < lo or p > hi:
				return False
		else:
			a, b = (lo - p) / d, (hi - p) / d
			if a > b:
				a, b = b, a
			tmin, tmax = max(tmin, a), min(tmax, b)
			if tmin > tmax:
				return False
	return True


def _rayo_caja(p0, d, x0, y0, z0, x1, y1, z1, desde_dentro=False):
	tmin, tmax = 0.0, 1.0
	for p, dd, lo, hi in ((p0[0], d[0], x0, x1), (p0[1], d[1], y0, y1), (p0[2], d[2], z0, z1)):
		if abs(dd) < 1e-9:
			if p < lo or p > hi:
				return None
		else:
			a, b = (lo - p) / dd, (hi - p) / dd
			if a > b:
				a, b = b, a
			tmin, tmax = max(tmin, a), min(tmax, b)
			if tmin > tmax:
				return None
	if desde_dentro:
		return tmax if tmax < 1.0 else None
	return tmin


def _rayo_cilindro(p0, d, o: Obstaculo):
	fx, fy = p0[0] - o.x, p0[1] - o.y
	a = d[0] * d[0] + d[1] * d[1]
	if a < 1e-9:
		return None
	b = 2 * (fx * d[0] + fy * d[1])
	c = fx * fx + fy * fy - o.radio * o.radio
	disc = b * b - 4 * a * c
	if disc < 0:
		return None
	r = math.sqrt(disc)
	for t in ((-b - r) / (2 * a), (-b + r) / (2 * a)):
		if 0.0 <= t <= 1.0:
			z = p0[2] + d[2] * t
			if o.z <= z <= o.z + o.alto:
				return t
	return None
