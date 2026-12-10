"""Propagación del sonido por rutas: un disparo detrás de una esquina se oye llegar por la puerta o el hueco.

Cuando la línea recta entre el sonido y quien escucha la corta un edificio, se busca el camino más corto que el sonido
puede seguir por el aire: por las puertas (y las brechas abiertas con explosivos) del edificio donde está quien escucha
o donde está el sonido, y rodeando las esquinas de los edificios que se interponen. El motor coloca entonces una fuente
virtual en el último punto de ese camino que se ve desde quien escucha (la puerta, la esquina), a la distancia del
camino entero, y con menos amortiguación que a través de la pared. Si el rodeo es tan largo que suena más la pared
(lo que llega a través de ella), se deja la oclusión de siempre.

Por qué así y no con la navegación de los bots: la rejilla de navegación es de 8 m y no conoce las puertas, que es
justo lo que importa aquí. Con la geometría del mapa (puertas y cajas de los edificios) el grafo tiene pocos nodos y
cada prueba de visión es una cuenta de segmentos en 2D, sin muestrear el relieve.

Coste: cada ruta se guarda medio segundo por celda de 2 m (del sonido y de quien escucha) y en cada fotograma se
calculan como mucho ``presupuesto`` rutas nuevas; las demás esperan con la oclusión de siempre. Ver
``herramientas/medir_audio.py``.
"""
from __future__ import annotations

import heapq
import math
import time

from ..mundo.mapa import ALTURA_PLANTA, _segmento_corta_caja

ALCANCE = 250.0          # más lejos, el detalle de la ruta no se oye
SEPARACION = 0.9         # a qué distancia de la pared se ponen los nodos de una puerta o una esquina
MAX_VISIONES = 140       # pruebas de visión por ruta como mucho


class _Nodo:
	__slots__ = ("x", "y", "z", "portal", "edificio")

	def __init__(self, x, y, z, portal=None, edificio=None):
		self.x, self.y, self.z = x, y, z
		self.portal = portal              # nodos de la misma puerta comparten portal
		self.edificio = edificio          # el edificio en el que está (los de dentro de una puerta)


