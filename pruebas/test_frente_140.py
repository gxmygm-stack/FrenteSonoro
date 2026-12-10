"""1.4.0: comandante, puntos de reunión, logística, obras, destrucción, clima, campeón, secretos, operaciones y aniversarios."""
import datetime
import math

import pygame

from juego.simulacion.entidades import Entrada


def _sim(mapa_id="valle_del_trigo", modo="conquista", opciones=None, bots=0):
	from juego.ia.bots import Comandante
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion
	m = catalogo.construir(catalogo.ficha(mapa_id))
	sim = Simulacion(m, None, dict({"tickets": 100}, **(opciones or {})), semilla=7)
	if bots:
		ia = Comandante(sim, "normal")
		ia.crear_bots("B", bots)
	sim.poner_modo(modos.crear(modo))
	sim.paso()
	sim.sacar_eventos()
	return sim


def _soldado(sim, equipo="A", clase="asalto", pos=None, humano=True):
	s = sim.añadir_soldado("P" + equipo + str(len(sim.soldados)), equipo, not humano, clase)
	s.escuadra = 1 if humano else 0
	sim.aparecer(s, "base", clase)
	if pos is not None:
		s.pos = [pos[0], pos[1], sim.mapa.suelo(pos[0], pos[1])[0]]
	return s


def _pasos(sim, segundos, recoger=None):
	ev = []
	for _ in range(int(segundos * 30)):
		sim.paso()
		ev += sim.sacar_eventos()
	return ev


def _accion(sim, s, a):
	sim.entrada(s.id, Entrada(acciones=[a]))


def _lejos_de_todos(sim, s, x, y):
	for o in sim.soldados.values():
		if o is not s and o.vivo:
			o.pos = [x + 600 if x < 500 else x - 600, y, o.pos[2]]


# ---------------------------------------------------------------------- mapa y generador
def test_generador_pone_puntos_fijos_y_es_determinista():
	from juego.mundo import catalogo, generador
	f = catalogo.ficha("h_omaha")
	a, b = generador.generar(f), generador.generar(f)
	assert a.obras and a.puestos and a.destructibles and a.secretos
	assert [o["pos"] for o in a.obras] == [o["pos"] for o in b.obras]
	assert any(d["tipo"] == "pared" for d in a.destructibles)
	assert any(s["tipo"] == "lugar" for s in a.secretos) and any(s["tipo"] == "documento" for s in a.secretos)
	assert all(o["tipo"] in ("sacos", "alambrada", "nido", "bunker") for o in a.obras)


def test_pared_rota_cambia_paso_y_vista_y_el_mapa_se_restaura():
	sim = _sim()
	m = sim.mapa
	d = next(x for x in m.destructibles if x["tipo"] == "pared")
	e = next(x for x in m.edificios if x.id == d["edificio"])
	cx, cy = e.centro()
	px, py = d["pos"][0], d["pos"][1]
	fuera = (px + (px - cx) / max(1e-6, math.hypot(px - cx, py - cy)) * 3, py + (py - cy) / max(1e-6, math.hypot(px - cx, py - cy)) * 3)
	dentro = (px - (px - cx) / max(1e-6, math.hypot(px - cx, py - cy)) * 1.0, py - (py - cy) / max(1e-6, math.hypot(px - cx, py - cy)) * 1.0)
	z = e.z + 1.2
	assert not m.vision((fuera[0], fuera[1], z), (dentro[0], dentro[1], z))
	# Una explosión fuerte junto a la pared la abre.
	from juego.simulacion import armas_sim
	armas_sim.explosion(sim, [px, py, e.z + 0.5], 8.0, 10.0, 400.0, None, "explosion_artilleria", {"radio": 8.0})
	ev = _pasos(sim, 1)
	assert any(x["tipo"] == "estructura_rota" and x["id"] == d["id"] for x in ev)
	assert d.get("roto") and (round(px, 2), round(py, 2)) in e.brechas
	assert m.vision((fuera[0], fuera[1], z), (dentro[0], dentro[1], z))
	assert m.cruza_pared(fuera[0], fuera[1], dentro[0], dentro[1], e.z + 0.5) is None
	# La siguiente partida en el mismo mapa (en caché) empieza con la pared entera.
	sim2 = _sim()
	assert sim2.mapa is m and not e.brechas and not any(x.get("roto") for x in m.destructibles)


