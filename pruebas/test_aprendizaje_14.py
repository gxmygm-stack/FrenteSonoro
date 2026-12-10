"""Todas las pruebas que tocan opciones piden data_temporal antes que app_robot, para no escribir en data/config de verdad.

1.4.0, aprendizaje, ayuda y personalización inicial: asistente de primera vez, ayuda F1 en todos los menús, campo de
tiro y retos de oído con medallas, glosario, repetir instrucción, pistas, dificultad adaptativa, ayudas que se retiran
y registro para probadores."""
import json
import shutil
import sys
from pathlib import Path

import pygame
import pytest

RAIZ = Path(__file__).resolve().parent.parent


def tecla(app, k, mod=0, u=""):
	app.paso(1 / 60, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode=u, scancode=0),
					  pygame.event.Event(pygame.KEYUP, key=k, mod=mod, unicode=u, scancode=0)])


def frames(app, n, dt=1 / 60):
	for _ in range(n):
		app.paso(dt, [])


@pytest.fixture
def data_completa(tmp_path, monkeypatch):
	"""Copia de data con campañas y packs, para recorrer todos los menús sin tocar la de verdad."""
	destino = tmp_path / "data"
	for sub in ("datos", "mapas", "misiones", "idiomas", "voces", "docs", "campanas"):
		if (RAIZ / "data" / sub).is_dir():
			shutil.copytree(RAIZ / "data" / sub, destino / sub)
	(destino / "sonidos").mkdir(parents=True)
	shutil.copy(RAIZ / "data" / "sonidos" / "catalogo.json", destino / "sonidos" / "catalogo.json")
	monkeypatch.setenv("FRENTE_DATA", str(destino))
	from juego.mundo import catalogo
	catalogo._generar_cache.cache_clear()
	yield destino
	catalogo._generar_cache.cache_clear()


# ---------------------------------------------------------------------------------------- ayuda F1 en todos los menús
def _recorrido(sin_ayuda):
	sys.path.insert(0, str(RAIZ / "herramientas"))
	import recorrer_pantallas as rp
	from juego.interfaz import menus

	original = menus.Menu.tecla

	def tecla_espia(self, ev):
		if ev.key == pygame.K_F1:
			ops = self.opciones
			if ops:
				o = ops[self.pos]
				if not menus._txt(o.ayuda).strip() and not menus._txt(self.ayuda).strip():
					sin_ayuda.add(f"{type(self).__name__} «{menus._txt(self.titulo)}»: {menus._txt(o.texto)}")
		return original(self, ev)
	return rp, menus, original, tecla_espia


def test_todas_las_opciones_tienen_ayuda_f1(data_completa, monkeypatch):
	"""Recorre todos los menús del juego (fuera y dentro de la partida) y pulsa F1 en cada opción: todas tienen que
	decir para qué sirven (su ayuda o la del menú), no la explicación genérica de las teclas."""
	sin_ayuda: set = set()
	rp, menus, original, espia = _recorrido(sin_ayuda)
	monkeypatch.setattr(menus.Menu, "tecla", espia)
	from juego.interfaz import pantallas_partida as pp
	from juego.interfaz import partida
	from juego.interfaz.pantallas import MenuPrincipal
	from juego.interfaz.pantallas_aprender import abrir_asistente
	from juego.mundo import catalogo
	r = rp.Recorrido("es")
	app = r.app
	try:
		app.poner(MenuPrincipal(app))
		r.recorrer()
		# El asistente de primera vez, paso a paso.
		a = abrir_asistente(app)
		for _ in range(len(a.PASOS)):
			r.recorrer(1)
			if a.pantalla is None or a.pantalla not in app.pila:
				break
			a.siguiente()
		while len(app.pila) > 1:
			app.quitar(app.pila[-1])
		# Los menús de dentro de la partida.
		j = partida.iniciar_local(app, catalogo.ficha("campo_instruccion"), "conquista", bots=1)
		frames(app, 5)
		nivel = len(app.pila)
		if not hasattr(pp.PantallaFin, "app"):
			# PantallaFin usa self.app antes de llamar a Menu.__init__ (fallo anterior a la 1.4.0, fuera de esta prueba).
			monkeypatch.setattr(pp.PantallaFin, "app", app, raising=False)
		for abrir in (lambda: pp.menu_pausa(app, j), lambda: pp.menu_radio(app, j), lambda: pp.menu_ordenes(app, j),
					  lambda: app.poner(pp.MenuBaliza(app, j)), lambda: pp.menu_acciones(app, j, "pie"), lambda: app.poner(pp.MenuAparicion(app, j)),
					  lambda: app.poner(pp.PantallaFin(app, j))):
			abrir()
			frames(app, 2)
			if len(app.pila) > nivel:
				r.recorrer(1)
			r.volver_a(nivel)
	finally:
		monkeypatch.setattr(menus.Menu, "tecla", original)
		app.cerrar()
	# Los errores al pulsar cada opción los comprueba herramientas/recorrer_pantallas.py; aquí, solo la ayuda F1.
	assert not sin_ayuda, f"{len(sin_ayuda)} opciones sin ayuda F1:\n" + "\n".join(sorted(sin_ayuda)[:80])


