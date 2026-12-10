r"""Crea la campaña de serie (data/misiones) con el generador de misiones y semillas fijas.

Uso: .venv\Scripts\python.exe herramientas\crear_campana.py
Las misiones salen en JSON legible; la compilación las protege.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from juego.mundo import catalogo  # noqa: E402
from juego.simulacion import generador_misiones as gm  # noqa: E402

CAMPANA = [
	("01_bautismo_de_fuego", "Bautismo de fuego", "valle_del_trigo", "asalto", "A", "facil", 101, 8),
	("02_tormenta_de_arena", "Tormenta de arena", "arenas_de_kasbah", "cazacarros", "A", "normal", 202, 10),
	("03_cabeza_de_playa", "Cabeza de playa", "cabo_tormenta", "desembarco", "A", "normal", 303, 12),
	("04_noche_en_el_puerto", "Noche en el puerto", "puerto_esperanza", "sabotaje", "A", "normal", 404, 10),
	("05_el_oasis", "El oasis", "arenas_de_kasbah", "infiltracion", "B", "normal", 505, 10),
	("06_resistir_en_el_valle", "Resistir en el valle", "valle_del_trigo", "defensa", "B", "normal", 606, 12),
	("07_islas_de_coral", "Islas de coral", "archipielago_coral", "asalto", "A", "dificil", 707, 12),
	("08_ultimo_asalto", "Último asalto", "puerto_esperanza", "mixta", "A", "dificil", 808, 14),
]


def main():
	destino = RAIZ / "data" / "misiones"
	destino.mkdir(parents=True, exist_ok=True)
	for archivo, nombre, mapa, plantilla, equipo, dificultad, semilla, bots in CAMPANA:
		f = catalogo.ficha(mapa)
		m = gm.generar(f, plantilla, equipo, dificultad, semilla, bots, 150, nombre)
		m["id"] = archivo
		errores = gm.validar(m)
		if errores:
			raise SystemExit(f"{archivo}: {errores}")
		(destino / f"{archivo}.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
		print(f"{archivo}: {len(m['objetivos'])} objetivos")


if __name__ == "__main__":
	main()
