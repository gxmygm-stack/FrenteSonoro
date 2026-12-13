r"""Cronometra cada opción de Opciones, Sonido y música (y de sus submenús) con el motor OpenAL de verdad, sin sonar.

Cambia cada ajuste un paso y lo devuelve a su valor, marca y desmarca cada casilla y prueba cada HRTF, como lo haría
quien juega con las flechas e Intro. Para cada una mide:

- lo que tarda la llamada en el hilo principal (el juego está congelado mientras tanto);
- si deja trabajo en segundo plano (carga de sonidos), cuánto tarda en acabar y el fotograma más largo mientras tanto.

Usa unas opciones de prueba en una carpeta temporal: no toca las tuyas.

	.venv\Scripts\python.exe herramientas\medir_opciones_sonido.py [--json salida.json] [--motor openal|estereo|nulo]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("FRENTE_IDIOMA", "es")

# Opciones que no se pulsan: vuelven atrás o solo informan.
NO_PULSAR = ("volver", "motor en uso", "estado:", "modo escucha")


def preparar(motor: str):
	"""Una App con unas opciones temporales y el motor pedido (OpenAL calcula sin sonar: modo de medición)."""
	from juego.nucleo import rutas
	carpeta = Path(tempfile.mkdtemp(prefix="frente_medir_opciones_"))
	rutas.config = lambda: carpeta
	from juego.nucleo.config import Config
	cfg = Config()
	cfg.poner("audio.motor", "estereo" if motor == "estereo" else "auto")
	cfg.poner("audio.pack_sonidos", "real_cc0")
	if motor == "openal":
		os.environ["FRENTESONORO_MEDIR_VOLUMEN"] = "1"
	from juego.interfaz import app as modulo_app
	if motor == "estereo":
		# App(pruebas=True) pide el motor nulo: aquí se quiere el estéreo de pygame de verdad.
		original = modulo_app.motor_audio.crear
		modulo_app.motor_audio.crear = lambda pref, hrtf, nulo=False, **k: original("estereo", hrtf, nulo=False, **k)
	return modulo_app.App(pruebas=True)


def cargando(app) -> bool:
	f = getattr(app.banco, "cargando", None)
	return bool(f()) if callable(f) else False


def bombear(app, minimo: int = 3, tope: float = 180.0) -> tuple[float, float, int]:
	"""Pasa fotogramas hasta que no quede carga en segundo plano. Devuelve (segundos hasta acabar, fotograma más
	largo en ms, fotogramas)."""
	t0 = time.perf_counter()
	peor = 0.0
	n = 0
	while (n < minimo or cargando(app)) and time.perf_counter() - t0 < tope:
		a = time.perf_counter()
		app.paso(1 / 60, [])
		peor = max(peor, time.perf_counter() - a)
		n += 1
		if cargando(app):
			time.sleep(0.004)                    # lo que dura el resto de un fotograma de verdad (dibujo, espera)
	return time.perf_counter() - t0, peor * 1000, n


def nombre(o) -> str:
	t = o.texto() if callable(o.texto) else o.texto
	return str(t)


def medir_menu(app, menu, ruta: str, filas: list, profundidad: int = 0) -> None:
	from juego.interfaz.menus import Menu
	i = 0
	while True:
		ops = menu.opciones
		if i >= len(ops):
			break
		o = ops[i]
		n = nombre(o)
		i += 1
		if any(n.lower().startswith(x) for x in NO_PULSAR) or getattr(o, "es_volver", False):
			continue
		etiqueta = f"{ruta} > {n.split(':')[0]}" if ruta else n.split(":")[0]
		if o.es_ajuste():
			if len(o.valores) < 2:
				continue
			delta = 1 if o.indice + 1 < len(o.valores) else -1
			for paso, d in (("cambio", delta), ("vuelta", -delta)):
				ops = menu.opciones
				o = ops[i - 1]
				t = time.perf_counter()
				menu.ajustar(o, d)
				llamada = (time.perf_counter() - t) * 1000
				total, peor, _ = bombear(app)
				filas.append({"opcion": etiqueta, "paso": paso, "llamada_ms": round(llamada, 1), "fondo_s": round(total, 2), "fotograma_max_ms": round(peor, 1)})
			continue
		if o.accion is None:
			continue
		antes = len(app.pila)
		t = time.perf_counter()
		menu.activar(o)
		llamada = (time.perf_counter() - t) * 1000
		total, peor, _ = bombear(app)
		if len(app.pila) > antes and isinstance(app.pila[-1], Menu) and app.pila[-1] is not menu:
			sub = app.pila[-1]
			if profundidad < 3:
				medir_menu(app, sub, etiqueta, filas, profundidad + 1)
			t = time.perf_counter()
			app.quitar(sub)
			salir = (time.perf_counter() - t) * 1000
			if salir > 20:
				filas.append({"opcion": etiqueta + " (salir)", "paso": "salir", "llamada_ms": round(salir, 1), "fondo_s": 0.0, "fotograma_max_ms": 0.0})
			continue
		filas.append({"opcion": etiqueta, "paso": "activar", "llamada_ms": round(llamada, 1), "fondo_s": round(total, 2), "fotograma_max_ms": round(peor, 1)})
		if o.casilla is not None:
			t = time.perf_counter()
			menu.activar(menu.opciones[i - 1])
			llamada = (time.perf_counter() - t) * 1000
			total, peor, _ = bombear(app)
			filas.append({"opcion": etiqueta, "paso": "vuelta", "llamada_ms": round(llamada, 1), "fondo_s": round(total, 2), "fotograma_max_ms": round(peor, 1)})


def main() -> int:
	ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	ap.add_argument("--json", default="")
	ap.add_argument("--motor", default="openal", choices=("openal", "estereo", "nulo"))
	ap.add_argument("--solo", default="", help="medir solo las opciones cuyo nombre empiece así")
	a = ap.parse_args()
	t = time.perf_counter()
	app = preparar(a.motor)
	print(f"Juego abierto en {time.perf_counter() - t:.2f} s; motor {app.motor.nombre}")
	bombear(app)
	from juego.interfaz.pantallas import menu_opciones
	menu_opciones(app)
	opciones = app.pila[-1]
	sonido = next(o for o in opciones.opciones if nombre(o).startswith("Sonido y música"))
	opciones.activar(sonido)
	menu = app.pila[-1]
	filas: list = []
	if a.solo:
		NO = tuple(nombre(o).lower() for o in menu.opciones if not nombre(o).startswith(a.solo))
		global NO_PULSAR
		NO_PULSAR = NO_PULSAR + tuple(x for x in NO if x)
	medir_menu(app, menu, "", filas)
	app.cerrar()
	print(f"{'opción':70} {'paso':8} {'llamada ms':>11} {'fondo s':>8} {'fotograma máx ms':>17}")
	for f in filas:
		print(f"{f['opcion'][:70]:70} {f['paso']:8} {f['llamada_ms']:>11} {f['fondo_s']:>8} {f['fotograma_max_ms']:>17}")
	lentas = [f for f in filas if f["llamada_ms"] > 100 or f["fotograma_max_ms"] > 100]
	print(f"\n{len(filas)} medidas; {len(lentas)} pasan de 100 ms en el hilo principal.")
	if a.json:
		Path(a.json).write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
	return 0


if __name__ == "__main__":
	sys.exit(main())
