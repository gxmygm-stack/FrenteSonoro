"""Generador procedural de la música de relleno de Frente Sonoro.

Compone y sintetiza, sin grabaciones ni modelos de IA, al menos una pista por circunstancia del juego y la guarda
en data/musica/<circunstancia>/<circunstancia>_NN.ogg (OGG Vorbis, estéreo, 44,1 kHz).

Todo es determinista: cada pista usa una semilla fija derivada de su nombre, así que repetir la orden da la misma
música. Solo necesita numpy y soundfile.

Uso (desde la carpeta del proyecto):

	.venv\\Scripts\\python.exe herramientas\\generar_musica.py [--solo menu,aire] [--forzar] [--lista]

- Sin --forzar no se sobrescriben las pistas que ya existen.
- --solo limita la generación a unas circunstancias (nombres de carpeta separados por comas) o a pistas concretas
  (por ejemplo menu_02).
- --lista muestra las pistas que sabe generar y termina.

Cómo funciona, en pocas palabras:
- Cada pista es una «pieza»: tempo, compás, tonalidad y modo, una progresión de acordes y capas (colchón de
  cuerdas, bajo, ostinato, melodía, el tema principal, metales, timbales, caja, bombo y platillo).
- El tema principal (leitmotiv) es el mismo motivo de 8 compases en todas las piezas que lo usan, adaptado al modo.
- Los instrumentos son síntesis aditiva y de dientes de sierra sin aliasing (cuerdas con vibrato y varias voces,
  metales con brillo que crece con el ataque, trompas más oscuras, clarinete de armónicos impares, arpa, pizzicato,
  timbal de modos inarmónicos, caja, bombo y platillo de ruido filtrado).
- Las pistas en bucle se renderizan con cola y la cola se suma al principio; la reverberación, los filtros y el
  limitador son circulares, así que el punto de bucle no tiene costura.
- La sonoridad se ajusta por pista (aproximación a LUFS) y el pico queda por debajo de -1 dBFS.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import zlib
from bisect import bisect_right
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100
RAIZ = Path(__file__).resolve().parent.parent
DIR_MUSICA = RAIZ / "data" / "musica"

CIRCUNSTANCIAS = (
	"menu", "carga", "briefing", "entrenamiento", "combate_calma", "combate_tension", "combate_intenso",
	"aire", "mar", "victoria", "derrota", "creditos", "generador", "sigilo",
)

TECHO_PICO_DB = -1.5	# techo del limitador; tras codificar en Vorbis debe seguir por debajo de -1 dBFS
CALIDAD_OGG = 0.55	# compression_level de libsndfile (0 = máxima calidad, 1 = máxima compresión)

# ---------------------------------------------------------------------------------------------------------------
# Teoría musical
# ---------------------------------------------------------------------------------------------------------------

EOLIO = (0, 2, 3, 5, 7, 8, 10)
DORICO = (0, 2, 3, 5, 7, 9, 10)
FRIGIO = (0, 1, 3, 5, 7, 8, 10)
JONICO = (0, 2, 4, 5, 7, 9, 11)
LIDIO = (0, 2, 4, 6, 7, 9, 11)
MIXOLIDIO = (0, 2, 4, 5, 7, 9, 10)

CALIDADES = {
	"M": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6), "sus4": (0, 5, 7), "sus2": (0, 2, 7),
	"7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "M7": (0, 4, 7, 11), "5": (0, 7),
}

# Tema principal (leitmotiv) en grados de la escala (0 = tónica) y duraciones en negras; 8 compases de 4/4.
# En re menor: re-la-sol-fa | sol-fa-re | sib-la-sol-fa | la || re-fa-la-re' | do'-sib-la | sol-fa-mi | re
TEMA = (
	(0, 2), (4, 1), (3, .5), (2, .5),
	(3, 1.5), (2, .5), (0, 2),
	(5, 1), (4, 1), (3, 1), (2, 1),
	(4, 4),
	(0, 1), (2, 1), (4, 1), (7, 1),
	(6, 1.5), (5, .5), (4, 2),
	(3, 1), (2, 1), (1, 2),
	(0, 4),
)
# Armonía del tema: i | iv | VI | V | i | III | iv V | i  (en mayor: I | IV | vi | V | I | iii | IV V | I)
PROG_TEMA = ((0, "d"), (3, "d"), (5, "d"), (4, "M"), (0, "d"), (2, "d"), [(3, "d"), (4, "M")], (0, "d"))

RITMOS = {
	"lento": ([4], [2, 2], [3, 1], [2, 1, 1], [1, 1, 2], [3, 1]),
	"medio": ([2, 1, 1], [1, 1, 1, 1], [1.5, .5, 2], [1, .5, .5, 2], [2, 2], [1, 1, 2]),
	"heroico": ([1.5, .5, 1, 1], [3, 1], [.75, .25, 1, 2], [1, 1, 2], [2, 1, 1], [1.5, .5, 2]),
	"vivo": ([.5, .5, 1, 1, 1], [1, .5, .5, 2], [.75, .25, .5, .5, 2], [1, 1, .5, .5, 1], [2, 1, 1]),
	"lento3": ([3], [2, 1], [1.5, .5, 1], [1, 1, 1]),
	"medio3": ([2, 1], [1, 1, 1], [1.5, .5, 1], [1, .5, .5, 1]),
}


def mtof(m: float) -> float:
	return 440.0 * 2.0 ** ((m - 69.0) / 12.0)


# ---------------------------------------------------------------------------------------------------------------
# Utilidades de señal
# ---------------------------------------------------------------------------------------------------------------

def envolvente(dur: float, a: float, d: float, s: float, r: float) -> np.ndarray:
	"""ADSR lineal por tramos. dur es lo que dura la nota antes de soltar; r, la cola de liberación."""
	a = max(a, 0.002)
	fin = max(dur, a)
	n = int((fin + r) * SR) + 1
	t = np.arange(n) / SR
	if a + d <= fin:
		xs = [0.0, a, a + d, fin, fin + r]
		ys = [0.0, 1.0, s, s, 0.0]
	else:
		nivel = 1.0 - (1.0 - s) * (fin - a) / max(d, 1e-6)
		xs = [0.0, a, fin, fin + r]
		ys = [0.0, 1.0, nivel, 0.0]
	env = np.interp(t, xs, ys)
	return env * env * (3.0 - 2.0 * env) * 0.5 + env * 0.5	# curva algo más suave que la lineal


def sierra_blep(frec: np.ndarray, fase0: float) -> np.ndarray:
	"""Diente de sierra con PolyBLEP (sin aliasing audible) a partir de la frecuencia instantánea."""
	dt = frec / SR
	fase = (np.cumsum(dt) + fase0) % 1.0
	y = 2.0 * fase - 1.0
	m = fase < dt
	x = fase[m] / dt[m]
	y[m] -= x + x - x * x - 1.0
	m = fase > 1.0 - dt
	x = (fase[m] - 1.0) / dt[m]
	y[m] -= x * x + x + x + 1.0
	return y


def respuesta_filtro(n: int, lp: float | None = None, hp: float | None = None, orden: int = 2,
		bandas: tuple = ()) -> np.ndarray:
	f = np.fft.rfftfreq(n, 1.0 / SR)
	h = np.ones_like(f)
	if lp:
		h /= np.sqrt(1.0 + (f / lp) ** (2 * orden))
	if hp:
		with np.errstate(divide="ignore"):
			h /= np.sqrt(1.0 + (hp / np.maximum(f, 1e-3)) ** (2 * orden))
	for fc, ganancia_db, ancho in bandas:
		with np.errstate(divide="ignore"):
			octavas = np.log2(np.maximum(f, 1.0) / fc)
		h *= 10.0 ** (ganancia_db / 20.0 * np.exp(-0.5 * (octavas / ancho) ** 2))
	return h


def longitud_rapida(n: int) -> int:
	"""Menor longitud >= n cuyos únicos factores primos son 2, 3 y 5 (la FFT va mucho más rápida)."""
	mejor = 1 << (n - 1).bit_length()
	p5 = 1
	while p5 < mejor:
		p35 = p5
		while p35 < mejor:
			m = p35
			while m < n:
				m *= 2
			mejor = min(mejor, m)
			p35 *= 3
		p5 *= 5
	return mejor


def _extender(x: np.ndarray, borde: int) -> np.ndarray:
	"""Prolonga la señal por los dos lados con su propio final y principio (como si fuera un bucle)."""
	return np.concatenate([x[..., -borde:], x, x[..., :borde]], axis=-1)


def filtrar(x: np.ndarray, **kw) -> np.ndarray:
	"""Filtro de fase cero por FFT, circular: la señal se trata como un bucle, así que no rompe los bucles."""
	n = x.shape[-1]
	borde = min(n, SR)
	ext = _extender(x, borde)
	nfft = longitud_rapida(ext.shape[-1])
	h = respuesta_filtro(nfft, **kw)
	y = np.fft.irfft(np.fft.rfft(ext, n=nfft, axis=-1) * h, n=nfft, axis=-1)
	return y[..., borde:borde + n]


def suavizar(x: np.ndarray, ancho: int) -> np.ndarray:
	return np.convolve(x, np.ones(ancho) / ancho, mode="same")


# ---------------------------------------------------------------------------------------------------------------
# Instrumentos (devuelven una señal mono que empieza en el ataque)
# ---------------------------------------------------------------------------------------------------------------

def inst_cuerdas(m, dur, vel, rng, ataque=0.35, rel=0.8, voces=3, vib=0.0025, decaimiento=0.3, sostenido=0.85):
	f0 = mtof(m)
	env = envolvente(dur, ataque, decaimiento, sostenido, rel)
	n = env.size
	t = np.arange(n) / SR
	y = np.zeros(n)
	rampa_vib = np.clip((t - 0.25) / 0.7, 0.0, 1.0)
	for v in range(voces):
		desafinado = 1.0 + (v - (voces - 1) / 2.0) * 0.0035 + rng.normal(0.0, 0.0006)
		velocidad = 4.8 + rng.uniform(0.0, 1.2)
		frec = f0 * desafinado * (1.0 + vib * rampa_vib * np.sin(2 * np.pi * velocidad * t + rng.uniform(0, 6.28)))
		y += sierra_blep(frec, rng.uniform())
	return y / voces * env * vel


def inst_violines(m, dur, vel, rng, **kw):
	kw.setdefault("vib", 0.0042)
	kw.setdefault("ataque", 0.12)
	kw.setdefault("rel", 0.5)
	return inst_cuerdas(m, dur, vel, rng, **kw)


def inst_cortas(m, dur, vel, rng, **kw):
	"""Cuerdas cortas (spiccato): ataque rápido y caída."""
	kw.setdefault("ataque", 0.01)
	kw.setdefault("rel", 0.12)
	kw.setdefault("voces", 2)
	kw.setdefault("vib", 0.0)
	kw.setdefault("decaimiento", 0.12)
	kw.setdefault("sostenido", 0.45)
	return inst_cuerdas(m, dur, vel, rng, **kw)


def inst_metales(m, dur, vel, rng, oscuro=0.0, ataque=None, rel=0.3, voces=2, armonicos=16):
	"""Metal aditivo: el brillo crece con el ataque y con la dinámica (trompeta / trombón)."""
	f0 = mtof(m)
	if ataque is None:
		ataque = 0.035 + 0.05 * (1.0 - vel)
	env = envolvente(dur, ataque, 0.18, 0.78, rel)
	n = env.size
	t = np.arange(n) / SR
	k_max = int(max(1, min(armonicos, 8500.0 / f0)))
	brillo = env ** 0.7 * (0.45 + 0.55 * vel)
	c = (1.75 - 1.25 * brillo) * (1.0 + oscuro)
	y = np.zeros(n)
	for v in range(voces):
		desafinado = 1.0 + (v - (voces - 1) / 2.0) * 0.0022
		vibrato = 1.0 + 0.0035 * np.clip((t - 0.35) / 0.5, 0, 1) * np.sin(2 * np.pi * (5.1 + 0.4 * v) * t + v)
		subida = 1.0 - 0.018 * np.exp(-t / 0.035)
		fase = 2 * np.pi * np.cumsum(f0 * desafinado * vibrato * subida) / SR + rng.uniform(0, 6.28)
		# sin(k·fase) por la recurrencia de Chebyshev y amplitud exp(-(k-1)·c) por productos sucesivos
		s_ant, s_k = np.zeros(n), np.sin(fase)
		dos_cos = 2.0 * np.cos(fase)
		amp, paso = np.ones(n), np.exp(-c)
		for k in range(1, k_max + 1):
			y += amp * s_k
			s_ant, s_k = s_k, dos_cos * s_k - s_ant
			amp *= paso
	return y / voces * env * vel * 0.55


def inst_trompa(m, dur, vel, rng, **kw):
	kw.setdefault("oscuro", 0.65)
	kw.setdefault("armonicos", 10)
	kw.setdefault("ataque", 0.07 + 0.06 * (1.0 - vel))
	kw.setdefault("rel", 0.45)
	return inst_metales(m, dur, vel, rng, **kw)


def inst_metales_graves(m, dur, vel, rng, **kw):
	kw.setdefault("oscuro", 0.3)
	kw.setdefault("armonicos", 12)
	kw.setdefault("rel", 0.35)
	return inst_metales(m, dur, vel, rng, **kw)


def inst_maderas(m, dur, vel, rng, ataque=0.06, rel=0.25):
	"""Clarinete: armónicos impares, vibrato leve y algo de soplo."""
	f0 = mtof(m)
	env = envolvente(dur, ataque, 0.2, 0.85, rel)
	n = env.size
	t = np.arange(n) / SR
	frec = f0 * (1.0 + 0.0018 * np.clip((t - 0.3) / 0.6, 0, 1) * np.sin(2 * np.pi * 4.8 * t))
	fase = 2 * np.pi * np.cumsum(frec) / SR
	y = np.zeros(n)
	for k, a in ((1, 1.0), (2, .05), (3, .42), (4, .04), (5, .22), (6, .03), (7, .11), (9, .05), (11, .025)):
		if k * f0 < 6000:
			y += a * np.sin(k * fase)
	soplo = suavizar(rng.standard_normal(n), 6) * 0.05
	return (y * 0.6 + soplo) * env * vel


def inst_arpa(m, dur, vel, rng):
	f0 = mtof(m)
	largo = min(4.0, 3.2 * (220.0 / f0) ** 0.3)
	n = int(largo * SR)
	t = np.arange(n) / SR
	y = np.zeros(n)
	for k in range(1, 11):
		if k * f0 > 7000:
			break
		amp = abs(np.sin(np.pi * k * 0.18)) / k ** 1.2
		tau = largo / 3.0 / k ** 0.6
		y += amp * np.exp(-t / tau) * np.sin(2 * np.pi * k * f0 * t * (1 + 0.0004 * k))
	y *= np.minimum(1.0, t / 0.002)
	y[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
	return y * vel * 0.8


def inst_pizz(m, dur, vel, rng):
	f0 = mtof(m)
	n = int(1.1 * SR)
	t = np.arange(n) / SR
	y = np.zeros(n)
	base = 0.35 * (110.0 / f0) ** 0.3
	for k in range(1, 8):
		if k * f0 > 5000:
			break
		y += np.exp(-t / (base / k ** 0.7)) * np.sin(2 * np.pi * k * f0 * t * (1 - 0.003 * np.exp(-t / 0.05))) / k ** 1.5
	golpe = suavizar(rng.standard_normal(n), 4) * np.exp(-t / 0.004) * 0.15
	y = (y + golpe) * np.minimum(1.0, t / 0.0015)
	y[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
	return y * vel


_CACHE: dict = {}


def _timbal_base(m: int, variante: int) -> np.ndarray:
	clave = ("timbal", m, variante)
	if clave not in _CACHE:
		rng = np.random.default_rng(1000 + m * 7 + variante)
		f0 = mtof(m)
		n = int(3.2 * SR)
		t = np.arange(n) / SR
		y = np.zeros(n)
		for razon, tau, amp in ((0.63, 0.12, 0.5), (1.0, 1.9, 1.0), (1.505, 1.2, 0.55), (1.99, 0.9, 0.35),
				(2.44, 0.6, 0.22), (2.9, 0.45, 0.14), (3.36, 0.3, 0.08)):
			fr = f0 * razon * (1 + rng.normal(0, 0.002))
			caida = 1.0 + 0.012 * np.exp(-t / 0.08)
			y += amp * np.exp(-t / tau) * np.sin(2 * np.pi * fr * caida * t + rng.uniform(0, 6.28))
		maza = suavizar(rng.standard_normal(n), 14) * np.exp(-t / 0.008) * 1.2
		y = (y + maza) * np.minimum(1.0, t / 0.001)
		y[-int(0.1 * SR):] *= np.linspace(1, 0, int(0.1 * SR))
		_CACHE[clave] = y / np.max(np.abs(y))
	return _CACHE[clave]


def inst_timbal(m, dur, vel, rng):
	return _timbal_base(int(m), int(rng.integers(0, 4))) * vel


def _caja_base(variante: int, lejana: bool) -> np.ndarray:
	clave = ("caja", variante, lejana)
	if clave not in _CACHE:
		rng = np.random.default_rng(2000 + variante + (100 if lejana else 0))
		n = int(0.6 * SR)
		t = np.arange(n) / SR
		tono = (np.sin(2 * np.pi * 182 * t) * np.exp(-t / 0.05) + 0.5 * np.sin(2 * np.pi * 331 * t) * np.exp(-t / 0.03))
		ruido = filtrar(rng.standard_normal(n), lp=6500 if not lejana else 2500, hp=900, orden=1)
		ruido = ruido / np.max(np.abs(ruido)) * np.exp(-t / (0.13 if not lejana else 0.18))
		y = 0.45 * tono + 0.9 * ruido
		y *= np.minimum(1.0, t / 0.0008)
		y[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
		_CACHE[clave] = y / np.max(np.abs(y))
	return _CACHE[clave]


def inst_caja(m, dur, vel, rng):
	return _caja_base(int(rng.integers(0, 6)), False) * vel


def inst_caja_lejana(m, dur, vel, rng):
	return _caja_base(int(rng.integers(0, 6)), True) * vel


def inst_bombo(m, dur, vel, rng):
	clave = ("bombo", 0)
	if clave not in _CACHE:
		r = np.random.default_rng(3000)
		n = int(2.0 * SR)
		t = np.arange(n) / SR
		frec = 46 + 18 * np.exp(-t / 0.06)
		y = np.sin(2 * np.pi * np.cumsum(frec) / SR) * np.exp(-t / 0.55)
		y += filtrar(r.standard_normal(n), lp=300, orden=2) * np.exp(-t / 0.04) * 0.25
		y *= np.minimum(1.0, t / 0.002)
		y[-int(0.1 * SR):] *= np.linspace(1, 0, int(0.1 * SR))
		_CACHE[clave] = y / np.max(np.abs(y))
	return _CACHE[clave] * vel


def inst_platillo(m, dur, vel, rng, crecida=0.0):
	"""Platillo suspendido. Con crecida > 0 es un crescendo de esa duración que termina en el golpe."""
	clave = ("platillo",)
	if clave not in _CACHE:
		r = np.random.default_rng(4000)
		n = int(4.0 * SR)
		t = np.arange(n) / SR
		ruido = filtrar(r.standard_normal(n), hp=3000, lp=11000, orden=1, bandas=((5200, 4, 0.4),))
		_CACHE[clave] = ruido / np.max(np.abs(ruido)), t
	ruido, t = _CACHE[clave]
	if crecida <= 0:
		y = ruido * np.exp(-t / 1.1) * np.minimum(1.0, t / 0.002)
	else:
		nc = int(crecida * SR)
		total = nc + int(1.2 * SR)
		fuente = np.resize(ruido, total)	# repite el ruido si la crecida es más larga que la muestra
		y = np.empty(total)
		y[:nc] = fuente[:nc] * np.linspace(0, 1, nc) ** 2.5
		y[nc:] = fuente[nc:] * np.exp(-np.arange(total - nc) / SR / 0.5)
	y[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
	return y * vel


# nombre: (función, bus, ganancia, panorama por defecto)
INSTRUMENTOS = {
	"cuerdas": (inst_cuerdas, "cuerdas", 0.15, -0.15),
	"violines": (inst_violines, "cuerdas", 0.24, -0.35),
	"chelos": (inst_cuerdas, "cuerdas", 0.22, 0.3),
	"cortas": (inst_cortas, "cuerdas", 0.22, 0.2),
	"contrabajo": (inst_cuerdas, "graves", 0.28, 0.25),
	"pizz": (inst_pizz, "cuerdas", 0.32, 0.25),
	"metales": (inst_metales, "metales", 0.2, 0.25),
	"trompa": (inst_trompa, "metales", 0.26, -0.3),
	"metales_graves": (inst_metales_graves, "metales", 0.24, 0.35),
	"maderas": (inst_maderas, "maderas", 0.22, 0.05),
	"arpa": (inst_arpa, "maderas", 0.24, -0.45),
	"timbal": (inst_timbal, "graves", 0.42, -0.1),
	"caja": (inst_caja, "percusion", 0.2, 0.12),
	"caja_lejana": (inst_caja_lejana, "lejana", 0.2, 0.15),
	"bombo": (inst_bombo, "graves", 0.4, 0.0),
	"platillo": (inst_platillo, "percusion", 0.06, 0.3),
}

# bus: (paso bajo Hz, paso alto Hz, nivel directo, envío a reverberación)
BUSES = {
	"cuerdas": (3800, 35, 1.0, 0.35),
	"metales": (5000, 45, 1.0, 0.4),
	"maderas": (5500, 60, 1.0, 0.35),
	"graves": (3000, 28, 1.0, 0.22),
	"percusion": (9000, 120, 1.0, 0.25),
	"lejana": (2200, 200, 0.35, 0.9),
}


# ---------------------------------------------------------------------------------------------------------------
# Composición
# ---------------------------------------------------------------------------------------------------------------

def _dinamica(vel, frac: float) -> float:
	if isinstance(vel, tuple):
		return vel[0] + (vel[1] - vel[0]) * frac
	return float(vel)


class Pieza:
	def __init__(self, bpm: float, tonica: int, modo: tuple, compas: int = 4, semilla: int = 0):
		self.bpm = bpm
		self.tonica = tonica	# MIDI de la tónica en la octava grave (p. ej. 38 = re2)
		self.modo = modo
		self.compas = compas
		self.rng = np.random.default_rng(semilla)
		self.eventos: list = []
		self.acordes: list = []	# (inicio en negras, duración, especificación)
		self._inicios: list = []

	# --- tiempo y armonía ---
	def seg(self, negras: float) -> float:
		return negras * 60.0 / self.bpm

	@property
	def total(self) -> float:
		return self.acordes[-1][0] + self.acordes[-1][1] if self.acordes else 0.0

	def _poner(self, spec, dur):
		self.acordes.append((self.total, dur, spec))
		self._inicios.append(self.acordes[-1][0])

	def prog(self, lista, compases_por: float = 1):
		for el in lista:
			if isinstance(el, list):
				for sub in el:
					self._poner(sub, self.compas * compases_por / len(el))
			else:
				self._poner(el, self.compas * compases_por)

	def prog_tema(self, escala: float = 1.0, desplazamiento: int = 0):
		for el in PROG_TEMA:
			subs = el if isinstance(el, list) else [el]
			for sub in subs:
				g, cal = sub[0], sub[1]
				if desplazamiento and cal == "M":
					cal = "d"
				self._poner((g + desplazamiento, cal), 4 * escala / len(subs))

	def acorde_en(self, t: float):
		i = max(0, bisect_right(self._inicios, t + 1e-6) - 1)
		return self.acordes[i][2]

	def grado(self, g: int) -> int:
		return self.tonica + 12 * (g // 7) + self.modo[g % 7]

	def notas_acorde(self, spec):
		g, cal = spec[0], spec[1]
		alt = spec[2] if len(spec) > 2 else 0
		raiz = self.grado(g) + alt
		if cal == "d":
			ints = (0, self.grado(g + 2) - self.grado(g), self.grado(g + 4) - self.grado(g))
		elif cal == "d7":
			ints = (0, self.grado(g + 2) - self.grado(g), self.grado(g + 4) - self.grado(g), self.grado(g + 6) - self.grado(g))
		else:
			ints = CALIDADES[cal]
		return raiz, ints

	def clases(self, spec) -> list:
		raiz, ints = self.notas_acorde(spec)
		return [(raiz + i) % 12 for i in ints]

	def voz(self, spec, lo: int, hi: int, n: int) -> list:
		clases = self.clases(spec)
		centro = (lo + hi) / 2.0
		notas = []
		for pc in clases:
			cands = [m for m in range(lo, hi + 1) if m % 12 == pc]
			if cands:
				notas.append(min(cands, key=lambda m: abs(m - centro)))
		notas = sorted(set(notas))
		raiz = clases[0]
		while len(notas) < n:
			extra = [m for m in range(lo, hi + 1) if m % 12 in (raiz, clases[min(2, len(clases) - 1)]) and m not in notas]
			if not extra:
				break
			notas.append(min(extra, key=lambda m: abs(m - centro)))
			notas.sort()
		while len(notas) > n:
			# se quita la nota que no es fundamental ni tercera más alejada del centro
			quitables = [m for m in notas if m % 12 not in clases[:2]] or notas
			notas.remove(max(quitables, key=lambda m: abs(m - centro)))
		return notas

	def raiz_en(self, spec, lo: int) -> int:
		pc = self.clases(spec)[0]
		return lo + (pc - lo) % 12

	def escala_local(self, spec, lo: int, hi: int) -> list:
		clases_acorde = set(self.clases(spec))
		escala = {(self.tonica + i) % 12 for i in self.modo}
		ajenas = clases_acorde - escala
		for pc in ajenas:
			for vecina in ((pc - 1) % 12, (pc + 1) % 12):
				if vecina in escala and vecina not in clases_acorde and vecina != self.tonica % 12:
					escala.discard(vecina)
		escala |= clases_acorde
		return [m for m in range(lo, hi + 1) if m % 12 in escala]

	# --- eventos ---
	def nota(self, inst: str, t: float, d: float, m: float | None, v: float, pan: float | None = None, **kw):
		self.eventos.append((inst, t, d, m, v, pan, kw))

	def _segmentos(self, c0: float, c1: float):
		"""Acordes (fusionando los iguales seguidos) recortados a los compases [c0, c1)."""
		b0, b1 = c0 * self.compas, c1 * self.compas
		res = []
		for t0, d, spec in self.acordes:
			a, b = max(t0, b0), min(t0 + d, b1)
			if b <= a:
				continue
			if res and res[-1][2] == spec and abs(res[-1][0] + res[-1][1] - a) < 1e-6:
				res[-1] = (res[-1][0], b - res[-1][0], spec)
			else:
				res.append((a, b - a, spec))
		return res

	# --- capas ---
	def capa_pad(self, c0, c1, inst="cuerdas", lo=55, hi=70, n=4, vel=0.5, solape=0.2, **kw):
		b0, b1 = c0 * self.compas, c1 * self.compas
		for t, d, spec in self._segmentos(c0, c1):
			v = _dinamica(vel, (t - b0) / max(b1 - b0, 1e-6))
			for m in self.voz(spec, lo, hi, n):
				self.nota(inst, t, d + solape, m, v, **kw)

	def capa_golpes(self, c0, c1, inst="metales", lo=55, hi=70, n=3, vel=0.5, patron=((0, 1, 1.0),), **kw):
		"""Acordes rítmicos: patron = (desfase en negras dentro del compás, duración, acento)."""
		for c in range(c0, c1):
			for off, d, acc in patron:
				t = c * self.compas + off
				v = _dinamica(vel, (c - c0) / max(c1 - c0, 1)) * acc
				for m in self.voz(self.acorde_en(t), lo, hi, n):
					self.nota(inst, t, d, m, v, **kw)

	PATRONES_BAJO = {
		"marcha": ((0, 1, "r", 1.0), (2, 1, "q", 0.85)),
		"negras": ((0, 1, "r", 1.0), (1, 1, "r", 0.7), (2, 1, "r", 0.85), (3, 1, "r", 0.7)),
		"ostinato8": tuple((i * .5, .45, n, 1.0 if i in (0, 4) else 0.7) for i, n in enumerate("rrorqror")),
		"pulso8": tuple((i * .5, .42, "r", 1.0 if i in (0, 3, 6) else 0.6) for i in range(8)),
		"galope": tuple(x for b in range(4) for x in ((b, .5, "r", 1.0), (b + .5, .25, "r", .6), (b + .75, .25, "r", .7))),
		"ondas3": ((0, 2.5, "r", 1.0), (2.5, .5, "q", 0.6)),
		"vals3": ((0, 1, "r", 1.0), (2, 1, "q", 0.6)),
	}

	def capa_bajo(self, c0, c1, inst="contrabajo", lo=36, patron="largo", vel=0.6, **kw):
		if patron == "largo":
			b0, b1 = c0 * self.compas, c1 * self.compas
			for t, d, spec in self._segmentos(c0, c1):
				self.nota(inst, t, d + 0.1, self.raiz_en(spec, lo), _dinamica(vel, (t - b0) / max(b1 - b0, 1e-6)), **kw)
			return
		for c in range(c0, c1):
			for off, d, cual, acc in self.PATRONES_BAJO[patron]:
				if off >= self.compas:
					continue
				t = c * self.compas + off
				spec = self.acorde_en(t)
				r = self.raiz_en(spec, lo)
				m = {"r": r, "o": r + 12, "q": r + 7 if r + 7 <= lo + 14 else r - 5}[cual]
				self.nota(inst, t, d, m, _dinamica(vel, (c - c0) / max(c1 - c0, 1)) * acc, **kw)

	def capa_ostinato(self, c0, c1, inst="cortas", lo=48, figura=(0, 1, 2, 1), paso=0.5, vel=0.5, acentos=None,
			legato=0.9, **kw):
		t = c0 * self.compas
		fin = c1 * self.compas
		i = 0
		while t < fin - 1e-6:
			spec = self.acorde_en(t)
			raiz, ints = self.notas_acorde(spec)
			base = lo + (raiz - lo) % 12
			tonos = [base + 12 * o + iv for o in range(3) for iv in ints]
			idx = figura[i % len(figura)]
			acc = acentos[i % len(acentos)] if acentos else 1.0
			v = _dinamica(vel, (t - c0 * self.compas) / max(fin - c0 * self.compas, 1e-6)) * acc
			self.nota(inst, t, paso * legato, tonos[min(idx, len(tonos) - 1)], v, **kw)
			t += paso
			i += 1

	def capa_melodia(self, c0, c1, inst="violines", lo=62, hi=79, vel=0.5, estilo="medio", silencio=0.0,
			frase=4, legato=1.0, **kw):
		rng = self.rng
		previa = None
		for c in range(c0, c1):
			fin_frase = (c - c0) % frase == frase - 1
			if not fin_frase and rng.random() < silencio:
				continue
			ritmo = [self.compas] if fin_frase and self.compas == 3 else (
				[2, 2] if fin_frase and rng.random() < 0.5 else ([self.compas] if fin_frase else
				list(RITMOS[estilo][int(rng.integers(0, len(RITMOS[estilo])))])))
			t = c * self.compas
			for j, d in enumerate(ritmo):
				spec = self.acorde_en(t)
				clases = self.clases(spec)
				tonos = [m for m in range(lo, hi + 1) if m % 12 in clases]
				fuerte = (t % 2 == 0) or d >= 1.5 or j == len(ritmo) - 1
				if previa is None:
					m = min(tonos, key=lambda x: abs(x - (lo + hi) / 2))
				elif fuerte:
					pesos = [abs(x - previa) + (2.0 if x == previa else 0.0) + rng.uniform(0, 2.5) for x in tonos]
					if fin_frase and j == len(ritmo) - 1:
						pesos = [p - (3.0 if x % 12 in clases[:2] else 0) for p, x in zip(pesos, tonos)]
					m = tonos[int(np.argmin(pesos))]
				else:
					escala = self.escala_local(spec, lo, hi)
					direccion = 1 if rng.random() < 0.5 else -1
					if previa >= hi - 3:
						direccion = -1
					elif previa <= lo + 3:
						direccion = 1
					sig = [x for x in escala if (x - previa) * direccion > 0]
					m = (min(sig, key=lambda x: abs(x - previa)) if sig else previa)
				self.nota(inst, t, d * legato, m, _dinamica(vel, (c - c0) / max(c1 - c0, 1)) * (1.0 if fuerte else 0.85), **kw)
				previa = m
				t += d

	def capa_tema(self, c0, inst="trompa", tonica_midi=62, vel=0.6, escala=1.0, desplazamiento=0, compases=8,
			octavas=(0,), legato=1.0, **kw):
		t = c0 * self.compas
		limite = t + compases * 4 * escala
		for g, d in TEMA:
			if t >= limite - 1e-6:
				break
			g += desplazamiento
			m = tonica_midi + self.grado(g) - self.tonica
			frac = (t - c0 * self.compas) / (32 * escala)
			for o in octavas:
				self.nota(inst, t, d * escala * legato, m + 12 * o, _dinamica(vel, frac), **kw)
			t += d * escala

	PATRONES_CAJA = {
		"marcha": ((0, 1.0), (1, .55), (1.5, .45), (2, .85), (2.75, .45), (3, .6), (3.5, .45)),
		"suave": ((0, .8), (2, .6), (3.5, .4)),
		"tension": ((1.5, .5), (3, .7), (3.75, .4)),
		"motor": tuple((i * .25, (1.0 if i in (0, 6, 12) else .7 if i in (4, 10, 14) else .3)) for i in range(16)),
		"marcha3": ((0, 1.0), (1, .5), (1.5, .4), (2, .6)),
		"vivo": ((0, 1.0), (.5, .4), (1, .7), (1.5, .4), (1.75, .35), (2, .9), (2.5, .4), (3, .7), (3.5, .5)),
	}

	def capa_caja(self, c0, c1, patron="marcha", vel=0.5, redoble_cada=4, inst="caja"):
		for c in range(c0, c1):
			v = _dinamica(vel, (c - c0) / max(c1 - c0, 1))
			ultimo = redoble_cada and (c - c0) % redoble_cada == redoble_cada - 1
			for off, acc in self.PATRONES_CAJA[patron]:
				if ultimo and off >= self.compas - 2:
					continue
				self.nota(inst, c * self.compas + off, .2, None, v * acc)
			if ultimo:
				self.redoble(c * self.compas + self.compas - 2, 2, v * 0.3, v * 0.9, inst=inst)

	def redoble(self, t, d, v0, v1, inst="caja", paso_s=0.056):
		n = max(2, int(self.seg(d) / paso_s))
		for i in range(n):
			v = (v0 + (v1 - v0) * i / (n - 1)) * (1.0 if i % 2 == 0 else 0.86)
			self.nota(inst, t + d * i / n, .1, None, v)

	PATRONES_TIMBAL = {
		"uno": ((0, "r", 1.0),),
		"marcha": ((0, "r", 1.0), (2, "q", .7)),
		"pulso": ((0, "r", 1.0), (1.5, "r", .6), (2, "q", .8), (3, "r", .6), (3.5, "r", .5)),
		"latido": ((0, "r", 1.0), (.5, "r", .55)),
		"motor": ((0, "r", 1.0), (.75, "r", .5), (1.5, "r", .7), (2, "q", .9), (2.75, "r", .5), (3.5, "r", .7)),
	}

	def _nota_timbal(self, spec, cual="r"):
		r = self.raiz_en(spec, 40)	# timbales entre mi2 y re#3, quinta por debajo si se sale
		if cual == "q":
			r = r + 7 if r + 7 <= 55 else r - 5
		return r

	def capa_timbal(self, c0, c1, patron="uno", vel=0.6, redoble_final=0):
		"""redoble_final: cada cuántos compases se cierra con un redoble de timbal (0 = nunca)."""
		for c in range(c0, c1):
			v = _dinamica(vel, (c - c0) / max(c1 - c0, 1))
			ultimo = redoble_final and (c - c0) % redoble_final == redoble_final - 1
			for off, cual, acc in self.PATRONES_TIMBAL[patron]:
				if off >= self.compas or (ultimo and off >= self.compas / 2):
					continue
				t = c * self.compas + off
				self.nota("timbal", t, .5, self._nota_timbal(self.acorde_en(t), cual), v * acc)
			if ultimo:
				t = c * self.compas + self.compas / 2
				self.redoble_timbal(t, self.compas / 2, v * .3, v * .9)

	def redoble_timbal(self, t, d, v0, v1, m=None, paso_s=0.075):
		n = max(2, int(self.seg(d) / paso_s))
		for i in range(n):
			ti = t + d * i / n
			nota = m if m is not None else self._nota_timbal(self.acorde_en(ti))
			self.nota("timbal", ti, .3, nota, (v0 + (v1 - v0) * i / (n - 1)) * (1.0 if i % 2 == 0 else 0.85))

	def capa_bombo(self, c0, c1, golpes=((0, 1.0),), vel=0.5):
		for c in range(c0, c1):
			for off, acc in golpes:
				if off < self.compas:
					self.nota("bombo", c * self.compas + off, .5, None, _dinamica(vel, (c - c0) / max(c1 - c0, 1)) * acc)

	def platillo(self, t, vel=0.5, crecida_negras=0.0):
		if crecida_negras > 0:
			s = self.seg(crecida_negras)
			self.nota("platillo", t - crecida_negras, s, None, vel, crecida=s)
		else:
			self.nota("platillo", t, 1, None, vel)


# ---------------------------------------------------------------------------------------------------------------
# Las piezas (una función por pista). Cada una devuelve (pieza, ajustes de mezcla)
# ---------------------------------------------------------------------------------------------------------------

def menu_01(s):
	"""Marcha solemne y heroica en re menor, 72 negras por minuto."""
	p = Pieza(72, 38, EOLIO, 4, s)
	p.prog([(0, "d"), (5, "d"), (3, "d"), (4, "M")])	# 0-3 introducción
	p.prog_tema()	# 4-11 tema en trompas
	p.prog_tema()	# 12-19 tema en metales
	p.prog([(5, "d"), (2, "d"), (6, "d"), (0, "d"), (3, "d"), (0, "d"), [(3, "d"), (4, "M")], (4, "M")])	# 20-27
	p.prog([(0, "d"), (5, "d"), (3, "m7"), (4, "sus4")])	# 28-31 cierre que vuelve al principio
	p.capa_pad(0, 4, lo=50, hi=67, vel=(0.35, 0.5), ataque=0.8)
	p.capa_pad(4, 28, lo=53, hi=70, vel=(0.5, 0.65))
	p.capa_pad(28, 32, lo=50, hi=67, vel=(0.55, 0.38), ataque=0.6)
	p.capa_bajo(0, 4, vel=0.45)
	p.capa_bajo(4, 28, patron="marcha", vel=0.6, ataque=0.05, rel=0.3)
	p.capa_bajo(28, 32, vel=0.45)
	p.redoble(12, 4, 0.08, 0.35)
	p.capa_caja(4, 28, "suave", vel=(0.35, 0.5), redoble_cada=8)
	p.capa_caja(12, 20, "marcha", vel=0.45, redoble_cada=8)
	p.capa_timbal(4, 28, "marcha", vel=(0.5, 0.65), redoble_final=8)
	p.redoble_timbal(30 * 4, 8, 0.1, 0.4)
	p.capa_bombo(4, 28, ((0, 1.0),), vel=0.35)
	p.capa_tema(4, "trompa", 62, vel=0.62)
	p.capa_tema(12, "metales", 62, vel=0.66)
	p.capa_tema(12, "trompa", 50, vel=0.5)
	p.capa_melodia(20, 28, "violines", 62, 79, vel=(0.45, 0.6), estilo="heroico")
	p.capa_pad(20, 28, inst="trompa", lo=50, hi=62, n=3, vel=0.35)
	p.capa_melodia(28, 32, "trompa", 55, 67, vel=0.4, estilo="lento")
	p.platillo(12 * 4, 0.35, crecida_negras=4)
	return p, {}


def menu_02(s):
	"""Variación lírica en sol menor: cuerdas y clarinete; tutti al final."""
	p = Pieza(66, 43, EOLIO, 4, s)
	p.prog([(0, "d"), (5, "d"), (0, "d"), (4, "sus4")])	# 0-3
	p.prog_tema()	# 4-11
	p.prog([(5, "d"), (2, "d"), (3, "d"), (0, "d"), (5, "d"), (6, "d"), (3, "m7"), (4, "M")])	# 12-19
	p.prog_tema()	# 20-27
	p.capa_ostinato(0, 28, "arpa", lo=55, figura=(0, 1, 2, 3, 4, 3, 2, 1), paso=0.5, vel=(0.4, 0.5))
	p.capa_pad(0, 20, lo=50, hi=67, vel=(0.35, 0.5), ataque=0.7)
	p.capa_pad(20, 28, lo=52, hi=72, n=5, vel=0.6)
	p.capa_bajo(0, 28, vel=0.45)
	p.capa_tema(4, "violines", 67, vel=0.5)
	p.capa_melodia(12, 20, "maderas", 60, 74, vel=0.5, estilo="medio")
	p.capa_tema(20, "trompa", 67, vel=0.62, octavas=(0, -1))
	p.capa_golpes(20, 28, "metales", lo=55, hi=67, n=3, vel=0.32, patron=((0, 1.5, 1.0), (2, 1.5, 0.8)))
	p.capa_timbal(20, 28, "marcha", vel=0.5, redoble_final=4)
	p.capa_timbal(12, 20, "uno", vel=0.35)
	p.platillo(20 * 4, 0.3, crecida_negras=4)
	return p, {}


def carga_01(s):
	"""Colchón de tensión en do menor con caja lejana."""
	p = Pieza(60, 36, EOLIO, 4, s)
	p.prog([(0, "d")] * 4 + [(5, "d")] * 2 + [(3, "m")] * 2 + [(0, "d")] * 4 + [(6, "d")] * 2 + [(4, "sus4")] * 2)
	p.capa_pad(0, 16, lo=43, hi=63, n=4, vel=0.45, ataque=2.0, rel=2.0)
	p.capa_bajo(0, 16, lo=31, vel=0.4, ataque=1.5, rel=2.0)
	for c in (2, 6, 10, 14):
		p.redoble(c * 4, 6, 0.05, 0.4, inst="caja_lejana")
	for c in (0, 4, 8, 12):
		p.nota("timbal", c * 4, .5, p._nota_timbal(p.acorde_en(c * 4)), 0.35)
	p.nota("trompa", 8 * 4, 14, 55, 0.3, ataque=2.0, rel=1.5)
	p.nota("trompa", 14 * 4, 7, 55, 0.25, ataque=1.5, rel=1.5)
	return p, {"lp_max": 2600, "sonoridad": -21}


def briefing_01(s):
	"""Caja militar y cuerdas graves en mi menor, concentrado."""
	p = Pieza(90, 40, EOLIO, 4, s)
	p.prog([(0, "d"), (0, "d"), (5, "d"), (5, "d"), (3, "d"), (3, "d"), (4, "M"), (4, "M")])	# 0-7
	p.prog_tema()	# 8-15
	p.prog([(5, "d"), (2, "d"), (6, "d"), (0, "d"), (3, "d"), (5, "d"), [(3, "d"), (4, "M")], (4, "M")])	# 16-23
	p.prog_tema()	# 24-31
	p.prog([(0, "d"), (5, "d"), (3, "d"), (4, "M"), (0, "d"), (5, "d"), (3, "d"), (4, "M")])	# 32-39
	p.capa_ostinato(0, 40, "cortas", lo=40, figura=(0, 0, 3, 0, 2, 0, 3, 1), paso=0.5,
		vel=0.45, acentos=(1, .6, .8, .6, 1, .6, .8, .6), pan=0.3)
	p.capa_pad(0, 8, lo=47, hi=62, n=3, vel=0.35)
	p.capa_pad(8, 32, lo=50, hi=65, n=4, vel=(0.4, 0.5))
	p.capa_pad(32, 40, lo=47, hi=62, n=3, vel=0.35)
	p.capa_bajo(0, 40, patron="marcha", lo=28, vel=0.5, ataque=0.05, rel=0.3)
	p.capa_caja(0, 40, "marcha", vel=(0.4, 0.45), redoble_cada=8)
	p.capa_tema(8, "trompa", 64, vel=0.55)
	p.capa_melodia(16, 24, "chelos", 52, 67, vel=0.5, estilo="medio")
	p.capa_golpes(16, 24, "trompa", lo=52, hi=64, n=3, vel=0.3, patron=((0, 2, 1.0), (2, 2, .8)))
	p.capa_tema(24, "metales", 64, vel=0.55)
	p.capa_timbal(24, 32, "marcha", vel=0.5, redoble_final=8)
	p.capa_timbal(0, 24, "uno", vel=0.35)
	return p, {"hueco": -2.5}


def entrenamiento_01(s):
	"""Marcha ligera en fa mayor: tuba, caja, trompeta y clarinete."""
	p = Pieza(112, 41, JONICO, 4, s)
	p.prog([(0, "d"), (3, "d"), (4, "d"), (4, "7")])	# 0-3
	p.prog_tema()	# 4-11
	p.prog([(3, "d"), (0, "d"), (4, "d"), (0, "d"), (3, "d"), (0, "d"), [(1, "m"), (4, "7")], (0, "d")])	# 12-19
	p.prog_tema()	# 20-27
	p.prog([(5, "d"), (3, "d"), (0, "d"), (4, "d"), (5, "d"), (3, "d"), [(1, "m"), (4, "d")], (4, "7")])	# 28-35
	p.prog_tema()	# 36-43
	p.prog([(0, "d"), (3, "d"), (1, "m"), (4, "7")])	# 44-47
	p.capa_bajo(0, 48, "metales_graves", lo=29, patron="marcha", vel=0.55, rel=0.15)
	p.capa_golpes(0, 48, "metales", lo=57, hi=69, n=3, vel=0.28,
		patron=((1, .4, 1.0), (3, .4, 1.0)), rel=0.12)
	p.capa_caja(0, 48, "vivo", vel=0.4, redoble_cada=8)
	p.capa_bombo(0, 48, ((0, 1.0), (2, 0.7)), vel=0.3)
	p.capa_tema(4, "metales", 65, vel=0.55, legato=0.85)
	p.capa_melodia(12, 20, "maderas", 65, 81, vel=0.45, estilo="vivo", legato=0.85)
	p.capa_tema(20, "maderas", 77, vel=0.45, legato=0.85)
	p.capa_tema(20, "trompa", 53, vel=0.45, legato=0.9)
	p.capa_melodia(28, 36, "metales", 65, 77, vel=0.5, estilo="vivo", legato=0.85)
	p.capa_tema(36, "metales", 65, vel=0.6, octavas=(0, -1), legato=0.85)
	p.capa_ostinato(36, 44, "pizz", lo=53, figura=(0, 2, 1, 2), paso=1, vel=0.4)
	p.capa_pad(28, 44, lo=53, hi=69, n=3, vel=0.3, ataque=0.2)
	p.platillo(36 * 4, 0.25)
	return p, {"hueco": -2.0, "sonoridad": -19}


def combate_calma_01(s):
	"""Exploración tranquila en la menor: graves, escaso y sin agudos."""
	p = Pieza(60, 33, EOLIO, 4, s)
	p.prog([(0, "d"), (5, "d"), (3, "d"), (0, "d"), (6, "d"), (5, "d"), (3, "d"), (4, "d"),
		(0, "d"), (2, "d"), (3, "m7"), (4, "sus4")], compases_por=2)
	p.capa_pad(0, 24, lo=45, hi=60, n=3, vel=0.32, ataque=2.2, rel=2.0)
	p.capa_bajo(0, 24, lo=33, vel=0.35, ataque=1.8, rel=2.0)
	p.capa_melodia(8, 12, "trompa", 50, 62, vel=0.28, estilo="lento", silencio=0.2, ataque=0.4, rel=1.0)
	p.capa_melodia(16, 20, "chelos", 48, 60, vel=0.3, estilo="lento", silencio=0.3, ataque=0.6, rel=1.0)
	for c in (0, 8, 16):
		p.nota("timbal", c * 4, .5, p._nota_timbal(p.acorde_en(c * 4)), 0.2)
	return p, {"lp_max": 1500, "sonoridad": -23, "reverb": 0.42}


def combate_calma_02(s):
	"""Exploración tranquila en mi dórico: pizzicato grave escaso y clarinete."""
	p = Pieza(56, 40, DORICO, 4, s)
	p.prog([(0, "d"), (3, "d"), (0, "d"), (6, "d"), (0, "d"), (3, "d"), (5, "d"), (4, "d"),
		(0, "d"), (3, "M"), (6, "d"), (4, "sus4")], compases_por=2)
	p.capa_pad(0, 24, lo=47, hi=62, n=3, vel=0.28, ataque=2.5, rel=2.0)
	p.capa_bajo(0, 24, lo=28, vel=0.3, ataque=2.0, rel=2.0)
	for c in range(24):
		t = c * 4
		r = p.raiz_en(p.acorde_en(t), 40)
		p.nota("pizz", t, .5, r, 0.35)
		if p.rng.random() < 0.5:
			p.nota("pizz", t + 2.5, .5, r + 7, 0.22)
	p.capa_melodia(4, 12, "maderas", 52, 64, vel=0.3, estilo="lento", silencio=0.35, ataque=0.15)
	p.capa_melodia(16, 22, "maderas", 52, 64, vel=0.28, estilo="lento", silencio=0.35, ataque=0.15)
	return p, {"lp_max": 1700, "sonoridad": -23, "reverb": 0.42}


def combate_tension_01(s):
	"""Ostinato pulsante en re menor con giro frigio (mi bemol)."""
	p = Pieza(100, 38, EOLIO, 4, s)
	bII = (1, "M", -1)
	p.prog([(0, "d"), (0, "d"), bII, (0, "d")] * 2)	# 0-7
	p.prog([(0, "d"), (5, "d"), bII, (4, "M")] * 2)	# 8-15
	p.prog([(0, "d"), bII, (5, "d"), (6, "d"), (0, "d"), bII, (3, "m"), (4, "M")])	# 16-23
	p.prog([(5, "d"), bII, (0, "d"), (4, "M")] * 2)	# 24-31
	p.prog([(0, "d"), bII, (0, "d"), (4, "sus4")] * 2)	# 32-39
	acentos = (1, .55, .55, 1, .55, .55, .9, .55)
	p.capa_ostinato(0, 40, "cortas", lo=38, figura=(0, 0, 0, 0, 0, 0, 3, 0), paso=0.5, vel=0.5, acentos=acentos, pan=0.3)
	p.capa_ostinato(8, 32, "cortas", lo=50, figura=(0, 1, 0, 2, 0, 1, 0, 2), paso=0.5, vel=0.32, acentos=acentos, pan=-0.3)
	p.capa_timbal(0, 40, "latido", vel=(0.4, 0.5), redoble_final=8)
	p.capa_pad(8, 40, "trompa", lo=50, hi=62, n=3, vel=0.32, ataque=1.2, rel=0.8)
	p.capa_pad(0, 40, lo=45, hi=57, n=2, vel=0.3, ataque=1.0)
	p.capa_caja(8, 32, "tension", vel=0.3, redoble_cada=8)
	p.capa_tema(16, "trompa", 50, vel=0.5, compases=4, legato=0.95)
	p.capa_tema(20, "chelos", 50, vel=0.45, compases=4)
	p.capa_golpes(24, 32, "metales_graves", lo=40, hi=52, n=2, vel=0.4, patron=((0, .5, 1.0), (1.5, .5, .8), (3, .5, .9)))
	p.capa_bombo(24, 32, ((0, 1.0), (2.5, .6)), vel=0.35)
	return p, {"hueco": -3.0, "sonoridad": -19, "lp_max": 4500}


def combate_tension_02(s):
	"""Ostinato en semicorcheas en si frigio, metales graves a contratiempo."""
	p = Pieza(96, 35, FRIGIO, 4, s)
	p.prog([(0, "m"), (0, "m"), (1, "M"), (0, "m")] * 2)	# 0-7
	p.prog([(0, "m"), (5, "M"), (1, "M"), (6, "m")] * 2)	# 8-15
	p.prog([(5, "M"), (1, "M"), (0, "m"), (0, "m"), (3, "m"), (1, "M"), (6, "m"), (0, "sus4")])	# 16-23
	p.prog([(0, "m"), (1, "M"), (5, "M"), (1, "M")] * 2)	# 24-31
	p.prog([(0, "m"), (0, "m"), (1, "M"), (0, "sus4")] * 2)	# 32-39
	p.capa_ostinato(0, 40, "cortas", lo=47, figura=(0, 0, 1, 0, 0, 2, 0, 1, 0, 0, 1, 0, 2, 0, 1, 0), paso=0.25,
		vel=0.4, acentos=(1, .5, .6, .5) * 4, legato=0.8, pan=0.25)
	p.capa_bajo(0, 40, lo=35, vel=0.4, ataque=0.6, rel=0.8)
	p.capa_golpes(8, 32, "metales_graves", lo=42, hi=54, n=2, vel=0.35, patron=((.5, .4, 1.0), (2.5, .4, .8)))
	p.capa_bombo(0, 40, ((0, 1.0), (.5, .5)), vel=0.3)
	for c in (6, 14, 22, 30, 38):
		p.redoble_timbal(c * 4, 8, 0.1, 0.55)
	p.capa_melodia(16, 24, "chelos", 50, 64, vel=0.42, estilo="lento", silencio=0.1)
	p.capa_tema(24, "trompa", 47, vel=0.48, compases=4)
	p.capa_pad(24, 32, lo=54, hi=66, n=3, vel=0.3, ataque=1.2)
	return p, {"hueco": -3.0, "sonoridad": -19, "lp_max": 4500}


def combate_intenso_01(s):
	"""Combate intenso en do menor, 132: percusión motriz, ostinato y tema en metales."""
	p = Pieza(132, 36, EOLIO, 4, s)
	A = [(0, "d"), (0, "d"), (5, "d"), (6, "d"), (0, "d"), (0, "d"), (3, "d"), (4, "M")]
	p.prog(A)	# 0-7
	p.prog_tema()	# 8-15
	p.prog([(5, "d"), (6, "d"), (0, "d"), (0, "d"), (5, "d"), (3, "d"), (4, "M"), (4, "M")])	# 16-23
	p.prog_tema()	# 24-31
	p.prog([(0, "d"), (5, "d"), (0, "d"), (6, "d")] * 2)	# 32-39
	p.prog_tema()	# 40-47
	p.prog([(5, "d"), (6, "d"), (0, "d"), (0, "d"), (3, "d"), (5, "d"), (4, "M"), (4, "M")])	# 48-55
	p.capa_ostinato(0, 56, "cortas", lo=48, figura=(0, 0, 2, 0, 1, 0, 2, 0, 0, 0, 2, 0, 3, 0, 2, 1), paso=0.25,
		vel=0.38, acentos=(1, .5, .7, .5), legato=0.8, pan=-0.25)
	p.capa_bajo(0, 56, lo=36, patron="ostinato8", vel=0.55, ataque=0.02, rel=0.15)
	p.capa_caja(0, 56, "motor", vel=0.38, redoble_cada=8)
	p.capa_timbal(0, 32, "motor", vel=0.55, redoble_final=8)
	p.capa_timbal(32, 40, "uno", vel=0.5, redoble_final=8)
	p.capa_timbal(40, 56, "motor", vel=0.55, redoble_final=8)
	p.capa_bombo(0, 32, ((0, 1.0), (2, .8)), vel=0.4)
	p.capa_bombo(40, 56, ((0, 1.0), (2, .8)), vel=0.4)
	p.capa_tema(8, "metales", 60, vel=0.6, octavas=(0, -1), legato=0.9)
	p.capa_golpes(8, 32, "trompa", lo=52, hi=64, n=3, vel=0.35, patron=((0, .75, 1.0), (1.5, .5, .7), (3, .75, .8)))
	p.capa_melodia(16, 24, "trompa", 55, 67, vel=0.5, estilo="heroico")
	p.capa_tema(24, "violines", 72, vel=0.5)
	p.capa_tema(24, "metales", 60, vel=0.6, legato=0.9)
	p.capa_pad(32, 40, "trompa", lo=52, hi=64, n=3, vel=0.4, ataque=0.5)
	p.capa_tema(40, "metales", 60, vel=0.62, octavas=(0, -1), legato=0.9)
	p.capa_pad(40, 56, lo=55, hi=70, n=3, vel=0.4)
	p.capa_melodia(48, 56, "metales", 60, 72, vel=0.5, estilo="heroico", legato=0.9)
	for c in (8, 24, 40):
		p.platillo(c * 4, 0.35)
	return p, {"hueco": -3.5, "sonoridad": -18, "lp_max": 6000}


def combate_intenso_02(s):
	"""Combate intenso en mi menor, 140: galope, metales sincopados 3+3+2."""
	p = Pieza(140, 40, EOLIO, 4, s)
	ciclo = [(5, "d"), (6, "d"), (0, "d"), (0, "d")]
	p.prog(ciclo * 2)	# 0-7
	p.prog([(0, "d"), (3, "d"), (5, "d"), (4, "M")] * 2)	# 8-15
	p.prog_tema()	# 16-23
	p.prog(ciclo * 2)	# 24-31
	p.prog([(3, "d"), (5, "d"), (6, "d"), (0, "d"), (3, "d"), (2, "d"), (4, "M"), (4, "M")])	# 32-39
	p.prog_tema()	# 40-47
	p.prog(ciclo * 2 + [(3, "d"), (4, "M"), (3, "d"), (4, "sus4")])	# 48-59
	p.capa_bajo(0, 60, lo=28, patron="galope", vel=0.5, ataque=0.015, rel=0.1)
	p.capa_ostinato(0, 60, "cortas", lo=52, figura=(0, 1, 2, 1), paso=0.25, vel=0.3,
		acentos=(1, .5, .6, .5), legato=0.75, pan=-0.3)
	p.capa_golpes(0, 60, "metales_graves", lo=40, hi=55, n=3, vel=0.36,
		patron=((0, .6, 1.0), (1.5, .6, .85), (3, .6, .9)))
	p.capa_timbal(0, 60, "pulso", vel=0.5, redoble_final=8)
	p.capa_bombo(0, 60, ((0, 1.0), (1.5, .6), (2, .8)), vel=0.38)
	p.capa_caja(8, 60, "motor", vel=0.32, redoble_cada=8)
	p.capa_melodia(8, 16, "trompa", 55, 69, vel=0.5, estilo="heroico")
	p.capa_tema(16, "metales", 64, vel=0.6, octavas=(0, -1), legato=0.9)
	p.capa_melodia(24, 32, "violines", 64, 79, vel=0.45, estilo="heroico")
	p.capa_pad(32, 40, "trompa", lo=52, hi=64, n=3, vel=0.4, ataque=0.4)
	p.capa_tema(40, "metales", 64, vel=0.62, octavas=(0, -1), legato=0.9)
	p.capa_pad(40, 48, lo=55, hi=72, n=4, vel=0.4)
	p.capa_melodia(48, 60, "trompa", 55, 69, vel=0.5, estilo="heroico")
	for c in (16, 40):
		p.platillo(c * 4, 0.35, crecida_negras=4)
	return p, {"hueco": -3.5, "sonoridad": -18, "lp_max": 6000}


def aire_01(s):
	"""Vuelo: cuerdas que planean y trompas en si bemol mayor (con color lidio)."""
	p = Pieza(84, 46, JONICO, 4, s)
	p.prog([(0, "d"), (3, "d"), (0, "sus2"), (4, "sus4")])	# 0-3
	p.prog_tema()	# 4-11
	p.prog([(3, "d"), (5, "d"), (1, "d"), (4, "d"), (3, "d"), (0, "d"), (1, "m7"), (4, "sus4")])	# 12-19
	p.prog_tema()	# 20-27
	p.prog([(5, "d"), (3, "d"), (0, "d"), (4, "d"), (5, "d"), (2, "d"), (3, "d"), (4, "sus4")])	# 28-35
	p.capa_ostinato(0, 36, "arpa", lo=58, figura=(0, 1, 2, 3, 4, 5, 4, 3), paso=0.5, vel=(0.32, 0.38))
	p.capa_pad(0, 36, lo=53, hi=72, n=4, vel=(0.4, 0.5), ataque=0.8)
	p.capa_bajo(0, 36, lo=34, vel=0.45, ataque=0.5)
	p.capa_tema(4, "violines", 70, vel=0.5, octavas=(0, -1))
	p.capa_melodia(12, 20, "trompa", 58, 70, vel=0.5, estilo="lento")
	p.capa_tema(20, "trompa", 58, vel=0.55)
	p.capa_tema(20, "violines", 82, vel=0.42)
	p.capa_melodia(28, 36, "violines", 65, 84, vel=0.45, estilo="lento")
	p.capa_pad(28, 36, "trompa", lo=53, hi=65, n=3, vel=0.3, ataque=0.8)
	for c in (3, 19):
		p.redoble_timbal(c * 4, 4, 0.08, 0.35)
	p.capa_timbal(20, 28, "uno", vel=0.35)
	return p, {"sonoridad": -19}


def mar_01(s):
	"""Desembarco: metales graves que ruedan, timbales y crecidas como olas, re dórico, 3/4."""
	p = Pieza(108, 38, DORICO, 3, s)
	p.prog([(0, "d"), (6, "d"), (0, "d"), (3, "d")], compases_por=2)	# 0-7
	p.prog_tema(escala=1.5)	# 8-23 (tema estirado: 2 compases de 3/4 por compás del tema)
	p.prog([(0, "d"), (2, "d"), (6, "d"), (3, "d"), (0, "d"), (6, "d"), (4, "d"), (4, "sus4")], compases_por=2)	# 24-39
	p.prog_tema(escala=1.5)	# 40-55
	p.capa_bajo(0, 56, "metales_graves", lo=26, patron="ondas3", vel=0.45, rel=0.5)
	p.capa_ostinato(0, 56, "cortas", lo=45, figura=(0, 1, 2, 3, 2, 1), paso=0.5, vel=0.28,
		acentos=(1, .6, .7, .9, .7, .6), legato=1.1, pan=-0.2)
	for c in range(0, 56, 2):
		p.redoble_timbal(c * 3, 6, 0.06, 0.32 if c % 8 < 6 else 0.45)
	p.capa_pad(0, 56, lo=50, hi=65, n=3, vel=0.42, ataque=1.6, rel=1.5)
	p.capa_tema(8, "metales_graves", 50, vel=0.55, escala=1.5)
	p.capa_tema(8, "trompa", 62, vel=0.4, escala=1.5)
	p.capa_melodia(24, 40, "trompa", 55, 67, vel=0.5, estilo="medio3", frase=4)
	p.capa_tema(40, "metales", 62, vel=0.55, escala=1.5, octavas=(0, -1))
	p.capa_bombo(40, 56, ((0, 1.0),), vel=0.3)
	return p, {"sonoridad": -19, "lp_max": 5000}


def victoria_01(s):
	"""Fanfarria de victoria en si bemol mayor; termina limpia (no es bucle)."""
	p = Pieza(100, 46, JONICO, 4, s)
	p.prog([(4, "sus4"), (4, "d")])	# 0-1 redobles
	p.prog_tema()	# 2-9
	p.prog([(3, "d"), (1, "m7"), (4, "sus4"), (4, "d"), (0, "d"), (0, "d")])	# 10-15
	p.redoble(0, 8, 0.15, 0.7)
	p.redoble_timbal(0, 8, 0.1, 0.7)
	p.platillo(8, 0.45, crecida_negras=4)
	p.capa_tema(2, "metales", 70, vel=0.7, octavas=(0, -1), legato=0.9)
	p.capa_tema(2, "trompa", 58, vel=0.5)
	p.capa_pad(2, 14, lo=53, hi=72, n=4, vel=0.55, ataque=0.15)
	p.capa_bajo(2, 14, "contrabajo", lo=34, patron="marcha", vel=0.6, ataque=0.03, rel=0.3)
	p.capa_caja(2, 13, "marcha", vel=0.45, redoble_cada=4)
	p.capa_timbal(2, 13, "marcha", vel=0.6, redoble_final=4)
	p.capa_golpes(10, 13, "metales", lo=58, hi=74, n=4, vel=0.5, patron=((0, 1.5, 1.0), (2, .5, .8), (2.5, .5, .8), (3, 1, .9)))
	p.capa_melodia(10, 13, "violines", 70, 86, vel=0.5, estilo="heroico", frase=3)
	# acorde final largo
	for m in p.voz((0, "d"), 53, 74, 5):
		p.nota("metales", 13 * 4, 6, m, 0.65, rel=1.5)
		p.nota("cuerdas", 13 * 4, 7, m, 0.6, rel=2.0)
	p.nota("contrabajo", 13 * 4, 7, 34, 0.6, rel=2.0)
	p.redoble_timbal(13 * 4, 5, 0.3, 0.75, m=46)
	p.nota("timbal", 13 * 4 + 5, .5, 46, 0.9)
	p.nota("bombo", 13 * 4 + 5, .5, None, 0.6)
	p.platillo(13 * 4 + 5, 0.4)
	return p, {"bucle": False, "sonoridad": -18}


def derrota_01(s):
	"""Elegía en re menor: el tema, lento, en una trompa sola sobre cuerdas."""
	p = Pieza(56, 38, EOLIO, 4, s)
	p.prog([(0, "d"), (3, "d"), (5, "d"), (4, "M"), (0, "d"), (2, "d"), [(3, "m7"), (4, "sus4")], (0, "d"), (0, "d")])
	p.capa_pad(0, 9, lo=50, hi=65, n=4, vel=(0.4, 0.3), ataque=1.5, rel=2.5)
	p.capa_bajo(0, 9, lo=26, vel=0.4, ataque=1.2, rel=2.5)
	p.capa_tema(0, "trompa", 62, vel=0.5, compases=8)
	p.capa_tema(4, "chelos", 50, vel=0.35, compases=4)
	p.redoble(0, 4, 0.08, 0.3, inst="caja_lejana")
	p.nota("timbal", 0, .5, 38, 0.4)
	p.nota("timbal", 16, .5, 45, 0.35)
	p.nota("timbal", 28, .5, 38, 0.3)
	p.nota("timbal", 32, .5, 38, 0.25)
	return p, {"bucle": False, "sonoridad": -21, "lp_max": 4000}


def creditos_01(s):
	"""Créditos: el tema completo en re menor, su versión en fa mayor y un tutti final."""
	p = Pieza(76, 38, EOLIO, 4, s)
	p.prog([(0, "d"), (5, "d"), (3, "d"), (4, "sus4")])	# 0-3
	p.prog_tema()	# 4-11
	p.prog_tema(desplazamiento=2)	# 12-19 en fa mayor
	p.prog([(5, "d"), (2, "d"), (6, "d"), (2, "d"), (3, "d"), (0, "d"), [(3, "d"), (4, "M")], (4, "M")])	# 20-27
	p.prog_tema()	# 28-35
	p.prog([(0, "d"), (5, "d"), (2, "d"), (6, "d"), (3, "d"), (0, "d"), (3, "m7"), (4, "sus4")])	# 36-43
	p.capa_ostinato(0, 12, "arpa", lo=50, figura=(0, 1, 2, 3, 4, 3, 2, 1), paso=0.5, vel=0.4)
	p.capa_ostinato(36, 44, "arpa", lo=50, figura=(0, 1, 2, 3, 4, 3, 2, 1), paso=0.5, vel=(0.4, 0.3))
	p.capa_pad(0, 12, lo=50, hi=67, vel=0.42, ataque=0.8)
	p.capa_pad(12, 36, lo=52, hi=70, vel=(0.45, 0.6))
	p.capa_pad(36, 44, lo=50, hi=67, vel=(0.45, 0.35), ataque=0.8)
	p.capa_bajo(0, 44, lo=26, vel=0.45)
	p.capa_tema(4, "violines", 62, vel=0.5)
	p.capa_tema(12, "trompa", 62, vel=0.55, desplazamiento=2)
	p.capa_ostinato(12, 20, "pizz", lo=50, figura=(0, 2, 1, 2), paso=1, vel=0.35)
	p.capa_melodia(20, 28, "violines", 62, 81, vel=0.5, estilo="lento")
	p.capa_melodia(20, 28, "maderas", 55, 67, vel=0.3, estilo="medio", silencio=0.3)
	p.capa_tema(28, "metales", 62, vel=0.6, octavas=(0, -1))
	p.capa_tema(28, "violines", 74, vel=0.45)
	p.capa_timbal(28, 36, "marcha", vel=0.5, redoble_final=8)
	p.capa_golpes(28, 36, "trompa", lo=50, hi=62, n=3, vel=0.3, patron=((0, 2, 1.0), (2, 2, .8)))
	p.capa_melodia(36, 44, "maderas", 57, 69, vel=0.35, estilo="lento", silencio=0.2)
	p.redoble_timbal(27 * 4, 4, 0.1, 0.45)
	p.platillo(28 * 4, 0.3, crecida_negras=4)
	return p, {"sonoridad": -19}


def generador_01(s):
	"""Pantallas del generador: arpa, colchón suave y clarinete, sol dórico."""
	p = Pieza(66, 43, DORICO, 4, s)
	p.prog([(0, "d"), (3, "d"), (0, "d"), (6, "d"), (2, "d"), (3, "d"), (0, "sus2"), (4, "sus4"),
		(5, "d"), (3, "d"), (0, "d"), (6, "d"), (2, "d"), (3, "d"), (1, "d"), (4, "sus4")], compases_por=1)
	p.prog([(0, "d"), (3, "d"), (5, "d"), (6, "d"), (0, "d"), (3, "d"), (1, "d"), (4, "sus4"),
		(0, "d"), (6, "d"), (3, "d"), (4, "sus4")])
	p.capa_ostinato(0, 28, "arpa", lo=55, figura=(0, 2, 4, 3, 1, 2), paso=0.5, vel=0.32)
	p.capa_pad(0, 28, lo=50, hi=65, n=3, vel=0.3, ataque=1.5, rel=1.5)
	p.capa_bajo(0, 28, lo=31, vel=0.35, ataque=1.0, rel=1.5)
	p.capa_melodia(4, 12, "maderas", 60, 72, vel=0.32, estilo="lento", silencio=0.25)
	p.capa_melodia(16, 24, "violines", 62, 74, vel=0.3, estilo="lento", silencio=0.25, ataque=0.5)
	return p, {"lp_max": 4000, "sonoridad": -21}


def sigilo_01(s):
	"""Sigilo de noche en fa menor: pizzicato contenido, pedal grave y el tema, muy lejano, en la trompa con sordina."""
	p = Pieza(66, 32, FRIGIO, 4, s)
	p.prog([(0, "d")] * 4 + [(1, "M")] * 2 + [(0, "d")] * 2 + [(5, "d")] * 2 + [(3, "m")] * 2 + [(0, "d")] * 4
		   + [(0, "d")] * 4 + [(1, "M")] * 2 + [(6, "d")] * 2 + [(3, "m")] * 2 + [(0, "d")] * 2 + [(4, "sus4")] * 2 + [(0, "d")] * 2)
	p.capa_pad(0, 32, lo=41, hi=58, n=3, vel=0.28, ataque=2.5, rel=2.5)
	p.capa_bajo(0, 32, lo=29, vel=0.32, ataque=1.5, rel=2.0)
	p.capa_ostinato(0, 32, "pizz", lo=41, figura=(0, -1, 0, 1, 0, -1, 2, 0), paso=0.5, vel=0.3,
					acentos=(1, .5, .7, .5, .9, .5, .7, .5), pan=-0.2)
	p.capa_tema(8, "trompa", 53, vel=0.26)
	p.capa_melodia(20, 28, "maderas", 60, 70, vel=0.22, estilo="lento", silencio=0.35)
	for c in (4, 12, 20, 28):
		p.nota("timbal", c * 4, .5, p._nota_timbal(p.acorde_en(c * 4)), 0.22)
	return p, {"lp_max": 3000, "sonoridad": -22}


PISTAS = (
	("menu", "menu_01", menu_01),
	("menu", "menu_02", menu_02),
	("carga", "carga_01", carga_01),
	("briefing", "briefing_01", briefing_01),
	("entrenamiento", "entrenamiento_01", entrenamiento_01),
	("combate_calma", "combate_calma_01", combate_calma_01),
	("combate_calma", "combate_calma_02", combate_calma_02),
	("combate_tension", "combate_tension_01", combate_tension_01),
	("combate_tension", "combate_tension_02", combate_tension_02),
	("combate_intenso", "combate_intenso_01", combate_intenso_01),
	("combate_intenso", "combate_intenso_02", combate_intenso_02),
	("aire", "aire_01", aire_01),
	("mar", "mar_01", mar_01),
	("victoria", "victoria_01", victoria_01),
	("derrota", "derrota_01", derrota_01),
	("creditos", "creditos_01", creditos_01),
	("generador", "generador_01", generador_01),
	("sigilo", "sigilo_01", sigilo_01),
)


# ---------------------------------------------------------------------------------------------------------------
# Mezcla y máster
# ---------------------------------------------------------------------------------------------------------------

def respuesta_impulso(rt60: float, rng) -> np.ndarray:
	n = int(min(3.5, rt60 * 1.3) * SR)
	t = np.arange(n) / SR
	ir = np.zeros((2, n))
	pre = int(0.022 * SR)
	for c in range(2):
		ruido = rng.standard_normal(n)
		grave = filtrar(ruido, lp=1800, orden=1)
		agudo = ruido - grave
		cola = grave * np.exp(-6.91 * t / rt60) + 0.5 * agudo * np.exp(-6.91 * t / (rt60 * 0.4))
		cola *= np.minimum(1.0, t / 0.06)
		y = np.zeros(n)
		y[pre:] = cola[:n - pre]
		for retardo, g in ((0.011, .5), (0.017, .4), (0.023, .35), (0.031, .3), (0.041, .22)):
			k = int((retardo + 0.003 * c) * SR)
			y[k] += g * 6.0 * (1 if rng.random() < 0.5 else -1)
		ir[c] = y / np.sqrt(np.sum(y ** 2))
	return ir


def convolucion_circular(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
	"""Convolución circular (la cola de reverberación del final entra por el principio del bucle)."""
	n = x.shape[-1]
	k = ir.shape[1]
	ext = np.concatenate([x[:, -k:], x], axis=-1)
	nfft = longitud_rapida(ext.shape[-1] + k)
	y = np.fft.irfft(np.fft.rfft(ext, n=nfft, axis=-1) * np.fft.rfft(ir, n=nfft, axis=-1), n=nfft, axis=-1)
	return y[:, k:k + n]


def sonoridad_aprox(x: np.ndarray) -> float:
	"""Aproximación a la sonoridad integrada (LUFS) según BS.1770: ponderación K, bloques de 400 ms y compuertas."""
	k = filtrar(x, hp=60, orden=1, bandas=((4000, 4.0, 1.5),))
	bloque, salto = int(0.4 * SR), int(0.1 * SR)
	acum = np.concatenate([[0.0], np.cumsum(np.sum(k ** 2, axis=0))])
	inicios = np.arange(0, x.shape[1] - bloque, salto)
	pot = (acum[inicios + bloque] - acum[inicios]) / bloque
	l = -0.691 + 10 * np.log10(np.maximum(pot, 1e-12))
	pot = pot[l > -70]
	if pot.size == 0:
		return -70.0
	rel = -0.691 + 10 * np.log10(np.mean(pot)) - 10
	pot = pot[-0.691 + 10 * np.log10(pot) > rel]
	return float(-0.691 + 10 * np.log10(np.mean(pot)))


def limitar(x: np.ndarray, techo: float) -> np.ndarray:
	"""Limitador de ganancia por bloques, enlazado en estéreo y circular (no rompe los bucles)."""
	blk = 128
	n = x.shape[1]
	nb = -(-n // blk)
	a = np.zeros(nb * blk)
	a[:n] = np.max(np.abs(x), axis=0)
	g = np.minimum(1.0, techo / np.maximum(a.reshape(nb, blk).max(axis=1), 1e-9))
	k = 24	# ~70 ms de anticipación y suavizado
	gm = g.copy()
	for d in range(1, k + 1):
		gm = np.minimum(gm, np.minimum(np.roll(g, d), np.roll(g, -d)))
	ext = np.concatenate([gm[-k:], gm, gm[:k]])
	suave = np.convolve(ext, np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
	ganancia = np.repeat(suave, blk)[:n]
	return np.clip(x * ganancia, -techo, techo)


def renderizar(nombre: str, p: Pieza, ajustes: dict) -> tuple[np.ndarray, dict]:
	bucle = ajustes.get("bucle", True)
	rng = np.random.default_rng(zlib.crc32(("mezcla_" + nombre).encode()))
	longitud = int(round(p.seg(p.total) * SR))
	cola = int((7.0 if bucle else 9.0) * SR)
	total = longitud + cola
	buses = {b: np.zeros((2, total), dtype=np.float32) for b in BUSES}
	for inst, t, d, m, v, pan, kw in p.eventos:
		fn, bus, ganancia, pan_def = INSTRUMENTOS[inst]
		if pan is None:
			pan = pan_def
		v = v * (1.0 + rng.normal(0, 0.04))
		y = fn(m if m is not None else 60, p.seg(d), max(0.0, min(1.0, v)), rng, **kw) * ganancia
		inicio = int(round((p.seg(t) + rng.normal(0, 0.004)) * SR))
		inicio = max(0, inicio)
		fin = min(total, inicio + y.size)
		if fin <= inicio:
			continue
		th = (pan + 1.0) * np.pi / 4.0
		seg = y[:fin - inicio]
		buses[bus][0, inicio:fin] += (seg * np.cos(th) * 1.414).astype(np.float32)
		buses[bus][1, inicio:fin] += (seg * np.sin(th) * 1.414).astype(np.float32)
	if bucle:
		for b in buses.values():
			b[:, :cola] += b[:, longitud:]
		buses = {k: b[:, :longitud] for k, b in buses.items()}
	n = longitud if bucle else total
	lp_max = ajustes.get("lp_max", 20000)
	seco = np.zeros((2, n))
	envio = np.zeros((2, n))
	for nombre_bus, b in buses.items():
		if not np.any(b):
			continue
		lp, hp, directo, env = BUSES[nombre_bus]
		f = filtrar(b.astype(np.float64), lp=min(lp, lp_max), hp=hp, orden=2)
		seco += f * directo
		envio += f * env
	ir = respuesta_impulso(ajustes.get("rt60", 2.4), rng)
	mezcla = seco + convolucion_circular(envio, ir) * ajustes.get("reverb", 0.32)
	bandas = ((2800, ajustes["hueco"], 0.7),) if ajustes.get("hueco") else ()
	mezcla = filtrar(mezcla, hp=32, lp=min(12000, lp_max * 1.5), orden=2, bandas=bandas)
	if not bucle:
		# se recorta el silencio final y se cierra con un desvanecido corto
		env = np.max(np.abs(mezcla), axis=0)
		sonando = np.nonzero(env > np.max(env) * 10 ** (-60 / 20))[0]
		fin = min(n, int(sonando[-1]) + 1 if sonando.size else n)
		mezcla = mezcla[:, :fin]
		f = min(int(1.5 * SR), fin // 4)
		mezcla[:, -f:] *= np.linspace(1, 0, f) ** 2
	objetivo = ajustes.get("sonoridad", -20.0)
	mezcla *= 10 ** ((objetivo - sonoridad_aprox(mezcla)) / 20)
	mezcla = limitar(mezcla, 10 ** (TECHO_PICO_DB / 20))
	info = {"bucle": bucle, "duracion": mezcla.shape[1] / SR, "eventos": len(p.eventos)}
	return mezcla.T.astype(np.float32), info


# ---------------------------------------------------------------------------------------------------------------
# Programa
# ---------------------------------------------------------------------------------------------------------------

MODOS = {"EOLIO": EOLIO, "DORICO": DORICO, "FRIGIO": FRIGIO, "JONICO": JONICO, "LIDIO": LIDIO, "MIXOLIDIO": MIXOLIDIO}


def _tuplas(x):
	"""JSON no tiene tuplas: [grado, "acorde"] y [número, número] vuelven a ser tuplas, como en las piezas escritas en Python."""
	if isinstance(x, list):
		if len(x) == 2 and isinstance(x[0], (int, float)) and isinstance(x[1], (str, int, float)) and not isinstance(x[1], bool):
			return tuple(x)
		if x and all(isinstance(v, (int, float)) for v in x) and len(x) in (3,):
			return tuple(x)
		return [_tuplas(v) for v in x]
	if isinstance(x, dict):
		return {k: _tuplas(v) for k, v in x.items()}
	return x


def pieza_json(d: dict):
	"""Una pieza descrita en JSON (partitura): los mismos pasos que las piezas de este archivo, en datos.

	{"circunstancia": "combate_calma_vietnam", "nombre": "combate_calma_vietnam_01", "descripcion": "...",
	 "tempo": 72, "tonica": 38, "modo": "DORICO", "compas": 4,
	 "pasos": [["prog", [[[0, "d"], [5, "d"], [3, "d"], [4, "sus4"]]]], ["capa_pad", [0, 16], {"lo": 50, "hi": 65, "vel": 0.4}], ...],
	 "ajustes": {"sonoridad": -20}}

	Cada paso es [método de Pieza, argumentos, argumentos con nombre]: prog, prog_tema, capa_pad, capa_bajo, capa_ostinato,
	capa_melodia, capa_tema, capa_timbal, capa_golpes, redoble_timbal, platillo, nota...
	"""
	def fn(s):
		p = Pieza(d["tempo"], d["tonica"], MODOS[d.get("modo", "EOLIO")], d.get("compas", 4), s)
		for paso in d["pasos"]:
			metodo = paso[0]
			args = _tuplas(paso[1]) if len(paso) > 1 else []
			kw = _tuplas(paso[2]) if len(paso) > 2 else {}
			getattr(p, metodo)(*args, **kw)
		return p, dict(d.get("ajustes", {}))
	fn.__doc__ = d.get("descripcion", d.get("nombre", ""))
	return fn


def cargar_partituras(ruta: Path) -> list:
	"""(circunstancia, nombre, función) de las partituras JSON de un archivo o de una carpeta (cada archivo, una pieza
	o {"piezas": [...]})."""
	archivos = sorted(ruta.glob("*.json")) if ruta.is_dir() else [ruta]
	out = []
	for a in archivos:
		d = json.loads(a.read_text(encoding="utf-8"))
		for pz in d.get("piezas", [d]) if isinstance(d, dict) else d:
			out.append((pz["circunstancia"], pz["nombre"], pieza_json(pz)))
	return out


def generar(circ: str, nombre: str, fn, forzar: bool, carpeta: Path | None = None) -> Path | None:
	destino = (carpeta or DIR_MUSICA) / circ / f"{nombre}.ogg"
	if destino.exists() and not forzar:
		print(f"{nombre}: ya existe, se deja como está (use --forzar para rehacerla).")
		return None
	inicio = time.time()
	semilla = zlib.crc32(nombre.encode())
	pieza, ajustes = fn(semilla)
	audio, info = renderizar(nombre, pieza, ajustes)
	destino.parent.mkdir(parents=True, exist_ok=True)
	# libsndfile desborda la pila si se le da todo el Vorbis de una vez: se escribe por trozos
	temporal = destino.with_suffix(".ogg.tmp")	# así el juego no lo toma por música mientras se escribe
	with sf.SoundFile(str(temporal), "w", SR, 2, format="OGG", subtype="VORBIS",
			compression_level=CALIDAD_OGG) as salida:
		for i in range(0, audio.shape[0], 16384):
			salida.write(audio[i:i + 16384])
	temporal.replace(destino)
	comprobado, sr = sf.read(str(destino), dtype="float32")
	pico = 20 * np.log10(max(1e-9, float(np.max(np.abs(comprobado)))))
	lufs = sonoridad_aprox(comprobado.T.astype(np.float64))
	tipo = "bucle" if info["bucle"] else "sin bucle"
	print(f"{nombre}: {info['duracion']:.1f} s, {tipo}, pico {pico:.2f} dBFS, sonoridad aprox. {lufs:.1f} LUFS, "
		f"{destino.stat().st_size / 1e6:.2f} MB, {time.time() - inicio:.1f} s de cálculo.")
	return destino


def main(argv=None) -> int:
	ap = argparse.ArgumentParser(description="Genera la música procedural de relleno de Frente Sonoro.")
	ap.add_argument("--solo", help="circunstancias o pistas separadas por comas (p. ej. menu,aire o menu_02)")
	ap.add_argument("--forzar", action="store_true", help="sobrescribe las pistas que ya existen")
	ap.add_argument("--lista", action="store_true", help="muestra las pistas que sabe generar y termina")
	ap.add_argument("--partituras", action="append", default=[],
					help="archivo o carpeta de partituras JSON que añadir (por defecto también herramientas/musica/partituras)")
	ap.add_argument("--mod", help="carpeta de un mod: lee <mod>/musica/partituras y escribe en <mod>/musica")
	args = ap.parse_args(argv)
	global PISTAS
	carpeta = None
	extra = []
	if args.mod:
		carpeta = Path(args.mod) / "musica"
		extra += cargar_partituras(carpeta / "partituras") if (carpeta / "partituras").is_dir() else []
		PISTAS = tuple(extra)
	else:
		propias = RAIZ / "herramientas" / "musica" / "partituras"
		if propias.is_dir():
			extra += cargar_partituras(propias)
		for r in args.partituras:
			extra += cargar_partituras(Path(r))
		PISTAS = tuple(PISTAS) + tuple(extra)
	if args.lista:
		for circ, nombre, fn in PISTAS:
			print(f"{circ}/{nombre}.ogg: {fn.__doc__}")
		return 0
	pistas = PISTAS
	if args.solo:
		pedidas = {x.strip() for x in args.solo.split(",") if x.strip()}
		desconocidas = pedidas - {c for c, _, _ in PISTAS} - {n for _, n, _ in PISTAS}
		if desconocidas:
			print("No conozco: " + ", ".join(sorted(desconocidas)) + ". Use --lista para ver las disponibles.")
			return 2
		pistas = [x for x in PISTAS if x[0] in pedidas or x[1] in pedidas]
	if carpeta is None:
		for circ in CIRCUNSTANCIAS:
			(DIR_MUSICA / circ).mkdir(parents=True, exist_ok=True)
	for circ, nombre, fn in pistas:
		generar(circ, nombre, fn, args.forzar, carpeta)
	return 0



if __name__ == "__main__":
	sys.exit(main())
