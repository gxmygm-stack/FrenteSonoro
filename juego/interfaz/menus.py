"""Pantallas habladas: menús, diálogos de lectura, entrada de texto y confirmaciones.

- Al abrirse, un menú dice su título y la opción con su posición («Jugar, 1 de 9»).
- Flechas arriba y abajo para moverse (con sonido, y otro al llegar al borde), Inicio y Fin, una letra salta a la
  siguiente opción que empieza por ella, Intro activa, izquierda y derecha cambian los ajustes, F1 dice la ayuda de
  la opción, Escape vuelve atrás.
- Los textos pueden ser funciones: así un ajuste siempre dice su valor actual.
"""
from __future__ import annotations

import pygame

from ..nucleo import registro, registro_pruebas
from ..nucleo.i18n import tr

log = registro.log("menus")


def _txt(v) -> str:
	try:
		return str(v() if callable(v) else v)
	except Exception:
		log.exception("Fallo al calcular el texto de una opción")
		return "?"


class Pantalla:
	repetir_teclas = True
	musica = None              # circunstancia de música al estar arriba de la pila

	def __init__(self, app):
		self.app = app

	def al_entrar(self) -> None:
		pass

	def al_volver(self) -> None:
		self.al_entrar()

	def al_salir(self) -> None:
		pass

	def tecla(self, ev) -> None:
		pass

	def soltar(self, ev) -> None:
		pass

	def texto(self, t: str) -> None:
		pass

	def actualizar(self, dt: float) -> None:
		pass

	def decir(self, texto, interrumpir=True, prioridad=3) -> None:
		self.app.voz.decir(texto, interrumpir, prioridad)

	def sonar(self, clave: str) -> None:
		self.app.sonar(clave)

	def cerrar(self) -> None:
		self.app.quitar(self)


class Opcion:
	def __init__(self, texto, accion=None, ayuda="", valores=None, indice=0, al_cambiar=None, casilla=None, visible=None, clave=None):
		self.texto = texto
		self.accion = accion
		self.ayuda = ayuda
		self.valores = valores          # lista de (valor, texto) para un ajuste
		self.indice = indice
		self.al_cambiar = al_cambiar
		self.casilla = casilla          # función que devuelve True/False: casilla de verificación
		self.visible = visible
		self.clave = clave

	def es_ajuste(self) -> bool:
		return self.valores is not None

	def texto_completo(self) -> str:
		t = _txt(self.texto)
		if self.valores is not None and self.valores:
			t += tr(": ") + _txt(self.valores[self.indice][1])
		if self.casilla is not None:
			t += tr(": ") + (tr("activado") if self.casilla() else tr("desactivado"))
		return t


