"""Ayudas de orientación y de combate de la 1.4.0 (adjuntos/investigacion_mejoras.md, propuestas 2 a 13, 15 y 21).

- «¿Dónde estoy?» en una frase con la bandera más cercana y el frente, y estado más completo (2).
- Radar con categorías, alcance y número de contactos configurables; radar solo de enemigos y de objetos (4).
- Giro instantáneo a un punto cardinal (5); el giro hacia la baliza ya existía (encarar_tramo).
- Escáner direccional que se apunta con las flechas sin girar al soldado (6).
- Descripción de la zona en la que estás (7).
- Roce que sube al acercarse a un borde peligroso y avisos de «aquí se puede» (8).
- Bastón: barrido rápido de izquierda a derecha con un timbre por tipo de obstáculo (9).
- Avisos de «te han visto» y «te apuntan» (10) y «¡Cuerpo a tierra!» si la artillería va a caer cerca (11).
- Pérdida de fijación, tono de distancia al blanco y paso al siguiente blanco al abatirlo (12).
- Narración de la muerte: quién, con qué, a qué distancia y desde dónde (13).
- Hemorragia, vendaje, herido grave y arrastre (15).
- Verbosidad por canal (21).
Las reglas del servidor (info["reglas"]) pueden quitar el giro instantáneo y los avisos de te apuntan y te han visto.
"""
from __future__ import annotations

import math

from ..mundo import geometria as geo
from ..nucleo.i18n import tr
from ..simulacion import datos
from ..simulacion.entidades import Entrada
from . import ayudas
from .menus import Pantalla

BLANDOS = {"seto", "alambrada", "arbusto", "erizo", "escombros", "ruina", "sacos", "palmera"}
BAJOS = {"muro", "sacos", "ruina", "escombros", "roca", "seto"}
CARDINALES = [(0, "norte"), (90, "este"), (180, "sur"), (270, "oeste")]


def verbosidad(cfg, canal: str) -> str:
	v = cfg.obtener("avisos.verbosidad", {}) or {}
	return v.get(canal, "normal") if isinstance(v, dict) else "normal"


