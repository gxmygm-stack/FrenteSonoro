"""1.4.9 (foro): lo que la actualización automática no hacía.

- tyrion-lannister y Erlking oían un «eh» en vez del disparo de la ametralladora: la toma que lo tenía se quitó en la
  1.4.8, pero la actualización nunca borra archivos y el banco de sonidos busca las tomas en la carpeta.
- Def-Leppard no encontraba las campañas nuevas: la actualización no refrescaba campanas, operaciones, mods, música,
  voces ni cabezas.
"""
import zipfile

from juego.nucleo import cifrado, retirados
from juego.servicios import actualizador as act
from juego.servicios import recursos


RETIRADAS = ["sonidos/packs/real_cc0/disparo_browning__3.ogg", "mods/resistencia/packs/real_cc0/molotov_estallido_res__2.ogg"]


def _con_lista(data, rutas):
	cifrado.escribir_json(data / "datos" / "retirados.json", {"retirados": [{"ruta": r, "version": "1.4.8"} for r in rutas]})


def test_se_borran_las_tomas_retiradas_y_nada_mas(tmp_path):
	data = tmp_path / "data"
	(data / "datos").mkdir(parents=True)
	for rel in RETIRADAS:
		p = data.joinpath(*rel.split("/"))
		p.parent.mkdir(parents=True, exist_ok=True)
		p.write_bytes(b"eh")
	_con_lista(data, RETIRADAS + ["../fuera.txt", "config/opciones.json", "C:/Windows/x.dll"])     # rutas que nunca se tocan
	(data / "config").mkdir()
	(data / "config" / "opciones.json").write_text("{}")
	(tmp_path / "fuera.txt").write_text("x")
	vecina = data / "sonidos" / "packs" / "real_cc0" / "disparo_browning__2.ogg"
	vecina.write_bytes(b"disparo")
	propio = data / "mods" / "mi_mod" / "sonido__3.ogg"
	propio.parent.mkdir(parents=True)
	propio.write_bytes(b"mio")
	assert sorted(retirados.limpiar(data)) == sorted(RETIRADAS)
	assert vecina.exists() and propio.exists() and (data / "config" / "opciones.json").exists() and (tmp_path / "fuera.txt").exists()
	assert retirados.limpiar(data) == []                     # la segunda vez no hay nada que borrar


def test_la_lista_de_retirados_tiene_las_voces_y_nada_de_lo_que_trae_el_juego():
	from juego.nucleo import rutas
	rels = dict(retirados.lista())
	assert rels.get("sonidos/packs/real_cc0/disparo_browning__3.ogg") == "1.4.8"
	assert "sonidos/packs/real_cc0/disparo_ptrd__2.ogg" in rels and "mods/resistencia/packs/real_cc0/molotov_estallido_res__2.ogg" in rels
	for rel in rels:
		assert not rutas.data().joinpath(*rel.split("/")).exists(), rel   # nada de lo que trae esta versión


def test_la_actualizacion_refresca_todas_las_carpetas_de_recursos():
	for c in ("datos", "mapas", "misiones", "idiomas", "sonidos", "docs", "campanas", "operaciones", "mods", "musica", "voces", "hrtf"):
		assert c in act.DATA_ACTUALIZABLE, c
	for c in ("config", "logs", "partidas", "repeticiones", "mapas_usuario", "misiones_usuario", "temp"):
		assert c not in act.DATA_ACTUALIZABLE, c


