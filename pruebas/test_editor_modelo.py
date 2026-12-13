"""Pruebas del editor de contenidos: modelo, plantillas, packs, mods e idiomas sin ventanas, y pruebas de humo de la
interfaz (ventana y diálogos, con su revisión de teclado).

Nunca tocan el data real: copian lo que necesitan a tmp_path.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
	sys.path.insert(0, str(RAIZ))

from editor import contenido, modelo, plantillas  # noqa: E402
from juego.nucleo import cifrado  # noqa: E402
from juego.nucleo.cifrado import EXT, LEGIBLE, MARCA, esta_cifrado, escribir_json, leer_json  # noqa: E402

DATA_REAL = RAIZ / "data"


def _copiar(origen: Path, destino: Path) -> None:
	destino.parent.mkdir(parents=True, exist_ok=True)
	shutil.copy(cifrado.ruta(origen), destino.with_suffix(cifrado.ruta(origen).suffix))


@pytest.fixture
def data(tmp_path: Path) -> Path:
	"""Una carpeta data mínima con copias de los archivos reales, un mod protegido, un idioma, voces y un pack."""
	d = tmp_path / "data"
	for nombre in ("armas", "clases", "vehiculos"):
		_copiar(DATA_REAL / "datos" / f"{nombre}.json", d / "datos" / f"{nombre}.json")
	_copiar(DATA_REAL / "mapas" / "valle_del_trigo.json", d / "mapas" / "valle_del_trigo.json")
	for sub in ("mapas_usuario", "misiones", "misiones_usuario"):
		(d / sub).mkdir(parents=True)
	_copiar(DATA_REAL / "sonidos" / "catalogo.json", d / "sonidos" / "catalogo.json")
	_copiar(DATA_REAL / "voces" / "frases.json", d / "voces" / "frases.json")
	(d / "idiomas" / "en").mkdir(parents=True)
	escribir_json(d / "idiomas" / "en" / "textos.json", {"_info": "x", "textos": {"Aliados": "Allies", "Eje": "", "Hola {n}": "Hi {n}"}}, cifrado=False)
	escribir_json(d / "idiomas" / "en" / "idioma.json", {"codigo": "en", "nombre": "English"}, cifrado=False)
	(d / "mods" / "mio" / "datos").mkdir(parents=True)
	escribir_json(d / "mods" / "mio" / "datos" / "armas.json", {"fusil": {"daño": 60}}, cifrado=True)
	serie = d / "sonidos" / "serie"
	serie.mkdir(parents=True)
	(serie / "disparo_fusil.ogg").write_bytes(b"OggS")
	return d


def _mod(data: Path) -> Path:
	return data / "mods" / "mio" / "datos" / "armas.fsd"


# ------------------------------------------------------------------ lista de archivos y formas
def test_listar_archivos_por_categorias(data):
	entradas = modelo.listar_archivos(data)
	por_cat = {}
	for e in entradas:
		por_cat.setdefault(e.categoria, []).append(e)
	assert [e.ruta.name for e in por_cat["armas"]] == ["armas.json"]
	assert por_cat["mapas"][0].tipo == modelo.MAPA
	assert [e.etiqueta for e in por_cat["idiomas"]] == ["en/idioma.json", "en/textos.json"]
	assert por_cat["voces"][0].tipo == modelo.VOCES
	mod = por_cat["mods"][0]
	assert mod.ruta.suffix == EXT and mod.protegido and mod.tipo == modelo.ARMAS
	assert mod.etiqueta == "mio/datos/armas.fsd" and mod.texto().endswith("protegido")
	assert por_cat["armas"][0].texto().endswith("legible")
	orden = [c for c, _ in modelo.CATEGORIAS]
	assert [orden.index(e.categoria) for e in entradas] == sorted(orden.index(e.categoria) for e in entradas)


def test_lista_un_archivo_por_nombre_y_fsd(data):
	escribir_json(data / "mapas_usuario" / "mio.json", {"nombre": "x"}, cifrado=True)
	nombres = [e.ruta.name for e in modelo.listar_archivos(data) if e.categoria == "mapas_usuario"]
	assert nombres == ["mio.fsd"]


# ------------------------------------------------------------------ abrir y guardar
def test_roundtrip_legible_conserva_forma_y_hace_bak(data):
	ruta = data / "datos" / "armas.json"
	doc = modelo.Documento.abrir(ruta)
	assert not doc.protegido and doc.tipo == modelo.ARMAS
	doc.fijar(("fusil", "daño"), 77)
	assert doc.modificado
	assert doc.guardar() == ruta
	assert not esta_cifrado(ruta) and not ruta.with_suffix(EXT).exists()
	assert json.loads(ruta.read_text(encoding="utf-8"))["fusil"]["daño"] == 77
	bak = ruta.with_name("armas.json.bak")
	assert json.loads(bak.read_text(encoding="utf-8"))["fusil"]["daño"] == 55
	assert not doc.modificado


def test_roundtrip_protegido_fsd(data):
	ruta = _mod(data)
	doc = modelo.Documento.abrir(ruta)
	assert doc.protegido and doc.datos == {"fusil": {"daño": 60}}
	doc.fijar(("fusil", "daño"), 61)
	assert doc.guardar() == ruta
	assert ruta.read_bytes().startswith(MARCA)
	assert leer_json(ruta) == {"fusil": {"daño": 61}}
	assert esta_cifrado(ruta.with_name("armas.fsd.bak"))


def test_guardar_protegido_y_legible_cambian_extension(data):
	legible = data / "datos" / "clases.json"
	doc = modelo.Documento.abrir(legible)
	original = doc.datos
	protegido = doc.guardar(protegido=True)
	assert protegido == legible.with_suffix(EXT) and doc.ruta == protegido and doc.protegido
	assert esta_cifrado(protegido) and not legible.exists()
	assert legible.with_name("clases.json.bak").exists()
	assert [e.ruta.name for e in modelo.listar_archivos(data) if e.categoria == "clases"] == ["clases.fsd"]
	doc.guardar(protegido=False)
	assert legible.exists() and not protegido.exists() and not doc.protegido
	assert leer_json(legible) == original


def test_archivo_json_antiguo_cifrado_pasa_a_fsd(data):
	viejo = data / "mapas_usuario" / "viejo.json"
	viejo.write_bytes(cifrado.cifrar({"nombre": "Viejo", "bioma": "campo"}))
	doc = modelo.Documento.abrir(viejo)
	assert doc.protegido
	assert doc.guardar() == viejo.with_suffix(EXT)
	assert not viejo.exists()


def test_exportar_no_toca_otros_archivos_e_importar(data, tmp_path):
	doc = modelo.Documento.abrir(_mod(data))
	legible = doc.exportar(tmp_path / "exportado.json")
	assert json.loads(legible.read_text(encoding="utf-8")) == {"fusil": {"daño": 60}}
	prot = doc.exportar(tmp_path / "exportado.json", protegido=True)
	assert prot.suffix == EXT and leer_json(prot) == {"fusil": {"daño": 60}}
	assert legible.exists()  # exportar nunca borra la otra forma
	escribir_json(tmp_path / "otro.json", {"pistola": {"daño": 30}}, cifrado=True)
	doc.importar(tmp_path / "otro.fsd")
	assert doc.modificado and doc.datos == {"pistola": {"daño": 30}}
	doc.deshacer()
	assert doc.datos == {"fusil": {"daño": 60}}


def test_desproteger_proteger_y_proteger_todos(data):
	ruta = _mod(data)
	nueva = modelo.desproteger(ruta)
	assert nueva == ruta.with_suffix(LEGIBLE) and not ruta.exists() and not esta_cifrado(nueva)
	assert modelo.desproteger(nueva) is None
	assert modelo.proteger(nueva) == ruta and ruta.exists() and not nueva.exists()
	n, errores = modelo.proteger_todos(data)
	assert not errores
	assert all(e.protegido and e.ruta.suffix == EXT for e in modelo.listar_archivos(data))
	assert n == len(modelo.listar_archivos(data)) - 1
	assert leer_json(data / "datos" / "armas.json")["fusil"]["modo"] == "bala"


# ------------------------------------------------------------------ operaciones y deshacer
def _doc_lista() -> modelo.Documento:
	return modelo.Documento.nuevo(Path("x.json"), {"objetivos": [{"tipo": "capturar"}, {"tipo": "eliminar"}], "a": 1, "b": 2})


def test_anadir_en_lista_y_objeto():
	doc = _doc_lista()
	assert doc.anadir(("objetivos",), {"tipo": "llegar"}, despues_de=0) == ("objetivos", 1)
	assert [o["tipo"] for o in doc.datos["objetivos"]] == ["capturar", "llegar", "eliminar"]
	assert doc.anadir((), 5, clave="c", despues_de="objetivos") == ("c",)
	assert list(doc.datos) == ["objetivos", "c", "a", "b"]
	with pytest.raises(modelo.ErrorEdicion):
		doc.anadir((), 1, clave="a")
	with pytest.raises(modelo.ErrorEdicion):
		doc.anadir(("a",), 1)


def test_duplicar_borrar_mover_renombrar():
	doc = modelo.Documento.nuevo(Path("armas.json"), {"fusil": {"id": "fusil", "daño": 1}, "pistola": {}})
	assert doc.duplicar(("fusil",)) == ("fusil_copia",)
	assert list(doc.datos) == ["fusil", "fusil_copia", "pistola"] and doc.datos["fusil_copia"]["id"] == "fusil_copia"
	assert doc.duplicar(("fusil",)) == ("fusil_copia_2",)
	assert doc.borrar(("fusil_copia_2",)) == ("fusil_copia",)
	assert doc.mover(("pistola",), -1) == ("pistola",) and list(doc.datos) == ["fusil", "pistola", "fusil_copia"]
	assert doc.renombrar(("fusil_copia",), "carabina") == ("carabina",)
	assert doc.datos["carabina"]["id"] == "carabina" and list(doc.datos)[-1] == "carabina"
	with pytest.raises(modelo.ErrorEdicion):
		doc.renombrar(("carabina",), "fusil")
	lista = _doc_lista()
	assert lista.borrar(("objetivos", 1)) == ("objetivos", 0)
	with pytest.raises(modelo.ErrorEdicion):
		lista.mover(("objetivos", 0), 1)
	with pytest.raises(modelo.ErrorEdicion):
		lista.renombrar(("objetivos", 0), "x")


def test_deshacer_y_rehacer():
	doc = _doc_lista()
	assert not doc.puede_deshacer()
	doc.fijar(("a",), 10)
	doc.duplicar(("objetivos", 0))
	doc.renombrar(("b",), "beta")
	assert len(doc._deshacer) == 3
	doc.deshacer()
	assert "b" in doc.datos and "beta" not in doc.datos
	doc.deshacer()
	assert len(doc.datos["objetivos"]) == 2
	doc.rehacer()
	assert len(doc.datos["objetivos"]) == 3
	doc.deshacer()
	doc.deshacer()
	assert doc.datos["a"] == 1
	with pytest.raises(modelo.ErrorEdicion):
		doc.deshacer()
	# una orden que falla no deja un paso vacío
	with pytest.raises(modelo.ErrorEdicion):
		doc.anadir((), 1, clave="a")
	assert not doc.puede_deshacer()


def test_buscar_y_sin_traducir(data):
	doc = _doc_lista()
	assert ("objetivos", 1, "tipo") in doc.buscar("ELIMIN")
	idioma = modelo.Documento.abrir(data / "idiomas" / "en" / "textos.json")
	assert idioma.sin_traducir() == [("textos", "Eje")]


def test_convertir_texto_y_etiquetas():
	assert modelo.convertir_texto("12", 3) == 12
	assert modelo.convertir_texto("1,5", 3) == 1.5
	assert modelo.convertir_texto("sí", False) is True
	with pytest.raises(ValueError):
		modelo.convertir_texto("doce", 3)
	assert modelo.etiqueta_nodo("daño", 55) == "daño: 55, número entero"
	assert modelo.etiqueta_nodo(0, {"nombre": "Fusil", "x": 1}) == "elemento 1: Fusil, objeto con 2 campos"
	assert modelo.etiqueta_nodo(0, {"clave": "disparo", "x": 1}) == "elemento 1: disparo, objeto con 2 campos"
	assert modelo.etiqueta_nodo("eje", "") == "eje: vacío, texto"


def test_enumeraciones():
	assert modelo.enumeracion_para(modelo.MAPA, ("bioma",)) == modelo.biomas()
	assert "capturar" in modelo.enumeracion_para(modelo.MISION, ("objetivos", 0, "tipo"))
	assert modelo.enumeracion_para(modelo.ARMAS, ("fusil", "modo")) == modelo.MODOS_ARMA
	assert modelo.enumeracion_para(modelo.VEHICULOS, ("jeep", "categoria")) == modelo.CATEGORIAS_VEHICULO
	assert modelo.enumeracion_para(modelo.MISION, ("equipo_jugador",)) == ("A", "B")
	assert modelo.enumeracion_para(modelo.MAPA, ("banderas", 0, "dueño")) == modelo.DUEÑOS
	assert "deposito" in modelo.enumeracion_para(modelo.MISION, ("objetivos", 0, "clase_objetivo"))
	assert modelo.enumeracion_para(modelo.ARMAS, ("fusil", "daño")) is None


# ------------------------------------------------------------------ validación
def test_validar_todo_sin_errores_en_los_datos_reales_copiados(data):
	assert modelo.validar_todo(data) == []


def test_validar_mapa_rangos(data):
	doc = modelo.Documento.abrir(data / "mapas" / "valle_del_trigo.json")
	doc.fijar(("bioma",), "luna")
	doc.fijar(("num_banderas",), 40)
	doc.fijar(("relieve",), 3)
	doc.fijar(("banderas",), [{"nombre": "X", "pos": [5000, 10], "dueño": "C"}])
	doc.fijar(("vehiculos",), [{"tipo": "ovni", "equipo": "A", "pos": [1, 1, 0]}])
	errores = " ".join(doc.validar())
	for texto in ("luna", "banderas", "relieve", "fuera del mapa", "dueño desconocido", "ovni"):
		assert texto in errores, texto


def test_validar_datos_referencias_y_mod(data):
	doc = modelo.Documento.abrir(data / "datos" / "clases.json")
	doc.fijar(("asalto", "armas"), ["no_existe"])
	assert any("no_existe" in e for e in doc.validar())
	veh = modelo.Documento.abrir(data / "datos" / "vehiculos.json")
	veh.fijar(("jeep", "asientos", 1, "armas"), ["rayo_laser"])
	assert any("rayo_laser" in e for e in veh.validar())
	armas = modelo.Documento.abrir(data / "datos" / "armas.json")
	armas.fijar(("fusil", "modo"), "rayo")
	armas.fijar(("fusil", "sonido"), "no_suena")
	armas.fijar(("fusil", "daño"), -3)
	errores = " ".join(armas.validar())
	assert "rayo" in errores and "no_suena" in errores and "daño" in errores
	assert modelo.Documento.abrir(_mod(data)).validar() == []


def test_validar_mision_banderas_fuera_de_rango(data):
	ficha = leer_json(data / "mapas" / "valle_del_trigo.json")
	doc = modelo.nueva_mision(ficha, "asalto", semilla=3, carpeta=data / "misiones_usuario")
	assert doc.validar() == []
	doc.anadir(("objetivos",), {"tipo": "capturar", "bandera": 9})
	doc.anadir(("objetivos",), {"tipo": "sobrevivir", "segundos": 0})
	errores = " ".join(doc.validar())
	assert "bandera 9" in errores and "segundos" in errores


def test_validar_idioma_sonidos_y_voces(data):
	idioma = modelo.Documento.abrir(data / "idiomas" / "en" / "textos.json")
	assert idioma.validar() == []
	idioma.fijar(("textos", "Hola {n}"), "Hi")
	assert any("huecos" in e for e in idioma.validar())
	cat = modelo.Documento.abrir(data / "sonidos" / "catalogo.json")
	cat.duplicar(("sonidos", 0))
	cat.fijar(("sonidos", 1, "clave"), cat.datos["sonidos"][0]["clave"])
	assert any("repetida" in e for e in cat.validar())
	voces = modelo.Documento.abrir(data / "voces" / "frases.json")
	assert voces.validar() == []
	voces.fijar(("frases", "recibido", "es"), "")
	assert any("recibido" in e for e in voces.validar())


# ------------------------------------------------------------------ plantillas
def _usar(doc, id_plantilla, ruta=(), **valores):
	p = plantillas.plantilla(doc, id_plantilla, ruta)
	assert p is not None, id_plantilla
	return plantillas.aplicar(doc, p, valores)


@pytest.mark.parametrize("modo", modelo.MODOS_ARMA)
def test_plantilla_arma_de_cada_modo(data, modo):
	doc = modelo.Documento.abrir(data / "datos" / "armas.json")
	r = _usar(doc, "arma", ("fusil",), id=f"nueva_{modo}", nombre="Nueva", modo=modo)
	assert r == (f"nueva_{modo}",) and list(doc.datos).index(r[0]) == list(doc.datos).index("fusil") + 1
	assert doc.datos[r[0]]["modo"] == modo and doc.datos[r[0]]["nombre"] == "Nueva"
	assert doc.validar() == []


def test_plantilla_arma_rechaza_id_malo(data):
	doc = modelo.Documento.abrir(data / "datos" / "armas.json")
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "arma", id="Fusil Largo", nombre="x", modo="bala")
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "arma", id="fusil", nombre="x", modo="bala")
	assert not doc.puede_deshacer()


def test_plantilla_clase_con_ranuras(data):
	doc = modelo.Documento.abrir(data / "datos" / "clases.json")
	r = _usar(doc, "clase", id="zapador", nombre="Zapador", descripcion="d", ranura1="fusil", ranura2="", ranura3="mina", ranura4="", ranura5="")
	assert doc.datos[r[0]]["armas"] == ["fusil", "mina"]
	assert doc.validar() == []
	r2 = _usar(doc, "arma_lista", ("zapador",), arma="granada")
	assert r2 == ("zapador", "armas", 2)


@pytest.mark.parametrize("categoria", modelo.CATEGORIAS_VEHICULO)
def test_plantilla_vehiculo_de_cada_categoria_y_asiento(data, categoria):
	doc = modelo.Documento.abrir(data / "datos" / "vehiculos.json")
	r = _usar(doc, "vehiculo", id=f"v_{categoria}", nombre="V", categoria=categoria, arma="")
	assert doc.datos[r[0]]["categoria"] == categoria and doc.datos[r[0]]["asientos"]
	a = _usar(doc, "asiento", r, nombre="artillero", arma="ametralladora_vehiculo", torreta=True, propias=False)
	assert doc.obtener(a) == {"nombre": "artillero", "armas": ["ametralladora_vehiculo"], "torreta": True}
	assert doc.validar() == []


def test_plantilla_mod_sobrescribe(data):
	doc = modelo.Documento.abrir(_mod(data))
	ids = [p.id for p in plantillas.plantillas_para(doc, ())]
	assert ids[0] == "sobrescribir" and "arma" in ids
	r = _usar(doc, "sobrescribir", id="pistola", solo="daño, alcance")
	assert set(doc.datos["pistola"]) == {"daño", "alcance"}
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "sobrescribir", id="subfusil", solo="inventado")
	assert r == ("pistola",)


def test_plantillas_mapa(data):
	doc = modelo.Documento.abrir(data / "mapas" / "valle_del_trigo.json")
	_usar(doc, "bandera", nombre="El Faro", x=100.0, y=200.0, dueño="A", radio=14)
	_usar(doc, "bandera", ("banderas", 0), nombre="La Loma", x=300.0, y=400.0, dueño="neutral", radio=14)
	_usar(doc, "vehiculo_mapa", tipo="jeep", equipo="B", x=50.0, y=60.0, z=0.0, rumbo=90.0)
	_usar(doc, "base", equipo="A", x=550.0, y=90.0)
	_usar(doc, "nombre_pueblo", nombre="Villanueva")
	assert [b["nombre"] for b in doc.datos["banderas"]] == ["El Faro", "La Loma"]
	assert doc.datos["vehiculos"][0]["pos"] == [50.0, 60.0, 0.0]
	assert doc.datos["bases"]["A"]["pos"] == [550.0, 90.0]
	assert doc.validar() == []
	texto = modelo.resumen_mapa(doc.datos, data)
	assert "Banderas: 2 (colocadas a mano)." in texto and "La Loma" in texto and "Vehículos: 1 (colocados a mano)." in texto
	nuevo = modelo.nuevo_mapa("X", carpeta=data / "mapas_usuario")
	del nuevo.datos["vegetacion"]
	_usar(nuevo, "campo_mapa", campo="vegetacion")
	assert nuevo.datos["vegetacion"] == 0.5


def test_plantillas_objetivos_de_cada_tipo(data):
	ficha = leer_json(data / "mapas" / "valle_del_trigo.json")
	doc = modelo.nueva_mision(ficha, "supervivencia", semilla=1, carpeta=data / "misiones_usuario")
	antes = len(doc.datos["objetivos"])
	for tipo in modelo.tipos_objetivo():
		p = plantillas.plantilla(doc, f"objetivo_{tipo}")
		valores = {c.clave: c.defecto for c in p.campos}
		if tipo in modelo.CON_ZONA:
			valores["bandera"] = 1
		plantillas.aplicar(doc, p, valores)
	tipos = [o["tipo"] for o in doc.datos["objetivos"][antes:]]
	assert tipos == list(modelo.tipos_objetivo())
	assert doc.validar() == []
	texto = modelo.resumen_mision(doc.datos)
	assert "Objetivos, en orden:" in texto and "Briefing que se leerá al empezar:" in texto
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "objetivo_llegar", zona="", bandera=None, radio=30)


def test_plantillas_sonido_frase_voz_y_texto(data):
	cat = modelo.Documento.abrir(data / "sonidos" / "catalogo.json")
	r = _usar(cat, "sonido", clave="silbato", categoria="interfaz", grupo="Menús", bucle=False, descripcion="Un silbato.", receta="", variantes=2)
	assert cat.obtener(r) == {"clave": "silbato", "categoria": "interfaz", "grupo": "Menús", "bucle": False, "descripcion": "Un silbato.", "variantes": 2}
	with pytest.raises(modelo.ErrorEdicion):
		_usar(cat, "sonido", clave="silbato", categoria="interfaz", grupo="", bucle=False, descripcion="", receta="", variantes=1)
	voces = modelo.Documento.abrir(data / "voces" / "frases.json")
	r = _usar(voces, "frase", clave="a_cubierto", es="¡A cubierto!", en="Take cover!", grupo="grito")
	assert voces.obtener(r) == {"es": "¡A cubierto!", "en": "Take cover!", "grupo": "grito"}
	r = _usar(voces, "voz", clave="eje_9", equipo="eje", genero="m", descripcion="d", phonon_es="", phonon_en="")
	assert voces.obtener(r) == {"equipo": "eje", "genero": "m", "descripcion": "d"}
	assert voces.validar() == []
	idioma = modelo.Documento.abrir(data / "idiomas" / "en" / "textos.json")
	r = _usar(idioma, "texto", origen="Adiós", traduccion="Goodbye")
	assert r == ("textos", "Adiós") and idioma.validar() == []


# ------------------------------------------------------------------ packs, mods e idiomas
def test_pack_crear_cobertura_poner_y_quitar(data, tmp_path):
	ruta = contenido.crear_pack("mi_pack", "Mi pack", autor="Yo", licencia="CC0", data=data, protegido=True)
	assert ruta == data / "sonidos" / "packs" / "mi_pack" / "pack.fsd"
	assert leer_json(ruta)["nombre"] == "Mi pack"
	assert [e.tipo for e in modelo.listar_archivos(data) if e.categoria == "packs"] == [modelo.PACK]
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_pack("mi_pack", "Otro", data=data)
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_pack("Mal Nombre", "x", data=data)
	carpeta = ruta.parent
	origen = tmp_path / "grabacion.wav"
	origen.write_bytes(b"RIFF")
	assert contenido.poner_sonido(carpeta, "disparo_fusil", origen).name == "disparo_fusil.wav"
	assert contenido.poner_sonido(carpeta, "disparo_fusil", origen, sustituir=False).name == "disparo_fusil__2.wav"
	estado = next(e for e in contenido.cobertura_pack(carpeta, data) if e.clave == "disparo_fusil")
	assert len(estado.en_pack) == 2 and estado.de_serie and estado.estado.startswith("en el pack")
	assert contenido.poner_sonido(carpeta, "disparo_fusil", origen).name == "disparo_fusil.wav"
	assert len(contenido.archivos_de_clave(carpeta, "disparo_fusil")) == 1
	(carpeta / "inventado.ogg").write_bytes(b"x")
	assert [p.name for p in contenido.archivos_sobrantes(carpeta, data)] == ["inventado.ogg"]
	texto = contenido.resumen_pack(carpeta, data)
	assert "disparo_fusil" in texto and "inventado.ogg" in texto
	assert contenido.quitar_sonido(carpeta, "disparo_fusil") == 1
	with pytest.raises(modelo.ErrorEdicion):
		contenido.poner_sonido(carpeta, "x", tmp_path / "no.txt")
	assert modelo.Documento.abrir(ruta).validar() == []


def test_mod_nuevo(data):
	creados = contenido.crear_mod("Mi Mod", ["armas", "vehiculos"], data, protegido=False)
	assert [p.name for p in creados] == ["armas.json", "vehiculos.json"]
	assert all(p.parent == data / "mods" / "mi_mod" / "datos" for p in creados)
	doc = modelo.Documento.abrir(creados[0])
	assert doc.es_mod and doc.tipo == modelo.ARMAS and doc.validar() == []
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_mod("Mi Mod", ["armas"], data)
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_mod("otro", [], data)


def test_idioma_nuevo(data):
	textos, info = contenido.crear_idioma("fr", "Français", data, protegido=True, textos=["Hola", "Adiós"])
	assert textos.suffix == EXT and leer_json(textos)["textos"] == {"Hola": "", "Adiós": ""}
	assert leer_json(info) == {"codigo": "fr", "nombre": "Français"}
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_idioma("fr", "Français", data)
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_idioma("es", "Español", data)
	origen = contenido.textos_de_origen(data)
	assert len(origen) > 50 and "Aliados" in origen


def test_nuevo_mapa_y_mision_en_carpetas_de_usuario(data):
	doc = modelo.nuevo_mapa("Mi Mapa Ñandú", "costa", 7, carpeta=data / "mapas_usuario", protegido=True)
	assert doc.ruta.name == "mi_mapa_nandu.json" and doc.validar() == []
	escrito = doc.guardar()
	assert escrito.name == "mi_mapa_nandu.fsd" and esta_cifrado(escrito)
	assert modelo.nuevo_mapa("Mi Mapa Ñandú", carpeta=data / "mapas_usuario").ruta.name == "mi_mapa_nandu_2.json"
	m = modelo.nueva_mision(doc.datos, "asalto", semilla=3, carpeta=data / "misiones_usuario", protegido=False)
	assert m.guardar().suffix == LEGIBLE


# ------------------------------------------------------------------ interfaz (pruebas de humo)
@pytest.fixture(scope="module")
def app_wx():
	wx = pytest.importorskip("wx")
	app = wx.App(False)
	wx.HelpProvider.Set(wx.SimpleHelpProvider())
	yield app


def _errores_teclado(ventana, **kw) -> list[str]:
	from editor.accesibilidad.revision_teclado import revisar_teclado
	return [str(p) for p in revisar_teclado(ventana, **kw) if not p.aviso]


def test_ventana_abre_edita_deshace_y_guarda(app_wx, data):
	import wx

	from editor import ventana

	marco = ventana.VentanaEditor(data)
	try:
		assert marco.archivos.GetCount() > 0
		marco.abrir(_mod(data))
		assert marco.doc is not None and marco.doc.protegido
		assert marco.arbol.GetItemText(marco._items[("fusil", "daño")]) == "daño: 60, número entero"
		marco._seleccionar(("fusil", "daño"))
		marco._mostrar_valor(("fusil", "daño"))
		marco._control_valor.SetValue("65")
		assert marco.aplicar_valor()
		assert marco.doc.datos["fusil"]["daño"] == 65 and marco.doc.modificado
		marco.arbol.SetFocus()
		marco.deshacer()
		assert marco.doc.datos["fusil"]["daño"] == 60
		marco.rehacer()
		assert marco.doc.datos["fusil"]["daño"] == 65
		assert marco.guardar(None)
		assert leer_json(_mod(data))["fusil"]["daño"] == 65 and esta_cifrado(_mod(data))
		assert marco.guardar(False)
		assert marco.doc.ruta.suffix == LEGIBLE and not _mod(data).exists()
		errores = _errores_teclado(marco, teclas_propias=["Supr", "Escape"])
	finally:
		marco.Destroy()
		wx.Yield()
	assert not errores, "\n".join(errores)


def test_ventana_mapa_enumeraciones_y_mision(app_wx, data):
	import wx

	from editor import ventana

	marco = ventana.VentanaEditor(data)
	try:
		marco.abrir(data / "mapas" / "valle_del_trigo.json")
		marco._seleccionar(("bioma",))
		marco._mostrar_valor(("bioma",))
		assert isinstance(marco._control_valor, wx.Choice)
		marco._control_valor.SetStringSelection("desierto")
		marco.aplicar_valor()
		assert marco.doc.datos["bioma"] == "desierto"
		marco._mostrar_valor(("aviacion",))
		assert isinstance(marco._control_valor, wx.CheckBox)
		assert marco._acciones["probar"].IsEnabled() and not marco._acciones["probar_mision"].IsEnabled()
		marco.doc.modificado = False
	finally:
		marco.Destroy()
		wx.Yield()


def test_dialogos_teclado(app_wx, data):
	import wx

	from editor import dialogos

	mapa = modelo.Documento.abrir(data / "mapas" / "valle_del_trigo.json")
	mision = modelo.nueva_mision(mapa.datos, semilla=1, carpeta=data / "misiones_usuario")
	clases = modelo.Documento.abrir(data / "datos" / "clases.json")
	carpeta_pack = contenido.crear_pack("prueba", "Prueba", data=data).parent
	creados = [
		dialogos.DialogoInforme(None, "Informe", "línea 1\nlínea 2"),
		dialogos.DialogoNuevoMapa(None),
		dialogos.DialogoNuevaMision(None, [e for e in modelo.listar_archivos(data) if e.tipo == modelo.MAPA]),
		dialogos.DialogoAnadir(None, [("Dentro de raíz", True, "nuevo"), ("Junto a x", False, "")], [True, False]),
		dialogos.DialogoNuevoPack(None),
		dialogos.DialogoNuevoMod(None),
		dialogos.DialogoNuevoIdioma(None),
		dialogos.DialogoSonidosPack(None, carpeta_pack, data),
	]
	mision.guardar()
	campana = modelo.Documento.abrir(contenido.crear_campana("teclado", "Teclado", data=data, protegido=False))
	for doc, ruta in ((mapa, ()), (mision, ()), (clases, ("asalto",)), (campana, ("nombre", "es"))):
		for p in plantillas.plantillas_para(doc, ruta):
			creados.append(dialogos.DialogoPlantilla(None, p, lambda v: None))
	try:
		for d in creados:
			errores = _errores_teclado(d)
			assert not errores, f"{d.GetTitle()}:\n" + "\n".join(errores)
		assert creados[2].valores()["plantilla"] == "asalto"
		plantilla_clase = next(d for d in creados if isinstance(d, dialogos.DialogoPlantilla) and d.plantilla.id == "clase")
		valores = plantilla_clase.valores()
		assert valores["ranura1"] and isinstance(valores["velocidad"], float)
	finally:
		for d in creados:
			d.Destroy()
		wx.Yield()


def test_poner_letras():
	from editor.dialogos import poner_letras
	assert poner_letras(["Arma", "Alcance", "Clave"]) == ["A&rma", "A&lcance", "Cla&ve"]
	assert poner_letras(["Índice", "Nombre"]) == ["Í&ndice", "N&ombre"]


# ------------------------------------------------------------------ objetivos y ajustes nuevos de las misiones
def _mision(data, plantilla="asalto"):
	ficha = leer_json(data / "mapas" / "valle_del_trigo.json")
	return modelo.nueva_mision(ficha, plantilla, semilla=2, carpeta=data / "misiones_usuario")


def test_objetivos_nuevos_con_sus_campos(data):
	doc = _mision(data)
	r = _usar(doc, "objetivo_sigilo", bandera=None, zona="", pos="550 300", radio=20)
	assert doc.obtener(r) == {"tipo": "sigilo", "pos": [550.0, 300.0], "radio": 20}
	r = _usar(doc, "objetivo_rescatar", bandera=2, pos="", nombre_objetivo="el piloto Martín", radio=30, extraccion="")
	assert doc.obtener(r) == {"tipo": "rescatar", "bandera": 2, "nombre_objetivo": "el piloto Martín", "radio": 30}
	r = _usar(doc, "objetivo_contener", bandera=1, pos="", cantidad=8, oleada=5, cada=30, segundos=0, abandono=45)
	assert doc.obtener(r) == {"tipo": "contener", "bandera": 1, "cantidad": 8, "oleada": 5, "cada": 30, "abandono": 45}
	r = _usar(doc, "objetivo_puesto_tirador", bandera=0, pos="", nombre_objetivo="")
	assert doc.obtener(r) == {"tipo": "puesto_tirador", "bandera": 0}
	assert doc.validar() == []
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "objetivo_recoger", bandera=None, pos="", nombre_objetivo="los planos")
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "objetivo_eliminar_oficial", bandera=None, pos="550", nombre_objetivo="")
	assert "Rescata a el piloto Martín" in modelo.resumen_mision(doc.datos)


def test_validar_objetivos_nuevos(data):
	doc = _mision(data)
	doc.anadir(("objetivos",), {"tipo": "recoger", "nombre_objetivo": "los planos"})
	doc.anadir(("objetivos",), {"tipo": "sigilo", "pos": [5000, 3]})
	doc.anadir(("objetivos",), {"tipo": "llegar", "zona": "Atlántida"})
	doc.anadir(("objetivos",), {"tipo": "contener", "bandera": 0, "oleada": 0})
	doc.anadir(("objetivos",), {"tipo": "eliminar_oficial", "bandera": 0, "nombre_objetivo": {"es": "el coronel", "en": "the colonel"}})
	errores = " ".join(doc.validar())
	assert "necesita una bandera o una posición" in errores
	assert "fuera del mapa" in errores and "Atlántida" in errores and "oleada" in errores
	assert "nombre_objetivo" not in errores


def test_ajustes_de_mision(data):
	doc = _mision(data)
	assert modelo.enumeracion_para(modelo.MISION, ("hora",)) == modelo.HORAS
	assert modelo.enumeracion_para(modelo.MISION, ("clima",)) == modelo.CLIMAS
	assert modelo.enumeracion_para(modelo.MISION, ("alarma",)) == modelo.ALARMAS
	assert "asalto" in modelo.enumeracion_para(modelo.MISION, ("clase_recomendada",), data)
	faltan = [k for k in modelo.CAMPOS_MISION if k not in doc.datos]
	if faltan:
		r = _usar(doc, "campo_mision", campo=faltan[0])
		assert doc.obtener(r) == modelo.CAMPOS_MISION[faltan[0]]
	for k, v in modelo.CAMPOS_MISION.items():
		doc.datos[k] = v
	assert doc.validar() == []
	doc.fijar(("hora",), "mediodia")
	doc.fijar(("clima",), "granizo_de_ranas")
	doc.fijar(("sigilo",), "sí")
	doc.fijar(("refuerzos",), -1)
	doc.fijar(("clase_recomendada",), "astronauta")
	errores = " ".join(doc.validar())
	for texto in ("hora", "clima", "sigilo", "refuerzos", "astronauta"):
		assert texto in errores, texto


def test_plantillas_de_mision_del_generador_incluyen_las_nuevas():
	planes = modelo.plantillas_mision()
	for p in ("sigilo", "rescate", "golpe_de_mano", "francotirador", "contrafrancotirador", "vigia", "duelo"):
		assert p in planes


def test_clase_con_armas_principales(data):
	doc = modelo.Documento.abrir(data / "datos" / "clases.json")
	r = _usar(doc, "clase", id="tirador", nombre="Tirador", descripcion="", ranura1="precision", ranura2="pistola", ranura3="", ranura4="",
			  ranura5="", principales="fusil")
	assert doc.datos[r[0]]["principales"] == ["precision", "fusil"]
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "clase", id="otra", nombre="x", descripcion="", ranura1="fusil", ranura2="", ranura3="", ranura4="", ranura5="", principales="lanza")
	r2 = _usar(doc, "principal", ("tirador",), arma="subfusil")
	assert r2 == ("tirador", "principales", 2)
	assert modelo.enumeracion_para(modelo.CLASES, ("tirador", "principales", 0), data) is not None
	assert doc.validar() == []
	doc.fijar(("tirador", "principales", 0), "lanza")
	assert any("lanza" in e for e in doc.validar())


# ------------------------------------------------------------------ campañas
def test_campana_crear_misiones_personajes_y_deshacer(data):
	ruta = contenido.crear_campana("guerra_norte", "Guerra en el norte", "War in the North", "A", data=data, protegido=True)
	assert ruta == data / "campanas" / "guerra_norte.fsd"
	entradas = [e for e in modelo.listar_archivos(data) if e.categoria == "campanas"]
	assert [e.tipo for e in entradas] == [modelo.CAMPANA]
	doc = modelo.Documento.abrir(ruta)
	assert any("al menos una misión" in e for e in doc.validar())
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_campana("guerra_norte", "Otra", data=data)
	# una misión copiada de un archivo
	mision = _mision(data)
	archivo = mision.guardar()
	r1 = _usar(doc, "mision_copia", mision=archivo, capitulo_es="Capítulo 1", capitulo_en="Chapter 1", inicio_es="Amanece.", inicio_en="",
			   fin_es="", fin_en="")
	assert r1 == ("misiones", 0)
	m = doc.obtener(r1)
	assert m["capitulo"] == {"es": "Capítulo 1", "en": "Chapter 1"} and m["narracion_inicio"] == {"es": "Amanece."}
	assert "narracion_fin" not in m and m["objetivos"]
	# otra generada con el generador del juego
	r2 = _usar(doc, "mision_generada", r1, mapa=data / "mapas" / "valle_del_trigo.json", plantilla="rescate", equipo="A", dificultad="normal",
			   nombre="Operación Rescate", semilla=5, capitulo_es="Capítulo 2", capitulo_en="", inicio_es="", inicio_en="", fin_es="", fin_en="")
	assert r2 == ("misiones", 1) and doc.obtener(r2)["nombre"] == "Operación Rescate"
	assert not (data / "campanas" / "_no_se_guarda").exists()
	# objetivos dentro de una misión de la campaña
	ids = [p.id for p in plantillas.plantillas_para(doc, ("misiones", 1, "objetivos"))]
	assert "objetivo_sigilo" in ids and "mision_copia" in ids
	r3 = _usar(doc, "objetivo_eliminar", ("misiones", 1, "objetivos", 0), cantidad=5)
	assert r3 == ("misiones", 1, "objetivos", 1)
	# personaje y traducción
	rp = _usar(doc, "personaje", id="ramos", nombre="Sargento Ramos", voz="", descripcion_es="Veterano.", descripcion_en="Veteran.")
	assert doc.obtener(rp) == {"id": "ramos", "nombre": "Sargento Ramos", "descripcion": {"es": "Veterano.", "en": "Veteran."}}
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "personaje", id="ramos", nombre="Otro", voz="", descripcion_es="", descripcion_en="")
	rt = _usar(doc, "traduccion", ("nombre", "es"), codigo="fr", texto="Guerre au nord")
	assert rt == ("nombre", "fr")
	assert modelo.enumeracion_para(modelo.CAMPANA, ("misiones", 0, "hora")) == modelo.HORAS
	assert modelo.enumeracion_para(modelo.CAMPANA, ("misiones", 0, "objetivos", 0, "tipo")) == modelo.tipos_objetivo()
	assert doc.validar() == []
	# reordenar, borrar y deshacer
	assert doc.mover(("misiones", 1), -1) == ("misiones", 0)
	assert doc.obtener(("misiones", 0, "nombre")) == "Operación Rescate"
	doc.borrar(("misiones", 0))
	assert len(doc.datos["misiones"]) == 1
	doc.deshacer()
	doc.deshacer()
	assert doc.obtener(("misiones", 1, "nombre")) == "Operación Rescate"
	assert modelo.mision_en(doc, ("misiones", 1, "objetivos"))[0] == ("misiones", 1)
	texto = modelo.resumen_mision(doc.obtener(("misiones", 0)))
	assert "Capítulo: Capítulo 1" in texto and "Narración al empezar: Amanece." in texto
	assert doc.guardar() == ruta and leer_json(ruta)["misiones"][0]["capitulo"]["es"] == "Capítulo 1"


def test_campana_errores(data):
	ruta = contenido.crear_campana("mala", "Mala", data=data, protegido=False)
	doc = modelo.Documento.abrir(ruta)
	doc.fijar(("misiones",), [{"nombre": "", "objetivos": [{"tipo": "capturar", "bandera": 40}], "ficha_mapa": leer_json(data / "mapas" / "valle_del_trigo.json")}])
	doc.fijar(("personajes",), [{"id": "a", "nombre": "A"}, {"id": "a", "nombre": "B"}])
	doc.fijar(("nombre",), {"en": "Bad"})
	errores = " ".join(doc.validar())
	assert "Misión 1" in errores and "bandera 40" in errores and "repetido" in errores and "español" in errores


def test_ventana_campana(app_wx, data):
	import wx

	from editor import ventana

	ruta = contenido.crear_campana("prueba", "Prueba", data=data, protegido=False)
	doc = modelo.Documento.abrir(ruta)
	_usar(doc, "mision_generada", mapa=data / "mapas" / "valle_del_trigo.json", plantilla="asalto", equipo="A", dificultad="normal",
		  nombre="Uno", semilla=1, capitulo_es="", capitulo_en="", inicio_es="", inicio_en="", fin_es="", fin_en="")
	doc.guardar()
	marco = ventana.VentanaEditor(data)
	try:
		marco.abrir(ruta)
		assert marco._acciones["probar_mision"].IsEnabled()
		with pytest.raises(modelo.ErrorEdicion):
			marco._mision_elegida()
		marco._seleccionar(("misiones", 0, "nombre"))
		assert marco._mision_elegida()[0] == ("misiones", 0)
		marco._seleccionar(("misiones", 0, "equipo_jugador"))
		marco._mostrar_valor(("misiones", 0, "equipo_jugador"))
		assert isinstance(marco._control_valor, wx.Choice)
		marco.rehacer_briefing()
		assert marco.doc.modificado
		marco.doc.modificado = False
	finally:
		marco.Destroy()
		wx.Yield()
