"""Qué procesador tiene el equipo y con qué biblioteca de cálculo (numpy) puede arrancar el juego.

La numpy oficial exige un procesador con las instrucciones SSE4.2 y compañía (lo que se llama x86-64-v2), que
tienen casi todos los fabricados desde 2009 o 2010. En uno más antiguo, cargarla hace que Windows cierre el
programa con el código 0xC000001D. Por eso el juego compilado lleva dos:

- lib\\numpy          la oficial, para los procesadores actuales.
- lib_antiguo\\numpy  la misma versión, compilada sin esa exigencia (herramientas\\compilar_numpy_antiguo.bat).

Antes de cargar ninguna, se pregunta a Windows qué instrucciones tiene el procesador y se elige. Si aun así
la elegida no carga, se prueba con la otra. Y si no carga ninguna, el juego lo dice en voz alta y se cierra
con normalidad, en lugar de desaparecer sin más. Es el mismo sistema que usa Puerto Bravo.

Este módulo no puede importar numpy ni nada que lo use.
"""
from __future__ import annotations

import os
import sys

from .i18n import tr

# Constantes de IsProcessorFeaturePresent. De la 36 en adelante solo contestan bien desde Windows 10 de mayo de 2020.
INSTRUCCIONES = (("SSE3", 13), ("CX16", 14), ("SSSE3", 36), ("SSE4.1", 37), ("SSE4.2", 38), ("AVX", 39), ("AVX2", 40))
NECESARIAS = ("SSE3", "CX16", "SSSE3", "SSE4.1", "SSE4.2")
VARIABLE = "FRENTESONORO_NUMPY"                    # para pruebas: «antigua» u «oficial»
estado = {"numpy": "", "motivo": "", "instrucciones": {}}


def aviso() -> str:
	return tr("Frente Sonoro no puede funcionar en este ordenador. Su procesador es demasiado antiguo: le faltan instrucciones "
			  "que el motor de sonido del juego necesita. No es un fallo de la instalación ni se arregla volviendo a descargarlo. "
			  "Hace falta un ordenador con un procesador fabricado, más o menos, de 2009 en adelante.")


def instrucciones() -> dict:
	"""Qué instrucciones dice Windows que tiene el procesador. Diccionario vacío si no se puede preguntar."""
	if os.name != "nt":
		return {}
	try:
		import ctypes
		k = ctypes.windll.kernel32
		return {nombre: bool(k.IsProcessorFeaturePresent(codigo)) for nombre, codigo in INSTRUCCIONES}
	except Exception:
		return {}


def moderno(ins=None) -> bool:
	"""¿Tiene todo lo que exige la numpy oficial? Si Windows no sabe contestar, se toma como que no: lo seguro."""
	ins = instrucciones() if ins is None else ins
	return bool(ins) and all(ins.get(n) for n in NECESARIAS)


def carpeta_antigua() -> str:
	return os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "lib_antiguo")


def _usar_antigua(usar: bool) -> None:
	"""Pone o quita la carpeta de la numpy para procesadores antiguos al principio de la búsqueda de módulos."""
	c = carpeta_antigua()
	while c in sys.path:
		sys.path.remove(c)
	if usar:
		sys.path.insert(0, c)


def _olvidar_numpy() -> None:
	for nombre in [m for m in sys.modules if m == "numpy" or m.startswith("numpy.")]:
		del sys.modules[nombre]


def _cargar() -> bool:
	import numpy  # noqa: F401
	return True


def preparar(cargar=None) -> bool:
	"""Elige la numpy que toca y comprueba que carga. Devuelve True si el juego puede seguir.

	Fuera del juego compilado no hay nada que elegir: se usa la del entorno.
	"""
	cargar = cargar or _cargar
	ins = instrucciones()
	estado["instrucciones"] = ins
	hay_antigua = bool(getattr(sys, "frozen", False)) and os.path.isdir(os.path.join(carpeta_antigua(), "numpy"))
	forzada = os.environ.get(VARIABLE, "").lower()
	if not hay_antigua:
		orden = ["oficial"]
	elif forzada in ("antigua", "oficial"):
		orden = [forzada]
	else:
		orden = ["oficial", "antigua"] if moderno(ins) else ["antigua", "oficial"]
	errores: list[str] = []
	for cual in orden:
		_usar_antigua(cual == "antigua")
		try:
			cargar()
			estado["numpy"] = cual
			estado["motivo"] = (tr("forzada para pruebas") if forzada in ("antigua", "oficial") and hay_antigua else
								tr("no hay otra") if not hay_antigua else
								tr("el procesador tiene las instrucciones que pide, hasta SSE4.2; AVX no hace falta") if cual == "oficial" and not errores else
								tr("al procesador le faltan instrucciones") if cual == "antigua" and not errores else
								tr("la otra no ha cargado: ") + "; ".join(errores))
			return True
		except Exception as e:                                           # sobre todo ImportError: «DLL load failed»
			errores.append(f"{cual}: {type(e).__name__}")
			_olvidar_numpy()
	_usar_antigua(False)
	estado["numpy"] = "ninguna"
	estado["motivo"] = "; ".join(errores)
	return False


def resumen() -> dict:
	"""Para el registro de la sesión: qué instrucciones hay y qué biblioteca se ha cargado."""
	ins = estado["instrucciones"] or instrucciones()
	return {"instrucciones del procesador": ", ".join(f"{n} {'sí' if v else 'no'}" for n, v in ins.items()) or tr("no se han podido consultar"),
			"biblioteca de cálculo": f"{estado['numpy'] or 'oficial'} ({estado['motivo'] or tr('sin elegir')})"}


def avisar_incompatible(log=None) -> None:
	"""Dice en voz alta, y en un cuadro que lee el lector de pantalla, que este ordenador no puede con el juego."""
	faltan = [n for n in NECESARIAS if estado["instrucciones"] and not estado["instrucciones"].get(n)]
	texto = aviso()
	if log is not None:
		log.error("El procesador no es compatible con el juego. Faltan: %s. Detalle: %s", ", ".join(faltan) or "no se sabe", estado["motivo"])
	try:
		from accessible_output2.outputs.auto import Auto
		Auto().output(texto, interrupt=True)
	except Exception:
		pass
	try:
		import ctypes
		ctypes.windll.user32.MessageBoxW(None, texto, "Frente Sonoro", 0x10 | 0x10000)     # icono de error, en primer plano
	except Exception:
		pass
