"""Pruebas de la 1.4.0: la IA usa toda la doctrina de data/datos/ia.json (juego/ia/doctrina.py).

Cada prueba prepara una situación pequeña y comprueba un comportamiento: oleadas, fuego y movimiento, golpe y retirada,
iniciativa, trampas, artillería con observador y distancia de seguridad (agarrarse al cinturón), defensa en
profundidad y contraataque, francotirador apostado, infiltración, zapadores, disciplina de fuego, fuego por sorpresa,
cebo, antiaéreo ligero, apoyo de helicóptero, coraje ante la supresión, retardo de radio, reglas de justicia, proporción
de bots, recarga, y lo del pelotón de la persona (postura del líder, cono libre, letalidad)."""
import json
import math
import re
from pathlib import Path

from juego.ia.bots import Comandante
from juego.mundo import catalogo
from juego.simulacion import datos, modos
from juego.simulacion.entidades import Entrada, Objetivo
from juego.simulacion.simulacion import PASO, Simulacion

RAIZ = Path(__file__).resolve().parent.parent


def _sim(naciones=None, hora="dia", modo="conquista", mapa="valle_del_trigo"):
	f = dict(catalogo.ficha(mapa))
	if naciones:
		from juego.interfaz.partida import poner_naciones
		f = poner_naciones(f, naciones)
	sim = Simulacion(catalogo.construir(f), None, {"tickets": 200, "hora": hora, "heridas": True}, semilla=3)
	sim.poner_modo(modos.crear(modo))
	return sim


def _bot(sim, ia, equipo, clase="asalto", pos=None, escuadra=None):
	b = ia.crear_bots(equipo, 1)[0]
	sim.aparecer(b, "base", clase)
	if pos is not None:
		b.pos = [pos[0], pos[1], sim.mapa.suelo(pos[0], pos[1])[0]]
	if escuadra is not None:
		b.escuadra = escuadra
	return b, ia.cerebros[b.id]


def _persona(sim, equipo="A", clase="asalto", pos=None):
	p = sim.añadir_soldado("Persona", equipo, False, clase)
	p.escuadra = 1
	sim.aparecer(p, "base", clase)
	p.t_aparicion = -100.0
	if pos is not None:
		p.pos = [pos[0], pos[1], sim.mapa.suelo(pos[0], pos[1])[0]]
	return p


def _centro(sim):
	T = sim.mapa.tamano
	for r in range(0, 400, 10):
		for k in range(16):
			x, y = T / 2 + math.cos(k) * r, T / 2 + math.sin(k) * r
			if sim.mapa.dentro_mapa(x, y, 20) and not sim.mapa.es_agua(x, y) and sim.mapa.edificio_en(x, y) is None:
				return x, y
	return T / 2, T / 2


def _eventos(sim, tipo):
	return [e for e in sim.sacar_eventos() if e["tipo"] == tipo]


# ---------------------------------------------------------------------- ninguna clave sin leer
def test_todas_las_claves_de_doctrina_se_leen_en_el_codigo():
	"""Cada clave de la doctrina, de la dificultad, de la justicia y de la conducta de los compañeros que sale en ia.json
	la lee algún código del juego (no hay ajustes que no hagan nada)."""
	ia = json.loads((RAIZ / "data" / "datos" / "ia.json").read_text(encoding="utf-8"))
	claves = set()
	for d in ia["doctrina"].values():
		claves |= set(d)
	claves |= set(ia["dificultad"]["regular"])
	claves |= set(ia["justicia"])
	def todas(d):
		for k, v in d.items():
			if not k.startswith("_"):
				yield k
				if isinstance(v, dict):
					yield from todas(v)
	claves |= set(todas(ia["peloton"]["compañeros"]))   # también reanimación, avisos e iniciativa
	codigo = ""
	for carpeta in ("juego",):
		for f in (RAIZ / carpeta).rglob("*.py"):
			codigo += f.read_text(encoding="utf-8")
	sin_uso = sorted(k for k in claves if not re.search(r"[\"']" + re.escape(k) + r"[\"']", codigo))
	assert not sin_uso, f"Claves de ia.json que no lee nadie: {sin_uso}"


# ---------------------------------------------------------------------- oleadas
def test_oleadas_sovieticas_salen_juntas_y_cargan():
	sim = _sim({"A": "alemania", "B": "urss"})
	ia = Comandante(sim, "normal")
	_persona(sim, "A")
	bots = ia.crear_bots("B", 4)
	for i in range(int(3 / PASO)):
		sim.paso(PASO)
	assert all(b.vivo for b in bots)                  # la primera vez salen sin esperar
	for b in bots:
		sim.matar(b, None, "explosion_artilleria")
	ia.doctrina.prox_oleada["B"] = sim.t + 30.0       # la próxima oleada, dentro de 30 segundos
	sim.sacar_eventos()
	for _ in range(int(20 / PASO)):
		sim.paso(PASO)
	assert not any(b.vivo for b in bots)              # a los 20 segundos todavía esperan (sin oleadas ya habrían vuelto)
	cargas = []
	for _ in range(int(15 / PASO)):
		sim.paso(PASO)
		cargas += [e for e in sim.sacar_eventos() if e["tipo"] == "carga" and e.get("oleada")]
	assert all(b.vivo for b in bots)
	tiempos = [b.t_aparicion for b in bots]
	assert max(tiempos) - min(tiempos) <= 3.5          # todos juntos
	assert len(cargas) == 1                            # un grito de carga por oleada: se oye llegar
	assert all(ia.cerebros[b.id].oleada_hasta > sim.t for b in bots)
	c = ia.cerebros[bots[0].id]
	assert ia.doctrina.sin_cobertura(bots[0], c)       # la oleada no se para a cubrirse


