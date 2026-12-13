"""El sonido del mundo durante la partida: pasos, motores, ambiente, eco, proyectiles que llegan y oclusión.

Trabaja solo con la instantánea (lo que el jugador puede saber) y con el mapa, igual en local que en red.
"""
from __future__ import annotations

import math
import time

from ..mundo import geometria as geo
from ..mundo.mapa import SUPERFICIES
from ..nucleo.i18n import tr
from ..simulacion import datos

PASO_ANDAR = 0.78
PASO_CORRER = 1.25
MOTOR = {"jeep": "motor_jeep", "blindado": "motor_blindado", "tanque": "motor_tanque", "caza": "motor_caza", "bombardero": "motor_bombardero",
		 "lancha": "motor_lancha", "destructor": "motor_buque", "portaaviones": "motor_portaaviones"}
SONIDO_ARMA = {"pistola_silenciada": "disparo_silenciado", "carabina": "disparo_carabina", "explosivo": "carga_colocar", "fusil": "disparo_fusil", "subfusil": "disparo_subfusil", "ametralladora": "disparo_ametralladora", "precision": "disparo_precision",
			   "pistola": "disparo_pistola", "antitanque": "disparo_lanzacohetes", "granada": "granada_lanzar", "mina": "mina_colocar",
			   "canon_tanque": "canon_tanque", "ametralladora_vehiculo": "disparo_ametralladora_pesada", "canon_caza": "disparo_avion",
			   "bomba_caza": "bomba_suelta", "bombas": "bomba_suelta", "canon_naval": "canon_naval", "canon_antiaereo": "canon_antiaereo",
			   "obus_artilleria": "canon_artilleria"}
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

	SUAVE = {"dolor", "muerte", "impacto_carne", "trampa_punji", "aplastar"}

	def sonar(self, clave: str, pos=None, cat: str = "efectos", vol: float = 1.0, tono: float = 1.0, ref: float = 6.0, maximo: float = 800.0,
			  retrasar: bool = True):
		if clave in self.SUAVE and self.app.cfg.obtener("general.contenido_suave", False):
			return None                              # contenido suave: sin quejidos ni golpes crudos
		if retrasar and pos is not None and cat == "efectos" and self.app.cfg.obtener("audio.retraso_por_distancia", True):
			d = math.dist(pos, self.oyente) if self.oyente else 0.0
			if d > 60 and len(self.pendientes) < 60:
				self.pendientes.append((self.t + d / 343.0, clave, pos, cat, vol, ref, maximo))   # el sonido viaja a 343 m/s
				return None

		return self.motor.reproducir(self.banco.clave(clave), pos, cat, vol, tono, ref=ref, maximo=maximo)

	def _ocluir(self, pos) -> float:
		clave = (int(pos[0] // 3), int(pos[1] // 3), int(pos[2] // 3), int(self.oyente[0] // 3), int(self.oyente[1] // 3), int(self.oyente[2] // 3))
		ahora = self.t
		v = self._ocl.get(clave)
		if v is not None and ahora - v[1] < 0.4:
			return v[0]
		if len(self._ocl) > 400:
			self._ocl.clear()
		o = 0.0 if self.mapa.vision((self.oyente[0], self.oyente[1], self.oyente[2]), (pos[0], pos[1], pos[2] + 1.0), humo=False) else 1.0
		self._ocl[clave] = (o, ahora)
		return o

	# ------------------------------------------------------------------ cada fotograma
	def actualizar(self, estado: dict, dt: float, oyente, rumbo: float) -> None:
		self.t += dt
		self.ultimo_estado = estado
		self.oyente = tuple(oyente)
		self.rumbo = rumbo
		self.motor.oyente(oyente, rumbo)
		yo = estado.get("yo") or {}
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
			self.sonar(item[1], item[2], item[3], item[4], ref=item[5], maximo=item[6], retrasar=False)
		self._mezcla_de_combate()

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
		if clave != self.amb_clave:
			if self.amb is not None:
				self.motor.parar(self.amb)
			self.amb = self.motor.reproducir(clave, None, "ambiente", 0.55, 1.0, bucle=True)
			self.amb_clave = clave
			self.motor.poner_entorno(amb if amb in ("interior", "pueblo", "bosque", "puerto", "base", "desierto", "mar", "playa", "aerodromo", "costa", "nieve", "selva", "ruinas", "montana", "volcan") else "campo")
		del v
		self._clima(estado_extra=getattr(self, "ultimo_estado", {}))
		combate = self.t - self.t_combate < 20
		if combate and self.amb_lejos is None:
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
		if clima in ("lluvia", "tormenta"):
			quiero.append(("lluvia", "amb_lluvia", 0.35 if dentro else 0.7))
		if hora == "noche" and not dentro:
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
		for s in todos:
			if not s.get("vivo") or s.get("vehiculo") is not None or s.get("cayendo"):
				continue
			sid = s["id"]
			vistos.add(sid)
			pos = s["pos"]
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
			if not self.motor.sonando(h.get("motor")):
				h["motor"] = self.motor.reproducir(clave, p_rel if mio else pos, "vehiculos", vol, tono, bucle=True, relativo=mio,
												   ref=ref, maximo=maximo)
			else:
				self.motor.mover(h["motor"], p_rel if mio else pos)
				self.motor.ajustar(h["motor"], vol, tono)
				s = self.motor.sonidos.get(h["motor"])
				if s is not None:
					s.relativo = mio
			fc = cabina if mio else 1.0
			if d.get("locomocion") == "oruga":
				self._bucle_aux(h, "orugas", "orugas", pos, mio, min(1.0, vel / 4) * 0.8 * fc, 0.8 + vel / vmax * 0.5)
			if d.get("categoria") == "agua":
				self._bucle_aux(h, "agua", "olas_casco", pos, mio, (0.3 + min(1.0, vel / vmax) * 0.6) * fc, 0.9 + vel / vmax * 0.3)
			if d.get("categoria") == "aire" and mio and not v.get("en_suelo"):
				self._bucle_aux(h, "viento", "viento_altura", pos, True, min(1.0, vel / vmax) * 0.45 * fc, 0.8 + vel / vmax * 0.5)
			if v.get("llamas"):
				self._bucle_aux(h, "fuego", "vehiculo_llamas", pos, mio, 0.8, 1.0)
		for vid in [k for k in self.motores if k not in vistos]:
			for hh in self.motores[vid].values():
				self.motor.parar(hh)
			del self.motores[vid]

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
			if pid not in self.silbidos:
				clave = "bomba_suelta" if fam in ("bombas", "bomba_caza") else "silbido_mortero" if fam == "mortero" else "obus_silbido"
				self.silbidos[pid] = self.motor.reproducir(clave, tuple(p["pos"]), "efectos", 0.9, 1.0, bucle=False, ref=20.0, maximo=600.0)
			else:
				self.motor.mover(self.silbidos[pid], tuple(p["pos"]))
		for pid in [k for k in self.silbidos if k not in vistos]:
			del self.silbidos[pid]

	def despues(self, segundos: float, clave: str, pos, cat: str = "efectos", vol: float = 1.0, ref: float = 3.0, maximo: float = 60.0) -> None:
		if len(self.pendientes) < 60:
			self.pendientes.append((self.t + segundos, clave, pos, cat, vol, ref, maximo))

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
			self.sonar(clave, tuple(s["pos"]), "efectos", 0.7, ref=6.0, maximo=200.0)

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
		t = e["tipo"]
		pos = tuple(e["pos"]) if e.get("pos") is not None else None
		mio = e.get("quien") == self.jugador_id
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
			if not grande and d > 350:
				self.sonar("disparo_lejano", pos, "efectos", 1.0, ref=40.0, maximo=1800.0)
			elif grande and d > 1200:
				self.sonar("explosion_lejana", pos, "efectos", 0.8, ref=80.0, maximo=5000.0)
			else:
				tono = 1.0 + (hash((round(self.t, 3), e.get("quien"))) % 31 - 15) / 1000.0     # ±1,5 %: la misma arma, sin sonar a máquina
				vol = (1.0 if self.__dict__.get("_en_vehiculo") else 0.85) if mio else 1.0     # desde un vehículo, entre motores (foro, 1.4.7)
				self.sonar(clave, None if mio else pos, "efectos", vol, tono, ref=12.0 if grande else 7.0, maximo=4000.0 if grande else 1500.0)
			if d < 40 and dat.get("modo") == "bala":
				p = None if mio else pos
				self.despues(0.35 + (hash((self.t, e.get("quien"))) % 20) / 100, "casquillo", p, "efectos", 0.35, 1.5, 25.0)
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
				self.sonar(clave, pos, "efectos", 0.6, ref=2.0, maximo=70.0)
				if m in ("piedra", "metal", "hormigon") and (hash((round(self.t, 2), pos[0])) % 4) == 0:
					self.sonar("rebote", pos, "efectos", 0.7, ref=3.0, maximo=90.0)
		elif t == "bala_pasa":
			self.sonar("bala_pasa", pos, "efectos", 1.0, ref=2.0, maximo=10.0, retrasar=False)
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
			if d > 900:

				self.sonar("explosion_lejana", pos, "efectos", 1.0, ref=80.0, maximo=6000.0)
			else:
				# Las bombas y la artillería se oyen mucho más lejos que una granada: con el mismo alcance, desde el avión
				# la explosión de tu bomba sonaba como un golpe flojo.
				ref = {"explosion_bomba": 45.0, "explosion_artilleria": 30.0, "explosion_objetivo": 30.0}.get(clave, 15.0)
				self.sonar(clave, pos, "efectos", 1.0, ref=ref, maximo=5000.0)
			if d < 70 and not e.get("agua"):
				self.despues(0.5, "metralla", pos, "efectos", 0.8, 6.0, 120.0)
		elif t == "vehiculo_destruido":
			self.sonar("explosion_vehiculo", pos, "efectos", 1.0, ref=15.0, maximo=4000.0)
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
		elif t == "muerte" and pos:
			if e.get("arma") == "cuchillo":
				pass                                   # el cuchillo no deja gritar: silencio
			elif e.get("victima") != self.jugador_id:
				self.sonar("muerte", pos, "efectos", 0.8, ref=4.0, maximo=120.0)
		elif t == "curar":
			self.sonar("curar", pos, "efectos", 0.8, ref=2.0, maximo=30.0)
		elif t == "reparar":
			self.sonar("reparar", pos, "efectos", 0.8, ref=3.0, maximo=40.0)
		elif t in ("municion", "reabastecido"):
			self.sonar("municion", pos, "efectos", 0.8, ref=2.0, maximo=30.0)
		elif t == "carga_colocada":
			self.sonar("carga_colocar", None, "efectos", 0.8)
		elif t == "mina_colocada":
			self.sonar("mina_colocar", None, "efectos", 0.8)
		elif t == "aparicion" and mio:
			self.sonar("aparicion", None, "interfaz", 0.8)

	def parar_todo(self) -> None:
		for h in self.motores.values():
			for hh in h.values():
				self.motor.parar(hh)
		self.motores.clear()
		for hh in list(getattr(self, "_capas", {}).values()) + [f[1] for f in self.__dict__.pop("_fuegos", [])] + list(self.__dict__.pop("_sirenas", {}).values()) + [self.amb, self.amb_lejos, self.latido, self.sirena, self.respiracion]:
			self.motor.parar(hh)
		self.amb = self.amb_lejos = self.latido = self.sirena = self.respiracion = None
		self.pendientes.clear()
		self.retrasados.clear()
		self.amb_clave = ""
		self.motor.ocluir = None
		self.motor.propagador = None
		self.motor.parar_todo(salvo=("interfaz",))
