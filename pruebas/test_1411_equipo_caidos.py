"""1.4.11 (GitHub, issue 19 de MichalBrajer123): el equipo que deja un caído no sonaba, no salía en el radar ni en la
baliza y desaparecía a los 45 segundos. Ahora suena cada pocos segundos a menos de 25 metros, el radar lo dice, la baliza
puede llevar a él y se queda dos minutos y medio en el suelo."""
import re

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


def _kit_junto_a(j, dx):
	from juego.simulacion.entidades import Kit
	sim = j.f.sim
	s = sim.soldados[j.jid]
	kit = Kit(sim.nuevo_id(), "medico", [s.pos[0] + dx, s.pos[1], s.pos[2]], sim.t)
	sim.kits[kit.id] = kit
	return kit


def test_el_equipo_de_un_caido_suena_sale_en_el_radar_y_en_la_baliza(app_robot):
	from juego.interfaz.pantallas_partida import MenuBaliza
	app = app_robot
	j = _partida(app)
	kit = _kit_junto_a(j, 12)
	sonidos = []
	original = j.audio.sonar
	j.audio.sonar = lambda clave, pos=None, *a, **k: (sonidos.append((clave, pos)), original(clave, pos, *a, **k))[1]
	for _ in range(30 * 7):
		app.paso(1 / 30, [])
	cerca = [pos for c, pos in sonidos if c == "equipo_caido" and pos and abs(pos[0] - kit.pos[0]) < 0.5]
	assert len(cerca) >= 2, sonidos[-10:]

	app.voz.historial.clear()
	j._radar()
	dichos = " ".join(str(t) for t in list(app.voz.historial) + [c[2] for c in app.voz.cola])
	assert re.search(r"Equipo de un caído [^.]*metros", dichos), dichos

	m = MenuBaliza(app, j)
	textos = [str(o.texto() if callable(o.texto) else o.texto) for o in m.opciones]
	i = next((n for n, t in enumerate(textos) if t.startswith("Equipo de un caído")), None)
	assert i is not None, textos
	m.opciones[i].accion()
	assert j.baliza is not None and abs(j.baliza.destino[0] - kit.pos[0]) < 0.5
	j.salir_partida()


def test_el_equipo_lejano_calla_y_dura_dos_minutos_y_medio(app_robot):
	from juego.simulacion.simulacion import KIT_DURACION
	app = app_robot
	j = _partida(app)
	sim = j.f.sim
	kit = _kit_junto_a(j, 45)                    # a 45 m: no suena, pero llega al cliente para la baliza
	sonidos = []
	original = j.audio.sonar
	j.audio.sonar = lambda clave, pos=None, *a, **k: (sonidos.append((clave, pos)), original(clave, pos, *a, **k))[1]
	for _ in range(30 * 5):
		app.paso(1 / 30, [])
	assert not [p for c, p in sonidos if c == "equipo_caido" and p and abs(p[0] - kit.pos[0]) < 0.5]
	assert any(k["id"] == kit.id for k in j.estado.get("kits", []))
	assert KIT_DURACION >= 120
	kit.t = sim.t - 100                          # con los 45 s de antes ya habría desaparecido
	for _ in range(30 * 2):
		app.paso(1 / 30, [])
	assert kit.id in sim.kits
	kit.t = sim.t - KIT_DURACION - 1
	for _ in range(30 * 2):
		app.paso(1 / 30, [])
	assert kit.id not in sim.kits
	j.salir_partida()
