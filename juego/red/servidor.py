"""Servidor dedicado autoritativo: la simulación entera vive aquí y los clientes solo mandan intenciones.

- Sin ventana ni tarjeta de sonido.
- Valida todo lo que llega (protocolo.py) y limita la frecuencia de entradas, chat y voz.
- Rellena los equipos con bots y los quita cuando entran personas.
- Entrada en mitad de la partida y reconexión con el mismo soldado durante dos minutos (token).
- Al acabar una partida, empieza otra en el mismo mapa (o el siguiente de la lista, o el que se vote).

Desde la 1.4.0 (red y comunidad):
- Reglas por servidor (juego/comunidad/reglas.py) anunciadas al entrar; votación del siguiente mapa; administración
  con contraseña (expulsar, vetar, cambiar de mapa, rotación, mensajes).
- Chat de voz: relé de los paquetes de voz (proximidad y radio de escuadra) solo a quien le toca; chat de texto
  también por escuadra; escuadras de personas.
- Cooperativo contra bots: oleadas, misiones y campañas (juego/comunidad/cooperativo.py).
- Estadísticas, experiencia, clanes, campeón de la ronda y eventos (juego/comunidad/progreso.py).
- Guerra persistente (juego/comunidad/guerra.py), repeticiones y espectadores (juego/comunidad/repeticion.py).
- Descubrimiento en la red local y anuncio en un listado público (descubrimiento.py).
"""
from __future__ import annotations

import base64
import hmac
import json
import queue
import secrets
import socket
import threading
import time

from .. import VERSION
from ..ia.bots import Comandante
from ..mundo import catalogo
from ..nucleo import registro, rutas
from ..simulacion import modos
from ..simulacion.entidades import Entrada
from ..simulacion.simulacion import PASO, Simulacion
from . import instantanea, protocolo

log = registro.log("servidor")
HZ_ESTADO = 15
ALCANCE_VOZ = 60.0
MAX_VOZ_POR_SEGUNDO = 40
SEGUNDOS_VOTO = 20
ESPERA_FIN = 25
MAX_INTENTOS_ADMIN = 5


class Cliente:
	def __init__(self, sock: socket.socket, direccion):
		self.sock = sock
		self.direccion = direccion
		self.nombre = ""
		self.clan = ""
		self.sid: int | None = None
		self.token = secrets.token_hex(8)
		self.salida: queue.Queue = queue.Queue(maxsize=96)
		self.vivo = True
		self.t_entradas: list[float] = []
		self.t_voz: list[float] = []
		self.t_chat = 0.0
		self.t_desconexion = 0.0
		self.admin = False
		self.intentos_admin = 0
		self.espectador = False
		self.foco: int | None = None
		self.camara = None
		self.voto: str | None = None


