r"""Banco de pruebas del aterrizaje automático (asistente de vuelo + baliza a una pista), sin ventana ni sonido.

Para cada mapa y caso pone un avión del mapa en el aire, a entre 0,9 y 2,2 km de una pista, con rumbo y altura al azar
(siempre los mismos para el mismo mapa y caso), activa el asistente de vuelo, pone la baliza en la pista y deja volar
hasta 10 minutos de juego. Cuenta cuántos se paran en la pista, cuántos se estrellan (y contra qué) y cuántos no llegan.

	.venv\Scripts\python.exe herramientas\banco_aterrizaje.py                       (los mapas de serie, 6 casos)
	.venv\Scripts\python.exe herramientas\banco_aterrizaje.py --mapas h_alamein --casos 10 --traza 3
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "herramientas"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

MAPAS = ["campo_instruccion", "valle_del_trigo", "h_inglaterra_1940", "h_alamein", "v_khe_sanh", "archipielago_coral",
		 "h_pearl_harbor", "h_iwo_jima"]
SEGUNDOS = 600


def _caso(r, mid: str, caso: int, traza: bool) -> dict:
	from juego.interfaz import ayudas, partida
	from juego.mundo import catalogo
	from juego.simulacion import datos
	while len(r.app.pila) > 1:
		r.app.pila.pop()
	import pygame
	ticks = pygame.time.get_ticks
	pygame.time.get_ticks = lambda: 1000 + caso          # la semilla de la simulación: el mismo caso da siempre lo mismo
	try:
		partida.iniciar_local(r.app, catalogo.ficha(mid), "entrenamiento", bots=0, dificultad="facil", tickets=100, equipo="A")
	finally:
		pygame.time.get_ticks = ticks
	r.frames(5)
	j = [p for p in r.app.pila if type(p).__name__ == "PantallaJuego"][-1]
	import resolver_tutoriales as rt
	rt.aparecer_en(r, j)
	for _ in range(200):
		r.frames(1)
		if j.yo.get("vivo"):
			break
	sim = j.f.sim
	s = sim.soldados[j.jid]
	pistas = sorted(j.mapa.pistas, key=lambda p: bool(p.get("cubierta")))
	aviones = [v for v in sim.vehiculos.values() if v.datos.get("categoria") == "aire" and datos.tipo_base(v.tipo) in ("caza", "bombardero")
			   and not v.destruido]
	if not pistas or not aviones:
		return {"mapa": mid, "caso": caso, "res": "sin pistas o sin aviones"}
	rng = random.Random(zlib.crc32(f"{mid}:{caso}".encode()))
	pista = pistas[caso % len(pistas)]
	v = aviones[caso % len(aviones)]
	for a in v.asientos:
		a.ocupante = None
	sim._subir(s, v, 0)
	ix, iy, _ = pista["inicio"]
	T = j.mapa.tamano
	for _ in range(80):
		ang, dist = rng.uniform(0, math.tau), rng.uniform(900, 2200)
		x, y = ix + math.cos(ang) * dist, iy + math.sin(ang) * dist
		if 150 < x < T - 150 and 150 < y < T - 150:
			break
	z = j.mapa.altura(x, y) + rng.uniform(150, 300)
	v.pos, v.rumbo, v.cabeceo, v.alabeo = [x, y, z], rng.uniform(0, 360), 0.0, 0.0
	v.velocidad, v.vz, v.acelerador, v.en_suelo = float(v.datos.get("velocidad_max", 120)) * 0.6, 0.0, 0.7, False
	choques = []
	evento = sim.evento

	def anotar(tipo, **k):
		if tipo == "vehiculo_choque" and k.get("vehiculo") == v.id:
			choques.append(k.get("contra"))
		return evento(tipo, **k)
	sim.evento = anotar
	r.frames(3)
	j.asistente = {"rumbo": round(v.rumbo / 5) * 5, "altura": max(80.0, round(z / 25) * 25)}
	j.baliza = ayudas.Baliza(j.nav, pista["nombre"], pista["inicio"], j._loc())
	res, antes = "no llega", None
	for k in range(30 * SEGUNDOS):
		r.frames(1)
		if v.destruido or not s.vivo:
			res = "ESTRELLADO contra " + (choques[-1] if choques else "?")
			otros = sorted((math.dist(o.pos[:2], v.pos[:2]), o.tipo) for o in sim.vehiculos.values() if o is not v and not o.destruido)
			if antes is not None and otros:
				antes["cerca"] = (round(otros[0][0]), otros[0][1])
			break
		agl = v.pos[2] - j.mapa.suelo(v.pos[0], v.pos[1], v.pos[2] + 1)[0]
		antes = {"vel": round(v.velocidad), "agl": round(agl), "cab": round(v.cabeceo), "alabeo": round(v.alabeo), "vz": round(v.vz, 1),
				 "suelo": v.en_suelo, "guia": getattr(j, "_dbg_aterrizaje", None)}
		if v.en_suelo and abs(v.velocidad) < 1.0:
			res = "aterriza"
			break
		if traza and k % 150 == 0:
			print(f"   t={k // 30:3d} pos={[round(q) for q in v.pos]} rumbo={round(v.rumbo)} {antes}", flush=True)
	return {"mapa": mid, "caso": caso, "avion": v.tipo, "pista": pista["nombre"] + (" (cubierta)" if pista.get("cubierta") else ""),
			"res": res, "t": round(k / 30), "antes": antes}


def _mapa(args) -> list[dict]:
	mid, casos, traza = args
	import resolver_tutoriales as rt
	out = []
	for c in casos:
		r = rt.Robot()                                   # una aplicación nueva por caso: la partida anterior no sigue viva debajo
		d = _caso(r, mid, c, c == traza)
		extra = f" (antes: {d['antes']})" if d["res"].startswith("ESTRELLADO") else ""
		print(f"{mid} caso {c}: {d.get('avion')} -> {d.get('pista')}: {d['res']} en {d.get('t')} s{extra}", flush=True)
		out.append(d)
	return out


def main() -> int:
	ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	ap.add_argument("--mapas", default=",".join(MAPAS))
	ap.add_argument("--casos", type=int, default=6)
	ap.add_argument("--caso", type=int, default=None, help="solo este caso")
	ap.add_argument("--traza", type=int, default=None, help="caso del que se imprime la trayectoria")
	a = ap.parse_args()
	casos = [a.caso] if a.caso is not None else list(range(a.casos))
	trabajos = [(m, casos, a.traza) for m in a.mapas.split(",")]
	with ProcessPoolExecutor(max_workers=min(len(trabajos), os.cpu_count() or 4)) as ex:
		todos = [d for lista in ex.map(_mapa, trabajos) for d in lista]
	bien = sum(d["res"] == "aterriza" for d in todos)
	mal = sum(d["res"].startswith("ESTRELLADO") for d in todos)
	print(f"\nTOTAL: {bien} aterrizan, {mal} se estrellan, {len(todos) - bien - mal} no llegan, de {len(todos)}")
	return 0 if bien == len(todos) else 1


if __name__ == "__main__":
	sys.exit(main())
