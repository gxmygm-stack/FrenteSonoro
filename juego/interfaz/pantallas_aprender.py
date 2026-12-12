"""Aprendizaje, ayuda y personalización inicial (1.4.0):

- ``Asistente``: el asistente de primera vez, paso a paso (idioma, perfil, complementos, sonido y auriculares, voz,
  nivel de ayudas, teclado o mando), con «Siguiente», «Atrás» y «Saltar» y una ayuda F1 detallada en cada opción. Se
  abre solo la primera vez (main.py) y cuando se quiera desde Opciones, «Asistente de configuración inicial».
- ``MenuCampoTiro``: el campo de tiro (``PantallaCampoTiro``) y los retos de oído (``PantallaReto``), con puntuación
  hablada y medallas guardadas en el perfil. Lógica en juego/simulacion/retos.py y datos en data/datos/retos.json.
- ``MenuGlosario``: el glosario militar navegable (data/datos/glosario.json).
- ``reactivar_ayudas``: vuelve a poner las ayudas que se retiraron solas.
"""
from __future__ import annotations

import time

import pygame

from ..nucleo import i18n, registro, registro_pruebas
from ..nucleo.i18n import es, tr
from ..simulacion import aprendizaje, retos
from .menus import Dialogo, EntradaTexto, Menu, Opcion, Pantalla, _txt, ajuste, confirmar

log = registro.log("pantallas_aprender")

# Ayuda de cada complemento de perfil (data/datos/perfiles.json no trae descripción y herramientas/crear_perfiles.py lo
# regenera, así que se explica aquí). Si el JSON trae una descripción, se usa esa.
AYUDA_COMPLEMENTOS = {
	"mano_izquierda": es("Para jugar solo con la mano izquierda: las teclas importantes se juntan alrededor de W, A, S y D, el acento abre la lista de "
						 "todas las acciones y Mayúsculas, Control y Alt se pulsan y se sueltan antes de la otra tecla, sin tener que mantenerlas. "
						 "En el mando, todo cabe en la mitad izquierda."),
	"mano_derecha": es("Para jugar solo con la mano derecha: el teclado numérico mueve, gira, dispara y recarga, y Mayúsculas, Control y Alt se pulsan "
					   "y se sueltan antes de la otra tecla. En el mando, todo cabe en la mitad derecha."),
	"mando_adaptativo": es("Para el mando adaptativo de Xbox o pulsadores: se anda y se gira con la cruceta en vez de con las palancas, los gatillos "
						   "cuentan con poca presión, correr y disparar se activan con una pulsación y se paran con otra, y se aceptan varios "
						   "mandos a la vez para que otra persona te ayude."),
	"un_oido": es("Si oyes por un solo oído: todo suena por los dos lados, un tono agudo o grave marca si algo viene de la derecha o de la "
				  "izquierda, y la voz dice también de dónde vienen los disparos."),
	"altavoces": es("Si juegas con altavoces y no con auriculares: se quita el sonido envolvente HRTF, que solo funciona bien con auriculares, y la "
					"voz dice de dónde vienen los disparos."),
	"braille": es("Si usas una línea braille: a la línea va solo lo esencial de cada mensaje y los avisos se separan un poco más para que te dé "
				  "tiempo a leerlos."),
	"voz_windows": es("Usa la voz de Windows en vez de tu lector de pantalla. Te deja elegir la velocidad de la voz en el asistente y en Opciones. "
					  "Se aplica al volver a abrir el juego."),
}


def ayuda_complemento(c: dict) -> str:
	d = c.get("descripcion") or ""
	return d or tr(AYUDA_COMPLEMENTOS.get(c.get("id", ""), es("Un ajuste que se suma al perfil.")))


def ayuda_perfil(p: dict) -> str:
	return (p.get("descripcion") or tr("Un conjunto de opciones.")) + " " + tr("Intro elige este perfil y pasa a los complementos.")


def aplicar_velocidad_voz(app, valor: int | None = None) -> bool:
	"""Pone la velocidad de la voz de Windows (de -10 a 10; 0 es la normal). Con un lector de pantalla la velocidad la
	decide el lector. Devuelve True si se ha podido aplicar."""
	if valor is None:
		valor = int(app.cfg.obtener("general.velocidad_sapi", 0) or 0)
	valor = max(-10, min(10, int(valor)))
	voz = app.voz
	voz.velocidad = max(0.5, 1.0 + valor * 0.08)
	salida = getattr(voz, "salida", None)
	candidatas = [salida] + list(getattr(salida, "outputs", []) or [])
	for o in candidatas:
		if o is not None and hasattr(o, "set_rate") and "sapi" in type(o).__name__.lower():
			try:
				o.set_rate(valor)
				return True
			except Exception:
				log.debug("No se pudo cambiar la velocidad de la voz", exc_info=True)
	return False


def sonar3d(app, clave: str, pos, categoria: str = "efectos", volumen: float = 1.0, bucle: bool = False, ref: float = 10.0):
	"""Un sonido del catálogo en una posición relativa a quien escucha (x derecha, y delante, z arriba)."""
	return app.motor.reproducir(app.banco.clave(clave), pos, categoria, volumen, bucle=bucle, relativo=True, ref=ref, maximo=3000.0)


