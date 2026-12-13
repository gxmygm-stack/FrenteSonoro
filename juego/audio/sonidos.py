"""Banco de sonidos: carga el catálogo, el pack elegido y los sonidos de serie, y sintetiza las señales fijas.

- Los sonidos de serie están en data/sonidos/serie/<clave>.ogg (y variantes <clave>__2.ogg...).
- Un pack (data/sonidos/packs/<nombre>/) sustituye los que traiga; lo que no traiga sale de serie.
- Las señales de orientación («sintetico» en el catálogo) las genera el juego con su semilla y **no cambian con los
  packs ni entre versiones**: quien juega las aprende una vez y le sirven siempre.
- Si falta un archivo de serie, se sintetiza un sustituto sencillo para que el juego nunca se quede mudo; el registro
  lo apunta.
"""
from __future__ import annotations

import json
import os
import queue
import random
import threading
import time

import numpy as np

from ..nucleo import registro, rutas
from ..nucleo.cifrado import existe, leer_json
from ..nucleo.i18n import tr
from .motor import SR, MotorAudio, cargar_archivo

log = registro.log("sonidos")
EXTENSIONES = (".ogg", ".wav", ".flac", ".mp3")


def catalogo() -> list[dict]:
	"""El catálogo de serie más las claves nuevas que traigan los mods activos (sonidos/catalogo.json de cada mod)."""
	from ..nucleo import mods
	try:
		out = list(leer_json(rutas.sonidos() / "catalogo.json").get("sonidos", []))
	except (OSError, ValueError):
		log.exception("No se pudo leer el catálogo de sonidos")
		out = []
	vistas = {e["clave"] for e in out}
	for c in mods.carpetas("sonidos"):
		if existe(c / "catalogo.json"):
			try:
				for e in leer_json(c / "catalogo.json").get("sonidos", []):
					if e.get("clave") and e["clave"] not in vistas:
						out.append(e)
						vistas.add(e["clave"])
			except (OSError, ValueError):
				log.exception("Catálogo de sonidos del mod ilegible: %s", c)
	return out


def ruta_pack(ident: str):
	"""La carpeta de un pack: data/sonidos/packs/<id> o la de un mod activo (packs/<id>). None para «serie»."""
	from ..nucleo import mods
	if not ident or ident == "serie":
		return None
	p = rutas.sonidos() / "packs" / ident
	if p.is_dir():
		return p
	for c in mods.carpetas("packs", ident):
		return c
	return p


def packs() -> list[dict]:

	from ..nucleo import mods
	out = [{"id": "serie", "nombre": tr("Sonidos generados"), "autor": "",
			"descripcion": tr("Los sonidos sintéticos que el juego genera por modelado físico. El pack de serie es el de grabaciones reales.")}]
	carpeta = rutas.sonidos() / "packs"
	dirs = sorted(carpeta.iterdir()) if carpeta.is_dir() else []
	for c in mods.carpetas("packs"):
		dirs += sorted(c.iterdir())
	if dirs:
		for d in dirs:
			f = d / "pack.json"
			if existe(f):
				try:
					info = leer_json(f)
					out.append({"id": d.name, "nombre": tr(info.get("nombre", d.name)), "autor": tr(info.get("autor", "")), "descripcion": tr(info.get("descripcion", "")),
								"licencia": tr(info.get("licencia", ""))})
				except (OSError, ValueError):
					log.warning("Pack ilegible: %s", d, exc_info=True)
	return out


# ------------------------------------------------------------------ síntesis
def _env(n, ataque=0.005, caida=None):
	t = np.arange(n) / SR
	a = np.clip(t / max(ataque, 1e-4), 0, 1)
	if caida is not None:
		a = a * np.exp(-t / caida)
	return a


def _tono(f, dur, forma="seno", caida=None, vol=0.6, f1=None):
	n = int(dur * SR)
	t = np.arange(n) / SR
	if f1 is not None:
		fase = 2 * np.pi * np.cumsum(np.linspace(f, f1, n)) / SR
	else:
		fase = 2 * np.pi * f * t
	if forma == "seno":
		w = np.sin(fase)
	elif forma == "cuadrada":
		w = np.sign(np.sin(fase)) * 0.6
	elif forma == "triangulo":
		w = 2 / np.pi * np.arcsin(np.sin(fase))
	else:
		w = 2 * ((fase / (2 * np.pi)) % 1) - 1
	return w * _env(n, 0.004, caida) * vol


def _ruido(dur, seed, caida=None, vol=0.5, suave=1):
	rng = np.random.default_rng(seed)
	n = int(dur * SR)
	w = rng.standard_normal(n)
	if suave > 1:
		k = np.ones(suave) / suave
		w = np.convolve(w, k, mode="same")
	w /= max(1e-9, np.abs(w).max())
	return w * _env(n, 0.002, caida) * vol


