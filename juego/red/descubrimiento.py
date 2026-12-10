"""Encontrar servidores: en la red local por difusión UDP y en un listado público opcional.

Red local: el cliente manda a la dirección de difusión (y a este mismo equipo) un datagrama JSON
{"tipo": "buscar", "juego": "frente_sonoro", "protocolo": 1}; cada servidor responde directamente a quien preguntó con
su ficha (nombre, modo, mapa, jugadores, máximo, reglas, principiantes, chat de voz, puerto, versión). El ping es el
tiempo de ida y vuelta de esa respuesta. La difusión no cruza routers: fuera de la red local hace falta el listado.

Listado público: un servicio HTTP muy sencillo que cualquiera puede montar con ``servidor.bat --listado`` (o
``FrenteSonoroServidor.exe --listado``). Los servidores que se anuncian (``--publicar URL``) mandan su ficha cada
minuto con POST a <URL>/anunciar; las que no se renuevan en tres minutos caducan. Los jugadores piden GET
<URL>/servidores. También vale un JSON estático con la misma forma ({"servidores": [...]}) alojado en cualquier web.
La dirección del listado va en data/datos/red.json (vacía por defecto) o en Opciones, Red y comunidad.
"""
from __future__ import annotations

import json
import socket
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ..nucleo import cifrado, registro, rutas
from . import protocolo

log = registro.log("descubrimiento")
JUEGO = "frente_sonoro"
MAX_DATAGRAMA = 4096
CADUCIDAD_S = 180.0
CAMPOS = ("nombre", "modo", "mapa", "jugadores", "max", "reglas", "resumen_reglas", "principiantes", "chat_voz", "puerto", "version", "a_ciegas",
		  "cooperativo", "espectadores", "guerra", "host")


def config_red() -> dict:
	try:
		d = cifrado.leer_json(rutas.datos() / "red.json")
		return d if isinstance(d, dict) else {}
	except (OSError, ValueError):
		return {}


def puerto_descubrimiento() -> int:
	return int(config_red().get("puerto_descubrimiento", 27961))


def url_listado(cfg=None) -> str:
	propia = cfg.obtener("red.listado", "") if cfg is not None else ""
	return (propia or config_red().get("listado", "") or "").strip()


def limpiar_ficha(d: dict) -> dict:
	"""Solo los campos conocidos, con tipos y tamaños sanos (lo que llega de la red nunca se usa tal cual)."""
	out = {}
	for k in CAMPOS:
		if k not in d:
			continue
		v = d[k]
		if isinstance(v, bool) or isinstance(v, (int, float)) and k in ("jugadores", "max", "puerto", "espectadores"):
			out[k] = v if isinstance(v, bool) else int(max(0, min(65535, v)))
		elif isinstance(v, str):
			out[k] = protocolo.texto_seguro(v, 160)
	return out


def _sin_reset(s: socket.socket) -> None:
	"""En Windows, un datagrama a un puerto cerrado hace fallar el siguiente recvfrom (WSAECONNRESET): se desactiva."""
	if hasattr(socket, "SIO_UDP_CONNRESET"):
		try:
			s.ioctl(socket.SIO_UDP_CONNRESET, False)
		except OSError:
			pass


# ====================================================================== lado del servidor
class Respondedor:
	"""Contesta a las búsquedas de la red local. ``ficha()`` da la ficha actual del servidor."""

	def __init__(self, ficha, puerto: int | None = None, host: str = "0.0.0.0"):
		self.ficha = ficha
		self.puerto = puerto_descubrimiento() if puerto is None else puerto
		self.parar = threading.Event()
		self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
		self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
		try:
			self.sock.bind((host, self.puerto))
		except OSError:
			log.warning("No se puede escuchar búsquedas en el puerto UDP %d (¿otro servidor en este equipo?)", self.puerto)
			self.sock.close()
			self.sock = None
			return
		self.puerto = self.sock.getsockname()[1]
		_sin_reset(self.sock)
		self.sock.settimeout(0.5)
		threading.Thread(target=self._bucle, name="descubrimiento", daemon=True).start()

	def _bucle(self) -> None:
		while not self.parar.is_set() and self.sock is not None:
			try:
				datos, dire = self.sock.recvfrom(MAX_DATAGRAMA)
			except (socket.timeout, ConnectionResetError):
				continue
			except OSError:
				break
			try:
				m = json.loads(datos.decode("utf-8"))
				if not isinstance(m, dict) or m.get("tipo") != "buscar" or m.get("juego") != JUEGO:
					continue
				r = dict(self.ficha(), tipo="servidor", juego=JUEGO, eco=m.get("eco"))
				self.sock.sendto(json.dumps(r, ensure_ascii=False).encode("utf-8")[:MAX_DATAGRAMA], dire)
			except (ValueError, UnicodeDecodeError, OSError):
				continue

	def cerrar(self) -> None:
		self.parar.set()
		if self.sock is not None:
			try:
				self.sock.close()
			except OSError:
				pass


