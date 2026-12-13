"""Blindaje por caras, ángulo de impacto, rebotes y daño de subsistemas de los vehículos de tierra (1.4.8).

Reglas de este módulo:
- Cada blindado tiene un grosor por cara («blindaje_zonas» en data/datos/vehiculos.json: frontal, lateral, trasero y
  techo, en mm; techo 0 = abierto por arriba) y una inclinación de la plancha frontal («inclinacion_frontal», grados
  respecto a la vertical). Si no los trae (vehículos de mods), se toman de su nivel de «blindaje» (ZONAS_POR_NIVEL).
  Los vehículos sin blindaje (blindaje 0: jeeps, camiones) no pasan por aquí: cualquier bala los atraviesa.
- Grosor efectivo = grosor / max(0,25, cos θ), con θ el ángulo entre la trayectoria y la normal de la cara. Si θ pasa de
  ÁNGULO_REBOTE (68°; las cargas huecas aguantan hasta 75°) o la penetración del arma no llega al grosor efectivo, no
  entra: rebote (o la bala se deshace contra el acero) y no hay daño. Así compensa flanquear un tanque y atacarlo por
  detrás o por arriba.
- La penetración del arma baja con la distancia: las balas, con su velocidad ((v/v0)^1,5); los proyectiles de energía
  cinética, un 10 % cada 400 m; las cargas huecas (cohetes, granadas de fusil) no la pierden.
- Subsistemas (opcional, sin vuelcos ni giros locos): un impacto que entra puede romper las orugas o las ruedas
  (inmovilizado), el motor (velocidad máxima menor) o la torreta (gira más despacio). Un ingeniero lo arregla con la
  herramienta de reparación; si nadie lo hace, la tripulación lo apaña sola al cabo de un rato (REPARA_SOLO_S).
- El azar de los subsistemas sale de un generador propio de la simulación (sim.rng_fisica), con semilla: misma partida,
  mismos resultados, sin cambiar el azar del resto del juego.
"""
from __future__ import annotations

import math

ANGULO_REBOTE = 68.0
ANGULO_REBOTE_CARGA_HUECA = 75.0
CARGA_HUECA = ("antitanque", "lanzagranadas", "cohete")
ZONAS_POR_NIVEL = {
	1: ({"frontal": 13.0, "lateral": 8.0, "trasero": 8.0, "techo": 6.0}, 25.0),
	2: ({"frontal": 76.0, "lateral": 45.0, "trasero": 40.0, "techo": 20.0}, 45.0),
	3: ({"frontal": 120.0, "lateral": 80.0, "trasero": 60.0, "techo": 25.0}, 30.0),
}
# Lo que multiplica el daño de un impacto que entra según la cara (detrás está el motor y el combustible).
DAÑO_ZONA = {"frontal": 0.9, "lateral": 1.1, "trasero": 1.3, "techo": 1.2}
# Probabilidad de romper cada subsistema al entrar por cada cara.
SUBSISTEMAS_ZONA = {
	"frontal": (("torreta", 0.20), ("orugas", 0.15)),
	"lateral": (("orugas", 0.30), ("motor", 0.15), ("torreta", 0.15)),
	"trasero": (("motor", 0.55), ("orugas", 0.15)),
	"techo": (("torreta", 0.30), ("motor", 0.25)),
}
REPARA_SOLO_S = {"orugas": 45.0, "ruedas": 35.0, "motor": 60.0, "torreta": 40.0}
MOTOR_DAÑADO = 0.5           # velocidad máxima con el motor tocado
TORRETA_DAÑADA = 0.4         # velocidad de giro de la torreta tocada
PENETRACION_ARQUETIPO = {"antitanque": 100.0, "canon": 90.0, "antiaereo": 40.0, "lanzagranadas": 30.0, "cohete": 80.0,
						 "artilleria": 60.0, "bomba": 150.0, "mortero": 25.0}


def tiene_zonas(v) -> bool:
	"""¿Este vehículo se resuelve por caras? Los de tierra con blindaje (o con sus zonas en los datos)."""
	d = v.datos
	return v.categoria == "tierra" and (int(d.get("blindaje", 0) or 0) >= 1 or isinstance(d.get("blindaje_zonas"), dict))


