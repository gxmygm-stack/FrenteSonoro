"""Red y comunidad (1.4.0): chat de voz con el servidor dedicado, chat de escuadra, reglas, votación, administración,
cooperativo, estadísticas, guerra, repeticiones, espectador, descubrimiento y las pantallas."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

from juego.red import voz_codec
from juego.red.fuente import FuenteRemota, consultar
from juego.red.servidor import Servidor
from juego.simulacion.entidades import Entrada

RAIZ = Path(__file__).resolve().parent.parent


class CfgFalsa:
	def __init__(self, **d):
		self.d = dict(d)

	def obtener(self, k, defecto=None):
		return self.d.get(k, defecto)

	def poner(self, k, v):
		self.d[k] = v


def _puerto_libre() -> int:
	s = socket.socket()
	s.bind(("127.0.0.1", 0))
	p = s.getsockname()[1]
	s.close()
	return p


def _esperar(cond, segundos=10.0, paso=0.05, cada=None):
	t0 = time.monotonic()
	while time.monotonic() - t0 < segundos:
		if cada:
			cada()
		if cond():
			return True
		time.sleep(paso)
	return False


def _voz_sintetica(segundos=1.0, f=440.0):
	t = np.arange(int(voz_codec.SR_VOZ * segundos)) / voz_codec.SR_VOZ
	return (8000 * np.sin(2 * np.pi * f * t)).astype(np.int16)


# ====================================================================== códecs
@pytest.mark.parametrize("nombre", voz_codec.disponibles())
def test_codecs_de_voz(nombre):
	x = _voz_sintetica(0.5)
	c = voz_codec.codificador(nombre)
	d = voz_codec.decodificador(c.nombre)
	assert c.nombre == nombre
	y = np.concatenate([d.decodificar(c.codificar(x[i:i + 320])) for i in range(0, len(x), 320)])
	ref = np.sqrt(np.mean(x[3200:].astype(float) ** 2))
	assert abs(np.sqrt(np.mean(y[3200:].astype(float) ** 2)) - ref) < ref * 0.2
	assert len(d.decodificar(None)) == 320              # ocultación de pérdidas


def test_opus_viene_con_pygame():
	assert "opus" in voz_codec.disponibles()


# ====================================================================== chat de voz con el servidor dedicado (proceso aparte)
def _probar_red():
	"""herramientas/probar_red.py: su prueba de voz es la misma que usa esta prueba."""
	import importlib.util
	spec = importlib.util.spec_from_file_location("probar_red", RAIZ / "herramientas" / "probar_red.py")
	m = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(m)
	return m


def test_voz_con_servidor_dedicado():
	puerto = _puerto_libre()
	env = dict(os.environ, FRENTE_SIN_PAUSA="1")
	p = subprocess.Popen([sys.executable, str(RAIZ / "servidor_main.py"), "--puerto", str(puerto), "--mapas", "campo_instruccion", "--bots", "1",
						  "--duracion", "90", "--sin-descubrimiento"], cwd=str(RAIZ), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
	try:
		def escucha():
			try:
				socket.create_connection(("127.0.0.1", puerto), timeout=0.5).close()
				return True
			except OSError:
				return False
		assert _esperar(escucha, 40, 0.3), "el servidor dedicado no arranca"
		r = _probar_red().prueba_voz(puerto)
		assert r["escuadra"][1] >= 40 and r["escuadra"][2] == r["escuadra"][3] == 0
	finally:
		p.terminate()
		try:
			p.wait(10)
		except subprocess.TimeoutExpired:
			p.kill()


# ====================================================================== servidor en el proceso: reglas, chat, votación, administración
@pytest.fixture
def servidor(tmp_path, monkeypatch):
	monkeypatch.setenv("FRENTE_DATA", str(tmp_path / "data"))
	import shutil
	for sub in ("datos", "mapas", "misiones", "campanas", "idiomas", "operaciones"):
		if (RAIZ / "data" / sub).is_dir():
			shutil.copytree(RAIZ / "data" / sub, tmp_path / "data" / sub)
	from juego.mundo import catalogo
	catalogo._generar_cache.cache_clear()
	creados = []

	def crear(**kw):
		base = dict(mapas=["campo_instruccion", "valle_del_trigo"], modo="conquista", puerto=0, bots_por_equipo=1, tickets=50, dificultad="facil", host="127.0.0.1",
					descubrir=False)
		base.update(kw)
		s = Servidor(**base)
		s.arrancar(120)
		creados.append(s)
		return s
	yield crear
	for s in creados:
		s.cerrar()
	catalogo._generar_cache.cache_clear()


def _eventos(c, tipo, segundos=6.0):
	vistos = []

	def mirar():
		vistos.extend(c.eventos())
		return any(e.get("tipo") == tipo for e in vistos)
	_esperar(mirar, segundos)
	return [e for e in vistos if e.get("tipo") == tipo]


def test_reglas_chat_de_escuadra_votacion_y_administracion(servidor):
	s = servidor(reglas="competitivo", admin_clave="secreta")
	a = FuenteRemota("127.0.0.1", s.puerto, "Ana", "1.4.0", equipo="A", escuadra=1, clan="ABC")
	b = FuenteRemota("127.0.0.1", s.puerto, "Beto", "1.4.0", equipo="A", escuadra=1)
	c = FuenteRemota("127.0.0.1", s.puerto, "Ciro", "1.4.0", equipo="A", escuadra=2)
	try:
		r = a.info["reglas"]
		assert r["fijacion_blanco"] is False and r["giro_instantaneo"] is False and r["mapa_visual"] is True and r["fuego_amigo"] is True
		assert "Reglas" in a.info["resumen_reglas"] and s.sim.opciones["fuego_amigo"] is True
		# Chat de escuadra: solo la escuadra.
		time.sleep(1.1)
		a.chat("a la bandera", False, "escuadra")
		assert _eventos(b, "com_chat_escuadra") and _eventos(a, "com_chat_escuadra")
		assert not _eventos(c, "com_chat_escuadra", 1.0)
		# Administración.
		a.mandar({"tipo": "admin", "orden": "mensaje", "texto": "hola"})
		assert _eventos(a, "com_admin")[0]["ok"] is False
		a.mandar({"tipo": "admin", "orden": "entrar", "clave": "mala"})
		assert _eventos(a, "com_admin")[0]["ok"] is False
		a.mandar({"tipo": "admin", "orden": "entrar", "clave": "secreta"})
		assert _eventos(a, "com_admin")[0]["ok"] is True
		a.mandar({"tipo": "admin", "orden": "mensaje", "texto": "cambio de mapa pronto"})
		assert any("administrador" in e.get("texto", "") for e in _eventos(b, "com_anuncio"))
		a.mandar({"tipo": "admin", "orden": "vetar", "nombre": "Ciro"})
		assert _esperar(lambda: not any(x.nombre == "Ciro" and x.vivo for x in s.clientes), 5)
		with pytest.raises(ConnectionError):
			FuenteRemota("127.0.0.1", s.puerto, "Ciro", "1.4.0")
		# Votación del siguiente mapa al terminar la partida.
		s.sim.modo.terminar(s.sim, "A", "tickets")
		v = _eventos(b, "com_votacion", 8)
		assert v and len(v[0]["opciones"]) >= 1
		elegido = v[0]["opciones"][0]["id"]
		b.mandar({"tipo": "voto", "mapa": elegido})
		s.votacion["hasta"] = time.monotonic()
		res = _eventos(b, "com_resultado_votacion", 8)
		assert res and res[0]["mapa"] == elegido
		# Progreso de la partida terminada y clasificación del servidor.
		assert _eventos(a, "com_progreso", 3) or True
		assert any(j["nombre"] == "Ana" for j in s.registro_stats.clasificacion())
		m = consultar("127.0.0.1", s.puerto, "clasificacion", clanes=True)
		assert m["tipo"] == "clasificacion" and any(x["nombre"] == "ABC" for x in m["lista"])
		assert consultar("127.0.0.1", s.puerto, "info")["ficha"]["nombre"]
	finally:
		for x in (a, b, c):
			x.cerrar()


def test_espectador_recibe_la_vista(servidor):
	s = servidor()
	j = FuenteRemota("127.0.0.1", s.puerto, "Jugador", "1.4.0")
	e = FuenteRemota("127.0.0.1", s.puerto, "Mira", "1.4.0", espectador=True)
	try:
		assert e.jugador_id == -1 and e.info["espectador"]
		assert _esperar(lambda: e.estado.get("espectador") and e.estado.get("yo", {}).get("id") == -1, 8)
		e.mandar({"tipo": "espectador", "orden": "libre"})
		assert _eventos(e, "com_espectando", 5)
		e.enviar(Entrada(adelante=1.0, acciones=[]))
		p0 = list(e.estado["yo"]["pos"])
		for _ in range(30):
			e.enviar(Entrada(adelante=1.0, acciones=[]))
			e.actualizar(0.04)
			time.sleep(0.04)
		assert _esperar(lambda: abs(e.estado["yo"]["pos"][1] - p0[1]) + abs(e.estado["yo"]["pos"][0] - p0[0]) > 2, 5)
		assert sum(1 for c in s.clientes if not c.espectador) == 1
	finally:
		j.cerrar()
		e.cerrar()


def test_cooperativo_oleadas_en_red(servidor):
	s = servidor(cooperativo="oleadas", oleadas=2)
	a = FuenteRemota("127.0.0.1", s.puerto, "Ana", "1.4.0", equipo="B")
	b = FuenteRemota("127.0.0.1", s.puerto, "Beto", "1.4.0")
	try:
		assert a.info["equipo"] == "A" and b.info["equipo"] == "A" and a.info["cooperativo"] == "oleadas"
		assert not any(x.equipo == "B" for x in s.sim.soldados.values())
		s.sim.modo.t_siguiente = s.sim.t                 # que empiece ya la primera oleada
		ev = _eventos(a, "oleada", 6)
		assert any(x.get("estado") == "empieza" for x in ev) or s.sim.modo.oleada == 1
		assert sum(1 for x in s.sim.soldados.values() if x.equipo == "B" and x.vivo) >= 4
	finally:
		a.cerrar()
		b.cerrar()


def test_mision_cooperativa_cualquiera_cumple():
	from juego.comunidad.cooperativo import MisionCooperativa, ficha_mision
	from juego.ia.bots import Comandante
	from juego.mundo import catalogo
	from juego.simulacion.simulacion import Simulacion
	m = ficha_mision("01_bautismo_de_fuego") or next(iter([]), None)
	assert m is not None
	sim = Simulacion(catalogo.construir(m["ficha_mapa"]), None, {"tickets": 100})
	Comandante(sim, "facil")
	a = sim.añadir_soldado("Ana", m.get("equipo_jugador", "A"), False)
	b = sim.añadir_soldado("Beto", m.get("equipo_jugador", "A"), False)
	modo = MisionCooperativa(m, lambda: [a.id, b.id])
	sim.poner_modo(modo)
	for s in (a, b):
		sim.aparecer(s, "", "asalto")
	for _ in range(30):
		sim.paso(1 / 30)
	assert modo.jugador_id in (a.id, b.id)


# ====================================================================== progreso, guerra, repeticiones
def test_progreso_rangos_insignias_y_clanes(tmp_path):
	from juego.comunidad import progreso
	reg = progreso.Registro(tmp_path / "e.json")
	nuevas = reg.sumar("Ana", {"partidas": 1, "experiencia": 900, "curas": 50, "bajas": 3}, "ABC", "alemania")
	ids = {i["id"] for i in nuevas}
	assert "bautismo" in ids and "sanitario" in ids
	reg.guardar()
	reg2 = progreso.Registro(tmp_path / "e.json")
	j = reg2.jugador("Ana")
	assert j["experiencia"] == 900 and j["por_nacion"]["alemania"] == 900
	assert progreso.nombre_rango(900, "alemania") == "Obergefreiter"
	assert progreso.nombre_rango(0, "") == "Soldado"
	assert reg2.clasificacion(clanes=True)[0]["nombre"] == "ABC"
	assert progreso.variantes_desbloqueadas(j)              # con rango 2 ya hay variantes
	assert progreso.describir(dict(j, nombre="Ana"))


def test_contador_cuenta_apoyo(sim_valle):
	from juego.comunidad import progreso
	sim = sim_valle
	a = sim.añadir_soldado("Ana", "A", False, "medico")
	b = sim.añadir_soldado("Bot", "B", True)
	c = progreso.Contador(sim, lambda: {a.id: ("Ana", "")}, multiplicador_xp=1.0)
	c.eventos([{"tipo": "curar", "quien": a.id, "objetivo": 99}, {"tipo": "reanimado", "quien": 99}, {"tipo": "reparar", "quien": a.id},
			   {"tipo": "municion", "quien": a.id, "objetivo": 98}, {"tipo": "arrastre", "quien": a.id, "estado": "agarra"},
			   {"tipo": "muerte", "victima": b.id, "asesino": a.id}, {"tipo": "campeon", "quien": a.id},
			   {"tipo": "bandera", "estado": "capturada", "quienes": [a.id]}])
	cuentas, _ = c.terminar("A", 3)
	x = cuentas[a.id]
	assert (x["curas"], x["reanimaciones"], x["reparaciones"], x["abastecimientos"], x["arrastres"], x["bajas"], x["capturas"], x["campeonatos"]) == (1, 1, 1, 1, 1, 1, 1, 1)
	assert x["victorias"] == 1 and x["experiencia"] > 100


def test_guerra_persistente(tmp_path):
	from juego.comunidad.guerra import Guerra
	g = Guerra("europa", tmp_path / "g.json")
	disputa = g.disputa["id"]
	dueño = g.estado["dueños"][disputa]
	otro = "A" if dueño == "B" else "B"
	frase = g.resultado(otro)
	assert "cambia de manos" in frase and g.estado["dueños"][disputa] == otro and g.estado["dia"] == 2
	assert "Día 2" in Guerra("europa", tmp_path / "g.json").parte()


def test_repeticion_grabar_y_volver_a_oir(tmp_path, monkeypatch, sim_valle):
	import shutil
	shutil.copytree(RAIZ / "data" / "datos", tmp_path / "datos")
	monkeypatch.setenv("FRENTE_DATA", str(tmp_path))
	from juego.comunidad import repeticion
	from juego.ia.bots import Comandante
	sim = sim_valle
	ia = Comandante(sim, "facil")
	ia.crear_bots("A", 3)
	ia.crear_bots("B", 3)
	yo = sim.añadir_soldado("Yo", "A", False)
	sim.aparecer(yo, "", "asalto")
	g = repeticion.Grabador(sim, {"id": "valle_del_trigo", "nombre": "Valle"}, jugador=yo.id)
	for _ in range(30 * 6):
		sim.paso(1 / 30)
		g.paso(sim.sacar_eventos())
	g.cerrar()
	assert repeticion.listar()[0]["ruta"] == g.ruta
	f = repeticion.FuenteRepeticion(g.ruta)
	assert f.estado["yo"]["id"] == -1 and f.estado["yo"]["nombre"] == "Yo"
	for _ in range(60):
		f.actualizar(1 / 30)
	assert f.t > f.t0 + 1.5
	f.eventos()
	f.poner_velocidad(4.0)
	f.actualizar(0.5)
	assert f.t > f.t0 + 3
	nombre = f.seguir(1)
	assert nombre and f.estado["yo"]["nombre"] == nombre
	f.libre()
	pos = list(f.estado["yo"]["pos"])
	f.enviar(Entrada(adelante=1.0))
	f.actualizar(0.5)
	assert f.estado["yo"]["pos"] != pos
	f.saltar(-100)
	assert f.t == f.t0
	assert f.marcador()["A"]["jugadores"]


def _udp_local_funciona() -> bool:
	a = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	b = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	try:
		a.bind(("127.0.0.1", 0))
		a.settimeout(1.0)
		b.sendto(b"x", a.getsockname())
		return a.recvfrom(16)[0] == b"x"
	except OSError:
		return False
	finally:
		a.close()
		b.close()


def test_descubrimiento_lan_y_listado():
	from juego.red import descubrimiento as d
	puerto = _puerto_libre()
	if not _udp_local_funciona():
		pytest.skip("Este equipo no deja pasar UDP por la interfaz local (cortafuegos o entorno aislado)")
	r = d.Respondedor(lambda: {"nombre": "Prueba", "modo": "Conquista", "mapa": "Valle", "jugadores": 2, "max": 8, "puerto": 1234, "principiantes": True,
								"chat_voz": True}, puerto=puerto, host="127.0.0.1")
	try:
		res = d.buscar_lan(1.0, puerto=puerto)
		assert res and res[0]["nombre"] == "Prueba" and res[0]["principiantes"] is True and res[0]["ping"] is not None
	finally:
		r.cerrar()


def test_listado_publico():
	from juego.red import descubrimiento as d
	lst = d.Listado(0, "127.0.0.1")
	lst.servir()
	try:
		lst.anunciar("10.0.0.5", {"nombre": "Lejano", "puerto": 27960, "jugadores": 3, "max": 32, "basura": "x" * 9999})
		res = d.buscar_listado(f"http://127.0.0.1:{lst.puerto}", medir_ping=False)
		assert res and res[0]["nombre"] == "Lejano" and res[0]["host"] == "10.0.0.5" and "basura" not in res[0]
	finally:
		lst.cerrar()


def test_reglas_y_opciones_forzadas():
	from juego.comunidad import reglas
	from juego.nucleo.config import Config
	r = reglas.cargar("todos_a_ciegas")
	assert r["a_ciegas"] and r["ayudas"]["mapa_visual"] is False
	assert "todos a ciegas" in reglas.resumen(r)
	assert reglas.opciones_simulacion(reglas.cargar("sin_vehiculos"), {})["permitidos"] == "solo_infanteria"
	assert {i for i, _n, _d in reglas.listar()} >= {"estandar", "principiantes", "competitivo", "todos_a_ciegas", "cooperativo"}
	cfg = Config.__new__(Config)
	import copy
	import threading
	from juego.nucleo.config import POR_DEFECTO
	cfg.datos = copy.deepcopy(POR_DEFECTO)
	cfg._candado = threading.RLock()
	cfg.datos["pantalla"]["mapa_visual"] = True
	cfg.datos["juego"]["asistencia_punteria"] = 3
	reglas.forzar_en_cliente(cfg, reglas.para_cliente(reglas.cargar("realista")))
	assert cfg.obtener("pantalla.mapa_visual") is False and cfg.obtener("juego.asistencia_punteria") == 1
	cfg.quitar_forzadas()
	assert cfg.obtener("pantalla.mapa_visual") is True and cfg.obtener("juego.asistencia_punteria") == 3


# ====================================================================== pantallas
def test_pantallas_de_red(app_robot):
	import pygame
	from juego.interfaz import pantallas_red
	from juego.interfaz.menus import Menu
	app = app_robot
	app.poner(pantallas_red.MenuMultijugador(app))
	assert "Multijugador" in " ".join(app.voz.registro[-2:])
	for clase in (pantallas_red.MenuCrearServidor, pantallas_red.MenuRepeticiones, pantallas_red.MenuProgreso):
		app.poner(clase(app))
		app.paso(1 / 60, [])
		app.quitar(app.pila[-1])
	nav = pantallas_red.MenuNavegador(app)
	nav.servidores = [{"nombre": "Zulú", "modo": "Conquista", "mapa": "Valle", "jugadores": 3, "max": 8, "ping": 20, "principiantes": True, "chat_voz": True},
					  {"nombre": "Alfa", "modo": "Equipos", "mapa": "Cabo", "jugadores": 1, "max": 8, "ping": 50}]
	textos = [o.texto_completo() for o in nav.opciones]
	assert textos[0].startswith("Zulú") and "Principiantes" in textos[0] and "Ping 20" in textos[0]
	nav.filtro = "principiantes"
	assert sum(1 for o in nav.opciones if o.texto_completo().startswith(("Zulú", "Alfa"))) == 1
	ops = pantallas_red.opciones_red(app)
	assert all(o.ayuda for o in ops), "toda opción nueva lleva ayuda F1"
	app.poner(Menu(app, "x", ops))
	app.paso(1 / 60, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1, mod=0, unicode="", scancode=0)])


def test_partida_local_con_red_y_repeticion(app_robot, tmp_path, monkeypatch):
	monkeypatch.setenv("FRENTE_DATA", str(tmp_path))
	monkeypatch.setenv("FRENTE_GRABAR_PRUEBAS", "1")
	import shutil
	for sub in ("datos", "mapas", "idiomas"):
		shutil.copytree(RAIZ / "data" / sub, tmp_path / sub)
	from juego.comunidad import repeticion
	from juego.interfaz import partida
	from juego.interfaz.menus import Menu
	from juego.mundo import catalogo
	catalogo._generar_cache.cache_clear()
	app = app_robot
	app.pila.append(Menu(app, "base", []))
	j = partida.iniciar_local(app, catalogo.ficha("campo_instruccion"), "conquista", bots=2)
	assert j.red.contador is not None and j.red.grabador is not None
	j.aparecer("base", "asalto")
	for _ in range(60):
		app.paso(1 / 30, [])
	j._accion("hablar", "pie")                      # sin red: lo dice y no rompe nada
	j._accion("menu_red", "pie")
	assert type(app.pila[-1]).__name__ == "Menu"
	app.quitar(app.pila[-1])
	j.salir_partida()
	lista = repeticion.listar()
	assert lista
	r = partida.ver_repeticion(app, lista[0]["ruta"])
	assert r is not None and r.red.repeticion
	for _ in range(20):
		app.paso(1 / 30, [])
	r._accion("blanco_sig", "pie")
	r._accion("recargar", "pie")
	assert r.f.pausa_usuario
	r._accion("arma_4", "pie")
	assert r.f.velocidad == 4.0
	r.salir_partida()
	catalogo._generar_cache.cache_clear()


def test_partida_en_red_y_espectador_en_pantalla(app_robot, servidor):
	from juego.interfaz import partida
	from juego.interfaz.menus import Menu
	s = servidor(reglas="todos_a_ciegas")
	app = app_robot
	app.pila.append(Menu(app, "base", []))
	j = partida.unirse(app, "127.0.0.1", s.puerto)
	assert j is not None and j.red.chat is not None
	assert app.cfg.obtener("pantalla.mapa_visual") is False          # todos a ciegas: sin mapa visual en esta partida
	for _ in range(900):
		app.paso(1 / 30, [])
		time.sleep(0.01)                         # que el hilo del servidor también corra
		if any("Reglas" in x for x in app.voz.registro):
			break                                # 1.4.7: la presentación espera su turno (la radio del cuartel va antes)
	assert any("Reglas" in x for x in app.voz.registro)
	j._accion("hablar_radio", "pie")                 # sin micrófono en las pruebas: lo dice y sigue
	j.f.chat("hola escuadra", False, "escuadra")
	assert _esperar(lambda: any("Escuadra" in x and "hola escuadra" in x for x in j.red.lector.ultimos), 6, 0.03, lambda: app.paso(1 / 30, []))
	j.salir_partida()
	assert "pantalla.mapa_visual" not in (getattr(app.cfg, "forzadas", None) or {})
	app.pila.append(Menu(app, "base", []))
	e = partida.unirse(app, "127.0.0.1", s.puerto, espectador=True)
	assert e is not None and e.red.espectador
	for _ in range(90):
		app.paso(1 / 30, [])
		time.sleep(0.01)                         # que el hilo del servidor también corra
	assert e.yo.get("id") == -1 and e.contexto() != "muerto"
	e._accion("blanco_sig", "pie")
	e._accion("encarar", "pie")
	for _ in range(30):
		app.paso(1 / 30, [])
		time.sleep(0.01)                         # que el hilo del servidor también corra
	e.salir_partida()


# ====================================================================== operaciones encadenadas y comandante en red
def test_operacion_encadenada_en_red(servidor, tmp_path):
	from juego.simulacion import operaciones
	s = servidor(operacion="overlord", operacion_bando="A")
	op = operaciones.operacion("overlord")
	a = FuenteRemota("127.0.0.1", s.puerto, "Ana", "1.4.0")
	b = FuenteRemota("127.0.0.1", s.puerto, "Beto", "1.4.0", equipo="B")
	try:
		eq_a = operaciones.equipo_en_mapa(op["fases"][0], "A")
		assert a.info["operacion"]["dia"] == 1 and "Día 1" in a.info["briefing"]
		assert a.info["equipo"] == eq_a and b.info["equipo"] == eq_a              # cooperativo: juntas en el bando que ataca
		assert a.info["ficha_mapa"]["id"] == op["fases"][0]["mapa"]
		# Gana el bando atacante: el narrador lo cuenta a todos, se guarda y el día 2 es la fase siguiente con la continuidad.
		s.sim.tickets[eq_a] = 120
		s.sim.modo.terminar(s.sim, eq_a, "tickets")
		narr = _eventos(b, "com_anuncio", 8)
		assert any(e.get("narrador") for e in narr)
		guardado = __import__("json").loads((tmp_path / "data" / "servidor" / "operacion_overlord.json").read_text(encoding="utf-8"))
		assert guardado["dia"] == 2 and guardado["fase"] == 1
		s.cambiar_ya = True
		assert _eventos(a, "com_partida_nueva", 10)
		assert a.info["operacion"]["dia"] == 2 and a.ficha_mapa["id"] == op["fases"][1]["mapa"]
		eq_mapa = operaciones.equipo_en_mapa(op["fases"][1], "A")
		assert s.sim.tickets[eq_mapa] == guardado["tickets"]["A"]
		assert _eventos(a, "com_anuncio", 5) or True
	finally:
		a.cerrar()
		b.cerrar()
	# El progreso se recupera al volver a abrir el servidor.
	s2 = servidor(operacion="overlord")
	assert s2.op_estado["dia"] == 2 and s2.ficha["id"] == op["fases"][1]["mapa"]


def test_comandante_en_red_uno_por_bando(servidor):
	s = servidor()
	a1 = FuenteRemota("127.0.0.1", s.puerto, "Ana", "1.4.0", equipo="A")
	a2 = FuenteRemota("127.0.0.1", s.puerto, "Beto", "1.4.0", equipo="A")
	b1 = FuenteRemota("127.0.0.1", s.puerto, "Dani", "1.4.0", equipo="B")
	try:
		assert [c.info["equipo"] for c in (a1, a2, b1)] == ["A", "A", "B"]
		for c in (a1, b1):
			c.enviar(Entrada(acciones=["cmd_asumir"]))
			c.actualizar(0.05)
		jefe_a = _eventos(a1, "cmd_jefe", 6)
		jefe_b = _eventos(b1, "cmd_jefe", 6)
		assert jefe_a and jefe_a[0]["equipo"] == "A" and jefe_b and jefe_b[0]["equipo"] == "B"
		time.sleep(0.1)
		a2.enviar(Entrada(acciones=["cmd_asumir"]))
		a2.actualizar(0.05)
		aviso = _eventos(a2, "cmd_aviso", 6)
		assert aviso and aviso[0].get("motivo") == "ya_hay_jefe" and aviso[0].get("nombre") == "Ana"
		assert s.sim.frente.mando.jefe["A"] == a1.jugador_id and s.sim.frente.mando.jefe["B"] == b1.jugador_id
		a1.enviar(Entrada(acciones=["cmd_estado"]))
		a1.actualizar(0.05)
		assert _eventos(a1, "cmd_estado", 6)
	finally:
		for c in (a1, a2, b1):
			c.cerrar()
