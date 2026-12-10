"""Diálogos propios del editor: informes, nuevo mapa, misión, pack, mod e idioma, mods instalados, añadir, plantillas y
sonidos de un pack.

Todos siguen las mismas reglas: etiqueta creada antes de cada control, letras de acceso sin repetir dentro de cada
diálogo, botones en español con acelerador, Escape cancela, Ctrl+H explica el control enfocado y, al cerrar, el foco
vuelve a donde estaba (``mostrar_modal``).
"""
from __future__ import annotations

import logging

import wx

from editor import modelo
from editor.accesibilidad.dialogos import crear_botonera, preparar_dialogo
from editor.accesibilidad.nombres import crear_campo

log = logging.getLogger("frente.editor.dialogos")


def mostrar_modal(dialogo: wx.Dialog, leer=None):
	"""Muestra un diálogo modal, lo destruye y devuelve el foco al control que lo abrió.

	Con ``leer`` (una función que recibe el diálogo) devuelve ``(resultado, leer(dialogo))``, leído antes de destruirlo.
	"""
	foco_previo = wx.Window.FindFocus()
	try:
		resultado = dialogo.ShowModal()
		return (resultado, leer(dialogo)) if leer is not None else resultado
	finally:
		dialogo.Destroy()
		if foco_previo:
			try:
				foco_previo.SetFocus()
			except RuntimeError:
				log.debug("El control que tenía el foco ya no existe", exc_info=True)


def _cerrar_panel(dialogo: wx.Dialog, panel: wx.Panel, sizer: wx.Sizer) -> None:
	panel.SetSizer(sizer)
	marco = wx.BoxSizer(wx.VERTICAL)
	marco.Add(panel, 1, wx.EXPAND)
	dialogo.SetSizerAndFit(marco)
	dialogo.CentreOnParent()


class DialogoInforme(wx.Dialog):
	"""Texto largo en un campo de solo lectura que se recorre línea a línea y se puede copiar."""

	def __init__(self, padre: wx.Window | None, titulo: str, texto: str, etiqueta: str = "&Informe:"):
		super().__init__(padre, title=titulo, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=titulo)
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		_, self.texto = crear_campo(
			panel, etiqueta, wx.TextCtrl, value=texto, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP,
			size=(620, 380), ayuda="Texto del informe, de solo lectura. Recórrelo con las flechas; puedes copiarlo.", sizer=sizer)
		sizer.GetItem(self.texto).SetProportion(1)
		botones = wx.BoxSizer(wx.HORIZONTAL)
		copiar = wx.Button(panel, label="&Copiar todo")
		copiar.SetHelpText("Copia el informe completo al portapapeles.")
		copiar.Bind(wx.EVT_BUTTON, self._copiar)
		cerrar = wx.Button(panel, wx.ID_CANCEL, "C&errar")
		cerrar.SetDefault()
		botones.Add(copiar, 0, wx.ALL, 5)
		botones.Add(cerrar, 0, wx.ALL, 5)
		sizer.Add(botones, 0, wx.ALIGN_RIGHT | wx.ALL, 5)
		_cerrar_panel(self, panel, sizer)
		preparar_dialogo(self, foco_inicial=self.texto)

	def _copiar(self, _evento=None) -> None:
		if wx.TheClipboard.Open():
			try:
				wx.TheClipboard.SetData(wx.TextDataObject(self.texto.GetValue()))
			finally:
				wx.TheClipboard.Close()
			from editor.accesibilidad import voz
			voz.hablar("Informe copiado al portapapeles.")


def mostrar_informe(padre: wx.Window | None, titulo: str, texto: str, etiqueta: str = "&Informe:") -> None:
	mostrar_modal(DialogoInforme(padre, titulo, texto, etiqueta))


