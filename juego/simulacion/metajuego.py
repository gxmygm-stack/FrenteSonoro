"""Eventos fuera de la partida (1.4.0): aniversarios de las batallas reales y secretos guardados en el perfil.

- Aniversarios: cada ficha histórica lleva «aniversario» («1944-06-06»). En su fecha, la batalla sale la primera en el menú
  de Batallas históricas y se anuncia («Hoy hace 82 años»). El margen de días está en data/datos/eventos.json.
- Secretos: los documentos de inteligencia y los lugares históricos que el jugador encuentra en los mapas se guardan en
  la configuración (perfil.secretos, «mapa:id»), para que el menú diga cuántos lleva.
"""
from __future__ import annotations

import datetime


def _fecha(ficha: dict):
	t = str(ficha.get("aniversario", "") or "")
	try:
		return datetime.date.fromisoformat(t)
	except ValueError:
		return None


def aniversario(ficha: dict, hoy: datetime.date | None = None) -> int | None:
	"""Los años que se cumplen hoy de esa batalla, o None si hoy no es su aniversario."""
	f = _fecha(ficha)
	if f is None:
		return None
	hoy = hoy or datetime.date.today()
	from .frente import ajustes
	a = ajustes("eventos").get("aniversarios", {})
	antes, despues = int(a.get("dias_antes", 0)), int(a.get("dias_despues", 0))
	for y in (hoy.year - 1, hoy.year, hoy.year + 1):
		try:
			este = f.replace(year=y)
		except ValueError:                       # 29 de febrero
			este = f.replace(year=y, day=28)
		if -antes <= (hoy - este).days <= despues:
			return y - f.year
	return None


def ordenar(fichas: list, hoy: datetime.date | None = None) -> list:
	"""Las batallas con aniversario hoy, primero; las demás en su orden."""
	return sorted(fichas, key=lambda f: 0 if aniversario(f, hoy) is not None else 1)


def de_hoy(fichas: list, hoy: datetime.date | None = None) -> list:
	return [f for f in fichas if aniversario(f, hoy) is not None]


def guardar_secreto(cfg, mapa: str, ident: str) -> bool:
	"""Apunta un secreto encontrado en el perfil. Devuelve True si es nuevo."""
	clave = f"{mapa}:{ident}"
	lista = list(cfg.obtener("perfil.secretos", []) or [])
	if clave in lista:
		return False
	lista.append(clave)
	cfg.poner("perfil.secretos", lista)
	return True


def secretos_de(cfg, mapa: str) -> int:
	return sum(1 for k in (cfg.obtener("perfil.secretos", []) or []) if str(k).startswith(mapa + ":"))
