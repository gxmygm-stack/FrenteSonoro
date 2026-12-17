"""Arrancar partidas: sin conexión (con bots), misiones, tutoriales y en red (unirse o crear un servidor)."""
from __future__ import annotations

import threading

import pygame

from .. import VERSION
from ..ia.bots import Comandante
from ..mundo import catalogo
from ..nucleo import registro
from ..nucleo.i18n import tr
from ..red.fuente import FuenteLocal, FuenteRemota
from ..simulacion import datos, modos
from ..simulacion.simulacion import Simulacion
from .juego import PantallaJuego

log = registro.log("partida")


def _cargando(app, texto: str) -> None:
	app.voz.decir(texto, True, 3)
	app.musica.poner("carga")
	pygame.event.pump()


def poner_naciones(ficha_mapa: dict, naciones: dict) -> dict:
	"""Una copia de la ficha con los ejércitos elegidos en cada equipo («A»/«B» -> id de nación; vacío = el del mapa).
	Si algún ejército es de Vietnam, el mapa lleva helipuertos."""
	import copy
	f = copy.deepcopy(ficha_mapa)
	eqs = f.setdefault("equipos", {})
	for eq, n in naciones.items():
		if n and datos.nacion(n):
			eqs[eq] = dict(eqs.get(eq, {}), nacion=n, nombre=datos.nacion(n).get("nombre", n))
			eqs[eq].pop("vehiculos", None)
	if any(datos.nacion(e.get("nacion", "")).get("vehiculos", {}).get("helicoptero") for e in eqs.values()):
		f["helicopteros"] = True                   # algún ejército tiene helicópteros: helipuertos en las bases

	return f


def iniciar_local(
app, ficha_mapa: dict, modo_id: str = "conquista", bots: int | None = None, dificultad: str | None = None, tickets: int | None = None,
				  equipo: str = "A", clase: str = "asalto", mision: dict | None = None, tutorial=None, tiempo_limite: float = 0.0,
				  escala: float = 1.0, hora: str = "dia", clima: str = "despejado", reaparicion: float = 6.0, permitidos: str = "todos",
				  peloton: int = 3, campana: dict | None = None, naciones: dict | None = None) -> PantallaJuego | None:
	cfg = app.cfg
	bots = cfg.obtener("juego.bots_por_equipo", 12) if bots is None else bots
	dificultad = dificultad or cfg.obtener("juego.dificultad", "normal")
	tickets = tickets or cfg.obtener("juego.tickets", 200)
	_cargando(app, tr("Preparando {m}...").format(m=ficha_mapa.get("nombre", "")))
	try:
		if naciones:
			ficha_mapa = poner_naciones(ficha_mapa, naciones)
		if escala and escala != 1.0:

			ficha_mapa = dict(ficha_mapa, tamano=min(4000, int(float(ficha_mapa.get("tamano", 1000)) * escala)),
							  id=f"{ficha_mapa.get('id', 'mapa')}_x{escala}")
		mapa = catalogo.construir(ficha_mapa)
		eras = {datos.nacion(e.get("nacion", "")).get("era", "") for e in ficha_mapa.get("equipos", {}).values()}
		if getattr(app, "musica", None) is not None:
			app.musica.era = next((e for e in eras if e and e != "segunda_guerra"), "segunda_guerra" if "segunda_guerra" in eras else "")

		modo = modos.crear("mision" if mision else modo_id, mision)
		opciones = {"tickets": tickets, "dificultad": dificultad, "fuego_amigo": cfg.obtener("juego.fuego_amigo", False),
					"daño_jugador": cfg.obtener("juego.daño_jugador", 1.0), "heridas": cfg.obtener("combate.heridas", True),
					"reparacion_realista": cfg.obtener("combate.reparacion_realista", False),
					"buscan_mandos": cfg.obtener("combate.buscan_mandos", False),
					"prisioneros": cfg.obtener("combate.prisioneros", True),
					"segundos_herido": cfg.obtener("combate.segundos_herido", 25), "tiempo_limite": tiempo_limite, "hora": hora, "clima": clima,
					"reaparicion": reaparicion, "permitidos": permitidos, "ia_ajustes": dict(cfg.obtener("ia", {}) or {})}

		sim = Simulacion(mapa, None, opciones, semilla=pygame.time.get_ticks() or 1)
		ia = Comandante(sim, dificultad)
		jugador = sim.añadir_soldado(cfg.obtener("general.nombre_jugador", "Soldado") or "Soldado", equipo, False, clase)
		jugador.escuadra = 1
		if opciones.get("buscan_mandos"):
			# 1.4.11 (foro, tyrion-lannister): tu rango, por tu experiencia, hace que el enemigo te busque más.
			try:
				from ..comunidad import progreso
				est = progreso.Registro.local().jugador(jugador.nombre)
				jugador.__dict__["rango"] = progreso.indice_rango(float(est.get("experiencia", 0)))
			except Exception:
				log.exception("No se pudo leer el rango del jugador")
		otro = "B" if equipo == "A" else "A"
		if mision:
			nb = mision.get("bots", {})
			ia.crear_bots(equipo, max(0, int(nb.get(equipo, bots)) - 1), escuadra_jugador=1, con_jugador=jugador.id, peloton=peloton)
			ia.crear_bots(otro, int(nb.get(otro, bots)))
		elif modo_id != "entrenamiento":
			ia.crear_bots(equipo, max(0, bots - 1), escuadra_jugador=1, con_jugador=jugador.id, peloton=peloton)
			ia.crear_bots(otro, bots)
		sim.poner_modo(modo)
		if mision:
			modo.jugador_id = jugador.id
		fuente = FuenteLocal(sim, jugador.id, ficha_mapa)
	except Exception:
		app.fallo("preparar la partida")
		return None
	nombre_modo = modo.nombre if not mision else tr("Misión")

	def revancha():
		iniciar_local(app, ficha_mapa, modo_id, bots, dificultad, tickets, equipo, clase, mision, None, tiempo_limite, 1.0, hora, clima, reaparicion,
					  permitidos, peloton, campana)
	info = {"nombre_modo": nombre_modo, "briefing": mision.get("briefing", "") if mision else "", "revancha": revancha if tutorial is None else None,
			"tutorial": tutorial, "mision_id": mision.get("id") if mision else None, "campana": campana}
	j = PantallaJuego(app, fuente, info)
	app.poner(j)
	return j


