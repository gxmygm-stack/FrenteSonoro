"""De dónde saca la pantalla de juego lo que pasa: de una simulación local o de un servidor.

Las dos fuentes ofrecen lo mismo (instantánea, eventos, enviar entrada, chat), así que la pantalla de juego no sabe ni
necesita saber si juega sola o en red.
"""
from __future__ import annotations

import socket
import threading
import time
from collections import deque

from ..nucleo import registro
from ..nucleo.i18n import tr
from ..simulacion.entidades import Entrada
from ..simulacion.simulacion import PASO
from . import instantanea, protocolo

log = registro.log("red")


def _mezclar(acum: Entrada, e: Entrada) -> None:
	"""Los ejes se sustituyen por los últimos; los giros y las acciones se suman hasta que se mandan."""
	acum.adelante, acum.lateral, acum.giro, acum.cabeceo = e.adelante, e.lateral, e.giro, e.cabeceo
	acum.disparo, acum.correr = e.disparo, e.correr
	acum.giro_delta += e.giro_delta
	acum.cabeceo_delta += e.cabeceo_delta
	acum.acciones.extend(e.acciones)


class FuenteLocal:
	en_red = False

	def __init__(self, sim, jugador_id: int, ficha_mapa: dict):
		self.sim = sim
		self.mapa = sim.mapa
		self.ficha_mapa = ficha_mapa
		self.jugador_id = jugador_id
		self.pausada = False
		self._acc = 0.0
		self._entrada = Entrada()
		self._eventos: deque = deque()
		self.estado = instantanea.construir(sim, jugador_id)
		self.conectado = True
		self.mensaje_estado = ""
		self.velocidad = 1.0                  # velocidad del juego (solo sin conexión)
		self.oyentes: list = []               # funciones(eventos crudos) tras cada paso: estadísticas, repetición
		self.info: dict = {}

	def enviar(self, e: Entrada) -> None:
		_mezclar(self._entrada, e)

	def chat(self, texto: str, equipo: bool) -> None:
		s = self.sim.soldados.get(self.jugador_id)
		if s is not None:
			self.sim.chat(s, texto, equipo)

	def actualizar(self, dt: float) -> None:
		if self.pausada:
			return
		self._acc = min(self._acc + dt * self.velocidad, PASO * 6)
		pasos = 0
		while self._acc >= PASO:
			self._acc -= PASO
			self.sim.entrada(self.jugador_id, self._entrada)
			self._entrada = Entrada(acciones=[])
			e0 = self._entrada
			e0.giro_delta = e0.cabeceo_delta = 0.0
			self.sim.paso(PASO)
			crudos = self.sim.sacar_eventos()
			for f in self.oyentes:
				try:
					f(crudos)
				except Exception:
					log.exception("Fallo en un oyente de la partida")
			self._eventos.extend(instantanea.filtrar_eventos(self.sim, crudos, self.jugador_id))
			pasos += 1
		if pasos:
			self.estado = instantanea.construir(self.sim, self.jugador_id)

	def eventos(self) -> list[dict]:
		out = list(self._eventos)
		self._eventos.clear()
		return out

	def marcador(self) -> dict:
		return self.sim.resumen_marcador()

	def cerrar(self) -> None:
		pass


