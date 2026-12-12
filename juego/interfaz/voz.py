"""Lo que el juego dice: por el lector de pantalla activo (NVDA, JAWS, Narrador...) y al braille, o con la voz de Windows.

Reglas:
- Un solo camino (``decir``) que guarda el historial y avisa al audio para bajar el ambiente mientras se habla.
- Prioridades: 4 emergencia, 3 interacción (respuesta a una tecla), 2 objetivo, 1 información, 0 ambiente.
  Lo que responde a una tecla interrumpe; los avisos esperan su turno en una cola corta y **caducan**: un aviso de hace
  varios segundos puede ser falso ya y no se dice. Una emergencia interrumpe siempre.
- Ningún mensaje se pierde por otro (1.4.7, foro): lo que interrumpe ya no vacía la cola, y si corta un mensaje que no
  era respuesta a una tecla (un objetivo, un paso del tutorial, un aviso, una emergencia) a medio decir, ese mensaje se
  vuelve a decir después. Solo «callar» (la tecla de silencio) lo quita todo.
- Historial que se repasa con Re Pág y Av Pág; Control + Re Pág y Control + Av Pág van al primero y al último.
- En las pruebas (``muda=True``) no habla: guarda lo que habría dicho.
- Nunca habla cada fotograma: quien llama decide cuándo hay algo nuevo que decir.
"""
from __future__ import annotations

import time
from collections import deque

from ..nucleo import registro
from ..nucleo.i18n import tr

log = registro.log("voz")
CARACTERES_POR_SEGUNDO = 15.0       # la voz de Windows a velocidad 0
# Lo que tarda el lector en decir cada carácter, según la opción «Ritmo de tu lector de pantalla». El juego espera ese
# tiempo antes de decir el siguiente mensaje de la cola: si supone un lector lento y el tuyo es rápido, te quedas en
# silencio esperando (1.4.7, foro). Quedarse corto no pierde nada: el lector pone en cola lo que no interrumpe.
RITMOS = {"lento": 15.0, "normal": 22.0, "rapido": 30.0, "muy_rapido": 42.0}


def abrir_salida(sapi: bool = False):
	try:
		if sapi:
			from accessible_output2.outputs.sapi5 import SAPI5
			return SAPI5()
		from accessible_output2.outputs.auto import Auto
		return Auto()
	except Exception:
		log.warning("accessible_output2 no está disponible: el juego no hablará", exc_info=True)
		return None


