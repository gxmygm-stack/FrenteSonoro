"""Guerra persistente ligera: un frente por regiones que cada partida del servidor mueve.

El frente sale de data/datos/guerra.json y su estado se guarda en data/servidor/guerra_<frente>.json (día, dueño de
cada región y región en disputa). Al entrar en el servidor se lee el parte de guerra: «Día 12. El Eje controla 7 de 11
regiones. Hoy se combate por Bastogne.»
"""
from __future__ import annotations

import datetime

from ..nucleo import cifrado, i18n, registro, rutas
from ..nucleo.i18n import tr
from .progreso import guardar_atomico, texto

log = registro.log("guerra")


def frentes() -> dict:
	try:
		return cifrado.leer_json(rutas.datos() / "guerra.json").get("frentes", {})
	except (OSError, ValueError):
		log.warning("No se pudo leer guerra.json", exc_info=True)
		return {}


class Guerra:
	def __init__(self, frente: str, ruta=None):
		f = frentes().get(frente)
		if not f:
			raise ValueError(f"Frente desconocido: {frente}")
		self.id = frente
		self.def_ = f
		self.regiones = {r["id"]: r for r in f["regiones"]}
		if ruta is None:
			carpeta = rutas.data() / "servidor"
			carpeta.mkdir(parents=True, exist_ok=True)
			ruta = carpeta / f"guerra_{frente}.json"
		self.ruta = ruta
		self.estado = {"dia": 1, "dueños": {r["id"]: r.get("dueño", "B") for r in f["regiones"]}, "disputa": None, "historial": [], "ganador": ""}
		try:
			d = cifrado.leer_json(ruta)
			if isinstance(d, dict) and isinstance(d.get("dueños"), dict):
				self.estado.update(d)
				for rid in self.regiones:
					self.estado["dueños"].setdefault(rid, self.regiones[rid].get("dueño", "B"))
		except FileNotFoundError:
			pass
		except (OSError, ValueError):
			log.warning("Estado de la guerra ilegible: se empieza de nuevo", exc_info=True)
		if not self.estado.get("disputa") or self.estado["disputa"] not in self.regiones:
			self.estado["disputa"] = self._elegir_disputa()

	def bando(self, eq: str) -> str:
		return texto(self.def_.get("bandos", {}).get(eq, eq))

	def _frontera(self) -> list[str]:
		d = self.estado["dueños"]
		return [rid for rid, r in self.regiones.items() if any(d.get(v) and d.get(v) != d[rid] for v in r.get("vecinas", []))]

	def _elegir_disputa(self) -> str | None:
		frontera = self._frontera()
		if not frontera:
			return None
		# La región de la frontera que menos se ha disputado últimamente (y si empatan, la primera de la lista).
		recientes = [h.get("region") for h in self.estado.get("historial", [])[-6:]]
		orden = list(self.regiones)
		return min(frontera, key=lambda rid: (recientes.count(rid), orden.index(rid)))

	@property
	def disputa(self) -> dict | None:
		rid = self.estado.get("disputa")
		return self.regiones.get(rid) if rid else None

	def mapa(self) -> str | None:
		r = self.disputa
		return r.get("mapa") if r else None

	def resultado(self, ganador: str) -> str:
		"""Apunta una partida. Devuelve la frase del resultado para anunciarla."""
		r = self.disputa
		if r is None or ganador not in ("A", "B"):
			return ""
		d = self.estado["dueños"]
		antes = d[r["id"]]
		if antes != ganador:
			d[r["id"]] = ganador
			frase = tr("Victoria de {b} en {r}: la región cambia de manos.").format(b=self.bando(ganador), r=tr(r["nombre"]))
		else:
			frase = tr("Victoria de {b} en {r}: la región sigue en sus manos.").format(b=self.bando(ganador), r=tr(r["nombre"]))
		self.estado["historial"].append({"dia": self.estado["dia"], "region": r["id"], "ganador": ganador, "fecha": datetime.date.today().isoformat()})
		self.estado["historial"] = self.estado["historial"][-200:]
		self.estado["dia"] += 1
		cuenta = {eq: sum(1 for v in d.values() if v == eq) for eq in ("A", "B")}
		if cuenta["A"] == len(d) or cuenta["B"] == len(d):
			ganador_guerra = "A" if cuenta["A"] else "B"
			frase += " " + tr("Guerra ganada por {b}. El frente vuelve a empezar.").format(b=self.bando(ganador_guerra))
			self.estado["ganador"] = ganador_guerra
			self.estado["dueños"] = {rid: x.get("dueño", "B") for rid, x in self.regiones.items()}
		self.estado["disputa"] = self._elegir_disputa()
		self.guardar()
		return frase

	def parte(self) -> str:
		d = self.estado["dueños"]
		total = len(d)
		cuenta = {eq: sum(1 for v in d.values() if v == eq) for eq in ("A", "B")}
		r = self.disputa
		frase = tr("Parte de guerra, {f}. Día {d}. {a}: {na} de {t} regiones. {b}: {nb}.").format(
			f=texto(self.def_.get("nombre", self.id)), d=self.estado["dia"], a=self.bando("A"), na=cuenta["A"], b=self.bando("B"), nb=cuenta["B"], t=total)
		if r:
			frase += " " + tr("Hoy se combate por {r}.").format(r=tr(r["nombre"]))
		return frase

	def guardar(self) -> None:
		try:
			guardar_atomico(self.ruta, self.estado)
		except OSError:
			log.exception("No se pudo guardar la guerra")


def idioma() -> str:
	return i18n.actual()
