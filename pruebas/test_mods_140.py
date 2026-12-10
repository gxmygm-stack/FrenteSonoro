"""1.4.0: los mods de ejemplo usan los sistemas nuevos (comandante por época y ejército, clima, obras, zonas, secretos,
aniversarios, operaciones, rangos, eventos, glosario, reglas y retos), y esos sistemas leen también de los mods."""
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
MODS = RAIZ / "data" / "mods"
CON_BATALLAS = ("guerra_de_corea", "guerra_de_invierno", "gran_guerra", "filipinas", "paracaidistas", "resistencia", "archipielago_de_ceniza")


def _json(r: Path) -> dict:
	return json.loads(r.read_text(encoding="utf-8"))


@pytest.fixture
def todos_los_mods(monkeypatch):
	"""Todos los mods instalados activos (también los desactivados de fábrica) y las cachés de datos limpias."""
	from juego.comunidad import progreso
	from juego.mundo import catalogo
	from juego.nucleo import mods
	from juego.simulacion import datos, frente
	monkeypatch.setenv("FRENTE_TODOS_LOS_MODS", "1")

	def limpiar():
		mods.recargar()
		datos._cache.clear()
		frente._CACHE.clear()
		progreso._cache.clear()
		for f in ("_generar_cache", "_fichas_cache"):
			if hasattr(getattr(catalogo, f, None), "cache_clear"):
				getattr(catalogo, f).cache_clear()
	limpiar()
	yield
	monkeypatch.delenv("FRENTE_TODOS_LOS_MODS")
	limpiar()


# ---------------------------------------------------------------------- la mezcla de datos
def test_mezcla_profunda_de_los_datos_nuevos():
	from juego.simulacion.datos import _mezclar
	base = {"obras": {"radio": 4, "tipos": {"sacos": {"coste": 50}}}, "eventos": [{"id": "a", "m": 1}, {"id": "b", "m": 1}],
			"umbrales": [0, 10, 20]}
	mod = {"obras": {"tipos": {"trinchera": {"coste": 60}}}, "eventos": [{"id": "b", "m": 2}, {"id": "c", "m": 3}], "umbrales": [0, 5]}
	r = _mezclar(base, mod)
	assert r["obras"]["radio"] == 4 and set(r["obras"]["tipos"]) == {"sacos", "trinchera"}
	assert [(e["id"], e["m"]) for e in r["eventos"]] == [("a", 1), ("b", 2), ("c", 3)]
	assert r["umbrales"] == [0, 5]                              # una lista sin ids se sustituye
	assert base["obras"]["tipos"] == {"sacos": {"coste": 50}}  # no toca lo de serie


def test_los_sistemas_nuevos_leen_de_los_mods(todos_los_mods):
	from juego.comunidad import progreso, reglas
	from juego.simulacion import aprendizaje, clima, operaciones, retos
	from juego.simulacion.frente import ajustes
	assert "gg_desgaste" in [o["id"] for o in operaciones.listar()]
	assert any(e["id"].startswith("gg_") for e in aprendizaje.glosario())
	assert len(aprendizaje.glosario()) > 50                    # los de serie siguen
	assert "gg_trincheras" in [r[0] for r in reglas.listar()] and "estandar" in [r[0] for r in reglas.listar()]
	assert reglas.cargar("gg_trincheras")["vehiculos"] == "solo_infanteria"
	assert any(r["id"].startswith("se_") for r in retos.retos()) and retos.reto("direccion")
	assert progreso.nombre_rango(0, "gg_alemania") == "Musketier"
	ids = [e["id"] for e in progreso._leer_datos("eventos.json")["eventos"]]
	assert "dia_d" in ids and "gg_armisticio" in ids
	assert "trinchera_gg" in ajustes("logistica")["obras"]["tipos"] and "sacos" in ajustes("logistica")["obras"]["tipos"]
	assert ajustes("logistica")["obras"]["radio_trabajo"] == 4.0
	assert clima.base("aguacero") == "lluvia" and clima.factor("aguacero", "vista", {}) == 0.7


# ---------------------------------------------------------------------- comandante por época y ejército
def test_comandante_de_la_gran_guerra_sin_tocar_el_de_serie(todos_los_mods):
	from juego.simulacion import comandante
	gg = comandante.habilidades_de("gg_francia")
	assert gg["reconocimiento"]["nombre"] == "Avión de observación" and gg["reconocimiento"]["sonido"] == "motor_biplano_lineal_gg"
	assert comandante.habilidades_de("gg_alemania")["artilleria"]["arma"] == "gg_fk96_77"
	assert comandante.habilidades_de("eeuu")["reconocimiento"]["nombre"] == "Avión de reconocimiento"
	assert comandante.habilidades_de("")["artilleria"].get("arma") == "explosion_artilleria"


