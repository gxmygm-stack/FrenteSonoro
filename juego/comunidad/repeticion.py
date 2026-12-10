"""Repeticiones y modo espectador.

- ``Grabador``: guarda una partida (local o del servidor) en data/repeticiones/<fecha>_<mapa>.fsrep: una cabecera, un
  cuadro con todo el campo de batalla cinco veces por segundo y todos los eventos de la simulación. Es JSON por líneas
  comprimido con gzip (unos pocos MB por partida).
- ``vista``: de un cuadro completo saca lo que oiría quien mira: pegado a un soldado (lo que él sabe, desde donde él
  está) o con el oyente libre (una cámara que se mueve con las teclas de andar y girar). Sirve igual para volver a oír
  una repetición y para el espectador en red, que recibe del servidor estas vistas.
- ``FuenteRepeticion``: la misma interfaz que FuenteLocal y FuenteRemota, así la pantalla de la partida reproduce la
  repetición con todo su sonido 3D. Pausa, velocidad (de 0,5 a 8), saltos de 30 segundos, seguir a otro soldado y
  oyente libre.
"""
from __future__ import annotations

import datetime
import gzip
import json
import math
import time
from collections import deque

from .. import VERSION
from ..nucleo import registro, rutas
from ..nucleo.i18n import tr
from ..simulacion.entidades import Entrada

log = registro.log("repeticion")
HZ_CUADRO = 5.0
EXTENSION = ".fsrep"
VELOCIDADES = (0.5, 1.0, 2.0, 4.0, 8.0)
PRIVADOS_ESPECTADOR = {"daño", "acierto", "bala_pasa", "granada_cerca", "sin_municion", "aviso", "kit", "bloqueado", "perdida", "asiento",
					   "vehiculo_daño", "carga_colocada", "eliminacion_silenciosa"}


def carpeta(crear: bool = True):
	c = rutas.data() / "repeticiones"
	if crear:
		c.mkdir(parents=True, exist_ok=True)
	return c


def listar() -> list[dict]:
	"""Las repeticiones guardadas, la más nueva primero: {ruta, nombre, fecha, mapa, modo, duracion}."""
	out = []
	if not carpeta(False).is_dir():
		return out
	for r in sorted(carpeta().glob("*" + EXTENSION), key=lambda p: p.stat().st_mtime, reverse=True):
		try:
			with gzip.open(r, "rt", encoding="utf-8") as f:
				cab = json.loads(f.readline())
			out.append({"ruta": r, "nombre": cab.get("titulo", r.stem), "fecha": cab.get("fecha", ""), "mapa": cab.get("ficha_mapa", {}).get("nombre", ""),
						"modo": cab.get("modo", ""), "origen": cab.get("origen", "local")})
		except (OSError, ValueError, EOFError):
			log.info("Repetición ilegible: %s", r)
	return out


def podar(maximo: int) -> None:
	if not carpeta(False).is_dir():
		return
	todas = sorted(carpeta().glob("*" + EXTENSION), key=lambda p: p.stat().st_mtime, reverse=True)
	for r in todas[max(1, int(maximo)):]:
		try:
			r.unlink()
		except OSError:
			pass


# ====================================================================== el cuadro completo
def cuadro(sim) -> dict:
	"""Todo el campo de batalla en un momento: lo que se graba y lo que el servidor usa para los espectadores."""
	m = sim.modo
	return {
		"t": round(sim.t, 2),
		"soldados": [s.a_dict(completo=True) for s in sim.soldados.values()],
		"vehiculos": [v.a_dict() for v in sim.vehiculos.values()],
		"banderas": [{"nombre": b["nombre"], "pos": b["pos"], "dueño": b["dueño"], "progreso": round(b["progreso"], 3), "disputa": b.get("disputa", False),
					  "radio": b.get("radio", 14), "presentes": b.get("presentes", {})} for b in sim.banderas],
		"tickets": dict(sim.tickets), "objetivos": [o.a_dict() for o in sim.objetivos.values()],
		"terminada": sim.terminada, "ganador": sim.ganador, "motivo": sim.motivo_fin, "modo": getattr(m, "id", ""),
		"hora": sim.opciones.get("hora", "dia"), "clima": sim.opciones.get("clima", "despejado"),
		"nombres_equipo": {eq: sim.nombre_equipo(eq) for eq in ("A", "B")},
	}