# ---------------------------------------------------------------------- fuego y movimiento
def test_fuego_y_movimiento_se_turnan_y_el_que_avanza_no_dispara():
	sim = _sim({"A": "reino_unido", "B": "alemania"})
	ia = Comandante(sim, "elite")
	x, y = _centro(sim)
	p = ia.perfil("A")
	p["fuego_y_movimiento"] = 1.0
	p["coordinacion"] = 1.0
	enemigo, _ = _bot(sim, ia, "B", pos=(x + 80, y))
	escuadra = [_bot(sim, ia, "A", pos=(x - 3 * i, y), escuadra=5) for i in range(4)]
	for s, c in escuadra:
		c.enemigo, c.t_visto, c.ultima_pos, c.t_ultima = enemigo.id, sim.t, list(enemigo.pos), sim.t
	d = ia.doctrina
	d._lideres()
	d._escuadras()
	st = d.escuadras[("A", 5)]
	assert st["fym"]
	papeles = [d.papel_fym(s, c) for s, c in escuadra]
	assert papeles.count("mueve") == 2 and papeles.count("fuego") == 2
	s_m, c_m = next((s, c) for s, c in escuadra if d.papel_fym(s, c) == "mueve")
	assert d.retener_fuego(s_m, c_m, enemigo, 80)       # una pierna en el suelo: el que se mueve no dispara
	s_m.rumbo = 90.0                                     # mirando al enemigo, que está al este
	import juego.ia.tactica as tactica
	original = tactica.puntos_cobertura
	tactica.puntos_cobertura = lambda *a, **k: None     # sin coberturas: el salto va recto 12 metros hacia él
	try:
		e = Entrada()
		d.combate(s_m, c_m, e, list(enemigo.pecho), None, 80.0, None, PASO)
	finally:
		tactica.puntos_cobertura = original
	assert e.adelante > 0.9 and e.correr                # y avanza hacia el enemigo a la carrera
	s_f, c_f = next((s, c) for s, c in escuadra if d.papel_fym(s, c) == "fuego")
	assert not d.retener_fuego(s_f, c_f, enemigo, 80)
	sim.sacar_eventos()
	st["t_fase"] = sim.t - 10
	d._escuadras()
	assert d.papel_fym(s_m, c_m) == "fuego"             # cambian los papeles
	assert any(e["tipo"] == "bot_grita" and e["clave"] == "grito_vamos" for e in sim.sacar_eventos())


def test_la_coordinacion_del_nivel_influye_en_fuego_y_movimiento():
	activos = {}
	for nivel in ("facil", "elite"):
		sim = _sim({"A": "reino_unido", "B": "alemania"})
		ia = Comandante(sim, nivel)
		x, y = _centro(sim)
		enemigo, _ = _bot(sim, ia, "B", pos=(x + 80, y))
		n = 0
		for k in range(60):
			escuadra = [_bot(sim, ia, "A", pos=(x - 3 * i, y), escuadra=20 + k) for i in range(2)]
			for s, c in escuadra:
				c.enemigo, c.t_visto = enemigo.id, sim.t
		ia.doctrina._lideres()
		ia.doctrina._escuadras()
		n = sum(1 for k, st in ia.doctrina.escuadras.items() if k[0] == "A" and st["fym"])
		activos[nivel] = n
	assert activos["elite"] > activos["facil"]


# ---------------------------------------------------------------------- golpe y retirada, iniciativa, túneles
def test_viet_cong_golpea_y_se_retira_a_un_tunel():
	sim = _sim({"A": "eeuu_vietnam", "B": "viet_cong"})
	ia = Comandante(sim, "normal")
	assert sim.tuneles
	t = next(t for t in sim.tuneles if t["equipo"] == "B")
	x, y = t["pos"][0] + 60, t["pos"][1]
	enemigo, _ = _bot(sim, ia, "A", pos=(x + 40, y))
	escuadra = [_bot(sim, ia, "B", pos=(x, y + 3 * i), escuadra=7) for i in range(3)]
	d = ia.doctrina
	for s, c in escuadra:
		c.enemigo, c.t_visto, c.ultima_pos, c.t_ultima = enemigo.id, sim.t, list(enemigo.pos), sim.t
		c.t_disparo = sim.t                          # ellos abrieron fuego: no hay ruptura por iniciativa
	d._lideres()
	d._escuadras()
	assert d.escuadras[("B", 7)]["t_contacto"] is not None
	golpe = float(ia.perfil("B")["golpe_y_retirada_s"])
	sim.t += golpe + 1
	for s, c in escuadra:
		c.t_visto = sim.t
	sim.sacar_eventos()
	d._escuadras()
	s, c = escuadra[0]
	assert c.retirada_hasta > sim.t and c.motivo_retirada == "tiempo"
	assert math.hypot(c.dest_retirada[0] - t["pos"][0], c.dest_retirada[1] - t["pos"][1]) < 1   # al túnel
	assert any(e["tipo"] == "retirada" for e in sim.sacar_eventos())    # se grita: se oye que se van


def test_viet_cong_se_retira_al_perder_la_quinta_parte_de_la_escuadra():
	sim = _sim({"A": "eeuu_vietnam", "B": "viet_cong"})
	ia = Comandante(sim, "normal")
	x, y = _centro(sim)
	enemigo, _ = _bot(sim, ia, "A", pos=(x + 40, y))
	escuadra = [_bot(sim, ia, "B", pos=(x, y + 3 * i), escuadra=7) for i in range(4)]
	d = ia.doctrina
	for s, c in escuadra:
		c.enemigo, c.t_visto, c.t_disparo = enemigo.id, sim.t, sim.t
	d._lideres()
	d._escuadras()
	sim.matar(escuadra[0][0], enemigo, "fusil")
	d._escuadras()
	assert all(c.retirada_hasta > sim.t and c.motivo_retirada == "bajas" for s, c in escuadra[1:])