class FuenteRemota:
	"""Cliente de un servidor dedicado: manda intenciones, recibe instantáneas y eventos."""
	en_red = True

	def __init__(self, host: str, puerto: int, nombre: str, version: str, equipo: str = "", tiempo: float = 6.0, clan: str = "", espectador: bool = False,
				 escuadra: int | None = None):
		self.host, self.puerto, self.nombre, self.version = host, int(puerto), nombre, version
		self.clan, self.es_espectador, self.escuadra_pedida = clan, bool(espectador), escuadra
		self.al_voz = None                    # función(mensaje) para los paquetes de voz (desde el hilo de red)
		self.voz_recibida: deque = deque(maxlen=400)
		self.estado: dict = {"yo": None}
		self._eventos: deque = deque()
		self._entrada = Entrada()
		self._candado = threading.Lock()
		self.sock: socket.socket | None = None
		self.conectado = False
		self.cerrada = False
		self.token = ""
		self.mensaje_estado = ""
		self._marcador: dict = {}
		self._t_envio = 0.0
		self.pausada = False
		for intento in range(3):
			try:
				bienvenida = self._conectar(equipo, tiempo)
				break
			except (ConnectionResetError, ConnectionAbortedError):
				if intento == 2:
					raise
				time.sleep(0.3)                  # conexión cortada en el saludo: se intenta otra vez
		self.jugador_id = bienvenida["id"]
		self.ficha_mapa = bienvenida["ficha_mapa"]
		self.info = bienvenida
		from ..mundo import catalogo
		self.mapa = catalogo.construir(self.ficha_mapa)
		self._crateres(bienvenida.get("crateres"))
		self._hilo = threading.Thread(target=self._leer, name="cliente-red", daemon=True)
		self._hilo.start()

	# 1.4.8: los cráteres de las bombas y los obuses cambian el relieve; el mapa del cliente se hunde igual que el del
	# servidor (mismos números, mismo identificador: si el servidor está en este mismo programa y comparte el mapa, no se
	# hunde dos veces).
	def _crateres(self, lista) -> None:
		if isinstance(lista, list):
			try:
				self.mapa.sincronizar_crateres(lista)
			except Exception:
				log.exception("No se pudieron poner los cráteres")

	def _crater(self, e: dict) -> None:
		try:
			p = e.get("pos") or []
			self.mapa.añadir_crater(float(p[0]), float(p[1]), float(e["radio"]), float(e["profundidad"]), str(e.get("id") or ""))
		except (TypeError, ValueError, KeyError, IndexError):
			log.warning("Evento de cráter mal formado")

	def _conectar(self, equipo: str, tiempo: float) -> dict:
		s = socket.create_connection((self.host, self.puerto), timeout=tiempo)
		s.settimeout(tiempo)
		s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
		hola = {"tipo": "hola", "protocolo": protocolo.PROTOCOLO, "juego": self.version, "nombre": self.nombre, "equipo": equipo, "token": self.token,
				"clan": getattr(self, "clan", ""), "espectador": getattr(self, "es_espectador", False)}
		if getattr(self, "escuadra_pedida", None):
			hola["escuadra"] = int(self.escuadra_pedida)
		s.sendall(protocolo.codificar(hola))
		lector = protocolo.Lector(s)
		m = lector.leer()
		if m is None:
			raise ConnectionError(tr("El servidor ha cerrado la conexión."))
		if m["tipo"] == "rechazo":
			raise ConnectionError(str(m.get("motivo", tr("El servidor no te deja entrar."))))
		if m["tipo"] != "bienvenida" or not isinstance(m.get("id"), int):
			raise ConnectionError(tr("Respuesta del servidor no válida."))
		s.settimeout(None)
		self.sock = s
		self._lector = lector
		self.token = str(m.get("token", ""))
		self.conectado = True
		return m

	def _leer(self) -> None:
		while not self.cerrada:
			try:
				m = self._lector.leer()
				if m is None:
					raise ConnectionError("cerrada")
				t = m["tipo"]
				if t == "estado" and isinstance(m.get("e"), dict):
					self.estado = m["e"]
				elif t == "eventos" and isinstance(m.get("l"), list):
					for x in m["l"]:
						if isinstance(x, dict) and x.get("tipo") == "crater":
							self._crater(x)
					with self._candado:
						self._eventos.extend(x for x in m["l"] if isinstance(x, dict) and isinstance(x.get("tipo"), str))
				elif t == "marcador" and isinstance(m.get("m"), dict):
					self._marcador = m["m"]
				elif t == "aviso":
					with self._candado:
						self._eventos.append({"tipo": "servidor", "texto": protocolo.texto_seguro(m.get("texto"), 400)})
				elif t == "voz":
					if self.al_voz is not None:
						self.al_voz(m)
					else:
						self.voz_recibida.append(m)
				elif t == "com" and isinstance(m.get("e"), dict) and isinstance(m["e"].get("tipo"), str):
					e = dict(m["e"])
					e["tipo"] = "com_" + protocolo.texto_seguro(e["tipo"], 40)
					with self._candado:
						self._eventos.append(e)
				elif t == "bienvenida" and isinstance(m.get("id"), int):
					# Partida nueva en el servidor (otro mapa): se vuelve a construir el mapa y lo dice la partida.
					self.jugador_id = m["id"]
					self.info = m
					self.ficha_mapa = m.get("ficha_mapa", self.ficha_mapa)
					try:
						from ..mundo import catalogo
						self.mapa = catalogo.construir(self.ficha_mapa)     # el mismo que reconstruye la partida (en caché)
						self._crateres(m.get("crateres"))
					except Exception:
						log.exception("No se pudo preparar el mapa nuevo")
					with self._candado:
						self._eventos.append({"tipo": "com_partida_nueva", "mapa": self.ficha_mapa.get("nombre", "")})
				elif t == "rechazo":
					with self._candado:
						self._eventos.append({"tipo": "servidor", "texto": protocolo.texto_seguro(m.get("motivo"), 400)})
			except (OSError, ConnectionError, protocolo.ErrorProtocolo) as e:
				if self.cerrada:
					return
				log.warning("Conexión perdida: %s", e)
				self.conectado = False
				with self._candado:
					self._eventos.append({"tipo": "red", "estado": "perdida"})
				if not self._reconectar():
					with self._candado:
						self._eventos.append({"tipo": "red", "estado": "fin"})
					return
				with self._candado:
					self._eventos.append({"tipo": "red", "estado": "recuperada"})

	def _reconectar(self) -> bool:
		for intento in range(6):
			if self.cerrada:
				return False
			time.sleep(2.5)
			try:
				m = self._conectar("", 5.0)
				self.jugador_id = m["id"]
				return True
			except (OSError, ConnectionError, protocolo.ErrorProtocolo):
				log.info("Reconexión fallida (%d)", intento + 1)
		return False

	def _mandar(self, msg: dict) -> None:
		if not self.conectado or self.sock is None:
			return
		try:
			with self.__dict__.setdefault("_candado_envio", threading.Lock()):
				self.sock.sendall(protocolo.codificar(msg))
		except OSError:
			log.debug("Fallo al enviar", exc_info=True)

	def enviar(self, e: Entrada) -> None:
		_mezclar(self._entrada, e)

	def chat(self, texto: str, equipo: bool, canal: str | None = None) -> None:
		canal = canal or ("equipo" if equipo else "todos")
		self._mandar({"tipo": "chat", "texto": protocolo.texto_seguro(texto), "equipo": canal == "equipo", "canal": canal})

	def mandar(self, msg: dict) -> None:
		"""Un mensaje de comunidad al servidor (voz, voto, administración, consultas...)."""
		self._mandar(msg)

	def actualizar(self, dt: float) -> None:
		ahora = time.monotonic()
		if ahora - self._t_envio >= PASO:
			self._t_envio = ahora
			self._mandar({"tipo": "entrada", "e": self._entrada.a_dict()})
			self._entrada = Entrada(acciones=[])

	def eventos(self) -> list[dict]:
		with self._candado:
			out = list(self._eventos)
			self._eventos.clear()
		return out

	def marcador(self) -> dict:
		self._mandar({"tipo": "pedir_marcador"})
		return self._marcador

	def cerrar(self) -> None:
		self.cerrada = True
		try:
			self._mandar({"tipo": "adios"})
			if self.sock is not None:
				self.sock.close()
		except OSError:
			pass


def consultar(host: str, puerto: int, que: str = "info", tiempo: float = 4.0, intentos: int = 6, **extra) -> dict:
	"""Pregunta a un servidor sin entrar en la partida: su ficha («info») o su clasificación («clasificacion»).
	Si la conexión se corta a medias, se vuelve a intentar."""
	for i in range(max(1, intentos)):
		try:
			return _consultar(host, puerto, que, tiempo, **extra)
		except (ConnectionResetError, ConnectionAbortedError):
			if i == intentos - 1:
				raise
			time.sleep(0.2)
	raise ConnectionError(tr("El servidor no responde."))


def _consultar(host: str, puerto: int, que: str, tiempo: float, **extra) -> dict:
	with socket.create_connection((host, int(puerto)), timeout=tiempo) as s:
		s.settimeout(tiempo)
		s.sendall(protocolo.codificar(dict(extra, tipo="hola", protocolo=protocolo.PROTOCOLO, consulta=que)))
		m = protocolo.Lector(s).leer()
	if m is None or m.get("tipo") == "rechazo":
		raise ConnectionError(str((m or {}).get("motivo", tr("El servidor no responde."))))
	return m
