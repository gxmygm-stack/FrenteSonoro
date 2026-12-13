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
import random

import numpy as np

from ..nucleo import registro, rutas
from ..nucleo.cifrado import existe, leer_json
from ..nucleo.i18n import tr
from .motor import SR, MotorAudio, leer_en_paralelo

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


class Banco:
	def __init__(self, motor: MotorAudio, pack: str = "serie"):
		self.motor = motor
		self.pack = pack
		self.variantes: dict[str, int] = {}
		self.entradas = {e["clave"]: e for e in catalogo()}
		self.faltan: list[str] = []
		self.prestados: list[str] = []
		self.rng = random.Random()
		self.armas_variadas = False                  # audio.tomas_variadas_armas
		self.cargar()

	def _archivos(self, carpeta, clave):
		out = []
		for ext in EXTENSIONES:
			p = carpeta / f"{clave}{ext}"
			if p.exists():
				out.append(p)
				break
		for ext in EXTENSIONES:
			out += sorted(carpeta.glob(f"{clave}__*{ext}"))
		return out

	def _cadena(self, clave: str) -> list[str]:
		"""La clave y sus respaldos («disparo_mg42» -> «disparo_ametralladora_pesada»...), sin repetir."""
		out = [clave]
		while len(out) < 5:
			r = self.entradas.get(out[-1], {}).get("respaldo")
			if not r or r in out:
				break
			out.append(r)
		return out

	def _buscar(self, pack, serie, clave: str) -> list:
		"""Los archivos de un sonido. Primero el pack (la clave y, si no la trae, su respaldo: así un pack de grabaciones
		reales no mezcla un sonido sintético entre los reales), luego los de serie con el mismo orden."""
		cadena = self._cadena(clave)
		con_pack = pack is not None and pack.is_dir()
		# 1) la clave exacta: en el pack y, si no, en los mods (un sonido nuevo de un mod gana al respaldo del pack);
		# 2) los respaldos, en el mismo orden; 3) los de serie.
		for c in cadena:
			if con_pack:
				a = self._archivos(pack, c)
				if a:
					return a
			for carpeta_mod in self._mods_pack:     # la versión de ese mismo pack que trae un mod (sus grabaciones reales)
				a = self._archivos(carpeta_mod, c)
				if a:
					return a
			for carpeta_mod in self._mods:

				a = self._archivos(carpeta_mod, c)
				if a:
					return a

		for c in cadena:
			a = self._archivos(serie, c)
			if a:
				if c != clave:
					self.prestados.append(clave)
				return a
		return []

	# 1.4.9: ambientes que se colocan en puntos del mundo (tienen que ser mono); las demás camas «amb_» siguen en estéreo.
	AMBIENTES_SITUADOS = {"amb_batalla_lejana", "amb_noche", "amb_fauna_dia", "amb_fauna_noche", "amb_cigarras"}

	def cargar(self) -> None:
		serie = rutas.sonidos() / "serie"
		pack = ruta_pack(self.pack)
		# Las camas de ambiente se quedan en estéreo en el motor OpenAL (se anclan al mundo con sus dos canales).
		self.motor.claves_estereo = {k for k, e in self.entradas.items() if k.startswith("amb_") and e.get("bucle")
									 and k not in self.AMBIENTES_SITUADOS}

		self.faltan = []
		self.prestados = []
		from ..nucleo import mods
		self._mods = list(reversed(mods.carpetas("sonidos")))   # el último mod de la lista gana
		# Un mod puede traer sus sonidos en la versión de un pack (packs/real_cc0/...): con ese pack elegido, ganan
		# a los sintéticos del mod; con el pack de serie («sonidos generados») suenan los sintéticos.
		self._mods_pack = [c for c in reversed(mods.carpetas("packs", self.pack)) if self.pack and self.pack != "serie"
						   and (pack is None or c.resolve() != pack.resolve())]



		# Sonidos propios de un arma que trae el pack o un mod sin estar en el catálogo: «cerrojo_mosin_nagant.ogg» suena
		# como cerrojo solo con el Mosin-Nagant (foro, 1.4.7). Se buscan en cada carga, porque cambian con el pack.
		self.entradas = {k: e for k, e in self.entradas.items() if not e.get("_por_arma")}
		for k in self._claves_por_arma(pack):
			if k not in self.entradas:
				self.entradas[k] = {"clave": k, "descripcion": k, "opcional": True, "_por_arma": True}

		# Primero se decide qué archivo va con cada clave; luego se leen todos a la vez en varios hilos.
		archivos_de: dict = {}
		for clave, e in self.entradas.items():
			if not e.get("sintetico"):
				archivos_de[clave] = self._buscar(pack, serie, clave)
		self.rutas: dict = {}
		todos = [(clave if i == 0 else f"{clave}#{i + 1}", str(a)) for clave, lista in archivos_de.items() for i, a in enumerate(lista)]
		leidos = dict(zip((n for n, _ in todos), leer_en_paralelo([r for _, r in todos])))
		for nombre, ruta in todos:
			if leidos.get(nombre) is not None:
				self.rutas[nombre] = ruta
		for clave, e in self.entradas.items():
			if e.get("sintetico"):
				w = sintetizar_navegacion(clave)
				if w is not None:
					self.motor.registrar(clave, _i16(w), SR)
					self.variantes[clave] = 1
				continue
			archivos = archivos_de[clave]

			n = 0
			for i, a in enumerate(archivos):
				nombre = clave if i == 0 else f"{clave}#{i + 1}"
				r = leidos.get(nombre)
				if r is not None:
					self.motor.registrar(nombre, r[0], r[1])
					n += 1

			if n == 0 and e.get("opcional"):
				self.variantes[clave] = 0          # voces opcionales: si no hay grabación, no suenan (nada de pitidos)
				continue
			if n == 0:
				self.faltan.append(clave)
				self.motor.registrar(clave, _i16(sintetizar_sustituto(e)), SR)
				n = 1

			self.variantes[clave] = n
		if self.faltan:
			log.warning("Sonidos de serie que faltan (se usa un sustituto sintetizado): %s", ", ".join(self.faltan))

	def _claves_por_arma(self, pack) -> set:
		"""Las claves «<sonido>_<id de arma>» que hay como archivo en el pack, en las versiones de ese pack que traen los
		mods y en los sonidos de los mods."""
		try:
			from ..simulacion import datos
			armas = set(datos.armas())
		except Exception:
			return set()
		carpetas = [c for c in [pack, *self._mods_pack, *self._mods] if c is not None and c.is_dir()]
		out = set()
		for c in carpetas:
			for a in c.iterdir():
				if a.suffix.lower() not in EXTENSIONES:
					continue
				base = a.stem.split("__")[0]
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