def _mez(*ondas):
	"""Suma ondas de distinta duración (las cortas se rellenan con silencio)."""
	n = max(len(w) for w in ondas)
	out = np.zeros(n)
	for w in ondas:
		out[:len(w)] += w
	return out


def _cat(*partes, silencio=0.0):
	out = []
	for p in partes:
		out.append(p)
		if silencio:
			out.append(np.zeros(int(silencio * SR)))
	return np.concatenate(out)


def _bucle(w, fundido=0.02):
	n = int(fundido * SR)
	if n > 0 and len(w) > 2 * n:
		w = w.copy()
		w[:n] *= np.linspace(0, 1, n)
		w[-n:] *= np.linspace(1, 0, n)
	return w


def _i16(w):
	w = np.asarray(w, dtype=np.float64)
	m = np.abs(w).max() or 1.0
	if m > 0.98:
		w = w / m * 0.98
	return (w * 32767).astype(np.int16)


def sintetizar_navegacion(clave: str):
	"""Las señales fijas de orientación. Cambiar una de estas es romper lo que quien juega ya ha aprendido."""
	if clave == "nav_baliza":
		return _cat(_tono(1047, 0.07, caida=0.05), _tono(1568, 0.09, caida=0.06))
	if clave == "nav_llegada":
		return _cat(_tono(784, 0.09, caida=0.08), _tono(988, 0.09, caida=0.08), _tono(1175, 0.18, caida=0.12))
	if clave == "nav_pared":
		return _ruido(0.025, 11, caida=0.008, vol=0.7, suave=3) + _tono(2200, 0.025, caida=0.006, vol=0.2)
	if clave == "nav_agua":
		return _tono(700, 0.14, caida=0.08, f1=280)
	if clave == "nav_caida":
		return _tono(1300, 0.22, caida=0.15, f1=380, forma="triangulo")
	if clave == "nav_puerta":
		return _cat(_tono(330, 0.06, caida=0.03) + _ruido(0.06, 12, caida=0.02, vol=0.3, suave=6), _tono(330, 0.08, caida=0.04) + _ruido(0.08, 13, caida=0.02, vol=0.3, suave=6), silencio=0.05)
	if clave == "nav_escalera":
		return _cat(_tono(523, 0.05, caida=0.03), _tono(659, 0.05, caida=0.03), _tono(784, 0.05, caida=0.03), silencio=0.03)
	if clave == "radar_aliado":
		return _tono(660, 0.12, caida=0.07)
	if clave == "radar_enemigo":
		return _tono(330, 0.14, forma="cuadrada", caida=0.08, vol=0.45)
	if clave == "radar_vehiculo":
		return _tono(196, 0.18, forma="sierra", caida=0.1, vol=0.45)
	if clave == "prueba_hrtf":
		# Golpe de ruido de banda ancha (lo que mejor se sitúa con un HRTF) con un poco de tono para que se distinga.
		return _cat(_ruido(0.09, 21, caida=0.05, vol=0.7, suave=2) + _tono(1200, 0.09, caida=0.05, vol=0.12),
					_ruido(0.06, 22, caida=0.04, vol=0.5, suave=1), silencio=0.04)
	if clave == "radar_bandera":
		return _tono(988, 0.25, caida=0.15) + _tono(1976, 0.25, caida=0.08, vol=0.2)
	if clave == "apuntar_tono":
		return _tono(1500, 0.04, caida=0.02, vol=0.5)
	if clave == "apuntar_fijado":
		return _cat(_tono(2000, 0.04, caida=0.02), _tono(2400, 0.05, caida=0.03), silencio=0.02)
	if clave == "vario_tono":
		return _bucle(_tono(600, 1.0, vol=0.35), 0.0)
	if clave == "horizonte_tono":
		return _bucle(_tono(400, 1.0, forma="triangulo", vol=0.3), 0.0)
	if clave == "sensor_proximidad":
		return _tono(1800, 0.06, caida=0.03, vol=0.5)
	if clave == "sonda":
		return _tono(1200, 0.4, caida=0.12, vol=0.5)
	if clave == "granada_aviso":
		return _cat(*[_tono(2500, 0.06, forma="cuadrada", vol=0.5) for _ in range(3)], silencio=0.04)
	if clave == "peligro":
		return _tono(150, 0.25, forma="sierra", caida=0.2, vol=0.5)
	if clave == "brujula_norte":
		return _tono(1760, 0.08, caida=0.05, vol=0.35)
	# 1.4.0: bastón, bordes, zonas y avisos de combate (señales fijas: no cambiarlas una vez aprendidas).
	if clave == "baston_solido":
		return _mez(_ruido(0.03, 21, caida=0.01, vol=0.8, suave=2), _tono(260, 0.05, caida=0.03, vol=0.4))
	if clave == "baston_blando":
		return _cat(_ruido(0.02, 22, caida=0.01, vol=0.5, suave=1), _ruido(0.025, 23, caida=0.01, vol=0.45, suave=1), silencio=0.015)
	if clave == "baston_libre":
		return _ruido(0.09, 24, caida=0.05, vol=0.16, suave=25)
	if clave == "baston_agua":
		return _tono(520, 0.1, caida=0.06, f1=300, vol=0.45)
	if clave == "borde_cerca":
		return _mez(_ruido(0.18, 25, caida=0.06, vol=0.5, suave=30), _tono(110, 0.18, caida=0.06, vol=0.35))
	if clave == "zona_entrar":
		return _cat(_tono(587, 0.06, caida=0.04, vol=0.35), _tono(880, 0.1, caida=0.07, vol=0.35))
	if clave == "se_puede":
		return _cat(_tono(1319, 0.04, caida=0.02, vol=0.3), _tono(1319, 0.04, caida=0.02, vol=0.3), silencio=0.04)
	if clave == "te_han_visto":
		return _mez(_ruido(0.45, 26, vol=0.5, suave=60) * _envolvente_subida(len(_ruido(0.45, 26))), _tono(220, 0.45, f1=330, vol=0.15))
	if clave == "te_apuntan":
		return _mez(_tono(3200, 0.35, caida=0.2, vol=0.22), _tono(3260, 0.35, caida=0.2, vol=0.12))
	if clave == "fijacion_perdida":
		return _cat(_tono(2400, 0.04, caida=0.02), _tono(1800, 0.06, caida=0.03), silencio=0.02)
	if clave == "blanco_distancia":
		return _tono(900, 0.03, caida=0.015, vol=0.35)
	if clave == "sangrado":
		return _cat(_tono(180, 0.08, caida=0.05, vol=0.5), _tono(160, 0.1, caida=0.07, vol=0.4), silencio=0.12)
	if clave == "escaner_ping":
		return _tono(1400, 0.05, caida=0.03, vol=0.45)
	return None