def _interpolar(a: dict, b: dict, f: float) -> dict:
	"""Un cuadro entre dos: posiciones y rumbos suavizados para que el sonido no vaya a saltos."""
	if f <= 0 or a is b:
		return a
	out = dict(b if f >= 0.5 else a)
	prev = {s["id"]: s for s in a["soldados"]}
	sold = []
	for s in b["soldados"]:
		p = prev.get(s["id"])
		if p is not None and p.get("vivo") and s.get("vivo") and math.dist(p["pos"][:2], s["pos"][:2]) < 40:
			s = dict(s, pos=[p["pos"][i] + (s["pos"][i] - p["pos"][i]) * f for i in range(3)])
		sold.append(s)
	out["soldados"] = sold
	prevv = {v["id"]: v for v in a["vehiculos"]}
	vs = []
	for v in b["vehiculos"]:
		p = prevv.get(v["id"])
		if p is not None and math.dist(p["pos"][:2], v["pos"][:2]) < 200:
			v = dict(v, pos=[p["pos"][i] + (v["pos"][i] - p["pos"][i]) * f for i in range(3)])
		vs.append(v)
	out["vehiculos"] = vs
	return out


class Camara:
	def __init__(self, pos=(0.0, 0.0, 1.7), rumbo: float = 0.0):
		self.pos = [float(pos[0]), float(pos[1]), float(pos[2]) if len(pos) > 2 else 1.7]
		self.rumbo = float(rumbo)

	def mover(self, e: Entrada, dt: float, mapa=None) -> None:
		self.rumbo = (self.rumbo + float(e.giro_delta or 0.0) + float(e.giro or 0.0) * 90.0 * dt) % 360
		v = 15.0 if e.correr else 6.0
		r = math.radians(self.rumbo)
		fx, fy = math.sin(r), math.cos(r)
		self.pos[0] += (fx * e.adelante + fy * e.lateral) * v * dt
		self.pos[1] += (fy * e.adelante - fx * e.lateral) * v * dt
		if mapa is not None:
			t = float(getattr(mapa, "tamano", 0) or 0)
			if t:
				self.pos[0] = max(0.0, min(t, self.pos[0]))
				self.pos[1] = max(0.0, min(t, self.pos[1]))
			try:
				self.pos[2] = float(mapa.suelo(self.pos[0], self.pos[1])[0]) + 1.7
			except Exception:
				pass