class Menu(Pantalla):
	"""Un menú hablado. Todos llevan al final la opción «Volver» (hace lo mismo que Escape), salvo los que ponen
	``con_volver = False``: el menú principal y las preguntas de Sí o No."""
	con_volver = True

	def __init__(self, app, titulo, opciones=None, al_escape=None, ayuda="", musica=None, intro="", con_volver=None):
		super().__init__(app)
		if con_volver is not None:
			self.con_volver = con_volver
		self.titulo = titulo
		self._opciones = opciones or []
		self.pos = 0
		self.al_escape = al_escape
		self.ayuda = ayuda
		self.intro = intro
		if musica:
			self.musica = musica

	@property
	def opciones(self) -> list[Opcion]:
		ops = self._opciones() if callable(self._opciones) else self._opciones
		ops = [o for o in ops if o.visible is None or o.visible()]
		if self.con_volver and not any(getattr(o, "es_volver", False) for o in ops):
			v = Opcion(tr("Volver"), self._volver, tr("Vuelve a la pantalla anterior, igual que Escape."))
			v.es_volver = True
			ops.append(v)
		return ops

	def _volver(self) -> None:
		if self.al_escape is not None:
			self.al_escape()
		else:
			self.cerrar()

	def _posicion(self, ops) -> str:
		"""«, 3 de 8», salvo que el jugador lo haya quitado en las opciones."""
		cfg = getattr(self.app, "cfg", None)
		if cfg is not None and not cfg.obtener("general.posicion_menus", True):
			return ""
		return tr(", {i} de {n}").format(i=self.pos + 1, n=len(ops))     # 1.4.8: frase entera («，第3项，共8项» en chino)

	def poner_opciones(self, opciones) -> None:
		self._opciones = opciones
		self.pos = min(self.pos, max(0, len(self.opciones) - 1))

	def al_entrar(self) -> None:
		self.sonar("ui_abrir")
		ops = self.opciones
		self.pos = min(self.pos, max(0, len(ops) - 1))
		pre = _txt(self.titulo)
		if self.intro:
			pre += ". " + _txt(self.intro)
		if ops:
			self.decir(f"{pre}. {ops[self.pos].texto_completo()}{self._posicion(ops)}")
		else:
			self.decir(pre + ". " + tr("Vacío."))

	def al_volver(self) -> None:
		ops = self.opciones
		self.pos = min(self.pos, max(0, len(ops) - 1))
		if ops:
			self.decir(f"{_txt(self.titulo)}. {ops[self.pos].texto_completo()}{self._posicion(ops)}")

	def anunciar(self) -> None:
		ops = self.opciones
		if ops:
			self.decir(f"{ops[self.pos].texto_completo()}{self._posicion(ops)}")

	def mover(self, nueva: int) -> None:
		ops = self.opciones
		if not ops:
			return
		if nueva < 0 or nueva >= len(ops):
			cfg = getattr(self.app, "cfg", None)
			if cfg is not None and cfg.obtener("general.menus_ciclicos", False) and abs(nueva - self.pos) == 1:
				self.pos = nueva % len(ops)
				self.sonar("ui_borde")
				self.anunciar()
				return
			self.sonar("ui_borde")
			self.anunciar()
			return
		self.pos = nueva
		self.sonar("ui_mover")
		self.anunciar()

	def actualizar(self, dt: float) -> None:
		"""Opción de avisos «repetir si estás inactivo»: pasado ese tiempo sin tocar nada, se repite la opción actual."""
		cfg = getattr(self.app, "cfg", None)
		cada = float(cfg.obtener("avisos.repetir_inactivo", 0) or 0) if cfg is not None else 0.0
		if cada <= 0:
			return
		self._inactivo = getattr(self, "_inactivo", 0.0) + dt
		if self._inactivo >= cada:
			self._inactivo = 0.0
			self.anunciar()

	def tecla(self, ev) -> None:
		self._inactivo = 0.0
		k = ev.key
		if registro_pruebas.activo():
           # registro opcional para probadores: menús donde alguien se atasca
			registro_pruebas.tecla_menu(self, "elegir" if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) else "volver"
										if k == pygame.K_ESCAPE else "ayuda" if k == pygame.K_F1 else "mover")
		ops = self.opciones
		if k == pygame.K_UP:
			self.mover(self.pos - 1)
		elif k == pygame.K_DOWN:
			self.mover(self.pos + 1)
		elif k == pygame.K_HOME:
			self.mover(0)
		elif k == pygame.K_END:
			self.mover(len(ops) - 1)
		elif k == pygame.K_PAGEUP:
			self.mover(max(0, self.pos - 10))
		elif k == pygame.K_PAGEDOWN:
			self.mover(min(len(ops) - 1, self.pos + 10))
		elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
			if ops:
				self.activar(ops[self.pos])
		elif k in (pygame.K_LEFT, pygame.K_RIGHT):
			if ops:
				self.ajustar(ops[self.pos], -1 if k == pygame.K_LEFT else 1)
		elif k == pygame.K_ESCAPE:
			self.sonar("ui_cancelar")
			self._volver()
		elif k == pygame.K_F1:
			if ops and ops[self.pos].ayuda:
				self.decir(_txt(ops[self.pos].ayuda))
			elif self.ayuda:
				self.decir(_txt(self.ayuda))
			else:
				self.decir(tr("Flechas para moverte, Intro para elegir, izquierda y derecha para cambiar un ajuste, Escape para volver."))
		elif k == pygame.K_F2:
			self.app.voz.repetir()
		elif ev.unicode and ev.unicode.isprintable() and not ev.unicode.isspace() and not (ev.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT)):
			letra = ev.unicode.lower()
			n = len(ops)
			for i in range(1, n + 1):
				j = (self.pos + i) % n
				if _txt(ops[j].texto).lower().lstrip("¿¡«").startswith(letra):
					self.pos = j
					self.sonar("ui_mover")
					self.anunciar()
					return
			self.sonar("ui_borde")

	def activar(self, o: Opcion) -> None:
		if o.casilla is not None and o.accion is not None:
			self.sonar("ui_ajuste")
			try:
				o.accion()
			except Exception:
				self.app.fallo("activar una casilla")
			self.anunciar()
			return
		if o.es_ajuste() and o.accion is None:
			self.ajustar(o, 1)
			return
		if o.accion is None:
			self.sonar("ui_error")
			return
		self.sonar("ui_aceptar")
		try:
			o.accion()
		except Exception:
			self.app.fallo("ejecutar una opción del menú")

	def ajustar(self, o: Opcion, delta: int) -> None:
		if not o.es_ajuste() or not o.valores:
			if o.casilla is not None and o.accion is not None:
				self.activar(o)
			return
		nuevo = o.indice + delta
		if nuevo < 0 or nuevo >= len(o.valores):
			self.sonar("ui_borde")
			self.decir(_txt(o.valores[o.indice][1]))
			return
		o.indice = nuevo
		self.sonar("ui_ajuste")
		if o.al_cambiar is not None:
			try:
				o.al_cambiar(o.valores[o.indice][0])
			except Exception:
				self.app.fallo("cambiar un ajuste")
		self.decir(_txt(o.valores[o.indice][1]))


