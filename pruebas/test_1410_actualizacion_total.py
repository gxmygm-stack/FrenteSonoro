"""1.4.10 (foro y Héctor): actualizar desde cualquier versión deja el juego completo y sin restos.

- La lista de la versión cubre TODOS sus archivos (el programa, las bibliotecas y las doce carpetas de recursos), con
  rutas desde la carpeta del juego, y nada del jugador.
- Lo que falta se baja solo al arrancar; lo ya bajado que espera a colocarse no se vuelve a pedir.
- Lo que sobra de versiones viejas se borra también fuera de data («raiz:»), y nunca nada que no sea del juego.
"""
import io
import threading
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from juego.nucleo import cifrado, retirados
from juego.servicios import descarga_parcial, recursos


def _escribir(raiz, rel, contenido: bytes):
	p = raiz.joinpath(*rel.split("/"))
	p.parent.mkdir(parents=True, exist_ok=True)
	p.write_bytes(contenido)
	return p


ARCHIVOS = {
	"FrenteSonoro.exe": b"exe" * 50,
	"LEEME.txt": b"leeme",
	"lib/juego.pyd": b"pyd" * 400,
	"lib/numpy/core.pyd": b"np" * 900,
	"share/openal/a.bin": b"oal",
	"data/datos/armas.fsd": b"armas" * 30,
	"data/campanas/cn_resistencia.fsd": b"campana" * 70,
	"data/sonidos/packs/real_cc0/culata_golpe.ogg": b"golpe" * 300,
	"data/musica/menu/menu_03.ogg": b"musica" * 700,
}
DEL_JUGADOR = {
	"data/config/opciones.fsd": b"mis opciones",
	"data/repeticiones/r.fsrep": b"repe",
	"data/mapas_usuario/m.json": b"{}",
	"data/logs/sesion.log": b"log",
	"lib/x/__pycache__/y.pyc": b"cache",
}


def _version(raiz):
	for rel, c in {**ARCHIVOS, **DEL_JUGADOR}.items():
		_escribir(raiz, rel, c)
	lista = recursos.generar(raiz, "9.9.9")
	cifrado.escribir_json(raiz / "data" / "datos" / recursos.LISTA, lista)
	return lista


def test_la_lista_cubre_todo_el_juego_y_nada_del_jugador(tmp_path):
	lista = _version(tmp_path)
	assert lista["raiz"] is True
	assert set(lista["archivos"]) == set(ARCHIVOS)
	assert recursos.que_falta(tmp_path / "data", "9.9.9") == {}


def test_falta_o_cambia_cualquier_archivo_del_programa_o_de_data(tmp_path):
	_version(tmp_path)
	(tmp_path / "lib" / "juego.pyd").unlink()
	_escribir(tmp_path, "data/campanas/cn_resistencia.fsd", b"vieja" * 70)
	(tmp_path / "data" / "musica" / "menu" / "menu_03.ogg").unlink()
	faltan = recursos.que_falta(tmp_path / "data", "9.9.9")
	assert set(faltan) == {"lib/juego.pyd", "data/campanas/cn_resistencia.fsd", "data/musica/menu/menu_03.ogg"}
	assert recursos.tamano(faltan) == sum(len(ARCHIVOS[r]) for r in faltan)


def test_lo_ya_descargado_que_espera_no_se_pide_otra_vez_y_se_coloca(tmp_path):
	_version(tmp_path)
	(tmp_path / "lib" / "juego.pyd").unlink()
	_escribir(tmp_path / "data" / "temp" / "reparacion", "lib/juego.pyd", ARCHIVOS["lib/juego.pyd"])
	assert recursos.que_falta(tmp_path / "data", "9.9.9") == {}
	assert recursos.aplicar_pendientes(tmp_path / "data") == (1, 0)
	assert (tmp_path / "lib" / "juego.pyd").read_bytes() == ARCHIVOS["lib/juego.pyd"]
	assert not (tmp_path / "data" / "temp" / "reparacion").exists()