def vista(c: dict, foco: int | None, camara: Camara | None) -> dict:
	"""La instantánea de quien mira: pegado a ``foco`` o, sin foco, desde la cámara libre. El «yo» lleva el id -1."""
	soldados = c.get("soldados", [])
	yo = None
	if foco is not None:
		for s in soldados:
			if s["id"] == foco:
				yo = dict(s, id=-1, vivo=True, espectando=s["id"], muerto=not s.get("vivo"))
				break
	if yo is None:
		cam = camara or Camara()
		yo = {"id": -1, "nombre": tr("Espectador"), "equipo": "A", "clase": "reconocimiento", "bot": False, "pos": list(cam.pos), "rumbo": cam.rumbo, "cabeceo": 0.0,
			  "vivo": True, "postura": "pie", "vehiculo": None, "asiento": 0, "nadando": False, "cayendo": "", "vel": 0.0, "mov": False, "arma": "",
			  "escuadra": 0, "vida": 100.0, "ranuras": [], "arma_actual": 0, "recargando_hasta": 0.0, "puntos": 0, "bajas": 0, "muertes": 0, "capturas": 0,
			  "t_muerte": -999.0, "planta": 0, "dir_daño": None, "ultimo_daño": -99.0, "espectando": None}
	yo["espera"] = 0.0
	otros = []
	for s in soldados:
		if s["id"] == foco:
			continue
		d = {k: s.get(k) for k in ("id", "nombre", "equipo", "clase", "bot", "pos", "rumbo", "cabeceo", "vivo", "postura", "vehiculo", "asiento", "nadando",
								  "cayendo", "vel", "mov", "arma", "escuadra")}
		d.update(detectado=s.get("equipo") != yo.get("equipo"), marcado=False, vida=s.get("vida", 100))
		otros.append(d)
	return {"t": c.get("t", 0.0), "yo": yo, "soldados": otros, "vehiculos": c.get("vehiculos", []), "banderas": c.get("banderas", []),
			"tickets": c.get("tickets", {}), "objetivos": c.get("objetivos", []), "proyectiles": [], "kits": [], "minas": [],
			"terminada": c.get("terminada", False), "ganador": c.get("ganador", ""), "motivo": c.get("motivo", ""), "modo": c.get("modo", ""),
			"hora": c.get("hora", "dia"), "clima": c.get("clima", "despejado"), "alarma": False, "sospecha": 0.0, "sigilo": False, "personajes": [],
			"espectador": True}


def filtrar(eventos: list[dict], c: dict, foco: int | None, pos) -> list[dict]:
	"""Los eventos que oye quien mira (por distancia, como un jugador) con los nombres puestos y el foco como «yo»."""
	from ..red.instantanea import ALCANCE_EVENTO
	nombres = {s["id"]: (s["nombre"], s["equipo"]) for s in c.get("soldados", [])}
	out = []
	for e in eventos:
		t = e.get("tipo")
		para = e.get("para")
		if t in PRIVADOS_ESPECTADOR or para is not None:
			if para != foco or foco is None:
				continue
		elif e.get("pos") is not None and t in ALCANCE_EVENTO and pos is not None:
			alcance = ALCANCE_EVENTO[t]
			p = e["pos"]
			if alcance <= 0 or math.dist((p[0], p[1]), (pos[0], pos[1])) > alcance:
				continue
		e = dict(e)
		if t == "muerte":
			e["victima_nombre"] = nombres.get(e.get("victima"), ("", ""))[0]
			a = nombres.get(e.get("asesino"))
			e["asesino_nombre"] = a[0] if a else ""
			e["asesino_equipo"] = a[1] if a else ""
		elif "quien" in e:
			q = nombres.get(e.get("quien"))
			e["quien_nombre"] = q[0] if q else ""
			e["quien_equipo"] = q[1] if q else ""
		if foco is not None:
			for k in ("para", "quien", "victima", "asesino"):
				if e.get(k) == foco:
					e[k] = -1
		out.append(e)
	return out


def marcador_de(c: dict) -> dict:
	eqs = {}
	for eq in ("A", "B"):
		ss = sorted((s for s in c.get("soldados", []) if s.get("equipo") == eq), key=lambda s: -s.get("puntos", 0))
		eqs[eq] = {"nombre": c.get("nombres_equipo", {}).get(eq, eq), "tickets": c.get("tickets", {}).get(eq, 0),
				   "banderas": sum(1 for b in c.get("banderas", []) if b.get("dueño") == eq),
				   "jugadores": [{"id": s["id"], "nombre": s["nombre"], "puntos": s.get("puntos", 0), "bajas": s.get("bajas", 0), "muertes": s.get("muertes", 0),
								  "bot": s.get("bot", True), "vivo": s.get("vivo"), "clase": s.get("clase", "")} for s in ss]}
	return eqs


