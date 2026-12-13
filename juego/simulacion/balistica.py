"""Balística exterior de las balas (1.4.8): velocidad de salida real, gravedad, resistencia del aire y viento.

Reglas de este módulo:
- Sin motor de física externo: Python puro, determinista (no usa azar) y el mismo en el juego sin conexión y en el
  servidor dedicado. Aquí no hay sonido ni ventana: solo cuentas.
- La resistencia sigue el modelo estándar G1 (proyectil de referencia de Krupp/Mayevski, el que usan las tablas de tiro):
  deceleración = ρ·v²·Cd_G1(Mach)·π / (8·CB·703,07), con CB, el coeficiente balístico G1 de la bala en lb/in²
  (703,07 kg/m² por cada lb/in²). La tabla Cd(Mach) es la publicada (py-ballisticcalc, JBM Ballistics). El viento entra
  como velocidad relativa al aire: la deriva sale sola (regla de Didion: viento × (tiempo de vuelo − distancia / v0)).
- Cada arma de bala puede traer en data/datos/armas.json «velocidad_salida» (m/s), «coef_balistico» (G1, lb/in²) y
  «penetracion_mm» (acero de blindaje atravesado a quemarropa). Si no los trae (armas de mods), se toman los de su
  arquetipo (VALORES_ARQUETIPO).
- punto_de_mira() da, con una fórmula cerrada (sin simular), dónde hay que apuntar para acertar con caída, viento y
  adelanto: la usan la ayuda de puntería del jugador y los bots. Es barata: se puede llamar cada fotograma.
- Penetración de materiales blandos (MATERIALES_BALA): setos y vegetación, tablas y paredes de madera, alambradas y chapa
  fina se atraviesan perdiendo velocidad (y con ella daño); piedra, ladrillo, hormigón, adobe, sacos terreros, troncos,
  rocas, el terreno y el agua paran la bala.
"""
from __future__ import annotations

import math

G = 9.81
RHO_AIRE = 1.225                 # kg/m³ al nivel del mar, 15 °C
VELOCIDAD_SONIDO = 343.0         # m/s: por encima, la bala es supersónica (chasquido); por debajo, silba
LB_IN2 = 703.07                  # kg/m² de un coeficiente balístico de 1 lb/in²
SUBPASOS = 4                     # integración interna por paso de 1/30 s (1/120 s): de sobra para estas velocidades
VIDA_MAXIMA_S = 3.0              # una bala no vuela más de 3 segundos (ni más allá del alcance del arma)
VELOCIDAD_MINIMA = 90.0          # por debajo ya no hiere: cae al suelo

# Coeficiente de resistencia del proyectil G1 según el número de Mach (tabla estándar).
TABLA_G1 = ((0.0, 0.2629), (0.5, 0.2032), (0.6, 0.2034), (0.7, 0.2165), (0.8, 0.2546), (0.85, 0.2901), (0.9, 0.3415),
			(0.95, 0.4084), (1.0, 0.4805), (1.05, 0.5427), (1.1, 0.5883), (1.2, 0.6393), (1.3, 0.6589), (1.4, 0.6625),
			(1.5, 0.6573), (1.6, 0.6474), (1.8, 0.6210), (2.0, 0.5934), (2.2, 0.5685), (2.5, 0.5397), (3.0, 0.5133),
			(4.0, 0.5006))

# (velocidad de salida m/s, coeficiente balístico G1 lb/in², penetración en acero mm) por arquetipo, para las armas que
# no traen sus datos. Cartuchos de referencia: 7,92×57 / .30-06 (fusil), 9×19 / .45 ACP (subfusil y pistola),
# perdigón 00 (escopeta) y 14,5×114 (fusil antitanque).
VALORES_ARQUETIPO = {
	"fusil": (800.0, 0.42, 10.0),
	"precision": (820.0, 0.50, 11.0),
	"ametralladora": (760.0, 0.42, 10.0),
	"subfusil": (380.0, 0.14, 3.0),
	"pistola": (330.0, 0.13, 2.0),
	"escopeta": (400.0, 0.04, 1.0),
	"antitanque": (1000.0, 0.70, 30.0),
}

