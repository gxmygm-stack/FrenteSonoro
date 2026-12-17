"""1.4.11 (foro, tyrion-lannister): opción «Los enemigos buscan a los mandos». El enemigo prefiere a los jefes de
escuadra (las personas siempre mandan la suya) y, cuanto más rango tiene la persona por su experiencia, más la busca.
Sin la opción, nada cambia."""
from juego.ia.bots import Comandante


def _sim(buscan):
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	return Simulacion(m, modos.crear("conquista"), {"tickets": 100, "buscan_mandos": buscan}, semilla=3)


def test_los_jefes_y_el_rango_atraen_al_enemigo():
	sim = _sim(True)
	com = Comandante(sim)
	bots = com.crear_bots("B", 8)
	jefes = [b for b in bots if b.__dict__.get("jefe_escuadra")]
	assert len(jefes) == 2                                   # uno por cada escuadra de cuatro
	raso = next(b for b in bots if not b.__dict__.get("jefe_escuadra"))
	assert com.prioridad_mando(raso) == 0.0
	assert com.prioridad_mando(jefes[0]) == 30.0
	persona = sim.añadir_soldado("Héctor", "A", False, "asalto")
	assert com.prioridad_mando(persona) == 30.0
	persona.__dict__["rango"] = 7                            # capitán
	assert com.prioridad_mando(persona) == 30.0 + 56.0


def test_sin_la_opcion_no_cambia_nada():
	sim = _sim(False)
	com = Comandante(sim)
	bots = com.crear_bots("B", 8)
	persona = sim.añadir_soldado("Héctor", "A", False, "asalto")
	persona.__dict__["rango"] = 8
	assert all(com.prioridad_mando(o) == 0.0 for o in bots + [persona])