def test_iniciativa_rompe_el_contacto_si_les_atacan_primero():
	sim = _sim({"A": "eeuu_vietnam", "B": "viet_cong"})
	ia = Comandante(sim, "normal")
	x, y = _centro(sim)
	enemigo, _ = _bot(sim, ia, "A", pos=(x + 60, y))
	escuadra = [_bot(sim, ia, "B", pos=(x, y + 3 * i), escuadra=8) for i in range(3)]
	d = ia.doctrina
	for s, c in escuadra:
		c.enemigo, c.t_visto = enemigo.id, sim.t
	d._lideres()
	d._escuadras()
	sim.t += 1.0
	escuadra[1][0].ultimo_daño = sim.t                 # les disparan antes de que ellos abran fuego
	d.rng.random = lambda: 0.0
	d._escuadras()
	assert all(c.retirada_hasta > sim.t and c.motivo_retirada == "iniciativa" for s, c in escuadra)


def test_recuperar_caidos_van_a_por_el_herido_al_retirarse():
	sim = _sim({"A": "eeuu_vietnam", "B": "viet_cong"})
	ia = Comandante(sim, "normal")
	x, y = _centro(sim)
	enemigo, _ = _bot(sim, ia, "A", pos=(x + 60, y))
	escuadra = [_bot(sim, ia, "B", pos=(x, y + 3 * i), escuadra=9) for i in range(3)]
	herido = escuadra[2][0]
	herido.incapacitado_hasta = sim.t + 60
	d = ia.doctrina
	for s, c in escuadra[:2]:
		c.enemigo, c.t_visto, c.t_disparo = enemigo.id, sim.t, sim.t
	d._lideres()
	d._escuadras()
	sim.t += float(ia.perfil("B")["golpe_y_retirada_s"]) + 1
	for s, c in escuadra[:2]:
		c.t_visto = sim.t
	d._escuadras()
	assert any(getattr(c, "recoger", None) == herido.id for s, c in escuadra[:2])


# ---------------------------------------------------------------------- trampas
def test_viet_cong_pone_trampas_de_estacas_en_los_accesos():
	sim = _sim({"A": "eeuu_vietnam", "B": "viet_cong"})
	ia = Comandante(sim, "normal")
	b = sim.banderas[0]
	b["dueño"] = "B"
	s, c = _bot(sim, ia, "B", pos=(b["pos"][0] + 5, b["pos"][1]))
	d = ia.doctrina
	d.al_aparecer(s, c)
	d.rng.random = lambda: 0.0
	assert d.decidir(s, c) and c.tarea[0] == "trampa"
	destino = c.destino
	assert 10 < math.hypot(destino[0] - b["pos"][0], destino[1] - b["pos"][1]) < 60
	s.pos = [destino[0], destino[1], sim.mapa.suelo(destino[0], destino[1])[0]]
	d.decidir(s, c)
	minas = [m for m in sim.minas.values() if m.equipo == "B"]
	assert len(minas) == 1 and minas[0].arma == "punji"
	assert datos.arma("punji").get("sin_explosion")      # justicia: hiere sin matar con la vida llena
	# Un tope por equipo: 2 + 6 × trampas.
	tope = int(round(2 + 6 * float(ia.perfil("B")["trampas"])))
	for i in range(tope + 3):
		c.t_trampa = 0
		c.tarea = None
		if d.decidir(s, c) and c.tarea and c.tarea[0] == "trampa":
			s.pos = [c.destino[0], c.destino[1], s.pos[2]]
			d.decidir(s, c)
	assert len([m for m in sim.minas.values() if m.equipo == "B"]) <= tope


def test_otros_ejercitos_no_ponen_trampas():
	sim = _sim({"A": "eeuu", "B": "alemania"})
	ia = Comandante(sim, "normal")
	b = sim.banderas[0]
	b["dueño"] = "B"
	s, c = _bot(sim, ia, "B", pos=(b["pos"][0] + 5, b["pos"][1]))
	ia.doctrina.rng.random = lambda: 0.0
	assert not ia.doctrina._trampas(s, c, ia.perfil("B"))


# ---------------------------------------------------------------------- artillería y agarrarse al cinturón
def _escena_artilleria(nivel="normal"):
	sim = _sim({"A": "eeuu_vietnam", "B": "viet_cong"})
	ia = Comandante(sim, nivel)
	x, y = _centro(sim)
	grupo = [_bot(sim, ia, "B", pos=(x + 200 + 4 * i, y))[0] for i in range(3)]
	obs, _ = _bot(sim, ia, "A", "reconocimiento", pos=(x, y))
	d = ia.doctrina
	for g in grupo:
		sim.detectados["A"][g.id] = sim.t + 30
		d.vistos["A"][g.id] = sim.t - 30
	m = sim.frente.mando
	m.recursos["A"] = 300
	sim.visible_para = lambda a, b: True
	d.rng.random = lambda: 0.0
	return sim, ia, d, m, grupo, obs


