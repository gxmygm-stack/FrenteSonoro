r"""Mide lo que cuesta el sonido del mundo en una partida grande, sin ventana ni altavoces.

Arranca el juego en modo de pruebas, pone un motor de audio de medida (hace todos los cálculos de la mezcla, la
oclusión, la propagación y el bus de prioridades, pero no llama a OpenAL), empieza una partida sin conexión con
16 soldados por bando en un mapa con muchos edificios y deja que el jugador lo lleve un bot. Escribe la mediana y los
percentiles 95 y 99 del tiempo por fotograma del audio (motor más sonido del mundo) y del fotograma entero.

	.venv\Scripts\python.exe herramientas\medir_audio.py                     (h_berlin, 60 segundos)
	.venv\Scripts\python.exe herramientas\medir_audio.py --mapa h_caen --segundos 120 --sin-propagacion
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def _percentiles(v: list) -> dict:
	v = sorted(v)
	n = len(v) or 1
	return {"p50": round(v[n // 2] * 1e3, 2), "p95": round(v[int(n * 0.95)] * 1e3, 2), "p99": round(v[int(n * 0.99)] * 1e3, 2),
			"max": round(v[-1] * 1e3, 2) if v else 0}


def medir(mapa_id: str = "h_berlin", segundos: float = 60.0, bots: int = 16, propagacion: bool | None = None) -> dict:
	from juego.audio import motor as motor_audio
	from juego.ia.bots import Cerebro
	from juego.interfaz import partida
	from juego.interfaz.app import App
	from juego.mundo import catalogo

	app = App(pruebas=True)
	medida = motor_audio.MotorAudio()                 # calcula todo, no suena
	medida.nombre = "medida"
	medida.buffers.update(app.motor.buffers)
	medida.duraciones.update(app.motor.duraciones)
	app.motor = medida
	app.banco.motor = medida
	app.voces.motor = medida
	if propagacion is not None:
		app.cfg.poner("audio.propagacion", propagacion, guardar=False)
	app.cfg.poner("juego.pausa_automatica", "no", guardar=False)    # que nada pare la partida
	app.aplicar_volumenes()
	juego = partida.iniciar_local(app, catalogo.ficha(mapa_id), "conquista", bots=bots, tickets=999)
	if juego is None:
		raise SystemExit("No se pudo empezar la partida")
	sim = juego.f.sim
	yo = sim.soldados[juego.jid]
	sim.aparecer(yo)
	sim.ia.cerebros[yo.id] = Cerebro(yo, sim.ia.rng)
	while app.pila and app.pila[-1] is not juego:
		app.pila.pop()

	t_audio, t_frame = [], []
	mundo_act = juego.audio.actualizar
	motor_act = medida.actualizar
	acum = [0.0]

	def mundo(*a, **k):
		t = time.perf_counter()
		mundo_act(*a, **k)
		acum[0] += time.perf_counter() - t

	def motor():
		t = time.perf_counter()
		motor_act()
		acum[0] += time.perf_counter() - t
	juego.audio.actualizar = mundo
	medida.actualizar = motor
	n = int(segundos * 60)
	maximo_sonidos = 0
	for _ in range(n):
		acum[0] = 0.0
		juego.pausada = False
		juego._pausa_evento = False
		t = time.perf_counter()
		app.paso(1 / 60, [])
		t_frame.append(time.perf_counter() - t)
		t_audio.append(acum[0])
		maximo_sonidos = max(maximo_sonidos, len(medida.sonidos))
	prop = getattr(medida, "estadisticas_propagacion", lambda: {})()
	res = {"mapa": mapa_id, "segundos": segundos, "segundos_simulados": round(sim.t, 1), "soldados": len(sim.soldados), "audio_ms": _percentiles(t_audio), "fotograma_ms": _percentiles(t_frame),
		   "sonidos_a_la_vez_max": maximo_sonidos, "propagacion": prop}
	app.cerrar()
	return res


def main():
	p = argparse.ArgumentParser()
	p.add_argument("--mapa", default="h_berlin")
	p.add_argument("--segundos", type=float, default=60.0)
	p.add_argument("--bots", type=int, default=16)
	p.add_argument("--sin-propagacion", action="store_true")
	p.add_argument("--con-propagacion", action="store_true")
	a = p.parse_args()
	prop = False if a.sin_propagacion else True if a.con_propagacion else None
	print(json.dumps(medir(a.mapa, a.segundos, a.bots, prop), ensure_ascii=False))


if __name__ == "__main__":
	main()
