"""1.4.9 (foro, alexelobo): la caja de suministros del comandante solo se anunciaba una vez al caer, duraba minuto y
medio y era difícil llegar a ella. Ahora se queda en tierra toda la partida, sale en la lista de la baliza y suena al
caer y mientras la baliza te lleva a ella."""
import glob
import json
import math

from juego.interfaz.menus import Menu


def _partida(app):
	from juego.interfaz import partida
	from juego.mundo import catalogo
	app.pila.append(Menu(app, "base", []))
	j = partida.iniciar_local(app, catalogo.ficha("valle_del_trigo"), "conquista", bots=2, peloton=0)
	j.aparecer("base", "asalto")
	for _ in range(20):
		app.paso(1 / 30, [])
	return j


def _textos_baliza(app, j):
	from juego.interfaz.pantallas_partida import MenuBaliza
	m = MenuBaliza(app, j)
	return m, [str(o.texto() if callable(o.texto) else o.texto) for o in m.opciones]


def test_la_caja_se_queda_suena_y_se_marca_con_la_baliza(app_robot):
	app = app_robot
	j = _partida(app)
	sim = j.f.sim
	mando = sim.frente.mando
	mando.recursos["A"] = 300
	s = sim.soldados[j.jid]
	sonidos = []
	original = j.frente._sonar
	j.frente._sonar = lambda clave, pos=None, *a, **k: (sonidos.append((clave, pos)), original(clave, pos, *a, **k))[1]
	assert mando.pedir(s, mando._hid("A", "suministros"), s.pos[0] + 40, s.pos[1])
	for _ in range(30 * 20):
		app.paso(1 / 30, [])
		if j.frente.cajas:
			break
	assert j.frente.cajas, "no llegó la caja"
	caja = j.frente.cajas[0]
	assert abs(caja["pos"][0] - (s.pos[0] + 40)) < 2
	assert math.isinf(caja["hasta"]) and all(math.isinf(c["hasta"]) for c in mando.cajas)     # toda la partida
	dichos = list(app.voz.historial) + [c[2] for c in app.voz.cola]
	assert any("toda la partida" in str(t) and "baliza" in str(t) for t in dichos), dichos[-4:]
	sonidos.clear()
	for _ in range(30 * 7):
		app.paso(1 / 30, [])
	assert sum(1 for c, _ in sonidos if c == "municion") >= 2, sonidos      # al caer suena cada pocos segundos

	# Pasado el primer minuto y medio calla, salvo que la baliza vaya a ella.
	caja["t0"] -= 200
	sonidos.clear()
	for _ in range(30 * 7):
		app.paso(1 / 30, [])
	assert not any(c == "municion" for c, _ in sonidos), sonidos
	m, textos = _textos_baliza(app, j)
	i = next((n for n, t in enumerate(textos) if t.startswith("Caja de suministros")), None)
	assert i is not None and "quedan" not in textos[i], textos
	m.opciones[i].accion()
	assert j.baliza is not None and j.baliza is caja["baliza"]
	sonidos.clear()
	for _ in range(30 * 7):
		app.paso(1 / 30, [])
	assert sum(1 for c, _ in sonidos if c == "municion") >= 2, sonidos

	# Sigue reponiendo mucho después.
	sim.t += 1000
	s.pos = [caja["pos"][0] + 3, caja["pos"][1], s.pos[2]]
	assert mando.cajas and mando.cajas[0]["hasta"] > sim.t
	j.salir_partida()


def test_como_mucho_cuatro_cajas_por_bando(app_robot):
	from juego.simulacion.comandante import MAX_CAJAS
	app = app_robot
	j = _partida(app)
	mando = j.f.sim.frente.mando
	hid = mando._hid("A", "suministros")
	for n in range(MAX_CAJAS + 2):
		mando._efecto({"hab": hid, "equipo": "A", "sid": j.jid, "pos": [100.0 + 20 * n, 100.0, 0.0], "tipo": "suministros"})
	propias = [c for c in mando.cajas if c["equipo"] == "A"]
	assert len(propias) == MAX_CAJAS
	assert propias[0]["pos"][0] == 100.0 + 20 * 2          # se retiran las más viejas
	for _ in range(5):
		app.paso(1 / 30, [])
	assert len(j.frente.cajas) == MAX_CAJAS
	j.salir_partida()


def test_la_caja_del_enemigo_no_sale():
	from juego.interfaz.frente_cliente import ClienteFrente
	f = ClienteFrente.__new__(ClienteFrente)
	f.cajas = []
	f.j = type("J", (), {"t": 5.0, "yo": {"equipo": "A"}})()
	f._sonar = lambda *a, **k: None
	f._ev_cmd_suministros({"pos": [10.0, 20.0, 0.0], "equipo": "B", "duracion": 0})
	assert f.cajas == []


def test_todas_las_cajas_de_serie_y_de_mods_son_permanentes():
	"""Ninguna descripción de las cajas habla ya de segundos, y ningún mod les pone duración."""
	for f in ["data/datos/comandante.json"] + glob.glob("data/mods/*/datos/comandante.json"):
		d = json.load(open(f, encoding="utf-8"))

		def mirar(o):
			if isinstance(o, dict):
				for k, v in o.items():
					if k == "suministros" and isinstance(v, dict):
						assert float(v.get("duracion", 0) or 0) <= 0, f
						assert "segundos" not in v.get("descripcion", ""), (f, v.get("descripcion"))
					mirar(v)
		mirar(d)