# ---------------------------------------------------------------------------------------- asistente
def test_asistente_primera_vez_completo(data_temporal, app_robot):
	from juego.interfaz.pantallas import MenuPrincipal
	from juego.interfaz.pantallas_aprender import PasoAsistente, abrir_asistente
	app = app_robot
	app.poner(MenuPrincipal(app))
	a = abrir_asistente(app, primera_vez=True)
	assert isinstance(app.pila[-1], PasoAsistente)
	assert "Bienvenido" in " ".join(app.voz.registro[-2:])
	tecla(app, pygame.K_RETURN)                    # Empezar
	assert a.PASOS[a.i] == "perfil"
	paso = app.pila[-1]
	nombres = [o.texto for o in paso.opciones]
	paso.pos = nombres.index("Primera vez")
	tecla(app, pygame.K_F1)
	assert "Intro elige este perfil" in app.voz.registro[-1]
	tecla(app, pygame.K_RETURN)                    # elige «Primera vez»
	assert a.PASOS[a.i] == "complementos"
	paso = app.pila[-1]
	for i, o in enumerate(paso.opciones):
		paso.pos = i
		tecla(app, pygame.K_F1)
		assert len(app.voz.registro[-1]) > 20      # cada complemento y cada botón explica para qué sirve
	paso.pos = [o.texto for o in paso.opciones].index("Oigo por un solo oído")
	tecla(app, pygame.K_RETURN)                    # marca el complemento
	paso.pos = next(i for i, o in enumerate(paso.opciones) if str(o.texto).startswith("Aplicar"))
	tecla(app, pygame.K_RETURN)
	assert app.cfg.obtener("general.perfil_activo") == "primera_vez"
	assert app.cfg.obtener("audio.mono") is True
	assert a.PASOS[a.i] == "sonido"
	tecla(app, pygame.K_ESCAPE)                    # Atrás
	assert a.PASOS[a.i] == "complementos"
	a.siguiente()
	assert a.PASOS[a.i] == "sonido"
	# Nivel de ayudas: «muchas».
	a.mostrar(a.PASOS.index("ayudas"))
	paso = app.pila[-1]
	paso.pos = 0
	tecla(app, pygame.K_RIGHT)
	assert app.cfg.obtener("juego.asistencia_punteria") == 3 and app.cfg.obtener("juego.recarga_automatica") is True
	# Saltar: pregunta y cierra.
	paso = app.pila[-1]
	paso.pos = next(i for i, o in enumerate(paso.opciones) if str(o.texto).startswith("Saltar"))
	tecla(app, pygame.K_RETURN)
	app.pila[-1].pos = 0                           # «Sí»
	tecla(app, pygame.K_RETURN)
	assert type(app.pila[-1]).__name__ == "MenuPrincipal"
	assert a.pantalla is None


