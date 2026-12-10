"""Mapas: generación determinista, validación, consultas 3D y rutas."""
import math

import pytest

from juego.mundo import catalogo, generador, geometria as geo
from juego.mundo.navegacion import Navegacion


@pytest.mark.parametrize("mid", ["valle_del_trigo", "arenas_de_kasbah", "cabo_tormenta", "puerto_esperanza", "archipielago_coral", "campo_instruccion"])
def test_mapas_de_serie_completos(mid):
	f = catalogo.ficha(mid)
	assert f is not None and not generador.validar_ficha(f)
	m = catalogo.construir(f)
	assert len(m.banderas) >= 3
	assert set(m.bases) == {"A", "B"}
	for eq, b in m.bases.items():
		assert b["apariciones"], f"{eq} sin apariciones"
	tipos = {v["tipo"] for v in m.vehiculos}
	assert "caza" in tipos and "bombardero" in tipos
	for b in m.banderas:
		assert not m.es_agua(*b["pos"]), f"bandera en el agua: {b['nombre']}"


def test_cuatro_biomas_obligatorios():
	biomas = {f["bioma"] for f in catalogo.fichas()}
	assert {"campo", "desierto", "costa", "puerto"} <= biomas


def test_generacion_determinista():
	f = generador.ficha_por_defecto("desierto", 123)
	a = generador.generar(f)
	b = generador.generar(dict(f))
	assert a.alturas == b.alturas
	assert [x["pos"] for x in a.banderas] == [x["pos"] for x in b.banderas]


def test_validar_ficha():
	assert generador.validar_ficha({"bioma": "luna", "tamano": 50, "num_banderas": 0, "nombre": ""})


def test_vision_y_edificios():
	m = catalogo.construir(catalogo.ficha("puerto_esperanza"))
	e = m.edificios[0]
	cx, cy = e.centro()
	assert m.edificio_en(cx, cy) is e
	# Una línea que atraviesa el edificio a media altura queda tapada.
	z = e.z + 1.5
	assert not m.vision((e.x0 - 5, cy, z), (e.x1 + 5, cy, z))
	# Sin puerta no se puede atravesar la pared.
	assert m.cruza_pared(e.x0 - 1, cy + 0.3, e.x0 + 1, cy + 0.3, e.z + 0.5) is not None or m.puerta_cerca(e, e.x0, cy) is not None


def test_ruta_a_pie_llega():
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	nav = Navegacion(m)
	base = m.bases["A"]["pos"]
	b = m.banderas[2]["pos"]
	r = nav.ruta(base, b, "pie")
	assert r and math.dist(r[-1], b) < 20
	p = nav.paso_campo(base[0], base[1], b, "pie")
	assert p is not None


def test_geometria_relativa():
	assert geo.reloj(90) == 3 and geo.reloj(0) == 12 and geo.reloj(-90) == 9
	d, f, _ = geo.a_relativo((0, 0, 0), 0, (10, 0, 0))
	assert d == pytest.approx(10) and abs(f) < 1e-9
	assert geo.punto_cardinal(91) == "este"