def ajuste(texto, valores, actual, al_cambiar, ayuda="") -> Opcion:
	"""Un ajuste con sus valores; empieza en el valor actual (o el más cercano si es numérico)."""
	idx = 0
	for i, (v, _) in enumerate(valores):
		if v == actual:
			idx = i
			break
	else:
		if isinstance(actual, (int, float)):
			idx = min(range(len(valores)), key=lambda i: abs(float(valores[i][0]) - float(actual)) if isinstance(valores[i][0], (int, float)) else 1e9)
	return Opcion(texto, valores=valores, indice=idx, al_cambiar=al_cambiar, ayuda=ayuda)


class Dialogo(Pantalla):
	"""Un texto que se lee línea a línea con las flechas. Intro o Escape cierran."""

	def __init__(self, app, titulo, lineas, al_cerrar=None, musica=None):
		super().__init__(app)
		self.titulo = titulo
		self.lineas = [str(x) for x in (lineas if isinstance(lineas, list) else str(lineas).split("\n")) if str(x).strip()]
		self.pos = 0
		self.al_cerrar = al_cerrar
		if musica:
			self.musica = musica

	def al_entrar(self) -> None:
		self.sonar("ui_abrir")
		primero = self.lineas[0] if self.lineas else ""
		extra = tr("Flechas para leer línea a línea, Intro o Escape para cerrar.") if len(self.lineas) > 1 else ""
		self.decir(f"{_txt(self.titulo)}. {primero} {extra}")

	def tecla(self, ev) -> None:
		k = ev.key
		if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
			self.sonar("ui_cancelar")
			self.cerrar()
			if self.al_cerrar:
				self.al_cerrar()
			return
		if not self.lineas:
			return
		nuevo = self.pos
		if k == pygame.K_DOWN:
			nuevo = self.pos + 1
		elif k == pygame.K_UP:
			nuevo = self.pos - 1
		elif k == pygame.K_HOME:
			nuevo = 0
		elif k == pygame.K_END:
			nuevo = len(self.lineas) - 1
		elif k == pygame.K_PAGEDOWN:
			nuevo = min(len(self.lineas) - 1, self.pos + 8)
		elif k == pygame.K_PAGEUP:
			nuevo = max(0, self.pos - 8)
		elif k == pygame.K_F2:
			self.decir(self.lineas[self.pos])
			return
		else:
			return
		if nuevo < 0 or nuevo >= len(self.lineas):
			self.sonar("ui_borde")
			self.decir(self.lineas[self.pos])
			return
		self.pos = nuevo
		self.sonar("ui_mover")
		self.decir(self.lineas[self.pos])


