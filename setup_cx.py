"""Compilación con cx_Freeze. No se llama a mano: lo hace herramientas/compilar.py (compilar.bat).

Salen tres programas en dist\\FrenteSonoro: FrenteSonoro.exe (el juego), FrenteSonoroEditor.exe (el editor de datos, que
abre los JSON protegidos) y FrenteSonoroServidor.exe (el servidor dedicado, de consola). La carpeta data la copia y la
protege compilar.py.
"""
import importlib.util
import os
import sys

from cx_Freeze import Executable, setup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from juego import NOMBRE, VERSION  # noqa: E402

paquetes = ["juego", "pygame", "numpy", "soundfile", "_soundfile_data", "accessible_output2", "libloader", "platform_utils",
			"win32com", "pythoncom", "pywintypes", "cryptography"]
if os.path.isdir("editor"):
	paquetes += ["editor", "wx"]
for opcional in ("sounddevice", "_sounddevice_data"):
	if importlib.util.find_spec(opcional) is not None:
		paquetes.append(opcional)

opciones = {
	"build_exe": os.path.join("dist", "FrenteSonoro"),
	"packages": paquetes,
	"excludes": ["tkinter", "pytest", "_pytest", "unittest", "pydoc_data", "setuptools", "pip", "numpy.f2py", "numpy.testing", "win32comext"],
	"zip_include_packages": [],
	"zip_exclude_packages": ["*"],
	"include_msvcr": True,
	"optimize": 1,
	"replace_paths": [("*", "")],
	"silent_level": 1,
	"include_files": [(os.path.join("terceros", "openal_soft", "soft_oal.dll"), "soft_oal.dll"),
					  (os.path.join("terceros", "openal_soft", "LICENCIA_OpenAL_Soft.txt"), "LICENCIA_OpenAL_Soft.txt")],
}
# Extensiones de ABI estable (abi3): necesitan python3.dll, que cx_Freeze no siempre copia. La python3t.dll correcta para
# cryptography la pone compilar.py (arreglar_abi3t).
_py3 = os.path.join(sys.base_prefix, "python3.dll")

if os.path.exists(_py3):
	opciones["include_files"].append((_py3, "python3.dll"))


ejecutables = [Executable("main.py", base="gui", target_name="FrenteSonoro.exe"),
			   Executable("servidor_main.py", base="console", target_name="FrenteSonoroServidor.exe")]
if os.path.exists("editor.py"):
	ejecutables.append(Executable("editor.py", base="gui", target_name="FrenteSonoroEditor.exe"))

setup(name="FrenteSonoro", version=VERSION, description=NOMBRE, options={"build_exe": opciones}, executables=ejecutables)
