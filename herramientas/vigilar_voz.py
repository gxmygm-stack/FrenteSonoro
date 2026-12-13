r"""Vigila que el juego no repita avisos sin parar (lo que hace que el lector «se enloquezca»).

Juega sin ventana ni sonido los tutoriales, la primera misión de cada campaña, todas las misiones sueltas, batallas
históricas y un mapa de cada mod. En cada partida aparece, prueba la baliza hacia cada destino que ofrece el menú de
la baliza (llega, se queda, se aleja y vuelve; en los vehículos además sube y baja) y deja correr el combate. Graba
todo lo que se manda al lector y marca:

- la misma frase 4 veces o más en 5 segundos de partida;
- más de 14 frases en 2 segundos.

	.venv\Scripts\python.exe herramientas\vigilar_voz.py [--procesos 6] [--solo tutoriales,campanas,misiones,batallas,mods]

Informe en data\logs\vigilar_voz.json. Sale con 1 si hay alguna repetición.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "herramientas"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

DT = 1 / 30
MISMA_VECES, MISMA_VENTANA = 4, 5.0
MUCHAS, MUCHAS_VENTANA = 14, 2.0


def _problemas(dichos: list[tuple[float, str]]) -> list[str]:
	out = []
	por_texto = collections.defaultdict(list)
	for t, texto in dichos:
		por_texto[texto].append(t)
	for texto, ts in por_texto.items():
		for i in range(len(ts) - MISMA_VECES + 1):
			if ts[i + MISMA_VECES - 1] - ts[i] <= MISMA_VENTANA:
				out.append(f"repetida: «{texto[:90]}» {len(ts)} veces (4 en {ts[i + MISMA_VECES - 1] - ts[i]:.1f} s)")
				break
	ts = [t for t, _ in dichos]
	for i in range(len(ts) - MUCHAS + 1):
		ventana = [t for _, t in dichos[i:i + MUCHAS]]
		if any(t.startswith(("Aparición", "Apareces", "Te ha abatido")) for t in ventana):
			continue                                   # caer y volver a aparecer: los menús hablan seguido, es lo normal
		if ts[i + MUCHAS - 1] - ts[i] <= MUCHAS_VENTANA:
			out.append(f"avalancha: {MUCHAS} frases en {ts[i + MUCHAS - 1] - ts[i]:.1f} s desde el segundo {ts[i]:.0f}: "
					   + " | ".join(t[:50] for _, t in dichos[i:i + MUCHAS]))
			break
	return out


def jugar(escenario: dict) -> dict:
	"""Una partida: escenario = {"tipo": ..., "id": ..., "nombre": ...}."""
	import pygame

	from juego.nucleo import config
	config.Config.guardar = lambda self, *a, **k: None    # varios procesos a la vez: nadie toca las opciones del jugador
	from resolver_tutoriales import K, Robot, aparecer_en, juego_de
	r = Robot()
	app = r.app
	dichos: list[tuple[float, str]] = []
	reloj = {"t": 0.0}
	for nombre in ("decir",):                      # aviso() acaba en decir(): solo se espía decir, para no contar doble
		original = getattr(app.voz, nombre)

		def espia(texto, *a, _o=original, **k):
			dichos.append((reloj["t"], str(texto)))
			return _o(texto, *a, **k)
		setattr(app.voz, nombre, espia)

	def frames(n):
		for _ in range(int(n)):
			app.paso(DT, [])
			reloj["t"] += DT
	try:
		from juego.interfaz import partida
		from juego.mundo import catalogo
		tipo, ident = escenario["tipo"], escenario["id"]
		if tipo == "tutorial":
			from juego.interfaz import tutoriales
			tutoriales.iniciar(app, next(t for t in tutoriales.TUTORIALES if t["id"] == ident))
		elif tipo in ("campana", "mision"):
			m = escenario["mision"]
			partida.iniciar_local(app, m["ficha_mapa"], "mision", dificultad=m.get("dificultad", "normal"), equipo=m.get("equipo_jugador", "A"), mision=m,
								  bots=8)
		else:
			partida.iniciar_local(app, catalogo.ficha(ident), "conquista", bots=10)
		frames(5)
		j = juego_de(app)
		if j is None:
			return {**escenario, "error": "no ha arrancado la partida", "problemas": []}
		aparecer_en(r, j)
		frames(60)
		while app.pila and type(app.pila[-1]).__name__ != "PantallaJuego":
			app.quitar(app.pila[-1])
		probados = 0
		from juego.interfaz.pantallas_partida import MenuBaliza
		menu = MenuBaliza(app, j)
		opciones = [o for o in menu.opciones if o.accion is not None and not getattr(o, "es_volver", False)]
		for o in opciones[:12]:
			if not j.yo.get("vivo"):
				aparecer_en(r, j)
				frames(30)
			app.poner(menu)
			try:
				o.accion()
			except Exception:
				continue
			while app.pila and type(app.pila[-1]).__name__ != "PantallaJuego":
				app.quitar(app.pila[-1])
			b = j.baliza
			if b is None:
				continue
			probados += 1
			s = j.f.sim.soldados.get(j.jid)
			if s is None or s.vehiculo is not None:
				frames(90)                                 # en un vehículo (barco, destructor) no se teletransporta, pero el
				j.baliza = None                            # tiempo pasa: nadie elige 12 destinos en el mismo instante
				continue
			d = b.destino
			destino = [d[0] + 2.5, d[1], j.mapa.suelo(d[0] + 2.5, d[1], (d[2] if len(d) > 2 else 0) + 1)[0]]
			s.pos = list(destino)
			frames(90)                                     # junto al destino, 3 s
			s.pos = [destino[0] + 60, destino[1], j.mapa.suelo(destino[0] + 60, destino[1], destino[2] + 1)[0]]
			frames(30)                                     # se aleja
			s.pos = list(destino)
			frames(30)                                     # vuelve
			if b.dinamica is not None:                     # un vehículo: sube, espera y baja
				r.tecla(K.K_e)
				frames(90)
				r.tecla(K.K_e)
				frames(30)
			j.baliza = None
		frames(30 * 25)                                    # 25 s de combate con los bots
		return {**{k: v for k, v in escenario.items() if k != "mision"}, "destinos_probados": probados, "frases": len(dichos),
				"problemas": _problemas(dichos)}
	except Exception as e:
		import traceback
		return {**{k: v for k, v in escenario.items() if k != "mision"}, "error": f"{type(e).__name__}: {e}", "traza": traceback.format_exc()[-600:],
				"problemas": _problemas(dichos)}
	finally:
		try:
			app.cerrar()
		except Exception:
			pass
		pygame.quit()


def escenarios(grupos: set[str]) -> list[dict]:
	from juego.interfaz import tutoriales
	from juego.mundo import catalogo
	from juego.simulacion import campanas
	from juego.simulacion import generador_misiones as gm
	out = []
	if "tutoriales" in grupos:
		out += [{"tipo": "tutorial", "id": t["id"], "nombre": t["nombre"]} for t in tutoriales.TUTORIALES]
	if "campanas" in grupos:
		for c in campanas.listar():
			if c.get("misiones"):
				out.append({"tipo": "campana", "id": c["id"], "nombre": c.get("nombre", c["id"]), "mision": c["misiones"][0]})
	if "misiones" in grupos:
		for m in gm.listar():
			out.append({"tipo": "mision", "id": m.get("id", "?"), "nombre": m.get("nombre", "?"), "mision": m})
	fichas = catalogo.fichas()
	if "batallas" in grupos:
		historicas = [f for f in fichas if str(f.get("id", "")).startswith(("h_", "v_"))]
		out += [{"tipo": "batalla", "id": f["id"], "nombre": f.get("nombre", f["id"])} for f in historicas[::8]]
	if "mods" in grupos:
		from juego.nucleo import mods
		from juego.nucleo.cifrado import leer_json
		ids = {f["id"] for f in fichas}
		for carpeta in mods.carpetas("mapas"):
			for archivo in sorted(Path(carpeta).glob("*.json"))[:1]:
				ident = (leer_json(archivo) or {}).get("id", archivo.stem)
				if ident in ids:
					out.append({"tipo": "mod", "id": ident, "nombre": f"{Path(carpeta).parent.name}: {ident}"})
	return out


def main() -> int:
	ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
	ap.add_argument("--procesos", type=int, default=6)
	ap.add_argument("--solo", default="tutoriales,campanas,misiones,batallas,mods")
	a = ap.parse_args()
	os.environ.setdefault("FRENTE_TODOS_LOS_MODS", "1")
	lista = escenarios(set(a.solo.split(",")))
	print(f"{len(lista)} partidas")
	with ProcessPoolExecutor(max_workers=max(1, a.procesos)) as ex:
		resultados = list(ex.map(jugar, lista))
	malos = [r for r in resultados if r.get("problemas") or r.get("error")]
	for r in resultados:
		marca = "MAL" if r in malos else "bien"
		print(f"{marca:4s} {r['tipo']:8s} {str(r['nombre'])[:50]:50s} destinos {r.get('destinos_probados', '-')}, frases {r.get('frases', '-')}"
			  + (f" | {r.get('error')}" if r.get("error") else "") + ("".join(f"\n       {p}" for p in r.get("problemas", []))))
	(RAIZ / "data" / "logs").mkdir(parents=True, exist_ok=True)
	(RAIZ / "data" / "logs" / "vigilar_voz.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=1), encoding="utf-8")
	print(f"\n{len(resultados) - len(malos)} bien, {len(malos)} con problemas")
	return 1 if malos else 0


if __name__ == "__main__":
	sys.exit(main())