def test_humo_tapa_la_vista_pero_no_el_sonido():
	from juego.mundo import catalogo
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	m.guardar_original()
	a, b = (300.0, 300.0, 50.0), (360.0, 300.0, 50.0)
	assert m.vision(a, b)
	m.humos.append((330.0, 300.0, 10.0, 1e9))
	assert not m.vision(a, b) and m.vision(a, b, humo=False)
	m.humos.clear()


# ---------------------------------------------------------------------- comandante
def test_comandante_artilleria_y_corte_por_radio():
	sim = _sim(bots=0)
	jefe = _soldado(sim, "A")
	enemigo = _soldado(sim, "B", humano=False)
	_accion(sim, jefe, "cmd_asumir")
	ev = _pasos(sim, 0.2)
	assert any(e["tipo"] == "cmd_jefe" for e in ev)
	sim.frente.mando.recursos["A"] = 300
	enemigo.pos = [jefe.pos[0] + 120, jefe.pos[1], jefe.pos[2]]
	# Petición cortada: le alcanzan durante la locución.
	_accion(sim, jefe, f"cmd:artilleria:{int(enemigo.pos[0])}:{int(enemigo.pos[1])}")
	_pasos(sim, 0.5)
	sim.dañar_soldado(jefe, 5, enemigo, "fusil", enemigo.pos)
	ev = _pasos(sim, 4)
	assert any(e["tipo"] == "cmd_cortado" for e in ev)
	assert sim.frente.mando.recursos["A"] >= 299
	# Petición completa: impactos y silbidos.
	jefe.ultimo_daño = -999
	_accion(sim, jefe, f"cmd:artilleria:{int(enemigo.pos[0])}:{int(enemigo.pos[1])}")
	ev = _pasos(sim, 30)
	assert any(e["tipo"] == "cmd_confirmado" for e in ev)
	assert sum(1 for e in ev if e["tipo"] == "explosion" and e.get("arma") == "explosion_artilleria") >= 5
	assert any(e["tipo"] == "cmd_silbido" for e in ev)
	# Recarga: no se puede repetir enseguida.
	_accion(sim, jefe, "cmd:artilleria:100:100")
	ev = _pasos(sim, 0.3)
	assert any(e["tipo"] == "cmd_aviso" and e["motivo"] == "recarga" for e in ev)


def test_reconocimiento_deja_una_foto_y_marca():
	sim = _sim()
	jefe = _soldado(sim, "A")
	enemigo = _soldado(sim, "B", humano=False)
	enemigo.pos = [jefe.pos[0] + 300, jefe.pos[1] + 300, enemigo.pos[2]]
	sim.frente.mando.recursos["A"] = 300
	_accion(sim, jefe, f"cmd:reconocimiento:{int(enemigo.pos[0])}:{int(enemigo.pos[1])}")
	ev = _pasos(sim, 16)
	foto = next(e["foto"] for e in ev if e["tipo"] == "cmd_foto")
	assert foto["contactos"] and foto["contactos"][0]["tipo"] == "infanteria"
	assert sim.frente.mando.fotos["A"] is not None


def test_bot_comandante_usa_la_radio():
	sim = _sim(bots=6)
	ev = _pasos(sim, 60)
	assert any(e["tipo"] == "cmd_locucion" for e in ev) or any(e["tipo"] in ("cmd_humo", "cmd_avion") for e in ev)


# ---------------------------------------------------------------------- puntos de reunión
def test_punto_de_reunion_oleadas_y_alarma():
	sim = _sim()
	jefe = _soldado(sim, "A")
	enemigo = _soldado(sim, "B", humano=False)
	enemigo.pos = [jefe.pos[0] + 400, jefe.pos[1] + 400, enemigo.pos[2]]
	sim.frente.logistica.t_oleada = 1e9
	_accion(sim, jefe, "reunion")
	ev = _pasos(sim, 0.2)
	assert any(e["tipo"] == "reunion_colocada" for e in ev)
	assert any(p["id"].startswith("reunion") for p in sim.puntos_aparicion("A"))
	# Cae y elige el punto de reunión: espera a la oleada.
	sim.matar(jefe, None, "suicidio")
	jefe.t_muerte = sim.t - 100
	_accion(sim, jefe, "aparecer:reunion1:asalto:")
	ev = _pasos(sim, 0.2)
	assert not jefe.vivo and any(e["tipo"] == "reunion_oleada" for e in ev)
	sim.frente.logistica.t_oleada = sim.t
	_pasos(sim, 0.2)
	r = sim.frente.logistica.reuniones[("A", 1)]
	assert jefe.vivo and math.hypot(jefe.pos[0] - r["pos"][0], jefe.pos[1] - r["pos"][1]) < 20
	# Un enemigo se acerca: el punto se pierde y se avisa.
	enemigo.pos = [r["pos"][0] + 10, r["pos"][1], r["pos"][2]]
	ev = _pasos(sim, 1)
	assert any(e["tipo"] == "reunion_perdida" and e["motivo"] == "enemigos" for e in ev)
	assert not any(p["id"].startswith("reunion") for p in sim.puntos_aparicion("A"))


