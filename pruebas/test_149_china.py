"""1.4.8: el ejército chino (1937-1945 desde la 1.4.9; antes 1937-1942) y la Fuerza X de Birmania, el Japón de 1937-1938, los
mapas de China y Birmania, dos operaciones y la campaña «Ocho años» (issue 5). 1.4.9 (incidencia 10, PR 11 de gxmygm-stack):
la campaña dice su propia etiqueta, «China (1937-1945)», llega a 1945 con ocho misiones y hay seis batallas chinas nuevas."""
import glob
import json
from pathlib import Path

import pytest

from juego.ia.bots import Comandante
from juego.mundo import catalogo
from juego.simulacion import campanas, datos, modos
from juego.simulacion.simulacion import PASO, Simulacion

NACIONES = ("china", "china_x", "japon_1937")
GENERICAS_A_PROPOSITO = {"botiquin", "reparacion", "prismaticos", "cuchillo", "mina", "mina_ap", "explosivo", "abastecimiento"}
MAPAS = ("h_shanghai_sihang", "h_taierzhuang", "h_changsha", "h_yenangyaung", "h_hukawng", "h_myitkyina")


def _armas(n):
	return {a for lista in datos.nacion(n).get("armas", {}).values() for a in lista}


def _vehiculos(n):
	return {v for v in datos.nacion(n).get("vehiculos", {}).values() if v}


def test_las_naciones_chinas_existen_y_tienen_su_equipo():
	for n in NACIONES:
		ficha = datos.nacion(n)
		assert ficha, n
		assert ficha.get("bando") == ("eje" if n == "japon_1937" else "aliados"), n
		for clase in datos.orden_clases(n):
			for a in datos.armas_de_clase(clase, n):
				assert a in datos.armas(), (n, clase, a)
				assert a in GENERICAS_A_PROPOSITO or datos.armas()[a].get("base"), (n, clase, a)    # nada genérico de relleno
		for tipo, v in ficha.get("vehiculos", {}).items():
			assert not v or v in datos.vehiculos(), (n, tipo, v)
	for n in ("china", "china_x"):
		assert datos.nacion(n)["grito"] == "clamor_china" and datos.nacion(n)["idioma_gritos"] == "zh"
		assert len(datos.nacion(n)["nombres_bot"]) >= 30 and datos.nacion(n)["rangos_bot"]


def test_el_japon_de_1937_no_tiene_armas_de_despues():
	"""Ni Arisaka Tipo 99 (1939), ni subfusil Tipo 100 (1942), ni fusil antitanque Tipo 97 (en China desde 1940), ni
	Chi-Ha, Zero o Ki-43."""
	assert not _armas("japon_1937") & {"arisaka_99", "type_100", "type_99_lmg", "type_97_at", "type_97_granada",
										"type_100_lanzallamas", "type_97_montada"}
	assert not _vehiculos("japon_1937") & {"a6m_zero", "ki43", "type97_chiha", "type97_shinhoto", "type1_hoha", "d3a_val",
										   "b5n_kate", "kagero"}


def test_la_china_de_1937_no_tiene_material_de_prestamo_y_arriendo():
	assert not _armas("china") & {"bazooka", "m1_garand", "m1_carbine", "thompson", "bren", "mk2", "lanzallamas_m2"}
	assert not _vehiculos("china") & {"m3a3_stuart_cn", "m4a4_sherman_cn", "p40_cacw", "willys_mb", "b25_mitchell"}
	assert {"bazooka", "m1917_enfield_cn"} <= _armas("china_x")
	assert {"m3a3_stuart_cn", "m4a4_sherman_cn"} <= _vehiculos("china_x")


