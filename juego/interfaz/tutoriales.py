"""Tutoriales guiados: cada uno es una lista de pasos con una instrucción hablada y una condición que se comprueba en
la partida real (no se da un paso por hecho solo por haberlo explicado).

La K dice el objetivo (el paso actual) y Mayúsculas K repite la última instrucción; Mayúsculas O da una pista, y si la
persona lleva un rato atascada en un paso llega una pista sola (juego/interfaz/guia_partida.py). Al terminar, el
tutorial queda apuntado en el perfil.
"""
from __future__ import annotations

import math
import re

from ..mundo import catalogo
from ..mundo import geometria as geo
from ..nucleo.i18n import es, tr
from ..simulacion import datos
from . import partida


def _veh(j):
	v = j.mi_vehiculo()
	return datos.tipo_base(v["tipo"]) if v else None


def _agl(j):
	v = j.mi_vehiculo()
	if not v:
		return 0.0
	return v["pos"][2] - j.mapa.suelo(v["pos"][0], v["pos"][1], v["pos"][2] + 1)[0]


# Cada paso: (texto con teclado, [texto con mando,] condición). En el texto con mando, {accion} o {accion@contexto} se
# cambia por los botones que la persona tiene asignados (con los nombres de su mando: Xbox, PlayStation o Nintendo), y
# si la acción no tiene botón, por la lista de acciones. {palanca_andar}, {palanca_girar}, {gatillo_disparo} y las del
# avión siguen el esquema del mando (zurdo, una mano, cruceta) elegido en Opciones, Mando (foro: Byron Aguilar, 1.4.6).
_HUECO = re.compile(r"\{(\w+)(?:@(\w+))?\}")


def _palancas(mando) -> dict:
	cfg = mando.cfg
	esquema = cfg.obtener("mando.esquema", "estandar")
	izq, der = tr("la palanca izquierda"), tr("la palanca derecha")
	if cfg.obtener("mando.intercambiar_palancas", False) or esquema == "zurdo":
		izq, der = der, izq
	disparo, correr = "rt", "lt"
	if esquema == "zurdo":
		disparo, correr = "lt", "rt"
	andar, girar = izq, der
	if esquema == "una_mano_izquierda":
		andar = girar = tr("la palanca izquierda")
		disparo = "lt"
	elif esquema == "una_mano_derecha":
		andar = girar = tr("la palanca derecha")
	elif esquema == "digital" or cfg.obtener("mando.movimiento_digital", False):
		andar, girar = tr("la cruceta"), tr("la cruceta")
	invertir = cfg.obtener("mando.invertir_avion", False)
	return {"palanca_andar": andar, "palanca_girar": girar, "gatillo_disparo": mando.nombre_boton(disparo),
			"gatillo_correr": mando.nombre_boton(correr), "palanca_alabeo": izq,
			"palanca_acelerador": tr("{p} hacia delante").format(p=der),
			"palanca_morro": (tr("{p} hacia atrás") if invertir else tr("{p} hacia delante")).format(p=izq)}


def boton(j, aid: str, ctx: str = "pie") -> str | None:
	"""Cómo se hace una acción con el mando: sus botones o, si no tiene, la lista de acciones (None si tampoco)."""
	mando = j.app.mando
	b = mando.botones_de(aid, ctx)
	if b:
		return b
	lista = mando.botones_de("acciones", ctx)
	acc = getattr(j.tk, "acciones", {}).get(aid)
	if lista and acc is not None:
		return tr("{b} y, en la lista de acciones, «{d}»").format(b=lista, d=re.sub(r"\s*\(.*?\)", "", tr(acc.descripcion).split(":")[0]))
	return None


def texto_mando(j, plantilla: str) -> str | None:
	"""El texto de un paso para el mando, con los botones de la persona; None si alguno no se puede decir."""
	especiales = _palancas(j.app.mando)
	if j.app.mando.cfg.obtener("mando.encarar_al_elegir", True):
		especiales["encarar_mando"] = j.app.mando.botones_de("blanco_sig", "pie") or None
	falta = []

	def cambio(m):
		nombre, ctx = m.group(1), m.group(2) or "pie"
		if nombre in especiales and especiales[nombre]:
			return especiales[nombre]
		b = boton(j, "encarar" if nombre == "encarar_mando" else nombre, ctx)
		if b is None:
			falta.append(nombre)
			return ""
		return b

	txt = _HUECO.sub(cambio, plantilla).replace(tr("con pulsar la palanca"), tr("pulsando la palanca"))
	if falta:
		return None
	return re.sub(r"(^|[.!?]\s+)(\w)", lambda m: m.group(1) + m.group(2).upper(), txt)   # «botón Vista…» al empezar una frase


