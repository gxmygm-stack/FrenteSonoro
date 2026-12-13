r"""Sonidos de realismo: balas que restallan, rebotes en el blindaje, casquillos y granadas según el suelo, cascotes,
onda expansiva, vehículos que patinan o fallan, viento en el avión, fauna, lluvia, olas, cuerpo a tierra...

Uso: .venv\Scripts\python.exe herramientas\sonidos_realismo.py

Qué hace y con qué reglas:
- Añade o actualiza SOLO sus propias entradas en data/sonidos/catalogo.json (la lista «sonidos»). Lo demás no se toca
  ni se reformatea: el texto de cada entrada ajena se copia tal cual, byte a byte. Es idempotente: ejecutarla dos
  veces deja el archivo igual que una.
- Cada entrada lleva «respaldo», un sonido parecido que ya existía: si falta la grabación o el sonido de serie de la
  clave nueva, el juego toca el respaldo y nunca se queda mudo.
- «opcional» va en los sonidos casi inaudibles o muy sutiles (casquillos en nieve y barro, el muelle del cargador, el
  siseo del cañón caliente): el generador no crea su versión sintética; sin grabación suena su respaldo.
- «receta» y «params» son los del Generador de Sonidos Extendidos (herramientas/generar_sonidos.py): con ellos se
  crea la versión sintética de data/sonidos/serie. Las grabaciones reales (pack real_cc0) salen de
  herramientas/sonidos_cc0/recetas/_base_realismo.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CATALOGO = RAIZ / "data" / "sonidos" / "catalogo.json"


def _caida(material, forma, tamano, masa, superficie, altura=1.0):
	return {"familia": "caida", "params": {"material": material, "forma": forma, "tamano": tamano, "masa": masa,
										   "superficie": superficie, "altura": altura}}


def _casquillo(superficie, rebote2):
	"""Un casquillo de latón que cae y da un segundo saltito, como el «casquillo» de siempre, sobre otro suelo."""
	ev = [{"t": 0, **_caida("laton", "cilindro", 0.06, 0.012, superficie, 1.2), "dur": 0.5, "g": 1.0}]
	if rebote2:
		ev.append({"t": 0.09, **_caida("laton", "cilindro", 0.06, 0.012, superficie, 0.3), "dur": 0.4, "g": 0.5})
	return {"familia": "secuencia", "params": {"eventos": ev, "sala": "ninguno", "mezcla_sala": 0.2}}


def _cuerpo(superficie):
	"""Un soldado que se tira al suelo: el golpe del cuerpo, la ropa y el equipo."""
	return {"familia": "secuencia", "params": {"eventos": [
		{"t": 0, "familia": "tela", "params": {"tipo": "frufru", "fibra": "lona", "velocidad": 2.0}, "dur": 0.35, "g": 0.6},
		{"t": 0.12, **_caida("carne", "hueco", 0.5, 70.0, superficie, 0.5), "dur": 0.6, "g": 1.0},
		{"t": 0.2, "familia": "golpe", "params": {"material": "acero", "forma": "placa", "tamano": 0.05, "impactor": "acero",
												  "fuerza": 0.3}, "g": 0.3}], "sala": "ninguno", "mezcla_sala": 0.2}}


def _e(clave, categoria, grupo, bucle, descripcion, receta, duracion, lufs, variantes, respaldo, opcional=False, estereo=None):
	params = {"duracion": duracion, "lufs": lufs}
	if estereo is not None:
		params["estereo"] = estereo
	d = {"clave": clave, "categoria": categoria, "grupo": grupo, "bucle": bucle, "descripcion": descripcion,
		 "receta": receta, "params": params, "variantes": variantes, "respaldo": respaldo}
	if opcional:
		d["opcional"] = True
	return d


# ------------------------------------------------------------------ las entradas
S = [
	# --- Balas y blindaje
	_e("bala_crack", "efectos", "Impactos", False,
	   "Chasquido seco de una bala de fusil que pasa a menos de un metro, más rápida que el sonido: un latigazo agudo, "
	   "sin silbido. Te están apuntando bien.", "chasquido_bala_fusil_762_lejos", 0.5, -16.0, 3, "bala_pasa"),
	_e("bala_silbido", "efectos", "Impactos", False,
	   "Zumbido de una bala lenta, de pistola o de subfusil, que pasa cerca: un silbido corto que baja de tono.",
	   "bala_pasa_9mm", 0.6, -17.0, 3, "bala_pasa"),
	_e("rebote_blindaje", "efectos", "Impactos", False,
	   "Un proyectil rebota en el blindaje de un carro sin perforarlo: un golpe metálico fuerte que resuena como una "
	   "campana.", "rebote_bala_metal", 1.2, -15.0, 2, "impacto_metal"),
	_e("penetracion_blindaje", "efectos", "Impactos", False,
	   "Un proyectil perfora el blindaje: un crujido metálico violento, con trozos de acero que saltan por dentro.",
	   "impacto violento de un proyectil que perfora una plancha gruesa de acero, crujido metálico y esquirlas",
	   1.3, -14.0, 3, "impacto_metal"),
	# --- Granadas que rebotan según el suelo
	_e("granada_rebota_piedra", "efectos", "Armas", False,
	   "Una granada cae y rebota sobre piedra o asfalto: golpes metálicos duros y secos.",
	   _caida("hierro", "cilindro", 0.1, 0.6, "piedra"), 1.0, -20.0, 3, "granada_cae"),
	_e("granada_rebota_madera", "efectos", "Armas", False,
	   "Una granada cae y rebota sobre un suelo de madera: golpes huecos que retumban en las tablas.",
	   _caida("hierro", "cilindro", 0.1, 0.6, "madera"), 1.0, -20.0, 2, "granada_cae"),
	_e("granada_rebota_metal", "efectos", "Armas", False,
	   "Una granada cae sobre chapa o sobre un vehículo: un repique metálico agudo que vibra.",
	   _caida("hierro", "cilindro", 0.1, 0.6, "metal"), 1.0, -20.0, 1, "granada_cae"),
	_e("granada_rebota_tierra", "efectos", "Armas", False,
	   "Una granada cae en tierra o hierba: un golpe sordo y apagado, casi sin rebote.",
	   _caida("hierro", "cilindro", 0.1, 0.6, "tierra"), 0.8, -21.0, 2, "granada_cae"),
	# --- Casquillos según el suelo
	_e("casquillo_piedra", "efectos", "Armas", False,
	   "Casquillos de latón que caen sobre piedra u hormigón: tintineos agudos y claros.",
	   _casquillo("piedra", True), 0.6, -24.0, 3, "casquillo"),
	_e("casquillo_metal", "efectos", "Armas", False,
	   "Casquillos que caen sobre metal, como el suelo de un carro o la cubierta de un barco: un repiqueteo metálico "
	   "brillante.", _casquillo("metal", True), 0.6, -24.0, 3, "casquillo"),
	_e("casquillo_madera", "efectos", "Armas", False,
	   "Casquillos que caen sobre tablas de madera: golpecitos más apagados y huecos.",
	   _casquillo("madera", True), 0.6, -25.0, 3, "casquillo"),
	_e("casquillo_tierra", "efectos", "Armas", False,
	   "Casquillos que caen en tierra o hierba: un toque blando, casi sin tintineo.",
	   _casquillo("tierra", False), 0.4, -28.0, 1, "casquillo"),
	_e("casquillo_nieve", "efectos", "Armas", False,
	   "Casquillos que se hunden en la nieve: apenas un roce, casi no se oyen.",
	   _casquillo("arena", False), 0.4, -32.0, 2, "casquillo", opcional=True),
	_e("casquillo_barro", "efectos", "Armas", False,
	   "Casquillos que caen en el barro: un pequeño chapoteo apagado, casi no se oyen.",
	   _casquillo("tierra", False), 0.4, -32.0, 2, "casquillo", opcional=True),
	# --- Explosiones: lo que viene después
	_e("cascotes_caen", "efectos", "Explosiones", False,
	   "Tierra y piedras que llueven alrededor después de una explosión cercana.",
	   "polvo_y_cascotes", 2.5, -19.0, 2, "metralla"),
	_e("cascotes_tejado", "efectos", "Explosiones", False,
	   "Cascotes y tierra que golpean el tejado mientras estás dentro de una casa: tamborileo sobre tejas y vigas.",
	   "cascotes, piedras y tierra que caen sobre un tejado de tejas oídos desde dentro de la casa", 2.5, -21.0, 2,
	   "metralla"),
	_e("metralla_pasa", "efectos", "Explosiones", False,
	   "Un trozo de metralla pasa zumbando cerca de ti, girando en el aire.",
	   "fragmento de metralla que pasa zumbando y girando muy cerca", 0.8, -18.0, 1, "bala_pasa"),
	_e("onda_expansiva", "efectos", "Explosiones", False,
	   "La onda expansiva de una gran explosión: un golpe de presión muy grave que se nota en el pecho más que se oye.",
	   {"familia": "explosion_tnt", "params": {"kg_tnt": 50.0, "distancia": 600.0, "suelo": "tierra", "escombros": 0.0,
											   "entorno": "valle", "mezcla_entorno": 0.3}}, 1.8, -16.0, 2, "explosion_lejana"),
	# --- Vehículos
	_e("suspension_golpe", "vehiculos", "Vehículos", False,
	   "La suspensión y el chasis del vehículo golpean al pasar un bache: un golpe metálico sordo y un traqueteo.",
	   "ucs_vehsusp", 0.8, -18.0, 2, "vehiculo_roce"),
	_e("derrape_grava", "vehiculos", "Vehículos", False,
	   "Las ruedas o las cadenas patinan sobre grava: un arrastre crujiente de piedrecitas.",
	   "ruedas de un coche que derrapan sobre grava al frenar", 1.3, -18.0, 2, "vehiculo_roce"),
	_e("derrape_barro", "vehiculos", "Vehículos", False,
	   "Las ruedas o las cadenas patinan en el barro: chapoteo pegajoso y barro que salpica.",
	   "ruedas de un camión que patinan en el barro y salpican", 1.5, -18.0, 2, "vehiculo_roce"),
	_e("motor_tos", "vehiculos", "Vehículos", True,
	   "Motor dañado que tose y falla: explosiones irregulares y tirones, como si fuera a calarse.",
	   "motor_i4_fallo_encendido", 6.0, -18.0, 1, "motor_jeep"),
	_e("cook_off", "efectos", "Explosiones", False,
	   "La munición de un vehículo en llamas estalla sola: chasquidos y estallidos irregulares dentro del casco. "
	   "Aléjate.", "munición que estalla dentro de un vehículo en llamas, chasquidos y estallidos irregulares",
	   3.0, -17.0, 3, "fuego"),
	# --- Aviones y viento
	_e("avion_buffeting", "vehiculos", "Vehículos", True,
	   "El avión tiembla y se sacude a punto de entrar en pérdida: el aire golpea el fuselaje a tirones. Baja el morro "
	   "o gana velocidad.", {"familia": "viento", "params": {"velocidad": 30.0, "rafagas": 0.9, "silbido": 0.1}},
	   5.0, -18.0, 1, "viento_altura"),
	_e("viento_fuselaje", "vehiculos", "Vehículos", True,
	   "El aire que corre sobre el fuselaje y la cabina de un caza en vuelo: un soplido continuo que crece con la "
	   "velocidad.", {"familia": "viento", "params": {"velocidad": 40.0, "rafagas": 0.1, "silbido": 0.6}}, 5.0, -19.0, 1,
	   "viento_altura"),
	_e("viento_rafaga", "ambiente", "Ambientes", False,
	   "Una ráfaga de viento que llega, sopla con fuerza unos segundos y se va.",
	   "ucs_windgust", 5.0, -20.0, 1, "viento_altura", estereo=True),
	# --- Objetos
	_e("cristal_roto", "efectos", "Impactos", False,
	   "El cristal de una ventana se rompe: un estallido agudo y trozos de vidrio que caen tintineando.",
	   "romper_ventana_pequena", 1.6, -17.0, 2, "impacto_chapa"),
	# --- Ambientes (bucles en estéreo)
	_e("amb_fauna_dia", "ambiente", "Ambientes", True,
	   "Pájaros de día: cantos y reclamos alrededor, en el campo o en el bosque.",
	   "pajaros_bosque", 30.0, -24.0, 1, "amb_campo", estereo=True),
	_e("amb_fauna_noche", "ambiente", "Ambientes", True,
	   "Noche: grillos que cantan sin parar en la hierba.",
	   "noche_grillos", 30.0, -24.0, 1, "amb_noche", estereo=True),
	_e("amb_cigarras", "ambiente", "Ambientes", True,
	   "Cigarras: un zumbido intenso y vibrante de insectos en el calor, como en la selva de Vietnam.",
	   "cigarras_coro", 30.0, -25.0, 1, "amb_selva", estereo=True),
	_e("lluvia_tejado", "ambiente", "Ambientes", True,
	   "Lluvia sobre el tejado, oída desde dentro de una casa: un repiqueteo apagado encima de ti.",
	   "amb_lluvia_tejado_noche", 30.0, -23.0, 1, "amb_lluvia", estereo=True),
	_e("lluvia_follaje", "ambiente", "Ambientes", True,
	   "Lluvia sobre las hojas de los árboles y los arbustos: un chisporroteo suave y goteo.",
	   "lluvia_moderada_hojas", 30.0, -23.0, 1, "amb_lluvia", estereo=True),
	_e("lluvia_metal", "ambiente", "Ambientes", True,
	   "Lluvia sobre chapa: el techo de un vehículo, un hangar o un carro, con golpecitos metálicos.",
	   "lluvia_moderada_chapa", 30.0, -23.0, 1, "amb_lluvia", estereo=True),
	_e("olas_orilla", "ambiente", "Ambientes", True,
	   "Olas que rompen en la orilla y se retiran arrastrando la arena.",
	   "olas_medias", 30.0, -22.0, 1, "amb_playa", estereo=True),
	_e("hojas_copas", "ambiente", "Ambientes", True,
	   "El viento mueve las copas de los árboles: un susurro de hojas por encima de ti.",
	   "hojas_viento", 30.0, -24.0, 1, "amb_bosque", estereo=True),
	# --- Cuerpo y movimiento
	_e("ropa_roce", "efectos", "Cuerpo y movimiento", False,
	   "Roce de la ropa y del correaje al moverte: tela, cinchas y hebillas.",
	   {"familia": "tela", "params": {"tipo": "frufru", "fibra": "lona", "velocidad": 1.2}}, 0.8, -22.0, 3, "agacharse"),
	_e("cuerpo_tierra_hierba", "efectos", "Cuerpo y movimiento", False,
	   "Un soldado se tira cuerpo a tierra sobre hierba: un golpe blando y el roce de la hierba.",
	   _cuerpo("hierba"), 0.9, -19.0, 2, "aterrizaje"),
	_e("cuerpo_tierra_nieve", "efectos", "Cuerpo y movimiento", False,
	   "Un soldado se tira cuerpo a tierra en la nieve: un golpe mullido que cruje.",
	   _cuerpo("arena"), 0.9, -20.0, 2, "aterrizaje"),
	_e("cuerpo_tierra_barro", "efectos", "Cuerpo y movimiento", False,
	   "Un soldado se tira cuerpo a tierra en el barro: un chapoteo pesado y pegajoso.",
	   "cuerpo_cae_barro", 0.9, -19.0, 2, "aterrizaje"),
	_e("cuerpo_tierra_piedra", "efectos", "Cuerpo y movimiento", False,
	   "Un soldado se tira cuerpo a tierra sobre piedra o grava: un golpe duro y el crujido de las piedrecitas.",
	   "cuerpo_cae_piedra", 0.9, -19.0, 2, "aterrizaje"),
	# --- Armas: detalles
	_e("bipode", "efectos", "Armas", False,
	   "Se despliega el bípode de la ametralladora: un chasquido metálico de las patas al abrirse y apoyarse.",
	   "bipode_desplegar", 0.6, -20.0, 2, "cambio_arma"),
	_e("cargador_ultimas", "efectos", "Armas", False,
	   "Un tintineo metálico agudo y suave del muelle del cargador: te quedan las últimas balas.",
	   "ping metálico agudo y suave del muelle de un cargador casi vacío", 0.3, -26.0, 2, "garand_ping", opcional=True),
	_e("arma_caliente_siseo", "efectos", "Armas", False,
	   "El cañón de la ametralladora, al rojo de tanto disparar, sisea y chisporrotea: deja que se enfríe.",
	   "siseo de un cañón de ametralladora al rojo vivo, chisporroteo", 2.0, -24.0, 2, "fuego", opcional=True),
]


# ------------------------------------------------------------------ edición quirúrgica del texto JSON
_DEC = json.JSONDecoder()


def _saltar_blancos(t: str, i: int) -> int:
	while t[i] in " \t\r\n":
		i += 1
	return i


def _miembros(t: str, i: int) -> list[tuple[str, int, int, int]]:
	"""Los miembros del objeto JSON que abre en t[i] («{»): [(clave, inicio de la clave, inicio del valor, fin)]."""
	out = []
	i = _saltar_blancos(t, i + 1)
	if t[i] == "}":
		return out
	while True:
		k = i
		clave, i = _DEC.raw_decode(t, i)
		i = _saltar_blancos(t, i)
		assert t[i] == ":"
		ini = _saltar_blancos(t, i + 1)
		_, fin = _DEC.raw_decode(t, ini)
		out.append((clave, k, ini, fin))
		i = _saltar_blancos(t, fin)
		if t[i] == "}":
			return out
		assert t[i] == ","
		i = _saltar_blancos(t, i + 1)


def _elementos(t: str, i: int) -> tuple[list[tuple[int, int]], int]:
	"""Los elementos de la lista JSON que abre en t[i] («[»): [(inicio, fin)] y el índice de «]»."""
	out = []
	i = _saltar_blancos(t, i + 1)
	if t[i] == "]":
		return out, i
	while True:
		_, fin = _DEC.raw_decode(t, i)
		out.append((i, fin))
		i = _saltar_blancos(t, fin)
		if t[i] == "]":
			return out, i
		assert t[i] == ","
		i = _saltar_blancos(t, i + 1)


def _volcar(valor, sangria: str) -> str:
	"""Un valor con el estilo del archivo (json.dumps con indent=1), sangrado para ir dentro de la lista."""
	return json.dumps(valor, ensure_ascii=False, indent=1).replace("\n", "\n" + sangria)


def _leer(ruta: Path) -> tuple[str, bool]:
	t = ruta.read_bytes().decode("utf-8")
	return t.replace("\r\n", "\n"), "\r\n" in t


def _escribir(ruta: Path, t: str, crlf: bool) -> bool:
	"""Escribe solo si cambia algo; respeta el fin de línea que tuviera el archivo."""
	nuevo = (t.replace("\n", "\r\n") if crlf else t).encode("utf-8")
	if ruta.read_bytes() == nuevo:
		return False
	ruta.write_bytes(nuevo)
	return True


def main() -> int:
	t, crlf = _leer(CATALOGO)
	existentes = {e["clave"] for e in json.loads(t)["sonidos"]}
	propias = {e["clave"]: e for e in S}
	assert len(propias) == len(S), "clave repetida en S"
	for e in S:
		# El respaldo tiene que ser un sonido que ya existía (no otro de esta herramienta): así nunca hay silencio.
		assert e["respaldo"] in existentes and e["respaldo"] not in propias, (e["clave"], e["respaldo"])
		assert e["categoria"] == "ambiente" or e["params"].get("estereo") is None, e["clave"]

	ini_lista = next(ini for clave, _k, ini, _fin in _miembros(t, t.index("{")) if clave == "sonidos")
	elementos, cierre = _elementos(t, ini_lista)
	sangria = t[ini_lista + 1:elementos[0][0]]
	partes, hechos = [], set()
	for ini, fin in elementos:
		clave = json.loads(t[ini:fin]).get("clave")
		if clave in propias:
			partes.append(_volcar(propias[clave], sangria[1:]))
			hechos.add(clave)
		else:
			partes.append(t[ini:fin])
	partes += [_volcar(e, sangria[1:]) for e in S if e["clave"] not in hechos]
	t2 = t[:ini_lista + 1] + sangria + ("," + sangria).join(partes) + t[elementos[-1][1]:cierre] + t[cierre:]
	json.loads(t2)
	cambiado = _escribir(CATALOGO, t2, crlf)
	print(f"Sonidos de realismo: {len(S)} ({len(hechos)} ya estaban, {len(S) - len(hechos)} nuevos).")
	print("catalogo.json:", "actualizado" if cambiado else "ya estaba al día")
	return 0


if __name__ == "__main__":
	sys.exit(main())