# ====================================================================== asistente de primera vez
class Asistente:
	"""Lleva los pasos del asistente. Cada paso es un ``PasoAsistente`` (un menú) que sustituye al anterior."""
	PASOS = ("bienvenida", "perfil", "complementos", "sonido", "voz", "ayudas", "controles", "fin")
	NOMBRES = {"bienvenida": es("bienvenida e idioma"), "perfil": es("tu perfil de jugador"), "complementos": es("complementos del perfil"),
			   "sonido": es("sonido y auriculares"), "voz": es("la voz del juego"), "ayudas": es("nivel de ayudas"), "controles": es("teclado o mando"),
			   "fin": es("resumen")}

	def __init__(self, app, primera_vez: bool = False, al_terminar=None):
		self.app = app
		self.primera_vez = primera_vez
		self.al_terminar = al_terminar
		self.i = 0
		self.perfil = None            # el perfil elegido (dict) o None
		self.extras: list[str] = []
		self.pantalla = None
		self.hechos: list[str] = []   # lo que se ha cambiado, para el resumen
		self.nivel_ayuda = "perfil"

	def abrir(self) -> None:
		registro_pruebas.evento("asistente", paso="inicio", primera_vez=self.primera_vez)
		self.mostrar(0)

	def mostrar(self, i: int, pos: int = 0) -> None:
		self.i = max(0, min(len(self.PASOS) - 1, i))
		nuevo = PasoAsistente(self.app, self, self.PASOS[self.i])
		nuevo.pos = pos
		viejo = self.pantalla
		self.pantalla = nuevo
		if viejo is not None and self.app.pila and self.app.pila[-1] is viejo:
			self.app.sustituir(nuevo)
		else:
			if viejo is not None and viejo in self.app.pila:
				self.app.pila.remove(viejo)
			self.app.poner(nuevo)

	def siguiente(self) -> None:
		if self.PASOS[self.i] == "complementos":
			self._aplicar_perfil()
		if self.i >= len(self.PASOS) - 1:
			self.terminar()
			return
		self.mostrar(self.i + 1)

	def atras(self) -> None:
		if self.i == 0:
			self.preguntar_saltar()
			return
		self.mostrar(self.i - 1)

	def preguntar_saltar(self) -> None:
		confirmar(self.app, tr("¿Saltar el resto del asistente? Lo que ya has elegido se queda; lo demás, como está. Puedes volver a abrirlo en Opciones."),
				  self.saltar)

	def saltar(self) -> None:
		if self.PASOS[self.i] == "complementos":
			self._aplicar_perfil()
		registro_pruebas.evento("asistente", paso="saltado", en=self.PASOS[self.i])
		self.app.voz.decir(tr("Asistente terminado. Puedes volver a abrirlo en Opciones, «Asistente de configuración inicial»."), True)
		self._cerrar()

	def terminar(self, despues=None) -> None:
		registro_pruebas.evento("asistente", paso="fin")
		self.app.voz.decir(tr("Listo. Puedes cambiar todo esto cuando quieras en Opciones, y volver a abrir el asistente desde allí."), True)
		self._cerrar()
		if despues is not None:
			try:
				despues()
			except Exception:
				self.app.fallo("abrir la siguiente pantalla")

	def _cerrar(self) -> None:
		if self.pantalla is not None and self.pantalla in self.app.pila:
			self.app.quitar(self.pantalla)
		self.pantalla = None
		if self.al_terminar:
			self.al_terminar()

	def _aplicar_perfil(self) -> None:
		from ..nucleo import perfiles
		ident = self.perfil["id"] if self.perfil else "personalizado"
		if not self.perfil and not self.extras:
			return
		n = perfiles.aplicar(self.app.cfg, ident, list(self.extras))
		self.app.aplicar_volumenes()
		nombre = self.perfil["nombre"] if self.perfil else tr("Personalizado")
		self.hechos.append(tr("Perfil {p}: {n} opciones cambiadas.").format(p=nombre, n=n))
		self.app.voz.decir(tr("Perfil {p} aplicado: {n} opciones cambiadas.").format(p=nombre, n=n), False, 3)


