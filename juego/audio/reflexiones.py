"""Ecos de las paredes cercanas (1.4.9): reflexiones tempranas por el método de las fuentes imagen, de primer orden.

Es la «ecolocalización pasiva» que usan las personas ciegas: al pasar junto a una pared, por un callejón o bajo un
puente, tus propios pasos, tus disparos, el golpe del bastón y las voces de al lado vuelven desde la pared, muy poco
después (2·d/343 segundos: 6 ms a un metro, 60 ms a diez) y algo apagados según el material. Una puerta abierta es un
«hueco»: de ese lado no vuelve nada. No hace falta ninguna biblioteca externa.

Cómo se calcula, cada cuarto de segundo (o al moverte medio metro):

- Ocho rayos horizontales de hasta 15 metros desde el oído contra edificios, muros, obstáculos y relieve
  (``mapa.rayo``). Dentro de un edificio, las cuatro paredes de la sala y el techo. Bajo un puente o una pasarela, el
  tablero de encima. Si el rayo da en una puerta o una brecha, no hay reflexión.
- Se quedan las tres superficies más cercanas que miren a lados distintos (al menos 60 grados entre ellas).
- Para un sonido en ``fuente`` (o en el oído, si es tuyo), la fuente imagen es su reflejo en el plano de la pared:
  ``S' = S − 2((S − P)·n)n``. El eco suena desde S', con el retraso del camino de más y la ganancia y los agudos del
  material.

Coste: ocho rayos cortos cada cuarto de segundo y, por cada sonido cercano, como mucho tres copias breves.
"""
from __future__ import annotations

import math

ALCANCE = 15.0                 # metros: más lejos, el eco ya es reverberación
RAYOS = 8
MAX_REFLECTORES = 3
SEPARACION_GRADOS = 60.0
VELOCIDAD_SONIDO = 343.0
# Material -> (cuánto refleja, agudos que deja). La piedra y el metal devuelven casi todo; la madera, apagado; un seto o
# unos árboles, casi nada (dispersan); la tierra de una ladera, grave.
MATERIAL_REFLEJO = {
	"piedra": (0.8, 0.85), "ladrillo": (0.75, 0.75), "hormigon": (0.85, 0.9), "adobe": (0.6, 0.55), "madera": (0.55, 0.45),
	"metal": (0.85, 0.95), "chapa": (0.7, 0.8), "follaje": (0.15, 0.3), "arena": (0.35, 0.3), "terreno": (0.5, 0.4),
	"alambre": (0.0, 0.0), "agua": (0.6, 0.7),
}
TIPO_OBSTACULO = {"arbol": "follaje", "palmera": "follaje", "abeto": "follaje", "seto": "follaje", "sacos": "arena", "roca": "piedra",
				  "bunker": "hormigon", "escombros": "piedra", "ruina": "piedra", "alambrada": "alambre", "erizo": "alambre"}


class Reflector:
	"""Una superficie que devuelve el sonido: punto de choque, normal (hacia el oyente), distancia y material."""
	__slots__ = ("punto", "normal", "distancia", "material", "coef", "agudos", "direccion")

	def __init__(self, punto, normal, distancia, material, direccion):
		self.punto = punto
		self.normal = normal
		self.distancia = distancia
		self.material = material
		self.coef, self.agudos = MATERIAL_REFLEJO.get(material, MATERIAL_REFLEJO["piedra"])
		self.direccion = direccion        # del oyente hacia la pared (unitario)


def fuente_imagen(fuente, r: Reflector):
	"""El reflejo de un punto en el plano de la pared."""
	px, py, pz = r.punto
	nx, ny, nz = r.normal
	k = (fuente[0] - px) * nx + (fuente[1] - py) * ny + (fuente[2] - pz) * nz
	return (fuente[0] - 2 * k * nx, fuente[1] - 2 * k * ny, fuente[2] - 2 * k * nz), k


def eco(fuente, oyente, r: Reflector):
	"""(posición de la fuente imagen, retraso respecto al sonido directo en segundos, ganancia relativa, agudos) o None
	si la fuente está detrás de la pared (no puede reflejarse en ella hacia ti)."""
	imagen, k = fuente_imagen(fuente, r)
	if k <= 0.05 or r.coef <= 0.02:
		return None
	directa = math.dist(fuente, oyente)
	camino = math.dist(imagen, oyente)
	retraso = max(0.0, (camino - directa) / VELOCIDAD_SONIDO)
	ganancia = r.coef * min(1.0, (max(directa, 0.5) + 1.0) / (camino + 1.0))
	return imagen, retraso, ganancia, r.agudos


