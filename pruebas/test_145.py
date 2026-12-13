"""1.4.5: el aviso de «Todo listo» antes de cerrar para actualizar se oye entero, y al volver a abrir se dice que se ha actualizado."""
import time

import pytest


def _instalacion_simulada(app, monkeypatch):
	from juego.interfaz import pantallas
	from juego.servicios import actualizador as act
	from juego.interfaz.menus import Menu, Opcion
	app.poner(Menu(app, "Menú principal de prueba", [Opcion("Jugar", lambda: None)]))   # en el juego siempre hay uno debajo
	lanzado = []
	monkeypatch.setattr(act, "descargar_y_preparar", lambda cfg, info, progreso=None, cancelado=None: "instalar.bat")
	monkeypatch.setattr(act, "puede_instalar", lambda cfg: True)
	monkeypatch.setattr(act, "lanzar_sustitucion", lambda bat: lanzado.append((bat, time.monotonic())))
	dichos = []
	original = app.voz.decir
	monkeypatch.setattr(app.voz, "decir", lambda t, *a, **k: (dichos.append((str(t), time.monotonic())), original(t, *a, **k)))
	info = act.InfoActualizacion("9.9.9", "x.zip", "https://ejemplo.invalid/x.zip", "0" * 64, 100 * 2 ** 20)
	pantallas._resultado_actualizacion(app, {"info": info, "url": "https://ejemplo.invalid/m.json"}, True)
	next(o for o in app.pila[-1].opciones if "Actualizar" in str(o.texto)).accion()
	espera = app.pila[-1]
	espera.hilo.join(3)
	return lanzado, dichos


def test_antes_de_cerrar_para_actualizar_deja_terminar_el_aviso(app_robot, monkeypatch):
	app = app_robot
	app.corriendo = True
	lanzado, dichos = _instalacion_simulada(app, monkeypatch)
	app.paso(1 / 60, [])                                     # acaba la descarga: dice «Todo listo...»
	todo = [(t, m) for t, m in dichos if t.startswith("Todo listo")]
	assert todo and "9.9.9" in todo[0][0] and "vuelve a abrirse solo" in todo[0][0]
	assert type(app.pila[-1]).__name__ == "EsperaCierre"
	assert not lanzado and app.corriendo                     # antes se cerraba en este mismo fotograma y el lector no lo decía
	app.voz.ocupada_hasta = time.monotonic() + 60            # el lector sigue hablando: no cierra
	segundos = 0.0
	while segundos < 5 and not lanzado:
		app.paso(1 / 10, [])
		segundos += 1 / 10
	assert not lanzado and app.corriendo
	app.voz.ocupada_hasta = 0.0                              # ha terminado de hablar: ahora sí
	app.paso(1 / 10, [])
	assert lanzado and lanzado[0][0] == "instalar.bat"
	assert not app.corriendo


def test_si_el_lector_no_avisa_de_que_termina_cierra_igual_al_cabo_de_un_rato(app_robot, monkeypatch):
	app = app_robot
	app.corriendo = True
	lanzado, _ = _instalacion_simulada(app, monkeypatch)
	app.paso(1 / 60, [])
	app.voz.ocupada_hasta = time.monotonic() + 3600
	for _ in range(130):
		app.paso(1 / 10, [])
	assert lanzado and not app.corriendo


def test_las_teclas_no_cortan_la_espera(app_robot, monkeypatch):
	import pygame
	app = app_robot
	app.corriendo = True
	lanzado, _ = _instalacion_simulada(app, monkeypatch)
	app.paso(1 / 60, [])
	espera = app.pila[-1]
	espera.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
	assert app.pila[-1] is espera and not lanzado


def test_al_volver_a_abrir_dice_que_se_ha_actualizado():
	from juego import VERSION
	from juego.servicios import actualizador as act
	cfg = act.configuracion_por_defecto(VERSION)
	m = act.mensaje_tras_actualizar(cfg, ["main.py", act.ARGUMENTO_TRAS_ACTUALIZAR])
	assert m.startswith(f"Juego actualizado a la versión {VERSION}.") and "Novedades de esta versión" in m
	assert act.mensaje_tras_actualizar(cfg, ["main.py"]) is None          # un arranque normal no lo dice


# ---------------------------------------------------------------------- munición (foro: «disparo, recargo y la munición sigue igual»)
def _soldado_en_base(sim, clase="asalto"):
	s = sim.añadir_soldado("Jugador", "A", False, clase)
	sim.aparecer(s, "", clase)
	b = sim.mapa.bases["A"]["pos"]
	s.pos = [b[0] + 5, b[1], sim.mapa.altura(b[0] + 5, b[1])]
	return s


def _segundos(sim, n):
	for _ in range(int(n * 30)):
		sim.paso()


