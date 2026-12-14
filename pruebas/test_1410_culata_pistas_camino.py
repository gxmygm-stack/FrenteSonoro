"""1.4.10 (foro): el culatazo (miguelo), las pistas que se inutilizan bombardeándolas (tyrion-lannister) y saber por
dónde se conduce y qué vehículos hay atravesados (tyrion-lannister)."""
import json
from pathlib import Path

from juego.interfaz import ayudas
from juego.mundo import catalogo
from juego.simulacion import armas_sim, datos, modos, pistas
from juego.simulacion.simulacion import PASO, Simulacion

RAIZ = Path(__file__).resolve().parent.parent


def _sim():
	sim = Simulacion(catalogo.construir(dict(catalogo.ficha("valle_del_trigo"))), None, {"tickets": 200}, semilla=3)
	sim.poner_modo(modos.crear("conquista"))
	return sim


def _soldado(sim, equipo, x, y, rumbo, clase="asalto"):
	s = sim.añadir_soldado(equipo, equipo, False, clase)
	sim.aparecer(s, "base", clase)
	s.pos = [x, y, sim.mapa.suelo(x, y)[0]]
	s.rumbo = rumbo
	s.t_aparicion = -100.0
	return s


# ---------------------------------------------------------------------- culatazo
def test_culatazo_de_frente_tumba_y_aturde():
	sim = _sim()
	a = _soldado(sim, "A", 500, 500, 0)
	b = _soldado(sim, "B", 500, 501.2, 180)
	sim.detectados.setdefault("B", {})[a.id] = 1.0
	vida = b.vida
	armas_sim.culatazo(sim, a)
	ev = sim.sacar_eventos()
	assert any(e["tipo"] == "culata" and e["acierto"] for e in ev)
	assert b.vida < vida and b.vivo
	assert b.postura == "tumbado" and b.prox_disparo > sim.t + 1
	assert any(e["tipo"] == "aturdido" and e.get("para") == b.id for e in ev)


def test_culatazo_por_la_espalda_hace_mas_daño_y_sin_arma_larga_avisa():
	sim = _sim()
	a = _soldado(sim, "A", 500, 500, 0)
	b = _soldado(sim, "B", 500, 501.2, 0)                 # de espaldas
	armas_sim.culatazo(sim, a)
	assert b.vida <= 100 - float(datos.arma("culata")["daño_sigilo"]) + 0.1 or not b.vivo
	c = _soldado(sim, "A", 300, 300, 0)
	c.ranuras = [r for r in c.ranuras if datos.arma(r.arma).get("arquetipo") not in ("fusil", "precision", "subfusil", "ametralladora", "escopeta")]
	c.arma_actual = 0
	sim.sacar_eventos()
	armas_sim.culatazo(sim, c)
	assert any(e["tipo"] == "aviso" and e.get("texto") == "sin_culata" for e in sim.sacar_eventos())


def test_culatazo_tiene_tecla_y_sonidos():
	from juego.interfaz.teclado import Teclado
	t = Teclado()
	assert "culata" in t.acciones and "camino" in t.acciones
	cat = {e["clave"] for e in json.loads((RAIZ / "data" / "sonidos" / "catalogo.json").read_text(encoding="utf-8"))["sonidos"]}
	for clave in ("culata_golpe", "culata_aire"):
		assert clave in cat
		assert (RAIZ / "data" / "sonidos" / "serie" / f"{clave}.ogg").exists()
		assert (RAIZ / "data" / "sonidos" / "packs" / "real_cc0" / f"{clave}.ogg").exists()


# ---------------------------------------------------------------------- pistas
def _pista(sim, equipo):
	return next(p for p in sim.mapa.pistas if p["equipo"] == equipo)


def test_bombardear_la_pista_la_cierra_y_la_reparan():
	sim = _sim()
	p = _pista(sim, "B")
	centro = [p["x"], p["y0"] + p["largo"] / 2]
	centro.append(sim.mapa.altura(*centro))
	atacante = _soldado(sim, "A", 100, 100, 0)
	armas_sim.explosion(sim, centro, 18.0, 300, 900, atacante, "bombas")
	ev = sim.sacar_eventos()
	assert any(e["tipo"] == "pista_cerrada" and e["pista"] == p["nombre"] for e in ev)   # una bomba grande abre dos cráteres
	assert pistas.cerrada_en(sim, centro)
	# Un avión del Eje en la pista no coge velocidad de despegue.
	stuka = next(v for v in sim.vehiculos.values() if v.tipo == "ju87_stuka")
	stuka.velocidad = 40.0
	pistas.limitar_rodaje(sim, stuka)
	assert stuka.velocidad <= pistas.ajustes()["velocidad_rodaje_max"]
	# Los zapadores tapan un cráter cada «reparacion_s» segundos: vuelve a abrirse.
	ev = []
	for _ in range(int((pistas.ajustes()["reparacion_s"] + 5) / PASO)):
		sim.paso(PASO)
		ev += sim.sacar_eventos()
	assert any(e["tipo"] == "pista_abierta" for e in ev)
	assert not pistas.cerrada_en(sim, centro)


