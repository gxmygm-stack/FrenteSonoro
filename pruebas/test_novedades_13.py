"""Pruebas de la 1.3.0: naciones y arsenal histórico, Vietnam (helicópteros, napalm, túneles, trampas), IA configurable,
cambio de soldado en el pelotón, perfiles de jugador y mods."""
import math

from juego.mundo import catalogo
from juego.simulacion import datos, modos
from juego.simulacion.entidades import Entrada
from juego.simulacion.simulacion import PASO, Simulacion


def _sim(mapa_id="valle_del_trigo", naciones=None):
	f = dict(catalogo.ficha(mapa_id))
	if naciones:
		from juego.interfaz.partida import poner_naciones
		f = poner_naciones(f, naciones)
	sim = Simulacion(catalogo.construir(f), None, {"tickets": 200}, semilla=3)
	sim.poner_modo(modos.crear("conquista"))
	return sim


def _pasos(sim, n, sid=None, entrada=None):
	for _ in range(n):
		if sid is not None:
			sim.entrada(sid, Entrada(**(entrada or {})))
		sim.paso(PASO)


def test_cada_nacion_tiene_sus_armas_y_vehiculos():
	ns = [k for k in datos.naciones() if not k.startswith("_")]
	assert {"eeuu", "alemania", "urss", "japon", "reino_unido", "eeuu_vietnam", "viet_cong", "vietnam_norte"} <= set(ns)
	assert datos.armas_de_clase("asalto", "alemania")[0] == "stg44"
	assert datos.armas_de_clase("asalto", "eeuu_vietnam")[0] == "m16a1"
	assert datos.vehiculo_nacional("tanque", "urss") == "t34_85"
	assert datos.vehiculo_nacional("tanque", "viet_cong") == ""          # el Viet Cong no tiene carros
	for n in ns:
		for g, lista in datos.nacion(n).get("armas", {}).items():
			for a in lista:
				assert a in datos.armas(), f"{n}: {a}"
		for g, v in datos.nacion(n).get("vehiculos", {}).items():
			assert v is None or v in datos.vehiculos(), f"{n}: {v}"


def test_soldados_y_vehiculos_de_su_nacion():
	sim = _sim()                                    # valle del trigo: Estados Unidos contra Alemania
	a = sim.añadir_soldado("A", "A", False, "asalto")
	b = sim.añadir_soldado("B", "B", False, "asalto")
	sim.aparecer(a, "base", "asalto")
	sim.aparecer(b, "base", "asalto")
	assert datos.arma(a.ranuras[0].arma).get("nacion") == "eeuu"
	assert b.ranuras[0].arma == "stg44"
	tipos = {v.tipo for v in sim.vehiculos.values()}
	assert "m4_sherman" in tipos and "panzer_iv" in tipos


def test_helicoptero_despega_vuela_y_aterriza():
	sim = _sim("valle_del_trigo", {"A": "eeuu_vietnam", "B": "vietnam_norte"})
	huey = next(v for v in sim.vehiculos.values() if v.tipo == "uh1_huey")
	p = sim.añadir_soldado("P", huey.equipo, False)
	sim.aparecer(p, "base", "asalto")
	p.pos = list(huey.pos)
	sim.entrada(p.id, Entrada(acciones=["usar"]))
	_pasos(sim, 1)
	assert p.vehiculo == huey.id
	_pasos(sim, int(4 / PASO), p.id, {"cabeceo": 1.0})
	assert not huey.en_suelo and huey.pos[2] > sim.mapa.altura(huey.pos[0], huey.pos[1]) + 15
	x0 = list(huey.pos)
	_pasos(sim, int(3 / PASO), p.id, {"adelante": 1.0})
	assert math.dist(x0[:2], huey.pos[:2]) > 30
	_pasos(sim, int(25 / PASO), p.id, {"cabeceo": -0.5})
	assert not huey.destruido


