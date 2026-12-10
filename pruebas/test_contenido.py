"""Coherencia del contenido: los sonidos y voces que pide el código existen, y los datos protegidos se leen igual."""
import re
from pathlib import Path

from juego.interfaz.audio_mundo import AMBIENTE, MOTOR, SONIDO_ARMA
from juego.audio.sonidos import catalogo, sintetizar_navegacion
from juego.nucleo import cifrado

RAIZ = Path(__file__).resolve().parent.parent


def _claves_catalogo():
	return {e["clave"] for e in catalogo()}


def test_sonidos_pedidos_existen():
	claves = _claves_catalogo()
	usados = set(MOTOR.values()) | set(SONIDO_ARMA.values()) | set(AMBIENTE.values())
	patron = re.compile(r"""(?:sonar|reproducir)\(\s*["']([a-z_ñ0-9]+)["']""")
	for r in (RAIZ / "juego").rglob("*.py"):
		for m in patron.finditer(r.read_text(encoding="utf-8")):
			usados.add(m.group(1))
	usados -= {"t"}
	faltan = sorted(u for u in usados if u not in claves)
	assert not faltan, f"Sonidos usados que no están en el catálogo: {faltan}"


def test_senales_de_navegacion_sintetizadas():
	for e in catalogo():
		if e.get("sintetico"):
			assert sintetizar_navegacion(e["clave"]) is not None, e["clave"]


def test_frases_de_voz_usadas_existen():
	frases = cifrado.leer_json(RAIZ / "data" / "voces" / "frases.json")["frases"] if (RAIZ / "data" / "voces" / "frases.json").exists() else None
	if frases is None:
		return
	codigo = (RAIZ / "juego" / "interfaz" / "juego.py").read_text(encoding="utf-8")
	usadas = set(re.findall(r'"((?:mando|grito)_[a-z_]+)"', codigo))
	from juego.interfaz.juego import ORDENES, RADIO
	usadas |= {k for k, _ in RADIO + ORDENES} | {"recibido_orden"}
	faltan = sorted(u for u in usadas if u not in frases)
	assert not faltan, f"Frases sin definir: {faltan}"


def test_datos_protegidos_se_leen_igual(tmp_path):
	for r in list((RAIZ / "data" / "datos").glob("*.json")) + list((RAIZ / "data" / "mapas").glob("*.json")):
		claro = cifrado.leer_json(r)
		c = tmp_path / r.name
		cifrado.escribir_json(c, claro, cifrado=True)
		assert cifrado.leer_json(c) == claro
