"""Operaciones encadenadas (1.4.0): una batalla histórica jugada en 2 a 4 mapas seguidos, con narrador entre fases,
continuidad entre rondas y un refuerzo que se oye llegar para el bando que va perdiendo.

Inspirado en las Operaciones de Battlefield 1 (narradora histórica entre mapas; el atacante tiene batallones limitados y,
si pierde uno, vuelve a intentarlo con el siguiente; un vehículo gigante de refuerzo para quien va perdiendo) y en las
Grandes Operaciones de Battlefield V (varios «días»: lo que pasa en una ronda cambia la siguiente).

Las operaciones son archivos data/operaciones/*.json (y <mod>/operaciones/*.json). Este módulo no sabe nada de pantallas:
- ``listar()``, ``operacion(id)``: las operaciones.
- ``nuevo_estado(op, bando)``: el estado de una operación que empieza (se guarda en el perfil para continuarla).
- ``preparar_fase(estado)``: la ficha del mapa, los tickets y los vehículos perdidos que arrastra cada bando y el texto
  del narrador.
- ``aplicar(sim, preparada)``: pone en una simulación ya creada los tickets, quita los vehículos perdidos y prepara el
  refuerzo. Sirve igual para la partida sin conexión y para un servidor.
- ``registrar(estado, resumen)``: apunta el resultado de la fase (``Frente.resumen()``) y dice cómo sigue.
"""
from __future__ import annotations

import copy
import math

from ..nucleo import registro, rutas
from ..nucleo.cifrado import buscar, leer_json
from ..nucleo.i18n import tr
from . import datos

log = registro.log("operaciones")
BLINDADOS = ("tanque", "tanque_pesado", "blindado", "lanzacohetes_movil")


def _carpetas() -> list:
	out = [rutas.data() / "operaciones"]
	try:
		from ..nucleo import mods
		out += list(mods.carpetas("operaciones"))
	except Exception:
		log.exception("No se pudieron leer las operaciones de los mods")
	return out


def listar() -> list[dict]:
	ops: dict = {}
	for carpeta in _carpetas():
		if not carpeta.exists():
			continue
		for r in buscar(carpeta):
			try:
				o = leer_json(r)
			except (OSError, ValueError):
				log.exception("Operación ilegible: %s", r)
				continue
			if isinstance(o, dict) and o.get("id") and o.get("fases"):
				ops[o["id"]] = o
	return sorted(ops.values(), key=lambda o: (o.get("orden", 999), o.get("nombre", "")))


def operacion(ident: str) -> dict | None:
	return next((copy.deepcopy(o) for o in listar() if o["id"] == ident), None)


def nuevo_estado(op: dict, bando: str = "A") -> dict:
	base = int(op.get("tickets", 150))
	return {"id": op["id"], "bando": bando, "fase": 0, "dia": 1, "batallones": int(op.get("batallones", 3)),
			"tickets": {"A": base, "B": base}, "quitar": {"A": 0, "B": 0}, "historial": [], "terminada": False, "ganador": ""}


def nombre_bando(op: dict, eq: str) -> str:
	b = (op.get("bandos") or {}).get(eq)
	if b:
		return tr(b)
	from ..mundo import catalogo
	f = catalogo.ficha(op["fases"][0]["mapa"]) or {}
	return tr(f.get("equipos", {}).get(eq, {}).get("nombre", eq))


def preparar_fase(estado: dict) -> dict | None:
	"""Lo que hace falta para jugar la fase actual. None si el mapa no existe."""
	from ..mundo import catalogo
	op = operacion(estado["id"])
	if op is None or estado["fase"] >= len(op["fases"]):
		return None
	fase = op["fases"][estado["fase"]]
	ficha = catalogo.ficha(fase["mapa"])
	if ficha is None:
		log.warning("La operación %s pide el mapa %s, que no existe", op["id"], fase["mapa"])
		return None
	if fase.get("clima_dinamico") or op.get("clima_dinamico"):
		c = dict(ficha.get("clima") or {})
		c["dinamico"] = True
		ficha["clima"] = c
	partes = [tr("Día {d}. {f}").format(d=estado["dia"], f=tr(fase.get("nombre", ficha.get("nombre", ""))))]
	if estado["fase"] == 0 and estado["dia"] == 1 and op.get("narracion"):
		partes.append(tr(op["narracion"]))
	if fase.get("narracion"):
		partes.append(tr(fase["narracion"]))
	for eq in ("A", "B"):
		n = int(estado["quitar"].get(eq, 0))
		if n:
			partes.append(tr("{b} empieza con {n} blindados menos por las pérdidas del día anterior.").format(b=nombre_bando(op, eq), n=n))
	if estado["batallones"] < int(op.get("batallones", 3)):
		partes.append(tr("A {b} le quedan {n} batallones para tomar este frente.").format(b=nombre_bando(op, "A"), n=estado["batallones"]))
	# «invertir»: en este mapa el bando A de la operación es el segundo equipo del mapa (por ejemplo, los aliados defienden
	# Bastogne). Todo lo que va a la simulación se pasa a los equipos del mapa.
	inv = bool(fase.get("invertir"))

	def al_mapa(d: dict) -> dict:
		return {("B" if k == "A" else "A") if inv else k: v for k, v in d.items() if k in ("A", "B")}
	return {"op": op, "fase": fase, "ficha": ficha, "tickets": al_mapa(estado["tickets"]), "quitar": al_mapa(estado["quitar"]),
			"equipo": equipo_en_mapa(fase, estado.get("bando", "A")), "invertir": inv,
			"hora": fase.get("hora", "dia"), "clima": fase.get("clima", "despejado"), "texto": " ".join(partes), "refuerzos": al_mapa(op.get("refuerzos", {}))}


