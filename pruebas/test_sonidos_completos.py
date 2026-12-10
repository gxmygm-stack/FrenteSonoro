"""Cada sonido del catálogo base tiene su propio archivo en los sonidos de serie y en el pack de grabaciones reales,
y el banco de sonidos no echa nada en falta con ninguno de los dos packs."""

import json
from pathlib import Path

from juego.audio import sonidos

RAIZ = Path(__file__).resolve().parent.parent
SONIDOS = RAIZ / "data" / "sonidos"


class _Motor:
	def __init__(self):
		self.c = {}

	def cargar(self, n, r):
		self.c[n] = r
		return True

	def registrar(self, *a):
		pass


def _claves_con_archivo():
	cat = json.loads((SONIDOS / "catalogo.json").read_text(encoding="utf-8"))["sonidos"]
	return [e for e in cat if not e.get("sintetico")]


def _tiene(carpeta: Path, clave: str) -> bool:
	return any((carpeta / f"{clave}{ext}").is_file() for ext in (".ogg", ".wav", ".flac", ".mp3"))


def test_cada_clave_tiene_su_archivo_de_serie():
	faltan = [e["clave"] for e in _claves_con_archivo() if not e.get("opcional") and not _tiene(SONIDOS / "serie", e["clave"])]
	assert not faltan, faltan


def test_cada_clave_tiene_su_grabacion_real():
	pack = SONIDOS / "packs" / "real_cc0"
	faltan = [e["clave"] for e in _claves_con_archivo() if not _tiene(pack, e["clave"])]
	assert not faltan, faltan
	creditos = (pack / "CREDITOS.md").read_text(encoding="utf-8")
	sin_credito = [e["clave"] for e in _claves_con_archivo() if f"## {e['clave']}.ogg" not in creditos]
	assert not sin_credito, sin_credito


def test_el_banco_no_echa_nada_en_falta():
	for pack in ("real_cc0", "serie"):
		banco = sonidos.Banco(_Motor(), pack)
		banco.cargar()
		assert not banco.faltan, (pack, banco.faltan)
