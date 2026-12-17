"""Generador de mapas: de una ficha JSON (corta, legible y editable) a un Mapa 3D completo.

La ficha dice el bioma, el tamaño, la semilla, el relieve, cuántas banderas y pueblos hay y, si se quiere, los nombres,
las posiciones y los vehículos. Lo que la ficha no dice lo decide el generador con su semilla, siempre igual: la misma
ficha da siempre el mismo mapa, en el juego, en el servidor y en el cliente.

Los cuatro mapas de serie son fichas en data/mapas; los del generador accesible del juego se guardan en
data/mapas_usuario con el mismo formato.
"""
from __future__ import annotations

import math
import random

import numpy as np

from ..nucleo.i18n import tr
from .mapa import ALTURA_PLANTA, NIVEL_MAR, Edificio, Mapa, Obstaculo, Plataforma, Zona

VERSION_GENERADOR = 1
BIOMAS = ("campo", "desierto", "costa", "islas", "puerto")
# El paisaje cambia la vegetación, el suelo, el relieve y el sonido sin cambiar la forma del mapa (bioma).
PAISAJES = ("", "nieve", "ruinas", "selva", "volcan", "bocage", "estepa", "montana", "tropical")
CELDA = 8.0

NOMBRES_BANDERAS = {
	"campo": ["El Molino", "La Granja", "El Puente Viejo", "La Ermita", "Cruce de Caminos", "La Colina", "El Bosquecillo", "La Estación", "El Silo", "Los Viñedos"],
	"desierto": ["El Oasis", "El Pozo", "La Duna Alta", "El Fuerte", "Las Ruinas", "El Paso", "La Cantera", "El Aeródromo Viejo", "El Cañón", "La Torre"],
	"costa": ["La Playa", "El Faro", "El Búnker", "El Acantilado", "La Aldea", "La Batería", "El Puesto de Mando", "Las Dunas", "El Muelle", "El Cerro"],
	"islas": ["Isla Palmera", "Isla del Coral", "La Laguna", "Punta Roca", "El Volcán", "La Pista", "Bahía Calma", "El Arrecife", "Cabo Norte", "La Ensenada"],
	"puerto": ["Los Muelles", "La Lonja", "Los Astilleros", "El Faro", "La Aduana", "Los Almacenes", "La Estación", "El Mercado", "La Plaza", "El Dique"],
}
NOMBRES_PUEBLOS = ["San Telmo", "Villaverde", "Santa Clara", "Montealto", "Valdeluz", "Peñarroja", "Aguasblancas", "Castelnovo", "Robledal", "Fuensanta"]
TIPOS_EDIFICIO = ["casa", "casa", "casa", "granero", "iglesia", "almacén", "taller", "ayuntamiento", "taberna", "escuela"]


def ficha_por_defecto(bioma: str = "campo", semilla: int = 1) -> dict:
	return {
		"formato": 1, "generador": VERSION_GENERADOR, "id": f"{bioma}_{semilla}", "nombre": tr("Mapa generado"), "descripcion": "",
		"bioma": bioma, "tamano": 1000, "semilla": semilla, "relieve": 0.5, "num_banderas": 5, "num_pueblos": 2,
		"vegetacion": 0.5, "aviacion": True, "armada": bioma in ("costa", "islas", "puerto"), "blindados": True, "paisaje": "",
		"equipos": {"A": {"nombre": tr("Aliados")}, "B": {"nombre": tr("Eje")}},
	}


def _ruido(rng: random.Random, n: int, frecuencia: float) -> np.ndarray:
	"""Ruido de valor suave en [-1, 1], interpolado de una rejilla gruesa."""
	m = max(2, int(frecuencia) + 2)
	g = np.array([[rng.uniform(-1, 1) for _ in range(m)] for _ in range(m)], dtype=np.float64)
	coords = np.linspace(0, m - 1.001, n)
	i = coords.astype(int)
	t = coords - i
	t = t * t * (3 - 2 * t)
	a = g[np.ix_(i, i)]
	b = g[np.ix_(i, i + 1)]
	c = g[np.ix_(i + 1, i)]
	d = g[np.ix_(i + 1, i + 1)]
	tx = t[None, :]
	ty = t[:, None]
	return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