# Materiales que una bala puede atravesar: (pérdida de velocidad en m/s para una bala de fusil, nombre). Las balas de
# pistola y subfusil (más ligeras y lentas) pierden más; las de fusil antitanque, menos (FRAGILIDAD).
MATERIALES_BALA = {
	"alambre": 15.0,             # alambrada: casi todo es aire
	"vegetacion_ligera": 90.0,   # bambú, maleza de la selva
	"vegetacion": 200.0,         # seto espeso
	"madera": 160.0,             # tablas, cercas y paredes de una casa de madera
	"chapa": 220.0,              # chapa fina de metal
}
FRAGILIDAD = {"pistola": 1.4, "subfusil": 1.4, "escopeta": 2.2, "antitanque": 0.5}
VELOCIDAD_PARA_SEGUIR = 150.0    # si al salir del material va más despacio, se queda dentro


def cd_g1(mach: float) -> float:
	"""Coeficiente de resistencia G1 para ese Mach (interpolación lineal de la tabla)."""
	t = TABLA_G1
	if mach <= t[0][0]:
		return t[0][1]
	for i in range(1, len(t)):
		m1, c1 = t[i]
		if mach <= m1:
			m0, c0 = t[i - 1]
			return c0 + (c1 - c0) * (mach - m0) / (m1 - m0)
	return t[-1][1]


def coef_k(v: float, cb: float) -> float:
	"""K tal que la deceleración por el aire es K·v² (1/m) a esa velocidad, para un coeficiente balístico G1 cb."""
	return RHO_AIRE * cd_g1(v / VELOCIDAD_SONIDO) * math.pi / (8.0 * max(cb, 0.005) * LB_IN2)


def parametros(d: dict) -> tuple[float, float, float]:
	"""(velocidad de salida, coeficiente balístico G1, penetración en mm) de un arma de bala, con los valores de su
	arquetipo si el arma no los trae."""
	base = VALORES_ARQUETIPO.get(str(d.get("arquetipo", "")), VALORES_ARQUETIPO["fusil"])
	try:
		v0 = float(d.get("velocidad_salida") or base[0])
		cb = float(d.get("coef_balistico") or base[1])
		pen = float(d.get("penetracion_mm") if d.get("penetracion_mm") is not None else base[2])
	except (TypeError, ValueError):
		v0, cb, pen = base
	return max(50.0, v0), max(0.01, cb), max(0.0, pen)


def fragilidad(d: dict) -> float:
	return FRAGILIDAD.get(str(d.get("arquetipo", "")), 1.0)


def integrar(pos: list, vel: list, cb: float, viento, dt: float, subpasos: int = SUBPASOS) -> None:
	"""Avanza pos y vel (listas de 3, se cambian en su sitio) dt segundos: gravedad y resistencia del aire respecto al
	aire en movimiento (viento horizontal (wx, wy) en m/s). Euler semiimplícito en subpasos."""
	h = dt / subpasos
	wx, wy = viento[0], viento[1]
	px, py, pz = pos
	vx, vy, vz = vel
	for _ in range(subpasos):
		rx, ry = vx - wx, vy - wy
		s = math.sqrt(rx * rx + ry * ry + vz * vz)
		k = coef_k(s, cb) * s
		vx -= k * rx * h
		vy -= k * ry * h
		vz -= (k * vz + G) * h
		px += vx * h
		py += vy * h
		pz += vz * h
	pos[0], pos[1], pos[2] = px, py, pz
	vel[0], vel[1], vel[2] = vx, vy, vz


# ------------------------------------------------------------------ fórmulas cerradas (puntería)
def _k_efectivo(v0: float, cb: float, x: float) -> float:
	"""K medio a lo largo de x metros (la K cambia con el Mach): media de la de salida y la de llegada."""
	k0 = coef_k(v0, cb)
	v1 = v0 * math.exp(-k0 * x)
	return 0.5 * (k0 + coef_k(v1, cb))


