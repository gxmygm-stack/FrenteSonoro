"""Las flechas tal como las pulsas de verdad, aunque JAWS las capture (solo con JAWS).

JAWS vigila el teclado con un gancho de Windows y se queda las flechas: dentro del juego las vuelve a mandar como una
pulsación y una suelta seguidas, y el juego, que mira si la flecha sigue abajo para girar, no veía que la mantenías.
Windows llama primero al último gancho de teclado de bajo nivel (WH_KEYBOARD_LL) que se instala. Este módulo instala
el suyo cuando el juego ya está abierto (después de JAWS), solo para MIRAR: anota qué flechas están abajo de verdad
(las del teclado, no las reenviadas, que llevan la marca LLKHF_INJECTED) y deja pasar cada tecla tal cual con
CallNextHookEx, así que JAWS sigue recibiéndolas como siempre. No se instala con NVDA, Narrador ni la voz de Windows.

El gancho vive en un hilo propio con su bucle de mensajes (Windows exige que el hilo que lo instala atienda mensajes
y, si tarda, deja de llamarlo). Si algo falla, no pasa nada: queda la detección de pulsaciones reenviadas de
``teclado.RetencionLector``.
"""
from __future__ import annotations

import logging
import sys
import threading

import pygame

log = logging.getLogger(__name__)

VK_A_PYGAME = {0x25: pygame.K_LEFT, 0x26: pygame.K_UP, 0x27: pygame.K_RIGHT, 0x28: pygame.K_DOWN}
WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP, WM_QUIT = 0x0100, 0x0101, 0x0104, 0x0105, 0x0012
LLKHF_INJECTED = 0x10
WH_KEYBOARD_LL = 13


class EstadoFlechas:
	"""Qué flechas están abajo según el teclado de verdad. Separado del gancho para poder probarlo sin Windows."""

	def __init__(self) -> None:
		self.abajo: set[int] = set()
		self.fisicas = 0                  # pulsaciones de verdad vistas: si hay, el gancho va por delante de JAWS

	def tecla(self, vk: int, mensaje: int, flags: int) -> None:
		k = VK_A_PYGAME.get(vk)
		if k is None or flags & LLKHF_INJECTED:
			return                        # otra tecla, o una reenviada por el lector
		if mensaje in (WM_KEYDOWN, WM_SYSKEYDOWN):
			self.abajo.add(k)
			self.fisicas += 1
		elif mensaje in (WM_KEYUP, WM_SYSKEYUP):
			self.abajo.discard(k)

	def pulsada(self, k: int) -> bool:
		return k in self.abajo

	def olvidar(self) -> None:
		self.abajo.clear()


class GanchoFlechas:
	def __init__(self) -> None:
		self.estado = EstadoFlechas()
		self._hilo: threading.Thread | None = None
		self._id_hilo = 0
		self._proc = None                 # la función de C: hay que guardarla o Python la libera
		self.activo = False

	def iniciar(self) -> bool:
		if sys.platform != "win32" or self._hilo is not None:
			return self.activo
		listo = threading.Event()
		self._hilo = threading.Thread(target=self._bucle, args=(listo,), name="gancho-flechas-jaws", daemon=True)
		self._hilo.start()
		listo.wait(2.0)
		return self.activo

	def _bucle(self, listo: threading.Event) -> None:
		try:
			import ctypes
			from ctypes import wintypes
			u32 = ctypes.WinDLL("user32", use_last_error=True)
			k32 = ctypes.WinDLL("kernel32", use_last_error=True)
			LRESULT = ctypes.c_ssize_t

			class KBDLLHOOKSTRUCT(ctypes.Structure):
				_fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD), ("flags", wintypes.DWORD),
							("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

			HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
			u32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
			u32.SetWindowsHookExW.restype = wintypes.HHOOK
			u32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
			u32.CallNextHookEx.restype = LRESULT
			u32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
			u32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
			k32.GetModuleHandleW.restype = wintypes.HMODULE
			k32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
			estado = self.estado

			def proc(codigo, wparam, lparam):
				if codigo >= 0:
					try:
						d = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
						estado.tecla(int(d.vkCode), int(wparam), int(d.flags))
					except Exception:
						pass
				return u32.CallNextHookEx(None, codigo, wparam, lparam)   # siempre la deja pasar: solo mira

			self._proc = HOOKPROC(proc)
			self._id_hilo = k32.GetCurrentThreadId()
			gancho = u32.SetWindowsHookExW(WH_KEYBOARD_LL, self._proc, k32.GetModuleHandleW(None), 0)
			if not gancho:
				log.info("No se ha podido poner el gancho de las flechas para JAWS (error %s)", ctypes.get_last_error())
				listo.set()
				return
			self.activo = True
			log.info("Gancho de las flechas para JAWS puesto")
			listo.set()
			msg = wintypes.MSG()
			while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
				pass
			u32.UnhookWindowsHookEx(gancho)
		except Exception:
			log.exception("Gancho de las flechas para JAWS")
		finally:
			self.activo = False
			listo.set()

	def parar(self) -> None:
		if self._hilo is None:
			return
		try:
			import ctypes
			ctypes.windll.user32.PostThreadMessageW(self._id_hilo, WM_QUIT, 0, 0)
		except Exception:
			pass
		self._hilo.join(1.0)
		self._hilo = None
		self.estado.olvidar()
