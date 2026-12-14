"""1.4.9 (foro, Def-Leppard): en Eben-Emael (1940) salía el FG 42, que llegó en 1943. Creta y Eben-Emael usan ahora los
«Paracaidistas alemanes (1940-1941)», sin el FG 42 ni el Panzerfaust; Pegaso y Varsity (1944-1945) siguen con los de
siempre."""
import json
from pathlib import Path

MOD = Path("data/mods/paracaidistas")
TARDIAS = {"fg42", "panzerfaust", "flammenwerfer_41"}


def _json(rel):
	return json.load(open(MOD / rel, encoding="utf-8"))


def test_el_ejercito_de_1941_no_tiene_armas_posteriores():
	n = _json("datos/naciones.json")["paracaidistas_alemanes_1941"]
	armas = {a for lista in n["armas"].values() for a in lista}
	assert not armas & TARDIAS, armas & TARDIAS
	assert "mg34_bipode" in n["armas"]["ametralladora"] and n["armas"]["antitanque"] == ["pzb39"]
	tardio = _json("datos/naciones.json")["paracaidistas_alemanes"]
	assert "fg42" in tardio["armas"]["ametralladora"]                 # los de 1944-1945 siguen con su FG 42


def test_creta_y_eben_emael_usan_el_de_1941_y_las_demas_el_tardio():
	for mapa, esperado in (("paracaidistas_creta", "paracaidistas_alemanes_1941"), ("paracaidistas_eben_emael", "paracaidistas_alemanes_1941")):
		assert _json(f"mapas/{mapa}.json")["equipos"]["A"]["nacion"] == esperado, mapa
	assert _json("misiones/paracaidistas_eben_emael_amanecer.json")["ficha_mapa"]["equipos"]["A"]["nacion"] == "paracaidistas_alemanes_1941"
	for m in _json("campanas/alas_y_seda.json")["misiones"]:
		texto = json.dumps(m)
		if m["mapa"] == "paracaidistas_creta":
			assert '"paracaidistas_alemanes"' not in texto
		elif m["mapa"] == "paracaidistas_varsity" and "paracaidistas_alemanes" in texto:
			assert '"paracaidistas_alemanes_1941"' not in texto


def test_tiene_todo_lo_que_tiene_un_ejercito_del_mod():
	for archivo, ruta in (("datos/ia.json", ("doctrina",)), ("datos/progresion.json", ("rangos",)), ("datos/comandante.json", ("por_nacion",))):
		d = _json(archivo)
		for k in ruta:
			d = d[k]
		assert "paracaidistas_alemanes_1941" in d, archivo
	for idioma in ("en", "zh"):
		textos = _json(f"idiomas/{idioma}/textos.json")["textos"]
		n = _json("datos/naciones.json")["paracaidistas_alemanes_1941"]
		assert textos.get(n["nombre"]) and textos.get(n["descripcion"]), idioma


def test_sus_armas_y_vehiculos_existen(monkeypatch):
	from juego.nucleo import mods
	from juego.simulacion import datos
	monkeypatch.setenv("FRENTE_TODOS_LOS_MODS", "1")
	mods.listar.cache_clear()
	try:
		datos.cargar(forzar=True)
		n = datos.nacion("paracaidistas_alemanes_1941")
		assert n, "el ejército no se carga con el mod activo"
		for lista in n["armas"].values():
			for a in lista:
				assert a in datos.armas(), a
		for v in n["vehiculos"].values():
			assert v is None or v in datos.vehiculos(), v
	finally:
		monkeypatch.delenv("FRENTE_TODOS_LOS_MODS")
		mods.listar.cache_clear()
		datos.cargar(forzar=True)
