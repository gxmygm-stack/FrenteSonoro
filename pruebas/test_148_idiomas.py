"""1.4.8: lo que falta en un idioma sale en inglés (no en español), el chino de la comunidad está completo y los manuales
se abren en el idioma del juego, luego en inglés y al final en español."""
import json
import re

from juego.nucleo import i18n, rutas


def _con_idioma(codigo):
	i18n.cargar(codigo)


def test_cadena_de_idiomas():
	try:
		_con_idioma("zh")
		assert i18n.cadena() == ["zh", "en", "es"]
		_con_idioma("en")
		assert i18n.cadena() == ["en", "es"]
	finally:
		_con_idioma("es")
	assert i18n.cadena("es")[0] == "es"


def test_lo_que_falta_sale_en_ingles(data_temporal):
	carpeta = data_temporal / "idiomas" / "xx"
	carpeta.mkdir()
	(carpeta / "textos.json").write_text(json.dumps({"textos": {"Idioma": "Lingvo"}}), encoding="utf-8")
	try:
		i18n.cargar("xx")
		assert i18n.tr("Idioma") == "Lingvo"
		assert i18n.tr("Volver") == "Back"                       # no está en xx: el inglés
		assert i18n.de_dict({"es": "Hola", "en": "Hello"}) == "Hello"
		assert i18n.de_dict({"es": "Hola", "en": "Hello", "xx": "Saluton"}) == "Saluton"
		assert i18n.de_dict({"es": "Hola"}) == "Hola"            # ni xx ni inglés: el español
	finally:
		i18n.cargar("es")


def test_el_espanol_no_cambia():
	i18n.cargar("es")
	assert i18n.tr("Volver") == "Volver"
	assert i18n.de_dict({"es": "Hola", "en": "Hello"}) == "Hola"


def test_catalogos_completos_y_con_huecos_bien():
	origen = json.loads((rutas.idiomas() / "en" / "textos.json").read_text(encoding="utf-8"))["textos"]
	for codigo in ("en", "zh"):
		t = json.loads((rutas.idiomas() / codigo / "textos.json").read_text(encoding="utf-8"))["textos"]
		faltan = [k for k, v in t.items() if not v]
		assert not faltan, (codigo, faltan[:5])
		assert set(origen) <= set(t) or codigo == "en", (codigo, sorted(set(origen) - set(t))[:5])
		mal = [k for k, v in t.items() if i18n.huecos(k) != i18n.huecos(v)]
		assert not mal, (codigo, mal[:5])


def test_cada_manual_existe_en_cada_idioma():
	docs = rutas.docs()
	for d in sorted(docs.glob("*.html")):
		if re.search(r"_[a-z]{2}\.html$", d.name):
			continue
		for codigo in ("en", "zh"):
			trad = docs / d.name.replace(".html", f"_{codigo}.html")
			assert trad.exists(), trad.name
			texto = trad.read_text(encoding="utf-8")
			assert f'lang="{"zh-CN" if codigo == "zh" else "en"}"' in texto, trad.name
			for href in re.findall(r'href="([^"#:]+\.html)', texto):
				assert href.endswith(f"_{codigo}.html"), (trad.name, href)


def test_cada_leeme_tiene_su_traduccion():
	raiz = rutas.data().parent
	for leeme in list(raiz.glob("data/**/LEEME.txt")):
		for codigo in ("en", "zh"):
			assert (leeme.parent / f"LEEME_{codigo}.txt").exists(), f"{leeme.parent.relative_to(raiz)} sin LEEME_{codigo}.txt"
	for doc in ("README", "CHANGELOG", "CONTRIBUTING"):
		for codigo in ("en", "zh"):
			assert (raiz / f"{doc}_{codigo}.md").exists(), f"{doc}_{codigo}.md"
