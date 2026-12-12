"""1.4.7: el idioma se elige solo mirando el de Windows (como Puerto Bravo) y el progreso de las campañas ya no se pierde."""
import json
import shutil

from juego.nucleo import config, i18n


def test_cualquier_espanol_arranca_en_espanol(monkeypatch):
	monkeypatch.delenv("FRENTE_IDIOMA", raising=False)
	for s in ("es", "es_ES", "es-MX", "es_US", "es_419", "ES_ar.UTF-8"):
		assert i18n.elegir("auto", sistema=s) == "es", s


def test_un_idioma_traducido_arranca_en_el_y_otro_en_ingles(monkeypatch):
	monkeypatch.delenv("FRENTE_IDIOMA", raising=False)
	assert i18n.elegir("auto", sistema="en_GB") == "en"
	assert i18n.elegir("auto", sistema="fr_FR") == "en"        # francés no está: inglés
	assert i18n.elegir("auto", sistema="") == "es"             # no se sabe: el idioma del juego


def test_un_idioma_nuevo_se_encuentra_solo(data_temporal, monkeypatch):
	monkeypatch.delenv("FRENTE_IDIOMA", raising=False)
	nuevo = data_temporal / "idiomas" / "fr"
	nuevo.mkdir()
	(nuevo / "textos.json").write_text(json.dumps({"textos": {"Idioma": "Langue"}}), encoding="utf-8")
	assert ("fr", "Français") in i18n.disponibles()            # sin idioma.json: el nombre sale de la tabla
	assert i18n.elegir("auto", sistema="fr_CA") == "fr"
	assert i18n.elegir("auto", sistema="fr_FR") == "fr"
	shutil.copytree(nuevo, data_temporal / "idiomas" / "pt_br")
	assert i18n.elegir("auto", sistema="pt_PT") == "pt_br"     # la variante que haya, mejor que inglés


def test_lo_elegido_en_opciones_manda(monkeypatch):
	monkeypatch.delenv("FRENTE_IDIOMA", raising=False)
	assert i18n.elegir("en") == "en"
	assert i18n.elegir("es") == "es"
	assert i18n.elegir("xx", sistema="es_MX") == "es"          # una carpeta que ya no está: como «auto»
	assert config.POR_DEFECTO["general"]["idioma"] == "auto"


def test_las_campanas_y_medallas_sobreviven_al_volver_a_abrir(tmp_path):
	ruta = tmp_path / "opciones.json"
	c = config.Config(ruta)
	p = c.obtener("perfil")
	p["campanas"] = {"vietnam": 3}
	p["medallas"] = {"vietnam": ["bronce"]}
	p["misiones_hechas"] = ["la_drang"]
	p["laboratorio_aciertos"] = 7
	c.poner("perfil", p)
	otra = config.Config(ruta)
	q = otra.obtener("perfil")
	assert q["campanas"] == {"vietnam": 3}
	assert q["medallas"] == {"vietnam": ["bronce"]}
	assert q["misiones_hechas"] == ["la_drang"]
	assert q["laboratorio_aciertos"] == 7
	otra.guardar()                                              # y guardarlo otra vez no lo tira
	assert config.Config(ruta).obtener("perfil")["campanas"] == {"vietnam": 3}


def test_las_demas_secciones_siguen_tirando_lo_desconocido(tmp_path):
	ruta = tmp_path / "opciones.json"
	ruta.write_text(json.dumps({"general": {"no_existe": 1}, "perfil": {"cosa_nueva": 2}}), encoding="utf-8")
	c = config.Config(ruta)
	assert c.obtener("general.no_existe") is None
	assert c.obtener("perfil.cosa_nueva") == 2
