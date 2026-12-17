"""1.4.11 (foro, tyrion-lannister): submarinos, torpedos, sonar y cargas de profundidad."""
from juego.mundo import catalogo
from juego.simulacion import datos, submarinos
from juego.simulacion.entidades import Entrada
from juego.simulacion.simulacion import Simulacion


def _sim(mapa="h_omaha"):
	return Simulacion(catalogo.construir(catalogo.ficha(mapa)), None, {"tickets": 100}, semilla=3)


def _subs(sim):
	return [v for v in sim.vehiculos.values() if submarinos.es_submarino(v)]


def _a_bordo(sim, v, nombre="Capitán", equipo=None, asiento=0, bot=False):
	s = sim.añadir_soldado(nombre, equipo or v.equipo, bot, "asalto")
	sim.aparecer(s, "", "asalto")
	sim._subir(s, v, asiento)
	return s


def _pasos(sim, s, segundos, **entrada):
	for _ in range(int(segundos * 30)):
		if s is not None:
			sim.entrada(s.id, Entrada(**entrada))
		sim.paso(1 / 30)


def test_cada_ejercito_su_submarino_y_solo_en_el_mar():
	assert datos.vehiculo_nacional("submarino", "alemania") == "u_boot_vii"
	assert datos.vehiculo_nacional("submarino", "eeuu") == "gato"
	assert datos.vehiculo_nacional("submarino", "japon") == "i_19"
	assert datos.vehiculo_nacional("submarino", "polonia_oeste") == "orp_sokol"
	assert datos.vehiculo_nacional("submarino", "polonia_francia") == "orp_orzel"
	assert datos.vehiculo_nacional("submarino", "urss") == ""
	assert [v.tipo for v in _subs(_sim("h_omaha"))] == ["gato"]
	assert _subs(_sim("h_stalingrado")) == []                       # batalla de río: sin submarinos


def test_se_sumerge_va_mas_despacio_y_no_le_alcanzan_las_balas():
	sim = _sim()
	sub = _subs(sim)[0]
	cap = _a_bordo(sim, sub)
	sim.eventos.clear()
	_pasos(sim, cap, 12, cabeceo=-1.0)                              # flecha abajo
	assert submarinos.profundidad(sub) > 12
	assert any(e["tipo"] == "inmersion" for e in sim.eventos)
	assert any(e["tipo"] == "profundidad" and e.get("cruza") for e in sim.eventos)
	assert sub.pos[2] < -10
	assert submarinos.paso_profundidad(sim, sub, Entrada(), 0.0) == float(sub.datos["velocidad_sumergido"])
	vida = sub.vida
	sim.dañar_vehiculo(sub, 300, None, "canon_naval")
	assert sub.vida == vida                                         # sumergido, el cañón no le alcanza
	sim.dañar_vehiculo(sub, 300, None, "carga_profundidad")
	assert sub.vida == vida - 300
	# Demasiado hondo para el torpedo.
	sim.eventos.clear()
	_pasos(sim, cap, 0.5, disparo=True)
	assert any(e["tipo"] == "aviso" and e["texto"] == "torpedo_hondo" for e in sim.eventos)
	assert not any(p.arma == "torpedo" for p in sim.proyectiles.values())
	# Arriba hasta la superficie.
	_pasos(sim, cap, 20, cabeceo=1.0)
	assert submarinos.profundidad(sub) == 0.0


def test_el_torpedo_hunde_y_las_cargas_de_profundidad_danan():
	sim = _sim()
	sub = _subs(sim)[0]
	cap = _a_bordo(sim, sub)
	# Un destructor enemigo 120 m a proa.
	enemigo = next(v for v in sim.vehiculos.values() if submarinos.lleva_cargas(v) and v.equipo != sub.equipo) \
		if any(submarinos.lleva_cargas(v) and v.equipo != sub.equipo for v in sim.vehiculos.values()) else None
	if enemigo is None:
		enemigo = next(v for v in sim.vehiculos.values() if submarinos.lleva_cargas(v))
		enemigo.equipo = "B" if sub.equipo == "A" else "A"
	from juego.mundo import geometria as geo
	dx, dy, _ = geo.direccion(sub.rumbo)
	enemigo.pos = [sub.pos[0] + dx * 120, sub.pos[1] + dy * 120, enemigo.pos[2]]
	vida = enemigo.vida
	_pasos(sim, cap, 0.2, disparo=True)
	assert any(p.arma == "torpedo" for p in sim.proyectiles.values())
	_pasos(sim, cap, 10)
	assert enemigo.vida < vida                                      # el torpedo le ha dado
	# El destructor, con tripulación, lo oye con el sonar y lanza cargas encima.
	cap_dv = _a_bordo(sim, enemigo, "Capitán enemigo", enemigo.equipo)
	sub.__dict__["prof"] = 20.0
	enemigo.pos = [sub.pos[0] + dx * 15, sub.pos[1] + dy * 15, enemigo.pos[2]]
	sim.eventos.clear()
	sim.__dict__["t_sonar"] = -99.0
	_pasos(sim, None, 0.6)
	assert any(e["tipo"] == "sonar" and e["para"] == cap_dv.id for e in sim.eventos)
	assert any(e["tipo"] == "sonar_enemigo" and e["para"] == cap.id for e in sim.eventos)
	assert submarinos.detectado_por_sonar(sim, enemigo.equipo, sub)
	vida_sub = sub.vida
	submarinos.lanzar_carga(sim, cap_dv, enemigo)
	_pasos(sim, None, 3.5)
	assert sub.vida < vida_sub
	assert any(e["tipo"] == "explosion_submarina" for e in sim.eventos)


def test_el_enemigo_no_ve_el_submarino_sumergido_salvo_con_el_sonar():
	from juego.red import instantanea
	sim = _sim()
	sub = _subs(sim)[0]
	cap = _a_bordo(sim, sub)
	otro = sim.añadir_soldado("Observador", "B" if sub.equipo == "A" else "A", False, "asalto")
	sim.aparecer(otro, "", "asalto")
	assert not instantanea._sub_oculto(sim, sub, otro)              # en superficie se ve
	sub.__dict__["prof"] = 20.0
	assert instantanea._sub_oculto(sim, sub, otro)
	assert not instantanea.visible(sim, otro, cap)
	sim.__dict__.setdefault("sonar", {}).setdefault(otro.equipo, {})[sub.id] = sim.t + 10
	assert not instantanea._sub_oculto(sim, sub, otro)


def test_los_bots_no_aparecen_en_el_submarino_y_la_navegacion_lo_acepta():
	"""El robot encontró un bot al timón de un submarino (había aparecido dentro) y la navegación fallaba con
	KeyError: 'submarino'."""
	from juego.ia.bots import Comandante
	sim = _sim()
	sub = _subs(sim)[0]
	assert any(p.get("tipo") == "submarino" for p in sim.puntos_aparicion(sub.equipo))
	com = Comandante(sim)
	bots = com.crear_bots(sub.equipo, 8)
	for _ in range(20):
		for b in bots:
			if b.vivo:
				sim.matar(b, None, "prueba")
			b.t_muerte = -999.0
			c = com.cerebros[b.id]
			c.t_aparecer = 0.0
			com._muerto(b, c)
		assert all(b.vehiculo != sub.id for b in bots)
	assert sim.nav.tiene_campo((sub.pos[0] + 30, sub.pos[1]), "submarino") in (True, False)