TUTORIALES = [
	{"id": "movimiento", "nombre": es("Moverse y orientarse"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Girar, andar, saber dónde estás, el escáner, la baliza de ruta y las posturas."),
	 "pasos": [
		 (es("Gira con las flechas izquierda y derecha hasta mirar al este. La C te dice el rumbo."), es("Gira con {palanca_girar} a los lados hasta mirar al este. {brujula} te dice el rumbo."), lambda j, t: abs(geo.dif_angulo(j.rumbo_local, 90)) < 25),
		 (es("Camina con la W unos diez metros. Oirás tus pasos según el suelo."), es("Camina unos diez metros empujando {palanca_andar} hacia delante. Oirás tus pasos según el suelo."), lambda j, t: t.recorrido(j) > 10),
		 (es("Pulsa la L para saber dónde estás."), es("Para saber dónde estás, pulsa {donde}."), lambda j, t: "donde" in t.usadas),
		 (es("Pulsa la Q: el escáner dice qué hay alrededor, como un bastón."), es("Pulsa {escaner}: el escáner dice qué hay alrededor, como un bastón."), lambda j, t: "escaner" in t.usadas),
		 (es("Pulsa la B, elige la primera diana o una bandera y sigue el pitido de la baliza hasta llegar. La V dice el siguiente tramo."), es("Pulsa {baliza}, elige la primera diana o una bandera y sigue el pitido de la baliza hasta llegar. {tramo} dice el siguiente tramo."),
		  lambda j, t: t.cuenta.get("llegada", 0) >= 1),
		 (es("Agáchate con la X y vuelve a levantarte con la X."), es("Agáchate con {agachar} y vuelve a levantarte con {agachar}."), lambda j, t: t.cuenta.get("postura_agachado", 0) >= 1 and j.yo.get("postura") == "pie"),
		 (es("Túmbate con la Z y levántate con la J."), es("Túmbate con {tumbar} y levántate con {saltar}."), lambda j, t: t.cuenta.get("postura_tumbado", 0) >= 1 and j.yo.get("postura") == "pie"),
		 (es("Salta con la J."), es("Salta con {saltar}."), lambda j, t: t.cuenta.get("salto", 0) >= 1),
	 ]},
	{"id": "combate", "nombre": es("Combate a pie"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Apuntar con ayuda, disparar, recargar, cambiar de arma y lanzar granadas contra dianas."),
	 "pasos": [
		 (es("Delante de la base hay dianas. Pulsa Tabulador para elegir una: oirás un pitido desde ella, más rápido cuanto mejor apuntas."), es("Delante de la base hay dianas. Pulsa {blanco_sig} para elegir una: oirás un pitido desde ella, más rápido cuanto mejor apuntas."), lambda j, t: "blanco_sig" in t.usadas),
		 (es("Pulsa la T para girarte hacia la diana elegida y dispara con Espacio hasta derribarla."), es("Pulsa {encarar_mando} para girarte hacia la diana elegida y dispara con {gatillo_disparo} hasta derribarla."), lambda j, t: t.cuenta.get("diana", 0) >= 1),
		 (es("Recarga con la R."), es("Recarga con {recargar}."), lambda j, t: t.cuenta.get("recarga_mia", 0) >= 1),
		 (es("Saca la pistola con el 2 y vuelve al arma principal con el 1."), es("Cambia de arma con {arma_sig} y vuelve a pulsarlo hasta tener otra vez el arma principal; cada vez se dice cuál llevas."), lambda j, t: "arma_2" in t.usadas and "arma_1" in t.usadas or t.veces.get("arma_sig", 0) >= 2),
		 (es("Lanza una granada con la G. Explota a los tres segundos y medio."), es("Lanza una granada con {granada}. Explota a los tres segundos y medio."), lambda j, t: t.cuenta.get("granada_mia", 0) >= 1),
		 (es("Derriba tres dianas más. Tumbado o agachado apuntas mejor."), es("Derriba tres dianas más con {blanco_sig} y {gatillo_disparo}. Tumbado o agachado apuntas mejor."), lambda j, t: t.cuenta.get("diana", 0) >= 4),
	 ]},
	{"id": "clases", "nombre": es("Clases, equipo y escuadra"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("El estado, el equipo de clase, la radio, las órdenes y recoger el equipo de otro."),
	 "pasos": [
		 (es("Pulsa la H para oír tu vida, tu arma y tu munición."), es("Pulsa {estado} para oír tu vida, tu arma y tu munición."), lambda j, t: "estado" in t.usadas),
		 (es("Pulsa la F para sacar el equipo de tu clase. Cada clase tiene el suyo: botiquín, llave, prismáticos o minas."), es("Saca el equipo de tu clase con {herramienta}. Cada clase tiene el suyo: botiquín, llave, prismáticos o minas."), lambda j, t: "herramienta" in t.usadas),
		 (es("Abre la radio con la Y y manda un mensaje."), es("Abre la radio con {radio} y manda un mensaje."), lambda j, t: t.cuenta.get("radio_mia", 0) >= 1),
		 (es("Abre las órdenes de la escuadra con la U y da una orden."), es("Abre las órdenes de la escuadra con {ordenes} y da una orden."), lambda j, t: t.cuenta.get("orden_mia", 0) >= 1),
		 (es("Pulsa F11 dos veces para abandonar el cuerpo, y al reaparecer elige la clase Médico."), es("Abandona el cuerpo con {reaparecer} y al reaparecer elige la clase Médico."), lambda j, t: j.yo.get("vivo") and j.yo.get("clase") == "medico"),
		 (es("Como médico, mantén Espacio con el botiquín en la mano (F) para curarte. Si ya tienes toda la vida, este paso cuenta igual al usarlo."), es("Como médico, saca el botiquín ({herramienta}) y mantén {gatillo_disparo} para curarte. Si ya tienes toda la vida, este paso cuenta igual al usarlo."),
		  lambda j, t: t.cuenta.get("curar_mio", 0) >= 1 or ("herramienta" in t.usadas and j.yo.get("vida", 0) >= 100 and t.tiempo_paso > 6)),
	 ]},
	{"id": "terrestres", "nombre": es("Vehículos terrestres y emplazamientos"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Subir al jeep, conducir, cambiar de asiento, el tanque y su torreta, y la artillería."),
	 "pasos": [
		 (es("Pulsa la B y elige el Jeep libre; sigue la baliza hasta él y sube con la E."), es("Pulsa {baliza} y elige el Jeep libre; sigue la baliza hasta él y sube con {usar}."), lambda j, t: _veh(j) == "jeep"),
		 (es("Acelera con la W hasta pasar de 20 kilómetros por hora. La I te dice la velocidad."), es("Acelera empujando {palanca_andar} hacia delante hasta pasar de 20 kilómetros por hora. {info_vehiculo@vehiculo} te dice la velocidad."), lambda j, t: (j.mi_vehiculo() or {}).get("vel", 0) * 3.6 > 20),
		 (es("Gira con la A y la D, y frena con la S."), es("Gira moviendo {palanca_andar} a los lados, y frena tirando de ella hacia atrás."), lambda j, t: "izquierda" in t.ejes or "derecha" in t.ejes),
		 (es("Cambia de asiento con la X: pasarás a la ametralladora."), es("Cambia de asiento con {asiento_sig@vehiculo}: pasarás a la ametralladora."), lambda j, t: t.cuenta.get("asiento", 0) >= 1),
		 (es("Baja con la E. Ahora busca un tanque con la B, Mayúsculas N te dice los vehículos cercanos, y súbete."), es("Baja con {usar@vehiculo}. Ahora busca un tanque con {baliza}, {vehiculos_cerca} te dice los vehículos cercanos, y súbete."), lambda j, t: _veh(j) == "tanque"),
		 (es("En el tanque, las flechas mueven la torreta aparte del casco. Gira la torreta y pulsa la I para oír hacia dónde apunta."), es("En el tanque, {palanca_girar} mueve la torreta aparte del casco. Gira la torreta y pulsa {info_vehiculo@vehiculo} para oír hacia dónde apunta."), lambda j, t: "info_vehiculo" in t.usadas),
		 (es("Dispara el cañón con Espacio. El 2 cambia a la ametralladora."), es("Dispara el cañón con {gatillo_disparo}. {arma_sig@vehiculo} cambia a la ametralladora."), lambda j, t: t.cuenta.get("disparo_mio", 0) >= 1),
		 (es("Baja del tanque y sube a la pieza de artillería de la base. Con las flechas arriba y abajo cambia el alcance; la I lo dice. Dispara una vez."), es("Baja del tanque con {usar@vehiculo} y sube a la pieza de artillería de la base. Moviendo {palanca_girar} hacia delante y hacia atrás cambia el alcance; {info_vehiculo@vehiculo} lo dice. Dispara una vez."),
		  lambda j, t: _veh(j) == "artilleria" and t.cuenta.get("disparo_mio", 0) >= 2),
	 ]},
	{"id": "aviacion", "nombre": es("Aviación: despegar, volar y aterrizar"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("El caza, el despegue, los tonos de vuelo, el asistente de altura y rumbo, la guía de pista y el paracaídas."),
	 "pasos": [
		 (es("Pulsa la B y elige el caza P-51 Mustang libre; ve hasta él y sube con la E."), es("Pulsa {baliza} y elige el caza P-51 Mustang libre; ve hasta él y sube con {usar}."), lambda j, t: _veh(j) == "caza"),
		 (es("Mantén la W para dar acelerador. Al pasar de 150 kilómetros por hora, mantén la flecha arriba para levantar el morro y despegar."), es("Da acelerador manteniendo {palanca_acelerador}. Al pasar de 150 kilómetros por hora, mantén {palanca_morro} para levantar el morro y despegar."),
		  lambda j, t: _veh(j) == "caza" and not (j.mi_vehiculo() or {}).get("en_suelo", True)),
		 (es("Sube hasta 150 metros sobre el suelo. Un tono agudo es que subes; uno grave, que bajas. Si suena la bocina de pérdida, baja el morro."), es("Sube hasta 150 metros sobre el suelo. Un tono agudo es que subes; uno grave, que bajas. Si suena la bocina de pérdida, baja el morro. {info_vehiculo@avion} te dice la altura."),
		  lambda j, t: _agl(j) > 150),
		 (es("Activa el asistente de vuelo con Retroceso: mantiene la altura y el rumbo por ti."), es("Activa el asistente de vuelo con {asistente_vuelo@avion}: mantiene la altura y el rumbo por ti."), lambda j, t: j.asistente is not None),
		 (es("Con el asistente, pulsa la flecha derecha seis veces para girar 90 grados, y espera a que el avión gire."), es("Con el asistente, empuja {palanca_alabeo} a la derecha y suéltala, seis veces, para girar 90 grados, y espera a que el avión gire."), lambda j, t: t.cambio_rumbo(j) > 70),
		 (es("Pulsa la B y elige tu pista. Con el asistente de vuelo activado, el avión hace solo la aproximación, aterriza y frena; sin él, escucharás la guía de dirección, altura y velocidad para aterrizar tú despacio y con poco acelerador."), es("Pulsa {baliza@avion} y elige tu pista. Con el asistente de vuelo activado, el avión hace solo la aproximación, aterriza y frena; sin él, escucharás la guía de dirección, altura y velocidad para aterrizar tú despacio y con poco acelerador."),
		  lambda j, t: t.cuenta.get("aterrizaje", 0) >= 1),
		 (es("Despega otra vez, sube a 200 metros y salta con la E. El paracaídas se abre con la P, o solo cerca del suelo."), es("Despega otra vez, sube a 200 metros y salta con {usar@avion}. El paracaídas se abre con {saltar}, o solo cerca del suelo."),
		  lambda j, t: t.cuenta.get("paracaidas_mio", 0) >= 1),
	 ]},
	{"id": "naval", "nombre": es("Desembarco y barcos"), "mapa": "cabo_tormenta", "modo": "entrenamiento", "aparecer_en": "lancha",
	 "descripcion": es("Aparecer en una lancha, navegar con la sonda, varar en la playa y desembarcar."),
	 "pasos": [
		 (es("Si no estás en una lancha, pulsa F11 dos veces y al aparecer elige una lancha de desembarco como punto de aparición."), es("Si no estás en una lancha, abandona el cuerpo con {reaparecer} y al aparecer elige una lancha de desembarco como punto de aparición."), lambda j, t: _veh(j) == "lancha"),
		 (es("Si no conduces, pulsa la X hasta el asiento del piloto. Luego pulsa la B y elige La playa."), es("Si no conduces, pulsa {asiento_sig@vehiculo} hasta el asiento del piloto. Luego pulsa {baliza@vehiculo} y elige La playa."), lambda j, t: _veh(j) == "lancha" and j.yo.get("asiento") == 0 and j.baliza is not None),
		 (es("Acelera con la W hacia el pitido de la baliza. Cuando haya poco fondo sonará la sonda."), es("Acelera empujando {palanca_andar} hacia delante, hacia el pitido de la baliza. Cuando haya poco fondo sonará la sonda."), lambda j, t: t.cuenta.get("varado", 0) >= 1),
		 (es("Has varado. Desembarca con la E y camina hasta la arena."), es("Has varado. Desembarca con {usar@vehiculo} y camina hasta la arena."), lambda j, t: _veh(j) is None and j.yo.get("vivo") and not j.mapa.es_agua(*j.yo["pos"][:2])),
	 ]},
	{"id": "conquista", "nombre": es("Tu primera conquista"), "mapa": "campo_instruccion", "modo": "conquista", "bots": 3, "dificultad": "facil",
	 "descripcion": es("Una batalla corta contra pocos bots fáciles: capturar una bandera."),
	 "pasos": [
		 (es("Pulsa la O para oír el estado de las banderas."), es("Pulsa {banderas} para oír el estado de las banderas."), lambda j, t: "banderas" in t.usadas),
		 (es("Pulsa la B, elige una bandera que no sea nuestra y sigue la baliza."), es("Pulsa {baliza}, elige una bandera que no sea nuestra y sigue la baliza."), lambda j, t: j.baliza is not None),
		 (es("Quédate en la zona de captura hasta tomarla. Se dice el progreso por cuartos."), lambda j, t: t.cuenta.get("captura_nuestra", 0) >= 1),
		 (es("Pulsa la M para oír los tickets. Sigue jugando hasta el final si quieres: Escape abre el menú."), es("Pulsa {marcador} para oír los tickets. Sigue jugando hasta el final si quieres: {pausa} abre el menú."), lambda j, t: "marcador" in t.usadas),
	 ]},
]


class Tutorial:
	def __init__(self, definicion: dict):
		self.d = definicion
		self.i = 0
		self.usadas: set[str] = set()
		self.veces: dict = {}
		self.j = None
		self.cuenta: dict = {}
		self.ejes: set[str] = set()
		self.t_paso = 0.0
		self.tiempo_paso = 0.0
		self.inicio = None
		self.rumbo0 = None
		self.terminado = False
		self._dicho = False
		self._pendiente = None             # la instrucción dicha, hasta que se oye de verdad
		self._reintentos = 0
		self.aparecido = False

	def anotar(self, aid: str) -> None:
		self.usadas.add(aid)
		self.veces[aid] = self.veces.get(aid, 0) + 1

	def texto_paso(self, i: int) -> str:
		"""La instrucción del paso, con los botones del mando si es lo que se está usando."""
		paso = self.d["pasos"][i]
		j = self.j
		if len(paso) > 2 and j is not None and hasattr(j.app, "con_mando") and j.app.con_mando():
			try:
				txt = texto_mando(j, tr(paso[1]))
			except Exception:
				txt = None
			if txt:
				return txt
		return tr(paso[0])

	def texto_actual(self) -> str:
		if self.terminado:
			return tr("Tutorial terminado.")
		return tr("Paso {i} de {n}: {t}").format(i=self.i + 1, n=len(self.d["pasos"]), t=self.texto_paso(self.i))

	def ayuda_inicial(self) -> str:
		j = self.j
		if j is not None and hasattr(j.app, "con_mando") and j.app.con_mando():
			o, a = j.app.mando.botones_de("objetivo", "pie"), j.app.mando.botones_de("acciones", "pie")
			if o and a:
				return tr("Con el mando, {o} repite el paso, y en la lista de acciones ({a}) está «Pedir una pista».").format(o=o, a=a)
		return tr("Mayúsculas K repite la instrucción y Mayúsculas O te da una pista.")

	def recorrido(self, j) -> float:
		p = j.yo.get("pos")
		if p is None:
			return 0.0
		if self.inicio is None:
			self.inicio = list(p)
		return math.dist(p[:2], self.inicio[:2])

	def cambio_rumbo(self, j) -> float:
		v = j.mi_vehiculo()
		if v is None:
			return 0.0
		if self.rumbo0 is None:
			self.rumbo0 = v["rumbo"]
		return abs(geo.dif_angulo(self.rumbo0, v["rumbo"]))

	def al_evento(self, j, e: dict) -> None:
		t = e["tipo"]
		mio = e.get("quien") == j.jid
		c = self.cuenta
		if t == "objetivo_destruido" and e.get("diana"):
			c["diana"] = c.get("diana", 0) + 1
		elif t == "postura" and mio:
			c[f"postura_{e.get('postura')}"] = c.get(f"postura_{e.get('postura')}", 0) + 1
		elif t in ("salto", "aterrizaje", "varado", "asiento") and (mio or t in ("aterrizaje", "varado") and j._mio_veh(e) or t == "asiento"):
			c[t] = c.get(t, 0) + 1
		elif t == "recarga" and mio:
			c["recarga_mia"] = c.get("recarga_mia", 0) + 1
		elif t == "disparo" and mio:
			c["disparo_mio"] = c.get("disparo_mio", 0) + 1
			if datos.generico(e.get("arma", "")) == "granada":
				c["granada_mia"] = c.get("granada_mia", 0) + 1
		elif t == "radio" and mio:
			k = "orden_mia" if str(e.get("mensaje", "")).startswith("orden_") else "radio_mia"
			c[k] = c.get(k, 0) + 1
		elif t == "curar" and mio:
			c["curar_mio"] = c.get("curar_mio", 0) + 1
		elif t == "paracaidas" and mio:
			c["paracaidas_mio"] = c.get("paracaidas_mio", 0) + 1
		elif t == "bandera" and e.get("estado") == "capturada" and e.get("equipo") == j.yo.get("equipo"):
			c["captura_nuestra"] = c.get("captura_nuestra", 0) + 1

	def _vigilar_instruccion(self, j) -> None:
		"""Si un aviso urgente vació la cola de la voz antes de decir la instrucción, se vuelve a pedir: antes se perdía
		y el tutorial se quedaba callado (no se oía «Paso 1 de 8»)."""
		voz = j.app.voz
		texto = self._pendiente
		if texto in list(getattr(voz, "historial", []))[-30:]:
			self._pendiente = None               # ya se ha dicho
			return
		if any(c[2] == texto for c in getattr(voz, "cola", [])):
			return                               # sigue esperando su turno
		if self._reintentos >= 3:
			self._pendiente = None
			return
		self._reintentos += 1
		voz.decir(texto, False, 2, 30)

	def actualizar(self, j, dt: float) -> None:
		self.j = j
		if self.terminado or not j.yo or not j.yo.get("vivo") and self.i == 0:
			return
		self.tiempo_paso += dt
		if not self._dicho:
			self._dicho = True
			extra = ""
			if self.i == 0 and not getattr(self, "_explicado", False):
				self._explicado = True
				extra = " " + self.ayuda_inicial()
			self._pendiente = self.texto_actual() + extra
			self._reintentos = 0
			j.app.voz.decir(self._pendiente, False, 2, 30)
		elif self._pendiente is not None:
			self._vigilar_instruccion(j)
		for k in ("adelante", "atras", "izquierda", "derecha"):
			if j.tk.pulsada(k):
				self.ejes.add(k)
		mando = getattr(j.app, "mando", None)
		if mando is not None and mando.activo:
			for eje in ("lx", "rx", "ly", "ry"):          # con el mando, mover una palanca cuenta como esas teclas
				v = mando.eje(eje)
				if abs(v) > 0.5:
					self.ejes.add(("derecha" if v > 0 else "izquierda") if eje in ("lx", "rx") else ("atras" if v > 0 else "adelante"))
		try:
			hecho = self.d["pasos"][self.i][-1](j, self)
		except Exception:
			hecho = False
		if hecho:
			self.i += 1
			self.tiempo_paso = 0.0
			self.inicio = None
			self.rumbo0 = None
			j.audio.sonar("mision_hecho", None, "interfaz", 0.8)
			if self.i >= len(self.d["pasos"]):
				self.terminado = True
				p = j.cfg.obtener("perfil", {})
				hechos = set(p.get("tutoriales_hechos", []))
				hechos.add(self.d["id"])
				p["tutoriales_hechos"] = sorted(hechos)
				j.cfg.poner("perfil", p)
				j.app.voz.decir(tr("¡Tutorial completado: {n}! Puedes seguir practicando o salir con Escape.").format(n=tr(self.d["nombre"])), False, 3, 20)
			else:
				self._dicho = False
				self.ejes.clear()


def iniciar(app, definicion: dict) -> None:
	ficha = catalogo.ficha(definicion["mapa"]) or catalogo.fichas()[0]
	t = Tutorial(definicion)
	partida.iniciar_local(app, ficha, definicion.get("modo", "entrenamiento"), bots=definicion.get("bots", 0), dificultad=definicion.get("dificultad", "facil"),
						  tickets=100, equipo="A", tutorial=t)


__all__ = ["TUTORIALES", "Tutorial", "iniciar", "datos"]
