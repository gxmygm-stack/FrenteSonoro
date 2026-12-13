"""1.4.8: los ejércitos polacos (1939, en Occidente y del Este), las escuadras de otro ejército dentro de un equipo
(polacos con los británicos en Tobruk), la misión de cazas «Intercepción aérea» y los secretos que se oyen."""
import copy

from juego.ia.bots import Comandante
from juego.mundo import catalogo
from juego.simulacion import datos, generador_misiones, modos
from juego.simulacion.simulacion import Simulacion

NACIONES = ("polonia_1939", "polonia_oeste", "polonia_este", "alemania_1939")
GENERICAS_A_PROPOSITO = {"botiquin", "reparacion", "prismaticos", "cuchillo", "mina", "mina_ap", "explosivo", "abastecimiento"}


def test_las_naciones_polacas_existen_y_tienen_su_equipo():
	for n in NACIONES:
		ficha = datos.nacion(n)
		assert ficha, n
		assert ficha.get("bando") in ("aliados", "eje"), n
		for clase in datos.orden_clases(n):
			for a in datos.armas_de_clase(clase, n):
				assert a in datos.armas(), (n, clase, a)
				assert a in GENERICAS_A_PROPOSITO or datos.armas()[a].get("base"), (n, clase, a)    # nada genérico de relleno
		for tipo, v in ficha.get("vehiculos", {}).items():
			assert not v or v in datos.vehiculos(), (n, tipo, v)


def test_en_1939_no_hay_armas_de_despues():
	"""Ni Panzerfaust, ni MP 40, ni StG 44, ni Panther en 1939; ni subfusiles de serie para los polacos."""
	todas = {a for lista in datos.nacion("alemania_1939").get("armas", {}).values() for a in lista}
	assert not todas & {"panzerfaust", "panzerschreck", "mp40", "stg44", "gewehr_43"}
	vehs = set(datos.nacion("alemania_1939").get("vehiculos", {}).values())
	assert not vehs & {"panther", "tiger_i", "king_tiger", "fw190"}


def _sim_con_aliados(aliados):
	f = copy.deepcopy(catalogo.ficha("valle_del_trigo"))
	f["equipos"]["B"] = {"nombre": "Reino Unido", "nacion": "reino_unido", "aliados": aliados}
	f["equipos"]["A"] = {"nombre": "Alemania", "nacion": "alemania"}
	sim = Simulacion(catalogo.construir(f), modos.crear("conquista"), {"tickets": 100}, semilla=4)
	ia = Comandante(sim, "normal", 4)
	return sim, ia


def test_escuadras_de_otro_ejercito_en_un_equipo():
	sim, ia = _sim_con_aliados([{"nacion": "polonia_oeste", "proporcion": 0.35}])
	bots = ia.crear_bots("B", 12)
	polacos = [s for s in bots if s.nacion == "polonia_oeste"]
	britanicos = [s for s in bots if not s.nacion]
	assert polacos and britanicos
	assert all(s.escuadra == polacos[0].escuadra for s in polacos[:4])       # van por escuadras enteras
	nombres = set(datos.nacion("polonia_oeste").get("nombres_bot") or [])
	assert nombres and all(s.nombre.split()[-1] in nombres for s in polacos)
	assert sim.nacion_de(polacos[0]) == "polonia_oeste" and sim.nacion_de(britanicos[0]) == "reino_unido"
	assert all(s.a_dict().get("nac") == "polonia_oeste" for s in polacos)
	assert all("nac" not in s.a_dict() for s in britanicos)


def test_la_escuadra_del_jugador_es_siempre_de_su_ejercito():
	sim, ia = _sim_con_aliados([{"nacion": "polonia_oeste", "proporcion": 0.9}])
	jugador = sim.añadir_soldado("Tú", "B", False, "asalto")
	bots = ia.crear_bots("B", 8, escuadra_jugador=1, con_jugador=jugador.id, peloton=3)
	assert all(not s.nacion for s in bots[:3])
	assert not jugador.nacion


def test_un_aliado_que_no_existe_no_rompe_nada():
	sim, ia = _sim_con_aliados([{"nacion": "no_existe", "proporcion": 0.5}])
	assert all(not s.nacion for s in ia.crear_bots("B", 8))


def test_mision_de_intercepcion_con_escuadrillas():
	f = copy.deepcopy(catalogo.ficha("valle_del_trigo"))
	f["equipos"] = {"A": {"nombre": "Alemania", "nacion": "alemania_1939"}, "B": {"nombre": "Polonia", "nacion": "polonia_oeste"}}
	m = generador_misiones.generar(f, "intercepcion", "B", "normal", 303, 10)
	assert [o["tipo"] for o in m["objetivos"]] == ["destruir_vehiculos", "sobrevivir"]
	assert m["ficha_mapa"]["aviacion"] is True
	mapa = catalogo.construir(m["ficha_mapa"])
	aviones = {eq: [v for v in mapa.vehiculos if v["equipo"] == eq and v["tipo"] in ("caza", "bombardero")] for eq in ("A", "B")}
	assert len(aviones["A"]) >= 6 and len(aviones["B"]) >= 4
	posiciones = [tuple(round(c) for c in v["pos"][:2]) for v in aviones["A"] + aviones["B"]]
	assert len(posiciones) == len(set(posiciones))                          # ninguno encima de otro
	assert not generador_misiones.validar({**m, "nombre": "Prueba", "briefing": ""})


def test_un_secreto_puede_sonar():
	f = copy.deepcopy(catalogo.ficha("valle_del_trigo"))
	nombre = f.get("nombres_banderas", [None])[0] if f.get("nombres_banderas") else None
	f["secretos"] = [{"tipo": "lugar", "cerca": nombre, "nombre": "El oso", "texto": "Un oso.", "sonido": "oso_wojtek"}]
	mapa = catalogo.construir(f)
	assert any(s.get("sonido") == "oso_wojtek" for s in mapa.secretos)