def test_asistente_desde_opciones_y_al_final_tutoriales(data_temporal, app_robot):
	from juego.interfaz.pantallas import MenuPrincipal, menu_opciones
	app = app_robot
	app.poner(MenuPrincipal(app))
	menu_opciones(app)
	m = app.pila[-1]
	m.pos = [str(o.texto) for o in m.opciones].index("Asistente de configuración inicial")
	tecla(app, pygame.K_RETURN)
	paso = app.pila[-1]
	assert type(paso).__name__ == "PasoAsistente"
	paso.a.mostrar(len(paso.a.PASOS) - 1)
	fin = app.pila[-1]
	fin.pos = 0                                    # Empezar por los tutoriales
	tecla(app, pygame.K_RETURN)
	assert type(app.pila[-1]).__name__ == "MenuTutoriales"


def test_velocidad_de_la_voz():
	from juego.interfaz.pantallas_aprender import aplicar_velocidad_voz

	class SalidaSapi:
		rate = 0

		def set_rate(self, v):
			self.rate = v
	SalidaSapi.__name__ = "SAPI5"

	class App:
		class cfg:
			@staticmethod
			def obtener(k, d=None):
				return 4

		class voz:
			velocidad = 1.0
			salida = None
	App.voz.salida = SalidaSapi()
	assert aplicar_velocidad_voz(App) is True
	assert App.voz.salida.rate == 4 and App.voz.velocidad > 1.0


# ---------------------------------------------------------------------------------------- campo de tiro y retos
def test_reto_logica_y_medallas(data_temporal):
	from juego.nucleo.config import Config
	from juego.simulacion import retos
	for d in retos.retos():
		r = retos.Reto(d, semilla=3)
		while True:
			ronda = r.nueva_ronda()
			if ronda is None:
				break
			assert ronda["sonido"] and ronda["opciones"] and any(o["id"] == ronda["respuesta"] for o in ronda["opciones"])
			assert len(ronda["pos"]) == 3
			r.responder(ronda["respuesta"], 1.0)
		assert r.aciertos == r.total and r.medalla() == "oro"
	r = retos.Reto(retos.reto("arma"), semilla=1)
	ronda = r.nueva_ronda()
	mala = next(o["id"] for o in ronda["opciones"] if o["id"] != ronda["respuesta"])
	bien, pts, correcta = r.responder(mala, 1.0)
	assert not bien and pts == 0 and correcta["id"] == ronda["respuesta"]
	cfg = Config()
	assert retos.guardar_medalla(cfg, "arma", "bronce", 500)
	assert not retos.guardar_medalla(cfg, "arma", "bronce", 400)
	assert retos.guardar_medalla(cfg, "arma", "oro", 1400)
	assert retos.medalla_guardada(Config(), "arma")["medalla"] == "oro"


def test_sonidos_de_los_retos_estan_en_el_catalogo():
	from juego.audio import sonidos
	from juego.simulacion import retos
	claves = {e["clave"] for e in sonidos.catalogo()}
	usados = set()
	for d in retos.retos():
		usados |= set(d.get("sonidos", []))
		usados |= {o["sonido"] for o in d.get("opciones", []) if o.get("sonido")}
	c = retos.datos()["campo_tiro"]
	usados |= {c["sonido_blanco"], c["sonido_acierto"], c["sonido_fallo"], c["sonido_disparo"], "reto_correcto", "reto_incorrecto", "medalla"}
	assert usados <= claves, usados - claves


def test_campo_de_tiro_logica():
	from juego.simulacion import retos
	c = retos.CampoTiro(retos.nivel_campo("recluta"), semilla=2)
	while not c.terminado:
		b = c.nuevo_blanco()
		if b is None:
			break
		assert abs(c.error()) >= 29                # nunca aparece justo delante
		c.girar(c.error() + 30)                    # mal apuntado
		assert c.disparar() == (False, 0)
		c.girar(-30)
		c.avanzar(1.0)
		bien, pts = c.disparar()
		assert bien and pts > 100
	assert c.aciertos == c.total and c.medalla() in ("oro", "plata")
	e = retos.CampoTiro(retos.nivel_campo("elite"), semilla=4)
	e.nuevo_blanco()
	r0 = e.blanco["rumbo"]
	e.avanzar(1.0)
	assert e.blanco["rumbo"] != r0                 # en élite el blanco se mueve
	assert e.avanzar(10.0) == "escapado" and e.blanco is None