def test_un_observador_pide_artilleria_con_error_y_retardo():
	sim, ia, d, m, grupo, obs = _escena_artilleria("normal")
	d._artilleria("A")
	assert d.peticiones_artilleria == 1 and len(m.peticiones) == 1
	pt = m.peticiones[0]
	p = ia.perfil("A")
	h = m.habs("A")[pt["hab"]]
	assert pt["retraso_extra"] == max(0.0, float(p["artilleria_retardo_s"]) * float(p["artilleria_retardo_mult"]) - float(h["retraso"]))
	err = math.hypot(pt["x"] - grupo[0].pos[0], pt["y"] - grupo[0].pos[1])
	assert err >= float(p["artilleria_error_m"]) * 0.5 - 1       # nunca precisa a la primera
	assert pt["sid"] == obs.id
	# Al confirmarse, el silbido de cada proyectil llega con «silbido_artilleria_s» de antelación como poco.
	sim.t = pt["fin"]
	m._confirmar(pt, obs)
	silbidos = sorted(e["t"] for e in m.efectos if e["tipo"] == "silbido")
	impactos = sorted(e["t"] for e in m.efectos if e["tipo"] == "impacto")
	just = datos.ia()["justicia"]["silbido_artilleria_s"]
	assert abs((impactos[0] - silbidos[0]) - just) < 1e-6
	assert impactos[0] - sim.t >= float(p["artilleria_retardo_s"]) * float(p["artilleria_retardo_mult"]) - 0.01


def test_agarrarse_al_cinturon_bloquea_la_artilleria():
	sim, ia, d, m, grupo, obs = _escena_artilleria()
	pegado, _ = _bot(sim, ia, "A", pos=(grupo[0].pos[0] - 30, grupo[0].pos[1]))
	d._artilleria("A")
	assert not m.peticiones                             # hay un propio a menos de la distancia de seguridad
	sim.soldados.pop(pegado.id)
	ia.cerebros.pop(pegado.id)
	d._artilleria("A")
	assert m.peticiones


def test_la_dificultad_cambia_el_error_y_el_retardo_de_la_artilleria():
	extra = {}
	for nivel in ("facil", "elite"):
		sim, ia, d, m, grupo, obs = _escena_artilleria(nivel)
		d._artilleria("A")
		extra[nivel] = m.peticiones[0]["retraso_extra"]
	assert extra["facil"] > extra["elite"]


def test_el_viet_cong_se_pega_al_enemigo_que_tiene_artilleria():
	sim = _sim({"A": "eeuu_vietnam", "B": "viet_cong"})
	ia = Comandante(sim, "normal")
	x, y = _centro(sim)
	enemigo, _ = _bot(sim, ia, "A", pos=(x + 70, y))
	s, c = _bot(sim, ia, "B", pos=(x, y))
	c.enemigo, c.t_visto = enemigo.id, sim.t
	s.rumbo = 90.0                                     # mirando hacia el enemigo (al este)
	d = ia.doctrina
	assert d._apoyo_de_fuego("A")
	assert d.retener_fuego(s, c, enemigo, 70)            # primero pegarse, luego disparar
	e = Entrada()
	d.combate(s, c, e, list(enemigo.pecho), None, 70.0, None, PASO)
	assert e.adelante > 0.5
	assert not d.retener_fuego(s, c, enemigo, 25)


# ---------------------------------------------------------------------- defensa en profundidad y contraataque
def test_segunda_linea_detras_de_la_bandera_y_contraataque_aleman():
	sim = _sim({"A": "alemania", "B": "eeuu"})
	ia = Comandante(sim, "normal")
	for b in sim.banderas:
		b["dueño"] = "B"
	sim.banderas[0]["dueño"] = "A"
	sim.banderas[1]["dueño"] = "A"
	s, c = _bot(sim, ia, "A")
	d = ia.doctrina
	d.al_aparecer(s, c)
	c.rol = "profundidad"
	assert d.decidir(s, c) and c.tarea[0] == "profundidad"
	(px, py), (ax, ay), base = d._frente("A")
	assert math.hypot(c.puesto[0] - ax, c.puesto[1] - ay) > math.hypot(px - ax, py - ay)    # por detrás de la primera línea
	# La primera línea cae: contraataque.
	d._banderas()
	perdida = next(i for i, b in enumerate(sim.banderas) if b["dueño"] == "A" and (b["pos"][0], b["pos"][1]) == (px, py))
	sim.banderas[perdida]["dueño"] = "B"
	d._banderas()
	assert d.perdidas[perdida][0] == "A"
	cerca, cc = _bot(sim, ia, "A", pos=(px + 40, py))
	bonos = [d.bonus_bandera(o, perdida) for o in [cerca] + [_bot(sim, ia, "A", pos=(px + 40, py + i))[0] for i in range(20)]]
	assert sum(1 for b in bonos if b > 0) >= 8          # contraataque 0,7: la mayoría acude
	assert ia._bandera_deseada(cerca) is not None


# ---------------------------------------------------------------------- francotirador apostado
def test_francotirador_japones_en_un_arbol_espera_a_tener_cerca_al_enemigo():
	sim = _sim(mapa="h_guadalcanal")                     # selva: marines contra japoneses
	ia = Comandante(sim, "normal")
	s, c = _bot(sim, ia, "B", "reconocimiento")
	d = ia.doctrina
	d.al_aparecer(s, c)
	assert c.rol == "francotirador"
	assert d.decidir(s, c) and c.tarea[0] == "apostado"
	arboles = [o for o in sim.mapa.obstaculos if o.tipo in ("arbol", "palmera", "bambu", "abeto")]
	assert arboles
	cerca = min(math.hypot(o.x - c.puesto[0], o.y - c.puesto[1]) - o.radio for o in arboles)
	assert cerca < 1.5                                   # junto al tronco
	s.pos = [c.puesto[0], c.puesto[1], s.pos[2]]
	enemigo, _ = _bot(sim, ia, "A")
	assert d.retener_fuego(s, c, enemigo, 120)
	assert not d.retener_fuego(s, c, enemigo, 20)
	e = Entrada(adelante=1.0, lateral=1.0)
	c.enemigo = enemigo.id
	d.combate(s, c, e, list(enemigo.pecho), None, 50.0, None, PASO)
	assert e.adelante == 0 and e.lateral == 0            # no se mueve de su puesto


