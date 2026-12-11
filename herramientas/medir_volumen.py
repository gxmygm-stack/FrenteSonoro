r"""Mide cómo de fuerte suena una partida de verdad (informe de volumen bajo, 1.4.4).

Abre el juego sin ventana, con OpenAL calculando el sonido binaural en el propio programa (modo «medicion»: no suena
nada por los altavoces), empieza una partida con bots en un mapa y, fotograma a fotograma, recoge lo que se oiría.
Al final calcula la sonoridad integrada en LUFS con el método ITU-R BS.1770 (ponderación K, bloques de 400 ms y
compuertas de -70 LUFS y -10 LU), la máxima a corto plazo (3 s) y el pico. La voz del lector no cuenta: va aparte.

Referencia: los juegos de acción suelen mezclar el combate entre -14 y -18 LUFS; el objetivo de Frente Sonoro es que
una batalla normal quede entre -24 y -14 LUFS con las opciones de fábrica.

	.venv\Scripts\python.exe herramientas\medir_volumen.py [--segundos 60] [--mapa valle_del_trigo] [--bots 16] [--comparar]

--comparar mide también con las opciones de antes de la 1.4.4 (volumen 90 %, alcance realista) para ver la diferencia.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402

FRECUENCIA = 48000
ANTES_144 = {"audio.volumen_general": 0.9, "audio.volumen_efectos": 0.9, "audio.atenuacion_voz": 0.5, "audio.alcance": "realista"}


# ---------------------------------------------------------------------- sonoridad ITU-R BS.1770
def _respuesta_k(n: int, sr: int = FRECUENCIA) -> np.ndarray:
	"""|H(f)|² de la ponderación K (filtro de estantería y paso alto de BS.1770 para 48 kHz) en las frecuencias de rfft."""
	w = 2 * np.pi * np.fft.rfftfreq(n, 1 / sr) / sr
	z = np.exp(-1j * w)

	def biquad(b, a):
		return (b[0] + b[1] * z + b[2] * z ** 2) / (a[0] + a[1] * z + a[2] * z ** 2)
	h = biquad((1.53512485958697, -2.69169618940638, 1.19839281085285), (1.0, -1.69065929318241, 0.73248077421585))
	h *= biquad((1.0, -2.0, 1.0), (1.0, -1.99004745483398, 0.99007225036621))
	return np.abs(h) ** 2


def sonoridad(estereo: np.ndarray, sr: int = FRECUENCIA) -> dict:
	"""LUFS integrada, máxima a corto plazo y pico (dBFS) de un estéreo de enteros de 16 bits o de flotantes en [-1, 1]."""
	x = estereo.astype(np.float64)
	if estereo.dtype == np.int16:
		x /= 32768.0
	bloque, salto = int(0.4 * sr), int(0.1 * sr)
	hk = _respuesta_k(bloque, sr)
	energias = []
	for i in range(0, max(1, len(x) - bloque + 1), salto):
		trozo = x[i:i + bloque]
		if len(trozo) < bloque:
			break
		e = 0.0
		for c in range(trozo.shape[1]):
			espectro = np.abs(np.fft.rfft(trozo[:, c])) ** 2
			e += float((espectro * hk).sum()) * 2 / (bloque * bloque)     # Parseval: media del cuadrado filtrado
		energias.append(e)
	energias = np.array(energias) if energias else np.zeros(1)
	lufs_bloque = -0.691 + 10 * np.log10(np.maximum(energias, 1e-12))
	validos = energias[lufs_bloque > -70]
	if not len(validos):
		integrada = -70.0
	else:
		relativa = -0.691 + 10 * math.log10(validos.mean()) - 10
		finales = validos[-0.691 + 10 * np.log10(validos) > relativa]
		integrada = -0.691 + 10 * math.log10(finales.mean()) if len(finales) else -70.0
	corto = [-0.691 + 10 * math.log10(max(energias[i:i + 30].mean(), 1e-12)) for i in range(0, max(1, len(energias) - 29), 10)]
	pico = 20 * math.log10(max(float(np.abs(x).max()), 1e-9))
	return {"lufs": round(integrada, 1), "corto_max": round(max(corto), 1), "pico_dbfs": round(pico, 1)}


# ---------------------------------------------------------------------- partida
def medir(segundos: float = 60.0, mapa: str = "valle_del_trigo", bots: int = 16, ajustes: dict | None = None, semilla: int = 7) -> dict:
	"""Juega una partida durante «segundos» (en tiempo real) y devuelve la sonoridad de lo que ha sonado."""
	os.environ["FRENTESONORO_MEDIR_VOLUMEN"] = "1"
	import pygame

	from juego.interfaz.app import App
	from juego.interfaz import partida
	from juego.mundo import catalogo
	app = App(pruebas=True)
	try:
		if not getattr(app.motor, "por_el_juego", False):
			raise RuntimeError("No hay OpenAL con cálculo por el juego: no se puede medir")
		from juego.nucleo.config import POR_DEFECTO
		fabrica = {f"audio.{k}": v for k, v in POR_DEFECTO["audio"].items()}       # se mide con las opciones de fábrica
		for clave, valor in {**fabrica, "audio.musica_activa": False, **(ajustes or {})}.items():
			app.cfg.poner(clave, valor, guardar=False)       # solo en memoria: la medición no toca las opciones del jugador
		app.aplicar_volumenes()
		app.musica.parar()
		partida.iniciar_local(app, catalogo.ficha(mapa), "conquista", bots=bots)
		for _ in range(20):
			app.paso(1 / 60, [])
		juego = next(p for p in app.pila if type(p).__name__ == "PantallaJuego")
		juego.aparecer("base", "asalto")
		while type(app.pila[-1]).__name__ != "PantallaJuego":
			app.quitar(app.pila[-1])
		trozos = []
		dt = 1 / 60
		t0 = time.perf_counter()
		siguiente = t0
		while time.perf_counter() - t0 < segundos:
			app.paso(dt, [])
			app.motor.actualizar()
			trozos.append(app.motor.calcular_muestras(int(round(dt * FRECUENCIA))))
			siguiente += dt
			espera = siguiente - time.perf_counter()
			if espera > 0:
				time.sleep(espera)                 # en tiempo real: el motor decide cuándo acaba cada sonido por el reloj
		todo = np.concatenate(trozos)
		r = sonoridad(todo)
		r.update(segundos=round(len(todo) / FRECUENCIA, 1), mapa=mapa, bots=bots)
		return r
	finally:
		app.cerrar() if hasattr(app, "cerrar") else None
		pygame.quit()


# Escena fija: siempre los mismos sonidos en los mismos sitios, para comparar opciones sin el azar de una partida.
# (segundo, clave, posición relativa (derecha, delante, arriba) o None si es tuyo, categoría, volumen, distancia de referencia)
ESCENA = [(0.0, "disparo_fusil", None, "efectos", 0.85, 7.0)] + \
	[(0.4 + 0.5 * i, "disparo_fusil", (8.0 * ((-1) ** i), d, 0.0), "efectos", 1.0, 7.0) for i, d in enumerate((10, 30, 60, 120, 30, 60, 10, 120))] + \
	[(4.5, "explosion_granada", (-12.0, 38.0, 0.0), "efectos", 1.0, 15.0), (5.2, "disparo_ametralladora", (20.0, 45.0, 0.0), "efectos", 1.0, 7.0),
	 (5.6, "disparo_ametralladora", (20.0, 45.0, 0.0), "efectos", 1.0, 7.0), (6.0, "disparo_ametralladora", (20.0, 45.0, 0.0), "efectos", 1.0, 7.0),
	 (6.8, "canon_tanque", (-40.0, 90.0, 0.0), "efectos", 1.0, 12.0)]


def medir_escena(ajustes: dict | None = None, segundos: float = 8.0) -> dict:
	"""Reproduce ESCENA con el banco y el motor del juego (cálculo por el juego, sin sonar) y mide su sonoridad."""
	os.environ["FRENTESONORO_MEDIR_VOLUMEN"] = "1"
	import pygame

	from juego.interfaz.app import App
	app = App(pruebas=True)
	try:
		if not getattr(app.motor, "por_el_juego", False):
			raise RuntimeError("No hay OpenAL con cálculo por el juego: no se puede medir")
		from juego.nucleo.config import POR_DEFECTO
		fabrica = {f"audio.{k}": v for k, v in POR_DEFECTO["audio"].items()}       # se mide con las opciones de fábrica
		for clave, valor in {**fabrica, "audio.musica_activa": False, **(ajustes or {})}.items():
			app.cfg.poner(clave, valor, guardar=False)       # solo en memoria: la medición no toca las opciones del jugador
		app.aplicar_volumenes()
		app.musica.parar()
		import random
		app.banco.rng = random.Random(1)             # siempre las mismas tomas: la escena se repite exacta
		m = app.motor
		amb = m.reproducir(app.banco.clave("amb_campo") if "amb_campo" in app.banco.variantes else "amb_campo", None, "ambiente", 0.6, bucle=True)
		pendientes = sorted(ESCENA, key=lambda e: e[0])
		dt, t, trozos = 1 / 60, 0.0, []
		t0 = time.perf_counter()
		while t < segundos:
			while pendientes and pendientes[0][0] <= t:
				_, clave, pos, cat, vol, ref = pendientes.pop(0)
				m.reproducir(app.banco.clave(clave), pos, cat, vol, relativo=True if pos else False, ref=ref, maximo=1500.0)
			m.actualizar()
			trozos.append(m.calcular_muestras(int(round(dt * FRECUENCIA))))
			t += dt
			espera = t0 + t - time.perf_counter()
			if espera > 0:
				time.sleep(espera)
		if amb:
			m.parar(amb)
		return sonoridad(np.concatenate(trozos))
	finally:
		app.cerrar() if hasattr(app, "cerrar") else None
		pygame.quit()


def main() -> int:
	ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
	ap.add_argument("--segundos", type=float, default=60.0)
	ap.add_argument("--mapa", default="valle_del_trigo")
	ap.add_argument("--bots", type=int, default=16)
	ap.add_argument("--comparar", action="store_true", help="medir también con las opciones de antes de la 1.4.4")
	ap.add_argument("--escena", action="store_true", help="la escena fija en vez de una partida (repetible)")
	a = ap.parse_args()
	if a.escena:
		import subprocess
		print("Escena con las opciones de fábrica:", json.dumps(medir_escena(), ensure_ascii=False))
		if a.comparar:
			r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, r'{RAIZ / 'herramientas'}'); import json, medir_volumen as m; "
									"print(json.dumps(m.medir_escena(m.ANTES_144)))"],
							   capture_output=True, text=True, env={**{k: v for k, v in os.environ.items() if k != "ALSOFT_CONF"}, "FRENTESONORO_SIN_AJUSTE_HRTF": "1"})
			print("Escena con las opciones de antes:  ", r.stdout.strip().splitlines()[-1] if r.returncode == 0 else r.stderr[-400:])
		return 0
	ahora = medir(a.segundos, a.mapa, a.bots)
	print("Con las opciones de fábrica:", json.dumps(ahora, ensure_ascii=False))
	if a.comparar:
		import subprocess
		r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, r'{RAIZ / 'herramientas'}'); import json, medir_volumen as m; "
								f"print(json.dumps(m.medir({a.segundos}, '{a.mapa}', {a.bots}, m.ANTES_144)))"],
						   capture_output=True, text=True, env={**{k: v for k, v in os.environ.items() if k != "ALSOFT_CONF"}, "FRENTESONORO_SIN_AJUSTE_HRTF": "1"})
		antes = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {"error": r.stderr[-300:]}
		print("Con las opciones de antes:  ", json.dumps(antes, ensure_ascii=False))
		if "lufs" in antes:
			print(f"Diferencia: {ahora['lufs'] - antes['lufs']:+.1f} LU")
	return 0


if __name__ == "__main__":
	sys.exit(main())