def test_habilidades_de_todos_los_ejercitos_de_los_mods_son_validas(todos_los_mods):
	from juego.simulacion import comandante, datos
	for nac, v in datos.naciones().items():
		if not isinstance(v, dict):
			continue
		for hid, h in comandante.habilidades_de(nac).items():
			assert comandante.como(hid, h) in comandante.TIPOS, (nac, hid)
			assert h.get("nombre"), (nac, hid)
			if h.get("arma"):
				assert datos.arma(h["arma"]) or h["arma"].startswith("explosion_"), (nac, hid, h["arma"])


def test_bot_comandante_usa_una_habilidad_de_un_mod(todos_los_mods):
	"""Con dos habilidades de artillería (la de serie y un napalm de un mod), el bot elige entre las que están listas."""
	from juego.simulacion import frente
	from test_frente_140 import _sim
	sim = _sim()
	m = sim.frente.mando
	m.__dict__["_habs"] = {("A", sim.nacion("A")): {"artilleria": {"coste": 999999, "nombre": "x"},
													 "napalm": {"como": "artilleria", "coste": 1, "nombre": "Napalm"}}}
	assert m._hid("A", "artilleria") == "napalm"
	assert frente.ajustes("comandante")["habilidades"]["artilleria"]["coste"] == 120


def test_partida_de_la_gran_guerra_con_aguacero_y_radio_de_1916(todos_los_mods):
	from test_frente_140 import _accion, _pasos, _sim, _soldado
	sim = _sim("gran_guerra_passchendaele", opciones={"clima": "aguacero"})
	assert abs(sim.factor_oido() - 0.7) < 1e-6 and sim.factor_vista() < 0.71
	jefe = _soldado(sim, "A")
	_accion(sim, jefe, "cmd_asumir")
	_pasos(sim, 0.2)
	sim.frente.mando.recursos["A"] = 300
	_accion(sim, jefe, "cmd:reconocimiento:600:600")
	ev = _pasos(sim, 30)
	avion = next(e for e in ev if e["tipo"] == "cmd_avion")
	assert avion.get("sonido") == "motor_biplano_lineal_gg"
	assert any(e["tipo"] == "cmd_foto" for e in ev)
	# El barro del aguacero sube solo.
	assert sim.frente.clima.barro > 0.3


def test_refuerzo_de_operacion_con_sonido_y_arma_propios(todos_los_mods):
	from juego.simulacion import operaciones
	from test_frente_140 import _pasos, _sim, _soldado
	op = operaciones.operacion("gg_desgaste")
	prep = operaciones.preparar_fase(operaciones.nuevo_estado(op))
	assert prep is not None and prep["ficha"]["id"] == "gran_guerra_somme"
	sim = _sim("gran_guerra_somme")
	operaciones.aplicar(sim, prep)
	_soldado(sim, "A")                              # los avisos van a cada jugador humano
	sim.t = 120
	sim.frente.refuerzo.llamar("A")
	ev = _pasos(sim, 1)
	r = next(e for e in ev if e["tipo"] == "refuerzo_llega")
	assert r["sonido"] == "motor_tanque_1917_gg"
	assert all(i["arma"] == "gg_canon_6_libras_corto" for i in sim.frente.refuerzo.impactos)


def test_napalm_del_comandante_deja_fuego():
	"""Un arma con napalm pedida por radio deja su incendio, como la del avión."""
	from test_frente_140 import _accion, _pasos, _sim, _soldado
	sim = _sim()
	m = sim.frente.mando
	m.__dict__["_habs"] = {("A", sim.nacion("A")): {"napalm": {"como": "artilleria", "coste": 1, "nombre": "Napalm", "arma": "napalm",
																"retraso": 1, "duracion": 2, "proyectiles": 2, "dispersion": 5}}}
	jefe = _soldado(sim, "A")
	_accion(sim, jefe, "cmd_asumir")
	_pasos(sim, 0.2)
	_accion(sim, jefe, "cmd:napalm:500:500")
	_pasos(sim, 10)
	assert sim.incendios


