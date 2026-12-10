"""Registro opcional y anónimo para las sesiones de prueba con jugadores (Opciones, General, «Registro para probadores»).

Desactivado por defecto. Con él activado, el juego apunta eventos útiles para mejorar la accesibilidad en
``data/logs/pruebas_AAAAMMDD_HHMMSS.jsonl`` (una línea JSON por evento), un archivo por sesión que el probador puede
enviar a mano. No se guarda nada personal: ni el nombre del jugador, ni direcciones de red, ni lo que escribe en el chat.

Eventos: ``sesion`` (versión e idioma), ``partida_inicio`` y ``partida_fin`` (mapa, modo, dificultad, duración,
resultado, bajas, caídas y cuántas veces se usó cada ayuda), ``objetivo`` (segundos hasta cumplir cada objetivo de una
misión o cada paso de un tutorial), ``muerte`` (causa: arma o «caida»), ``pista`` (pistas contextuales dadas),
``menu_atasco`` (un menú en el que se pasa mucho tiempo o se pulsa mucho sin elegir nada), ``ayuda_retirada`` y
``dificultad_adaptativa``.
"""
from __future__ import annotations

import json
import threading
import time

from . import registro, rutas

log = registro.log("registro_pruebas")
_estado: dict = {"activo": False, "archivo": None, "t0": 0.0, "menu": None}
_candado = threading.Lock()
MENU_SEGUNDOS = 45.0       # más tiempo que esto en un menú sin elegir nada cuenta como atasco
MENU_PULSACIONES = 25      # o más pulsaciones que estas


def activar(activo: bool) -> None:
	"""Enciende o apaga el registro. Al encenderlo se abre un archivo nuevo para esta sesión."""
	if activo and not _estado["activo"]:
		nombre = time.strftime("pruebas_%Y%m%d_%H%M%S.jsonl")
		_estado.update(activo=True, archivo=rutas.logs() / nombre, t0=time.monotonic(), menu=None)
		try:
			from .. import VERSION
			from .i18n import actual
			evento("sesion", version=VERSION, idioma=actual())
		except Exception:
			log.debug("Sin datos de sesión", exc_info=True)
	elif not activo:
		_estado.update(activo=False, menu=None)


def activo() -> bool:
	return bool(_estado["activo"])


def archivo():
	return _estado["archivo"]


def evento(tipo: str, **datos) -> None:
	"""Apunta un evento. No hace nada si el registro está apagado; nunca falla hacia fuera."""
	if not _estado["activo"]:
		return
	linea = {"t": round(time.monotonic() - _estado["t0"], 1), "tipo": tipo}
	linea.update({k: v for k, v in datos.items() if k not in ("nombre", "nombre_jugador", "ip", "host", "texto")})
	try:
		with _candado:
			ruta = _estado["archivo"]
			ruta.parent.mkdir(parents=True, exist_ok=True)
			with open(ruta, "a", encoding="utf-8") as f:
				f.write(json.dumps(linea, ensure_ascii=False) + "\n")
	except Exception:
		log.debug("No se pudo escribir el registro de pruebas", exc_info=True)


def leer(ruta=None) -> list[dict]:
	ruta = ruta or _estado["archivo"]
	if ruta is None or not ruta.exists():
		return []
	out = []
	for linea in ruta.read_text(encoding="utf-8").splitlines():
		try:
			out.append(json.loads(linea))
		except ValueError:
			continue
	return out


# ------------------------------------------------------------------ menús donde se atasca
def tecla_menu(menu, tecla: str) -> None:
	"""Lo llama cada menú con cada tecla («mover», «elegir», «volver», «ayuda»). Si se pasa mucho tiempo o muchas
	pulsaciones en el mismo menú antes de elegir algo o salir, se apunta un ``menu_atasco``."""
	if not _estado["activo"]:
		return
	ahora = time.monotonic()
	m = _estado["menu"]
	if m is None or m["id"] != id(menu):
		m = {"id": id(menu), "t": ahora, "pulsaciones": 0, "ayudas": 0}
		_estado["menu"] = m
	m["pulsaciones"] += 1
	if tecla == "ayuda":
		m["ayudas"] += 1
	if tecla in ("elegir", "volver"):
		segundos = ahora - m["t"]
		if segundos > MENU_SEGUNDOS or m["pulsaciones"] > MENU_PULSACIONES:
			try:
				from ..interfaz.menus import _txt
				titulo = _txt(getattr(menu, "titulo", ""))
			except Exception:
				titulo = type(menu).__name__
			evento("menu_atasco", menu=titulo, clase=type(menu).__name__, segundos=round(segundos, 1), pulsaciones=m["pulsaciones"],
				   ayudas_f1=m["ayudas"], salida=tecla)
		_estado["menu"] = None
