"""Ventana principal del editor de contenidos de Frente Sonoro.

Tres zonas, en el orden de Tab:

1. «Lista de archivos»: árbol con una rama por categoría (Armas, Clases, Mapas de serie, Tus mapas...). Cada archivo
   dice si está protegido (cifrado) o es legible. Intro lo abre.
2. «Estructura»: árbol del archivo abierto. Cada nodo se lee «clave: valor resumido, tipo». Supr borra, F2 renombra,
   Alt+Arriba y Alt+Abajo mueven, Intro en un valor salta a editarlo.
3. «Valor»: el editor del nodo elegido: campo de texto, casilla (sí o no) o lista desplegable para las enumeraciones
   conocidas. Se aplica con Intro, con el botón «Aplicar cambio» o al salir del campo; Escape lo deshace y vuelve al
   árbol. Debajo, «Información» explica la ruta, el tipo y los valores posibles.

Menús: Archivo, Editar (con deshacer y plantillas), Nuevo (armas, clases, vehículos, ejércitos, inteligencia de los
bots, perfiles de jugador, mapas, misiones, sonidos, frases, textos, idiomas, packs, mods y campañas), Herramientas
(probar, validar, proteger y gestionar los mods), Sonidos (escuchar y packs) y Ayuda.

«Información» dice también para qué sirve el campo elegido (las ayudas de ``esquemas``), y Ctrl+H en el valor lo repite.

La lógica de datos vive en ``modelo``, ``plantillas`` y ``contenido``; aquí solo hay controles, menús y diálogos.
"""
from __future__ import annotations

import logging
import os
import threading
import webbrowser
from pathlib import Path

import wx

from editor import audio, contenido, esquemas, modelo, plantillas
from editor.accesibilidad import voz
from editor.accesibilidad.ayuda import describir_control_enfocado
from editor.accesibilidad.dialogos import DialogoMensaje, confirmar, elegir_opcion, mostrar_error, mostrar_mensaje, pedir_texto
from editor.accesibilidad.teclado import vincular_menu_contextual
from editor.dialogos import (
	VALORES_NUEVOS,
	DialogoAnadir,
	DialogoMods,
	DialogoNuevaMision,
	DialogoNuevoIdioma,
	DialogoNuevoMapa,
	DialogoNuevoMod,
	DialogoNuevoPack,
	DialogoPlantilla,
	DialogoSonidosPack,
	mostrar_informe,
	mostrar_modal,
)
from juego.nucleo import cifrado, rutas

log = logging.getLogger("frente.editor.ventana")

TITULO = "Editor de contenidos de Frente Sonoro"


def _texto_opcion(valor) -> str:
	"""Cómo se lee un valor posible en la lista desplegable: el texto vacío y el nulo también tienen nombre."""
	if valor is None:
		return "(vacío: null, no lo tiene)"
	if valor == "":
		return "(vacío)"
	return str(valor)


def _texto_ruta(ruta: tuple) -> str:
	if not ruta:
		return "raíz del archivo"
	return " > ".join(f"elemento {p + 1}" if isinstance(p, int) else str(p) for p in ruta)