def _envolvente_subida(n: int):
	return np.linspace(0.0, 1.0, n) ** 2



def sintetizar_sustituto(entrada: dict):
	"""Un sustituto sencillo y reconocible para un sonido de serie que falta."""
	clave = entrada["clave"]
	seed = sum(ord(c) for c in clave)
	bucle = entrada.get("bucle")
	if bucle:
		if clave.startswith("motor") or clave in ("orugas", "torreta"):
			base = {"motor_jeep": 70, "motor_blindado": 50, "motor_tanque": 38, "motor_caza": 95, "motor_bombardero": 60, "motor_lancha": 55,
					"motor_buque": 32, "motor_portaaviones": 28, "orugas": 140, "torreta": 300}.get(clave, 60)
			w = _tono(base, 2.0, forma="sierra", vol=0.4) + _tono(base * 2, 2.0, vol=0.15) + _ruido(2.0, seed, vol=0.12, suave=8)
			return _bucle(w, 0.0)
		return _bucle(_ruido(6.0, seed, vol=0.25, suave=40), 0.3)
	if clave.startswith(("disparo", "canon")):
		return _mez(_ruido(0.35, seed, caida=0.07, vol=0.9, suave=2), _tono(90, 0.3, caida=0.08, vol=0.5))
	if clave.startswith("explosion"):
		return _mez(_ruido(1.4, seed, caida=0.35, vol=0.9, suave=12), _tono(45, 1.0, caida=0.3, vol=0.6))
	if clave.startswith("paso"):
		return _ruido(0.08, seed, caida=0.02, vol=0.5, suave=6)
	if clave.startswith("impacto") or clave == "bala_pasa":
		return _ruido(0.12, seed, caida=0.03, vol=0.6, suave=2)
	if clave.startswith("recarga") or clave in ("sin_municion", "cambio_arma"):
		return _cat(_ruido(0.05, seed, caida=0.01, vol=0.6), _ruido(0.05, seed + 1, caida=0.01, vol=0.6), silencio=0.15)
	if clave == "victoria":
		return _cat(*[_tono(f, 0.25, forma="triangulo", caida=0.3) for f in (523, 659, 784, 1047)])
	if clave == "derrota":
		return _cat(*[_tono(f, 0.35, forma="triangulo", caida=0.4) for f in (392, 349, 311, 262)])
	if clave.startswith("ui_"):
		f = {"ui_mover": 880, "ui_aceptar": 1175, "ui_cancelar": 587, "ui_borde": 330, "ui_ajuste": 990, "ui_abrir": 784, "ui_error": 220}.get(clave, 880)
		return _tono(f, 0.06, caida=0.04, vol=0.4)
	return _tono(600 + seed % 600, 0.2, caida=0.1, vol=0.4)


# ------------------------------------------------------------------ el banco
PREFIJOS_ARMA = ("disparo_", "ac_disparo_", "ac_canon_", "canon_", "canones_", "cohetes_", "recarga_", "lanzallamas")
SUELTAS_ARMA = {"cerrojo", "garand_ping", "carga_colocar", "carga_tic", "motor_arranque"}
# Sonidos que un pack puede dar a un arma concreta con un archivo «<prefijo><id del arma>»: cerrojo_mosin_nagant.ogg,
# recarga_kar98k.ogg, vacio_m1_garand.ogg (el «ping» al vaciar el cargador) o disparo_m1_garand.ogg.
PREFIJOS_POR_ARMA = ("cerrojo_", "recarga_", "vacio_", "disparo_")