def test_mapas_con_aniversario_secretos_y_en_una_operacion():
	from juego.simulacion import operaciones
	usados = {f["mapa"] for o in operaciones.listar() for f in o["fases"]}
	for m in MAPAS:
		f = catalogo.ficha(m)
		assert f and f.get("historico") and f.get("aniversario"), m
		assert m in usados, m
		mapa = catalogo.construir(f)
		assert len(mapa.banderas) == len(f["nombres_banderas"])
		assert any(s.get("cerca") or s.get("nombre") for s in mapa.secretos), m
	assert catalogo.ficha("h_shanghai_sihang")["equipos"]["A"]["nacion"] == "japon_1937"
	assert catalogo.ficha("h_myitkyina")["equipos"]["A"]["nacion"] == "china_x"


def _campana():
	cs = [c for c in campanas.listar() if c["id"] == "cn_resistencia"]
	assert cs, "la campaña china no aparece"
	return cs[0]


def test_campana_valida_y_traducida():
	assert campanas.validar(_campana()) == []
	# Los textos en los tres idiomas se miran en el archivo: campanas.listar() ya los da en el idioma del juego.
	c = json.loads((Path(__file__).resolve().parent.parent / "data" / "campanas" / "cn_resistencia.json").read_text(encoding="utf-8"))
	assert len(c["misiones"]) == 8
	for clave in ("nombre", "etiqueta", "descripcion", "prologo", "epilogo"):
		assert set(c[clave]) >= {"es", "en", "zh"}, clave
	assert c["etiqueta"]["es"] == "China (1937-1945)" and "1945" in c["descripcion"]["es"], "la campaña va de 1937 a 1945"
	for m in c["misiones"]:
		for clave in ("nombre", "capitulo", "briefing", "narracion_inicio", "narracion_fin"):
			assert set(m[clave]) >= {"es", "en", "zh"}, (m["id"], clave)
			assert "，" in m[clave]["zh"] or "。" in m[clave]["zh"] or len(m[clave]["zh"]) < 12   # puntuación china de ancho completo
	naciones = {(m["ficha_mapa"]["equipos"]["A"]["nacion"], m["ficha_mapa"]["equipos"]["B"]["nacion"]) for m in c["misiones"]}
	assert ("japon_1937", "china") in naciones and ("china_x", "japon") in naciones



def test_la_lista_anuncia_la_campana_china_de_1937_a_1945(app_robot):
	"""(PR 11, gxmygm-stack) La lista ponía «China (1937-1942)», que es el periodo del equipo, no el de la campaña."""
	from juego.interfaz.pantallas_campana import MenuCampanas

	lineas = [o.texto for o in MenuCampanas(app_robot, "segunda_guerra")._ops()]
	china = [t for t in lineas if "Ocho años" in t]
	assert china, lineas
	assert "China (1937-1945)" in china[0] and "1942" not in china[0], china[0]
	# Las demás campañas siguen anunciándose con el nombre de su ejército.
	assert any("Estados Unidos" in t for t in lineas), lineas


@pytest.mark.parametrize("indice", range(8))
def test_las_misiones_arrancan_y_corren(indice):
	m = _campana()["misiones"][indice]
	mapa = catalogo.construir(m["ficha_mapa"])
	sim = Simulacion(mapa, None, {"tickets": 200, "dificultad": m.get("dificultad", "normal")}, semilla=indice + 1)
	ia = Comandante(sim, "normal", semilla=indice + 1)
	yo = m["equipo_jugador"]
	otro = "B" if yo == "A" else "A"
	j = sim.añadir_soldado("Jugador", yo, False, "asalto")
	ia.crear_bots(yo, 6, escuadra_jugador=1, con_jugador=j.id)
	ia.crear_bots(otro, 7)
	modo = modos.Mision(m)
	sim.poner_modo(modo)
	modo.jugador_id = j.id
	naciones = {sim.nacion_de(s) for s in sim.soldados.values()}
	assert m["ficha_mapa"]["equipos"][yo]["nacion"] in naciones
	for _ in range(200):
		sim.paso(PASO)
		ia.paso(PASO)
		sim.sacar_eventos()
	# Ningún vehículo que la misión quita a un bando aparece en él.
	for eq, cambios in ((e, (m["ficha_mapa"]["equipos"][e].get("vehiculos") or {})) for e in ("A", "B")):
		quitados = {t for t, v in cambios.items() if not v}
		assert not [v for v in sim.vehiculos.values() if v.equipo == eq and datos.modelo(v.tipo) in quitados], (m["id"], eq)


