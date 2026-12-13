"""Generador de misiones: de una plantilla, un mapa y una semilla, una misión completa con nombre, briefing y objetivos.

Las misiones son JSON (data/misiones de serie, data/misiones_usuario las tuyas) y se pueden editar a mano o desde el
generador accesible del juego. Los objetivos usan los índices de las banderas del mapa y los nombres de sus zonas, así
que la misma misión funciona igual en cualquier equipo.
"""
from __future__ import annotations

import json
import math
import random
import re

from ..mundo import catalogo
from ..nucleo import registro, rutas
from ..nucleo import cifrado
from ..nucleo.cifrado import escribir_json, leer_json
from ..nucleo.i18n import es, tr

log = registro.log("misiones")

PLANTILLAS = {
	"asalto": (es("Asalto"), es("Tomar una a una las banderas enemigas y aguantar la última.")),
	"defensa": (es("Defensa"), es("Resistir el ataque enemigo en tus posiciones y proteger un depósito.")),
	"sabotaje": (es("Sabotaje"), es("Infiltrarse, volar un depósito enemigo y volver a la base.")),
	"infiltracion": (es("Infiltración"), es("Llegar lejos tras las líneas enemigas, destruir un radar y salir con vida.")),
	"cazacarros": (es("Cazacarros"), es("Destruir blindados enemigos y tomar su bandera.")),
	"desembarco": (es("Desembarco"), es("Llegar a la playa desde el mar, tomar la costa y silenciar una batería.")),
	"supervivencia": (es("Supervivencia"), es("Aguantar oleadas enemigas y abatir a muchos de ellos.")),
	"sigilo": (es("Infiltración silenciosa"), es("De noche y sin ser visto: entrar tras las líneas, eliminar a un oficial con el cuchillo y llevarse sus documentos.")),
	"rescate": (es("Rescate"), es("Colarse en territorio enemigo, liberar a un prisionero y traerlo de vuelta con vida.")),
	"golpe_de_mano": (es("Golpe de mano"), es("Un comando que vuela un objetivo con cargas explosivas y elimina al oficial al mando.")),
	"francotirador": (es("Francotirador"), es("Subir a un campanario o una torre y, desde lo alto, frenar al enemigo que avanza hacia el pueblo.")),
	"contrafrancotirador": (es("Caza de francotiradores"), es("Tiradores enemigos escondidos en lo alto tienen clavada a tu compañía: encuéntralos por el sonido y neutralízalos.")),
	"vigia": (es("Ángel guardián"), es("Desde una posición alta, cubrir a tus compañeros mientras toman y aguantan una bandera.")),
	"duelo": (es("Duelo de tiradores"), es("Un as enemigo y sus observadores dominan la zona: tú solo, de noche o con niebla, contra ellos.")),
	"emboscada": (es("Emboscada"), es("De noche o bajo la lluvia, esperar al enemigo en un sendero, abrir fuego por sorpresa y aguantar su reacción.")),
	"helitransporte": (es("Asalto en helicóptero"), es("Llegar en helicóptero a una zona de aterrizaje junto al enemigo, tomarla y aguantar.")),
	"evacuacion": (es("Evacuación"), es("Defender una zona de aterrizaje rodeada hasta que llegue la evacuación.")),
	"tuneles": (es("Limpieza de túneles"), es("Encontrar y volar las entradas de una red de túneles y salir con vida.")),
	"intercepcion": (es("Intercepción aérea"), es("Sonar la alarma, correr al avión, despegar y derribar a los bombarderos y cazas enemigos antes de que lleguen.")),
	"mixta": (es("Mixta al azar"), es("Una mezcla al azar de objetivos de todo tipo.")),
}
ADJETIVOS = ["de Acero", "Relámpago", "Silenciosa", "de Hierro", "del Alba", "Tormenta", "de Fuego", "Nocturna", "del Trueno", "de Ceniza", "Vigía", "del Halcón"]
NOMBRES = ["Operación Martillo", "Operación Lanza", "Operación Yunque", "Operación Centinela", "Operación Escudo", "Operación Saeta", "Operación Ariete",
		   "Operación Cuervo", "Operación Ventisca", "Operación Faro", "Operación Brújula", "Operación Tenaza"]
CLASES_OBJETIVO = {"deposito": es("el depósito de munición"), "radar": es("la estación de radar"), "bateria": es("la batería costera"),
				   "puente": es("el puente"), "puesto": es("el puesto de mando")}


