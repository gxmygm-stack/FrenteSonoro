"""Genera los efectos de sonido de serie de Frente Sonoro con el Generador de Sonidos Extendidos.

Lee data/sonidos/catalogo.json y, para cada entrada que no sea «sintetico», usa su «receta» y sus «params» para
escribir data/sonidos/serie/<clave>.ogg (y <clave>__2.ogg, <clave>__3.ogg... si la entrada tiene «variantes»).

Uso (con el Python del generador, que ya trae numpy y soundfile):

	<python del generador> herramientas/generar_sonidos.py --generador <carpeta del generador> [--solo a,b] [--forzar]

La carpeta del generador también puede venir en la variable de entorno GENERADOR_SONIDOS.
Con --comprobar no genera nada: revisa que cada clave tenga su archivo y que todos cumplan las reglas (mono,
bucles sin costura, duraciones y picos).

Formato de la receta en el catálogo:
- Un texto: identificador del catálogo del generador o descripción libre en español o en inglés.
- Un objeto {"familia": "<familia>", "params": {...}}: un modelo físico con sus parámetros
  (ver docs/desarrollo/familias.md del generador).

«params» son los parámetros de sonidos.generar (duracion, distancia, entorno, intensidad, tono, tamano, lufs...).
Además, la herramienta pone por su cuenta, salvo que «params» diga otra cosa:
- bucle=True en las entradas con «bucle»: true (bucle sin costura del propio generador);
- estereo=False (mono) en todo lo que no sea de la categoría «ambiente».
Las tomas extra usan variacion=1, 2... del generador (mismo sonido, otra toma; todo es determinista).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CATALOGO = RAIZ / "data" / "sonidos" / "catalogo.json"
SALIDA = RAIZ / "data" / "sonidos" / "serie"
SR = 44100
CALIDAD_OGG = 0.45
# los sonidos sueltos se recortan cuando su cola cae por debajo de este nivel respecto al pico
UMBRAL_COLA_DB = -60.0
FUNDIDO_COLA_S = 0.012
# pico máximo del archivo ya codificado, en dBFS
PICO_MAXIMO_DB = -1.0


def argumentos():
	ap = argparse.ArgumentParser(description="Genera los sonidos de serie del juego con el Generador de Sonidos Extendidos.")
	ap.add_argument("--generador", default=os.environ.get("GENERADOR_SONIDOS"),
					help="carpeta del Generador de Sonidos Extendidos (o variable de entorno GENERADOR_SONIDOS)")
	ap.add_argument("--solo", default="", help="claves separadas por comas: genera solo esas")
	ap.add_argument("--forzar", action="store_true", help="vuelve a generar aunque el archivo ya exista")
	ap.add_argument("--catalogo", default=str(CATALOGO), help="catálogo de sonidos del juego")
	ap.add_argument("--salida", default=str(SALIDA), help="carpeta de salida")
	ap.add_argument("--calidad", type=float, default=CALIDAD_OGG, help="calidad Vorbis de 0 a 1 (por defecto 0,45)")
	ap.add_argument("--comprobar", action="store_true",
					help="no genera nada: comprueba los archivos de la carpeta de salida (no necesita el generador)")
	return ap.parse_args()


# ------------------------------------------------------------------------------------------ comprobación
def limites_duracion(e):
	"""(mínimo, máximo) en segundos que debe cumplir el archivo de una entrada, o None si no hay regla."""
	clave, grupo = e["clave"], e.get("grupo", "")
	if e.get("bucle"):
		if e.get("categoria") == "ambiente":
			return (8.0, 40.0)
		# motores y vehículos: 3-8 s; otros bucles (sirena, latido, viento...): hasta 12 s
		return (3.0, 8.0) if e.get("categoria") == "vehiculos" else (3.0, 12.0)
	if clave.startswith("disparo_"):
		return (0.05, 2.5)
	if clave.startswith("paso_") or clave == "escalera":
		return (0.05, 0.6)
	if grupo == "Menús":
		return (0.03, 0.6)
	return (0.03, 8.0)


def comprobar(args):
	"""Comprueba que cada clave tiene archivo, que se leen y que cumplen canales, bucles, duración y pico."""
	import numpy as np  # noqa: PLC0415
	import soundfile as sf  # noqa: PLC0415

	with open(args.catalogo, encoding="utf-8") as f:
		entradas = [e for e in json.load(f)["sonidos"] if not e.get("sintetico") and not e.get("opcional")]
	salida = Path(args.salida)
	problemas, archivos, bytes_total = [], 0, 0
	for e in entradas:
		clave = e["clave"]
		tomas = max(1, int(e.get("variantes", 1)))
		for toma in range(tomas):
			ruta = salida / nombre_archivo(clave, toma)
			if not ruta.exists():
				problemas.append(f"{ruta.name}: no existe")
				continue
			archivos += 1
			bytes_total += ruta.stat().st_size
			try:
				x, sr = sf.read(str(ruta), dtype="float32", always_2d=True)
			except Exception as ex:  # noqa: BLE001
				problemas.append(f"{ruta.name}: no se puede leer ({ex})")
				continue
			dur = len(x) / sr
			if sr != SR:
				problemas.append(f"{ruta.name}: frecuencia {sr} Hz")
			if e.get("categoria") != "ambiente" and x.shape[1] != 1:
				problemas.append(f"{ruta.name}: debería ser mono y tiene {x.shape[1]} canales")
			lim = limites_duracion(e)
			if not lim[0] <= dur <= lim[1]:
				problemas.append(f"{ruta.name}: dura {dur:.2f} s, fuera de {lim[0]}-{lim[1]} s")
			pico = float(np.abs(x).max()) if len(x) else 0.0
			if pico <= 1e-4:
				problemas.append(f"{ruta.name}: está en silencio")
			elif 20 * np.log10(pico) > PICO_MAXIMO_DB + 0.01:
				problemas.append(f"{ruta.name}: pico de {20 * np.log10(pico):.2f} dBFS (máximo -1)")
			if e.get("bucle") and len(x) > sr:
				# costura: el salto entre la última muestra y la primera, comparado con el paso típico de la señal
				salto = float(np.abs(x[0] - x[-1]).max())
				paso = float(np.percentile(np.abs(np.diff(x, axis=0)).max(axis=1), 99)) + 1e-6
				if salto > 2.0 * paso:
					problemas.append(f"{ruta.name}: la costura del bucle salta ({salto:.3f}, paso típico {paso:.3f})")
	# archivos que sobran en la carpeta
	validos = {nombre_archivo(e["clave"], t) for e in entradas for t in range(max(1, int(e.get("variantes", 1))))}
	for ruta in sorted(salida.glob("*.ogg")):
		if ruta.name not in validos:
			problemas.append(f"{ruta.name}: no corresponde a ninguna clave del catálogo")
	print(f"Claves: {len(entradas)}. Archivos: {archivos}. Tamaño: {bytes_total / 1048576:.1f} MB.")
	for p in problemas:
		print("  " + p)
	print("Todo correcto." if not problemas else f"Problemas: {len(problemas)}.")
	return 1 if problemas else 0


def cargar_generador(carpeta):
	if not carpeta:
		sys.exit("Falta la carpeta del generador: use --generador <carpeta> o la variable GENERADOR_SONIDOS.")
	carpeta = Path(carpeta).resolve()
	if not (carpeta / "sonidos" / "__init__.py").is_file():
		sys.exit(f"En «{carpeta}» no está el paquete «sonidos» del Generador de Sonidos Extendidos.")
	sys.path.insert(0, str(carpeta))
	import sonidos  # noqa: PLC0415 - se importa desde la carpeta que da el usuario

	return sonidos


def nombre_archivo(clave, toma):
	return f"{clave}.ogg" if toma == 0 else f"{clave}__{toma + 1}.ogg"


def parametros_de(entrada, toma):
	p = dict(entrada.get("params") or {})
	if entrada.get("bucle"):
		p.setdefault("bucle", True)
	if entrada.get("categoria") != "ambiente":
		p.setdefault("estereo", False)
	if toma:
		p["variacion"] = int(p.get("variacion", 0)) + toma
	return p


def generar_uno(sonidos, receta, params):
	if isinstance(receta, dict):
		familia = receta["familia"]
		p = dict(params)
		dur = float(p.pop("duracion", 2.0))
		bucle = bool(p.pop("bucle", False))
		return sonidos.generar_familia(familia, receta.get("params") or {}, duracion=dur, bucle=bucle, **p)
	return sonidos.generar(str(receta), **params)


def recortar_cola(r, np):
	"""Quita el silencio del final de un sonido suelto y lo cierra con un fundido corto."""
	x = r.audio
	m = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
	pico = float(m.max()) if len(m) else 0.0
	if pico <= 0:
		return
	vivos = np.nonzero(m > pico * 10 ** (UMBRAL_COLA_DB / 20))[0]
	if not len(vivos):
		return
	fin = min(len(x), int(vivos[-1]) + 1 + int(0.005 * r.sr))
	if fin >= len(x):
		return
	y = x[:fin].copy()
	n = min(len(y), int(FUNDIDO_COLA_S * r.sr))
	if n > 1:
		rampa = np.linspace(1.0, 0.0, n, dtype=y.dtype)
		y[-n:] = y[-n:] * (rampa if y.ndim == 1 else rampa[:, None])
	r.audio = y


def guardar_con_margen(r, ruta, calidad, np):
	"""Guarda en OGG y comprueba el pico del archivo ya codificado: Vorbis puede pasarse unas décimas de dB en los
	golpes secos. Si el pico decodificado supera PICO_MAXIMO_DB, baja el nivel lo justo y vuelve a guardar."""
	import soundfile as sf  # noqa: PLC0415 - viene con el entorno del generador

	for _ in range(4):
		r.guardar(str(ruta), formato="ogg", sr=SR, calidad=calidad)
		x, _sr = sf.read(str(ruta), dtype="float32")
		pico = float(np.abs(x).max()) if len(x) else 0.0
		if pico <= 0 or 20 * np.log10(pico) <= PICO_MAXIMO_DB:
			return
		r.audio = (r.audio * (10 ** ((PICO_MAXIMO_DB - 0.3) / 20) / pico)).astype(r.audio.dtype)


def main():
	args = argumentos()
	if args.comprobar:
		return comprobar(args)
	sonidos = cargar_generador(args.generador)
	import numpy as np  # noqa: PLC0415 - viene con el entorno del generador

	with open(args.catalogo, encoding="utf-8") as f:
		catalogo = json.load(f)
	entradas = [e for e in catalogo["sonidos"] if not e.get("sintetico") and not e.get("opcional")]
	solo = {c.strip() for c in args.solo.split(",") if c.strip()}
	if solo:
		desconocidas = solo - {e["clave"] for e in entradas}
		if desconocidas:
			print("Claves desconocidas o sintéticas: " + ", ".join(sorted(desconocidas)))
		entradas = [e for e in entradas if e["clave"] in solo]
	salida = Path(args.salida)
	salida.mkdir(parents=True, exist_ok=True)

	hechos, saltados, fallos = 0, 0, []
	t0 = time.time()
	total = len(entradas)
	for i, e in enumerate(entradas, 1):
		clave = e["clave"]
		receta = e.get("receta")
		if not receta:
			fallos.append((clave, "sin receta en el catálogo"))
			print(f"[{i}/{total}] {clave}: FALLO, sin receta")
			continue
		for toma in range(max(1, int(e.get("variantes", 1)))):
			ruta = salida / nombre_archivo(clave, toma)
			if ruta.exists() and not args.forzar:
				saltados += 1
				continue
			try:
				r = generar_uno(sonidos, receta, parametros_de(e, toma))
				if not e.get("bucle"):
					recortar_cola(r, np)
				guardar_con_margen(r, ruta, args.calidad, np)
				canales = "mono" if r.audio.ndim == 1 else "estéreo"
				print(f"[{i}/{total}] {ruta.name}: {r.duracion:.2f} s, {canales}")
				hechos += 1
			except Exception as ex:  # noqa: BLE001 - se informa y se sigue con los demás
				fallos.append((ruta.name, f"{type(ex).__name__}: {ex}"))
				print(f"[{i}/{total}] {ruta.name}: FALLO, {type(ex).__name__}: {ex}")

	print()
	print(f"Generados: {hechos}. Ya existían (sin --forzar): {saltados}. Fallos: {len(fallos)}. "
		  f"Tiempo: {time.time() - t0:.0f} s.")
	for nombre, motivo in fallos:
		print(f"  Fallo en {nombre}: {motivo}")
	return 1 if fallos else 0


if __name__ == "__main__":
	sys.exit(main())