def test_las_granadas_tienen_el_tope_de_la_clase():
	from juego.simulacion.entidades import ranuras_de_clase
	from juego.simulacion import datos
	for clase, c in datos.clases().items():
		for r in ranuras_de_clase(clase, "", "eeuu"):
			if datos.generico(r.arma) == "granada":
				n = int(c.get("granadas", 2))
				assert r.cargador + r.reserva == n
				r.cargador, r.reserva = 0, 0
				while r.reponer():
					pass
				assert r.cargador + r.reserva == n, clase          # antes, el tope del arma: 4 granadas para todos


def test_junto_a_la_caja_la_municion_baja_y_vuelve_poco_a_poco(sim_valle):
	sim = sim_valle
	s = _soldado_en_base(sim, "asalto")
	g = next(r for r in s.ranuras if r.de_un_uso)
	fusil = s.ranuras[0]
	total_g = g.cargador + g.reserva
	g.cargador, g.reserva = 0, g.reserva                      # ha tirado la que tenía en la mano
	fusil.reserva -= 2 * int(fusil.datos["cargador"])
	reserva = fusil.reserva
	_segundos(sim, 2.5)
	assert fusil.reserva == reserva and g.cargador == 0        # antes, en 2 segundos ya estaba todo repuesto
	subidas, granada_en = [], None
	for i in range(int(14 * 30)):
		previa = fusil.reserva
		sim.paso()
		if fusil.reserva != previa:
			subidas.append(sim.t)
		if granada_en is None and g.cargador > 0:
			granada_en = sim.t
	assert len(subidas) == 2 and subidas[1] - subidas[0] >= 3.9   # un cargador cada 4 segundos
	assert granada_en is not None and granada_en - subidas[0] >= 3.9   # la granada tarda más que un cargador
	assert g.cargador + g.reserva == total_g
	eventos = [e for e in sim.sacar_eventos() if e.get("tipo") == "reabastecido"]
	assert eventos and eventos[0]["donde"] == "base" and eventos[-1]["lleno"]
	assert all(r.llena for r in s.ranuras)


def test_lejos_de_la_caja_no_se_repone(sim_valle):
	sim = sim_valle
	s = _soldado_en_base(sim, "asalto")
	b = sim.mapa.bases["A"]["pos"]
	s.pos = [b[0] + 400, b[1], sim.mapa.altura(b[0] + 400, b[1])]
	sim.banderas.clear()
	s.ranuras[0].reserva = 0
	_segundos(sim, 12)
	assert s.ranuras[0].reserva == 0


def test_disparar_y_recargar_gastan_municion(sim_valle):
	from juego.simulacion.entidades import Entrada
	sim = sim_valle
	s = _soldado_en_base(sim, "asalto")
	r = s.ranuras[0]
	antes = r.cargador + r.reserva
	for _ in range(20):
		sim.entrada(s.id, Entrada(disparo=True))
		sim.paso()
	sim.entrada(s.id, Entrada(acciones=["recargar"]))
	_segundos(sim, 1)
	assert r.cargador + r.reserva < antes


# ---------------------------------------------------------------------- BAR (foro: sonaba como una voz que dice «five»)
def test_el_disparo_de_la_bar_es_la_grabacion_nueva():
	import soundfile as sf
	from pathlib import Path
	raiz = Path(__file__).resolve().parent.parent / "data" / "sonidos" / "packs" / "real_cc0"
	# 1.4.8: un solo disparo por toma (antes eran trozos de ráfaga de 0,9 s); quedan las tomas que da la grabación.
	tomas = sorted(raiz.glob("disparo_bar*.ogg"))
	assert tomas
	for t in tomas:
		assert 0.3 < sf.info(str(t)).duration < 1.2, t.name
	creditos = (raiz / "CREDITOS.md").read_text(encoding="utf-8")
	bloque = creditos.split("## disparo_bar.ogg")[1].split("## ")[0]
	assert "Christian.Combrinck" in bloque and "craigsmith" not in bloque.split("- Nota")[0]


# ---------------------------------------------------------------------- bombas (foro: silbido en la cabeza del piloto, explosión que no se oía)
def test_el_silbido_de_la_bomba_lo_oyen_los_de_tierra_y_no_el_piloto(sim_valle):
	from juego.red import instantanea
	from juego.simulacion.entidades import Proyectil
	sim = sim_valle
	piloto = sim.añadir_soldado("Piloto", "A", False, "asalto")
	abajo = sim.añadir_soldado("Abajo", "A", False, "asalto")
	enemigo = sim.añadir_soldado("Enemigo", "B", False, "asalto")
	for s in (piloto, abajo, enemigo):
		s.vivo = True
	piloto.pos, abajo.pos, enemigo.pos = [0, 0, 150], [10, 0, 0], [30, 0, 0]
	p = Proyectil(sim.nuevo_id(), "bomba_caza", [0, 0, 120], [0, 0, -20], piloto.id, "A")
	sim.proyectiles[p.id] = p
	def ids(s):
		return [x["id"] for x in instantanea.construir(sim, s.id)["proyectiles"]]
	assert p.id not in ids(piloto)
	assert p.id in ids(abajo)                                  # antes, solo los enemigos
	assert p.id in ids(enemigo)


