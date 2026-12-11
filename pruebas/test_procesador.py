"""Elección de la biblioteca de cálculo (numpy) según el procesador y aviso si no hay ninguna que sirva (como en Puerto Bravo)."""
import os
import sys

from juego.nucleo import procesador as P

TODO = {"SSE3": True, "CX16": True, "SSSE3": True, "SSE4.1": True, "SSE4.2": True, "AVX": True, "AVX2": True}
VIEJO = dict(TODO, **{"SSSE3": False, "SSE4.1": False, "SSE4.2": False, "AVX": False, "AVX2": False})


def _compilado(monkeypatch, tmp_path, ins):
	"""Finge un juego compilado con las dos bibliotecas y un procesador con las instrucciones dadas."""
	os.makedirs(tmp_path / "lib_antiguo" / "numpy")
	monkeypatch.setattr(sys, "frozen", True, raising=False)
	monkeypatch.setattr(sys, "executable", str(tmp_path / "FrenteSonoro.exe"))
	monkeypatch.setattr(P, "instrucciones", lambda: dict(ins))
	monkeypatch.delenv(P.VARIABLE, raising=False)
	monkeypatch.setattr(sys, "path", list(sys.path))
	# en las pruebas no se descarga la numpy de verdad, que es la del entorno: solo los módulos de pega
	monkeypatch.setattr(P, "_olvidar_numpy", lambda: [sys.modules.pop(m) for m in list(sys.modules) if m.startswith("numpy.medio")])
	return str(tmp_path / "lib_antiguo")


def test_procesador_actual_y_procesador_antiguo(monkeypatch, tmp_path):
	assert P.moderno(TODO) and not P.moderno(VIEJO) and not P.moderno({})        # si Windows no sabe contestar, se va a lo seguro
	antigua = _compilado(monkeypatch, tmp_path, TODO)
	cargas = []
	assert P.preparar(lambda: cargas.append(antigua in sys.path))
	assert cargas == [False] and P.estado["numpy"] == "oficial" and antigua not in sys.path
	monkeypatch.setattr(P, "instrucciones", lambda: dict(VIEJO))
	cargas.clear()
	assert P.preparar(lambda: cargas.append(sys.path[0] == antigua))
	assert cargas == [True] and P.estado["numpy"] == "antigua" and "faltan instrucciones" in P.estado["motivo"]
	assert "SSE4.2 no" in P.resumen()["instrucciones del procesador"] and "antigua" in P.resumen()["biblioteca de cálculo"]


def test_si_la_elegida_no_carga_se_prueba_la_otra(monkeypatch, tmp_path):
	antigua = _compilado(monkeypatch, tmp_path, TODO)          # Windows dice que el procesador vale, pero la oficial falla al cargar

	def cargar():
		if antigua not in sys.path:
			sys.modules["numpy.medio_cargado"] = object()
			raise ImportError("DLL load failed while importing _multiarray_umath")
	assert P.preparar(cargar)
	assert P.estado["numpy"] == "antigua" and "oficial: ImportError" in P.estado["motivo"] and "numpy.medio_cargado" not in sys.modules
	# se puede forzar una para probar
	monkeypatch.setenv(P.VARIABLE, "antigua")
	vistas = []
	assert P.preparar(lambda: vistas.append(sys.path[0] == antigua)) and vistas == [True] and "forzada" in P.estado["motivo"]


def test_si_no_carga_ninguna_lo_dice_y_no_se_cae(monkeypatch, tmp_path):
	antigua = _compilado(monkeypatch, tmp_path, VIEJO)

	def cargar():
		raise ImportError("DLL load failed")
	assert not P.preparar(cargar) and P.estado["numpy"] == "ninguna" and antigua not in sys.path
	dicho, cuadros, apuntado = [], [], []

	class VozDePega:
		def output(self, texto, interrupt=False):
			dicho.append(texto)
	import ctypes
	import types
	monkeypatch.setitem(sys.modules, "accessible_output2.outputs.auto", types.SimpleNamespace(Auto=VozDePega))
	monkeypatch.setattr(ctypes.windll.user32, "MessageBoxW", lambda *a: cuadros.append(a[1]), raising=False)

	class LogDePega:
		def error(self, *a):
			apuntado.append(a[0] % a[1:])
	P.avisar_incompatible(LogDePega())
	assert dicho == [P.aviso()] and cuadros == [P.aviso()] and "procesador es demasiado antiguo" in P.aviso()
	assert "no es compatible" in apuntado[0] and "SSE4.2" in apuntado[0]


def test_en_el_codigo_fuente_no_se_elige_nada(monkeypatch):
	monkeypatch.setattr(sys, "frozen", False, raising=False)
	assert P.preparar() and P.estado["numpy"] == "oficial" and P.estado["motivo"] == "no hay otra"
	import numpy
	assert numpy.arange(4).sum() == 6


def test_la_rueda_antigua_es_de_la_misma_version_que_la_oficial():
	import glob

	import numpy
	ruedas = glob.glob(os.path.join(os.path.dirname(os.path.dirname(__file__)), "terceros", "numpy_antiguo", "numpy-*-win_amd64.whl"))
	assert ruedas and all(os.path.basename(r).startswith(f"numpy-{numpy.__version__}-") for r in ruedas)
