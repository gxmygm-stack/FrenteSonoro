"""Frente Sonoro: arranque del juego.

Orden: registro en data/logs, opciones, ventana y audio, menú principal; después, sin bloquear, la confirmación del
arranque tras una actualización y la búsqueda de versiones nuevas. Un fallo al arrancar se apunta y se avisa.
"""
from __future__ import annotations

import logging
import sys
import threading
import time


def autoprueba() -> int:
	"""Comprobación sin molestar: abre el juego con el sonido real a volumen cero y la voz muda, juega unos segundos una
	partida con bots y escribe el resultado en data/logs/autoprueba.txt. La usa la compilación."""
	import os
	os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
	from juego.nucleo import procesador
	if not procesador.preparar():
		return 1
	from juego.interfaz import app as modulo_app
	from juego.interfaz.voz import Voz
	from juego.nucleo import rutas

	class VozMuda(Voz):
		def __init__(self, *a, **k):
			super().__init__(muda=True)
	modulo_app.Voz = VozMuda
	resultado = []
	try:
		# 1.4.9: lo mismo que hace el arranque normal con los recursos, y cuántos faltan según la lista de la versión.
		from juego.nucleo import retirados
		from juego.servicios import recursos
		borrados = retirados.limpiar()
		colocados, pendientes = recursos.aplicar_pendientes()
		faltan = recursos.que_falta()
		import time
		t0 = time.perf_counter()
		app = modulo_app.App()
		arranque = time.perf_counter() - t0
		# La firma de las actualizaciones tiene que poder comprobarse en el juego compilado (cryptography y sus DLL).
		from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
		from juego.servicios.actualizador import CLAVES_PUBLICAS_ED25519
		Ed25519PublicKey.from_public_bytes(bytes.fromhex(CLAVES_PUBLICAS_ED25519[0]))

		app.motor.general = 0.0
		app.musica.poner_volumen(0.0)
		from juego.interfaz import partida
		from juego.interfaz.menus import Menu
		from juego.mundo import catalogo
		app.pila.append(Menu(app, "autoprueba", []))
		j = partida.iniciar_local(app, catalogo.ficha("valle_del_trigo"), "conquista", bots=8)
		j.aparecer("base", "asalto")
		for _ in range(60 * 5):
			app.paso(1 / 60, [])
			app.motor.general = 0.0
		if arranque > 20:
			raise RuntimeError(f"El juego tarda demasiado en arrancar: {arranque:.1f} s")
		resultado = [f"arranque={arranque:.1f}s", f"numpy={procesador.estado['numpy']}", "firma=ok", f"motor={app.motor.nombre}", f"binaural={app.motor.binaural}", f"salida={'juego' if getattr(app.motor, 'por_el_juego', False) else 'directa'}", f"sonidos_que_faltan={len(app.banco.faltan)}",

					 f"voces={len(app.voces.disponibles)}", f"retirados_borrados={len(borrados)}", f"recursos_colocados={colocados}",
					 f"recursos_pendientes={pendientes}", f"recursos_faltan={len(faltan)}", f"vivo={j.yo.get('vivo')}", f"t={j.f.sim.t:.1f}", "OK"]
		app.cerrar()
		codigo = 0
	except Exception as e:
		import traceback
		resultado = ["ERROR", repr(e), traceback.format_exc()]
		codigo = 1
	(rutas.logs() / "autoprueba.txt").write_text(chr(10).join(resultado), encoding="utf-8")
	return codigo