def _instalacion(tmp_path):
	"""Una versión «completa» (la que va en el ZIP) y una instalada a la que el actualizador viejo no copió todo."""
	completa = tmp_path / "completa" / "data"
	for rel, contenido in {"campanas/nueva.fsd": b"campana nueva", "mods/m/datos/a.fsd": b"mod corregido",
						   "voces/es/hola.ogg": b"voz", "musica/menu/tema.ogg": b"musica"}.items():
		p = completa.joinpath(*rel.split("/"))
		p.parent.mkdir(parents=True, exist_ok=True)
		p.write_bytes(contenido)
	instalada = tmp_path / "instalada" / "data"
	(instalada / "datos").mkdir(parents=True)
	(instalada / "voces" / "es").mkdir(parents=True)
	(instalada / "voces" / "es" / "hola.ogg").write_bytes(b"voz")               # esta sí está bien
	(instalada / "mods" / "m" / "datos").mkdir(parents=True)
	(instalada / "mods" / "m" / "datos" / "a.fsd").write_bytes(b"mod viejo")   # vieja, otro tamaño
	(instalada / "mods" / "mio").mkdir()
	(instalada / "mods" / "mio" / "x.fsd").write_bytes(b"del jugador")          # un mod del jugador
	lista = recursos.generar(completa.parent, "9.9.9")     # 1.4.10: rutas desde la carpeta del juego
	cifrado.escribir_json(instalada / "datos" / recursos.LISTA, lista)
	zipr = tmp_path / "FrenteSonoro-9.9.9.zip"
	with zipfile.ZipFile(zipr, "w") as z:
		for p in completa.rglob("*"):
			if p.is_file():
				z.write(p, "FrenteSonoro/data/" + p.relative_to(completa).as_posix())
		z.writestr("FrenteSonoro/data/config/opciones.json", "{}")              # nunca se copia
	return completa, instalada, zipr


def test_detecta_lo_que_no_copio_la_actualizacion(tmp_path):
	_completa, instalada, _zip = _instalacion(tmp_path)
	faltan = recursos.que_falta(instalada, "9.9.9")
	assert set(faltan) == {"data/campanas/nueva.fsd", "data/mods/m/datos/a.fsd", "data/musica/menu/tema.ogg"}
	# el mismo tamaño no basta: un archivo cambiado que mide lo mismo también se detecta
	(instalada / "voces" / "es" / "hola.ogg").write_bytes(b"VOZ")
	assert "data/voces/es/hola.ogg" in recursos.que_falta(instalada, "9.9.9")
	(instalada / "voces" / "es" / "hola.ogg").write_bytes(b"voz")
	assert recursos.que_falta(instalada, "9.9.8") == {}                   # la lista es de otra versión: no se mira


def test_completa_solo_lo_que_falta_sin_tocar_lo_del_jugador(tmp_path):
	_completa, instalada, zipr = _instalacion(tmp_path)
	faltan = recursos.que_falta(instalada, "9.9.9")
	n = recursos.extraer(zipr, faltan, instalada.joinpath(*recursos.PENDIENTES))
	assert n == 3
	hechos, quedan = recursos.aplicar_pendientes(instalada)
	assert (hechos, quedan) == (3, 0)
	assert (instalada / "campanas" / "nueva.fsd").read_bytes() == b"campana nueva"
	assert (instalada / "mods" / "m" / "datos" / "a.fsd").read_bytes() == b"mod corregido"
	assert (instalada / "mods" / "mio" / "x.fsd").read_bytes() == b"del jugador"
	assert not (instalada / "config").exists()
	assert not instalada.joinpath(*recursos.PENDIENTES).exists()
	assert recursos.que_falta(instalada, "9.9.9") == {}


def test_un_zip_con_rutas_peligrosas_se_rechaza(tmp_path):
	import pytest
	zipr = tmp_path / "malo.zip"
	with zipfile.ZipFile(zipr, "w") as z:
		z.writestr("FrenteSonoro/data/mods/../../fuera.txt", "x")
	with pytest.raises(act.ErrorPaquete):
		recursos.extraer(zipr, {"fuera.txt": [1, "0" * 64]}, tmp_path / "pend")
	assert not (tmp_path / "fuera.txt").exists()


def test_desde_el_codigo_fuente_no_se_comprueba_nada():
	assert recursos.que_falta() == {}                                    # sin lista de recursos en el repositorio