# ---------------------------------------------------------------------- infiltración
def test_infiltracion_japonesa_de_noche():
	sim = _sim({"A": "usmc", "B": "japon"}, hora="noche")
	ia = Comandante(sim, "normal")
	roles = []
	for i in range(20):
		s, c = _bot(sim, ia, "B", "asalto")
		ia.doctrina.al_aparecer(s, c)
		roles.append(c.rol)
	assert roles.count("infiltrador") >= 12              # infiltración 0,9 de noche
	s, c = next((sim.soldados[cid], c) for cid, c in ia.cerebros.items() if c.rol == "infiltrador")
	enemiga = next(i for i, b in enumerate(sim.banderas) if b["dueño"] != "B")
	b = sim.banderas[enemiga]
	c.tarea, c.destino = ("bandera", enemiga), (b["pos"][0], b["pos"][1])
	s.pos = [b["pos"][0] + 80, b["pos"][1], s.pos[2]]
	assert ia.doctrina.sigiloso(s, c) and ia.doctrina.postura(s, c) == "agachado"
	enemigo, _ = _bot(sim, ia, "A")
	assert ia.doctrina.retener_fuego(s, c, enemigo, 60)   # no se delata disparando de lejos
	assert not ia.doctrina.retener_fuego(s, c, enemigo, 15)
	sin_noche = _sim({"A": "usmc", "B": "japon"}, hora="dia")
	ia2 = Comandante(sin_noche, "normal")
	n = 0
	for i in range(20):
		s2, c2 = _bot(sin_noche, ia2, "B", "asalto")
		ia2.doctrina.al_aparecer(s2, c2)
		n += c2.rol == "infiltrador"
	assert n < roles.count("infiltrador")                 # de día, menos


# ---------------------------------------------------------------------- zapadores
def test_zapador_norvietnamita_pone_una_carga_en_el_objetivo():
	sim = _sim({"A": "francia_indochina", "B": "vietnam_norte"}, hora="noche")
	ia = Comandante(sim, "normal")
	s, c = _bot(sim, ia, "B", "ingeniero")
	ob = Objetivo(sim.nuevo_id(), "Depósito", "deposito", [s.pos[0] + 2.0, s.pos[1], s.pos[2]], 300, 300, "A")
	sim.objetivos[ob.id] = ob
	d = ia.doctrina
	d.al_aparecer(s, c)
	c.rol = "zapador"
	assert d.decidir(s, c) and c.tarea[0] == "sabotaje" and c.colocar_carga
	sim.sacar_eventos()
	for _ in range(int(3 / PASO)):
		sim.paso(PASO)
	cargas = [r for r in s.ranuras if datos.generico(r.arma) == "explosivo"]
	assert cargas and cargas[0].cargador + cargas[0].reserva < 2 or c.retirada_hasta > sim.t   # la ha puesto y se va corriendo


# ---------------------------------------------------------------------- disciplina, fuego por sorpresa y distancia
def test_disciplina_de_fuego_y_distancia_preferida_alemana():
	sim = _sim({"A": "alemania", "B": "eeuu"})
	ia = Comandante(sim, "normal")
	enemigo, _ = _bot(sim, ia, "B")
	retienen = 0
	for i in range(20):
		s, c = _bot(sim, ia, "A")
		retienen += ia.doctrina.retener_fuego(s, c, enemigo, 300)
		assert not ia.doctrina.retener_fuego(s, c, enemigo, 100)
	assert retienen >= 14                                 # disciplina 0,9+: casi nadie se delata a 300 metros
	assert ia.doctrina.factor_rafaga(s) < 0.75            # ráfagas cortas


def test_fuego_por_sorpresa_cambia_de_posicion_tras_unos_segundos():
	sim = _sim({"A": "alemania", "B": "eeuu"})
	ia = Comandante(sim, "normal")
	x, y = _centro(sim)
	enemigo, _ = _bot(sim, ia, "B", pos=(x + 120, y))
	s, c = _bot(sim, ia, "A", pos=(x, y))
	c.enemigo, c.t_visto = enemigo.id, sim.t
	d = ia.doctrina
	d.al_aparecer(s, c)
	d.al_disparar(s, c)
	assert 5 <= c.dur_pos <= 10                           # cambio_posicion_s
	sim.t += 11
	c.t_visto = sim.t
	llamadas = []
	import juego.ia.tactica as tactica
	original = tactica.puntos_cobertura
	tactica.puntos_cobertura = lambda *a, **k: llamadas.append(k) or (x - 8, y + 3)
	try:
		d.combate(s, c, Entrada(), list(enemigo.pecho), None, 120.0, None, PASO)
	finally:
		tactica.puntos_cobertura = original
	assert llamadas and llamadas[0].get("minimo") == 5.0
	assert c.cobertura == (x - 8, y + 3) and c.reubicar_hasta > sim.t and c.t_fuego0 is None
	assert d.retener_fuego(s, c, enemigo, 120)            # mientras cambia de sitio no dispara


# ---------------------------------------------------------------------- cebo
def test_cebo_japones_dispara_al_aire_para_que_el_enemigo_se_delate():
	sim = _sim({"A": "usmc", "B": "japon"})
	ia = Comandante(sim, "normal")
	s, c = _bot(sim, ia, "B", "asalto")
	c.ultima_pos, c.t_ultima, c.t_visto = [s.pos[0] + 50, s.pos[1], s.pos[2]], sim.t - 6, sim.t - 6
	d = ia.doctrina
	e = Entrada()
	assert d.cebo(s, c, e, PASO)
	s.rumbo = 90.0
	s.cabeceo = 18.0
	s.postura = "pie"
	disparos = 0
	for _ in range(30):
		sim.t += PASO
		e = Entrada()
		d.cebo(s, c, e, PASO)
		disparos += e.disparo
	assert disparos > 0 and e.cabeceo_delta >= 0            # al aire, por encima de donde estaba el enemigo
	sim2 = _sim({"A": "usmc", "B": "eeuu"})
	ia2 = Comandante(sim2, "normal")
	s2, c2 = _bot(sim2, ia2, "B", "asalto")
	c2.ultima_pos, c2.t_ultima, c2.t_visto = [0, 0, 0], sim2.t - 6, sim2.t - 6
	assert not ia2.doctrina.cebo(s2, c2, Entrada(), PASO)  # otros ejércitos no lo hacen


