"""1.4.11: la ayuda de F1 decía los nombres de las teclas en español con el juego en inglés o en chino (issue 17)."""
import json
from pathlib import Path

from juego.interfaz import teclado

RAIZ = Path(__file__).resolve().parent.parent


def test_nombres_de_tecla_traducidos():
	for idioma in ("en", "zh"):
		cat = json.loads((RAIZ / "data" / "idiomas" / idioma / "textos.json").read_text(encoding="utf-8"))["textos"]
		faltan = [n for n in teclado.NOMBRES_TECLA.values() if not cat.get(n)]
		assert not faltan, f"{idioma}: {faltan}"
