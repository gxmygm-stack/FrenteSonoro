"""Arranque del editor: wx.App en español, ayuda contextual, voz y red de seguridad para que ningún fallo pase en silencio."""
from __future__ import annotations

import logging
import sys
import traceback

import wx

from editor.accesibilidad import idioma, voz

log = logging.getLogger("frente.editor")


class AppEditor(wx.App):
	def __init__(self, data=None):
		self._data = data
		self._idioma = None
		super().__init__(redirect=False)

	def OnInit(self) -> bool:  # noqa: N802 - nombre de wx
		wx.HelpProvider.Set(wx.SimpleHelpProvider())   # sin esto, Ctrl+H no encuentra las ayudas
		self._idioma = idioma.fijar_idioma_espanol()   # botones estándar en español; hay que conservar la referencia
		voz.configurar(retraso_ms=120)
		self.SetAppName("Editor de Frente Sonoro")
		from editor.ventana import VentanaEditor
		self.ventana = VentanaEditor(self._data)
		self.ventana.Show()
		self.SetTopWindow(self.ventana)
		return True

	def OnExit(self) -> int:  # noqa: N802 - nombre de wx
		voz.detener()
		return 0


def _instalar_red_de_seguridad() -> None:
	"""Toda excepción no capturada se registra y además se muestra: con pythonw no hay consola donde verla."""
	anterior = sys.excepthook

	def gancho(tipo, valor, traza):
		try:
			anterior(tipo, valor, traza)
		except Exception:
			logging.getLogger("frente.editor").critical("Excepción no capturada", exc_info=(tipo, valor, traza))
		if not wx.GetApp():
			return
		try:
			from editor.accesibilidad.dialogos import mostrar_error
			resumen = "".join(traceback.format_exception_only(tipo, valor)).strip()
			mostrar_error(wx.GetActiveWindow(), f"Ha ocurrido un error inesperado.\n\n{resumen}\n\nEl detalle está en data/logs/editor.log.",
						  "Error del editor")
		except Exception:
			logging.getLogger("frente.editor").error("No se pudo mostrar el aviso del error", exc_info=True)

	sys.excepthook = gancho


def main(data=None) -> int:
	_instalar_red_de_seguridad()
	log.info("Editor iniciado (Python %s, wxPython %s)", sys.version.split()[0], wx.version())
	app = AppEditor(data)
	app.MainLoop()
	log.info("Editor cerrado")
	return 0