# ---------------------------------------------------------------------- antiaéreo ligero y helicópteros
def test_antiaereo_ligero_y_apoyo_de_helicoptero():
	sim = _sim({"A": "eeuu_vietnam", "B": "vietnam_norte"})
	ia = Comandante(sim, "normal")
	huey = next(v for v in sim.vehiculos.values() if v.tipo == "uh1_huey")
	piloto = sim.añadir_soldado("Piloto", huey.equipo, True, "asalto")
	ia.cerebros.pop(piloto.id, None)
	sim.aparecer(piloto, "base", "asalto")
	piloto.pos = list(huey.pos)
	sim.entrada(piloto.id, Entrada(acciones=["usar"]))
	sim.paso(PASO)
	assert piloto.vehiculo == huey.id
	# Apoyo de helicóptero: los soldados de EE. UU. se suben al helicóptero de los suyos para ir lejos.
	suben = 0
	for i in range(15):
		s, c = _bot(sim, ia, huey.equipo, pos=(huey.pos[0] + 2.5, huey.pos[1]))
		suben += ia._vehiculo_cercano(s, True) is huey
		sim.soldados.pop(s.id)
		ia.cerebros.pop(s.id)
	assert suben >= 8                                    # apoyo_helicoptero 0,8
	# En el aire: el norvietnamita le dispara (antiaéreo ligero); el alemán no gasta balas de fusil en un avión.
	for o in [o for o in sim.soldados.values() if o.equipo == huey.equipo and o is not piloto]:
		sim.soldados.pop(o.id)
		ia.cerebros.pop(o.id, None)
	huey.en_suelo = False
	huey.pos[2] = sim.mapa.altura(huey.pos[0], huey.pos[1]) + 40
	piloto.pos = list(huey.pos)
	ven = 0
	for i in range(15):
		s, c = _bot(sim, ia, "B", pos=(huey.pos[0] + 60, huey.pos[1] + i))
		s.rumbo = 270.0
		c.deteccion[piloto.id] = 5.0
		ia._buscar_enemigo(s, c, None)
		ven += c.enemigo == piloto.id
	assert ven >= 9                                       # antiaereo_ligero 0,8
	ia.perfil("B")["antiaereo_ligero"] = 0.0
	s, c = _bot(sim, ia, "B", pos=(huey.pos[0] + 60, huey.pos[1]))
	s.rumbo = 270.0
	c.deteccion[piloto.id] = 5.0
	ia._buscar_enemigo(s, c, None)
	assert c.enemigo != piloto.id


# ---------------------------------------------------------------------- coraje, radio, recarga, proporción
def test_recuperacion_de_la_supresion_segun_el_nivel():
	quedan = {}
	for nivel in ("facil", "elite"):
		sim = _sim()
		ia = Comandante(sim, nivel)
		s, c = _bot(sim, ia, "A")
		s.supresion = 1.0
		for _ in range(int(1.0 / PASO)):
			sim.paso(PASO)
		quedan[nivel] = s.supresion
	assert quedan["facil"] > quedan["elite"]


def test_la_supresion_fuerte_impide_asomarse():
	sim = _sim()
	ia = Comandante(sim, "normal")
	enemigo, _ = _bot(sim, ia, "B")
	s, c = _bot(sim, ia, "A")
	c.moral = 0.5
	s.supresion = 0.9
	c.enemigo, c.t_visto = enemigo.id, sim.t
	ia.doctrina.combate(s, c, Entrada(), list(enemigo.pecho), None, 60.0, None, PASO)
	assert ia.doctrina.retener_fuego(s, c, enemigo, 60)


def test_el_aviso_por_radio_tarda_segun_el_nivel():
	sim = _sim()
	ia = Comandante(sim, "facil")
	enemigo, _ = _bot(sim, ia, "B")
	sim.detectados["A"][enemigo.id] = sim.t + 30
	ia.doctrina._radio()
	assert not ia.doctrina.conocido("A", enemigo.id)
	sim.t += float(ia.perfil("A")["retardo_radio_s"]) + 0.1
	assert ia.doctrina.conocido("A", enemigo.id)


def test_proporcion_de_bots_y_recarga_segun_el_nivel():
	n = {}
	for nivel in ("facil", "normal", "elite"):
		sim = _sim()
		ia = Comandante(sim, nivel)
		_persona(sim, "A")
		n[nivel] = len(ia.crear_bots("B", 10))
		propios = ia.crear_bots("A", 4)
		assert len(propios) == 4                          # en el bando de la persona no cambia
	assert n["facil"] == 8 and n["normal"] == 10 and n["elite"] == 12
	sim = _sim()
	ia = Comandante(sim, "facil")
	s, c = _bot(sim, ia, "A")
	r = s.ranura
	r.cargador = 0
	from juego.simulacion import armas_sim
	armas_sim.recargar(sim, s)
	assert abs((s.recargando_hasta - sim.t) - float(r.datos.get("recarga", 2.0)) * 1.3) < 1e-6


