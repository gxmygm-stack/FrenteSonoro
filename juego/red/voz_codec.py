"""Códecs del chat de voz: Opus (si hay una DLL de libopus) e IMA-ADPCM en numpy (siempre).

- Opus se carga con ctypes. Se busca, por orden, en terceros/opus/ (opus.dll o libopus-0.dll) y en la carpeta de pygame,
  que ya trae libopus-0.dll (pygame-ce la usa para los .opus). No hace falta instalar nada.
- Voz a 16 000 Hz, mono, tramas de 20 ms (320 muestras), modo VoIP, unos 20 kbit/s: lo que recomiendan el RFC 7587 y
  la guía de ajustes de Xiph para voz de banda ancha.
- Si falta Opus, IMA-ADPCM: 4 bits por muestra (64 kbit/s). Basta para una red local y no depende de nada.
- Cada paquete dice su códec; quien no tenga Opus no puede oír a quien hable con Opus (lo anota el registro).
"""
from __future__ import annotations

import ctypes
import os
import sys

import numpy as np

from ..nucleo import registro, rutas

log = registro.log("voz_codec")
SR_VOZ = 16000
MUESTRAS_TRAMA = 320                 # 20 ms
OPUS_APPLICATION_VOIP = 2048
OPUS_SET_BITRATE_REQUEST = 4002
OPUS_SET_INBAND_FEC_REQUEST = 4012
OPUS_SET_PACKET_LOSS_PERC_REQUEST = 4014

_opus = {"lib": None, "probado": False}


def _rutas_opus() -> list[str]:
	cands = []
	for nombre in ("opus.dll", "libopus-0.dll", "libopus.dll"):
		cands.append(str(rutas.terceros() / "opus" / nombre))
	if getattr(sys, "frozen", False):
		b = os.path.dirname(os.path.abspath(sys.executable))
		cands += [os.path.join(b, "lib", "pygame", "libopus-0.dll"), os.path.join(b, "lib", "libopus-0.dll")]
	try:
		import pygame
		cands.append(os.path.join(os.path.dirname(pygame.__file__), "libopus-0.dll"))
	except Exception:
		pass
	return [c for c in cands if os.path.exists(c)]


def libopus():
	"""La biblioteca de Opus con sus firmas, o None."""
	if _opus["probado"]:
		return _opus["lib"]
	_opus["probado"] = True
	for ruta in _rutas_opus():
		try:
			lib = ctypes.CDLL(ruta)
			vp, ci, i32 = ctypes.c_void_p, ctypes.c_int, ctypes.c_int32
			lib.opus_encoder_create.restype = vp
			lib.opus_encoder_create.argtypes = [i32, ci, ci, ctypes.POINTER(ci)]
			lib.opus_encode.restype = i32
			lib.opus_encode.argtypes = [vp, ctypes.POINTER(ctypes.c_int16), ci, ctypes.c_char_p, i32]
			lib.opus_encoder_ctl.restype = ci
			lib.opus_encoder_destroy.argtypes = [vp]
			lib.opus_decoder_create.restype = vp
			lib.opus_decoder_create.argtypes = [i32, ci, ctypes.POINTER(ci)]
			lib.opus_decode.restype = ci
			lib.opus_decode.argtypes = [vp, ctypes.c_char_p, i32, ctypes.POINTER(ctypes.c_int16), ci, ci]
			lib.opus_decoder_destroy.argtypes = [vp]
			lib.opus_get_version_string.restype = ctypes.c_char_p
			log.info("Opus para el chat de voz: %s (%s)", lib.opus_get_version_string().decode("ascii", "replace"), ruta)
			_opus["lib"] = lib
			return lib
		except (OSError, AttributeError):
			log.info("No se pudo cargar Opus de %s", ruta, exc_info=True)
	log.info("Sin Opus: el chat de voz usará IMA-ADPCM")
	return None


def disponibles() -> list[str]:
	return (["opus"] if libopus() is not None else []) + ["adpcm"]


# ====================================================================== Opus
class CodificadorOpus:
	nombre = "opus"

	def __init__(self, kbps: int = 20):
		lib = libopus()
		if lib is None:
			raise OSError("Opus no disponible")
		self.lib = lib
		err = ctypes.c_int(0)
		self.h = lib.opus_encoder_create(SR_VOZ, 1, OPUS_APPLICATION_VOIP, ctypes.byref(err))
		if not self.h or err.value != 0:
			raise OSError(f"opus_encoder_create: {err.value}")
		lib.opus_encoder_ctl(ctypes.c_void_p(self.h), ctypes.c_int(OPUS_SET_BITRATE_REQUEST), ctypes.c_int(int(kbps) * 1000))
		lib.opus_encoder_ctl(ctypes.c_void_p(self.h), ctypes.c_int(OPUS_SET_INBAND_FEC_REQUEST), ctypes.c_int(1))
		lib.opus_encoder_ctl(ctypes.c_void_p(self.h), ctypes.c_int(OPUS_SET_PACKET_LOSS_PERC_REQUEST), ctypes.c_int(5))
		self._buf = ctypes.create_string_buffer(1276)

	def codificar(self, trama: np.ndarray) -> bytes:
		x = np.ascontiguousarray(trama[:MUESTRAS_TRAMA].astype(np.int16))
		if len(x) < MUESTRAS_TRAMA:
			x = np.concatenate([x, np.zeros(MUESTRAS_TRAMA - len(x), np.int16)])
		n = self.lib.opus_encode(self.h, x.ctypes.data_as(ctypes.POINTER(ctypes.c_int16)), MUESTRAS_TRAMA, self._buf, len(self._buf))
		if n < 0:
			raise ValueError(f"opus_encode: {n}")
		return self._buf.raw[:n]

	def __del__(self):
		try:
			if getattr(self, "h", None):
				self.lib.opus_encoder_destroy(self.h)
				self.h = None
		except Exception:
			pass