def test_pantallas_campo_y_reto(data_temporal, app_robot):
	from juego.interfaz.pantallas import MenuPrincipal
	from juego.interfaz.pantallas_aprender import MenuCampoTiro, PantallaCampoTiro, PantallaReto
	from juego.simulacion import retos
	app = app_robot
	app.poner(MenuPrincipal(app))
	app.poner(MenuCampoTiro(app))
	# Campo de tiro: girar hasta el blanco y disparar.
	p = PantallaCampoTiro(app, retos.nivel_campo("recluta"), semilla=1)
	app.poner(p)
	frames(app, 200)                               # llega el primer blanco
	assert p.campo.blanco is not None
	for _ in range(80):
		if abs(p.campo.error()) <= 3:
			break
		tecla(app, pygame.K_RIGHT if p.campo.error() > 0 else pygame.K_LEFT)
	tecla(app, pygame.K_SPACE)
	assert p.campo.aciertos == 1 and "Blanco" in " ".join(app.voz.registro[-3:])
	tecla(app, pygame.K_ESCAPE)
	assert app.pila[-1] is not p
	# Reto de dirección contestado bien entero: medalla de oro guardada en el perfil.
	r = PantallaReto(app, retos.reto("direccion"), semilla=5)
	app.poner(r)
	for _ in range(r.r.total):
		frames(app, 2)
		buena = r.r.actual["respuesta"]
		r.pos = next(i for i, o in enumerate(r.opciones) if o.texto == retos.texto(next(x for x in r.r.actual["opciones"] if x["id"] == buena)))
		tecla(app, pygame.K_RETURN)
	assert r not in app.pila
	assert app.cfg.obtener("perfil")["medallas_retos"]["direccion"]["medalla"] in ("oro", "plata")
	assert "Medalla" in " ".join(app.voz.registro[-3:])


# ---------------------------------------------------------------------------------------- glosario
def test_glosario_bilingue_y_navegable(data_temporal, app_robot):
	from juego.interfaz.pantallas_aprender import MenuGlosario
	from juego.nucleo import i18n
	from juego.simulacion import aprendizaje
	d = json.loads((RAIZ / "data" / "datos" / "glosario.json").read_text(encoding="utf-8"))
	for t in d["terminos"]:
		assert t["es"]["termino"] and t["es"]["definicion"] and t["es"]["ejemplo"]
		assert t["en"]["term"] and t["en"]["definition"] and t["en"]["example"]
	terminos = aprendizaje.glosario()
	assert len(terminos) >= 40 and any(e["termino"] == "Flanquear" for e in terminos)
	assert aprendizaje.buscar("ticket")
	app = app_robot
	app.poner(MenuGlosario(app))
	m = app.pila[-1]
	tecla(app, pygame.K_s, u="s")
	assert app.voz.registro[-1].lower().startswith(("sigilo", "subfusil", "supresión"))
	tecla(app, pygame.K_F1)
	assert len(app.voz.registro[-1]) > 30
	tecla(app, pygame.K_RETURN)
	assert type(app.pila[-1]).__name__ == "Dialogo"
	del m
	i18n.cargar("en")
	try:
		assert any(e["termino"] == "Flank" for e in aprendizaje.glosario())
	finally:
		i18n.cargar("es")


# ---------------------------------------------------------------------------------------- repetir instrucción y pistas
def _partida(app, modo="entrenamiento", **k):
	from juego.interfaz import partida
	from juego.interfaz.menus import Menu
	from juego.mundo import catalogo
	app.pila.append(Menu(app, "base", []))
	j = partida.iniciar_local(app, catalogo.ficha("campo_instruccion"), modo, bots=0, **k)
	j.aparecer("base", "asalto")
	frames(app, 20, 1 / 30)
	return j


