"""Tutoriales guiados: cada uno es una lista de pasos con una instrucción hablada y una condición que se comprueba en
la partida real (no se da un paso por hecho solo por haberlo explicado).

La K dice el objetivo (el paso actual) y Mayúsculas K repite la última instrucción; Mayúsculas O da una pista, y si la
persona lleva un rato atascada en un paso llega una pista sola (juego/interfaz/guia_partida.py). Al terminar, el
tutorial queda apuntado en el perfil.
"""
from __future__ import annotations

import math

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


TUTORIALES = [
	{"id": "movimiento", "nombre": es("Moverse y orientarse"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Girar, andar, saber dónde estás, el escáner, la baliza de ruta y las posturas."),
	 "pasos": [
		 (es("Gira con las flechas izquierda y derecha hasta mirar al este. La C te dice el rumbo."), lambda j, t: abs(geo.dif_angulo(j.rumbo_local, 90)) < 25),
		 (es("Camina con la W unos diez metros. Oirás tus pasos según el suelo."), lambda j, t: t.recorrido(j) > 10),
		 (es("Pulsa la L para saber dónde estás."), lambda j, t: "donde" in t.usadas),
		 (es("Pulsa la Q: el escáner dice qué hay alrededor, como un bastón."), lambda j, t: "escaner" in t.usadas),
		 (es("Pulsa la B, elige la primera diana o una bandera y sigue el pitido de la baliza hasta llegar. La V dice el siguiente tramo."),
		  lambda j, t: t.cuenta.get("llegada", 0) >= 1),
		 (es("Agáchate con la X y vuelve a levantarte con la X."), lambda j, t: t.cuenta.get("postura_agachado", 0) >= 1 and j.yo.get("postura") == "pie"),
		 (es("Túmbate con la Z y levántate con la J."), lambda j, t: t.cuenta.get("postura_tumbado", 0) >= 1 and j.yo.get("postura") == "pie"),
		 (es("Salta con la J."), lambda j, t: t.cuenta.get("salto", 0) >= 1),
	 ]},
	{"id": "combate", "nombre": es("Combate a pie"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Apuntar con ayuda, disparar, recargar, cambiar de arma y lanzar granadas contra dianas."),
	 "pasos": [
		 (es("Delante de la base hay dianas. Pulsa Tabulador para elegir una: oirás un pitido desde ella, más rápido cuanto mejor apuntas."), lambda j, t: "blanco_sig" in t.usadas),
		 (es("Pulsa la T para girarte hacia la diana elegida y dispara con Espacio hasta derribarla."), lambda j, t: t.cuenta.get("diana", 0) >= 1),
		 (es("Recarga con la R."), lambda j, t: t.cuenta.get("recarga_mia", 0) >= 1),
		 (es("Saca la pistola con el 2 y vuelve al arma principal con el 1."), lambda j, t: "arma_2" in t.usadas and "arma_1" in t.usadas),
		 (es("Lanza una granada con la G. Explota a los tres segundos y medio."), lambda j, t: t.cuenta.get("granada_mia", 0) >= 1),
		 (es("Derriba tres dianas más. Tumbado o agachado apuntas mejor."), lambda j, t: t.cuenta.get("diana", 0) >= 4),
	 ]},
	{"id": "clases", "nombre": es("Clases, equipo y escuadra"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("El estado, el equipo de clase, la radio, las órdenes y recoger el equipo de otro."),
	 "pasos": [
		 (es("Pulsa la H para oír tu vida, tu arma y tu munición."), lambda j, t: "estado" in t.usadas),
		 (es("Pulsa la F para sacar el equipo de tu clase. Cada clase tiene el suyo: botiquín, llave, prismáticos o minas."), lambda j, t: "herramienta" in t.usadas),
		 (es("Abre la radio con la Y y manda un mensaje."), lambda j, t: t.cuenta.get("radio_mia", 0) >= 1),
		 (es("Abre las órdenes de la escuadra con la U y da una orden."), lambda j, t: t.cuenta.get("orden_mia", 0) >= 1),
		 (es("Pulsa F11 dos veces para abandonar el cuerpo, y al reaparecer elige la clase Médico."), lambda j, t: j.yo.get("vivo") and j.yo.get("clase") == "medico"),
		 (es("Como médico, mantén Espacio con el botiquín en la mano (F) para curarte. Si ya tienes toda la vida, este paso cuenta igual al usarlo."),
		  lambda j, t: t.cuenta.get("curar_mio", 0) >= 1 or ("herramienta" in t.usadas and j.yo.get("vida", 0) >= 100 and t.tiempo_paso > 6)),
	 ]},
	{"id": "terrestres", "nombre": es("Vehículos terrestres y emplazamientos"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Subir al jeep, conducir, cambiar de asiento, el tanque y su torreta, y la artillería."),
	 "pasos": [
		 (es("Pulsa la B y elige el Jeep libre; sigue la baliza hasta él y sube con la E."), lambda j, t: _veh(j) == "jeep"),
		 (es("Acelera con la W hasta pasar de 20 kilómetros por hora. La I te dice la velocidad."), lambda j, t: (j.mi_vehiculo() or {}).get("vel", 0) * 3.6 > 20),
		 (es("Gira con la A y la D, y frena con la S."), lambda j, t: "izquierda" in t.ejes or "derecha" in t.ejes),
		 (es("Cambia de asiento con la X: pasarás a la ametralladora."), lambda j, t: t.cuenta.get("asiento", 0) >= 1),
		 (es("Baja con la E. Ahora busca un tanque con la B, Mayúsculas N te dice los vehículos cercanos, y súbete."), lambda j, t: _veh(j) == "tanque"),
		 (es("En el tanque, las flechas mueven la torreta aparte del casco. Gira la torreta y pulsa la I para oír hacia dónde apunta."), lambda j, t: "info_vehiculo" in t.usadas),
		 (es("Dispara el cañón con Espacio. El 2 cambia a la ametralladora."), lambda j, t: t.cuenta.get("disparo_mio", 0) >= 1),
		 (es("Baja del tanque y sube a la pieza de artillería de la base. Con las flechas arriba y abajo cambia el alcance; la I lo dice. Dispara una vez."),
		  lambda j, t: _veh(j) == "artilleria" and t.cuenta.get("disparo_mio", 0) >= 2),
	 ]},
	{"id": "aviacion", "nombre": es("Aviación: despegar, volar y aterrizar"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("El caza, el despegue, los tonos de vuelo, el asistente de altura y rumbo, la guía de pista y el paracaídas."),
	 "pasos": [
		 (es("Pulsa la B y elige el caza P-51 Mustang libre; ve hasta él y sube con la E."), lambda j, t: _veh(j) == "caza"),
		 (es("Mantén la W para dar acelerador. Al pasar de 150 kilómetros por hora, mantén la flecha arriba para levantar el morro y despegar."),
		  lambda j, t: _veh(j) == "caza" and not (j.mi_vehiculo() or {}).get("en_suelo", True)),
		 (es("Sube hasta 150 metros sobre el suelo. Un tono agudo es que subes; uno grave, que bajas. Si suena la bocina de pérdida, baja el morro."),
		  lambda j, t: _agl(j) > 150),
		 (es("Activa el asistente de vuelo con Retroceso: mantiene la altura y el rumbo por ti."), lambda j, t: j.asistente is not None),
		 (es("Con el asistente, pulsa la flecha derecha seis veces para girar 90 grados, y espera a que el avión gire."), lambda j, t: t.cambio_rumbo(j) > 70),
		 (es("Pulsa la B y elige tu pista. Con el asistente de vuelo activado, el avión hace solo la aproximación, aterriza y frena; sin él, escucharás la guía de dirección, altura y velocidad para aterrizar tú despacio y con poco acelerador."),
		  lambda j, t: t.cuenta.get("aterrizaje", 0) >= 1),
		 (es("Despega otra vez, sube a 200 metros y salta con la E. El paracaídas se abre con la P, o solo cerca del suelo."),
		  lambda j, t: t.cuenta.get("paracaidas_mio", 0) >= 1),
	 ]},
	{"id": "naval", "nombre": es("Desembarco y barcos"), "mapa": "cabo_tormenta", "modo": "entrenamiento",
	 "descripcion": es("Aparecer en una lancha, navegar con la sonda, varar en la playa y desembarcar."),
	 "pasos": [
		 (es("Si no estás en una lancha, pulsa F11 dos veces y al aparecer elige una lancha de desembarco como punto de aparición."), lambda j, t: _veh(j) == "lancha"),
		 (es("Si no conduces, pulsa la X hasta el asiento del piloto. Luego pulsa la B y elige La playa."), lambda j, t: _veh(j) == "lancha" and j.yo.get("asiento") == 0 and j.baliza is not None),
		 (es("Acelera con la W hacia el pitido de la baliza. Cuando haya poco fondo sonará la sonda."), lambda j, t: t.cuenta.get("varado", 0) >= 1),
		 (es("Has varado. Desembarca con la E y camina hasta la arena."), lambda j, t: _veh(j) is None and j.yo.get("vivo") and not j.mapa.es_agua(*j.yo["pos"][:2])),
	 ]},
	{"id": "conquista", "nombre": es("Tu primera conquista"), "mapa": "campo_instruccion", "modo": "conquista", "bots": 3, "dificultad": "facil",
	 "descripcion": es("Una batalla corta contra pocos bots fáciles: capturar una bandera."),
	 "pasos": [
		 (es("Pulsa la O para oír el estado de las banderas."), lambda j, t: "banderas" in t.usadas),
		 (es("Pulsa la B, elige una bandera que no sea nuestra y sigue la baliza."), lambda j, t: j.baliza is not None),
		 (es("Quédate en la zona de captura hasta tomarla. Se dice el progreso por cuartos."), lambda j, t: t.cuenta.get("captura_nuestra", 0) >= 1),
		 (es("Pulsa la M para oír los tickets. Sigue jugando hasta el final si quieres: Escape abre el menú."), lambda j, t: "marcador" in t.usadas),
	 ]},
]


class Tutorial:
	def __init__(self, definicion: dict):
		self.d = definicion
		self.i = 0
		self.usadas: set[str] = set()
		self.cuenta: dict = {}
		self.ejes: set[str] = set()
		self.t_paso = 0.0
		self.tiempo_paso = 0.0
		self.inicio = None
		self.rumbo0 = None
		self.terminado = False
		self._dicho = False

	def texto_actual(self) -> str:
		if self.terminado:
			return tr("Tutorial terminado.")
		return tr("Paso {i} de {n}: {t}").format(i=self.i + 1, n=len(self.d["pasos"]), t=tr(self.d["pasos"][self.i][0]))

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

	def actualizar(self, j, dt: float) -> None:
		if self.terminado or not j.yo or not j.yo.get("vivo") and self.i == 0:
			return
		self.tiempo_paso += dt
		if not self._dicho:
			self._dicho = True
			extra = ""
			if self.i == 0 and not getattr(self, "_explicado", False):
				self._explicado = True
				extra = " " + tr("Mayúsculas K repite la instrucción y Mayúsculas O te da una pista.")
			j.app.voz.decir(self.texto_actual() + extra, False, 2, 30)
		for k in ("adelante", "atras", "izquierda", "derecha"):
			if j.tk.pulsada(k):
				self.ejes.add(k)
		try:
			hecho = self.d["pasos"][self.i][1](j, self)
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
