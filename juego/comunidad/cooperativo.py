"""Cooperativo en red contra bots: modo oleadas, misiones y campañas para 2 a 4 personas en el servidor dedicado.

- ``ModoOleadas``: las personas (equipo A, con algunos bots de apoyo si se quiere) defienden su base de oleadas de
  bots enemigos cada vez más grandes. Entre oleada y oleada hay un respiro con aviso. Los tickets del equipo A son las
  vidas compartidas; se gana al aguantar todas las oleadas.
- ``MisionCooperativa``: las misiones de serie y de las campañas, pero el «jugador» de cada objetivo es la persona
  que mejor lo está cumpliendo (la más cercana al punto), así cualquiera del grupo puede llegar, capturar o extraer.
- ``Campana``: una campaña de data/campanas jugada misión a misión; si el grupo gana, la siguiente.
"""
from __future__ import annotations

import math

from ..nucleo import registro
from ..nucleo.i18n import tr
from ..simulacion import modos

log = registro.log("cooperativo")


class ModoOleadas(modos.Modo):
	id = "oleadas"
	usa_banderas = False

	def __init__(self, oleadas: int = 10, primera: int = 4, aumento: int = 2, respiro: float = 25.0, vidas: int = 30):
		self.total = int(oleadas)
		self.primera = int(primera)
		self.aumento = int(aumento)
		self.respiro = float(respiro)
		self.vidas = int(vidas)
		self.oleada = 0
		self.t_siguiente = 0.0
		self.en_curso = False
		self.ia = None                       # Comandante del servidor (para crear los bots de cada oleada)

	@property
	def nombre(self) -> str:
		return tr("Oleadas")

	def iniciar(self, sim) -> None:
		super().iniciar(sim)
		sim.tickets = {"A": self.vidas, "B": 9999}
		self.t_siguiente = sim.t + 20.0
		sim.evento("oleada", estado="espera", numero=1, total=self.total, segundos=20)

	def al_morir(self, sim, s, atacante) -> None:
		if s.equipo == "A":
			self.quitar_ticket(sim, "A", 1)

	def _enemigos_vivos(self, sim) -> int:
		return sum(1 for s in sim.soldados.values() if s.equipo == "B" and s.vivo)

	def _lanzar(self, sim) -> None:
		self.oleada += 1
		n = self.primera + self.aumento * (self.oleada - 1)
		for s in [s for s in sim.soldados.values() if s.equipo == "B" and not s.vivo]:
			sim.quitar_soldado(s.id)
		ia = self.ia or getattr(sim, "ia", None)
		creados = ia.crear_bots("B", n) if ia is not None else []
		puntos = sim.puntos_aparicion("B")
		for i, s in enumerate(creados):
			if puntos:
				sim.aparecer(s, puntos[i % len(puntos)]["id"], s.clase)
			s.no_reaparece = True                    # los de la oleada no vuelven: hay que acabar con ellos
		self.en_curso = True
		sim.evento("oleada", estado="empieza", numero=self.oleada, total=self.total, enemigos=n)

	def paso(self, sim, dt: float) -> None:
		if sim.terminada:
			return
		if not self.en_curso:
			if sim.t >= self.t_siguiente:
				self._lanzar(sim)
			return
		if sim.t - self.t_siguiente > 3.0 and self._enemigos_vivos(sim) == 0:
			self.en_curso = False
			sim.evento("oleada", estado="superada", numero=self.oleada, total=self.total, segundos=int(self.respiro))
			if self.oleada >= self.total:
				self.terminar(sim, "A", "oleadas")
				return
			self.t_siguiente = sim.t + self.respiro
			sim.tickets["A"] = min(self.vidas, sim.tickets["A"] + 3)        # un pequeño respiro también en las vidas

	def describir(self, sim) -> str:
		return tr("Oleada {n} de {t}. Quedan {e} enemigos.").format(n=self.oleada, t=self.total, e=self._enemigos_vivos(sim))


class MisionCooperativa(modos.Mision):
	"""Una misión para varias personas del mismo equipo."""

	def __init__(self, ficha: dict, humanos=None):
		super().__init__(ficha)
		self.humanos = humanos or (lambda: [])

	def _elegir_jugador(self, sim) -> None:
		vivos = [sim.soldados[i] for i in self.humanos() if i in sim.soldados and sim.soldados[i].vivo and sim.soldados[i].equipo == self.equipo]
		if not vivos:
			cualquiera = [i for i in self.humanos() if i in sim.soldados]
			if cualquiera and self.jugador_id not in cualquiera:
				self.jugador_id = cualquiera[0]
			return
		o = self.objetivo_actual()
		destino = None
		if o is not None:
			try:
				destino = self._punto(sim, o)
			except Exception:
				destino = None
		if destino:
			self.jugador_id = min(vivos, key=lambda s: math.dist(s.pos[:2], destino[:2])).id
		elif self.jugador_id not in [s.id for s in vivos]:
			self.jugador_id = vivos[0].id

	def paso(self, sim, dt: float) -> None:
		if self.humanos():
			self._elegir_jugador(sim)
		super().paso(sim, dt)


def misiones_de_campana(cid: str) -> list[dict]:
	from ..simulacion import campanas
	for c in campanas.listar():
		if c.get("id") == cid:
			return c.get("misiones", [])
	return []


def ficha_mision(mid: str) -> dict | None:
	"""Una misión suelta (de serie o del jugador) o de una campaña («campaña_n»)."""
	from ..simulacion import campanas, generador_misiones
	try:
		for m in generador_misiones.listar():
			if m.get("id") == mid:
				return m
	except Exception:
		log.debug("Sin misiones sueltas", exc_info=True)
	for c in campanas.listar():
		for m in c.get("misiones", []):
			if m.get("id") == mid:
				return m
	return None
