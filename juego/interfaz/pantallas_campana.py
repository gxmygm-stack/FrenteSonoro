"""Pantallas de las campañas: lista, campaña con su prólogo y sus misiones, y la narración de cada misión."""
from __future__ import annotations

import pygame

from ..nucleo.i18n import tr
from ..simulacion import campanas, datos
from . import partida
from .menus import Dialogo, Menu, Opcion, ajuste


class PantallaNarracion(Dialogo):
	"""Una escena narrada: suena la grabación si existe y si no la lee la voz del juego. Las flechas leen el texto
	línea a línea; Intro o Escape la cortan y siguen."""

	def __init__(self, app, titulo, texto, clave_audio: str, al_cerrar=None):
		lineas = [x.strip() for x in texto.replace(". ", ".\n").split("\n") if x.strip()]
		super().__init__(app, titulo, lineas, al_cerrar=al_cerrar, musica="briefing")
		self.texto = texto
		self.clave_audio = clave_audio
		self._sonido = None

	def al_entrar(self):
		voces = self.app.voces
		nombre = voces.narracion(self.clave_audio) if hasattr(voces, "narracion") else None
		if nombre:
			self.decir(str(self.titulo))
			self._sonido = self.app.motor.reproducir(nombre, None, "interfaz", 1.0)
			self.app.voz.historial.append(self.texto)
		else:
			self.decir(f"{self.titulo}. {self.texto}")

	def al_salir(self):
		if self._sonido is not None:
			self.app.motor.parar(self._sonido)
			self._sonido = None

	def tecla(self, ev):
		if ev.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_HOME, pygame.K_END) and self._sonido is not None:
			self.app.motor.parar(self._sonido)
			self._sonido = None
		super().tecla(ev)


class MenuCampanas(Menu):
	musica = "briefing"

	GRUPOS = (("segunda_guerra", "Segunda Guerra Mundial"), ("vietnam", "Guerra de Vietnam"), ("", "Historias originales"))

	def __init__(self, app, guerra: str | None = None):
		self.guerra = guerra
		titulo = tr("Campañas") if guerra is None else tr({**dict(self.GRUPOS), **datos.eras()}.get(guerra, "Campañas"))
		super().__init__(app, titulo, self._ops, ayuda=tr("Cada campaña cuenta una historia en varias misiones. Se juegan en orden: al cumplir una, se abre la siguiente."))

	def _todas(self) -> list[dict]:
		"""Las campañas, leídas una sola vez al abrir el menú (1.4.9, foro): el menú pide sus opciones varias veces por
		cada tecla, y leer y descifrar todas las campañas cada vez costaba de 150 ms a varios segundos por pulsación en
		un ordenador lento; con una flecha mantenida el menú se movía solo y el juego acababa colgándose."""
		if self.__dict__.get("_cache_todas") is None:
			self._cache_todas = campanas.listar()
		return self._cache_todas

	def _ops(self):
		ops = []
		todas = self._todas()
		grupos = list(self.GRUPOS[:2]) + [(k, v) for k, v in datos.eras().items() if k not in dict(self.GRUPOS)] + [self.GRUPOS[2]]
		if self.guerra is None:
			# Primero, las guerras: dentro se elige el bando.
			for g, nombre in grupos:

				lista = [c for c in todas if c.get("guerra", "") == g]
				if lista:
					ops.append(Opcion(tr("{g}, {n} campañas").format(g=tr(nombre), n=len(lista)), lambda g=g: self.app.poner(MenuCampanas(self.app, g)),
									  tr("Elige el bando con el que quieres vivirla: cada campaña es la de un ejército.")))
			return ops or [Opcion(tr("No hay campañas instaladas."), None, tr("Las campañas están en data, campanas, y las de los mods en cada mod. Si no hay ninguna, revisa que los mods estén activos."))]
		for c in [c for c in todas if c.get("guerra", "") == self.guerra]:

			hechas = campanas.progreso(self.app.cfg, c["id"])
			total = len(c["misiones"])
			estado = tr("terminada") if hechas >= total else tr("{h} de {t} misiones").format(h=hechas, t=total)
			# 1.4.9 (incidencia 10 y PR 11, de gxmygm-stack): la campaña puede traer su propia «etiqueta» («China (1937-1945)»);
			# si no, el nombre del ejército, que lleva las fechas de su equipo y no las de la historia.
			bando = campanas.texto(c.get("etiqueta")) or tr(datos.nacion(c.get("nacion", "")).get("nombre", ""))
			ops.append(Opcion(f"{campanas.texto(c.get('nombre'))}" + (f", {bando}" if bando else "") + f", {estado}", self._abrir(c),
							  campanas.texto(c.get("descripcion", ""))))

		if not ops:
			ops.append(Opcion(tr("No hay campañas instaladas."), None, tr("Las campañas están en data, campanas, y las de los mods en cada mod. Si no hay ninguna, revisa que los mods estén activos.")))
		return ops

	def _abrir(self, c):
		return lambda: self.app.poner(MenuCampana(self.app, c))