class Orientacion:
	def __init__(self, juego):
		self.j = juego
		self.t_borde = 0.0
		self.se_puede_dicho: dict = {}
		self.visto = False
		self.t_visto = -99.0
		self.t_apuntan = -99.0
		self.avisados_cae: set = set()
		self.blanco_previo = None
		self.fijado_previo = False
		self.t_distancia = 0.0
		self.t_sangrado = -99.0
		self.sangraba = False
		self.herido_previo = False
		self.t_herido_dicho = -99.0
		self.ultima_muerte = ""

	@property
	def cfg(self):
		return self.j.cfg

	def _regla(self, nombre: str, defecto=True):
		return (self.j.info.get("reglas") or {}).get(nombre, defecto)

	# ------------------------------------------------------------------ paso
	def paso(self, dt: float) -> None:
		j = self.j
		yo = j.yo
		if not yo or not yo.get("vivo"):
			self.visto = False
			self.herido_previo = False
			if hasattr(j.app.motor, "poner_supresion"):
				j.app.motor.poner_supresion(0)
			return
		try:
			# 14. Supresión sentida: el motor cierra los agudos y sube respiración y latido (la intensidad, en Opciones).
			sup = float(yo.get("supresion", 0.0) or 0.0)
			if sup > 0.05 and hasattr(j.app.motor, "poner_supresion"):
				j.app.motor.poner_supresion(sup)
			self._heridas(yo)
			if yo.get("incapacitado_hasta", 0) > 0:
				return
			if j.contexto() == "pie" and not yo.get("nadando"):
				self._bordes(yo)
				self._se_puede(yo)
			self._visto(yo)
			self._apuntado(yo)
			self._cuerpo_a_tierra(yo)
			self._fijacion()
		except Exception:
			j.app.fallo("las ayudas de orientación")

	# ------------------------------------------------------------------ 2. dónde estoy y estado
	def donde(self) -> str:
		j = self.j
		p = j.yo.get("pos", [0, 0, 0])
		base = ayudas.donde(j.mapa, p, j.rumbo_oyente())
		mi = j.yo.get("equipo")
		banderas = j.estado.get("banderas", [])
		extra = []
		if banderas:
			cerca = min(banderas, key=lambda b: math.dist(p[:2], b["pos"][:2]))
			dueño = tr("nuestra") if cerca["dueño"] == mi else tr("neutral") if cerca["dueño"] == "neutral" else tr("enemiga")
			extra.append(tr("Bandera más cercana: {n}, {d}, {r}").format(n=cerca["nombre"], d=dueño,
						 r=ayudas.relativa(p, j.rumbo_oyente(), cerca["pos"], False)))
			frente = [b for b in banderas if b["dueño"] != mi]
			if frente:
				f = min(frente, key=lambda b: math.dist(p[:2], b["pos"][:2]))
				if f is not cerca:
					extra.append(tr("frente más cercano: {n}, {r}").format(n=f["nombre"], r=ayudas.relativa(p, j.rumbo_oyente(), f["pos"], False)))
		if verbosidad(self.cfg, "orientacion") == "breve":
			return base
		return base + (" " + ". ".join(extra) + "." if extra else "")

	def estado_extra(self) -> str:
		"""Lo que se añade al estado del soldado: postura, heridas, tickets y escuadra."""
		j = self.j
		yo = j.yo
		partes = []
		postura = yo.get("postura", "pie")
		if postura != "pie":
			partes.append(tr("agachado") if postura == "agachado" else tr("tumbado"))
		if yo.get("sangrado", 0) > 0:
			partes.append(tr("sangrando"))
		tk = j.estado.get("tickets") or {}
		mi = yo.get("equipo", "A")
		otro = "B" if mi == "A" else "A"
		if tk and verbosidad(self.cfg, "orientacion") != "breve":
			partes.append(tr("tickets {a} contra {b}").format(a=tk.get(mi, 0), b=tk.get(otro, 0)))
		esc = yo.get("escuadra", 0)
		if esc:
			vivos = sum(1 for s in j.estado.get("soldados", []) if s.get("equipo") == mi and s.get("escuadra") == esc and s.get("vivo"))
			partes.append(tr("escuadra: {n} vivos").format(n=vivos))
		return ". ".join(partes)

	# ------------------------------------------------------------------ 4. radar con categorías
	def radar(self, categorias=None) -> None:
		j = self.j
		yo = j.yo
		if not yo:
			return
		modo = self.cfg.obtener("juego.radar", "completo")
		if modo == "no":
			j.decir(tr("El radar está desactivado en este perfil: guíate por el oído."))
			return
		cats = set(categorias or self.cfg.obtener("orientacion.radar_categorias", ["enemigos", "aliados", "vehiculos", "objetivos"]) or [])
		if modo == "aliados":
			cats.discard("enemigos")
		alcance = float(self.cfg.obtener("orientacion.radar_alcance", 400))
		maximo = int(self.cfg.obtener("orientacion.radar_maximo", 7))
		p = j.oyente()
		mi = yo.get("equipo")
		contactos = []
		for s in j.estado.get("soldados", []):
			if not s.get("vivo"):
				continue
			d = math.dist(p[:2], s["pos"][:2])
			if d > alcance:
				continue
			if s["equipo"] != mi and "enemigos" in cats:
				contactos.append((0, d, s["pos"], "radar_enemigo", self._nombre_soldado(s, True)))
			elif s["equipo"] == mi and "aliados" in cats and d < min(alcance, 150):
				nombre = s["nombre"] + (" " + tr("herido grave") if s.get("herido") else "")
				contactos.append((2, d, s["pos"], "radar_aliado", nombre))
		if "vehiculos" in cats:
			for v in j.estado.get("vehiculos", []):
				if v.get("destruido") or v["tipo"] == "portaaviones":
					continue
				d = math.dist(p[:2], v["pos"][:2])
				libre = v["equipo"] in (mi, "") and any(a[0] is None for a in v["asientos"])
				if d <= alcance and libre:
					contactos.append((3, d, v["pos"], "radar_vehiculo", tr("{v} libre").format(v=datos.vehiculos().get(v["tipo"], {}).get("nombre", v["tipo"]))))
		if "objetivos" in cats:
			for b in j.estado.get("banderas", []):
				d = math.dist(p[:2], b["pos"][:2])
				if d <= alcance * 2 and b["dueño"] != mi:
					pos = (b["pos"][0], b["pos"][1], j.mapa.altura(b["pos"][0], b["pos"][1]) + 1.0)
					contactos.append((1, d, pos, "radar_bandera", tr("Bandera {n}").format(n=b["nombre"])))
			for o in j.estado.get("objetivos", []):
				if not o.get("destruido"):
					d = math.dist(p[:2], o["pos"][:2])
					pos = tuple(o["pos"]) if len(o["pos"]) >= 3 else (o["pos"][0], o["pos"][1], j.mapa.altura(o["pos"][0], o["pos"][1]))
					contactos.append((1, d, pos, "radar_bandera", o.get("nombre", tr("objetivo"))))
		contactos.sort(key=lambda c: (c[0], c[1]))
		if not contactos:
			j.decir(tr("Sin contactos de ese tipo a menos de {m}.").format(m=geo.metros(alcance)))
			return
		frases = []
		for i, (_, d, pos, clave, nombre) in enumerate(contactos[:maximo]):
			frases.append(f"{nombre} {ayudas.relativa(p, j.rumbo_oyente(), pos)}")
			j._ping_diferido(0.35 * i, clave, tuple(pos))
		j.decir(". ".join(frases) + ".")

	def _nombre_soldado(self, s: dict, enemigo: bool) -> str:
		j = self.j
		if s.get("vehiculo") is not None:
			veh = next((v for v in j.estado.get("vehiculos", []) if v["id"] == s["vehiculo"]), None)
			if veh:
				return tr("Enemigo en {v}").format(v=datos.vehiculos().get(veh["tipo"], {}).get("nombre", ""))
		clase = datos.clases().get(s.get("clase"), {}).get("nombre", "").lower()
		return (tr("Enemigo") + " " + clase).strip() if enemigo else s.get("nombre", "")

	# ------------------------------------------------------------------ 21. verbosidad por canal
	def texto_bandera(self, e: dict, breve: str, normal: str) -> str:
		nivel = verbosidad(self.cfg, "objetivos")
		if nivel == "breve":
			return breve
		if nivel == "detallado" and e.get("pos"):
			z = self.j.mapa.zona_de(e["pos"][0], e["pos"][1])
			rel = ayudas.relativa(self.j.oyente(), self.j.rumbo_oyente(), e["pos"], False)
			return normal.rstrip(".!") + (f", {z.nombre}" if z is not None and z.nombre != e.get("nombre") else "") + f", {rel}."
		return normal

	def texto_radio(self, e: dict, mensaje: str) -> str:
		nivel = verbosidad(self.cfg, "radio")
		if nivel == "breve":
			return mensaje
		texto = tr("Radio, {q}: {m}").format(q=e.get("quien_nombre", ""), m=mensaje)
		if nivel == "detallado" and e.get("pos"):
			texto += " " + ayudas.relativa(self.j.oyente(), self.j.rumbo_oyente(), e["pos"], False) + "."
		return texto

	# ------------------------------------------------------------------ 5. giro a un punto cardinal
	def girar_cardinal(self) -> None:
		j = self.j
		if not self._regla("giro_instantaneo", True):
			j.decir(tr("Las reglas de este servidor no permiten el giro instantáneo."))
			return
		r = j.rumbo_oyente()
		# El siguiente punto cardinal en el sentido de las agujas del reloj (o el norte si ya estás casi en uno).
		siguiente = min(CARDINALES, key=lambda c: (c[0] - r - 5) % 360)
		destino, nombre = siguiente
		if j.contexto() == "avion":
			j.decir(tr("Para ir al {c}, gira {g} grados.").format(c=geo.punto_cardinal(destino), g=int(round(geo.dif_angulo(r, destino)))))
			return
		delta = geo.dif_angulo(r, destino)
		e = Entrada(acciones=[])
		e.giro_delta = delta
		if j.contexto() == "pie":
			j.rumbo_local = geo.norm_rumbo(j.rumbo_local + delta)
		j.f.enviar(e)
		j.audio.sonar("brujula_norte", None, "navegacion", 0.6, 1.0 if destino == 0 else 0.8)
		j.decir(tr("Mirando al {c}.").format(c=geo.punto_cardinal(destino)))

	# ------------------------------------------------------------------ 7. zonas
	def describir_zona(self) -> None:
		j = self.j
		p = j.yo.get("pos", [0, 0, 0])
		z = j.mapa.zona_de(p[0], p[1])
		if z is None:
			j.decir(tr("No estás en ninguna zona con nombre. {d}").format(d=ayudas.donde(j.mapa, p, j.rumbo_oyente())))
			return
		texto = getattr(z, "descripcion", "") or self._descripcion_automatica(z)
		j.decir(f"{z.nombre}. {texto}")

	def _descripcion_automatica(self, z) -> str:
		j = self.j
		tipos = {"pueblo": tr("Un pueblo"), "puerto": tr("Un puerto"), "playa": tr("Una playa"), "bosque": tr("Un bosque"), "ruinas": tr("Ruinas"),
				 "selva": tr("Selva"), "nieve": tr("Terreno nevado"), "montana": tr("Terreno de montaña"), "base": tr("Una base"),
				 "aerodromo": tr("Un aeródromo"), "campo": tr("Campo abierto"), "desierto": tr("Desierto")}
		partes = [tipos.get(z.ambiente, tr("Una zona del mapa")) + " " + tr("de unos {m} de ancho").format(m=geo.metros(z.radio * 2))]
		casas = [e for e in j.mapa.edificios if math.hypot(e.centro()[0] - z.x, e.centro()[1] - z.y) < z.radio]
		if casas:
			partes.append(tr("{n} edificios").format(n=len(casas)))
		banderas = [b["nombre"] for b in j.estado.get("banderas", []) if math.dist((z.x, z.y), b["pos"][:2]) < z.radio]
		if banderas:
			partes.append(tr("con la bandera {b}").format(b=", ".join(banderas)))
		alto = j.mapa.altura(z.x, z.y) - j.mapa.altura(*j.yo.get("pos", [0, 0])[:2])
		if abs(alto) > 8:
			partes.append(tr("más alta que tú") if alto > 0 else tr("más baja que tú"))
		return ", ".join(partes) + "."

	# ------------------------------------------------------------------ 8. bordes y «aquí se puede»
	def _bordes(self, yo) -> None:
		if not self.cfg.obtener("orientacion.bordes", True) or not yo.get("mov"):
			return
		j = self.j
		p = yo.get("pos", [0, 0, 0])
		# 1.4.11 (foro, tyrion-lannister, que se cayó del tejado de una iglesia): el borde se busca hacia donde de verdad
		# vas, también de lado o hacia atrás, no solo hacia donde miras.
		tk = getattr(j, "tk", None)
		pulsada = (lambda k: bool(tk.pulsada(k))) if tk is not None and hasattr(tk, "pulsada") else (lambda k: False)
		fx = (1 if pulsada("adelante") else 0) - (1 if pulsada("atras") else 0)
		fy = (1 if pulsada("derecha") else 0) - (1 if pulsada("izquierda") else 0)
		desvio = math.degrees(math.atan2(fy, fx)) if (fx or fy) else 0.0
		dx, dy, _ = geo.direccion(j.rumbo_local + desvio)
		for d in (1.5, 2.5, 3.5, 4.5):
			x, y = p[0] + dx * d, p[1] + dy * d
			suelo, _ = j.mapa.suelo(x, y, p[2] + 0.5)
			if p[2] - suelo > 2.5 or (j.mapa.es_agua(x, y) and j.mapa.profundidad(x, y) > 1.3):
				intervalo = 0.25 + d * 0.15
				if j.t - self.t_borde >= intervalo:
					self.t_borde = j.t
					j.audio.sonar("borde_cerca", (x, y, suelo), "navegacion", min(1.0, 1.4 - d * 0.2), ref=3.0, maximo=40.0)
				return

	def _se_puede(self, yo) -> None:
		if not self.cfg.obtener("orientacion.se_puede", True):
			return
		j = self.j
		p = yo.get("pos", [0, 0, 0])
		for o in j.mapa.obstaculos_cerca(p[0], p[1]):
			d = math.hypot(o.x - p[0], o.y - p[1]) - o.radio
			if d > 2.2:
				continue
			rel = abs(geo.dif_angulo(j.rumbo_local, geo.rumbo_hacia(p[0], p[1], o.x, o.y)))
			if rel > 35:
				continue
			clave = (round(o.x), round(o.y))
			if j.t - self.se_puede_dicho.get(clave, -999) < 60:
				continue
			texto = ""
			if o.tipo in BAJOS and o.alto <= 1.3:
				texto = tr("{n} bajo: se puede saltar con J o cubrirse agachado.").format(n=ayudas.nombre_obstaculo(o.tipo).capitalize())
			elif o.tipo == "alambrada":
				texto = tr("Alambrada: rodéala, o un ingeniero puede cortarla.")
			elif o.tipo in ("sacos", "muro", "ruina") and o.alto > 1.3:
				texto = tr("{n} alto: buena cobertura.").format(n=ayudas.nombre_obstaculo(o.tipo).capitalize())
			if texto:
				self.se_puede_dicho[clave] = j.t
				j.audio.sonar("se_puede", (o.x, o.y, p[2] + 0.5), "navegacion", 0.6, ref=3.0, maximo=30.0)
				if verbosidad(self.cfg, "orientacion") != "breve":
					j.decir_aviso("se_puede", texto, 4.0, 1)
				return

	# ------------------------------------------------------------------ 9. bastón
	def baston(self) -> None:
		j = self.j
		yo = j.yo
		if not yo:
			return
		x, y, z = j.oyente()
		alcance = float(self.cfg.obtener("orientacion.baston_alcance", 8.0))
		ojo = (x, y, z + 0.6)
		resumen = []
		for i, rel in enumerate((-60, -40, -20, 0, 20, 40, 60)):
			dx, dy, _ = geo.direccion(j.rumbo_oyente() + rel)
			g = j.mapa.rayo(ojo, (x + dx * alcance, y + dy * alcance, z + 0.6), paso=0.5)
			dist = g[0] * alcance if g else alcance
			clave = "baston_libre"
			if g:
				if g[1] == "obstaculo" and getattr(g[2], "tipo", "") in BLANDOS:
					clave = "baston_blando"
				elif g[1] == "agua":
					clave = "baston_agua"
				else:
					clave = "baston_solido"
			else:
				suelo0 = j.mapa.suelo(x, y, z + 0.5)[0]
				d = 1.0
				while d <= alcance:
					px, py = x + dx * d, y + dy * d
					s, sup = j.mapa.suelo(px, py, z + 0.5)
					if suelo0 - s > 2.0 or (j.mapa.es_agua(px, py) and j.mapa.profundidad(px, py) > 1.3):
						clave, dist = "baston_agua", d
						break
					d += 1.0
			pos = (x + dx * max(1.0, dist), y + dy * max(1.0, dist), z + 1.0)
			j._ping_diferido(0.09 * i, clave, pos)
			if rel == 0:
				resumen.append({"baston_libre": tr("delante libre"), "baston_blando": tr("delante obstáculo bajo a {m}"),
								"baston_agua": tr("delante desnivel o agua a {m}"), "baston_solido": tr("delante obstáculo a {m}")}[clave].format(m=geo.metros(dist)))
		if verbosidad(self.cfg, "orientacion") == "detallado" and resumen:
			j.decir(resumen[0].capitalize() + ".")

	# ------------------------------------------------------------------ 10. te han visto, te apuntan
	def _visto(self, yo) -> None:
		visto = bool(yo.get("visto"))
		if visto and not self.visto and self.cfg.obtener("combate.te_han_visto", True) and self._regla("aviso_te_han_visto", True):
			if self.j.t - self.t_visto > 8:
				self.t_visto = self.j.t
				desde = yo.get("visto_desde")
				self.j.audio.sonar("te_han_visto", tuple(desde) if desde else None, "navegacion", 0.8, ref=8.0, maximo=800.0)
				if verbosidad(self.cfg, "combate") != "breve" and (yo.get("en_sigilo") or self.j.estado.get("sigilo") or verbosidad(self.cfg, "combate") == "detallado"):
					lado = ""
					if desde:
						o = self.j.oyente()
						lado = " " + geo.lado(geo.dif_angulo(self.j.rumbo_oyente(), geo.rumbo_hacia(o[0], o[1], desde[0], desde[1])))
					self.j.decir_aviso("visto", tr("Te han visto") + lado + ".", 6.0, 2)
		self.visto = visto

	def _apuntado(self, yo) -> None:
		desde = yo.get("apuntado_desde")
		if not desde or not self.cfg.obtener("combate.te_apuntan", True) or not self._regla("aviso_te_apuntan", True):
			return
		if self.j.t - self.t_apuntan >= 1.2:
			self.t_apuntan = self.j.t
			self.j.audio.sonar("te_apuntan", tuple(desde), "navegacion", 0.7, ref=30.0, maximo=2000.0, retrasar=False)
			mando = getattr(self.j.app, "mando", None)
			if mando is not None:
				o = self.j.oyente()
				rel = geo.dif_angulo(self.j.rumbo_oyente(), geo.rumbo_hacia(o[0], o[1], desde[0], desde[1]))
				mando.aviso_vibracion("bala", math.sin(math.radians(rel)))

	# ------------------------------------------------------------------ 11. cuerpo a tierra
	def _cuerpo_a_tierra(self, yo) -> None:
		if not self.cfg.obtener("combate.cuerpo_a_tierra", True):
			return
		j = self.j
		p = yo.get("pos", [0, 0, 0])
		for pr in j.estado.get("proyectiles", []):
			if pr["id"] in self.avisados_cae or pr.get("parado"):
				continue
			fam = datos.generico(pr.get("arma", ""))
			if fam in ("granada", "explosivo", "cohete") or pr.get("equipo") == yo.get("equipo"):
				continue
			caida = self._punto_caida(pr)
			if caida is None:
				continue
			x, y, t_caida = caida
			if math.hypot(x - p[0], y - p[1]) < 25 and t_caida < 5.0:
				self.avisados_cae.add(pr["id"])
				if j.t - getattr(self, "_t_cuerpo_tierra", -99.0) < 3.0:
					continue                              # una salva entera: un solo aviso (1.4.10, antes uno por proyectil)
				self._t_cuerpo_tierra = j.t
				# Un compañero cercano lo grita con su voz grabada; si no hay nadie cerca, lo dice la voz del juego.
				mi = yo.get("equipo")
				cerca = [s for s in j.estado.get("soldados", []) if s.get("equipo") == mi and s.get("vivo") and math.dist(s["pos"][:2], p[:2]) < 40]
				if cerca and j._voces_activas() and j.app.voces.tiene(j.app.voces.voz_de(cerca[0]["id"], mi), "grito_cuerpo_a_tierra"):
					j.grito("grito_cuerpo_a_tierra", cerca[0]["id"], mi, cerca[0]["pos"], 2.0)
				else:
					j.app.voz.decir(tr("¡Cuerpo a tierra!"), True, 4)
				mando = getattr(j.app, "mando", None)
				if mando is not None:
					mando.aviso_vibracion("granada")

	def _punto_caida(self, pr):
		(x, y, z), (vx, vy, vz) = pr["pos"], pr.get("vel", [0, 0, 0])
		g = 9.81 * float(datos.arma(pr.get("arma", "")).get("gravedad", 1.0) or 1.0)
		if g <= 0:
			return None
		suelo = self.j.mapa.altura(x, y)
		h = z - suelo
		# z + vz t - g t²/2 = suelo  ->  t = (vz + sqrt(vz² + 2 g h)) / g
		disc = vz * vz + 2 * g * max(0.0, h)
		t = (vz + math.sqrt(disc)) / g
		if t <= 0 or t > 30:
			return None
		return x + vx * t, y + vy * t, t

	# ------------------------------------------------------------------ 12. fijación
	def _fijacion(self) -> None:
		j = self.j
		if j.blanco is not None and self.blanco_previo == j.blanco and self.fijado_previo and not j.fijado:
			if self.cfg.obtener("combate.perder_fijacion", True):
				j.audio.sonar("fijacion_perdida", None, "navegacion", 0.6)
		self.blanco_previo = j.blanco
		self.fijado_previo = j.fijado
		if j.blanco is None or not self.cfg.obtener("combate.tono_distancia", True) or int(self.cfg.obtener("juego.asistencia_punteria", 2)) < 2:
			return
		s = next((x for x in j.estado.get("soldados", []) if x["id"] == j.blanco), None)
		if s is None:
			return
		d = math.dist(j.oyente(), s["pos"])
		intervalo = max(0.18, min(1.2, d / 250.0))
		if j.t - self.t_distancia >= intervalo:
			self.t_distancia = j.t
			j.audio.sonar("blanco_distancia", None, "navegacion", 0.4, max(0.6, 1.6 - d / 600.0))

	def blanco_abatido(self, victima) -> None:
		j = self.j
		if victima == j.blanco and self.cfg.obtener("combate.siguiente_blanco", True):
			j.blanco = None
			if j._candidatos():
				j._elegir_blanco(1)

	# ------------------------------------------------------------------ 13. narración de la muerte
	def narrar_muerte(self, e: dict) -> str:
		j = self.j
		modo = self.cfg.obtener("combate.narrar_muerte", "completa")
		quien = e.get("asesino_nombre")
		arma = e.get("arma", "")
		if arma == "suicidio":
			texto = tr("Has abandonado el cuerpo.")
		elif arma == "desangrado":
			texto = tr("Te has desangrado.")
		elif arma == "caida":
			texto = tr("Has muerto por la caída.")
		elif not quien or e.get("asesino") == j.jid:
			texto = tr("Has caído.")
		elif modo == "breve" or modo == "no":
			texto = tr("Has caído. Te ha abatido {q}.").format(q=quien)
		else:
			nombre_arma = datos.arma(arma).get("nombre", "") if arma else ""
			if e.get("vehiculo_asesino"):
				nombre_arma = datos.vehiculos().get(e["vehiculo_asesino"], {}).get("nombre", nombre_arma)
			clase = datos.clases().get(e.get("clase_asesino", ""), {}).get("nombre", "").lower()
			partes = [tr("Te ha abatido {q}").format(q=quien) + (f", {clase}" if clase and not e.get("vehiculo_asesino") else "")]
			if nombre_arma:
				partes.append(tr("con {a}").format(a=nombre_arma))
			desde = e.get("desde")
			yo_pos = e.get("pos") or j.yo.get("pos")
			if desde and yo_pos:
				d = math.dist(desde[:2], yo_pos[:2])
				partes.append(tr("a {m}").format(m=geo.metros(d)))
				rumbo = geo.rumbo_hacia(yo_pos[0], yo_pos[1], desde[0], desde[1])
				partes.append(tr("desde el {c}").format(c=geo.punto_cardinal(rumbo)))
				ed = j.mapa.edificio_en(desde[0], desde[1])
				if ed is not None and desde[2] >= ed.techo - 0.5:
					partes.append(tr("desde el tejado de {n}").format(n=ed.nombre))
				elif ed is not None:
					partes.append(tr("desde dentro de {n}").format(n=ed.nombre))
				elif desde[2] - yo_pos[2] > 6:
					partes.append(tr("desde más arriba"))
				zona = j.mapa.zona_de(desde[0], desde[1])
				if zona is not None and ed is None:
					partes.append(tr("en {z}").format(z=zona.nombre))
			texto = ", ".join(partes) + "."
		self.ultima_muerte = texto
		return texto

	# ------------------------------------------------------------------ 15. heridas
	def _heridas(self, yo) -> None:
		j = self.j
		herido = yo.get("incapacitado_hasta", 0) > 0
		if herido and not self.herido_previo:
			j.app.voz.decir(tr("Estás herido grave. Los compañeros te oyen pedir un sanitario: un médico puede levantarte y cualquiera "
							   "puede arrastrarte a cubierto. Si nadie llega, morirás."), True, 4)
			self.t_herido_dicho = j.t
		if herido:
			queda = yo.get("incapacitado_hasta", 0) - j.estado.get("t", 0)
			if j.t - self.t_herido_dicho >= 8 and queda > 0:
				self.t_herido_dicho = j.t
				j.decir_aviso("herido", tr("Quedan {s} segundos.").format(s=int(queda)), 6.0, 2)
		self.herido_previo = herido
		sangra = yo.get("sangrado", 0) > 0 and yo.get("vendando_hasta", 0) <= 0
		if sangra and j.t - self.t_sangrado >= 3.0:
			self.t_sangrado = j.t
			j.audio.sonar("sangrado", None, "navegacion", 0.6)
			if not self.sangraba:
				tecla = j.tk.texto_teclas("vendar") or "Control+F"
				j.decir_aviso("sangrado", tr("Estás sangrando: véndate con {t} quieto, o busca un médico.").format(t=tecla), 10.0, 3)
		self.sangraba = sangra


