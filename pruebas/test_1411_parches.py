"""1.4.11 (GitHub, issue 17 de ebram212131: «descarga unos 600 MB cada vez»): parches de versión a versión. El
manifiesto firmado puede traer un parche desde la versión instalada; el juego baja ese, que solo lleva lo que cambia
(y el ejecutable), y si falla baja la versión completa."""
import hashlib
import sys
import zipfile
from pathlib import Path

import pytest

from juego.servicios import actualizador as act

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "herramientas"))
import crear_parche  # noqa: E402


def _zip(ruta, archivos):
	with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
		for nombre, datos in archivos.items():
			z.writestr("FrenteSonoro/" + nombre, datos)


def test_el_parche_lleva_solo_lo_que_cambia_y_el_ejecutable(tmp_path):
	viejo, nuevo, parche = tmp_path / "v.zip", tmp_path / "n.zip", tmp_path / "p.zip"
	_zip(viejo, {"FrenteSonoro.exe": b"exe", "lib/a.py": b"igual", "data/sonidos/x.ogg": b"viejo", "lib/quitado.py": b"q"})
	_zip(nuevo, {"FrenteSonoro.exe": b"exe", "lib/a.py": b"igual", "data/sonidos/x.ogg": b"nuevo", "data/mapas/n.json": b"{}"})
	lleva, total = crear_parche.crear(viejo, nuevo, parche)
	with zipfile.ZipFile(parche) as z:
		nombres = sorted(z.namelist())
	assert nombres == ["FrenteSonoro/FrenteSonoro.exe", "FrenteSonoro/data/mapas/n.json", "FrenteSonoro/data/sonidos/x.ogg"]
	assert (lleva, total) == (3, 4)


def test_las_versiones_anteriores_de_dist(tmp_path):
	for n in ("FrenteSonoro-1.4.8.zip", "FrenteSonoro-1.4.9.zip", "FrenteSonoro-1.4.10.zip", "FrenteSonoro-1.4.11.zip",
			  "FrenteSonoro-1.4.9-a-1.4.10.zip"):
		(tmp_path / n).write_bytes(b"x")
	assert crear_parche.anteriores(tmp_path, "1.4.11") == ["1.4.10", "1.4.9", "1.4.8"]


def _manifiesto(parches):
	return {"app": "FrenteSonoro", "version": "1.4.11", "file": "FrenteSonoro-1.4.11.zip", "sha256": "a" * 64, "size": 600_000_000,
			"parches": parches}


def _config(tmp_path, version="1.4.10"):
	app = tmp_path / "app"
	app.mkdir(exist_ok=True)
	(app / "FrenteSonoro.exe").write_bytes(b"exe")
	return act.Configuracion(version_actual=version, carpeta_app=app, permitir_desde_codigo=True)


URL = "https://xebolax.synology.me/FrenteSonoro/version.json"


def test_usa_el_parche_de_su_version_y_si_no_el_completo(tmp_path):
	man = _manifiesto([{"desde": "1.4.10", "file": "FrenteSonoro-1.4.10-a-1.4.11.zip", "sha256": "b" * 64, "size": 40_000_000}])
	info = act._info_desde_manifiesto(_config(tmp_path), man, URL)
	assert info.archivo == "FrenteSonoro-1.4.10-a-1.4.11.zip" and info.tamano == 40_000_000 and info.parche_desde == "1.4.10"
	assert info.url_zip.endswith("/FrenteSonoro/FrenteSonoro-1.4.10-a-1.4.11.zip")
	completo = info.sin_parche()
	assert completo.archivo == "FrenteSonoro-1.4.11.zip" and completo.tamano == 600_000_000 and completo.parche_desde == ""
	# Desde otra versión, el completo.
	otra = act._info_desde_manifiesto(_config(tmp_path, "1.4.8"), man, URL)
	assert otra.archivo == "FrenteSonoro-1.4.11.zip" and otra.parche_desde == ""
	# Un parche mal formado se ignora.
	malo = _manifiesto([{"desde": "1.4.10", "file": "../fuera.zip", "sha256": "b" * 64, "size": 1}])
	assert act._info_desde_manifiesto(_config(tmp_path), malo, URL).archivo == "FrenteSonoro-1.4.11.zip"


def test_si_el_parche_falla_baja_el_completo(tmp_path, monkeypatch):
	cfg = _config(tmp_path)
	man = _manifiesto([{"desde": "1.4.10", "file": "FrenteSonoro-1.4.10-a-1.4.11.zip", "sha256": "b" * 64, "size": 1000}])
	info = act._info_desde_manifiesto(cfg, man, URL)
	pedidos = []

	def descargar(config, i, progreso=None, cancelado=None):
		pedidos.append(i.archivo)
		if i.parche_desde:
			raise act.ErrorVerificacion("el parche llega mal")
		return tmp_path / i.archivo
	for nombre, f in (("puede_instalar", lambda c: True), ("_comprobar_instalacion", lambda c: None), ("comprobar_escritura", lambda c: None),
					  ("descargar", descargar), ("verificar_paquete", lambda r, i: None), ("extraer_seguro", lambda *a, **k: None),
					  ("preparar_sustitucion", lambda c, i: tmp_path / ("bat_" + i.archivo))):
		monkeypatch.setattr(act, nombre, f)
	bat = act.descargar_y_preparar(cfg, info)
	assert pedidos == ["FrenteSonoro-1.4.10-a-1.4.11.zip", "FrenteSonoro-1.4.11.zip"]
	assert bat.name == "bat_FrenteSonoro-1.4.11.zip"
	# Si el que falla es el completo, el error llega a la interfaz.
	info2 = info.sin_parche()

	def siempre_falla(*a, **k):
		raise act.ErrorVerificacion("mal")
	monkeypatch.setattr(act, "descargar", siempre_falla)
	with pytest.raises(act.ErrorVerificacion):
		act.descargar_y_preparar(cfg, info2)
