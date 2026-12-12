"""Configuración común de las pruebas: sin ventana ni sonido, y una carpeta data de pruebas para lo que se escribe."""
import os
import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("FRENTE_IDIOMA", "es")      # las pruebas, en español aunque Windows esté en otro idioma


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