def zonas(v) -> tuple[dict, float]:
	d = v.datos
	z = d.get("blindaje_zonas")
	nivel = max(1, min(3, int(d.get("blindaje", 1) or 1)))
	base, incl = ZONAS_POR_NIVEL[nivel]
	if isinstance(z, dict):
		base = {k: float(z.get(k, base[k])) for k in base}
		incl = float(d.get("inclinacion_frontal", incl) or 0.0)
	return base, incl


def penetracion_proyectil(d: dict, recorrido: float) -> float:
	"""mm que atraviesa un proyectil (cañón, cohete, bomba) tras recorrer «recorrido» metros."""
	arq = str(d.get("arquetipo", ""))
	pen = float(d.get("penetracion_mm") or PENETRACION_ARQUETIPO.get(arq, 40.0))
	if arq in CARGA_HUECA:
		return pen
	return pen * math.exp(-max(0.0, recorrido) / 4000.0)


def penetracion_bala(pen0: float, v: float, v0: float) -> float:
	return pen0 * (max(0.0, v) / max(v0, 1.0)) ** 1.5


def _normal_y_zona(v, direccion) -> tuple[str, tuple]:
	"""La cara que recibe un impacto que viaja en «direccion» (unitaria) y su normal hacia fuera."""
	dx, dy, dz = direccion
	if dz < -0.5:
		return "techo", (0.0, 0.0, 1.0)                   # fuego que cae desde arriba (aviones, morteros, picados)
	r = math.radians(v.rumbo)
	fx, fy = math.sin(r), math.cos(r)                     # adelante
	rx, ry = math.cos(r), -math.sin(r)                    # derecha
	# Hacia dónde mira la cara que recibe: contraria a la trayectoria.
	ax, ay = -dx, -dy
	n = math.hypot(ax, ay) or 1.0
	ax, ay = ax / n, ay / n
	delante = ax * fx + ay * fy
	if delante >= math.cos(math.radians(35)):
		_, incl = zonas(v)
		i = math.radians(incl)
		return "frontal", (fx * math.cos(i), fy * math.cos(i), math.sin(i))
	if delante <= -math.cos(math.radians(35)):
		return "trasero", (-fx, -fy, 0.0)
	lado = 1.0 if ax * rx + ay * ry >= 0 else -1.0
	return "lateral", (rx * lado, ry * lado, 0.0)


def resolver(v, direccion, penetracion: float, carga_hueca: bool = False) -> dict:
	"""Qué pasa cuando algo con «penetracion» mm llega al vehículo viajando en «direccion» (unitaria).

	Devuelve {"zona", "grosor", "efectivo", "angulo", "penetra", "rebota", "normal"}: «rebota» es un rebote de verdad
	(rasante, la bala o el proyectil sale desviado); si no entra y no rebota, se ha deshecho contra el blindaje."""
	zona, normal = _normal_y_zona(v, direccion)
	z, _ = zonas(v)
	grosor = float(z.get(zona, 0.0))
	cos_t = -(direccion[0] * normal[0] + direccion[1] * normal[1] + direccion[2] * normal[2])
	cos_t = max(-1.0, min(1.0, cos_t))
	angulo = math.degrees(math.acos(max(0.0, cos_t)))
	efectivo = grosor / max(0.25, cos_t)
	limite = ANGULO_REBOTE_CARGA_HUECA if carga_hueca else ANGULO_REBOTE
	if grosor <= 0.0:
		return {"zona": zona, "grosor": 0.0, "efectivo": 0.0, "angulo": round(angulo, 1), "penetra": True, "rebota": False, "normal": normal}
	if angulo > limite:
		return {"zona": zona, "grosor": grosor, "efectivo": round(efectivo, 1), "angulo": round(angulo, 1), "penetra": False, "rebota": True,
				"normal": normal}
	penetra = penetracion >= efectivo
	# Sin entrar: a partir de 45° la bala o el proyectil sale rebotado; más de frente, se aplasta o se rompe.
	rebota = not penetra and angulo > 45.0 and not carga_hueca
	return {"zona": zona, "grosor": grosor, "efectivo": round(efectivo, 1), "angulo": round(angulo, 1), "penetra": penetra, "rebota": rebota,
			"normal": normal}


def reflejar(direccion, normal) -> tuple[float, float, float]:
	"""Dirección de salida de un rebote: v' = v − 2(v·n)n."""
	p = direccion[0] * normal[0] + direccion[1] * normal[1] + direccion[2] * normal[2]
	return (direccion[0] - 2 * p * normal[0], direccion[1] - 2 * p * normal[1], direccion[2] - 2 * p * normal[2])