class Propagador:
	def __init__(self, mapa, presupuesto: int = 4, vida: float = 0.5, alcance: float = ALCANCE):
		self.mapa = mapa
		self.presupuesto = presupuesto
		self.vida = vida
		self.alcance = alcance
		self._cache: dict = {}
		self._nuevos = 0
		self.llamadas = 0
		self.calculadas = 0
		self.con_ruta = 0
		self.tiempo = 0.0
		self.tiempo_max = 0.0

	# ------------------------------------------------------------------ uso desde el motor
	def nuevo_fotograma(self) -> None:
		self._nuevos = 0

	def calcular(self, fuente, oyente):
		"""(posición virtual, largo del camino en metros, oclusión 0..1) o None si no hay ruta mejor que la pared."""
		self.llamadas += 1
		clave = (int(fuente[0] // 2), int(fuente[1] // 2), int(fuente[2] // 2), int(oyente[0] // 2), int(oyente[1] // 2), int(oyente[2] // 2))
		ahora = time.monotonic()
		v = self._cache.get(clave)
		if v is not None and ahora - v[1] < self.vida:
			return v[0]
		if self._nuevos >= self.presupuesto:
			return v[0] if v is not None else None       # sin presupuesto: lo último que se supo, o la oclusión de siempre
		self._nuevos += 1
		if len(self._cache) > 600:
			self._cache.clear()
		t = time.perf_counter()
		try:
			r = self.ruta(fuente, oyente)
		except Exception:
			r = None
		dt = time.perf_counter() - t
		self.tiempo += dt
		self.tiempo_max = max(self.tiempo_max, dt)
		self.calculadas += 1
		self.con_ruta += r is not None
		self._cache[clave] = (r, ahora)
		return r

	def estadisticas(self) -> dict:
		return {"llamadas": self.llamadas, "calculadas": self.calculadas, "con_ruta": self.con_ruta,
				"ms_media": round(self.tiempo / self.calculadas * 1e3, 3) if self.calculadas else 0.0, "ms_max": round(self.tiempo_max * 1e3, 3)}

	# ------------------------------------------------------------------ geometría
	def _dentro(self, x, y, z):
		for e in self.mapa.edificios_cerca(x, y):
			if e.dentro(x, y) and e.z - 0.5 <= z <= e.techo:
				return e
		return None

	def _edificios_en(self, ax, ay, bx, by) -> list:
		largo = math.hypot(bx - ax, by - ay)
		pasos = max(1, int(largo // 16) + 1)
		vistos, out = set(), []
		for i in range(pasos + 1):
			t = i / pasos
			for e in self.mapa.edificios_cerca(ax + (bx - ax) * t, ay + (by - ay) * t):
				if id(e) not in vistos:
					vistos.add(id(e))
					out.append(e)
		return out

	def _ve(self, a: _Nodo, b: _Nodo) -> bool:
		"""Si el aire va libre de a a b, mirando solo los edificios (cajas con puertas, ventanas en las plantas altas)."""
		zmin = min(a.z, b.z)
		for e in self._edificios_en(a.x, a.y, b.x, b.y):
			if zmin > e.techo + 0.3:
				continue
			da = e.dentro(a.x, a.y) and e.z - 0.5 <= a.z <= e.techo
			db = e.dentro(b.x, b.y) and e.z - 0.5 <= b.z <= e.techo
			if da and db:
				continue                              # la misma sala
			if da or db:
				dentro = a if da else b
				if dentro.z >= e.z + ALTURA_PLANTA - 0.6:
					continue                          # ventanas de las plantas altas
				return False                          # de dentro a fuera solo por las puertas (aristas propias)
			if _segmento_corta_caja(a.x, a.y, b.x, b.y, e):
				return False
		return True

	def _portales(self, e, otro, z_suelo: float, nodos: list, n_portal: list) -> None:
		"""Dos nodos por puerta o brecha (dentro y fuera), las más cercanas a «otro» primero (cuatro como mucho)."""
		huecos = list(e.puertas) + list(getattr(e, "brechas", []) or [])
		huecos.sort(key=lambda p: math.hypot(p[0] - otro[0], p[1] - otro[1]))
		for p in huecos[:4]:
			px, py = float(p[0]), float(p[1])
			# La pared más cercana da la normal hacia fuera.
			d = [(abs(px - e.x0), (-1.0, 0.0)), (abs(px - e.x1), (1.0, 0.0)), (abs(py - e.y0), (0.0, -1.0)), (abs(py - e.y1), (0.0, 1.0))]
			nx, ny = min(d, key=lambda t: t[0])[1]
			n_portal[0] += 1
			z = z_suelo + 1.5
			nodos.append(_Nodo(px - nx * SEPARACION, py - ny * SEPARACION, z, n_portal[0], e))
			nodos.append(_Nodo(px + nx * SEPARACION, py + ny * SEPARACION, z, n_portal[0], None))

	def ruta(self, fuente, oyente):
		m = self.mapa
		o = _Nodo(float(oyente[0]), float(oyente[1]), float(oyente[2]))
		s = _Nodo(float(fuente[0]), float(fuente[1]), float(fuente[2]) + 1.0)
		directa = math.dist((o.x, o.y, o.z), (s.x, s.y, s.z))
		if directa > self.alcance or directa < 1.0:
			return None
		golpe = m.rayo((o.x, o.y, o.z), (s.x, s.y, s.z), paso=3.0)
		if golpe is None:
			return None
		if golpe[1] in ("terreno", "agua"):
			return None                               # tapa una loma: la oclusión de siempre
		if golpe[1] == "obstaculo":
			if self._ve(o, s):
				ob = golpe[2]
				if ob is not None and getattr(ob, "radio", 9) < 4.0:
					return ((s.x, s.y, s.z - 1.0), directa, 0.3)    # un árbol o unos sacos: el sonido los rodea casi entero
				return None
		eo, ef = self._dentro(o.x, o.y, o.z), self._dentro(s.x, s.y, s.z)
		o.edificio, s.edificio = eo, ef
		nodos = [s, o]
		n_portal = [0]
		if eo is not None:
			self._portales(eo, (s.x, s.y), eo.z, nodos, n_portal)
		if ef is not None and ef is not eo:
			self._portales(ef, (o.x, o.y), ef.z, nodos, n_portal)
		# Esquinas de los edificios que se cruzan por medio (tres como mucho, los más cercanos a la recta).
		medio = [e for e in self._edificios_en(o.x, o.y, s.x, s.y) if e is not eo and e is not ef and _segmento_corta_caja(o.x, o.y, s.x, s.y, e)]
		medio.sort(key=lambda e: math.hypot((e.x0 + e.x1) / 2 - o.x, (e.y0 + e.y1) / 2 - o.y))
		z_fuera = max(m.altura(o.x, o.y), m.altura(s.x, s.y)) + 1.5
		for e in medio[:3]:
			for cx, cy, sx, sy in ((e.x0, e.y0, -1, -1), (e.x1, e.y0, 1, -1), (e.x0, e.y1, -1, 1), (e.x1, e.y1, 1, 1)):
				x, y = cx + sx * SEPARACION, cy + sy * SEPARACION
				if m.edificio_en(x, y) is None:
					nodos.append(_Nodo(x, y, max(z_fuera, e.z + 1.5)))
		if len(nodos) <= 2:
			return None
		camino = self._buscar(nodos)
		if camino is None:
			return None
		largo = sum(math.dist((a.x, a.y, a.z), (b.x, b.y, b.z)) for a, b in zip(camino, camino[1:]))
		giros = sum(1 for n in camino[1:-1] if n.portal is None) + len({n.portal for n in camino if n.portal is not None})
		ocl = min(0.8, 0.25 + 0.2 * max(0, giros - 1))
		# ¿Suena más por el camino que a través de la pared? (la pared deja 0,45 de la señal; la distancia atenúa como 1/d)
		if (1 - 0.55 * ocl) * directa / max(largo, 1e-6) < 0.45:
			return None
		ultimo = camino[-2]
		return ((ultimo.x, ultimo.y, ultimo.z - 1.0), largo, ocl)

	def _buscar(self, nodos: list):
		"""A* del sonido (nodo 0) a quien escucha (nodo 1) con las aristas de visión calculadas al pasar."""
		meta = nodos[1]

		def h(i):
			n = nodos[i]
			return math.dist((n.x, n.y, n.z), (meta.x, meta.y, meta.z))
		dist = {0: 0.0}
		previo = {}
		abiertos = [(h(0), 0)]
		cerrados = set()
		visiones = 0
		while abiertos:
			_, i = heapq.heappop(abiertos)
			if i in cerrados:
				continue
			if i == 1:
				camino = [nodos[1]]
				while camino[-1] is not nodos[0]:
					i = previo[i]
					camino.append(nodos[i])
				camino.reverse()
				return camino
			cerrados.add(i)
			a = nodos[i]
			for j, b in enumerate(nodos):
				if j in cerrados or j == i or (i == 0 and j == 1):
					continue                          # la recta ya sabemos que está tapada
				if a.portal is not None and a.portal == b.portal:
					libre = True                      # cruzar la puerta
				else:
					visiones += 1
					if visiones > MAX_VISIONES:
						return None
					libre = self._ve(a, b)
				if not libre:
					continue
				nd = dist[i] + math.dist((a.x, a.y, a.z), (b.x, b.y, b.z))
				if nd < dist.get(j, math.inf):
					dist[j] = nd
					previo[j] = i
					heapq.heappush(abiertos, (nd + h(j), j))
		return None
