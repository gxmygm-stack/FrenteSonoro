"""Genera las voces grabadas de Frente Sonoro (radio, órdenes, gritos y mando) como hace Puerto Bravo.

Lee data/voces/frases.json y escribe data/voces/<idioma>/<voz>/<clave>.ogg: mono, 24 kHz, OGG Vorbis, sin silencios
al principio ni al final y con el pico a unos -3 dBFS. No se pone filtro de radio: eso lo hace el juego.

Uso (con un Python que tenga ptts, numpy y soundfile; por ejemplo el de Puerto Bravo):

	<python con ptts> herramientas/generar_voces.py --motor <carpeta del modelo Phonon> [--idioma es,en] [--solo clave,...] [--forzar] [--sapi]

La carpeta del modelo también puede venir en la variable de entorno FRENTE_MOTOR_VOZ. Es la carpeta con model.q8.gguf,
tokenizer.json y config.json, y dentro las voces: voces/*.safetensors (español) y voces_en/*.safetensors (inglés).
El modelo no se copia al juego: solo se usa para generar.

Otras opciones:
	--sapi        usa las voces SAPI de Windows en lugar de Phonon (también se usan solas si Phonon no puede funcionar).
	--comprobar   no genera nada: revisa que estén todos los clips, que se lean y que duren menos de 4 segundos.
	--salida      otra carpeta de salida (por defecto data/voces).
	--hilos       hilos del motor Phonon (por defecto, los que él elija).
	--narrador    genera la narración de las campañas en lugar de las frases (ver abajo).
	--campanas    carpeta de las campañas para --narrador (por defecto data/campanas).

Narración (--narrador): lee cada data/campanas/*.json («id», «prologo» y «epilogo» como {"es": ..., "en": ...}, y
«misiones», donde cada misión puede tener «narracion_inicio» y «narracion_fin») y escribe
data/voces/<idioma>/narrador/<clave>.ogg, con clave <id>_prologo, <id>_epilogo, <id>_<n>_inicio y <id>_<n>_fin (n es el
número de la misión, empezando en 1). Los textos largos se dicen frase a frase con la voz del narrador (apartado
«narrador» de frases.json) y se unen con pausas de 0,35 s. Estos clips no tienen límite de 4 segundos.

Todo es determinista: las mismas frases, voces y versión del motor dan los mismos archivos. Lo ya generado no se rehace
salvo que cambie su frase o su voz, o se pida --forzar. Si alguien ha puesto su propia grabación en .wav con el mismo
nombre, no se toca.

El modelo Phonon 40m es de Gradium y tiene licencia CC BY-NC 4.0: uso no comercial, citando a Gradium.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FRASES_JUEGO = RAIZ / "data" / "voces" / "frases.json"
FRASES = FRASES_JUEGO
SALIDA = RAIZ / "data" / "voces"
VERSION = 1                                     # si cambia la manera de generar, lo ya generado se rehace
SR_SAPI = 22050
PICO = 10 ** (-3 / 20)                          # -3 dBFS
DURACION_MAX = 3.8                              # segundos: el juego pide menos de 4
SEMILLAS = (7, 23, 51, 89, 131)
SEMILLAS_GRITO = (7, 23, 51, 89, 131, 177)
SEMILLAS_EXTRA = (211, 307, 401, 503, 601, 701, 809, 907)
TEMPERATURA = 0.3                               # la de serie del motor
TEMPERATURA_GRITO = 0.6                         # un poco más suelta: sale con más fuerza
CALIDAD_OGG = 0.5
ARG_PRUEBA = "--probar-motor"
CAMPANAS = RAIZ / "data" / "campanas"
PAUSA_NARRADOR = 0.35                           # segundos de silencio entre frase y frase de la narración
NARRADOR = "narrador"                           # carpeta y grupo de la narración


# --- Texto -------------------------------------------------------------------------------------------------------------

def para_decir(texto):
	"""El texto como conviene dárselo al motor: sin comillas ni signos raros (igual que en Puerto Bravo)."""
	t = texto.replace("«", "").replace("»", "").replace(";", ",").replace("...", ".").replace("…", ".")
	return " ".join(t.split())


def como_grito(texto):
	"""Los gritos, con los signos de exclamación doblados: el motor los dice con algo más de fuerza."""
	t = texto.strip()
	if t.endswith("?"):                                       # una pregunta gritada se queda como está
		return t
	if t.startswith("¡"):
		t = "¡" + t
	if t.endswith("!"):
		t = t + "!"
	else:
		t = t.rstrip(".") + "!!"
	return t


# --- Audio -------------------------------------------------------------------------------------------------------------

def recortar(pcm, sr):
	"""Quita el silencio del principio y del final (como _limpio de Puerto Bravo), con un umbral relativo al pico."""
	import numpy as np
	pcm = np.asarray(pcm, dtype=np.float32).reshape(-1)
	if not len(pcm):
		return pcm
	pico = float(np.abs(pcm).max())
	umbral = max(0.004, pico * 0.03)
	fuerte = np.where(np.abs(pcm) > umbral)[0]
	if len(fuerte):
		pcm = pcm[max(0, fuerte[0] - int(0.03 * sr)):min(len(pcm), fuerte[-1] + int(0.12 * sr))]
	return pcm


def acortar_pausas(pcm, sr, pausa_max=0.2):
	"""Deja en pausa_max segundos los silencios de dentro de la frase que sean más largos. Solo se usa cuando una frase
	corta no cabe en el límite de duración: el habla no se toca, solo se quitan trozos de silencio."""
	import numpy as np
	pcm = np.asarray(pcm, dtype=np.float32)
	tramo = int(0.02 * sr)
	if len(pcm) < tramo * 4:
		return pcm
	pico = float(np.abs(pcm).max())
	n = len(pcm) // tramo
	nivel = np.sqrt(np.mean(pcm[:n * tramo].reshape(n, tramo) ** 2, axis=1))
	callado = nivel < pico * 0.02
	dejar = int(pausa_max / 0.02)
	trozos = []
	i = 0
	while i < n:
		j = i
		while j < n and callado[j] == callado[i]:
			j += 1
		fin = j if not callado[i] else min(j, i + dejar)
		trozos.append(pcm[i * tramo:fin * tramo])
		i = j
	trozos.append(pcm[n * tramo:])
	return np.concatenate(trozos)


def acabado(pcm, sr, grito=False, limite=None):
	"""Recorte, fundidos cortos para que no chasquee, un poco de saturación suave en los gritos y pico a -3 dBFS.
	Con limite (segundos), si la frase no cabe se acortan sus pausas internas."""
	import numpy as np
	pcm = recortar(pcm, sr)
	if limite and len(pcm) / sr > limite:
		pcm = acortar_pausas(pcm, sr)
	pico = float(np.abs(pcm).max()) if len(pcm) else 0.0
	if pico <= 0:
		return pcm
	pcm = pcm / pico
	if grito:                                                   # más densidad: suena más fuerte con el mismo pico
		k = 2.2
		pcm = np.tanh(pcm * k) / np.tanh(k)
	n_in, n_out = min(len(pcm) // 4, int(0.005 * sr)), min(len(pcm) // 4, int(0.03 * sr))
	if n_in:
		pcm[:n_in] *= np.linspace(0.0, 1.0, n_in, dtype=np.float32)
	if n_out:
		pcm[-n_out:] *= np.linspace(1.0, 0.0, n_out, dtype=np.float32)
	pcm = pcm * (PICO / max(1e-9, float(np.abs(pcm).max())))
	return pcm.astype(np.float32)


def energia(pcm, sr):
	"""Lo «gritado» que suena una toma: el nivel medio que dio el motor (antes de normalizar) por su brillo."""
	import numpy as np
	p = recortar(pcm, sr)
	if not len(p):
		return 0.0
	rms = float(np.sqrt(np.mean(p.astype(np.float64) ** 2)))
	espectro = np.abs(np.fft.rfft(p))
	frecs = np.fft.rfftfreq(len(p), 1 / sr)
	centro = float((espectro * frecs).sum() / max(1e-9, espectro.sum()))
	return rms * (centro ** 0.5)


def escribir_ogg(ruta, pcm, sr):
	"""Guarda en OGG Vorbis a trozos (el codificador con todo de golpe gasta mucha pila) y sin dejar archivos a medias."""
	import soundfile as sf
	ruta = Path(ruta)
	ruta.parent.mkdir(parents=True, exist_ok=True)
	tmp = ruta.with_name(ruta.name + ".tmp")
	with sf.SoundFile(str(tmp), "w", samplerate=sr, channels=1, format="OGG", subtype="VORBIS") as f:
		try:
			f.compression_level = CALIDAD_OGG
		except Exception:
			pass
		for k in range(0, len(pcm), 8192):
			f.write(pcm[k:k + 8192])
	os.replace(tmp, ruta)


# --- Motores -----------------------------------------------------------------------------------------------------------

def crear_tts(ptts, carpeta, lang):
	"""El motor con la cuantización de 8 bits, como en Puerto Bravo: «q8» y, si una versión no la acepta, «q8_0»."""
	try:
		return ptts.TTS(str(carpeta), lang=lang, quant="q8")
	except ValueError as e:
		if "quantization" not in str(e):
			raise
		return ptts.TTS(str(carpeta), lang=lang, quant="q8_0")


def carpeta_voces(motor, idioma):
	return Path(motor) / ("voces" if idioma == "es" else "voces_" + idioma)


class Phonon:
	nombre = "phonon"

	def __init__(self, carpeta, hilos=None):
		import ptts
		self.ptts = ptts
		self.carpeta = Path(carpeta)
		self.hilos = hilos
		self._tts = {}
		self._voces = {}
		if hilos:
			ptts.set_num_threads(int(hilos))

	def descripcion(self):
		return f"Phonon (ptts {getattr(self.ptts, '__version__', '?')}, modelo de Gradium, CC BY-NC 4.0)"

	def voz_de(self, juego, idioma):
		return juego.get("phonon", {}).get(idioma)

	def firma(self, voz_motor, idioma):
		r = carpeta_voces(self.carpeta, idioma) / (voz_motor + ".safetensors")
		try:
			tam = r.stat().st_size
		except OSError:
			tam = 0
		return f"phonon:{getattr(self.ptts, '__version__', '?')}:{voz_motor}:{tam}"

	def _motor(self, idioma, voz):
		if idioma not in self._tts:
			self._tts[idioma] = crear_tts(self.ptts, self.carpeta, idioma)
			self._voces[idioma] = set()
		tts = self._tts[idioma]
		if voz not in self._voces[idioma]:
			ruta = carpeta_voces(self.carpeta, idioma) / (voz + ".safetensors")
			if not ruta.exists():
				raise FileNotFoundError(f"No está la voz {ruta}")
			tts.add_voice(voz, str(ruta))
			self._voces[idioma].add(voz)
		return tts

	def decir(self, idioma, voz, texto, grupo):
		"""Devuelve (audio, frecuencia). Varias semillas fijas: se queda con la primera que suena bien o, en los gritos,
		con la más enérgica de las que suenan bien."""
		tts = self._motor(idioma, voz)
		sr = tts.sample_rate
		grito = grupo == "grito"
		texto_motor = para_decir(como_grito(texto) if grito else texto)
		letras = len(para_decir(texto))
		tomas = []
		for semilla in (SEMILLAS_GRITO if grito else SEMILLAS):
			pcm = tts.synth(texto_motor, voice=voz, seed=semilla, temperature=TEMPERATURA_GRITO if grito else TEMPERATURA)
			dur = len(recortar(pcm, sr)) / sr
			ritmo = letras / max(0.1, dur)
			buena = 0.2 < dur <= DURACION_MAX and 5 <= ritmo <= 26
			tomas.append((buena, pcm, dur))
			if buena and not grito:
				return pcm, sr
		buenas = [t for t in tomas if t[0]]
		if grito and buenas:
			return max(buenas, key=lambda t: energia(t[1], sr))[1], sr
		cortas = [t for t in tomas if t[2] <= DURACION_MAX]
		if not cortas:                                          # frase larga que no cabe: más semillas, con calma
			for semilla in SEMILLAS_EXTRA:
				pcm = tts.synth(para_decir(texto), voice=voz, seed=semilla, temperature=TEMPERATURA)
				dur = len(recortar(pcm, sr)) / sr
				tomas.append((False, pcm, dur))
				if dur <= DURACION_MAX:
					return pcm, sr
			cortas = tomas
		return min(cortas, key=lambda t: t[2])[1], sr          # ninguna perfecta: la más corta que quepa

	def decir_frase_narrador(self, idioma, voz, frase):
		tts = self._motor(idioma, voz)
		sr = tts.sample_rate
		letras = len(para_decir(frase))
		tomas = []
		for semilla in SEMILLAS:
			pcm = tts.synth(para_decir(frase), voice=voz, seed=semilla, temperature=TEMPERATURA)
			dur = len(recortar(pcm, sr)) / sr
			ritmo = letras / max(0.1, dur)
			if 8 <= ritmo <= 20 and dur <= letras / 6 + 1.5:
				return pcm, sr
			tomas.append((abs(ritmo - 14), pcm))
		return min(tomas, key=lambda t: t[0])[1], sr


def partir_frases(texto, largo_max=200):
	"""Parte un texto largo en frases (por . ! ? …) y, si alguna es muy larga, por comas o puntos y coma."""
	import re
	t = " ".join(texto.split())
	trozos = [x.strip() for x in re.split(r"(?<=[.!?…»])\s+", t) if x.strip()]
	out = []
	for tr in trozos:
		while len(tr) > largo_max:
			corte = max(tr.rfind(c, 0, largo_max) for c in (",", ";", ":"))
			if corte < 40:
				corte = tr.rfind(" ", 0, largo_max)
			if corte < 1:
				break
			out.append(tr[:corte + 1].strip())
			tr = tr[corte + 1:].strip()
		if tr:
			out.append(tr)
	return out


def unir(trozos, sr):
	"""Junta los trozos de una narración, cada uno sin sus silencios, con una pausa fija entre ellos."""
	import numpy as np
	pausa = np.zeros(int(PAUSA_NARRADOR * sr), dtype=np.float32)
	partes = []
	for i, p in enumerate(trozos):
		if i:
			partes.append(pausa)
		partes.append(recortar(p, sr))
	return np.concatenate(partes) if partes else np.zeros(0, np.float32)


def decir_narracion(motor, idioma, voz, texto):
	"""Una narración larga, frase a frase. Cada frase, con semillas fijas: la primera que salga a un ritmo tranquilo
	y sin cortes; si ninguna, la de ritmo más cercano al normal."""
	trozos = []
	sr = None
	for frase in partir_frases(texto):
		pcm, sr = motor.decir_frase_narrador(idioma, voz, frase)
		trozos.append(pcm)
	return unir(trozos, sr or 24000), (sr or 24000)


class Sapi:
	"""Voces SAPI de Windows: el plan B. Se reparten las voces instaladas del idioma entre los juegos de voces, con
	el tono y la velocidad algo cambiados para que no suenen iguales."""
	nombre = "sapi"
	LCID = {"es": ("c0a", "40a", "80a", "540a", "2c0a", "1c0a"), "en": ("409", "809", "c09", "1009")}
	AJUSTE = {                                                 # (tono, velocidad) por juego de voces
		"aliado_1": (0, 1), "aliado_2": (2, 1), "aliado_3": (5, 2),
		"eje_1": (-8, 0), "eje_2": (-5, 1), "eje_3": (-3, 0), "mando": (-4, -1), "narrador": (-6, -1),
	}

	def __init__(self):
		import win32com.client
		self.win32 = win32com.client
		self.sp = win32com.client.Dispatch("SAPI.SpVoice")
		todas = list(self.sp.GetVoices())                     # las «Online» piden internet y fallan sin red: fuera
		self.lista = [v for v in todas if "online" not in v.GetDescription().lower()] or todas

	def descripcion(self):
		return "SAPI de Windows"

	def _de_idioma(self, idioma):
		pref = self.LCID.get(idioma, ())
		out = []
		for v in self.lista:
			try:
				lengua = str(v.GetAttribute("Language")).lower()
			except Exception:
				lengua = ""
			if any(x in pref for x in lengua.split(";")):
				out.append(v)
		return out or self.lista

	def voz_de(self, juego, idioma, clave_juego=None):
		voces = self._de_idioma(idioma)
		claves = list(self.AJUSTE)
		i = claves.index(clave_juego) if clave_juego in claves else 0
		return voces[i % len(voces)].GetDescription()

	def firma(self, voz_motor, idioma):
		return f"sapi:{voz_motor}"

	def decir_frase_narrador(self, idioma, voz, frase):
		return self.decir(idioma, voz, frase, "mando", NARRADOR)

	def decir(self, idioma, voz, texto, grupo, clave_juego=None):
		import numpy as np
		import soundfile as sf
		import tempfile
		token = next((v for v in self.lista if v.GetDescription() == voz), self.lista[0])
		tono, vel = self.AJUSTE.get(clave_juego, (0, 0))
		if grupo == "grito":
			vel += 2
			tono += 2
		elif grupo == "mando":
			vel -= 1
		xml = f'<pitch absmiddle="{tono}"><rate absspeed="{vel}"><volume level="100">{para_decir(texto)}</volume></rate></pitch>'
		fd, tmp = tempfile.mkstemp(suffix=".wav")
		os.close(fd)
		try:
			flujo = self.win32.Dispatch("SAPI.SpFileStream")
			formato = self.win32.Dispatch("SAPI.SpAudioFormat")
			formato.Type = 22                                    # SAFT22kHz16BitMono
			flujo.Format = formato
			flujo.Open(tmp, 3, False)                            # SSFMCreateForWrite
			antes = self.sp.AudioOutputStream
			self.sp.Voice = token
			self.sp.AudioOutputStream = flujo
			try:
				self.sp.Speak(xml, 8)                             # SVSFIsXML
			finally:
				flujo.Close()
				self.sp.AudioOutputStream = antes
			pcm, sr = sf.read(tmp, dtype="float32", always_2d=False)
			if getattr(pcm, "ndim", 1) > 1:
				pcm = pcm.mean(axis=1)
			return np.asarray(pcm, np.float32), sr
		finally:
			try:
				os.remove(tmp)
			except OSError:
				pass


def probar_phonon(motor):
	"""Prueba Phonon en un proceso aparte: el motor es código nativo y, si el procesador no le vale, puede cerrar el
	proceso de golpe sin un error que se pueda atrapar. Devuelve (vale, motivo)."""
	try:
		r = subprocess.run([sys.executable, str(Path(__file__).resolve()), ARG_PRUEBA, str(motor)],
				capture_output=True, text=True, timeout=300)
	except Exception as e:
		return False, f"no se pudo lanzar la prueba: {e}"
	if r.returncode == 0:
		return True, ""
	motivo = (r.stderr or r.stdout or "").strip().splitlines()
	return False, f"código {r.returncode}" + (f": {motivo[-1]}" if motivo else "")


def prueba_en_este_proceso(motor):
	try:
		import ctypes
		ctypes.windll.kernel32.SetErrorMode(0x8003)            # sin cuadros de error de Windows si se cae
	except Exception:
		pass
	try:
		import ptts
		tts = crear_tts(ptts, motor, "es")
		voces = sorted(n for n in os.listdir(carpeta_voces(motor, "es")) if n.endswith(".safetensors"))
		voz = voces[0][:-len(".safetensors")]
		tts.add_voice(voz, str(carpeta_voces(motor, "es") / voces[0]))
		pcm = tts.synth("Hola.", voice=voz, seed=7)
		return 0 if len(pcm) > 1000 else 11
	except BaseException as e:
		print(f"{type(e).__name__}: {e}", file=sys.stderr)
		return 10


# --- Generación --------------------------------------------------------------------------------------------------------

def cargar_frases():
	"""frases.json del juego; con --mod, las frases del mod (<mod>/voces/frases.json) con las voces y el narrador del juego
	si el mod no define las suyas."""
	with open(FRASES_JUEGO, encoding="utf-8") as f:
		base = json.load(f)
	if FRASES == FRASES_JUEGO:
		return base
	try:
		with open(FRASES, encoding="utf-8") as f:
			mod = json.load(f)
	except FileNotFoundError:
		mod = {"frases": {}}
	for k in ("voces", "narrador"):
		mod.setdefault(k, base.get(k))
	return mod


def leer_indice(carpeta):
	try:
		with open(carpeta / "generado.json", encoding="utf-8") as f:
			d = json.load(f)
		return d if isinstance(d, dict) else {}
	except (OSError, ValueError):
		return {}


def guardar_indice(carpeta, indice):
	carpeta.mkdir(parents=True, exist_ok=True)
	tmp = carpeta / "generado.json.tmp"
	with open(tmp, "w", encoding="utf-8") as f:
		json.dump(indice, f, ensure_ascii=False, indent="\t", sort_keys=True)
	os.replace(tmp, carpeta / "generado.json")


def huella(motor_firma, texto, grupo):
	return hashlib.sha1(f"{VERSION}|{motor_firma}|{grupo}|{texto}".encode("utf-8")).hexdigest()[:16]


def generar(motor, datos, idioma, salida, solo, forzar):
	"""Genera un idioma entero. Devuelve (hechos, saltados, fallos)."""
	carpeta = salida / idioma
	indice = leer_indice(carpeta)
	indice.setdefault("archivos", {})
	indice["motor"] = motor.descripcion()
	indice.setdefault("voces", {})
	hechos = saltados = 0
	fallos = []
	frases = datos["frases"]
	claves = [c for c in frases if not solo or c in solo]
	t0 = time.time()
	for nombre_juego, juego in datos["voces"].items():
		if isinstance(motor, Sapi):
			voz = motor.voz_de(juego, idioma, nombre_juego)
		else:
			voz = motor.voz_de(juego, idioma)
		if not voz:
			fallos.append(f"{idioma}/{nombre_juego}: no tiene voz para este idioma en frases.json")
			continue
		indice["voces"][nombre_juego] = {"motor": motor.nombre, "voz": voz}
		firma = motor.firma(voz, idioma)
		for clave in claves:
			fr = frases[clave]
			texto = fr.get(idioma)
			if not texto:
				fallos.append(f"{idioma}/{clave}: sin texto en este idioma")
				continue
			ruta = carpeta / nombre_juego / f"{clave}.ogg"
			rel = f"{nombre_juego}/{clave}"
			h = huella(firma, texto, fr.get("grupo", "radio"))
			if (carpeta / nombre_juego / f"{clave}.wav").exists() and not forzar:
				saltados += 1                                  # una grabación propia en .wav: no se toca
				continue
			if ruta.exists() and not forzar and indice["archivos"].get(rel, h) == h:
				saltados += 1
				continue
			try:
				if isinstance(motor, Sapi):
					pcm, sr = motor.decir(idioma, voz, texto, fr.get("grupo"), nombre_juego)
				else:
					pcm, sr = motor.decir(idioma, voz, texto, fr.get("grupo"))
				pcm = acabado(pcm, sr, grito=fr.get("grupo") == "grito", limite=DURACION_MAX)
				escribir_ogg(ruta, pcm, sr)
				indice["archivos"][rel] = h
				hechos += 1
				print(f"  {idioma}/{rel}.ogg  {len(pcm) / sr:.2f} s", flush=True)
			except Exception as e:
				fallos.append(f"{idioma}/{rel}: {type(e).__name__}: {e}")
		guardar_indice(carpeta, indice)
	print(f"{idioma}: {hechos} generados, {saltados} ya estaban, {len(fallos)} fallos, {time.time() - t0:.0f} s", flush=True)
	return hechos, saltados, fallos


def comprobar(datos, idioma, salida):
	"""Revisa que cada (voz, frase) tenga su clip, que se lea, que sea mono y dure menos de 4 s. Devuelve los problemas."""
	import soundfile as sf
	problemas = []
	n = 0
	total_bytes = 0
	for nombre_juego in datos["voces"]:
		for clave in datos["frases"]:
			base = salida / idioma / nombre_juego / clave
			ruta = next((base.with_suffix(ext) for ext in (".ogg", ".wav") if base.with_suffix(ext).exists()), None)
			if ruta is None:
				problemas.append(f"falta {idioma}/{nombre_juego}/{clave}.ogg")
				continue
			try:
				pcm, sr = sf.read(str(ruta), dtype="float32", always_2d=True)
			except Exception as e:
				problemas.append(f"no se lee {ruta.name} de {nombre_juego}: {e}")
				continue
			dur = len(pcm) / sr
			if pcm.shape[1] != 1:
				problemas.append(f"{idioma}/{nombre_juego}/{ruta.name}: no es mono")
			if not 0.15 < dur < 4.0:
				problemas.append(f"{idioma}/{nombre_juego}/{ruta.name}: dura {dur:.2f} s")
			n += 1
			total_bytes += ruta.stat().st_size
	print(f"Comprobación {idioma}: {n} clips correctos de {len(datos['voces']) * len(datos['frases'])}, "
		f"{total_bytes / 1048576:.2f} MB, {len(problemas)} problemas", flush=True)
	return problemas


def cargar_campanas(carpeta):
	"""Las narraciones de las campañas: [(clave, {"es": ..., "en": ...})], en orden de archivo y de misión."""
	out = []
	for ruta in sorted(Path(carpeta).glob("*.json")):
		try:
			with open(ruta, encoding="utf-8") as f:
				c = json.load(f)
		except (OSError, ValueError) as e:
			print(f"No se puede leer {ruta.name}: {e}", file=sys.stderr)
			continue
		cid = c.get("id") if isinstance(c, dict) else None
		if not cid:
			print(f"{ruta.name} no tiene «id»: se salta", file=sys.stderr)
			continue
		for campo in ("prologo", "epilogo"):
			if isinstance(c.get(campo), dict):
				out.append((f"{cid}_{campo}", c[campo]))
		for n, m in enumerate(c.get("misiones") or [], 1):
			if not isinstance(m, dict):
				continue
			for campo, sufijo in (("narracion_inicio", "inicio"), ("narracion_fin", "fin")):
				if isinstance(m.get(campo), dict):
					out.append((f"{cid}_{n}_{sufijo}", m[campo]))
	return out


def voz_narrador(motor, datos, idioma):
	if isinstance(motor, Sapi):
		return motor.voz_de({}, idioma, NARRADOR)
	return (datos.get(NARRADOR) or {}).get("phonon", {}).get(idioma)


def generar_narracion(motor, datos, idioma, salida, campanas, solo, forzar):
	"""Genera la narración de un idioma. Devuelve la lista de fallos."""
	carpeta = salida / idioma
	indice = leer_indice(carpeta)
	indice.setdefault("archivos", {})
	indice.setdefault("voces", {})
	voz = voz_narrador(motor, datos, idioma)
	if not voz:
		return [f"{idioma}: no hay voz de narrador para este idioma en frases.json"]
	indice["voces"][NARRADOR] = {"motor": motor.nombre, "voz": voz}
	firma = motor.firma(voz, idioma)
	fallos = []
	hechos = saltados = 0
	t0 = time.time()
	for clave, textos in campanas:
		if solo and clave not in solo:
			continue
		texto = textos.get(idioma)
		if not texto:
			continue
		ruta = carpeta / NARRADOR / f"{clave}.ogg"
		rel = f"{NARRADOR}/{clave}"
		h = huella(firma, texto, NARRADOR)
		if (carpeta / NARRADOR / f"{clave}.wav").exists() and not forzar:
			saltados += 1
			continue
		# Varios procesos pueden repartirse la narración (--solo): el índice se relee del disco antes de cada archivo.
		indice["archivos"].update({k: v for k, v in leer_indice(carpeta).get("archivos", {}).items() if k not in indice["archivos"]})
		if ruta.exists() and not forzar and indice["archivos"].get(rel) == h:
			saltados += 1
			continue
		try:
			pcm, sr = decir_narracion(motor, idioma, voz, texto)
			pcm = acabado(pcm, sr)
			escribir_ogg(ruta, pcm, sr)
			indice["archivos"][rel] = h
			en_disco = leer_indice(carpeta)
			en_disco.setdefault("archivos", {}).update(indice["archivos"])
			indice["archivos"] = en_disco["archivos"]
			guardar_indice(carpeta, indice)

			hechos += 1
			print(f"  {idioma}/{rel}.ogg  {len(pcm) / sr:.1f} s", flush=True)
		except Exception as e:
			fallos.append(f"{idioma}/{rel}: {type(e).__name__}: {e}")
	guardar_indice(carpeta, indice)
	print(f"{idioma} narración: {hechos} generadas, {saltados} ya estaban, {len(fallos)} fallos, {time.time() - t0:.0f} s", flush=True)
	return fallos


def comprobar_narracion(campanas, idioma, salida):
	"""Cada narración con texto en este idioma tiene su clip, se lee y es mono. Sin límite de duración."""
	import soundfile as sf
	problemas = []
	n = total = 0
	segundos = 0.0
	for clave, textos in campanas:
		if not textos.get(idioma):
			continue
		total += 1
		base = salida / idioma / NARRADOR / clave
		ruta = next((base.with_suffix(ext) for ext in (".ogg", ".wav") if base.with_suffix(ext).exists()), None)
		if ruta is None:
			problemas.append(f"falta {idioma}/{NARRADOR}/{clave}.ogg")
			continue
		try:
			info = sf.info(str(ruta))
			pcm, sr = sf.read(str(ruta), dtype="float32", always_2d=True)
		except Exception as e:
			problemas.append(f"no se lee {idioma}/{NARRADOR}/{ruta.name}: {e}")
			continue
		if pcm.shape[1] != 1:
			problemas.append(f"{idioma}/{NARRADOR}/{ruta.name}: no es mono")
		if len(pcm) / sr < 0.3:
			problemas.append(f"{idioma}/{NARRADOR}/{ruta.name}: está casi vacío")
		segundos += info.duration
		n += 1
	print(f"Comprobación narración {idioma}: {n} clips correctos de {total}, {segundos / 60:.1f} min, {len(problemas)} problemas", flush=True)
	return problemas


def principal(argv=None):
	if argv is None:
		argv = sys.argv[1:]
	if argv[:1] == [ARG_PRUEBA]:
		return prueba_en_este_proceso(Path(argv[1]))
	ap = argparse.ArgumentParser(description="Genera las voces de Frente Sonoro.")
	ap.add_argument("--motor", default=os.environ.get("FRENTE_MOTOR_VOZ"), help="carpeta del modelo Phonon (o variable FRENTE_MOTOR_VOZ)")
	ap.add_argument("--idioma", default="es", help="idiomas separados por comas: es,en")
	ap.add_argument("--solo", default="", help="solo estas claves de frase, separadas por comas")
	ap.add_argument("--forzar", action="store_true", help="rehace también lo que ya está")
	ap.add_argument("--sapi", action="store_true", help="usa las voces SAPI de Windows en lugar de Phonon")
	ap.add_argument("--comprobar", action="store_true", help="no genera: solo revisa los clips")
	ap.add_argument("--salida", default=str(SALIDA), help="carpeta de salida (por defecto data/voces)")
	ap.add_argument("--hilos", type=int, default=None, help="hilos del motor Phonon")
	ap.add_argument("--narrador", action="store_true", help="genera (o comprueba) la narración de las campañas")
	ap.add_argument("--campanas", default=str(CAMPANAS), help="carpeta de las campañas (por defecto data/campanas)")
	ap.add_argument("--mod", help="carpeta de un mod: frases de <mod>/voces/frases.json, campañas de <mod>/campanas y salida en <mod>/voces")
	a = ap.parse_args(argv)
	global FRASES
	if a.mod:
		FRASES = Path(a.mod) / "voces" / "frases.json"
		a.salida = str(Path(a.mod) / "voces")
		a.campanas = str(Path(a.mod) / "campanas")


	datos = cargar_frases()
	idiomas = [x.strip() for x in a.idioma.split(",") if x.strip()]
	solo = {x.strip() for x in a.solo.split(",") if x.strip()}
	campanas = cargar_campanas(a.campanas) if a.narrador else []
	if a.narrador and not campanas:
		print(f"No hay campañas con narración en {a.campanas}.", file=sys.stderr)
		return 2
	desconocidas = solo - (set(c for c, _ in campanas) if a.narrador else set(datos["frases"]))
	if desconocidas:
		print("Claves que no están en frases.json: " + ", ".join(sorted(desconocidas)), file=sys.stderr)
		return 2
	salida = Path(a.salida)

	if a.comprobar:
		if a.narrador:
			problemas = [p for i in idiomas for p in comprobar_narracion(campanas, i, salida)]
		else:
			problemas = [p for i in idiomas for p in comprobar(datos, i, salida)]
		for p in problemas:
			print("  " + p)
		return 1 if problemas else 0

	motor = None
	if not a.sapi:
		if not a.motor:
			print("Falta la carpeta del modelo Phonon: --motor <carpeta> o la variable FRENTE_MOTOR_VOZ. Se usará SAPI.", file=sys.stderr)
		elif not (Path(a.motor) / "config.json").exists():
			print(f"En {a.motor} no está el modelo Phonon (config.json). Se usará SAPI.", file=sys.stderr)
		else:
			vale, motivo = probar_phonon(a.motor)
			if vale:
				motor = Phonon(a.motor, a.hilos)
			else:
				print(f"Phonon no funciona en este equipo ({motivo}). Se usará SAPI.", file=sys.stderr)
	if motor is None:
		motor = Sapi()
	print(f"Motor de voz: {motor.descripcion()}", flush=True)

	todos_fallos = []
	for idioma in idiomas:
		if isinstance(motor, Phonon) and not carpeta_voces(motor.carpeta, idioma).is_dir():
			todos_fallos.append(f"{idioma}: el modelo no trae voces para este idioma ({carpeta_voces(motor.carpeta, idioma)})")
			continue
		if a.narrador:
			todos_fallos += generar_narracion(motor, datos, idioma, salida, campanas, solo, a.forzar)
			if not solo:
				todos_fallos += comprobar_narracion(campanas, idioma, salida)
			continue
		_, _, fallos = generar(motor, datos, idioma, salida, solo, a.forzar)
		todos_fallos += fallos
		if not solo:
			todos_fallos += comprobar(datos, idioma, salida)
	for f in todos_fallos:
		print("  " + f, file=sys.stderr)
	return 1 if todos_fallos else 0


if __name__ == "__main__":
	sys.exit(principal())
