"""Ambientes anclados al mundo (1.4.9): el paisaje sonoro rodea al jugador en vez de sonar en mono delante de la cara.

- **Costa**: emisores de oleaje en los puntos reales de la orilla más cercanos (se calculan una vez con el relieve del
  mapa): se sabe hacia dónde está la playa y hacia dónde tierra adentro.
- **Copas**: en un bosque o una selva, el rumor de las hojas suena arriba, a unos nueve metros, a los dos lados.
- **Frente**: la batalla lejana llega desde donde de verdad se combate (el centro de los disparos y explosiones lejanos
  de los últimos segundos o, si no los hay, de las banderas en disputa), con una fuente ancha.
- **Lluvia según el refugio**: al raso, la cama estéreo; bajo los árboles, goteo sobre las hojas por encima; dentro de
  una casa, lluvia en el tejado, encima; dentro de un vehículo cerrado, repiqueteo en el metal.
- **Fauna**: pájaros de día, grillos de noche y cigarras en Vietnam, en puntos fijos alrededor, que **se callan de golpe
  entre 20 y 30 segundos** cuando suena un tiroteo o una explosión cerca y vuelven poco a poco.
- **Ráfagas de viento** desde la dirección real del viento si la simulación la da (``estado["viento"] = [rumbo, m/s]``).
- **Primeras reflexiones** del eco del exterior hacia la pared cercana.

Todo lo caro se hace cada medio segundo o más; lo de cada fotograma es mover y ajustar unos pocos bucles. Si falta un
sonido (y su respaldo), esa parte calla sin más.
"""
from __future__ import annotations

import math
import random

import numpy as np

from ..nucleo import registro

log = registro.log("ambiente")

ARBOLES = ("arbol", "palmera", "abeto")
RADIO_COSTA = 450.0          # más lejos, el mar ya no se oye como orilla
SEPARACION_COSTA = 60.0      # entre los emisores de la orilla
MAX_EMISORES_COSTA = 3
TIEMPO_FRENTE = 25.0         # segundos de disparos lejanos que cuentan para saber dónde está el frente
DISTANCIA_FRENTE = 260.0     # a qué distancia se pone la batalla lejana
SILENCIO_FAUNA = (20.0, 30.0)