def test_no_se_coloca_con_enemigos_cerca():
	sim = _sim()
	jefe = _soldado(sim, "A")
	enemigo = _soldado(sim, "B", humano=False)
	enemigo.pos = [jefe.pos[0] + 20, jefe.pos[1], jefe.pos[2]]
	_accion(sim, jefe, "reunion")
	ev = _pasos(sim, 0.2)
	assert any(e["tipo"] == "logistica_aviso" and e["motivo"] == "reunion_enemigos" for e in ev)


# ---------------------------------------------------------------------- obras y camiones
def test_ingeniero_construye_sacos():
	sim = _sim()
	ing = _soldado(sim, "A", "ingeniero")
	lg = sim.frente.logistica
	o = next(o for o in lg.obras if o["tipo"] == "sacos")
	ing.pos = [o["pos"][0] + 1.0, o["pos"][1], sim.mapa.suelo(o["pos"][0] + 1.0, o["pos"][1])[0]]
	_accion(sim, ing, "construir")
	ev = _pasos(sim, 8)
	assert any(e["tipo"] == "obra_empieza" for e in ev) and any(e["tipo"] == "obra_sonido" for e in ev)
	assert any(e["tipo"] == "obra_terminada" for e in ev) and o["hecha"]
	assert any(ob.ident == "obra_" + o["id"] for ob in sim.mapa.obstaculos)


def test_camion_descarga_en_un_puesto_que_sirve_para_aparecer():
	sim = _sim()
	lg = sim.frente.logistica
	assert lg.camiones
	vid = next(iter(lg.camiones))
	v = sim.vehiculos[vid]
	p = lg.puestos[0]
	v.pos = [p["pos"][0] + 5, p["pos"][1], p["pos"][2]]
	v.velocidad = 0.0
	_pasos(sim, 4)
	assert p["suministro"] >= 100 and p["equipo"] == v.equipo
	assert any(x["id"] == "puesto_" + p["id"] for x in sim.puntos_aparicion(v.equipo))


# ---------------------------------------------------------------------- equipo táctico
def test_bengala_revela_y_delata():
	sim = _sim()
	yo = _soldado(sim, "A")
	enemigo = _soldado(sim, "B", humano=False)
	_lejos_de_todos(sim, yo, *yo.pos[:2])
	from juego.mundo import geometria as geo
	dx, dy, _ = geo.direccion(yo.rumbo)
	enemigo.pos = [yo.pos[0] + dx * 80, yo.pos[1] + dy * 80, enemigo.pos[2]]
	_accion(sim, yo, "bengala")
	ev = _pasos(sim, 3)
	assert any(e["tipo"] == "bengala_disparo" for e in ev)
	cont = next(e for e in ev if e["tipo"] == "bengala_contactos")
	assert cont["contactos"]
	assert sim.detectado("A", enemigo.id) and yo.marcado_hasta > sim.t


def test_detector_de_minas():
	from juego.simulacion.entidades import Mina
	sim = _sim()
	ing = _soldado(sim, "A", "ingeniero")
	sim.minas[999] = Mina(999, [ing.pos[0] + 8, ing.pos[1], ing.pos[2]], "B", -1)
	_accion(sim, ing, "detector")
	ev = _pasos(sim, 1.5)
	assert any(e["tipo"] == "detector" and e["activo"] for e in ev)
	assert any(e["tipo"] == "detector_mina" and e["metros"] < 9 for e in ev)