class MenuCampana(Menu):
	musica = "briefing"

	def __init__(self, app, c):
		self.c = c
		super().__init__(app, campanas.texto(c.get("nombre")), self._ops, intro=campanas.texto(c.get("descripcion", "")))

	def _ops(self):
		c = self.c
		hechas = campanas.progreso(self.app.cfg, c["id"])
		ops = [Opcion(tr("Escuchar el prólogo"), lambda: self._narrar(tr("Prólogo"), c.get("prologo"), campanas.clave_narracion(c["id"], None, "prologo")),
					  tr("La narración que cuenta cómo empieza la historia de esta campaña."))]
		if c.get("personajes"):
			ops.append(Opcion(tr("Personajes"), self._personajes, tr("Quién es quién en esta campaña, para reconocer sus voces por radio.")))
		for i, m in enumerate(c["misiones"]):
			cap = campanas.texto(m.get("capitulo")) or tr("Misión {n}").format(n=i + 1)
			if i < hechas:
				ops.append(Opcion(tr("{c}: {n}, cumplida").format(c=cap, n=m["nombre"]), self._mision(m), tr("Ya la has cumplido. Intro para volver a jugarla o escuchar su introducción.")))
			elif i == hechas:
				ops.append(Opcion(tr("{c}: {n}, siguiente").format(c=cap, n=m["nombre"]), self._mision(m), tr("La siguiente misión de la historia. Intro para prepararla y jugarla.")))
			else:
				ops.append(Opcion(tr("{c}: bloqueada").format(c=cap), None, tr("Cumple la misión anterior para abrirla.")))
		if hechas >= len(c["misiones"]) and c.get("epilogo"):
			ops.append(Opcion(tr("Escuchar el epílogo"), lambda: self._narrar(tr("Epílogo"), c.get("epilogo"), campanas.clave_narracion(c["id"], None, "epilogo")),
							  tr("La narración del final de la campaña.")))
		return ops

	def al_entrar(self):
		super().al_entrar()
		if campanas.progreso(self.app.cfg, self.c["id"]) == 0 and not getattr(self, "_prologo_oido", False) and self.c.get("prologo"):
			self._prologo_oido = True
			self._narrar(tr("Prólogo"), self.c.get("prologo"), campanas.clave_narracion(self.c["id"], None, "prologo"))

	def _narrar(self, titulo, texto, clave):
		self.app.poner(PantallaNarracion(self.app, titulo, campanas.texto(texto), clave))

	def _personajes(self):
		lineas = [f"{tr(p.get('nombre', ''))}: {campanas.texto(p.get('descripcion', ''))}" for p in self.c.get("personajes", [])]
		self.app.poner(Dialogo(self.app, tr("Personajes"), lineas))

	def _mision(self, m):
		return lambda: self.app.poner(MenuMisionCampana(self.app, self.c, m))


class MenuMisionCampana(Menu):
	musica = "briefing"

	def __init__(self, app, c, m):
		self.c = c
		self.m = m
		clases = [(k, datos.clases()[k]["nombre"]) for k in datos.orden_clases()]
		self.clase = m.get("clase_recomendada", "asalto")
		ops = [Opcion(tr("Jugar"), self._jugar, tr("Empieza la misión. En la partida, la K dice el objetivo y Mayúsculas K repite la última instrucción u orden.")),
			   Opcion(tr("Escuchar la introducción"), self._intro, tr("La narración que pone en situación antes de la misión.")),
			   Opcion(tr("Leer el briefing"), lambda: app.poner(Dialogo(app, m["nombre"], m.get("briefing", "").replace(". ", ".\n"))),
					  tr("Qué hay que hacer en la misión, para leerlo línea a línea con las flechas.")),
			   ajuste(tr("Tu clase al empezar"), clases, self.clase, lambda v: setattr(self, "clase", v),
					  tr("Con qué clase de soldado empiezas; la misión recomienda una. Puedes cambiarla al reaparecer."))]
		cap = campanas.texto(m.get("capitulo"))
		super().__init__(app, f"{cap}: {m['nombre']}" if cap else m["nombre"], ops)

	def al_entrar(self):
		super().al_entrar()
		if not getattr(self, "_intro_oida", False) and self.m.get("narracion_inicio"):
			self._intro_oida = True
			self._intro()

	def _intro(self):
		if self.m.get("narracion_inicio"):
			self.app.poner(PantallaNarracion(self.app, tr("Introducción"), campanas.texto(self.m["narracion_inicio"]),
											 campanas.clave_narracion(self.c["id"], self.m["_indice"], "inicio")))
		else:
			self.decir(self.m.get("briefing", ""))

	def _jugar(self):
		m = self.m
		info_campana = {"id": self.c["id"], "indice": m["_indice"], "total": len(self.c["misiones"]), "narracion_fin": m.get("narracion_fin"),
						"epilogo": self.c.get("epilogo") if m["_indice"] == len(self.c["misiones"]) - 1 else None}
		partida.iniciar_local(self.app, m["ficha_mapa"], "mision", dificultad=m.get("dificultad", "normal"), equipo=m.get("equipo_jugador", "A"),
							  clase=self.clase, mision=m, campana=info_campana)
