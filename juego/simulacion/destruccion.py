"""Destrucción predecible (1.4.0): paredes y muros concretos, marcados por el generador de mapas o por la ficha, que se
rompen con explosivos o cañón y lo anuncian («La pared norte de la iglesia se ha abierto»).

Como dijo el equipo de Battlefield 6, una destrucción predecible se puede aprovechar en combate; para el audio es mejor que
la caótica: cada estructura tiene nombre, vida y un estado que se puede decir. Al romperse cambia lo que se puede cruzar
(navegación de bots y jugador), lo que se ve y lo que tapa el sonido (la oclusión del audio usa la misma geometría).
"""
from __future__ import annotations

import math

from . import datos
from .frente import ajustes


class Destruccion:
	def __init__(self, frente):
		self.f = frente
		self.sim = frente.sim
		self.c = ajustes("logistica").get("destruccion", {})
		self._nav_sucia = False
		self._campos_sucios = False

	def activo(self) -> bool:
		return self.f.op.get("destruccion", True)

	def navegacion_cambiada(self, campos: bool = True) -> None:
		"""Algo cambió el paso: se recalculan los costes de las celdas y, si la ruta puede cambiar mucho (una pared o un
		muro que desaparecen), también los campos de flujo de los bots. Las obras nuevas solo cambian los costes: rehacer
		todos los campos cada vez que un bot termina unos sacos terreros sería muy caro."""
		self._nav_sucia = True
		self._campos_sucios = self._campos_sucios or campos

	def explosion(self, e: dict) -> None:
		if not self.activo():
			return
		pos = e.get("pos")
		radio = float(e.get("radio", 0) or 0)
		if not pos or radio < float(self.c.get("armas_minimas", 4.0)) or e.get("agua"):
			return
		d = datos.arma(e.get("arma", ""))
		base = float(self.c.get("daño_por_arma", {}).get(e.get("arma", ""), 0) or d.get("daño_vehiculo", d.get("daño", 120)) or 120)
		if datos.generico(e.get("arma", "")) in ("antitanque", "explosivo", "canon_tanque"):
			base *= float(self.c.get("multiplicador_cohete", 1.5))
		for est in list(self.sim.mapa.destructibles):
			if est.get("roto"):
				continue
			dist = math.dist((pos[0], pos[1]), (est["pos"][0], est["pos"][1]))
			if dist > radio + 3:
				continue
			est["vida"] = float(est.get("vida", 200)) - base * (1 - dist / (radio + 3))
			if est["vida"] <= 0:
				self.romper(est["id"])

	def romper(self, ident: str) -> bool:
		sim = self.sim
		est = sim.mapa.abrir_brecha(ident)
		if est is None:
			return False
		self.navegacion_cambiada()
		if est.get("obra"):
			self.f.logistica.obra_destruida(est)
		sim.evento("estructura_rota", id=ident, nombre=est.get("nombre", ""), estructura=est.get("tipo", "pared"), lado=est.get("lado", ""),
				   pos=list(est["pos"]))
		return True

	def paso(self, dt: float) -> None:
		if self._nav_sucia and self.sim.ticks % 15 == 0:
			self._nav_sucia = False
			nav = self.sim.nav
			nav._costes.clear()
			if self._campos_sucios:
				getattr(nav, "_campos", {}).clear()
			self._campos_sucios = False