class Anunciador:
	"""Manda la ficha del servidor al listado público cada minuto."""

	def __init__(self, url: str, ficha):
		self.url = url.rstrip("/")
		self.ficha = ficha
		self.parar = threading.Event()
		threading.Thread(target=self._bucle, name="anunciar", daemon=True).start()

	def _bucle(self) -> None:
		while not self.parar.is_set():
			try:
				datos = json.dumps(self.ficha()).encode("utf-8")
				req = urllib.request.Request(self.url + "/anunciar", data=datos, headers={"Content-Type": "application/json"}, method="POST")
				urllib.request.urlopen(req, timeout=8).read(1024)
			except (urllib.error.URLError, OSError, ValueError):
				log.info("No se pudo anunciar el servidor en %s", self.url)
			self.parar.wait(60)

	def cerrar(self) -> None:
		self.parar.set()


# ====================================================================== lado del cliente
def buscar_lan(segundos: float = 1.2, puerto: int | None = None, extra: list[str] | None = None) -> list[dict]:
	"""Fichas de los servidores de la red local, con «host» y «ping» (ms)."""
	puerto = puerto_descubrimiento() if puerto is None else puerto
	s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
	_sin_reset(s)
	s.settimeout(0.1)
	eco = str(time.monotonic())
	msg = json.dumps({"tipo": "buscar", "juego": JUEGO, "protocolo": protocolo.PROTOCOLO, "eco": eco}).encode("utf-8")
	t0 = time.monotonic()
	for dest in ["255.255.255.255", "127.0.0.1"] + list(extra or []):
		try:
			s.sendto(msg, (dest, puerto))
		except OSError:
			log.debug("No se pudo preguntar a %s", dest, exc_info=True)
	vistos = {}
	while time.monotonic() - t0 < segundos:
		try:
			datos, dire = s.recvfrom(MAX_DATAGRAMA)
		except (socket.timeout, ConnectionResetError):
			continue
		except OSError:
			break
		try:
			m = json.loads(datos.decode("utf-8"))
		except (ValueError, UnicodeDecodeError):
			continue
		if not isinstance(m, dict) or m.get("juego") != JUEGO or m.get("tipo") != "servidor":
			continue
		f = limpiar_ficha(m)
		f["host"] = dire[0]
		f["ping"] = int((time.monotonic() - t0) * 1000)
		f["origen"] = "lan"
		clave = (f["host"] if f["host"] != "127.0.0.1" else "local", f.get("puerto"))
		if clave not in vistos:
			vistos[clave] = f
	s.close()
	return list(vistos.values())


def ping_tcp(host: str, puerto: int, tiempo: float = 1.5) -> int | None:
	t0 = time.monotonic()
	try:
		with socket.create_connection((host, int(puerto)), timeout=tiempo):
			return int((time.monotonic() - t0) * 1000)
	except OSError:
		return None


