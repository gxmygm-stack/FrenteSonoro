"""1.4.11 (foro, tyrion-lannister): prisioneros de guerra. Un bot desmoralizado, herido o solo, con un enemigo que lo ve
cerca, puede rendirse: no se mueve ni dispara y nadie le dispara. Con usar (E) a su lado se le hace prisionero, y
cuenta como una baja de su bando. Los ejércitos con carga banzai no se rinden, y la opción lo quita."""
from juego.ia.bots import Cerebro, Comandante
from juego.simulacion.entidades import Entrada


def _sim(**op):
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	opciones = {"tickets": 100}
	opciones.update(op)
	return Simulacion(m, modos.crear("conquista"), opciones, semilla=3)


def _pareja(sim):
	cx, cy = sim.mapa.bases["A"]["pos"][:2]
	yo = sim.añadir_soldado("Héctor", "A", False, "asalto")
	sim.aparecer(yo, "", "asalto")
	yo.pos = [cx, cy, sim.mapa.altura(cx, cy)]
	enemigo = sim.añadir_soldado("Müller", "B", True, "asalto")
	sim.aparecer(enemigo, "", "asalto")
	enemigo.pos = [cx + 8, cy, sim.mapa.altura(cx + 8, cy)]
	return yo, enemigo


def test_rendirse_y_hacerlo_prisionero():
	sim = _sim()
	yo, enemigo = _pareja(sim)
	tickets = sim.tickets["B"]
	sim.rendirse(enemigo)
	assert enemigo.__dict__["rendido"] is not None
	assert any(e["tipo"] == "rendicion" and e["quien"] == enemigo.id for e in sim.eventos)
	assert enemigo.a_dict()["rendido"] is True
	pos = list(enemigo.pos)
	sim.entrada(enemigo.id, Entrada(adelante=1.0, disparo=True))
	for _ in range(30):
		sim.paso(1 / 30)
	assert enemigo.pos[:2] == pos[:2]                       # no se mueve
	# Lejos no se le captura; al lado, sí, con usar.
	sim._usar(yo)
	assert enemigo.vivo
	yo.pos = [enemigo.pos[0] - 1.5, enemigo.pos[1], enemigo.pos[2]]
	sim.eventos.clear()
	sim._usar(yo)
	assert not enemigo.vivo and "rendido" not in enemigo.__dict__
	muerte = next(e for e in sim.eventos if e["tipo"] == "muerte")
	assert muerte["arma"] == "prisionero" and muerte["asesino"] == yo.id
	assert any(e["tipo"] == "prisionero" and e["quien"] == yo.id for e in sim.eventos)
	assert sim.tickets["B"] < tickets                       # cuenta como una baja de su bando
	assert not any(k.pos[:2] == enemigo.pos[:2] for k in sim.kits.values())   # se lo llevan con su equipo


def test_los_bots_no_disparan_al_rendido_y_lo_capturan():
	sim = _sim()
	cx, cy = sim.mapa.bases["A"]["pos"][:2]
	com = Comandante(sim)
	bot = com.crear_bots("A", 1)[0]
	sim.aparecer(bot, "", "asalto")
	bot.pos = [cx, cy, sim.mapa.altura(cx, cy)]
	enemigo = sim.añadir_soldado("Müller", "B", True, "asalto")
	sim.aparecer(enemigo, "", "asalto")
	enemigo.pos = [cx + 2, cy, sim.mapa.altura(cx + 2, cy)]
	sim.rendirse(enemigo)
	c = com.cerebros[bot.id]
	com._buscar_enemigo(bot, c, None)
	assert c.enemigo != enemigo.id
	for _ in range(30):
		sim.paso(1 / 30)
	assert not enemigo.vivo                                 # un bot a su lado lo hace prisionero


def test_quien_se_rinde_y_quien_no(monkeypatch):
	sim = _sim()
	yo, enemigo = _pareja(sim)
	monkeypatch.setattr(sim, "visible_para", lambda a, b: True)
	com = Comandante(sim)
	c = Cerebro(enemigo, com.rng)
	c.moral = 0.05
	enemigo.vida = 30
	monkeypatch.setattr(com.rng, "random", lambda: 0.0)
	assert com._rendirse(enemigo, c, {"umbral_retirada": 0.35})
	enemigo.__dict__.pop("rendido")
	assert not com._rendirse(enemigo, c, {"umbral_retirada": 0.35, "carga_banzai": True})
	c.moral = 0.5
	assert not com._rendirse(enemigo, c, {"umbral_retirada": 0.35})          # con moral no se rinde
	sim.opciones["prisioneros"] = False
	c.moral = 0.05
	assert not com._rendirse(enemigo, c, {"umbral_retirada": 0.35})          # la opción lo quita


def test_el_rendido_vuelve_a_luchar_si_nadie_lo_captura():
	sim = _sim()
	yo, enemigo = _pareja(sim)
	sim.rendirse(enemigo)
	enemigo.__dict__["rendido"] = sim.t - sim.RENDIDO_MAX_S - 1
	sim.paso(1 / 30)
	assert "rendido" not in enemigo.__dict__