class DialogoNuevoMapa(wx.Dialog):
	def __init__(self, padre: wx.Window | None):
		super().__init__(padre, title="Nuevo mapa", name="Nuevo mapa")
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		_, self.nombre = crear_campo(panel, "&Nombre del mapa:", wx.TextCtrl, value="Mi mapa", size=(320, -1),
									 ayuda="Nombre con el que el mapa aparece en el juego. Es obligatorio.", sizer=sizer)
		self._biomas = list(modelo.biomas())
		_, self.bioma = crear_campo(panel, "&Bioma:", wx.Choice, choices=self._biomas,
									ayuda="Tipo de terreno: campo, desierto, costa, islas o puerto. Costa, islas y puerto llevan agua y barcos.", sizer=sizer)
		self.bioma.SetSelection(0)
		_, self.semilla = crear_campo(panel, "&Semilla:", wx.SpinCtrl, min=1, max=999_999, initial=1,
									  ayuda="Número que decide todo lo que el mapa no fija: la misma semilla da siempre el mismo mapa.", sizer=sizer)
		sizer.Add(crear_botonera(panel, wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 10)
		_cerrar_panel(self, panel, sizer)
		preparar_dialogo(self, foco_inicial=self.nombre)
		self.Bind(wx.EVT_BUTTON, self._aceptar, id=wx.ID_OK)

	def _aceptar(self, evento) -> None:
		if not self.nombre.GetValue().strip():
			from editor.accesibilidad.dialogos import mostrar_error
			mostrar_error(self, "El mapa necesita un nombre.")
			self.nombre.SetFocus()
			return
		evento.Skip()

	def valores(self) -> tuple[str, str, int]:
		return self.nombre.GetValue().strip(), self._biomas[self.bioma.GetSelection()], self.semilla.GetValue()


class DialogoNuevaMision(wx.Dialog):
	"""Elige mapa, plantilla, equipo, dificultad y nombre para ``generador_misiones.generar``."""

	def __init__(self, padre: wx.Window | None, mapas: list[modelo.EntradaArchivo]):
		super().__init__(padre, title="Nueva misión", name="Nueva misión")
		self._mapas = mapas
		self._plantillas = list(modelo.plantillas_mision().items())
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		_, self.mapa = crear_campo(panel, "&Mapa:", wx.Choice,
								   choices=[f"{modelo.NOMBRES_CATEGORIA[m.categoria]}: {m.etiqueta}" for m in mapas],
								   ayuda="Mapa en el que se juega la misión. La misión guarda una copia de su ficha.", sizer=sizer)
		self.mapa.SetSelection(0 if mapas else wx.NOT_FOUND)
		_, self.plantilla = crear_campo(panel, "&Plantilla:", wx.Choice, choices=[n for _, n in self._plantillas],
										ayuda="Tipo de misión: decide qué objetivos se generan.", sizer=sizer)
		self.plantilla.SetSelection(0)
		_, self.equipo = crear_campo(panel, "&Equipo del jugador:", wx.Choice, choices=["A (Aliados)", "B (Eje)"],
									 ayuda="Equipo con el que juega quien hace la misión.", sizer=sizer)
		self.equipo.SetSelection(0)
		_, self.dificultad = crear_campo(panel, "&Dificultad:", wx.Choice, choices=["Fácil", "Normal", "Difícil"],
										 ayuda="Cambia los tickets de cada equipo y el número de enemigos.", sizer=sizer)
		self.dificultad.SetSelection(1)
		_, self.nombre = crear_campo(panel, "&Nombre (vacío para uno al azar):", wx.TextCtrl, size=(320, -1),
									 ayuda="Nombre de la operación. Si lo dejas vacío, se inventa uno.", sizer=sizer)
		_, self.semilla = crear_campo(panel, "&Semilla:", wx.SpinCtrl, min=0, max=999_999, initial=0,
									  ayuda="Cero para una misión al azar; otro número da siempre la misma misión.", sizer=sizer)
		sizer.Add(crear_botonera(panel, wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 10)
		_cerrar_panel(self, panel, sizer)
		preparar_dialogo(self, foco_inicial=self.mapa)

	def valores(self) -> dict:
		return {
			"mapa": self._mapas[self.mapa.GetSelection()] if self._mapas and self.mapa.GetSelection() >= 0 else None,
			"plantilla": self._plantillas[self.plantilla.GetSelection()][0],
			"equipo": "AB"[self.equipo.GetSelection()],
			"dificultad": modelo.DIFICULTADES[self.dificultad.GetSelection()],
			"nombre": self.nombre.GetValue().strip(),
			"semilla": self.semilla.GetValue() or None,
		}


TIPOS_NUEVOS = (
	("copia", "Copia del último elemento hermano"),
	("texto", "Texto"),
	("entero", "Número entero"),
	("decimal", "Número decimal"),
	("bool", "Sí o no"),
	("lista", "Lista vacía"),
	("objeto", "Objeto vacío"),
)
VALORES_NUEVOS = {"texto": "", "entero": 0, "decimal": 0.0, "bool": False}


class DialogoAnadir(wx.Dialog):
	"""Dónde añadir (dentro del elemento o junto a él), con qué clave y de qué tipo."""

	def __init__(self, padre: wx.Window | None, destinos: list[tuple[str, bool, str]], hay_hermanos: list[bool]):
		"""
		:param destinos: (descripción, es_objeto, clave sugerida) de cada lugar posible.
		:param hay_hermanos: si en cada destino hay elementos que copiar.
		"""
		super().__init__(padre, title="Añadir elemento", name="Añadir elemento")
		self._destinos = destinos
		self._hay_hermanos = hay_hermanos
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		_, self.destino = crear_campo(panel, "&Ubicación:", wx.Choice, choices=[d[0] for d in destinos],
									  ayuda="Dónde se añade: dentro del elemento elegido o a su lado, en el mismo nivel.", sizer=sizer)
		self.destino.SetSelection(0)
		_, self.clave = crear_campo(panel, "&Nombre de la clave:", wx.TextCtrl, size=(300, -1),
									ayuda="Identificador del elemento nuevo dentro del objeto. En las listas no hace falta.", sizer=sizer)
		_, self.tipo = crear_campo(panel, "&Tipo de valor:", wx.Choice, choices=[t[1] for t in TIPOS_NUEVOS],
								   ayuda="Qué contiene el elemento nuevo. La copia de un hermano trae ya todos sus campos para cambiarlos.", sizer=sizer)
		sizer.Add(crear_botonera(panel, wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 10)
		_cerrar_panel(self, panel, sizer)
		self.destino.Bind(wx.EVT_CHOICE, lambda _e: self._actualizar())
		self.Bind(wx.EVT_BUTTON, self._aceptar, id=wx.ID_OK)
		self._actualizar()
		preparar_dialogo(self, foco_inicial=self.destino if len(destinos) > 1 else (self.clave if self.clave.IsEnabled() else self.tipo))

	def _actualizar(self) -> None:
		i = self.destino.GetSelection()
		_, es_objeto, sugerida = self._destinos[i]
		self.clave.Enable(es_objeto)
		self.clave.SetValue(sugerida if es_objeto else "")
		self.tipo.SetSelection(0 if self._hay_hermanos[i] else 1)

	def _aceptar(self, evento) -> None:
		if self.clave.IsEnabled() and not self.clave.GetValue().strip():
			from editor.accesibilidad.dialogos import mostrar_error
			mostrar_error(self, "Escribe el nombre de la clave del elemento nuevo.")
			self.clave.SetFocus()
			return
		if TIPOS_NUEVOS[self.tipo.GetSelection()][0] == "copia" and not self._hay_hermanos[self.destino.GetSelection()]:
			from editor.accesibilidad.dialogos import mostrar_error
			mostrar_error(self, "Ahí no hay ningún elemento que copiar. Elige otro tipo de valor.")
			self.tipo.SetFocus()
			return
		evento.Skip()

	def valores(self) -> tuple[int, str, str]:
		"""(índice del destino, clave, tipo de valor)."""
		return self.destino.GetSelection(), self.clave.GetValue().strip(), TIPOS_NUEVOS[self.tipo.GetSelection()][0]


# ------------------------------------------------------------------ letras de acceso automáticas
_DIFICILES = set("áéíóúü")


def poner_letras(etiquetas: list[str], ocupadas: str = "ac") -> list[str]:
	"""Pone a cada etiqueta una letra de acceso que no se repita ni choque con las ocupadas (Aceptar y Cancelar).

	Prueba primero la inicial de cada palabra y después el resto de letras; evita las vocales con tilde, que no se
	pulsan con Alt en el teclado español. Si no queda ninguna, la etiqueta se queda sin letra.
	"""
	usadas = set(ocupadas.lower())
	salida = []
	for e in etiquetas:
		limpia = e.replace("&", "")
		candidatas = [i for i, c in enumerate(limpia) if (i == 0 or limpia[i - 1] == " ") and c.isalnum()]
		candidatas += [i for i, c in enumerate(limpia) if c.isalnum() and i not in candidatas]
		elegida = next((i for i in candidatas if limpia[i].lower() not in usadas and limpia[i].lower() not in _DIFICILES), None)
		if elegida is None:
			salida.append(limpia)
			continue
		usadas.add(limpia[elegida].lower())
		salida.append(limpia[:elegida] + "&" + limpia[elegida:])
	return salida


class DialogoPlantilla(wx.Dialog):
	"""Formulario generado a partir de una plantilla: una etiqueta y un control por campo.

	``al_aceptar(valores)`` crea el elemento; si lanza ErrorEdicion, se muestra el error y el diálogo sigue abierto
	con el foco en el primer campo, para corregirlo.
	"""

	def __init__(self, padre: wx.Window | None, plantilla, al_aceptar):
		super().__init__(padre, title=plantilla.nombre, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name=plantilla.nombre)
		self.plantilla = plantilla
		self.al_aceptar = al_aceptar
		self.resultado = None
		self.controles: list[tuple[object, wx.Window]] = []
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		if plantilla.descripcion:
			texto = wx.StaticText(panel, label=plantilla.descripcion)
			texto.Wrap(460)
			sizer.Add(texto, 0, wx.ALL, 8)
		etiquetas = poner_letras([c.etiqueta + ("" if c.tipo == "bool" else ":") for c in plantilla.campos])
		for campo, etiqueta in zip(plantilla.campos, etiquetas):
			ayuda = campo.ayuda or campo.etiqueta
			if campo.tipo == "bool":
				control = wx.CheckBox(panel, label=etiqueta)
				control.SetValue(bool(campo.defecto))
				control.SetHelpText(ayuda)
				sizer.Add(control, 0, wx.ALL, 5)
			elif campo.tipo == "eleccion":
				_, control = crear_campo(panel, etiqueta, wx.Choice, choices=[t for _, t in campo.opciones], ayuda=ayuda, sizer=sizer)
				valores = [v for v, _ in campo.opciones]
				control.SetSelection(valores.index(campo.defecto) if campo.defecto in valores else (0 if valores else wx.NOT_FOUND))
			elif campo.tipo == "combo":
				_, control = crear_campo(panel, etiqueta, wx.ComboBox, value=str(campo.defecto or ""), choices=list(campo.opciones),
										 style=wx.CB_DROPDOWN, ayuda=ayuda + " Puedes elegir de la lista o escribir otro.", sizer=sizer)
			elif campo.tipo == "entero":
				_, control = crear_campo(panel, etiqueta, wx.SpinCtrl, min=-1_000_000, max=1_000_000, initial=int(campo.defecto or 0),
										 ayuda=ayuda, sizer=sizer)
			else:
				multi = campo.tipo == "largo"
				valor = "" if campo.defecto is None else str(campo.defecto)
				_, control = crear_campo(panel, etiqueta, wx.TextCtrl, value=valor, style=wx.TE_MULTILINE if multi else 0,
										 size=(420, 90) if multi else (420, -1), ayuda=ayuda, sizer=sizer)
			self.controles.append((campo, control))
		sizer.Add(crear_botonera(panel, wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 10)
		_cerrar_panel(self, panel, sizer)
		self.Bind(wx.EVT_BUTTON, self._aceptar, id=wx.ID_OK)
		preparar_dialogo(self, foco_inicial=self.controles[0][1] if self.controles else None)

	def valores(self) -> dict:
		"""Lee los controles. Lanza ValueError con el campo que falla si un número no se entiende."""
		salida = {}
		for campo, c in self.controles:
			if campo.tipo == "bool":
				salida[campo.clave] = c.GetValue()
			elif campo.tipo == "eleccion":
				i = c.GetSelection()
				salida[campo.clave] = campo.opciones[i][0] if i >= 0 else None
			elif campo.tipo == "entero":
				salida[campo.clave] = int(c.GetValue())
			elif campo.tipo == "decimal":
				try:
					salida[campo.clave] = float(c.GetValue().strip().replace(",", "."))
				except ValueError:
					raise ValueError(campo.etiqueta) from None
			else:
				salida[campo.clave] = c.GetValue()
		return salida

	def _control_de(self, etiqueta: str) -> wx.Window | None:
		return next((c for campo, c in self.controles if campo.etiqueta == etiqueta), None)

	def _aceptar(self, _evento) -> None:
		from editor.accesibilidad.dialogos import mostrar_error
		try:
			valores = self.valores()
		except ValueError as e:
			mostrar_error(self, f"«{e}» debe ser un número (los decimales con punto o coma).")
			control = self._control_de(str(e))
			if control:
				control.SetFocus()
			return
		try:
			self.resultado = self.al_aceptar(valores)
		except modelo.ErrorEdicion as e:
			mostrar_error(self, str(e))
			if self.controles:
				self.controles[0][1].SetFocus()
			return
		self.EndModal(wx.ID_OK)


class DialogoNuevoPack(wx.Dialog):
	def __init__(self, padre: wx.Window | None):
		super().__init__(padre, title="Nuevo pack de sonidos", name="Nuevo pack de sonidos")
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		texto = wx.StaticText(panel, label="Un pack sustituye los sonidos de serie que traiga; los demás siguen sonando como siempre. "
										   "Se elige en las opciones de sonido del juego.")
		texto.Wrap(440)
		sizer.Add(texto, 0, wx.ALL, 8)
		_, self.ident = crear_campo(panel, "&Identificador (nombre de la carpeta):", wx.TextCtrl, value="mi_pack", size=(320, -1),
									ayuda="Minúsculas sin tilde, números y guion bajo. Es el nombre de la carpeta en data/sonidos/packs.", sizer=sizer)
		_, self.nombre = crear_campo(panel, "&Nombre:", wx.TextCtrl, value="Mi pack", ayuda="Nombre con el que se elige en el juego.", sizer=sizer)
		_, self.autor = crear_campo(panel, "A&utor:", wx.TextCtrl, sizer=sizer)
		_, self.version = crear_campo(panel, "&Versión:", wx.TextCtrl, value="1.0", sizer=sizer)
		_, self.descripcion = crear_campo(panel, "&Descripción:", wx.TextCtrl, style=wx.TE_MULTILINE, size=(320, 70), sizer=sizer)
		_, self.licencia = crear_campo(panel, "&Licencia:", wx.TextCtrl, value="CC0", ayuda="Licencia de los sonidos, por ejemplo CC0 o CC BY 4.0.", sizer=sizer)
		sizer.Add(crear_botonera(panel, wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 10)
		_cerrar_panel(self, panel, sizer)
		preparar_dialogo(self, foco_inicial=self.ident)

	def valores(self) -> dict:
		return {"identificador_pack": self.ident.GetValue(), "nombre": self.nombre.GetValue(), "autor": self.autor.GetValue(),
				"version": self.version.GetValue(), "descripcion": self.descripcion.GetValue(), "licencia": self.licencia.GetValue()}


class DialogoNuevoMod(wx.Dialog):
	"""Ficha del mod nuevo (mod.json) y los archivos con los que empieza. Las subcarpetas se crean siempre."""

	ARCHIVOS = (("A&rmas", "armas", True), ("Cla&ses", "clases", False), ("Ve&hículos", "vehiculos", False),
				("&Ejércitos (naciones)", "naciones", False), ("Inteli&gencia de los bots", "ia", False),
				("Catálogo de s&onidos", "catalogo", False), ("Frases de vo&z", "frases", False))
	MUSICA = (("sumar", "Se suma a la de serie"), ("sustituir", "Sustituye a la de serie donde el mod trae pistas"))

	def __init__(self, padre: wx.Window | None):
		super().__init__(padre, title="Nuevo mod", name="Nuevo mod")
		from editor import contenido
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		texto = wx.StaticText(panel, label="Un mod amplía el juego sin tocar nada de serie: datos, mapas, misiones, campañas, sonidos, música, "
										   "voces y traducciones. Se crea en data/mods con su ficha mod.json y todas sus carpetas; se "
										   "activa o se desactiva en Herramientas, Gestionar los mods, o en el menú Mods del juego.")
		texto.Wrap(460)
		sizer.Add(texto, 0, wx.ALL, 8)
		_, self.ident = crear_campo(panel, "&Identificador (nombre de la carpeta):", wx.TextCtrl, value="mi_mod", size=(320, -1),
									ayuda="Minúsculas sin tilde, números y guion bajo. Es el nombre de la carpeta en data/mods y el «id» de la ficha.", sizer=sizer)
		_, self.nombre = crear_campo(panel, "&Nombre:", wx.TextCtrl, value="Mi mod", ayuda="Nombre del mod que se oye en el menú Mods.", sizer=sizer)
		_, self.autor = crear_campo(panel, "A&utor:", wx.TextCtrl, sizer=sizer, ayuda="Quién hace el mod.")
		_, self.version = crear_campo(panel, "&Versión:", wx.TextCtrl, value="1.0", sizer=sizer, ayuda="Versión del mod, por ejemplo 1.0.")
		_, self.descripcion = crear_campo(panel, "&Descripción:", wx.TextCtrl, style=wx.TE_MULTILINE, size=(320, 70), sizer=sizer,
										  ayuda="Una frase que se oye en el menú Mods. También va al LEEME.txt.")
		_, self.licencia = crear_campo(panel, "&Licencia:", wx.TextCtrl, value="CC BY 4.0", sizer=sizer,
									   ayuda="Licencia del mod y de cada sonido, música o voz que no sea tuyo.")
		_, self.requiere = crear_campo(panel, "Necesita la versión del &juego:", wx.TextCtrl, value=contenido._version_juego(), sizer=sizer,
									   ayuda="Versión mínima del juego, por ejemplo 1.3.0. Vacío si no importa.")
		_, self.musica = crear_campo(panel, "&Música del mod:", wx.Choice, choices=[t for _, t in self.MUSICA], sizer=sizer,
									 ayuda="Si sus pistas se suman a las de serie o las sustituyen en las circunstancias para las que trae pistas.")
		self.musica.SetSelection(0)
		self.activo = wx.CheckBox(panel, label="Activo al instalarlo (por de&fecto)")
		self.activo.SetValue(True)
		self.activo.SetHelpText("Marcada: el mod está activo al copiarlo a data/mods. Sin marcar: hay que activarlo en el menú Mods.")
		sizer.Add(self.activo, 0, wx.ALL, 5)
		titulo = wx.StaticText(panel, label="Archivos con los que empieza (se pueden añadir después):")
		sizer.Add(titulo, 0, wx.ALL, 5)
		self.casillas = []
		for etiqueta, clave, marcada in self.ARCHIVOS:
			c = wx.CheckBox(panel, label=etiqueta)
			c.SetValue(marcada)
			c.SetHelpText(f"Crea el archivo {clave} del mod, vacío salvo su documentación.")
			sizer.Add(c, 0, wx.ALL, 3)
			self.casillas.append((clave, c))
		sizer.Add(crear_botonera(panel, wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 10)
		_cerrar_panel(self, panel, sizer)
		self.Bind(wx.EVT_BUTTON, self._aceptar, id=wx.ID_OK)
		preparar_dialogo(self, foco_inicial=self.ident)

	def _aceptar(self, evento) -> None:
		import re
		from editor.accesibilidad.dialogos import mostrar_error
		if not re.fullmatch(r"[a-z0-9_]+", self.ident.GetValue().strip()):
			mostrar_error(self, "El identificador solo puede llevar minúsculas sin tilde, números y guion bajo, sin espacios: por ejemplo «mi_mod».")
			self.ident.SetFocus()
			return
		if not self.nombre.GetValue().strip():
			mostrar_error(self, "El mod necesita un nombre.")
			self.nombre.SetFocus()
			return
		evento.Skip()

	def valores(self) -> dict:
		"""Los argumentos de ``contenido.crear_mod_completo``."""
		return {"identificador_mod": self.ident.GetValue().strip(), "nombre": self.nombre.GetValue().strip(), "autor": self.autor.GetValue(),
				"version": self.version.GetValue(), "descripcion": self.descripcion.GetValue(), "licencia": self.licencia.GetValue(),
				"requiere_version": self.requiere.GetValue(), "musica": self.MUSICA[max(0, self.musica.GetSelection())][0],
				"activo_por_defecto": self.activo.GetValue(), "archivos": [k for k, c in self.casillas if c.GetValue()]}


class DialogoMods(wx.Dialog):
	"""Los mods instalados: activarlos o desactivarlos (como el menú Mods del juego), ver lo que traen y abrir sus archivos.

	Al cerrar, ``abrir`` es la ruta del archivo que se quiere abrir en el editor (o None) y ``nuevo`` dice si se pidió
	crear un mod nuevo.
	"""

	def __init__(self, padre: wx.Window | None, data=None):
		from editor import contenido
		self.contenido = contenido
		self.data = data
		self.abrir = None
		self.nuevo = False
		super().__init__(padre, title="Mods instalados", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER, name="Mods instalados")
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		texto = wx.StaticText(panel, label="Los cambios de activación se guardan en data/config/mods.json y se aplican al volver a abrir el juego. "
										   "Espacio en la lista activa o desactiva el mod elegido.")
		texto.Wrap(520)
		sizer.Add(texto, 0, wx.ALL, 8)
		_, self.lista = crear_campo(panel, "&Mods:", wx.ListBox, size=(540, 220), style=wx.LB_SINGLE,
									ayuda="Cada mod dice su nombre, si está activo, su versión y su autor. Espacio lo activa o lo desactiva; "
										  "Intro abre su ficha.", sizer=sizer)
		sizer.GetItem(self.lista).SetProportion(1)
		_, self.detalle = crear_campo(panel, "&Detalles del mod elegido:", wx.TextCtrl, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(540, 150),
									  ayuda="Ficha y contenido del mod elegido, de solo lectura.", sizer=sizer)
		botones = wx.WrapSizer(wx.HORIZONTAL)
		self.acciones = {}
		for clave, etiqueta, ayuda in (
			("activar", "&Activar o desactivar", "Cambia el estado del mod elegido. Se aplica al volver a abrir el juego."),
			("ficha", "Abrir la &ficha (mod.json)", "Abre en el editor la ficha del mod elegido: nombre, autor, versión, música..."),
			("archivo", "Abrir &otro archivo del mod...", "Elige uno de los archivos de datos del mod (datos, mapas, misiones, sonidos, "
														  "partituras, frases, traducciones) y lo abre en el editor."),
			("nuevo", "&Nuevo mod...", "Cierra esta lista y crea un mod nuevo."),
		):
			b = wx.Button(panel, label=etiqueta)
			b.SetHelpText(ayuda)
			b.Bind(wx.EVT_BUTTON, lambda _e, c=clave: self._ejecutar(c))
			botones.Add(b, 0, wx.ALL, 4)
			self.acciones[clave] = b
		cerrar = wx.Button(panel, wx.ID_CANCEL, "C&errar")
		botones.Add(cerrar, 0, wx.ALL, 4)
		sizer.Add(botones, 0, wx.ALL, 5)
		_cerrar_panel(self, panel, sizer)
		self.lista.Bind(wx.EVT_LISTBOX, lambda _e: self._mostrar_detalle())
		self.lista.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self._ejecutar("ficha"))
		self.lista.Bind(wx.EVT_CHAR_HOOK, self._al_tecla_lista)
		self.rellenar()
		preparar_dialogo(self, foco_inicial=self.lista)

	def rellenar(self, ident: str | None = None) -> None:
		self.mods = self.contenido.listar_mods(self.data)
		self.lista.Set([m.texto() for m in self.mods] or ["No hay ningún mod instalado."])
		if self.mods:
			i = next((n for n, m in enumerate(self.mods) if m.ident == ident), 0)
			self.lista.SetSelection(i)
		else:
			self.lista.SetSelection(0)
		for clave in ("activar", "ficha", "archivo"):
			self.acciones[clave].Enable(bool(self.mods))
		self._mostrar_detalle()

	def _elegido(self):
		i = self.lista.GetSelection()
		if not self.mods or i < 0 or i >= len(self.mods):
			raise modelo.ErrorEdicion("No hay ningún mod elegido.")
		return self.mods[i]

	def _mostrar_detalle(self) -> None:
		try:
			self.detalle.SetValue(self.contenido.resumen_mod(self._elegido()))
		except modelo.ErrorEdicion:
			self.detalle.SetValue("No hay ningún mod instalado. Crea uno con el botón Nuevo mod.")

	def _al_tecla_lista(self, evento: wx.KeyEvent) -> None:
		if evento.GetKeyCode() == wx.WXK_SPACE and evento.GetModifiers() == wx.MOD_NONE:
			self._ejecutar("activar")
			return
		if evento.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and evento.GetModifiers() == wx.MOD_NONE:
			self._ejecutar("ficha")
			return
		evento.Skip()

	def _ejecutar(self, accion: str) -> None:
		from editor.accesibilidad import voz
		from editor.accesibilidad.dialogos import mostrar_error
		try:
			if accion == "nuevo":
				self.nuevo = True
				self.EndModal(wx.ID_OK)
				return
			m = self._elegido()
			if accion == "activar":
				self.contenido.activar_mod(m.ident, not m.activo, self.data)
				self.rellenar(m.ident)
				voz.hablar(f"{m.nombre}: {'activado' if not m.activo else 'desactivado'}. Se aplica al volver a abrir el juego.")
				return
			if accion == "ficha":
				if not cifrado_existe(m.ruta / "mod.json"):
					raise modelo.ErrorEdicion("Este mod no tiene ficha mod.json. Ábrelo con «Abrir otro archivo del mod».")
				self.abrir = m.ruta_ficha
				self.EndModal(wx.ID_OK)
				return
			if accion == "archivo":
				archivos = self.contenido.archivos_mod(m.ruta)
				if not archivos:
					raise modelo.ErrorEdicion("Este mod no tiene archivos de datos.")
				nombres = [a.relative_to(m.ruta).as_posix() for a in archivos]
				dialogo = wx.SingleChoiceDialog(self, f"Archivos del mod {m.nombre}:", "Abrir un archivo del mod", nombres)
				resultado, i = mostrar_modal(dialogo, leer=lambda d: d.GetSelection())
				if resultado == wx.ID_OK and 0 <= i < len(archivos):
					self.abrir = archivos[i]
					self.EndModal(wx.ID_OK)
		except modelo.ErrorEdicion as ex:
			voz.hablar(str(ex))
		except Exception as ex:
			log.error("Fallo en la lista de mods", exc_info=True)
			mostrar_error(self, f"No se pudo completar la orden.\n\n{type(ex).__name__}: {ex}")


def cifrado_existe(ruta) -> bool:
	from juego.nucleo import cifrado
	return cifrado.existe(ruta)


class DialogoNuevoIdioma(wx.Dialog):
	def __init__(self, padre: wx.Window | None):
		super().__init__(padre, title="Nuevo idioma", name="Nuevo idioma")
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		texto = wx.StaticText(panel, label="Crea el catálogo con todos los textos del juego sin traducir. Lo que quede vacío sale en español.")
		texto.Wrap(420)
		sizer.Add(texto, 0, wx.ALL, 8)
		_, self.codigo = crear_campo(panel, "Có&digo del idioma:", wx.TextCtrl, value="fr", size=(120, -1),
									 ayuda="Dos o tres letras: fr, it, pt, de, o con país: pt_br.", sizer=sizer)
		_, self.nombre = crear_campo(panel, "&Nombre del idioma (en ese idioma):", wx.TextCtrl, value="Français", size=(300, -1), sizer=sizer)
		sizer.Add(crear_botonera(panel, wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 10)
		_cerrar_panel(self, panel, sizer)
		preparar_dialogo(self, foco_inicial=self.codigo)

	def valores(self) -> tuple[str, str]:
		return self.codigo.GetValue(), self.nombre.GetValue()


class DialogoSonidosPack(wx.Dialog):
	"""Los sonidos del catálogo con lo que trae el pack: escuchar, añadir, sustituir o quitar."""

	FILTROS = (("todos", "Todos"), ("pack", "Los que trae el pack"), ("faltan", "Los que no trae (salen de serie)"))

	def __init__(self, padre: wx.Window | None, carpeta_pack, data=None):
		from editor import contenido
		self.contenido = contenido
		self.carpeta = carpeta_pack
		self.data = data
		super().__init__(padre, title=f"Sonidos del pack {carpeta_pack.name}", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
						 name=f"Sonidos del pack {carpeta_pack.name}")
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		_, self.filtro = crear_campo(panel, "&Mostrar:", wx.Choice, choices=[t for _, t in self.FILTROS],
									 ayuda="Qué sonidos se ven en la lista.", sizer=sizer)
		self.filtro.SetSelection(0)
		_, self.lista = crear_campo(panel, "&Sonidos:", wx.ListBox, size=(560, 300), style=wx.LB_SINGLE,
									ayuda="Cada sonido del catálogo dice si lo trae el pack, si sale de serie o si falta.", sizer=sizer)
		sizer.GetItem(self.lista).SetProportion(1)
		botones = wx.WrapSizer(wx.HORIZONTAL)
		self.acciones = {}
		for clave, etiqueta, ayuda in (
			("escuchar", "&Escuchar", "Reproduce el sonido elegido: el del pack si lo trae, si no el de serie."),
			("serie", "Escuchar el de se&rie", "Reproduce la versión de serie del sonido elegido."),
			("detener", "&Detener", "Corta el sonido que esté sonando."),
			("sustituir", "&Añadir o sustituir...", "Elige un archivo de sonido; sustituye en el pack lo que hubiera de esa clave."),
			("variante", "Añadir &variante...", "Elige un archivo de sonido y lo añade como una versión más de esa clave."),
			("quitar", "&Quitar del pack", "Borra del pack los archivos de esa clave; volverá a sonar el de serie. Pide confirmación."),
			("resumen", "Resume&n", "Informe de lo que trae y lo que no trae el pack."),
		):
			b = wx.Button(panel, label=etiqueta)
			b.SetHelpText(ayuda)
			b.Bind(wx.EVT_BUTTON, lambda _e, c=clave: self._ejecutar(c))
			botones.Add(b, 0, wx.ALL, 4)
			self.acciones[clave] = b
		cerrar = wx.Button(panel, wx.ID_CANCEL, "&Cerrar")
		botones.Add(cerrar, 0, wx.ALL, 4)
		self.acciones["escuchar"].SetDefault()   # Intro en la lista escucha el sonido elegido
		sizer.Add(botones, 0, wx.ALL, 5)
		_cerrar_panel(self, panel, sizer)
		self.filtro.Bind(wx.EVT_CHOICE, lambda _e: self.rellenar())
		self.lista.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self._ejecutar("escuchar"))
		self.rellenar()
		preparar_dialogo(self, foco_inicial=self.lista)

	def rellenar(self, clave: str | None = None) -> None:
		filtro = self.FILTROS[self.filtro.GetSelection()][0]
		estados = self.contenido.cobertura_pack(self.carpeta, self.data)
		if filtro == "pack":
			estados = [e for e in estados if e.en_pack]
		elif filtro == "faltan":
			estados = [e for e in estados if not e.en_pack and not e.sintetico]
		self.estados = estados
		self.lista.Set([e.texto() for e in estados])
		if estados:
			i = next((n for n, e in enumerate(estados) if e.clave == clave), 0)
			self.lista.SetSelection(i)

	def _elegido(self):
		i = self.lista.GetSelection()
		if i < 0 or i >= len(self.estados):
			raise modelo.ErrorEdicion("Elige un sonido de la lista.")
		return self.estados[i]

	def _ejecutar(self, accion: str) -> None:
		from editor import audio
		from editor.accesibilidad import voz
		from editor.accesibilidad.dialogos import confirmar, mostrar_error
		try:
			if accion == "detener":
				audio.detener()
				return
			if accion == "resumen":
				mostrar_informe(self, f"Resumen del pack {self.carpeta.name}", self.contenido.resumen_pack(self.carpeta, self.data))
				return
			e = self._elegido()
			if accion in ("escuchar", "serie"):
				archivos = e.en_pack if accion == "escuchar" and e.en_pack else e.de_serie
				if not archivos:
					raise modelo.ErrorEdicion("Este sonido no tiene archivo que escuchar" + (": lo genera el juego." if e.sintetico else "."))
				audio.reproducir(archivos[0])
				return
			if accion == "quitar":
				if not e.en_pack:
					raise modelo.ErrorEdicion("El pack no trae este sonido.")
				if confirmar(self, f"¿Quitar del pack los {len(e.en_pack)} archivos de «{e.clave}»? Se borran del disco y volverá a sonar el de serie.",
							 "Quitar del pack", peligroso=True) != wx.ID_YES:
					return
				n = self.contenido.quitar_sonido(self.carpeta, e.clave)
				self.rellenar(e.clave)
				voz.hablar(f"Quitados {n} archivos de {e.clave}.")
				return
			if accion in ("sustituir", "variante"):
				if e.sintetico:
					raise modelo.ErrorEdicion("Este sonido lo genera el juego y no se cambia con packs.")
				with wx.FileDialog(self, f"Archivo de sonido para {e.clave}", wildcard=self.contenido.FILTRO_AUDIO,
								   style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as fd:
					if fd.ShowModal() != wx.ID_OK:
						return
					origen = fd.GetPath()
				destino = self.contenido.poner_sonido(self.carpeta, e.clave, origen, sustituir=accion == "sustituir")
				self.rellenar(e.clave)
				self.lista.SetFocus()
				voz.hablar(f"Copiado como {destino.name}.")
		except modelo.ErrorEdicion as ex:
			voz.hablar(str(ex))
		except audio.ErrorAudio as ex:
			mostrar_error(self, str(ex))
		except Exception as ex:
			log.error("Fallo en los sonidos del pack", exc_info=True)
			mostrar_error(self, f"No se pudo completar la orden.\n\n{type(ex).__name__}: {ex}")
