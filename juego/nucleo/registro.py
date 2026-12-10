"""Registro de la sesión en data/logs: cada fallo con su archivo, línea, función y traza.

Se guardan las cinco últimas sesiones (sesion.log, sesion.1.log...). No se escriben datos personales: solo lo que
hace falta para entender un fallo.
"""
from __future__ import annotations

import logging
import sys
import threading

from . import rutas

_FORMATO = "%(asctime)s %(levelname)s [%(threadName)s] %(name)s %(filename)s:%(lineno)d %(funcName)s: %(message)s"
_listo = False


def iniciar(nivel: int = logging.INFO, nombre: str = "sesion") -> None:
	global _listo
	if _listo:
		return
	carpeta = rutas.logs()
	for i in range(4, 0, -1):
		viejo = carpeta / (f"{nombre}.{i - 1}.log" if i > 1 else f"{nombre}.log")
		nuevo = carpeta / f"{nombre}.{i}.log"
		try:
			if viejo.exists():
				viejo.replace(nuevo)
		except OSError:
			pass
	raiz = logging.getLogger()
	raiz.setLevel(nivel)
	try:
		h = logging.FileHandler(carpeta / f"{nombre}.log", encoding="utf-8")
		h.setFormatter(logging.Formatter(_FORMATO))
		raiz.addHandler(h)
	except OSError:
		pass
	if sys.stderr is not None:
		c = logging.StreamHandler()
		c.setLevel(logging.WARNING)
		c.setFormatter(logging.Formatter(_FORMATO))
		raiz.addHandler(c)

	def _excepcion(tipo, valor, traza):
		logging.getLogger("frente").critical("Excepción no capturada", exc_info=(tipo, valor, traza))

	def _excepcion_hilo(args):
		logging.getLogger("frente").critical("Excepción en un hilo", exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

	sys.excepthook = _excepcion
	threading.excepthook = _excepcion_hilo
	_listo = True


def log(nombre: str) -> logging.Logger:
	return logging.getLogger(f"frente.{nombre}")
