r"""Convierte HRTF medidos en formato SOFA (AES69) al formato de OpenAL Soft (.mhr, «MinPHR03») para data\hrtf.

Se usó para incluir cuatro sujetos de la base SADIE II de la Universidad de York (licencia Apache 2.0; ver
data\hrtf\LICENCIA_SADIE_II.txt). Necesita h5py, que hoy no tiene versión para Python 3.15, así que se ejecuta con
otro Python que lo tenga (por ejemplo 3.13). El juego no lo necesita: solo carga los .mhr ya convertidos.

	py -3.13 herramientas\convertir_sofa.py archivo.sofa "Nombre del HRTF" [--salida data\hrtf]

Qué hace: para cada dirección de una rejilla regular (elevación cada 10 grados de -90 a 90, acimut según la elevación)
toma la medida más cercana del oído izquierdo, mide su retraso (inicio del impulso con precisión de un cuarto de
muestra), la convierte a fase mínima de 64 muestras y escribe el archivo como hace herramientas\crear_hrtf.py. En mono,
OpenAL Soft obtiene el oído derecho reflejando el izquierdo. Cambios respecto al original: remuestreado a 44,1 kHz si
hace falta, reducción a fase mínima y a 64 muestras, retraso redondeado a un cuarto de muestra y normalización.
"""
from __future__ import annotations

import argparse
import math
import struct
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
SR = 44100
TAPS = 64


def leer_sofa(ruta: Path):
	import h5py
	with h5py.File(ruta, "r") as f:
		ir = np.array(f["Data.IR"])                 # [M, R, N]
		sr = float(np.array(f["Data.SamplingRate"]).ravel()[0])
		pos = np.array(f["SourcePosition"])         # [M, 3]: acimut (antihorario), elevación, distancia
		recv = np.array(f["ReceiverPosition"]).reshape(-1, 3) if "ReceiverPosition" in f else None
	izq = 0
	if recv is not None and recv.shape[0] >= 2 and recv[1, 1] > recv[0, 1]:
		izq = 1                                      # el receptor con y positiva es el oído izquierdo
	return ir[:, izq, :], sr, pos


def remuestrear(x: np.ndarray, sr0: float) -> np.ndarray:
	if abs(sr0 - SR) < 1:
		return x
	n = x.shape[-1]
	m = int(round(n * SR / sr0))
	X = np.fft.rfft(x, axis=-1)
	k = m // 2 + 1
	Y = np.zeros(x.shape[:-1] + (k,), complex)
	Y[..., :min(k, X.shape[-1])] = X[..., :min(k, X.shape[-1])]
	return np.fft.irfft(Y, n=m, axis=-1) * (m / n)


def inicio(h: np.ndarray) -> float:
	"""Retraso del impulso en muestras: primer cruce del 15 % del pico, interpolado (precisión de 1/4 de muestra)."""
	sobre = 8
	n = len(h)
	H = np.fft.rfft(h, n * sobre)
	fino = np.abs(np.fft.irfft(H * sobre, n * sobre))
	umbral = 0.15 * fino.max()
	i = int(np.argmax(fino > umbral))
	return i / sobre


def fase_minima(h: np.ndarray) -> np.ndarray:
	nfft = 1024
	mag = np.maximum(np.abs(np.fft.rfft(h, nfft)), 1e-6)
	espectro_log = np.log(np.concatenate([mag, mag[-2:0:-1]]))
	cep = np.fft.ifft(espectro_log).real
	n = len(cep)
	v = np.zeros(n)
	v[0] = 1.0
	v[1:n // 2] = 2.0
	v[n // 2] = 1.0
	hmin = np.fft.ifft(np.exp(np.fft.fft(cep * v))).real[:TAPS]
	hmin[-16:] *= np.hanning(32)[16:]
	return hmin


def elevaciones() -> list[tuple[float, int]]:
	out = []
	for el in range(-90, 91, 10):
		n = 1 if abs(el) == 90 else max(4, min(72, int(round(72 * math.cos(math.radians(el))))))
		out.append((float(el), n))
	return out


def convertir(ruta: Path) -> bytes:
	ir, sr0, pos = leer_sofa(ruta)
	ir = remuestrear(ir.astype(np.float64), sr0)
	az_sofa = np.radians(pos[:, 0])
	el_sofa = np.radians(pos[:, 1])
	vec = np.stack([np.cos(el_sofa) * np.cos(az_sofa), np.cos(el_sofa) * np.sin(az_sofa), np.sin(el_sofa)], axis=1)
	evs = elevaciones()
	respuestas, retrasos = [], []
	for el, n in evs:
		for i in range(n):
			az_horario = 360.0 * i / n
			a, e = math.radians(-az_horario), math.radians(el)          # SOFA mide el acimut al revés
			d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
			k = int(np.argmax(vec @ d))                                # la medida más cercana
			h = ir[k]
			retrasos.append(inicio(h))
			respuestas.append(fase_minima(h))
	todas = np.array(respuestas)
	todas *= 0.9 / np.abs(todas).max()
	minimo = min(retrasos)
	cab = b"MinPHR03" + struct.pack("<IBBB", SR, 0, TAPS, 1) + struct.pack("<HB", 1200, len(evs)) + bytes(n for _, n in evs)
	coef = np.clip(np.round(todas * 8388607), -8388608, 8388607).astype(np.int32).ravel()
	b = coef.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
	ret = bytes(int(max(0, min(63 * 4, round((r - minimo) * 4)))) for r in retrasos)
	return cab + b + ret


def main(argv=None) -> int:
	p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	p.add_argument("sofa")
	p.add_argument("nombre")
	p.add_argument("--salida", default=str(RAIZ / "data" / "hrtf"))
	a = p.parse_args(argv)
	salida = Path(a.salida)
	salida.mkdir(parents=True, exist_ok=True)
	ruta = salida / f"{a.nombre}.mhr"
	ruta.write_bytes(convertir(Path(a.sofa)))
	print(ruta, ruta.stat().st_size, "bytes")
	return 0


if __name__ == "__main__":
	sys.exit(main())