class PasoAsistente(Menu):
	con_volver = False
	musica = "menu"

	def __init__(self, app, asistente: Asistente, paso: str):
		self.a = asistente
		self.paso = paso
		self._cola: list = []
		n = len(Asistente.PASOS)
		i = Asistente.PASOS.index(paso) + 1
		titulo = tr("Asistente, paso {i} de {n}: {p}").format(i=i, n=n, p=tr(Asistente.NOMBRES[paso]))
		super().__init__(app, titulo, self._ops, al_escape=asistente.atras, intro=self._intro(),
						 ayuda=tr("Asistente de configuración. Flechas para moverte, Intro para elegir, izquierda y derecha para cambiar un ajuste. "
								  "«Siguiente» pasa al paso siguiente, «Atrás» o Escape vuelve al anterior y «Saltar» termina el asistente."))

	# ------------------------------------------------------------------ textos
	def _intro(self) -> str:
		p = self.paso
		if p == "bienvenida":
			from .. import NOMBRE
			return tr("Bienvenido a {n}. Este asistente te ayuda a dejar el juego a tu gusto en unos pocos pasos. En cada opción, F1 te dice para qué sirve. "
					  "Ponte auriculares si puedes: el sonido es en tres dimensiones. La segunda opción cambia el idioma. "
					  "To change the language, go down to the second option and press Enter.").format(n=NOMBRE)
		if p == "perfil":
			return tr("¿Cómo quieres jugar? Elige el perfil que más se parezca a ti: cambia muchas opciones a la vez. F1 dice qué hace cada uno.")
		if p == "complementos":
			nombre = self.a.perfil["nombre"] if self.a.perfil else tr("sin perfil")
			return tr("Perfil elegido: {p}. Marca con Intro lo que necesites además del perfil y elige Siguiente para aplicarlo.").format(p=nombre)
		if p == "sonido":
			return tr("Ajusta el volumen y comprueba que oyes bien de dónde viene cada sonido.")
		if p == "voz":
			return tr("Cuánto habla el juego y, si usas la voz de Windows, a qué velocidad.")
		if p == "ayudas":
			return tr("Las ayudas para apuntar, orientarte y no perderte. Puedes empezar con muchas e ir quitándolas.")
		if p == "controles":
			return tr("Con qué vas a jugar: el teclado completo, con una mano, o un mando.")
		return tr("Ya está. Te recomiendo empezar por los tutoriales.")

	def _nav(self, siguiente: str | None = None, ayuda_siguiente: str | None = None) -> list[Opcion]:
		ops = [Opcion(siguiente or tr("Siguiente"), self.a.siguiente,
					  ayuda_siguiente or tr("Guarda lo que has elegido en este paso y pasa al siguiente."))]
		if self.a.i > 0:
			ops.append(Opcion(tr("Atrás"), self.a.atras, tr("Vuelve al paso anterior. Lo que has cambiado aquí se queda.")))
		ops.append(Opcion(tr("Saltar el resto del asistente"), self.a.preguntar_saltar,
						  tr("Termina el asistente ahora. Lo que ya has elegido se queda y lo demás sigue como está. Puedes volver a abrirlo en Opciones.")))
		return ops

	def _ops(self) -> list[Opcion]:
		return getattr(self, "_ops_" + self.paso)()

	# ------------------------------------------------------------------ pasos
	def _ops_bienvenida(self):
		def idioma_ahora():
			n = i18n.nombre_de(i18n.actual())
			return tr("Idioma: {i}, el de Windows").format(i=n) if i18n.elegido_solo() else tr("Idioma: {i}").format(i=n)
		return [Opcion(tr("Empezar"), self.a.siguiente, tr("Empieza el asistente: perfil, sonido, voz, ayudas y controles, en siete pasos cortos.")),
				Opcion(idioma_ahora, self._idiomas,
					   tr("Abre la lista de idiomas. Si eliges otro, el juego y la voz cambian a él y el asistente sigue en ese idioma. "
						  "Choose your language: press Enter here.")),
				Opcion(tr("Saltar el asistente"), self.a.preguntar_saltar,
					   tr("No cambia nada y va al menú principal. Puedes abrir el asistente cuando quieras desde Opciones."))]

	def _idiomas(self):
		cfg = self.app.cfg
		actual = cfg.obtener("general.idioma", "auto")

		def elegir(v):
			def f():
				self.app.quitar(m)
				if v != actual:
					antes = i18n.actual()
					cfg.poner("general.idioma", v)
					if i18n.cargar(v) == antes:      # «auto» que da el mismo idioma: no hay nada que rehacer
						self.a.mostrar(self.a.i, 0)
						return
					# el asistente sigue ya en el idioma elegido
					self.a.hechos.append(tr("Idioma cambiado. Algunos menús cambiarán al volver a abrir el juego."))
					self.a.mostrar(self.a.i, 0)
			return f
		# El idioma actual va primero: Intro sin moverse no cambia nada.
		idiomas = [("auto", tr("Automático, el de Windows: {i}").format(i=i18n.nombre_de(i18n.elegir("auto"))))] + i18n.disponibles()
		idiomas = sorted(idiomas, key=lambda x: x[0] != actual)
		m = Menu(self.app, tr("Idioma"), [Opcion(nombre, elegir(codigo), tr("El juego y la voz pasan a este idioma.")) for codigo, nombre in idiomas],
				 ayuda=tr("Elige el idioma del juego con las flechas y pulsa Intro. Choose the game language with the arrow keys and press Enter."))
		self.app.poner(m)

	def _ops_perfil(self):
		from ..nucleo import perfiles

		def elegir(p):
			def f():
				self.a.perfil = p if p["id"] != "personalizado" else None
				self.a.siguiente()
			return f
		ops = [Opcion(p["nombre"], elegir(p), ayuda_perfil(p)) for p in perfiles.listar()]
		return ops + self._nav(tr("Seguir sin cambiar de perfil"), tr("Deja las opciones como están y pasa a los complementos."))

	def _ops_complementos(self):
		from ..nucleo import perfiles
		extras = self.a.extras

		def alternar(c):
			return lambda: extras.remove(c["id"]) if c["id"] in extras else extras.append(c["id"])
		ops = [Opcion(c["nombre"], alternar(c), ayuda_complemento(c), casilla=lambda c=c: c["id"] in extras) for c in perfiles.complementos()]
		nombre = self.a.perfil["nombre"] if self.a.perfil else ""
		siguiente = tr("Aplicar el perfil {p} y seguir").format(p=nombre) if nombre else tr("Aplicar y seguir")
		return ops + self._nav(siguiente, tr("Pone a la vez todas las opciones del perfil y de los complementos marcados, y pasa al paso del sonido. "
											   "No toca tu nombre, tus teclas ni tus estadísticas."))

	def _ops_sonido(self):
		cfg = self.app.cfg
		app = self.app

		def volumen(v):
			cfg.poner("audio.volumen_general", v)
			sonar3d(app, "radar_bandera", (0, 3, 0), "navegacion", 1.0)

		def musica(v):
			cfg.poner("audio.volumen_musica", v)
			app.musica.poner_volumen(v)

		def escucha(v):
			if v == "auriculares":
				cfg.poner("audio.hrtf", True)
				cfg.poner("audio.mono", False)
			elif v == "altavoces":
				cfg.poner("audio.hrtf", False)
				cfg.poner("audio.mono", False)
				cfg.poner("audio.apoyo_verbal_direccion", True)
			else:
				cfg.poner("audio.hrtf", False)
				cfg.poner("audio.mono", True)
				cfg.poner("audio.apoyo_verbal_direccion", True)
			app.voz.decir(tr("El sonido envolvente cambia al volver a abrir el juego."), False)
		actual = "un_oido" if cfg.obtener("audio.mono", False) else "auriculares" if cfg.obtener("audio.hrtf", True) else "altavoces"
		pct = [(round(v / 100, 2), f"{v} %") for v in range(0, 101, 10)]
		from .pantallas import volumenes_generales
		return [
			ajuste(tr("Volumen general"), volumenes_generales(10), cfg.obtener("audio.volumen_general", 1.0), volumen,
				   tr("El volumen de todo el juego menos la voz, que lleva tu lector. Al cambiarlo suena una señal de prueba delante de ti. Si todo te suena bajo, súbelo por encima del 100 %.")),
			ajuste(tr("Rango dinámico"), [("completo", tr("completo: máximo realismo")), ("normal", tr("normal")), ("reducido", tr("reducido: lo flojo se oye más")),
										 ("nocturno", tr("nocturno: nada muy fuerte"))], cfg.obtener("audio.rango_dinamico", "normal"),
				   lambda v: (cfg.poner("audio.rango_dinamico", v), sonar3d(app, "radar_bandera", (0, 3, 0), "navegacion", 1.0)),
				   tr("La diferencia entre lo flojo y lo fuerte. Si los pasos, los disparos lejanos o los motores te suenan demasiado bajos, elige reducido: lo flojo se oye más sin que lo fuerte moleste. Nocturno hace que nada suene muy fuerte, para jugar de noche.")),
			ajuste(tr("Volumen de la música"), pct, cfg.obtener("audio.volumen_musica", 0.45), musica,
				   tr("La música de los menús y de la partida. Si te tapa los sonidos del combate, bájala; en la partida, F5 y F6 la cambian.")),
			ajuste(tr("¿Cómo escuchas?"), [("auriculares", tr("con auriculares: sonido envolvente")), ("altavoces", tr("con altavoces")),
										   ("un_oido", tr("por un solo oído"))], actual, escucha,
				   tr("Con auriculares el sonido envolvente HRTF distingue delante, detrás, arriba y abajo. Con altavoces se quita, y por un solo oído "
					  "todo suena por los dos lados con un tono que marca el lado. Se aplica al volver a abrir el juego.")),
			Opcion(tr("Probar el sonido: delante, derecha, detrás e izquierda"), self._probar_3d,
				   tr("Suena una señal desde cuatro sitios y se dice cuál es. Si no distingues delante de detrás, es normal al principio; "
					  "el laboratorio de sonido 3D tiene una prueba más completa.")),
			Opcion(tr("Abrir el laboratorio de sonido 3D"), self._laboratorio,
				   tr("Recorrido por ocho direcciones y tres alturas, prueba de adivinar la dirección y distancias. Al salir con Escape vuelves aquí.")),
		] + self._hrtf() + self._nav()

	def _hrtf(self) -> list[Opcion]:
		"""Si el juego tiene el selector de HRTF (laboratorio de sonido 3D), se ofrece aquí también."""
		try:
			from .pantallas import MenuHRTF
		except ImportError:
			return []
		if not self.app.cfg.obtener("audio.hrtf", True) or self.app.cfg.obtener("audio.mono", False):
			return []
		return [Opcion(tr("Elegir el perfil de sonido envolvente (HRTF)"), lambda: self.app.poner(MenuHRTF(self.app)),
					   tr("Cada cabeza oye distinto: prueba los perfiles de sonido envolvente con un sonido que da la vuelta a tu cabeza y quédate con el que "
						  "mejor te sitúe delante y detrás. Solo con auriculares."))]

	def _probar_3d(self):
		t = time.monotonic() + 0.6
		self._cola = []
		for rumbo, nombre in ((0, es("delante")), (90, es("a la derecha")), (180, es("detrás")), (270, es("a la izquierda"))):
			self._cola.append((t, rumbo, tr(nombre)))
			t += 1.8

	def _laboratorio(self):
		from .pantallas import MenuLaboratorio
		self.app.poner(MenuLaboratorio(self.app))

	def actualizar(self, dt):
		ahora = time.monotonic()
		while self._cola and self._cola[0][0] <= ahora:
			_, rumbo, nombre = self._cola.pop(0)
			sonar3d(self.app, "radar_bandera", retos.relativa(rumbo, 3.0), "navegacion", 1.0, ref=3.0)
			self.app.voz.decir(nombre, True, 3)

	def al_salir(self):
		self._cola = []

	def _ops_voz(self):
		cfg = self.app.cfg
		app = self.app

		def velocidad(v):
			cfg.poner("general.velocidad_sapi", v)
			if aplicar_velocidad_voz(app, v):
				app.voz.decir(tr("Así habla la voz a esta velocidad."), True)
			else:
				app.voz.decir(tr("Ahora habla tu lector de pantalla: su velocidad se cambia en el propio lector. Esta velocidad vale para la voz de Windows."), True)

		def detalle(v):
			cfg.poner("general.detalle_voz", v)
			app.voz.detalle = v
		return [
			ajuste(tr("Cuánto habla el juego"), [("mucho", tr("mucho")), ("normal", tr("normal")), ("poco", tr("poco"))], cfg.obtener("general.detalle_voz", "normal"),
				   detalle, tr("Con «mucho» se explica todo y se dicen también las bajas de los demás; con «poco» se quitan las explicaciones de teclas y los "
							   "avisos menores. En la partida, F12 lo cambia.")),
			Opcion(tr("Usar la voz de Windows aunque haya lector de pantalla"), lambda: cfg.poner("general.voz_sapi", not cfg.obtener("general.voz_sapi", False)),
				   tr("Si lo marcas, el juego habla con la voz de Windows y no con tu lector. Sirve si tu lector se corta o va lento con el juego. "
					  "Se aplica al volver a abrir el juego."), casilla=lambda: bool(cfg.obtener("general.voz_sapi", False))),
			ajuste(tr("Velocidad de la voz de Windows"), [(v, (tr("normal") if v == 0 else f"{v:+d}")) for v in range(-6, 11)],
				   int(cfg.obtener("general.velocidad_sapi", 0) or 0), velocidad,
				   tr("De menos 6, más despacio, a más 10, más deprisa. Solo cambia la voz de Windows; si usas NVDA, JAWS o Narrador, la velocidad se "
					  "cambia en tu lector.")),
			Opcion(tr("Probar la voz"), lambda: app.voz.decir(tr("Enemigo a las 2, 40 metros. Bandera de El Silo capturada. Último cargador."), True),
				   tr("Dice unas frases como las de la partida para que compruebes si la voz va bien.")),
			Opcion(tr("Lenguaje sencillo: avisos más cortos"), lambda: cfg.poner("avisos.lenguaje_sencillo", not cfg.obtener("avisos.lenguaje_sencillo", False)),
				   tr("Los avisos de la partida dicen solo su primera frase, la importante. Ayuda a no perderse cuando pasan muchas cosas."),
				   casilla=lambda: bool(cfg.obtener("avisos.lenguaje_sencillo", False))),
		] + self._nav()

	def _ops_ayudas(self):
		cfg = self.app.cfg
		niveles = aprendizaje.niveles_ayuda()

		def nivel(v):
			self.a.nivel_ayuda = v
			if v == "perfil":
				return
			n = aprendizaje.aplicar_nivel_ayuda(cfg, v)
			self.app.aplicar_volumenes()
			self.a.hechos.append(tr("Nivel de ayudas: {n} opciones cambiadas.").format(n=n))
			d = next((x["descripcion"] for x in niveles if x["id"] == v), "")
			self.app.voz.decir(d, False, 2)
		texto_niveles = " ".join(f"{x['nombre']}: {x['descripcion']}" for x in niveles)

		def casilla(texto, clave, ayuda):
			return Opcion(texto, lambda: cfg.poner(clave, not cfg.obtener(clave, False)), ayuda, casilla=lambda: bool(cfg.obtener(clave, False)))
		return [
			ajuste(tr("Nivel de ayudas"), [("perfil", tr("las del perfil elegido"))] + [(x["id"], x["nombre"]) for x in niveles], self.a.nivel_ayuda, nivel,
				   tr("Cambia a la vez las ayudas de puntería, de orientación y de aprendizaje.") + " " + texto_niveles),
			ajuste(tr("Dificultad por defecto"), [("facil", tr("fácil (recluta)")), ("normal", tr("normal (regular)")), ("dificil", tr("difícil (veterano)")),
												  ("elite", tr("élite"))], cfg.obtener("juego.dificultad", "normal"), lambda v: cfg.poner("juego.dificultad", v),
				   tr("Lo bien que apuntan, ven y reaccionan los enemigos en la partida rápida y las batallas. Las misiones traen la suya.")),
			casilla(tr("Dificultad adaptativa"), "ia.adaptativa",
					tr("El enemigo apunta y reacciona un poco mejor si ganas con facilidad, y un poco peor si caes mucho, siempre dentro de los límites "
					   "de data, datos, ia.json, y cada cambio se anuncia. Solo sin conexión.")),
			casilla(tr("Retirar las ayudas cuando mejoras"), "juego.retirar_ayudas",
					tr("Cuando ganas varias partidas seguidas o haces muchas bajas, algunas ayudas se desactivan solas con un aviso, por ejemplo la "
					   "recarga automática. Puedes volver a activarlas en Opciones.")),
		] + self._nav()

	def _ops_controles(self):
		cfg = self.app.cfg
		app = self.app
		mando = getattr(app, "mando", None)
		hay_mando = bool(mando is not None and getattr(mando, "control", None) is not None)
		ops = [
			ajuste(tr("Esquema de teclado"), [("completo", tr("completo, con las dos manos")), ("mano_izquierda", tr("mano izquierda: alrededor de W A S D")),
											  ("mano_derecha", tr("mano derecha: teclado numérico")), ("sencillo", tr("sencillo: el acento abre la lista de acciones"))],
				   cfg.obtener("controles.esquema_teclado", "completo"), lambda v: cfg.poner("controles.esquema_teclado", v),
				   tr("Dónde están las teclas de la partida. Con una mano, las importantes se juntan en un lado. En la partida, F1 dice siempre las "
					  "teclas de ese momento y Mayúsculas F1 abre la lista de todas las acciones.")),
			Opcion(tr("Mando: {m}").format(m=(getattr(mando, "nombre", "") or tr("conectado")) if hay_mando else tr("no hay ninguno conectado")), None,
				   tr("Puedes jugar con mando de Xbox, PlayStation o Nintendo a la vez que con el teclado. En los menús, A elige, B vuelve, Y es la "
					  "ayuda F1 y X repite. Conéctalo cuando quieras; sus botones se cambian en Opciones, Mando.")),
		]
		if hay_mando:
			ops.append(ajuste(tr("Esquema del mando"), [("estandar", tr("estándar")), ("zurdo", tr("zurdo")), ("una_mano_izquierda", tr("una mano, izquierda")),
														 ("una_mano_derecha", tr("una mano, derecha")), ("digital", tr("digital, sin palancas"))],
							  cfg.obtener("mando.esquema", "estandar"), lambda v: cfg.poner("mando.esquema", v),
							  tr("Cómo se reparten las acciones por el mando: estándar, para zurdos, para una sola mano o sin palancas para el mando "
								 "adaptativo.")))
		ops.append(Opcion(tr("Oír las teclas principales"), self._teclas,
						  tr("Lee las teclas para moverte, orientarte y combatir a pie, una por línea. Escape vuelve al asistente.")))
		return ops + self._nav()

	def _teclas(self):
		lineas = [f"{d}: {t}" for _, d, t in self.app.teclado.lista("pie")]
		self.app.poner(Dialogo(self.app, tr("Teclas a pie"), lineas))

	def _ops_fin(self):
		resumen = " ".join(self.a.hechos) or tr("No has cambiado nada.")

		def tutoriales():
			from .pantallas import MenuTutoriales
			self.a.terminar(lambda: self.app.poner(MenuTutoriales(self.app)))

		def campo():
			self.a.terminar(lambda: self.app.poner(MenuCampoTiro(self.app)))
		return [
			Opcion(tr("Empezar por los tutoriales (recomendado)"), tutoriales,
				   tr("Termina el asistente y abre Entrenamiento y tutoriales: siete tutoriales paso a paso, del movimiento a la primera conquista.")),
			Opcion(tr("Ir al campo de tiro y los retos de oído"), campo,
				   tr("Termina el asistente y abre el campo de tiro y los retos de oído, para practicar la puntería y aprender a reconocer los sonidos.")),
			Opcion(tr("Terminar e ir al menú principal"), self.a.terminar, tr("Termina el asistente y va al menú principal.")),
			Opcion(tr("Resumen de lo que has cambiado"), lambda: self.decir(resumen), tr("Dice lo que has cambiado en este asistente.")),
			Opcion(tr("Atrás"), self.a.atras, tr("Vuelve al paso anterior.")),
		]