def test_repetir_instruccion_y_pista_en_tutorial(data_temporal, app_robot):
	from juego.interfaz import tutoriales
	app = app_robot
	t = tutoriales.Tutorial(tutoriales.TUTORIALES[0])
	j = _partida(app, tutorial=t)
	frames(app, 10, 1 / 30)
	assert getattr(t, "_explicado", False)         # el primer paso explica Mayúsculas K y Mayúsculas O
	tecla(app, pygame.K_k, pygame.KMOD_SHIFT)
	assert app.voz.registro[-1].startswith("Última instrucción: Paso 1 de")
	tecla(app, pygame.K_o, pygame.KMOD_SHIFT)
	assert "paso" in app.voz.registro[-1].lower()
	# Pista proactiva: sin avanzar el tiempo configurado.
	app.cfg.poner("avisos.pistas_contextuales", 1)
	n = j.guia.pistas
	j.guia.t_progreso = j.guia.t_activo - 61
	frames(app, 2, 1 / 30)
	assert j.guia.pistas == n + 1
	app.cfg.poner("avisos.pistas_contextuales", 0)
	j.guia.t_progreso = j.guia.t_activo - 600
	frames(app, 2, 1 / 30)
	assert j.guia.pistas == n + 1                  # desactivadas: ninguna más


def test_repetir_orden_de_radio_y_objetivo_de_mision(data_temporal, app_robot):
	app = app_robot
	j = _partida(app, "conquista")
	j.guia.al_evento({"tipo": "radio", "quien": 999, "quien_nombre": "Sargento", "quien_equipo": j.yo.get("equipo"), "mensaje": "defended"})
	tecla(app, pygame.K_k, pygame.KMOD_SHIFT)
	assert "Orden por radio de Sargento" in app.voz.registro[-1]
	j.guia.al_evento({"tipo": "mision_objetivo", "indice": 1, "total": 3, "descripcion": "Destruye el depósito."})
	tecla(app, pygame.K_k, pygame.KMOD_SHIFT)
	assert "Objetivo 2 de 3: Destruye el depósito." in app.voz.registro[-1]
	clave, texto = j.guia.elegir_pista()
	assert clave in ("conquista", "quieto") and texto


def test_teclas_nuevas_sin_choques_y_con_mando():
	from juego.interfaz.teclado import Teclado
	tk = Teclado()
	assert tk.accion_de(pygame.K_k, pygame.KMOD_SHIFT, ("general", "pie")) == "repetir_instruccion"
	assert tk.accion_de(pygame.K_o, pygame.KMOD_SHIFT, ("general", "pie")) == "pista"


# ---------------------------------------------------------------------------------------- dificultad adaptativa
def test_dificultad_adaptativa_dentro_de_limites():
	from juego.ia import adaptativa
	assert adaptativa.decidir(4, 0, 120, [2, 5], 0.03) < 0     # cae mucho: más fácil
	assert adaptativa.decidir(0, 3, 120, [2, 5], 0.03) > 0     # no cae y abate: más difícil
	assert adaptativa.decidir(0, 0, 120, [2, 5], 0.03) == 0    # no hace nada: igual
	p = adaptativa.aplicar({"reaccion_s": 1.0, "error_minimo_grados": 2.0, "proporcion_bots": 1.0}, 0.1, ["reaccion_s", "error_minimo_grados", "proporcion_bots"])
	assert p["reaccion_s"] == pytest.approx(0.9) and p["error_minimo_grados"] == pytest.approx(1.8) and p["proporcion_bots"] == 1.0