# ---------------------------------------------------------------------- clima
def test_clima_cambiante_con_parte_y_barro():
	sim = _sim(opciones={"clima": "cambiante"})
	cl = sim.frente.clima
	_pasos(sim, 0.1)
	assert cl.dinamico and sim.opciones["clima"] != "cambiante"
	yo = _soldado(sim, "A")
	cl.t_cambio = sim.t + 2
	cl.avisado = False
	ev = _pasos(sim, 3)
	assert any(e["tipo"] == "parte_meteo" and e.get("aviso") for e in ev) or any(e["tipo"] == "clima_cambio" for e in ev)
	cl.barro = 1.0
	sim.opciones["clima"] = "lluvia"
	v = next(v for v in sim.vehiculos.values() if v.categoria == "tierra")
	v.velocidad = 100.0
	_pasos(sim, 0.1)
	assert v.velocidad < float(v.datos.get("velocidad_max", 20))
	_accion(sim, yo, "parte_meteo")
	ev = _pasos(sim, 0.2)
	assert any(e["tipo"] == "parte_meteo" and not e.get("aviso") for e in ev)
	assert sim.factor_oido() < 1.0


# ---------------------------------------------------------------------- campeón y secretos
def test_campeon_de_la_ronda():
	sim = _sim()
	yo = _soldado(sim, "A")
	bot = _soldado(sim, "B", humano=False)
	ev = []
	for _ in range(5):
		v = _soldado(sim, "A", humano=False)
		sim.matar(v, bot, "fusil")
		ev += _pasos(sim, 0.1)
	assert any(e["tipo"] == "campeon" and e["quien"] == bot.id for e in ev)
	sim.matar(bot, yo, "fusil")
	ev = _pasos(sim, 0.1)
	assert any(e["tipo"] == "campeon_abatido" and e["asesino"] == yo.id for e in ev)


def test_secreto_se_anuncia_y_se_guarda(data_temporal):
	from juego.nucleo.config import Config
	from juego.simulacion import metajuego
	sim = _sim("h_omaha")
	yo = _soldado(sim, "A")
	sec = sim.mapa.secretos[0]
	yo.pos = list(sec["pos"])
	ev = _pasos(sim, 1.2)
	e = next(e for e in ev if e["tipo"] == "secreto")
	assert e["nombre"] and e["hallados"] == 1
	cfg = Config()
	assert metajuego.guardar_secreto(cfg, e["mapa"], e["id"]) and not metajuego.guardar_secreto(cfg, e["mapa"], e["id"])
	assert metajuego.secretos_de(cfg, "h_omaha") == 1


def test_aniversarios():
	from juego.mundo import catalogo
	from juego.simulacion import metajuego
	fichas = [f for f in catalogo.fichas() if f.get("historico") and f["id"][:2] in ("h_", "v_")]
	assert all(f.get("aniversario") for f in fichas)
	dia_d = datetime.date(2026, 6, 6)
	primeras = metajuego.ordenar(fichas, dia_d)[:3]
	assert {f["id"] for f in primeras} == {"h_omaha", "h_pointe_du_hoc", "h_sainte_mere"}
	assert metajuego.aniversario(catalogo.ficha("h_omaha"), dia_d) == 82
	assert metajuego.aniversario(catalogo.ficha("h_omaha"), datetime.date(2026, 12, 10)) is None


# ---------------------------------------------------------------------- operaciones
def test_operaciones_usan_los_43_mapas_y_tienen_continuidad():
	from juego.mundo import catalogo
	from juego.simulacion import operaciones
	ops = operaciones.listar()
	assert len(ops) >= 15
	usados = {f["mapa"] for o in ops for f in o["fases"]}
	historicos = {f["id"] for f in catalogo.fichas() if f.get("historico") and f["id"][:2] in ("h_", "v_")}
	assert historicos <= usados
	assert all(2 <= len(o["fases"]) <= 4 for o in ops)
	op = operaciones.operacion("frontera_alemana")
	est = operaciones.nuevo_estado(op, "A")
	prep = operaciones.preparar_fase(est)
	assert prep["ficha"]["id"] == "h_hurtgen" and prep["equipo"] == "A" and "Día 1" in prep["texto"]
	r = operaciones.registrar(est, {"ganador": "A", "tickets": {"A": 40, "B": 0}, "vehiculos_perdidos": {"A": 4, "B": 1}, "bajas": {}})
	assert not r["terminada"] and est["fase"] == 1 and est["dia"] == 2
	assert est["quitar"]["A"] == 2 and est["tickets"]["A"] > est["tickets"]["B"]
	prep = operaciones.preparar_fase(est)
	# En Bastogne los aliados son el segundo equipo del mapa: todo se pasa a los equipos del mapa.
	assert prep["invertir"] and prep["equipo"] == "B" and prep["quitar"]["B"] == 2 and "blindados menos" in prep["texto"]
	r = operaciones.registrar(est, {"ganador": "A", "tickets": {"A": 50, "B": 10}, "vehiculos_perdidos": {}, "bajas": {}})
	assert est["batallones"] == 2 and est["fase"] == 1                      # en el mapa ganó A (el Eje): los aliados pierden un batallón
	for _ in range(2):
		r = operaciones.registrar(est, {"ganador": "A", "tickets": {}, "vehiculos_perdidos": {}, "bajas": {}})
	assert r["terminada"] and r["ganador"] == "B"


