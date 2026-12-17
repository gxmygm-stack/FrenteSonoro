"""El sonido del mundo durante la partida: pasos, motores, ambiente, eco, proyectiles que llegan y oclusión.

Trabaja solo con la instantánea (lo que el jugador puede saber) y con el mapa, igual en local que en red.

1.4.9 (realismo e inmersión del sonido 3D): Doppler con la velocidad real de aviones, proyectiles y vehículos; el oído
gira con el cabeceo y el alabeo (y con la cabeza, si hay seguimiento); eco por recintos (donde está la fuente);
cabina y blindaje que aíslan; torreta, motor que tose, sacudidas antes de la pérdida y viento en el fuselaje; pasos en
barro; casquillos según el suelo; chasquido supersónico en el punto de máximo acercamiento y silbido de las subsónicas;
explosiones por capas (onda, detonación, metralla, cascotes, conmoción) y munición que estalla en los vehículos que
arden; disparos automáticos a su cadencia exacta; últimas balas del cargador y cañón caliente; foley de ropa y de
cuerpo a tierra; oclusión por materiales; modo escucha; y vibración del mando según lo que pasa alrededor. Los
ambientes anclados al mundo están en ``juego/audio/ambiente_mundo.py``. Los eventos nuevos de la física se tratan con
cuidado: si les falta un campo, suena lo de antes.
"""
from __future__ import annotations

import math
import random
import time

import numpy as np

from ..audio.ambiente_mundo import AmbienteMundo
from ..audio.motor import AIRE_CLIMA, CONO_ARMA, CONO_VOZ, MotorAudio
from ..mundo import geometria as geo
from ..mundo.mapa import SUPERFICIES
from ..nucleo import registro
from ..nucleo.i18n import tr
from ..simulacion import datos

log = registro.log("audio_mundo")

PASO_ANDAR = 0.78
PASO_CORRER = 1.25
MOTOR = {"jeep": "motor_jeep", "blindado": "motor_blindado", "tanque": "motor_tanque", "caza": "motor_caza", "bombardero": "motor_bombardero",
		 "lancha": "motor_lancha", "destructor": "motor_buque", "portaaviones": "motor_portaaviones"}
SONIDO_ARMA = {"pistola_silenciada": "disparo_silenciado", "carabina": "disparo_carabina", "explosivo": "carga_colocar", "fusil": "disparo_fusil", "subfusil": "disparo_subfusil", "ametralladora": "disparo_ametralladora", "precision": "disparo_precision",
			   "pistola": "disparo_pistola", "antitanque": "disparo_lanzacohetes", "granada": "granada_lanzar", "mina": "mina_colocar",
			   "canon_tanque": "canon_tanque", "ametralladora_vehiculo": "disparo_ametralladora_pesada", "canon_caza": "disparo_avion",
			   "bomba_caza": "bomba_suelta", "bombas": "bomba_suelta", "canon_naval": "canon_naval", "canon_antiaereo": "canon_antiaereo",
			   "obus_artilleria": "canon_artilleria"}
# 1.4.9: oclusión por material. (oclusión equivalente, volumen que deja, agudos que deja): un seto casi no tapa; una
# pared de madera deja pasar medios y graves; el hormigón, solo los graves.
MATERIALES_OCLUSION = {
	"follaje": (0.25, 0.85, 0.5), "alambre": (0.05, 0.97, 0.92), "madera": (0.6, 0.6, 0.3), "adobe": (0.75, 0.5, 0.2),
	"ladrillo": (0.8, 0.45, 0.15), "piedra": (0.85, 0.42, 0.12), "hormigon": (0.95, 0.35, 0.07), "metal": (0.8, 0.45, 0.1),
	"chapa": (0.6, 0.6, 0.25), "arena": (0.7, 0.5, 0.15), "terreno": (0.95, 0.38, 0.08), "agua": (0.9, 0.4, 0.1),
}
OBSTACULO_MATERIAL = {"arbol": "follaje", "palmera": "follaje", "abeto": "follaje", "seto": "follaje", "alambrada": "alambre", "erizo": "alambre",
					  "sacos": "arena", "roca": "piedra", "bunker": "hormigon", "escombros": "piedra", "ruina": "piedra"}
# Superficie de los pasos -> casquillos y cuerpo a tierra.
CASQUILLO_SUELO = {"piedra": "piedra", "roca": "piedra", "hormigon": "piedra", "escombros": "piedra", "metal": "metal", "madera": "madera",
				   "nieve": "nieve", "barro": "barro", "tierra": "tierra", "hierba": "tierra", "arena": "tierra"}
CUERPO_SUELO = {"hierba": "hierba", "tierra": "hierba", "arena": "hierba", "nieve": "nieve", "barro": "barro", "piedra": "piedra", "roca": "piedra",
				"hormigon": "piedra", "escombros": "piedra", "madera": "piedra", "metal": "piedra"}
# Sonidos de cerca que suben en el modo escucha.
REALZABLES = ("paso_", "arrastrarse", "recarga", "cerrojo", "ropa_roce", "cambio_arma", "agacharse", "cuerpo_tierra", "casquillo", "bipode",
			  "nadar", "escalera", "salto", "aterrizaje", "hojas", "granada_rebota", "cuchillo", "culata")
# Radio de las fuentes grandes (metros).
RADIO_VEHICULO = {"tanque": 2.5, "blindado": 2.0, "jeep": 1.2, "caza": 3.0, "bombardero": 7.0, "helicoptero": 5.0, "helicoptero_ataque": 4.0,
				  "lancha": 2.0, "destructor": 12.0, "portaaviones": 25.0, "artilleria": 1.5, "antiaereo": 1.5}
RADIO_EXPLOSION = {"explosion_bomba": 10.0, "explosion_artilleria": 7.0, "explosion_vehiculo": 5.0, "explosion_objetivo": 8.0, "explosion_obus": 5.0,
				   "explosion_mortero": 4.0, "explosion_carga": 4.0, "explosion_mina": 3.0, "explosion_cohete": 3.0, "explosion_granada": 2.0}
GRANDES = ("explosion_bomba", "explosion_artilleria", "explosion_objetivo", "explosion_obus", "explosion_vehiculo", "explosion_carga",
		   "explosion_mortero", "explosion_mina", "explosion_cohete")
# Cabina cerrada: (volumen, agudos) que dejan pasar desde fuera. Un tanque apaga mucho (paso bajo hacia 1 kHz).
AISLAMIENTO = {"tanque": (0.42, 0.1), "blindado": (0.65, 0.3), "caza": (0.6, 0.25), "bombardero": (0.6, 0.25), "helicoptero_ataque": (0.62, 0.3)}


ACUFENO = "acufeno_sintetico"     # el pitido opcional tras una explosión: lo sintetiza el juego (no está en el catálogo)
CLIC_ECO = "clic_ecolocalizacion"  # el chasquido del bastón para oír los ecos: también lo sintetiza el juego
# Sonidos que devuelven las paredes cercanas (los tuyos y los de quien está a pocos metros).
REFLEJABLES = ("paso_", "disparo", "canon", "recarga", "cerrojo", "salto", "aterrizaje", "cuerpo_tierra", "agacharse", "arrastrarse",
			   "cuchillo", "culata", "escalera", "bipode", "cambio_arma")


def _paso_suave(a: float, b: float, x: float) -> float:
	t = max(0.0, min(1.0, (x - a) / (b - a)))
	return t * t * (3 - 2 * t)


AMBIENTE = {"campo": "amb_campo", "desierto": "amb_desierto", "costa": "amb_costa", "mar": "amb_mar", "bosque": "amb_bosque", "pueblo": "amb_pueblo",
			"puerto": "amb_puerto", "interior": "amb_interior", "base": "amb_base", "playa": "amb_playa", "aerodromo": "amb_aerodromo",
			"nieve": "amb_nieve", "selva": "amb_selva", "ruinas": "amb_ruinas", "montana": "amb_montana", "volcan": "amb_volcan"}