class VentanaEditor(wx.Frame):
	def __init__(self, data: Path | None = None):
		super().__init__(None, title=TITULO, size=(1100, 720), name=TITULO)
		self.data = Path(data) if data else rutas.data()
		self.doc: modelo.Documento | None = None
		self._items: dict[tuple, wx.TreeItemId] = {}
		self._ruta_valor: tuple | None = None
		self._valores_choice: list | None = None
		self._control_valor: wx.Window | None = None
		self._valor_original = ""
		self._busqueda: list[tuple] = []
		self._busqueda_pos = -1
		self._texto_busqueda = ""
		self._ocupado = False
		self._reconstruyendo = False
		self._cerrando = False
		self._crear_menus()
		self._crear_controles()
		self.CreateStatusBar()
		self.Bind(wx.EVT_CLOSE, self._al_cerrar)
		self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
		self.recargar_archivos()
		self._actualizar_estado()
		wx.CallAfter(self.archivos.SetFocus)

	# ------------------------------------------------------------------ construcción
	def _crear_menus(self) -> None:
		barra = wx.MenuBar()
		self._acciones: dict[str, wx.MenuItem] = {}

		def elemento(menu: wx.Menu, clave: str, texto: str, ayuda: str, accion) -> None:
			item = menu.Append(wx.ID_ANY, texto, ayuda)
			self.Bind(wx.EVT_MENU, lambda _e: self._ejecutar(accion), item)
			self._acciones[clave] = item

		archivo = wx.Menu()
		elemento(archivo, "abrir", "&Abrir...\tCtrl+O", "Abre cualquier archivo de datos, protegido (.fsd) o legible (.json).", self.abrir_dialogo)
		archivo.AppendSeparator()
		elemento(archivo, "guardar", "&Guardar\tCtrl+S", "Guarda el archivo y conserva su forma: protegido (.fsd) o legible (.json).", lambda: self.guardar(None))
		elemento(archivo, "guardar_protegido", "Guardar &protegido (.fsd)\tCtrl+Shift+P", "Guarda el archivo cifrado, como en el juego compilado; quita el .json.", lambda: self.guardar(True))
		elemento(archivo, "guardar_legible", "Guardar &legible (.json)\tCtrl+Shift+L", "Guarda el archivo como JSON normal; quita el .fsd.", lambda: self.guardar(False))
		elemento(archivo, "exportar", "&Exportar una copia...\tCtrl+E", "Guarda una copia, legible o protegida, en otro archivo, sin cambiar el abierto.", self.exportar)
		elemento(archivo, "importar", "&Importar...\tCtrl+I", "Sustituye el contenido del archivo abierto por el de otro archivo, legible o protegido.", self.importar)
		archivo.AppendSeparator()
		elemento(archivo, "recargar", "Act&ualizar la lista de archivos\tCtrl+R", "Vuelve a leer las carpetas de data.", self.recargar_archivos)
		archivo.AppendSeparator()
		salir = archivo.Append(wx.ID_EXIT, "&Salir", "Cierra el editor; pregunta si hay cambios sin guardar.")
		self.Bind(wx.EVT_MENU, lambda _e: self.Close(), salir)
		barra.Append(archivo, "&Archivo")

		editar = wx.Menu()
		elemento(editar, "deshacer", "&Deshacer\tCtrl+Z", "Deshace el último cambio (en un campo de texto, deshace lo escrito).", self.deshacer)
		elemento(editar, "rehacer", "Re&hacer\tCtrl+Y", "Vuelve a hacer lo deshecho.", self.rehacer)
		editar.AppendSeparator()
		elemento(editar, "anadir", "&Añadir...\tCtrl+N", "Añade un elemento dentro del elegido o a su lado.", self.anadir)
		elemento(editar, "plantilla", "Añadir desde &plantilla...\tCtrl+T", "Crea un elemento completo con un formulario: arma, objetivo, bandera, sonido...", self.anadir_plantilla)
		elemento(editar, "duplicar", "Dup&licar\tCtrl+D", "Copia el elemento elegido justo debajo.", self.duplicar)
		elemento(editar, "borrar", "&Borrar (Supr en la estructura)", "Borra el elemento elegido; pide confirmación.", self.borrar)
		elemento(editar, "subir", "&Subir\tAlt+Up", "Sube el elemento un puesto.", lambda: self.mover(-1))
		elemento(editar, "bajar", "Ba&jar\tAlt+Down", "Baja el elemento un puesto.", lambda: self.mover(1))
		elemento(editar, "renombrar", "&Renombrar clave...\tF2", "Cambia el nombre de la clave elegida.", self.renombrar)
		editar.AppendSeparator()
		elemento(editar, "editar_valor", "&Editar el valor\tF6", "Lleva el foco al editor del valor elegido.", self.ir_al_valor)
		elemento(editar, "buscar", "B&uscar...\tCtrl+F", "Busca un texto en las claves y los valores del archivo.", self.buscar)
		elemento(editar, "buscar_siguiente", "Buscar s&iguiente\tF3", "Va al siguiente resultado de la búsqueda.", lambda: self.buscar_siguiente(1))
		elemento(editar, "buscar_anterior", "Buscar an&terior\tShift+F3", "Va al resultado anterior de la búsqueda.", lambda: self.buscar_siguiente(-1))
		elemento(editar, "sin_traducir", "&Ver el siguiente texto sin traducir\tF4", "En un catálogo de traducción, va al siguiente texto vacío.", self.siguiente_sin_traducir)
		barra.Append(editar, "&Editar")

		nuevo = wx.Menu()
		elemento(nuevo, "nueva_arma", "&Arma...", "Crea un arma nueva de cualquier modo en armas (o en el mod abierto).", lambda: self.nuevo_dato(modelo.ARMAS, "arma"))
		elemento(nuevo, "nueva_clase", "&Clase...", "Crea una clase de soldado con sus armas.", lambda: self.nuevo_dato(modelo.CLASES, "clase"))
		elemento(nuevo, "nuevo_vehiculo", "&Vehículo...", "Crea un vehículo de cualquier categoría con sus asientos, su familia y su nación.", lambda: self.nuevo_dato(modelo.VEHICULOS, "vehiculo"))
		elemento(nuevo, "nueva_nacion", "&Ejército (nación)...", "Crea un ejército con su era y sus tablas de armas y vehículos.", lambda: self.nuevo_dato(modelo.NACIONES, "nacion"))
		elemento(nuevo, "nueva_ia", "Inteligencia de los &bots...", "Añade una doctrina de un ejército o un nivel de dificultad a la inteligencia de los bots.",
				 lambda: self.nuevo_en_datos(modelo.IA))
		elemento(nuevo, "nuevo_perfil", "Perfil de &jugador...", "Crea un perfil de jugador o un complemento con sus opciones.",
				 lambda: self.nuevo_en_datos(modelo.PERFILES))
		elemento(nuevo, "nuevo_mapa", "&Mapa...\tCtrl+Shift+M", "Crea un mapa en Tus mapas con todos los campos del generador.", self.nuevo_mapa)
		elemento(nuevo, "nueva_mision", "M&isión...\tCtrl+Shift+I", "Genera una misión en Tus misiones a partir de un mapa y una plantilla.", self.nueva_mision)
		nuevo.AppendSeparator()
		elemento(nuevo, "nuevo_sonido", "&Sonido del catálogo...", "Añade una clave al catálogo de sonidos.", self.nuevo_sonido)
		elemento(nuevo, "nueva_frase", "&Frase de voz...", "Añade una frase a las voces.", self.nueva_frase)
		elemento(nuevo, "nuevo_texto", "&Texto traducido...", "Añade un texto a un catálogo de traducción.", self.nuevo_texto)
		elemento(nuevo, "nuevo_idioma", "I&dioma...", "Crea un idioma nuevo con todos los textos del juego sin traducir.", self.nuevo_idioma)
		nuevo.AppendSeparator()
		elemento(nuevo, "nuevo_pack", "&Pack de sonidos...", "Crea un pack de sonidos en data/sonidos/packs.", self.nuevo_pack)
		elemento(nuevo, "nuevo_mod", "M&od...", "Crea un mod en data/mods con su ficha mod.json, todas sus carpetas y los archivos que elijas.", self.nuevo_mod)
		elemento(nuevo, "nueva_campana", "Campa&ña...", "Crea una campaña con historia en data/campanas; después se le añaden misiones y personajes.", self.nueva_campana)
		barra.Append(nuevo, "&Nuevo")

		herramientas = wx.Menu()
		elemento(herramientas, "probar", "&Probar mapa\tF5", "Genera el mapa abierto (o el de la misión) y describe lo que contiene.", self.probar_mapa)
		elemento(herramientas, "probar_mision", "Probar &misión\tShift+F5", "Describe la misión abierta: briefing, objetivos y errores.", self.probar_mision)
		elemento(herramientas, "briefing", "Rehacer el &briefing de la misión", "Vuelve a escribir el briefing con los objetivos actuales.", self.rehacer_briefing)
		elemento(herramientas, "validar", "&Validar el archivo abierto\tF7", "Comprueba el archivo abierto y muestra sus errores.", self.validar_abierto)
		elemento(herramientas, "validar_todo", "Validar &todo\tCtrl+F7", "Comprueba todos los archivos de data y lista los que fallan.", self.validar_todo)
		herramientas.AppendSeparator()
		elemento(herramientas, "proteger_uno", "Pr&oteger un archivo...", "Convierte un archivo legible (.json) en protegido (.fsd).", self.proteger_uno)
		elemento(herramientas, "desproteger", "&Desproteger un archivo...", "Convierte un archivo protegido (.fsd) en legible (.json).", self.desproteger)
		elemento(herramientas, "proteger", "P&roteger todos los archivos de data...", "Cifra todos los archivos de contenido aún legibles; pide confirmación.", self.proteger_todos)
		herramientas.AppendSeparator()
		elemento(herramientas, "mods", "&Gestionar los mods...\tCtrl+Shift+O", "Lista los mods instalados: activarlos o desactivarlos, ver lo que traen y abrir sus archivos.",
				 self.gestionar_mods)
		barra.Append(herramientas, "&Herramientas")

		sonidos = wx.Menu()
		elemento(sonidos, "escuchar", "&Escuchar el sonido elegido\tF8", "Reproduce el sonido de la clave elegida (catálogo, armas, vehículos o frases).", self.escuchar)
		elemento(sonidos, "detener", "&Detener el sonido\tShift+F8", "Corta el sonido que esté sonando.", audio.detener)
		elemento(sonidos, "sonidos_pack", "Sonidos del &pack...\tF9", "Lista los sonidos del pack: escuchar, añadir, sustituir o quitar.", self.sonidos_pack)
		elemento(sonidos, "resumen_pack", "&Resumen del pack...", "Informe de lo que trae y lo que no trae un pack.", self.resumen_pack)
		barra.Append(sonidos, "&Sonidos")

		ayuda = wx.Menu()
		elemento(ayuda, "manual", "&Manual del editor\tF1", "Abre el manual del editor en el navegador.", self.manual)
		elemento(ayuda, "contextual", "Ayuda &contextual\tCtrl+H", "Dice qué es y para qué sirve el control enfocado.", lambda: describir_control_enfocado(self))
		elemento(ayuda, "acerca", "&Acerca de...", "Versión del editor y del juego.", self.acerca_de)
		barra.Append(ayuda, "A&yuda")
		self.SetMenuBar(barra)

	def _crear_controles(self) -> None:
		panel = wx.Panel(self)
		self.panel = panel
		fila = wx.BoxSizer(wx.HORIZONTAL)

		izquierda = wx.BoxSizer(wx.VERTICAL)
		izquierda.Add(wx.StaticText(panel, label="&Lista de archivos:"), 0, wx.ALL, 4)
		self.archivos = wx.TreeCtrl(panel, style=wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT | wx.TR_HIDE_ROOT | wx.TR_SINGLE, size=(280, -1),
									name="Lista de archivos")
		self.archivos.SetHelpText("Archivos de datos por categorías. Cada uno dice si está protegido (cifrado) o es legible. "
								  "Intro abre el archivo elegido.")
		izquierda.Add(self.archivos, 1, wx.EXPAND | wx.ALL, 4)
		fila.Add(izquierda, 0, wx.EXPAND)

		centro = wx.BoxSizer(wx.VERTICAL)
		centro.Add(wx.StaticText(panel, label="Es&tructura:"), 0, wx.ALL, 4)
		self.arbol = wx.TreeCtrl(panel, style=wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT | wx.TR_HIDE_ROOT | wx.TR_SINGLE, size=(420, -1),
								 name="Estructura")
		self.arbol.SetHelpText("Contenido del archivo abierto. Cada nodo dice su clave, su valor resumido y su tipo. "
							   "Intro edita el valor, Supr borra, F2 renombra, Alt+Arriba y Alt+Abajo mueven, Control+N añade.")
		centro.Add(self.arbol, 1, wx.EXPAND | wx.ALL, 4)
		fila.Add(centro, 1, wx.EXPAND)

		derecha = wx.BoxSizer(wx.VERTICAL)
		self.panel_valor = wx.Panel(panel)
		self.sizer_valor = wx.BoxSizer(wx.VERTICAL)
		self.panel_valor.SetSizer(self.sizer_valor)
		derecha.Add(self.panel_valor, 0, wx.EXPAND | wx.ALL, 4)
		derecha.Add(wx.StaticText(panel, label="&Información:"), 0, wx.ALL, 4)
		self.info = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(320, -1), name="Información")
		self.info.SetHelpText("Ruta, tipo y valores posibles del elemento elegido, y la documentación del archivo. Solo lectura.")
		derecha.Add(self.info, 1, wx.EXPAND | wx.ALL, 4)
		botones = wx.BoxSizer(wx.HORIZONTAL)
		self.boton_guardar = wx.Button(panel, label="&Guardar")
		self.boton_guardar.SetHelpText("Guarda el archivo abierto y conserva su forma, protegido o legible. Atajo: Control+S.")
		self.boton_guardar.Bind(wx.EVT_BUTTON, lambda _e: self._ejecutar(lambda: self.guardar(None)))
		self.boton_probar = wx.Button(panel, label="&Probar mapa")
		self.boton_probar.SetHelpText("Genera el mapa abierto, o el de la misión abierta, y describe lo que contiene. Atajo: F5.")
		self.boton_probar.Bind(wx.EVT_BUTTON, lambda _e: self._ejecutar(self.probar_mapa))
		botones.Add(self.boton_guardar, 0, wx.ALL, 4)
		botones.Add(self.boton_probar, 0, wx.ALL, 4)
		derecha.Add(botones, 0, wx.ALL, 4)
		fila.Add(derecha, 1, wx.EXPAND)

		panel.SetSizer(fila)
		self._mostrar_valor(None)

		self.archivos.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._al_activar_archivo)
		self.arbol.Bind(wx.EVT_TREE_SEL_CHANGED, self._al_elegir_nodo)
		self.arbol.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._al_activar_nodo)
		self.arbol.Bind(wx.EVT_TREE_KEY_DOWN, self._al_tecla_arbol)
		vincular_menu_contextual(self.arbol, self._menu_contextual)

	def _menu_contextual(self) -> wx.Menu | None:
		if self.doc is None:
			return None
		menu = wx.Menu()
		for clave, texto, accion in (
			("deshacer", "&Deshacer", self.deshacer),
			("anadir", "&Añadir...", self.anadir), ("plantilla", "Añadir desde &plantilla...", self.anadir_plantilla),
			("duplicar", "Dup&licar", self.duplicar), ("borrar", "&Borrar", self.borrar),
			("subir", "&Subir", lambda: self.mover(-1)), ("bajar", "Ba&jar", lambda: self.mover(1)),
			("renombrar", "&Renombrar clave...", self.renombrar), ("editar_valor", "&Editar el valor", self.ir_al_valor),
		):
			item = menu.Append(wx.ID_ANY, texto)
			item.Enable(self._acciones[clave].IsEnabled())
			menu.Bind(wx.EVT_MENU, lambda _e, a=accion: self._ejecutar(a), item)
		return menu

	# ------------------------------------------------------------------ utilidades
	def _ejecutar(self, accion) -> None:
		"""Toda orden pasa por aquí: ningún fallo se pierde ni cierra el editor."""
		try:
			accion()
		except (modelo.ErrorEdicion, audio.ErrorAudio) as e:
			voz.hablar(str(e))
			self.SetStatusText(str(e))
		except Exception as e:
			log.error("Fallo en una orden del editor", exc_info=True)
			mostrar_error(self, f"No se pudo completar la orden.\n\n{type(e).__name__}: {e}\n\nEl detalle está en data/logs/editor.log.")

	def avisar(self, texto: str) -> None:
		self.SetStatusText(texto)
		voz.hablar(texto)

	def _actualizar_estado(self) -> None:
		if self.doc is None:
			self.SetTitle(TITULO)
			estado = "Ningún archivo abierto. Elige uno en la lista de archivos y pulsa Intro."
		else:
			marca = ", modificado" if self.doc.modificado else ""
			forma = "protegido" if self.doc.protegido else "legible"
			self.SetTitle(f"{self.doc.ruta.name} ({forma}{marca}) - {TITULO}")
			estado = f"{self.doc.ruta.name}, {forma}{marca}."
		if self.GetStatusBar():
			self.SetStatusText(estado)
		abierto = self.doc is not None
		for clave in ("guardar", "guardar_protegido", "guardar_legible", "exportar", "importar", "anadir", "plantilla", "duplicar", "borrar",
					  "subir", "bajar", "renombrar", "editar_valor", "buscar", "buscar_siguiente", "buscar_anterior", "validar"):
			self._acciones[clave].Enable(abierto)
		self._acciones["deshacer"].Enable(abierto)
		self._acciones["rehacer"].Enable(abierto)
		es_mapa = abierto and self.doc.tipo in (modelo.MAPA, modelo.MISION, modelo.CAMPANA)
		con_mision = abierto and self.doc.tipo in (modelo.MISION, modelo.CAMPANA)
		self._acciones["probar"].Enable(es_mapa)
		self._acciones["probar_mision"].Enable(con_mision)
		self._acciones["briefing"].Enable(con_mision)
		self._acciones["sin_traducir"].Enable(abierto and self.doc.tipo == modelo.IDIOMA)
		self.boton_guardar.Enable(abierto)
		self.boton_probar.Enable(es_mapa)

	def _ruta_actual(self) -> tuple | None:
		item = self.arbol.GetSelection()
		if not item.IsOk():
			return None
		return self.arbol.GetItemData(item)

	def _exigir_ruta(self, permitir_raiz: bool = False) -> tuple:
		if self.doc is None:
			raise modelo.ErrorEdicion("No hay ningún archivo abierto.")
		ruta = self._ruta_actual()
		if ruta is None:
			if permitir_raiz:
				return ()
			raise modelo.ErrorEdicion("Elige primero un elemento en la estructura.")
		return ruta

	# ------------------------------------------------------------------ lista de archivos
	def recargar_archivos(self) -> None:
		elegido = None
		item = self.archivos.GetSelection()
		if item.IsOk() and isinstance(self.archivos.GetItemData(item), modelo.EntradaArchivo):
			elegido = self.archivos.GetItemData(item).ruta
		self.archivos.DeleteAllItems()
		raiz = self.archivos.AddRoot("Archivos")
		entradas = modelo.listar_archivos(self.data)
		por_categoria: dict[str, list[modelo.EntradaArchivo]] = {}
		for e in entradas:
			por_categoria.setdefault(e.categoria, []).append(e)
		destino = None
		for clave, nombre in modelo.CATEGORIAS:
			lista = por_categoria.get(clave, [])
			rama = self.archivos.AppendItem(raiz, f"{nombre}, {len(lista)} archivo{'s' if len(lista) != 1 else ''}")
			self.archivos.SetItemData(rama, None)
			for e in lista:
				hoja = self.archivos.AppendItem(rama, e.texto())
				self.archivos.SetItemData(hoja, e)
				if elegido is not None and e.ruta == elegido:
					destino = hoja
			if lista:
				self.archivos.Expand(rama)
		primero, _cookie = self.archivos.GetFirstChild(raiz)
		objetivo = destino or primero
		if objetivo and objetivo.IsOk():
			self.archivos.SelectItem(objetivo)
		self._entradas = entradas

	def _al_activar_archivo(self, evento: wx.TreeEvent) -> None:
		item = evento.GetItem()
		entrada = self.archivos.GetItemData(item) if item.IsOk() else None
		if not isinstance(entrada, modelo.EntradaArchivo):
			if self.archivos.IsExpanded(item):
				self.archivos.Collapse(item)
			else:
				self.archivos.Expand(item)
			return
		self._ejecutar(lambda: self.abrir(entrada.ruta))

	# ------------------------------------------------------------------ abrir y cerrar documentos
	def _confirmar_descartar(self) -> bool:
		"""True si se puede seguir: no hay cambios, se han guardado o se descartan."""
		if self.doc is None or not self.doc.modificado:
			return True
		eleccion = elegir_opcion(self, f"El archivo {self.doc.ruta.name} tiene cambios sin guardar. ¿Qué quieres hacer?",
								 "Cambios sin guardar", ["&Guardar", "&No guardar", "&Cancelar"])
		if eleccion == 0:
			return self.guardar(None)
		return eleccion == 1

	def abrir(self, ruta) -> None:
		if not self._confirmar_descartar():
			return
		try:
			doc = modelo.Documento.abrir(ruta)
		except (OSError, ValueError) as e:
			log.warning("No se pudo abrir %s", ruta, exc_info=True)
			mostrar_error(self, f"No se pudo abrir {Path(ruta).name}.\n\n{e}")
			return
		self._poner_documento(doc)
		forma = "protegido, descifrado para editarlo" if doc.protegido else "legible"
		self.avisar(f"Abierto {doc.ruta.name}, {forma}. {len(self._items)} elementos.")
		self.arbol.SetFocus()

	def _poner_documento(self, doc: modelo.Documento) -> None:
		self.doc = doc
		self._busqueda = []
		self._reconstruir_arbol(())
		self._actualizar_estado()

	def abrir_dialogo(self) -> None:
		with wx.FileDialog(self, "Abrir archivo de datos", defaultDir=str(self.data), wildcard=modelo.FILTRO_ABRIR,
						   style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dialogo:
			if dialogo.ShowModal() != wx.ID_OK:
				return
			ruta = dialogo.GetPath()
		self.abrir(ruta)

	# ------------------------------------------------------------------ árbol de estructura
	def _expandidos(self) -> set[tuple]:
		return {r for r, it in self._items.items() if it.IsOk() and self.arbol.ItemHasChildren(it) and self.arbol.IsExpanded(it)}

	def _reconstruir_arbol(self, seleccionar: tuple | None, expandidos: set[tuple] | None = None) -> None:
		# Las rutas antiguas pueden no existir ya: se olvida el editor del valor y se ignoran los cambios de selección
		# que Windows envía mientras se vacía el árbol.
		self._control_valor = None
		self._ruta_valor = None
		self._reconstruyendo = True
		self.arbol.Freeze()
		try:
			self.arbol.DeleteAllItems()
			self._items = {}
			raiz = self.arbol.AddRoot(self.doc.ruta.name if self.doc else "")
			self.arbol.SetItemData(raiz, ())
			if self.doc is not None:
				self._rellenar(raiz, self.doc.datos, ())
			for r in expandidos or ():
				it = self._items.get(r)
				if it is not None:
					self.arbol.Expand(it)
		finally:
			self.arbol.Thaw()
			self._reconstruyendo = False
		destino = None
		if seleccionar is not None:
			r = tuple(seleccionar)
			while r and r not in self._items:
				r = r[:-1]
			destino = self._items.get(r)
		if destino is None and self._items:
			destino = self._items[next(iter(self._items))]
		if destino is not None:
			self.arbol.EnsureVisible(destino)
			self.arbol.SelectItem(destino)
			self.arbol.SetFocusedItem(destino)
			self._mostrar_valor(self.arbol.GetItemData(destino))
		else:
			self._mostrar_valor(None)

	def _rellenar(self, padre: wx.TreeItemId, valor, ruta: tuple) -> None:
		hijos = valor.items() if isinstance(valor, dict) else enumerate(valor) if isinstance(valor, list) else ()
		for clave, hijo in hijos:
			r = ruta + (clave,)
			item = self.arbol.AppendItem(padre, modelo.etiqueta_nodo(clave, hijo))
			self.arbol.SetItemData(item, r)
			self._items[r] = item
			if isinstance(hijo, (dict, list)):
				self._rellenar(item, hijo, r)

	def _refrescar_etiquetas(self, ruta: tuple) -> None:
		"""Tras cambiar un valor, actualiza su etiqueta y la de sus antepasados (su resumen puede cambiar)."""
		r = tuple(ruta)
		while r:
			it = self._items.get(r)
			if it is not None:
				self.arbol.SetItemText(it, modelo.etiqueta_nodo(r[-1], self.doc.obtener(r)))
			r = r[:-1]

	def _seleccionar(self, ruta: tuple) -> None:
		it = self._items.get(tuple(ruta))
		if it is not None:
			self.arbol.EnsureVisible(it)
			self.arbol.SelectItem(it)
			self.arbol.SetFocusedItem(it)

	def _al_elegir_nodo(self, evento: wx.TreeEvent) -> None:
		if self._reconstruyendo or self._cerrando or not self or not self.arbol:
			return
		item = evento.GetItem()
		ruta = self.arbol.GetItemData(item) if item.IsOk() else None
		self._mostrar_valor(ruta)

	def _al_activar_nodo(self, evento: wx.TreeEvent) -> None:
		item = evento.GetItem()
		if not item.IsOk():
			return
		if self.arbol.ItemHasChildren(item):
			if self.arbol.IsExpanded(item):
				self.arbol.Collapse(item)
			else:
				self.arbol.Expand(item)
			return
		self.ir_al_valor()

	def _al_tecla_arbol(self, evento: wx.TreeEvent) -> None:
		tecla = evento.GetKeyEvent()
		if tecla.GetKeyCode() == wx.WXK_DELETE and tecla.GetModifiers() == wx.MOD_NONE:
			self._ejecutar(self.borrar)
			return
		evento.Skip()

	# ------------------------------------------------------------------ panel del valor
	def _mostrar_valor(self, ruta: tuple | None) -> None:
		"""Rehace el editor del valor: etiqueta primero y control después, para que el lector los asocie."""
		self._aplicar_pendiente()
		self.panel_valor.Freeze()
		try:
			self.panel_valor.DestroyChildren()
			self.sizer_valor.Clear()
			self._ruta_valor = ruta
			self._control_valor = None
			p = self.panel_valor
			if self.doc is None or ruta is None:
				self.sizer_valor.Add(wx.StaticText(p, label="&Valor:"), 0, wx.ALL, 4)
				campo = wx.TextCtrl(p, value="No hay ningún elemento elegido.", style=wx.TE_READONLY, name="Valor")
				campo.SetHelpText("Aquí se edita el valor del elemento elegido en la estructura.")
				self.sizer_valor.Add(campo, 0, wx.EXPAND | wx.ALL, 4)
				self.info.SetValue(self._info_archivo())
				return
			valor = self.doc.obtener(ruta)
			clave = ruta[-1] if ruta else ""
			nombre = f"elemento {clave + 1}" if isinstance(clave, int) else str(clave)
			opciones = modelo.enumeracion_para(self.doc.tipo, ruta, self.data, self.doc.ruta) if not isinstance(valor, (dict, list, bool)) else None
			ayuda = modelo.ayuda_campo(self.doc.tipo, ruta)
			extra = f" Para qué sirve: {ayuda}" if ayuda else ""
			self._valores_choice = None
			if isinstance(valor, bool):
				control = wx.CheckBox(p, label=f"&Valor: {nombre}")
				control.SetValue(valor)
				control.SetHelpText(f"Casilla de «{nombre}». Espacio la marca (sí) o la desmarca (no); el cambio se aplica al momento.{extra}")
				control.Bind(wx.EVT_CHECKBOX, lambda _e: self._ejecutar(self.aplicar_valor))
				self.sizer_valor.Add(control, 0, wx.ALL, 4)
			elif opciones is not None:
				self.sizer_valor.Add(wx.StaticText(p, label=f"&Valor de {nombre}:"), 0, wx.ALL, 4)
				valores = list(opciones)
				if self._admite_nulo(ruta) and None not in valores:
					valores.insert(0, None)
				if valor not in valores and str(valor) not in [str(v) for v in valores]:
					valores.append(valor)
				self._valores_choice = valores
				control = wx.Choice(p, choices=[_texto_opcion(v) for v in valores], name=f"Valor de {nombre}")
				actual = valores.index(valor) if valor in valores else [str(v) for v in valores].index(str(valor))
				control.SetSelection(actual)
				control.SetHelpText(f"Valores posibles de «{nombre}». Elige uno con las flechas; se aplica al momento.{extra}")
				control.Bind(wx.EVT_CHOICE, lambda _e: self._ejecutar(self.aplicar_valor))
				self.sizer_valor.Add(control, 0, wx.EXPAND | wx.ALL, 4)
			elif isinstance(valor, (dict, list)):
				self.sizer_valor.Add(wx.StaticText(p, label=f"&Valor de {nombre}:"), 0, wx.ALL, 4)
				control = wx.TextCtrl(p, value=modelo.resumir(valor), style=wx.TE_READONLY, name=f"Valor de {nombre}")
				control.SetHelpText(f"Es un contenedor: despliégalo en la estructura con la flecha derecha para editar lo que lleva dentro.{extra}")
				self.sizer_valor.Add(control, 0, wx.EXPAND | wx.ALL, 4)
			else:
				self.sizer_valor.Add(wx.StaticText(p, label=f"&Valor de {nombre}:"), 0, wx.ALL, 4)
				texto = "" if valor is None else str(valor)
				largo = isinstance(valor, str) and (len(texto) > 70 or "\n" in texto)
				estilo = wx.TE_MULTILINE if largo else wx.TE_PROCESS_ENTER
				control = wx.TextCtrl(p, value=texto, style=estilo, size=(-1, 110) if largo else wx.DefaultSize, name=f"Valor de {nombre}")
				como = "Pulsa el botón Aplicar cambio o sal del campo para aplicarlo" if largo else "Intro o salir del campo lo aplica"
				control.SetHelpText(f"Valor de «{nombre}», {modelo.nombre_tipo(valor)}. {como}; Escape deshace y vuelve a la estructura.{extra}")
				if not largo:
					control.Bind(wx.EVT_TEXT_ENTER, lambda _e: self._ejecutar(self._aplicar_y_volver))
				control.Bind(wx.EVT_KILL_FOCUS, self._al_salir_valor)
				control.Bind(wx.EVT_CHAR_HOOK, self._al_tecla_valor)
				self._valor_original = texto
				self.sizer_valor.Add(control, 0, wx.EXPAND | wx.ALL, 4)
				boton = wx.Button(p, label="Aplicar &cambio")
				boton.SetHelpText("Aplica lo escrito en el campo del valor.")
				boton.Bind(wx.EVT_BUTTON, lambda _e: self._ejecutar(self._aplicar_y_volver))
				self.sizer_valor.Add(boton, 0, wx.ALL, 4)
			self._control_valor = control
			self.info.SetValue(self._info_nodo(ruta, valor, [_texto_opcion(v) for v in (self._valores_choice or opciones or [])], ayuda))
		finally:
			self.panel_valor.Thaw()
			self.panel.Layout()

	def _info_archivo(self) -> str:
		if self.doc is None:
			return "No hay ningún archivo abierto."
		partes = [f"Archivo: {self.doc.ruta}", f"Forma: {'protegido' if self.doc.protegido else 'legible'}."]
		if isinstance(self.doc.datos, dict) and isinstance(self.doc.datos.get("_info"), str):
			partes.append(f"Documentación del archivo: {self.doc.datos['_info']}")
		return "\n".join(partes)

	def _admite_nulo(self, ruta: tuple) -> bool:
		"""Campos que aceptan «vacío» (null) entre sus valores: el vehículo de un ejército que no lo tiene."""
		return self.doc is not None and self.doc.tipo == modelo.NACIONES and len(ruta) == 3 and ruta[1] == "vehiculos"

	def _info_nodo(self, ruta: tuple, valor, opciones, ayuda: str = "") -> str:
		partes = [f"Ruta: {_texto_ruta(ruta)}.", f"Tipo: {modelo.nombre_tipo(valor)}."]
		if ayuda:
			partes.append(f"Para qué sirve: {ayuda}")
		if opciones:
			partes.append(f"Valores posibles: {', '.join(opciones)}.")
		if isinstance(valor, (dict, list)):
			partes.append(f"Contiene: {modelo.resumir(valor)}.")
		partes.append("")
		partes.append(self._info_archivo())
		return "\n".join(partes)

	def _leer_control(self):
		c = self._control_valor
		anterior = self.doc.obtener(self._ruta_valor)
		if isinstance(c, wx.CheckBox):
			return c.GetValue()
		if isinstance(c, wx.Choice):
			i = c.GetSelection()
			if self._valores_choice is not None and 0 <= i < len(self._valores_choice):
				elegido = self._valores_choice[i]
				if elegido is None or anterior is None or isinstance(anterior, str) or not isinstance(elegido, str):
					return elegido
				return modelo.convertir_texto(elegido, anterior)
			texto = c.GetStringSelection()
			return modelo.convertir_texto(texto, anterior) if not isinstance(anterior, str) else texto
		if isinstance(c, wx.TextCtrl) and not isinstance(anterior, (dict, list)):
			return modelo.convertir_texto(c.GetValue(), anterior)
		return anterior

	def aplicar_valor(self) -> bool:
		"""Pasa lo que hay en el editor al documento. Lanza ErrorEdicion si el texto no vale."""
		if self.doc is None or self._ruta_valor is None or self._control_valor is None:
			return False
		anterior = self.doc.obtener(self._ruta_valor)
		if isinstance(anterior, (dict, list)):
			return False
		try:
			nuevo = self._leer_control()
		except ValueError as e:
			raise modelo.ErrorEdicion(str(e)) from None
		if nuevo == anterior and type(nuevo) is type(anterior):
			return False
		self.doc.fijar(self._ruta_valor, nuevo)
		if isinstance(self._control_valor, wx.TextCtrl):
			self._valor_original = self._control_valor.GetValue()
		self._refrescar_etiquetas(self._ruta_valor)
		self._actualizar_estado()
		self.avisar(f"Aplicado: {modelo.etiqueta_nodo(self._ruta_valor[-1], nuevo)}.")
		return True

	def _aplicar_pendiente(self) -> None:
		"""Antes de cambiar de nodo, aplica lo escrito si es válido (si no, lo dice y lo descarta)."""
		c = self._control_valor
		if self.doc is None or self._ruta_valor is None or not isinstance(c, wx.TextCtrl) or not c.IsEditable():
			return
		try:
			if c.GetValue() != self._valor_original:
				self.aplicar_valor()
		except modelo.ErrorEdicion as e:
			self.avisar(f"No se aplicó el cambio: {e}")
		except Exception:
			log.error("Fallo al aplicar un valor pendiente", exc_info=True)

	def _aplicar_y_volver(self) -> None:
		try:
			self.aplicar_valor()
		except modelo.ErrorEdicion as e:
			self.avisar(str(e))
			if isinstance(self._control_valor, wx.TextCtrl):
				self._control_valor.SetFocus()
				self._control_valor.SelectAll()
			return

	def _al_salir_valor(self, evento: wx.FocusEvent) -> None:
		evento.Skip()
		# Diferido: durante KILL_FOCUS no se deben destruir controles.
		wx.CallAfter(self._aplicar_pendiente)

	def _al_tecla_valor(self, evento: wx.KeyEvent) -> None:
		if evento.GetKeyCode() == wx.WXK_ESCAPE and evento.GetModifiers() == wx.MOD_NONE and isinstance(self._control_valor, wx.TextCtrl):
			self._control_valor.ChangeValue(self._valor_original)
			self.avisar("Cambio deshecho.")
			self.arbol.SetFocus()
			return
		evento.Skip()

	def ir_al_valor(self) -> None:
		if self._control_valor is None:
			raise modelo.ErrorEdicion("No hay ningún valor que editar.")
		self._control_valor.SetFocus()
		if isinstance(self._control_valor, wx.TextCtrl) and not self._control_valor.IsMultiLine():
			self._control_valor.SelectAll()

	# ------------------------------------------------------------------ edición de la estructura
	def _cambio_estructura(self, seleccionar: tuple | None, mensaje: str) -> None:
		expandidos = self._expandidos()
		if seleccionar:
			expandidos |= {tuple(seleccionar[:i]) for i in range(1, len(seleccionar))}
		self._reconstruir_arbol(seleccionar, expandidos)
		self._actualizar_estado()
		self.avisar(mensaje)
		self.arbol.SetFocus()

	def anadir(self) -> None:
		self._aplicar_pendiente()
		ruta = self._exigir_ruta(permitir_raiz=True)
		valor = self.doc.obtener(ruta)
		destinos: list[tuple[tuple, object]] = []  # (ruta del contenedor, después de)
		descripciones: list[tuple[str, bool, str]] = []
		if isinstance(valor, (dict, list)):
			destinos.append((ruta, None))
		if ruta:
			destinos.append((ruta[:-1], ruta[-1]))
		hermanos = []
		for cont_ruta, _despues in destinos:
			cont = self.doc.obtener(cont_ruta)
			nombre = _texto_ruta(cont_ruta)
			es_objeto = isinstance(cont, dict)
			texto = f"Dentro de {nombre}" if _despues is None else f"Junto a {_texto_ruta(ruta)}, dentro de {nombre}"
			descripciones.append((texto, es_objeto, self.doc.clave_libre(cont_ruta, "nuevo") if es_objeto else ""))
			hermanos.append(bool([k for k in cont if not str(k).startswith("_")] if es_objeto else cont))
		resultado, (indice, clave, tipo) = mostrar_modal(DialogoAnadir(self, descripciones, hermanos), leer=DialogoAnadir.valores)
		if resultado != wx.ID_OK:
			return
		cont_ruta, despues = destinos[indice]
		if tipo == "copia":
			nuevo = self.doc.valor_para_anadir(cont_ruta)
			if isinstance(nuevo, dict) and isinstance(nuevo.get("id"), str) and clave:
				nuevo["id"] = clave
		elif tipo == "lista":
			nuevo = []
		elif tipo == "objeto":
			nuevo = {}
		else:
			nuevo = VALORES_NUEVOS[tipo]
		r = self.doc.anadir(cont_ruta, nuevo, clave=clave or None, despues_de=despues)
		self._cambio_estructura(r, f"Añadido {modelo.etiqueta_nodo(r[-1], nuevo)}.")

	def duplicar(self) -> None:
		self._aplicar_pendiente()
		ruta = self._exigir_ruta()
		r = self.doc.duplicar(ruta)
		extra = " Pulsa F2 para cambiarle el nombre." if isinstance(r[-1], str) else ""
		self._cambio_estructura(r, f"Duplicado como {modelo.etiqueta_nodo(r[-1], self.doc.obtener(r))}.{extra}")

	def borrar(self) -> None:
		ruta = self._exigir_ruta()
		valor = self.doc.obtener(ruta)
		texto = modelo.etiqueta_nodo(ruta[-1], valor)
		usos = self.doc.referencias(ruta[-1]) if len(ruta) == 1 and isinstance(ruta[-1], str) else []
		aviso = f"\nAtención: se usa en {', '.join(usos)}." if usos else ""
		if confirmar(self, f"¿Borrar «{texto}»?{aviso}\nSi te equivocas, deshazlo con Control+Z.",
					 "Borrar elemento", peligroso=True) != wx.ID_YES:
			return
		self._control_valor = None
		vecino = self.doc.borrar(ruta)
		self._cambio_estructura(vecino, f"Borrado {texto}.")

	def mover(self, delta: int) -> None:
		self._aplicar_pendiente()
		ruta = self._exigir_ruta()
		r = self.doc.mover(ruta, delta)
		self._cambio_estructura(r, f"{'Subido' if delta < 0 else 'Bajado'}: {modelo.etiqueta_nodo(r[-1], self.doc.obtener(r))}.")

	def renombrar(self) -> None:
		self._aplicar_pendiente()
		ruta = self._exigir_ruta()
		if not ruta or not isinstance(ruta[-1], str):
			raise modelo.ErrorEdicion("Los elementos de una lista no tienen nombre: se ordenan con Subir y Bajar.")
		nuevo = pedir_texto(self, "&Nombre nuevo de la clave:", "Renombrar clave", ruta[-1])
		if nuevo is None:
			return
		usos = self.doc.referencias(ruta[-1]) if len(ruta) == 1 else []
		r = self.doc.renombrar(ruta, nuevo)
		extra = f" Atención: {', '.join(usos)} siguen usando «{ruta[-1]}»; cámbialo también allí." if usos else ""
		self._cambio_estructura(r, f"Renombrado a {r[-1]}.{extra}")

	# ------------------------------------------------------------------ búsqueda
	def buscar(self) -> None:
		if self.doc is None:
			raise modelo.ErrorEdicion("No hay ningún archivo abierto.")
		texto = pedir_texto(self, "&Texto a buscar:", "Buscar en el archivo", self._texto_busqueda)
		if not texto:
			return
		self._texto_busqueda = texto
		self._busqueda = self.doc.buscar(texto)
		self._busqueda_pos = -1
		if not self._busqueda:
			self.avisar(f"No se encontró «{texto}».")
			return
		self.buscar_siguiente(1)

	def buscar_siguiente(self, delta: int) -> None:
		if not self._busqueda:
			if self._texto_busqueda and self.doc is not None:
				self._busqueda = self.doc.buscar(self._texto_busqueda)
			if not self._busqueda:
				raise modelo.ErrorEdicion("No hay resultados. Busca primero con Control+F.")
		self._busqueda_pos = (self._busqueda_pos + delta) % len(self._busqueda)
		r = self._busqueda[self._busqueda_pos]
		for i in range(1, len(r)):
			it = self._items.get(r[:i])
			if it is not None:
				self.arbol.Expand(it)
		self._seleccionar(r)
		self.arbol.SetFocus()
		self.SetStatusText(f"Resultado {self._busqueda_pos + 1} de {len(self._busqueda)}.")
		voz.hablar(f"Resultado {self._busqueda_pos + 1} de {len(self._busqueda)}: {_texto_ruta(r)}.", interrumpir=False)

	# ------------------------------------------------------------------ guardar, exportar, importar
	def guardar(self, protegido: bool | None) -> bool:
		if self.doc is None:
			raise modelo.ErrorEdicion("No hay ningún archivo abierto.")
		self._aplicar_pendiente()
		errores = self.doc.validar()
		if errores:
			texto = "El archivo tiene estos problemas:\n\n" + "\n".join(f"- {e}" for e in errores)
			if self.doc.tipo in (modelo.MAPA, modelo.MISION):
				texto += "\n\nEl juego no cargará el archivo mientras tenga errores."
			dialogo = DialogoMensaje(self, texto, "Errores de validación", opciones=["&Guardar igualmente", "&Cancelar"], icono=wx.ICON_WARNING)
			cancelar = dialogo.FindWindow(wx.ID_CANCEL)
			if cancelar is not None:
				cancelar.SetDefault()
			if mostrar_modal(dialogo) == wx.ID_CANCEL:
				self.avisar("No se ha guardado. Corrige los errores y vuelve a guardar.")
				return False
		try:
			destino = self.doc.guardar(protegido)
		except OSError as e:
			log.error("No se pudo guardar %s", self.doc.ruta, exc_info=True)
			mostrar_error(self, f"No se pudo guardar {self.doc.ruta.name}.\n\n{e}")
			return False
		self.recargar_archivos()
		self._actualizar_estado()
		forma = "protegido" if self.doc.protegido else "legible"
		self.avisar(f"Guardado {destino.name}, {forma}. Copia anterior en {destino.name}.bak." if destino.with_name(destino.name + ".bak").exists()
					else f"Guardado {destino.name}, {forma}.")
		return True

	def exportar(self) -> None:
		if self.doc is None:
			raise modelo.ErrorEdicion("No hay ningún archivo abierto.")
		self._aplicar_pendiente()
		with wx.FileDialog(self, "Exportar una copia", defaultDir=str(self.doc.ruta.parent), defaultFile=f"{self.doc.ruta.stem}_copia.json",
						   wildcard=modelo.FILTRO_GUARDAR, style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dialogo:
			if dialogo.ShowModal() != wx.ID_OK:
				return
			destino = Path(dialogo.GetPath())
			protegido = dialogo.GetFilterIndex() == 1 or destino.suffix.lower() == cifrado.EXT
		if destino.resolve() in (self.doc.ruta.resolve(), self.doc.ruta.with_suffix(cifrado.EXT).resolve(), self.doc.ruta.with_suffix(cifrado.LEGIBLE).resolve()):
			raise modelo.ErrorEdicion("Para cambiar el archivo abierto usa Guardar; exportar hace una copia con otro nombre.")
		escrito = self.doc.exportar(destino, protegido=protegido)
		self.avisar(f"Exportada una copia en {escrito.name}, {'protegida' if protegido else 'legible'}.")

	def importar(self) -> None:
		if self.doc is None:
			raise modelo.ErrorEdicion("Abre primero el archivo cuyo contenido quieres sustituir.")
		with wx.FileDialog(self, "Importar", defaultDir=str(self.data), wildcard=modelo.FILTRO_ABRIR,
						   style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dialogo:
			if dialogo.ShowModal() != wx.ID_OK:
				return
			origen = dialogo.GetPath()
		if confirmar(self, f"¿Sustituir todo el contenido de {self.doc.ruta.name} por el de {Path(origen).name}?\n"
						   "No se escribe nada hasta que guardes, y se puede deshacer con Control+Z.", "Importar", peligroso=True) != wx.ID_YES:
			return
		try:
			self.doc.importar(origen)
		except (OSError, ValueError) as e:
			log.warning("No se pudo importar %s", origen, exc_info=True)
			mostrar_error(self, f"No se pudo leer {Path(origen).name}.\n\n{e}")
			return
		self._cambio_estructura((), f"Importado {Path(origen).name}. Guarda para conservarlo.")

	# ------------------------------------------------------------------ nuevos mapas y misiones
	def nuevo_mapa(self) -> None:
		if not self._confirmar_descartar():
			return
		resultado, (nombre, bioma, semilla) = mostrar_modal(DialogoNuevoMapa(self), leer=DialogoNuevoMapa.valores)
		if resultado != wx.ID_OK:
			return
		doc = modelo.nuevo_mapa(nombre, bioma, semilla, carpeta=self.data / "mapas_usuario")
		doc.protegido = cifrado.COMPILADO
		doc.modificado = True
		self._poner_documento(doc)
		self.avisar(f"Mapa nuevo {nombre}, sin guardar todavía. Se guardará en Tus mapas como {doc.ruta.name}.")
		self.arbol.SetFocus()

	def _mapas_disponibles(self) -> list[modelo.EntradaArchivo]:
		return [e for e in modelo.listar_archivos(self.data) if e.tipo == modelo.MAPA and e.categoria in ("mapas", "mapas_usuario")]

	def nueva_mision(self) -> None:
		if not self._confirmar_descartar():
			return
		mapas = self._mapas_disponibles()
		if not mapas:
			raise modelo.ErrorEdicion("No hay ningún mapa del que partir. Crea uno primero.")
		resultado, valores = mostrar_modal(DialogoNuevaMision(self, mapas), leer=DialogoNuevaMision.valores)
		if resultado != wx.ID_OK or valores["mapa"] is None:
			return
		ficha_mapa = cifrado.leer_json(valores["mapa"].ruta)
		carpeta = self.data / "misiones_usuario"

		def trabajo():
			return modelo.nueva_mision(ficha_mapa, valores["plantilla"], valores["equipo"], valores["dificultad"],
									   valores["semilla"], valores["nombre"], carpeta=carpeta)

		def listo(doc):
			doc.protegido = cifrado.COMPILADO
			self._poner_documento(doc)
			self.avisar(f"Misión nueva {doc.datos.get('nombre', '')}, sin guardar todavía. Se guardará en Tus misiones como {doc.ruta.name}.")
			self.arbol.SetFocus()

		self._en_segundo_plano("Generando la misión...", trabajo, listo)

	def _en_segundo_plano(self, aviso: str, trabajo, al_terminar) -> None:
		"""Genera mapas o misiones fuera del hilo de la interfaz para que el lector no se quede mudo."""
		if self._ocupado:
			raise modelo.ErrorEdicion("Espera a que termine la generación en curso.")
		self._ocupado = True
		self.avisar(aviso)

		def hilo():
			try:
				resultado = trabajo()
			except Exception as e:
				log.error("Fallo en una tarea en segundo plano", exc_info=True)
				wx.CallAfter(self._fin_segundo_plano, None, e)
				return
			wx.CallAfter(self._fin_segundo_plano, lambda: al_terminar(resultado), None)

		threading.Thread(target=hilo, name="editor-generar", daemon=True).start()

	def _fin_segundo_plano(self, accion, error) -> None:
		self._ocupado = False
		if error is not None:
			mostrar_error(self, f"No se pudo generar.\n\n{type(error).__name__}: {error}\n\nEl detalle está en data/logs/editor.log.")
			return
		self._ejecutar(accion)

	def _mision_elegida(self) -> tuple[tuple, dict]:
		"""La misión abierta, o la misión de la campaña en la que está el elemento elegido."""
		hallada = modelo.mision_en(self.doc, self._ruta_actual())
		if hallada is None:
			if self.doc is not None and self.doc.tipo == modelo.CAMPANA:
				raise modelo.ErrorEdicion("Elige en la estructura una de las misiones de la campaña (o algo dentro de ella).")
			raise modelo.ErrorEdicion("Abre una misión o una campaña.")
		return hallada

	def probar_mapa(self) -> None:
		if self.doc is None or self.doc.tipo not in (modelo.MAPA, modelo.MISION, modelo.CAMPANA):
			raise modelo.ErrorEdicion("Abre un mapa, una misión o una campaña para probarlo.")
		self._aplicar_pendiente()
		ficha = self.doc.datos if self.doc.tipo == modelo.MAPA else self._mision_elegida()[1].get("ficha_mapa")
		if not isinstance(ficha, dict):
			raise modelo.ErrorEdicion("La misión no tiene ficha de mapa.")
		errores = modelo.validar(modelo.MAPA, ficha)
		if errores:
			mostrar_informe(self, "El mapa tiene errores", "\n".join(errores), "&Errores:")
			return
		ficha = dict(ficha)
		titulo = f"Prueba del mapa {ficha.get('nombre', '')}"
		data = self.data
		self._en_segundo_plano("Generando el mapa...", lambda: modelo.resumen_mapa(ficha, data),
							   lambda texto: mostrar_informe(self, titulo, texto, "&Resumen del mapa:"))

	def rehacer_briefing(self) -> None:
		from juego.simulacion import generador_misiones
		from juego.simulacion.campanas import texto
		prefijo, ficha = self._mision_elegida()
		errores = modelo.validar(modelo.MISION, ficha, self.doc.ruta)
		if errores:
			mostrar_informe(self, "La misión tiene errores", "\n".join(errores), "&Errores:")
			return
		self.doc.fijar(prefijo + ("briefing",), generador_misiones.briefing(dict(ficha, nombre=texto(ficha.get("nombre", "")))))
		self._cambio_estructura(prefijo + ("briefing",), "Briefing rehecho con los objetivos actuales.")

	# ------------------------------------------------------------------ herramientas
	def validar_abierto(self) -> None:
		if self.doc is None:
			raise modelo.ErrorEdicion("No hay ningún archivo abierto.")
		self._aplicar_pendiente()
		errores = self.doc.validar()
		if not errores:
			mostrar_mensaje(self, f"{self.doc.ruta.name} no tiene errores.", "Validar")
			return
		mostrar_informe(self, f"Errores de {self.doc.ruta.name}", "\n".join(errores), "&Errores:")

	def validar_todo(self) -> None:
		self.avisar("Validando todos los archivos...")
		with wx.BusyCursor():
			lineas = modelo.validar_todo(self.data)
		n = len(modelo.listar_archivos(self.data))
		if not lineas:
			mostrar_mensaje(self, f"Los {n} archivos se leen bien y no tienen errores.", "Validar todo")
			return
		texto = f"{len(lineas)} problemas en {n} archivos revisados:\n\n" + "\n".join(lineas)
		mostrar_informe(self, "Validar todo", texto)

	def proteger_todos(self) -> None:
		legibles = [e for e in modelo.entradas_protegibles(self.data) if not e.protegido]
		if not legibles:
			mostrar_mensaje(self, "Todos los archivos de contenido ya están protegidos.", "Proteger")
			return
		if self.doc is not None and self.doc.modificado:
			raise modelo.ErrorEdicion("Guarda o cierra antes el archivo abierto, que tiene cambios.")
		if confirmar(self, f"Se van a proteger (cifrar) {len(legibles)} archivos de data. Después solo se podrán editar con este editor "
						   "o volver a desproteger uno a uno. ¿Continuar?", "Proteger todos", peligroso=True) != wx.ID_YES:
			return
		with wx.BusyCursor():
			n, errores = modelo.proteger_todos(self.data)
		if self.doc is not None:
			r = cifrado.ruta(self.doc.ruta.with_suffix(cifrado.LEGIBLE))
			if r.exists():
				self.doc.ruta = r
				self.doc.protegido = modelo.es_protegido(r)
		self.recargar_archivos()
		self._actualizar_estado()
		if errores:
			mostrar_informe(self, "Proteger todos", f"Protegidos {n} archivos. No se pudieron proteger:\n\n" + "\n".join(errores))
		else:
			self.avisar(f"Protegidos {n} archivos.")

	def _convertir(self, proteger: bool) -> None:
		titulo = "Proteger un archivo" if proteger else "Desproteger un archivo"
		filtro = f"JSON legible (*{cifrado.LEGIBLE})|*{cifrado.LEGIBLE}" if proteger else f"Datos de Frente Sonoro protegidos (*{cifrado.EXT})|*{cifrado.EXT}|JSON (*{cifrado.LEGIBLE})|*{cifrado.LEGIBLE}"
		with wx.FileDialog(self, titulo, defaultDir=str(self.data), wildcard=filtro, style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dialogo:
			if dialogo.ShowModal() != wx.ID_OK:
				return
			ruta = Path(dialogo.GetPath())
		abierto = self.doc is not None and self.doc.ruta.resolve() == ruta.resolve()
		if abierto and self.doc.modificado:
			raise modelo.ErrorEdicion("Ese archivo está abierto con cambios: usa Guardar protegido o Guardar legible.")
		nueva = modelo.proteger(ruta) if proteger else modelo.desproteger(ruta)
		if nueva is None:
			mostrar_mensaje(self, f"{ruta.name} ya era {'protegido' if proteger else 'legible'}.", titulo)
			return
		if abierto:
			self.doc.ruta = nueva
			self.doc.protegido = proteger
		self.recargar_archivos()
		self._actualizar_estado()
		self.avisar(f"{ruta.name} es ahora {nueva.name}, {'protegido' if proteger else 'legible'}.")

	def desproteger(self) -> None:
		self._convertir(False)

	def proteger_uno(self) -> None:
		self._convertir(True)

	def manual(self) -> None:
		ruta = rutas.docs() / "editor.html"
		if not ruta.exists():
			raise modelo.ErrorEdicion(f"No se encuentra el manual en {ruta}.")
		try:
			os.startfile(str(ruta))
		except (OSError, AttributeError):
			log.warning("os.startfile falló; se usa webbrowser", exc_info=True)
			webbrowser.open(ruta.as_uri())

	def acerca_de(self) -> None:
		import juego
		mostrar_mensaje(self, f"{TITULO}.\nPara {juego.NOMBRE} {juego.VERSION}.\n{juego.AUTOR}, {juego.ANIO}.\n\n"
							  "Abre y guarda los datos del juego, protegidos o legibles.", "Acerca de")

	# ------------------------------------------------------------------ deshacer
	def _campo_de_texto_enfocado(self) -> wx.TextCtrl | None:
		foco = wx.Window.FindFocus()
		return foco if isinstance(foco, (wx.TextCtrl, wx.ComboBox)) and foco.IsEditable() else None

	def deshacer(self) -> None:
		campo = self._campo_de_texto_enfocado()
		if campo is not None and campo.CanUndo():
			campo.Undo()
			return
		if self.doc is None:
			raise modelo.ErrorEdicion("No hay ningún archivo abierto.")
		ruta = self._ruta_actual()
		self._control_valor = None
		self.doc.deshacer()
		self._cambio_estructura(ruta, "Deshecho el último cambio." + ("" if self.doc.puede_deshacer() else " No queda nada más que deshacer."))

	def rehacer(self) -> None:
		campo = self._campo_de_texto_enfocado()
		if campo is not None and campo.CanRedo():
			campo.Redo()
			return
		if self.doc is None:
			raise modelo.ErrorEdicion("No hay ningún archivo abierto.")
		ruta = self._ruta_actual()
		self._control_valor = None
		self.doc.rehacer()
		self._cambio_estructura(ruta, "Rehecho.")

	# ------------------------------------------------------------------ plantillas y contenido nuevo
	def _elegir(self, titulo: str, mensaje: str, opciones: list[str]) -> int | None:
		"""Lista nativa para elegir una opción (accesible); devuelve el índice o None si se cancela."""
		if not opciones:
			return None
		if len(opciones) == 1:
			return 0
		dialogo = wx.SingleChoiceDialog(self, mensaje, titulo, opciones)
		resultado, indice = mostrar_modal(dialogo, leer=lambda d: d.GetSelection())
		return indice if resultado == wx.ID_OK else None

	def _usar_plantilla(self, p: plantillas.Plantilla) -> bool:
		self._aplicar_pendiente()
		resultado, ruta = mostrar_modal(DialogoPlantilla(self, p, lambda v: plantillas.aplicar(self.doc, p, v)), leer=lambda d: d.resultado)
		if resultado != wx.ID_OK or ruta is None:
			return False
		self._cambio_estructura(ruta, f"Añadido {modelo.etiqueta_nodo(ruta[-1], self.doc.obtener(ruta))}. Sin guardar todavía.")
		return True

	def anadir_plantilla(self) -> None:
		if self.doc is None:
			raise modelo.ErrorEdicion("Abre primero un archivo.")
		ruta = self._ruta_actual() or ()
		lista = plantillas.plantillas_para(self.doc, ruta)
		if not lista:
			raise modelo.ErrorEdicion("Este archivo no tiene plantillas. Usa Añadir (Control+N).")
		i = self._elegir("Añadir desde plantilla", "Elige qué quieres crear:", [p.nombre for p in lista])
		if i is not None:
			self._usar_plantilla(lista[i])

	def _abrir_archivo(self, ruta: Path) -> bool:
		"""Abre un archivo si no es el abierto. False si la persona cancela por cambios sin guardar."""
		if self.doc is not None and self.doc.ruta.resolve() == Path(ruta).resolve():
			return True
		if not self._confirmar_descartar():
			return False
		self.doc = None
		self.abrir(ruta)
		return self.doc is not None

	def nuevo_dato(self, tipo: str, id_plantilla: str) -> None:
		"""Arma, clase o vehículo: en el archivo abierto si es de ese tipo (también en un mod), si no en el de serie."""
		if self.doc is None or self.doc.tipo != tipo:
			ruta = modelo.archivo_datos(self.data, tipo)
			if not ruta.is_file():
				raise modelo.ErrorEdicion(f"No se encuentra {ruta.name} en data/datos.")
			if not self._abrir_archivo(ruta):
				return
		p = plantillas.plantilla(self.doc, id_plantilla, self._ruta_actual())
		if p is None:
			raise modelo.ErrorEdicion("No hay plantilla para este archivo.")
		self._usar_plantilla(p)

	def nuevo_en_datos(self, tipo: str) -> None:
		"""Abre el archivo de datos de ese tipo (el abierto si ya lo es, también en un mod) y ofrece sus plantillas."""
		if self.doc is None or self.doc.tipo != tipo:
			ruta = modelo.archivo_datos(self.data, tipo)
			if not ruta.is_file():
				raise modelo.ErrorEdicion(f"No se encuentra {ruta.name} en data/datos.")
			if not self._abrir_archivo(ruta):
				return
		self.anadir_plantilla()

	def gestionar_mods(self) -> None:
		dialogo = DialogoMods(self, self.data)
		resultado, (abrir, nuevo) = mostrar_modal(dialogo, leer=lambda d: (d.abrir, d.nuevo))
		if resultado != wx.ID_OK:
			return
		if nuevo:
			self.nuevo_mod()
		elif abrir is not None:
			self.recargar_archivos()
			self._abrir_archivo(Path(abrir))

	def _nuevo_en_archivo(self, ruta: Path, tipo: str, id_plantilla: str, vacio) -> None:
		if self.doc is None or self.doc.tipo != tipo:
			if cifrado.existe(ruta):
				if not self._abrir_archivo(cifrado.ruta(ruta)):
					return
			else:
				if not self._confirmar_descartar():
					return
				self._poner_documento(modelo.Documento.nuevo(ruta, vacio, protegido=cifrado.COMPILADO, tipo=tipo))
		p = plantillas.plantilla(self.doc, id_plantilla, self._ruta_actual())
		if p is None:
			raise modelo.ErrorEdicion("No hay plantilla para este archivo.")
		self._usar_plantilla(p)

	def nuevo_sonido(self) -> None:
		self._nuevo_en_archivo(self.data / "sonidos" / f"catalogo{cifrado.LEGIBLE}", modelo.SONIDOS, "sonido",
							   {"_info": "Catálogo de sonidos del juego.", "sonidos": []})

	def nueva_frase(self) -> None:
		self._nuevo_en_archivo(self.data / "voces" / f"frases{cifrado.LEGIBLE}", modelo.VOCES, "frase",
							   {"_info": "Frases habladas de Frente Sonoro.", "voces": {}, "frases": {}})

	def nuevo_texto(self) -> None:
		if not (self.doc is not None and self.doc.tipo == modelo.IDIOMA and self.doc.ruta.stem == "textos"):
			idiomas = [e for e in modelo.listar_archivos(self.data) if e.tipo == modelo.IDIOMA and e.ruta.stem == "textos"]
			if not idiomas:
				raise modelo.ErrorEdicion("No hay ningún idioma. Crea uno con Nuevo, Idioma.")
			i = self._elegir("Texto traducido", "¿En qué idioma?", [e.etiqueta for e in idiomas])
			if i is None or not self._abrir_archivo(idiomas[i].ruta):
				return
		p = plantillas.plantilla(self.doc, "texto", self._ruta_actual())
		self._usar_plantilla(p)

	def nuevo_idioma(self) -> None:
		resultado, (codigo, nombre) = mostrar_modal(DialogoNuevoIdioma(self), leer=DialogoNuevoIdioma.valores)
		if resultado != wx.ID_OK:
			return
		if not self._confirmar_descartar():
			return
		self.avisar("Recogiendo los textos del juego...")
		with wx.BusyCursor():
			textos, _info = contenido.crear_idioma(codigo, nombre, self.data)
		self.recargar_archivos()
		self.doc = None
		self.abrir(textos)
		n = len(self.doc.sin_traducir()) if self.doc else 0
		self.avisar(f"Idioma {nombre} creado con {n} textos sin traducir. F4 va al siguiente sin traducir.")

	def nuevo_pack(self) -> None:
		resultado, valores = mostrar_modal(DialogoNuevoPack(self), leer=DialogoNuevoPack.valores)
		if resultado != wx.ID_OK:
			return
		if not self._confirmar_descartar():
			return
		ruta = contenido.crear_pack(data=self.data, **valores)
		self.recargar_archivos()
		self.doc = None
		self.abrir(ruta)
		self.avisar(f"Pack {valores['nombre']} creado en {ruta.parent}. Con F9 añades sus sonidos.")
		mostrar_modal(DialogoSonidosPack(self, ruta.parent, self.data))

	def nuevo_mod(self) -> None:
		resultado, valores = mostrar_modal(DialogoNuevoMod(self), leer=DialogoNuevoMod.valores)
		if resultado != wx.ID_OK:
			return
		if not self._confirmar_descartar():
			return
		ficha = contenido.crear_mod_completo(data=self.data, **valores)
		self.recargar_archivos()
		self.doc = None
		self.abrir(ficha)
		n = len(valores["archivos"])
		self.avisar(f"Mod {valores['nombre']} creado en {ficha.parent} con sus carpetas y {n} archivo{'s' if n != 1 else ''} más. "
					"Sus archivos están en la lista, en Mods; en un archivo de datos del mod, Control+T, Cambiar un elemento de serie, "
					"copia lo que quieras cambiar.")

	def nueva_campana(self) -> None:
		p = plantillas.Plantilla("campana", "Nueva campaña", "Una campaña encadena misiones con narración y personajes. Se crea sin misiones: "
								 "después, con Control+T, añade misiones copiadas de un archivo o generadas, y personajes.", (),
								 [plantillas.Campo("id", "Identificador", "id", defecto="mi_campana", ayuda="Nombre del archivo: minúsculas sin tilde, números y guion bajo."),
								  plantillas.Campo("nombre_es", "Nombre en español", defecto=""),
								  plantillas.Campo("nombre_en", "Nombre en inglés", defecto=""),
								  plantillas.Campo("equipo", "Equipo del jugador", "eleccion", [(e, e) for e in modelo.EQUIPOS], "A"),
								  plantillas.Campo("descripcion_es", "Descripción en español", "largo", defecto="")], lambda v: (None, v))
		if not self._confirmar_descartar():
			return

		def crear(v):
			return contenido.crear_campana(v["id"], v["nombre_es"], v["nombre_en"], v["equipo"], v["descripcion_es"], self.data)
		resultado, ruta = mostrar_modal(DialogoPlantilla(self, p, crear), leer=lambda d: d.resultado)
		if resultado != wx.ID_OK or ruta is None:
			return
		self.recargar_archivos()
		self.doc = None
		self.abrir(ruta)
		self.avisar(f"Campaña creada en {ruta.name}. Control+T añade misiones y personajes.")

	# ------------------------------------------------------------------ probar misión y traducciones
	def probar_mision(self) -> None:
		self._aplicar_pendiente()
		ficha = dict(self._mision_elegida()[1])
		from juego.simulacion.campanas import texto
		titulo = f"Prueba de la misión {texto(ficha.get('nombre', ''))}"
		self._en_segundo_plano("Preparando la misión...", lambda: modelo.resumen_mision(ficha),
							   lambda texto: mostrar_informe(self, titulo, texto, "&Resumen de la misión:"))

	def siguiente_sin_traducir(self) -> None:
		if self.doc is None or self.doc.tipo != modelo.IDIOMA:
			raise modelo.ErrorEdicion("Abre un catálogo de traducción.")
		pendientes = self.doc.sin_traducir()
		if not pendientes:
			raise modelo.ErrorEdicion("No queda ningún texto sin traducir.")
		actual = self._ruta_actual()
		orden = list(self._items)
		pos = orden.index(actual) if actual in orden else -1
		siguiente = next((r for r in pendientes if r in self._items and orden.index(r) > pos), pendientes[0])
		for i in range(1, len(siguiente)):
			it = self._items.get(siguiente[:i])
			if it is not None:
				self.arbol.Expand(it)
		self._seleccionar(siguiente)
		self.SetStatusText(f"Quedan {len(pendientes)} textos sin traducir.")
		self.ir_al_valor()

	# ------------------------------------------------------------------ sonidos
	def _clave_sonido_elegida(self) -> tuple[str, str] | None:
		"""(clave, de dónde) del sonido relacionado con el elemento elegido."""
		if self.doc is None:
			return None
		ruta = self._ruta_actual() or ()
		if self.doc.tipo == modelo.SONIDOS and len(ruta) >= 2 and ruta[0] == "sonidos":
			entrada = self.doc.obtener(ruta[:2])
			return (entrada.get("clave"), "serie") if isinstance(entrada, dict) else None
		if self.doc.tipo == modelo.VOCES and len(ruta) >= 2 and ruta[0] == "frases":
			return ruta[1], "voz"
		if ruta:
			valor = self.doc.obtener(ruta)
			if isinstance(valor, str) and valor:
				return valor, "serie"
		return None

	def escuchar(self) -> None:
		elegido = self._clave_sonido_elegida()
		if elegido is None:
			raise modelo.ErrorEdicion("Elige un sonido del catálogo, una frase o un campo con una clave de sonido.")
		clave, origen = elegido
		archivo = None
		mod = esquemas.raiz_mod(self.doc.ruta) if self.doc is not None else None
		if mod is not None and origen != "voz":
			propios = contenido.archivos_de_clave(mod / "sonidos", clave)
			archivo = propios[0] if propios else None
		if archivo is None:
			archivo = contenido.clip_de_voz(clave, self.data) if origen == "voz" else contenido.sonido_de_serie(clave, self.data)
		if archivo is None:
			raise modelo.ErrorEdicion(f"No hay ningún archivo de sonido para «{clave}».")
		audio.reproducir(archivo)
		self.SetStatusText(f"Sonando {archivo.name}. Mayúsculas+F8 lo detiene.")

	def _elegir_pack(self) -> Path | None:
		if self.doc is not None and self.doc.tipo == modelo.PACK:
			return self.doc.ruta.parent
		packs = contenido.listar_packs(self.data)
		if not packs:
			raise modelo.ErrorEdicion("No hay ningún pack. Crea uno con Nuevo, Pack de sonidos.")
		i = self._elegir("Sonidos del pack", "¿Qué pack?", [p.name for p in packs])
		return packs[i] if i is not None else None

	def sonidos_pack(self) -> None:
		carpeta = self._elegir_pack()
		if carpeta is not None:
			mostrar_modal(DialogoSonidosPack(self, carpeta, self.data))

	def resumen_pack(self) -> None:
		carpeta = self._elegir_pack()
		if carpeta is not None:
			mostrar_informe(self, f"Resumen del pack {carpeta.name}", contenido.resumen_pack(carpeta, self.data))

	# ------------------------------------------------------------------ cierre
	def Destroy(self) -> bool:  # noqa: N802 - nombre de wx
		self._cerrando = True
		return super().Destroy()

	def _al_destruir(self, evento: wx.WindowDestroyEvent) -> None:
		# Al destruir la ventana, el árbol aún envía cambios de selección: se ignoran.
		if evento.GetEventObject() is self:
			self._cerrando = True
		evento.Skip()

	def _al_cerrar(self, evento: wx.CloseEvent) -> None:
		try:
			self._aplicar_pendiente()
			if evento.CanVeto() and not self._confirmar_descartar():
				evento.Veto()
				return
		except Exception:
			log.error("Fallo al preguntar por los cambios al cerrar", exc_info=True)
		self._cerrando = True
		evento.Skip()