def equipo_en_mapa(fase: dict, bando: str) -> str:
	"""El equipo del mapa (A o B) que corresponde a un bando de la operación en esta fase."""
	return ("B" if bando == "A" else "A") if fase.get("invertir") else bando


def aplicar(sim, prep: dict) -> None:
	"""Pone la continuidad en una simulación recién creada (ya con su modo y sus bots)."""
	for eq in ("A", "B"):
		if eq in prep.get("tickets", {}):
			sim.tickets[eq] = int(prep["tickets"][eq])
		n = int(prep.get("quitar", {}).get(eq, 0))
		if n > 0:
			blindados = [v for v in sim.vehiculos.values() if v.equipo == eq and not v.destruido and datos.tipo_base(v.tipo) in BLINDADOS and not v.ocupantes()]
			for v in blindados[:n]:
				sim.vehiculos.pop(v.id, None)
	f = getattr(sim, "frente", None)
	if f is not None and prep.get("refuerzos"):
		f.refuerzo = Refuerzo(f, prep["refuerzos"])


def registrar(estado: dict, resumen: dict) -> dict:
	"""Apunta el resultado de la fase y prepara la siguiente. Devuelve {"texto", "terminada", "ganador"}."""
	op = operacion(estado["id"]) or {"fases": [], "tickets": 150}
	base = int(op.get("tickets", 150))
	inv = estado["fase"] < len(op["fases"]) and bool(op["fases"][estado["fase"]].get("invertir"))

	def a_op(x):
		if isinstance(x, dict):
			return {(("B" if k == "A" else "A") if inv and k in ("A", "B") else k): v for k, v in x.items()}
		return (("B" if x == "A" else "A") if inv and x in ("A", "B") else x)
	resumen = {k: a_op(v) for k, v in resumen.items()}
	ganador = resumen.get("ganador") or ""
	tickets_fin = resumen.get("tickets", {})
	estado["historial"].append({"dia": estado["dia"], "fase": estado["fase"], "ganador": ganador, "bajas": resumen.get("bajas", {}),
								"vehiculos_perdidos": resumen.get("vehiculos_perdidos", {})})
	textos = []
	if ganador == "A":
		textos.append(tr("{b} toma el frente.").format(b=nombre_bando(op, "A")))
		estado["fase"] += 1
	else:
		estado["batallones"] -= 1
		textos.append(tr("{b} resiste. El ataque ha costado un batallón.").format(b=nombre_bando(op, "B")))
	# Continuidad: los tickets de la siguiente fase dependen de lo que quedó, y los blindados perdidos no vuelven todos.
	for eq in ("A", "B"):
		ini = max(1, int(estado["tickets"].get(eq, base)))
		resto = max(0.0, min(1.0, float(tickets_fin.get(eq, ini)) / ini))
		estado["tickets"][eq] = int(round(base * (0.75 + 0.25 * resto)))
		estado["quitar"][eq] = min(2, int(resumen.get("vehiculos_perdidos", {}).get(eq, 0)) // 2)
	estado["dia"] += 1
	if estado["fase"] >= len(op["fases"]):
		estado["terminada"], estado["ganador"] = True, "A"
	elif estado["batallones"] <= 0:
		estado["terminada"], estado["ganador"] = True, "B"
	if estado["terminada"]:
		final = op.get("final_" + estado["ganador"]) or ""
		textos.append(tr("Fin de la operación: gana {b}.").format(b=nombre_bando(op, estado["ganador"])))
		if final:
			textos.append(tr(final))
	return {"texto": " ".join(textos), "terminada": estado["terminada"], "ganador": estado["ganador"]}


class Refuerzo:
	"""El «Behemoth» sonoro: cuando un bando va muy por detrás en tickets, llega su refuerzo y se oye: un tren blindado, un
	acorazado que bombardea la costa, bombarderos o B-52. Una vez por fase y bando.

	Cada refuerzo de la operación ({"tipo", "nombre"}) puede traer además (1.4.0, para los mods): «sonido» (la clave que
	se oye al llegar), «alfombra» (true: una línea de bombas; false: impactos repartidos alrededor del blanco), «arma»
	(la explosión: explosion_bomba, explosion_artilleria o una de un mod), «impactos», «duracion_s», «llegada_s» y
	«tickets»."""

	SONIDOS = {"tren_blindado": "refuerzo_tren", "acorazado": "refuerzo_acorazado", "bombarderos": "refuerzo_bombarderos", "b52": "refuerzo_b52",
			   "artilleria_pesada": "refuerzo_artilleria"}

	def __init__(self, frente, cfg: dict):
		self.f = frente
		self.sim = frente.sim
		self.cfg = cfg
		self.usado = {"A": False, "B": False}
		self.impactos: list = []
		self.umbral = float(cfg.get("umbral", 0.6)) if isinstance(cfg.get("umbral"), (int, float)) else 0.6

	def paso(self, dt: float) -> None:
		sim = self.sim
		if sim.ticks % 30 == 0 and sim.t > 60:
			for eq in ("A", "B"):
				otro = "B" if eq == "A" else "A"
				r = self.cfg.get(eq)
				if not isinstance(r, dict) or self.usado[eq]:
					continue
				if sim.tickets.get(eq, 0) < sim.tickets.get(otro, 0) * self.umbral:
					self.llamar(eq)
		for imp in [i for i in self.impactos if i["t"] <= sim.t]:
			self.impactos.remove(imp)
			from . import armas_sim
			atacante = next((o for o in sim.soldados.values() if o.equipo == imp["equipo"]), None)
			armas_sim.explosion(sim, imp["pos"], imp["radio"], imp["daño"], imp["daño_vehiculo"], atacante, imp["arma"],
								{**datos.arma(imp["arma"]), "radio": imp["radio"]})       # el arma entera: un napalm deja fuego

	def llamar(self, eq: str) -> None:
		sim = self.sim
		r = self.cfg[eq]
		self.usado[eq] = True
		tipo = r.get("tipo", "bombarderos")
		llegada = float(r.get("llegada_s", 20))
		otro = "B" if eq == "A" else "A"
		sim.tickets[eq] = sim.tickets.get(eq, 0) + int(r.get("tickets", 10))
		self.f.a_todos("refuerzo_llega", equipo=eq, tipo_refuerzo=tipo, nombre=tr(r.get("nombre", "")), segundos=llegada,
					   sonido=str(r.get("sonido") or self.SONIDOS.get(tipo, "refuerzo_bombarderos")))
		# Blanco: la bandera enemiga más cercana a las propias (o la base enemiga).
		propias = [b["pos"] for b in sim.banderas if b["dueño"] == eq] or [sim.mapa.bases.get(eq, {}).get("pos", [sim.mapa.tamano / 2] * 2)]
		ajenas = [b["pos"] for b in sim.banderas if b["dueño"] == otro] or [sim.mapa.bases.get(otro, {}).get("pos", [sim.mapa.tamano / 2] * 2)]
		blanco = min(ajenas, key=lambda p: min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in propias))
		alfombra = bool(r["alfombra"]) if "alfombra" in r else tipo in ("b52", "bombarderos")
		n = int(r.get("impactos", 14 if alfombra else 8))
		dur = float(r.get("duracion_s", 8 if alfombra else 40))
		rumbo = sim.rng.uniform(0, math.tau)
		for i in range(n):
			t = sim.t + llegada + dur * i / n
			if alfombra:
				d = -120 + 240 * i / max(1, n - 1)                       # una línea de bombas que cruza el blanco
				x, y = blanco[0] + math.cos(rumbo) * d, blanco[1] + math.sin(rumbo) * d
			else:
				a, rr = sim.rng.uniform(0, math.tau), 35 * math.sqrt(sim.rng.random())
				x, y = blanco[0] + math.cos(a) * rr, blanco[1] + math.sin(a) * rr
			x = max(3.0, min(sim.mapa.tamano - 3, x))
			y = max(3.0, min(sim.mapa.tamano - 3, y))
			self.impactos.append({"t": t, "pos": [x, y, sim.mapa.suelo(x, y)[0]], "equipo": eq, "radio": 12.0 if alfombra else 10.0,
								  "daño": 180.0, "daño_vehiculo": 220.0,
								  "arma": str(r.get("arma") or ("explosion_bomba" if alfombra else "explosion_artilleria"))})