class Voz:
	def __init__(self, sapi: bool = False, muda: bool = False, historial: int = 400):
		self.historial: deque[str] = deque(maxlen=historial)
		self.cursor = 0
		self.muda = muda
		self.detalle = "normal"
		self.registro: list[str] = []
		self.cola: deque = deque()
		self.ocupada_hasta = 0.0
		self.actual = None               # (texto, prioridad, fin, guardar) de lo que se está diciendo
		self._repetidos: deque = deque(maxlen=20)   # los últimos mensajes ya repetidos tras un corte
		self.al_hablar = None
		self.velocidad = 1.0
		self.cps = RITMOS["rapido"]        # caracteres por segundo del lector (la voz de Windows usa los suyos)
		self.salida = None if muda else abrir_salida(sapi)
		self.mostrar = None              # función(texto) para el texto grande en pantalla (baja visión)

	def caracteres_por_segundo(self) -> float:
		"""Con la voz de Windows, su velocidad; con un lector de pantalla, el ritmo elegido en las opciones."""
		if self._es_sapi():
			return CARACTERES_POR_SEGUNDO * self.velocidad
		return self.cps

	def _es_sapi(self) -> bool:
		if self.salida is None:
			return False
		if self.__dict__.get("_sapi") is None:
			self._sapi = "sapi" in str(self.nombre_salida()).lower()     # una vez: preguntarlo en cada mensaje cuesta
		return self._sapi

	def nombre_salida(self) -> str:
		if self.salida is None:
			return tr("ninguna")
		try:
			o = self.salida.get_first_available_output() if hasattr(self.salida, "get_first_available_output") else self.salida
			return getattr(o, "name", type(o).__name__)
		except Exception:
			return type(self.salida).__name__

	def decir(self, texto, interrumpir: bool = False, prioridad: int = 3, caduca: float = 6.0, guardar: bool = True) -> None:
		if not texto:
			return
		texto = str(texto)
		ahora = time.monotonic()
		if prioridad >= 4:
			interrumpir = True
		if interrumpir or ahora >= self.ocupada_hasta:
			if interrumpir and prioridad >= 4:
				# Lo cortado se repite solo si lo corta una emergencia del juego («¡Granada!»). Lo que corta una tecla tuya
				# (el rumbo al girar, el escáner...) no: has decidido pasar a otra cosa, y repetirlo confundía («Pulsa la
				# Q» cuando ya la habías pulsado, o el paso 1 otra vez con cada flecha, 1.4.7).
				self._rescatar_cortado(texto, ahora)
			if interrumpir:
				self.cola = deque(m for m in self.cola if m[1] >= ahora)   # lo pendiente se dice después, no se tira
			self._hablar(texto, interrumpir, guardar, prioridad)
		else:
			self.cola.append((prioridad, ahora + caduca, texto, guardar))
			if len(self.cola) > 12:
				# Quitar el más viejo de menor prioridad.
				peor = min(self.cola, key=lambda x: (x[0], x[1]))
				self.cola.remove(peor)

	def aviso(self, texto, prioridad: int = 1, caduca: float = 5.0) -> None:
		"""Un aviso del mundo: no corta lo que se está diciendo y se pierde si llega tarde. Con lenguaje sencillo, solo
		su primera frase."""
		if texto and getattr(self, "sencillo", False):
			t = str(texto)
			corte = t.find(". ")
			if 0 < corte < len(t) - 2:
				texto = t[:corte + 1]
		self.decir(texto, False, prioridad, caduca)

	def _rescatar_cortado(self, nuevo: str, ahora: float) -> None:
		"""Si lo que se está diciendo se va a cortar a medias y no era la respuesta a una tecla (prioridad 3, que la persona
		ya ha dejado atrás al pulsar otra), vuelve a la cola para decirse después del mensaje nuevo."""
		a = self.actual
		if a is None or ahora >= a[2] or a[0] == nuevo or a[1] == 3 or a[1] < 1:
			return
		if a[0] in self._repetidos:
			return                                       # cada mensaje se repite una vez como mucho
		self._repetidos.append(a[0])
		if any(m[2] == a[0] for m in self.cola):
			return
		caduca = 30.0 if a[1] >= 2 else 8.0
		self.cola.append((a[1], ahora + caduca, a[0], False))     # sin volver a guardarlo en el historial
		self.actual = None

	def _hablar(self, texto: str, interrumpir: bool, guardar: bool, prioridad: int = 3) -> None:
		ahora = time.monotonic()
		dur = len(texto) / self.caracteres_por_segundo() + 0.15
		self.ocupada_hasta = ahora + dur
		self.actual = (texto, prioridad, ahora + dur, guardar)
		if self.al_hablar is not None:
			try:
				self.al_hablar(dur)
			except Exception:
				log.debug("Fallo al avisar al audio", exc_info=True)
		if guardar:
			self.historial.append(texto)
			self.cursor = len(self.historial) - 1
		if self.mostrar is not None:
			try:
				self.mostrar(texto)
			except Exception:
				log.debug("Fallo al mostrar texto", exc_info=True)
		if self.muda:
			self.registro.append(texto)
			if len(self.registro) > 3000:
				del self.registro[:1500]
			return
		if self.salida is None:
			return
		try:
			self.salida.speak(texto, interrupt=interrumpir)
		except Exception:
			log.exception("La voz no ha podido hablar")
		modo = getattr(self, "modo_braille", "todo")
		if modo == "importante" and not interrumpir:
			return                                   # a la línea braille solo lo importante (lo que interrumpe)
		try:
			self.salida.braille(texto if modo != "breve" else texto.split(". ")[0][:80])
		except Exception:
			log.debug("Sin braille", exc_info=True)


	def actualizar(self) -> None:
		ahora = time.monotonic()
		if ahora < self.ocupada_hasta or not self.cola:
			return
		vivos = [m for m in self.cola if m[1] >= ahora]
		self.cola.clear()
		if not vivos:
			return
		mejor = max(vivos, key=lambda m: (m[0], -m[1]))
		vivos.remove(mejor)
		self.cola.extend(vivos)
		self._hablar(mejor[2], False, mejor[3], mejor[0])

	def retirar(self, texto: str) -> None:
		"""Quita lo que ya no vale (la instrucción de un paso del tutorial que ya has cumplido): de la cola, sea el
		mensaje o una pista que lo contenga, y de lo que se está diciendo, para que un corte no lo haga repetir."""
		self.cola = deque(m for m in self.cola if texto not in m[2])
		if self.actual is not None and texto in self.actual[0]:
			self.actual = None
		self._repetidos.append(texto)

	def callar(self) -> None:
		self.cola.clear()
		self.actual = None
		self.ocupada_hasta = 0.0
		if self.salida is None or self.muda:
			return
		try:
			if hasattr(self.salida, "silence"):
				self.salida.silence()
			else:
				self.salida.speak("", interrupt=True)
		except Exception:
			log.debug("No se pudo callar", exc_info=True)

	def repasar(self, delta: int) -> None:
		if not self.historial:
			self._hablar(tr("No hay mensajes."), True, False)
			return
		nuevo = self.cursor + delta
		self.cursor = max(0, min(len(self.historial) - 1, nuevo))
		borde = tr("Primero. ") if nuevo < 0 else tr("Último. ") if nuevo >= len(self.historial) else ""
		self._hablar(borde + self.historial[self.cursor], True, False)

	def extremo(self, al_final: bool) -> None:
		if not self.historial:
			self._hablar(tr("No hay mensajes."), True, False)
			return
		self.cursor = len(self.historial) - 1 if al_final else 0
		self._hablar(self.historial[self.cursor], True, False)

	def ultimo(self) -> str:
		return self.historial[-1] if self.historial else ""

	def repetir(self) -> None:
		if self.historial:
			self._hablar(self.historial[-1], True, False)