def test_dificultad_adaptativa_en_partida(sim_valle):
	from juego.ia.bots import Comandante
	sim = sim_valle
	sim.opciones["ia_ajustes"] = {"adaptativa": True}
	c = Comandante(sim, "normal")
	assert c.adaptativa is not None
	yo = sim.añadir_soldado("Prueba", "A", False, "asalto")
	c.crear_bots("B", 2)
	base = c.perfil("B")["reaccion_s"]
	margen = c.adaptativa.margen
	for _ in range(40):                            # cae una y otra vez: el enemigo se suaviza, sin pasar del margen
		yo.muertes += 2
		yo.ultimo_daño = -999.0
		c.adaptativa.paso(31.0)
	assert c.adaptativa.nivel == pytest.approx(-margen)
	assert c.perfil("B")["reaccion_s"] == pytest.approx(base * (1 + margen))
	assert c.adaptativa.avisos and c.adaptativa.avisos[0][0] == "mas_facil"
	assert c.perfil("A")["reaccion_s"] == pytest.approx(base)   # el equipo de la persona no cambia


# ---------------------------------------------------------------------------------------- ayudas que se retiran
def test_ayudas_que_se_retiran_y_se_reactivan(data_temporal):
	from juego.nucleo.config import Config
	from juego.simulacion import aprendizaje
	cfg = Config()
	cfg.poner("juego.recarga_automatica", True)
	assert aprendizaje.tras_partida(cfg, {"victoria": True, "bajas": 1, "caidas": 0}) == []   # opción apagada: nada
	cfg.poner("juego.retirar_ayudas", True)
	for _ in range(2):
		assert not aprendizaje.tras_partida(cfg, {"victoria": True, "bajas": 1, "caidas": 1})
	avisos = aprendizaje.tras_partida(cfg, {"victoria": True, "bajas": 1, "caidas": 1})
	assert avisos and "recarga automática" in avisos[0] and "Opciones" in avisos[0]
	assert cfg.obtener("juego.recarga_automatica") is False
	assert aprendizaje.nombres_retiradas(cfg) == ["la recarga automática"]
	assert aprendizaje.reactivar(cfg) == 1 and cfg.obtener("juego.recarga_automatica") is True
	# Una derrota corta la racha.
	aprendizaje.tras_partida(cfg, {"victoria": True})
	aprendizaje.tras_partida(cfg, {"victoria": True})
	aprendizaje.tras_partida(cfg, {"victoria": False})
	assert not aprendizaje.tras_partida(cfg, {"victoria": True})
	assert cfg.obtener("juego.recarga_automatica") is True


# ---------------------------------------------------------------------------------------- registro para probadores
def test_registro_de_pruebas_anonimo(data_temporal, app_robot):
	from juego.interfaz.menus import Menu, Opcion
	from juego.nucleo import registro_pruebas as rp
	app = app_robot
	rp.activar(False)
	rp.evento("nada")                              # apagado: no escribe
	rp.activar(True)
	try:
		archivo = rp.archivo()
		m = Menu(app, "Menú de prueba", [Opcion("Uno", lambda: None, "ayuda"), Opcion("Dos", lambda: None, "ayuda")])
		app.poner(m)
		for _ in range(rp.MENU_PULSACIONES + 2):
			tecla(app, pygame.K_DOWN)
		tecla(app, pygame.K_RETURN)
		j = _partida(app, "conquista")
		j._accion("contactos", "pie")
		j.guia.al_evento({"tipo": "muerte", "victima": j.jid, "arma": "caida"})
		rp.evento("partida_fin", nombre="Pepe", ayudas={"contactos": 1})
		lineas = rp.leer(archivo)
	finally:
		rp.activar(False)
	tipos = [x["tipo"] for x in lineas]
	assert "sesion" in tipos and "menu_atasco" in tipos and "partida_inicio" in tipos and "muerte" in tipos
	assert next(x for x in lineas if x["tipo"] == "muerte")["causa"] == "caida"
	assert all("nombre" not in x for x in lineas)  # nada personal
	assert archivo.parent.name == "logs" and archivo.name.startswith("pruebas_")


def test_guia_de_pruebas_y_docs():
	guia = (RAIZ / "docs" / "guia_pruebas_con_jugadores.md").read_text(encoding="utf-8")
	assert "Tareas" in guia and "pruebas_" in guia
