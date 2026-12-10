r"""Crea perfiles HRTF sintéticos en el formato de OpenAL Soft (.mhr, «MinPHR03») a partir de un modelo de cabeza.

Son alternativas libres al HRTF de serie de OpenAL Soft (medido en una persona real). No copian ninguna base de datos:
se calculan con un modelo estructural (Brown y Duda, 1998): una cabeza esférica que da sombra a los agudos y retrasa el
sonido en el oído lejano (fórmula de Woodworth), más unos ecos del pabellón de la oreja que cambian con la altura y con
delante o detrás. Cada tamaño de cabeza cambia la diferencia de tiempo entre los oídos, que es lo que más varía de una
persona a otra. Son de este proyecto y van con su misma licencia.

	.venv\Scripts\python.exe herramientas\crear_hrtf.py                 (escribe data\hrtf\*.mhr)
	.venv\Scripts\python.exe herramientas\crear_hrtf.py --salida carpeta

Formato (docs/hrtf.txt de OpenAL Soft): «MinPHR03», frecuencia (u32), tipo de canal (u8: 0 mono), muestras por
respuesta (u8, 8 a 128), número de campos (u8); por campo, distancia en mm (u16), número de elevaciones (u8) y
acimuts por elevación (u8 cada uno); después los coeficientes de todas las respuestas (24 bits con signo) y por
último los retrasos (u8 en coma fija 6.2). Las elevaciones van de -90 a 90 y los acimuts en el sentido de las agujas
del reloj desde delante. En mono cada respuesta es la del oído izquierdo; OpenAL Soft refleja el derecho.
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
N_FFT = 512
TAPS = 64
C = 343.0
# Ecos del pabellón (Brown y Duda): coeficiente de reflexión, A y B (muestras a 44,1 kHz).
PABELLON = [(0.5, 1.0, 2.0), (-1.0, 5.0, 4.0), (0.5, 5.0, 7.0), (-0.25, 5.0, 11.0), (0.25, 5.0, 13.0)]

CABEZAS = {
	"pequena": {"radio": 0.075, "d": 1.0, "nombre": "Frente Sonoro cabeza pequena"},
	"mediana": {"radio": 0.0875, "d": 0.9, "nombre": "Frente Sonoro cabeza mediana"},
	"grande": {"radio": 0.10, "d": 0.8, "nombre": "Frente Sonoro cabeza grande"},
}


def _direccion(az: float, el: float) -> np.ndarray:
	"""Vector (derecha, delante, arriba) de un acimut (grados, horario desde delante) y una elevación."""
	a, e = math.radians(az), math.radians(el)
	return np.array([math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)])


def respuesta_oido_izquierdo(az: float, el: float, radio: float, d: float) -> tuple[np.ndarray, float]:
	"""Respuesta al impulso de fase mínima (TAPS muestras) y retraso en muestras del oído izquierdo."""
	oido = _direccion(-100.0, 0.0)                      # las orejas están algo detrás del centro de la cabeza
	fuente = _direccion(az, el)
	beta = math.acos(max(-1.0, min(1.0, float(np.dot(oido, fuente)))))   # ángulo entre la oreja y la fuente
	w0 = C / radio
	f = np.fft.rfftfreq(N_FFT, 1.0 / SR)
	w = 2 * math.pi * f
	alfa_min, beta_min = 0.1, math.radians(150.0)
	alfa = (1 + alfa_min / 2) + (1 - alfa_min / 2) * math.cos(beta / beta_min * math.pi)
	h = (1 + 1j * alfa * w / (2 * w0)) / (1 + 1j * w / (2 * w0))       # sombra de la cabeza
	# Pabellón: ecos que dependen de la elevación (y de delante o detrás, con cos(θ/2)).
	lateral = math.degrees(math.asin(max(-1.0, min(1.0, fuente[0]))))  # ángulo lateral de la fuente
	delante = math.degrees(math.atan2(fuente[2], fuente[1]))            # ángulo polar: 0 delante, 90 arriba, 180 detrás
	theta = math.radians(max(-90.0, min(90.0, -lateral)))              # del lado de esta oreja, el eco es más claro
	phi = 90.0 - delante
	pab = np.ones_like(h)
	for rho, a, b in PABELLON:
		tau = a * math.cos(theta / 2) * math.sin(math.radians(d * (90.0 - phi))) + b
		pab = pab + rho * 0.5 * np.exp(-1j * w * tau / SR)
	h = h * pab
	# Detrás, la oreja tapa algo los agudos (ayuda a separar delante de detrás).
	detras = max(0.0, -fuente[1])
	sombra = 1.0 / (1 + 1j * f / (4000.0 + 8000.0 * (1 - detras)))
	h = h * (1 - 0.5 * detras + 0.5 * detras * sombra)
	# Fase mínima por el cepstro real.
	mag = np.maximum(np.abs(h), 1e-5)
	espectro_log = np.log(np.concatenate([mag, mag[-2:0:-1]]))
	cep = np.fft.ifft(espectro_log).real
	n = len(cep)
	ventana = np.zeros(n)
	ventana[0] = 1.0
	ventana[1:n // 2] = 2.0
	ventana[n // 2] = 1.0
	hmin = np.fft.ifft(np.exp(np.fft.fft(cep * ventana))).real[:TAPS]
	hmin[-16:] *= np.hanning(32)[16:]                    # caída suave al final
	# Retraso por la vuelta a la cabeza (Woodworth).
	if beta < math.pi / 2:
		t = radio / C * (1 - math.cos(beta))
	else:
		t = radio / C * (1 + beta - math.pi / 2)
	return hmin, t * SR


def elevaciones() -> list[tuple[float, int]]:
	out = []
	for el in range(-90, 91, 10):
		n = 1 if abs(el) == 90 else max(4, min(72, int(round(72 * math.cos(math.radians(el))))))
		out.append((float(el), n))
	return out


def crear(radio: float, d: float) -> bytes:
	evs = elevaciones()
	respuestas, retrasos = [], []
	for el, n in evs:
		for i in range(n):
			az = 360.0 * i / n
			hrir, ret = respuesta_oido_izquierdo(az, el, radio, d)
			respuestas.append(hrir)
			retrasos.append(ret)
	todas = np.array(respuestas)
	todas *= 0.9 / np.abs(todas).max()
	minimo = min(retrasos)
	cab = b"MinPHR03" + struct.pack("<IBBB", SR, 0, TAPS, 1) + struct.pack("<HB", 1000, len(evs)) + bytes(n for _, n in evs)
	coef = np.clip(np.round(todas * 8388607), -8388608, 8388607).astype(np.int32).ravel()
	b = coef.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes()      # 24 bits, little endian
	ret = bytes(int(max(0, min(63 * 4, round((r - minimo) * 4)))) for r in retrasos)
	return cab + b + ret


def main(argv=None) -> int:
	p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	p.add_argument("--salida", default=str(RAIZ / "data" / "hrtf"))
	a = p.parse_args(argv)
	salida = Path(a.salida)
	salida.mkdir(parents=True, exist_ok=True)
	for cab in CABEZAS.values():
		ruta = salida / f"{cab['nombre']}.mhr"
		ruta.write_bytes(crear(cab["radio"], cab["d"]))
		print(ruta)
	return 0


if __name__ == "__main__":
	sys.exit(main())