def test_una_granada_o_una_explosion_fuera_no_cierran_la_pista():
	sim = _sim()
	p = _pista(sim, "B")
	centro = [p["x"], p["y0"] + 100]
	centro.append(sim.mapa.altura(*centro))
	armas_sim.explosion(sim, centro, 8.0, 100, 100, None, "granada")
	fuera = [p["x"] + 200, p["y0"] + 100]
	fuera.append(sim.mapa.altura(*fuera))
	armas_sim.explosion(sim, fuera, 18.0, 300, 900, None, "bombas")
	assert not pistas.cerrada_en(sim, centro)


def test_los_bots_no_suben_a_un_avion_en_una_pista_cerrada():
	from juego.ia.bots import Comandante
	sim = _sim()
	ia = Comandante(sim, "normal")
	p = _pista(sim, "B")
	for y in (p["y0"] + 60, p["y0"] + 200):
		pos = [p["x"], y, sim.mapa.altura(p["x"], y)]
		armas_sim.explosion(sim, pos, 18.0, 300, 900, None, "bombas")
	b = ia.crear_bots("B", 1)[0]
	sim.aparecer(b, "base", "asalto")
	stuka = next(v for v in sim.vehiculos.values() if v.tipo == "bf109")
	b.pos = [stuka.pos[0] + 3, stuka.pos[1], stuka.pos[2]]
	for _ in range(30):
		v = ia._vehiculo_cercano(b, True, False)
		assert v is None or v.categoria != "aire" or not pistas.cerrada_en(sim, v.pos)


# ---------------------------------------------------------------------- conducir
def test_vehiculo_atravesado_delante_y_descripcion_del_camino():
	sim = _sim()
	jeep = sim.vehiculos[1]
	otro = {"id": 99, "tipo": "m4_sherman", "pos": [jeep.pos[0], jeep.pos[1] + 9, jeep.pos[2]], "vel": 0, "asientos": [[None]], "equipo": "A"}
	hay = ayudas.vehiculo_delante([otro], jeep.id, jeep.pos, 0.0, 14.0, 25.0, 2.0)
	assert hay is not None and hay[1]["id"] == 99 and hay[0] < 9
	assert ayudas.vehiculo_delante([otro], jeep.id, jeep.pos, 180.0, 14.0, 25.0, 2.0) is None   # está detrás
	nombres = {k: d.get("nombre", k) for k, d in datos.vehiculos().items()}
	frases = ayudas.camino_vehiculo(sim.mapa, jeep.pos, 0.0, [otro], jeep.id, "A", nombres)
	assert frases[0].startswith("Vas por")
	assert any(nombres["m4_sherman"] in f and "vacío" in f for f in frases)
	assert any(f.startswith(("Libre para girar", "Sin salida")) for f in frases)


# ---------------------------------------------------------------------- apellidos (miguelo)
def test_los_soldados_llevan_apellidos_de_su_ejercito():
	from juego.ia.bots import NOMBRES, Comandante
	sim = _sim()
	ia = Comandante(sim, "normal")
	for eq in ("A", "B"):
		lista = datos.nacion(sim.nacion(eq)).get("nombres_bot")
		assert lista, sim.nacion(eq)
		for b in ia.crear_bots(eq, 8):
			apellido = b.nombre.split(" ", 1)[1]
			assert apellido in lista and apellido not in NOMBRES or apellido in set(lista) & set(NOMBRES), b.nombre


def test_todos_los_ejercitos_tienen_apellidos():
	for k, n in datos.naciones().items():
		if not k.startswith("_") and isinstance(n, dict) and k not in ("liga_islas", "korvan"):     # mundo inventado del archipiélago
			assert len(n.get("nombres_bot") or []) >= 30, k
