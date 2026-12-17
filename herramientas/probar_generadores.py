r"""Prueba a fondo los generadores de mapas y de misiones.

Genera mapas de todos los biomas, con varios tamaños, relieves y semillas, y comprueba que cada uno es jugable:
banderas en tierra, bases con apariciones válidas, una ruta a pie desde la base hasta cada bandera (salvo en islas,
donde se llega en barco), vehículos sobre su elemento y la cubierta del portaaviones despejada. Después genera una misión
de cada plantilla sobre esos mapas y juega cada una unos minutos con bots, buscando errores.

	.venv\Scripts\python.exe herramientas\probar_generadores.py [--rapido]
"""
from __future__ import annotations

import argparse
import itertools
import logging
import math
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


def comprobar_mapa(m) -> list[str]:
	from juego.mundo.navegacion import Navegacion
	problemas = []
	for b in m.banderas:
		if m.es_agua(*b["pos"][:2]):
			problemas.append(f"bandera en el agua: {b['nombre']}")
	for eq, base in m.bases.items():
		if not base.get("apariciones"):
			problemas.append(f"base {eq} sin apariciones")
		for p in base.get("apariciones", []):
			if m.edificio_en(p[0], p[1]) is not None:
				problemas.append(f"aparición dentro de un edificio en la base {eq}")
	nav = Navegacion(m)
	if m.bioma not in ("islas",):
		for eq, base in m.bases.items():
			if eq == "A" and m.bioma == "costa":
				continue
			for b in m.banderas:
				if not m.es_agua(*b["pos"][:2]) and nav.ruta(base["pos"], b["pos"], "pie") is None:
					problemas.append(f"sin ruta a pie de la base {eq} a {b['nombre']}")
	for v in m.vehiculos:
		x, y = v["pos"][:2]
		from juego.simulacion import datos
		if v["tipo"] not in datos.vehiculos() and v["tipo"] in datos.OPCIONALES:
			continue                                 # 1.4.11: papel opcional sin genérico (la moto): lo pone cada ejército
		cat = datos.vehiculos()[v["tipo"]]["categoria"]
		if cat == "agua" and m.profundidad(x, y) < 1.0:
			problemas.append(f"{v['tipo']} fuera del agua en ({x:.0f}, {y:.0f})")
		if cat == "tierra" and m.es_agua(x, y):
			problemas.append(f"{v['tipo']} en el agua en ({x:.0f}, {y:.0f})")
	# Cubierta: los aviones aparcados no se estorban al despegar hacia proa.
	aviones = [v for v in m.vehiculos if v["tipo"] in ("caza", "bombardero") and len(v["pos"]) > 2 and v["pos"][2] > 10]
	for a, b in itertools.combinations(aviones, 2):
		if abs(a["pos"][0] - b["pos"][0]) < 7 and b["pos"][1] > a["pos"][1] and min(a["pos"][1], b["pos"][1]) == a["pos"][1] and a["tipo"] != "bombardero":
			problemas.append(f"en la cubierta, {b['tipo']} estorba el despegue de {a['tipo']}")
	return problemas


def main() -> int:
	logging.basicConfig(level=logging.ERROR)
	a = argparse.ArgumentParser()
	a.add_argument("--rapido", action="store_true")
	args = a.parse_args()
	from juego.ia.bots import Comandante
	from juego.mundo import generador
	from juego.simulacion import generador_misiones as gm
	from juego.simulacion import modos
	from juego.simulacion.simulacion import PASO, Simulacion

	class Errores(logging.Handler):
		def __init__(self):
			super().__init__(logging.ERROR)
			self.n = []

		def emit(self, r):
			self.n.append(r.getMessage())
	err = Errores()
	logging.getLogger().addHandler(err)
	biomas = generador.BIOMAS
	tamanos = (700, 1200) if args.rapido else (600, 1000, 1600)
	semillas = (5,) if args.rapido else (5, 91)
	total = malos = 0
	fichas = []
	t0 = time.perf_counter()
	for bioma, tamano, semilla in itertools.product(biomas, tamanos, semillas):
		f = generador.ficha_por_defecto(bioma, semilla)
		f.update(nombre=f"Prueba {bioma} {tamano}", tamano=tamano, relieve=0.3 + (semilla % 5) / 10, num_banderas=3 + semilla % 4)
		total += 1
		try:
			m = generador.generar(f)
			p = comprobar_mapa(m)
		except Exception as e:
			p = [f"EXCEPCIÓN {e!r}"]
		if p:
			malos += 1
			print(f"MAPA {bioma} {tamano} semilla {semilla}: " + "; ".join(p[:6]))
		fichas.append(f)
	print(f"Mapas: {total} generados, {malos} con problemas ({time.perf_counter() - t0:.0f} s).")
	# Misiones de todas las plantillas, jugadas unos minutos.
	misiones_mal = 0
	jugadas = 0
	for i, (plantilla, f) in enumerate(zip(itertools.cycle(gm.PLANTILLAS), fichas[:: (3 if args.rapido else 2)])):
		try:
			mi = gm.generar(f, plantilla, "A", "normal", i)
			e = gm.validar(mi)
			if e:
				raise ValueError(e)
			from juego.mundo import catalogo
			mapa = catalogo.construir(mi["ficha_mapa"])
			sim = Simulacion(mapa, None, {"tickets": 80})
			ia = Comandante(sim, "normal")
			j = sim.añadir_soldado("J", "A", False)
			ia.crear_bots("A", 5, escuadra_jugador=1, con_jugador=j.id)
			ia.crear_bots("B", 6)
			modo = modos.Mision(mi)
			sim.poner_modo(modo)
			modo.jugador_id = j.id
			from juego.ia.bots import Cerebro
			ia.cerebros[j.id] = Cerebro(j, ia.rng)
			for _ in range(int((90 if args.rapido else 180) / PASO)):
				sim.paso(PASO)
				sim.sacar_eventos()
				if sim.terminada:
					break
			jugadas += 1
		except Exception as ex:
			misiones_mal += 1
			print(f"MISIÓN {plantilla} en {f['bioma']}: {ex!r}")
	print(f"Misiones: {jugadas} jugadas, {misiones_mal} con fallos. Errores en el registro: {len(err.n)}")
	for x in err.n[:5]:
		print("  ", x[:300])
	return 1 if (malos or misiones_mal or err.n) else 0


if __name__ == "__main__":
	sys.exit(main())