class Reflexiones:
	def __init__(self, mapa):
		self.mapa = mapa
		self.reflectores: list[Reflector] = []
		self._t = -9.0
		self._pos = None
		self.huecos = 0                  # rayos que dieron en una puerta o brecha abierta (para las pruebas)
		self.calculos = 0

	# ------------------------------------------------------------------ cálculo de las superficies cercanas
	def actualizar(self, oyente, t: float, forzar: bool = False) -> list[Reflector]:
		if not forzar and self._pos is not None and t - self._t < 0.25 and math.dist(oyente, self._pos) < 0.5:
			return self.reflectores
		self._t, self._pos = t, tuple(oyente)
		self.calculos += 1
		try:
			cand = self._buscar(oyente)
		except Exception:
			cand = []
		cand.sort(key=lambda r: r.distancia)
		elegidos: list[Reflector] = []
		for r in cand:
			if all(_angulo(r.direccion, o.direccion) >= SEPARACION_GRADOS for o in elegidos):
				elegidos.append(r)
				if len(elegidos) >= MAX_REFLECTORES:
					break
		self.reflectores = elegidos
		return elegidos

	def _buscar(self, oyente) -> list[Reflector]:
		m = self.mapa
		x, y, z = oyente
		out: list[Reflector] = []
		self.huecos = 0
		e = m.edificio_en(x, y)
		if e is not None and z < e.techo - 0.3:
			return self._sala(e, x, y, z)
		ojo = (x, y, z - 0.2)
		for i in range(RAYOS):
			a = math.tau * i / RAYOS
			dx, dy = math.sin(a), math.cos(a)
			fin = (x + dx * ALCANCE, y + dy * ALCANCE, ojo[2])
			g = m.rayo(ojo, fin, paso=1.5)
			if g is None:
				continue
			tt, tipo, obj = g
			d = tt * ALCANCE
			if d < 0.3:
				continue
			p = (x + dx * d, y + dy * d, ojo[2])
			if tipo == "edificio":
				if _en_hueco(obj, p):
					self.huecos += 1
					continue
				mat = getattr(obj, "material", "piedra")
				n = _normal_caja(obj, p, (x, y))
			elif tipo == "obstaculo":
				mat = TIPO_OBSTACULO.get(getattr(obj, "tipo", ""), getattr(obj, "material", "madera"))
				if getattr(obj, "tipo", "") == "muro":
					mat = getattr(obj, "material", "piedra")
				nx, ny = p[0] - obj.x, p[1] - obj.y
				nn = math.hypot(nx, ny) or 1.0
				n = (nx / nn, ny / nn, 0.0)
			else:
				mat = "terreno" if tipo == "terreno" else "agua"
				n = (-dx, -dy, 0.0)
			out.append(Reflector(p, n, d, mat, (dx, dy, 0.0)))
		# Bajo un puente, una pasarela o una plataforma: el tablero de encima devuelve el sonido.
		pl = m.plataforma_en(x, y)
		if pl is not None:
			abajo = pl.alto - getattr(pl, "grosor", 2.0)
			if z < abajo and abajo - z < ALCANCE:
				out.append(Reflector((x, y, abajo), (0.0, 0.0, -1.0), abajo - z, "hormigon" if pl.superficie == 9 else "madera", (0.0, 0.0, 1.0)))
		return out

	def _sala(self, e, x, y, z) -> list[Reflector]:
		"""Dentro de un edificio: las cuatro paredes y el techo de la planta (las puertas y brechas son huecos)."""
		from ..mundo.mapa import ALTURA_PLANTA
		mat = getattr(e, "material", "piedra")
		out = []
		for d, p, n, u in ((x - e.x0, (e.x0, y, z), (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)), (e.x1 - x, (e.x1, y, z), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
						   (y - e.y0, (x, e.y0, z), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)), (e.y1 - y, (x, e.y1, z), (0.0, -1.0, 0.0), (0.0, 1.0, 0.0))):
			if 0.2 < d < ALCANCE:
				if z < e.z + ALTURA_PLANTA and _en_hueco(e, p):
					self.huecos += 1
					continue
				out.append(Reflector(p, n, d, mat, u))
		techo = e.suelo_planta(e.planta_de(z - 1.0)) + ALTURA_PLANTA
		if 0.3 < techo - z < ALCANCE:
			out.append(Reflector((x, y, techo), (0.0, 0.0, -1.0), techo - z, "madera" if mat == "madera" else mat, (0.0, 0.0, 1.0)))
		return out

	# ------------------------------------------------------------------ ecos de un sonido
	def ecos(self, fuente, oyente, maximo: int = MAX_REFLECTORES) -> list:
		"""Los ecos de un sonido que nace en ``fuente``: [(imagen, retraso, ganancia, agudos)], de más a menos fuerte."""
		out = []
		for r in self.reflectores:
			e = eco(fuente, oyente, r)
			if e is not None:
				out.append(e)
		out.sort(key=lambda t: -t[2])
		return out[:maximo]


def _angulo(a, b) -> float:
	c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
	return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def _en_hueco(e, p) -> bool:
	"""Si un punto de la pared cae en una puerta o en una brecha abierta (planta baja)."""
	from ..mundo.mapa import ALTURA_PLANTA, ANCHO_PUERTA
	if p[2] > e.z + ALTURA_PLANTA:
		return False
	for h in list(getattr(e, "puertas", []) or []) + list(getattr(e, "brechas", []) or []):
		if math.hypot(p[0] - h[0], p[1] - h[1]) < ANCHO_PUERTA + 0.4:
			return True
	return False


def _normal_caja(e, p, oyente):
	"""La normal de la cara de la caja donde da el rayo, hacia el lado del oyente."""
	caras = ((abs(p[0] - e.x0), (-1.0, 0.0, 0.0)), (abs(p[0] - e.x1), (1.0, 0.0, 0.0)), (abs(p[1] - e.y0), (0.0, -1.0, 0.0)),
			 (abs(p[1] - e.y1), (0.0, 1.0, 0.0)))
	n = min(caras, key=lambda c: c[0])[1]
	if (oyente[0] - p[0]) * n[0] + (oyente[1] - p[1]) * n[1] < 0:
		n = (-n[0], -n[1], 0.0)
	return n