def abrir_asistente(app, primera_vez: bool = False, al_terminar=None) -> Asistente:
	a = Asistente(app, primera_vez, al_terminar)
	a.abrir()
	return a


def reactivar_ayudas(app) -> None:
	nombres = aprendizaje.nombres_retiradas(app.cfg)
	if not nombres:
		app.voz.decir(tr("No hay ninguna ayuda retirada."), True)
		return
	confirmar(app, tr("¿Volver a activar {a}?").format(a=", ".join(nombres)),
			  lambda: app.voz.decir(tr("{n} ayudas activadas otra vez.").format(n=aprendizaje.reactivar(app.cfg)), True))


# ====================================================================== campo de tiro y retos de oído
class MenuCampoTiro(Menu):
	musica = "entrenamiento"

	def __init__(self, app):
		super().__init__(app, tr("Campo de tiro y retos de oído"), self._ops,
						 ayuda=tr("Practica sin presión: el campo de tiro entrena girar hacia un sonido y disparar, y los retos te enseñan a reconocer "
								  "de dónde viene un disparo, qué arma es, a qué distancia está y qué vehículo se acerca. Cada uno da una medalla."))

	def _medalla(self, ident: str) -> str:
		m = retos.medalla_guardada(self.app.cfg, ident)
		if m.get("medalla"):
			return ", " + tr("medalla de {m}").format(m=retos.nombre_medalla(m["medalla"]))
		return ""

	def _ops(self):
		ops = []
		for n in retos.niveles_campo():
			ops.append(Opcion(lambda n=n: retos.texto(n, "nombre") + self._medalla("campo_" + n["id"]), lambda n=n: self.app.poner(PantallaCampoTiro(self.app, n)),
							  retos.texto(n, "descripcion")))
		for r in retos.retos():
			ops.append(Opcion(lambda r=r: retos.texto(r, "nombre") + self._medalla(r["id"]), lambda r=r: self.app.poner(PantallaReto(self.app, r)),
							  retos.texto(r, "descripcion")))
		ops.append(Opcion(tr("Tus medallas"), self._medallas, tr("Las medallas que has ganado en cada prueba y tu mejor puntuación.")))
		return ops

	def _medallas(self):
		lineas = []
		todas = [("campo_" + n["id"], retos.texto(n, "nombre")) for n in retos.niveles_campo()] + [(r["id"], retos.texto(r, "nombre")) for r in retos.retos()]
		for ident, nombre in todas:
			m = retos.medalla_guardada(self.app.cfg, ident)
			if m:
				med = retos.nombre_medalla(m.get("medalla", "")) or tr("sin medalla")
				lineas.append(tr("{n}: {m}, {p} puntos.").format(n=nombre, m=med, p=m.get("puntos", 0)))
			else:
				lineas.append(tr("{n}: sin jugar.").format(n=nombre))
		self.app.poner(Dialogo(self.app, tr("Tus medallas"), lineas))


