"""Pruebas del editor para los datos de la 1.3: ejércitos (naciones), inteligencia de los bots (ia), perfiles de jugador,
campos nuevos de armas, vehículos y mapas, y mods completos (ficha, carpetas, activación y archivos).

Nunca tocan el data real: copian lo que necesitan a tmp_path.
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
	sys.path.insert(0, str(RAIZ))

from editor import contenido, esquemas, modelo, plantillas  # noqa: E402
from juego.nucleo import cifrado  # noqa: E402
from juego.nucleo.cifrado import LEGIBLE, escribir_json, leer_json  # noqa: E402

DATA_REAL = RAIZ / "data"


def _copiar(origen: Path, destino: Path) -> None:
	destino.parent.mkdir(parents=True, exist_ok=True)
	real = cifrado.ruta(origen)
	shutil.copy(real, destino.with_suffix(real.suffix))


@pytest.fixture
def data(tmp_path: Path) -> Path:
	d = tmp_path / "data"
	for nombre in ("armas", "clases", "vehiculos", "naciones", "ia", "perfiles"):
		_copiar(DATA_REAL / "datos" / f"{nombre}.json", d / "datos" / f"{nombre}.json")
	_copiar(DATA_REAL / "mapas" / "valle_del_trigo.json", d / "mapas" / "valle_del_trigo.json")
	for sub in ("mapas_usuario", "misiones", "misiones_usuario", "config"):
		(d / sub).mkdir(parents=True)
	_copiar(DATA_REAL / "sonidos" / "catalogo.json", d / "sonidos" / "catalogo.json")
	return d


def _abrir(data: Path, nombre: str) -> modelo.Documento:
	return modelo.Documento.abrir(cifrado.ruta(data / "datos" / f"{nombre}{LEGIBLE}"))


def _usar(doc, id_plantilla, ruta=(), **valores):
	p = plantillas.plantilla(doc, id_plantilla, ruta)
	assert p is not None, id_plantilla
	return plantillas.aplicar(doc, p, valores)


def _texto(errores: list[str]) -> str:
	return " | ".join(errores)


# ------------------------------------------------------------------ lista de archivos y tipos
def test_lista_y_tipos_de_los_datos_nuevos(data):
	por_cat = {e.categoria: e for e in modelo.listar_archivos(data)}
	assert por_cat["naciones"].tipo == modelo.NACIONES
	assert por_cat["ia"].tipo == modelo.IA
	assert por_cat["perfiles"].tipo == modelo.PERFILES
	assert modelo.NOMBRES_CATEGORIA["naciones"] == "Ejércitos (naciones)"
	assert modelo.tipo_por_ruta(data / "mods" / "x" / "mod.json") == modelo.FICHA_MOD
	assert modelo.tipo_por_ruta(data / "mods" / "x" / "musica" / "partituras" / "a.json") == modelo.PARTITURA
	assert modelo.tipo_por_ruta(data / "mods" / "x" / "datos" / "naciones.json") == modelo.NACIONES


def test_validar_todo_con_los_datos_nuevos_copiados(data):
	assert modelo.validar_todo(data) == []


def test_validar_todo_en_los_datos_reales():
	"""El data real, con sus mods de ejemplo, no da ningún error: así los avisos del editor son de fiar."""
	assert modelo.validar_todo(DATA_REAL) == []


# ------------------------------------------------------------------ naciones
def test_validar_naciones(data):
	doc = _abrir(data, "naciones")
	assert doc.validar() == []
	doc.fijar(("eeuu", "armas", "fusil"), ["m1_garand", "rayo_laser"])
	doc.fijar(("eeuu", "armas", "espada_laser"), [])
	doc.fijar(("eeuu", "vehiculos", "jeep"), "ovni")
	doc.fijar(("eeuu", "vehiculos", "tanque"), None)          # null: no lo tiene, es válido
	doc.fijar(("eeuu", "era"), 1945)
	doc.fijar(("eeuu", "tuneles"), -2)
	doc.fijar(("urss", "copia"), "atlantida")
	doc.fijar(("japon", "vehiculos"), ["no", "es", "objeto"])
	errores = _texto(doc.validar())
	for texto in ("rayo_laser", "espada_laser", "ovni", "«era» debe ser un texto", "tuneles", "atlantida", "japon"):
		assert texto in errores, texto
	assert "tanque" not in errores
	doc.deshacer()
	doc.fijar(("eeuu", "era"), "corea")                          # una era nueva es solo un texto
	assert "corea" not in _texto(doc.validar())


def test_nacion_de_mod_solo_con_lo_que_cambia(data):
	ruta = data / "mods" / "mio" / "datos" / "naciones.json"
	ruta.parent.mkdir(parents=True)
	escribir_json(ruta, {"eeuu": {"vehiculos": {"tanque": "m26_pershing"}}, "finlandia": {"nombre": "Finlandia"}}, cifrado=False)
	errores = _texto(modelo.Documento.abrir(ruta).validar())
	assert "«eeuu»" not in errores                       # un cambio sobre uno de serie no necesita todos los campos
	assert "finlandia" in errores and "ejercito" in errores  # uno nuevo sí


# ------------------------------------------------------------------ ia
def test_validar_ia(data):
	doc = _abrir(data, "ia")
	assert doc.validar() == []
	doc.fijar(("dificultad", "recluta", "vista"), 9)
	doc.fijar(("dificultad", "recluta", "campo_vision_grados"), 0)
	doc.fijar(("dificultad", "regular", "rafaga_s"), [2, 1])
	doc.fijar(("dificultad", "veterano", "error_minimo_grados"), 50)
	doc.fijar(("dificultad", "personalizado", "base"), "dios")
	doc.fijar(("dificultad", "personalizado", "cambios", "teletransporte"), 1)
	doc.fijar(("doctrina", "marcianos"), {"agresividad": 0.1})
	doc.fijar(("doctrina", "alemania", "agresividad"), 3)
	doc.fijar(("ajuste_dinamico", "afecta"), ["reaccion_s", "suerte"])
	doc.fijar(("ajuste_dinamico", "margen"), 4)
	doc.fijar(("peloton", "compañeros", "obediencia"), 2)
	doc.fijar(("niveles_juego", "normal"), "no_existe")
	errores = _texto(doc.validar())
	for texto in ("vista", "campo_vision_grados", "rafaga_s", "error_minimo_grados", "dios", "teletransporte", "marcianos",
				  "Doctrina de alemania: «agresividad»", "suerte", "margen", "obediencia", "no_existe"):
		assert texto in errores, texto


def test_ia_de_mod_con_nivel_nuevo_y_mision_que_lo_usa(data):
	ruta = data / "mods" / "horda" / "datos" / "ia.json"
	ruta.parent.mkdir(parents=True)
	nivel = copy.deepcopy(leer_json(data / "datos" / "ia.json")["dificultad"]["regular"])
	escribir_json(ruta, {"dificultad": {"horda": nivel}, "niveles_juego": {"horda": "horda"}}, cifrado=False)
	assert modelo.Documento.abrir(ruta).validar() == []
	assert "horda" in esquemas.niveles_ia(data, ruta)
	ficha = leer_json(data / "mapas" / "valle_del_trigo.json")
	mision = modelo.nueva_mision(ficha, "asalto", semilla=1, carpeta=data / "mods" / "horda" / "misiones")
	mision.fijar(("dificultad",), "horda")
	assert mision.validar() == []
	mision.fijar(("dificultad",), "imposible")
	assert any("imposible" in e for e in mision.validar())


# ------------------------------------------------------------------ perfiles
def test_validar_perfiles(data):
	doc = _abrir(data, "perfiles")
	assert doc.validar() == []
	doc.fijar(("perfiles", 0, "valores", "juego.inventada"), 1)
	doc.fijar(("perfiles", 0, "valores", "juego.dificultad"), 3)
	doc.fijar(("perfiles", 0, "valores", "audio.hrtf"), "sí")
	doc.fijar(("perfiles", 0, "valores", "general.idioma"), "en")
	doc.fijar(("perfiles", 1, "id"), doc.datos["perfiles"][0]["id"])
	doc.fijar(("complementos", 0, "valores", "sin_punto"), True)
	errores = _texto(doc.validar())
	for texto in ("juego.inventada", "«juego.dificultad» debe ser texto", "«audio.hrtf» debe ser sí o no", "general.idioma", "repetido", "sin_punto"):
		assert texto in errores, texto
	# los números enteros y decimales valen para una opción numérica
	doc.deshacer(); doc.deshacer(); doc.deshacer(); doc.deshacer(); doc.deshacer(); doc.deshacer()
	doc.fijar(("perfiles", 0, "valores", "juego.velocidad_juego"), 1)
	assert doc.validar() == []


def test_opciones_de_los_perfiles_salen_de_config():
	from juego.nucleo.config import POR_DEFECTO
	opciones = esquemas.opciones_config()
	assert opciones["juego.dificultad"] == POR_DEFECTO["juego"]["dificultad"]
	assert esquemas.intocable("teclas.disparar") and esquemas.intocable("general.idioma") and not esquemas.intocable("juego.tickets")


# ------------------------------------------------------------------ armas, vehículos y mapas
def test_campos_nuevos_de_armas(data):
	doc = _abrir(data, "armas")
	doc.fijar(("napalm", "napalm"), {"radio": 24, "duracion": 18})
	doc.fijar(("escopeta", "perdigones"), 0)
	doc.fijar(("lanzallamas", "cono"), 200)
	doc.fijar(("mortero", "alcance_min"), 9000)
	doc.fijar(("m1_garand", "base"), "lanza_cohetes_lunar")
	doc.fijar(("m1_garand", "nacion"), "narnia")
	doc.fijar(("m1_garand", "sonido_vacio"), "no_suena")
	doc.fijar(("claymore", "direccional"), "sí")
	doc.fijar(("arisaka_97", "ruido"), -5)
	errores = _texto(doc.validar())
	for texto in ("le falta «daño»", "perdigones", "cono", "alcance_min", "lanza_cohetes_lunar", "narnia", "no_suena", "direccional", "ruido"):
		assert texto in errores, texto


def test_campos_nuevos_de_vehiculos(data):
	doc = _abrir(data, "vehiculos")
	doc.fijar(("helicoptero", "categoria"), "tierra")
	doc.fijar(("tiger_i", "modelo"), "tanque_de_vapor")
	doc.fijar(("tiger_i", "locomocion"), "patas")
	doc.fijar(("helicoptero", "subida"), -1)
	doc.fijar(("ju87_stuka", "sirena"), "no_existe")
	errores = _texto(doc.validar())
	for texto in ("helicóptero", "tanque_de_vapor", "patas", "subida", "no_existe"):
		assert texto in errores, texto


def test_campos_nuevos_de_mapas(data):
	doc = modelo.Documento.abrir(data / "mapas" / "valle_del_trigo.json")
	doc.fijar(("paisaje",), "selva")
	doc.fijar(("guerra",), "vietnam")
	doc.fijar(("helicopteros",), True)
	doc.fijar(("nombres_banderas",), ["La loma", "El vado"])
	doc.fijar(("orden_banderas",), True)
	doc.fijar(("equipos", "A", "nacion"), "eeuu_vietnam")
	doc.fijar(("equipos", "B", "nacion"), "viet_cong")
	doc.fijar(("equipos", "B", "tuneles"), 4)
	doc.fijar(("equipos", "A", "vehiculos"), {"tanque": "m48_patton"} if "m48_patton" in esquemas.ids_conocidos(data, "vehiculos") else {"tanque": "m4_sherman"})
	doc.fijar(("vehiculos",), [{"tipo": "jeep", "equipo": "bandera", "pos": [100, 100, 0]}])
	assert doc.validar() == []
	doc.fijar(("paisaje",), "lunar")
	doc.fijar(("historico",), "sí")
	doc.fijar(("equipos", "A", "nacion"), "narnia")
	doc.fijar(("equipos", "B", "tuneles"), -1)
	doc.fijar(("equipos", "A", "vehiculos"), {"tanque": "ovni"})
	doc.fijar(("nombres_banderas",), ["", "x"])
	errores = _texto(doc.validar())
	for texto in ("lunar", "historico", "narnia", "tuneles", "ovni", "nombres_banderas"):
		assert texto in errores, texto


def test_enumeraciones_y_ayudas_nuevas(data):
	assert modelo.enumeracion_para(modelo.MAPA, ("paisaje",), data) == esquemas.PAISAJES
	assert "vietnam" in modelo.enumeracion_para(modelo.MAPA, ("guerra",), data)
	assert "eeuu" in modelo.enumeracion_para(modelo.MAPA, ("equipos", "A", "nacion"), data)
	assert modelo.enumeracion_para(modelo.MAPA, ("vehiculos", 0, "equipo"), data) == esquemas.EQUIPO_VEHICULO_MAPA
	assert "m1_garand" in modelo.enumeracion_para(modelo.NACIONES, ("eeuu", "armas", "fusil", 0), data)
	assert "willys_mb" in modelo.enumeracion_para(modelo.NACIONES, ("eeuu", "vehiculos", "jeep"), data)
	assert "fusil" in modelo.enumeracion_para(modelo.ARMAS, ("m1_garand", "base"), data)
	assert "alemania" in modelo.enumeracion_para(modelo.VEHICULOS, ("tiger_i", "nacion"), data)
	assert "regular" in modelo.enumeracion_para(modelo.IA, ("niveles_juego", "normal"), data, data / "datos" / "ia.json")
	assert modelo.enumeracion_para(modelo.FICHA_MOD, ("musica",), data) == ("sumar", "sustituir")
	assert "llama" in modelo.enumeracion_para(modelo.ARMAS, ("x", "modo"), data)
	assert "helicoptero" in modelo.enumeracion_para(modelo.VEHICULOS, ("x", "locomocion"), data)
	for tipo, ruta, texto in ((modelo.ARMAS, ("x", "napalm"), "radio"), (modelo.ARMAS, ("x", "perdigones"), "perdigones"),
							  (modelo.ARMAS, ("x", "base"), "Familia"), (modelo.VEHICULOS, ("x", "subida"), "sube"),
							  (modelo.MAPA, ("paisaje",), "selva"), (modelo.MAPA, ("equipos", "A", "nacion"), "Ejército"),
							  (modelo.NACIONES, ("eeuu", "era"), "texto"), (modelo.IA, ("dificultad", "recluta", "reaccion_s"), "De 0 a 10"),
							  (modelo.PERFILES, ("perfiles", 0, "valores", "juego.tickets"), "fábrica"),
							  (modelo.FICHA_MOD, ("musica",), "sustituir")):
		assert texto in modelo.ayuda_campo(tipo, ruta), (tipo, ruta)


# ------------------------------------------------------------------ plantillas
def test_plantilla_arma_con_familia_y_nacion(data):
	doc = _abrir(data, "armas")
	r = _usar(doc, "arma", ("fusil",), id="m39", nombre="Mosin M39", base="fusil", nacion="urss", modo="")
	arma = doc.obtener(r)
	assert arma["base"] == "fusil" and arma["nacion"] == "urss" and arma["modo"] == doc.datos["fusil"]["modo"]
	r = _usar(doc, "arma", id="mortero_finlandes", nombre="Mortero", base="mortero", nacion="", modo="")
	assert doc.obtener(r)["modo"] == "mortero" and "nacion" not in doc.obtener(r)
	r = _usar(doc, "arma", id="llama_nueva", nombre="Llama", base="", nacion="", modo="llama")
	assert doc.obtener(r)["modo"] == "llama" and "base" not in doc.obtener(r)
	assert doc.validar() == []


def test_plantilla_vehiculo_con_familia_y_nacion(data):
	doc = _abrir(data, "vehiculos")
	r = _usar(doc, "vehiculo", id="mi_8", nombre="Mi-8", base="helicoptero", nacion="vietnam_norte", categoria="", arma="")
	v = doc.obtener(r)
	assert v["locomocion"] == "helicoptero" and v["categoria"] == "aire" and v["base"] == "helicoptero" and v["nacion"] == "vietnam_norte"
	assert doc.validar() == []


def test_plantillas_de_naciones(data):
	doc = _abrir(data, "naciones")
	r = _usar(doc, "nacion", id="finlandia", nombre="Finlandia", ejercito="Ejército finlandés", gentilicio="finlandeses", bando="aliados",
			  era="segunda_guerra", era_nombre="", descripcion="Sisu.", copiar="urss")
	assert r == ("finlandia",) and doc.obtener(r)["armas"] == doc.datos["urss"]["armas"]
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "nacion", id="finlandia", nombre="Otra", ejercito="", gentilicio="x", bando="eje", era="segunda_guerra", era_nombre="",
			  descripcion="", copiar="")
	del doc.datos["finlandia"]["armas"]["escopeta"]
	_usar(doc, "familia_nacion", ("finlandia",), familia="escopeta", arma="")
	assert doc.datos["finlandia"]["armas"]["escopeta"] == []
	_usar(doc, "arma_lista", ("finlandia", "armas", "escopeta"), arma="winchester_m1897")
	assert doc.datos["finlandia"]["armas"]["escopeta"] == ["winchester_m1897"]
	del doc.datos["finlandia"]["vehiculos"]["reactor"]
	_usar(doc, "vehiculo_nacion", ("finlandia",), tipo="reactor", vehiculo="")
	assert doc.datos["finlandia"]["vehiculos"]["reactor"] is None
	r = _usar(doc, "nacion", id="corea_sur", nombre="Corea del Sur", ejercito="", gentilicio="surcoreanos", bando="aliados", era="corea",
			  era_nombre="Guerra de Corea", descripcion="", copiar="")
	assert doc.obtener(r)["era"] == "corea" and doc.obtener(r)["era_nombre"] == "Guerra de Corea"
	assert doc.validar() == []


def test_plantillas_de_ia(data):
	doc = _abrir(data, "ia")
	doc.borrar(("doctrina", "italia"))
	r = _usar(doc, "doctrina", nacion="italia", agresividad=0.1, prudencia=-0.1, cerca=30, lejos=120)
	assert doc.obtener(r)["distancia_preferida_m"] == [30, 120]
	r = _usar(doc, "nivel_ia", id="cadete", copiar="recluta")
	assert doc.obtener(r) == doc.datos["dificultad"]["recluta"]
	r = _usar(doc, "nivel_juego", dificultad="cadete", nivel="cadete")
	assert doc.obtener(r) == "cadete"
	assert doc.validar() == []


def test_plantillas_de_perfiles(data):
	doc = _abrir(data, "perfiles")
	r = _usar(doc, "perfil", id="mi_perfil", nombre="Mi perfil", descripcion="Para mí.", copiar="primera_vez")
	p = doc.obtener(r)
	assert p["valores"] == doc.datos["perfiles"][0]["valores"] and p["orden"] > 1
	r2 = _usar(doc, "valor_perfil", r, opcion="pantalla.tamano_letra")
	assert doc.obtener(r2) == 30
	with pytest.raises(modelo.ErrorEdicion):
		_usar(doc, "complemento", id="mi_perfil", nombre="Repetido", descripcion="", copiar="")
	opciones = [c for c in plantillas.plantilla(doc, "valor_perfil", r).campos[0].opciones]
	assert not any(k.startswith("general.idioma") or k.startswith("teclas") for k, _ in opciones)
	assert doc.validar() == []


def test_plantillas_de_mapa_nuevas(data):
	doc = modelo.Documento.abrir(data / "mapas" / "valle_del_trigo.json")
	del doc.datos["equipos"]["A"]["nacion"]
	for k in ("paisaje", "helicopteros", "nombre_volcan"):
		doc.datos.pop(k, None)
	_usar(doc, "nacion_A", nacion="reino_unido")
	assert doc.datos["equipos"]["A"]["nacion"] == "reino_unido"
	_usar(doc, "vehiculo_equipo_B", tipo="tanque", vehiculo="tiger_i")
	assert doc.datos["equipos"]["B"]["vehiculos"]["tanque"] == "tiger_i"
	_usar(doc, "campo_mapa", campo="helicopteros")
	assert doc.datos["helicopteros"] is False
	assert doc.validar() == []


# ------------------------------------------------------------------ mods
def test_crear_mod_completo(data):
	ficha = contenido.crear_mod_completo("mod_prueba", "Mod de prueba", autor="Yo", version="2.0", descripcion="Prueba.", licencia="CC0",
										 activo_por_defecto=False, requiere_version="1.3.0", musica="sustituir",
										 archivos=["armas", "naciones", "ia", "catalogo", "frases"], data=data, protegido=False)
	carpeta = data / "mods" / "mod_prueba"
	assert ficha == carpeta / "mod.json"
	assert leer_json(ficha) == {"id": "mod_prueba", "nombre": "Mod de prueba", "autor": "Yo", "version": "2.0", "descripcion": "Prueba.",
								"licencia": "CC0", "activo_por_defecto": False, "requiere_version": "1.3.0", "musica": "sustituir"}
	for sub in contenido.SUBCARPETAS_MOD:
		assert (carpeta / sub).is_dir(), sub
	assert (carpeta / "LEEME.txt").read_text(encoding="utf-8").startswith("Mod de prueba")
	tipos = {e.ruta.relative_to(carpeta).as_posix(): e.tipo for e in modelo.listar_archivos(data) if e.categoria == "mods"}
	assert tipos == {"mod.json": modelo.FICHA_MOD, "datos/armas.json": modelo.ARMAS, "datos/ia.json": modelo.IA,
					 "datos/naciones.json": modelo.NACIONES, "sonidos/catalogo.json": modelo.SONIDOS, "voces/frases.json": modelo.VOCES}
	assert modelo.validar_todo(data) == []
	# la ficha valida su id, su música y su versión
	doc = modelo.Documento.abrir(ficha)
	doc.fijar(("id",), "otro")
	doc.fijar(("musica",), "mezclar")
	doc.fijar(("requiere_version",), "pronto")
	errores = _texto(doc.validar())
	assert "carpeta" in errores and "musica" in errores and "requiere_version" in errores
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_mod_completo("mod_prueba", "Otro", data=data)
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_mod_completo("Mal Nombre", "x", data=data)
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_mod_completo("bueno", "x", musica="mezclar", data=data)
	with pytest.raises(modelo.ErrorEdicion):
		contenido.crear_mod_completo("bueno", "x", archivos=["armas", "pizza"], data=data)


def test_crear_mod_protegido_y_forma_breve(data):
	creados = contenido.crear_mod("Mi Mod", ["armas", "clases"], data, protegido=True)
	assert [p.name for p in creados] == ["armas.fsd", "clases.fsd"]
	assert (data / "mods" / "mi_mod" / "mod.fsd").exists()
	assert leer_json(data / "mods" / "mi_mod" / "mod.json")["id"] == "mi_mod"
	assert modelo.Documento.abrir(creados[1]).validar() == []


def test_listar_activar_y_archivos_de_mods(data):
	contenido.crear_mod_completo("uno", "Uno", data=data, protegido=False, archivos=["naciones"])
	contenido.crear_mod_completo("dos", "Dos", activo_por_defecto=False, data=data, protegido=False)
	(data / "mods" / "sin_ficha").mkdir(parents=True)
	mods = {m.ident: m for m in contenido.listar_mods(data)}
	assert set(mods) == {"uno", "dos", "sin_ficha"}
	assert mods["uno"].activo and not mods["dos"].activo and mods["sin_ficha"].activo
	assert mods["dos"].texto() == "Dos, desactivado, versión 1.0"
	assert "sin ficha" in mods["sin_ficha"].texto()
	contenido.activar_mod("dos", True, data)
	contenido.activar_mod("uno", False, data)
	conf = json.loads((data / "config" / "mods.json").read_text(encoding="utf-8"))
	assert conf == {"activos": ["dos"], "desactivados": ["uno"]}
	mods = {m.ident: m for m in contenido.listar_mods(data)}
	assert mods["dos"].activo and not mods["uno"].activo
	contenido.activar_mod("uno", True, data)
	assert json.loads((data / "config" / "mods.json").read_text(encoding="utf-8")) == {"activos": ["dos", "uno"], "desactivados": []}
	escribir_json(data / "mods" / "uno" / "mapas" / "isla.json", {"nombre": "Isla"}, cifrado=True)
	nombres = [p.relative_to(data / "mods" / "uno").as_posix() for p in contenido.archivos_mod(data / "mods" / "uno")]
	assert nombres == ["mod.json", "datos/naciones.json", "mapas/isla.fsd"]
	texto = contenido.resumen_mod(mods["uno"])
	assert "Mod Uno (uno)" in texto and "datos: 1 archivo." in texto


def test_mod_con_archivos_propios_valida_con_lo_suyo(data):
	carpeta = data / "mods" / "propio"
	contenido.crear_mod_completo("propio", "Propio", data=data, protegido=False, archivos=["armas", "vehiculos", "naciones", "catalogo"])
	escribir_json(carpeta / "sonidos" / "catalogo.json", {"sonidos": [{"clave": "disparo_propio", "categoria": "efectos"}]}, cifrado=False)
	(carpeta / "sonidos" / "motor_propio.ogg").write_bytes(b"OggS")
	escribir_json(carpeta / "datos" / "armas.json", {"fusil_propio": {"nombre": "Fusil propio", "modo": "bala", "base": "fusil", "nacion": "isla",
																	  "sonido": "disparo_propio"}}, cifrado=False)
	escribir_json(carpeta / "datos" / "vehiculos.json", {"lancha_propia": {"nombre": "Lancha", "categoria": "agua", "base": "lancha", "nacion": "isla",
																		   "motor": "motor_propio"}}, cifrado=False)
	escribir_json(carpeta / "datos" / "naciones.json", {"isla": {"nombre": "Isla", "ejercito": "Guardia de la isla", "gentilicio": "isleños",
																 "era": "fantasia", "armas": {"fusil": ["fusil_propio"]},
																 "vehiculos": {"lancha": "lancha_propia", "caza": None}}}, cifrado=False)
	assert modelo.validar_todo(data) == []
	assert "fantasia" in esquemas.eras_conocidas(data)
	plantillas_mod = [p.id for p in plantillas.plantillas_para(modelo.Documento.abrir(carpeta / "datos" / "naciones.json"), ())]
	assert plantillas_mod[0] == "sobrescribir" and "nacion" in plantillas_mod


def test_partituras(data):
	ruta = data / "mods" / "m" / "musica" / "partituras" / "p.json"
	ruta.parent.mkdir(parents=True)
	pieza = {"circunstancia": "combate_calma_corea", "nombre": "p", "tempo": 80, "tonica": 38, "modo": "DORICO", "compas": 4,
			 "pasos": [["prog", [[[0, "d"]]]]]}
	escribir_json(ruta, pieza, cifrado=False)
	doc = modelo.Documento.abrir(ruta)
	assert doc.tipo == modelo.PARTITURA and doc.validar() == []
	doc.fijar(("circunstancia",), "fiesta")
	doc.fijar(("tempo",), 900)
	doc.fijar(("modo",), "BLUES")
	doc.fijar(("pasos",), [])
	errores = _texto(doc.validar())
	assert "fiesta" in errores and "tempo" in errores and "BLUES" in errores and "pasos" in errores
	assert modelo.validar(modelo.PARTITURA, {"piezas": [pieza, {**pieza, "tonica": 300}]}) == ["Pieza 2: «tonica» vale 300; debe estar entre 0 y 127."]


# ------------------------------------------------------------------ interfaz (pruebas de humo)
@pytest.fixture(scope="module")
def app_wx():
	wx = pytest.importorskip("wx")
	app = wx.App.Get() or wx.App(False)
	wx.HelpProvider.Set(wx.SimpleHelpProvider())
	yield app


def _errores_teclado(ventana, **kw) -> list[str]:
	from editor.accesibilidad.revision_teclado import revisar_teclado
	return [str(p) for p in revisar_teclado(ventana, **kw) if not p.aviso]


def test_dialogos_nuevos_teclado(app_wx, data):
	import wx

	from editor import dialogos
	contenido.crear_mod_completo("uno", "Uno", data=data, protegido=False)
	creados = [dialogos.DialogoNuevoMod(None), dialogos.DialogoMods(None, data), dialogos.DialogoMods(None, data / "vacio")]
	docs = [(_abrir(data, "naciones"), ("eeuu", "armas", "fusil", 0)), (_abrir(data, "ia"), ()), (_abrir(data, "perfiles"), ("perfiles", 0)),
			(_abrir(data, "armas"), ()), (_abrir(data, "vehiculos"), ()), (modelo.Documento.abrir(data / "mapas" / "valle_del_trigo.json"), ())]
	for doc, ruta in docs:
		for p in plantillas.plantillas_para(doc, ruta):
			creados.append(dialogos.DialogoPlantilla(None, p, lambda v: None))
	try:
		for d in creados:
			errores = _errores_teclado(d)
			assert not errores, f"{d.GetTitle()}:\n" + "\n".join(errores)
		valores = creados[0].valores()
		assert valores["identificador_mod"] == "mi_mod" and valores["musica"] == "sumar" and valores["archivos"] == ["armas"]
		assert valores["activo_por_defecto"] is True
		mods = creados[1]
		assert mods.lista.GetCount() == 1 and "Uno, activo" in mods.lista.GetString(0)
		mods._ejecutar("activar")
		assert "desactivado" in mods.lista.GetString(0)
		assert json.loads((data / "config" / "mods.json").read_text(encoding="utf-8"))["desactivados"] == ["uno"]
		assert not creados[2].acciones["activar"].IsEnabled()
	finally:
		for d in creados:
			d.Destroy()
		wx.Yield()


def test_ventana_naciones_null_y_menus(app_wx, data):
	import wx

	from editor import ventana
	marco = ventana.VentanaEditor(data)
	try:
		marco.abrir(cifrado.ruta(data / "datos" / "naciones.json"))
		ruta = ("eeuu", "vehiculos", "helicoptero")
		marco._seleccionar(ruta)
		marco._mostrar_valor(ruta)
		assert isinstance(marco._control_valor, wx.Choice)
		assert marco._control_valor.GetStringSelection().startswith("(vacío: null")
		marco._control_valor.SetStringSelection("willys_mb")
		assert marco.aplicar_valor() and marco.doc.datos["eeuu"]["vehiculos"]["helicoptero"] == "willys_mb"
		marco._control_valor.SetSelection(0)
		assert marco.aplicar_valor() and marco.doc.datos["eeuu"]["vehiculos"]["helicoptero"] is None
		assert "Para qué sirve" in marco.info.GetValue()
		marco.doc.modificado = False
		marco.abrir(data / "mapas" / "valle_del_trigo.json")
		marco.doc.fijar(("paisaje",), "")
		marco._reconstruir_arbol(("paisaje",))
		marco._seleccionar(("paisaje",))
		marco._mostrar_valor(("paisaje",))
		assert isinstance(marco._control_valor, wx.Choice) and marco._control_valor.GetString(0) == "(vacío)"
		marco._control_valor.SetStringSelection("nieve")
		marco.aplicar_valor()
		assert marco.doc.datos["paisaje"] == "nieve"
		marco._control_valor.SetSelection(0)
		marco.aplicar_valor()
		assert marco.doc.datos["paisaje"] == ""
		marco.doc.modificado = False
		for clave in ("nueva_nacion", "nueva_ia", "nuevo_perfil", "mods"):
			assert clave in marco._acciones
		errores = _errores_teclado(marco, teclas_propias=["Supr", "Escape"])
	finally:
		marco.Destroy()
		wx.Yield()
	assert not errores, "\n".join(errores)