# ---------------------------------------------------------------------- mapas de los mods
def test_mapas_de_los_mods_tienen_zonas_secretos_y_clima(todos_los_mods):
	from editor import esquemas
	from juego.mundo import catalogo
	from juego.simulacion import clima
	for r in sorted(MODS.glob("*/mapas/*.json")):
		f = _json(r)
		assert f.get("zonas"), r.name
		assert f.get("secretos"), r.name
		assert not esquemas.validar_mapa(f, r, RAIZ / "data"), (r.name, esquemas.validar_mapa(f, r, RAIZ / "data"))
		for estado in (f.get("clima") or {}).get("estados", {}):
			assert estado in clima.SERIE or clima.estado(estado).get("como") in clima.SERIE, (r.name, estado)
		m = catalogo.construir(catalogo.ficha(f["id"]))
		con_desc = [z for z in m.zonas if getattr(z, "descripcion", "")]
		assert len(con_desc) >= len(f["zonas"]), r.name                  # todas las zonas de la ficha se oyen
		nombres = {s["nombre"] for s in m.secretos}
		assert all(s["nombre"] in nombres for s in f["secretos"]), r.name  # y todos los secretos se colocan
		if f.get("tipos_obra"):
			assert {o["tipo"] for o in m.obras} <= set(f["tipos_obra"]), r.name


def test_mods_con_batallas_tienen_operacion_y_aniversarios(todos_los_mods):
	from juego.mundo import catalogo
	from juego.simulacion import operaciones
	ops = operaciones.listar()
	for mod in CON_BATALLAS:
		propias = [o for o in ops if (MODS / mod / "operaciones" / f"{o['id']}.json").exists()]
		assert propias, mod
		for o in propias:
			assert 2 <= len(o["fases"]) <= 4, o["id"]
			for fase in o["fases"]:
				assert catalogo.ficha(fase["mapa"]) is not None, (o["id"], fase["mapa"])
			estado = operaciones.nuevo_estado(o)
			while not estado["terminada"]:
				assert operaciones.preparar_fase(estado) is not None, o["id"]
				operaciones.registrar(estado, {"ganador": "A", "tickets": {"A": 100, "B": 0}})
		for r in (MODS / mod / "mapas").glob("*.json"):
			if mod != "archipielago_de_ceniza":
				assert _json(r).get("aniversario"), r.name
	assert len({o["orden"] for o in ops if o["orden"] >= 300}) == len([o for o in ops if o["orden"] >= 300])


def test_textos_de_los_mods_traducidos_al_ingles():
	"""Las descripciones nuevas de la 1.4.0 (zonas, secretos, habilidades, climas y operaciones) tienen su traducción."""
	faltan = []
	for mod in sorted(p for p in MODS.iterdir() if p.is_dir()):
		r = mod / "idiomas" / "en" / "textos.json"
		t = _json(r).get("textos", {}) if r.exists() else {}
		textos = []
		for m in (mod / "mapas").glob("*.json"):
			f = _json(m)
			textos += [z.get("descripcion", "") for z in f.get("zonas", [])] + [s.get("texto", "") for s in f.get("secretos", [])]
		for o in (mod / "operaciones").glob("*.json"):
			op = _json(o)
			textos += [op.get("descripcion", ""), op.get("narracion", "")] + [fa.get("narracion", "") for fa in op.get("fases", [])]
		c = mod / "datos" / "comandante.json"
		if c.exists():
			for tabla in ("por_era", "por_nacion"):
				for cambios in (_json(c).get(tabla) or {}).values():
					textos += [h.get("descripcion", "") for h in (cambios or {}).values() if isinstance(h, dict)]
		faltan += [(mod.name, x[:60]) for x in textos if x and x not in t]
	assert not faltan, faltan


def test_glosario_rangos_y_eventos_de_los_mods_bien_formados():
	for r in MODS.glob("*/datos/glosario.json"):
		for t in _json(r)["terminos"]:
			assert t["id"] and t["es"]["termino"] and t["es"]["definicion"] and t["en"]["term"] and t["en"]["definition"], (r, t.get("id"))
	for r in MODS.glob("*/datos/progresion.json"):
		for nac, lista in _json(r).get("rangos", {}).items():
			assert len(lista) == 9, (r, nac)
	ids = []
	for r in MODS.glob("*/datos/eventos.json"):
		for e in _json(r).get("eventos", []):
			assert e["nombre"]["es"] and e["nombre"]["en"] and (len(e.get("fecha", "")) == 5 or e.get("dias_semana")), (r, e)
			ids.append(e["id"])
	assert len(ids) == len(set(ids))
