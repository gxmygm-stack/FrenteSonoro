"""1.4.11 (issue 17): si la actualización no llega a instalarse, el siguiente intento no vuelve a bajar el paquete
entero, y si la carpeta del juego no se puede escribir se avisa antes de descargar nada."""
import hashlib

import pytest

from juego.servicios import actualizador as act


def _config(tmp_path):
	app = tmp_path / "app"
	app.mkdir()
	(app / "FrenteSonoro.exe").write_bytes(b"exe")
	return act.Configuracion(version_actual="1.0.0", carpeta_app=app, permitir_desde_codigo=True)


def _info(contenido: bytes, archivo="FrenteSonoro-9.9.9.zip"):
	return act.InfoActualizacion("9.9.9", archivo, "https://ejemplo.invalid/x.zip", hashlib.sha256(contenido).hexdigest(), len(contenido))


def _sin_red(*a, **k):
	raise AssertionError("no debía descargar nada")


def test_reutiliza_el_paquete_ya_verificado(tmp_path, monkeypatch):
	cfg = _config(tmp_path)
	datos = b"paquete" * 1000
	info = _info(datos)
	carpeta = cfg.carpeta_trabajo / "descarga"
	carpeta.mkdir(parents=True)
	(carpeta / info.archivo).write_bytes(datos)
	monkeypatch.setattr(act, "_abrir", _sin_red)
	assert act.descargar(cfg, info) == carpeta / info.archivo


def test_un_paquete_estropeado_o_de_otra_version_se_descarta(tmp_path, monkeypatch):
	cfg = _config(tmp_path)
	datos = b"paquete" * 1000
	info = _info(datos)
	carpeta = cfg.carpeta_trabajo / "descarga"
	carpeta.mkdir(parents=True)
	(carpeta / info.archivo).write_bytes(b"x" * len(datos))          # mismo tamaño, otro contenido
	(carpeta / "FrenteSonoro-9.9.8.zip").write_bytes(b"viejo")
	pedido = []

	def abrir(*a, **k):
		pedido.append(True)
		raise act.ErrorRed("sin red en la prueba")
	monkeypatch.setattr(act, "_abrir", abrir)
	with pytest.raises(act.ErrorRed):
		act.descargar(cfg, info)
	assert pedido
	assert not (carpeta / info.archivo).exists()
	assert not (carpeta / "FrenteSonoro-9.9.8.zip").exists()


def test_el_script_conserva_la_descarga_si_no_se_aplica():
	bat = act._PLANTILLA_BAT
	limpiar = bat.split("\n:limpiar\n", 1)[1].split("exit /b 0", 1)[0]
	assert "descarga" not in limpiar
	for etiqueta in (":sana", ":restaurada"):
		bloque = bat.split("\n" + etiqueta, 1)[1].split("goto fin", 1)[0]
		assert "call :borrar_descarga" in bloque, etiqueta
	for etiqueta in (":fallo_respaldo", ":no_se_cierra", ":instalacion_no_valida"):
		bloque = bat.split("\n" + etiqueta, 1)[1].split("goto fin", 1)[0]
		assert "borrar_descarga" not in bloque, etiqueta


def test_tras_extraer_el_zip_sigue_ahi(tmp_path, monkeypatch):
	cfg = _config(tmp_path)
	datos = b"zip"
	info = _info(datos)
	zip_ = cfg.carpeta_trabajo / "descarga" / info.archivo

	def descargar(*a, **k):
		zip_.parent.mkdir(parents=True, exist_ok=True)
		zip_.write_bytes(datos)
		return zip_
	monkeypatch.setattr(act, "descargar", descargar)
	monkeypatch.setattr(act, "extraer_seguro", lambda *a, **k: None)
	monkeypatch.setattr(act, "preparar_sustitucion", lambda *a, **k: tmp_path / "x.bat")
	act.descargar_y_preparar(cfg, info)
	assert zip_.is_file()


def test_avisa_si_la_carpeta_del_juego_no_se_puede_escribir(tmp_path, monkeypatch):
	cfg = _config(tmp_path)
	real = type(cfg.carpeta_app).write_bytes

	def write_bytes(self, *a, **k):
		if self.name.startswith(".prueba_escritura_"):
			raise PermissionError("acceso denegado")
		return real(self, *a, **k)
	monkeypatch.setattr(type(cfg.carpeta_app), "write_bytes", write_bytes)
	monkeypatch.setattr(act, "descargar", _sin_red)
	with pytest.raises(act.ErrorActualizacion, match="escribir"):
		act.descargar_y_preparar(cfg, _info(b"zip"))


def test_con_permiso_de_escritura_no_deja_rastro(tmp_path):
	cfg = _config(tmp_path)
	act.comprobar_escritura(cfg)
	assert not list(cfg.carpeta_app.glob(".prueba_escritura_*"))