# ------------------------------------------------------------------ 1.4.9


def test_cada_lugar_escondido_esta_junto_a_una_bandera_que_existe():
	"""El campo «cerca» de un secreto coloca el lugar junto a la bandera de ese nombre; si no existe, cae en cualquiera
	(el muro oeste de Sihang apuntaba a «El muro oeste», que no es una bandera)."""
	mal = []
	for f in glob.glob("data/mapas/*.json") + glob.glob("data/mods/*/mapas/*.json"):
		d = json.load(open(f, encoding="utf-8"))
		banderas = set(d.get("nombres_banderas", []))
		for s in d.get("secretos", []):
			if s.get("tipo") != "documento" and s.get("cerca") not in banderas:
				mal.append((f, s.get("cerca")))
	assert not mal, mal


NUEVOS = ("h_wanjialing", "h_kunlun", "h_changde", "h_hengyang", "h_songshan", "h_hunan_occidental")


def test_ocho_anos_llega_a_1945_con_ocho_misiones():
	c = json.load(open("data/campanas/cn_resistencia.json", encoding="utf-8"))
	assert len(c["misiones"]) == 8
	assert [m["mapa"] for m in c["misiones"][6:]] == ["h_hengyang", "h_hunan_occidental"]
	assert "1945" in c["descripcion"]["es"] and "1945" in c["descripcion"]["en"] and "1945" in c["descripcion"]["zh"]
	assert c["misiones"][7]["ficha_mapa"]["equipos"]["B"]["nacion"] == "china_x"        # el Nuevo 6.º Ejército
	for m in c["misiones"]:
		for clave in ("nombre", "capitulo", "briefing", "narracion_inicio", "narracion_fin"):
			assert all(m[clave].get(i) for i in ("es", "en", "zh")), (m["id"], clave)


def test_las_seis_batallas_nuevas_estan_traducidas_y_sin_vehiculos_inventados():
	from juego.simulacion import datos
	en = json.load(open("data/idiomas/en/textos.json", encoding="utf-8"))["textos"]
	zh = json.load(open("data/idiomas/zh/textos.json", encoding="utf-8"))["textos"]
	for ident in NUEVOS:
		d = json.load(open(f"data/mapas/{ident}.json", encoding="utf-8"))
		assert d["historico"] and d.get("aniversario") and d.get("secretos")
		for t in [d["nombre"], d["descripcion"], *d["nombres_banderas"], *d["nombres_pueblos"]] + [s[k] for s in d["secretos"] for k in ("nombre", "texto")]:
			assert en.get(t) and zh.get(t), (ident, t)
		for eq in d["equipos"].values():
			assert eq["nacion"] in datos.naciones(), eq
			for v in (eq.get("vehiculos") or {}).values():
				assert v == "" or v in datos.vehiculos(), (ident, v)
	# En 1938 y 1939 no hay cazas ni bombarderos en el mapa (ningún tipo consta en las fuentes); Kunlun lleva los T-26.
	assert json.load(open("data/mapas/h_kunlun.json", encoding="utf-8"))["equipos"]["A"]["vehiculos"]["tanque_pesado"] == "t26_cn"
	for ident in ("h_wanjialing", "h_kunlun"):
		assert json.load(open(f"data/mapas/{ident}.json", encoding="utf-8"))["aviacion"] is False


def test_el_ejercito_chino_llega_a_1945():
	from juego.simulacion import datos
	assert datos.nacion("china")["nombre"] == "China (1937-1945)"
