"""Red: protocolo seguro y una partida real con servidor y cliente por TCP."""
import socket
import time

import pytest

from juego.red import protocolo
from juego.red.fuente import FuenteRemota
from juego.red.servidor import Servidor
from juego.simulacion.entidades import Entrada


def test_protocolo_rechaza_basura():
	with pytest.raises(protocolo.ErrorProtocolo):
		protocolo.decodificar(b"no es json")
	with pytest.raises(protocolo.ErrorProtocolo):
		protocolo.decodificar(b"[1,2]")
	with pytest.raises(protocolo.ErrorProtocolo):
		protocolo.decodificar(b"x" * (protocolo.MAX_LINEA + 1))


def test_entrada_desde_dict_limita():
	e = Entrada.desde_dict({"adelante": 99, "giro_delta": 1e9, "acciones": ["x" * 100] * 50, "disparo": 1})
	assert e.adelante == 1.0 and e.giro_delta == 180 and len(e.acciones) == 12 and len(e.acciones[0]) == 40


def test_servidor_y_cliente():
	s = Servidor(["campo_instruccion"], "conquista", 0, 2, 50, "facil", host="127.0.0.1")
	s.arrancar(30)
	try:
		c = FuenteRemota("127.0.0.1", s.puerto, "Probador", "1.0.0")
		time.sleep(7)
		c.enviar(Entrada(acciones=["aparecer:base:asalto"]))
		c.actualizar(0.05)
		time.sleep(1.0)
		assert c.estado["yo"]["vivo"]
		x = socket.create_connection(("127.0.0.1", s.puerto))
		x.sendall(b"basura\n")
		time.sleep(0.3)
		x.close()
		assert any(k.vivo for k in s.clientes)
		c.cerrar()
	finally:
		s.cerrar()