def _final(app, ident: str, puntos: int, maximo: int, medalla: str, extra: str, antes: str = "") -> None:
	"""Dice el resultado, guarda la medalla y la celebra."""
	mejor = retos.guardar_medalla(app.cfg, ident, medalla, puntos) if medalla or puntos else False
	txt = (antes + " " if antes else "") + tr("Fin. {p} puntos de {m}.").format(p=puntos, m=maximo) + " " + extra
	if medalla:
		txt += " " + tr("Medalla de {m}.").format(m=retos.nombre_medalla(medalla))
		if mejor:
			txt += " " + tr("¡Es tu mejor medalla en esta prueba!")
			app.sonar("medalla")
	else:
		txt += " " + tr("Sin medalla esta vez: inténtalo de nuevo.")
	registro_pruebas.evento("reto", id=ident, puntos=puntos, maximo=maximo, medalla=medalla)
	app.voz.decir(txt, True, 3, 30)               # tras cerrar la prueba: interrumpe el título del menú al que se vuelve


class PantallaCampoTiro(Pantalla):
	"""Campo de tiro: flechas izquierda y derecha para girar (con Mayúsculas, de grado en grado), Espacio o Intro para
	disparar, F1 la ayuda, C dice cuántos blancos quedan y la puntuación, Escape termina. Con el mando: cruceta y A."""
	repetir_teclas = True
	musica = "entrenamiento"

	def __init__(self, app, nivel: dict, semilla: int | None = None):
		super().__init__(app)
		self.nivel = nivel
		self.ident = "campo_" + nivel.get("id", "")
		cfg = retos.datos().get("campo_tiro", {})
		self.cfg_campo = cfg
		self.campo = retos.CampoTiro(nivel, semilla)
		self.t_sonido = 0.0
		self.espera = 2.5                 # segundos hasta el primer blanco
		self.cerrado = False

	def ayuda(self) -> str:
		return tr("Campo de tiro. Cada blanco suena desde su sitio. Gira con las flechas izquierda y derecha, con Mayúsculas de grado en grado, hasta "
				  "oírlo justo delante, y dispara con Espacio o Intro. Cuanto antes aciertes, más puntos. C dice la puntuación, F2 repite y Escape "
				  "termina. Con el mando: cruceta para girar, A para disparar, Vista para la puntuación, Y para esta ayuda y B para terminar.")

	def al_entrar(self):
		self.sonar("ui_abrir")
		self.decir(retos.texto(self.nivel, "nombre") + ". " + self.ayuda())

	def al_volver(self):
		self.decir(tr("Sigues en el campo de tiro."))

	def tecla(self, ev):
		k = ev.key
		if k in (pygame.K_LEFT, pygame.K_RIGHT):
			paso = 1.0 if ev.mod & pygame.KMOD_SHIFT else 5.0
			self.campo.girar(-paso if k == pygame.K_LEFT else paso)
		elif k in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
			self.disparar()
		elif k == pygame.K_F1:
			self.decir(self.ayuda())
		elif k == pygame.K_F2:
			self.app.voz.repetir()
		elif k in (pygame.K_c, pygame.K_HOME):           # con el mando, el botón Vista llega como Inicio
			self.decir(tr("Blanco {i} de {n}. {a} aciertos, {p} puntos.").format(i=self.campo.indice, n=self.campo.total, a=self.campo.aciertos,
																				 p=self.campo.puntos))
		elif k == pygame.K_ESCAPE:
			self.sonar("ui_cancelar")
			self.terminar()

	def disparar(self):
		if self.campo.blanco is None:
			self.sonar("ui_borde")
			return
		pos = self.campo.posicion()
		error = self.campo.error()
		sonar3d(self.app, self.cfg_campo.get("sonido_disparo", "disparo_fusil"), (0, 1.0, 0), "efectos", 0.6)
		bien, pts = self.campo.disparar()
		if bien:
			sonar3d(self.app, self.cfg_campo.get("sonido_acierto", "campo_acierto"), pos, "interfaz", 1.0)
			self.decir(tr("¡Blanco! {p} puntos.").format(p=pts), True, 2)
			self.espera = 1.5
		else:
			sonar3d(self.app, self.cfg_campo.get("sonido_fallo", "campo_fallo"), retos.relativa(0, max(10.0, (self.campo.blanco or {}).get("distancia", 20))),
					"efectos", 0.8)
			if abs(error) > 45:
				self.decir(tr("Fallo: el blanco está muy lejos de donde apuntas."), True, 2)
			else:
				self.decir(tr("Fallo: más a la derecha.") if error > 0 else tr("Fallo: más a la izquierda."), True, 2)

	def actualizar(self, dt):
		if self.cerrado or self.app.pila[-1] is not self:
			return
		c = self.campo
		if c.blanco is None:
			if c.terminado:
				self.terminar()
				return
			self.espera -= dt
			if self.espera <= 0:
				c.nuevo_blanco()
				self.t_sonido = 0.0
				self.decir(tr("Blanco {i} de {n}.").format(i=c.indice, n=c.total), True, 2)
			return
		if c.avanzar(dt) == "escapado":
			self.decir(tr("Se ha ido."), True, 2)
			self.espera = 1.5
			return
		self.t_sonido -= dt
		if self.t_sonido <= 0:
			self.t_sonido = float(self.cfg_campo.get("cada_s", 0.9))
			sonar3d(self.app, self.cfg_campo.get("sonido_blanco", "campo_blanco"), c.posicion(), "efectos", 1.0)

	def terminar(self):
		if self.cerrado:
			return
		self.cerrado = True
		c = self.campo
		media = sum(c.tiempos) / len(c.tiempos) if c.tiempos else 0.0
		extra = tr("{a} aciertos de {n} blancos con {d} disparos; tiempo medio {t} segundos.").format(a=c.aciertos, n=c.total, d=c.disparos,
																									   t=f"{media:.1f}")
		medalla = c.medalla() if c.terminado else ""
		self.cerrar()
		_final(self.app, self.ident, c.puntos, c.maximo, medalla, extra)


