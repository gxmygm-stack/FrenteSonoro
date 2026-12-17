"""Rutas por el mapa para cada forma de moverse: a pie, en vehículo de ruedas, de cadenas y por el agua.

Una rejilla de 8 m (la del relieve) con el coste de pisar cada celda; A* con 8 vecinos y después se quitan los puntos
que sobran mientras haya paso en línea recta. La usan los bots y la baliza de ruta del jugador: el «siguiente punto
transitable» es el primer punto de esta ruta, distinto del rumbo directo al destino.
"""
from __future__ import annotations

import heapq
import math

from .mapa import NIVEL_MAR, Mapa

INF = float("inf")
LOCOMOCIONES = ("pie", "rueda", "oruga", "agua", "agua_profunda")


class Navegacion:
	def __init__(self, mapa: Mapa):
		self.mapa = mapa
		self.n = mapa.n
		self.c = mapa.celda
		self._costes: dict = {}

	def _coste_celda(self, loc: str) -> list:
		if loc == "submarino":
			loc = "agua_profunda"                  # 1.4.11: en superficie, como un barco de aguas profundas
		if loc in self._costes:
			return self._costes[loc]
		m, n, c = self.mapa, self.n, self.c
		costes = [1.0] * (n * n)
		bloq_ed = set()
		for e in m.edificios:
			for ix in range(int(e.x0 // c), int(e.x1 // c) + 1):
				for iy in range(int(e.y0 // c), int(e.y1 // c) + 1):
					bloq_ed.add(iy * n + ix)
		obst = {}
		extra = {}
		vehiculo = loc in ("rueda", "oruga")
		for o in m.obstaculos:
			grande = o.radio >= 1.0 or o.tipo in ("sacos", "erizo", "muro", "roca", "seto", "escombros")
			if grande:
				i = int(round(o.y / c)) * n + int(round(o.x / c))
				obst[i] = max(obst.get(i, 0), o.radio)
			if vehiculo:
				# 1.4.7: para un vehículo cuentan también los árboles (antes eran invisibles y los bots se estrellaban
				# contra ellos) y el borde de lo grande, con la anchura del vehículo. Encarecen la celda, no la cierran:
				# un bosque se cruza si no hay otro camino. Los de cadenas tumban los árboles: les cuestan poco.
				if grande:
					sube = 4.0
				elif o.tipo in ("arbol", "abeto", "bambu", "palmera"):
					sube = 0.4 if loc == "oruga" else 1.5
				else:
					continue
				r = o.radio + 2.5
				for ix in range(int((o.x - r) / c + 0.5), int((o.x + r) / c + 0.5) + 1):
					for iy in range(int((o.y - r) / c + 0.5), int((o.y + r) / c + 0.5) + 1):
						if 0 <= ix < n and 0 <= iy < n:
							i = iy * n + ix
							extra[i] = min(6.0, extra.get(i, 0.0) + sube)
		plataformas = m.plataformas
		# La pendiente de cada celda no cambia en toda la partida: se calcula una vez (los costes se rehacen cuando una
		# obra o una explosión cambian los obstáculos, 1.4.0).
		pendientes = getattr(self, "_pendientes", None)
		if pendientes is None:
			pendientes = self._pendientes = [m.pendiente(ix * c, iy * c) for iy in range(n) for ix in range(n)]
		for iy in range(n):
			y = iy * c
			for ix in range(n):
				x = ix * c
				i = iy * n + ix
				h = m.alturas[i]
				if loc in ("agua", "agua_profunda"):
					prof = NIVEL_MAR - h
					minimo = 1.0 if loc == "agua" else 4.0
					if prof < minimo or any(p.x0 - 10 <= x <= p.x1 + 10 and p.y0 - 10 <= y <= p.y1 + 10 for p in plataformas):
						costes[i] = INF
					elif ix < 2 or iy < 2 or ix > n - 3 or iy > n - 3:
						costes[i] = INF
					else:
						costes[i] = 1.0 + (2.0 if prof < minimo + 1.5 else 0.0)
					continue
				if ix < 1 or iy < 1 or ix > n - 2 or iy > n - 2:
					costes[i] = INF
					continue
				sobre = next((p for p in plataformas if p.dentro(x, y) and p.alto < 5), None)
				if h < NIVEL_MAR - 0.3 and sobre is None:
					if loc == "pie":
						costes[i] = 1.0 if h > -1.2 else 6.0        # vadear o nadar
					else:
						costes[i] = INF if h < -0.8 else 3.0
					continue
				if sobre is not None and loc != "pie":
					costes[i] = INF
					continue
				pend = pendientes[i]
				limite = {"pie": 42, "rueda": 26, "oruga": 34}[loc]
				if pend > limite:
					costes[i] = INF
					continue
				coste = 1.0 + pend / limite
				if i in bloq_ed:
					coste = INF if loc != "pie" else 12.0           # a pie, por dentro solo si no hay otra
				if i in obst:
					coste = INF if loc != "pie" or obst[i] > 1.5 else coste + 2
				sup = m.superficies[i]
				if loc != "pie" and sup in (4, 5, 9):
					coste *= 0.6                                    # los vehículos prefieren caminos
				if i in extra:
					coste += extra[i]
				costes[i] = coste
		self._costes[loc] = costes
		return costes

	def celda(self, x: float, y: float) -> tuple[int, int]:
		return (min(max(int(round(x / self.c)), 0), self.n - 1), min(max(int(round(y / self.c)), 0), self.n - 1))

	def transitable(self, x: float, y: float, loc: str = "pie") -> bool:
		ix, iy = self.celda(x, y)
		return self._coste_celda(loc)[iy * self.n + ix] < INF

	def _cercana_transitable(self, ix: int, iy: int, costes: list, radio: int = 12):
		n = self.n
		if costes[iy * n + ix] < INF:
			return ix, iy
		for r in range(1, radio + 1):
			mejor = None
			for dx in range(-r, r + 1):
				for dy in (-r, r) if abs(dx) != r else range(-r, r + 1):
					jx, jy = ix + dx, iy + dy
					if 0 <= jx < n and 0 <= jy < n and costes[jy * n + jx] < INF:
						d = dx * dx + dy * dy
						if mejor is None or d < mejor[0]:
							mejor = (d, jx, jy)
			if mejor:
				return mejor[1], mejor[2]
		return None

	def ruta(self, origen, destino, loc: str = "pie", max_nodos: int = 40000) -> list[tuple[float, float]] | None:
		"""Lista de puntos (x, y) desde origen (sin incluirlo) hasta destino. None si no hay camino."""
		costes = self._coste_celda(loc)
		n, c = self.n, self.c
		a = self._cercana_transitable(*self.celda(origen[0], origen[1]), costes)
		b = self._cercana_transitable(*self.celda(destino[0], destino[1]), costes)
		if a is None or b is None:
			return None
		ia, ib = a[1] * n + a[0], b[1] * n + b[0]
		if ia == ib:
			return [(destino[0], destino[1])]
		bx, by = b
		abiertos = [(0.0, ia)]
		g = {ia: 0.0}
		padre = {ia: -1}
		vecinos = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414))
		explorados = 0
		while abiertos:
			_, i = heapq.heappop(abiertos)
			if i == ib:
				break
			explorados += 1
			if explorados > max_nodos:
				return None
			ix, iy = i % n, i // n
			gi = g[i]
			for dx, dy, dc in vecinos:
				jx, jy = ix + dx, iy + dy
				if not (0 <= jx < n and 0 <= jy < n):
					continue
				j = jy * n + jx
				cj = costes[j]
				if cj == INF:
					continue
				if dx and dy and (costes[iy * n + jx] == INF or costes[jy * n + ix] == INF):
					continue
				ng = gi + dc * (cj + costes[i]) * 0.5
				if ng < g.get(j, INF):
					g[j] = ng
					padre[j] = i
					heapq.heappush(abiertos, (ng + math.hypot(bx - jx, by - jy), j))
		if ib not in padre:
			return None
		celdas = []
		i = ib
		while i != -1:
			celdas.append(i)
			i = padre[i]
		celdas.reverse()
		puntos = [((i % n) * c, (i // n) * c) for i in celdas]
		puntos = self._suavizar(puntos, costes)
		if puntos and math.hypot(puntos[-1][0] - destino[0], puntos[-1][1] - destino[1]) < c * 1.5:
			puntos[-1] = (destino[0], destino[1])
		return puntos[1:] if len(puntos) > 1 else puntos

	# ------------------------------------------------------------------ campos de flujo
	def campo(self, destino, loc: str = "pie") -> list:
		"""Distancia (coste) desde cada celda al destino: con ella cada bot sabe hacia dónde ir sin buscar una ruta.

		Se calcula una vez por destino y forma de moverse (Dijkstra sobre toda la rejilla) y se guarda.
		"""
		costes = self._coste_celda(loc)
		celda = self._cercana_transitable(*self.celda(destino[0], destino[1]), costes)
		clave = (loc, celda)
		if not hasattr(self, "_campos"):
			self._campos = {}
		if clave in self._campos:
			return self._campos[clave]
		n = self.n
		dist = [INF] * (n * n)
		if celda is None:
			self._campos[clave] = dist
			return dist
		inicio = celda[1] * n + celda[0]
		dist[inicio] = 0.0
		cola = [(0.0, inicio)]
		vecinos = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414))
		pop, push = heapq.heappop, heapq.heappush
		while cola:
			d, i = pop(cola)
			if d > dist[i]:
				continue
			ix, iy = i % n, i // n
			ci = costes[i]
			for dx, dy, dc in vecinos:
				jx, jy = ix + dx, iy + dy
				if jx < 0 or jy < 0 or jx >= n or jy >= n:
					continue
				j = jy * n + jx
				cj = costes[j]
				if cj == INF:
					continue
				if dx and dy and (costes[iy * n + jx] == INF or costes[jy * n + ix] == INF):
					continue
				nd = d + dc * (cj + ci) * 0.5
				if nd < dist[j]:
					dist[j] = nd
					push(cola, (nd, j))
		if len(self._campos) > 160:
			self._campos.pop(next(iter(self._campos)))
		self._campos[clave] = dist
		return dist

	def tiene_campo(self, destino, loc: str = "pie") -> bool:
		costes = self._coste_celda(loc)
		celda = self._cercana_transitable(*self.celda(destino[0], destino[1]), costes)
		return (loc, celda) in getattr(self, "_campos", {})

	def paso_campo(self, x: float, y: float, destino, loc: str = "pie", adelanto: int = 4):
		"""El siguiente punto hacia el destino siguiendo su campo de flujo (unas celdas por delante). None si no hay camino."""
		dist = self.campo(destino, loc)
		n = self.n
		ix, iy = self.celda(x, y)
		i = iy * n + ix
		if dist[i] == INF:
			cerca = self._cercana_transitable(ix, iy, [0 if d < INF else INF for d in dist], radio=4) if False else None
			mejor = None
			for dx in (-1, 0, 1):
				for dy in (-1, 0, 1):
					jx, jy = ix + dx, iy + dy
					if 0 <= jx < n and 0 <= jy < n and dist[jy * n + jx] < INF and (mejor is None or dist[jy * n + jx] < dist[mejor]):
						mejor = jy * n + jx
			if mejor is None:
				return cerca
			i = mejor
		for _ in range(adelanto):
			ix, iy = i % n, i // n
			mejor = i
			for dx in (-1, 0, 1):
				for dy in (-1, 0, 1):
					jx, jy = ix + dx, iy + dy
					if 0 <= jx < n and 0 <= jy < n:
						j = jy * n + jx
						if dist[j] < dist[mejor]:
							mejor = j
			if mejor == i:
				break
			i = mejor
		return ((i % n) * self.c, (i // n) * self.c)

	def paso_campo_recto(self, x: float, y: float, destino, loc: str = "pie", adelanto: int = 4):
		"""Como paso_campo, pero el punto más lejano (de «adelanto» celdas a una) al que se llega en línea recta sin pisar
		celdas cerradas ni mucho más caras. Así un vehículo no recorta la esquina de una casa, un seto o un bosquecillo
		por ir derecho a un punto que está cuatro celdas más allá (1.4.7)."""
		costes = self._coste_celda(loc)
		p = None
		for k in range(adelanto, 0, -1):
			p = self.paso_campo(x, y, destino, loc, adelanto=k)
			if p is None or self._recta_libre((x, y), p, costes):
				return p
		return p

	def recta_libre(self, p, q, loc: str = "pie") -> bool:
		"""¿Se puede ir de p a q en línea recta sin pisar celdas cerradas ni mucho más caras para esa forma de moverse?"""
		return self._recta_libre(p, q, self._coste_celda(loc))

	def _recta_libre(self, p, q, costes) -> bool:
		d = math.hypot(q[0] - p[0], q[1] - p[1])
		pasos = max(1, int(d / (self.c * 0.5)))
		base = costes[self.celda(*p)[1] * self.n + self.celda(*p)[0]]
		for k in range(1, pasos + 1):
			t = k / pasos
			ix, iy = self.celda(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
			cc = costes[iy * self.n + ix]
			if cc == INF or cc > max(base, 1.0) * 2.5:
				return False
		return True

	def _suavizar(self, puntos, costes):
		if len(puntos) < 3:
			return puntos
		out = [puntos[0]]
		i = 0
		while i < len(puntos) - 1:
			j = len(puntos) - 1
			while j > i + 1 and not self._recta_libre(puntos[i], puntos[j], costes):
				j -= 1
			out.append(puntos[j])
			i = j
		return out