def test_aplicar_operacion_y_refuerzo():
	from juego.simulacion import operaciones
	sim = _sim("h_bastogne")
	antes = sum(1 for v in sim.vehiculos.values() if v.equipo == "A")
	operaciones.aplicar(sim, {"tickets": {"A": 120, "B": 80}, "quitar": {"A": 1, "B": 0},
							  "refuerzos": {"B": {"tipo": "b52", "nombre": "B-52", "llegada_s": 1}}})
	assert sim.tickets == {"A": 120, "B": 80}
	assert sum(1 for v in sim.vehiculos.values() if v.equipo == "A") <= antes
	_soldado(sim, "A")
	sim.t = 61
	sim.tickets = {"A": 100, "B": 10}
	ev = _pasos(sim, 10)
	assert any(e["tipo"] == "refuerzo_llega" and e["equipo"] == "B" for e in ev)
	assert any(e["tipo"] == "explosion" and e.get("arma") == "explosion_bomba" for e in ev)


# ---------------------------------------------------------------------- interfaz
def _tecla(app, k, mod=0):
	app.paso(1 / 30, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode="", scancode=0),
					  pygame.event.Event(pygame.KEYUP, key=k, mod=mod, unicode="", scancode=0)])


def test_radio_del_comandante_en_la_partida(app_robot):
	from juego.interfaz import partida
	from juego.interfaz.menus import Menu
	from juego.interfaz.pantallas_operaciones import MenuComandante, MenuObjetivo
	from juego.mundo import catalogo
	app = app_robot
	app.pila.append(Menu(app, "base", []))
	j = partida.iniciar_local(app, catalogo.ficha("valle_del_trigo"), "conquista", bots=2, peloton=0)
	j.aparecer("base", "asalto")
	for _ in range(20):
		app.paso(1 / 30, [])
	assert j.f.sim.frente.mando.jefe["A"] == j.jid
	_tecla(app, pygame.K_r, pygame.KMOD_CTRL)
	for _ in range(5):
		app.paso(1 / 30, [])
	assert isinstance(app.pila[-1], MenuComandante)
	_tecla(app, pygame.K_RETURN)                       # artillería
	assert isinstance(app.pila[-1], MenuObjetivo)
	_tecla(app, pygame.K_RETURN)                       # la primera bandera
	assert app.pila[-1] is j
	for _ in range(10):
		app.paso(1 / 30, [])
	assert any("radio" in t.lower() or "Recibido" in t or "puntos de mando" in t for t in app.voz.registro[-6:])
	n = len(app.voz.registro)
	_tecla(app, pygame.K_h, pygame.KMOD_CTRL)          # parte
	for _ in range(5):
		app.paso(1 / 30, [])
	assert any("Tiempo" in t for t in app.voz.registro[n:])


def test_menu_de_operaciones_y_opciones(app_robot):
	from juego.interfaz.pantallas_operaciones import MenuFase, MenuOperaciones, opciones_frente
	app = app_robot
	m = MenuOperaciones(app)
	assert len(m.opciones) >= 6
	ops = opciones_frente(app)
	assert all(o.ayuda for o in ops)
	from juego.simulacion import operaciones
	est = operaciones.nuevo_estado(operaciones.operacion("overlord"), "A")
	f = MenuFase(app, est)
	assert "Día 1" in f.intro


# ---------------------------------------------------------------------- 1.4.0 (segunda parte): bots logistas y jefes de escuadra
def _sim_bots(equipos=("A",), n=8, segundos=0):
	from juego.ia.bots import Comandante
	sim = _sim()
	ia = Comandante(sim, "normal")
	for eq in equipos:
		ia.crear_bots(eq, n)
	return sim