# ---------------------------------------------------------------------- justicia con quien juega de oído
def test_justicia_grito_gracia_y_tirador_desconocido():
	sim = _sim()
	ia = Comandante(sim, "facil")
	yo = _persona(sim, "A")
	s, c = _bot(sim, ia, "B")
	p = ia.perfil("B")
	c.t_reaccion = sim.t + 0.5
	sim.sacar_eventos()
	ia.doctrina.aviso_a_persona(s, c, yo, p)
	assert c.aviso_hasta >= sim.t + float(p["gracia_jugador_s"])          # antes, los disparos pasan silbando
	assert any(e["tipo"] == "bot_grita" and e["clave"] == "grito_contacto" for e in sim.sacar_eventos())
	c.aviso_hasta = 0
	ia.doctrina.ficha_desconocido(s, c, yo, p)
	assert c.aviso_hasta >= sim.t + float(datos.ia()["justicia"]["retardo_ficha_si_jugador_no_conoce_al_tirador"]) - 1e-6
	sim.detectados["A"][s.id] = sim.t + 10                # ya le ha oído: no hay retraso
	c.aviso_hasta = 0
	ia.doctrina.ficha_desconocido(s, c, yo, p)
	assert c.aviso_hasta == 0


def test_a_una_persona_no_se_la_oye_mas_lejos_de_lo_que_ella_oye():
	sim = _sim()
	ia = Comandante(sim, "elite")                         # oído 1,1
	yo = _persona(sim, "A")
	s, c = _bot(sim, ia, "B")
	from juego.ia import tactica
	yo.moviendose, yo.velocidad, yo.postura = True, 2.0, "pie"
	r = tactica.ruido_de(sim, yo) * sim.factor_oido()
	ang = 0.0
	s.pos = [yo.pos[0] + math.sin(ang) * r * 1.05, yo.pos[1] + math.cos(ang) * r * 1.05, yo.pos[2]]
	sim.visible_para = lambda a, b: False
	ia._buscar_enemigo(s, c, None)
	assert sim.t - c.t_oido > 1                           # con oído 1,1 la oiría, pero la regla de simetría lo impide
	s.pos = [yo.pos[0], yo.pos[1] + r * 0.9, yo.pos[2]]
	ia._buscar_enemigo(s, c, None)
	assert c.t_oido == sim.t


def test_supresion_contra_una_persona_pasa_a_un_lado():
	sim = _sim()
	ia = Comandante(sim, "normal")
	yo = _persona(sim, "A")
	s, c = _bot(sim, ia, "B", "apoyo")
	x, y = yo.pos[0] + 60, yo.pos[1]
	s.pos = [x, y, sim.mapa.suelo(x, y)[0]]
	s.rumbo = 270.0
	c.enemigo, c.ultima_pos, c.t_ultima, c.suprimir_hasta = yo.id, list(yo.pos), sim.t, sim.t + 3
	ia.rng.gauss = lambda m, sd: 0.0
	e = Entrada()
	ia._sin_contacto(s, c, e, PASO)
	assert abs(e.giro_delta) > 2.0                         # apunta a un punto a 3,5 metros de la persona, no a ella


# ---------------------------------------------------------------------- el pelotón de la persona
def test_companeros_copian_la_postura_y_dejan_libre_la_linea_de_tiro():
	sim = _sim()
	ia = Comandante(sim, "normal")
	yo = _persona(sim, "A")
	bots = ia.crear_bots("A", 2, escuadra_jugador=1, con_jugador=yo.id, peloton=2)
	for b in bots:
		sim.aparecer(b, "base", "asalto")
	d = ia.doctrina
	d._lideres()
	b = bots[0]
	c = ia.cerebros[b.id]
	assert d.lider_humano(b) is yo
	# Postura: la persona se agacha y, tras «seguir_postura_lider_s», el compañero también.
	b.pos = [yo.pos[0] - 6, yo.pos[1] - 6, yo.pos[2]]
	yo.rumbo = 0.0
	yo.postura = "agachado"
	e = Entrada()
	d.companero(b, c, e, False)
	assert "agachar" not in e.acciones
	sim.t += float(ia.perfil("A")["_peloton"]["compañeros"]["seguir_postura_lider_s"]) + 0.1
	e = Entrada()
	d.companero(b, c, e, False)
	assert "agachar" in e.acciones
	# Cono libre: si se pone delante de la persona, se aparta de lado.
	b.pos = [yo.pos[0], yo.pos[1] + 20, yo.pos[2]]
	b.rumbo = 0.0
	e = Entrada()
	d.companero(b, c, e, True)
	assert abs(e.lateral) > 0.9 and abs(e.adelante) < 0.2
	# Letalidad: los compañeros aciertan algo menos que un enemigo igual.
	enemigo, _ = _bot(sim, ia, "B", pos=(yo.pos[0] + 10, yo.pos[1]))
	assert d.factor_foco(b, enemigo) > 1.0
	lejos, _ = _bot(sim, ia, "B", pos=(yo.pos[0] + 300, yo.pos[1]))
	assert d.factor_foco(b, lejos) > d.factor_foco(b, enemigo)   # al que la persona no oye, peor todavía
	# Proteger a la persona: el enemigo que está cerca de ella va primero.
	assert d.prioridad(b, enemigo) > 0 and d.prioridad(b, lejos) == 0
	# Permiso de fuego «si_descubiertos»: mientras nadie sepa de vosotros, no abren fuego de lejos.
	assert d.retener_fuego(b, c, lejos, 300)
	yo.revelado_hasta = sim.t + 2                        # la persona dispara: ya pueden
	assert not d.retener_fuego(b, c, lejos, 300)


# ---------------------------------------------------------------------- pelotón: iniciativa, reanimación y avisos
def _peloton(n=3, clase="asalto"):
	sim = _sim()
	ia = Comandante(sim, "normal")
	yo = _persona(sim, "A")
	bots = ia.crear_bots("A", n, escuadra_jugador=1, con_jugador=yo.id, peloton=n)
	for b in bots:
		sim.aparecer(b, "base", clase)
		b.pos = [yo.pos[0] + 5, yo.pos[1] + 3 * bots.index(b), yo.pos[2]]
	ia.doctrina._lideres()
	return sim, ia, yo, bots


