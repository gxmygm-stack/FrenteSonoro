r"""Importa al juego una pista de música hecha fuera (por ejemplo con un generador de música por IA).

Recorta el silencio del principio y del final, iguala el volumen al de la música de serie de esa situación, cose el
bucle con un fundido cruzado (salvo victoria, derrota y créditos, que suenan una vez) y la guarda en OGG Vorbis en su
carpeta. Con --sustituir aparta antes las piezas que ya hubiera en esa carpeta (sin borrarlas) a
herramientas\musica\retirada\..., para que suene solo la nueva; las sintéticas se pueden volver a crear con
generar_musica.py.

Uso (desde la carpeta del proyecto):
	.venv\Scripts\python.exe herramientas\importar_musica.py ARCHIVO.wav SITUACION [--mod CARPETA] [--nombre NOMBRE] [--sustituir]

SITUACION es el nombre de la carpeta: menu, combate_intenso, mar_vietnam, aire_corea...
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

RAIZ = Path(__file__).resolve().parent.parent
MUSICA = RAIZ / "data" / "musica"
RETIRADA = RAIZ / "herramientas" / "musica" / "retirada"
UNA_VEZ = ("victoria", "derrota", "creditos")
EPOCAS = ("_vietnam", "_corea", "_primera_guerra", "_ceniza", "_segunda_guerra")
NIVEL = {	# dB (media cuadrática de bloques de medio segundo con sonido): el de la música de serie de cada situación
	"menu": -22.5, "carga": -23.0, "briefing": -22.0, "entrenamiento": -21.0, "combate_calma": -24.5, "combate_tension": -20.7,
	"combate_intenso": -19.3, "sigilo": -24.0, "aire": -21.8, "mar": -20.7, "victoria": -20.0, "derrota": -23.5,
	"creditos": -21.5, "generador": -23.5,
}


def base_de(situacion: str) -> str:
	for e in EPOCAS:
		if situacion.endswith(e):
			return situacion[: -len(e)]
	return situacion


def nivel(m: np.ndarray, sr: int) -> float:
	b = sr // 2
	bloques = [np.sqrt(np.mean(m[i:i + b] ** 2)) for i in range(0, max(1, len(m) - b), b)]
	bloques = [v for v in bloques if v > 1e-4] or [1e-4]
	return float(20 * np.log10(np.sqrt(np.mean(np.square(bloques)))))


def recortar(x: np.ndarray, sr: int, umbral_db: float = -50.0) -> np.ndarray:
	m = np.abs(x).max(axis=1)
	ventana = max(1, sr // 100)
	env = np.convolve(m, np.ones(ventana) / ventana, mode="same")
	vivo = np.where(env > 10 ** (umbral_db / 20))[0]
	if not len(vivo):
		return x
	return x[max(0, vivo[0] - ventana): min(len(x), vivo[-1] + ventana)]


def coser(x: np.ndarray, sr: int, segundos: float) -> np.ndarray:
	n = min(int(sr * segundos), len(x) // 4)
	t = np.linspace(0.0, 1.0, n)[:, None]
	y = x[:-n].copy()
	y[:n] = x[:n] * np.sqrt(t) + x[-n:] * np.sqrt(1 - t)     # fundido de igual potencia: el final entra en el principio
	return y


def importar(origen: Path, situacion: str, mod: str = "", nombre: str = "", sustituir: bool = False, fundido: float = 1.5) -> Path:
	x, sr = sf.read(str(origen), always_2d=True, dtype="float64")
	x = recortar(x, sr)
	base = base_de(situacion)
	if base not in UNA_VEZ:
		x = coser(x, sr, fundido)
	else:
		n = int(sr * 0.05)
		x[-n:] *= np.linspace(1, 0, n)[:, None]               # final limpio, sin clic
	objetivo = NIVEL.get(base, -21.5)
	x *= 10 ** ((objetivo - nivel(x.mean(axis=1), sr)) / 20)
	pico = np.abs(x).max()
	if pico > 0.89:                                          # pico por debajo de -1 dB
		x *= 0.89 / pico
	carpeta = (RAIZ / "data" / "mods" / mod / "musica" / situacion) if mod else (MUSICA / situacion)
	carpeta.mkdir(parents=True, exist_ok=True)
	if sustituir:
		for viejo in carpeta.iterdir():
			if viejo.is_file() and viejo.suffix.lower() in (".ogg", ".mp3", ".wav", ".flac") and "_flow" not in viejo.stem:
				destino = RETIRADA / carpeta.relative_to(RAIZ / "data") / viejo.name
				destino.parent.mkdir(parents=True, exist_ok=True)
				shutil.move(str(viejo), str(destino))
	nombre = re.sub(r"[^A-Za-z0-9_-]+", "_", nombre or f"{situacion}_ia")
	salida = carpeta / f"{nombre}.ogg"
	with sf.SoundFile(str(salida), "w", sr, x.shape[1], format="OGG", subtype="VORBIS") as f:
		for i in range(0, len(x), sr):                       # por trozos: escribir de golpe desborda la pila de libsndfile
			f.write(x[i:i + sr].astype(np.float32))
	print(f"{salida.relative_to(RAIZ)}: {len(x) / sr:.1f} s, nivel {nivel(x.mean(axis=1), sr):.1f} dB (objetivo {objetivo}), "
		  f"{'bucle cosido' if base not in UNA_VEZ else 'suena una vez'}")
	return salida


def main() -> int:
	ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
	ap.add_argument("archivo", type=Path)
	ap.add_argument("situacion")
	ap.add_argument("--mod", default="")
	ap.add_argument("--nombre", default="")
	ap.add_argument("--sustituir", action="store_true", help="aparta las piezas que ya hay en la carpeta")
	ap.add_argument("--fundido", type=float, default=1.5, help="segundos del fundido cruzado del bucle")
	a = ap.parse_args()
	importar(a.archivo, a.situacion, a.mod, a.nombre, a.sustituir, a.fundido)
	return 0


if __name__ == "__main__":
	sys.exit(main())