def puntos_costa(mapa, paso: float = 20.0, maximo: int = 4000) -> np.ndarray:
	"""Puntos de la orilla del mapa (celdas de agua con tierra al lado), uno cada ``paso`` metros como mucho."""
	try:
		n = int(mapa.n)
		a = np.asarray(mapa.alturas, dtype=np.float32).reshape(n, n)
	except Exception:
		return np.zeros((0, 2), dtype=np.float32)
	agua = a < -0.3
	if not agua.any() or agua.all():
		return np.zeros((0, 2), dtype=np.float32)
	tierra = ~agua
	vecina = np.zeros_like(agua)
	vecina[1:, :] |= tierra[:-1, :]
	vecina[:-1, :] |= tierra[1:, :]
	vecina[:, 1:] |= tierra[:, :-1]
	vecina[:, :-1] |= tierra[:, 1:]
	iy, ix = np.nonzero(agua & vecina)
	if len(ix) == 0:
		return np.zeros((0, 2), dtype=np.float32)
	celda = float(mapa.celda)
	xy = np.stack([ix * celda, iy * celda], axis=1).astype(np.float32)
	cubos = (xy // paso).astype(np.int64)
	_, primeros = np.unique(cubos[:, 0] * 1_000_003 + cubos[:, 1], return_index=True)
	xy = xy[np.sort(primeros)]
	if len(xy) > maximo:
		xy = xy[:: int(math.ceil(len(xy) / maximo))]
	return xy


def elegir_orilla(puntos: np.ndarray, oyente, radio: float = RADIO_COSTA, separacion: float = SEPARACION_COSTA,
				  cuantos: int = MAX_EMISORES_COSTA) -> list[tuple[float, float, float]]:
	"""Los puntos de la orilla más cercanos al oyente, separados entre sí: (x, y, distancia)."""
	if puntos is None or len(puntos) == 0:
		return []
	d = np.hypot(puntos[:, 0] - oyente[0], puntos[:, 1] - oyente[1])
	cerca = np.nonzero(d < radio)[0]
	if len(cerca) == 0:
		return []
	orden = cerca[np.argsort(d[cerca])]
	out: list = []
	for i in orden[:400]:
		x, y = float(puntos[i, 0]), float(puntos[i, 1])
		if all(math.hypot(x - a, y - b) >= separacion for a, b, _ in out):
			out.append((x, y, float(d[i])))
			if len(out) >= cuantos:
				break
	return out


class AmbienteMundo:
	def __init__(self, audio_mundo):
		self.am = audio_mundo
		self.motor = audio_mundo.motor
		self.banco = audio_mundo.banco
		self.mapa = audio_mundo.mapa
		self.cfg = audio_mundo.app.cfg
		self.rng = random.Random(7)
		self.h: dict = {}                 # nombre del emisor -> manejador del motor
		self.vol: dict = {}               # nombre -> volumen suavizado
		self.t = 0.0
		self._t_lento = -9.0
		self._t_medio = -9.0
		self.costa = puntos_costa(self.mapa)
		self.orilla: list = []
		self.densidad_arboles = 0.0
		self.lejanos: list = []           # (t, x, y) de disparos y explosiones lejanos (el frente)
		self.frente = None                # (x, y) hacia donde está el frente, suavizado
		self.fauna_callada_hasta = -99.0
		self.fauna_factor = 1.0
		self.anclas_fauna: list = []
		self._t_rafaga = 8.0
		self.refugio = "raso"

	# ------------------------------------------------------------------ utilidades
	def opcion(self, clave: str, defecto=True):
		return self.cfg.obtener(clave, defecto)

	def clave(self, *opciones) -> str | None:
		"""La primera clave que tiene sonido (la nueva y, si no, su respaldo)."""
		for k in opciones:
			if k and self.banco.variantes.get(k):
				return k
		return None

	def bucle(self, nombre: str, clave: str | None, pos, vol: float, tono: float = 1.0, relativo: bool = False, ref: float = 10.0,
			  maximo: float = 900.0, suave: float = 0.0, dt: float = 0.0, **extra) -> None:
		"""Un emisor en bucle: lo arranca, lo mueve y lo ajusta; con volumen casi nulo lo para. ``suave``: segundos del
		fundido de volumen."""
		if suave > 0 and dt > 0:
			v0 = self.vol.get(nombre, 0.0)
			vol = v0 + (vol - v0) * min(1.0, dt / suave)
		self.vol[nombre] = vol
		h = self.h.get(nombre)
		if clave is None or vol < 0.01:
			if h is not None:
				self.motor.parar(h)
				self.h.pop(nombre, None)
			return
		if h is None or not self.motor.sonando(h) or self.h.get(nombre + "#clave") != clave:
			if h is not None:
				self.motor.parar(h)
			self.h[nombre] = self.motor.reproducir(self.banco.clave(clave), pos, "ambiente", vol, tono, bucle=True, relativo=relativo,
												   ref=ref, maximo=maximo, **extra)
			self.h[nombre + "#clave"] = clave
		else:
			if pos is not None:
				self.motor.mover(h, pos)
			self.motor.ajustar(h, vol, tono)

	def parar(self) -> None:
		for k, h in list(self.h.items()):
			if not k.endswith("#clave"):
				self.motor.parar(h)
		self.h.clear()
		self.vol.clear()

	# ------------------------------------------------------------------ avisos del sonido del mundo
	def tiroteo(self, pos, distancia: float, explosion: bool = False) -> None:
		"""Un disparo o una explosión: si es cerca, la fauna se calla; si es lejos, cuenta para el frente."""
		if distancia < (400.0 if explosion else 200.0):
			self.fauna_callada_hasta = max(self.fauna_callada_hasta, self.t + self.rng.uniform(*SILENCIO_FAUNA))
		if distancia > 150.0 and pos is not None and len(self.lejanos) < 300:
			self.lejanos.append((self.t, float(pos[0]), float(pos[1])))

	# ------------------------------------------------------------------ cada fotograma
	def actualizar(self, dt: float, yo: dict, estado: dict, combate: bool, en_cabina: bool) -> None:
		self.t += dt
		x, y, z = self.am.oyente
		anclados = bool(self.opcion("audio.ambientes_anclados", True))
		if self.t - self._t_lento >= 1.0:
			self._t_lento = self.t
			self._cada_segundo(x, y, z, estado)
		if self.t - self._t_medio >= 0.5:
			self._t_medio = self.t
			self._reflejos(x, y, z)
		dentro = self.am.amb_clave == "amb_interior"
		self.refugio = "vehiculo" if en_cabina else "dentro" if dentro else "arboles" if self.densidad_arboles > 0.35 else "raso"
		if anclados:
			self._costa(dt, x, y, dentro, en_cabina)
			self._copas(dt, x, y, z, dentro, estado)
			self._frente(dt, x, y, z, combate)
			self._lluvia(dt, x, y, z, estado, dentro, en_cabina)
			self._rafagas(x, y, z, estado, dentro)
		else:
			for n in ("costa0", "costa1", "costa2", "copas0", "copas1", "frente", "lluvia", "lluvia_arriba"):
				self.bucle(n, None, None, 0.0)
		if self.opcion("audio.fauna", True):
			self._fauna(dt, x, y, z, estado, dentro, en_cabina)
		else:
			for n in ("fauna0", "fauna1", "cigarras"):
				self.bucle(n, None, None, 0.0)

	def _cada_segundo(self, x, y, z, estado) -> None:
		self.orilla = elegir_orilla(self.costa, (x, y))
		# Árboles en 18 metros alrededor (las celdas de 16 m de los obstáculos).
		n = 0
		vistos = set()
		for cx in (-16, 0, 16):
			for cy in (-16, 0, 16):
				for o in self.mapa.obstaculos_cerca(x + cx, y + cy):
					if id(o) in vistos or o.tipo not in ARBOLES:
						continue
					vistos.add(id(o))
					if math.hypot(o.x - x, o.y - y) < 18.0:
						n += 1
		dens = min(1.0, n / 8.0)
		amb = self.mapa.ambiente(x, y, z) if hasattr(self.mapa, "ambiente") else ""
		if amb in ("bosque", "selva"):
			dens = max(dens, 0.55)
		self.densidad_arboles = dens
		self.lejanos = [p for p in self.lejanos if self.t - p[0] < TIEMPO_FRENTE]

	# ------------------------------------------------------------------ partes
	def _costa(self, dt, x, y, dentro, en_cabina) -> None:
		clave = self.clave("olas_orilla")
		for i in range(MAX_EMISORES_COSTA):
			nombre = f"costa{i}"
			if i < len(self.orilla) and clave and not dentro:
				px, py, d = self.orilla[i]
				vol = 0.55 * (1.0 - 0.6 * i / MAX_EMISORES_COSTA)
				self.bucle(nombre, clave, (px, py, 0.6), vol, ref=22.0, maximo=RADIO_COSTA + 100, suave=1.0, dt=dt, radio=25.0)
			else:
				self.bucle(nombre, None, None, 0.0)

	def _copas(self, dt, x, y, z, dentro, estado) -> None:
		clave = self.clave("hojas_copas")
		dens = 0.0 if dentro else self.densidad_arboles
		clima = estado.get("clima", "despejado")
		viento = 1.6 if clima in ("viento", "tormenta") else 1.0
		suelo = self.mapa.altura(x, y)
		for i, (ox, oy) in enumerate(((-6.0, 3.0), (6.0, -3.0))):
			self.bucle(f"copas{i}", clave, (x + ox, y + oy, suelo + 9.0), 0.32 * dens * viento, ref=8.0, maximo=60.0, suave=2.0, dt=dt, radio=8.0)

	def _frente(self, dt, x, y, z, combate) -> None:
		"""La batalla lejana desde su dirección real. Sin dirección conocida, como siempre: sin posición."""
		objetivo = None
		if self.lejanos:
			sx = sum(p[1] - x for p in self.lejanos)
			sy = sum(p[2] - y for p in self.lejanos)
			if math.hypot(sx, sy) > 1.0:
				objetivo = (sx, sy)
		if objetivo is None:
			disputa = [b for b in (self.am.ultimo_estado.get("banderas") or []) if b.get("disputa") and b.get("pos")
					   and math.hypot(b["pos"][0] - x, b["pos"][1] - y) > 150]
			if disputa:
				objetivo = (sum(b["pos"][0] - x for b in disputa), sum(b["pos"][1] - y for b in disputa))
		clave = self.clave("amb_batalla_lejana")
		if not combate or clave is None:
			self.bucle("frente", None, None, 0.0)
			self.frente = None
			return
		if objetivo is None:
			self.bucle("frente", clave, None, 0.25, relativo=True, suave=1.5, dt=dt)
			return
		n = math.hypot(*objetivo) or 1.0
		ux, uy = objetivo[0] / n, objetivo[1] / n
		if self.frente is None:
			self.frente = (ux, uy)
		else:
			k = min(1.0, dt / 2.0)                    # gira despacio: el frente no salta
			fx, fy = self.frente[0] + (ux - self.frente[0]) * k, self.frente[1] + (uy - self.frente[1]) * k
			m = math.hypot(fx, fy) or 1.0
			self.frente = (fx / m, fy / m)
		p = (x + self.frente[0] * DISTANCIA_FRENTE, y + self.frente[1] * DISTANCIA_FRENTE, z + 25.0)
		if self.h.get("frente") is not None and self.motor.sonidos.get(self.h["frente"]) is not None and self.motor.sonidos[self.h["frente"]].relativo:
			self.motor.parar(self.h.pop("frente"))       # pasa de sin dirección a con dirección
		self.bucle("frente", clave, p, 0.3, ref=DISTANCIA_FRENTE, maximo=3000.0, suave=1.5, dt=dt, radio=140.0)

	def _lluvia(self, dt, x, y, z, estado, dentro, en_cabina) -> None:
		from ..simulacion import clima as _clima
		c = estado.get("clima", "despejado")
		if c not in ("despejado", "lluvia", "tormenta", "viento", "nieve", "niebla"):
			c = _clima.base(c)
		fuerza = {"lluvia": 1.0, "tormenta": 1.35}.get(c, 0.0)
		cama = self.clave("amb_lluvia")
		arriba_clave, arriba_pos, arriba_vol, arriba_rel, cama_vol = None, None, 0.0, False, 0.7 * fuerza
		if fuerza > 0:
			if en_cabina:
				arriba_clave = self.clave("lluvia_metal", "amb_lluvia")
				arriba_pos, arriba_vol, arriba_rel = (0.0, 0.2, 1.2), 0.5 * fuerza, True
				cama_vol = 0.4 * fuerza                    # la cabina ya la apaga
			elif dentro:
				e = self.mapa.edificio_en(x, y)
				techo = e.techo if e is not None else z + 3.0
				arriba_clave = self.clave("lluvia_tejado")
				arriba_pos, arriba_vol = (x, y, techo + 0.3), 0.6 * fuerza
				cama_vol = (0.15 if arriba_clave else 0.35) * fuerza
			elif self.refugio == "arboles":
				arriba_clave = self.clave("lluvia_follaje")
				suelo = self.mapa.altura(x, y)
				arriba_pos, arriba_vol = (x + 1.5, y + 1.0, suelo + 6.0), 0.5 * fuerza * self.densidad_arboles
				cama_vol = 0.45 * fuerza
		self.bucle("lluvia", cama, None, cama_vol, relativo=True, suave=0.6, dt=dt, estereo=True)
		self.bucle("lluvia_arriba", arriba_clave, arriba_pos, arriba_vol, relativo=arriba_rel, ref=4.0, maximo=40.0, suave=0.6, dt=dt,
				   radio=4.0, sin_aislar=arriba_rel)

	def _fauna(self, dt, x, y, z, estado, dentro, en_cabina) -> None:
		hora = estado.get("hora", "dia")
		noche = hora == "noche"
		from ..simulacion import clima as _clima
		c = estado.get("clima", "despejado")
		if c not in ("despejado", "lluvia", "tormenta", "viento", "nieve", "niebla"):
			c = _clima.base(c)
		amb = self.am.amb_clave
		vol = 0.35
		if noche:
			clave = self.clave("amb_fauna_noche", "amb_noche")
			vol *= {"lluvia": 0.3, "tormenta": 0.0, "nieve": 0.0, "viento": 0.6}.get(c, 1.0)
		else:
			clave = self.clave("amb_fauna_dia")
			vol *= {"lluvia": 0.2, "tormenta": 0.0, "nieve": 0.3, "viento": 0.6, "niebla": 0.8}.get(c, 1.0)
		if amb in ("amb_mar", "amb_nieve") or (amb == "amb_desierto" and not noche):
			vol *= 0.25
		if dentro:
			vol *= 0.3
		# Silencio tras el tiroteo: se callan de golpe (0,4 s) y vuelven poco a poco (6 s).
		objetivo = 0.0 if self.t < self.fauna_callada_hasta else 1.0
		tau = 0.4 if objetivo < self.fauna_factor else 6.0
		self.fauna_factor += (objetivo - self.fauna_factor) * min(1.0, dt / tau)
		vol *= self.fauna_factor
		# Dos puntos fijos alrededor; si te alejas, la fauna se recoloca más adelante.
		suelo = self.mapa.altura(x, y)
		if len(self.anclas_fauna) < 2 or any(math.hypot(a[0] - x, a[1] - y) > 75.0 for a in self.anclas_fauna):
			self.anclas_fauna = []
			base = self.rng.uniform(0, math.tau)
			for i in range(2):
				ang = base + i * math.pi + self.rng.uniform(-0.6, 0.6)
				d = self.rng.uniform(22.0, 42.0)
				self.anclas_fauna.append((x + math.cos(ang) * d, y + math.sin(ang) * d))
		alto = 0.3 if noche else 6.0
		for i, (ax, ay) in enumerate(self.anclas_fauna):
			self.bucle(f"fauna{i}", clave, (ax, ay, suelo + alto), vol, ref=15.0, maximo=120.0, dt=dt, radio=6.0)
		vietnam = (self.mapa.ficha.get("guerra") == "vietnam") or getattr(self.mapa, "paisaje", "") == "selva"
		cig = self.clave("amb_cigarras") if vietnam and not noche and c not in ("lluvia", "tormenta") else None
		self.bucle("cigarras", cig, (x, y, suelo + 7.0), 0.3 * self.fauna_factor * (0.3 if dentro else 1.0), ref=20.0, maximo=200.0,
				   dt=dt, radio=25.0)

	def _rafagas(self, x, y, z, estado, dentro) -> None:
		"""Ráfagas desde la dirección real del viento (solo si la simulación la manda)."""
		v = estado.get("viento")
		if not isinstance(v, (list, tuple)) or len(v) < 2 or self.t < self._t_rafaga:
			return
		try:
			rumbo, mps = float(v[0]), float(v[1])
		except (TypeError, ValueError):
			return
		self._t_rafaga = self.t + self.rng.uniform(6.0, 15.0)
		clave = self.clave("viento_rafaga")
		if mps < 4.0 or clave is None:
			return
		r = math.radians(rumbo)                        # rumbo del que viene el viento
		ux, uy = math.sin(r), math.cos(r)
		p0 = (x + ux * 30.0, y + uy * 30.0, z + 4.0)
		vel = (-ux * mps * 1.5, -uy * mps * 1.5, 0.0)
		vol = min(1.0, mps / 14.0) * (0.25 if dentro else 0.6)
		h = self.motor.reproducir(self.banco.clave(clave), p0, "ambiente", vol, 1.0, ref=15.0, maximo=200.0, radio=15.0, vel=vel)
		s = self.motor.sonidos.get(h) if h is not None else None
		if s is not None:
			import time as _time
			t0 = _time.monotonic()
			s.seguir = lambda: (p0[0] + vel[0] * (_time.monotonic() - t0), p0[1] + vel[1] * (_time.monotonic() - t0), p0[2])

	def _reflejos(self, x, y, z) -> None:
		"""Las primeras reflexiones llegan del lado de la pared cercana (fuera; a menos de 15 metros)."""
		if self.am.amb_clave == "amb_interior":
			self.motor.poner_reflejos((0.0, 0.0, 0.0))
			return
		mejor = None
		for e in self.mapa.edificios_cerca(x, y):
			cx, cy = min(max(x, e.x0), e.x1), min(max(y, e.y0), e.y1)
			d = math.hypot(cx - x, cy - y)
			if 0.2 < d < 15.0 and (mejor is None or d < mejor[0]):
				mejor = (d, cx - x, cy - y)
		if mejor is None:
			self.motor.poner_reflejos((0.0, 0.0, 0.0))
			return
		d, dx, dy = mejor
		k = 0.8 * (1.0 - d / 15.0) / d
		gx = getattr(self.motor, "_girar", None)
		rel = gx(dx * k, dy * k, 0.0) if gx is not None else (dx * k, dy * k, 0.0)
		self.motor.poner_reflejos(rel)
