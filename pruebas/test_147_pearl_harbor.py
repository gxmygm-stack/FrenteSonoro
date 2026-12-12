"""Misión «Domingo en Pearl Harbor» (1.4.7, foro): defender la fila de acorazados con los cañones antiaéreos el 7 de
diciembre de 1941. Se comprueba que la misión vale, que su mapa se construye con los cañones en tierra firme y que los
aviones japoneses están en su pista y despegan solos."""
import math

import pytest

from juego.mundo import catalogo
from juego.simulacion import datos, generador_misiones as gm, modos
from juego.simulacion.simulacion import PASO, Simulacion

ID_MISION = "09_domingo_en_pearl_harbor"


@pytest.fixture(scope="module")
def mision():
	ms = [m for m in gm.listar() if m.get("id") == ID_MISION]
	assert ms, "la misión de Pearl Harbor no aparece en la lista"
	return ms[0]


@pytest.fixture(scope="module")
def mapa(mision):
	return catalogo.construir(mision["ficha_mapa"])


def test_mision_valida(mision):
	assert not gm.validar(mision)
	assert mision["equipo_jugador"] == "B"
	assert mision["briefing"] and "Bofors" in mision["briefing"]
	tipos = [o["tipo"] for o in mision["objetivos"]]
	assert "proteger" in tipos and "destruir_vehiculos" in tipos
	assert all(t in modos.TIPOS_OBJETIVO for t in tipos)
	# Japón no debe quedarse sin tickets antes de que acabe la misión: eso la daría por ganada sin jugarla.
	assert mision["tickets"]["A"] >= 300


def test_mapa_y_banderas(mision, mapa):
	ficha = mision["ficha_mapa"]
	assert ficha["equipos"]["A"]["nacion"] == "japon" and ficha["equipos"]["B"]["nacion"] == "usmc"
	assert len(mapa.banderas) == 5 and all(b["dueño"] == "B" for b in mapa.banderas)
	assert any(p["equipo"] == "A" for p in mapa.pistas)


def test_antiaereos_en_tierra_firme(mapa):
	fijos = [v for v in mapa.vehiculos if datos.tipo_base(v["tipo"]) in ("antiaereo", "ametralladora_fija")]
	antiaereos = [v for v in fijos if datos.tipo_base(v["tipo"]) == "antiaereo"]
	assert len(antiaereos) >= 4
	for v in fijos:
		x, y = v["pos"][:2]
		assert v["equipo"] == "B"
		assert not mapa.es_agua(x, y), v
		assert mapa.edificio_en(x, y) is None, v
	# Uno cerca de la base, para quien aparece allí, y varios junto a la fila de acorazados.
	base = mapa.bases["B"]["pos"]
	assert any(math.dist(v["pos"][:2], base) < 60 for v in antiaereos)
	fila = mapa.banderas[2]["pos"]
	assert sum(1 for v in antiaereos if math.dist(v["pos"][:2], fila) < 80) >= 3


def test_aviones_japoneses_y_sin_blindados(mapa):
	japoneses = [v for v in mapa.vehiculos if v["equipo"] == "A"]
	tipos = {v["tipo"] for v in japoneses}
	assert {"a6m_zero", "d3a_val", "b5n_kate"} <= tipos
	assert all(datos.vehiculos()[t].get("categoria") == "aire" for t in tipos), "Japón no lleva vehículos de tierra ni de agua"
	for v in japoneses:
		assert not mapa.es_agua(v["pos"][0], v["pos"][1]), v


def test_los_aviones_despegan(mision, mapa):
	from juego.ia.bots import Comandante
	sim = Simulacion(mapa, None, {"tickets": 200, "dificultad": "normal"}, semilla=3)
	ia = Comandante(sim, "normal", semilla=3)
	j = sim.añadir_soldado("Jugador", "B", False, "ingeniero")
	ia.crear_bots("B", mision["bots"]["B"] - 1, escuadra_jugador=1, con_jugador=j.id)
	ia.crear_bots("A", mision["bots"]["A"])
	modo = modos.Mision(mision)
	sim.poner_modo(modo)
	modo.jugador_id = j.id
	aviones = [v for v in sim.vehiculos.values() if v.categoria == "aire" and v.equipo == "A"]
	assert len(aviones) >= 6
	despegues = 0
	for _ in range(int(150 / PASO)):
		sim.paso(PASO)
		despegues += sum(1 for e in sim.sacar_eventos() if e.get("tipo") == "despegue")
		if despegues and any(not v.en_suelo and not v.destruido and v.pos[2] > 40 for v in aviones):
			break
	assert despegues >= 1
	assert any(not v.en_suelo and not v.destruido and v.pos[2] > 40 for v in aviones), "ningún avión japonés ha subido"
	assert not sim.terminada