class EntradaTexto(Pantalla):
	"""Escribir un texto: cada letra se dice, Retroceso borra y la dice, Intro acepta, Escape cancela."""
	repetir_teclas = True

	def __init__(self, app, titulo, al_aceptar, inicial="", maximo=200, numerico=False):
		super().__init__(app)
		self.titulo = titulo
		self.valor = str(inicial)
		self.al_aceptar = al_aceptar
		self.maximo = maximo
		self.numerico = numerico

	def al_entrar(self) -> None:
		pygame.key.start_text_input()
		self.sonar("ui_abrir")
		actual = tr("Texto actual: {t}.").format(t=self.valor) if self.valor else tr("Vacío.")
		extra = ""
		mando = getattr(self.app, "mando", None)
		if mando is not None and getattr(mando, "activo", False):
			extra = " " + tr("Con el mando: cruceta arriba y abajo eligen la letra, derecha la escribe, izquierda borra, A acepta.")
		self.decir(f"{_txt(self.titulo)}. {actual} " + tr("Escribe y pulsa Intro. Escape cancela.") + extra)

	def al_salir(self) -> None:
		pygame.key.stop_text_input()

	def texto(self, t: str) -> None:
		for c in t:
			if not c.isprintable() or len(self.valor) >= self.maximo:
				continue
			if self.numerico and not (c.isdigit() or c in "-.,"):
				self.sonar("ui_error")
				continue
			self.valor += c
			self.decir(c if c != " " else tr("espacio"))

	LETRAS = " abcdefghijklmnñopqrstuvwxyzáéíóú0123456789.,:;-_/@?!¿¡'()"
	NUMEROS = "0123456789-.,"

	def _tecla_mando(self, k) -> bool:
		"""Con el mando: cruceta arriba y abajo eligen letra, derecha la escribe, izquierda borra, LB y RB saltan de grupo."""
		juego = self.NUMEROS if self.numerico else self.LETRAS
		i = getattr(self, "_letra", 0)
		if k in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
			paso = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -10, pygame.K_PAGEDOWN: 10}[k]
			self._letra = (i + paso) % len(juego)
			c = juego[self._letra]
			self.sonar("ui_mover")
			self.decir(tr("espacio") if c == " " else c)
			return True
		if k == pygame.K_RIGHT:
			self.texto(juego[i % len(juego)])
			return True
		if k == pygame.K_LEFT:
			self.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, mod=0, unicode=""))
			return True
		if k == pygame.K_HOME:
			self.decir(tr("Con el mando: cruceta arriba y abajo eligen la letra, LB y RB saltan de diez en diez, derecha la escribe, izquierda borra, "
						  "X lee lo escrito, A acepta y B cancela."))
			return True
		if k == pygame.K_F2:
			self.decir(self.valor or tr("Vacío."))
			return True
		return False

	def tecla(self, ev) -> None:
		k = ev.key
		if getattr(ev, "mando", False) and self._tecla_mando(k):
			return
		if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
			self.sonar("ui_aceptar")
			valor = self.valor.strip()
			self.cerrar()
			try:
				self.al_aceptar(valor)
			except Exception:
				self.app.fallo("aceptar un texto")
		elif k == pygame.K_ESCAPE:
			self.sonar("ui_cancelar")
			self.decir(tr("Cancelado."))
			self.cerrar()
		elif k == pygame.K_BACKSPACE:
			if self.valor:
				borrado = self.valor[-1]
				self.valor = self.valor[:-1]
				self.decir(borrado if borrado != " " else tr("espacio"))
			else:
				self.sonar("ui_borde")
		elif k in (pygame.K_UP, pygame.K_DOWN, pygame.K_F2):
			self.decir(self.valor or tr("Vacío."))


def confirmar(app, pregunta, al_si, al_no=None) -> Menu:
	def si():
		app.quitar(m)
		al_si()

	def no():
		app.quitar(m)
		if al_no:
			al_no()

	m = Menu(app, pregunta, [Opcion(tr("Sí"), si), Opcion(tr("No"), no)], al_escape=no, con_volver=False)
	app.poner(m)
	return m