def es_arma(clave: str) -> bool:
	"""Sonidos de un arma o máquina concreta: deben sonar igual cada vez (el tiroteo lejano no, es de muchas armas)."""
	return clave != "disparo_lejano" and (clave in SUELTAS_ARMA or clave.startswith(PREFIJOS_ARMA + ("cerrojo_", "vacio_")))


class _Indice:
	"""Los archivos de sonido de una carpeta, leída una sola vez con os.scandir (1.4.9). Sustituye a un exists() por
	extensión y un glob() por clave: con 877 claves y varias carpetas eran miles de consultas al disco en cada carga.
	Devuelve lo mismo que antes, sin distinguir mayúsculas y minúsculas, como Windows."""

	def __init__(self, carpeta):
		self.carpeta = carpeta
		self.exactos: dict = {}        # «nombre.ext» en minúsculas -> ruta
		self.tomas: dict = {}          # (clave en minúsculas, extensión) -> [(nombre en minúsculas, ruta)] ordenada
		self.nombres: list = []        # el nombre de cada archivo de sonido, tal cual
		try:
			with os.scandir(carpeta) as it:
				archivos = [e.name for e in it if e.is_file()]
		except OSError:
			archivos = []
		for nombre in archivos:
			bajo = nombre.lower()
			raiz, ext = os.path.splitext(bajo)
			if ext not in EXTENSIONES:
				continue
			ruta = carpeta / nombre
			self.exactos[bajo] = ruta
			self.nombres.append(nombre)
			if "__" in raiz:
				self.tomas.setdefault((raiz.split("__")[0], ext), []).append((bajo, ruta))
		for lista in self.tomas.values():
			lista.sort()

	def archivos(self, clave: str) -> list:
		"""«clave.ext» (la primera extensión que haya) y después las tomas «clave__*.ext», por extensión y en orden."""
		bajo = clave.lower()
		out = []
		for ext in EXTENSIONES:
			r = self.exactos.get(bajo + ext)
			if r is not None:
				out.append(r)
				break
		for ext in EXTENSIONES:
			if "__" in bajo:                       # una clave con «__» (ninguna del catálogo): se busca a mano
				pre = bajo + "__"
				out += [r for n, r in sorted(self.exactos.items()) if n.startswith(pre) and n.endswith(ext)]
			else:
				out += [r for _n, r in self.tomas.get((bajo, ext), [])]
		return out


class _Carga:
	"""Una carga de sonidos en marcha (1.4.9). Los hilos de trabajo leen, decodifican y ecualizan cada clave y dejan el
	resultado en una cola; el hilo principal los pone en el motor poco a poco (Banco.actualizar), unos milisegundos
	por fotograma, cambiando cada clave con todas sus tomas de golpe."""

	def __init__(self, ident: int, pack: str, ajustes, motivo: str, avisar: bool, hilos: int = 2):
		self.id = ident
		self.hilos = hilos
		self.pack = pack
		self.ajustes = ajustes
		self.motivo = motivo
		self.avisar = avisar
		self.cancelada = threading.Event()
		self.cola: queue.Queue = queue.Queue(maxsize=Banco.COLA_MAXIMA)
		self.plan: dict | None = None
		self.total = 0                   # claves que hay que repasar (se sabe al acabar el plan)
		self.hechos = 0
		self.lista = False               # los hilos han terminado de preparar
		self.cuarto = 0                  # el último cuarto (25, 50, 75 %) avisado
		self.t0 = time.perf_counter()
		# Lo que había al empezar (copias: el hilo de trabajo no mira lo que cambia el principal).
		self.entradas: dict = {}
		self.puesto: dict = {}
		self.variantes: dict = {}
		self.formas: dict = {}
		self.claves_estereo: set = set()


