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


GRUPOS = {"pie": es("a pie"), "tierra": es("en tierra"), "aire": es("en el aire"), "mar": es("en el mar"), "batalla": es("la batalla")}

TUTORIALES = [
	{"id": "movimiento", "grupo": "pie", "nombre": es("Moverse y orientarse"), "mapa": "campo_instruccion", "modo": "entrenamiento",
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
	{"id": "combate", "grupo": "pie", "nombre": es("Combate a pie"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Apuntar con ayuda, disparar, recargar, cambiar de arma y lanzar granadas contra dianas."),
	 "pasos": [
		 (es("Delante de la base hay dianas. Pulsa Tabulador para elegir una: oirás un pitido desde ella, más rápido cuanto mejor apuntas."), es("Delante de la base hay dianas. Pulsa {blanco_sig} para elegir una: oirás un pitido desde ella, más rápido cuanto mejor apuntas."), lambda j, t: "blanco_sig" in t.usadas),
		 (es("Pulsa la T para girarte hacia la diana elegida y dispara con Espacio hasta derribarla."), es("Pulsa {encarar_mando} para girarte hacia la diana elegida y dispara con {gatillo_disparo} hasta derribarla."), lambda j, t: t.cuenta.get("diana", 0) >= 1),
		 (es("Recarga con la R."), es("Recarga con {recargar}."), lambda j, t: t.cuenta.get("recarga_mia", 0) >= 1 or t.veces_paso.get("recargar", 0) >= 1),
		 (es("Saca la pistola con el 2 y vuelve al arma principal con el 1."), es("Cambia de arma con {arma_sig} y vuelve a pulsarlo hasta tener otra vez el arma principal; cada vez se dice cuál llevas."), lambda j, t: "arma_2" in t.usadas and "arma_1" in t.usadas or t.veces.get("arma_sig", 0) >= 2),
		 (es("Elige con Tabulador la diana de 15 metros y lanza una granada con la G: va hacia ella y estalla a los cuatro o cinco segundos. El tutorial «Tus armas y las granadas» lo explica a fondo."), es("Elige con {blanco_sig} la diana de 15 metros y lanza una granada con {granada}: va hacia ella y estalla a los cuatro o cinco segundos. El tutorial «Tus armas y las granadas» lo explica a fondo."), lambda j, t: t.cuenta.get("granada_mia", 0) >= 1),
		 (es("Derriba tres dianas más. Tumbado o agachado apuntas mejor."), es("Derriba tres dianas más con {blanco_sig} y {gatillo_disparo}. Tumbado o agachado apuntas mejor."), lambda j, t: t.cuenta.get("diana", 0) >= 4),
	 ]},
	{"id": "armas", "grupo": "pie", "nombre": es("Tus armas y las granadas"), "mapa": "campo_instruccion", "modo": "entrenamiento", "reponer_granadas": True,
	 "descripcion": es("Qué llevas en cada ranura, la munición, las ráfagas cortas y las granadas: a tiro, hacia el blanco, tumbado y contra un nido. Aquí no se te acaban las granadas."),
	 "pasos": [
		 (es("Pulsa el 1, el 2 y el 3: oirás qué llevas en cada ranura. Vuelve al arma principal con el 1."),
		  es("Cambia de arma con {arma_sig} varias veces: oirás qué llevas en cada ranura. Sigue hasta volver al arma principal."),
		  lambda j, t: {"arma_1", "arma_2", "arma_3"} <= t.usadas or t.veces.get("arma_sig", 0) >= 3),
		 (es("Pulsa la H: tu vida, el arma que llevas, las balas del cargador y las de reserva, y cuántas granadas te quedan."),
		  es("Pulsa {estado}: tu vida, el arma que llevas, las balas del cargador y las de reserva, y cuántas granadas te quedan."),
		  lambda j, t: "estado" in t.usadas),
		 (es("Elige una diana con Tabulador, encárala con la T y dispárale en ráfagas cortas, de dos o tres tiros: el arma se levanta menos y aciertas más. Derríbala."),
		  es("Elige una diana con {blanco_sig}, que ya te encara, y dispárale en ráfagas cortas con {gatillo_disparo}, de dos o tres tiros: el arma se levanta menos y aciertas más. Derríbala."),
		  lambda j, t: t.cuenta.get("diana", 0) >= 1),
		 (es("Ahora las granadas. Elige con Tabulador la diana de 15 metros: al elegirla oirás «a tiro de granada». Pulsa la G y la granada irá hacia ella; luego se dice dónde ha caído. Lánzala desde más de 10 metros: su metralla también alcanza a quien está cerca."),
		  es("Ahora las granadas. Elige con {blanco_sig} la diana de 15 metros: al elegirla oirás «a tiro de granada». Pulsa {granada} y la granada irá hacia ella; luego se dice dónde ha caído. Lánzala desde más de 10 metros: su metralla también alcanza a quien está cerca."),
		  lambda j, t: t.cuenta.get("granada_buena", 0) >= 1),
		 (es("Elige con Tabulador la diana de 60 metros y pulsa la G: de pie una granada llega a unos 30 o 40 metros, así que el juego te dice que no llega y no la gasta. Encárala con la T, avanza con la W y vuelve a elegirla de vez en cuando: cuando oigas «a tiro de granada», lánzala."),
		  es("Elige con {blanco_sig} la diana de 60 metros y pulsa {granada}: de pie una granada llega a unos 30 o 40 metros, así que el juego te dice que no llega y no la gasta. Encárala con {encarar_mando}, avanza con {palanca_andar} y vuelve a elegirla de vez en cuando: cuando oigas «a tiro de granada», lánzala."),
		  lambda j, t: t.cuenta.get("granada_buena", 0) >= 2),
		 (es("Túmbate con la Z y lanza una granada a una diana cercana. Tumbado llegas a la mitad de lejos, unos 15 metros, pero te expones mucho menos. Si no está a tiro, acércate arrastrándote."),
		  es("Túmbate con {tumbar} y lanza una granada a una diana cercana. Tumbado llegas a la mitad de lejos, unos 15 metros, pero te expones mucho menos. Si no está a tiro, acércate arrastrándote."),
		  lambda j, t: t.cuenta.get("granada_tumbado", 0) >= 1),
		 (es("Último consejo: contra un nido de ametralladora, el parapeto para la metralla y la granada solo hace daño de verdad si cae dentro. Acércate por un lado, donde no te apunta, elígelo y lánzala desde cerca. Sin blanco elegido, la granada cae delante de ti, más cerca cuanto más bajas la mira. Para terminar, recarga con la R."),
		  es("Último consejo: contra un nido de ametralladora, el parapeto para la metralla y la granada solo hace daño de verdad si cae dentro. Acércate por un lado, donde no te apunta, elígelo y lánzala desde cerca. Sin blanco elegido, la granada cae delante de ti, más cerca cuanto más bajas la mira. Para terminar, recarga con {recargar}."),
		  # 1.4.11 (foro, jere25): con el cargador lleno o la granada en la mano, la R no recarga y el paso no acababa nunca.
		  lambda j, t: t.cuenta.get("recarga_mia", 0) >= 1 or t.veces_paso.get("recargar", 0) >= 1),
	 ]},
	{"id": "clases", "grupo": "pie", "nombre": es("Clases, equipo y escuadra"), "mapa": "campo_instruccion", "modo": "entrenamiento",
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
	{"id": "terrestres", "grupo": "tierra", "nombre": es("Vehículos de tierra: jeep, tanque y artillería"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Subir al jeep, conducir, cambiar de asiento, el tanque y su torreta, y la artillería."),
	 "pasos": [
		 (es("Pulsa la B y elige el jeep, que en la lista se llama «Jeep Willys MB»; sigue la baliza hasta él y sube con la E."), es("Pulsa {baliza} y elige el jeep, que en la lista se llama «Jeep Willys MB»; sigue la baliza hasta él y sube con {usar}."), lambda j, t: _veh(j) == "jeep"),
		 (es("Acelera con la W hasta pasar de 20 kilómetros por hora. La I te dice la velocidad."), es("Acelera empujando {palanca_andar} hacia delante hasta pasar de 20 kilómetros por hora. {info_vehiculo@vehiculo} te dice la velocidad."), lambda j, t: (j.mi_vehiculo() or {}).get("vel", 0) * 3.6 > 20),
		 (es("Gira con la A y la D, y frena con la S."), es("Gira moviendo {palanca_andar} a los lados, y frena tirando de ella hacia atrás."), lambda j, t: "izquierda" in t.ejes or "derecha" in t.ejes),
		 (es("Cambia de asiento con la X: pasarás a la ametralladora."), es("Cambia de asiento con {asiento_sig@vehiculo}: pasarás a la ametralladora."), lambda j, t: t.cuenta.get("asiento", 0) >= 1),
		 (es("Baja con la E. Ahora busca con la B un tanque, que en la lista se llama «M4 Sherman», y súbete. Mayúsculas N te dice los vehículos cercanos."), es("Baja con {usar@vehiculo}. Ahora busca con {baliza} un tanque, que en la lista se llama «M4 Sherman», y súbete. {vehiculos_cerca} te dice los vehículos cercanos."), lambda j, t: _veh(j) == "tanque"),
		 (es("En el tanque, las flechas mueven la torreta aparte del casco. Gira la torreta y pulsa la I para oír hacia dónde apunta."), es("En el tanque, {palanca_girar} mueve la torreta aparte del casco. Gira la torreta y pulsa {info_vehiculo@vehiculo} para oír hacia dónde apunta."), lambda j, t: "info_vehiculo" in t.usadas),
		 (es("Dispara el cañón con Espacio. El 2 cambia a la ametralladora."), es("Dispara el cañón con {gatillo_disparo}. {arma_sig@vehiculo} cambia a la ametralladora."), lambda j, t: t.cuenta.get("disparo_mio", 0) >= 1),
		 (es("Baja del tanque y sube a la artillería de la base: el obús, que en la lista de la B se llama «Obús M2A1 de 105 milímetros». Con las flechas arriba y abajo cambia el alcance; la I lo dice. Dispara una vez con Espacio."), es("Baja del tanque con {usar@vehiculo} y sube a la artillería de la base: el obús, que en la lista de {baliza} se llama «Obús M2A1 de 105 milímetros». Moviendo {palanca_girar} hacia delante y hacia atrás cambia el alcance; {info_vehiculo@vehiculo} lo dice. Dispara una vez con {gatillo_disparo}."),
		  lambda j, t: _veh(j) == "artilleria" and t.cuenta.get("disparo_mio", 0) >= 2),
	 ]},
	{"id": "fijos", "grupo": "tierra", "nombre": es("Armas fijas: el nido y el antiaéreo"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("El nido de ametralladora y su recalentamiento, y el cañón antiaéreo que dispara al cielo."),
	 "pasos": [
		 (es("Pulsa la B y elige el nido de ametralladora de tu base, que en la lista se llama «Nido de ametralladora estadounidense»; sigue la baliza hasta él y súbete con la E."),
		  es("Pulsa {baliza} y elige el nido de ametralladora de tu base, que en la lista se llama «Nido de ametralladora estadounidense»; sigue la baliza hasta él y súbete con {usar}."),
		  lambda j, t: _veh(j) == "ametralladora_fija"),
		 (es("En un arma fija, las flechas la giran y la suben o la bajan; tú no te mueves. Gírala y pulsa la I para oír hacia dónde apunta."),
		  es("En un arma fija, {palanca_girar} la gira y la sube o la baja; tú no te mueves. Gírala y pulsa {info_vehiculo@vehiculo} para oír hacia dónde apunta."),
		  lambda j, t: "info_vehiculo" in t.usadas),
		 (es("Dispara con Espacio en ráfagas cortas: un segundo y sueltas. Así el arma no se recalienta y aciertas más."),
		  es("Dispara con {gatillo_disparo} en ráfagas cortas: un segundo y sueltas. Así el arma no se recalienta y aciertas más."),
		  lambda j, t: t.nuevo("disparo_mio") >= 15),
		 (es("Ahora mantén Espacio sin soltar, para conocer el aviso: tras muchos disparos seguidos el juego dice que el arma se calienta y, al rojo, deja de disparar hasta que se enfría. Las refrigeradas por agua, como la Maxim o la Vickers, casi no se calientan."),
		  es("Ahora mantén {gatillo_disparo} sin soltar, para conocer el aviso: tras muchos disparos seguidos el juego dice que el arma se calienta y, al rojo, deja de disparar hasta que se enfría. Las refrigeradas por agua, como la Maxim o la Vickers, casi no se calientan."),
		  lambda j, t: t.cuenta.get("caliente", 0) >= 1 or t.nuevo("disparo_mio") >= 170),
		 (es("Baja con la E. Busca con la B el cañón antiaéreo de tu base, que en la lista se llama «Cañón antiaéreo Bofors de 40 milímetros», y súbete."),
		  es("Baja con {usar@vehiculo}. Busca con {baliza} el cañón antiaéreo de tu base, que en la lista se llama «Cañón antiaéreo Bofors de 40 milímetros», y súbete."),
		  lambda j, t: _veh(j) == "antiaereo"),
		 (es("El antiaéreo apunta hasta casi en vertical: sube el cañón con la flecha arriba y dispara una ráfaga al cielo. Sus proyectiles estallan solos cuando pasan cerca de un avión, así que basta con apuntar por delante de él."),
		  es("El antiaéreo apunta hasta casi en vertical: sube el cañón con {palanca_girar} hacia delante y dispara una ráfaga al cielo con {gatillo_disparo}. Sus proyectiles estallan solos cuando pasan cerca de un avión, así que basta con apuntar por delante de él."),
		  lambda j, t: _veh(j) == "antiaereo" and t.nuevo("disparo_mio") >= 4),
	 ]},
	{"id": "aviacion", "grupo": "aire", "nombre": es("Aviación: despegar, volar y aterrizar"), "mapa": "campo_instruccion", "modo": "entrenamiento",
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
	{"id": "bombas", "grupo": "aire", "nombre": es("Bombardear desde el avión"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "descripcion": es("Despegar con el caza, poner el asistente, soltar la bomba a tiempo y volver a la pista. Antes, haz el tutorial de aviación."),
	 "pasos": [
		 (es("Pulsa la B y elige tu caza, que en la lista se llama «P-51 Mustang»; ve hasta él y sube con la E."), es("Pulsa {baliza} y elige tu caza, que en la lista se llama «P-51 Mustang»; ve hasta él y sube con {usar}."),
		  lambda j, t: _veh(j) == "caza"),
		 (es("Despega: mantén la W y, al pasar de 150 kilómetros por hora, mantén la flecha arriba."),
		  es("Despega: da acelerador manteniendo {palanca_acelerador} y, al pasar de 150 kilómetros por hora, mantén {palanca_morro}."),
		  lambda j, t: _veh(j) == "caza" and not (j.mi_vehiculo() or {}).get("en_suelo", True)),
		 (es("Sube hasta 150 metros y activa el asistente de vuelo con Retroceso: así el avión vuela recto y tú solo piensas en la bomba."),
		  es("Sube hasta 150 metros y activa el asistente de vuelo con {asistente_vuelo@avion}: así el avión vuela recto y tú solo piensas en la bomba."),
		  lambda j, t: j.asistente is not None and _agl(j) > 120),
		 (es("Cambia a la bomba con el 2 y suéltala con Espacio. La bomba conserva la velocidad del avión y cae en curva hacia delante: en un blanco de verdad, suéltala unos cientos de metros antes de llegar."),
		  es("Cambia a la bomba con {arma_sig@avion} y suéltala con {gatillo_disparo}. La bomba conserva la velocidad del avión y cae en curva hacia delante: en un blanco de verdad, suéltala unos cientos de metros antes de llegar."),
		  lambda j, t: t.cuenta.get("bomba_mia", 0) >= 1),
		 (es("Escucha el silbido y la explosión. Vuelve a casa: pulsa la B, elige tu pista y, con el asistente puesto, el avión aterriza solo. En el bombardero, el segundo asiento (la X) es el del bombardero: sus bombas caen hacia abajo, justo debajo del avión."),
		  es("Escucha el silbido y la explosión. Vuelve a casa: pulsa {baliza@avion}, elige tu pista y, con el asistente puesto, el avión aterriza solo. En el bombardero, el segundo asiento ({asiento_sig@avion}) es el del bombardero: sus bombas caen hacia abajo, justo debajo del avión."),
		  lambda j, t: t.nuevo("aterrizaje") >= 1),
	 ]},
	{"id": "helicopteros", "grupo": "aire", "nombre": es("Helicópteros: el Huey y el Cobra"), "mapa": "campo_instruccion", "modo": "entrenamiento",
	 "naciones": {"A": "eeuu_vietnam", "B": "vietnam_norte"},
	 "descripcion": es("Despegar, quedarse quieto en el aire, avanzar, girar y posarse en un claro; la ametralladora de la puerta y los cohetes del helicóptero de ataque. Es la guerra de Vietnam."),
	 "pasos": [
		 (es("Pulsa la B y elige el helicóptero UH-1 Huey libre; ve hasta él y sube con la E."), es("Pulsa {baliza} y elige el helicóptero UH-1 Huey libre; ve hasta él y sube con {usar}."),
		  lambda j, t: _veh(j) == "helicoptero"),
		 (es("Despega manteniendo la flecha arriba y sube hasta 40 metros; la I te dice la altura. Si sueltas la flecha, el helicóptero se queda quieto en el aire."),
		  es("Despega empujando {palanca_alabeo} hacia delante y sube hasta 40 metros; {info_vehiculo@avion} te dice la altura. Si la sueltas, el helicóptero se queda quieto en el aire."),
		  lambda j, t: _veh(j) == "helicoptero" and _agl(j) > 40),
		 (es("Avanza con la W hasta pasar de 60 kilómetros por hora. Al soltarla, frena solo hasta quedarse quieto."),
		  es("Avanza con {palanca_girar} hacia delante hasta pasar de 60 kilómetros por hora. Al soltarla, frena solo hasta quedarse quieto."),
		  lambda j, t: _veh(j) == "helicoptero" and (j.mi_vehiculo() or {}).get("vel", 0) * 3.6 > 60),
		 (es("Gira con la A y la D, o con las flechas izquierda y derecha, hasta dar media vuelta."),
		  es("Gira moviendo {palanca_alabeo} a los lados hasta dar media vuelta."),
		  lambda j, t: _veh(j) == "helicoptero" and t.cambio_rumbo(j) > 150),
		 (es("Posa el helicóptero: suelta la W y espera a que se pare. Luego mantén la flecha abajo: cerca del suelo baja despacio solo. Se posa en cualquier claro llano si llegas parado; en una ladera o deprisa, se estrella."),
		  es("Posa el helicóptero: suelta la palanca y espera a que se pare. Luego tira de {palanca_alabeo} hacia atrás y mantenla: cerca del suelo baja despacio solo. Se posa en cualquier claro llano si llegas parado; en una ladera o deprisa, se estrella."),
		  lambda j, t: t.nuevo("aterrizaje") >= 1),
		 (es("Pasa a la ametralladora de la puerta con la X. Apunta con las flechas y dispara una ráfaga con Espacio. En combate, un compañero pilota y tú cubres el aterrizaje desde aquí."),
		  es("Pasa a la ametralladora de la puerta con {asiento_sig@vehiculo}. Apunta con {palanca_girar} y dispara una ráfaga con {gatillo_disparo}. En combate, un compañero pilota y tú cubres el aterrizaje desde aquí."),
		  lambda j, t: _veh(j) == "helicoptero" and (j.yo or {}).get("asiento", 0) > 0 and t.nuevo("disparo_mio") >= 3),
		 (es("Baja con la E y súbete al helicóptero de ataque AH-1 Cobra. Despega y dispara un cohete con Espacio: el piloto lleva cohetes en la ranura 1 y una ametralladora rotativa en la 2. No lleva pasajeros."),
		  es("Baja con {usar@vehiculo} y súbete al helicóptero de ataque AH-1 Cobra. Despega y dispara un cohete con {gatillo_disparo}: el piloto lleva cohetes y una ametralladora rotativa, que cambias con {arma_sig@avion}. No lleva pasajeros."),
		  lambda j, t: _veh(j) == "helicoptero_ataque" and t.nuevo("disparo_mio") >= 1),
	 ]},
	{"id": "naval", "grupo": "mar", "nombre": es("Desembarco y barcos"), "mapa": "cabo_tormenta", "modo": "entrenamiento", "aparecer_en": "lancha",
	 "descripcion": es("Aparecer en una lancha, navegar con la sonda, varar en la playa y desembarcar."),
	 "pasos": [
		 (es("Si no estás en una lancha, pulsa F11 dos veces y al aparecer elige una lancha de desembarco como punto de aparición: en la lista sale con su modelo, por ejemplo «Lancha LCVP «Higgins» aliado»."), es("Si no estás en una lancha, abandona el cuerpo con {reaparecer} y al aparecer elige una lancha de desembarco como punto de aparición: en la lista sale con su modelo, por ejemplo «Lancha LCVP «Higgins» aliado»."), lambda j, t: _veh(j) == "lancha"),
		 (es("Si no conduces, pulsa la X hasta el asiento del piloto. Luego pulsa la B y elige la playa más cercana: en la lista salen varias, «La playa», «La playa 2» y así, cada una con su distancia."), es("Si no conduces, pulsa {asiento_sig@vehiculo} hasta el asiento del piloto. Luego pulsa {baliza@vehiculo} y elige la playa más cercana: en la lista salen varias, «La playa», «La playa 2» y así, cada una con su distancia."), lambda j, t: _veh(j) == "lancha" and j.yo.get("asiento") == 0 and j.baliza is not None and "baliza_elegida" in t.usadas),
		 (es("Acelera con la W hacia el pitido de la baliza. Cuando haya poco fondo sonará la sonda."), es("Acelera empujando {palanca_andar} hacia delante, hacia el pitido de la baliza. Cuando haya poco fondo sonará la sonda."), lambda j, t: t.cuenta.get("varado", 0) >= 1),
		 (es("Has varado. Desembarca con la E y camina hasta la arena."), es("Has varado. Desembarca con {usar@vehiculo} y camina hasta la arena."), lambda j, t: _veh(j) is None and j.yo.get("vivo") and not j.mapa.es_agua(*j.yo["pos"][:2])),
	 ]},
	{"id": "destructor", "grupo": "mar", "nombre": es("El destructor"), "mapa": "cabo_tormenta", "modo": "entrenamiento", "empieza_en": "destructor",
	 "descripcion": es("Empiezas en el puente de un destructor: navegar en aguas profundas, la sonda, el cañón naval y el antiaéreo de a bordo."),
	 "pasos": [
		 (es("Estás en el puente del destructor, como capitán. Pulsa la I: oirás su estado, la velocidad y la profundidad del agua."),
		  es("Estás en el puente del destructor, como capitán. Pulsa {info_vehiculo@vehiculo}: oirás su estado, la velocidad y la profundidad del agua."),
		  lambda j, t: _veh(j) == "destructor" and "info_vehiculo" in t.usadas),
		 (es("Navega: mantén la W hasta pasar de 20 kilómetros por hora y gira con la A y la D. Un barco tan grande tarda en arrancar y en girar."),
		  es("Navega: empuja {palanca_andar} hacia delante hasta pasar de 20 kilómetros por hora y gírala a los lados. Un barco tan grande tarda en arrancar y en girar."),
		  lambda j, t: _veh(j) == "destructor" and (j.mi_vehiculo() or {}).get("vel", 0) * 3.6 > 20),
		 (es("El destructor necesita 4 metros de agua. Cuando haya poco fondo delante sonará la sonda, más aguda y seguida cuanto menos quede: entonces frena con la S y vira. Ahora da media vuelta sin pararte: mantén la W y gira con la A o la D. Parado, un barco apenas gira. Oirás cuántos grados llevas."),
		  es("El destructor necesita 4 metros de agua. Cuando haya poco fondo delante sonará la sonda, más aguda y seguida cuanto menos quede: entonces frena tirando de {palanca_andar} y vira. Ahora da media vuelta sin pararte: empuja {palanca_andar} hacia delante y gírala a los lados. Parado, un barco apenas gira. Oirás cuántos grados llevas."),
		  lambda j, t: _veh(j) == "destructor" and t.cambio_rumbo(j) > 150),
		 (es("Dispara el cañón naval con Espacio. Llega a 1.500 metros: las flechas arriba y abajo cambian la elevación, y con ella el alcance, como en la artillería."),
		  es("Dispara el cañón naval con {gatillo_disparo}. Llega a 1.500 metros: {palanca_girar} hacia delante y hacia atrás cambia la elevación, y con ella el alcance, como en la artillería."),
		  lambda j, t: _veh(j) == "destructor" and t.nuevo("disparo_mio") >= 1),
		 (es("Pasa al puesto antiaéreo con la X y dispara una ráfaga al cielo: protege al barco de los aviones. Mientras no haya nadie al timón, el destructor se para."),
		  es("Pasa al puesto antiaéreo con {asiento_sig@vehiculo} y dispara una ráfaga al cielo con {gatillo_disparo}: protege al barco de los aviones. Mientras no haya nadie al timón, el destructor se para."),
		  lambda j, t: _veh(j) == "destructor" and (j.yo or {}).get("asiento", 0) == 1 and t.nuevo("disparo_mio") >= 3),
	 ]},
	{"id": "conquista", "grupo": "batalla", "nombre": es("Tu primera conquista"), "mapa": "campo_instruccion", "modo": "conquista", "bots": 3, "dificultad": "facil",
	 "descripcion": es("Una batalla corta contra pocos bots fáciles: capturar una bandera."),
	 "pasos": [
		 (es("Pulsa la O para oír el estado de las banderas."), es("Pulsa {banderas} para oír el estado de las banderas."), lambda j, t: "banderas" in t.usadas),
		 (es("Pulsa la B, elige una bandera que no sea nuestra y sigue la baliza."), es("Pulsa {baliza}, elige una bandera que no sea nuestra y sigue la baliza."), lambda j, t: j.baliza is not None and "baliza_elegida" in t.usadas),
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
		self.veces_paso: dict = {}         # las teclas pulsadas en el paso actual
		self.base: dict = {}               # la cuenta al empezar el paso actual (para «desde este paso»)
		self.j = None
		self._a_bordo = False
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

	def nuevo(self, clave: str) -> int:
		"""Cuántas veces ha pasado algo desde que empezó el paso actual."""
		return self.cuenta.get(clave, 0) - self.base.get(clave, 0)

	def anotar(self, aid: str) -> None:
		self.usadas.add(aid)
		self.veces[aid] = self.veces.get(aid, 0) + 1
		self.veces_paso[aid] = self.veces_paso.get(aid, 0) + 1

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
			if datos.arma(e.get("arma", "")).get("arquetipo") == "bomba":
				c["bomba_mia"] = c.get("bomba_mia", 0) + 1
			if datos.generico(e.get("arma", "")) == "granada":
				c["granada_mia"] = c.get("granada_mia", 0) + 1
		elif t == "radio" and mio:
			k = "orden_mia" if str(e.get("mensaje", "")).startswith("orden_") else "radio_mia"
			c[k] = c.get(k, 0) + 1
		elif t == "curar" and mio:
			c["curar_mio"] = c.get("curar_mio", 0) + 1
		elif t == "arma_caliente" and e.get("para") == j.jid:
			c["caliente"] = c.get("caliente", 0) + 1
		elif t == "paracaidas" and mio:
			c["paracaidas_mio"] = c.get("paracaidas_mio", 0) + 1
		elif t == "bandera" and e.get("estado") == "capturada" and e.get("equipo") == j.yo.get("equipo"):
			c["captura_nuestra"] = c.get("captura_nuestra", 0) + 1

	def _subir_a_bordo(self, j) -> None:
		"""Tutoriales que empiezan a bordo (el destructor está fondeado lejos del portaaviones): al aparecer, al puesto de mando."""
		sim = getattr(getattr(j, "f", None), "sim", None)
		s = sim.soldados.get(j.jid) if sim is not None else None
		if s is None or not s.vivo:
			return
		self._a_bordo = True
		v = next((v for v in sim.vehiculos.values() if not v.destruido and datos.tipo_base(v.tipo) == self.d["empieza_en"]
				  and v.equipo in (s.equipo, "") and v.asientos and v.asientos[0].ocupante is None), None)
		if v is not None and s.vehiculo is None:
			sim._subir(s, v, 0)
			_proa_a_mar_abierto(sim, v)

	def _reponer_granadas(self, j) -> None:
		"""En el tutorial de armas no se acaban las granadas (partida local: se repone en la simulación)."""
		sim = getattr(getattr(j, "f", None), "sim", None)
		s = sim.soldados.get(j.jid) if sim is not None else None
		if s is None:
			return
		for r in s.ranuras:
			if datos.generico(r.arma) == "granada" and r.cargador + r.reserva < 2:
				r.reserva += 2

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

	def _avisar_giro(self, j) -> None:
		"""En los pasos de girar (los que miden el cambio de rumbo) se oye cuánto se lleva, cada 45 grados, y un barco
		parado avisa de que así apenas gira (foro, 1.4.9: en el destructor se frenaba y giraba sin oír avance nunca;
		parado gira a menos de 2 grados por segundo y la media vuelta tardaba minuto y medio)."""
		if self.rumbo0 is None:
			return
		v = j.mi_vehiculo()
		if v is None:
			return
		g = int(self.cambio_rumbo(j) // 45) * 45
		if g > getattr(self, "_giro_dicho", 0):
			self._giro_dicho = g
			j.app.voz.decir(tr("Llevas {g} grados de giro.").format(g=g), False, 1)
		if (not getattr(self, "_aviso_parado", False) and self.tiempo_paso > 6 and abs(v.get("vel", 0)) < 1.0
				and datos.vehiculos().get(datos.tipo_base(v.get("tipo", "")), {}).get("categoria") == "agua" and {"izquierda", "derecha"} & self.ejes):
			self._aviso_parado = True
			txt = None
			if hasattr(j.app, "con_mando") and j.app.con_mando():
				try:
					txt = texto_mando(j, tr("Estás parado y así el barco apenas gira: empuja {palanca_andar} hacia delante mientras giras."))
				except Exception:
					txt = None
			j.app.voz.decir(txt or tr("Estás parado y así el barco apenas gira: mantén la W mientras giras."), False, 2)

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
		if self.d.get("reponer_granadas"):
			self._reponer_granadas(j)
		if self.d.get("empieza_en") and not self._a_bordo:
			self._subir_a_bordo(j)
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
		if not hecho:
			self._avisar_giro(j)
		if hecho:
			# Ya cumplido: su instrucción no se dice si aún esperaba, ni se repite si un aviso la corta, ni vuelve en una
			# pista (antes, en el helicóptero, «¡Suelo! ¡Sube!» cortaba el paso 4 y sonaba después del 5).
			j.app.voz.retirar(tr("Paso {i} de {n}:").format(i=self.i + 1, n=len(self.d["pasos"])))
			self._pendiente = None
			self.i += 1
			self.base = dict(self.cuenta)
			self.veces_paso = {}
			self.tiempo_paso = 0.0
			self.inicio = None
			self.rumbo0 = None
			self._giro_dicho = 0
			self._aviso_parado = False
			j.audio.sonar("mision_hecho", None, "interfaz", 0.8)
			if self.i >= len(self.d["pasos"]):
				self.terminado = True
				p = j.cfg.obtener("perfil", {})
				hechos = set(p.get("tutoriales_hechos", []))
				hechos.add(self.d["id"])
				p["tutoriales_hechos"] = sorted(hechos)
				j.cfg.poner("perfil", p)
				menu_final(j, self.d, hechos)
			else:
				self._dicho = False
				self.ejes.clear()


def _proa_a_mar_abierto(sim, v) -> None:
	"""Un barco parado al empezar un tutorial mira hacia donde tiene más agua de su calado por delante (foro, 1.4.9: en
	el cabo de la tormenta el destructor miraba a la costa, a 140 metros, y al acelerar como pide el tutorial se varaba)."""
	if abs(getattr(v, "velocidad", 0.0)) > 0.5 or v.datos.get("categoria") != "agua":
		return
	m = sim.mapa
	calado = float(v.datos.get("calado", 1))
	mejor, mejor_d = v.rumbo, -1.0
	for rb in range(0, 360, 15):
		dx, dy, _ = geo.direccion(rb)
		dist = 0.0
		while dist < 2000.0:
			x, y = v.pos[0] + dx * (dist + 10.0), v.pos[1] + dy * (dist + 10.0)
			if not m.dentro_mapa(x, y, 10) or m.profundidad(x, y) < calado:
				break
			dist += 10.0
		if dist > mejor_d:
			mejor, mejor_d = float(rb), dist
	v.rumbo = mejor


def menu_final(j, d: dict, hechos: set) -> None:
	"""Al completar un tutorial: pasar al siguiente, seguir practicando aquí o volver a la lista. Al completar el último,
	la enhorabuena (foro, 1.4.7: antes solo se decía cuál era el siguiente y había que salir a buscarlo)."""
	from .menus import Menu, Opcion
	app = j.app
	sig = siguiente(d["id"])

	def practicar():
		app.quitar(m)
		app.voz.decir(tr("Sigue practicando. Escape abre el menú de pausa, con «Volver a los tutoriales»."), True, 3)

	ops = []
	if sig is not None:
		titulo_menu = tr("¡Tutorial completado: {n}!").format(n=tr(d["nombre"]))
		ops.append(Opcion(tr("Pasar al siguiente: {t}").format(t=titulo(sig)), lambda: pasar_a(j, sig), tr(sig["descripcion"])))
	else:
		todos = all(t["id"] in hechos for t in TUTORIALES)
		titulo_menu = (tr("¡Enhorabuena! Has completado los {n} tutoriales: ya sabes manejarlo todo, a pie, en tierra, en el aire y en el mar. Ahora, a la batalla.").format(n=len(TUTORIALES))
					   if todos else tr("¡Tutorial completado: {n}! Era el último. Te quedan otros por hacer: en la lista se ve cuáles están hechos.").format(n=tr(d["nombre"])))
	ops.append(Opcion(tr("Seguir practicando aquí"), practicar, tr("Te quedas en este campo, sin instrucciones, para practicar lo que quieras.")))
	ops.append(Opcion(tr("Volver a los tutoriales"), lambda: volver_a_la_lista(j), tr("Sale de aquí y vuelve a la lista de tutoriales, con los hechos marcados.")))
	if sig is None:
		ops.append(Opcion(tr("Ir al menú principal"), lambda: j.salir_partida(), tr("Sale al menú principal para jugar una batalla, una campaña o en red.")))
	m = Menu(app, titulo_menu, ops, al_escape=practicar, con_volver=False)
	app.poner(m)


def volver_a_la_lista(j) -> None:
	from .pantallas import MenuTutoriales
	app = j.app
	j.salir_partida()
	app.poner(MenuTutoriales(app))


def pasar_a(j, definicion: dict) -> None:
	from .pantallas import MenuTutoriales
	app = j.app
	j.salir_partida()
	app.poner(MenuTutoriales(app))              # al acabar o salir del siguiente, se vuelve a la lista
	iniciar(app, definicion)


def siguiente(tid: str) -> dict | None:
	ids = [d["id"] for d in TUTORIALES]
	return TUTORIALES[ids.index(tid) + 1] if tid in ids and ids.index(tid) + 1 < len(TUTORIALES) else None


def titulo(definicion: dict) -> str:
	"""«3. Tus armas y las granadas, a pie»: el número de orden y el grupo, para saber qué viene antes y después."""
	n = TUTORIALES.index(definicion) + 1 if definicion in TUTORIALES else 0
	return tr("{i}. {n}, {g}").format(i=n, n=tr(definicion["nombre"]), g=tr(GRUPOS.get(definicion.get("grupo", ""), "")))


def iniciar(app, definicion: dict) -> None:
	ficha = catalogo.ficha(definicion["mapa"]) or catalogo.fichas()[0]
	t = Tutorial(definicion)
	partida.iniciar_local(app, ficha, definicion.get("modo", "entrenamiento"), bots=definicion.get("bots", 0), dificultad=definicion.get("dificultad", "facil"),
						  tickets=100, equipo="A", tutorial=t, naciones=definicion.get("naciones"))


__all__ = ["TUTORIALES", "Tutorial", "iniciar", "datos"]