class DecodificadorOpus:
	nombre = "opus"

	def __init__(self):
		lib = libopus()
		if lib is None:
			raise OSError("Opus no disponible")
		self.lib = lib
		err = ctypes.c_int(0)
		self.h = lib.opus_decoder_create(SR_VOZ, 1, ctypes.byref(err))
		if not self.h or err.value != 0:
			raise OSError(f"opus_decoder_create: {err.value}")
		self._pcm = (ctypes.c_int16 * (MUESTRAS_TRAMA * 6))()

	def decodificar(self, datos: bytes | None) -> np.ndarray:
		"""Una trama; con None, la ocultación de pérdidas de Opus inventa 20 ms parecidos a los anteriores."""
		if datos:
			n = self.lib.opus_decode(self.h, datos, len(datos), self._pcm, MUESTRAS_TRAMA * 6, 0)
		else:
			n = self.lib.opus_decode(self.h, None, 0, self._pcm, MUESTRAS_TRAMA, 0)
		if n < 0:
			return np.zeros(MUESTRAS_TRAMA, np.int16)
		return np.frombuffer(self._pcm, dtype=np.int16, count=n).copy()

	def __del__(self):
		try:
			if getattr(self, "h", None):
				self.lib.opus_decoder_destroy(self.h)
				self.h = None
		except Exception:
			pass


# ====================================================================== IMA-ADPCM
_PASOS = np.array([7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143,
				   157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411,
				   1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493,
				   10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]).tolist()
_INDICE = [-1, -1, -1, -1, 2, 4, 6, 8, -1, -1, -1, -1, 2, 4, 6, 8]


class CodificadorADPCM:
	"""IMA-ADPCM con cabecera propia por trama (muestra inicial e índice), así cada paquete se decodifica solo."""
	nombre = "adpcm"

	def __init__(self, kbps: int = 0):
		self.pred = 0
		self.ind = 0

	def codificar(self, trama: np.ndarray) -> bytes:
		x = trama[:MUESTRAS_TRAMA].astype(np.int32).tolist()
		pred, ind = self.pred, self.ind
		cab = int(pred).to_bytes(2, "little", signed=True) + bytes([ind])
		nibbles = []
		for s in x:
			paso = _PASOS[ind]
			dif = s - pred
			n = 0
			if dif < 0:
				n = 8
				dif = -dif
			delta = paso >> 3
			if dif >= paso:
				n |= 4
				dif -= paso
				delta += paso
			paso >>= 1
			if dif >= paso:
				n |= 2
				dif -= paso
				delta += paso
			paso >>= 1
			if dif >= paso:
				n |= 1
				delta += paso
			pred = pred - delta if n & 8 else pred + delta
			pred = -32768 if pred < -32768 else 32767 if pred > 32767 else pred
			ind += _INDICE[n]
			ind = 0 if ind < 0 else 88 if ind > 88 else ind
			nibbles.append(n)
		if len(nibbles) % 2:
			nibbles.append(0)
		self.pred, self.ind = pred, ind
		cuerpo = bytes((nibbles[i] | (nibbles[i + 1] << 4)) for i in range(0, len(nibbles), 2))
		return cab + cuerpo


class DecodificadorADPCM:
	nombre = "adpcm"

	def __init__(self):
		self._ultima = np.zeros(MUESTRAS_TRAMA, np.int16)

	def decodificar(self, datos: bytes | None) -> np.ndarray:
		if not datos or len(datos) < 4:
			self._ultima = (self._ultima.astype(np.float32) * 0.5).astype(np.int16)    # pérdida: eco que se apaga
			return self._ultima.copy()
		pred = int.from_bytes(datos[0:2], "little", signed=True)
		ind = min(88, max(0, datos[2]))
		out = []
		for b in datos[3:]:
			for n in (b & 0x0F, b >> 4):
				paso = _PASOS[ind]
				delta = paso >> 3
				if n & 4:
					delta += paso
				if n & 2:
					delta += paso >> 1
				if n & 1:
					delta += paso >> 2
				pred = pred - delta if n & 8 else pred + delta
				pred = -32768 if pred < -32768 else 32767 if pred > 32767 else pred
				ind += _INDICE[n]
				ind = 0 if ind < 0 else 88 if ind > 88 else ind
				out.append(pred)
		r = np.array(out[:MUESTRAS_TRAMA], dtype=np.int16)
		self._ultima = r
		return r


def codificador(preferido: str = "auto", kbps: int = 20):
	if preferido in ("auto", "opus") and libopus() is not None:
		try:
			return CodificadorOpus(kbps)
		except OSError:
			log.warning("No se pudo crear el codificador Opus", exc_info=True)
	return CodificadorADPCM()


def decodificador(nombre: str):
	"""Un decodificador para ese códec, o None si no se puede."""
	if nombre == "opus":
		try:
			return DecodificadorOpus()
		except OSError:
			return None
	if nombre == "adpcm":
		return DecodificadorADPCM()
	return None
