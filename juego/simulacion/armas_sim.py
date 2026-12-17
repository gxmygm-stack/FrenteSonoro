"""Armas en la simulación: disparos de bala, proyectiles, granadas, explosiones, minas y herramientas de clase.

La dispersión depende de la postura y del movimiento; los blindajes reducen lo que no penetra. Cada disparo emite un
evento para el sonido, y las balas que pasan cerca de alguien le avisan («bala_pasa»).

Física realista (1.4.8), sin motor externo, determinista y la misma en el juego sin conexión y en el servidor:
- Las balas ya no son rayos instantáneos: vuelan (Bala, paso_balas) con la velocidad de salida de su arma, caen, frenan
  con el aire (modelo G1) y se las lleva el viento (balistica.py). Atraviesan setos, madera, alambradas y chapa perdiendo
  velocidad y daño; la piedra, el ladrillo, el hormigón, los sacos terreros, el terreno y el agua las paran. El daño
  baja con la energía que le queda a la bala ((v/v0)², mínimo 0,2). Viven como mucho su alcance o 3 segundos.
- Los blindados se resuelven por caras y ángulo (blindaje.py): rebotes, penetraciones y subsistemas rotos.
- Las granadas rebotan en 3D según la superficie y después ruedan; las explosiones grandes empujan (onda expansiva) y
  las bombas y obuses hunden cráteres en tierra blanda (mapa.añadir_crater).

CONTRATO DE EVENTOS DE LA FÍSICA (1.4.8) para el sonido y la voz. Posiciones [x, y, z] en metros del mapa; «quien» es el
id del soldado que dispara o lanza; «tripulacion», los ids de los ocupantes del vehículo. instantanea.py los filtra:
los que llevan «para» solo llegan a ese jugador; los demás, a quien esté dentro de su alcance (ALCANCE_EVENTO), y los de
SIEMPRE_A_LOS_SUYOS además siempre a «quien», a la «tripulacion» y a los «afectados».

bala_pasa (privado, para = el que la oye; solo balas enemigas y solo a jugadores humanos). Ya existía; ahora:
	pos: punto de máximo acercamiento (CPA) de la trayectoria a la CABEZA del que la oye, en 3D (antes era su pecho).
	supersonica: bool, la bala va a más de 343 m/s en ese punto (chasquido de onda de choque) o no (silbido).
	distancia: metros entre la trayectoria y su cabeza (0 a 5).   velocidad: m/s de la bala en el CPA.
	dir: [dx, dy, dz] unitaria, hacia donde va la bala (para el Doppler).   desde: [x, y, z] boca del arma.
	arma, quien.
impacto (ya existía): añade «atraviesa»: True y «material_bala» ("vegetacion", "vegetacion_ligera", "madera", "chapa",
	"alambre") cuando la bala entra en algo blando y sigue; «rebote»: bool cuando pega en blindaje sin entrar.
rebote_blindaje (alcance 300 m; siempre a quien y a la tripulación): algo pega en un blindado y no entra.
	pos, vehiculo, tipo_vehiculo, zona ("frontal", "lateral", "trasero", "techo"), angulo (grados con la normal),
	grosor y efectivo (mm), penetracion (mm del arma en ese momento), arma, quien, tripulacion,
	rebota: True si sale desviada de verdad (rasante: una bala o un proyectil nuevo sale rebotado); False si se ha
	deshecho o ha estallado contra el acero.
penetracion_blindaje (alcance 300 m; siempre a quien y a la tripulación): entra. Mismos campos menos «rebota».
subsistema_dañado (alcance 300 m; siempre a la tripulación): vehiculo, tipo_vehiculo, parte ("orugas", "ruedas",
	"motor", "torreta"), pos, motivo ("impacto", "mina"), tripulacion, segundos (lo que tarda la tripulación en
	arreglarlo sola; un ingeniero lo arregla antes). Orugas o ruedas: inmovilizado; motor: la mitad de velocidad
	máxima; torreta: gira al 40 %.
subsistema_reparado (alcance 120 m; siempre a la tripulación): vehiculo, tipo_vehiculo, parte, pos, quien (el
	ingeniero, o None si lo ha arreglado la tripulación), tripulacion.
granada_rebota (alcance 60 m): pos, superficie ("piedra", "hormigon", "metal", "roca", "escombros", "madera",
	"camino", "hierba", "tierra", "arena", "barro", "nieve", "vegetacion"), fuerza 0..1 (velocidad normal / 12 m/s),
	bote (1, 2, 3...), quien. «granada_cae» sigue saliendo una vez, en el primer contacto.
onda_expansiva (alcance 600 m; siempre a los afectados): pos, potencia 0..1, radio (m que alcanza el empujón),
	afectados (ids empujados), derribados (ids tirados cuerpo a tierra), vehiculos (ids de los ligeros sacudidos), arma.
crater (sin filtro de distancia: el relieve cambia para todos; el cliente en red lo hunde igual con
	mapa.añadir_crater): pos [x, y, z del fondo], radio (3-5 m), profundidad (0,6-1,4 m), id, superficie (código), arma.
vehiculo_choque (alcance 400 m; ya existía): vehiculo, pos, fuerza (m/s de choque), contra ("vehiculo", "edificio",
	el tipo de obstáculo, "limite", "suelo", "agua"...), masa (kg); entre vehículos además otro, masa_otro (kg, None si
	es inamovible) e impulso (kg·m/s que ha cambiado el vehículo). vehiculo_roce: lo mismo, más flojo.
vehiculo_bache (alcance 120 m): vehiculo, pos, fuerza 0..1, superficie (código): suspensión al pasar deprisa por un
	cráter, una zanja o un cambio brusco de pendiente.
vehiculo_derrape (alcance 120 m): vehiculo, pos, fuerza 0..1, superficie (código): derrape suave en barro, nieve o arena.
turbulencia (privado, para cada ocupante de un avión o helicóptero): vehiculo, pos, fuerza 0..1 (tormenta).
viento (sin posición: a todos): rumbo (de donde viene, grados, 0 = del norte), mps, antes [rumbo, mps], clima,
	cambiando: True (rola poco a poco hacia ese valor). La instantánea trae siempre «viento»: [rumbo, m/s].
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ..mundo import geometria as geo
from . import balistica, blindaje, clima, datos, pistas, submarinos, vehiculos_fisica
from .entidades import Mina, Proyectil, Soldado, distancia

if TYPE_CHECKING:
	from .simulacion import Simulacion

GRAVEDAD = 9.81
VIENTO_PROYECTIL = 0.0045    # 1/s: cuánto acelera el viento a un proyectil lento (mortero, obús, bomba) por m/s de viento
DISP_POSTURA = {"pie": 1.0, "agachado": 0.65, "tumbado": 0.4}


def factor_blindaje(arma: dict, blindaje: int) -> float:
	if blindaje <= 0:
		return 1.0
	return float(arma.get(f"blindaje_{blindaje}", 0.0))


# ------------------------------------------------------------------ cambiar, recargar
def _ranuras_de(sim: "Simulacion", s: Soldado):
	"""Las ranuras que usa ahora el soldado: las suyas o las de su asiento del vehículo (y el objeto que lleva el índice)."""
	if s.vehiculo is not None:
		v = sim.vehiculos.get(s.vehiculo)
		if v is not None and s.asiento < len(v.asientos):
			a = v.asientos[s.asiento]
			if a.ranuras:
				return a.ranuras, a
			asiento_d = v.datos.get("asientos", [])[s.asiento] if s.asiento < len(v.datos.get("asientos", [])) else {}
			if not asiento_d.get("propias"):
				return [], a
	return s.ranuras, s


def cambiar_arma(sim: "Simulacion", s: Soldado, indice: int | None) -> None:
	ranuras, dueño = _ranuras_de(sim, s)
	if not ranuras:
		sim.evento("aviso", para=s.id, texto="sin_armas")
		return
	if indice is None:
		indice = (dueño.arma_actual + 1) % len(ranuras)
	if not 0 <= indice < len(ranuras):
		sim.evento("aviso", para=s.id, texto="sin_ranura")
		return
	dueño.arma_actual = indice
	dueño.recargando_hasta = 0.0
	dueño.prox_disparo = max(dueño.prox_disparo, sim.t + 0.4)
	sim.evento("cambio_arma", para=s.id, quien=s.id, arma=ranuras[indice].arma, pos=list(s.pos))


def recargar(sim: "Simulacion", s: Soldado) -> bool:
	ranuras, dueño = _ranuras_de(sim, s)
	if not ranuras:
		return False
	r = ranuras[dueño.arma_actual]
	d = r.datos
	if d.get("modo") in ("herramienta", "observar") or dueño.recargando_hasta > sim.t:
		return False
	cap = int(d.get("cargador", 0))
	if r.cargador >= cap or r.reserva <= 0:
		if r.reserva <= 0 and r.cargador <= 0:
			sim.evento("sin_municion", para=s.id, arma=r.arma)
		return False
	dueño.recargando_hasta = sim.t + float(d.get("recarga", 2.0)) * float(getattr(dueño, "factor_recarga", 1.0) or 1.0)   # bots: «recarga_factor» del nivel
	sim.evento("recarga", quien=s.id, arma=r.arma, pos=list(s.pos), duracion=d.get("recarga", 2.0))
	return True


def _terminar_recarga(sim: "Simulacion", dueño) -> None:
	if dueño.recargando_hasta and dueño.recargando_hasta <= sim.t:
		dueño.recargando_hasta = 0.0
		r = dueño.ranura
		if r is None:
			return
		cap = int(r.datos.get("cargador", 0))
		falta = min(cap - r.cargador, r.reserva)
		r.cargador += falta
		r.reserva -= falta


CALOR_MAXIMO = 150.0       # disparos seguidos que aguanta el cañón de una ametralladora de nido refrigerada por aire
CALOR_ENFRIA_S = 6.0       # disparos de calor que pierde por segundo
CALOR_VUELVE = 0.4         # recalentada, vuelve a disparar cuando baja a este 40 %


def _se_recalienta(sim: "Simulacion", s: Soldado, d: dict) -> bool:
	"""Solo las ametralladoras de los nidos y emplazamientos fijos refrigeradas por aire. Las de agua (Maxim, Vickers,
	MG 08, Browning M1917) aguantan fuego seguido casi sin límite, como las de verdad."""
	if s.vehiculo is None or d.get("arquetipo") != "ametralladora" or not d.get("automatica") or d.get("refrigeracion") == "agua":
		return False
	v = sim.vehiculos.get(s.vehiculo)
	return v is not None and v.categoria == "fijo"


def _recalentada(sim: "Simulacion", s: Soldado, dueño, d: dict) -> bool:
	"""El cañón se calienta con cada disparo y se enfría solo. Al rojo no dispara hasta que se enfría un poco: así no se
	puede barrer sin parar, hay que tirar en ráfagas. True: este disparo no sale."""
	if not _se_recalienta(sim, s, d):
		return False
	maximo = float(d.get("calor_maximo", CALOR_MAXIMO))
	calor = max(0.0, float(getattr(dueño, "calor", 0.0)) - CALOR_ENFRIA_S * (sim.t - float(getattr(dueño, "t_calor", sim.t))))
	dueño.t_calor = sim.t
	if getattr(dueño, "recalentada", False):
		if calor > maximo * CALOR_VUELVE:
			dueño.calor = calor
			dueño.prox_disparo = sim.t + 0.25
			return True
		dueño.recalentada = False
		sim.evento("arma_enfriada", para=s.id, pos=list(s.pos))
	calor += 1.0
	dueño.calor = calor
	if calor >= maximo:
		dueño.recalentada = True
		sim.evento("arma_recalentada", para=s.id, quien=s.id, pos=list(s.pos),
				   segundos=round(maximo * (1 - CALOR_VUELVE) / CALOR_ENFRIA_S))
	elif calor >= maximo * 0.8 and not getattr(dueño, "aviso_calor", False):
		dueño.aviso_calor = True
		sim.evento("arma_caliente", para=s.id, pos=list(s.pos))
	if calor < maximo * 0.5:
		dueño.aviso_calor = False
	return False


def _siguiente_disparo(sim: "Simulacion", dueño, d: dict, dt: float) -> float:
	"""Cuándo puede salir el disparo siguiente.

	La simulación avanza a pasos de 1/30 de segundo y solo dispara en un paso. Si el siguiente disparo se contara desde
	el paso en que sale este, una MG 34 de 840 disparos por minuto (uno cada 2,1 pasos) dispararía uno cada 3 pasos, 600
	por minuto, y la MG 42 bajaría de 1200 a 900. Con fuego seguido se cuenta desde la hora exacta en que tocaba el
	disparo, no desde el paso en que salió, y así la cadencia media es la real del arma."""
	intervalo = 1.0 / max(0.01, float(d.get("cadencia", 1)))
	previsto = float(getattr(dueño, "prox_disparo", 0.0) or 0.0)
	if d.get("automatica") and sim.t - max(dt, 1e-3) * 1.5 < previsto <= sim.t:
		return previsto + intervalo           # ráfaga seguida: se arrastra el resto del paso
	return sim.t + intervalo


# ------------------------------------------------------------------ cada paso
def paso_armas_soldado(sim: "Simulacion", s: Soldado, dt: float) -> None:
	ranuras, dueño = _ranuras_de(sim, s)
	if not ranuras:
		return
	_terminar_recarga(sim, dueño)
	if not s.entrada.disparo:
		dueño._soltado = True
		return
	r = ranuras[dueño.arma_actual]
	d = r.datos
	if sim.t < dueño.prox_disparo or dueño.recargando_hasta > sim.t:
		return
	if s.nadando or s.cayendo == "libre":
		return
	modo = d.get("modo")
	if not d.get("automatica") and modo == "bala" and not getattr(dueño, "_soltado", True):
		return
	dueño._soltado = False
	if modo == "herramienta":
		dueño.prox_disparo = sim.t + 1.0 / float(d.get("cadencia", 1))
		_herramienta(sim, s, r.arma, d)
		return
	if modo == "cuerpo":
		dueño.prox_disparo = sim.t + 1.0 / float(d.get("cadencia", 1))
		cuchillada(sim, s, desde_ranura=True)
		return
	if modo == "observar":
		dueño.prox_disparo = sim.t + 1.0
		marcar_enemigos(sim, s, 5.0, float(d.get("alcance", 600)), "prismaticos")
		return
	if r.cargador <= 0:
		if not recargar(sim, s):
			sim.evento("sin_municion", para=s.id, arma=r.arma)
			dueño.prox_disparo = sim.t + 0.5
		return
	if _recalentada(sim, s, dueño, d):
		return
	if s.vehiculo is not None and not submarinos.puede_disparar(sim, s, sim.vehiculos.get(s.vehiculo), modo):
		dueño.prox_disparo = sim.t + 1.0             # 1.4.11: el torpedo a cota periscópica, el cañón en superficie
		return
	r.cargador -= 1
	dueño.prox_disparo = _siguiente_disparo(sim, dueño, d, dt)
	if s.vehiculo is not None:
		v = sim.vehiculos[s.vehiculo]
		origen, rumbo, cabeceo = punto_de_tiro_vehiculo(v, s.asiento)
		vel_base = geo.direccion(v.rumbo, v.cabeceo)
		vel_base = [vel_base[0] * v.velocidad, vel_base[1] * v.velocidad, vel_base[2] * v.velocidad + v.vz]
		disp = float(d.get("dispersion", 1.0))
		excluir = v.id
	else:
		origen, rumbo, cabeceo = s.ojos, s.rumbo, s.cabeceo
		vel_base = [0.0, 0.0, 0.0]
		disp = float(d.get("dispersion", 1.0)) * DISP_POSTURA.get(s.postura, 1.0)
		if s.moviendose:
			disp *= 1.8 if s.velocidad > 4 else 1.35
		disp *= 1.0 + s.supresion * 1.5            # con balas silbando alrededor se apunta peor
		if d.get("emplazada"):
			disp *= {"pie": 1.8, "agachado": 1.0, "tumbado": 0.75}.get(s.postura, 1.0)   # ametralladora de cinta: apoyada
		excluir = None
	# Ruido del disparo: a qué distancia lo oye el enemigo (el silenciador lo deja en unos metros).
	if modo in ("bala", "proyectil", "llama", "mortero"):
		s.revelado_hasta = sim.t + 2.5
		s.ruido = float(d["ruido"]) if "ruido" in d else 30.0 if d.get("silenciada") else \
			1500.0 if d.get("arquetipo") in ("canon", "artilleria", "bomba", "antiaereo") else \
			250.0 if d.get("arquetipo") == "pistola" else 120.0 if modo == "llama" else 450.0
	sim.evento("disparo", quien=s.id, arma=r.arma, pos=[round(v, 2) for v in origen], equipo=s.equipo, rumbo=round(rumbo, 1),
			   silenciada=bool(d.get("silenciada")), ultimo=r.cargador <= 0)
	if modo == "bala":
		for _ in range(max(1, int(d.get("perdigones", 1)))):
			bala(sim, s, origen, rumbo, cabeceo, d, r.arma, disp, excluir, vel_base)
	elif modo == "llama":
		llamarada(sim, s, origen, rumbo, d, r.arma)
	elif modo == "mortero":
		_disparar_mortero(sim, s, origen, rumbo, d, r.arma)
	elif modo == "proyectil":
		_lanzar_proyectil(sim, s, origen, rumbo, cabeceo, d, r.arma, disp, vel_base, excluir)
	elif modo == "lanzar":
		_lanzar_granada(sim, s, r.arma, d)
	elif modo == "colocar":
		_colocar_mina(sim, s, r.arma)
	elif modo == "carga":
		_colocar_carga(sim, s, r.arma, d)
	elif modo == "torpedo":
		submarinos.lanzar_torpedo(sim, s, sim.vehiculos.get(s.vehiculo) if s.vehiculo is not None else None, rumbo, d, r.arma)
	elif modo == "carga_profundidad" and s.vehiculo is not None:
		submarinos.lanzar_carga(sim, s, sim.vehiculos[s.vehiculo], r.arma)
	if r.cargador <= 0 and r.reserva > 0 and modo not in ("lanzar", "colocar", "carga"):
		recargar(sim, s)
	elif r.cargador <= 0 and modo in ("lanzar", "colocar", "carga"):
		if r.reserva > 0:
			r.reserva -= 1
			r.cargador = 1


def punto_de_tiro_vehiculo(v, asiento: int):
	"""Desde dónde y hacia dónde dispara un asiento: torreta propia o arma fija hacia el frente del vehículo."""
	ad = v.datos.get("asientos", [])[asiento] if asiento < len(v.datos.get("asientos", [])) else {}
	a = v.asientos[asiento]
	alto = float(v.datos.get("alto", 2))
	radio = float(v.datos.get("radio", 2))
	if ad.get("torreta"):
		rumbo, cabeceo = a.rumbo, a.cabeceo
	else:
		rumbo, cabeceo = v.rumbo, v.cabeceo
	dx, dy, dz = geo.direccion(rumbo, cabeceo)
	adelante = radio * 0.9 if not ad.get("mira_bombas") else 0.0
	origen = (v.pos[0] + dx * adelante, v.pos[1] + dy * adelante, v.pos[2] + alto * 0.75 + dz * adelante)
	if ad.get("mira_bombas"):
		origen = (v.pos[0], v.pos[1], v.pos[2] - 2.0)
	return origen, rumbo, cabeceo


# ------------------------------------------------------------------ balas
def _rayo_esfera(o, d, c, r):
	"""t de entrada del rayo o + d*t (t en [0,1]) en la esfera, y la distancia mínima del rayo al centro."""
	fx, fy, fz = o[0] - c[0], o[1] - c[1], o[2] - c[2]
	a = d[0] * d[0] + d[1] * d[1] + d[2] * d[2]
	b = fx * d[0] + fy * d[1] + fz * d[2]
	tmin = max(0.0, min(1.0, -b / a)) if a > 0 else 0.0
	px, py, pz = fx + d[0] * tmin, fy + d[1] * tmin, fz + d[2] * tmin
	dmin = math.sqrt(px * px + py * py + pz * pz)
	if dmin > r:
		return None, dmin, tmin
	cc = fx * fx + fy * fy + fz * fz - r * r
	disc = b * b - a * cc
	t = (-b - math.sqrt(max(disc, 0))) / a
	return (t if 0 <= t <= 1 else tmin), dmin, tmin


def objetivos_soldado(sim: "Simulacion", s: Soldado):
	"""(centro, radio) de un soldado que se puede alcanzar, o None si va a cubierto en un vehículo."""
	if not s.vivo:
		return None
	if s.vehiculo is not None:
		v = sim.vehiculos.get(s.vehiculo)
		if v is None:
			return None
		ads = v.datos.get("asientos", [])
		ad = ads[s.asiento] if s.asiento < len(ads) else {}
		if ad.get("protegido") or submarinos.sumergido(v):
			return None
		return ((v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.9), 0.5)
	r = 0.5 if s.postura != "tumbado" else 0.45
	return (s.pecho, r)


class Bala:
	"""Una bala en vuelo (1.4.8). No es una entidad: no va en la instantánea; lo que se oye son sus eventos."""
	__slots__ = ("pos", "vel", "origen", "tirador", "equipo", "arma", "d", "v0", "cb", "pen0", "frag", "alcance", "recorrido", "t",
				 "excluir", "rebotada", "avisados", "daño_mult")

	def velocidad(self) -> float:
		v = self.vel
		return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def bala(sim: "Simulacion", tirador: Soldado, origen, rumbo, cabeceo, d: dict, arma: str, disp: float, excluir_vehiculo=None,
		 vel_base=(0.0, 0.0, 0.0)) -> Bala:
	"""Dispara una bala: sale con la velocidad de su arma (más la del vehículo desde el que se dispara) y vuela en
	paso_balas(). La dispersión es la de siempre (postura, movimiento, supresión)."""
	rumbo += sim.rng.gauss(0, disp * 0.5)
	cabeceo += sim.rng.gauss(0, disp * 0.5)
	v0, cb, pen = balistica.parametros(d)
	dx, dy, dz = geo.direccion(rumbo, cabeceo)
	b = Bala()
	b.pos = [float(origen[0]), float(origen[1]), float(origen[2])]
	b.vel = [dx * v0 + vel_base[0], dy * v0 + vel_base[1], dz * v0 + vel_base[2]]
	b.origen = [round(float(c), 1) for c in origen]
	b.tirador = tirador.id
	b.equipo = tirador.equipo
	b.arma = arma
	b.d = d
	b.v0, b.cb, b.pen0 = v0, cb, pen
	b.frag = balistica.fragilidad(d)
	b.alcance = float(d.get("alcance", 100))
	b.recorrido = 0.0
	b.t = 0.0
	b.excluir = excluir_vehiculo
	b.rebotada = False
	b.avisados = None
	b.daño_mult = 1.0
	sim.balas.append(b)
	return b


def _material_impacto(sim, g, punto) -> str:
	"""El material que suena donde pega una bala que se para (o que entra en algo)."""
	if g[1] == "edificio":
		return {"madera": "madera", "ladrillo": "piedra", "piedra": "piedra", "hormigon": "hormigon", "adobe": "tierra"}.get(g[2].material, "piedra")
	if g[1] == "obstaculo":
		return g[2].material
	if g[1] == "agua":
		return "agua"
	sup = sim.mapa.superficie_terreno(punto[0], punto[1])
	return {2: "arena", 3: "piedra", 5: "piedra", 9: "hormigon", 7: "madera"}.get(sup, "tierra")


def _salida_cilindro(a, u, o) -> float:
	"""Metros desde a (dentro o en el borde de un cilindro) hasta salir de él siguiendo u (unitaria, horizontal)."""
	fx, fy = a[0] - o.x, a[1] - o.y
	aa = u[0] * u[0] + u[1] * u[1]
	if aa < 1e-9:
		return 0.3
	b = 2 * (fx * u[0] + fy * u[1])
	c = fx * fx + fy * fy - o.radio * o.radio
	disc = b * b - 4 * aa * c
	if disc <= 0:
		return 0.3
	return max(0.3, (-b + math.sqrt(disc)) / (2 * aa))


def paso_balas(sim: "Simulacion", dt: float) -> None:
	"""Mueve todas las balas en vuelo: integra su trayectoria (balistica.integrar) y resuelve lo que encuentran en el
	tramo recorrido en este paso (soldados, vehículos, objetivos, edificios, obstáculos, terreno y agua), con las que
	atraviesan materiales blandos y las que pasan cerca de alguien («bala_pasa» en el punto de máximo acercamiento)."""
	balas = sim.balas
	if not balas:
		return
	viento = clima.vector_viento(sim)
	blancos = []
	for o in sim.soldados.values():
		if not o.vivo:
			continue
		obj = objetivos_soldado(sim, o)
		if obj is not None:
			blancos.append((o, obj[0], obj[1]))
	vivas = []
	nuevas: list = []
	for b in balas:
		try:
			if _avanzar_bala(sim, b, dt, viento, blancos, nuevas):
				vivas.append(b)
		except Exception:
			import logging
			logging.getLogger("simulacion").exception("Fallo al mover una bala")
	sim.balas = vivas + nuevas


def _avanzar_bala(sim, b: Bala, dt: float, viento, blancos, nuevas) -> bool:
	"""Un paso de una bala. Devuelve si sigue volando."""
	p0 = (b.pos[0], b.pos[1], b.pos[2])
	v_ini = b.velocidad()
	balistica.integrar(b.pos, b.vel, b.cb, viento, dt)
	b.t += dt
	v_fin = b.velocidad()
	p1 = [b.pos[0], b.pos[1], b.pos[2]]
	sx, sy, sz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
	largo = math.sqrt(sx * sx + sy * sy + sz * sz)
	if largo < 1e-6:
		return False
	acaba = False
	resto = b.alcance - b.recorrido
	if largo > resto:
		f = max(0.0, resto) / largo
		p1 = [p0[0] + sx * f, p0[1] + sy * f, p0[2] + sz * f]
		acaba = True
	u = (sx / largo, sy / largo, sz / largo)
	a = p0
	parada = None                                  # punto donde se para la bala (o None)
	golpeado = None
	for _ in range(4):                             # cada vuelta, un material blando atravesado
		seg = (p1[0] - a[0], p1[1] - a[1], p1[2] - a[2])
		g = sim.mapa.rayo(a, p1, paso=2.5)
		t_mapa = g[0] if g else 1.0
		mejor = None
		minx, maxx = min(a[0], p1[0]) - 1.0, max(a[0], p1[0]) + 1.0
		miny, maxy = min(a[1], p1[1]) - 1.0, max(a[1], p1[1]) + 1.0
		for (o, c, r) in blancos:
			if o.id == b.tirador or not o.vivo or not (minx <= c[0] <= maxx and miny <= c[1] <= maxy):
				continue
			t, _, _ = _rayo_esfera(a, seg, c, r)
			if t is not None and t <= t_mapa and (mejor is None or t < mejor[0]):
				mejor = (t, "soldado", o)
		for v in sim.vehiculos.values():
			if v.destruido or v.id == b.excluir or submarinos.sumergido(v):
				continue                                 # 1.4.11: la bala no llega a un submarino sumergido
			rv = float(v.datos.get("radio", 2)) * 0.85
			if not (minx - rv <= v.pos[0] <= maxx + rv and miny - rv <= v.pos[1] <= maxy + rv):
				continue
			c = (v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.5)
			t, _, _ = _rayo_esfera(a, seg, c, rv)
			if t is not None and t <= t_mapa and (mejor is None or t < mejor[0]):
				mejor = (t, "vehiculo", v)
		for ob in sim.objetivos.values():
			if ob.destruido:
				continue
			t, _, _ = _rayo_esfera(a, seg, ob.pos, ob.radio)
			if t is not None and t <= t_mapa and (mejor is None or t < mejor[0]):
				mejor = (t, "objetivo", ob)
		if mejor is not None:
			t = mejor[0]
			punto = [a[0] + seg[0] * t, a[1] + seg[1] * t, a[2] + seg[2] * t]
			fr = math.dist(p0, punto) / largo
			vel = (v_ini + (v_fin - v_ini) * fr) * b.daño_mult
			golpeado = mejor[2]
			_bala_pega(sim, b, mejor[1], mejor[2], punto, vel, u, nuevas)
			parada = punto
			break
		if g is None:
			break
		punto = [a[0] + seg[0] * t_mapa, a[1] + seg[1] * t_mapa, a[2] + seg[2] * t_mapa]
		material = _material_impacto(sim, g, punto)
		blando = ""
		if g[1] == "obstaculo":
			blando = balistica.material_bala_obstaculo(g[2])
		elif g[1] == "edificio":
			blando = balistica.material_bala_edificio(g[2])
		fr = math.dist(p0, punto) / largo
		vel = v_ini + (v_fin - v_ini) * fr
		sale = balistica.atravesar(vel, blando, b.frag) if blando else 0.0
		sim.evento("impacto", pos=[round(c, 1) for c in punto], material=material, arma=b.arma, quien=b.tirador,
				   **({"atraviesa": True, "material_bala": blando} if sale > 0 else {}))
		if sale <= 0:
			parada = punto
			break
		# Atraviesa: sigue con menos velocidad desde el otro lado (una pared, o el grosor del seto o la cerca).
		k = sale / max(vel, 1.0)
		b.vel = [b.vel[0] * k, b.vel[1] * k, b.vel[2] * k]
		v_fin *= k
		v_ini *= k
		grosor = _salida_cilindro(punto, u, g[2]) if g[1] == "obstaculo" else 0.35
		a = (punto[0] + u[0] * grosor, punto[1] + u[1] * grosor, punto[2] + u[2] * grosor)
		if math.dist(p0, a) >= math.dist(p0, p1):
			p1 = list(a)
			b.pos = list(a)
			break
	fin = parada if parada is not None else p1
	_balas_cerca(sim, b, p0, fin, blancos, golpeado, parada is not None or acaba, v_ini, v_fin, largo)
	b.recorrido += math.dist(p0, fin)
	if parada is not None or acaba:
		return False
	if b.t >= balistica.VIDA_MAXIMA_S or v_fin < balistica.VELOCIDAD_MINIMA or b.pos[2] < -40:
		return False
	return sim.mapa.dentro_mapa(b.pos[0], b.pos[1], -300)


def _balas_cerca(sim, b: Bala, p0, p1, blancos, golpeado, termina: bool, v_ini: float, v_fin: float, largo: float) -> None:
	"""«bala_pasa»: para cada soldado cerca de la trayectoria, el punto de máximo acercamiento (CPA) a su cabeza. Se
	avisa en el tramo en que la bala pasa de verdad por ese punto (o donde se para, si se para antes)."""
	seg = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
	l2 = seg[0] * seg[0] + seg[1] * seg[1] + seg[2] * seg[2]
	if l2 < 1e-9:
		return
	minx, maxx = min(p0[0], p1[0]) - 5.0, max(p0[0], p1[0]) + 5.0
	miny, maxy = min(p0[1], p1[1]) - 5.0, max(p0[1], p1[1]) + 5.0
	for (o, c, r) in blancos:
		if o.id == b.tirador or o is golpeado or not o.vivo or not (minx <= c[0] <= maxx and miny <= c[1] <= maxy):
			continue
		if b.avisados is not None and o.id in b.avisados:
			continue
		cab = o.ojos if o.vehiculo is None else c
		t = ((cab[0] - p0[0]) * seg[0] + (cab[1] - p0[1]) * seg[1] + (cab[2] - p0[2]) * seg[2]) / l2
		if t < 0.0:
			continue                                     # ya pasó por ahí en un tramo anterior (o está detrás del tirador)
		if t >= 1.0 and not termina:
			continue                                     # el punto más cercano llega en el tramo siguiente
		t = max(0.0, min(1.0, t))
		q = (p0[0] + seg[0] * t, p0[1] + seg[1] * t, p0[2] + seg[2] * t)
		dist = math.dist(q, cab)
		if dist > 5.0 or dist <= r * 0.6:
			continue
		if o.equipo == b.equipo:
			continue                                     # como antes: solo avisan (y suprimen) las balas enemigas
		if b.avisados is None:
			b.avisados = set()
		b.avisados.add(o.id)
		if dist < 3.0:
			o.supresion = min(1.0, o.supresion + 0.25)
		if o.es_bot:
			continue                                     # los bots no necesitan el evento (solo la supresión)
		vel = v_ini + (v_fin - v_ini) * (t * math.sqrt(l2) / max(largo, 1e-6))
		n = math.sqrt(l2)
		sim.evento("bala_pasa", para=o.id, pos=[round(q[0], 2), round(q[1], 2), round(q[2], 2)], desde=list(b.origen),
				   supersonica=vel > balistica.VELOCIDAD_SONIDO, distancia=round(dist, 2), velocidad=round(vel),
				   dir=[round(seg[0] / n, 3), round(seg[1] / n, 3), round(seg[2] / n, 3)], arma=b.arma, quien=b.tirador)


def _bala_pega(sim, b: Bala, tipo: str, cosa, punto, vel: float, u, nuevas) -> None:
	d = b.d
	tirador = sim.soldados.get(b.tirador)
	energia = max(0.2, min(1.0, (vel / max(b.v0, 1.0)) ** 2))       # el daño baja con la energía que le queda
	if tipo == "soldado":
		sim.dañar_soldado(cosa, float(d.get("daño", 20)) * energia, tirador, b.arma, b.origen)
		sim.evento("impacto", pos=[round(c, 2) for c in punto], material="carne", arma=b.arma, quien=b.tirador)
	elif tipo == "vehiculo":
		_bala_vehiculo(sim, b, cosa, punto, vel, u, energia, tirador, nuevas)
	elif tipo == "objetivo":
		_dañar_objetivo(sim, cosa, float(d.get("daño", 5)) * 0.1, tirador)
		sim.evento("impacto", pos=[round(c, 2) for c in punto], material="metal", arma=b.arma, quien=b.tirador)


def _bala_vehiculo(sim, b: Bala, v, punto, vel: float, u, energia: float, tirador, nuevas) -> None:
	d = b.d
	nivel = int(v.datos.get("blindaje", 0) or 0)
	zona_f = 1.0
	if blindaje.tiene_zonas(v):
		pen = blindaje.penetracion_bala(b.pen0, vel, b.v0)
		r = blindaje.resolver(v, u, pen)
		blindaje.evento_impacto(sim, v, r, punto, b.tirador, b.arma, pen)
		if not r["penetra"]:
			sim.evento("impacto", pos=[round(c, 2) for c in punto], material="metal", arma=b.arma, quien=b.tirador, rebote=r["rebota"])
			if r["rebota"] and not b.rebotada and vel > 200:
				nd = blindaje.reflejar(u, r["normal"])
				nb = Bala()
				for k in Bala.__slots__:
					setattr(nb, k, getattr(b, k))
				nv = vel * 0.45
				nb.pos = [punto[0] + nd[0] * 0.3, punto[1] + nd[1] * 0.3, punto[2] + nd[2] * 0.3]
				nb.vel = [nd[0] * nv, nd[1] * nv, nd[2] * nv]
				nb.origen = [round(c, 1) for c in punto]
				nb.alcance, nb.recorrido, nb.t = 150.0, 0.0, 0.0
				nb.excluir, nb.rebotada, nb.avisados = v.id, True, None
				nuevas.append(nb)
			return
		zona_f = blindaje.DAÑO_ZONA.get(r["zona"], 1.0)
		if b.pen0 >= 20:
			blindaje.tirar_subsistema(sim, v, r["zona"])     # los fusiles antitanque y las de 12,7 rompen cosas
	daño = float(d.get("daño_vehiculo", 5)) * factor_blindaje(d, nivel) * energia * zona_f
	sim.dañar_vehiculo(v, daño, tirador, b.arma, b.origen)
	sim.evento("impacto", pos=[round(c, 2) for c in punto], material="metal" if nivel else "chapa", arma=b.arma, quien=b.tirador)


# ------------------------------------------------------------------ lanzallamas y mortero
def llamarada(sim: "Simulacion", s: Soldado, origen, rumbo: float, d: dict, arma: str) -> None:
	"""Un golpe de fuego del lanzallamas: quema a todo lo que esté en un cono corto delante, también dentro de búnkeres
	(el fuego entra por las troneras), pero no a través de muros macizos."""
	alcance = float(d.get("alcance", 25))
	cono = float(d.get("cono", 9))
	for o in list(sim.soldados.values()):
		if not o.vivo or o.id == s.id or o.equipo == s.equipo:
			continue
		dist = distancia(o.pos, s.pos)
		if dist > alcance or dist < 0.1:
			continue
		rel = abs(geo.dif_angulo(rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1])))
		if rel > cono + 25 * (1 - dist / alcance):
			continue
		if dist > 4 and not sim.mapa.vision(origen, o.pecho):
			continue
		if o.vehiculo is not None and objetivos_soldado(sim, o) is None:
			v = sim.vehiculos.get(o.vehiculo)
			if v is not None:
				sim.dañar_vehiculo(v, float(d.get("daño_vehiculo", 3)) * factor_blindaje(d, int(v.datos.get("blindaje", 0))), s, arma, origen)
			continue
		sim.dañar_soldado(o, float(d.get("daño", 9)) * (1.0 - 0.4 * dist / alcance), s, arma, origen)
		o.supresion = min(1.0, o.supresion + 0.3)
		if sim.rng.random() < 0.08:
			sim.evento("ardiendo", pos=[round(v, 1) for v in o.pecho], quien=o.id)
	for ob in sim.objetivos.values():
		if not ob.destruido and distancia(ob.pos, s.pos) < alcance:
			_dañar_objetivo(sim, ob, float(d.get("daño", 9)) * 0.5, s)


OBSERVACION_S = 60.0       # segundos que vale el punto que marca un observador con los prismáticos
CONO_OBSERVADOR = 35.0     # grados a cada lado del rumbo del mortero para tirar al punto del observador


def observacion(sim, equipo: str) -> dict | None:
	"""El punto que marcó con los prismáticos un observador del equipo, si sigue vigente."""
	o = sim.__dict__.get("observacion", {}).get(equipo)
	return o if o and o["hasta"] > sim.t else None


def _disparar_mortero(sim: "Simulacion", s: Soldado, origen, rumbo: float, d: dict, arma: str) -> None:
	"""El mortero busca solo la distancia: la del enemigo más cercano que tengas delante (o que esté marcado), y si no
	hay ninguno, 120 metros. El proyectil sube en parábola alta y cae con dispersión.

	1.4.11 (foro, Def-Leppard): si un observador de tu equipo ha marcado enemigos con los prismáticos y miras más o
	menos hacia allí (35 grados a cada lado), el mortero tira a ese punto, en distancia y en dirección. Tras cada
	impacto el observador dice si ha caído largo, corto o a un lado, y cada disparo sobre el mismo punto se afina
	(el horquillado de los morteros de verdad)."""
	alcance = float(d.get("alcance", 300))
	minimo = float(d.get("alcance_min", 40))
	obs = observacion(sim, s.equipo)
	if obs is not None:
		dist_o = math.hypot(obs["pos"][0] - s.pos[0], obs["pos"][1] - s.pos[1])
		rumbo_o = geo.rumbo_hacia(s.pos[0], s.pos[1], obs["pos"][0], obs["pos"][1])
		if minimo <= dist_o <= alcance and abs(geo.dif_angulo(rumbo, rumbo_o)) <= CONO_OBSERVADOR:
			afinado = max(0.25, 1.0 - 0.25 * obs["disparos"])
			obs["disparos"] += 1
			dist = dist_o + sim.rng.gauss(0, float(d.get("dispersion", 6)) * afinado)
			dist = max(minimo * 0.8, min(alcance, dist))
			rumbo = rumbo_o + sim.rng.gauss(0, 1.5 * afinado)
			p = _lanzar_mortero(sim, s, origen, rumbo, dist, d, arma)
			p.__dict__["observado"] = list(obs["pos"])
			sim.evento("mortero", para=s.id, quien=s.id, distancia=int(dist_o),
					   observador="" if obs["quien"] == s.id else obs["nombre"])
			return
	mejor = None
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == s.equipo:
			continue
		dist = math.hypot(o.pos[0] - s.pos[0], o.pos[1] - s.pos[1])
		if not minimo <= dist <= alcance:
			continue
		rel = abs(geo.dif_angulo(rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1])))
		marcado = o.marcado_hasta > sim.t
		if rel < (20 if marcado else 12) and (mejor is None or dist < mejor):
			mejor = dist
	dist = mejor if mejor is not None else min(alcance, max(minimo, 120.0))
	dist += sim.rng.gauss(0, float(d.get("dispersion", 6)))
	dist = max(minimo * 0.8, min(alcance, dist))
	_lanzar_mortero(sim, s, origen, rumbo + sim.rng.gauss(0, 1.5), dist, d, arma)
	sim.evento("mortero", para=s.id, quien=s.id, distancia=int(dist))


def _lanzar_mortero(sim, s: Soldado, origen, rumbo: float, dist: float, d: dict, arma: str) -> Proyectil:
	ang = math.radians(65)
	g = GRAVEDAD * float(d.get("gravedad", 1.0))
	v0 = math.sqrt(max(1.0, dist * g / math.sin(2 * ang)))
	dx, dy, _ = geo.direccion(rumbo, 0)
	vel = [dx * v0 * math.cos(ang), dy * v0 * math.cos(ang), v0 * math.sin(ang)]
	p = Proyectil(sim.nuevo_id(), arma, list(origen), vel, s.id, s.equipo)
	sim.proyectiles[p.id] = p
	return p


def _corregir_observador(sim, p: Proyectil, punto) -> None:
	"""Dónde ha caído el mortero respecto al punto del observador, visto desde el mortero: largo o corto, y a qué lado."""
	s = sim.soldados.get(p.dueño)
	blanco = p.__dict__.get("observado")
	if s is None or not blanco:
		return
	rumbo_b = geo.rumbo_hacia(s.pos[0], s.pos[1], blanco[0], blanco[1])
	dx, dy = punto[0] - blanco[0], punto[1] - blanco[1]
	ax, ay, _ = geo.direccion(rumbo_b, 0)
	largo = dx * ax + dy * ay                       # + largo, - corto
	lado = dx * ay - dy * ax                        # + derecha, - izquierda (mirando hacia el blanco)
	obs = observacion(sim, s.equipo)
	sim.evento("observador", para=s.id, largo=int(round(largo)), lado=int(round(lado)),
			   nombre="" if obs is None or obs["quien"] == s.id else obs["nombre"])


# ------------------------------------------------------------------ proyectiles
def _lanzar_proyectil(sim, s, origen, rumbo, cabeceo, d, arma, disp, vel_base, excluir) -> None:
	rumbo += sim.rng.gauss(0, disp * 0.5)
	cabeceo += sim.rng.gauss(0, disp * 0.5)
	vel = float(d.get("velocidad", 100))
	dx, dy, dz = geo.direccion(rumbo, cabeceo)
	if d.get("hereda_velocidad"):
		v = list(vel_base)
	else:
		v = [dx * vel + vel_base[0] * 0.2, dy * vel + vel_base[1] * 0.2, dz * vel + vel_base[2] * 0.2]
	p = Proyectil(sim.nuevo_id(), arma, list(origen), v, s.id, s.equipo, vehiculo=excluir)
	sim.proyectiles[p.id] = p
	if d.get("arquetipo") == "bomba":
		sim.evento("bomba_cae", pos=list(origen), proyectil=p.id, equipo=s.equipo)


# Lanzamiento de granadas (1.4.7, foro; FM 3-23.30 del Ejército de EE. UU.): de pie un soldado medio lanza 30-40 metros
# en arco, a unos 40 grados; de rodillas, algo menos, y tumbado, la mitad. Con un blanco elegido, la granada va hacia él
# (lo que hace el soldado de verdad: mira y lanza); sin blanco, cae delante, más cerca cuanto más bajas la mira.
ANGULO_LANZAMIENTO = 40.0
ALCANCE_POSTURA = {"pie": 1.0, "agachado": 0.8, "tumbado": 0.5}


def alcance_granada(d: dict, postura: str = "pie") -> float:
	"""Metros a los que llega una granada de mano según la postura de quien la lanza."""
	return float(d.get("alcance_lanzamiento", 30)) * ALCANCE_POSTURA.get(postura, 1.0)


def _velocidad_para(distancia: float, desnivel: float) -> float:
	"""Velocidad de salida para caer a «distancia» metros con el ángulo de lanzamiento (desnivel: destino menos mano)."""
	a = math.radians(ANGULO_LANZAMIENTO)
	den = 2 * math.cos(a) ** 2 * (distancia * math.tan(a) - desnivel)
	if den <= 0.05:
		return 6.0
	return math.sqrt(GRAVEDAD * distancia ** 2 / den)


def _lanzar_granada(sim, s, arma, d, destino=None) -> None:
	o = s.ojos
	maximo = alcance_granada(d, s.postura)
	if destino is not None:
		dist = math.hypot(destino[0] - o[0], destino[1] - o[1])
		rumbo = geo.rumbo_hacia(o[0], o[1], destino[0], destino[1]) if dist > 0.5 else s.rumbo
		dist = min(dist, maximo)
		# Nadie acierta exacto: en las prácticas del FM cuenta si estalla a menos de 5 m del blanco a 20-40 m.
		dist = max(2.0, dist + sim.rng.gauss(0, 0.05 * dist + 0.4))
		rumbo += sim.rng.gauss(0, 3.0)
		desnivel = float(destino[2]) - o[2] if math.hypot(destino[0] - o[0], destino[1] - o[1]) <= maximo else 0.0
	else:
		# Sin blanco: mirando al frente cae a unos tres cuartos del alcance; mirando arriba, más lejos; abajo, más cerca.
		dist = maximo * max(0.25, min(1.0, 0.75 + s.cabeceo / 40.0))
		rumbo = s.rumbo
		desnivel = sim.mapa.altura(o[0] + geo.direccion(rumbo)[0] * dist, o[1] + geo.direccion(rumbo)[1] * dist) - o[2]
	vel = _velocidad_para(dist, desnivel)
	dx, dy, dz = geo.direccion(rumbo, ANGULO_LANZAMIENTO)
	p = Proyectil(sim.nuevo_id(), arma, [o[0], o[1], o[2]], [dx * vel, dy * vel, dz * vel], s.id, s.equipo, mecha=float(d.get("mecha", 3.5)))
	sim.proyectiles[p.id] = p


def lanzar_granada_rapida(sim, s, destino=None) -> None:
	"""Lanzar una granada sin cambiar de arma (tecla propia); con destino, hacia ese punto (el blanco elegido)."""
	if s.vehiculo is not None:
		return
	for i, r in enumerate(s.ranuras):
		if datos.generico(r.arma) == "granada":
			if r.cargador <= 0 and r.reserva <= 0:
				sim.evento("sin_municion", para=s.id, arma=r.arma)
				return
			if sim.t < s.prox_disparo:
				return
			if r.cargador <= 0:
				r.reserva -= 1
				r.cargador = 1
			r.cargador -= 1
			if r.reserva > 0:
				r.reserva -= 1
				r.cargador = 1
			s.prox_disparo = sim.t + 1.0
			sim.evento("disparo", quien=s.id, arma=r.arma, pos=list(s.ojos), equipo=s.equipo, rumbo=round(s.rumbo, 1))
			_lanzar_granada(sim, s, r.arma, r.datos, destino)
			return
	sim.evento("aviso", para=s.id, texto="sin_granadas")


def _colocar_carga(sim, s, arma, d) -> None:
	"""Una carga explosiva a los pies, con su temporizador: hay que alejarse. Sirve para sabotear objetivos y vehículos."""
	dx, dy, _ = geo.direccion(s.rumbo)
	x, y = s.pos[0] + dx * 0.8, s.pos[1] + dy * 0.8
	z = sim.mapa.suelo(x, y, s.pos[2] + 0.5)[0] + 0.1
	p = Proyectil(sim.nuevo_id(), arma, [x, y, z], [0.0, 0.0, 0.0], s.id, s.equipo, mecha=float(d.get("mecha", 10.0)), parado=True)
	sim.proyectiles[p.id] = p
	sim.evento("carga_colocada", quien=s.id, para=s.id, pos=[x, y, z], segundos=p.mecha, equipo=s.equipo)


def cuchillada(sim, s, desde_ranura: bool = False) -> None:
	"""Cuchillo: golpe de frente, o eliminación silenciosa si el enemigo está de espaldas o no te ha visto."""
	if s.vehiculo is not None or not s.vivo:
		return
	if not desde_ranura:
		if sim.t < s.prox_disparo:
			return
		s.prox_disparo = sim.t + 0.7
	# 1.4.8: el arma blanca de cada ejército (el dadao chino); si no tiene, el cuchillo de combate.
	propias = datos.variantes_arma("cuchillo", sim.nacion_de(s) if hasattr(sim, "nacion_de") else "")
	d = datos.arma(propias[0] if propias else "cuchillo")
	alcance = float(d.get("alcance", 2.2))
	mejor, md = None, 1e9
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == s.equipo or o.vehiculo is not None:
			continue
		dist = math.hypot(o.pos[0] - s.pos[0], o.pos[1] - s.pos[1])
		if dist > alcance or abs(o.pos[2] - s.pos[2]) > 1.6:
			continue
		rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1]))
		if abs(rel) > 60 or dist >= md:
			continue
		mejor, md = o, dist
	sim.evento("cuchillo", quien=s.id, pos=list(s.pos), acierto=mejor is not None)
	if mejor is None:
		return
	# ¿Por la espalda o sin que te haya visto? (sin línea de visión hacia ti o mirando hacia otro lado).
	hacia_mi = geo.rumbo_hacia(mejor.pos[0], mejor.pos[1], s.pos[0], s.pos[1])
	espalda = abs(geo.dif_angulo(mejor.rumbo, hacia_mi)) > 110
	desprevenido = espalda or not sim.detectado(mejor.equipo, s.id)
	daño = float(d.get("daño_sigilo", 200)) if desprevenido else float(d.get("daño", 55))
	if desprevenido:
		mejor.__dict__["silencioso"] = True
	sim.dañar_soldado(mejor, daño, s, "cuchillo", s.pos)
	if desprevenido and not mejor.vivo:
		s.puntos += 2
		sim.evento("eliminacion_silenciosa", para=s.id, quien=s.id, victima=mejor.id, pos=list(mejor.pos))


def arma_larga(s) -> str | None:
	"""El arma larga con la que se puede dar un culatazo: la que lleva en las manos o, si no, la primera de sus ranuras."""
	larga = set(datos.arma("culata").get("armas_largas", ["fusil", "precision", "subfusil", "ametralladora", "escopeta"]))
	orden = ([s.ranura] if s.ranura else []) + list(s.ranuras)
	for r in orden:
		if r is not None and datos.arma(r.arma).get("arquetipo") in larga:
			return r.arma
	return None


def culatazo(sim, s) -> None:
	"""Culatazo (1.4.10): golpe con la culata del arma larga, a quemarropa. De frente tumba y aturde al enemigo un
	momento; por la espalda o sin que te haya visto lo deja fuera de combate."""
	if s.vehiculo is not None or not s.vivo or sim.t < s.prox_disparo:
		return
	d = datos.arma("culata")
	if arma_larga(s) is None:
		sim.evento("aviso", para=s.id, texto="sin_culata")
		return
	s.prox_disparo = sim.t + float(d.get("cadencia", 1.1))
	alcance = float(d.get("alcance", 1.9))
	mejor, md = None, 1e9
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == s.equipo or o.vehiculo is not None:
			continue
		dist = math.hypot(o.pos[0] - s.pos[0], o.pos[1] - s.pos[1])
		if dist > alcance or abs(o.pos[2] - s.pos[2]) > 1.4:
			continue
		if abs(geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1]))) > 50 or dist >= md:
			continue
		mejor, md = o, dist
	sim.evento("culata", quien=s.id, pos=list(s.pos), acierto=mejor is not None)
	if mejor is None:
		return
	hacia_mi = geo.rumbo_hacia(mejor.pos[0], mejor.pos[1], s.pos[0], s.pos[1])
	desprevenido = abs(geo.dif_angulo(mejor.rumbo, hacia_mi)) > 110 or not sim.detectado(mejor.equipo, s.id)
	daño = float(d.get("daño_sigilo", 90)) if desprevenido else float(d.get("daño", 40))
	sim.dañar_soldado(mejor, daño, s, "culata", s.pos)
	if mejor.vivo:
		mejor.prox_disparo = max(mejor.prox_disparo, sim.t + float(d.get("aturdir_s", 1.6)))   # aturdido: no dispara
		mejor.supresion = 1.0
		if mejor.postura == "pie" and not mejor.nadando:
			mejor.postura = "tumbado"
			sim.evento("postura", para=mejor.id, quien=mejor.id, postura=mejor.postura, pos=list(mejor.pos))
		sim.evento("aturdido", para=mejor.id, quien=mejor.id, por=s.id, pos=list(mejor.pos))


def _colocar_mina(sim, s, arma) -> None:
	mias = [k for k, m in sim.minas.items() if m.dueño == s.id]
	if len(mias) >= int(sim.opciones.get("max_minas", 6)):
		del sim.minas[mias[0]]
	dx, dy, _ = geo.direccion(s.rumbo)
	x, y = s.pos[0] + dx * 1.2, s.pos[1] + dy * 1.2
	m = Mina(sim.nuevo_id(), [x, y, sim.mapa.suelo(x, y, s.pos[2] + 0.5)[0]], s.equipo, s.id, arma, s.rumbo)
	sim.minas[m.id] = m
	sim.evento("mina_colocada", quien=s.id, para=s.id, pos=list(m.pos), equipo=s.equipo, arma=arma)


def _rodar_granada(sim, p, dt: float) -> None:
	"""La granada rueda por el suelo hasta pararse (rozamiento) o dar con algo; cuesta abajo rueda más."""
	vx, vy = p.rodar
	nx, ny = p.pos[0] + vx * dt, p.pos[1] + vy * dt
	z0 = sim.mapa.suelo(p.pos[0], p.pos[1], p.pos[2] + 0.5)[0]
	z1 = sim.mapa.suelo(nx, ny, p.pos[2] + 0.5)[0]
	if sim.mapa.rayo((p.pos[0], p.pos[1], p.pos[2] + 0.1), (nx, ny, z1 + 0.1), paso=0.5) is not None or z1 - z0 > 0.3:
		p.rodar = [0.0, 0.0]
		return
	pendiente = (z0 - z1) / max(0.01, math.hypot(nx - p.pos[0], ny - p.pos[1]))
	v = math.hypot(vx, vy)
	nueva = max(0.0, v - (4.0 - 6.0 * max(-0.5, min(0.5, pendiente))) * dt)
	f = nueva / v if v > 0 else 0.0
	p.rodar = [vx * f, vy * f]
	p.pos = [nx, ny, z1 + 0.1]


# ------------------------------------------------------------------ granadas que rebotan (1.4.8)
# Coeficiente de restitución por superficie (lo que conserva la velocidad normal en cada bote) y lo que se frena a lo
# largo del suelo. Piedra, hormigón y metal devuelven mucho; la madera, la cuarta parte; el barro, la nieve y la arena se
# la tragan.
RESTITUCION = {"piedra": 0.45, "hormigon": 0.45, "metal": 0.45, "roca": 0.45, "escombros": 0.35, "madera": 0.25, "camino": 0.2,
			   "hierba": 0.18, "tierra": 0.15, "arena": 0.08, "barro": 0.08, "nieve": 0.08, "vegetacion": 0.05, "agua": 0.0}
SUPERFICIE_SUELO = {0: "hierba", 1: "tierra", 2: "arena", 3: "roca", 4: "camino", 5: "piedra", 6: "agua", 7: "madera", 8: "metal",
					9: "hormigon", 10: "nieve", 11: "barro", 12: "escombros", 13: "arena"}
BOTES_MAXIMOS = 6
BOTE_MINIMO = 1.2            # m/s de rebote por debajo de los cuales la granada ya no bota: rueda


def _superficie_granada(sim, tipo: str, obj, punto, prev) -> tuple[tuple, str]:
	"""(normal hacia fuera, superficie) del sitio donde toca la granada."""
	m = sim.mapa
	if tipo == "edificio":
		e = obj
		dentro = e.dentro(prev[0], prev[1]) and e.z - 0.5 <= prev[2] <= e.techo
		caras = ((abs(punto[0] - e.x0), (-1.0, 0.0, 0.0)), (abs(punto[0] - e.x1), (1.0, 0.0, 0.0)),
				 (abs(punto[1] - e.y0), (0.0, -1.0, 0.0)), (abs(punto[1] - e.y1), (0.0, 1.0, 0.0)), (abs(punto[2] - e.techo), (0.0, 0.0, 1.0)))
		n = min(caras, key=lambda c: c[0])[1]
		if dentro:
			n = (-n[0], -n[1], -n[2])
		sup = {"madera": "madera", "ladrillo": "piedra", "piedra": "piedra", "hormigon": "hormigon", "adobe": "tierra"}.get(e.material, "piedra")
		return n, sup
	if tipo == "obstaculo":
		o = obj
		if punto[2] >= o.z + o.alto - 0.15:
			n = (0.0, 0.0, 1.0)
		else:
			dx, dy = punto[0] - o.x, punto[1] - o.y
			k = math.hypot(dx, dy) or 1.0
			n = (dx / k, dy / k, 0.0)
		if o.tipo in ("seto", "bambu", "selva"):
			sup = "vegetacion"
		elif o.tipo in ("arbol", "abeto", "palmera"):
			sup = "madera"
		else:
			sup = {"piedra": "piedra", "tierra": "tierra", "metal": "metal", "madera": "madera"}.get(o.material, "tierra")
		return n, sup
	# Suelo: terreno, plataforma o planta de un edificio. Normal por la pendiente del terreno.
	z, codigo = m.suelo(punto[0], punto[1], prev[2] + 0.3)
	n = (0.0, 0.0, 1.0)
	if m.plataforma_en(punto[0], punto[1], prev[2]) is None and m.edificio_en(punto[0], punto[1]) is None:
		h = 0.5
		gx = (m.altura(punto[0] + h, punto[1]) - m.altura(punto[0] - h, punto[1])) / (2 * h)
		gy = (m.altura(punto[0], punto[1] + h) - m.altura(punto[0], punto[1] - h)) / (2 * h)
		k = math.sqrt(gx * gx + gy * gy + 1.0)
		n = (-gx / k, -gy / k, 1.0 / k)
	sup = SUPERFICIE_SUELO.get(codigo, "tierra")
	fr = getattr(sim, "frente", None)
	if sup in ("hierba", "tierra", "camino") and fr is not None and getattr(getattr(fr, "clima", None), "barro", 0.0) > 0.5:
		sup = "barro"                               # con la lluvia, el campo es un barrizal
	return n, sup


def _vuelo_granada(sim, p, d: dict, dt: float) -> None:
	"""Vuelo de una granada con botes 3D: contra el suelo, las paredes y los obstáculos refleja su velocidad
	(v' = v − (1 + e)(v·n)n, con e de RESTITUCION) y pierde algo a lo largo; cada bote emite «granada_rebota». Cuando ya
	no bota, se queda en el suelo y rueda (_rodar_granada) hasta pararse, con su espoleta de siempre."""
	m = sim.mapa
	h = dt / 2
	for _ in range(2):
		prev = list(p.pos)
		p.vel[2] -= GRAVEDAD * h
		nuevo = [prev[0] + p.vel[0] * h, prev[1] + p.vel[1] * h, prev[2] + p.vel[2] * h]
		g = m.rayo(prev, nuevo, paso=0.5)
		suelo, _ = m.suelo(nuevo[0], nuevo[1], prev[2])
		if g is None and nuevo[2] > suelo:
			p.pos = nuevo
			continue
		if g is not None:
			t = g[0]
			punto = [prev[0] + (nuevo[0] - prev[0]) * t, prev[1] + (nuevo[1] - prev[1]) * t, prev[2] + (nuevo[2] - prev[2]) * t]
			tipo, obj = g[1], g[2]
		else:
			punto = [nuevo[0], nuevo[1], suelo]
			tipo, obj = "suelo", None
		agua = tipo == "agua" or (tipo in ("suelo", "terreno") and m.es_agua(punto[0], punto[1]))
		if tipo not in ("edificio", "obstaculo"):
			punto[2] = max(punto[2], m.suelo(punto[0], punto[1], prev[2] + 0.3)[0])   # el muestreo del rayo puede quedar bajo tierra
		n, sup = _superficie_granada(sim, tipo if tipo in ("edificio", "obstaculo") else "suelo", obj, punto, prev)
		if agua:
			sup = "agua"
		primera = not p.__dict__.get("tocado")
		if primera:
			p.__dict__["tocado"] = True
			cae = list(punto)
			cae[2] = m.suelo(punto[0], punto[1], prev[2])[0] + 0.1 if tipo not in ("edificio", "obstaculo") else punto[2]
			sim.evento("granada_cae", pos=[round(c, 2) for c in cae], agua=agua, quien=p.dueño)
			for o in sim.soldados.values():
				if o.vivo and distancia(o.pos, cae) < 11:
					sim.evento("granada_cerca", para=o.id, pos=[round(c, 2) for c in cae], quien=p.dueño, radio=float(d.get("radio", 8)))
		vn = p.vel[0] * n[0] + p.vel[1] * n[1] + p.vel[2] * n[2]
		e = 0.0 if agua else RESTITUCION.get(sup, 0.2)
		botes = int(p.__dict__.get("botes", 0))
		if d.get("impacto") and primera:
			p.mecha = 0.0                              # espoleta de percusión (SRCM 35): estalla al tocar
		if vn < 0:
			vt = (p.vel[0] - vn * n[0], p.vel[1] - vn * n[1], p.vel[2] - vn * n[2])
			roce = 0.75 if e >= 0.3 else 0.55 if e >= 0.15 else 0.35       # lo que conserva a lo largo
			nueva = [vt[0] * roce - e * vn * n[0], vt[1] * roce - e * vn * n[1], vt[2] * roce - e * vn * n[2]]
			fuerza = min(1.0, -vn / 12.0)
			if fuerza > 0.03 and not agua:
				sim.evento("granada_rebota", pos=[round(c, 2) for c in punto], superficie=sup, fuerza=round(fuerza, 2), quien=p.dueño,
						   bote=botes + 1)
			p.__dict__["botes"] = botes + 1
			p.vel = nueva
		p.pos = [punto[0] + n[0] * 0.05, punto[1] + n[1] * 0.05, punto[2] + n[2] * 0.05]
		if vn >= 0 and not agua and p.mecha > 0.0:
			return                                     # ya se alejaba de la superficie: solo se despega
		rebote = -vn * e
		if agua or p.mecha <= 0.0 or (rebote < BOTE_MINIMO and n[2] > 0.6) or botes + 1 >= BOTES_MAXIMOS:
			p.parado = True
			p.pos[2] = m.suelo(p.pos[0], p.pos[1], p.pos[2] + 0.3)[0] + 0.1
			p.__dict__["rodar"] = [0.0, 0.0] if agua else [p.vel[0] * 0.6, p.vel[1] * 0.6]
			p.vel = [0.0, 0.0, 0.0]
		return


def paso_proyectiles(sim: "Simulacion", dt: float) -> None:
	for pid in list(sim.proyectiles):
		p = sim.proyectiles.get(pid)
		if p is None:
			continue
		d = datos.arma(p.arma)
		p.t += dt
		if d.get("modo") in ("lanzar", "carga"):
			p.mecha -= dt
			if not p.parado:
				_vuelo_granada(sim, p, d, dt)
			elif p.__dict__.get("rodar") and (abs(p.rodar[0]) + abs(p.rodar[1])) > 0.05:
				_rodar_granada(sim, p, dt)
			if p.mecha <= 0:
				del sim.proyectiles[pid]
				explosion(sim, p.pos, float(d.get("radio", 8)), float(d.get("daño", 100)), float(d.get("daño_vehiculo", 80)),
						  sim.soldados.get(p.dueño), p.arma, arma_d=d)
			continue
		prev = list(p.pos)
		p.vel[2] -= GRAVEDAD * float(d.get("gravedad", 1.0)) * dt
		wx, wy = clima.vector_viento(sim)                     # 1.4.8: el viento desvía morteros, obuses y bombas
		if (wx or wy) and d.get("modo") != "torpedo":
			p.vel[0] += wx * VIENTO_PROYECTIL * dt
			p.vel[1] += wy * VIENTO_PROYECTIL * dt
		p.pos = [p.pos[0] + p.vel[0] * dt, p.pos[1] + p.vel[1] * dt, p.pos[2] + p.vel[2] * dt]
		p.__dict__["recorrido"] = p.__dict__.get("recorrido", 0.0) + math.dist(prev, p.pos)
		punto = None
		directo = None
		g = sim.mapa.rayo(prev, p.pos, paso=2.0)
		if g is not None:
			t = g[0]
			punto = [prev[0] + (p.pos[0] - prev[0]) * t, prev[1] + (p.pos[1] - prev[1]) * t, prev[2] + (p.pos[2] - prev[2]) * t]
		seg = (p.pos[0] - prev[0], p.pos[1] - prev[1], p.pos[2] - prev[2])
		for v in sim.vehiculos.values():
			if v.destruido or v.id == p.vehiculo and p.t < 1.0 or submarinos.sumergido(v):
				continue
			c = (v.pos[0], v.pos[1], v.pos[2] + float(v.datos.get("alto", 2)) * 0.5)
			radio = float(v.datos.get("radio", 2))
			if v.tipo == "portaaviones":
				c = (v.pos[0], v.pos[1], v.pos[2] + 9)
				radio = 40
			t, dmin, _ = _rayo_esfera(prev, seg, c, radio)
			prox = float(d.get("proximidad", 0))
			if t is None and prox and v.categoria == "aire" and v.equipo != p.equipo and dmin < prox:
				t = 0.5
			if t is not None:
				punto = [prev[0] + seg[0] * t, prev[1] + seg[1] * t, prev[2] + seg[2] * t]
				directo = v
				break
		if directo is None:
			for o in sim.soldados.values():
				if not o.vivo or o.id == p.dueño:
					continue
				obj = objetivos_soldado(sim, o)
				if obj is None:
					continue
				t, _, _ = _rayo_esfera(prev, seg, obj[0], obj[1])
				if t is not None:
					punto = [prev[0] + seg[0] * t, prev[1] + seg[1] * t, prev[2] + seg[2] * t]
					break
		if punto is None and (p.t > 25 or not sim.mapa.dentro_mapa(p.pos[0], p.pos[1], -200) or p.pos[2] < -30):
			del sim.proyectiles[pid]
			continue
		if punto is not None and d.get("armado_min") and p.t * float(d.get("velocidad", 60)) < float(d["armado_min"]):
			# Granada de 40 mm del M79: se arma tras recorrer 14-27 metros; más cerca golpea pero no estalla.
			del sim.proyectiles[pid]
			sim.evento("sin_armar", pos=[round(v, 1) for v in punto], quien=p.dueño, para=p.dueño)
			if directo is None:
				for o in sim.soldados.values():
					if o.vivo and o.id != p.dueño and distancia(o.pecho, punto) < 0.8:
						sim.dañar_soldado(o, 35.0, sim.soldados.get(p.dueño), p.arma, prev)   # el golpe del proyectil
						break
			continue
		if punto is not None:
			del sim.proyectiles[pid]
			if p.__dict__.get("observado"):
				_corregir_observador(sim, p, punto)
			atacante = sim.soldados.get(p.dueño)
			if directo is not None and blindaje.tiene_zonas(directo):
				_proyectil_contra_blindaje(sim, p, d, directo, punto, prev, atacante)
				continue
			if directo is not None:
				sim.dañar_vehiculo(directo, float(d.get("daño_vehiculo", 100)) * factor_blindaje(d, int(directo.datos.get("blindaje", 0))), atacante, p.arma, prev)
			explosion(sim, punto, float(d.get("radio", 5)), float(d.get("daño", 100)), float(d.get("daño_vehiculo", 100)) * (0.35 if directo else 1.0),
					  atacante, p.arma, arma_d=d, excluir_vehiculo=directo.id if directo else None)


def _proyectil_contra_blindaje(sim, p, d: dict, v, punto, prev, atacante) -> None:
	"""Un proyectil que da de lleno en un blindado: cara, ángulo y penetración (blindaje.py). Si entra, daño completo
	(según la cara) y quizá un subsistema roto; si rebota, sale desviado como proyectil nuevo y estalla donde caiga; si
	se deshace contra el acero, estalla fuera y solo sacude."""
	n = math.sqrt(p.vel[0] ** 2 + p.vel[1] ** 2 + p.vel[2] ** 2) or 1.0
	u = (p.vel[0] / n, p.vel[1] / n, p.vel[2] / n)
	hueca = d.get("arquetipo") in blindaje.CARGA_HUECA
	pen = blindaje.penetracion_proyectil(d, p.__dict__.get("recorrido", 0.0))
	r = blindaje.resolver(v, u, pen, hueca)
	blindaje.evento_impacto(sim, v, r, punto, p.dueño, p.arma, pen)
	base = float(d.get("daño_vehiculo", 100)) * factor_blindaje(d, int(v.datos.get("blindaje", 0)))
	radio, daño, daño_veh = float(d.get("radio", 5)), float(d.get("daño", 100)), float(d.get("daño_vehiculo", 100))
	if r["penetra"]:
		sim.dañar_vehiculo(v, base * blindaje.DAÑO_ZONA.get(r["zona"], 1.0), atacante, p.arma, prev)
		if not v.destruido:
			blindaje.tirar_subsistema(sim, v, r["zona"])
		explosion(sim, punto, radio, daño, daño_veh * 0.35, atacante, p.arma, arma_d=d, excluir_vehiculo=v.id)
	elif r["rebota"] and not p.__dict__.get("rebotado"):
		nd = blindaje.reflejar(u, r["normal"])
		nv = n * 0.55
		q = Proyectil(sim.nuevo_id(), p.arma, [punto[0] + nd[0] * 0.6, punto[1] + nd[1] * 0.6, punto[2] + nd[2] * 0.6],
					  [nd[0] * nv, nd[1] * nv, nd[2] * nv], p.dueño, p.equipo, vehiculo=v.id)
		q.__dict__["rebotado"] = True
		q.__dict__["recorrido"] = p.__dict__.get("recorrido", 0.0)
		sim.proyectiles[q.id] = q
	else:
		sim.dañar_vehiculo(v, base * 0.1, atacante, p.arma, prev)
		explosion(sim, punto, radio, daño, daño_veh * 0.35, atacante, p.arma, arma_d=d, excluir_vehiculo=v.id)


def explosion(sim: "Simulacion", pos, radio: float, daño: float, daño_veh: float, atacante, arma: str, arma_d: dict | None = None,
			  sin_evento: bool = False, excluir_vehiculo=None) -> None:
	d = arma_d or datos.arma(arma)
	agua = sim.mapa.es_agua(pos[0], pos[1]) and pos[2] < 1.0
	if not sin_evento:
		sim.evento("explosion", pos=[round(v, 1) for v in pos], arma=arma, radio=radio, agua=agua)
	if sim.tuneles and radio >= 4:
		sim.derrumbar_tuneles(pos, radio, atacante)
	if not agua:
		pistas.explosion(sim, pos, radio, arma, atacante)     # 1.4.10: cráteres en la pista enemiga
	nap = d.get("napalm")
	if nap and not agua:
		# Napalm: la zona arde un buen rato y quema a quien entre o se quede (también dentro de trincheras y búnkeres).
		inc = {"pos": [round(v, 1) for v in pos], "radio": float(nap.get("radio", 22)), "hasta": sim.t + float(nap.get("duracion", 18)),
			   "dueño": atacante.id if atacante else None, "equipo": atacante.equipo if atacante else "", "arma": arma, "daño": float(nap.get("daño", 14))}
		sim.incendios.append(inc)
		sim.evento("incendio", pos=inc["pos"], radio=inc["radio"], duracion=float(nap.get("duracion", 18)), arma=arma)
	for o in list(sim.soldados.values()):
		if not o.vivo:
			continue
		dist = distancia(o.pecho if o.vehiculo is None else o.pos, pos)
		if dist < radio:
			if objetivos_soldado(sim, o) is None and o.vehiculo is not None:
				continue
			f = (1 - dist / radio) ** 0.8
			if not sim.mapa.vision((pos[0], pos[1], pos[2] + 0.5), o.pecho):
				f *= 0.3
			nido = sim.vehiculos.get(o.vehiculo) if o.vehiculo is not None else None
			if nido is not None and nido.categoria == "fijo" and nido.datos.get("parapeto", True):
				# El parapeto del nido para la metralla de fuera; si la granada cae dentro, el espacio cerrado la agrava.
				dentro = math.hypot(nido.pos[0] - pos[0], nido.pos[1] - pos[1]) <= float(nido.datos.get("radio", 2)) + 0.5
				f *= 1.3 if dentro else 0.25
			sim.dañar_soldado(o, daño * f, atacante, arma, pos)
		if o.vivo and dist < radio * 2.2 and o.vehiculo is None:
			o.escopetado_hasta = sim.t + 1.5
			sim.evento("aturdido", para=o.id, pos=list(pos))
	for v in list(sim.vehiculos.values()):
		if v.destruido or v.id == excluir_vehiculo:
			continue
		r = float(v.datos.get("radio", 2))
		dist = max(0.0, distancia(v.pos, pos) - r)
		if dist < radio:
			f = (1 - dist / radio)
			sim.dañar_vehiculo(v, daño_veh * f * factor_blindaje(d, int(v.datos.get("blindaje", 0))) * 0.8, atacante, arma, pos)
	for ob in sim.objetivos.values():
		if not ob.destruido and distancia(ob.pos, pos) < radio + ob.radio:
			_dañar_objetivo(sim, ob, daño_veh * (1 - distancia(ob.pos, pos) / (radio + ob.radio)), atacante)
	# 1.4.8: la onda de presión de las explosiones grandes empuja a los que quedan en pie, y bombas y obuses hacen cráter.
	potencia = potencia_onda(arma, d)
	if potencia >= ONDA_MINIMA and not agua:
		onda_expansiva(sim, pos, radio, potencia, arma)
		if _hace_crater(arma, d):
			crater(sim, pos, potencia, arma)


# ------------------------------------------------------------------ onda expansiva y cráteres (1.4.8)
ONDA_ARQUETIPO = {"bomba": 1.0, "artilleria": 0.85, "explosivo": 0.8, "mortero": 0.5, "cohete": 0.4, "canon": 0.35}
ONDA_ARMA = {"explosion_artilleria": 0.85, "explosion_objetivo": 0.7, "explosion_vehiculo": 0.4}
CRATER_ARQUETIPO = ("bomba", "artilleria")
ONDA_MINIMA = 0.3            # por debajo (granadas, cohetes pequeños) no hay empujón


def potencia_onda(arma: str, d: dict) -> float:
	"""0..1: lo fuerte que es la onda de presión de una explosión (las granadas no tumban a nadie fuera de su radio)."""
	if "onda" in d:
		try:
			return max(0.0, min(1.0, float(d["onda"])))
		except (TypeError, ValueError):
			return 0.0
	if d.get("napalm"):
		return 0.3
	arq = d.get("arquetipo")
	if arq in ONDA_ARQUETIPO:
		return ONDA_ARQUETIPO[arq]
	if arma in ONDA_ARMA:
		return ONDA_ARMA[arma]
	if "artiller" in arma or "obus" in arma:
		return 0.85
	if "bomba" in arma:
		return 1.0
	return 0.0


def _hace_crater(arma: str, d: dict) -> bool:
	if d.get("napalm"):
		return False
	if "crater" in d:
		return bool(d["crater"])
	return d.get("arquetipo") in CRATER_ARQUETIPO or arma == "explosion_artilleria" or "obus" in arma


def _empujar(sim, o, dx: float, dy: float, metros: float) -> float:
	"""Empuja a un soldado «metros» en la dirección (dx, dy) sin meterlo en una pared, un obstáculo o un vehículo, sin
	sacarlo del mapa y sin tirarlo por un barranco. Devuelve lo que se ha movido de verdad."""
	m = sim.mapa
	x0, y0, z0 = o.pos
	x, y = x0, y0
	movido = 0.0
	pasos = max(1, int(metros / 0.25))
	for i in range(1, pasos + 1):
		nx, ny = x0 + dx * metros * i / pasos, y0 + dy * metros * i / pasos
		if not m.dentro_mapa(nx, ny, 5.0) or m.cruza_pared(x, y, nx, ny, z0 + 0.5) is not None or m.choque_obstaculo(nx, ny, z0) is not None \
				or sim._choque_vehiculo(nx, ny, z0) is not None:
			break
		zn = m.suelo(nx, ny, z0 + 0.6)[0]
		if abs(zn - z0) > 0.9 or m.profundidad(nx, ny) > 1.0:
			break
		x, y = nx, ny
		movido = math.hypot(x - x0, y - y0)
	if movido > 0.0:
		o.pos = [x, y, m.suelo(x, y, z0 + 0.6)[0]]
	return movido


def onda_expansiva(sim, pos, radio: float, potencia: float, arma: str) -> None:
	"""Las explosiones grandes empujan: a los supervivientes del radio exterior los tira cuerpo a tierra o los mueve
	1-2 metros (nunca fuera del mapa ni dentro de una pared), y sacuden los vehículos ligeros cercanos. Un muro entre la
	explosión y el soldado le protege. Evento «onda_expansiva»."""
	if potencia < ONDA_MINIMA:
		return
	alcance = radio * (1.6 + potencia)
	afectados, derribados, vehiculos = [], [], []
	origen = (pos[0], pos[1], pos[2] + 0.5)
	for o in list(sim.soldados.values()):
		if not o.vivo or o.vehiculo is not None or o.cayendo or o.nadando or o.incapacitado:
			continue
		dist = math.hypot(o.pos[0] - pos[0], o.pos[1] - pos[1])
		if dist > alcance or dist < 0.3 or abs(o.pos[2] - pos[2]) > alcance * 0.5:
			continue
		if not sim.mapa.vision(origen, o.pecho, humo=False):
			continue
		f = potencia * (1.0 - dist / alcance)
		if f < 0.05:
			continue
		afectados.append(o.id)
		if f > 0.25 and o.postura != "tumbado":
			o.postura = "tumbado"
			derribados.append(o.id)
		metros = min(2.0, 2.6 * f)
		if metros >= 0.25:
			_empujar(sim, o, (o.pos[0] - pos[0]) / dist, (o.pos[1] - pos[1]) / dist, metros)
		o.supresion = min(1.0, o.supresion + 0.5 * f)
	for v in sim.vehiculos.values():
		if v.destruido or v.categoria != "tierra" or int(v.datos.get("blindaje", 0) or 0) > 0:
			continue
		dist = max(0.0, math.hypot(v.pos[0] - pos[0], v.pos[1] - pos[1]) - float(v.datos.get("radio", 2)))
		if dist > alcance:
			continue
		f = potencia * (1.0 - dist / alcance)
		if f < 0.1:
			continue
		k = math.hypot(v.pos[0] - pos[0], v.pos[1] - pos[1]) or 1.0
		masa = vehiculos_fisica.masa(v)
		empuje = min(3.0, 3.0 * f * 1500.0 / max(masa, 500.0))
		v.__dict__["empuje"] = [(v.pos[0] - pos[0]) / k * empuje, (v.pos[1] - pos[1]) / k * empuje]
		v.velocidad *= 0.6
		vehiculos.append(v.id)
	if afectados or vehiculos or potencia >= 0.5:
		sim.evento("onda_expansiva", pos=[round(c, 1) for c in pos], potencia=round(potencia, 2), radio=round(alcance, 1), afectados=afectados,
				   derribados=derribados, vehiculos=vehiculos, arma=arma)


def crater(sim, pos, potencia: float, arma: str) -> None:
	"""Un obús o una bomba que cae en tierra blanda (no en edificios, plataformas, roca, calles ni agua) hunde un cráter de
	3 a 5 m de radio y 0,6 a 1,4 m de hondo (mapa.añadir_crater). Evento «crater» para que los clientes en red lo hundan
	igual y el sonido lo cuente."""
	m = sim.mapa
	x, y = float(pos[0]), float(pos[1])
	if not m.dentro_mapa(x, y, 6.0) or m.es_agua(x, y) or m.edificio_en(x, y) is not None or m.plataforma_en(x, y) is not None:
		return
	h = m.altura(x, y)
	if pos[2] - h > 2.5:
		return                                       # estalla en el aire o sobre algo: no hunde el suelo
	sup = m.superficie_terreno(x, y)
	from ..mundo.mapa import SUELO_BLANDO
	if sup not in SUELO_BLANDO:
		return
	rng = sim.rng_fisica
	radio = round(3.0 + 2.0 * min(1.0, potencia) * rng.random(), 2)
	prof = round(min(radio * 0.28, 0.6 + 0.8 * min(1.0, potencia) * rng.random()), 2)
	ident = m.añadir_crater(x, y, radio, prof, f"c{sim.ticks}_{len(m.crateres)}_{int(x)}_{int(y)}")
	if ident is None:
		return
	sim.evento("crater", pos=[round(x, 2), round(y, 2), round(m.altura(x, y), 2)], radio=round(radio, 2), profundidad=round(prof, 2), id=ident,
			   superficie=sup, arma=arma)


def paso_incendios(sim: "Simulacion", dt: float) -> None:
	"""Cada medio segundo, el fuego de napalm quema a los que estén dentro (no a los que van en blindados cerrados)."""
	vivos = []
	for inc in sim.incendios:
		if inc["hasta"] <= sim.t:
			continue
		vivos.append(inc)
		dueño = sim.soldados.get(inc["dueño"]) if inc["dueño"] is not None else None
		for o in list(sim.soldados.values()):
			if not o.vivo:
				continue
			if o.vehiculo is not None and objetivos_soldado(sim, o) is None:
				continue
			dist = math.hypot(o.pos[0] - inc["pos"][0], o.pos[1] - inc["pos"][1])
			if dist < inc["radio"] and abs(o.pos[2] - inc["pos"][2]) < 6:
				sim.dañar_soldado(o, inc["daño"] * dt * 2 * (1 - 0.5 * dist / inc["radio"]), dueño, inc["arma"], inc["pos"])
				o.supresion = 1.0
		for v in sim.vehiculos.values():
			if not v.destruido and v.categoria == "tierra" and int(v.datos.get("blindaje", 0)) == 0 and \
					math.hypot(v.pos[0] - inc["pos"][0], v.pos[1] - inc["pos"][1]) < inc["radio"]:
				sim.dañar_vehiculo(v, inc["daño"] * dt * 3, dueño, inc["arma"], inc["pos"])
	sim.incendios = vivos


def _dañar_objetivo(sim, ob, cantidad, atacante) -> None:

	if ob.destruido or cantidad <= 0:
		return
	if atacante is not None and atacante.equipo == ob.equipo:
		return
	ob.vida -= cantidad
	sim.evento("objetivo_daño", objetivo=ob.id, vida=round(max(0, ob.vida)), pos=list(ob.pos))
	if ob.vida <= 0:
		ob.destruido = True
		sim.evento("objetivo_destruido", objetivo=ob.id, nombre=ob.nombre, pos=list(ob.pos), equipo=ob.equipo, diana=ob.tipo == "diana")
		if ob.tipo != "diana":
			explosion(sim, ob.pos, 12, 150, 200, atacante, "explosion_objetivo", sin_evento=False)
		if atacante is not None:
			atacante.puntos += 5


def paso_minas(sim: "Simulacion") -> None:
	if sim.ticks % 3:
		return
	for mid in list(sim.minas):
		m = sim.minas[mid]
		d = datos.arma(m.arma)
		if d.get("antipersona"):
			_mina_antipersona(sim, mid, m, d)
			continue
		for v in sim.vehiculos.values():
			if v.destruido or v.categoria != "tierra" or abs(v.pos[2] - m.pos[2]) > 2:
				continue
			if v.equipo == m.equipo and v.ocupantes():
				continue
			if math.hypot(v.pos[0] - m.pos[0], v.pos[1] - m.pos[1]) < float(v.datos.get("radio", 2)) + 0.6:
				del sim.minas[mid]
				d = d or datos.arma("mina")
				sim.dañar_vehiculo(v, float(d.get("daño_vehiculo", 500)) * factor_blindaje(d, int(v.datos.get("blindaje", 0))), sim.soldados.get(m.dueño), m.arma, m.pos)
				if not v.destruido:
					blindaje.romper(sim, v, "orugas", "mina")       # 1.4.8: la mina se lleva la oruga o la rueda
				explosion(sim, m.pos, float(d.get("radio", 5)), float(d.get("daño", 150)), 0, sim.soldados.get(m.dueño), m.arma, excluir_vehiculo=v.id)
				break


def _mina_antipersona(sim, mid, m, d) -> None:
	"""Minas y trampas contra personas: la claymore salta cuando un enemigo entra en su abanico delantero y barre ese
	abanico; la trampa de estacas (punji) solo hiere, sin ruido, a quien la pisa."""
	direccional = bool(d.get("direccional"))
	activa = float(d.get("activacion", 1.2))
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == m.equipo or o.vehiculo is not None or abs(o.pos[2] - m.pos[2]) > 2:
			continue
		dist = math.hypot(o.pos[0] - m.pos[0], o.pos[1] - m.pos[1])
		if dist > activa:
			continue
		if direccional and abs(geo.dif_angulo(m.rumbo, geo.rumbo_hacia(m.pos[0], m.pos[1], o.pos[0], o.pos[1]))) > 35:
			continue
		del sim.minas[mid]
		dueño = sim.soldados.get(m.dueño)
		if direccional:
			sim.evento("explosion", pos=[round(v, 1) for v in m.pos], arma=m.arma, radio=float(d.get("radio", 25)), agua=False)
			for p in list(sim.soldados.values()):
				if not p.vivo or p.vehiculo is not None:
					continue
				dd = distancia(p.pecho, m.pos)
				if dd < float(d.get("radio", 25)) and abs(geo.dif_angulo(m.rumbo, geo.rumbo_hacia(m.pos[0], m.pos[1], p.pos[0], p.pos[1]))) < 32 \
						and sim.mapa.vision((m.pos[0], m.pos[1], m.pos[2] + 0.6), p.pecho):
					sim.dañar_soldado(p, float(d.get("daño", 150)) * (1 - dd / float(d.get("radio", 25))) ** 0.5, dueño, m.arma, m.pos)
		elif d.get("sin_explosion"):
			sim.evento("trampa", pos=[round(v, 1) for v in m.pos], arma=m.arma, para=o.id, quien=o.id)
			sim.dañar_soldado(o, float(d.get("daño", 60)), dueño, m.arma, m.pos)
			o.supresion = 1.0
		else:
			explosion(sim, m.pos, float(d.get("radio", 4)), float(d.get("daño", 120)), 20, dueño, m.arma)
		return



# ------------------------------------------------------------------ herramientas de clase
def _herramienta(sim: "Simulacion", s: Soldado, arma: str, d: dict) -> None:
	alcance = float(d.get("alcance", 3))
	pot = float(d.get("potencia", 10))
	if arma == "botiquin":
		from . import heridas
		obj = _aliado_delante(sim, s, alcance + 0.5, lambda o: o.incapacitado) \
			or _aliado_delante(sim, s, alcance, lambda o: (o.vida < 100 or o.sangrado > 0) and o.vehiculo is None)
		if obj is None and (s.vida < 100 or s.sangrado > 0):
			obj = s
		if obj is None:
			sim.evento("aviso", para=s.id, texto="nadie_herido")
			return
		levantado = obj.incapacitado
		heridas.curar(sim, obj)
		if levantado and obj is not s:
			s.puntos += 3
			sim.evento("experiencia", para=s.id, quien=s.id, motivo="reanimar", puntos=3)
		obj.vida = min(100.0, obj.vida + pot)

		if obj is not s:
			s.puntos += 1 if obj.vida < 100 else 2
		sim.evento("curar", quien=s.id, objetivo=obj.id, vida=round(obj.vida), pos=list(obj.pos))
	elif arma == "abastecimiento":
		obj = _aliado_delante(sim, s, alcance, lambda o: _le_falta_municion(o) and o.vehiculo is None)
		if obj is None and _le_falta_municion(s):
			obj = s
		if obj is None:
			sim.evento("aviso", para=s.id, texto="nadie_sin_municion")
			return
		for r in obj.ranuras:
			r.reponer()
		if obj is not s:
			s.puntos += 1
		if obj is s:
			sim.evento("reabastecido", para=s.id, quien=s.id, pos=list(s.pos), donde="propia", lleno=all(r.llena for r in s.ranuras))
		else:
			sim.evento("municion", quien=s.id, objetivo=obj.id, pos=list(obj.pos))
	elif arma == "reparacion":
		mejor, md = None, 1e9
		for v in sim.vehiculos.values():
			if v.destruido or (v.vida >= v.vida_max and not v.__dict__.get("subsistemas")):
				continue
			dd = distancia(v.pos, s.pos) - float(v.datos.get("radio", 2))
			if dd < alcance and dd < md:
				mejor, md = v, dd
		if mejor is None:
			sim.evento("aviso", para=s.id, texto="nada_que_reparar")
			return
		fase, progreso = "casco", 0
		if sim.opciones.get("reparacion_realista"):
			fase, progreso, pot = _reparar_por_fases(sim, s, mejor, pot, d)
		else:
			blindaje.reparar(sim, mejor, s.id)                 # 1.4.8: orugas, motor o torreta, lo más grave primero
		mejor.vida = min(mejor.vida_max, mejor.vida + pot)
		if mejor.vida > mejor.vida_max * 0.3:
			mejor.en_llamas = False
		if mejor.equipo == s.equipo or not mejor.equipo:
			s.puntos += 1
		sim.evento("reparar", quien=s.id, vehiculo=mejor.id, vida=round(mejor.vida), vida_max=mejor.vida_max, pos=list(mejor.pos),
				   fase=fase, progreso=progreso)


# 1.4.11 (foro, tyrion-lannister): reparación realista, opcional. Con la caja de herramientas cada pieza lleva su trabajo
# (segundos manteniendo la llave) y suena distinta; el casco se repara a un tercio de la velocidad normal.
TRABAJO_PIEZA = {"orugas": 8.0, "ruedas": 5.0, "motor": 10.0, "torreta": 7.0}
FACTOR_REALISTA = 0.35


def _reparar_por_fases(sim, s: Soldado, v, pot: float, d: dict) -> tuple[str, int, float]:
	"""Devuelve (fase, progreso en %, puntos de casco que se reparan). Lo más grave primero, como blindaje.reparar."""
	if sim.t - v.__dict__.get("t_reparacion", -99.0) > 4.0:
		sim.evento("caja_herramientas", quien=s.id, vehiculo=v.id, pos=list(v.pos))     # se abre la caja al empezar
	v.__dict__["t_reparacion"] = sim.t
	sub = v.__dict__.get("subsistemas") or {}
	parte = next((p for p in ("orugas", "ruedas", "motor", "torreta") if p in sub), None)
	if parte is None:
		return "casco", 0, pot * FACTOR_REALISTA
	trabajo = v.__dict__.setdefault("trabajo_reparacion", {})
	trabajo[parte] = trabajo.get(parte, 0.0) + 1.0 / max(0.1, float(d.get("cadencia", 1)))
	if trabajo[parte] >= TRABAJO_PIEZA[parte]:
		trabajo.pop(parte, None)
		blindaje.reparar(sim, v, s.id)
		return parte, 100, 0.0
	return parte, int(100 * trabajo[parte] / TRABAJO_PIEZA[parte]), 0.0


def _le_falta_municion(o: Soldado) -> bool:
	return any(not r.llena for r in o.ranuras)


def _aliado_delante(sim, s, alcance, condicion):
	mejor, md = None, 1e9
	for o in sim.soldados.values():
		if o is s or not o.vivo or o.equipo != s.equipo or not condicion(o):
			continue
		d = distancia(o.pos, s.pos)
		if d <= alcance and d < md:
			mejor, md = o, d
	return mejor


def marcar_enemigos(sim: "Simulacion", s: Soldado, cono: float, alcance: float, como: str) -> int:
	"""Marca para todo el equipo a los enemigos a la vista en el cono de la mirada (prismáticos o aviso por radio)."""
	marcados = []
	for o in sim.soldados.values():
		if not o.vivo or o.equipo == s.equipo:
			continue
		d = distancia(s.ojos, o.pecho)
		if d > alcance:
			continue
		rel = geo.dif_angulo(s.rumbo, geo.rumbo_hacia(s.pos[0], s.pos[1], o.pos[0], o.pos[1]))
		if abs(rel) > cono:
			continue
		if sim.visible_para(s, o) or (o.vehiculo is not None and sim.mapa.vision(s.ojos, (o.pos[0], o.pos[1], o.pos[2] + 2))):
			o.marcado_hasta = sim.t + (20.0 if como == "prismaticos" else 10.0)
			marcados.append(o)
	if marcados:
		s.puntos += 1
		if como == "prismaticos":
			# 1.4.11 (foro, Def-Leppard): quien marca con los prismáticos hace de observador para los morteros de su
			# equipo durante un minuto (ver _disparar_mortero y _corregir_observador).
			n = len(marcados)
			centro = [sum(o.pos[i] for o in marcados) / n for i in range(3)]
			sim.__dict__.setdefault("observacion", {})[s.equipo] = {"pos": centro, "hasta": sim.t + OBSERVACION_S, "quien": s.id,
																	"nombre": s.nombre, "disparos": 0}
		tipos = []
		for o in marcados:
			if o.vehiculo is not None and o.vehiculo in sim.vehiculos:
				tipos.append(sim.vehiculos[o.vehiculo].tipo)
			else:
				tipos.append("infanteria")
		sim.evento("marcado", quien=s.id, equipo=s.equipo, cantidad=len(marcados), tipos=tipos,
				   pos=[round(v, 1) for v in marcados[0].pos], como=como)
	elif como == "prismaticos":
		sim.evento("aviso", para=s.id, texto="nada_a_la_vista")
	return len(marcados)
