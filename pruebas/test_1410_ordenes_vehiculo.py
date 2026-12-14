"""1.4.10 (foro: tyrion-lannister, Def-Leppard y miguelo): los soldados obedecen «Subid», «Reagrupaos» y «Conduce tú».

- «Subid»: van a TU vehículo y suben a él, aunque haya otro más cerca (antes se quedaban al lado sin subir, o subían al
  primero que pillaban, el que estaba atravesado).
- Con la persona a bordo no se bajan ni se ponen al volante por su cuenta: el soldado Díaz ya no sube y baja sin parar
  cuando la persona se pasa al asiento de pasajero.
- «Conduce tú»: un soldado de la escuadra coge el volante y lleva a la persona adonde dijo; con «yo», vuelve ella.
- «Reagrupaos» manda más que el repliegue por moral.
"""
import math

from juego.ia.bots import Comandante
from juego.mundo import catalogo
from juego.simulacion import modos
from juego.simulacion.simulacion import PASO, Simulacion


def _sim():
	sim = Simulacion(catalogo.construir(dict(catalogo.ficha("valle_del_trigo"))), None, {"tickets": 200}, semilla=3)
	sim.poner_modo(modos.crear("conquista"))
	return sim


def _persona_en(sim, v, asiento=0):
	p = sim.añadir_soldado("Persona", "A", False, "asalto")
	p.escuadra = 1
	sim.aparecer(p, "base", "asalto")
	p.t_aparicion = -100.0
	p.pos = list(v.pos)
	sim._subir(p, v, asiento)
	return p


def _bots(sim, ia, n, cerca_de):
	out = []
	for i in range(n):
		b = ia.crear_bots("A", 1)[0]
		sim.aparecer(b, "base", "asalto")
		x, y = cerca_de[0] - 4 - 2 * i, cerca_de[1] + 5
		b.pos = [x, y, sim.mapa.suelo(x, y)[0]]
		b.escuadra = 1
		out.append(b)
	return out


def _jugar(sim, segundos, al_paso=None):
	eventos = []
	for _ in range(int(segundos / PASO)):
		sim.paso(PASO)
		eventos += sim.sacar_eventos()
		if al_paso is not None:
			al_paso()
	return eventos


def _preparar():
	sim = _sim()
	ia = Comandante(sim, "normal")
	jeep_jefe = sim.vehiculos[2]          # Willys en (565, 110)
	otro = sim.vehiculos[1]               # otro Willys, más cerca de los soldados: el «atravesado»
	p = _persona_en(sim, jeep_jefe, 0)
	bots = _bots(sim, ia, 2, otro.pos)    # a unos 5 metros del otro jeep y a 30 del de la persona
	_jugar(sim, 0.5)
	return sim, ia, p, jeep_jefe, otro, bots


def test_subid_suben_a_tu_vehiculo_aunque_haya_otro_mas_cerca():
	sim, ia, p, jeep, otro, bots = _preparar()
	sim.radio(p, "orden_subid")
	_jugar(sim, 25)
	assert all(b.vehiculo == jeep.id for b in bots), [(b.nombre, b.vehiculo) for b in bots]
	assert all(b.asiento != 0 for b in bots)
	assert not any(a.ocupante in {b.id for b in bots} for a in otro.asientos)


def test_con_la_persona_de_pasajero_nadie_se_pone_al_volante_ni_sube_y_baja():
	sim, ia, p, jeep, otro, bots = _preparar()
	sim.radio(p, "orden_subid")
	_jugar(sim, 25)
	assert all(b.vehiculo == jeep.id for b in bots)
	libre = next(i for i, a in enumerate(jeep.asientos) if i > 0 and a.ocupante is None)
	sim._cambiar_asiento(p, libre)          # la persona se pasa a pasajero (como miguelo con la X)
	ev = sim.sacar_eventos()
	assert any(e["tipo"] == "aviso" and e.get("texto") == "nadie_conduce" for e in ev)
	ev = _jugar(sim, 40)
	ids = {b.id for b in bots}
	assert jeep.asientos[0].ocupante is None
	assert not [e for e in ev if e["tipo"] in ("vehiculo_salir", "vehiculo_entrar") and e.get("quien") in ids]
	assert all(b.vehiculo == jeep.id for b in bots)