def velocidad_a(v0: float, cb: float, x: float) -> float:
	"""Velocidad de la bala tras recorrer x metros (aproximación de tiro tenso)."""
	return v0 * math.exp(-_k_efectivo(v0, cb, x) * x)


def tiempo_vuelo(v0: float, cb: float, x: float) -> float:
	"""Segundos que tarda la bala en recorrer x metros (con su frenado)."""
	k = _k_efectivo(v0, cb, x)
	if k * x < 1e-6:
		return x / v0
	return (math.exp(k * x) - 1.0) / (k * v0)


def caida(v0: float, cb: float, x: float) -> float:
	"""Metros que cae la bala por debajo de la línea de tiro a x metros (tiro tenso con resistencia cuadrática:
	y'' = −g·e^(2kx)/v0²)."""
	k = _k_efectivo(v0, cb, x)
	if k * x < 1e-6:
		return 0.5 * G * (x / v0) ** 2
	return G / (v0 * v0) * (math.exp(2 * k * x) - 1.0 - 2 * k * x) / (4 * k * k)


def punto_de_mira(d: dict, origen, blanco, vel_blanco=(0.0, 0.0, 0.0), viento=(0.0, 0.0), vel_tirador=(0.0, 0.0, 0.0)):
	"""Dónde apuntar (punto 3D) para que una bala de esta arma dé en «blanco»: sube por la caída, adelanta lo que se
	mueva el blanco durante el vuelo y corrige la deriva del viento. Devuelve (punto, tiempo de vuelo)."""
	v0, cb, _ = parametros(d)
	px, py, pz = float(blanco[0]), float(blanco[1]), float(blanco[2])
	t = 0.0
	for _ in range(3):
		fx = px + (vel_blanco[0] - vel_tirador[0]) * t
		fy = py + (vel_blanco[1] - vel_tirador[1]) * t
		fz = pz + (vel_blanco[2] - vel_tirador[2]) * t
		x = math.sqrt((fx - origen[0]) ** 2 + (fy - origen[1]) ** 2 + (fz - origen[2]) ** 2)
		t = tiempo_vuelo(v0, cb, x)
	# Deriva del viento: la componente perpendicular al tiro, por el «retraso» de la bala (t − x/v0).
	ux, uy = fx - origen[0], fy - origen[1]
	n = math.hypot(ux, uy)
	dx = dy = 0.0
	if n > 1e-6:
		ux, uy = ux / n, uy / n
		wp = viento[0] * ux + viento[1] * uy
		wx, wy = viento[0] - wp * ux, viento[1] - wp * uy
		retraso = max(0.0, t - x / v0)
		dx, dy = wx * retraso, wy * retraso
	return (fx - dx, fy - dy, fz + caida(v0, cb, x)), t


# ------------------------------------------------------------------ materiales
def material_bala_obstaculo(o) -> str:
	"""Qué es un obstáculo para una bala: un material de MATERIALES_BALA (se atraviesa) o "" (la para)."""
	tipo = getattr(o, "tipo", "")
	if tipo == "seto":
		return "vegetacion"
	if tipo in ("bambu", "selva", "maleza", "matorral"):
		return "vegetacion_ligera"
	if tipo == "alambrada":
		return "alambre"
	if tipo in ("arbol", "abeto", "palmera", "roca", "escombros", "sacos", "muro", "bunker", "erizo", "crater", "ruina", "ruinas", "nido"):
		return ""                                  # troncos gruesos, piedra, tierra y acero: paran la bala
	m = getattr(o, "material", "")
	if m == "madera":
		return "madera"
	if m == "chapa":
		return "chapa"
	return ""


def material_bala_edificio(e) -> str:
	m = getattr(e, "material", "")
	if m == "madera":
		return "madera"
	if m == "chapa":
		return "chapa"
	return ""


def atravesar(v: float, material: str, frag: float) -> float:
	"""Velocidad con la que sale la bala de un material (0 si se queda dentro)."""
	perdida = MATERIALES_BALA.get(material)
	if perdida is None:
		return 0.0
	sale = v - perdida * frag
	return sale if sale >= VELOCIDAD_PARA_SEGUIR else 0.0