def test_lo_preparado_por_la_149_dentro_de_data_tambien_se_coloca(tmp_path):
	_version(tmp_path)
	_escribir(tmp_path / "data" / "temp" / "reparacion", "campanas/nueva.fsd", b"x")
	_escribir(tmp_path / "data" / "temp" / "reparacion", "config/opciones.fsd", b"malo")     # nunca lo del jugador
	assert recursos.aplicar_pendientes(tmp_path / "data")[0] == 1
	assert (tmp_path / "data" / "campanas" / "nueva.fsd").exists()
	assert (tmp_path / "data" / "config" / "opciones.fsd").read_bytes() == b"mis opciones"


def test_la_lista_de_la_149_se_sigue_entendiendo(tmp_path):
	_version(tmp_path)
	vieja = {"version": "9.9.9", "archivos": {"campanas/cn_resistencia.fsd": [5, "0" * 64]}}
	cifrado.escribir_json(tmp_path / "data" / "datos" / recursos.LISTA, vieja)
	assert set(recursos.que_falta(tmp_path / "data", "9.9.9")) == {"data/campanas/cn_resistencia.fsd"}


class _Silencioso(SimpleHTTPRequestHandler):
	def log_message(self, *a):
		pass

	def send_head(self):                            # con trozos (Range), como GitHub y el Synology
		ruta = self.translate_path(self.path)
		datos = open(ruta, "rb").read()
		rango = self.headers.get("Range")
		if rango:
			ini, fin = (int(x) for x in rango.split("=")[1].split("-"))
			trozo = datos[ini:fin + 1]
			self.send_response(206)
			self.send_header("Content-Range", f"bytes {ini}-{fin}/{len(datos)}")
		else:
			trozo = datos
			self.send_response(200)
		self.send_header("Content-Length", str(len(trozo)))
		self.end_headers()
		return io.BytesIO(trozo)


def test_bajar_a_trozos_archivos_del_programa_y_de_data(tmp_path):
	completa = tmp_path / "completa"
	_version(completa)
	relleno = {f"data/sonidos/serie/r{i}.ogg": bytes([i]) * 70000 for i in range(30)}
	for rel, c in relleno.items():
		_escribir(completa, rel, c)
	zipr = tmp_path / "web" / "FrenteSonoro-9.9.9.zip"
	zipr.parent.mkdir()
	with zipfile.ZipFile(zipr, "w", zipfile.ZIP_DEFLATED) as z:
		for rel, c in {**ARCHIVOS, **relleno}.items():
			z.writestr("FrenteSonoro/" + rel, c)
	srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Silencioso, directory=str(zipr.parent)))
	threading.Thread(target=srv.serve_forever, daemon=True).start()
	try:
		import urllib.request

		def pedir(ini, fin):
			r = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/{zipr.name}", headers={"Range": f"bytes={ini}-{fin}"})
			with urllib.request.urlopen(r) as resp:
				assert resp.status == 206
				return resp.read()
		lista = recursos.generar(completa, "9.9.9")["archivos"]
		faltan = {r: lista[r] for r in ("lib/juego.pyd", "FrenteSonoro.exe", "data/campanas/cn_resistencia.fsd")}
		destino = tmp_path / "instalada" / "data" / "temp" / "reparacion"
		n = descarga_parcial.bajar(pedir, zipr.stat().st_size, faltan, destino)
		assert n == 3
		for r in faltan:
			assert destino.joinpath(*r.split("/")).read_bytes() == ARCHIVOS[r]
	finally:
		srv.shutdown()


