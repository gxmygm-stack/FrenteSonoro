r"""Cose el punto de bucle de un OGG con un fundido cruzado (para bucles que el generador deja con un salto).

Uso: .venv\Scripts\python.exe herramientas\coser_bucle.py archivo.ogg [más.ogg ...] [--ms 80]
"""
import sys

import numpy as np
import soundfile as sf


def coser(ruta: str, ms: float = 80.0) -> None:
	x, sr = sf.read(ruta, always_2d=True, dtype="float64")
	n = int(sr * ms / 1000)
	if len(x) < 4 * n:
		return
	cola, inicio = x[-n:], x[:n]
	t = np.linspace(0, 1, n)[:, None]
	y = x[:-n].copy()
	y[:n] = inicio * t + cola * (1 - t)            # el final se funde con el principio: sin salto al repetir
	sf.write(ruta, y if y.shape[1] > 1 else y[:, 0], sr, format="OGG", subtype="VORBIS")
	print(f"{ruta}: cosido con {ms:.0f} ms")


if __name__ == "__main__":
	args = sys.argv[1:]
	ms = 80.0
	if "--ms" in args:
		i = args.index("--ms")
		ms = float(args[i + 1])
		del args[i:i + 2]
	for a in args:
		coser(a, ms)