class EscanerDireccional(Pantalla):
	no_pausa = True                   # la partida sigue mientras apuntas el escáner
	"""Escáner que se apunta (6): flechas izquierda y derecha giran el haz sin girar al soldado, arriba y abajo cambian
	el alcance, Intro te gira hacia esa dirección y Escape vuelve. La partida sigue mientras tanto."""

	def __init__(self, app, juego):
		super().__init__(app)
		self.j = juego
		self.off = 0.0
		self.alcance = float(app.cfg.obtener("orientacion.escaner_alcance", 40.0))
		self.paso = float(app.cfg.obtener("orientacion.escaner_paso", 15))

	def al_entrar(self) -> None:
		self.decir(tr("Escáner direccional. Flechas izquierda y derecha para apuntar, arriba y abajo para el alcance, Intro para girarte hacia allí, Escape para salir."))
		self._explorar(False)

	def _explorar(self, interrumpir=True) -> None:
		j = self.j
		x, y, z = j.oyente()
		rumbo = j.rumbo_oyente() + self.off
		dx, dy, _ = geo.direccion(rumbo)
		g = j.mapa.rayo((x, y, z + 1.2), (x + dx * self.alcance, y + dy * self.alcance, z + 1.2), paso=0.8)
		lado = geo.lado(self.off) if abs(self.off) > 1 else tr("delante")
		if g:
			d = g[0] * self.alcance
			if g[1] == "edificio":
				que = tr("pared de {n}").format(n=g[2].nombre)
			elif g[1] == "obstaculo":
				que = ayudas.nombre_obstaculo(g[2].tipo)
			elif g[1] == "agua":
				que = tr("agua")
			else:
				que = tr("pendiente fuerte")
			texto = f"{lado}: {que} {tr('a')} {geo.metros(d)}"
		else:
			d = self.alcance
			texto = f"{lado}: {tr('libre hasta')} {geo.metros(self.alcance)}"
		# Lo que se sabe de enemigos y vehículos en ese haz (solo lo que tu equipo ve de verdad).
		vistos = []
		for s in j.estado.get("soldados", []):
			if s.get("vivo") and s["equipo"] != (j.yo or {}).get("equipo"):
				dd = math.dist((x, y), s["pos"][:2])
				if dd <= self.alcance * 3 and abs(geo.dif_angulo(rumbo, geo.rumbo_hacia(x, y, s["pos"][0], s["pos"][1]))) < 10:
					vistos.append(tr("enemigo a {m}").format(m=geo.metros(dd)))
		if vistos:
			texto += ". " + ", ".join(vistos[:3])
		j.audio.sonar("escaner_ping", (x + dx * max(2.0, d), y + dy * max(2.0, d), z + 1.2), "navegacion", 0.7, ref=4.0, maximo=300.0, retrasar=False)
		self.decir(texto + ".", interrumpir)

	def tecla(self, ev) -> None:
		import pygame
		k = ev.key
		if k == pygame.K_LEFT:
			self.off = geo.norm_rumbo(self.off - self.paso + 180) - 180
			self._explorar()
		elif k == pygame.K_RIGHT:
			self.off = geo.norm_rumbo(self.off + self.paso + 180) - 180
			self._explorar()
		elif k == pygame.K_UP:
			self.alcance = min(200.0, self.alcance * 1.5)
			self.decir(tr("Alcance {m}.").format(m=geo.metros(self.alcance)))
		elif k == pygame.K_DOWN:
			self.alcance = max(5.0, self.alcance / 1.5)
			self.decir(tr("Alcance {m}.").format(m=geo.metros(self.alcance)))
		elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
			j = self.j
			e = Entrada(acciones=[])
			e.giro_delta = self.off
			if j.contexto() == "pie":
				j.rumbo_local = geo.norm_rumbo(j.rumbo_local + self.off)
			j.f.enviar(e)
			self.off = 0.0
			self.app.quitar(self)
			self.decir(tr("Te giras hacia allí."))
		elif k == pygame.K_ESCAPE:
			self.app.quitar(self)
			self.decir(tr("Escáner cerrado."))
		elif k == pygame.K_F1:
			self.decir(tr("Escáner direccional: apunta un haz sin girarte. Izquierda y derecha giran el haz {p} grados, arriba y abajo cambian el alcance, "
						  "Intro te gira hacia donde apunta y Escape vuelve a la partida.").format(p=int(self.paso)))