def test_si_la_persona_se_baja_ellos_tambien_y_la_siguen():
	sim, ia, p, jeep, otro, bots = _preparar()
	sim.radio(p, "orden_subid")
	_jugar(sim, 25)
	sim.bajar(p)
	_jugar(sim, 6)
	assert all(b.vehiculo is None for b in bots)
	assert all(b.orden and b.orden["tipo"] == "seguidme" for b in bots)
	_jugar(sim, 10)                           # y no vuelven a subir al jeep vacío
	assert all(b.vehiculo is None for b in bots)


def test_conduce_tu_un_soldado_coge_el_volante_y_te_lleva_a_la_bandera():
	sim, ia, p, jeep, otro, bots = _preparar()
	b0 = min(sim.banderas, key=lambda b: math.hypot(b["pos"][0] - jeep.pos[0], b["pos"][1] - jeep.pos[1]))
	i = sim.banderas.index(b0)
	d0 = math.hypot(b0["pos"][0] - jeep.pos[0], b0["pos"][1] - jeep.pos[1])
	sim.radio(p, "orden_conducir", f"b{i}")
	ev = sim.sacar_eventos()
	assert p.asiento != 0 and p.vehiculo == jeep.id          # la persona pasa a otro asiento
	assert any(e["tipo"] == "radio" and e.get("mensaje") == "conduzco" for e in ev)
	_jugar(sim, 20)
	conductor = sim.soldados.get(jeep.asientos[0].ocupante)
	assert conductor is not None and conductor.es_bot and conductor.id in {b.id for b in bots}
	_jugar(sim, 40)
	d1 = math.hypot(b0["pos"][0] - jeep.pos[0], b0["pos"][1] - jeep.pos[1])
	assert d1 < d0 - 50 or d1 < 40, (d0, d1)
	assert conductor.vehiculo == jeep.id and p.vehiculo == jeep.id


def test_conduce_tu_con_yo_la_persona_vuelve_al_volante():
	sim, ia, p, jeep, otro, bots = _preparar()
	sim.radio(p, "orden_conducir", "alto")
	_jugar(sim, 20)
	conductor = sim.soldados.get(jeep.asientos[0].ocupante)
	assert conductor is not None and conductor.es_bot
	sim.radio(p, "orden_conducir", "yo")
	assert p.asiento == 0 and conductor.vehiculo == jeep.id and conductor.asiento != 0
	ev = _jugar(sim, 10)
	assert not [e for e in ev if e["tipo"] == "vehiculo_salir" and e.get("quien") == conductor.id]


def test_conduce_tu_sin_vehiculo_avisa():
	sim = _sim()
	Comandante(sim, "normal")
	p = sim.añadir_soldado("Persona", "A", False, "asalto")
	p.escuadra = 1
	sim.aparecer(p, "base", "asalto")
	sim.sacar_eventos()
	sim.radio(p, "orden_conducir", "")
	assert any(e["tipo"] == "aviso" and e.get("texto") == "conducir_sin_vehiculo" for e in sim.sacar_eventos())


def test_reagrupaos_manda_mas_que_el_repliegue():
	sim = _sim()
	ia = Comandante(sim, "normal")
	p = sim.añadir_soldado("Persona", "A", False, "asalto")
	p.escuadra = 1
	sim.aparecer(p, "base", "asalto")
	(b,) = _bots(sim, ia, 1, (p.pos[0] + 60, p.pos[1]))
	c = ia.cerebros[b.id]
	c.retirada_hasta = sim.t + 60                 # replegándose por la moral
	sim.radio(p, "orden_reagrupar")
	ia._decidir(b, c)
	assert c.tarea == ("seguir", p.id)


def test_conduce_tu_en_el_bombardero_un_soldado_pilota_y_tu_vas_de_bombardero():
	"""miguelo: «que en los aviones pueda haber copilotos… para dedicarnos solo a disparar»."""
	sim = _sim()
	ia = Comandante(sim, "normal")
	b25 = next(v for v in sim.vehiculos.values() if v.tipo == "b25_mitchell")
	p = _persona_en(sim, b25, 0)
	(b,) = _bots(sim, ia, 1, (b25.pos[0] + 12, b25.pos[1] - 1))
	sim.radio(p, "orden_conducir", "b2")
	assert p.asiento == 1                                      # el puesto del bombardero
	_jugar(sim, 40)
	assert b25.asientos[0].ocupante == b.id and not b25.en_suelo and not b25.destruido
	assert b25.pos[2] - sim.mapa.altura(b25.pos[0], b25.pos[1]) > 50
	assert p.vehiculo == b25.id
