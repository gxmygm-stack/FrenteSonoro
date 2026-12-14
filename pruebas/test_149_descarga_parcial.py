"""1.4.9: «Completar la actualización» baja solo los trozos del paquete que hacen falta, y si no se puede, el paquete
entero, como antes. Con servidores HTTP de verdad en la propia máquina: uno que da trozos (como GitHub y el servidor
del juego) y otro que no."""
import functools
import hashlib
import http.server
import json
import os
import threading
import zipfile

import pytest

from juego.nucleo import cifrado
from juego.servicios import actualizador as act
from juego.servicios import descarga_parcial as dp
from juego.servicios import recursos


def _paquete(tmp_path, n=40):
	"""Un ZIP como el del juego (carpeta FrenteSonoro/, comprimido) y los archivos que «faltan» con su huella."""
	zipr = tmp_path / "srv" / "FrenteSonoro-9.9.9.zip"
	zipr.parent.mkdir()
	faltan = {}
	with zipfile.ZipFile(zipr, "w", zipfile.ZIP_DEFLATED) as z:
		for i in range(n):
			rel = f"data/mods/m{i % 3}/voces/clip_{i}.ogg" if i % 2 else f"data/campanas/c{i}.fsd"   # 1.4.10: desde la carpeta del juego
			datos = os.urandom(3000 + 97 * i) if i % 2 else (f"campaña {i} " * 400).encode()
			z.writestr(f"FrenteSonoro/{rel}", datos)
			if i % 4 == 0:
				faltan[rel] = [len(datos), hashlib.sha256(datos).hexdigest()]
		for i in range(6):                                                  # lo que no hace falta, como en el juego
			z.writestr(f"FrenteSonoro/data/musica/relleno_{i}.ogg", os.urandom(400_000))
		z.writestr("FrenteSonoro/FrenteSonoro.exe", b"programa")
		z.writestr("FrenteSonoro/data/config/opciones.json", "{}")
	return zipr, faltan


def _pedir_local(zipr):
	raw = zipr.read_bytes()
	llamadas = []

	def pedir(a, b):
		llamadas.append((a, b))
		return raw[a:b + 1]
	return pedir, llamadas


def test_baja_solo_lo_que_falta_y_queda_identico(tmp_path):
	zipr, faltan = _paquete(tmp_path)
	pedir, llamadas = _pedir_local(zipr)
	n = dp.bajar(pedir, zipr.stat().st_size, faltan, tmp_path / "pend")
	assert n == len(faltan)
	for rel, (tam, sha) in faltan.items():
		b = (tmp_path / "pend").joinpath(*rel.split("/")).read_bytes()
		assert len(b) == tam and hashlib.sha256(b).hexdigest() == sha
	assert not (tmp_path / "pend" / "config").exists()
	assert sum(b - a + 1 for a, b in llamadas) < zipr.stat().st_size / 4  # mucho menos que el paquete entero


def test_una_huella_que_no_cuadra_no_deja_nada_a_medias(tmp_path):
	zipr, faltan = _paquete(tmp_path)
	rel = next(iter(faltan))
	faltan[rel] = [faltan[rel][0], "0" * 64]
	pedir, _ = _pedir_local(zipr)
	with pytest.raises(dp.SinTrozos):
		dp.bajar(pedir, zipr.stat().st_size, faltan, tmp_path / "pend")


def test_si_el_paquete_no_trae_un_archivo_no_se_hace_a_trozos(tmp_path):
	zipr, faltan = _paquete(tmp_path)
	faltan["data/voces/es/no_existe.ogg"] = [10, "0" * 64]
	pedir, _ = _pedir_local(zipr)
	with pytest.raises(dp.SinTrozos):
		dp.bajar(pedir, zipr.stat().st_size, faltan, tmp_path / "pend")


class _ConTrozos(http.server.SimpleHTTPRequestHandler):
	"""Como GitHub y el servidor del juego: responde 206 a «Range: bytes=a-b»."""

	def log_message(self, *a):
		pass

	def do_GET(self):
		rango = self.headers.get("Range")
		ruta = self.translate_path(self.path)
		if not rango or not os.path.isfile(ruta):
			return super().do_GET()
		a, b = (int(x) for x in rango.split("=")[1].split("-"))
		tam = os.path.getsize(ruta)
		b = min(b, tam - 1)
		with open(ruta, "rb") as f:
			f.seek(a)
			datos = f.read(b - a + 1)
		self.__class__.trozos = getattr(self.__class__, "trozos", 0) + 1
		self.send_response(206)
		self.send_header("Content-Range", f"bytes {a}-{b}/{tam}")
		self.send_header("Content-Length", str(len(datos)))
		self.end_headers()
		self.wfile.write(datos)


class _SinTrozos(http.server.SimpleHTTPRequestHandler):
	def log_message(self, *a):
		pass


def _instalacion(tmp_path, faltan):
	data = tmp_path / "inst" / "data"
	(data / "datos").mkdir(parents=True)
	lista = {"version": "9.9.9", "raiz": True, "archivos": faltan}
	cifrado.escribir_json(data / "datos" / recursos.LISTA, lista)
	return data


def _completar(tmp_path, manejador, monkeypatch):
	zipr, faltan = _paquete(tmp_path)
	manifiesto = {"app": "FrenteSonoro", "version": "9.9.9", "file": zipr.name, "sha256": hashlib.sha256(zipr.read_bytes()).hexdigest(),
				  "size": zipr.stat().st_size}
	(zipr.parent / "version.json").write_text(json.dumps(manifiesto), encoding="utf-8")
	monkeypatch.setattr(act, "verificar_firma", lambda m, claves: None)     # la firma se prueba en las pruebas del actualizador
	srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(manejador, directory=str(zipr.parent)))
	threading.Thread(target=srv.serve_forever, daemon=True).start()
	try:
		data = _instalacion(tmp_path, faltan)
		cfg = act.Configuracion(version_actual="9.9.9", carpeta_app=data.parent, url_manifiesto=f"http://localhost:{srv.server_address[1]}/version.json",
								permitir_desde_codigo=True)
		assert set(recursos.que_falta(data, "9.9.9")) == set(faltan)
		hechos = recursos.completar(cfg, recursos.que_falta(data, "9.9.9"), data=data)
	finally:
		srv.shutdown()
	assert hechos == (len(faltan), 0)
	assert recursos.que_falta(data, "9.9.9") == {}
	assert not (data / "temp" / "actualizacion" / "descarga").exists() or not list((data / "temp" / "actualizacion" / "descarga").iterdir())
	return cfg


def test_completar_con_un_servidor_que_da_trozos_no_baja_el_paquete(tmp_path, monkeypatch):
	enteros = []
	original = act.descargar
	monkeypatch.setattr(act, "descargar", lambda *a, **k: (enteros.append(1), original(*a, **k))[1])
	_ConTrozos.trozos = 0
	_completar(tmp_path, _ConTrozos, monkeypatch)
	assert not enteros and _ConTrozos.trozos >= 2


def test_completar_con_un_servidor_sin_trozos_baja_el_paquete_entero(tmp_path, monkeypatch):
	enteros = []
	original = act.descargar
	monkeypatch.setattr(act, "descargar", lambda *a, **k: (enteros.append(1), original(*a, **k))[1])
	_completar(tmp_path, _SinTrozos, monkeypatch)
	assert enteros == [1]