# ====================================================================== grabar
class Grabador:
	def __init__(self, sim, ficha_mapa: dict, titulo: str = "", origen: str = "local", jugador: int | None = None, modo: str = ""):
		self.sim = sim
		ahora = datetime.datetime.now()
		ident = "".join(ch for ch in str(ficha_mapa.get("id", "mapa")) if ch.isalnum() or ch in "_-")[:40]
		self.ruta = carpeta() / f"{ahora:%Y%m%d_%H%M%S}_{origen}_{ident}{EXTENSION}"
		self._f = gzip.open(self.ruta, "wt", encoding="utf-8", compresslevel=5)
		cab = {"k": "cab", "formato": 1, "version": VERSION, "fecha": ahora.isoformat(timespec="seconds"), "origen": origen, "ficha_mapa": ficha_mapa,
			   "modo": modo or getattr(sim.modo, "id", ""), "jugador": jugador,
			   "titulo": titulo or tr("{m}, {f}").format(m=ficha_mapa.get("nombre", ""), f=ahora.strftime("%d/%m/%Y %H:%M"))}
		self._escribir(cab)
		self._t_cuadro = -99.0
		self.cerrado = False

	def _escribir(self, d: dict) -> None:
		self._f.write(json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n")

	def paso(self, eventos: list[dict]) -> None:
		if self.cerrado:
			return
		try:
			if eventos:
				self._escribir({"k": "e", "t": round(self.sim.t, 3), "l": eventos})
			if self.sim.t - self._t_cuadro >= 1.0 / HZ_CUADRO:
				self._t_cuadro = self.sim.t
				self._escribir({"k": "c", "c": cuadro(self.sim)})
		except (OSError, ValueError, TypeError):
			log.warning("No se puede seguir grabando la repetición", exc_info=True)
			self.cerrar()

	def cerrar(self) -> None:
		if self.cerrado:
			return
		self.cerrado = True
		try:
			self._escribir({"k": "fin", "t": round(self.sim.t, 3)})
			self._f.close()
		except (OSError, ValueError):
			log.debug("Repetición cerrada con fallos", exc_info=True)


# ====================================================================== volver a oír
class FuenteRepeticion:
	"""Reproduce una repetición con la interfaz de las fuentes de la partida."""
	en_red = False
	es_repeticion = True
	es_espectador = True

	def __init__(self, ruta):
		self.cabecera: dict = {}
		self.cuadros: list[dict] = []
		self._lista_ev: list[tuple[float, list]] = []
		with gzip.open(ruta, "rt", encoding="utf-8") as f:
			for linea in f:
				try:
					d = json.loads(linea)
				except ValueError:
					break                    # repetición cortada (el juego se cerró de golpe): vale hasta aquí
				k = d.get("k")
				if k == "cab":
					self.cabecera = d
				elif k == "c":
					self.cuadros.append(d["c"])
				elif k == "e":
					self._lista_ev.append((float(d["t"]), d["l"]))
		if not self.cuadros:
			raise ValueError(tr("La repetición está vacía."))
		self.ficha_mapa = self.cabecera.get("ficha_mapa", {})
		from ..mundo import catalogo
		self.mapa = catalogo.construir(self.ficha_mapa)
		self.jugador_id = -1
		self.t0 = self.cuadros[0]["t"]
		self.t_fin = self.cuadros[-1]["t"]
		self.t = self.t0
		self.velocidad = 1.0
		self.pausada = False
		self.pausa_usuario = False
		self.conectado = True
		self.mensaje_estado = ""
		self.info = {"servidor": tr("Repetición")}
		jug = self.cabecera.get("jugador")
		ids = [s["id"] for s in self.cuadros[0]["soldados"]]
		self.foco: int | None = jug if jug in ids else None
		primero = next((s for s in self.cuadros[0]["soldados"] if not s.get("bot")), None)
		if self.foco is None and primero is not None:
			self.foco = primero["id"]
		self.camara = Camara((self.mapa.tamano / 2, self.mapa.tamano / 2, 1.7))
		self._i_ev = 0
		self._i_cuadro = 0
		self._pendientes: deque = deque()
		self._entrada = Entrada(acciones=[])
		self.estado = self._vista()

	# ------------------------------------------------------------------ la interfaz de las fuentes
	def enviar(self, e: Entrada) -> None:
		self._entrada = e

	def chat(self, texto: str, equipo: bool) -> None:
		pass

	def _cuadro_en(self, t: float) -> dict:
		while self._i_cuadro + 1 < len(self.cuadros) and self.cuadros[self._i_cuadro + 1]["t"] <= t:
			self._i_cuadro += 1
		while self._i_cuadro > 0 and self.cuadros[self._i_cuadro]["t"] > t:
			self._i_cuadro -= 1
		a = self.cuadros[self._i_cuadro]
		if self._i_cuadro + 1 < len(self.cuadros):
			b = self.cuadros[self._i_cuadro + 1]
			f = (t - a["t"]) / max(1e-6, b["t"] - a["t"])
			return _interpolar(a, b, max(0.0, min(1.0, f)))
		return a

	def _vista(self) -> dict:
		c = self._cuadro_en(self.t)
		v = vista(c, self.foco, self.camara)
		if self.t < self.t_fin:
			v["terminada"] = False             # el final solo al llegar al final de la grabación
		return v

	def actualizar(self, dt: float) -> None:
		if self.foco is None:
			self.camara.mover(self._entrada, dt, self.mapa)
		if self.pausada or self.pausa_usuario:
			self.estado = self._vista()
			return
		antes = self.t
		self.t = min(self.t_fin, self.t + dt * self.velocidad)
		c = self._cuadro_en(self.t)
		pos = None
		if self.foco is not None:
			s = next((x for x in c["soldados"] if x["id"] == self.foco), None)
			pos = s["pos"] if s else None
		else:
			pos = self.camara.pos
		while self._i_ev < len(self._lista_ev) and self._lista_ev[self._i_ev][0] <= self.t:
			t_ev, lista = self._lista_ev[self._i_ev]
			if t_ev > antes - 0.5:
				self._pendientes.extend(filtrar(lista, c, self.foco, pos))
			self._i_ev += 1
		self.estado = self._vista()

	def eventos(self) -> list[dict]:
		out = list(self._pendientes)
		self._pendientes.clear()
		return out

	def marcador(self) -> dict:
		return marcador_de(self._cuadro_en(self.t))

	def cerrar(self) -> None:
		pass

	# ------------------------------------------------------------------ mandos de la repetición
	def saltar(self, segundos: float) -> None:
		self.t = max(self.t0, min(self.t_fin, self.t + segundos))
		self._i_ev = 0
		while self._i_ev < len(self._lista_ev) and self._lista_ev[self._i_ev][0] <= self.t:
			self._i_ev += 1
		self._pendientes.clear()
		self.estado = self._vista()

	def poner_velocidad(self, v: float) -> None:
		self.velocidad = float(v)

	def soldados(self) -> list[dict]:
		return sorted(self._cuadro_en(self.t)["soldados"], key=lambda s: (s.get("bot", True), s.get("equipo", ""), s.get("nombre", "")))

	def seguir(self, delta: int) -> str:
		lista = [s for s in self.soldados()]
		if not lista:
			return ""
		ids = [s["id"] for s in lista]
		i = ids.index(self.foco) if self.foco in ids else -1
		s = lista[(i + delta) % len(lista)]
		self.foco = s["id"]
		self.estado = self._vista()
		return s["nombre"]

	def libre(self) -> None:
		if self.foco is not None:
			yo = self.estado.get("yo") or {}
			self.camara = Camara(yo.get("pos", self.camara.pos), yo.get("rumbo", 0.0))
		self.foco = None
		self.estado = self._vista()

	def posicion_texto(self) -> str:
		def mmss(s):
			s = int(max(0, s))
			return f"{s // 60}:{s % 60:02d}"
		return tr("Minuto {a} de {b}.").format(a=mmss(self.t - self.t0), b=mmss(self.t_fin - self.t0))


def reloj() -> float:
	return time.monotonic()