def tripulacion(v) -> list:
	return [a.ocupante for a in v.asientos if a.ocupante is not None]


def evento_impacto(sim, v, r: dict, punto, quien, arma: str, penetracion: float) -> None:
	"""Los eventos de rebote y penetración: los oye quien disparó (a cualquier distancia), la tripulación y quien esté
	cerca (ver instantanea.py)."""
	datos = dict(pos=[round(c, 2) for c in punto], vehiculo=v.id, tipo_vehiculo=v.tipo, zona=r["zona"], angulo=r["angulo"],
				 grosor=r["grosor"], efectivo=r["efectivo"], penetracion=round(penetracion, 1), arma=arma, quien=quien,
				 tripulacion=tripulacion(v))
	if r["penetra"]:
		sim.evento("penetracion_blindaje", **datos)
	else:
		sim.evento("rebote_blindaje", rebota=r["rebota"], **datos)


# ------------------------------------------------------------------ subsistemas
def estado(v) -> dict:
	return v.__dict__.setdefault("subsistemas", {})


def averiado(v, parte: str) -> bool:
	return parte in v.__dict__.get("subsistemas", {})


def factor_velocidad(v) -> float:
	"""Lo que puede correr el vehículo con sus averías: 0 con las orugas o las ruedas rotas."""
	s = v.__dict__.get("subsistemas")
	if not s:
		return 1.0
	if "orugas" in s or "ruedas" in s:
		return 0.0
	return MOTOR_DAÑADO if "motor" in s else 1.0


def factor_torreta(v) -> float:
	s = v.__dict__.get("subsistemas")
	return TORRETA_DAÑADA if s and "torreta" in s else 1.0


def romper(sim, v, parte: str, motivo: str = "impacto") -> bool:
	if v.categoria != "tierra":
		return False
	if parte == "orugas" and v.datos.get("locomocion") != "oruga":
		parte = "ruedas"
	if not tiene_zonas(v) and parte != "ruedas":
		return False
	if parte == "torreta" and not any(a.get("torreta") for a in v.datos.get("asientos", [])):
		return False
	s = estado(v)
	if parte in s:
		return False
	s[parte] = sim.t + REPARA_SOLO_S.get(parte, 45.0)
	sim.evento("subsistema_dañado", vehiculo=v.id, tipo_vehiculo=v.tipo, parte=parte, pos=[round(c, 1) for c in v.pos], motivo=motivo,
			   tripulacion=tripulacion(v), segundos=round(REPARA_SOLO_S.get(parte, 45.0)))
	if parte in ("orugas", "ruedas"):
		v.velocidad = 0.0
	return True


def tirar_subsistema(sim, v, zona: str) -> None:
	"""Tras un impacto que entra: ¿rompe algo? (azar propio y con semilla)."""
	rng = getattr(sim, "rng_fisica", None)
	if rng is None:
		return
	for parte, p in SUBSISTEMAS_ZONA.get(zona, ()):
		if rng.random() < p:
			romper(sim, v, parte)
			return


def reparar(sim, v, quien=None) -> str:
	"""Un ingeniero arregla primero lo más grave. Devuelve la parte arreglada o ""."""
	s = v.__dict__.get("subsistemas")
	if not s:
		return ""
	for parte in ("orugas", "ruedas", "motor", "torreta"):
		if parte in s:
			del s[parte]
			sim.evento("subsistema_reparado", vehiculo=v.id, tipo_vehiculo=v.tipo, parte=parte, pos=[round(c, 1) for c in v.pos],
					   quien=quien, tripulacion=tripulacion(v))
			return parte
	return ""


def paso(sim, v) -> None:
	"""La tripulación arregla sola lo que nadie le arregla, pasado su tiempo."""
	s = v.__dict__.get("subsistemas")
	if not s:
		return
	for parte, hasta in list(s.items()):
		if sim.t >= hasta:
			del s[parte]
			sim.evento("subsistema_reparado", vehiculo=v.id, tipo_vehiculo=v.tipo, parte=parte, pos=[round(c, 1) for c in v.pos], quien=None,
					   tripulacion=tripulacion(v))


def limpiar(v) -> None:
	v.__dict__.pop("subsistemas", None)