def unirse(app, host: str, puerto: int, espectador: bool = False) -> PantallaJuego | None:
	_cargando(app, tr("Conectando con {h}...").format(h=host))
	try:
		fuente = FuenteRemota(host, puerto, app.cfg.obtener("general.nombre_jugador", "Soldado"), VERSION, clan=app.cfg.obtener("red.clan", ""),
							  espectador=espectador)
	except Exception as e:
		log.warning("No se pudo conectar: %s", e, exc_info=True)
		app.sonar("ui_error")
		app.voz.decir(tr("No se ha podido conectar: {e}").format(e=e), True, 4)
		return None
	app.cfg.poner("red.ultimo_servidor", host)
	app.cfg.poner("red.puerto", int(puerto))
	info = {"nombre_modo": fuente.info.get("nombre_modo") or tr("Partida en red en {s}").format(s=fuente.info.get("servidor", host)),
			"briefing": " ".join(x for x in (fuente.info.get("briefing", ""), fuente.info.get("resumen_reglas", ""), fuente.info.get("parte_guerra", ""),
											 fuente.info.get("eventos", "")) if x)}
	j = PantallaJuego(app, fuente, info)
	app.poner(j)
	return j


_servidor = {"s": None}


def crear_servidor(app, mapas: list[str], modo: str, puerto: int, bots: int, tickets: int, dificultad: str, **extra) -> bool:
	"""Un servidor dentro del propio juego (para LAN). Para uno dedicado, servidor.bat. ``extra``: reglas, cooperativo,
	guerra, admin_clave, grabar (ver juego/red/servidor.py)."""
	from ..red.servidor import Servidor
	try:
		parar_servidor()
		s = Servidor(mapas, modo, puerto, bots, tickets, dificultad, nombre=app.cfg.obtener("general.nombre_jugador", "Soldado"), **extra)
		s.arrancar()
		_servidor["s"] = s
		app.voz.decir(tr("Servidor abierto en el puerto {p}. Otros jugadores de tu red pueden unirse con la dirección de este equipo.").format(p=s.puerto), True)
		return True
	except Exception:
		app.fallo("abrir el servidor")
		return False


def parar_servidor() -> None:
	s = _servidor.get("s")
	if s is not None:
		s.cerrar()
		_servidor["s"] = None


def servidor_activo():
	return _servidor.get("s")


def en_hilo(f, *a) -> threading.Thread:
	h = threading.Thread(target=f, args=a, daemon=True)
	h.start()
	return h


def ver_repeticion(app, ruta) -> PantallaJuego | None:
	"""Vuelve a oír una partida grabada (juego/comunidad/repeticion.py) con la pantalla de la partida."""
	from ..comunidad.repeticion import FuenteRepeticion
	_cargando(app, tr("Preparando la repetición..."))
	try:
		fuente = FuenteRepeticion(ruta)
	except Exception:
		app.fallo("abrir la repetición")
		return None
	info = {"nombre_modo": tr("Repetición: {t}").format(t=fuente.cabecera.get("titulo", "")), "briefing": ""}
	j = PantallaJuego(app, fuente, info)
	app.poner(j)
	return j
