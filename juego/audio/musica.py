"""Música por circunstancia: menú, carga, briefing, entrenamiento, combate (calma, tensión, intenso), aire, mar,
victoria, derrota, créditos y generador.

Cada circunstancia es una carpeta de data/musica con los archivos que quieras (ogg, mp3, wav, flac). Se elige uno al
azar, suena en bucle (salvo victoria y derrota) y al cambiar de circunstancia se funde con el siguiente. Se toca con
pygame.mixer.music, aparte del motor 3D, para no gastar fuentes de OpenAL.
"""
from __future__ import annotations

import random
import time

from ..nucleo import registro, rutas

log = registro.log("musica")
CIRCUNSTANCIAS = ("menu", "carga", "briefing", "entrenamiento", "combate_calma", "combate_tension", "combate_intenso", "aire", "mar",
				  "victoria", "derrota", "creditos", "generador", "sigilo")
SIN_BUCLE = ("victoria", "derrota")
SUSTITUTA = {"sigilo": "combate_calma"}          # si una circunstancia no tiene pistas, suena la de esta
EXT = (".ogg", ".mp3", ".wav", ".flac")


class Musica:
	def __init__(self, activa: bool = True, volumen: float = 0.45, nula: bool = False):
		self.activa = activa
		self.volumen = volumen
		self.actual = ""
		self.archivo = ""
		self.nula = nula
		self._t_cambio = 0.0
		self._pendiente = None
		self.pg = None
		if not nula:
			try:
				import pygame
				if not pygame.mixer.get_init():
					pygame.mixer.init(44100, -16, 2, 2048)
				self.pg = pygame
			except Exception:
				log.warning("Sin música: no arranca pygame.mixer", exc_info=True)

	def archivos(self, circ: str) -> list:
		"""Las pistas de una circunstancia: las de serie y las de los mods activos (o solo las de los mods si alguno
		dice «"musica": "sustituir"» en su ficha y trae pistas para ella). En una partida de otra época (self.era,
		por ejemplo «vietnam»), si existe la carpeta <circunstancia>_<época> suenan sus pistas."""
		from ..nucleo import mods
		era = getattr(self, "era", "")
		if era and not circ.endswith("_" + era):
			propias = self.archivos(f"{circ}_{era}")
			if propias and era != "segunda_guerra":
				return propias                       # otra época: su música sustituye a la de siempre
			if propias:
				self.era = ""
				try:
					return propias + self.archivos(circ)   # Segunda Guerra Mundial: se suma a la de serie
				finally:
					self.era = era

		d = rutas.musica() / circ

		serie = sorted(p for p in d.iterdir() if p.suffix.lower() in EXT) if d.is_dir() else []
		extra, sustituir = [], False
		for m in mods.activos():
			dm = m["ruta"] / "musica" / circ
			if dm.is_dir():
				pistas = sorted(p for p in dm.iterdir() if p.suffix.lower() in EXT)
				extra += pistas
				sustituir = sustituir or (bool(pistas) and m.get("musica") == "sustituir")
		return extra if sustituir else serie + extra


	def poner(self, circ: str, forzar: bool = False) -> None:
		"""Cambia de circunstancia. Los cambios muy seguidos se agrupan para no saltar de pista en pista."""
		if circ == self.actual and not forzar:
			return
		ahora = time.monotonic()
		if not forzar and ahora - self._t_cambio < 8 and circ.startswith("combate") and self.actual.startswith("combate"):
			self._pendiente = circ
			return
		self._pendiente = None
		self.actual = circ
		self._t_cambio = ahora
		if self.pg is None or not self.activa:
			return
		lista = self.archivos(circ) or self.archivos(SUSTITUTA.get(circ, ""))
		if not lista:
			self.pg.mixer.music.fadeout(1200)
			self.archivo = ""
			return
		archivo = random.choice(lista)
		try:
			self.pg.mixer.music.fadeout(900)
			self.pg.mixer.music.load(str(archivo))
			self.pg.mixer.music.set_volume(self.volumen)
			self.pg.mixer.music.play(0 if circ in SIN_BUCLE else -1, fade_ms=1500)
			self.archivo = archivo.name
		except Exception:
			log.warning("No se pudo tocar %s", archivo, exc_info=True)

	def actualizar(self) -> None:
		if self._pendiente and time.monotonic() - self._t_cambio >= 8:
			self.poner(self._pendiente)

	def poner_volumen(self, v: float) -> None:
		self.volumen = max(0.0, min(1.0, v))
		if self.pg is not None:
			self.pg.mixer.music.set_volume(self.volumen)

	def alternar(self) -> bool:
		self.activa = not self.activa
		if self.pg is not None:
			if self.activa:
				self.poner(self.actual or "menu", forzar=True)
			else:
				self.pg.mixer.music.fadeout(600)
		return self.activa

	def parar(self) -> None:
		if self.pg is not None:
			try:
				self.pg.mixer.music.stop()
			except Exception:
				log.debug("Música ya parada", exc_info=True)