def test_bots_llevan_el_camion_al_puesto_y_lo_escoltan():
	sim = _sim_bots(("A",), 8)
	lg = sim.frente.logistica
	vid = next(v for v, _ in lg.camiones.items() if sim.vehiculos[v].equipo == "A")
	conductores, escoltas = set(), set()
	for _ in range(30 * 150):
		sim.paso()
		sim.sacar_eventos()
		v = sim.vehiculos[vid]
		if v.asientos[0].ocupante is not None:
			conductores.add(v.asientos[0].ocupante)
		if any(p["equipo"] == "A" and p["suministro"] >= 400 for p in lg.puestos):
			break
	assert conductores and all(sim.soldados[c].es_bot for c in conductores)
	assert any(p["equipo"] == "A" and p["suministro"] >= 400 for p in lg.puestos)
	assert any(x["id"].startswith("puesto_") for x in sim.puntos_aparicion("A"))
	# Escolta: los bots libres cerca del camión con conductor bot lo siguen.
	v = sim.vehiculos[vid]
	conductor = sim.soldados.get(v.asientos[0].ocupante) if v.asientos[0].ocupante is not None else None
	if conductor is None:
		conductor = next(b for b in sim.soldados.values() if b.es_bot and b.vivo and b.vehiculo is None)
		sim._subir(conductor, v, 0)
	libres = [b for b in sim.soldados.values() if b.es_bot and b.vivo and b.vehiculo is None and b.orden is None]
	for b in libres[:2]:
		b.pos = [v.pos[0] + 6, v.pos[1], v.pos[2]]
	lg._asignar_conductores()
	escoltas = [b for b in sim.soldados.values() if b.orden and b.orden.get("escolta") == vid]
	assert escoltas and all(b.orden["tipo"] == "seguidme" and b.orden["de"] == conductor.id for b in escoltas)


def test_destino_del_camion_es_fijo_hasta_vaciarlo():
	sim = _sim_bots(("A",), 2)
	lg = sim.frente.logistica
	vid = next(v for v in lg.camiones if sim.vehiculos[v].equipo == "A")
	v = sim.vehiculos[vid]
	bot = next(b for b in sim.soldados.values() if b.es_bot and b.equipo == "A")
	d1 = lg.destino_camion(bot, v)
	p = next(x for x in lg.puestos if x["id"] == lg.objetivo_camion[vid])
	p["suministro"] = 500                                   # ya no es el más necesitado, pero sigue siendo su destino
	assert lg.destino_camion(bot, v)[:2] == d1[:2]
	lg.camiones[vid] = 0
	base = sim.mapa.bases["A"]["pos"]
	assert lg.destino_camion(bot, v)[:2] == (base[0], base[1])


def test_jefes_bot_ponen_y_reponen_su_punto_de_reunion():
	sim = _sim_bots(("A",), 8)
	lg = sim.frente.logistica
	lg.cr = dict(lg.cr, enfriamiento_s=5)
	puesto = None
	for _ in range(30 * 240):              # margen: la IA tiene algo de azar
		sim.paso()
		sim.sacar_eventos()
		if lg.reuniones:
			puesto = dict(next(iter(lg.reuniones.items()))[1])
			break
	assert puesto is not None and puesto["equipo"] == "A"
	clave = (puesto["equipo"], puesto["escuadra"])
	# Lo pierde (un enemigo llega a su lado) y lo vuelve a poner más tarde.
	enemigo = _soldado(sim, "B", humano=False)
	enemigo.pos = [puesto["pos"][0] + 5, puesto["pos"][1], puesto["pos"][2]]
	_pasos(sim, 1)
	assert clave not in lg.reuniones
	enemigo.pos = [5.0, 5.0, sim.mapa.altura(5, 5)]
	sim.matar(enemigo, None, "suicidio")
	enemigo.no_reaparece = True
	for _ in range(30 * 240):              # margen: la IA tiene algo de azar
		sim.paso()
		sim.sacar_eventos()
		if clave in lg.reuniones:
			break
	assert clave in lg.reuniones


def test_eventos_json_conserva_los_valores_del_frente():
	from juego.simulacion.frente import ajustes, _CACHE
	_CACHE.clear()
	e = ajustes("eventos")
	assert e["campeon"]["racha"] == 5 and e["campeon"]["recompensa"] == 5 and e["campeon"]["anunciar_cada"] == 3
	assert e["secretos"] == {"radio_documento": 3.0, "radio_lugar": 10.0, "puntos": 3}
	assert e["aniversarios"] == {"dias_antes": 0, "dias_despues": 0}


def test_recorrer_pantallas_copia_las_operaciones():
	import importlib.util
	from pathlib import Path
	ruta = Path(__file__).resolve().parent.parent / "herramientas" / "recorrer_pantallas.py"
	assert '"operaciones"' in ruta.read_text(encoding="utf-8")