class Servidor:
	def __init__(self, mapas: list[str], modo: str = "conquista", puerto: int = protocolo.PUERTO, bots_por_equipo: int = 12, tickets: int = 200,
				 dificultad: str = "normal", max_jugadores: int = 32, nombre: str = "Frente Sonoro", host: str = "0.0.0.0", reglas: str = "estandar",
				 cooperativo: str = "", guerra: str = "", admin_clave: str = "", publicar: str = "", grabar: bool = False, descubrir: bool = True,
				 max_espectadores: int = 8, oleadas: int = 10, apoyo: int = 2, operacion: str = "", operacion_bando: str = ""):
		from ..comunidad import reglas as mod_reglas
		self.mapas = list(mapas)
		self.i_mapa = 0
		self.id_modo = modo
		self.puerto = puerto
		self.host = host
		self.bots_por_equipo = bots_por_equipo
		self.tickets = tickets
		self.dificultad = dificultad
		self.max_jugadores = max_jugadores
		self.max_espectadores = max_espectadores
		self.nombre = nombre
		self.reglas = mod_reglas.cargar(reglas or "estandar")
		self.cooperativo = cooperativo or ""            # "", "oleadas", "mision:<id>" o "campana:<id>"
		self.oleadas = oleadas
		self.apoyo = apoyo
		self.i_mision = 0
		self.admin_clave = admin_clave or ""
		self.publicar = publicar
		self.grabar = grabar
		self.descubrir = descubrir
		self.clientes: list[Cliente] = []
		self.desconectados: dict[str, tuple[int, float]] = {}   # token -> (sid, hora)
		self._candado = threading.RLock()
		self.parar = threading.Event()
		self.entradas: queue.Queue = queue.Queue()
		self.listo = threading.Event()
		self.votacion: dict | None = None
		self.mapa_forzado: str | None = None
		self.cambiar_ya = False
		self._respondedor = None
		self._anunciador = None
		self.grabador = None
		self.contador = None
		self.guerra = None
		if guerra:
			from ..comunidad.guerra import Guerra
			self.guerra = Guerra(guerra)
		# Operación encadenada (juego/simulacion/operaciones.py): los días seguidos, con continuidad, guardada en data/servidor.
		self.operacion = operacion or ""
		self.operacion_bando = operacion_bando if operacion_bando in ("A", "B") else ""     # "": las personas se reparten
		self.op_estado: dict | None = None
		self.op_prep: dict | None = None
		if self.operacion:
			self._cargar_operacion()
		from ..comunidad import progreso
		self.registro_stats = progreso.Registro.servidor()
		self.vetados = self._leer_vetados()
		self._nueva_partida()

	# ------------------------------------------------------------------ partida
	def _ficha_siguiente(self) -> dict:
		if self.mapa_forzado:
			f = catalogo.ficha(self.mapa_forzado)
			self.mapa_forzado = None
			if f:
				return f
		if self.guerra is not None and self.guerra.mapa():
			f = catalogo.ficha(self.guerra.mapa())
			if f:
				return f
		return catalogo.ficha(self.mapas[self.i_mapa % len(self.mapas)]) or catalogo.fichas()[0]

	def _mision_actual(self) -> dict | None:
		from ..comunidad import cooperativo as coop
		if self.cooperativo.startswith("mision:"):
			return coop.ficha_mision(self.cooperativo.split(":", 1)[1])
		if self.cooperativo.startswith("campana:"):
			ms = coop.misiones_de_campana(self.cooperativo.split(":", 1)[1])
			return ms[self.i_mision % len(ms)] if ms else None
		return None

	@property
	def es_cooperativo(self) -> bool:
		return bool(self.cooperativo)

	def _humanos(self) -> dict:
		with self._candado:
			return {c.sid: (c.nombre, c.clan) for c in self.clientes if c.sid is not None and not c.espectador}

	def _ids_humanos(self) -> list[int]:
		return list(self._humanos())

	def _nueva_partida(self) -> None:
		from ..comunidad import cooperativo as coop
		from ..comunidad import progreso
		from ..comunidad import reglas as mod_reglas
		self._cerrar_grabacion()
		mision = self._mision_actual()
		self.op_prep = None
		if self.operacion:
			from ..simulacion import operaciones
			self.op_prep = operaciones.preparar_fase(self.op_estado)
			if self.op_prep is None:                      # terminada o sin mapa: empieza otra vez
				self._nueva_operacion()
				self.op_prep = operaciones.preparar_fase(self.op_estado)
		if mision is not None:
			ficha = mision.get("ficha_mapa") or catalogo.ficha(mision.get("mapa", "")) or catalogo.fichas()[0]
		elif self.op_prep is not None:
			ficha = self.op_prep["ficha"]
		else:
			ficha = self._ficha_siguiente()
		self.ficha = {k: v for k, v in ficha.items() if not k.startswith("_")}
		mapa = catalogo.construir(ficha)
		opciones = {"tickets": self.tickets, "dificultad": self.dificultad, "heridas": True, "segundos_herido": 25}
		if self.op_prep is not None:
			opciones.update(hora=self.op_prep.get("hora", "dia"), clima=self.op_prep.get("clima", "despejado"))
		opciones = mod_reglas.opciones_simulacion(self.reglas, opciones)
		self.sim = Simulacion(mapa, None, opciones)
		self.ia = Comandante(self.sim, self.dificultad)
		if mision is not None:
			self.modo_obj = coop.MisionCooperativa(mision, self._ids_humanos)
			self.equipo_coop = mision.get("equipo_jugador", "A")
			nb = mision.get("bots", {})
			otro = "B" if self.equipo_coop == "A" else "A"
			self.ia.crear_bots(self.equipo_coop, max(0, int(nb.get(self.equipo_coop, self.bots_por_equipo)) - 2))
			self.ia.crear_bots(otro, int(nb.get(otro, self.bots_por_equipo)))
		elif self.cooperativo == "oleadas":
			self.modo_obj = coop.ModoOleadas(self.oleadas)
			self.modo_obj.ia = self.ia
			self.equipo_coop = "A"
			self.ia.crear_bots("A", self.apoyo)
		else:
			self.modo_obj = modos.crear("conquista" if self.op_prep is not None else self.id_modo)
			self.equipo_coop = ""
			if self.op_prep is not None and self.operacion_bando:
				from ..simulacion import operaciones
				self.equipo_coop = operaciones.equipo_en_mapa(self.op_prep["fase"], self.operacion_bando)
			for eq in ("A", "B"):
				self.ia.crear_bots(eq, self.bots_por_equipo)
		self.sim.poner_modo(self.modo_obj)
		if self.op_prep is not None:
			from ..simulacion import operaciones
			try:
				operaciones.aplicar(self.sim, self.op_prep)
			except Exception:
				log.exception("No se pudo aplicar la continuidad de la operación")
		self.t_inicio_partida = time.monotonic()
		self.votacion = None
		self.contador = progreso.Contador(self.sim, self._humanos, self._anunciar_radio)
		if self.grabar:
			from ..comunidad.repeticion import Grabador
			try:
				self.grabador = Grabador(self.sim, self.ficha, origen="servidor", modo=getattr(self.modo_obj, "id", ""))
			except OSError:
				log.warning("No se puede grabar la repetición", exc_info=True)
		log.info("Partida nueva en %s (%s)", self.ficha.get("nombre"), getattr(self.modo_obj, "id", self.id_modo))
		with self._candado:
			for c in self.clientes:
				if c.vivo and c.sid is not None and not c.espectador:
					eq = self._equipo_para(None)
					s = self.sim.añadir_soldado(c.nombre, eq, False)
					s.escuadra = self._escuadra_nueva(eq)
					c.sid = s.id
					self._quitar_bot(eq)
					self._enviar(c, self._bienvenida(c, s))
				elif c.vivo and c.espectador:
					c.foco = None
					self._enviar(c, self._bienvenida(c, None))
		if mision is not None:
			self._fijar_jugador_mision()
		if self.op_prep is not None:
			self._com_todos("anuncio", texto=self.op_prep["texto"], radio=False, narrador=True)

	# ------------------------------------------------------------------ operaciones encadenadas
	def _ruta_operacion(self):
		c = rutas.data() / "servidor"
		c.mkdir(parents=True, exist_ok=True)
		nombre = "".join(ch for ch in self.operacion if ch.isalnum() or ch in "_-")
		return c / f"operacion_{nombre}.json"

	def _cargar_operacion(self) -> None:
		from ..simulacion import operaciones
		if operaciones.operacion(self.operacion) is None:
			raise ValueError(f"Operación desconocida: {self.operacion}")
		try:
			d = json.loads(self._ruta_operacion().read_text(encoding="utf-8"))
			if isinstance(d, dict) and d.get("id") == self.operacion and not d.get("terminada"):
				self.op_estado = d
				return
		except (OSError, ValueError):
			pass
		self._nueva_operacion()

	def _nueva_operacion(self) -> None:
		from ..simulacion import operaciones
		self.op_estado = operaciones.nuevo_estado(operaciones.operacion(self.operacion), self.operacion_bando or "A")
		self._guardar_operacion()

	def _guardar_operacion(self) -> None:
		from ..comunidad.progreso import guardar_atomico
		try:
			guardar_atomico(self._ruta_operacion(), self.op_estado)
		except OSError:
			log.exception("No se pudo guardar la operación")

	def _fin_fase_operacion(self) -> None:
		from ..simulacion import operaciones
		f = getattr(self.sim, "frente", None)
		if f is not None:
			resumen = f.resumen()
		else:
			resumen = {"ganador": self.sim.ganador, "tickets": dict(self.sim.tickets), "vehiculos_perdidos": {}, "bajas": {}}
		r = operaciones.registrar(self.op_estado, resumen)
		self._guardar_operacion()
		self._com_todos("anuncio", texto=r["texto"], radio=False, narrador=True)
		if r["terminada"]:
			self._nueva_operacion()

	def _fijar_jugador_mision(self) -> None:
		ids = self._ids_humanos()
		if ids and getattr(self.modo_obj, "jugador_id", "x") is None:
			self.modo_obj.jugador_id = ids[0]

	def _nombre_modo(self) -> str:
		from ..nucleo.i18n import tr
		if self.op_prep is not None:
			return tr("Operación {o}, día {d}").format(o=tr(self.op_prep["op"].get("nombre", "")), d=self.op_estado.get("dia", 1))
		if self.cooperativo.startswith(("mision:", "campana:")):
			return tr("Cooperativo: {m}").format(m=getattr(self.modo_obj, "nombre", ""))
		if self.cooperativo == "oleadas":
			return tr("Cooperativo: oleadas")
		return getattr(self.modo_obj, "nombre", self.id_modo)

	def _bienvenida(self, c: Cliente, s) -> dict:
		from ..comunidad import progreso
		from ..comunidad import reglas as mod_reglas
		d = {"tipo": "bienvenida", "id": s.id if s is not None else -1, "equipo": s.equipo if s is not None else "", "token": c.token, "ficha_mapa": self.ficha,
			 "modo": getattr(self.modo_obj, "id", self.id_modo), "nombre_modo": self._nombre_modo(), "servidor": self.nombre, "version": VERSION,
			 "comunidad": 2, "reglas": mod_reglas.para_cliente(self.reglas), "resumen_reglas": mod_reglas.resumen(self.reglas, self.tickets),
			 "escuadra": s.escuadra if s is not None else 0, "eventos": progreso.texto_eventos(), "espectador": c.espectador,
			 "cooperativo": self.cooperativo}
		try:
			d["crateres"] = self.sim.mapa.lista_crateres() if getattr(self, "sim", None) is not None else []   # 1.4.8: los hoyos que ya hay
		except Exception:
			log.exception("No se pudieron mandar los cráteres")
		if self.guerra is not None:
			d["parte_guerra"] = self.guerra.parte()
		m = self._mision_actual()
		if m is not None:
			d["briefing"] = m.get("briefing", "")
		if self.op_prep is not None:
			d["briefing"] = self.op_prep["texto"]
			d["operacion"] = {"id": self.operacion, "dia": self.op_estado.get("dia", 1), "fase": self.op_estado.get("fase", 0)}
		return d

	def _equipo_para(self, pedido) -> str:
		if self.equipo_coop:
			return self.equipo_coop
		return pedido if pedido in ("A", "B") else self._equipo_con_menos()

	def _equipo_con_menos(self) -> str:
		humanos = {"A": 0, "B": 0}
		for s in self.sim.soldados.values():
			if not s.es_bot:
				humanos[s.equipo] += 1
		return "A" if humanos["A"] <= humanos["B"] else "B"

	def _escuadra_nueva(self, eq: str, pedida=None) -> int:
		if isinstance(pedida, int) and 1 <= pedida <= 9:
			return pedida
		n = sum(1 for s in self.sim.soldados.values() if not s.es_bot and s.equipo == eq)
		return 1 + max(0, n - 1) // 4

	def _quitar_bot(self, eq: str) -> None:
		if self.cooperativo == "oleadas" and eq == "A":
			return
		for s in list(self.sim.soldados.values()):
			if s.es_bot and s.equipo == eq and not s.vivo and not s.papel:
				self.sim.quitar_soldado(s.id)
				return
		for s in list(self.sim.soldados.values()):
			if s.es_bot and s.equipo == eq and not s.papel:
				self.sim.quitar_soldado(s.id)
				return

	def _poner_bot(self, eq: str) -> None:
		if self.es_cooperativo:
			return
		total = sum(1 for s in self.sim.soldados.values() if s.equipo == eq)
		if total < self.bots_por_equipo:
			self.ia.crear_bots(eq, 1)

	# ------------------------------------------------------------------ ficha para el navegador
	def ficha_publica(self) -> dict:
		from ..comunidad import reglas as mod_reglas
		with self._candado:
			jugadores = sum(1 for c in self.clientes if c.vivo and not c.espectador)
			espectadores = sum(1 for c in self.clientes if c.vivo and c.espectador)
		return {"nombre": self.nombre, "modo": self._nombre_modo(), "mapa": self.ficha.get("nombre", ""), "jugadores": jugadores, "max": self.max_jugadores,
				"reglas": self.reglas.get("nombre", ""), "resumen_reglas": mod_reglas.resumen(self.reglas, self.tickets),
				"principiantes": bool(self.reglas.get("principiantes")), "chat_voz": bool(self.reglas.get("chat_voz", True)), "puerto": self.puerto,
				"version": VERSION, "a_ciegas": bool(self.reglas.get("a_ciegas")), "cooperativo": bool(self.cooperativo), "espectadores": espectadores,
				"guerra": self.guerra.parte() if self.guerra is not None else ""}

	# ------------------------------------------------------------------ red
	def escuchar(self) -> None:
		srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
		srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
		srv.bind((self.host, self.puerto))
		srv.listen(16)
		srv.settimeout(0.5)
		self.puerto = srv.getsockname()[1]
		self._srv = srv
		self.listo.set()
		log.info("Servidor escuchando en el puerto %d", self.puerto)
		while not self.parar.is_set():
			try:
				sock, dire = srv.accept()
			except socket.timeout:
				continue
			except OSError:
				break
			threading.Thread(target=self._atender, args=(sock, dire), name=f"cliente-{dire[0]}", daemon=True).start()
		srv.close()

	def _enviar(self, c: Cliente, msg: dict) -> None:
		try:
			c.salida.put_nowait(protocolo.codificar(msg))
		except queue.Full:
			# Cliente lento: se tira lo más viejo (las instantáneas viejas no sirven de nada).
			try:
				c.salida.get_nowait()
				c.salida.put_nowait(protocolo.codificar(msg))
			except (queue.Empty, queue.Full):
				pass

	def _com(self, c: Cliente, tipo: str, **datos) -> None:
		"""Un mensaje de comunidad (votación, anuncio, progreso, respuesta del administrador...)."""
		self._enviar(c, {"tipo": "com", "e": dict(datos, tipo=tipo)})

	def _com_todos(self, tipo: str, **datos) -> None:
		with self._candado:
			for c in self.clientes:
				if c.vivo:
					self._com(c, tipo, **datos)

	def _escritor(self, c: Cliente) -> None:
		while c.vivo and not self.parar.is_set():
			try:
				datos = c.salida.get(timeout=0.5)
			except queue.Empty:
				continue
			try:
				c.sock.sendall(datos)
			except OSError:
				c.vivo = False
				return

	def _consulta(self, sock, hola: dict) -> None:
		"""Una conexión que solo pregunta (navegador de servidores): ficha o clasificación, y se cierra."""
		que = hola.get("consulta")
		if que == "clasificacion":
			orden = hola.get("orden") if hola.get("orden") in ("experiencia", "bajas", "capturas", "curas", "victorias", "puntos", "partidas") else "experiencia"
			lista = self.registro_stats.clasificacion(orden, bool(hola.get("clanes")), 50)
			sock.sendall(protocolo.codificar({"tipo": "clasificacion", "lista": lista, "orden": orden, "clanes": bool(hola.get("clanes"))}))
		else:
			sock.sendall(protocolo.codificar({"tipo": "info", "ficha": self.ficha_publica()}))
		# Cierre ordenado: que la respuesta llegue entera antes de cerrar (en Windows, cerrar de golpe puede cortarla).
		try:
			sock.shutdown(socket.SHUT_WR)
			sock.settimeout(2.0)
			while sock.recv(4096):
				pass
		except OSError:
			pass

	def _atender(self, sock: socket.socket, dire) -> None:
		c = Cliente(sock, dire)
		sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
		sock.settimeout(15)
		lector = protocolo.Lector(sock)
		try:
			hola = lector.leer()
			if hola is None or hola.get("tipo") != "hola":
				raise protocolo.ErrorProtocolo("se esperaba hola")
			if hola.get("protocolo") != protocolo.PROTOCOLO:
				sock.sendall(protocolo.codificar({"tipo": "rechazo", "motivo": "Versión de protocolo distinta: actualiza el juego."}))
				return
			if hola.get("consulta"):
				self._consulta(sock, hola)
				return
			c.nombre = protocolo.texto_seguro(hola.get("nombre"), 24) or "Soldado"
			c.clan = protocolo.texto_seguro(hola.get("clan"), 6).upper()
			c.espectador = bool(hola.get("espectador"))
			if self._vetado(dire[0], c.nombre):
				sock.sendall(protocolo.codificar({"tipo": "rechazo", "motivo": "Tienes vetada la entrada en este servidor."}))
				return
			s = None
			with self._candado:
				if c.espectador:
					if sum(1 for x in self.clientes if x.vivo and x.espectador) >= self.max_espectadores:
						sock.sendall(protocolo.codificar({"tipo": "rechazo", "motivo": "No caben más espectadores."}))
						return
				else:
					humanos = sum(1 for x in self.clientes if x.vivo and not x.espectador)
					if humanos >= self.max_jugadores:
						sock.sendall(protocolo.codificar({"tipo": "rechazo", "motivo": "El servidor está lleno."}))
						return
					token = str(hola.get("token") or "")
					previo = self.desconectados.pop(token, None) if token else None
					if previo is not None and previo[0] in self.sim.soldados and time.monotonic() - previo[1] < 120:
						c.sid = previo[0]
						c.token = token
						s = self.sim.soldados[c.sid]
					else:
						eq = self._equipo_para(hola.get("equipo"))
						s = self.sim.añadir_soldado(c.nombre, eq, False)
						s.escuadra = self._escuadra_nueva(eq, hola.get("escuadra"))
						c.sid = s.id
						self._quitar_bot(eq)
				self._enviar(c, self._bienvenida(c, s))        # lo primero que recibe: antes que cualquier instantánea
				self.clientes.append(c)
			sock.settimeout(None)
			threading.Thread(target=self._escritor, args=(c,), name="escritor", daemon=True).start()
			if self._mision_actual() is not None:
				self._fijar_jugador_mision()
			log.info("Entra %s desde %s%s", c.nombre, dire[0], " (espectador)" if c.espectador else "")
			if not c.espectador:
				self._aviso_todos(f"{c.nombre} se une a la partida.")
			while c.vivo and not self.parar.is_set():
				m = lector.leer()
				if m is None:
					break
				self._mensaje(c, m)
		except (OSError, protocolo.ErrorProtocolo) as e:
			log.info("Cliente %s: %s", dire[0], e)
		except Exception:
			log.exception("Fallo al atender a %s", dire[0])
		finally:
			c.vivo = False
			try:
				sock.close()
			except OSError:
				pass
			with self._candado:
				if c in self.clientes:
					self.clientes.remove(c)
				if c.sid is not None and not c.espectador:
					self.desconectados[c.token] = (c.sid, time.monotonic())
			if c.nombre and not c.espectador:
				self._aviso_todos(f"{c.nombre} ha salido.")

	def _mensaje(self, c: Cliente, m: dict) -> None:
		t = m["tipo"]
		ahora = time.monotonic()
		if t == "entrada":
			c.t_entradas = [x for x in c.t_entradas if ahora - x < 1.0]
			if len(c.t_entradas) >= protocolo.MAX_ENTRADAS_POR_SEGUNDO:
				return
			c.t_entradas.append(ahora)
			if isinstance(m.get("e"), dict):
				e = Entrada.desde_dict(m["e"])
				if c.espectador:
					self.entradas.put((None, ("espectador", c, e)))
				else:
					self.entradas.put((c.sid, e))
		elif t == "chat":
			if ahora - c.t_chat < 1.0 or c.espectador:
				return
			c.t_chat = ahora
			texto = protocolo.texto_seguro(m.get("texto"))
			canal = m.get("canal") if m.get("canal") in ("todos", "equipo", "escuadra") else ("equipo" if m.get("equipo") else "todos")
			if texto:
				self.entradas.put((c.sid, ("chat", texto, canal)))
		elif t == "voz":
			self._voz(c, m, ahora)
		elif t == "escuadra":
			n = m.get("n")
			if isinstance(n, int) and 1 <= n <= 9 and not c.espectador:
				self.entradas.put((c.sid, ("escuadra", n)))
		elif t == "voto":
			v = self.votacion
			if v is not None and m.get("mapa") in [o["id"] for o in v["opciones"]]:
				c.voto = m["mapa"]
				self._com(c, "voto_recibido", mapa=c.voto)
		elif t == "admin":
			self._admin(c, m)
		elif t == "pedir_clasificacion":
			orden = m.get("orden") if m.get("orden") in ("experiencia", "bajas", "capturas", "curas", "victorias", "puntos", "partidas") else "experiencia"
			self._com(c, "clasificacion", lista=self.registro_stats.clasificacion(orden, bool(m.get("clanes")), 50), orden=orden, clanes=bool(m.get("clanes")))
		elif t == "pedir_jugadores":
			self._com(c, "jugadores", lista=self._lista_jugadores(c))
		elif t == "pedir_estadisticas":
			est = dict(self.registro_stats.jugador(c.nombre), nombre=c.nombre)
			self._com(c, "estadisticas", est=est, nacion=self.sim.nacion(self.sim.soldados[c.sid].equipo) if c.sid in self.sim.soldados else "")
		elif t == "pedir_guerra" and self.guerra is not None:
			self._com(c, "anuncio", texto=self.guerra.parte(), radio=True)
		elif t == "espectador" and c.espectador:
			self.entradas.put((None, ("orden_espectador", c, str(m.get("orden", "")))))
		elif t == "pedir_marcador":
			self._enviar(c, {"tipo": "marcador", "m": self.sim.resumen_marcador()})
		elif t == "adios":
			c.vivo = False

	def _lista_jugadores(self, para: Cliente) -> list[dict]:
		with self._candado:
			out = []
			for c in self.clientes:
				if not c.vivo:
					continue
				s = self.sim.soldados.get(c.sid) if c.sid is not None else None
				out.append({"nombre": c.nombre, "clan": c.clan, "equipo": s.equipo if s else "", "escuadra": s.escuadra if s else 0,
							"espectador": c.espectador, "admin": c.admin, "yo": c is para})
			return out

	# ------------------------------------------------------------------ voz
	def _voz(self, c: Cliente, m: dict, ahora: float) -> None:
		if c.espectador or c.sid is None or not self.reglas.get("chat_voz", True):
			return
		c.t_voz = [x for x in c.t_voz if ahora - x < 1.0]
		if len(c.t_voz) >= MAX_VOZ_POR_SEGUNDO:
			return
		c.t_voz.append(ahora)
		canal = m.get("k") if m.get("k") in ("cerca", "escuadra") else "cerca"
		codec = m.get("c") if m.get("c") in ("opus", "adpcm") else None
		tramas = m.get("d")
		if codec is None or not isinstance(tramas, list) or not 1 <= len(tramas) <= 6 or not isinstance(m.get("s"), int):
			return
		for x in tramas:
			if not isinstance(x, str) or len(x) > 1500:
				return
			try:
				base64.b64decode(x, validate=True)
			except (ValueError, TypeError):
				return
		s = self.sim.soldados.get(c.sid)
		if s is None:
			return
		if canal == "cerca" and not s.vivo:
			return
		msg = {"tipo": "voz", "de": s.id, "n": c.nombre, "k": canal, "c": codec, "s": int(m["s"]), "d": tramas}
		if canal == "cerca":
			msg["p"] = [round(v, 1) for v in s.pos]
		voz_enemigos = bool(self.reglas.get("voz_enemigos", True))
		with self._candado:
			destinos = [x for x in self.clientes if x.vivo and x is not c and x.sid is not None and not x.espectador]
		for x in destinos:
			o = self.sim.soldados.get(x.sid)
			if o is None:
				continue
			if canal == "escuadra":
				if o.equipo != s.equipo or o.escuadra != s.escuadra:
					continue
			else:
				if o.equipo != s.equipo and not voz_enemigos:
					continue
				if not o.vivo or ((o.pos[0] - s.pos[0]) ** 2 + (o.pos[1] - s.pos[1]) ** 2) ** 0.5 > ALCANCE_VOZ:
					continue
			self._enviar(x, msg)

	# ------------------------------------------------------------------ administración
	def _ruta_vetados(self):
		return rutas.data() / "servidor" / "vetados.json"

	def _leer_vetados(self) -> dict:
		try:
			d = json.loads(self._ruta_vetados().read_text(encoding="utf-8"))
			return {"ips": list(d.get("ips", [])), "nombres": [str(n).lower() for n in d.get("nombres", [])]}
		except (OSError, ValueError):
			return {"ips": [], "nombres": []}

	def _guardar_vetados(self) -> None:
		from ..comunidad.progreso import guardar_atomico
		try:
			self._ruta_vetados().parent.mkdir(parents=True, exist_ok=True)
			guardar_atomico(self._ruta_vetados(), self.vetados)
		except OSError:
			log.exception("No se pudo guardar la lista de vetados")

	def _vetado(self, ip: str, nombre: str) -> bool:
		return ip in self.vetados["ips"] or nombre.lower() in self.vetados["nombres"]

	def _buscar_cliente(self, nombre: str) -> Cliente | None:
		nombre = str(nombre or "").lower()
		with self._candado:
			return next((x for x in self.clientes if x.vivo and x.nombre.lower() == nombre), None)

	def _admin(self, c: Cliente, m: dict) -> None:
		orden = str(m.get("orden", ""))

		def resp(texto, ok=True, **extra):
			self._com(c, "admin", texto=texto, ok=ok, **extra)
		if orden == "entrar":
			if not self.admin_clave:
				resp("Este servidor no tiene administración.", False)
				return
			c.intentos_admin += 1
			if c.intentos_admin > MAX_INTENTOS_ADMIN:
				resp("Demasiados intentos.", False)
				c.vivo = False
				return
			if hmac.compare_digest(str(m.get("clave", "")).encode("utf-8"), self.admin_clave.encode("utf-8")):
				c.admin = True
				log.info("%s entra como administrador", c.nombre)
				resp("Administración abierta.")
			else:
				resp("Contraseña incorrecta.", False)
			return
		if not c.admin:
			resp("No eres administrador de este servidor.", False)
			return
		objetivo = protocolo.texto_seguro(m.get("nombre"), 24)
		if orden in ("expulsar", "vetar"):
			x = self._buscar_cliente(objetivo)
			if orden == "vetar":
				if objetivo.lower() not in self.vetados["nombres"]:
					self.vetados["nombres"].append(objetivo.lower())
				if x is not None and x.direccion[0] not in self.vetados["ips"] and x.direccion[0] not in ("127.0.0.1", "::1"):
					self.vetados["ips"].append(x.direccion[0])
				self._guardar_vetados()
			if x is not None:
				self._enviar(x, {"tipo": "rechazo", "motivo": "El administrador te ha expulsado." if orden == "expulsar" else "El administrador te ha vetado."})
				time.sleep(0.2)
				x.vivo = False
				try:
					x.sock.shutdown(socket.SHUT_RDWR)
				except OSError:
					pass
			resp(f"{objetivo}: {'expulsado' if orden == 'expulsar' else 'vetado'}." if x is not None or orden == "vetar" else f"No está {objetivo}.", x is not None or orden == "vetar")
			log.info("Administración: %s %s", orden, objetivo)
		elif orden == "quitar_veto":
			self.vetados["nombres"] = [n for n in self.vetados["nombres"] if n != objetivo.lower()]
			self._guardar_vetados()
			resp(f"{objetivo} puede volver a entrar.")
		elif orden == "vetados":
			resp("Vetados.", lista=list(self.vetados["nombres"]))
		elif orden == "siguiente_mapa":
			self.cambiar_ya = True
			resp("Se pasa al siguiente mapa.")
		elif orden == "mapa":
			mid = str(m.get("mapa", ""))
			if catalogo.ficha(mid):
				self.mapa_forzado = mid
				self.cambiar_ya = True
				resp("Cambiando de mapa.")
			else:
				resp("Ese mapa no existe.", False)
		elif orden == "rotacion":
			lista = [x for x in (m.get("mapas") or []) if isinstance(x, str) and catalogo.ficha(x)][:40]
			if lista:
				self.mapas = lista
				self.i_mapa = 0
				resp(f"Rotación: {len(lista)} mapas.")
			else:
				resp("Rotación vacía o con mapas que no existen.", False)
		elif orden == "mensaje":
			texto = protocolo.texto_seguro(m.get("texto"), 200)
			if texto:
				self._com_todos("anuncio", texto=f"Mensaje del administrador: {texto}", radio=False, admin=True)
				resp("Mensaje enviado.")
		elif orden == "jugadores":
			resp("Jugadores.", lista=self._lista_jugadores(c))
		elif orden == "mapas":
			resp("Mapas.", lista=[{"id": f["id"], "nombre": f["nombre"]} for f in catalogo.fichas()], rotacion=list(self.mapas))
		else:
			resp("Orden desconocida.", False)

	# ------------------------------------------------------------------ anuncios
	def _aviso_todos(self, texto: str) -> None:
		with self._candado:
			for c in self.clientes:
				self._enviar(c, {"tipo": "aviso", "texto": texto})

	def _anunciar_radio(self, texto: str, equipo=None) -> None:
		self._com_todos("anuncio", texto=texto, radio=True)

	# ------------------------------------------------------------------ votación del siguiente mapa
	def _abrir_votacion(self) -> None:
		if self.guerra is not None or self.es_cooperativo or self.operacion or not self.reglas.get("voto_mapa", True) or len(self.mapas) < 2:
			return
		n = len(self.mapas)
		ids = []
		for k in range(1, n + 1):
			mid = self.mapas[(self.i_mapa + k) % n]
			if mid not in ids:
				ids.append(mid)
			if len(ids) >= 4:
				break
		opciones = [{"id": i, "nombre": (catalogo.ficha(i) or {}).get("nombre", i)} for i in ids]
		self.votacion = {"opciones": opciones, "hasta": time.monotonic() + SEGUNDOS_VOTO, "cerrada": False}
		with self._candado:
			for c in self.clientes:
				c.voto = None
		self._com_todos("votacion", opciones=opciones, segundos=SEGUNDOS_VOTO)

	def _cerrar_votacion(self) -> None:
		v = self.votacion
		if v is None or v["cerrada"]:
			return
		v["cerrada"] = True
		cuenta = {o["id"]: 0 for o in v["opciones"]}
		with self._candado:
			for c in self.clientes:
				if c.voto in cuenta:
					cuenta[c.voto] += 1
		ganador = max(v["opciones"], key=lambda o: (cuenta[o["id"]], -v["opciones"].index(o)))
		self.mapa_forzado = ganador["id"]
		if ganador["id"] in self.mapas:
			self.i_mapa = self.mapas.index(ganador["id"]) - 1        # al pasar al siguiente queda en el votado
		self._com_todos("resultado_votacion", mapa=ganador["id"], nombre=ganador["nombre"], votos=cuenta[ganador["id"]])

	# ------------------------------------------------------------------ final de partida
	def _al_terminar(self) -> None:
		from ..comunidad import progreso
		minutos = (time.monotonic() - self.t_inicio_partida) / 60.0
		try:
			cuentas, campeon = self.contador.terminar(self.sim.ganador, minutos)
			humanos = self._humanos()
			for sid, c in cuentas.items():
				nombre, clan = humanos.get(sid, ("", ""))
				if not nombre:
					continue
				s = self.sim.soldados.get(sid)
				nacion = self.sim.nacion(s.equipo) if s else ""
				nuevas = self.registro_stats.sumar(nombre, c, clan, nacion)
				est = self.registro_stats.jugador(nombre)
				xp_n = est.get("por_nacion", {}).get(nacion, est.get("experiencia", 0))
				with self._candado:
					cli = next((x for x in self.clientes if x.sid == sid and x.vivo), None)
				if cli is not None:
					self._com(cli, "progreso", cuentas=c, insignias=[progreso.texto(i["nombre"]) for i in nuevas],
							  rango=progreso.nombre_rango(xp_n, nacion), experiencia=est.get("experiencia", 0))
			self.registro_stats.guardar()
		except Exception:
			log.exception("Fallo al guardar las estadísticas")
		if self.guerra is not None:
			try:
				frase = self.guerra.resultado(self.sim.ganador)
				if frase:
					self._anunciar_radio(frase)
			except Exception:
				log.exception("Fallo en la guerra persistente")
		if self.op_prep is not None:
			try:
				self._fin_fase_operacion()
			except Exception:
				log.exception("Fallo al cerrar el día de la operación")
		if self.cooperativo.startswith("campana:"):
			eq = self.equipo_coop or "A"
			if self.sim.ganador == eq:
				self.i_mision += 1
				from ..comunidad.cooperativo import misiones_de_campana
				ms = len(misiones_de_campana(self.cooperativo.split(":", 1)[1])) or 1
				if self.i_mision >= ms:
					self._anunciar_radio("Campaña terminada. ¡Enhorabuena! Volvéis a empezar desde la primera misión.")
					self.i_mision = 0
		self._abrir_votacion()

	def _cerrar_grabacion(self) -> None:
		if self.grabador is not None:
			self.grabador.cerrar()
			self.grabador = None

	# ------------------------------------------------------------------ espectadores
	def _orden_espectador(self, c: Cliente, orden: str) -> None:
		humanos = [s for s in self.sim.soldados.values()]
		humanos.sort(key=lambda s: (s.es_bot, s.equipo, s.nombre))
		ids = [s.id for s in humanos]
		if orden in ("sig", "ant") and ids:
			i = ids.index(c.foco) if c.foco in ids else -1
			c.foco = ids[(i + (1 if orden == "sig" else -1)) % len(ids)]
			self._com(c, "espectando", nombre=self.sim.soldados[c.foco].nombre)
		elif orden == "libre":
			from ..comunidad.repeticion import Camara
			s = self.sim.soldados.get(c.foco) if c.foco is not None else None
			c.camara = Camara(s.pos if s else (self.sim.mapa.tamano / 2, self.sim.mapa.tamano / 2, 1.7), s.rumbo if s else 0.0)
			c.foco = None
			self._com(c, "espectando", nombre="")

	def _mover_espectador(self, c: Cliente, e: Entrada) -> None:
		if c.foco is None:
			from ..comunidad.repeticion import Camara
			if c.camara is None:
				c.camara = Camara((self.sim.mapa.tamano / 2, self.sim.mapa.tamano / 2, 1.7))
			c.camara.mover(e, 1.0 / 30, self.sim.mapa)

	def _enviar_espectadores(self, espectadores: list, eventos: list, tick: int) -> None:
		from ..comunidad import repeticion as rep
		cuadro = rep.cuadro(self.sim) if tick % (30 // HZ_ESTADO) == 0 else None
		lista_c = None
		for c in espectadores:
			if c.foco is not None and c.foco not in self.sim.soldados:
				c.foco = None
			if c.foco is None and c.camara is None:
				humanos = [s for s in self.sim.soldados.values() if not s.es_bot] or list(self.sim.soldados.values())
				c.foco = humanos[0].id if humanos else None
			pos = None
			if c.foco is not None:
				pos = self.sim.soldados[c.foco].pos
			elif c.camara is not None:
				pos = c.camara.pos
			if eventos:
				if lista_c is None:
					lista_c = {"soldados": [{"id": s.id, "nombre": s.nombre, "equipo": s.equipo} for s in self.sim.soldados.values()]}
				ev = rep.filtrar(eventos, lista_c, c.foco, pos)
				if ev:
					self._enviar(c, {"tipo": "eventos", "l": ev})
			if cuadro is not None:
				self._enviar(c, {"tipo": "estado", "e": rep.vista(cuadro, c.foco, c.camara)})

	# ------------------------------------------------------------------ bucle
	def bucle(self, duracion: float | None = None) -> None:
		siguiente = time.monotonic()
		inicio = siguiente
		tick = 0
		t_fin = None
		while not self.parar.is_set():
			if duracion is not None and time.monotonic() - inicio > duracion:
				break
			# Entradas de los clientes.
			while True:
				try:
					sid, e = self.entradas.get_nowait()
				except queue.Empty:
					break
				if isinstance(e, tuple) and e[0] == "espectador":
					self._mover_espectador(e[1], e[2])
					continue
				if isinstance(e, tuple) and e[0] == "orden_espectador":
					self._orden_espectador(e[1], e[2])
					continue
				if sid not in self.sim.soldados:
					continue
				if isinstance(e, tuple) and e[0] == "chat":
					self._chat(self.sim.soldados[sid], e[1], e[2])
				elif isinstance(e, tuple) and e[0] == "escuadra":
					self.sim.soldados[sid].escuadra = e[1]
				else:
					self.sim.entrada(sid, e)
			# Quitar a los que se fueron hace más de dos minutos y volver a poner bots.
			if tick % 300 == 0:
				with self._candado:
					for tok, (sid, t0) in list(self.desconectados.items()):
						if time.monotonic() - t0 > 120:
							del self.desconectados[tok]
							s = self.sim.soldados.get(sid)
							if s is not None:
								eq = s.equipo
								self.sim.quitar_soldado(sid)
								self._poner_bot(eq)
			self.sim.paso(PASO)
			eventos = self.sim.sacar_eventos()
			if self.contador is not None:
				self.contador.eventos(eventos)
			if self.grabador is not None:
				self.grabador.paso(eventos)
			with self._candado:
				clientes = [c for c in self.clientes if c.vivo and c.sid is not None and not c.espectador]
				espectadores = [c for c in self.clientes if c.vivo and c.espectador]
			for c in clientes:
				ev = instantanea.filtrar_eventos(self.sim, eventos, c.sid)
				if ev:
					self._enviar(c, {"tipo": "eventos", "l": ev})
				if tick % (30 // HZ_ESTADO) == 0:
					self._enviar(c, {"tipo": "estado", "e": instantanea.construir(self.sim, c.sid)})
			if espectadores:
				self._enviar_espectadores(espectadores, eventos, tick)
			if self.sim.terminada or self.cambiar_ya:
				if t_fin is None:
					t_fin = time.monotonic()
					if self.sim.terminada:
						self._al_terminar()
				if self.votacion is not None and time.monotonic() >= self.votacion["hasta"]:
					self._cerrar_votacion()
				if self.cambiar_ya or time.monotonic() - t_fin > ESPERA_FIN:
					if self.votacion is not None:
						self._cerrar_votacion()
					if not self.cambiar_ya or not self.mapa_forzado:
						self.i_mapa += 1
					self.cambiar_ya = False
					self._nueva_partida()
					t_fin = None
			tick += 1
			siguiente += PASO
			espera = siguiente - time.monotonic()
			if espera > 0:
				time.sleep(espera)
			elif espera < -1.0:
				siguiente = time.monotonic()       # muy retrasado: no intentar recuperar
		self._cerrar_grabacion()

	def _chat(self, s, texto: str, canal: str) -> None:
		if canal == "escuadra":
			ev = {"tipo": "chat_escuadra", "quien": s.id, "quien_nombre": s.nombre, "quien_equipo": s.equipo, "texto": texto}
			with self._candado:
				for c in self.clientes:
					o = self.sim.soldados.get(c.sid) if c.sid is not None else None
					if c.vivo and o is not None and o.equipo == s.equipo and o.escuadra == s.escuadra:
						self._com(c, **ev)
		else:
			self.sim.chat(s, texto, canal == "equipo")

	def arrancar(self, duracion: float | None = None) -> threading.Thread:
		h = threading.Thread(target=self.escuchar, name="escucha", daemon=True)
		h.start()
		self.listo.wait(5)
		if self.descubrir:
			from .descubrimiento import Respondedor
			try:
				self._respondedor = Respondedor(self.ficha_publica)
			except OSError:
				log.warning("Sin descubrimiento en la red local", exc_info=True)
		if self.publicar:
			from .descubrimiento import Anunciador
			self._anunciador = Anunciador(self.publicar, self.ficha_publica)
		hb = threading.Thread(target=self.bucle, args=(duracion,), name="bucle", daemon=True)
		hb.start()
		return hb

	def cerrar(self) -> None:
		self.parar.set()
		for x in (self._respondedor, self._anunciador):
			if x is not None:
				x.cerrar()
		try:
			self._srv.close()
		except (OSError, AttributeError):
			pass
		self._cerrar_grabacion()