def test_napalm_incendia_y_quema():
	sim = _sim()
	from juego.simulacion import armas_sim
	a = sim.añadir_soldado("A", "A", False)
	b = sim.añadir_soldado("B", "B", False)
	sim.aparecer(a, "base", "asalto")
	sim.aparecer(b, "base", "asalto")
	b.pos = [a.pos[0] + 60, a.pos[1], a.pos[2]]
	armas_sim.explosion(sim, list(b.pos), 10, 0, 0, a, "napalm")
	assert sim.incendios
	vida = b.vida
	_pasos(sim, int(2 / PASO))
	assert b.vida < vida or not b.vivo


def test_cambio_de_soldado_en_el_peloton():
	sim = _sim()
	from juego.ia.bots import Comandante
	ia = Comandante(sim, "normal")
	yo = sim.añadir_soldado("Yo", "A", False, "asalto")
	yo.escuadra = 1
	sim.aparecer(yo, "base", "asalto")
	bots = ia.crear_bots("A", 3, escuadra_jugador=1, con_jugador=yo.id, peloton=3)
	for b in bots:
		sim.aparecer(b, "base", "medico")
	otro = bots[0]
	pos_otro, clase_otro = list(otro.pos), otro.clase
	assert sim.cambiar_soldado(yo, otro.id)
	assert yo.pos == pos_otro and yo.clase == clase_otro and not yo.es_bot
	ev = [e for e in sim.sacar_eventos() if e["tipo"] == "cambio_soldado"]
	assert ev and ev[0]["cuerpo"] == otro.nombre
	assert not sim.cambiar_soldado(yo, bots[1].id)       # hay que esperar antes de volver a cambiar


def test_ia_configurable_por_dificultad_y_doctrina():
	r = datos.perfil_ia("facil", "alemania")
	e = datos.perfil_ia("elite", "alemania")
	assert r["reaccion_s"] > e["reaccion_s"] and r["error_minimo_grados"] > e["error_minimo_grados"]
	assert datos.perfil_ia("normal", "japon").get("carga_banzai") is True
	assert datos.perfil_ia("normal", "alemania").get("eje_ametralladora") == 1.0


def test_perfiles_de_jugador(tmp_path):
	from juego.nucleo import perfiles
	from juego.nucleo.config import Config
	ids = [p["id"] for p in perfiles.listar()]
	assert {"primera_vez", "ciego_experto", "realismo_total", "baja_vision", "una_mano", "personalizado"} <= set(ids)
	cfg = Config(tmp_path / "opciones.json")
	n = perfiles.aplicar(cfg, "primera_vez")
	assert n > 5 and cfg.obtener("general.perfil_activo") == "primera_vez"
	assert cfg.obtener("juego.dificultad") == "facil"


def test_mapas_historicos_generan_y_banderas_en_orden():
	for f in catalogo.fichas():
		if f.get("historico") and f["id"].startswith(("h_", "v_")):
			m = catalogo.construir(f)
			assert [b["nombre"] for b in m.banderas] == f["nombres_banderas"], f["id"]


def test_mods_con_grabaciones_reales_en_el_pack_real():
	"""Con el pack real, los sonidos de los mods salen de sus grabaciones (packs/real_cc0); con «serie», de los sintéticos."""
	import json
	from pathlib import Path
	from juego.audio import sonidos

	class Motor:
		def __init__(self):
			self.c = {}

		def cargar(self, n, r):
			self.c[n] = r
			return True

		def registrar(self, *a):
			pass

	real = sonidos.Banco(Motor(), "real_cc0")
	real.cargar()
	serie = sonidos.Banco(Motor(), "serie")
	serie.cargar()
	sin_grabar = []
	from juego.nucleo import mods
	for carpeta in mods.carpetas("sonidos"):           # solo los mods activos (los demás no se cargan)
		cat = carpeta / "catalogo.json"
		mod = carpeta.parent
		if not (mod / "packs" / "real_cc0").is_dir():
			continue
		assert (mod / "packs" / "real_cc0" / "CREDITOS.md").is_file(), mod.name
		for e in json.loads(cat.read_text(encoding="utf-8"))["sonidos"]:
			r = real.rutas.get(e["clave"], "")
			if "packs" not in Path(r).parts:
				sin_grabar.append(e["clave"])
			assert "real_cc0" not in str(serie.rutas.get(e["clave"], "")), e["clave"]
	assert not sin_grabar, sin_grabar
