"""Ayudas de orientación sin visión: frases de dirección y distancia, cuadrícula, escáner tipo bastón y baliza de ruta.

Todo sale de la geometría real del mapa (las mismas consultas que usa la simulación), así que lo que se dice coincide
con lo que pasa al moverse.
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from ..mundo.mapa import SUPERFICIES
from ..nucleo.i18n import tr

LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
NOMBRE_OBSTACULO = {"arbol": "árbol", "palmera": "palmera", "roca": "roca", "sacos": "sacos terreros", "erizo": "erizo antitanque", "muro": "muro",
					"ruina": "ruina", "alambrada": "alambrada", "abeto": "abeto", "seto": "seto", "escombros": "montón de escombros",
					"crater": "cráter", "bambu": "bambú"}



def nombre_obstaculo(tipo: str) -> str:
	return tr(NOMBRE_OBSTACULO.get(tipo, tipo))


def cuadricula(x: float, y: float) -> str:
	"""Columnas con letras de oeste a este y filas con números de sur a norte, cada 100 metros."""
	col = LETRAS[min(25, max(0, int(x // 100)))]
	fila = int(y // 100) + 1
	return f"{col}{fila}"


def relativa(yo, rumbo: float, pos, con_altura: bool = True) -> str:
	"""«a las 3, 40 metros, 6 metros más arriba»."""
	d = math.hypot(pos[0] - yo[0], pos[1] - yo[1])
	if d < 1.5:
		txt = tr("aquí mismo")
	else:
		rumbo_abs = geo.rumbo_hacia(yo[0], yo[1], pos[0], pos[1])
		rel = geo.dif_angulo(rumbo, rumbo_abs)
		formato = geo.UNIDADES.get("direccion", "reloj")
		if formato == "lados":
			txt = f"{lado_de(rel)}, {geo.metros(d)}"
		elif formato == "grados":
			txt = tr("{g} grados a la {l}, {d}").format(g=int(abs(round(rel))), l=tr("derecha") if rel >= 0 else tr("izquierda"), d=geo.metros(d)) \
				if abs(rel) > 3 else tr("de frente, {d}").format(d=geo.metros(d))
		elif formato == "cardinal":
			txt = tr("al {c}, {d}").format(c=geo.punto_cardinal(rumbo_abs), d=geo.metros(d))
		else:
			txt = tr("a las {h}, {d}").format(h=geo.reloj(rel), d=geo.metros(d))
	if con_altura and len(pos) > 2 and len(yo) > 2:
		dz = pos[2] - yo[2]
		if dz > 3:
			txt += ", " + tr("{d} más arriba").format(d=geo.metros(dz))
		elif dz < -3:
			txt += ", " + tr("{d} más abajo").format(d=geo.metros(-dz))
	return txt


def lado_de(rel: float) -> str:
	"""«delante a la derecha», «detrás», «a la izquierda»... (formato de dirección «lados»)."""
	a = rel % 360
	nombres = [tr("delante"), tr("delante a la derecha"), tr("a la derecha"), tr("detrás a la derecha"), tr("detrás"),
			   tr("detrás a la izquierda"), tr("a la izquierda"), tr("delante a la izquierda")]
	return nombres[int((a + 22.5) // 45) % 8]


def absoluta(yo, pos) -> str:

	d = math.hypot(pos[0] - yo[0], pos[1] - yo[1])
	return tr("al {c}, {d}").format(c=geo.punto_cardinal(geo.rumbo_hacia(yo[0], yo[1], pos[0], pos[1])), d=geo.metros(d))


def nombre_superficie(codigo: int) -> str:
	return tr(SUPERFICIES.get(codigo, ("tierra", "tierra"))[1])


def clave_pasos(codigo: int) -> str:
	return "paso_" + SUPERFICIES.get(codigo, ("tierra", ""))[0].replace("piedra", "piedra")


def donde(mapa, pos, rumbo: float) -> str:
	x, y, z = pos
	partes = [mapa.nombre_lugar(x, y), tr("cuadrícula {c}").format(c=cuadricula(x, y))]
	e = mapa.edificio_en(x, y)
	if e is not None and z < e.techo - 0.3:
		planta = e.planta_de(z)
		partes.append(tr("dentro de {n}, planta {p} de {t}").format(n=e.nombre, p=planta, t=e.plantas - 1) if e.plantas > 1 else tr("dentro de {n}").format(n=e.nombre))
	elif e is not None:
		partes.append(tr("en el tejado de {n}").format(n=e.nombre))
	else:
		suelo, sup = mapa.suelo(x, y, z + 0.5)
		partes.append(nombre_superficie(sup))
	partes.append(tr("altura {a}").format(a=geo.metros(max(0, z))))
	partes.append(tr("mirando al {c}").format(c=geo.punto_cardinal(rumbo)))
	return ", ".join(partes) + "."


def escaner(mapa, pos, rumbo: float, alcance: float = 30.0) -> list[str]:
	"""Lo que hay en ocho direcciones a la altura del pecho, y el suelo, las puertas y las escaleras cercanas."""
	x, y, z = pos
	ojo = (x, y, z + 1.2)
	frases = []
	for rel, nombre in ((0, tr("Delante")), (45, tr("Delante a la derecha")), (90, tr("Derecha")), (135, tr("Detrás a la derecha")),
						(180, tr("Detrás")), (225, tr("Detrás a la izquierda")), (270, tr("Izquierda")), (315, tr("Delante a la izquierda"))):
		dx, dy, _ = geo.direccion(rumbo + rel)
		fin = (x + dx * alcance, y + dy * alcance, z + 1.2)
		g = mapa.rayo(ojo, fin, paso=0.8)
		dist_choque = g[0] * alcance if g else None
		que = ""
		if g:
			if g[1] == "edificio":
				dentro = mapa.edificio_en(x, y) is g[2]
				que = tr("pared") if dentro else tr("pared de {n}").format(n=g[2].nombre)
			elif g[1] == "obstaculo":
				que = nombre_obstaculo(g[2].tipo)
			elif g[1] == "agua":
				que = tr("agua")
			else:
				que = tr("pendiente fuerte")
		# Agua y desniveles antes del choque.
		limite = dist_choque if dist_choque is not None else alcance
		extra = ""
		suelo0 = mapa.suelo(x, y, z + 0.5)[0]
		paso = 1.0
		d = paso
		while d <= min(limite, 15):
			px, py = x + dx * d, y + dy * d
			s, sup = mapa.suelo(px, py, z + 0.5)
			if sup == 6 and mapa.profundidad(px, py) > 1.3:
				extra = tr("agua profunda a {d}").format(d=geo.metros(d))
				break
			if suelo0 - s > 2.5:
				extra = tr("desnivel de {h} a {d}").format(h=geo.metros(suelo0 - s), d=geo.metros(d))
				break
			d += paso
		if extra:
			frases.append(f"{nombre}: {extra}")
		elif g:
			frases.append(f"{nombre}: {que} {tr('a')} {geo.metros(dist_choque)}")
		elif rel in (0, 90, 180, 270):
			frases.append(f"{nombre}: {tr('libre')}")
	_, sup = mapa.suelo(x, y, z + 0.5)
	frases.append(tr("Suelo: {s}").format(s=nombre_superficie(sup)))
	for e in mapa.edificios:
		if abs(e.centro()[0] - x) > 40 or abs(e.centro()[1] - y) > 40:
			continue
		for p in e.puertas:
			if math.hypot(p[0] - x, p[1] - y) < 15:
				frases.append(tr("Puerta de {n} {r}").format(n=e.nombre, r=relativa(pos, rumbo, (p[0], p[1], e.z), False)))
		if e.dentro(x, y) and math.hypot(e.escalera[0] - x, e.escalera[1] - y) < 12:
			frases.append(tr("Escalera {r}").format(r=relativa(pos, rumbo, (e.escalera[0], e.escalera[1], z), False)))
	return frases


def proximidad(mapa, pos, rumbo: float) -> str | None:
	"""Para las señales automáticas al andar: «pared», «agua», «caida» o None si delante está despejado."""
	x, y, z = pos
	dx, dy, _ = geo.direccion(rumbo)
	g = mapa.rayo((x, y, z + 1.0), (x + dx * 2.2, y + dy * 2.2, z + 1.0), paso=0.5)
	if g is not None and g[1] in ("edificio", "obstaculo"):
		return "pared"
	suelo0 = mapa.suelo(x, y, z + 0.5)[0]
	for d in (1.5, 3.0):
		px, py = x + dx * d, y + dy * d
		s, sup = mapa.suelo(px, py, z + 0.5)
		if sup == 6 and mapa.profundidad(px, py) > 1.3:
			return "agua"
		if suelo0 - s > 2.5:
			return "caida"
	return None


class Baliza:
	"""La baliza de ruta: suena desde el siguiente punto transitable del camino, no desde el destino en línea recta."""

	def __init__(self, nav, nombre: str, destino, loc: str = "pie", dinamica=None):
		self.nav = nav
		self.nombre = nombre
		self.destino = list(destino) + ([0.0] if len(destino) < 3 else [])
		self.loc = loc
		self.dinamica = dinamica           # función que devuelve la posición actual de un destino que se mueve
		self.ruta: list = []
		self.t_ruta = -99.0
		self.t_ping = 0.0
		self.llegado = False

	def actualizar_destino(self) -> None:
		if self.dinamica is not None:
			p = self.dinamica()
			if p is not None:
				self.destino = list(p)

	def recalcular(self, pos, t: float, loc: str | None = None) -> None:
		if loc is not None:
			self.loc = loc
		self.t_ruta = t
		if self.loc == "aire":
			self.ruta = [tuple(self.destino[:2])]
			return
		r = self.nav.ruta((pos[0], pos[1]), (self.destino[0], self.destino[1]), self.loc, max_nodos=30000)
		self.ruta = r if r else [tuple(self.destino[:2])]

	def siguiente(self, pos, t: float, loc: str) -> tuple:
		"""El punto hacia el que hay que ir ahora (x, y)."""
		if loc != self.loc or t - self.t_ruta > 4.0 or not self.ruta:
			self.recalcular(pos, t, loc)
		margen = 5.0 if loc == "pie" else 18.0
		while len(self.ruta) > 1 and math.hypot(self.ruta[0][0] - pos[0], self.ruta[0][1] - pos[1]) < margen:
			self.ruta.pop(0)
		# Si se ha apartado mucho del camino, recalcular.
		if self.ruta and math.hypot(self.ruta[0][0] - pos[0], self.ruta[0][1] - pos[1]) > 80 and t - self.t_ruta > 1.0:
			self.recalcular(pos, t, loc)
		return self.ruta[0] if self.ruta else tuple(self.destino[:2])

	def restante(self, pos) -> float:
		total = 0.0
		prev = pos
		for p in self.ruta:
			total += math.hypot(p[0] - prev[0], p[1] - prev[1])
			prev = p
		return total


# ------------------------------------------------------------------ conducción (1.4.10)
def vehiculo_delante(vehiculos, mi_vid, pos, rumbo: float, alcance: float = 14.0, cono: float = 30.0, radio_propio: float = 2.0):
	"""El vehículo más cercano que tienes delante, en el cono de la marcha: (distancia al borde, vehículo) o None.
	Los aviones en vuelo no cuentan."""
	mejor = None
	for o in vehiculos or []:
		if o.get("id") == mi_vid or o.get("destruido"):
			continue
		if not o.get("en_suelo", True) and o.get("pos", [0, 0, 0])[2] - pos[2] > 6:
			continue
		d = math.hypot(o["pos"][0] - pos[0], o["pos"][1] - pos[1])
		r = 2.0 + radio_propio
		if d - r > alcance:
			continue
		rel = abs(geo.dif_angulo(rumbo, geo.rumbo_hacia(pos[0], pos[1], o["pos"][0], o["pos"][1])))
		if rel > cono and d > r + 1:
			continue
		borde = max(0.0, d - r)
		if mejor is None or borde < mejor[0]:
			mejor = (borde, o)
	return mejor


def _paso_libre(mapa, x, y, z, dx, dy, largo: float) -> tuple[float, str]:
	"""Hasta dónde se puede conducir en línea recta (metros) y qué lo corta («» si nada)."""
	g = mapa.rayo((x, y, z + 1.0), (x + dx * largo, y + dy * largo, z + 1.0), paso=1.0)
	limite = g[0] * largo if g else largo
	que = ""
	if g:
		que = {"edificio": tr("un edificio"), "agua": tr("agua"), "terreno": tr("una pendiente fuerte")}.get(g[1], "")
		if g[1] == "obstaculo":
			que = nombre_obstaculo(g[2].tipo)
	h0 = mapa.suelo(x, y, z + 0.5)[0]
	d = 4.0
	while d <= limite:
		px, py = x + dx * d, y + dy * d
		h, sup = mapa.suelo(px, py, z + 0.5)
		if sup == 6 and mapa.profundidad(px, py) > 0.8:
			return d, tr("agua")
		if abs(h - h0) / d > 0.6 and abs(h - h0) > 2.5:
			return d, tr("un desnivel")
		d += 2.0
	return limite, que


def camino_vehiculo(mapa, pos, rumbo: float, vehiculos=None, mi_vid=None, mi_equipo: str = "", nombres=None, alcance: float = 60.0) -> list[str]:
	"""Qué hay por delante al conducir: el suelo que pisas, lo que corta el paso, los vehículos atravesados, por dónde
	está libre y el camino más cercano. Para la tecla «camino» (Alt+Q en un vehículo)."""
	x, y, z = pos
	frases = []
	_, sup = mapa.suelo(x, y, z + 0.5)
	frases.append(tr("Vas por {s}").format(s=tr(SUPERFICIES.get(sup, ("", tr("terreno")))[1])))
	dx, dy, _ = geo.direccion(rumbo)
	libre, que = _paso_libre(mapa, x, y, z, dx, dy, alcance)
	if que:
		frases.append(tr("Delante, {q} a {d}").format(q=que, d=geo.metros(libre)))
	else:
		frases.append(tr("Delante, despejado al menos {d}").format(d=geo.metros(alcance)))
	cerca = []
	for o in vehiculos or []:
		if o.get("id") == mi_vid or o.get("destruido") or (not o.get("en_suelo", True) and o["pos"][2] - z > 6):
			continue
		d = math.hypot(o["pos"][0] - x, o["pos"][1] - y)
		rel = geo.dif_angulo(rumbo, geo.rumbo_hacia(x, y, o["pos"][0], o["pos"][1]))
		if d <= alcance and abs(rel) <= 60:
			cerca.append((d, rel, o))
	for d, rel, o in sorted(cerca, key=lambda t: t[0])[:3]:
		nombre = (nombres or {}).get(o.get("tipo"), o.get("tipo", ""))
		bando = tr("vacío") if not any(a[0] is not None for a in o.get("asientos", [])) else \
			(tr("aliado") if o.get("equipo") == mi_equipo else tr("enemigo"))
		parado = tr("parado") if abs(o.get("vel", 0)) < 0.5 else tr("en marcha")
		frases.append(tr("{n} {b}, {p}, {l}, a {d}").format(n=nombre, b=bando, p=parado, l=lado_de(rel), d=geo.metros(d)))
	libres = []
	for rel in (-90, -45, 45, 90):
		ddx, ddy, _ = geo.direccion(rumbo + rel)
		largo, _ = _paso_libre(mapa, x, y, z, ddx, ddy, 30.0)
		if largo >= 29.0:
			libres.append(lado_de(rel))
	frases.append(tr("Libre para girar: {l}").format(l=", ".join(libres)) if libres else tr("Sin salida a los lados: da marcha atrás"))
	# El camino o la calle más cercanos, si no vas ya por ellos.
	if sup not in (4, 5):
		mejor = None
		for r in (8, 16, 24, 32, 40):
			for k in range(16):
				a = k * 22.5
				ddx, ddy, _ = geo.direccion(a)
				px, py = x + ddx * r, y + ddy * r
				if mapa.superficie_terreno(px, py) in (4, 5):
					mejor = (r, a)
					break
			if mejor:
				break
		if mejor:
			frases.append(tr("Camino más cercano {l}, a {d}").format(l=lado_de(geo.dif_angulo(rumbo, mejor[1])), d=geo.metros(mejor[0])))
	return frases
