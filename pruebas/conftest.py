"""Configuración común de las pruebas: sin ventana ni sonido, y una carpeta data de pruebas para lo que se escribe."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("FRENTE_IDIOMA", "es")      # las pruebas, en español aunque Windows esté en otro idioma
# Las opciones de las pruebas van a una carpeta temporal: nunca se escribe en data/config/opciones.json de quien juega.
os.environ.setdefault("FRENTE_CONFIG", tempfile.mkdtemp(prefix="frente_config_pruebas_"))


@pytest.fixture(autouse=True)
def opciones_propias(tmp_path, monkeypatch):
	"""Cada prueba con sus opciones de fábrica, en su carpeta: ni hereda lo que cambió otra prueba ni escribe en las
	opciones de quien juega (1.4.9)."""
	monkeypatch.setenv("FRENTE_CONFIG", str(tmp_path / "config_pruebas"))


@pytest.fixture
def data_temporal(tmp_path, monkeypatch):
	"""Una copia de data (sin sonidos ni música, que no hacen falta) para pruebas que escriben."""
	destino = tmp_path / "data"
	for sub in ("datos", "mapas", "misiones", "idiomas"):
		if (RAIZ / "data" / sub).is_dir():
			shutil.copytree(RAIZ / "data" / sub, destino / sub)
	(destino / "sonidos").mkdir(parents=True)
	shutil.copy(RAIZ / "data" / "sonidos" / "catalogo.json", destino / "sonidos" / "catalogo.json")
	monkeypatch.setenv("FRENTE_DATA", str(destino))
	monkeypatch.setenv("FRENTE_CONFIG", str(destino / "config"))
	from juego.mundo import catalogo
	catalogo._generar_cache.cache_clear()
	return destino


@pytest.fixture
def sim_valle():
	from juego.ia.bots import Comandante
	from juego.mundo import catalogo
	from juego.simulacion import modos
	from juego.simulacion.simulacion import Simulacion
	m = catalogo.construir(catalogo.ficha("valle_del_trigo"))
	s = Simulacion(m, modos.crear("conquista"), {"tickets": 100}, semilla=5)
	return s


@pytest.fixture
def app_robot():
	from juego.interfaz.app import App
	app = App(pruebas=True)
	yield app
	app.cerrar()