def test_iniciativa_unos_actuan_por_su_cuenta_y_otros_siguen_a_la_persona():
	sim, ia, yo, bots = _peloton(12)
	d = ia.doctrina
	siguen = [d.seguir_por_iniciativa(b, ia.cerebros[b.id]) for b in bots]
	assert 2 <= sum(siguen) <= 10                          # iniciativa 0,5: más o menos la mitad
	b = bots[siguen.index(True)]
	assert ia.cerebros[b.id].tarea == ("seguir", yo.id)
	ia.perfil("A")["_peloton"] = dict(ia.perfil("A")["_peloton"], compañeros=dict(ia.perfil("A")["_peloton"]["compañeros"], iniciativa=1.0))
	assert not any(d.seguir_por_iniciativa(x, ia.cerebros[x.id]) for x in bots)     # todos por su cuenta
	ia.perfil("A")["_peloton"]["compañeros"]["iniciativa"] = 0.0
	b.orden = {"tipo": "libre", "t": sim.t, "de": yo.id}
	assert not d.seguir_por_iniciativa(b, ia.cerebros[b.id])                         # con una orden, manda la persona
	b.orden = None
	assert d.seguir_por_iniciativa(b, ia.cerebros[b.id])


def test_reanimacion_rescatan_a_la_persona_la_arrastran_a_cubierto_y_el_medico_la_cura():
	sim, ia, yo, bots = _peloton(2, "medico")
	d = ia.doctrina
	assert ia.perfil("A")["_peloton"]["compañeros"]["reanimacion"]["activa"]
	enemigo, _ = _bot(sim, ia, "B", pos=(yo.pos[0] + 40, yo.pos[1]))
	from juego.simulacion import heridas
	assert heridas.evitar_muerte(sim, yo, 30, enemigo, "fusil") and yo.incapacitado
	d._rescates()
	rescatadores = [b for b in bots if getattr(ia.cerebros[b.id], "rescate", None) == yo.id]
	assert len(rescatadores) == 1                         # reanimadores_por_caido
	m = rescatadores[0]
	c = ia.cerebros[m.id]
	m.pos = [yo.pos[0] - 1.0, yo.pos[1], yo.pos[2]]
	for _ in range(int(25 / PASO)):
		sim.entrada(yo.id, Entrada())
		sim.paso(PASO)
		if not yo.incapacitado:
			break
	assert yo.vivo and not yo.incapacitado                # lo han levantado con el botiquín
	assert yo.id in d.rescatados                          # antes de curarla, la arrastró a cubierto


def test_reanimacion_un_companero_sin_botiquin_arrastra_y_suelta():
	sim, ia, yo, bots = _peloton(1, "asalto")
	d = ia.doctrina
	enemigo, _ = _bot(sim, ia, "B", pos=(yo.pos[0] + 40, yo.pos[1]))
	from juego.simulacion import heridas
	heridas.evitar_muerte(sim, yo, 30, enemigo, "fusil")
	d._rescates()
	b = bots[0]
	c = ia.cerebros[b.id]
	assert c.rescate == yo.id
	b.pos = [yo.pos[0] - 1.0, yo.pos[1], yo.pos[2]]
	p0 = list(yo.pos)
	arrastrado = False
	for _ in range(int(12 / PASO)):
		sim.entrada(yo.id, Entrada())
		sim.paso(PASO)
		arrastrado = arrastrado or yo.arrastrado_por == b.id
	assert arrastrado
	assert math.hypot(yo.pos[0] - enemigo.pos[0], yo.pos[1] - enemigo.pos[1]) > math.hypot(p0[0] - enemigo.pos[0], p0[1] - enemigo.pos[1])
	assert yo.id in d.rescatados and yo.arrastrado_por is None     # a cubierto y suelto


def test_avisos_del_peloton_en_la_interfaz():
	from types import SimpleNamespace
	from juego.interfaz.juego import PantallaJuego
	dichas = []

	class Voces:
		disponibles = {("aliado_1", "grito_contacto"), ("urss_1", "grito_contacto"), ("urss_2", "grito_contacto")}

		@staticmethod
		def voz_de(sid, equipo):
			return "aliado_1"

		def decir(self, voz, clave, pos=None, radio=False, volumen=1.0):
			dichas.append((voz, clave, volumen))
			return 1.0

	p = SimpleNamespace(app=SimpleNamespace(voces=Voces()), mapa=SimpleNamespace(equipos={"A": {"nacion": "urss"}}), jid=1, t=100.0,
						t_avisos={}, yo={"equipo": "A"}, estado={"sigilo": True, "alarma": False})
	for nombre in ("_avisos_peloton", "_en_sigilo", "_voz_soldado", "grito"):
		setattr(p, nombre, getattr(PantallaJuego, nombre).__get__(p) if nombre != "_avisos_peloton" else PantallaJuego._avisos_peloton)
	p._voces_activas = lambda: True
	p.oyente = lambda: (0.0, 0.0, 0.0)
	assert p._voz_soldado(7, "A") in ("urss_1", "urss_2")         # voces_nacionales
	p.grito("grito_contacto", 7, "A", (40.0, 0.0, 0.0), 1.0)
	assert not dichas                                              # en sigilo, a 40 metros no se oye el susurro
	p.grito("grito_contacto", 7, "A", (10.0, 0.0, 0.0), 1.0)
	assert dichas and dichas[-1][2] < 0.5                          # susurro
	av = PantallaJuego._avisos_peloton()
	assert {"intervalo_min_s", "direccion", "voces_nacionales", "susurro_en_sigilo"} <= set(av)
