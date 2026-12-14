r"""Juega partidas y misiones enteras sin ventana ni sonido, a toda velocidad, con un bot en el puesto del jugador.

Sirve para comprobar que cada misión se puede terminar, que cada mapa acaba con un ganador y que nada falla durante
una partida larga. El «jugador» es un bot normal al que, además, se le manda a por el objetivo actual de la misión.

	.venv\Scripts\python.exe herramientas\jugar_automatico.py --mision 01_bautismo_de_fuego
	.venv\Scripts\python.exe herramientas\jugar_automatico.py --mapa valle_del_trigo --modo conquista --tickets 80
	.venv\Scripts\python.exe herramientas\jugar_automatico.py --todo          (campaña entera y todos los mapas, en paralelo)

Escribe un resumen por partida (JSON en una línea) y, con --todo, un informe en data/logs/jugar_automatico.json.
"""
from __future__ import annotations

import argparse
import collections
import json
import logging
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


def _errores_del_registro():
	class Contador(logging.Handler):
		def __init__(self):
			super().__init__(logging.ERROR)
			self.mensajes = []

		def emit(self, r):
			self.mensajes.append(f"{r.name}: {r.getMessage()} {r.exc_text or ''}"[-1500:])   # el final dice el error
	h = Contador()
	logging.getLogger().addHandler(h)
	h.setFormatter(logging.Formatter())
	return h