def _banderas_ordenadas(mapa, equipo: str) -> list[int]:
	"""Índices de las banderas, de la más cercana a la base de quien juega a la más lejana."""
	base = mapa.bases.get(equipo, {"pos": [mapa.tamano / 2, 0]})["pos"]
	return sorted(range(len(mapa.banderas)), key=lambda i: math.dist(base, mapa.banderas[i]["pos"]))


def generar(ficha_mapa: dict, plantilla: str = "asalto", equipo: str = "A", dificultad: str = "normal", semilla: int | None = None,
			bots: int = 10, tickets: int = 150, nombre: str = "") -> dict:
	rng = random.Random(semilla if semilla is not None else random.randrange(1 << 30))
	mapa = catalogo.construir(ficha_mapa)
	otro = "B" if equipo == "A" else "A"
	orden = _banderas_ordenadas(mapa, equipo)
	nb = len(orden)
	if plantilla == "mixta":
		plantilla_real = rng.choice([p for p in PLANTILLAS if p != "mixta"])
	else:
		plantilla_real = plantilla
	obj: list[dict] = []
	zonas = [z.nombre for z in mapa.zonas if z.ambiente in ("pueblo", "playa", "bosque", "puerto", "ruinas", "selva", "nieve", "montana")]
	if plantilla_real == "asalto":
		enemigas = [i for i in orden if mapa.banderas[i].get("dueño") != equipo] or orden
		for i in enemigas[:min(3, len(enemigas))]:
			obj.append({"tipo": "capturar", "bandera": i})
		obj.append({"tipo": "defender", "bandera": obj[-1]["bandera"], "segundos": 90})
	elif plantilla_real == "defensa":
		mias = [i for i in orden if mapa.banderas[i].get("dueño") == equipo] or orden[:1]
		obj.append({"tipo": "defender", "bandera": mias[0], "segundos": 120})
		obj.append({"tipo": "proteger", "bandera": mias[0], "segundos": 150, "vida": 900, "clase_objetivo": "deposito",
					"nombre_objetivo": tr("Nuestro depósito de munición")})
		obj.append({"tipo": "eliminar", "cantidad": 12})
	elif plantilla_real == "sabotaje":
		lejana = orden[-1] if nb else 0
		obj.append({"tipo": "llegar", "bandera": orden[nb // 2] if nb else 0, "radio": 25})
		obj.append({"tipo": "destruir", "bandera": lejana, "vida": 500, "clase_objetivo": "deposito", "nombre_objetivo": tr("El depósito enemigo")})
		obj.append({"tipo": "llegar", "zona": mapa.bases[equipo]["nombre"] if equipo in mapa.bases else (zonas[0] if zonas else ""), "radio": 40})
	elif plantilla_real == "infiltracion":
		lejana = orden[-1] if nb else 0
		if zonas:
			obj.append({"tipo": "llegar", "zona": rng.choice(zonas), "radio": 30})
		obj.append({"tipo": "destruir", "bandera": lejana, "vida": 400, "clase_objetivo": "radar", "nombre_objetivo": tr("La estación de radar")})
		obj.append({"tipo": "sobrevivir", "segundos": 90})
	elif plantilla_real == "cazacarros":
		obj.append({"tipo": "destruir_vehiculos", "cantidad": 2 if dificultad == "facil" else 3})
		enemigas = [i for i in orden if mapa.banderas[i].get("dueño") != equipo] or orden
		obj.append({"tipo": "capturar", "bandera": enemigas[0]})
	elif plantilla_real == "desembarco":
		enemigas = [i for i in orden if mapa.banderas[i].get("dueño") != equipo] or orden
		playas = [z.nombre for z in mapa.zonas if z.ambiente == "playa"]
		if playas:
			obj.append({"tipo": "llegar", "zona": playas[0], "radio": 50})
		obj.append({"tipo": "capturar", "bandera": enemigas[0]})
		obj.append({"tipo": "destruir", "bandera": enemigas[min(1, len(enemigas) - 1)], "vida": 700, "clase_objetivo": "bateria", "nombre_objetivo": tr("La batería costera")})
		if len(enemigas) > 2:
			obj.append({"tipo": "capturar", "bandera": enemigas[2]})
	elif plantilla_real == "sigilo":
		lejana = orden[-1] if nb else 0
		media = orden[nb // 2] if nb else 0
		obj.append({"tipo": "sigilo", "bandera": media, "radio": 30})
		obj.append({"tipo": "eliminar_oficial", "bandera": lejana, "nombre_objetivo": tr("el coronel enemigo")})
		obj.append({"tipo": "recoger", "bandera": lejana, "nombre_objetivo": tr("los planos del ataque")})
		obj.append({"tipo": "llegar", "zona": mapa.bases[equipo]["nombre"] if equipo in mapa.bases else "", "radio": 40})
	elif plantilla_real == "rescate":
		lejana = orden[-1] if nb else 0
		obj.append({"tipo": "sigilo", "bandera": orden[nb // 2] if nb else 0, "radio": 30})
		obj.append({"tipo": "rescatar", "bandera": lejana, "nombre_objetivo": tr("el piloto derribado"), "radio": 35})
	elif plantilla_real == "golpe_de_mano":
		enemigas = [i for i in orden if mapa.banderas[i].get("dueño") != equipo] or orden
		obj.append({"tipo": "destruir", "bandera": enemigas[0], "vida": 700, "clase_objetivo": "puesto", "nombre_objetivo": tr("La central de comunicaciones")})
		obj.append({"tipo": "eliminar_oficial", "bandera": enemigas[min(1, len(enemigas) - 1)], "nombre_objetivo": tr("el comandante de la guarnición")})
		obj.append({"tipo": "sobrevivir", "segundos": 90})
	elif plantilla_real == "francotirador":
		media = orden[nb // 2] if nb else 0
		obj.append({"tipo": "puesto_tirador", "bandera": media})
		obj.append({"tipo": "contener", "bandera": media, "cantidad": {"facil": 5, "normal": 8, "dificil": 12}.get(dificultad, 8),
					"oleada": rng.choice((3, 4, 5)), "cada": rng.choice((25, 30, 40)), "segundos": 420})
		if rng.random() < 0.5:
			obj.append({"tipo": "sobrevivir", "segundos": rng.choice((60, 90))})
	elif plantilla_real == "contrafrancotirador":
		enemigas = [i for i in orden if mapa.banderas[i].get("dueño") != equipo] or orden
		obj.append({"tipo": "contrafrancotirador", "bandera": enemigas[0], "cantidad": {"facil": 2, "normal": 3, "dificil": 4}.get(dificultad, 3)})
		obj.append({"tipo": "capturar", "bandera": enemigas[0]})
	elif plantilla_real == "vigia":
		enemigas = [i for i in orden if mapa.banderas[i].get("dueño") != equipo] or orden
		obj.append({"tipo": "puesto_tirador", "bandera": enemigas[0]})
		obj.append({"tipo": "capturar", "bandera": enemigas[0]})
		obj.append({"tipo": "defender", "bandera": enemigas[0], "segundos": 120})
	elif plantilla_real == "duelo":
		lejana = orden[-1] if nb else 0
		obj.append({"tipo": "sigilo", "bandera": orden[nb // 2] if nb else 0, "radio": 40})
		obj.append({"tipo": "contrafrancotirador", "bandera": lejana, "cantidad": 1})
		obj.append({"tipo": "eliminar_oficial", "bandera": lejana, "nombre_objetivo": tr("el observador de artillería")})
	elif plantilla_real == "emboscada":
		media = orden[nb // 2] if nb else 0
		obj.append({"tipo": "llegar", "bandera": media, "radio": 30})
		obj.append({"tipo": "eliminar", "cantidad": {"facil": 6, "normal": 10, "dificil": 14}.get(dificultad, 10)})
		obj.append({"tipo": "sobrevivir", "segundos": 90})
	elif plantilla_real == "helitransporte":
		enemigas = [i for i in orden if mapa.banderas[i].get("dueño") != equipo] or orden
		obj.append({"tipo": "llegar", "bandera": enemigas[0], "radio": 70})
		obj.append({"tipo": "capturar", "bandera": enemigas[0]})
		obj.append({"tipo": "defender", "bandera": enemigas[0], "segundos": 120})
	elif plantilla_real == "evacuacion":
		mias = [i for i in orden if mapa.banderas[i].get("dueño") == equipo] or orden[:1]
		obj.append({"tipo": "defender", "bandera": mias[-1], "segundos": 180})
		obj.append({"tipo": "eliminar", "cantidad": 8})
	elif plantilla_real == "tuneles":
		enemigas = [i for i in orden if mapa.banderas[i].get("dueño") != equipo] or orden
		for k, i in enumerate(enemigas[:2]):
			obj.append({"tipo": "destruir", "bandera": i, "vida": 350, "clase_objetivo": "deposito",
						"nombre_objetivo": tr("La entrada principal del túnel") if k == 0 else tr("El depósito subterráneo")})
		obj.append({"tipo": "sobrevivir", "segundos": 60})
	elif plantilla_real == "intercepcion":
		# 1.4.8: misión de cazas (el escuadrón 303 en la batalla de Inglaterra). Derribar aviones y aguantar el ataque.
		obj.append({"tipo": "destruir_vehiculos", "cantidad": {"facil": 3, "normal": 5, "dificil": 7}.get(dificultad, 5)})
		obj.append({"tipo": "sobrevivir", "segundos": 150})
	elif plantilla_real == "supervivencia":

		obj.append({"tipo": "sobrevivir", "segundos": 240})
		obj.append({"tipo": "eliminar", "cantidad": 20})
	if plantilla == "mixta":
		extra = rng.choice([{"tipo": "eliminar", "cantidad": 10}, {"tipo": "sobrevivir", "segundos": 120},
							{"tipo": "destruir_vehiculos", "cantidad": 2}])
		obj.insert(rng.randrange(len(obj) + 1), extra)
	factor = {"facil": (1.4, 0.7), "normal": (1.0, 1.0), "dificil": (0.75, 1.3)}.get(dificultad, (1.0, 1.0))
	n_bots = {equipo: max(2, int(bots * 0.9)), otro: max(2, int(bots * factor[1]))}
	nombre = nombre or f"{tr(rng.choice(NOMBRES))} {tr(rng.choice(ADJETIVOS))}"     # cada parte traducida (1.4.7)
	ficha = {
		"formato": 1, "id": "", "nombre": nombre, "plantilla": plantilla, "mapa": ficha_mapa.get("id", ""),
		"ficha_mapa": {k: v for k, v in ficha_mapa.items() if not k.startswith("_")},
		"equipo_jugador": equipo, "dificultad": dificultad, "bots": n_bots,
		"tickets": {equipo: int(tickets * factor[0]), otro: int(tickets)}, "tiempo_limite": 0, "objetivos": obj, "semilla": semilla,
	}
	if plantilla_real in ("sigilo", "rescate", "golpe_de_mano"):
		ficha["sigilo"] = True
		ficha["guardias"] = True
		ficha["alarma"] = "refuerzos"
		ficha["refuerzos"] = 4 if dificultad != "dificil" else 6
		ficha["hora"] = "noche" if plantilla_real != "golpe_de_mano" else rng.choice(["noche", "atardecer"])
		ficha["clase_recomendada"] = "comando"
		ficha["bots"] = {equipo: 3 if plantilla_real != "golpe_de_mano" else 5, otro: max(4, int(bots * factor[1] * 0.8))}
	if plantilla_real == "emboscada":
		ficha["hora"] = rng.choice(["noche", "atardecer"])
		ficha["clima"] = rng.choice(["lluvia", "niebla", "despejado"])
		ficha["clase_recomendada"] = "apoyo"
	if plantilla_real in ("helitransporte", "evacuacion"):
		ficha["ficha_mapa"]["helicopteros"] = True
	if plantilla_real == "tuneles":
		ficha["clase_recomendada"] = "ingeniero"
	if plantilla_real == "intercepcion":
		fm = ficha["ficha_mapa"]
		fm["aviacion"] = True
		fm.setdefault("escuadrillas", {equipo: {"caza": 3}, otro: {"caza": 2, "bombardero": 3}})
		ficha["hora"] = ficha.get("hora") or "dia"
	if plantilla_real in ("francotirador", "contrafrancotirador", "vigia", "duelo"):

		ficha["clase_recomendada"] = "reconocimiento"
		ficha["hora"] = rng.choice(["dia", "dia", "atardecer", "noche"]) if plantilla_real != "duelo" else rng.choice(["noche", "atardecer"])
		ficha["clima"] = rng.choice(["despejado", "despejado", "niebla", "viento", "lluvia"])
		if plantilla_real == "duelo":
			ficha["sigilo"] = True
			ficha["guardias"] = True
			ficha["alarma"] = "refuerzos"
			ficha["refuerzos"] = 3
			ficha["bots"] = {equipo: 1, otro: max(4, int(bots * factor[1] * 0.6))}
	ficha["briefing"] = briefing(ficha, mapa)
	return ficha


def briefing(ficha: dict, mapa=None) -> str:
	from ..simulacion.modos import describir_objetivo

	class _Sim:
		pass
	mapa = mapa or catalogo.construir(ficha["ficha_mapa"])
	s = _Sim()
	s.banderas = mapa.banderas
	eq = mapa.equipos.get(ficha.get("equipo_jugador", "A"), {}).get("nombre", ficha.get("equipo_jugador", "A"))
	partes = [tr("{n}. Mapa: {m}. Combates con los {e}.").format(n=ficha.get("nombre", ""), m=mapa.nombre, e=eq)]
	partes.append(tr("Tus objetivos, en orden:"))
	for i, o in enumerate(ficha.get("objetivos", []), 1):
		partes.append(f"{i}. {describir_objetivo(s, o)}")
	partes.append(tr("Dificultad {d}. Tu equipo tiene {t} tickets.").format(d=tr(ficha.get("dificultad", "normal")),
																		   t=ficha.get("tickets", {}).get(ficha.get("equipo_jugador", "A"), 0)))
	if ficha.get("sigilo"):
		partes.append(tr("Es una misión de sigilo: muévete agachado, usa el cuchillo y el silenciador, y evita que te vean u oigan. Si salta la alarma, llegarán refuerzos."))
	if ficha.get("hora") == "noche":
		partes.append(tr("Es de noche: se ve muy poco, para ti y para ellos."))
	if ficha.get("clase_recomendada"):
		partes.append(tr("Clase recomendada: {c}.").format(c=tr(ficha["clase_recomendada"])))
	return " ".join(partes)


def validar(ficha: dict) -> list[str]:
	from ..simulacion.modos import TIPOS_OBJETIVO
	errores = []
	if not str(ficha.get("nombre", "")).strip():
		errores.append(tr("La misión necesita un nombre."))
	if not ficha.get("objetivos"):
		errores.append(tr("La misión necesita al menos un objetivo."))
	for o in ficha.get("objetivos", []):
		if o.get("tipo") not in TIPOS_OBJETIVO:
			errores.append(tr("Objetivo de tipo desconocido: {t}.").format(t=o.get("tipo")))
	if not isinstance(ficha.get("ficha_mapa"), dict):
		errores.append(tr("La misión no tiene mapa."))
	return errores


# ------------------------------------------------------------------ archivos
_CACHE: dict = {"clave": None, "misiones": []}


def listar() -> list[dict]:
	"""Las misiones de serie, de los mods y del jugador. Se leen una vez y solo se releen si cambia algún archivo, el
	idioma o los mods (el menú las pide a cada tecla)."""
	import copy
	from ..nucleo import i18n, mods
	carpetas = [(rutas.misiones(), False)] + [(c, False) for c in mods.carpetas("misiones")] + [(rutas.misiones_usuario(), True)]
	archivos = [(c, u, list(cifrado.buscar(c)) if c.is_dir() else []) for c, u in carpetas]
	clave = (i18n.actual(), tuple((str(r), r.stat().st_mtime_ns, r.stat().st_size) for _, _, lista in archivos for r in lista))
	if _CACHE["clave"] != clave:
		_CACHE["misiones"] = _leer_misiones(archivos)
		_CACHE["clave"] = clave
	return copy.deepcopy(_CACHE["misiones"])


def _leer_misiones(archivos) -> list[dict]:
	out = []
	for carpeta, usuario, lista in archivos:
		for r in lista:

			try:
				f = leer_json(r)
			except (OSError, ValueError):
				log.warning("Misión ilegible: %s", r, exc_info=True)
				continue
			if not isinstance(f, dict) or validar(f):
				log.warning("Misión no válida: %s", r)
				continue
			f["_usuario"] = usuario
			f["_archivo"] = r.name
			if not usuario:
				f["nombre"] = tr(f.get("nombre", r.stem))
				f["briefing"] = tr(f.get("briefing", ""))
				f["ficha_mapa"]["nombre"] = tr(f["ficha_mapa"].get("nombre", ""))
				for o in f.get("objetivos", []):
					if isinstance(o.get("nombre_objetivo"), str) and o["nombre_objetivo"]:
						o["nombre_objetivo"] = tr(o["nombre_objetivo"])
			out.append(f)
	return out


def guardar_usuario(ficha: dict) -> str:
	base = re.sub(r"[^a-z0-9_]+", "_", ficha.get("nombre", "mision").lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))).strip("_")[:40] or "mision"
	carpeta = rutas.misiones_usuario()
	nombre, n = base, 1
	while cifrado.existe(carpeta / f"{nombre}.json"):
		n += 1
		nombre = f"{base}_{n}"
	datos = {k: v for k, v in ficha.items() if not k.startswith("_")}
	datos["id"] = "u_" + nombre
	escribir_json(carpeta / f"{nombre}.json", datos)
	return datos["id"]


def borrar_usuario(ficha: dict) -> bool:
	if not ficha.get("_usuario"):
		return False
	try:
		cifrado.borrar(rutas.misiones_usuario() / ficha["_archivo"])
		return True
	except OSError:
		log.exception("No se pudo borrar la misión")
		return False