def test_soltar_la_bomba_suena_a_enganche_para_el_piloto(app_robot, monkeypatch):
	from juego.interfaz.audio_mundo import AudioMundo
	from juego.mundo import catalogo
	am = AudioMundo(app_robot, catalogo.construir(catalogo.ficha("valle_del_trigo")), 1)
	sonados = []
	monkeypatch.setattr(am, "sonar", lambda clave, pos=None, *a, **k: sonados.append((clave, pos)))
	am.evento({"tipo": "disparo", "quien": 1, "arma": "bomba_caza", "pos": [0, 0, 150], "equipo": "A"})
	assert [c for c, _ in sonados] == ["cerrojo"]              # antes, el silbido de la bomba dentro de la cabeza
	sonados.clear()
	am.evento({"tipo": "disparo", "quien": 2, "arma": "bomba_caza", "pos": [0, 0, 150], "equipo": "A"})
	assert sonados == []                                       # los demás oyen el silbido con la bomba, no arriba en el avión


# ---------------------------------------------------------------------- baliza y mando (foro)
def test_la_baliza_suena_cerca_en_la_direccion_del_punto():
	import math
	from juego.interfaz.juego import PantallaJuego
	p = PantallaJuego.pos_baliza((0.0, 0.0, 0.0), (300.0, 400.0, 0.0))
	assert abs(math.dist(p, (0, 0, 0)) - PantallaJuego.BALIZA_MAX_M) < 1e-6
	assert abs(math.atan2(p[1], p[0]) - math.atan2(400, 300)) < 1e-9
	assert PantallaJuego.pos_baliza((0, 0, 0), (3.0, 4.0, 0.0)) == (3.0, 4.0, 0.0)


def test_quien_invertia_el_avion_conserva_la_palanca_invertida(data_temporal):
	import json
	from juego.nucleo import config, rutas
	ruta = rutas.config() / "opciones.json"
	ruta.parent.mkdir(parents=True, exist_ok=True)
	ruta.write_text(json.dumps({"juego": {"invertir_cabeceo_avion": True}}), encoding="utf-8")
	c = config.Config()
	assert c.obtener("mando.invertir_avion") is True
	ruta.write_text(json.dumps({"juego": {"invertir_cabeceo_avion": False}}), encoding="utf-8")
	assert config.Config().obtener("mando.invertir_avion") is False


def test_la_palanca_del_avion_se_invierte_con_su_opcion():
	from juego.interfaz import mando as M

	class Falso:
		activo = True
		pulsados = set()

		def __init__(self, inv):
			self.cfg = type("C", (), {"obtener": lambda _s, k, d=None: {"mando.invertir_avion": inv}.get(k, d)})()

		def eje(self, n):
			return {"ly": -1.0}.get(n, 0.0)                      # palanca izquierda hacia delante

		def gatillo(self, n):
			return False
	assert M.entrada_analogica(Falso(False), "avion", False, False, 120, 0.03)["cabeceo"] > 0      # sube el morro
	assert M.entrada_analogica(Falso(True), "avion", False, True, 120, 0.03)["cabeceo"] < 0        # como en los simuladores


# ---------------------------------------------------------------------- heridos (vigilar_voz: «Te arrastran a cubierto», «Te sueltan» sin parar)
def test_un_bot_solo_agarra_al_herido_que_va_a_rescatar(sim_valle):
	from juego.mundo import catalogo
	from juego.simulacion import heridas, modos
	from juego.simulacion.simulacion import Simulacion
	sim = Simulacion(catalogo.construir(catalogo.ficha("valle_del_trigo")), modos.crear("conquista"), {"tickets": 100, "heridas": True}, semilla=1)
	herido = sim.añadir_soldado("Herido", "A", False, "asalto")
	bot = sim.añadir_soldado("Bot", "A", True, "medico")
	enemigo = sim.añadir_soldado("Enemigo", "B", True, "asalto")
	for o in (herido, bot, enemigo):
		sim.aparecer(o, "", "")
	sim.dañar_soldado(herido, 20, enemigo, "kar98k", enemigo.pos)           # como en test_orientacion_140: primero herido
	sim.dañar_soldado(herido, herido.vida + 5, enemigo, "kar98k", enemigo.pos)
	assert herido.incapacitado
	bot.pos = [herido.pos[0] + 0.5, herido.pos[1], herido.pos[2]]
	assert heridas.usar(sim, bot) is False and herido.arrastrado_por is None     # «usar» para otra cosa: no lo agarra
	bot.agarrar_a = herido.id
	assert heridas.usar(sim, bot) is True and herido.arrastrado_por == bot.id
	assert heridas.usar(sim, bot) is True and herido.arrastrado_por is None      # soltarlo sí puede siempre
	assert heridas.usar(sim, bot) is False                                      # y no lo vuelve a agarrar sin querer
	persona = sim.añadir_soldado("Persona", "A", False, "asalto")
	sim.aparecer(persona, "", "")
	persona.pos = [herido.pos[0], herido.pos[1] + 0.6, herido.pos[2]]
	assert heridas.usar(sim, persona) is True                                   # la persona agarra como siempre