def main() -> int:
	if "--autoprueba" in sys.argv:
		return autoprueba()
	from juego import NOMBRE, VERSION
	from juego.nucleo import registro
	registro.iniciar(logging.INFO)
	log = registro.log("main")
	log.info("Arranca %s %s con Python %s", NOMBRE, VERSION, sys.version.split()[0])
	from juego.nucleo import procesador
	if not procesador.preparar():                          # numpy oficial o la de procesadores antiguos, antes de cargarla
		procesador.avisar_incompatible(log)
		return 1
	log.info("Procesador: %s", procesador.resumen())
	if getattr(sys, "frozen", False):                   # desde el código fuente no se borra ni se coloca nada
		_esperar_al_anterior(log)                          # 1.4.10: reiniciado tras completar la actualización
		try:
			from juego.nucleo import retirados          # 1.4.9: tomas que una versión quitó y la actualización no borra
			retirados.limpiar()
			from juego.servicios import recursos        # 1.4.9: lo que «Completar la actualización» dejó preparado
			recursos.aplicar_pendientes()
		except Exception:
			log.warning("No se pudieron borrar los recursos retirados", exc_info=True)
	try:
		from juego.interfaz.app import App
		from juego.interfaz.pantallas import MenuPrincipal, buscar_actualizaciones
		from juego.nucleo.i18n import tr
		app = App()
	except Exception:
		log.critical("No se ha podido abrir el juego", exc_info=True)
		try:
			import ctypes
			ctypes.windll.user32.MessageBoxW(None, "No se ha podido abrir Frente Sonoro. El motivo está en data\\logs\\sesion.log.", "Frente Sonoro", 0x10)
		except Exception:
			pass
		return 1
	app.poner(MenuPrincipal(app))
	try:
		from juego.interfaz.pantallas_aprender import aplicar_velocidad_voz
		from juego.nucleo import registro_pruebas
		aplicar_velocidad_voz(app)                         # velocidad de la voz de Windows elegida en el asistente u Opciones
		registro_pruebas.activar(bool(app.cfg.obtener("general.registro_pruebas", False)))
	except Exception:
		log.warning("No se pudo preparar la voz o el registro de pruebas", exc_info=True)
	if app.cfg.obtener("general.primera_vez", True):
		app.cfg.poner("general.primera_vez", False)
		try:
			# Primera vez: el asistente de configuración (idioma, perfil, sonido, voz, ayudas y controles), con F1 en cada opción.
			from juego.interfaz.pantallas_aprender import abrir_asistente
			abrir_asistente(app, primera_vez=True)
		except Exception:
			log.warning("No se pudo abrir el asistente de primera vez", exc_info=True)
			app.voz.decir(tr("Bienvenido a {n}. Flechas para moverte por los menús, Intro para elegir, F1 para la ayuda de cada opción.").format(n=NOMBRE), False, 2, 30)


	def tras_arrancar():
		time.sleep(5)
		try:
			from juego.servicios import actualizador as act
			cfg = act.configuracion_por_defecto(VERSION)
			msg = act.leer_resultado_anterior(cfg) or act.mensaje_tras_actualizar(cfg)
			if msg:
				app.voz.decir(msg, False, 2, 30)
			act.confirmar_arranque(cfg)
		except Exception:
			log.warning("No se pudo confirmar el arranque", exc_info=True)
		try:
			# Una vez por versión (mirar las huellas de unos 5000 archivos lleva unos segundos): si todo está bien, se
			# apunta y no se vuelve a mirar hasta la versión siguiente.
			from juego.servicios import recursos
			if app.cfg.obtener("general.recursos_comprobados", "") == VERSION:
				return
			faltan = recursos.que_falta()
			if not faltan:
				app.cfg.poner("general.recursos_comprobados", VERSION)
			else:
				# 1.4.10: se descarga solo, en cuanto se vuelve al menú principal (MenuPrincipal.actualizar), sin pedirlo.
				app.recursos_faltan = faltan
				app.recursos_auto = True
		except Exception:
			log.warning("No se pudieron comprobar los recursos", exc_info=True)

	threading.Thread(target=tras_arrancar, daemon=True, name="confirmar-arranque").start()
	if app.cfg.obtener("general.comprobar_actualizaciones", True) and "--sin-actualizar" not in sys.argv:
		try:
			buscar_actualizaciones(app, manual=False)
		except Exception:
			log.warning("No se pudo buscar actualizaciones", exc_info=True)
	app.bucle()
	return 0


def _esperar_al_anterior(log) -> None:
	"""«--tras-completar=PID»: el juego se ha reiniciado solo tras completar la actualización. Espera (como mucho 20
	segundos) a que se cierre el anterior, para poder colocar los archivos que este tenía abiertos."""
	for a in sys.argv[1:]:
		if a.startswith("--tras-completar="):
			try:
				import ctypes
				pid = int(a.split("=", 1)[1])
				k = ctypes.windll.kernel32
				h = k.OpenProcess(0x00100000, False, pid)            # SYNCHRONIZE
				if h:
					t0 = time.monotonic()
					k.WaitForSingleObject(h, 20000)
					k.CloseHandle(h)
					log.info("Reiniciado tras completar la actualización: el juego anterior tardó %.1f s en cerrarse", time.monotonic() - t0)
			except Exception:
				log.warning("No se pudo esperar al juego anterior", exc_info=True)


if __name__ == "__main__":
	sys.exit(main())