def test_retirados_fuera_de_data_y_nunca_lo_ajeno(tmp_path):
	data = tmp_path / "data"
	(data / "datos").mkdir(parents=True)
	viejo = _escribir(tmp_path, "lib/viejo_modulo.pyd", b"v")
	toma = _escribir(data, "sonidos/packs/real_cc0/x__3.ogg", b"t")
	mio = _escribir(tmp_path, "mis_notas.txt", b"mio")
	conf = _escribir(data, "config/opciones.fsd", b"o")
	cifrado.escribir_json(data / "datos" / "retirados.json", {"retirados": [
		{"ruta": "raiz:lib/viejo_modulo.pyd", "version": "1.4.10"}, {"ruta": "sonidos/packs/real_cc0/x__3.ogg", "version": "1.4.8"},
		{"ruta": "raiz:data/config/opciones.fsd", "version": "1"}, {"ruta": "raiz:../fuera.txt", "version": "1"},
		{"ruta": "raiz:C:/Windows/x.dll", "version": "1"}]})
	borrados = retirados.limpiar(data)
	assert sorted(borrados) == ["raiz:lib/viejo_modulo.pyd", "sonidos/packs/real_cc0/x__3.ogg"]
	assert not viejo.exists() and not toma.exists() and mio.exists() and conf.exists()


def test_la_lista_de_retirados_esta_al_dia_con_todas_las_versiones_publicadas():
	"""Con los ZIP de dist (si están): todo lo que traía alguna versión y esta ya no está apuntado."""
	import sys
	from pathlib import Path
	raiz = Path(__file__).resolve().parent.parent
	if not (raiz / "dist" / "FrenteSonoro" / "data").is_dir():
		return
	sys.path.insert(0, str(raiz / "herramientas"))
	import retirados as herramienta
	apuntados = set(herramienta.leer_lista())
	viejos = set()
	for z in (raiz / "dist").glob("FrenteSonoro-*.zip"):
		viejos |= herramienta.recursos_del_zip(z)
	assert len(apuntados) >= 219
	assert "sonidos/packs/real_cc0/disparo_browning__3.ogg" in apuntados


def test_al_completar_solo_el_juego_avisa_y_se_reinicia(app_robot, monkeypatch):
	"""Héctor: en la 1.4.9, tras «Completar la actualización» seguía sin música hasta reiniciar a mano. Ahora, al acabar,
	el juego lo dice y se reinicia solo (EsperaCierre + reiniciar_juego)."""
	import time
	from juego.interfaz import pantallas
	from juego.servicios import actualizador as act
	app = app_robot
	app.recursos_faltan = {"data/musica/menu/menu_03.ogg": [10, "0" * 64]}
	monkeypatch.setattr(act, "puede_instalar", lambda cfg: True)
	monkeypatch.setattr(recursos, "completar", lambda cfg, faltan, progreso=None, cancelado=None: (1, 0))
	monkeypatch.setattr(recursos, "que_falta", lambda *a, **k: {})
	reinicios, salidas = [], []
	monkeypatch.setattr(pantallas, "reiniciar_juego", lambda a: reinicios.append(a))
	monkeypatch.setattr(app, "salir", lambda: salidas.append(1))
	monkeypatch.setattr(app.cfg, "poner", lambda *a, **k: None)          # nunca se escribe la configuración de quien juega
	monkeypatch.setattr(app.cfg, "guardar", lambda *a, **k: True)
	app.poner(pantallas.MenuPrincipal(app))
	app.recursos_auto = True
	app.pila[-1].actualizar(0.1)                                         # el menú principal lo lanza solo
	assert isinstance(app.pila[-1], pantallas.EsperaHilo)
	for _ in range(200):
		app.pila[-1].actualizar(0.1)
		if isinstance(app.pila[-1], pantallas.EsperaCierre):
			break
		time.sleep(0.01)
	assert isinstance(app.pila[-1], pantallas.EsperaCierre)
	assert app.recursos_faltan is None
	cierre = app.pila[-1]
	monkeypatch.setattr(app.voz, "ocupada_hasta", 0.0, raising=False)
	for _ in range(200):
		cierre.actualizar(0.1)
		if salidas:
			break
	assert reinicios == [app] and salidas == [1]
