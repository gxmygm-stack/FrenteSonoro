"""1.4.8, lo pedido en el foro: minas antipersona de la Segunda Guerra Mundial para el ingeniero, el tabulador que solo
elige enemigos a tiro de tu arma y unas estadísticas que dicen claro qué es cada número."""
from juego.simulacion import armas_sim, datos
from juego.simulacion.entidades import Mina


def test_el_ingeniero_lleva_mina_antitanque_y_antipersona():
	assert datos.armas_de_clase("ingeniero", "alemania")[2:4] == ["mina", "mina_s_35"]
	assert "mina_m2_ap" in datos.armas_de_clase("ingeniero", "eeuu")
	assert "mina_pomz_2" in datos.armas_de_clase("ingeniero", "urss")
	assert "mina_ap" in datos.armas_de_clase("ingeniero", "china")          # sin una propia: la genérica
	for a in ("mina_ap", "mina_s_35", "mina_m2_ap", "mina_pomz_2"):
		d = datos.arma(a)
		assert d.get("antipersona") and not d.get("daño_vehiculo")


def test_la_mina_antipersona_salta_al_pisarla(sim_valle):
	sim = sim_valle
	dueño = sim.añadir_soldado("Zapador", "A", True, "ingeniero")
	victima = sim.añadir_soldado("Enemigo", "B", True, "asalto")
	sim.aparecer(dueño, "base", "ingeniero")
	sim.aparecer(victima, "base", "asalto")
	x, y = 500.0, 500.0
	z = sim.mapa.suelo(x, y, 50)[0]
	m = Mina(sim.nuevo_id(), [x, y, z], "A", dueño.id, "mina_s_35", 0.0)
	sim.minas[m.id] = m
	victima.pos = [x + 5.0, y, z]
	sim.ticks = 0
	armas_sim.paso_minas(sim)
	assert m.id in sim.minas                                            # a cinco metros no salta
	victima.pos = [x + 0.8, y, z]
	vida = victima.vida
	armas_sim.paso_minas(sim)
	assert m.id not in sim.minas
	assert victima.vida < vida or not victima.vivo


def test_un_amigo_no_la_activa(sim_valle):
	sim = sim_valle
	dueño = sim.añadir_soldado("Zapador", "A", True, "ingeniero")
	amigo = sim.añadir_soldado("Amigo", "A", True, "asalto")
	sim.aparecer(dueño, "base", "ingeniero")
	sim.aparecer(amigo, "base", "asalto")
	x, y = 500.0, 500.0
	z = sim.mapa.suelo(x, y, 50)[0]
	m = Mina(sim.nuevo_id(), [x, y, z], "A", dueño.id, "mina_m2_ap", 0.0)
	sim.minas[m.id] = m
	amigo.pos = [x + 0.5, y, z]
	sim.ticks = 0
	armas_sim.paso_minas(sim)
	assert m.id in sim.minas


def test_opcion_del_tabulador_existe_y_viene_desactivada():
	from juego.nucleo import config
	assert config.POR_DEFECTO["juego"]["tab_solo_a_tiro"] is False