def buscar_listado(url: str, tiempo: float = 6.0, medir_ping: bool = True) -> list[dict]:
	"""Fichas del listado público (o de un JSON estático con la misma forma)."""
	if not url:
		return []
	destino = url if url.lower().endswith(".json") else url.rstrip("/") + "/servidores"
	if not destino.lower().startswith(("http://", "https://")):
		return []
	for intento in range(5):
		try:
			with urllib.request.urlopen(destino, timeout=tiempo) as r:
				d = json.loads(r.read(512 * 1024).decode("utf-8"))
			break
		except (ConnectionResetError, ConnectionAbortedError, urllib.error.URLError) as e:
			cortada = isinstance(e, (ConnectionResetError, ConnectionAbortedError)) or isinstance(getattr(e, "reason", None), (ConnectionResetError, ConnectionAbortedError))
			if intento == 4 or not cortada:
				raise
			time.sleep(0.2)                          # conexión cortada a medias: se vuelve a pedir
	out = []
	for x in (d.get("servidores", []) if isinstance(d, dict) else [])[:500]:
		if isinstance(x, dict) and x.get("host"):
			f = limpiar_ficha(x)
			f["origen"] = "listado"
			out.append(f)
	if medir_ping:
		hilos = []
		for f in out[:60]:
			def medir(f=f):
				f["ping"] = ping_tcp(f["host"], f.get("puerto", protocolo.PUERTO))
			h = threading.Thread(target=medir, daemon=True)
			h.start()
			hilos.append(h)
		for h in hilos:
			h.join(3.0)
	return out


# ====================================================================== el listado público
class Listado:
	"""Servicio HTTP del listado público. GET /servidores, POST /anunciar. Sin cuentas ni datos personales: guarda en
	memoria la ficha de cada servidor (con la IP desde la que se anuncia) y la olvida a los tres minutos."""

	def __init__(self, puerto: int = 27970, host: str = "0.0.0.0", maximo: int = 500):
		self.fichas: dict[tuple, dict] = {}
		self.maximo = maximo
		self._candado = threading.Lock()
		listado = self

		class Manejador(BaseHTTPRequestHandler):
			server_version = "FrenteSonoroListado/1"

			def log_message(self, fmt, *args):
				log.debug("%s " + fmt, self.client_address[0], *args)

			def _json(self, codigo: int, datos: dict) -> None:
				cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
				self.send_response(codigo)
				self.send_header("Content-Type", "application/json; charset=utf-8")
				self.send_header("Content-Length", str(len(cuerpo)))
				self.send_header("Access-Control-Allow-Origin", "*")
				self.end_headers()
				self.wfile.write(cuerpo)

			def do_GET(self):
				if self.path.split("?")[0].rstrip("/") in ("/servidores", ""):
					self._json(200, {"servidores": listado.lista()})
				else:
					self._json(404, {"error": "no existe"})

			def do_POST(self):
				if self.path.rstrip("/") != "/anunciar":
					self._json(404, {"error": "no existe"})
					return
				try:
					n = min(int(self.headers.get("Content-Length", "0")), 8192)
					d = json.loads(self.rfile.read(n).decode("utf-8"))
					if not isinstance(d, dict):
						raise ValueError
				except (ValueError, UnicodeDecodeError):
					self._json(400, {"error": "ficha no válida"})
					return
				listado.anunciar(self.client_address[0], d)
				self._json(200, {"ok": True})

		self.http = ThreadingHTTPServer((host, puerto), Manejador)
		self.puerto = self.http.server_address[1]

	def anunciar(self, ip: str, d: dict) -> None:
		f = limpiar_ficha(d)
		f["host"] = ip
		with self._candado:
			self.fichas[(ip, f.get("puerto", protocolo.PUERTO))] = dict(f, _t=time.monotonic())
			if len(self.fichas) > self.maximo:
				viejo = min(self.fichas, key=lambda k: self.fichas[k]["_t"])
				del self.fichas[viejo]

	def lista(self) -> list[dict]:
		ahora = time.monotonic()
		with self._candado:
			for k in [k for k, f in self.fichas.items() if ahora - f["_t"] > CADUCIDAD_S]:
				del self.fichas[k]
			return [{k: v for k, v in f.items() if k != "_t"} for f in self.fichas.values()]

	def servir(self) -> threading.Thread:
		h = threading.Thread(target=self.http.serve_forever, name="listado", daemon=True)
		h.start()
		return h

	def cerrar(self) -> None:
		self.http.shutdown()
		self.http.server_close()