class Banco:
	COLA_MAXIMA = 32                     # claves preparadas esperando al hilo principal (acota la memoria)
	HILOS = 2                            # hilos de trabajo en segundo plano: con más no acaba antes (la FFT no se reparte)
	#                                      y el juego y la salida de SDL esperan más al GIL (medido: 4 hilos, 7 ms de retraso)
	HILOS_ARRANQUE = 8                   # al abrir el juego se espera a la carga: ahí sí se leen más archivos a la vez
	PRESUPUESTO = 0.004                  # segundos por fotograma para poner sonidos en el motor
	AVISO_PROGRESO_TRAS = 1.0            # los avisos del 25, 50 y 75 % solo si la carga dura más que esto

	def __init__(self, motor: MotorAudio, pack: str = "serie"):
		self.motor = motor
		self.pack = pack
		self.variantes: dict[str, int] = {}
		self.entradas = {e["clave"]: e for e in catalogo()}
		self.faltan: list[str] = []
		self.prestados: list[str] = []
		self.rutas: dict = {}
		self.rng = random.Random()
		self.armas_variadas = False                  # audio.tomas_variadas_armas
		self.al_avisar = None                        # función(evento, motivo, por_ciento): «inicio», «progreso», «fin»
		self._formas: dict = {}                      # (fuente, estéreo) -> (muestras sin ecualizar, frecuencia)
		self._usos: dict = {}                        # (fuente, estéreo) -> cuántas tomas puestas la usan
		self._puesto: dict = {}                      # toma («clave» o «clave#2») -> ((fuente, estéreo), ajustes)
		self._tomas_de: dict = {}                    # clave -> {tomas puestas}
		self._carga: _Carga | None = None
		self._objetivo = None                        # (pack, ajustes) de la última carga pedida
		self._n_cargas = 0
		self.cargar()

	# ------------------------------------------------------------------ cargar
	def cargar(self) -> None:
		"""Carga todo y espera a que acabe (al abrir el juego). Los cambios de pack y de ecualización usan recargar()."""
		self._empezar("arranque", avisar=False, hilos=self.HILOS_ARRANQUE)
		self.esperar()

	def recargar(self, pack: str | None = None, motivo: str = "pack") -> bool:
		"""Vuelve a preparar los sonidos en segundo plano, sin congelar el juego: otro pack, otra ecualización u otro
		ajuste de agudos por oído (motivo «pack», «ecualizacion» u «oido»). Si ya había una carga en marcha, se cancela
		y empieza esta. False si no hay nada que cambiar."""
		if pack is not None:
			self.pack = pack
		if (self.pack, self._ajustes()) == self._objetivo:
			return False
		self._empezar(motivo, avisar=True)
		return True

	def cargando(self) -> bool:
		return self._carga is not None

	def progreso(self) -> float:
		"""De 0 a 1: lo que lleva hecho la carga en marcha (1 si no hay ninguna)."""
		c = self._carga
		if c is None:
			return 1.0
		return c.hechos / c.total if c.total else 0.0

	def cancelar(self) -> None:
		c = self._carga
		if c is not None:
			c.cancelada.set()
			self._carga = None
			self._objetivo = None                    # lo puesto es una mezcla: la próxima recarga no se salta

	def esperar(self, tope: float | None = None) -> bool:
		"""Pone en el motor todo lo que vaya llegando hasta que acabe la carga (o pase el tope, en segundos)."""
		c = self._carga
		t0 = time.perf_counter()
		while c is not None and self._carga is c:
			try:
				item = c.cola.get(timeout=0.05)
			except queue.Empty:
				item = None
			if item is not None:
				self._instalar(c, item)
			self.actualizar(None)
			if tope is not None and time.perf_counter() - t0 > tope:
				return False
		return True

	def actualizar(self, presupuesto: float | None = PRESUPUESTO) -> None:
		"""Una vez por fotograma (App.paso): pone en el motor las claves preparadas, sin pasar del presupuesto."""
		c = self._carga
		if c is None:
			return
		t0 = time.perf_counter()
		while self._carga is c:
			if presupuesto is not None and time.perf_counter() - t0 >= presupuesto:
				break
			try:
				item = c.cola.get_nowait()
			except queue.Empty:
				break
			self._instalar(c, item)
		if self._carga is not c:
			return
		if c.total and c.avisar:
			cuarto = min(3, c.hechos * 4 // c.total)
			if cuarto > c.cuarto:
				c.cuarto = cuarto
				if time.perf_counter() - c.t0 >= self.AVISO_PROGRESO_TRAS:
					self._avisar("progreso", c, 25 * cuarto)
		if c.lista and c.cola.empty():
			self._terminar(c)

	# ------------------------------------------------------------------ por dentro
	def _ajustes(self):
		f = getattr(self.motor, "ajustes_carga", None)
		return f() if callable(f) else None

	def _avisar(self, evento: str, c: _Carga, por_ciento: int) -> None:
		if self.al_avisar is not None:
			try:
				self.al_avisar(evento, c.motivo, por_ciento)
			except Exception:
				log.exception("Fallo al avisar de la carga de sonidos")

	def _empezar(self, motivo: str, avisar: bool, hilos: int | None = None) -> None:
		self.cancelar()
		self._n_cargas += 1
		c = _Carga(self._n_cargas, self.pack, self._ajustes(), motivo, avisar, hilos or self.HILOS)
		# Las camas de ambiente se quedan en estéreo en el motor OpenAL (se anclan al mundo con sus dos canales).
		self.motor.claves_estereo = {k for k, e in self.entradas.items() if k.startswith("amb_") and e.get("bucle")
									 and k not in self.AMBIENTES_SITUADOS}
		c.claves_estereo = set(self.motor.claves_estereo)
		c.entradas = self.entradas
		c.puesto = dict(self._puesto)
		c.variantes = dict(self.variantes)
		c.formas = dict(self._formas) if getattr(self.motor, "conservar_formas", False) else {}
		self._carga = c
		self._objetivo = (c.pack, c.ajustes)
		threading.Thread(target=self._trabajar, args=(c,), name="carga-sonidos", daemon=True).start()
		if avisar:
			self._avisar("inicio", c, 0)

	def _trabajar(self, c: _Carga) -> None:
		"""Hilo de trabajo: el plan (qué archivo va con cada clave) y después las claves, en varios hilos."""
		try:
			plan = self._planificar(c)
			c.plan = plan
			necesarias = {(f, cl in c.claves_estereo) for cl, fs in plan["grupos"] for f in (fs if fs is not None else ["sint:" + cl])}
			c.formas = {k: v for k, v in c.formas.items() if k in necesarias}     # las demás no hacen falta (memoria)
			c.total = len(plan["grupos"])
			pendientes: queue.SimpleQueue = queue.SimpleQueue()
			for g in plan["grupos"]:
				pendientes.put(g)

			def obrero():
				while not c.cancelada.is_set():
					try:
						g = pendientes.get_nowait()
					except queue.Empty:
						return
					try:
						item = self._preparar_grupo(c, g)
					except Exception:
						log.exception("No se pudo preparar el sonido %s", g[0])
						item = self._sustituto(c, g[0])
					self._entregar(c, item)
			hilos = [threading.Thread(target=obrero, name="carga-sonidos", daemon=True) for _ in range(max(1, min(c.hilos, os.cpu_count() or 2)))]
			for h in hilos:
				h.start()
			for h in hilos:
				h.join()
		except Exception:
			log.exception("No se pudo preparar la carga de sonidos")
		finally:
			c.lista = True

	def _entregar(self, c: _Carga, item) -> None:
		"""Deja una clave preparada en la cola; si está llena, espera (sin pasar de la memoria acotada) salvo que se cancele."""
		while not c.cancelada.is_set():
			try:
				c.cola.put(item, timeout=0.1)
				return
			except queue.Full:
				continue

	def _planificar(self, c: _Carga) -> dict:
		"""Qué archivos van con cada clave, sin leer ninguno. No toca el banco: va en el hilo de trabajo."""
		from ..nucleo import mods
		serie = rutas.sonidos() / "serie"
		pack = ruta_pack(c.pack)
		con_pack = pack is not None and pack.is_dir()
		mods_sonidos = list(reversed(mods.carpetas("sonidos")))   # el último mod de la lista gana
		# Un mod puede traer sus sonidos en la versión de un pack (packs/real_cc0/...): con ese pack elegido, ganan
		# a los sintéticos del mod; con el pack de serie («sonidos generados») suenan los sintéticos.
		mods_pack = [x for x in reversed(mods.carpetas("packs", c.pack)) if c.pack and c.pack != "serie"
					 and (pack is None or x.resolve() != pack.resolve())]
		indices: dict = {}

		def indice(carpeta) -> _Indice:
			i = indices.get(carpeta)
			if i is None:
				i = indices[carpeta] = _Indice(carpeta)
			return i
		# Sonidos propios de un arma que trae el pack o un mod sin estar en el catálogo: «cerrojo_mosin_nagant.ogg» suena
		# como cerrojo solo con el Mosin-Nagant (foro, 1.4.7). Se buscan en cada carga, porque cambian con el pack.
		entradas = {k: e for k, e in c.entradas.items() if not e.get("_por_arma")}
		carpetas = [x for x in [pack if con_pack else None, *mods_pack, *mods_sonidos] if x is not None and x.is_dir()]
		for k in sorted(self._claves_por_arma(carpetas, indice)):
			if k not in entradas:
				entradas[k] = {"clave": k, "descripcion": k, "opcional": True, "_por_arma": True}
		prestados: list = []
		grupos: list = []
		for clave in entradas:
			if c.cancelada.is_set():
				break
			if entradas[clave].get("sintetico"):
				grupos.append((clave, None))
				continue
			lista = self._buscar(indice, pack if con_pack else None, mods_pack, mods_sonidos, serie, clave, entradas, prestados)
			grupos.append((clave, [str(a) for a in lista]))
		return {"entradas": entradas, "grupos": grupos, "prestados": prestados}

	@staticmethod
	def _toma(clave: str, i: int) -> str:
		return clave if i == 0 else f"{clave}#{i + 1}"

	def _preparar_grupo(self, c: _Carga, g) -> tuple:
		"""Lee, decodifica y ecualiza las tomas de una clave (en un hilo de trabajo). Nada de esto toca el motor."""
		clave, archivos = g
		e = c.plan["entradas"].get(clave, {})
		estereo = clave in c.claves_estereo
		fuentes = ["sint:" + clave] if archivos is None else archivos
		# ¿Ya está puesta tal cual (mismo archivo, mismos ajustes)? Entonces no hay nada que hacer.
		if fuentes and c.variantes.get(clave) == len(fuentes) and all(
				c.puesto.get(self._toma(clave, i)) == ((f, estereo), c.ajustes) for i, f in enumerate(fuentes)):
			return ("igual", clave, len(fuentes))
		forma_de = getattr(self.motor, "forma", None)
		preparar = getattr(self.motor, "preparar", None)
		tomas = []
		for f in fuentes:
			if c.cancelada.is_set():
				return ("nada", clave)
			fs = c.formas.get((f, estereo))
			if fs is None:
				if archivos is None:
					w = sintetizar_navegacion(clave)
					if w is None:
						return ("nada", clave)
					bruto, sr = _i16(w), SR
				else:
					r = cargar_archivo(f)
					if r is None:
						continue
					bruto, sr = r
				fs = (forma_de(clave, bruto, sr) if forma_de else bruto, sr)
			nombre = self._toma(clave, len(tomas))
			listo = preparar(nombre, fs[0], fs[1], c.ajustes) if preparar else None
			tomas.append((nombre, (f, estereo), fs, listo))
		if not tomas:
			if e.get("opcional"):
				return ("vacia", clave)         # voces opcionales: si no hay grabación, no suenan (nada de pitidos)
			return self._sustituto(c, clave)
		return ("tomas", clave, tomas)

	def _sustituto(self, c: _Carga, clave: str) -> tuple:
		"""Falta el archivo de serie (o no se ha podido leer): un sustituto sintetizado, para no quedarse mudo."""
		e = (c.plan or {}).get("entradas", {}).get(clave) or {"clave": clave}
		bruto = _i16(sintetizar_sustituto(e))
		forma_de = getattr(self.motor, "forma", None)
		preparar = getattr(self.motor, "preparar", None)
		fs = (forma_de(clave, bruto, SR) if forma_de else bruto, SR)
		fuente = ("sust:" + clave, clave in c.claves_estereo)
		return ("tomas", clave, [(clave, fuente, fs, preparar(clave, fs[0], SR, c.ajustes) if preparar else None)])

	def _instalar(self, c: _Carga, item) -> None:
		"""Hilo principal: pone en el motor todas las tomas de una clave de golpe (y quita las que sobran)."""
		c.hechos += 1
		tipo, clave = item[0], item[1]
		if tipo == "nada":
			return
		if tipo == "igual":
			self.variantes[clave] = item[2]
			return
		if tipo == "vacia":
			for nombre in list(self._tomas_de.get(clave, ())):
				self._quitar(nombre)
			self.variantes[clave] = 0
			return
		nuevas = set()
		conservar = getattr(self.motor, "conservar_formas", False)
		for nombre, fuente, fs, listo in item[2]:
			if listo is None:
				self.motor.registrar(nombre, fs[0], fs[1])          # un motor sin preparar() (pruebas)
			else:
				self.motor.instalar(nombre, listo)
			self._apuntar(nombre, (fuente, c.ajustes))
			if conservar:
				self._formas[fuente] = fs
			nuevas.add(nombre)
		for nombre in list(self._tomas_de.get(clave, ())):
			if nombre not in nuevas:
				self._quitar(nombre)                                 # una toma que el pack nuevo no trae
		self._tomas_de[clave] = nuevas
		self.variantes[clave] = len(nuevas)

	def _apuntar(self, nombre: str, firma) -> None:
		viejo = self._puesto.get(nombre)
		self._puesto[nombre] = firma
		self._tomas_de.setdefault(nombre.split("#")[0], set()).add(nombre)
		self._usos[firma[0]] = self._usos.get(firma[0], 0) + 1
		if viejo is not None:
			self._soltar_fuente(viejo[0])

	def _soltar_fuente(self, fuente) -> None:
		n = self._usos.get(fuente, 0) - 1
		if n > 0:
			self._usos[fuente] = n
		else:
			self._usos.pop(fuente, None)
			self._formas.pop(fuente, None)                          # nadie la usa: fuera de la memoria

	def _quitar(self, nombre: str) -> None:
		viejo = self._puesto.pop(nombre, None)
		self._tomas_de.get(nombre.split("#")[0], set()).discard(nombre)
		if viejo is not None:
			self._soltar_fuente(viejo[0])
		quitar = getattr(self.motor, "quitar", None)
		if quitar is not None:
			quitar(nombre)

	def _terminar(self, c: _Carga) -> None:
		self._carga = None
		plan = c.plan
		if plan is None:
			log.warning("La carga de sonidos no ha podido hacer el plan; se quedan los sonidos de antes")
			self._objetivo = None
			return
		claves = {g[0] for g in plan["grupos"]}
		for clave in list(self._tomas_de):
			if clave not in claves:                                  # claves de arma del pack anterior
				for nombre in list(self._tomas_de[clave]):
					self._quitar(nombre)
				self._tomas_de.pop(clave, None)
				self.variantes.pop(clave, None)
		self.entradas = plan["entradas"]
		self.prestados = plan["prestados"]
		self.rutas = {n: f[0][0] for n, f in self._puesto.items() if not f[0][0].startswith(("sint:", "sust:"))}
		self.faltan = [g[0] for g in plan["grupos"] if str((self._puesto.get(g[0]) or (("",),))[0][0]).startswith("sust:")]
		if self.faltan:
			log.warning("Sonidos de serie que faltan (se usa un sustituto sintetizado): %s", ", ".join(self.faltan))
		log.info("Sonidos cargados (%s, pack %s): %d claves en %.2f s", c.motivo, c.pack, c.total, time.perf_counter() - c.t0)
		if c.avisar:
			self._avisar("fin", c, 100)

	def _cadena(self, clave: str, entradas: dict | None = None) -> list[str]:
		"""La clave y sus respaldos («disparo_mg42» -> «disparo_ametralladora_pesada»...), sin repetir."""
		entradas = self.entradas if entradas is None else entradas
		out = [clave]
		while len(out) < 5:
			r = entradas.get(out[-1], {}).get("respaldo")
			if not r or r in out:
				break
			out.append(r)
		return out

	def _buscar(self, indice, pack, mods_pack, mods_sonidos, serie, clave: str, entradas: dict, prestados: list) -> list:
		"""Los archivos de un sonido. Primero el pack (la clave y, si no la trae, su respaldo: así un pack de grabaciones
		reales no mezcla un sonido sintético entre los reales), luego los de serie con el mismo orden."""
		cadena = self._cadena(clave, entradas)
		# 1) la clave exacta: en el pack y, si no, en los mods (un sonido nuevo de un mod gana al respaldo del pack);
		# 2) los respaldos, en el mismo orden; 3) los de serie.
		for c in cadena:
			if pack is not None:
				a = indice(pack).archivos(c)
				if a:
					return a
			for carpeta_mod in mods_pack:          # la versión de ese mismo pack que trae un mod (sus grabaciones reales)
				a = indice(carpeta_mod).archivos(c)
				if a:
					return a
			for carpeta_mod in mods_sonidos:
				a = indice(carpeta_mod).archivos(c)
				if a:
					return a
		for c in cadena:
			a = indice(serie).archivos(c)
			if a:
				if c != clave:
					prestados.append(clave)
				return a
		return []

	# 1.4.9: ambientes que se colocan en puntos del mundo (tienen que ser mono); las demás camas «amb_» siguen en estéreo.
	AMBIENTES_SITUADOS = {"amb_batalla_lejana", "amb_noche", "amb_fauna_dia", "amb_fauna_noche", "amb_cigarras"}

	def _claves_por_arma(self, carpetas, indice) -> set:
		"""Las claves «<sonido>_<id de arma>» que hay como archivo en el pack, en las versiones de ese pack que traen los
		mods y en los sonidos de los mods."""
		try:
			from ..simulacion import datos
			armas = set(datos.armas())
		except Exception:
			return set()
		out = set()
		for c in carpetas:
			for nombre in indice(c).nombres:
				base = os.path.splitext(nombre)[0].split("__")[0]
				for prefijo in PREFIJOS_POR_ARMA:
					if base.startswith(prefijo) and base[len(prefijo):] in armas:
						out.add(base)
		return out

	def de_arma(self, sonido: str, arma: str, otra: str | None = None) -> str | None:
		"""El sonido «sonido» de un arma: el suyo propio si el pack lo trae («cerrojo_mosin_nagant»); si no, ``otra`` (el
		que dice armas.json); si no, el propio de su arma base; y si no, el genérico. None si no hay ninguno."""
		from ..simulacion import datos
		todas = datos.armas()
		if self.variantes.get(f"{sonido}_{arma}"):
			return f"{sonido}_{arma}"
		if otra and self.variantes.get(otra):
			return otra
		vistos = {arma}
		a = (todas.get(arma) or {}).get("base") if isinstance(todas.get(arma), dict) else None
		while a and a not in vistos:
			vistos.add(a)
			if self.variantes.get(f"{sonido}_{a}"):
				return f"{sonido}_{a}"
			a = (todas.get(a) or {}).get("base") if isinstance(todas.get(a), dict) else None
		return sonido if self.variantes.get(sonido) else None

	def clave(self, clave: str) -> str:
		n = self.variantes.get(clave, 0)
		if n <= 1 or (not self.armas_variadas and es_arma(clave)):
			return clave                             # la misma arma suena siempre igual (sin tomas de otro tiro)
		i = self.rng.randrange(n)
		return clave if i == 0 else f"{clave}#{i + 1}"

	def descripcion(self, clave: str) -> str:
		e = self.entradas.get(clave)
		return tr(e["descripcion"]) if e else clave

	def grupos(self) -> dict[str, list[dict]]:
		out: dict = {}
		for e in self.entradas.values():
			out.setdefault(e.get("grupo") or tr("Otros"), []).append(e)
		return out