class PantallaReto(Menu):
	"""Un reto de oído: en cada ronda suena algo y se elige la respuesta en la lista. «Repetir el sonido» lo vuelve a
	tocar. Al final, la puntuación y la medalla."""
	musica = "entrenamiento"

	def __init__(self, app, definicion: dict, semilla: int | None = None):
		self.r = retos.Reto(definicion, semilla)
		self.ident = definicion.get("id", "")
		self.t_sonar = None                # cuándo tocar el sonido de la ronda
		self.t_sonado = None               # cuándo empezó a sonar (para medir la rapidez)
		self.veh = None                    # el sonido del vehículo que se acerca
		self.t_veh = 0.0
		self.cerrado = False
		super().__init__(app, retos.texto(definicion, "nombre"), [], al_escape=self._salir, intro=retos.texto(definicion, "descripcion"),
						 ayuda=tr("Escucha el sonido y elige la respuesta con Intro. «Repetir el sonido» lo vuelve a tocar. Cuanto antes contestes, más "
								  "puntos. Escape termina el reto."))

	def _ops_ronda(self) -> list[Opcion]:
		r = self.r.actual or {}
		ops = [Opcion(retos.texto(o), self._responder(o["id"]), tr("Responde «{r}». Si no estás seguro, elige antes «Repetir el sonido».").format(r=retos.texto(o)))
			   for o in r.get("opciones", [])]
		ops.append(Opcion(tr("Repetir el sonido"), self._repetir, tr("Vuelve a tocar el sonido de esta ronda desde el mismo sitio.")))
		ops.append(Opcion(tr("Terminar el reto"), self._salir, tr("Sale del reto. Si no lo has acabado, no hay medalla.")))
		return ops

	def al_entrar(self):
		self._nueva()
		super().al_entrar()

	def al_volver(self):
		super().al_volver()

	def _nueva(self):
		self.r.nueva_ronda()
		self.poner_opciones(self._ops_ronda())
		self.pos = 0
		self.t_sonar = time.monotonic() + 1.0
		self.t_sonado = None

	def _tocar(self):
		r = self.r.actual
		if not r:
			return
		self._parar_veh()
		if self.r.tipo == "vehiculo":
			self.veh = sonar3d(self.app, r["sonido"], r["pos"], "vehiculos", 1.0, bucle=True, ref=12.0)
			self.t_veh = 0.0
		elif self.r.tipo == "distancia":
			sonar3d(self.app, r["sonido"], r["pos"], "efectos", 1.0, ref=6.0)
		else:
			sonar3d(self.app, r["sonido"], r["pos"], "efectos", 1.0)
		if self.t_sonado is None:
			self.t_sonado = time.monotonic()

	def _repetir(self):
		self._tocar()

	def _parar_veh(self):
		if self.veh is not None:
			self.app.motor.parar(self.veh)
			self.veh = None

	def actualizar(self, dt):
		if self.cerrado:
			return
		if self.t_sonar is not None and time.monotonic() >= self.t_sonar and self.app.pila and self.app.pila[-1] is self:
			self.t_sonar = None
			self._tocar()
		if self.veh is not None and self.r.actual:
			self.t_veh += dt
			self.app.motor.mover(self.veh, retos.posicion_vehiculo(self.r.actual, self.t_veh))
			if self.t_veh > float(self.r.actual.get("segundos", 4.5)) + 0.8:
				self._parar_veh()

	def _responder(self, respuesta):
		def f():
			if self.r.actual is None:
				return
			segundos = time.monotonic() - (self.t_sonado or time.monotonic())
			bien, pts, correcta = self.r.responder(respuesta, segundos)
			self._parar_veh()
			if bien:
				self.sonar("reto_correcto")
				txt = tr("Correcto. {p} puntos.").format(p=pts)
			else:
				self.sonar("reto_incorrecto")
				txt = tr("No. Era: {c}.").format(c=retos.texto(correcta))
			if self.r.ronda >= self.r.total:
				self._fin(txt)
				return
			self._nueva()
			self.decir(txt + " " + tr("Ronda {i} de {n}.").format(i=self.r.ronda, n=self.r.total) + " " + self.opciones[0].texto_completo())
		return f

	def _fin(self, antes: str = ""):
		if self.cerrado:
			return
		self.cerrado = True
		self._parar_veh()
		extra = tr("{a} aciertos de {n}.").format(a=self.r.aciertos, n=self.r.total)
		medalla = self.r.medalla()
		self.cerrar()
		_final(self.app, self.ident, self.r.puntos, self.r.maximo, medalla, extra, antes)

	def _salir(self):
		self.cerrado = True
		self._parar_veh()
		self.cerrar()

	def al_salir(self):
		self._parar_veh()


