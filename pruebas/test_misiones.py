"""Generador de misiones: todas las plantillas en todos los mapas dan misiones válidas; guardar y listar."""
import pytest

from juego.mundo import catalogo
from juego.simulacion import generador_misiones as gm


@pytest.mark.parametrize("plantilla", list(gm.PLANTILLAS))
@pytest.mark.parametrize("mid", ["valle_del_trigo", "cabo_tormenta", "archipielago_coral"])
def test_plantillas_validas(plantilla, mid):
	m = gm.generar(catalogo.ficha(mid), plantilla, "A", "normal", 3)
	assert not gm.validar(m)
	assert m["briefing"]


def test_campana_de_serie_valida():
	ms = [m for m in gm.listar() if not m.get("_usuario")]
	assert len(ms) >= 6
	for m in ms:
		assert not gm.validar(m)


def test_guardar_y_listar(data_temporal):
	m = gm.generar(catalogo.ficha("valle_del_trigo"), "sabotaje", "B", "facil", 9, nombre="Prueba de guardado")
	gm.guardar_usuario(m)
	nombres = [x["nombre"] for x in gm.listar() if x.get("_usuario")]
	assert "Prueba de guardado" in nombres


def test_campanas_con_historia():
	from juego.simulacion import campanas
	cs = campanas.listar()
	ids = [c["id"] for c in cs]
	assert {"marea_de_acero", "arena_y_sed", "islas_del_humo"} <= set(ids)
	for c in cs:
		assert len(c["misiones"]) >= 5 and campanas.validar(c) == []
		assert campanas.texto(c["prologo"]) and campanas.texto(c["epilogo"])
		for m in c["misiones"]:
			assert m.get("narracion_inicio") and m.get("narracion_fin") and m["nombre"]
	plantillas = {m["plantilla"] for c in cs for m in c["misiones"]}
	assert {"sigilo", "rescate", "francotirador", "contrafrancotirador", "duelo"} <= plantillas


def test_progreso_y_medallas():
	from juego.simulacion import campanas

	class Cfg:
		def __init__(self):
			self.d = {}

		def obtener(self, k, defecto=None):
			return self.d.get(k, defecto)

		def poner(self, k, v):
			self.d[k] = v
	cfg = Cfg()
	assert campanas.progreso(cfg, "x") == 0
	assert not campanas.completar(cfg, "x", 0, 2)
	assert campanas.progreso(cfg, "x") == 1
	assert campanas.completar(cfg, "x", 1, 2)
	assert campanas.dar_medallas(cfg, ["valor", "fantasma"]) == ["valor", "fantasma"]
	assert campanas.dar_medallas(cfg, ["valor"]) == []
	assert cfg.d["perfil"]["medallas"]["valor"] == 2