def jugar(mision_id: str | None = None, mapa_id: str | None = None, modo: str = "conquista", tickets: int = 100, bots: int = 10,
		  limite: float = 1500.0, dificultad: str = "normal", equipo: str = "A", plantilla: str | None = None, campana: str | None = None,
		  semilla: int = 7, semilla_sim: int = 11) -> dict:
	logging.basicConfig(level=logging.WARNING)
	errores = _errores_del_registro()
	from juego.ia.bots import Cerebro, Comandante
	from juego.mundo import catalogo
	from juego.simulacion import generador_misiones as gm
	from juego.simulacion import datos, modos
	from juego.simulacion.simulacion import PASO, Simulacion
	t0 = time.perf_counter()
	mision = None
	if campana:
		from juego.simulacion import campanas
		cid, n = campana.rsplit(":", 1)
		c = next(x for x in campanas.listar() if x["id"] == cid)
		mision = c["misiones"][int(n)]
		mision_id = mision["id"]
	elif plantilla:
		mision = gm.generar(catalogo.ficha(mapa_id), plantilla, equipo, dificultad, semilla, bots)
		mision_id = f"{plantilla}@{mapa_id}"
	if mision is not None:
		ficha = mision["ficha_mapa"]
		equipo = mision["equipo_jugador"]
		dificultad = mision.get("dificultad", "normal")
	elif mision_id:
		mision = next(m for m in gm.listar() if m.get("id") == mision_id or m.get("_archivo", "").startswith(mision_id))
		ficha = mision["ficha_mapa"]
		equipo = mision["equipo_jugador"]
		dificultad = mision.get("dificultad", "normal")
	else:
		ficha = catalogo.ficha(mapa_id)
	mapa = catalogo.construir(ficha)
	sim = Simulacion(mapa, None, {"tickets": tickets, "dificultad": dificultad}, semilla=semilla_sim)
	ia = Comandante(sim, dificultad, semilla=13)
	jugador = sim.añadir_soldado("Jugador", equipo, False, (mision or {}).get("clase_recomendada", "asalto"))
	jugador.escuadra = 1
	otro = "B" if equipo == "A" else "A"
	nb = mision.get("bots", {}) if mision else {equipo: bots, otro: bots}
	ia.crear_bots(equipo, max(0, int(nb.get(equipo, bots)) - 1), escuadra_jugador=1, con_jugador=jugador.id)
	ia.crear_bots(otro, int(nb.get(otro, bots)))
	m = modos.crear("mision" if mision else modo, mision)
	sim.poner_modo(m)
	if mision:
		m.jugador_id = jugador.id
	c = Cerebro(jugador, ia.rng)
	ia.cerebros[jugador.id] = c
	cuenta = collections.Counter()
	choques = collections.Counter()      # «tipo de vehículo/contra qué» de cada vehiculo_choque
	roces = collections.Counter()
	conducido = collections.Counter()    # segundos con conductor, por tipo de vehículo
	destruidos_choque = collections.Counter()
	objetivos_hechos = []
	pasos = 0
	tiempos = []
	while sim.t < limite and not sim.terminada:
		# El «jugador» persigue el objetivo actual de la misión.
		if mision and pasos % 30 == 0:
			o = m.objetivo_actual()
			if o is not None:
				if o["tipo"] in ("capturar", "defender") and sim.banderas:
					i = int(o.get("bandera", 0)) % len(sim.banderas)
					jugador.orden = {"tipo": "atacar", "dato": str(i), "de": jugador.id, "pos": list(jugador.pos), "t": sim.t}
				elif o["tipo"] in ("llegar", "destruir", "proteger", "sigilo", "recoger"):
					p = m._punto(sim, o)
					jugador.orden = {"tipo": "defender", "dato": "", "de": jugador.id, "pos": p, "t": sim.t}
					if o["tipo"] == "recoger" and math.dist(jugador.pos[:2], p[:2]) < 4:
						jugador.entrada.acciones.append("usar")
				elif o["tipo"] in ("puesto_tirador", "contener") and m._edificio is not None:
					# Ir a la escalera del campanario y subir planta a planta (como pulsar Inicio).
					_subir_a(sim, jugador, m._edificio, m._edificio.plantas - 1)
				elif o["tipo"] in ("eliminar_oficial", "contrafrancotirador"):
					ids = [m._personaje] if o["tipo"] == "eliminar_oficial" else m._tiradores
					vivos = [sim.soldados[i] for i in ids if i in sim.soldados and sim.soldados[i].vivo]
					if vivos:
						blanco = min(vivos, key=lambda v: math.dist(v.pos[:2], jugador.pos[:2]))
						eb = sim.mapa.edificio_en(blanco.pos[0], blanco.pos[1])
						if eb is not None and eb.planta_de(blanco.pos[2]) > 0 and math.dist(blanco.pos[:2], jugador.pos[:2]) < 60:
							_subir_a(sim, jugador, eb, eb.planta_de(blanco.pos[2]))     # está en lo alto: subir a por él
							if eb.planta_de(jugador.pos[2]) == eb.planta_de(blanco.pos[2]):
								jugador.orden = {"tipo": "atacar_pos", "dato": "", "de": jugador.id, "pos": list(blanco.pos), "t": sim.t}
						else:
							jugador.orden = {"tipo": "atacar_pos", "dato": "", "de": jugador.id, "pos": list(blanco.pos), "t": sim.t}
				elif o["tipo"] == "rescatar":
					pr = sim.soldados.get(m._personaje)
					if pr is not None and pr.orden is None:
						jugador.orden = {"tipo": "defender", "dato": "", "de": jugador.id, "pos": list(pr.pos), "t": sim.t}
					else:
						jugador.orden = {"tipo": "defender", "dato": "", "de": jugador.id, "pos": m._extraccion(sim, o.get("extraccion")), "t": sim.t}
				else:
					jugador.orden = None
				# Los compañeros de escuadra siguen al jugador hacia el objetivo.
				for b in sim.soldados.values():
					if b.es_bot and b.equipo == equipo and b.escuadra == 1:
						b.orden = {"tipo": "seguidme", "dato": "", "de": jugador.id, "pos": list(jugador.pos), "t": sim.t}
		if mision and jugador.orden is not None and getattr(m, "sigilo", False) and not getattr(m, "alarma", False):
			jugador.orden["sigilo"] = True
		a = time.perf_counter()
		sim.paso(PASO)
		tiempos.append(time.perf_counter() - a)
		pasos += 1
		if pasos % 30 == 0:
			for v in sim.vehiculos.values():
				if not v.destruido and v.categoria != "fijo" and v.asientos and v.asientos[0].ocupante is not None:
					conducido[datos.tipo_base(v.tipo)] += 1
		for e in sim.sacar_eventos():
			cuenta[e["tipo"]] += 1
			if e["tipo"] in ("vehiculo_choque", "vehiculo_roce"):
				v = sim.vehiculos.get(e.get("vehiculo"))
				clave = f"{datos.tipo_base(v.tipo) if v else '?'}/{e.get('contra', '?')}"
				(choques if e["tipo"] == "vehiculo_choque" else roces)[clave] += 1
				if e["tipo"] == "vehiculo_choque" and v is not None and v.destruido:
					destruidos_choque[clave] += 1
			if e["tipo"] == "mision_hecho":
				objetivos_hechos.append(round(sim.t))
	tiempos.sort()
	n = len(tiempos) or 1
	vehiculos_usados = sorted({v.tipo for v in sim.vehiculos.values() if v.t_abandonado or v.destruido or v.pos != v.origen.get("pos")})
	return {
		"partida": mision_id or f"{mapa_id}/{modo}", "terminada": sim.terminada, "ganador": sim.ganador, "motivo": sim.motivo_fin,
		"gana_jugador": sim.ganador == equipo, "segundos_simulados": round(sim.t), "segundos_reales": round(time.perf_counter() - t0),
		"objetivos": f"{getattr(m, 'actual', 0)}/{len(getattr(m, 'objetivos', []))}" if mision else "", "objetivos_t": objetivos_hechos,
		"fallo": getattr(m, "_fallo", ""), "tickets": dict(sim.tickets), "banderas": [b["dueño"] for b in sim.banderas],
		"jugador": {"bajas": jugador.bajas, "muertes": jugador.muertes, "capturas": jugador.capturas, "puntos": jugador.puntos},
		"muertes": cuenta["muerte"], "capturas": sum(1 for _ in range(cuenta["bandera"])), "disparos": cuenta["disparo"], "explosiones": cuenta["explosion"],
		"despegues": cuenta["despegue"], "aterrizajes": cuenta["aterrizaje"], "varados": cuenta["varado"], "vehiculos_destruidos": cuenta["vehiculo_destruido"],
		"curas": cuenta["curar"], "reparaciones": cuenta["reparar"], "marcados": cuenta["marcado"], "paracaidas": cuenta["paracaidas"],
		"vehiculos_movidos": vehiculos_usados,
		# Conducción de los bots: choques y roces por «vehículo/contra qué», minutos conducidos y choques por minuto.
		"choques": dict(choques.most_common()), "roces": dict(roces.most_common()), "destruidos_por_choque": dict(destruidos_choque),
		"minutos_conducidos": {k: round(n / 60, 1) for k, n in conducido.most_common()},
		"choques_por_minuto": round(sum(choques.values()) / max(sum(conducido.values()) / 60, 1e-9), 2) if conducido else 0.0,
		"tick_ms": {"p50": round(tiempos[n // 2] * 1e3, 1), "p95": round(tiempos[int(n * 0.95)] * 1e3, 1), "p99": round(tiempos[int(n * 0.99)] * 1e3, 1)},
		"errores": errores.mensajes[:5], "n_errores": len(errores.mensajes),
	}


def _subir_a(sim, s, e, planta: int) -> None:
	"""El robot va a la escalera del edificio y sube (como quien pulsa Inicio) hasta la planta pedida."""
	from juego.simulacion.modos import puerta_fuera
	dentro = e.dentro(s.pos[0], s.pos[1], -0.5)
	fuera = puerta_fuera(e)
	cerca_puerta = math.dist(s.pos[:2], fuera) < 3.5
	destino = e.escalera if (dentro or cerca_puerta) else fuera
	s.orden = {"tipo": "defender", "dato": "", "de": s.id, "pos": [destino[0], destino[1], s.pos[2]], "t": sim.t, "permanente": True, "exacto": True}
	if math.dist(s.pos[:2], e.escalera) < 2.5 and e.planta_de(s.pos[2]) < planta:
		sim._escalera(s, 1)


def _tarea(args):
	try:
		return jugar(**args)
	except Exception as e:
		import traceback
		return {"partida": args, "excepcion": repr(e), "traza": traceback.format_exc()[-1500:]}


def main() -> int:
	p = argparse.ArgumentParser()
	p.add_argument("--mision")
	p.add_argument("--mapa")
	p.add_argument("--modo", default="conquista")
	p.add_argument("--tickets", type=int, default=100)
	p.add_argument("--bots", type=int, default=10)
	p.add_argument("--limite", type=float, default=1500)
	p.add_argument("--todo", action="store_true")
	p.add_argument("--procesos", type=int, default=6)
	p.add_argument("--plantilla", help="genera una misión de esta plantilla en --mapa")
	p.add_argument("--campana", help="id_campaña:índice (desde 0)")
	p.add_argument("--semilla", type=int, default=11, help="semilla de la simulación (para repetir la misma partida)")
	a = p.parse_args()
	if a.todo:
		from juego.mundo import catalogo
		from juego.simulacion import generador_misiones as gm
		tareas = [{"mision_id": m["id"], "limite": a.limite} for m in gm.listar() if not m.get("_usuario")]
		from juego.simulacion import campanas
		for c in campanas.listar():
			tareas += [{"campana": f"{c['id']}:{i}", "limite": a.limite} for i in range(len(c["misiones"]))]
		for pl, mp in (("sigilo", "valle_del_trigo"), ("rescate", "arenas_de_kasbah"), ("golpe_de_mano", "puerto_esperanza"),
					   ("francotirador", "valle_del_trigo"), ("contrafrancotirador", "valle_del_trigo"), ("vigia", "puerto_esperanza"),
					   ("duelo", "arenas_de_kasbah"), ("emboscada", "v_long_tan"), ("helitransporte", "v_ia_drang"), ("evacuacion", "v_khe_sanh"),
					   ("tuneles", "v_cu_chi"), ("desembarco", "h_omaha"), ("cazacarros", "h_prokhorovka"), ("supervivencia", "h_stalingrado")):
			tareas.append({"plantilla": pl, "mapa_id": mp, "limite": a.limite})

		for f in catalogo.fichas():
			if not f.get("_usuario"):
				tareas.append({"mapa_id": f["id"], "modo": "conquista", "tickets": 60, "bots": 12, "limite": a.limite})
				tareas.append({"mapa_id": f["id"], "modo": "equipos", "tickets": 30, "bots": 8, "limite": a.limite})
		with ProcessPoolExecutor(a.procesos) as ex:
			resultados = []
			for r in ex.map(_tarea, tareas):
				print(json.dumps(r, ensure_ascii=False), flush=True)
				resultados.append(r)
		(RAIZ / "data" / "logs").mkdir(parents=True, exist_ok=True)
		(RAIZ / "data" / "logs" / "jugar_automatico.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=1), encoding="utf-8")
		malas = [r for r in resultados if r.get("excepcion") or r.get("n_errores") or not r.get("terminada")]
		return 1 if malas else 0
	print(json.dumps(jugar(a.mision, a.mapa, a.modo, a.tickets, a.bots, a.limite, plantilla=a.plantilla, campana=a.campana, semilla_sim=a.semilla), ensure_ascii=False))
	return 0


if __name__ == "__main__":
	sys.exit(main())