# ====================================================================== glosario
class MenuGlosario(Menu):
	"""El glosario militar: cada término dice su definición con F1 o al pulsar Intro (con su ejemplo). Una letra salta al
	primer término que empieza por ella."""

	def __init__(self, app, terminos: list[dict] | None = None, titulo: str | None = None):
		self.terminos = terminos if terminos is not None else aprendizaje.glosario()
		ops = [Opcion(e["termino"], self._leer(e), self._ayuda(e)) for e in self.terminos]
		if terminos is None:
			ops.append(Opcion(tr("Buscar un término"), self._buscar, tr("Escribe una palabra y se listan los términos que la contienen en su nombre o en su definición.")))
		super().__init__(app, titulo or tr("Glosario militar"), ops,
						 intro=tr("{n} términos. Flechas para recorrerlos, F1 dice la definición, Intro la lee con un ejemplo, y una letra salta a los que "
								  "empiezan por ella.").format(n=len(self.terminos)) if terminos is None else "",
						 ayuda=tr("Las palabras militares y del juego que salen en las misiones, la radio y los avisos."))

	@staticmethod
	def _ayuda(e: dict) -> str:
		return e["definicion"] + (" " + tr("Ejemplo: {e}").format(e=e["ejemplo"]) if e.get("ejemplo") else "")

	def _leer(self, e: dict):
		def f():
			lineas = [e["definicion"]]
			if e.get("ejemplo"):
				lineas.append(tr("Ejemplo: {e}").format(e=e["ejemplo"]))
			self.app.poner(Dialogo(self.app, e["termino"], lineas))
		return f

	def _buscar(self):
		def f(texto):
			res = aprendizaje.buscar(texto)
			if not res:
				self.app.voz.decir(tr("No hay términos con esa palabra."), True)
				return
			self.app.poner(MenuGlosario(self.app, res, tr("Resultados: {n}").format(n=len(res))))
		self.app.poner(EntradaTexto(self.app, tr("Palabra a buscar en el glosario"), f))


__all__ = ["Asistente", "PasoAsistente", "abrir_asistente", "reactivar_ayudas", "aplicar_velocidad_voz", "MenuCampoTiro", "PantallaCampoTiro",
		   "PantallaReto", "MenuGlosario", "ayuda_complemento", "ayuda_perfil", "_txt"]
