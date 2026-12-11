"""Cifrado, configuración, traducción y rutas."""
import json

import pytest

from juego.nucleo import cifrado, i18n
from juego.nucleo.config import Config


def test_cifrado_ida_y_vuelta(tmp_path):
	obj = {"a": 1, "texto": "ñandú y acentos", "lista": [1, 2, 3]}
	r = tmp_path / "x.json"
	escrito = cifrado.escribir_json(r, obj, cifrado=True)
	assert escrito.suffix == ".fsd" and not r.exists()
	assert cifrado.esta_cifrado(escrito)
	assert escrito.read_bytes().startswith(cifrado.MARCA)
	assert cifrado.leer_json(r) == obj               # se pide como .json y se encuentra el .fsd
	assert cifrado.buscar(tmp_path) == [escrito]


def test_cifrado_detecta_manipulacion(tmp_path):
	r = cifrado.escribir_json(tmp_path / "x.json", {"dinero": 5}, cifrado=True)
	datos = bytearray(r.read_bytes())
	datos[-1] ^= 0xFF
	r.write_bytes(bytes(datos))
	with pytest.raises(ValueError):
		cifrado.leer_json(r)


def test_leer_json_legible_y_conversion(tmp_path):
	r = tmp_path / "y.json"
	r.write_text(json.dumps({"b": 2}), encoding="utf-8")
	assert cifrado.leer_json(r) == {"b": 2}
	assert cifrado.cifrar_archivo(r)
	assert not r.exists() and (tmp_path / "y.fsd").exists()
	assert cifrado.leer_json(r) == {"b": 2}
	assert cifrado.descifrar_archivo(tmp_path / "y.fsd")
	assert json.loads(r.read_text(encoding="utf-8")) == {"b": 2} and not (tmp_path / "y.fsd").exists()
	cifrado.borrar(r)
	assert not cifrado.existe(r)


def test_config_corrupta_se_recupera(tmp_path):
	r = tmp_path / "opciones.json"
	c = Config(r)
	c.poner("audio.volumen_general", 0.5)
	c.poner("audio.volumen_general", 0.4)        # deja una copia .bak con 0.5
	r.write_text("{esto no es json", encoding="utf-8")
	c2 = Config(r)
	assert c2.obtener("audio.volumen_general") == 0.5
	assert (tmp_path / "opciones.corrupto.json").exists()


def test_config_descarta_tipos_malos(tmp_path):
	r = tmp_path / "opciones.json"
	r.write_text(json.dumps({"audio": {"volumen_general": "mucho", "mono": True}, "desconocida": 1}), encoding="utf-8")
	c = Config(r)
	assert c.obtener("audio.volumen_general") == 1.0          # el de fábrica (desde la 1.4.4)
	assert c.obtener("audio.mono") is True
	assert c.obtener("desconocida") is None


def test_traduccion_cae_al_espanol(monkeypatch):
	i18n.cargar("xx")
	assert i18n.tr("Frase sin traducir") == "Frase sin traducir"
	assert i18n.trf("Hola {n}", n="Ana") == "Hola Ana"
	i18n.cargar("es")