class _Generador:
	def __init__(self, ficha: dict):
		base = ficha_por_defecto(ficha.get("bioma", "campo"), int(ficha.get("semilla", 1)))
		base.update(ficha)
		self.f = base
		self.bioma = base["bioma"] if base["bioma"] in BIOMAS else "campo"
		self.paisaje = base.get("paisaje", "") if base.get("paisaje", "") in PAISAJES else ""
		self.T = float(max(500, min(4000, base.get("tamano", 1000))))
		if self.bioma in ("costa", "islas"):
			self.T = max(self.T, 1000.0)          # el portaaviones y sus lanchas necesitan mar abierto
		self.rng = random.Random(int(base.get("semilla", 1)) * 7919 + VERSION_GENERADOR)
		self.n = int(round(self.T / CELDA)) + 1
		self.ocupado: list = []          # (x, y, radio) zonas reservadas: no plantar árboles ni casas encima
		self.mapa: Mapa | None = None

	# ------------------------------------------------------------------ utilidades
	def _xy(self):
		c = np.arange(self.n) * CELDA
		return np.meshgrid(c, c)        # X[fila, col], Y[fila, col]; fila = y

	def _aplanar(self, h: np.ndarray, x: float, y: float, radio: float, altura: float | None = None) -> float:
		X, Y = self._xy()
		d = np.hypot(X - x, Y - y)
		dentro = d <= radio
		if altura is None:
			altura = float(h[dentro].mean()) if dentro.any() else 5.0
			altura = max(altura, 2.0)
		borde = (d > radio) & (d < radio * 1.6)
		h[dentro] = altura
		t = (d[borde] - radio) / (radio * 0.6)
		h[borde] = altura * (1 - t) + h[borde] * t
		return altura

	def _libre(self, x: float, y: float, r: float) -> bool:
		return all(math.hypot(x - ox, y - oy) > r + orad for ox, oy, orad in self.ocupado)

	# ------------------------------------------------------------------ pasos
	def relieve(self) -> np.ndarray:
		r = float(self.f.get("relieve", 0.5))
		rng = self.rng
		h = 6.0 + r * (26 * _ruido(rng, self.n, 3) + 9 * _ruido(rng, self.n, 7) + 2.5 * _ruido(rng, self.n, 16))
		X, Y = self._xy()
		if self.bioma == "desierto":
			fase = _ruido(rng, self.n, 4) * 6
			h += (2.5 + 4 * r) * np.sin(X / 37.0 + fase) * (0.6 + 0.4 * np.cos(Y / 91.0))
		T = self.T
		if self.bioma == "costa":
			orilla = 0.27 * T + 25 * _ruido(rng, self.n, 5)
			dist = Y - orilla
			h = np.where(dist < 0, -2 + dist * 0.12, np.minimum(h, 1.2 + dist * 0.09 + h * np.clip(dist / 120, 0, 1)))
			h = np.maximum(h, -18)
		elif self.bioma == "puerto":
			orilla = 0.36 * T + 20 * _ruido(rng, self.n, 4)
			dist = X - orilla
			h = np.where(dist < 0, -3 + dist * 0.1, np.minimum(h, 1.5 + dist * 0.08 + h * np.clip(dist / 150, 0, 1)))
			h = np.maximum(h, -16)
		elif self.bioma == "islas":
			h = np.full_like(h, -14.0) + 2 * _ruido(rng, self.n, 6)
		elif self.bioma == "campo" and r > 0.2:
			# Un río que cruza de oeste a este por la mitad, con vado y puente donde pasa el camino.
			ry = 0.52 * T + 40 * _ruido(rng, self.n, 3)
			d = np.abs(Y - ry)
			h = np.where(d < 14, np.minimum(h, -1.5 + d * 0.05), h)
			self.rio = True
		# El paisaje: montañas más altas, estepa casi llana, y el volcán junto a la orilla.
		if self.paisaje == "montana":
			tierra = h > 1.0
			h = np.where(tierra, h + (18 + 30 * r) * (0.6 + 0.4 * _ruido(rng, self.n, 2)) * np.clip((h - 1.0) / 6, 0, 1) + 10 * np.abs(_ruido(rng, self.n, 5)), h)
		elif self.paisaje == "estepa":
			h = np.where(h > 1.0, 6.0 + (h - 6.0) * 0.3, h)
		elif self.paisaje == "volcan":
			vx, vy = 0.2 * T, (0.33 * T if self.bioma in ("costa", "islas") else 0.5 * T)
			self.volcan = (vx, vy)
			dv = np.hypot(X - vx, Y - vy)
			cono = np.clip(1 - dv / (0.16 * T), 0, 1) ** 1.6 * (60 + 50 * r)
			h = np.maximum(h, np.where(dv < 0.16 * T, cono + np.minimum(h, 2.0), h))
			self.ocupado.append((vx, vy, 0.1 * T))
		return h

	def bases(self, h: np.ndarray) -> None:
		T, f = self.T, self.f
		self.base = {}
		nombres = f.get("equipos", {})
		for eq, yy in (("A", 0.08 * T), ("B", 0.92 * T)):
			pos = list(f.get("bases", {}).get(eq, {}).get("pos", [T / 2, yy]))
			self.base[eq] = {"nombre": tr("Base de {e}").format(e=nombres.get(eq, {}).get("nombre", eq)), "pos": pos, "radio": 45, "apariciones": []}
		self.naval_A = self.bioma in ("costa", "islas") and self.f.get("portaaviones", True)

		if self.naval_A:
			self.base["A"]["pos"] = [T / 2, max(115.0, 0.12 * T)]
			self.base["A"]["nombre"] = tr("Portaaviones")
		for eq, b in self.base.items():
			if eq == "A" and self.naval_A:
				continue
			x, y = b["pos"]
			if self.bioma == "islas":
				self._isla(h, x, y, 160)
			b["z"] = self._aplanar(h, x, y, 50)
			self.ocupado.append((x, y, 60))

	def _isla(self, h: np.ndarray, x: float, y: float, radio: float) -> None:
		X, Y = self._xy()
		d = np.hypot(X - x, Y - y) / radio
		forma = 1 + 0.25 * _ruido(self.rng, self.n, 6)
		alto = 8 + 10 * float(self.f.get("relieve", 0.5)) * (1 + _ruido(self.rng, self.n, 9))
		isla = np.where(d < forma, -1 + (alto + 1) * np.clip((forma - d) / 0.45, 0, 1), -99)
		h[:] = np.maximum(h, isla)

	def banderas(self, h: np.ndarray) -> None:
		T, f, rng = self.T, self.f, self.rng
		dadas = f.get("banderas")
		nb = int(max(1, min(10, f.get("num_banderas", 5))))
		nombres = list(f.get("nombres_banderas") or NOMBRES_BANDERAS[self.bioma])
		if not f.get("orden_banderas"):
			rng.shuffle(nombres)               # en los mapas históricos van en orden, de la base del primer bando a la del segundo

		self.flags = []
		if dadas:
			for i, b in enumerate(dadas):
				self.flags.append({"nombre": tr(b.get("nombre", nombres[i % len(nombres)])), "pos": list(b["pos"][:2]), "dueño": b.get("dueño", "neutral"), "radio": b.get("radio", 14)})
		else:
			ymin, ymax = (0.36 * T, 0.8 * T) if self.bioma == "costa" else (0.4 * T, 0.8 * T) if self.bioma == "islas" else (0.25 * T, 0.75 * T)
			intentos = 0
			while len(self.flags) < nb and intentos < 4000:
				intentos += 1
				fila = len(self.flags)
				yy = ymin + (ymax - ymin) * (fila + 0.5) / nb + rng.uniform(-0.06, 0.06) * T * (0.3 if f.get("orden_banderas") else 1.0)

				xx = rng.uniform(0.15, 0.85) * T
				if self.bioma == "puerto" and xx < 0.42 * T:
					xx = rng.uniform(0.42, 0.85) * T
				if any(math.hypot(xx - b["pos"][0], yy - b["pos"][1]) < min(160, T / (nb + 1)) for b in self.flags):
					continue
				if self.bioma == "costa" and h[int(yy / CELDA), int(xx / CELDA)] < 2:
					continue
				self.flags.append({"nombre": tr(nombres[len(self.flags) % len(nombres)]), "pos": [xx, yy], "dueño": "neutral", "radio": 14})
			# La más cercana a cada base empieza siendo de ese equipo (no en los mapas de desembarco: allí el Eje lo tiene casi todo).
			if len(self.flags) >= 3:
				self.flags.sort(key=lambda b: b["pos"][1])
				if self.naval_A:
					for b in self.flags[len(self.flags) // 2:]:
						b["dueño"] = "B"
				else:
					self.flags[0]["dueño"] = "A"
					self.flags[-1]["dueño"] = "B"
		for b in self.flags:
			x, y = b["pos"]
			if self.bioma == "islas":
				self._isla(h, x, y, 110 + self.rng.uniform(0, 50))
			if h[int(y / CELDA), int(x / CELDA)] < 1.5 and self.bioma != "islas":
				pass
			self._aplanar(h, x, y, 18)
			self.ocupado.append((x, y, 16))

	def agua_extra(self, h: np.ndarray) -> None:
		if self.bioma == "desierto" and self.flags:
			b = self.rng.choice(self.flags)
			x, y = b["pos"][0] + 45, b["pos"][1] + 30
			X, Y = self._xy()
			d = np.hypot(X - x, Y - y)
			h[:] = np.where(d < 22, np.minimum(h, -1.2 + d * 0.03), h)
			self.ocupado.append((x, y, 25))

	def pistas(self, h: np.ndarray) -> None:
		T, f = self.T, self.f
		self.runways = []
		if not f.get("aviacion", True):
			return
		for eq, b in self.base.items():
			if eq == "A" and self.naval_A:
				continue
			bx, by = b["pos"]
			lado = 1 if bx < T / 2 else -1
			x = bx + lado * 110
			largo = min(320, T * 0.3)
			y0 = by - largo / 2 if eq == "A" else by - largo / 2
			y0 = max(30, min(T - 30 - largo, y0))
			if self.bioma == "islas":
				self._isla(h, x, y0 + largo / 2, largo * 0.75)
			alt = float(np.mean([h[int((y0 + t) / CELDA), int(x / CELDA)] for t in range(0, int(largo), 20)]))
			alt = max(alt, 3.0)
			X, Y = self._xy()
			zona = (np.abs(X - x) < 22) & (Y > y0 - 15) & (Y < y0 + largo + 15)
			h[zona] = alt
			rumbo = 0.0 if eq == "A" else 180.0
			inicio = [x, y0 + 10, alt] if eq == "A" else [x, y0 + largo - 10, alt]
			self.runways.append({"nombre": tr("Pista de {e}").format(e=f["equipos"].get(eq, {}).get("nombre", eq)), "equipo": eq, "inicio": inicio, "rumbo": rumbo,
								 "largo": largo, "x": x, "y0": y0})
			self.ocupado.append((x, y0 + largo / 2, largo / 2 + 10))

	def pasillos_pistas(self, h: np.ndarray) -> None:
		"""1.4.11 (issue 17, «el piloto automático nunca aterriza»): un pasillo de aproximación en cada extremo de la pista,
		de 300 metros y 60 de ancho, donde el terreno no sube por encima de una pendiente suave (unos 3,5 grados) desde la
		pista, y donde no se plantan árboles. Las pistas pegadas al borde del mapa solo se pueden tomar por el otro lado, y
		ahí había taludes (13 metros en la pista norvietnamita de Khe Sanh) y arboledas con las que el avión chocaba. Solo
		se rebaja lo que sobresale; no se toca lo que ya está por debajo ni los pueblos."""
		self.pasillos = []
		X, Y = self._xy()
		for r in self.runways:
			if r.get("cubierta"):
				continue
			x, y0, largo, alt = r["x"], r["y0"], r["largo"], r["inicio"][2]
			for extremo, sentido in ((y0 - 15, -1), (y0 + largo + 15, 1)):
				d = (Y - extremo) * sentido                  # metros más allá de ese extremo de la pista
				zona = (d > 0) & (d < 300) & (np.abs(X - x) < 30)
				for t in self.towns:
					zona &= np.hypot(X - t["pos"][0], Y - t["pos"][1]) > t.get("radio", 70)
				techo = alt + 2.0 + np.maximum(d, 0) * 0.06
				h[zona] = np.minimum(h[zona], techo[zona])
				for k in range(0, 300, 40):
					self.pasillos.append((x, extremo + sentido * k, 35.0))

	def puerto(self, h: np.ndarray) -> None:
		"""Muelles sobre el agua en el puerto y en la costa."""
		self.muelles = []
		if self.bioma not in ("puerto", "costa"):
			return
		T = self.T
		n = 4 if self.bioma == "puerto" else 1
		for i in range(n):
			if self.bioma == "puerto":
				y = T * (0.3 + 0.13 * i)
				# Buscar la orilla en esa fila.
				fila = h[int(y / CELDA)]
				col = next((c for c in range(len(fila) - 1, 0, -1) if fila[c] < 0.5), 0)
				x1 = col * CELDA + 8
				self.muelles.append(Plataforma(tr("Muelle {n}").format(n=i + 1), x1 - 70, y - 5, x1, y + 5, 1.8, 7))
			else:
				x = T * 0.62
				col = int(x / CELDA)
				filay = next((r for r in range(len(h) - 1, 0, -1) if h[r, col] < 0.5), 0)
				y1 = filay * CELDA + 8
				self.muelles.append(Plataforma(tr("Embarcadero"), x - 4, y1 - 60, x + 4, y1, 1.8, 7))

	def pueblos(self, h: np.ndarray) -> None:
		T, f, rng = self.T, self.f, self.rng
		self.towns = []
		n = int(max(0, min(8, f.get("num_pueblos", 2))))
		if self.bioma == "puerto":
			n = max(n, 2)
		if self.paisaje == "ruinas":
			n = max(n, min(8, len(self.flags) + 1))        # una ciudad: barrios en cada bandera y entre ellas
		nombres = list(f.get("nombres_pueblos") or NOMBRES_PUEBLOS)
		rng.shuffle(nombres)
		candidatas = [b for b in self.flags]
		rng.shuffle(candidatas)
		for i in range(n):
			if i < len(candidatas):
				cx, cy = candidatas[i]["pos"][0] + rng.uniform(-30, 30), candidatas[i]["pos"][1] + rng.uniform(-30, 30)
			else:
				cx, cy = rng.uniform(0.2, 0.8) * T, rng.uniform(0.3, 0.7) * T
			if h[int(cy / CELDA), int(cx / CELDA)] < 1.5:
				continue
			self.towns.append({"nombre": tr(nombres[i % len(nombres)]), "pos": [cx, cy], "radio": 70})

	def edificios(self, mapa: Mapa) -> None:
		rng = self.rng
		eid = 0
		for t in self.towns:
			cx, cy = t["pos"]
			casas = rng.randint(6, 11) if self.paisaje != "ruinas" else rng.randint(15, 24)
			# Calles en cruz: casas a los lados de dos calles perpendiculares.
			puestos = []
			for k in range(-3, 4):
				if k == 0:
					continue
				for lado in (-1, 1):
					puestos.append((cx + k * 18, cy + lado * 14, "ns" if lado < 0 else "sn"))
					puestos.append((cx + lado * 14, cy + k * 18, "eo" if lado < 0 else "oe"))
			rng.shuffle(puestos)
			hechas = 0
			for px, py, orient in puestos:
				if hechas >= casas:
					break
				w, l = rng.uniform(7, 11), rng.uniform(7, 12)
				x0, y0, x1, y1 = px - w / 2, py - l / 2, px + w / 2, py + l / 2
				if any(not (x1 < e.x0 - 3 or x0 > e.x1 + 3 or y1 < e.y0 - 3 or y0 > e.y1 + 3) for e in mapa.edificios):
					continue
				if not mapa.dentro_mapa(px, py, 20) or mapa.altura(px, py) < 1.0:
					continue
				for b in self.flags:
					if math.hypot(b["pos"][0] - px, b["pos"][1] - py) < b["radio"] + 6:
						break
				else:
					tipo = TIPOS_EDIFICIO[hechas % len(TIPOS_EDIFICIO)] if hechas else "iglesia" if rng.random() < 0.5 else "ayuntamiento"
					plantas = 1 if tipo in ("granero", "almacén", "taller") else rng.choice((1, 2, 2, 3))
					if tipo == "iglesia":
						plantas = 4                  # el campanario: el mejor puesto de tirador del pueblo
					z = mapa.altura(px, py)
					# La puerta da a la calle (hacia el centro del pueblo).
					if orient == "ns":
						puerta = (px, y1)
					elif orient == "sn":
						puerta = (px, y0)
					elif orient == "eo":
						puerta = (x1, py)
					else:
						puerta = (x0, py)
					puertas = [puerta]
					if w * l > 90:
						puertas.append((x0, py) if puerta[0] != x0 else (x1, py))
					escalera = (x0 + 1.5, y0 + 1.5)
					nombre = tr("{tipo} de {pueblo}").format(tipo=tr(tipo).capitalize(), pueblo=t["nombre"])
					mat = rng.choice(("piedra", "ladrillo", "madera")) if self.bioma != "desierto" else rng.choice(("adobe", "piedra"))
					mapa.edificios.append(Edificio(eid, nombre, x0, y0, x1, y1, z, plantas, mat, puertas, escalera, tipo))
					eid += 1
					hechas += 1
			mapa.zonas.append(Zona(t["nombre"], cx, cy, t["radio"], "puerto" if self.bioma == "puerto" else "ruinas" if self.paisaje == "ruinas" else "pueblo"))
		# Edificios de las bases: barracones y hangares.
		for eq, b in self.base.items():
			if eq == "A" and self.naval_A:
				continue
			bx, by = b["pos"]
			for k, (dx, dy, tipo) in enumerate(((-30, 0, "barracón"), (30, 0, "puesto de mando"))):
				x, y = bx + dx, by + dy
				z = mapa.altura(x, y)
				puerta = (x, y - 5) if eq == "A" else (x, y + 5)
				mapa.edificios.append(Edificio(eid, tr("{tipo} de la base").format(tipo=tr(tipo).capitalize()), x - 6, y - 5, x + 6, y + 5, z, 1,
											   "hormigon", [puerta], (x - 4.5, y - 3.5), tipo))
				eid += 1
		# Búnkeres y faros en la costa, junto a las banderas.
		if self.bioma in ("costa", "islas", "puerto"):
			for b in self.flags:
				if "Faro" in b["nombre"] or "Búnker" in b["nombre"] or "Bunker" in b["nombre"]:
					x, y = b["pos"][0] + 20, b["pos"][1] + 5
					z = mapa.altura(x, y)
					plantas = 4 if "Faro" in b["nombre"] else 1
					mapa.edificios.append(Edificio(eid, b["nombre"], x - 4, y - 4, x + 4, y + 4, z, plantas, "hormigon", [(x - 4, y)], (x + 2.5, y + 2.5), "torre"))
					eid += 1
		for e in mapa.edificios:
			self.ocupado.append((*e.centro(), max(e.x1 - e.x0, e.y1 - e.y0) * 0.7))

	def caminos(self, h: np.ndarray, sup: np.ndarray) -> None:
		"""Caminos de tierra entre las bases, las banderas y los pueblos; calles empedradas en los pueblos."""
		puntos = [b["pos"] for eq, b in self.base.items() if not (eq == "A" and self.naval_A)] + [b["pos"] for b in self.flags]
		if not puntos:
			return
		# Árbol de expansión mínima, para que todo esté conectado sin caminos de más.
		conectados = [puntos[0]]
		resto = puntos[1:]
		self.tramos = []
		while resto:
			mejor = min(((a, b) for a in conectados for b in resto), key=lambda ab: math.dist(ab[0], ab[1]))
			self.tramos.append(mejor)
			conectados.append(mejor[1])
			resto.remove(mejor[1])
		X, Y = self._xy()
		for a, b in self.tramos:
			ax, ay = a
			bx, by = b
			vx, vy = bx - ax, by - ay
			l2 = vx * vx + vy * vy or 1
			t = np.clip(((X - ax) * vx + (Y - ay) * vy) / l2, 0, 1)
			d = np.hypot(X - (ax + t * vx), Y - (ay + t * vy))
			camino = (d < 4.5) & (h > 0.2)
			sup[camino] = 4
			# Puente: el camino que cruza el río o un brazo de mar poco profundo se rellena.
			puente = (d < 4.5) & (h <= 0.2) & (h > -3)
			h[puente] = 0.6
			sup[puente] = 7
		for t in self.towns:
			cx, cy = t["pos"]
			calle = ((np.abs(X - cx) < 5) & (np.abs(Y - cy) < 65)) | ((np.abs(Y - cy) < 5) & (np.abs(X - cx) < 65))
			sup[calle & (h > 0.2)] = 5 if self.paisaje != "ruinas" else 12


	def superficies(self, h: np.ndarray) -> np.ndarray:
		rng = self.rng
		sup = np.zeros_like(h, dtype=np.int64)
		ruido = _ruido(rng, self.n, 9)
		if self.bioma == "desierto":
			sup[:] = 2
			sup[(ruido > 0.45)] = 3
			sup[(ruido < -0.5)] = 1
		else:
			sup[:] = 0
			sup[ruido > 0.55] = 1
			sup[h > 30] = 3
			sup[(h < 2.5) & (h >= -0.5)] = 2            # playas y orillas de arena
		if self.paisaje == "nieve":
			sup[(sup == 0) | (sup == 1) | ((sup == 2) & (h > 1.5))] = 10
		elif self.paisaje == "selva":
			sup[(sup == 1) | ((sup == 0) & (ruido < -0.2))] = 11
		elif self.paisaje == "volcan":
			sup[(sup == 0) | (sup == 1) | (sup == 2)] = 13
			sup[(h > 25)] = 3
		elif self.paisaje == "ruinas":
			sup[(sup == 0) & (ruido > 0.1)] = 1
		elif self.paisaje == "estepa":
			sup[sup == 1] = 0
		sup[h < NIVEL_MAR - 0.3] = 6
		for r in getattr(self, "runways", []):
			X, Y = self._xy()
			sup[(np.abs(X - r["x"]) < 12) & (Y > r["y0"]) & (Y < r["y0"] + r["largo"])] = 9
		for eq, b in self.base.items():
			if eq == "A" and self.naval_A:
				continue
			X, Y = self._xy()
			sup[np.hypot(X - b["pos"][0], Y - b["pos"][1]) < 40] = 9
		return sup

	def vegetacion(self, mapa: Mapa) -> None:
		rng = self.rng
		dens = float(self.f.get("vegetacion", 0.5))
		T = self.T
		bosque = _ruido(rng, 64, 5)
		cantidad = int(dens * T * T / 2500)
		tipo = {"campo": "arbol", "desierto": "roca", "costa": "arbol", "islas": "palmera", "puerto": "arbol"}[self.bioma]
		tipo = {"nieve": "abeto", "selva": "selva", "volcan": "roca", "tropical": "palmera", "montana": "montana",
				"ruinas": "ruinas", "estepa": "arbol"}.get(self.paisaje, tipo)
		if self.paisaje == "selva":
			cantidad = int(cantidad * 1.8)
		elif self.paisaje == "estepa":
			cantidad = int(cantidad * 0.25)
		elif self.paisaje == "ruinas":
			cantidad = int(cantidad * 0.5)
		umbral = {"roca": 0.3, "selva": -0.25, "ruinas": -0.3}.get(tipo, 0.1)
		for _ in range(cantidad):
			x, y = rng.uniform(10, T - 10), rng.uniform(10, T - 10)
			if bosque[int(y / T * 63), int(x / T * 63)] < umbral:
				continue
			hz = mapa.altura(x, y)
			if hz < 1.2 or not self._libre(x, y, 4) or mapa.superficie_terreno(x, y) in (4, 5, 9):
				continue
			if any(math.hypot(x - px, y - py) < pr for px, py, pr in getattr(self, "pasillos", ())):
				continue                                     # 1.4.11: el pasillo de aproximación de una pista, sin árboles
			t = tipo
			if t == "selva":
				t = rng.choice(("arbol", "arbol", "palmera", "bambu"))
			elif t == "montana":
				t = "roca" if hz > 30 or rng.random() < 0.4 else rng.choice(("arbol", "abeto"))
			elif t == "ruinas":
				t = rng.choice(("escombros", "escombros", "crater", "arbol"))
			if t == "roca":
				mapa.obstaculos.append(Obstaculo(x, y, rng.uniform(0.8, 2.5), rng.uniform(1, 3), "roca", hz, "piedra"))
			elif t == "escombros":
				mapa.obstaculos.append(Obstaculo(x, y, rng.uniform(1.0, 2.2), rng.uniform(0.8, 2.0), "escombros", hz, "piedra"))
			elif t == "crater":
				mapa.obstaculos.append(Obstaculo(x, y, rng.uniform(1.5, 3.0), 0.4, "crater", hz - 1.0, "tierra"))
			else:
				mapa.obstaculos.append(Obstaculo(x, y, {"arbol": 0.45, "abeto": 0.4, "bambu": 0.6}.get(t, 0.3), rng.uniform(6, 14), t, hz, "madera"))
		if self.paisaje == "bocage":
			self._setos(mapa)
		if self.paisaje == "ruinas":
			# Cascotes en las calles y cráteres de bombas entre las casas.
			for town in self.towns:
				cx, cy = town["pos"]
				for _ in range(18):
					x, y = cx + rng.uniform(-70, 70), cy + rng.uniform(-70, 70)
					if mapa.edificio_en(x, y) is None and mapa.altura(x, y) > 1.0 and all(math.hypot(x - b["pos"][0], y - b["pos"][1]) > 16 for b in self.flags):
						tipo_r = "escombros" if rng.random() < 0.6 else "crater"
						mapa.obstaculos.append(Obstaculo(x, y, rng.uniform(1.0, 2.0), 1.5 if tipo_r == "escombros" else 0.4, tipo_r, mapa.altura(x, y), "piedra"))
		# Zonas de bosque, con su ambiente.
		for _ in range(6):
			x, y = rng.uniform(0.1, 0.9) * T, rng.uniform(0.1, 0.9) * T
			if bosque[int(y / T * 63), int(x / T * 63)] > 0.35 and mapa.altura(x, y) > 2:
				nombre = {"arbol": tr("el bosque"), "palmera": tr("el palmeral"), "roca": tr("el pedregal"), "abeto": tr("el bosque nevado"),
						  "selva": tr("la selva"), "montana": tr("el bosque de la ladera"), "ruinas": tr("el parque en ruinas")}[tipo]
				amb = {"roca": "desierto" if self.paisaje != "volcan" else "volcan", "abeto": "nieve", "selva": "selva", "ruinas": "ruinas"}.get(tipo, "bosque")
				mapa.zonas.append(Zona(nombre.capitalize(), x, y, 60, amb))
		if getattr(self, "volcan", None):
			vx, vy = self.volcan
			mapa.zonas.append(Zona(tr(self.f.get("nombre_volcan")) if self.f.get("nombre_volcan") else tr("El volcán"), vx, vy, 0.12 * T, "montana"))

	def _setos(self, mapa: Mapa) -> None:
		"""El bocage normando: campos pequeños cercados por setos altos y espesos sobre taludes, con portillos."""
		rng, T = self.rng, self.T
		paso = 85.0
		for eje in (0, 1):
			k = paso * rng.uniform(0.4, 0.9)
			while k < T - 30:
				t = 20.0
				while t < T - 20:
					largo = rng.uniform(35, 75)
					fin = min(T - 20, t + largo)
					s = t
					while s < fin:
						x, y = (s, k) if eje == 0 else (k, s)
						x += rng.uniform(-0.8, 0.8)
						y += rng.uniform(-0.8, 0.8)
						hz = mapa.altura(x, y)
						if hz > 1.2 and self._libre(x, y, 2) and mapa.superficie_terreno(x, y) not in (4, 5, 9) and mapa.edificio_en(x, y) is None:
							mapa.obstaculos.append(Obstaculo(x, y, 1.6, rng.uniform(2.6, 3.6), "seto", hz, "madera"))
						s += 3.0
					t = fin + rng.uniform(8, 18)               # el portillo del campo
				k += paso * rng.uniform(0.7, 1.3)

	def fortificaciones(self, mapa: Mapa) -> None:
		rng = self.rng
		for b in self.flags:
			x, y = b["pos"]
			z = mapa.altura(x, y)
			for k in range(rng.randint(3, 5)):
				a = rng.uniform(0, math.tau)
				r = b["radio"] + rng.uniform(2, 8)
				ox, oy = x + math.cos(a) * r, y + math.sin(a) * r
				if mapa.edificio_en(ox, oy) is None:
					mapa.obstaculos.append(Obstaculo(ox, oy, 1.2, 1.1, "sacos", mapa.altura(ox, oy), "tierra"))
		if self.bioma in ("costa", "islas"):
			T = self.T
			for _ in range(int(T / 25)):
				x, y = rng.uniform(0.1, 0.9) * T, rng.uniform(0.1, 0.9) * T
				hz = mapa.altura(x, y)
				if -0.6 < hz < 1.2 and self._libre(x, y, 3):
					mapa.obstaculos.append(Obstaculo(x, y, 0.8, 1.6, "erizo", hz, "metal"))

	def zonas(self, mapa: Mapa) -> None:
		for b in self.flags:
			mapa.zonas.append(Zona(b["nombre"], b["pos"][0], b["pos"][1], 40, self._ambiente_de(mapa, *b["pos"])))
		for eq, b in self.base.items():
			mapa.zonas.append(Zona(b["nombre"], b["pos"][0], b["pos"][1], 70, "base"))
		for r in getattr(self, "runways", []):
			mapa.zonas.append(Zona(r["nombre"], r["x"], r["y0"] + r["largo"] / 2, r["largo"] / 2, "aerodromo"))
		if self.bioma in ("costa", "islas", "puerto"):
			# Las playas: puntos de tierra baja junto al agua.
			T = self.T
			vistas = 0
			for i in range(24):
				x = T * (0.08 + 0.84 * i / 23)
				for j in range(int(T / 8)):
					y = j * 8.0
					if self.bioma == "puerto":
						x, y = y, x
					if 0.0 < mapa.altura(x, y) < 1.5:
						if all(math.hypot(z.x - x, z.y - y) > 120 for z in mapa.zonas if z.ambiente == "playa"):
							nombre = tr("La playa") if vistas == 0 else tr("La playa {n}").format(n=vistas + 1)
							mapa.zonas.append(Zona(nombre, x, y, 55, "playa"))
							vistas += 1
						break
		for m in getattr(self, "muelles", []):
			mapa.zonas.append(Zona(m.nombre, (m.x0 + m.x1) / 2, (m.y0 + m.y1) / 2, 40, "puerto"))

	def _ambiente_de(self, mapa, x, y) -> str:
		if mapa.edificio_en(x, y):
			return "pueblo"
		for t in self.towns:
			if math.hypot(t["pos"][0] - x, t["pos"][1] - y) < t["radio"]:
				return "ruinas" if self.paisaje == "ruinas" else "pueblo" if self.bioma != "puerto" else "puerto"
		if self.paisaje in ("nieve", "selva", "ruinas", "montana", "volcan"):
			return self.paisaje
		return {"campo": "campo", "desierto": "desierto", "costa": "costa", "islas": "costa", "puerto": "puerto"}[self.bioma]

	def apariciones(self, mapa: Mapa) -> None:
		rng = self.rng
		for eq, b in self.base.items():
			x, y = b["pos"]
			pts = []
			if eq == "A" and self.naval_A:
				cub = self.cubierta
				for i in range(10):
					px = rng.uniform(cub.x0 + 3, cub.x1 - 3)
					py = rng.uniform(cub.y0 + 10, cub.y1 - 60)
					pts.append([px, py, cub.alto])
			else:
				for i in range(12):
					a = math.tau * i / 12
					px, py = x + math.cos(a) * 12, y + math.sin(a) * 12
					suelo, _ = mapa.suelo(px, py)
					if mapa.edificio_en(px, py) is None:
						pts.append([px, py, suelo])
			b["apariciones"] = pts
		mapa.bases = self.base

	def armada(self, mapa: Mapa) -> None:
		"""El portaaviones fondeado: su cubierta es una plataforma real y su pista sirve para despegar y aterrizar."""
		self.cubierta = None
		if not self.naval_A:
			return
		x, y = self.base["A"]["pos"]
		cub = Plataforma(tr("Cubierta del portaaviones"), x - 15, y - 100, x + 15, y + 100, 18.0, 8, grosor=18.0)
		mapa.plataformas.append(cub)
		self.cubierta = cub
		self.runways.append({"nombre": tr("Pista del portaaviones"), "equipo": "A", "inicio": [x + 6, y - 92, 18.0], "rumbo": 0.0, "largo": 190,
							 "x": x + 6, "y0": y - 100, "cubierta": True})
		mapa.vehiculos.append({"tipo": "portaaviones", "equipo": "A", "pos": [x, y, 0.0], "rumbo": 0.0})

	def vehiculos(self, mapa: Mapa) -> None:
		f = self.f
		if isinstance(f.get("vehiculos"), list):
			mapa.vehiculos.extend(f["vehiculos"])
			return
		T = self.T
		aviacion, armada, blindados = f.get("aviacion", True), f.get("armada", False), f.get("blindados", True)

		def poner(tipo, eq, x, y, rumbo, z=None):
			if z is None:
				z, _ = mapa.suelo(x, y)
			mapa.vehiculos.append({"tipo": tipo, "equipo": eq, "pos": [x, y, z], "rumbo": rumbo})

		for eq in ("A", "B"):
			b = self.base[eq]
			bx, by = b["pos"]
			rumbo = 0.0 if eq == "A" else 180.0
			sgn = 1 if eq == "A" else -1
			if eq == "A" and self.naval_A:
				cub = self.cubierta
				if aviacion:
					# Dos calles libres hacia proa: la de la pista (derecha) y una paralela (izquierda).
					poner("caza", eq, bx + 6, cub.y0 + 45, 0.0, cub.alto)
					poner("bombardero", eq, bx + 6, cub.y0 + 12, 0.0, cub.alto)
					poner("caza", eq, bx - 8, cub.y0 + 30, 0.0, cub.alto)
				if f.get("helicopteros"):
					poner("helicoptero", eq, bx - 6, cub.y1 - 45, 0.0, cub.alto)
				poner("antiaereo", eq, cub.x1 - 1, cub.y1 - 20, 90.0, cub.alto)
				poner("antiaereo", eq, cub.x0 + 1, cub.y1 - 30, 270.0, cub.alto)
				for k in range(3):
					poner("lancha", eq, bx - 14 + k * 14, by + 100 + 16, 0.0, 0.0)
				poner("destructor", eq, bx + 70, by + 30, 0.0, 0.0)
				if self.f.get("submarinos", True):
					poner("submarino", eq, bx + 110, by + 30, 0.0, 0.0)   # 1.4.11: solo los ejércitos que lo tienen
				continue
			if blindados:
				poner("jeep", eq, bx - 15, by + sgn * 22, rumbo)
				poner("jeep", eq, bx + 15, by + sgn * 22, rumbo)
				poner("moto", eq, bx, by + sgn * 30, rumbo)     # 1.4.11: solo la tienen algunos ejércitos (la R75 alemana)
				poner("blindado", eq, bx - 20, by - sgn * 18, rumbo)
				ntanques = 3 if self.bioma == "desierto" else 2 if self.bioma != "islas" else 1
				for k in range(ntanques):
					poner("tanque", eq, bx + 20 + k * 12, by - sgn * 18, rumbo)
			poner("antiaereo", eq, bx - 35, by - sgn * 30, rumbo)
			if aviacion:
				poner("antiaereo_ligero", eq, bx - 55, by - sgn * 8, rumbo)   # 1.4.11: la M45 cuádruple o la MG 42 antiaérea
			poner("artilleria", eq, bx + 35, by - sgn * 30, rumbo)
			if f.get("helicopteros"):
				# Helipuerto junto a la base: dos de transporte y uno de ataque (los ejércitos sin helicópteros no los ponen).
				for k, tipo in enumerate(("helicoptero", "helicoptero", "helicoptero_ataque")):
					poner(tipo, eq, bx - 30 + k * 22, by + sgn * 42, rumbo)

			if aviacion:
				for r in self.runways:
					if r["equipo"] == eq and not r.get("cubierta"):
						ix, iy, iz = r["inicio"]
						poner("caza", eq, ix, iy, r["rumbo"], iz)
						poner("bombardero", eq, ix - 14, iy + (12 if eq == "A" else -12), r["rumbo"], iz)
						# 1.4.8: escuadrillas: aviones de más en la calle derecha de la pista (la explanada allanada mide 44 m),
						# uno detrás de otro: cada uno despega por su calle sin cruzarse con el de la calle central.
						extra = (f.get("escuadrillas") or {}).get(eq) or {}
						avance = 1 if eq == "A" else -1
						k = 0
						for tipo in ("caza", "bombardero"):
							for _ in range(min(6, int(extra.get(tipo, 0) or 0))):
								k += 1
								poner(tipo, eq, ix + 16, iy + avance * 30 * (k - 1), r["rumbo"], iz)
			if armada or self.bioma in ("puerto", "islas"):
				agua = self._agua_cerca(mapa, bx, by)
				if agua:
					ax, ay = agua
					poner("lancha", eq, ax, ay, rumbo, 0.0)
					agua2 = self._agua_cerca(mapa, ax + 40, ay, profundo=5)
					if agua2 and self.bioma != "costa":
						poner("destructor", eq, agua2[0], agua2[1], rumbo, 0.0)
						# 1.4.11: el submarino, más adentro, en agua de al menos 14 metros (solo los ejércitos que lo tienen).
						agua3 = self._agua_cerca(mapa, agua2[0] + 45, agua2[1], profundo=14)
						if agua3 and self.f.get("submarinos", True):      # «submarinos»: false en las batallas de río
							poner("submarino", eq, agua3[0], agua3[1], rumbo, 0.0)
		# En las banderas: un jeep o un nido de ametralladora para quien la tenga.
		for i, b in enumerate(self.flags):
			x, y = b["pos"]
			if blindados and i % 2 == 0 and self.bioma != "islas":
				poner("jeep", "bandera", x + 12, y + 12, 0.0)
			else:
				poner("ametralladora_fija", "bandera", x - 10, y + 6, 0.0)

	def _agua_cerca(self, mapa: Mapa, x: float, y: float, profundo: float = 2.0):
		mejor = None
		for r in range(20, int(self.T), 20):
			for k in range(16):
				a = math.tau * k / 16
				px, py = x + math.cos(a) * r, y + math.sin(a) * r
				if mapa.dentro_mapa(px, py, 30) and mapa.profundidad(px, py) > profundo and all(
						mapa.profundidad(px + dx, py + dy) > profundo * 0.7 for dx, dy in ((15, 0), (-15, 0), (0, 15), (0, -15))):
					return (px, py)
		return mejor

	# ------------------------------------------------------------------ todo
	def construir(self) -> Mapa:
		h = self.relieve()
		self.bases(h)
		self.banderas(h)
		self.agua_extra(h)
		self.pistas(h)
		self.puerto(h)
		self.pueblos(h)
		for t in self.towns:
			self._aplanar(h, t["pos"][0], t["pos"][1], 60)
		self.pasillos_pistas(h)
		sup = self.superficies(h)
		self.caminos(h, sup)
		mapa = Mapa(self.f, self.T, CELDA, [round(float(v), 2) for v in h.ravel()], [int(v) for v in sup.ravel()])
		mapa.equipos = {k: dict(v) for k, v in self.f.get("equipos", {}).items()}
		mapa.plataformas.extend(self.muelles)
		mapa.indexar()
		self.armada(mapa)
		self.edificios(mapa)
		mapa.indexar()
		self.vegetacion(mapa)
		self.fortificaciones(mapa)
		mapa.indexar()
		self.zonas(mapa)
		self._zonas_de_ficha(mapa)
		self.apariciones(mapa)

		mapa.banderas = self.flags
		mapa.pistas = self.runways
		self.vehiculos(mapa)
		mapa.towns = self.towns
		self.frente(mapa)
		return mapa

	# ------------------------------------------------------------------ 1.4.0: mando, logística, destrucción y secretos
	def _sitio_libre(self, mapa: Mapa, x: float, y: float, r: float = 3.0) -> bool:
		return (mapa.dentro_mapa(x, y, 25) and not mapa.es_agua(x, y) and mapa.altura(x, y) > 0.5 and mapa.edificio_en(x, y) is None
				and mapa.choque_obstaculo(x, y, mapa.altura(x, y), r) is None and mapa.plataforma_en(x, y) is None)

	def frente(self, mapa: Mapa) -> None:
		"""Puntos fijos de construcción, puestos avanzados para los camiones, paredes y muros destructibles y secretos.

		Con su propio azar (no cambia nada de lo anterior del mapa). La ficha puede darlos hechos («obras», «puestos»,
		«destructibles», «secretos» con «pos») o pedir que no haya logística («logistica»: false)."""
		f = self.f
		rng = random.Random(int(f.get("semilla", 1)) * 104729 + 1944)
		banderas = mapa.banderas
		tipos = ("sacos", "alambrada", "nido", "bunker")
		nombres_obra = {"sacos": tr("Sacos terreros"), "alambrada": tr("Alambrada"), "nido": tr("Nido de ametralladora"), "bunker": tr("Búnker")}
		if isinstance(f.get("tipos_obra"), list) and f["tipos_obra"]:
			# 1.4.0, para los mods: las obras de la época del mapa (tipos de logistica.json, también los de los mods).
			try:
				from ..simulacion.frente import ajustes
				todos = ajustes("logistica").get("obras", {}).get("tipos", {})
			except Exception:
				todos = {}
			elegidos = tuple(t for t in f["tipos_obra"] if t in nombres_obra or t in todos)
			if elegidos:
				tipos = elegidos
				for t in tipos:
					nombres_obra.setdefault(t, tr(str(todos.get(t, {}).get("nombre") or t)))
		# Obras: dos o tres puntos alrededor de cada bandera, a las afueras, mirando a las dos bases.
		if isinstance(f.get("obras"), list):
			mapa.obras = [dict(o, id=o.get("id", f"o{i}")) for i, o in enumerate(f["obras"]) if o.get("pos")]
		elif f.get("logistica", True):
			n = 0
			for b in banderas:
				bx, by = b["pos"][:2]
				hechas = 0
				for intento in range(14):
					if hechas >= 3:
						break
					a = rng.uniform(0, math.tau)
					r = float(b.get("radio", 14)) + rng.uniform(6, 16)
					x, y = bx + math.cos(a) * r, by + math.sin(a) * r
					if not self._sitio_libre(mapa, x, y) or any(math.hypot(x - o["pos"][0], y - o["pos"][1]) < 12 for o in mapa.obras):
						continue
					tipo = tipos[(n + hechas) % len(tipos)]
					mapa.obras.append({"id": f"o{len(mapa.obras)}", "tipo": tipo, "pos": [round(x, 1), round(y, 1), round(mapa.altura(x, y), 2)],
									   "nombre": tr("{obra} de {lugar}").format(obra=nombres_obra[tipo], lugar=b["nombre"])})
					hechas += 1
				n += 1
		# Puestos avanzados: entre cada base y su primera bandera y entre banderas seguidas.
		if isinstance(f.get("puestos"), list):
			mapa.puestos = [dict(o, id=o.get("id", f"p{i}")) for i, o in enumerate(f["puestos"]) if o.get("pos")]
		elif f.get("logistica", True) and banderas:
			orden = sorted(banderas, key=lambda b: b["pos"][1])
			pares = []
			for eq in ("A", "B"):
				base = mapa.bases.get(eq)
				if base:
					cerca = min(orden, key=lambda b: math.hypot(b["pos"][0] - base["pos"][0], b["pos"][1] - base["pos"][1]))
					pares.append((base["pos"], cerca["pos"], cerca["nombre"]))
			for a, b in zip(orden, orden[1:]):
				pares.append((a["pos"], b["pos"], b["nombre"]))
			for p0, p1, nombre in pares:
				if len(mapa.puestos) >= 5:
					break
				for intento in range(10):
					t = 0.5 + rng.uniform(-0.12, 0.12)
					x = p0[0] + (p1[0] - p0[0]) * t + rng.uniform(-25, 25)
					y = p0[1] + (p1[1] - p0[1]) * t + rng.uniform(-25, 25)
					if self._sitio_libre(mapa, x, y, 5) and not any(math.hypot(x - q["pos"][0], y - q["pos"][1]) < 80 for q in mapa.puestos) \
							and not any(math.hypot(x - bb["pos"][0], y - bb["pos"][1]) < float(bb.get("radio", 14)) + 15 for bb in banderas):
						mapa.puestos.append({"id": f"p{len(mapa.puestos)}", "nombre": tr("Puesto avanzado camino de {lugar}").format(lugar=nombre),
											 "pos": [round(x, 1), round(y, 1), round(mapa.altura(x, y), 2)]})
						break
		# Destrucción predecible: la pared de la casa más cercana a cada bandera que da a la bandera, y un muro de sacos.
		if isinstance(f.get("destructibles"), list):
			mapa.destructibles = [dict(d, id=d.get("id", f"d{i}")) for i, d in enumerate(f["destructibles"]) if d.get("pos")]
		elif f.get("destruccion", True):
			lados = {"norte": tr("norte"), "sur": tr("sur"), "este": tr("este"), "oeste": tr("oeste")}
			usados = set()
			for b in banderas:
				bx, by = b["pos"][:2]
				casas = [e for e in mapa.edificios if e.id not in usados and e.tipo not in ("barracón", "puesto de mando")
						 and math.hypot(e.centro()[0] - bx, e.centro()[1] - by) < 80]
				if casas:
					e = min(casas, key=lambda e: math.hypot(e.centro()[0] - bx, e.centro()[1] - by))
					usados.add(e.id)
					cx, cy = e.centro()
					dx, dy = bx - cx, by - cy
					if abs(dx) > abs(dy):
						lado, px, py = ("este", e.x1, cy) if dx > 0 else ("oeste", e.x0, cy)
					else:
						lado, px, py = ("norte", cx, e.y1) if dy > 0 else ("sur", cx, e.y0)
					if any(math.hypot(px - q[0], py - q[1]) < 2.5 for q in e.puertas):
						py = py + (2.6 if lado in ("este", "oeste") else 0)
						px = px + (2.6 if lado in ("norte", "sur") else 0)
					mapa.destructibles.append({"id": f"d{len(mapa.destructibles)}", "tipo": "pared", "edificio": e.id, "lado": lado,
											   "pos": [round(px, 2), round(py, 2), round(e.z, 2)], "vida": 260.0,
											   "nombre": tr("la pared {lado} de {edificio}").format(lado=lados[lado], edificio=e.nombre)})
				sacos = [o for o in mapa.obstaculos if o.tipo in ("sacos", "muro") and not o.ident and math.hypot(o.x - bx, o.y - by) < 40]
				if sacos:
					o = sacos[0]
					o.ident = f"d{len(mapa.destructibles)}"
					mapa.destructibles.append({"id": o.ident, "tipo": "muro", "pos": [round(o.x, 2), round(o.y, 2), round(o.z, 2)], "vida": 140.0,
											   "nombre": tr("el parapeto de sacos de {lugar}").format(lugar=b["nombre"])})
		# Secretos: los de la ficha (lugares históricos junto a una bandera) y un documento de inteligencia en un edificio.
		secretos = list(f.get("secretos") or [])
		if not any(x.get("tipo") == "documento" for x in secretos) and f.get("documentos", True):
			secretos.append({"tipo": "documento", "nombre": tr("Documentos de inteligencia"),
							 "texto": tr("Planos de las defensas enemigas: tu equipo ya sabe dónde se esconden sus nidos de ametralladora.")})
		for i, sec in enumerate(secretos):
			pos = sec.get("pos")
			if not pos:
				if sec.get("tipo") == "documento":
					casas = [e for e in mapa.edificios if e.tipo not in ("barracón", "puesto de mando", "torre")] or mapa.edificios
					if casas:
						e = casas[rng.randrange(len(casas))]
						pos = [round(e.escalera[0] + 1.0, 1), round(e.escalera[1] + 1.0, 1), round(e.z, 2)]
				else:
					cerca = next((b for b in banderas if b["nombre"] in (sec.get("cerca"), tr(sec.get("cerca") or ""))), None) or (banderas[i % len(banderas)] if banderas else None)
					if cerca is not None:
						for intento in range(12):
							a = rng.uniform(0, math.tau)
							r = rng.uniform(20, 45)
							x, y = cerca["pos"][0] + math.cos(a) * r, cerca["pos"][1] + math.sin(a) * r
							if self._sitio_libre(mapa, x, y, 1.0):
								pos = [round(x, 1), round(y, 1), round(mapa.altura(x, y), 2)]
								break
			if pos:
				nuevo = {"id": sec.get("id", f"s{i}"), "tipo": sec.get("tipo", "lugar"), "nombre": tr(sec.get("nombre", "")),
						 "texto": tr(sec.get("texto", "")), "pos": list(pos)}
				if sec.get("sonido"):            # 1.4.8: un secreto que se oye de cerca (el oso Wojtek en Monte Cassino)
					nuevo["sonido"] = str(sec["sonido"])
				mapa.secretos.append(nuevo)


def _zonas_de_ficha(self, mapa) -> None:
	"""1.4.0: zonas con nombre y descripción escritas en la ficha (campo «zonas»: nombre, x, y, radio, descripcion y,
	opcional, ambiente). Sin x ni y, solo se pone la descripción a las zonas generadas que se llaman así (una bandera y el
	pueblo del mismo nombre, por ejemplo)."""
	from ..nucleo.i18n import tr as _tr
	for z in self.f.get("zonas", []) or []:
		try:
			nombre = _tr(str(z["nombre"]))
			desc = _tr(str(z.get("descripcion", "")))
			iguales = [x for x in mapa.zonas if x.nombre == nombre]
			if iguales and "x" not in z:
				for x in iguales:
					x.descripcion = desc
				continue
			mapa.zonas.append(Zona(nombre, float(z["x"]), float(z["y"]), float(z.get("radio", 50)), str(z.get("ambiente", "campo")), desc))
		except (KeyError, TypeError, ValueError):
			continue


_Generador._zonas_de_ficha = _zonas_de_ficha


def generar(ficha: dict) -> Mapa:

	return _Generador(ficha).construir()



def validar_ficha(ficha: dict) -> list[str]:
	"""Errores legibles de una ficha (vacía si está bien)."""
	errores = []
	if ficha.get("bioma", "campo") not in BIOMAS:
		errores.append(tr("El bioma «{b}» no existe.").format(b=ficha.get("bioma")))
	if ficha.get("paisaje", "") not in PAISAJES:
		errores.append(tr("El paisaje «{p}» no existe.").format(p=ficha.get("paisaje")))
	t = ficha.get("tamano", 1000)
	if not isinstance(t, (int, float)) or not 500 <= t <= 4000:
		errores.append(tr("El tamaño debe estar entre 500 y 4000 metros."))
	nb = ficha.get("num_banderas", 5)
	if not isinstance(nb, int) or not 1 <= nb <= 10:
		errores.append(tr("Debe haber entre 1 y 10 banderas."))
	if not str(ficha.get("nombre", "")).strip():
		errores.append(tr("El mapa necesita un nombre."))
	return errores


__all__ = ["generar", "ficha_por_defecto", "validar_ficha", "BIOMAS", "PAISAJES", "ALTURA_PLANTA"]