class AudioMundo:
	def __init__(self, app, mapa, jugador_id: int):
		self.app = app
		self.motor = app.motor
		self.banco = app.banco
		self.mapa = mapa
		self.jugador_id = jugador_id
		self.motores: dict = {}          # id de vehículo -> {"motor": h, "orugas": h, "agua": h, "fuego": h}
		self.pasos: dict = {}            # id de soldado -> (distancia acumulada, última posición, t)
		self.amb = None
		self.amb_clave = ""
		self.amb_lejos = None
		self.silbidos: dict = {}         # id de proyectil -> manejador
		self._ocl: dict = {}
		self.oyente = (0.0, 0.0, 0.0)
		self.rumbo = 0.0
		self.t = 0.0
		self.t_combate = -99.0
		self.motor.ocluir = self._ocluir if app.cfg.obtener("audio.oclusion", True) else None
		from ..audio.propagacion import Propagador
		self.motor.propagador = Propagador(mapa)      # 1.4.0: el sonido rodea las paredes (opción audio.propagacion)
		self.latido = None
		self.pendientes: list = []        # (t, clave, pos, cat, vol, ref, maximo): sonidos que van un instante después
		self.pasadas: dict = {}           # id de avión -> (distancia anterior, t de la última pasada)
		self.sirena = None
		self.t_sirena = -99.0
		self.t_corriendo = 0.0
		self.respiracion = None
		self.ultimo_estado: dict = {}
		self.retrasados: list = []         # (t, evento): sonidos lejanos que llegan con el retraso del sonido en el aire
		# 1.4.9
		self.rng = random.Random(11)
		self.ambiente3d = AmbienteMundo(self)
		from ..audio.reflexiones import Reflexiones
		self.reflexiones = Reflexiones(mapa)
		self.motor.recinto_de = self._recinto
		self._recintos: dict = {}
		self.rafagas: dict = {}            # (quien, arma) -> momento programado del último disparo de la ráfaga
		self.calor = 0.0                   # calor estimado del cañón de tu ametralladora fija (0 a 1)
		self._t_calor = 0.0
		self.barro = 0.0                   # barro estimado si la instantánea no lo trae
		self.posturas: dict = {}           # id de soldado -> postura anterior (cuerpo a tierra)
		self.corriendo: dict = {}          # id -> corría (roce de ropa al arrancar a correr)
		self.torretas: dict = {}           # (vehículo, asiento) -> (rumbo, t de la instantánea)
		self.tos: dict = {}                # vehículo -> momento de la siguiente tos del motor
		self.cook_off: list = []           # (t, pos, hasta): munición que estalla en un vehículo ardiendo
		self.explosiones: list = []        # (t, pos): para no repetir la onda expansiva
		self.escuchando = False
		self._t_aviso_escucha = -99.0
		self._t_vibra: dict = {}
		self.en_cabina = False
		self._rumbo_ant = None
		self._t_estado = None
		self._acufeno_listo = False

	SUAVE = {"dolor", "muerte", "impacto_carne", "trampa_punji", "aplastar"}

	def sonar(self, clave: str, pos=None, cat: str = "efectos", vol: float = 1.0, tono: float = 1.0, ref: float = 6.0, maximo: float = 800.0,
			  retrasar: bool = True, **extra):
		if clave in self.SUAVE and self.app.cfg.obtener("general.contenido_suave", False):
			return None                              # contenido suave: sin quejidos ni golpes crudos
		if clave.startswith("baston_"):
			self.ecolocalizar()                      # 1.4.9: el barrido del bastón empieza con un chasquido y sus ecos
		if retrasar and pos is not None and cat == "efectos" and not self.__dict__.get("_sin_retraso") and self.app.cfg.obtener("audio.retraso_por_distancia", True):
			d = math.dist(pos, self.oyente) if self.oyente else 0.0
			if d > 60 and len(self.pendientes) < 60:
				self.pendientes.append((self.t + d / 343.0, clave, pos, cat, vol, ref, maximo, tono, extra))   # el sonido viaja a 343 m/s
				return None
		if clave.split("#")[0].startswith(REALZABLES):
			extra.setdefault("realzable", True)
		if not isinstance(self.motor, MotorAudio):
			extra = {}
		toma = self.banco.clave(clave)
		h = self.motor.reproducir(toma, pos, cat, vol, tono, ref=ref, maximo=maximo, **extra)
		if h is not None and cat == "efectos" and extra is not None and isinstance(self.motor, MotorAudio):
			self._ecos_paredes(clave, toma, pos, vol, tono, float(extra.get("retardo", 0.0) or 0.0))
		return h

	def _ecos_paredes(self, clave: str, toma: str, pos, vol: float, tono: float, retardo: float) -> None:
		"""1.4.9: ecos de las paredes cercanas (fuentes imagen de primer orden, ``juego/audio/reflexiones.py``) para tus
		pasos, disparos y movimientos y los de quien está a pocos metros: suenan desde el lado de la pared, con su
		retraso y apagados según el material. En una cabina cerrada no hay."""
		base = clave.split("#")[0]
		if not base.startswith(REFLEJABLES) and base not in self._gritos_claves() or self.en_cabina:
			return
		if not self.app.cfg.obtener("audio.ecos_paredes", True):
			return
		fuente = self.oyente if pos is None else tuple(pos)
		if pos is not None and math.dist(fuente, self.oyente) > 10.0:
			return
		ahora = time.monotonic()
		if ahora - self.__dict__.get("_t_ecos", 0.0) < 0.07:
			return                                       # una ráfaga no se convierte en una lluvia de ecos
		self._t_ecos = ahora
		self.reflexiones.actualizar(self.oyente, self.t)
		for imagen, retraso, g, agudos in self.reflexiones.ecos(fuente, self.oyente, 3 if pos is None else 1):
			rel = self.motor.a_oyente(imagen)
			ganancia = vol * g * (0.5 if pos is None else 0.35)
			if ganancia < 0.02:
				continue
			self.motor.reproducir(toma, rel, "efectos", ganancia, tono, relativo=True, ref=500.0, maximo=1000.0, retardo=retardo + retraso,
								  hf_fijo=agudos, recinto="ninguno", bus="combate")

	def _gritos_claves(self) -> set:
		g = self.__dict__.get("_gritos_cache")
		if g is None:
			g = set()
			try:
				for nac in self.mapa.equipos.values():
					k = datos.nacion(nac.get("nacion", "")).get("grito")
					if k:
						g.add(k)
			except Exception:
				pass
			self._gritos_cache = g
		return g

	def ecolocalizar(self) -> None:
		"""El golpe del bastón (Alt+Q) también es un chasquido de ecolocalización: un clic corto de banda ancha y sus ecos
		en las paredes cercanas, como el que hacen con la lengua las personas ciegas que se orientan por el eco."""
		if not self.app.cfg.obtener("audio.ecos_paredes", True) or not isinstance(self.motor, MotorAudio) or self.en_cabina:
			return
		if self.t - self.__dict__.get("_t_eco_clic", -9.0) < 0.6:
			return
		self._t_eco_clic = self.t
		if not self.motor.tiene(CLIC_ECO):
			sr = 44100
			n = int(sr * 0.012)
			rng = np.random.default_rng(31)
			onda = rng.standard_normal(n) * np.exp(-np.arange(n) / (sr * 0.0018))
			onda = onda / (np.abs(onda).max() or 1.0) * 0.8
			self.motor.registrar(CLIC_ECO, (onda * 32767).astype(np.int16), sr)
		self.motor.reproducir(CLIC_ECO, None, "efectos", 0.35, 1.0, recinto="ninguno")
		self.reflexiones.actualizar(self.oyente, self.t, forzar=True)
		for imagen, retraso, g, agudos in self.reflexiones.ecos(self.oyente, self.oyente):
			self.motor.reproducir(CLIC_ECO, self.motor.a_oyente(imagen), "efectos", 0.35 * g, 1.0, relativo=True, ref=500.0, maximo=1000.0,
								  retardo=retraso, hf_fijo=agudos, recinto="ninguno", bus="combate")

	def hay(self, *claves) -> str | None:
		"""La primera clave con sonido (la nueva y, si no está todavía, la de antes). None si ninguna."""
		for k in claves:
			if k and self.banco.variantes.get(k):
				return k
		return None

	def _ocluir(self, pos):
		clave = (int(pos[0] // 3), int(pos[1] // 3), int(pos[2] // 3), int(self.oyente[0] // 3), int(self.oyente[1] // 3), int(self.oyente[2] // 3))
		ahora = self.t
		v = self._ocl.get(clave)
		if v is not None and ahora - v[1] < 0.4:
			return v[0]
		if len(self._ocl) > 400:
			self._ocl.clear()
		p0, p1 = (self.oyente[0], self.oyente[1], self.oyente[2]), (pos[0], pos[1], pos[2] + 1.0)
		if self.app.cfg.obtener("audio.oclusion_materiales", True):
			o = self._ocluir_material(p0, p1)
		else:
			o = 0.0 if self.mapa.vision(p0, p1, humo=False) else 1.0
		self._ocl[clave] = (o, ahora)
		return o

	def _ocluir_material(self, p0, p1):
		"""Oclusión según lo que corta el rayo: (oclusión, volumen, agudos). Sin nada en medio, 0."""
		golpe = self.mapa.rayo(p0, p1, paso=3.0)
		if golpe is None:
			return 0.0
		_t, tipo, obj = golpe
		if tipo in ("terreno", "agua"):
			mat = tipo
		elif tipo == "obstaculo":
			mat = OBSTACULO_MATERIAL.get(getattr(obj, "tipo", ""), getattr(obj, "material", "madera"))
			if getattr(obj, "tipo", "") == "muro":
				mat = getattr(obj, "material", "piedra")
		else:
			mat = getattr(obj, "material", "piedra")
		return MATERIALES_OCLUSION.get(mat, MATERIALES_OCLUSION["piedra"])

	def _recinto(self, pos) -> str:
		"""Si un punto está dentro de un edificio (para mandar su eco a la ranura de interior)."""
		clave = (int(pos[0] // 3), int(pos[1] // 3), int(pos[2] // 3))
		v = self._recintos.get(clave)
		if v is not None:
			return v
		if len(self._recintos) > 2000:
			self._recintos.clear()
		e = self.mapa.edificio_en(pos[0], pos[1])
		r = "interior" if e is not None and pos[2] < e.techo - 0.3 else "exterior"
		self._recintos[clave] = r
		return r

	# ------------------------------------------------------------------ cada fotograma
	def actualizar(self, estado: dict, dt: float, oyente, rumbo: float) -> None:
		self.t += dt
		self.ultimo_estado = estado
		self.oyente = tuple(oyente)
		self.rumbo = rumbo
		yo = estado.get("yo") or {}
		cab, alab, vel = self._orientacion(yo, estado)
		if isinstance(self.motor, MotorAudio):
			self.motor.oyente(oyente, rumbo, cab, alab, vel)
		else:
			self.motor.oyente(oyente, rumbo)
		self._recintos_y_cabina(yo, estado)
		self._ambiente(yo)
		self._pasos(estado, yo, dt)
		self._motores(estado, yo)
		self._proyectiles(estado)
		self._salud(yo)
		self._pasadas_y_sirena(estado, yo)
		self._respiracion(yo, dt)
		self._gritos_nacionales(estado, yo)
		self._secretos_que_suenan(yo)
		fuegos = self.__dict__.get("_fuegos")
		if fuegos:
			for item in [f for f in fuegos if f[0] <= self.t]:
				self.motor.parar(item[1])
				fuegos.remove(item)

		for item in [x for x in self.retrasados if x[0] <= self.t]:
			self.retrasados.remove(item)
			self.evento(item[1])
		for item in [x for x in self.pendientes if x[0] <= self.t]:
			self.pendientes.remove(item)
			extra = item[8] if len(item) > 8 else {}
			self.sonar(item[1], item[2], item[3], item[4], item[7] if len(item) > 7 else 1.0, ref=item[5], maximo=item[6], retrasar=False, **extra)
		self._mezcla_de_combate()
		try:
			self._realismo(estado, yo, dt)
		except Exception:
			log.debug("Fallo en el realismo del sonido", exc_info=True)

	# ------------------------------------------------------------------ 1.4.9: orientación, recintos, cabina y extras
	def mi_vehiculo(self, estado: dict | None = None):
		yo = (estado or self.ultimo_estado).get("yo") or {}
		vid = yo.get("vehiculo")
		if vid is None:
			return None
		return next((v for v in (estado or self.ultimo_estado).get("vehiculos", []) if v["id"] == vid), None)

	@staticmethod
	def vector_vehiculo(v: dict) -> tuple[float, float, float]:
		"""Velocidad de un vehículo en el mundo (m/s) con su rumbo, cabeceo y velocidad vertical."""
		r = math.radians(float(v.get("rumbo", 0.0)))
		c = math.radians(float(v.get("cabeceo", 0.0)))
		vel = float(v.get("vel", 0.0))
		vz = float(v.get("vz", vel * math.sin(c)))
		h = vel * math.cos(c)
		return (h * math.sin(r), h * math.cos(r), vz)

	def _orientacion(self, yo: dict, estado: dict):
		"""Cabeceo, alabeo y velocidad del oído: a pie, la mira; en una torreta, la del arma; pilotando, la del avión."""
		v = self.mi_vehiculo(estado)
		if v is None:
			return float(yo.get("cabeceo", 0.0) or 0.0), 0.0, None
		asiento = int(yo.get("asiento", 0) or 0)
		d = datos.vehiculos().get(v["tipo"], {})
		ad = (d.get("asientos") or [{}])[asiento] if asiento < len(d.get("asientos") or []) else {}
		vel = self.vector_vehiculo(v)
		if ad.get("torreta"):
			a = v.get("asientos", [])[asiento] if asiento < len(v.get("asientos", [])) else None
			return (float(a[2]) if a else 0.0), 0.0, vel
		return float(v.get("cabeceo", 0.0)), float(v.get("alabeo", 0.0)), vel

	def _recintos_y_cabina(self, yo: dict, estado: dict) -> None:
		"""Dónde estás para el eco (exterior, interior o cabina) y cuánto aísla tu vehículo."""
		cfg = self.app.cfg
		x, y, z = self.oyente
		e = self.mapa.edificio_en(x, y)
		dentro = e is not None and z < e.techo - 0.3
		tipo_interior = "piedra"
		if e is not None:
			t = str(getattr(e, "tipo", "") or "")
			tipo_interior = "iglesia" if any(k in t for k in ("iglesia", "capilla", "catedral", "templo", "pagoda")) else \
				("hormigon" if "bunker" in t else str(getattr(e, "material", "piedra") or "piedra"))
		cabina = None
		tipo_cabina = "blindado"
		v = self.mi_vehiculo(estado)
		if v is not None and cfg.obtener("audio.cabina", True):
			d = datos.vehiculos().get(v["tipo"], {})
			base = datos.tipo_base(v["tipo"])
			asiento = int(yo.get("asiento", 0) or 0)
			asientos = d.get("asientos") or []
			protegido = bool(asientos[asiento].get("protegido")) if asiento < len(asientos) else False
			if protegido and base in AISLAMIENTO and (base != "blindado" or int(d.get("blindaje", 0) or 0) >= 1):
				cabina = AISLAMIENTO[base]
				tipo_cabina = "avion" if d.get("categoria") == "aire" else "blindado"
		self.en_cabina = cabina is not None
		if isinstance(self.motor, MotorAudio):
			self.motor.cabina = cabina
			self.motor.poner_recintos("cabina" if cabina else "interior" if dentro else "exterior", tipo_interior, tipo_cabina)
			from ..simulacion import clima as _clima
			c = estado.get("clima", "despejado")
			if c not in AIRE_CLIMA:
				c = _clima.base(c)
			self.motor.clima_aire = AIRE_CLIMA.get(c, 1.0)

	def _vibrar(self, tipo: str, fuerte: float, debil: float, ms: int, lado: float = 0.0, cada: float = 0.15) -> None:
		"""Vibración del entorno (opción mando.vibracion_entorno): con lado (-1 izquierda, 1 derecha) vibra más ese
		motor del mando (el izquierdo es el grave y fuerte; el derecho, el agudo)."""
		mando = getattr(self.app, "mando", None)
		if mando is None or not self.app.cfg.obtener("mando.vibracion_entorno", True):
			return
		if self.t - self._t_vibra.get(tipo, -99.0) < cada:
			return
		self._t_vibra[tipo] = self.t
		if lado:
			fuerte, debil = fuerte * (1.0 if lado < 0 else 0.35), debil * (1.0 if lado > 0 else 0.35)
		k = float(self.app.cfg.obtener("mando.vibracion_intensidad", 1.0))
		try:
			mando.vibrar(min(1.0, fuerte * k), min(1.0, debil * k), int(ms))
		except Exception:
			log.debug("Sin vibración", exc_info=True)

	def _lado(self, pos) -> float:
		if pos is None:
			return 0.0
		rel = self.motor.a_oyente(pos) if hasattr(self.motor, "a_oyente") else geo.a_relativo(self.oyente, self.rumbo, pos)
		d = math.hypot(rel[0], rel[1]) or 1.0
		return max(-1.0, min(1.0, rel[0] / d))

	def _escuchar(self, yo: dict) -> None:
		"""Modo escucha: mantener la tecla (o el botón) estando quieto y agachado o tumbado."""
		tk = getattr(self.app, "teclado", None)
		pulsada = False
		try:
			if tk is not None and "escuchar" in tk.acciones:
				est = self.app.estado_teclas() if hasattr(self.app, "estado_teclas") else None
				pulsada = tk.pulsada("escuchar", est)
		except Exception:
			pulsada = False
		mando = getattr(self.app, "mando", None)
		if not pulsada and mando is not None and getattr(mando, "activo", False):
			try:
				from .mando import MODIFICADOR
				ctx = "vehiculo" if yo.get("vehiculo") is not None else "pie"
				botones = [b for b, a in mando.asignacion(ctx).items() if a == "escuchar"]
				segunda = [b for b, a in mando.asignacion("segunda").items() if a == "escuchar"]
				pulsada = any(b in mando.pulsados for b in botones) or (MODIFICADOR in mando.pulsados and any(b in mando.pulsados for b in segunda))
			except Exception:
				pulsada = False
		quieto = bool(yo) and yo.get("vivo") and yo.get("vehiculo") is None and float(yo.get("vel", 0) or 0) < 0.4
		valido = quieto and yo.get("postura") in ("agachado", "tumbado")
		if pulsada and not valido and not self.escuchando and self.t - self._t_aviso_escucha > 4.0:
			self._t_aviso_escucha = self.t
			self.app.voz.aviso(tr("Para escuchar, quédate quieto y agachado o cuerpo a tierra."), 1, 3)
		activo = bool(pulsada and valido)
		if activo != self.escuchando:
			self.escuchando = activo
			if activo:
				self.sonar(self.hay("ropa_roce") or "agacharse", None, "efectos", 0.15)
		self.motor.mezcla.escucha_objetivo = 1.0 if activo else 0.0

	def _realismo(self, estado: dict, yo: dict, dt: float) -> None:
		"""Lo que se revisa cada fotograma: ambientes anclados, modo escucha, calor del cañón, munición que estalla,
		tanques que se acercan (vibración) y el roce de la ropa al girar deprisa."""
		combate = self.t - self.t_combate < 20
		ll = self.__dict__.get("_llamadas")
		if ll:
			for item in [x for x in ll if x[0] <= self.t]:
				ll.remove(item)
				item[1]()
		self.ambiente3d.actualizar(dt, yo, estado, combate, self.en_cabina)
		self._escuchar(yo)
		# Barro: el de la instantánea o una estimación con el tiempo que lleva lloviendo.
		if "barro" in estado:
			self.barro = float(estado.get("barro") or 0.0)
		else:
			c = estado.get("clima", "despejado")
			tasa = {"lluvia": 0.5, "tormenta": 1.0}.get(c, -0.1)
			self.barro = max(0.0, min(1.0, self.barro + tasa * dt / 60.0))
		# Calor del cañón (ametralladora de nido): se enfría solo; por encima del 75 %, siseo (y vapor si llueve).
		self.calor = max(0.0, self.calor - dt * 6.0 / 150.0)
		h = self.__dict__.get("_siseo")
		if self.calor > 0.75 and self.app.cfg.obtener("audio.detalles_armas", True) and self.hay("arma_caliente_siseo"):
			lluvia = estado.get("clima") in ("lluvia", "tormenta")
			vol = 0.15 + 0.5 * (self.calor - 0.75) / 0.25 + (0.15 if lluvia else 0.0)
			if not self.motor.sonando(h):
				self._siseo = self.motor.reproducir(self.banco.clave("arma_caliente_siseo"), (0.0, 0.6, -0.2), "efectos", vol, 0.85 if lluvia else 1.0,
													bucle=True, relativo=True)
			else:
				self.motor.ajustar(h, vol)
		elif h is not None:
			self.motor.parar(h)
			self._siseo = None
		# Munición que estalla en los vehículos que arden.
		for item in list(self.cook_off):
			t, pos, hasta = item
			if self.t >= hasta:
				self.cook_off.remove(item)
			elif self.t >= t:
				self.cook_off.remove(item)
				clave = self.hay("cook_off", "impacto_metal")
				if clave:
					self.sonar(clave, pos, "efectos", self.rng.uniform(0.5, 1.0), self.rng.uniform(0.85, 1.2), ref=8.0, maximo=600.0, radio=2.0)
				if self.t + 0.3 < hasta:
					self.cook_off.append((self.t + self.rng.uniform(0.25, 2.2), pos, hasta))
		# Tanques enemigos que se acercan: un temblor grave en el mando.
		mi_eq = yo.get("equipo")
		for v in estado.get("vehiculos", []):
			if v.get("destruido") or v.get("equipo") == mi_eq or datos.tipo_base(v["tipo"]) not in ("tanque", "blindado"):
				continue
			d = math.dist(v["pos"], self.oyente)
			if d < 50 and abs(float(v.get("vel", 0))) > 1.0:
				self._vibrar("tanque", 0.35 * (1 - d / 50), 0.0, 160, cada=0.7)
				break
		# Roce de la ropa al girar deprisa (tu soldado, a pie).
		if yo and yo.get("vivo") and yo.get("vehiculo") is None and self._rumbo_ant is not None and dt > 0:
			giro = abs(geo.dif_angulo(self._rumbo_ant, self.rumbo)) / dt
			if giro > 160 and self.t - self.__dict__.get("_t_roce", -9.0) > 1.2 and self.app.cfg.obtener("audio.foley", True):
				self._t_roce = self.t
				clave = self.hay("ropa_roce")
				if clave:
					self.sonar(clave, None, "efectos", 0.25)
		self._rumbo_ant = self.rumbo
		if len(self.explosiones) > 20:
			self.explosiones = [x for x in self.explosiones if self.t - x[0] < 1.0]

	def _mezcla_de_combate(self) -> None:
		"""Simplificar la mezcla (opción de audio): en combate, el ambiente y la música se apartan para oír lo importante."""
		cfg = self.app.cfg
		combate = self.t - self.t_combate < 6
		self.motor.en_combate = combate
		if not cfg.obtener("audio.simplificar_mezcla", False):
			return
		musica = getattr(self.app, "musica", None)
		if musica is not None and combate != getattr(self, "_musica_baja", False):
			self._musica_baja = combate
			base = float(cfg.obtener("audio.volumen_musica", 0.45))
			musica.poner_volumen(base * (0.35 if combate else 1.0))

	def indicar(self, que: str, pos) -> None:
		"""Indicador visual de sonidos (opción de pantalla): flecha hacia donde ha sonado y qué ha sido."""
		if not pos or not self.app.cfg.obtener("pantalla.indicador_sonidos", False):
			return
		rel = geo.dif_angulo(self.rumbo, geo.rumbo_hacia(self.oyente[0], self.oyente[1], pos[0], pos[1]))
		flechas = ["↑", "↗", "→", "↘", "↓", "↙", "←", "↖"]
		f = flechas[int(((rel % 360) + 22.5) // 45) % 8]
		self.app.indicar_sonido(f"{f} {que}")

	def marcar_lado(self, pos) -> None:
		"""Con sonido mono, de qué lado viene una amenaza: un tono más agudo a la derecha y más grave a la izquierda, o la
		palabra (opción audio.lado_en_mono)."""
		cfg = self.app.cfg
		modo = cfg.obtener("audio.lado_en_mono", "tono")
		if not cfg.obtener("audio.mono", False) or modo == "nada" or not pos or self.t - getattr(self, "_t_lado", -9) < 1.0:
			return
		rel = geo.dif_angulo(self.rumbo, geo.rumbo_hacia(self.oyente[0], self.oyente[1], pos[0], pos[1]))
		if abs(rel) < 20 or abs(rel) > 160:
			return
		self._t_lado = self.t
		derecha = rel > 0
		if modo == "voz":
			self.app.voz.aviso(tr("derecha") if derecha else tr("izquierda"), 1, 3)
		else:
			self.motor.reproducir(self.banco.clave("ui_ajuste"), None, "navegacion", 0.7, 1.45 if derecha else 0.7)

	def _ambiente(self, yo: dict) -> None:
		x, y, z = self.oyente
		amb = self.mapa.ambiente(x, y, z)
		v = None
		if yo.get("vehiculo") is not None:
			pass
		clave = AMBIENTE.get(amb) or (f"amb_{amb}" if self.banco.variantes.get(f"amb_{amb}") else "amb_campo")

		if z > 60:
			clave = "amb_mar" if self.mapa.es_agua(x, y) else "amb_campo"
		anclados = self.app.cfg.obtener("audio.ambientes_anclados", True)
		if clave != self.amb_clave or anclados != getattr(self, "_amb_anclado", None):
			if self.amb is not None:
				self.motor.parar(self.amb)
			# 1.4.9: la cama del lugar, en estéreo anclado al mundo (al girarte, el bosque no gira contigo).
			extra = {"estereo": True} if anclados and isinstance(self.motor, MotorAudio) else {}
			self.amb = self.motor.reproducir(clave, None, "ambiente", 0.55, 1.0, bucle=True, **extra)
			self.amb_clave = clave
			self._amb_anclado = anclados
			self.motor.poner_entorno(amb if amb in ("interior", "pueblo", "bosque", "puerto", "base", "desierto", "mar", "playa", "aerodromo", "costa", "nieve", "selva", "ruinas", "montana", "volcan") else "campo")
		del v
		self._clima(estado_extra=getattr(self, "ultimo_estado", {}))
		combate = self.t - self.t_combate < 20
		if anclados:
			if self.amb_lejos is not None:              # la batalla lejana la pone el ambiente anclado, en su dirección
				self.motor.parar(self.amb_lejos)
				self.amb_lejos = None
		elif combate and self.amb_lejos is None:
			self.amb_lejos = self.motor.reproducir("amb_batalla_lejana", None, "ambiente", 0.25, 1.0, bucle=True)
		elif not combate and self.amb_lejos is not None:
			self.motor.parar(self.amb_lejos)
			self.amb_lejos = None

	def _clima(self, estado_extra: dict) -> None:
		"""Lluvia, tormenta con truenos y los grillos de la noche, además del ambiente del lugar."""
		hora, clima = estado_extra.get("hora", "dia"), estado_extra.get("clima", "despejado")
		if clima not in ("despejado", "lluvia", "tormenta", "viento", "nieve", "niebla"):
			from ..simulacion import clima as _clima           # 1.4.0: un estado de un mod suena como su estado de serie
			clima = _clima.base(clima)
		dentro = self.amb_clave == "amb_interior"
		quiero = []
		cfg = self.app.cfg
		# 1.4.9: con los ambientes anclados, la lluvia depende del refugio y la noche es la fauna (ambiente_mundo.py).
		if clima in ("lluvia", "tormenta") and not cfg.obtener("audio.ambientes_anclados", True):
			quiero.append(("lluvia", "amb_lluvia", 0.35 if dentro else 0.7))
		if hora == "noche" and not dentro and not cfg.obtener("audio.fauna", True):
			quiero.append(("noche", "amb_noche", 0.4))
		if clima in ("viento", "nieve") and not dentro:
			quiero.append(("viento", "viento_altura", 0.4))
		if not hasattr(self, "_capas"):
			self._capas = {}
		claves = {q[0] for q in quiero}
		for nombre, h in list(self._capas.items()):
			if nombre not in claves:
				self.motor.parar(h)
				del self._capas[nombre]
		for nombre, clave, vol in quiero:
			if nombre not in self._capas or not self.motor.sonando(self._capas[nombre]):
				self._capas[nombre] = self.motor.reproducir(self.banco.clave(clave), None, "ambiente", vol, 1.0, bucle=True)
			else:
				self.motor.ajustar(self._capas[nombre], vol)
		if clima == "tormenta" and self.t >= getattr(self, "_t_trueno", 0):
			import random as _r
			self._t_trueno = self.t + _r.uniform(12, 40)
			if self.t > 5:
				a = _r.uniform(0, math.tau)
				d = _r.uniform(800, 3000)
				p = (self.oyente[0] + math.cos(a) * d, self.oyente[1] + math.sin(a) * d, 400.0)
				self.sonar("trueno", p, "ambiente", 1.0, ref=600.0, maximo=8000.0)

	def _pasos(self, estado: dict, yo: dict, dt: float) -> None:
		todos = list(estado.get("soldados", []))
		if yo:
			todos.append(yo)
		vistos = set()
		foley = self.app.cfg.obtener("audio.foley", True)
		lluvia = estado.get("clima") in ("lluvia", "tormenta")
		for s in todos:
			if not s.get("vivo") or s.get("vehiculo") is not None or s.get("cayendo"):
				continue
			sid = s["id"]
			vistos.add(sid)
			pos = s["pos"]
			if foley:
				self._foley_soldado(s, sid == self.jugador_id)
			acc, ult = self.pasos.get(sid, (0.0, pos))
			d = math.hypot(pos[0] - ult[0], pos[1] - ult[1])
			if d > 6:
				d = 0.0                      # teletransporte o aparición
			acc += d
			vel = s.get("vel", 0)
			umbral = PASO_CORRER if vel > 4.2 else PASO_ANDAR
			if s.get("postura") == "tumbado":
				umbral = 1.0
			if acc >= umbral:
				acc = 0.0
				mio = sid == self.jugador_id
				if s.get("nadando"):
					clave = "nadar"
				elif s.get("postura") == "tumbado":
					clave = "arrastrarse"
				else:
					_, sup = self.mapa.suelo(pos[0], pos[1], pos[2] + 0.5)
					suelo = SUPERFICIES.get(sup, ("tierra", ""))[0]
					propio = (self.mapa.ficha.get("pasos") or {}).get(suelo)   # un mapa puede cambiar los pasos: {"nieve": "paso_hielo"}
					clave = propio if propio and self.banco.variantes.get(propio) else "paso_" + suelo
					# 1.4.9: con barro (más de 0,3) la tierra y la hierba se vuelven barro; con lluvia, a veces chapotean.
					if foley and suelo in ("tierra", "hierba") and not propio and self.banco.variantes.get("paso_barro"):
						if self.barro > 0.3 or (lluvia and self.rng.random() < 0.45):
							clave = "paso_barro"

				vol = 0.55 if mio else 0.75
				if not mio:                   # 1.4.0: la lluvia, la tormenta y el viento tapan los pasos de los demás
					c = estado.get("clima", "despejado")
					if c not in ("despejado", "lluvia", "tormenta", "viento", "nieve", "niebla"):
						from ..simulacion import clima as _clima
						c = _clima.base(c)
					vol *= {"lluvia": 0.6, "tormenta": 0.4, "viento": 0.8, "nieve": 0.8}.get(c, 1.0)
				if s.get("postura") == "agachado":
					vol *= 0.55
				if vel > 4.2:
					vol *= 1.25
				p = (pos[0], pos[1], pos[2]) if not mio else None
				self.sonar(clave, p, "efectos", vol, ref=3.0, maximo=60.0)
			self.pasos[sid] = (acc, pos)
		for k in [k for k in self.pasos if k not in vistos]:
			del self.pasos[k]
		for k in [k for k in self.posturas if k not in vistos]:
			self.posturas.pop(k, None)
			self.corriendo.pop(k, None)

	def _suelo_de(self, pos) -> str:
		_, sup = self.mapa.suelo(pos[0], pos[1], pos[2] + 0.5)
		suelo = SUPERFICIES.get(sup, ("tierra", ""))[0]
		if suelo in ("tierra", "hierba") and self.barro > 0.3:
			return "barro"
		return suelo

	def _foley_soldado(self, s: dict, mio: bool) -> None:
		"""Roce de ropa al echar a correr y caída cuerpo a tierra según el suelo (y el bípode si llevas ametralladora)."""
		sid = s["id"]
		pos = s["pos"]
		d = 0.0 if mio else math.dist(pos, self.oyente)
		postura = s.get("postura", "pie")
		antes = self.posturas.get(sid)
		self.posturas[sid] = postura
		if antes is not None and antes != "tumbado" and postura == "tumbado" and d < 30:
			suelo = CUERPO_SUELO.get(self._suelo_de(pos), "hierba")
			clave = self.hay(f"cuerpo_tierra_{suelo}", "agacharse")
			if clave:
				self.sonar(clave, None if mio else tuple(pos), "efectos", 0.7 if mio else 0.6, ref=3.0, maximo=40.0, retrasar=False)
			if mio and datos.arma(s.get("arma", "")).get("arquetipo") == "ametralladora" and self.hay("bipode"):
				self.despues(0.45, "bipode", None, "efectos", 0.6)
		corre = float(s.get("vel", 0) or 0) > 4.2
		if corre and not self.corriendo.get(sid) and d < 15 and self.t - self.__dict__.get("_t_roce", -9.0) > 0.6:
			self._t_roce = self.t
			clave = self.hay("ropa_roce")
			if clave:
				self.sonar(clave, None if mio else tuple(pos), "efectos", 0.3 if mio else 0.4, ref=2.0, maximo=20.0, retrasar=False)
		self.corriendo[sid] = corre

	# El motor y el viento de tu propio vehículo suenan pegados a ti: mientras habla el lector bajan a la mitad (además de
	# la atenuación general), para que se le entienda al despegar o acelerar (foro, 1.4.5). Sube y baja suave.
	CABINA_HABLA = 0.5
	CABINA_DISPARO = 0.6        # 1.4.7 (foro): la M60 de la puerta del Huey no se oía entre el rotor y el viento

	def _de_arma(self, sonido: str, arma: str, otra: str | None = None) -> str | None:
		f = getattr(self.banco, "de_arma", None)
		return f(sonido, arma, otra) if f else (otra if otra in self.banco.variantes else sonido if sonido in self.banco.variantes else None)

	def _factor_cabina(self) -> float:
		import time as _time
		voz = getattr(self.app, "voz", None)
		hablando = voz is not None and _time.monotonic() < float(getattr(voz, "ocupada_hasta", 0.0) or 0.0)
		objetivo = self.CABINA_HABLA if hablando else 1.0
		if self.t - self.__dict__.get("t_mi_disparo", -9.0) < 0.35:
			objetivo = min(objetivo, self.CABINA_DISPARO)     # disparando desde tu vehículo, el motor se aparta un poco
		ahora = self.t
		dt = max(0.0, min(0.25, ahora - getattr(self, "_t_cabina", ahora)))
		self._t_cabina = ahora
		f = getattr(self, "_f_cabina", 1.0)
		vel = 1.0 / 0.08 if objetivo < f else 1.0 / 0.5      # baja en unas centésimas, vuelve en medio segundo
		f += (objetivo - f) * min(1.0, dt * vel)
		self._f_cabina = f
		return f

	def _motores(self, estado: dict, yo: dict) -> None:
		vistos = set()
		mi_veh = yo.get("vehiculo") if yo else None
		self._en_vehiculo = mi_veh is not None
		cabina = self._factor_cabina()
		for v in estado.get("vehiculos", []):
			vid = v["id"]
			tipo = v["tipo"]
			d = datos.vehiculos().get(tipo, {})
			clave = d.get("motor") or MOTOR.get(datos.tipo_base(tipo))
			if v.get("destruido"):
				continue
			ocupado = any(a[0] is not None for a in v.get("asientos", []))
			vel = abs(v.get("vel", 0.0))
			if not clave or not (ocupado or vel > 0.5 or tipo == "portaaviones" or (d.get("categoria") == "aire" and not v.get("en_suelo"))):
				continue
			vistos.add(vid)
			h = self.motores.setdefault(vid, {})
			vmax = float(d.get("velocidad_max", 10)) or 10.0
			if d.get("categoria") == "aire":
				tono = 0.65 + 0.55 * v.get("acel", 0) + 0.35 * min(1.0, vel / vmax)
				vol = 0.6 + 0.4 * v.get("acel", 0)
			else:
				tono = 0.75 + 0.75 * min(1.0, vel / vmax)
				vol = 0.65 + 0.35 * min(1.0, vel / vmax)
			mio = vid == mi_veh
			pos = tuple(v["pos"])
			ref = 12.0 if d.get("categoria") in ("aire", "agua") else 8.0
			maximo = 2500.0 if d.get("categoria") == "aire" else 900.0
			if tipo == "portaaviones":
				ref, maximo, vol = 25.0, 600.0, 0.6
			if mio:
				p_rel = (0.0, 0.6, -0.4)
				vol *= (0.55 if d.get("categoria") == "aire" else 0.7) * cabina    # el avión, a plena potencia, tapaba al lector
			# 1.4.9: el motor que tose (menos del 35 % de vida) pierde fuerza un instante en cada tos.
			vol *= self._tos_motor(v, d, h, pos, mio)
			base = datos.tipo_base(tipo)
			vec = self.vector_vehiculo(v)
			es_motor = isinstance(self.motor, MotorAudio)
			if not self.motor.sonando(h.get("motor")):
				extra = {"radio": RADIO_VEHICULO.get(base, 2.0), "vel": None if mio else vec} if es_motor else {}
				h["motor"] = self.motor.reproducir(clave, p_rel if mio else pos, "vehiculos", vol, tono, bucle=True, relativo=mio,
												   ref=ref, maximo=maximo, **extra)
			else:
				if es_motor and not mio:
					self.motor.mover(h["motor"], pos, vel=vec)
				else:
					self.motor.mover(h["motor"], p_rel if mio else pos)
				self.motor.ajustar(h["motor"], vol, tono)
				s = self.motor.sonidos.get(h["motor"])
				if s is not None:
					s.relativo = mio
					if mio:
						s.vel = None
			fc = cabina if mio else 1.0
			if d.get("locomocion") == "oruga":
				self._bucle_aux(h, "orugas", "orugas", pos, mio, min(1.0, vel / 4) * 0.8 * fc, 0.8 + vel / vmax * 0.5)
			if d.get("categoria") == "agua":
				self._bucle_aux(h, "agua", "olas_casco", pos, mio, (0.3 + min(1.0, vel / vmax) * 0.6) * fc, 0.9 + vel / vmax * 0.3)
			detalles = self.app.cfg.obtener("audio.detalles_vehiculos", True)
			if d.get("categoria") == "aire" and mio and not v.get("en_suelo"):
				if detalles:
					# 1.4.9: el aire sobre el fuselaje sube de intensidad y tono con la velocidad.
					r = min(1.0, vel / vmax)
					self._bucle_aux(h, "viento", self.hay("viento_fuselaje", "viento_altura") or "viento_altura", pos, True, (0.06 + 0.5 * r ** 1.5) * fc,
									0.75 + 0.6 * r)
					self._sacudidas(h, d, vel, fc)
				else:
					self._bucle_aux(h, "viento", "viento_altura", pos, True, min(1.0, vel / vmax) * 0.45 * fc, 0.8 + vel / vmax * 0.5)
			elif "sacudidas" in h:
				self.motor.parar(h.pop("sacudidas"))
			if detalles:
				self._torreta(v, d, h, pos, mio, estado.get("t"))
			if v.get("llamas"):
				self._bucle_aux(h, "fuego", "vehiculo_llamas", pos, mio, 0.8, 1.0)
		for vid in [k for k in self.motores if k not in vistos]:
			for n, hh in self.motores[vid].items():
				if not n.startswith("_"):
					self.motor.parar(hh)
			del self.motores[vid]

	def _tos_motor(self, v: dict, d: dict, h: dict, pos, mio: bool) -> float:
		"""Motor muy dañado (menos del 35 % de vida): tose y petardea de vez en cuando. Devuelve cuánto baja el motor."""
		if not self.app.cfg.obtener("audio.detalles_vehiculos", True):
			return 1.0
		vmax = float(d.get("vida", 0) or 0)
		if vmax <= 0:
			return 1.0
		frac = float(v.get("vida", vmax)) / vmax
		if frac >= 0.35 or (not mio and math.dist(v["pos"], self.oyente) > 250):
			return 1.0
		vid = v["id"]
		sig = self.tos.get(vid)
		if sig is None:
			self.tos[vid] = self.t + self.rng.uniform(0.5, 2.0)
			return 1.0
		if self.t >= sig:
			self.tos[vid] = self.t + self.rng.uniform(0.6, 1.5 + 6.0 * frac)      # cuanto peor, más seguido
			h["_tos"] = self.t
			clave = self.hay("motor_tos")
			if clave:
				self.sonar(clave, (0.0, 0.8, -0.3) if mio else tuple(pos), "vehiculos", 0.7, self.rng.uniform(0.9, 1.1), ref=8.0, maximo=300.0,
						   retrasar=False)
		return 0.55 if self.t - h.get("_tos", -9.0) < 0.3 else 1.0

	def _sacudidas(self, h: dict, d: dict, vel: float, fc: float) -> None:
		"""Cerca de la velocidad de pérdida el fuselaje traquetea, antes de que suene la alarma."""
		if d.get("locomocion") == "helicoptero":
			return
		vmin = float(d.get("velocidad_min", 38) or 38)
		k = max(0.0, min(1.0, (vmin * 1.35 - abs(vel)) / (vmin * 0.35)))
		clave = self.hay("avion_buffeting")
		if k > 0.02 and clave:
			self._bucle_aux(h, "sacudidas", clave, None, True, (0.15 + 0.6 * k) * fc, 0.9 + 0.2 * k)
			self._vibrar("sacudidas", 0.15 + 0.35 * k, 0.1, 140, cada=0.2)
		elif "sacudidas" in h:
			self.motor.parar(h.pop("sacudidas"))

	def _torreta(self, v: dict, d: dict, h: dict, pos, mio: bool, t_estado) -> None:
		"""El giro de la torreta suena con fuerza proporcional a su velocidad de giro."""
		asientos_d = d.get("asientos") or []
		if not any(isinstance(a, dict) and a.get("torreta") for a in asientos_d) or d.get("categoria") == "aire":
			return
		if not mio and math.dist(v["pos"], self.oyente) > 80:
			if "torreta" in h:
				self.motor.parar(h.pop("torreta"))
			return
		vel_max = 0.0
		for i, a in enumerate(v.get("asientos", [])):
			if i >= len(asientos_d) or not asientos_d[i].get("torreta") or a[0] is None:
				continue
			k = (v["id"], i)
			antes = self.torretas.get(k)
			if t_estado is None:
				t_estado = self.t
			if antes is not None and t_estado > antes[1]:
				w = abs(geo.dif_angulo(antes[0], float(a[1]))) / max(1e-3, t_estado - antes[1])
				self.torretas[k] = (float(a[1]), t_estado, w)
				vel_max = max(vel_max, w)
			elif antes is not None:
				vel_max = max(vel_max, antes[2] if len(antes) > 2 else 0.0)
			else:
				self.torretas[k] = (float(a[1]), t_estado, 0.0)
		vol = min(1.0, vel_max / 25.0) * 0.55
		if vel_max < 1.0:
			vol = 0.0
		self._bucle_aux(h, "torreta", "torreta", pos, mio, vol, 0.85 + 0.35 * min(1.0, vel_max / 40.0))

	def _bucle_aux(self, h: dict, nombre: str, clave: str, pos, mio: bool, vol: float, tono: float) -> None:
		if vol < 0.02:
			if nombre in h:
				self.motor.parar(h.pop(nombre))
			return
		p = (0.0, 0.0, -0.5) if mio else pos
		if not self.motor.sonando(h.get(nombre)):
			h[nombre] = self.motor.reproducir(clave, p, "vehiculos", vol, tono, bucle=True, relativo=mio, ref=8.0, maximo=400.0)
		else:
			self.motor.mover(h[nombre], p)
			self.motor.ajustar(h[nombre], vol, tono)

	def _proyectiles(self, estado: dict) -> None:
		vistos = set()
		for p in estado.get("proyectiles", []):
			pid = p["id"]
			vistos.add(pid)
			if p.get("arma") == "explosivo":
				mecha = float(p.get("mecha", 5))
				intervalo = 1.0 if mecha > 3 else 0.35
				ult = self.silbidos.get(pid, -99.0)
				if self.t - ult >= intervalo:
					self.silbidos[pid] = self.t
					self.motor.reproducir(self.banco.clave("carga_tic"), tuple(p["pos"]), "navegacion", 0.8, ref=4.0, maximo=120.0)
				continue
			fam = datos.generico(p.get("arma", ""))
			if fam == "granada":
				continue
			# 1.4.9: con la velocidad real del proyectil, el Doppler: el silbido sube mientras se acerca y cae al pasar.
			vel = p.get("vel") if isinstance(p.get("vel"), (list, tuple)) and len(p.get("vel")) == 3 else None
			es_motor = isinstance(self.motor, MotorAudio)
			if pid not in self.silbidos:
				clave = "bomba_suelta" if fam in ("bombas", "bomba_caza") else "silbido_mortero" if fam == "mortero" else "obus_silbido"
				extra = {"vel": vel, "radio": 1.0} if es_motor else {}
				self.silbidos[pid] = self.motor.reproducir(clave, tuple(p["pos"]), "efectos", 0.9, 1.0, bucle=False, ref=20.0, maximo=600.0, **extra)
			elif es_motor:
				self.motor.mover(self.silbidos[pid], tuple(p["pos"]), vel=vel)
			else:
				self.motor.mover(self.silbidos[pid], tuple(p["pos"]))
		for pid in [k for k in self.silbidos if k not in vistos]:
			del self.silbidos[pid]

	def despues(self, segundos: float, clave: str, pos, cat: str = "efectos", vol: float = 1.0, ref: float = 3.0, maximo: float = 60.0,
				tono: float = 1.0, **extra) -> None:
		if len(self.pendientes) < 60:
			self.pendientes.append((self.t + segundos, clave, pos, cat, vol, ref, maximo, tono, extra))

	def _pasadas_y_sirena(self, estado: dict, yo: dict) -> None:
		mi_eq = yo.get("equipo") if yo else None
		enemigos_cerca_base = False
		base = self.mapa.bases.get(mi_eq) if mi_eq else None
		for v in estado.get("vehiculos", []):
			if datos.vehiculos().get(v["tipo"], {}).get("categoria") != "aire" or v.get("destruido") or v.get("en_suelo") or v["id"] == (yo or {}).get("vehiculo"):
				continue
			d = math.dist(v["pos"], self.oyente)
			antes, t_ult = self.pasadas.get(v["id"], (d, -99.0))
			# La pasada suena justo cuando deja de acercarse, si ha pasado cerca y rápido.
			if d > antes and antes < 140 and abs(v.get("vel", 0)) > 35 and self.t - t_ult > 6:
				self.sonar("avion_pasada", tuple(v["pos"]), "vehiculos", 1.0, ref=20.0, maximo=600.0)
				t_ult = self.t
			self.pasadas[v["id"]] = (d, t_ult)
			# La sirena del Stuka: suena mientras pica (morro abajo y deprisa).
			sir = datos.vehiculos().get(v["tipo"], {}).get("sirena")
			if sir:
				clave_s = v["id"]
				sirenas = self.__dict__.setdefault("_sirenas", {})
				picando = float(v.get("cabeceo", 0)) < -25 and abs(v.get("vel", 0)) > 50
				h = sirenas.get(clave_s)
				if picando and h is None and d < 1500:
					sirenas[clave_s] = self.motor.reproducir(self.banco.clave(sir), tuple(v["pos"]), "vehiculos", 1.0, 1.0, bucle=True, ref=40.0, maximo=2500.0)
				elif picando and h is not None:
					self.motor.mover(h, tuple(v["pos"]))
				elif not picando and h is not None:
					self.motor.parar(h)
					del sirenas[clave_s]
			if base and v.get("equipo") and v["equipo"] != mi_eq and math.dist(v["pos"][:2], base["pos"][:2]) < 550:
				enemigos_cerca_base = True
		if enemigos_cerca_base and base and math.dist(self.oyente[:2], base["pos"][:2]) < 400 and self.sirena is None and self.t - self.t_sirena > 45:
			pos = (base["pos"][0], base["pos"][1], self.mapa.altura(*base["pos"][:2]) + 8)
			self.sirena = self.motor.reproducir(self.banco.clave("sirena_antiaerea"), pos, "efectos", 0.8, bucle=True, ref=30.0, maximo=1500.0)
			self.t_sirena = self.t
		elif self.sirena is not None and (not enemigos_cerca_base or self.t - self.t_sirena > 20):
			self.motor.parar(self.sirena)
			self.sirena = None
			self.t_sirena = self.t

	def _secretos_que_suenan(self, yo: dict) -> None:
		"""1.4.8: un secreto con sonido (el oso Wojtek gruñendo entre las cajas de munición) suena de vez en cuando desde
		su sitio cuando estás a menos de 60 metros: se encuentra de oído, siguiendo el sonido."""
		if not yo or not yo.get("vivo") or self.t < getattr(self, "_t_secreto_sono", 0.0):
			return
		cerca = [s for s in getattr(self.mapa, "secretos", []) or [] if s.get("sonido") and math.dist(s["pos"][:2], self.oyente[:2]) < 60]
		if not cerca:
			return
		self._t_secreto_sono = self.t + 9 + (hash(round(self.t, 1)) % 7)
		s = cerca[0]
		if self.banco.variantes.get(s["sonido"]):
			self.sonar(s["sonido"], tuple(s["pos"]), "efectos", 0.8, ref=5.0, maximo=80.0)

	def _gritos_nacionales(self, estado: dict, yo: dict) -> None:
		"""De vez en cuando, en pleno combate, un grupo cercano grita en su idioma: el «¡Urá!» soviético al cargar, el
		«¡Banzai!» japonés, órdenes en alemán... Solo si hay grabación (son sonidos opcionales del pack)."""
		if not yo or self.t - self.t_combate > 6 or self.t < getattr(self, "_t_grito", 0.0):
			return
		self._t_grito = self.t + 18 + (hash(round(self.t, 1)) % 20)
		cerca = [s for s in estado.get("soldados", []) if s.get("vivo") and s["id"] != yo.get("id") and s.get("vehiculo") is None
				 and 15 < math.dist(s["pos"], self.oyente) < 90]
		if not cerca:
			return
		s = cerca[hash(round(self.t, 2)) % len(cerca)]
		nac = s.get("nac") or self.mapa.equipos.get(s.get("equipo"), {}).get("nacion", "")   # 1.4.8: escuadras aliadas
		clave = datos.nacion(nac).get("grito", "")
		if clave and self.banco.variantes.get(clave):
			extra = {}
			if s.get("rumbo") is not None and self.app.cfg.obtener("audio.fuentes_grandes", True):
				r = math.radians(float(s["rumbo"]))
				extra = {"direccion": (math.sin(r), math.cos(r), 0.0), "cono": CONO_VOZ}     # de espaldas, más apagado
			self.sonar(clave, tuple(s["pos"]), "efectos", 0.7, ref=6.0, maximo=200.0, **extra)

	def _respiracion(self, yo: dict, dt: float) -> None:

		corriendo = bool(yo) and yo.get("vivo") and yo.get("vehiculo") is None and yo.get("vel", 0) > 4.2
		self.t_corriendo = self.t_corriendo + dt if corriendo else max(0.0, self.t_corriendo - dt * 2)
		if self.t_corriendo > 7 and self.respiracion is None:
			self.respiracion = self.motor.reproducir(self.banco.clave("respiracion"), None, "efectos", 0.35, bucle=True)
		elif self.t_corriendo < 2 and self.respiracion is not None:
			self.motor.parar(self.respiracion)
			self.respiracion = None

	def _salud(self, yo: dict) -> None:
		vida = yo.get("vida", 100) if yo else 100
		bajo = yo and yo.get("vivo") and vida < 35
		if bajo and not self.motor.sonando(self.latido):
			self.latido = self.motor.reproducir("latido", None, "efectos", 0.5, 1.0, bucle=True)
		elif bajo:
			self.motor.ajustar(self.latido, 0.35 + (35 - vida) / 60, 1.0 + (35 - vida) / 70)
		elif not bajo and self.latido is not None:
			self.motor.parar(self.latido)
			self.latido = None

	# ------------------------------------------------------------------ eventos sonoros
	def evento(self, e: dict) -> None:
		# Un evento que ya llega con el retraso del sonido en el aire no se vuelve a retrasar al sonar (antes, el
		# disparo y la explosión lejanos se retrasaban dos veces).
		antes = self.__dict__.get("_sin_retraso", False)
		self._sin_retraso = bool(e.get("_retrasado"))
		try:
			self._evento(e)
		finally:
			self._sin_retraso = antes

	def _evento(self, e: dict) -> None:
		t = e["tipo"]
		pos = tuple(e["pos"]) if e.get("pos") is not None else None
		mio = e.get("quien") == self.jugador_id
		if t in ("disparo", "explosion") and pos is not None and not e.get("_retrasado") and not e.get("silenciada"):
			self.ambiente3d.tiroteo(pos, math.dist(pos, self.oyente), t == "explosion")   # la fauna se calla; el frente se sitúa
		if self._evento_149(t, e, pos, mio):
			return
		# El sonido viaja a 343 m/s: lo lejano llega tarde, como en la realidad.
		if t in ("disparo", "explosion", "vehiculo_destruido", "objetivo_destruido") and pos and not mio and not e.get("_retrasado"):
			d = math.dist(pos, self.oyente)
			if d > 60 and len(self.retrasados) < 200:
				e = dict(e, _retrasado=True)
				self.retrasados.append((self.t + d / 343.0, e))
				if t != "disparo":
					return
				self.t_combate = self.t
				return
		if t == "cuchillo":
			self.sonar("cuchillo_golpe" if e.get("acierto") else "cuchillo_tajo", None if mio else pos, "efectos", 0.8, ref=2.0, maximo=15.0)
			return
		if t == "culata":
			self.sonar("culata_golpe" if e.get("acierto") else "culata_aire", None if mio else pos, "efectos", 0.9, ref=2.5, maximo=25.0)
			return
		if t == "disparo":
			self.t_combate = self.t
			arma = e.get("arma", "")
			dat = datos.arma(arma)
			fam = datos.generico(arma)
			clave = self.banco.de_arma("disparo", arma, dat.get("sonido")) if hasattr(self.banco, "de_arma") else None
			if not clave or clave == "disparo":
				clave = dat.get("sonido") if dat.get("sonido") in self.banco.variantes else SONIDO_ARMA.get(fam, SONIDO_ARMA.get(arma, "disparo_fusil"))
			if mio:
				self.t_mi_disparo = self.t           # el motor de tu vehículo se aparta un momento (_factor_cabina)
			grande = clave.startswith(("canon", "bomba", "cohetes"))
			d = 0.0 if mio or pos is None else math.dist(pos, self.oyente)
			if not mio and 0 < d < 120:
				self.indicar(tr("DISPARO"), pos)

			if clave == "bomba_suelta":
				# Soltar una bomba no es un disparo: quien la suelta oye el enganche que se abre; el silbido va con la bomba
				# mientras cae (_proyectiles) y lo oyen los de tierra, cada vez más cerca. Antes el piloto lo oía dentro de la
				# cabeza y los de tierra lo oían arriba, en el avión.
				if mio:
					self.sonar("cerrojo", None, "efectos", 0.9, 0.6)
				return
			cfg = self.app.cfg
			detalles = cfg.obtener("audio.detalles_armas", True)
			# 1.4.9: los automáticos suenan a su cadencia exacta, no al ritmo de 30 pasos por segundo de la simulación.
			retardo = self._rafaga(e, dat) if detalles else 0.0
			extra = {"retardo": retardo} if retardo > 0 else {}
			if not mio:
				direccion = self._direccion_tirador(e.get("quien"))
				if direccion is not None:
					extra.update(direccion=direccion, cono=CONO_ARMA)
			if grande:
				extra["exento"] = True
				if d < 120 or mio:
					self.motor.mezcla.empujar(0.8 if mio else max(0.2, 1.0 - d / 120.0), 1.0)
			# Perspectiva continua: entre 250 y 450 metros (900 y 1500 los cañones) el disparo cercano se funde con el
			# lejano, sin el salto de antes a los 350 metros.
			a, b = (900.0, 1500.0) if grande else (250.0, 450.0)
			w = 0.0 if mio else _paso_suave(a, b, d)
			if w > 0.02:
				if grande:
					self.sonar("explosion_lejana", pos, "efectos", 0.8 * w, ref=80.0, maximo=5000.0, **extra)
				else:
					self.sonar("disparo_lejano", pos, "efectos", 1.0 * w, ref=40.0, maximo=1800.0, **extra)
			if w < 0.98:
				tono = 1.0 + (hash((round(self.t, 3), e.get("quien"))) % 31 - 15) / 1000.0     # ±1,5 %: la misma arma, sin sonar a máquina
				vol = (1.0 if self.__dict__.get("_en_vehiculo") else 0.85) if mio else 1.0     # desde un vehículo, entre motores (foro, 1.4.7)
				self.sonar(clave, None if mio else pos, "efectos", vol * (1.0 - w), tono, ref=12.0 if grande else 7.0, maximo=4000.0 if grande else 1500.0,
						   **extra)
			if mio and detalles:
				self._detalles_disparo(e, dat, arma, retardo)
			if d < 40 and dat.get("modo") == "bala":
				p = None if mio else pos
				casq = "casquillo"
				if detalles:
					tirador = self.oyente if mio or pos is None else pos
					casq = self.hay(f"casquillo_{CASQUILLO_SUELO.get(self._suelo_de((tirador[0], tirador[1], tirador[2] - 1.5)), 'tierra')}", "casquillo") or "casquillo"
				self.despues(0.35 + (hash((self.t, e.get("quien"))) % 20) / 100, casq, p, "efectos", 0.35, 1.5, 25.0)
				if fam in ("fusil", "precision") and float(dat.get("cadencia", 1)) < 1.5 and not e.get("ultimo"):
					self.despues(0.45, self._de_arma("cerrojo", arma) or "cerrojo", p, "efectos", 0.6, 2.0, 30.0)
				vacio = self._de_arma("vacio", arma, dat.get("sonido_vacio")) if e.get("ultimo") else None
				if vacio and vacio != "vacio":
					# El «ping» del peine del Garand. La recarga empieza en el mismo instante y lo tapaba: solo se oía al
					# acabar toda la munición (foro, 1.4.7). Ahora suena más fuerte y la recarga espera a que acabe.
					self.despues(0.12, vacio, p, "efectos", 1.0, 3.0, 60.0)
					self.__dict__.setdefault("_vacio_de", {})[e.get("quien")] = self.t
		elif t == "impacto":
			d_imp = math.dist(pos[:2], self.oyente[:2]) if pos else 9e9
			# Tu bala, aunque caiga lejos: se oye dónde pega, para saber si te quedas corto, te pasas o te desvías
			# (foro, 1.4.7: con el fusil de precisión a 300 metros no se sabía qué pasaba con el tiro fallado).
			lejana_mia = mio and 70 <= d_imp < 500 and self.app.cfg.obtener("audio.impactos_lejanos_propios", True)
			if pos and (d_imp < 70 or lejana_mia):
				m = e.get("material", "tierra")
				clave = {"carne": "impacto_carne", "metal": "impacto_metal", "chapa": "impacto_chapa", "madera": "impacto_madera", "piedra": "impacto_piedra",
						 "hormigon": "impacto_hormigon", "agua": "impacto_agua", "arena": "impacto_arena"}.get(m, "impacto_tierra")
				if lejana_mia:
					self.sonar(clave, pos, "efectos", 0.5, ref=d_imp / 6.0, maximo=600.0, retrasar=False)
					return
				if m in ("cristal", "vidrio", "ventana") and self.hay("cristal_roto"):
					clave = "cristal_roto"
				self.sonar(clave, pos, "efectos", 0.6, ref=2.0, maximo=70.0)
				if m in ("piedra", "metal", "hormigon") and (hash((round(self.t, 2), pos[0])) % 4) == 0:
					self._rebote(pos, e.get("desde"))
		elif t == "bala_pasa":
			self._bala_pasa(e, pos)
			self.marcar_lado(e.get("desde") or pos)
			self.indicar(tr("TE DISPARAN"), e.get("desde") or pos)
		elif t == "granada_cae" and pos and (math.dist(pos, self.oyente) < 15 or e.get("quien") == self.jugador_id):
			self.sonar("granada_cae", pos, "efectos", 0.9, ref=3.0, maximo=40.0)
			self.indicar(tr("GRANADA"), pos)


		elif t == "explosion":
			self.t_combate = self.t
			arma = e.get("arma", "")
			if e.get("agua"):
				clave = "explosion_agua"
			else:
				dat = datos.arma(arma)
				fam = datos.generico(arma)
				propia = dat.get("sonido_explosion")
				if propia in self.banco.variantes and propia not in ("explosion_granada", "explosion_cohete", "explosion_obus"):
					arma = propia
				else:
					arma = fam
				clave = {"granada": "explosion_granada", "antitanque": "explosion_cohete", "canon_tanque": "explosion_obus", "canon_naval": "explosion_obus",
						 "bombas": "explosion_bomba", "bomba_caza": "explosion_bomba", "mina": "explosion_mina", "canon_antiaereo": "explosion_antiaerea",
						 "obus_artilleria": "explosion_artilleria", "explosion_vehiculo": "explosion_vehiculo", "explosion_objetivo": "explosion_objetivo",
						 "explosivo": "explosion_carga", "mortero": "explosion_mortero"}.get(arma, arma if arma in self.banco.variantes else "explosion_granada")
			d = math.dist(pos, self.oyente) if pos else 0.0
			if d < 200:
				self.indicar(tr("EXPLOSIÓN"), pos)
			# 1.4.9: sin salto a los 900 metros: la explosión cercana se funde con la lejana entre 700 y 1100.
			w = _paso_suave(700.0, 1100.0, d)
			extra = {"exento": True, "radio": RADIO_EXPLOSION.get(clave, 3.0)}
			if w > 0.02:
				self.sonar("explosion_lejana", pos, "efectos", 1.0 * w, ref=80.0, maximo=6000.0, **extra)
			if w < 0.98:
				# Las bombas y la artillería se oyen mucho más lejos que una granada: con el mismo alcance, desde el avión
				# la explosión de tu bomba sonaba como un golpe flojo.
				ref = {"explosion_bomba": 45.0, "explosion_artilleria": 30.0, "explosion_objetivo": 30.0}.get(clave, 15.0)
				self.sonar(clave, pos, "efectos", 1.0 - w, ref=ref, maximo=5000.0, **extra)
			if self.app.cfg.obtener("audio.explosiones_capas", True) and pos is not None:
				self._capas_explosion(clave, pos, d, bool(e.get("agua")))
			elif d < 70 and not e.get("agua"):
				self.despues(0.5, "metralla", pos, "efectos", 0.8, 6.0, 120.0)
		elif t == "vehiculo_destruido":
			self.sonar("explosion_vehiculo", pos, "efectos", 1.0, ref=15.0, maximo=4000.0, exento=True, radio=5.0)
			self._preparar_cook_off(e, pos)
		elif t == "objetivo_destruido" and not e.get("diana"):
			self.sonar("explosion_objetivo", pos, "efectos", 1.0, ref=15.0, maximo=4000.0)
		elif t == "granada_cae":
			self.sonar("granada_cae", pos, "efectos", 0.9, ref=3.0, maximo=40.0)
		elif t == "recarga":
			arma = e.get("arma", "")
			propia = datos.arma(arma).get("sonido_recarga")
			clave = self._de_arma("recarga", arma, propia)
			clave = clave if clave and clave != "recarga" else propia if propia in self.banco.variantes else \
				{"fusil": "recarga_fusil", "precision": "recarga_fusil", "subfusil": "recarga_subfusil", "ametralladora": "recarga_ametralladora",
				 "pistola": "recarga_pistola", "antitanque": "recarga_lanzacohetes", "ametralladora_vehiculo": "recarga_ametralladora",
				 "canon_caza": "recarga_ametralladora"}.get(datos.generico(arma), "recarga_canon")

			if self.t - self.__dict__.get("_vacio_de", {}).get(e.get("quien"), -9.0) < 0.3:
				self.despues(0.7, clave, None if mio else pos, "efectos", 0.8, 2.0, 25.0)     # tras el «ping» del peine
			else:
				self.sonar(clave, None if mio else pos, "efectos", 0.8, ref=2.0, maximo=25.0)
		elif t == "ardiendo":
			self.sonar("fuego", pos, "efectos", 0.8, ref=3.0, maximo=60.0)
		elif t == "incendio" and pos:
			fuegos = self.__dict__.setdefault("_fuegos", [])
			h = self.motor.reproducir(self.banco.clave("incendio"), tuple(pos), "efectos", 0.9, 1.0, bucle=True, ref=12.0, maximo=900.0)
			fuegos.append((self.t + float(e.get("duracion", 18)), h))
		elif t == "carga" and pos:
			nac = self.mapa.equipos.get(e.get("equipo", ""), {}).get("nacion", "")
			clave = datos.nacion(nac).get("grito", "")
			if clave and self.banco.variantes.get(clave):
				self.sonar(clave, pos, "efectos", 1.0, ref=8.0, maximo=300.0)   # el «¡Banzai!» o el «¡Urá!» de la carga
		elif t == "trampa":

			self.sonar("trampa_punji", None if e.get("para") == self.jugador_id else pos, "efectos", 1.0, ref=2.0, maximo=20.0)
		elif t == "tunel_destruido":
			self.sonar("tunel_derrumbe", pos, "efectos", 1.0, ref=10.0, maximo=600.0)
		elif t == "sin_municion":
			self.sonar("sin_municion", None, "efectos", 0.8)

		elif t == "cambio_arma":
			self.sonar("cambio_arma", None if mio else pos, "efectos", 0.6, ref=2.0, maximo=15.0)
			if mio and self.app.cfg.obtener("audio.foley", True) and self.hay("ropa_roce"):
				self.sonar("ropa_roce", None, "efectos", 0.3)
		elif t == "salto":
			self.sonar("salto", None if mio else pos, "efectos", 0.6, ref=2.0, maximo=30.0)
		elif t == "aterriza":
			self.sonar("aterrizaje", None if mio else pos, "efectos", min(1.0, 0.4 + e.get("fuerza", 5) / 20), ref=2.0, maximo=40.0)
		elif t == "agua":
			self.sonar("caida_agua", None if mio else pos, "efectos", 0.8, ref=3.0, maximo=60.0)
		elif t == "postura":
			self.sonar("agacharse", None, "efectos", 0.5)
		elif t == "escalera":
			self.sonar("escalera", None if mio else pos, "efectos", 0.7, ref=2.0, maximo=20.0)
		elif t in ("vehiculo_entrar", "vehiculo_salir"):
			self.sonar(t, None if mio else pos, "vehiculos", 0.8, ref=3.0, maximo=50.0)
			if t == "vehiculo_entrar" and e.get("asiento") == 0:
				v = next((x for x in self.ultimo_estado.get("vehiculos", []) if x["id"] == e.get("vehiculo")), None)
				if v is not None and datos.vehiculos().get(v["tipo"], {}).get("categoria") in ("tierra", "agua", "aire") and abs(v.get("vel", 0)) < 1:
					self.despues(0.3, "motor_arranque", None if mio else pos, "vehiculos", 0.9, 6.0, 200.0)
		elif t == "vehiculo_choque":
			self.sonar("vehiculo_choque", pos, "vehiculos", 1.0, ref=8.0, maximo=400.0)
		elif t == "vehiculo_roce":
			self.sonar("vehiculo_roce", pos, "vehiculos", 0.7, ref=4.0, maximo=100.0)
		elif t == "aplastar":
			self.sonar("aplastar", pos, "vehiculos", 0.8, ref=5.0, maximo=120.0)
		elif t == "vehiculo_daño":
			self.sonar("impacto_metal", None, "efectos", 0.8)
		elif t == "varado":
			self.sonar("varado", pos, "vehiculos", 1.0, ref=8.0, maximo=300.0)
		elif t == "aterrizaje":
			self.sonar("tren_aterrizaje", pos, "vehiculos", 1.0, ref=10.0, maximo=800.0)
		elif t == "paracaidas":
			self.sonar("paracaidas_abrir", None if mio else pos, "efectos", 0.9, ref=5.0, maximo=300.0)
		elif t == "daño":
			self.sonar("dolor", None, "efectos", 0.9)
		elif t == "inmersion" and pos:
			self.sonar("inmersion", pos, "efectos", 1.0, ref=10.0, maximo=300.0)      # 1.4.11: submarinos
		elif t == "emersion" and pos:
			self.sonar("inmersion", pos, "efectos", 0.8, 1.25, ref=10.0, maximo=300.0)
		elif t in ("sonar", "sonar_enemigo"):
			self.sonar("sonar", None, "efectos", 0.8 if t == "sonar" else 0.6, 1.0 if t == "sonar" else 0.85)
		elif t == "carga_lanzada" and pos:
			self.sonar("caida_agua", pos, "efectos", 0.9, ref=8.0, maximo=300.0)
		elif t == "explosion_submarina" and pos:
			self.sonar("explosion_submarina", pos, "efectos", 1.0, ref=40.0, maximo=1500.0)
		elif t == "rendicion" and pos:
			self.sonar("rendicion", pos, "efectos", 0.9, ref=5.0, maximo=120.0)   # 1.4.11: tira el arma al suelo
		elif t == "muerte" and pos:
			if e.get("arma") in ("cuchillo", "prisionero"):
				pass                                   # el cuchillo no deja gritar, y al prisionero se lo llevan
			elif e.get("victima") != self.jugador_id:
				self.sonar("muerte", pos, "efectos", 0.8, ref=4.0, maximo=120.0)
		elif t == "curar":
			self.sonar("curar", pos, "efectos", 0.8, ref=2.0, maximo=30.0)
		elif t == "reparar":
			# 1.4.11 (reparación realista): cada pieza suena distinta. Martillo sobre los eslabones y las ruedas, la llave
			# en el motor y, en la torreta, la llave más grave sobre el aro.
			fase = e.get("fase", "casco")
			if fase in ("orugas", "ruedas"):
				self.sonar("martillo_estacas", pos, "efectos", 0.8, ref=3.0, maximo=40.0)
			else:
				self.sonar("reparar", pos, "efectos", 0.8, 0.8 if fase == "torreta" else 1.0, ref=3.0, maximo=40.0)
		elif t == "caja_herramientas":
			self.sonar("caja_herramientas", pos, "efectos", 0.8, ref=3.0, maximo=30.0)
		elif t in ("municion", "reabastecido"):
			self.sonar("municion", pos, "efectos", 0.8, ref=2.0, maximo=30.0)
		elif t == "carga_colocada":
			self.sonar("carga_colocar", None, "efectos", 0.8)
		elif t == "mina_colocada":
			self.sonar("mina_colocar", None, "efectos", 0.8)
		elif t == "aparicion" and mio:
			self.sonar("aparicion", None, "interfaz", 0.8)

	# ------------------------------------------------------------------ 1.4.9: ayudas de los eventos
	def _rafaga(self, e: dict, dat: dict) -> float:
		"""Retardo para que un disparo automático salga a su cadencia exacta: la simulación dispara en pasos de 1/30 s
		(una MG 42 alterna huecos de 33 y 67 ms); aquí cada tiro de la ráfaga se coloca justo un intervalo después del
		anterior, con un retardo de menos de un intervalo."""
		cad = float(dat.get("cadencia", 0) or 0)
		if not dat.get("automatica") or cad < 4.0:
			return 0.0
		intervalo = 1.0 / cad
		ahora = time.monotonic()
		clave = (e.get("quien"), e.get("arma", ""))
		ultimo = self.rafagas.get(clave)
		objetivo = ahora
		if ultimo is not None and ahora - ultimo < intervalo * 2.5:
			objetivo = ultimo + intervalo
			if objetivo < ahora:
				objetivo = ahora                         # vamos tarde: ya
			elif objetivo > ahora + intervalo * 1.5:
				objetivo = ahora + intervalo             # demasiado adelantados: se recoloca
		self.rafagas[clave] = objetivo
		if len(self.rafagas) > 200:
			self.rafagas = {k: v for k, v in self.rafagas.items() if ahora - v < 1.0}
		return max(0.0, objetivo - ahora)

	def _direccion_tirador(self, quien):
		"""Hacia dónde apunta quien dispara (su rumbo y su cabeceo, o los de su torreta): para el cono de la boca."""
		if quien is None or not self.app.cfg.obtener("audio.fuentes_grandes", True):
			return None
		s = next((x for x in self.ultimo_estado.get("soldados", []) if x.get("id") == quien), None)
		if s is None:
			return None
		rumbo, cab = s.get("rumbo"), s.get("cabeceo", 0.0)
		if s.get("vehiculo") is not None:
			v = next((x for x in self.ultimo_estado.get("vehiculos", []) if x["id"] == s["vehiculo"]), None)
			if v is not None:
				i = int(s.get("asiento", 0) or 0)
				a = v.get("asientos", [])
				if i < len(a) and a[i] is not None and len(a[i]) > 2:
					rumbo, cab = a[i][1], a[i][2]
				else:
					rumbo, cab = v.get("rumbo"), v.get("cabeceo", 0.0)
		if rumbo is None:
			return None
		r, c = math.radians(float(rumbo)), math.radians(float(cab or 0.0))
		return (math.sin(r) * math.cos(c), math.cos(r) * math.cos(c), math.sin(c))

	def _detalles_disparo(self, e: dict, dat: dict, arma: str, retardo: float) -> None:
		"""Tus disparos: el timbre de las últimas balas del cargador y el calor del cañón de una ametralladora de nido."""
		yo = self.ultimo_estado.get("yo") or {}
		if yo.get("vehiculo") is None and not e.get("ultimo"):
			try:
				ran = yo.get("ranuras") or []
				r = ran[int(yo.get("arma_actual", 0))]
				cap = int(dat.get("cargador", 0) or 0)
				if cap >= 8 and 1 <= int(r[1]) <= 4 and self.hay("cargador_ultimas"):
					self.sonar("cargador_ultimas", None, "efectos", 0.3, 1.0 + (4 - int(r[1])) * 0.03, **({"retardo": retardo} if retardo else {}))
			except (IndexError, TypeError, ValueError):
				pass
		v = self.mi_vehiculo()
		if v is not None and dat.get("arquetipo") == "ametralladora" and dat.get("automatica") and dat.get("refrigeracion") != "agua" \
				and datos.vehiculos().get(v["tipo"], {}).get("categoria") == "fijo":
			self.calor = min(1.0, self.calor + 1.0 / float(dat.get("calor_maximo", 150.0) or 150.0))

	def _bala_pasa(self, e: dict, pos) -> None:
		"""Una bala que pasa cerca. Con los datos nuevos de la física (punto de máximo acercamiento, supersónica): un
		chasquido seco en ese punto si es supersónica (el estampido del arma llega después, desde el tirador) o un
		silbido que cruza si es subsónica. Sin ellos, el sonido de siempre."""
		sup = e.get("supersonica")
		if sup is None or not self.app.cfg.obtener("audio.balistica", True) or pos is None:
			self.sonar("bala_pasa", pos, "efectos", 1.0, ref=2.0, maximo=10.0, retrasar=False)
		else:
			dist = float(e.get("distancia", 1.0) or 1.0)
			cerca = max(0.5, min(1.25, 1.4 - dist / 3.0))
			if sup:
				clave = self.hay("bala_crack", "bala_pasa")
				if clave:
					self.sonar(clave, pos, "efectos", cerca, ref=2.0, maximo=30.0, retrasar=False, exento=True)
			else:
				clave = self.hay("bala_silbido", "bala_pasa")
				desde = e.get("desde")
				if clave and isinstance(e.get("dir"), (list, tuple)) and len(e["dir"]) == 3:
					desde = (pos[0] - e["dir"][0], pos[1] - e["dir"][1], pos[2] - e["dir"][2])
				if clave and desde is not None:
					dx, dy, dz = pos[0] - desde[0], pos[1] - desde[1], pos[2] - desde[2]
					n = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
					u = (dx / n, dy / n, dz / n)
					rapidez = float(e.get("velocidad", 300.0) or 300.0)
					p0 = (pos[0] - u[0] * 4.0, pos[1] - u[1] * 4.0, pos[2] - u[2] * 4.0)
					self._sonido_movil(clave, p0, (u[0] * rapidez, u[1] * rapidez, u[2] * rapidez), 0.9 * cerca, ref=2.0, maximo=25.0, dur=0.05)
				elif clave:
					self.sonar(clave, pos, "efectos", 0.9 * cerca, ref=2.0, maximo=25.0, retrasar=False)
		self._vibrar("bala", 0.1, 0.45, 70, self._lado(pos))

	def _sonido_movil(self, clave: str, p0, vel, vol: float, ref: float = 3.0, maximo: float = 90.0, dur: float = 0.8, tono: float = 1.0):
		"""Un sonido corto que se mueve en línea recta (rebotes, metralla, balas subsónicas): con Doppler."""
		if not isinstance(self.motor, MotorAudio):
			return self.sonar(clave, p0, "efectos", vol, tono, ref=ref, maximo=maximo, retrasar=False)
		h = self.motor.reproducir(self.banco.clave(clave), tuple(p0), "efectos", vol, tono, ref=ref, maximo=maximo, vel=tuple(vel))
		s = self.motor.sonidos.get(h) if h is not None else None
		if s is not None:
			t0 = time.monotonic()

			def seguir(p0=tuple(p0), v=tuple(vel), t0=t0, limite=max(dur, s.duracion)):
				dt = min(limite, time.monotonic() - t0)
				return (p0[0] + v[0] * dt, p0[1] + v[1] * dt, p0[2] + v[2] * dt)
			s.seguir = seguir
		return h

	def _rebote(self, pos, desde=None, clave: str = "rebote", vol: float = 0.7) -> None:
		"""Una bala que rebota sale silbando y se aleja (fuente corta y móvil, con Doppler)."""
		if desde is not None:
			dx, dy = pos[0] - desde[0], pos[1] - desde[1]
		else:
			ang = self.rng.uniform(0, math.tau)
			dx, dy = math.cos(ang), math.sin(ang)
		n = math.hypot(dx, dy) or 1.0
		giro = self.rng.uniform(-0.9, 0.9)
		ux = (dx / n) * math.cos(giro) - (dy / n) * math.sin(giro)
		uy = (dx / n) * math.sin(giro) + (dy / n) * math.cos(giro)
		rapidez = self.rng.uniform(70.0, 140.0)
		if not self.app.cfg.obtener("audio.doppler", True):
			self.sonar(clave, pos, "efectos", vol, ref=3.0, maximo=90.0)
			return
		self._sonido_movil(clave, pos, (ux * rapidez, uy * rapidez, self.rng.uniform(5.0, 25.0)), vol, ref=3.0, maximo=90.0, dur=0.7)

	def llamar_en(self, segundos: float, fn) -> None:
		ll = self.__dict__.setdefault("_llamadas", [])
		if len(ll) < 80:
			ll.append((self.t + segundos, fn))

	def _capas_explosion(self, clave: str, pos, d: float, agua: bool) -> None:
		"""Una explosión por capas: golpe grave de presión (t=0), la detonación (ya sonando), metralla que pasa silbando
		(0,2 a 1,2 s), tierra y cascotes que caen alrededor o sobre el tejado (0,8 a 3,5 s), el empujón del HDR y, muy
		cerca, la conmoción."""
		grande = clave in GRANDES
		cfg = self.app.cfg
		self.explosiones.append((self.t, pos))
		if d < 150 and (grande or d < 40):
			onda = self.hay("onda_expansiva")
			if onda:
				self.sonar(onda, pos, "efectos", min(1.0, 1.3 - d / 150.0), 1.0, ref=10.0, maximo=400.0, exento=True, radio=8.0)
		if d < 120:
			self.motor.mezcla.empujar(max(0.2, (1.0 if grande else 0.6) * (1.0 - d / 120.0)), 1.2 if grande else 0.7)
		if agua:
			return
		if d < 40:
			metralla = self.hay("metralla_pasa")
			if metralla:
				for _ in range(2 + (1 if grande else 0)):
					def pasar(m=metralla, pos=pos):
						ox, oy = self.oyente[0] + self.rng.uniform(-3, 3), self.oyente[1] + self.rng.uniform(-3, 3)
						dx, dy = ox - pos[0], oy - pos[1]
						n = math.hypot(dx, dy) or 1.0
						u = (dx / n, dy / n)
						p0 = (ox - u[0] * 6.0, oy - u[1] * 6.0, self.oyente[2] + self.rng.uniform(-0.5, 1.5))
						self._sonido_movil(m, p0, (u[0] * 180.0, u[1] * 180.0, 0.0), 0.55, ref=2.0, maximo=30.0, dur=0.15)
					self.llamar_en(d / 343.0 + self.rng.uniform(0.2, 1.2), pasar)
		if d < 70:
			e = self.mapa.edificio_en(self.oyente[0], self.oyente[1])
			dentro = e is not None and self.oyente[2] < e.techo - 0.3
			caen = self.hay("cascotes_caen", "metralla") or "metralla"
			for i in range(2 + (2 if grande else 0)):
				r = min(15.0, max(3.0, d * 0.5)) * self.rng.uniform(0.3, 1.0)
				a = self.rng.uniform(0, math.tau)
				p = (pos[0] + math.cos(a) * r, pos[1] + math.sin(a) * r, self.mapa.altura(pos[0] + math.cos(a) * r, pos[1] + math.sin(a) * r) + 0.2)
				self.despues(d / 343.0 + self.rng.uniform(0.8, 3.5), caen, p, "efectos", 0.55 if i else 0.75, 5.0, 120.0)
			if dentro and d < 40:
				tejado = self.hay("cascotes_tejado", "cascotes_caen", "metralla")
				if tejado:
					self.despues(d / 343.0 + self.rng.uniform(0.6, 1.6), tejado, (self.oyente[0], self.oyente[1], e.techo + 0.2), "efectos", 0.8, 4.0, 60.0)
		# Conmoción: una explosión grande a menos de 15 metros (o una granada a menos de 6).
		if (grande and d < 15) or d < 6:
			if cfg.obtener("audio.conmocion", True):
				self.motor.mezcla.poner_conmocion(2.0 + 2.0 * (1.0 - min(1.0, d / 15.0)))
			if cfg.obtener("audio.acufeno", False):
				self._acufeno(1.0 - min(1.0, d / 15.0))

	def _acufeno(self, fuerza: float) -> None:
		"""Pitido muy suave en los oídos tras la explosión (opcional: hay quien no soporta los tonos agudos)."""
		if not self._acufeno_listo:
			self._acufeno_listo = True
			if not self.motor.tiene(ACUFENO):
				sr = 44100
				t = np.arange(int(sr * 3.0)) / sr
				onda = np.sin(2 * np.pi * 3800 * t) * np.exp(-t / 1.3) * np.clip(t / 0.08, 0, 1) * 0.18
				self.motor.registrar(ACUFENO, (onda * 32767).astype(np.int16), sr)
		self.motor.reproducir(ACUFENO, None, "efectos", 0.12 + 0.2 * fuerza, 1.0, bus="cuerpo")

	def _preparar_cook_off(self, e: dict, pos) -> None:
		"""Un tanque, blindado o camión que arde: la munición estalla a ratos irregulares durante 10 a 20 segundos."""
		if pos is None or not self.app.cfg.obtener("audio.explosiones_capas", True) or math.dist(pos, self.oyente) > 700:
			return
		tipo = e.get("tipo_vehiculo") or e.get("vehiculo_tipo")
		if tipo is None and e.get("vehiculo") is not None:
			v = next((x for x in self.ultimo_estado.get("vehiculos", []) if x["id"] == e.get("vehiculo")), None)
			tipo = v["tipo"] if v is not None else None
		if tipo is not None and datos.tipo_base(tipo) not in ("tanque", "blindado", "jeep", "artilleria", "antiaereo"):
			return
		self.cook_off.append((self.t + self.rng.uniform(1.2, 3.0), tuple(pos), self.t + self.rng.uniform(10.0, 20.0)))

	def _mi_vehiculo_id(self):
		return (self.ultimo_estado.get("yo") or {}).get("vehiculo")

	def _evento_149(self, t: str, e: dict, pos, mio: bool) -> bool:
		"""Los eventos nuevos de la física (1.4.9). Devuelve True si ya se ha tratado. Si a un evento le falta algún
		campo, suena lo más parecido de antes."""
		cfg = self.app.cfg
		mi_veh = self._mi_vehiculo_id()
		tripulante = self.jugador_id in (e.get("tripulacion") or ())
		if t == "rebote_blindaje":
			mio_veh = (mi_veh is not None and e.get("vehiculo") == mi_veh) or tripulante
			clave = self.hay("rebote_blindaje", "impacto_metal")
			if mio_veh:
				# Dentro: un ¡CLANG! que retumba en el casco (dos capas, la grave más larga).
				if clave:
					self.sonar(clave, None, "efectos", 1.0, 1.0, exento=True, sin_aislar=True)
					self.sonar(clave, None, "efectos", 0.6, 0.78, sin_aislar=True)
				self._vibrar("rebote", 0.7, 0.8, 140, self._lado(pos))
			elif pos is not None and clave:
				self.sonar(clave, pos, "efectos", 0.9, ref=6.0, maximo=500.0)
				if e.get("rebota", True):              # sale rebotado (si se aplasta o se rompe, solo el golpe)
					self._rebote(pos, e.get("desde"), self.hay("rebote") or "rebote", 0.6)
			return True
		if t == "penetracion_blindaje":
			mio_veh = (mi_veh is not None and e.get("vehiculo") == mi_veh) or tripulante
			clave = self.hay("penetracion_blindaje", "impacto_metal")
			if clave:
				self.sonar(clave, None if mio_veh else pos, "efectos", 1.0, ref=6.0, maximo=600.0, exento=True, sin_aislar=mio_veh)
			if mio_veh:
				self._vibrar("penetracion", 1.0, 0.9, 260)
			return True
		if t == "granada_rebota":
			sup = str(e.get("superficie", "tierra") or "tierra")
			grupo = {"piedra": "piedra", "roca": "piedra", "hormigon": "piedra", "ladrillo": "piedra", "escombros": "piedra", "madera": "madera",
					 "metal": "metal", "chapa": "metal"}.get(sup, "tierra")
			clave = self.hay(f"granada_rebota_{grupo}", "granada_cae")
			if clave and pos is not None and math.dist(pos, self.oyente) < 60:
				fuerza = float(e.get("fuerza", 5.0) or 5.0)
				fuerza = fuerza if fuerza <= 1.0 else min(1.0, fuerza / 12.0)
				self.sonar(clave, pos, "efectos", 0.3 + 0.6 * fuerza, ref=3.0, maximo=50.0)
			return True
		if t == "onda_expansiva":
			if pos is None:
				return True
			d = math.dist(pos, self.oyente)
			potencia = float(e.get("potencia", 1.0) or 1.0)
			ya = any(self.t - te < 0.4 and math.dist(pe, pos) < 5 for te, pe in self.explosiones)
			if not ya and d < 150 and self.hay("onda_expansiva"):
				self.sonar("onda_expansiva", pos, "efectos", min(1.0, potencia * (1.3 - d / 150.0)), ref=10.0, maximo=400.0, exento=True, radio=8.0)
			if d < 25 * max(0.5, min(3.0, potencia)):
				self._vibrar("onda", min(1.0, 0.4 + 0.6 * (1 - d / 40.0)), 0.6, 260)
				if d < 12 and cfg.obtener("audio.conmocion", True):
					self.motor.mezcla.poner_conmocion(2.0 + 2.0 * (1 - d / 12.0))
			return True
		if t == "crater":
			if pos is None or math.dist(pos, self.oyente) > 90:
				return True
			caen = self.hay("cascotes_caen", "metralla")
			if caen:
				for _ in range(3):
					a, r = self.rng.uniform(0, math.tau), self.rng.uniform(1.0, 5.0)
					p = (pos[0] + math.cos(a) * r, pos[1] + math.sin(a) * r, pos[2] + 0.3)
					self.despues(self.rng.uniform(0.8, 2.8), caen, p, "efectos", 0.5, 4.0, 90.0)
			return True
		if t == "vehiculo_choque" and any(e.get(k) for k in ("masa", "masa_otro", "masas")):
			# El golpe suena según la masa: un Tiger contra un jeep retumba grave; dos jeeps, más agudo y seco.
			masas = [e.get("masa"), e.get("masa_otro")] + list(e.get("masas") or [])
			m = max(float(x) for x in masas if isinstance(x, (int, float)) and x > 0)
			k = max(0.0, min(1.0, (math.log10(max(100.0, min(m, 1e6))) - 2.5) / 2.3))   # 300 kg ~0; 60 t ~1
			fuerza = max(0.3, min(1.0, float(e.get("fuerza", 8.0) or 8.0) / 15.0))
			mio_veh = mi_veh is not None and (e.get("vehiculo") == mi_veh or e.get("otro") == mi_veh)
			self.sonar("vehiculo_choque", None if mio_veh else pos, "vehiculos", (0.45 + 0.55 * k) * fuerza, 1.2 - 0.4 * k, ref=8.0, maximo=400.0)
			if mio_veh:
				self._vibrar("choque", 0.4 + 0.6 * k * fuerza, 0.6, 220)
			return True
		if t == "vehiculo_bache":
			mio_veh = mi_veh is not None and e.get("vehiculo") == mi_veh
			clave = self.hay("suspension_golpe", "vehiculo_roce")
			if clave and (mio_veh or (pos is not None and math.dist(pos, self.oyente) < 80)):
				fuerza = float(e.get("fuerza", 0.6) or 0.6)
				fuerza = fuerza if fuerza <= 1.0 else min(1.0, fuerza / 10.0)
				self.sonar(clave, None if mio_veh else pos, "vehiculos", 0.4 + 0.5 * fuerza, ref=5.0, maximo=120.0)
				if mio_veh:
					self._vibrar("bache", 0.3 + 0.4 * fuerza, 0.2, 120)
			return True
		if t in ("vehiculo_derrape", "derrape"):
			sup = str(e.get("superficie", "tierra") or "tierra")
			clave = self.hay("derrape_barro" if sup in ("barro", "nieve") or self.barro > 0.3 else "derrape_grava", "vehiculo_roce")
			mio_veh = mi_veh is not None and e.get("vehiculo") == mi_veh
			if clave:
				self.sonar(clave, None if mio_veh else pos, "vehiculos", 0.6, ref=5.0, maximo=120.0)
			return True
		if t in ("subsistema_dañado", "subsistema", "daño_subsistema", "vehiculo_subsistema"):
			sub = str(e.get("parte", e.get("subsistema", "")) or "")
			mio_veh = (mi_veh is not None and e.get("vehiculo") == mi_veh) or tripulante
			clave = {"motor": self.hay("motor_tos", "impacto_metal"), "orugas": self.hay("vehiculo_roce", "impacto_metal"),
					 "ruedas": self.hay("vehiculo_roce", "impacto_metal")}.get(sub, self.hay("impacto_metal"))
			if sub in ("orugas", "ruedas"):
				sub = "orugas"
			if clave:
				self.sonar(clave, None if mio_veh else pos, "vehiculos", 0.9, 0.8 if sub == "orugas" else 1.0, ref=6.0, maximo=300.0)
			if mio_veh:
				self._vibrar("subsistema", 0.6, 0.4, 200)
			return False                                 # la partida también lo dice con la voz
		if t in ("arma_caliente", "arma_recalentada", "arma_enfriada"):
			self.calor = {"arma_caliente": max(self.calor, 0.8), "arma_recalentada": 1.0, "arma_enfriada": min(self.calor, 0.4)}[t]
			return False
		if t == "parte_meteo" and e.get("barro") is not None:
			try:
				self.barro = float(e["barro"])
			except (TypeError, ValueError):
				pass
			return False
		return False

	def parar_todo(self) -> None:
		for h in self.motores.values():
			for n, hh in h.items():
				if not n.startswith("_"):
					self.motor.parar(hh)
		self.motores.clear()
		for hh in list(getattr(self, "_capas", {}).values()) + [f[1] for f in self.__dict__.pop("_fuegos", [])] + list(self.__dict__.pop("_sirenas", {}).values()) + [self.amb, self.amb_lejos, self.latido, self.sirena, self.respiracion]:
			self.motor.parar(hh)
		self.amb = self.amb_lejos = self.latido = self.sirena = self.respiracion = None
		self.ambiente3d.parar()
		self.motor.parar(self.__dict__.pop("_siseo", None))
		self.cook_off.clear()
		if isinstance(self.motor, MotorAudio):
			self.motor.cabina = None
			self.motor.recinto_de = None
			self.motor.mezcla.escucha_objetivo = 0.0
			self.motor.poner_recintos("exterior")
		self.pendientes.clear()
		self.retrasados.clear()
		self.amb_clave = ""
		self.motor.ocluir = None
		self.motor.propagador = None
		self.motor.parar_todo(salvo=("interfaz",))
