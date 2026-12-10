"""Dificultad adaptativa (opcional): ajusta la puntería y la reacción de los bots enemigos según cómo juega la persona.

Todo lo que se puede ajustar está en data/datos/ia.json, sección ``ajuste_dinamico``:

- ``margen``: cuánto puede cambiar como mucho (0,15 = un 15 % más fácil o más difícil que la dificultad elegida).
- ``ventana_s``: los segundos de juego que se miran para decidir; ``paso``: cuánto cambia cada vez.
- ``objetivo_muertes_por_10_min``: [mínimo, máximo]. Si la persona cae más veces que el máximo, el enemigo se suaviza;
  si cae menos que el mínimo y además abate enemigos, el enemigo se endurece.
- ``solo_en_calma``: los cambios se aplican solo cuando nadie le está disparando (nunca a mitad de un tiroteo).
- ``afecta``: los parámetros del perfil de IA que cambian (tiempos de reacción, errores de puntería...). Los que se
  leen solo al crear los bots, como ``proporcion_bots``, no cambian a mitad de partida.

Solo sin conexión y solo para los equipos sin personas (los compañeros de la persona no cambian). Cada cambio deja un
aviso en ``avisos`` para que el juego lo diga: si no se anuncia, parece que el juego hace trampas.
"""
from __future__ import annotations

from ..simulacion import datos

# Los parámetros que suben cuando el enemigo es más fácil (tiempos y errores). El resto, al revés.
MAS_ES_MAS_FACIL = ("reaccion_s", "sorpresa_extra_s", "tiempo_deteccion_s", "error_inicial_grados", "error_minimo_grados", "intervalo_impacto_s",
					"temblor_grados", "correccion_por_s", "seguimiento", "gracia_jugador_s", "retardo_radio_s", "artilleria_error_m", "artilleria_retardo_s")
SOLO_AL_CREAR = ("proporcion_bots",)
CADA_S = 30.0          # cada cuánto se evalúa


def parametros() -> dict:
	d = dict(datos.ia().get("ajuste_dinamico", {}) or {})
	d.setdefault("margen", 0.15)
	d.setdefault("ventana_s", 120)
	d.setdefault("paso", 0.03)
	d.setdefault("solo_en_calma", True)
	d.setdefault("objetivo_muertes_por_10_min", [2, 5])
	d.setdefault("afecta", ["error_minimo_grados", "intervalo_impacto_s", "reaccion_s"])
	return d


def decidir(muertes: int, bajas: int, segundos: float, objetivo: list, paso: float) -> float:
	"""Cuánto cambia el nivel tras una ventana: negativo, más fácil; positivo, más difícil; 0, nada."""
	if segundos <= 0:
		return 0.0
	ritmo = muertes * 600.0 / segundos
	minimo, maximo = float(objetivo[0]), float(objetivo[1])
	if ritmo > maximo:
		return -paso
	if ritmo < minimo and bajas >= 1:
		return paso
	return 0.0


def aplicar(perfil: dict, nivel: float, afecta: list) -> dict:
	"""El perfil de IA con el nivel adaptativo encima (nivel positivo: más difícil)."""
	if not nivel:
		return perfil
	for k in afecta:
		if k in SOLO_AL_CREAR or k not in perfil or not isinstance(perfil[k], (int, float)) or isinstance(perfil[k], bool):
			continue
		f = (1.0 - nivel) if k in MAS_ES_MAS_FACIL else (1.0 + nivel)
		perfil[k] = float(perfil[k]) * f
	return perfil


class AjusteDinamico:
	def __init__(self, comandante, nivel: float = 0.0):
		self.c = comandante
		self.p = parametros()
		self.margen = abs(float(self.p["margen"]))
		self.nivel = max(-self.margen, min(self.margen, float(nivel or 0.0)))
		self.t = 0.0
		self.t_eval = 0.0
		self.muestras: list = []          # (t, muertes, bajas) de las personas
		self.pendiente = 0.0              # cambio decidido que espera a un momento de calma
		self.avisos: list[tuple[str, float]] = []   # ("mas_facil" | "mas_dificil", nivel) para que el juego lo diga

	def _personas(self):
		return [s for s in self.c.sim.soldados.values() if not s.es_bot]

	def paso(self, dt: float) -> None:
		self.t += dt
		personas = self._personas()
		if not personas:
			return
		if self.pendiente and self._en_calma(personas):
			self._cambiar(self.pendiente)
			self.pendiente = 0.0
		if self.t - self.t_eval < CADA_S:
			return
		self.t_eval = self.t
		muertes = sum(s.muertes for s in personas)
		bajas = sum(s.bajas for s in personas)
		self.muestras.append((self.t, muertes, bajas))
		ventana = float(self.p["ventana_s"])
		viejas = [m for m in self.muestras if self.t - m[0] >= ventana]
		if not viejas:
			return
		t0, m0, b0 = viejas[-1]
		self.muestras = [m for m in self.muestras if m[0] >= t0]
		cambio = decidir(muertes - m0, bajas - b0, self.t - t0, self.p["objetivo_muertes_por_10_min"], float(self.p["paso"]))
		if not cambio:
			return
		self.muestras = [(self.t, muertes, bajas)]          # la ventana empieza de nuevo tras cada cambio
		if self.p.get("solo_en_calma", True) and not self._en_calma(personas):
			self.pendiente = cambio
		else:
			self._cambiar(cambio)

	def _en_calma(self, personas) -> bool:
		t = self.c.sim.t
		return all(t - float(getattr(s, "ultimo_daño", -999.0)) > 8.0 for s in personas)

	def _cambiar(self, cambio: float) -> None:
		nuevo = max(-self.margen, min(self.margen, self.nivel + cambio))
		if abs(nuevo - self.nivel) < 1e-6:
			return
		self.nivel = round(nuevo, 4)
		self.c._perfiles.clear()                     # se vuelven a calcular con el nivel nuevo
		self.avisos.append(("mas_dificil" if cambio > 0 else "mas_facil", self.nivel))
