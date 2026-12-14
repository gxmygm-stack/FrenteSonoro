r"""Genera data/docs/teclas.html a partir del registro de acciones (juego/interfaz/teclado.py) y de la asignación de
serie del mando (POR_DEFECTO en juego/interfaz/mando.py).

Uso (desde la carpeta del proyecto):

	.venv\Scripts\python.exe herramientas\generar_teclas.py

Hay que ejecutarlo cada vez que cambie una tecla o un botón de fábrica, o se añada una acción. Si una acción del
teclado no está en ningún grupo de GRUPOS, la herramienta falla para que no quede sin documentar.
Después conviene pasar herramientas\verificar_docs.py.
"""
from __future__ import annotations

import html
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pygame  # noqa: E402

pygame.init()
from juego import NOMBRE, VERSION  # noqa: E402
from juego.interfaz import mando as md  # noqa: E402
from juego.interfaz.teclado import Teclado  # noqa: E402

SALIDA = RAIZ / "data" / "docs" / "teclas.html"
TECLAS_MODIFICADOR = {pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LALT, pygame.K_RALT}

GRUPOS = {
	"pie": [("Moverse a pie", ["adelante", "atras", "izquierda", "derecha", "correr", "giro_45_izq", "giro_45_der", "giro_180", "mira_horizontal"]),
			("Posturas, saltos, escaleras y paracaídas", ["saltar", "agachar", "tumbar", "subir", "bajar", "paracaidas"]),
			("Equipo de clase, cuchillo, culatazo y granadas", ["granada", "herramienta", "cuchillo", "culata"]),
			("Baliza de ruta a pie", ["encarar_tramo"]),
			("Heridas", ["vendar"]),
			("Orientación a pie", ["baston", "escuchar"]),
			("Logística y equipo sonoro", ["punto_reunion", "construir", "bengala", "detector_minas"])],
	"general": [("Girar y apuntar", ["girar_izq", "girar_der", "mira_arriba", "mira_abajo"]),
				("Combate", ["disparar", "recargar", "arma_1", "arma_2", "arma_3", "arma_4", "arma_5", "arma_6", "arma_sig"]),
				("Ayuda de puntería", ["blanco_sig", "blanco_ant", "encarar", "girar_atacante"]),
				("Usar y vehículos", ["usar", "info_vehiculo"]),
				("Orientación", ["donde", "describir_zona", "brujula", "girar_cardinal", "inclinacion", "escaner", "escaner_direccional", "explorar_mapa"]),
				("Baliza de ruta", ["baliza", "quitar_baliza", "tramo", "directo"]),
				("Radar y vehículos cercanos", ["contactos", "radar_enemigos", "radar_objetos", "vehiculos_cerca"]),
				("Estado de la partida", ["estado", "banderas", "marcador", "marcador_completo", "objetivo", "repetir_instruccion", "pista", "ultima_muerte", "parte"]),
				("Comandante", ["comandante", "foto_reconocimiento"]),
				("Radio, órdenes y chat", ["radio", "ordenes", "chat", "chat_equipo", "chat_escuadra"]),
				("Chat de voz y red", ["hablar", "hablar_radio", "menu_red"]),
				("Tu pelotón", ["cambiar_soldado"]),
				("Mensajes y ayuda", ["ayuda", "acciones", "repetir", "callar", "historial_sonidos", "historial_ant", "historial_sig", "historial_primero", "historial_ultimo", "detalle"]),
				("Música y volumen", ["musica", "musica_menos", "musica_mas", "volumen_menos", "volumen_mas"]),
				("Partida", ["reaparecer", "pausa"])],
	"vehiculo": [("Asientos", ["asiento_sig"]), ("Conducir", ["camino"])],
	"avion": [("Asistente de vuelo", ["asistente_vuelo"])],
}
ORDEN_BOTONES = ["a", "b", "x", "y", "lb", "rb", "l3", "r3", "arriba", "abajo", "izquierda", "derecha", "start"]


def cap(t: str) -> str:
	if t in ("re pág", "av pág"):
		return t.title()
	return t[:1].upper() + t[1:]


def kbd_combo(tk: Teclado, tecla: int, mods: str) -> str:
	# Una tecla que ya es un modificador (Control izquierdo) se nombra sola, sin «control +» delante.
	texto = tk.nombre_tecla(tecla, "" if tecla in TECLAS_MODIFICADOR else mods)
	return " + ".join(f"<kbd>{html.escape(cap(x.strip()))}</kbd>" for x in texto.split(" + "))


def kbd_accion(tk: Teclado, aid: str) -> str:
	return " o ".join(kbd_combo(tk, k, m) for k, m in tk.acciones[aid].combos)


def nombre_boton(b: str) -> str:
	"""«A (Equis en PlayStation, B en Nintendo)»."""
	x, p, n = md.NOMBRES["xbox"][b], md.NOMBRES["ps"][b], md.NOMBRES["nintendo"][b]
	if x == p == n:
		return cap(x)
	otros = []
	if p != x:
		otros.append(f"{p} en PlayStation")
	if n != x:
		otros.append(f"{n} en Nintendo")
	return f"{cap(x)} ({', '.join(otros)})"


def generar() -> str:
	tk = Teclado()
	vistos: set[str] = set()

	def lista(ids):
		filas = []
		for aid in ids:
			a = tk.acciones[aid]
			vistos.add(aid)
			extra = " (mantenla pulsada)" if a.mantener else ""
			filas.append(f"<li>{kbd_accion(tk, aid)}: {html.escape(a.descripcion)}{extra}.</li>")
		return "<ul>\n" + "\n".join(filas) + "\n</ul>"

	def desc_mando(aid):
		if aid == "arma_sig":
			return "Siguiente arma"
		return tk.acciones[aid].descripcion

	cuerpo = []
	for ctx, titulo in (("general", "En cualquier momento de la partida"), ("pie", "A pie"), ("vehiculo", "En un vehículo"), ("avion", "Pilotando un avión")):
		cuerpo.append(f'<h2 id="{ctx}">{titulo}</h2>')
		if ctx == "vehiculo":
			cuerpo.append("<p>En un vehículo valen todas las teclas de «En cualquier momento». Además, las teclas de avanzar, retroceder y paso lateral de la sección «A pie» (<kbd>W</kbd>, <kbd>S</kbd>, <kbd>A</kbd> y <kbd>D</kbd>) conducen: <kbd>W</kbd> acelera, <kbd>S</kbd> frena y da marcha atrás, <kbd>A</kbd> y <kbd>D</kbd> giran. Si tu asiento tiene torreta, las flechas mueven la torreta aparte del casco; si no, las flechas izquierda y derecha también giran el vehículo. En los emplazamientos fijos (artillería, antiaéreo, nido de ametralladora) las flechas apuntan.</p>")
		if ctx == "avion":
			cuerpo.append("<p>Pilotando un avión valen las teclas de «En cualquier momento» y la de cambiar de asiento. Los mandos de vuelo usan las mismas teclas de antes con otro significado: <kbd>W</kbd> y <kbd>S</kbd> suben y bajan el acelerador poco a poco (en tierra, <kbd>S</kbd> con el acelerador a cero frena); las flechas arriba y abajo levantan y bajan el morro; las flechas izquierda y derecha alabean (inclinan las alas, y así el avión gira); <kbd>A</kbd> y <kbd>D</kbd> mueven el timón. La opción «Invertir el cabeceo del avión» cambia el sentido de las flechas arriba y abajo. Con el asistente de vuelo activo, cada pulsación de flecha izquierda o derecha cambia el rumbo deseado 15 grados, y cada pulsación de flecha arriba o abajo cambia la altura deseada 25 metros; si la baliza apunta a una pista, el asistente hace solo la aproximación, el aterrizaje y la frenada.</p>")
		for tit, ids in GRUPOS[ctx]:
			cuerpo.append(f"<h3>{html.escape(tit)}</h3>")
			cuerpo.append(lista(ids))
	faltan = [a for a in tk.acciones if a not in vistos]
	if faltan:
		raise SystemExit(f"Acciones sin grupo en GRUPOS: {', '.join(faltan)}")

	# Mando
	mando = ['<h2 id="mando">Con mando</h2>',
			 "<p>Se puede jugar con un mando de Xbox, PlayStation, Nintendo o compatible, a la vez que con el teclado. Los botones se nombran como en el mando de Xbox; entre paréntesis, cómo se llaman en los de PlayStation y Nintendo cuando cambia. En Opciones, Mando, puedes elegir que el juego los nombre a la manera de Xbox, PlayStation, Nintendo o por su posición (botón inferior, derecho, izquierdo y superior). Esta es la asignación de fábrica; todos los botones se pueden cambiar por contexto en Opciones, Mando.</p>",
			 '<h3 id="mando-menus">En los menús</h3>', "<ul>",
			 "<li>Cruceta o palanca izquierda: moverse por las opciones (arriba y abajo) y cambiar ajustes (izquierda y derecha). La palanca repite si la mantienes.</li>",
			 f"<li>{nombre_boton('a')}: aceptar.</li>",
			 f"<li>{nombre_boton('b')} o {md.NOMBRES['xbox']['start']}: volver.</li>",
			 f"<li>{nombre_boton('y')}: ayuda de la opción, como <kbd>F1</kbd>.</li>",
			 f"<li>{nombre_boton('x')}: repetir el último mensaje, como <kbd>F2</kbd>.</li>",
			 f"<li>{nombre_boton('lb')} y {nombre_boton('rb')}: diez opciones hacia arriba o hacia abajo.</li>",
			 f"<li>{cap(md.NOMBRES['xbox']['back'])} ({md.NOMBRES['ps']['back']} en PlayStation, {md.NOMBRES['nintendo']['back']} en Nintendo): primera opción, como <kbd>Inicio</kbd>.</li>",
			 "</ul>",
			 '<h3 id="mando-palancas">Palancas y gatillos en la partida</h3>', "<ul>",
			 "<li>A pie: la palanca izquierda anda (adelante, atrás y pasos laterales); la derecha gira y sube o baja la mira.</li>",
			 "<li>En vehículos: la palanca izquierda acelera, frena y gira; la derecha mueve la torreta o el arma (o gira el vehículo si tu asiento no tiene torreta).</li>",
			 "<li>Pilotando: la palanca izquierda alabea y levanta o baja el morro; la derecha sube y baja el acelerador (arriba y abajo) y mueve el timón (izquierda y derecha). Con el asistente de vuelo activo, las palancas no mueven los mandos de vuelo.</li>",
			 f"<li>{cap(md.NOMBRES['xbox']['rt'])} ({md.NOMBRES['ps']['rt']} en PlayStation, {md.NOMBRES['nintendo']['rt']} en Nintendo): disparar.</li>",
			 f"<li>{cap(md.NOMBRES['xbox']['lt'])} ({md.NOMBRES['ps']['lt']} en PlayStation, {md.NOMBRES['nintendo']['lt']} en Nintendo): correr.</li>",
			 "</ul>"]
	titulos = {"pie": "Botones a pie", "vehiculo": "Botones en vehículos", "avion": "Botones pilotando"}
	for ctx in ("pie", "vehiculo", "avion"):
		mapa = md.POR_DEFECTO[ctx]
		mando.append(f'<h3 id="mando-{ctx}">{titulos[ctx]}</h3>')
		mando.append("<ul>")
		for b in ORDEN_BOTONES:
			if b in mapa:
				mando.append(f"<li>{nombre_boton(b)}: {html.escape(desc_mando(mapa[b]))}.</li>")
		mando.append("</ul>")
	vista = f"{cap(md.NOMBRES['xbox']['back'])} ({md.NOMBRES['ps']['back']} en PlayStation, {md.NOMBRES['nintendo']['back']} en Nintendo)"
	mando.append('<h3 id="mando-segunda">Segunda capa: manteniendo Vista</h3>')
	mando.append(f"<p>Mientras mantienes el {vista}, los botones hacen otra acción, igual a pie, en vehículo y pilotando. Pulsado solo, sin otro botón, el {md.NOMBRES['xbox']['back']} dice tu estado: vida, arma y munición.</p>")
	mando.append("<ul>")
	for b in ORDEN_BOTONES:
		if b in md.POR_DEFECTO["segunda"]:
			mando.append(f"<li>Vista y {nombre_boton(b)}: {html.escape(desc_mando(md.POR_DEFECTO['segunda'][b]))}.</li>")
	mando.append("</ul>")
	mando.append("<p>Al caer, A o Y abren el menú de aparición y el botón Menú abre la pausa. En Opciones, Mando, «Probar el mando» dice el nombre de cada botón que pulses y lo que hace a pie.</p>")
	mando.append('<h3 id="mando-todo">Todas las acciones con el mando</h3>')
	mando.append("<p>Con el mando se puede hacer todo lo que se hace con el teclado. Lo que no tiene botón propio está en la lista de todas las acciones: Vista y pulsar la palanca izquierda (en vehículo y pilotando, también pulsar la palanca izquierda sola) la abre; con el teclado es <kbd>Mayúsculas</kbd> + <kbd>F1</kbd>. Se elige una acción con la cruceta y A, y se hace en el momento. La ayuda de teclas (<kbd>F1</kbd>) dice también el botón de cada acción cuando hay un mando conectado.</p>")
	mando.append('<h3 id="mando-texto">Escribir con el mando</h3>')
	mando.append("""<ul>
<li>Cruceta arriba y abajo: elegir letra (se dice cada una). LB y RB: saltar de diez en diez.</li>
<li>Cruceta derecha: escribir la letra elegida. Cruceta izquierda: borrar la última.</li>
<li>X: leer lo escrito. Vista: ayuda. A: aceptar. B: cancelar.</li>
</ul>""")
	mando.append('<h3 id="mando-explorador">El explorador del mapa con el mando</h3>')
	mando.append("""<ul>
<li>Cruceta: mover el cursor al norte, sur, este u oeste.</li>
<li>LB y RB: cambiar el paso entre 5, 25 y 100 metros.</li>
<li>X: dónde está el cursor respecto a ti. Y: ayuda; Y dos veces seguidas: lista de lugares.</li>
<li>Vista: volver a tu posición. A: poner la baliza en el cursor. B: salir.</li>
</ul>""")

	return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Teclas de {NOMBRE} {VERSION}</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;font-size:1.1em;line-height:1.5;max-width:50em;margin:1em auto;padding:0 1em}}kbd{{font-family:inherit;font-weight:bold}}</style>
</head>
<body>
<h1>Teclas de {NOMBRE} {VERSION}</h1>
<p>Esta lista está sacada del registro de acciones del propio juego (juego/interfaz/teclado.py) y de la asignación de fábrica del mando (juego/interfaz/mando.py) con la herramienta herramientas/generar_teclas.py. Todas las teclas y botones de la partida se pueden cambiar en Opciones, Teclas y Opciones, Mando; si los has cambiado, la lista buena es la que dice el juego con <kbd>F1</kbd> durante la partida o en Manual y ayuda, Lista de teclas. Las teclas de los menús son fijas.</p>
<p>Los nombres de las teclas son los que dice el juego: «Mayúsculas» es la tecla de mayúsculas (Shift), «Re Pág» y «Av Pág» son retroceder y avanzar página, «Retroceso» es la tecla de borrar hacia atrás.</p>
<p>Volver al <a href="manual.html">manual</a>. La sección del mando está <a href="#mando">al final</a>.</p>
<h2 id="menus">En los menús</h2>
<ul>
<li><kbd>Flecha arriba</kbd> y <kbd>Flecha abajo</kbd>: moverse por las opciones. Suena un clic al moverte y otro sonido al llegar al borde.</li>
<li><kbd>Inicio</kbd> y <kbd>Fin</kbd>: primera y última opción.</li>
<li><kbd>Re Pág</kbd> y <kbd>Av Pág</kbd>: diez opciones hacia arriba o hacia abajo.</li>
<li><kbd>Intro</kbd> o <kbd>Espacio</kbd>: elegir la opción, marcar o desmarcar una casilla.</li>
<li><kbd>Flecha izquierda</kbd> y <kbd>Flecha derecha</kbd>: cambiar el valor de un ajuste.</li>
<li>Una letra: salta a la siguiente opción que empieza por esa letra.</li>
<li><kbd>F1</kbd>: ayuda de la opción en la que estás.</li>
<li><kbd>F2</kbd>: repetir el último mensaje.</li>
<li><kbd>Escape</kbd>: volver atrás. En el menú principal, pregunta si quieres salir. Casi todos los menús terminan además con la opción «Volver», que hace lo mismo; no la tienen el principal, las preguntas de sí o no, la pausa, la aparición, los resultados y el aviso de actualización, que tienen su propia salida.</li>
<li>Con «Menús cíclicos» activado (Opciones, General), al pasar de la última opción a la primera, o al revés, el menú da la vuelta con el aviso de borde.</li>
</ul>
<h3>Textos que se leen línea a línea</h3>
<p>Los textos largos (el marcador, el briefing, la ayuda de teclas, la descripción de un mapa generado) se abren en un lector de líneas.</p>
<ul>
<li><kbd>Flecha arriba</kbd> y <kbd>Flecha abajo</kbd>: línea anterior y siguiente.</li>
<li><kbd>Inicio</kbd> y <kbd>Fin</kbd>: primera y última línea.</li>
<li><kbd>Re Pág</kbd> y <kbd>Av Pág</kbd>: ocho líneas hacia arriba o hacia abajo.</li>
<li><kbd>F2</kbd>: repetir la línea actual.</li>
<li><kbd>Intro</kbd> o <kbd>Escape</kbd>: cerrar.</li>
</ul>
<h3>Escribir un texto</h3>
<p>Al escribir un nombre, una dirección o un mensaje de chat, el juego dice cada letra que escribes.</p>
<ul>
<li><kbd>Retroceso</kbd>: borra la última letra y la dice.</li>
<li><kbd>Flecha arriba</kbd>, <kbd>Flecha abajo</kbd> o <kbd>F2</kbd>: lee todo lo escrito.</li>
<li><kbd>Intro</kbd>: aceptar. <kbd>Escape</kbd>: cancelar.</li>
</ul>
<h3>Cambiar una tecla</h3>
<p>En Opciones, Teclas, pulsa <kbd>Intro</kbd> sobre una acción y luego la tecla nueva, sola o con <kbd>Mayúsculas</kbd>, <kbd>Control</kbd> o <kbd>Alt</kbd>. <kbd>Escape</kbd> cancela. Si la tecla ya la usa otra acción que puede chocar con esta, el juego te lo dice y te pregunta si se la quitas.</p>
{chr(10).join(cuerpo)}
<h2 id="muerto">Al caer</h2>
<ul>
<li><kbd>Intro</kbd>, <kbd>Espacio</kbd> o <kbd>E</kbd>: abrir el menú de aparición si no se ha abierto solo.</li>
<li>En el menú de aparición, <kbd>Flecha izquierda</kbd> y <kbd>Flecha derecha</kbd> sobre «Aparecer en» y «Clase» eligen el punto y la clase; <kbd>Escape</kbd> abre el menú de la partida.</li>
</ul>
<h2 id="explorador">En el explorador del mapa</h2>
<p>Se abre con <kbd>F3</kbd> en la partida, desde el menú de pausa o de aparición, y desde el generador de mapas.</p>
<ul>
<li>Flechas: mover el cursor 25 metros al norte (<kbd>Flecha arriba</kbd>), al sur (<kbd>Flecha abajo</kbd>), al este (<kbd>Flecha derecha</kbd>) o al oeste (<kbd>Flecha izquierda</kbd>).</li>
<li><kbd>Mayúsculas</kbd> + flechas: 100 metros. <kbd>Control</kbd> + flechas: 5 metros.</li>
<li><kbd>Inicio</kbd>: volver a tu posición.</li>
<li><kbd>D</kbd>: dónde está el cursor respecto a ti (hora del reloj, distancia y punto cardinal).</li>
<li><kbd>P</kbd>: lista de lugares del mapa para saltar a uno.</li>
<li><kbd>Intro</kbd>: poner la baliza de ruta en el cursor (solo en partida).</li>
<li><kbd>F1</kbd>: ayuda del explorador.</li>
<li><kbd>Escape</kbd>: salir.</li>
</ul>
{chr(10).join(mando)}
<p>Volver al <a href="manual.html">manual</a>.</p>
</body>
</html>
"""


def main() -> int:
	SALIDA.write_text(generar(), encoding="utf-8", newline="\n")
	print(f"Escrito {SALIDA}")
	return 0


if __name__ == "__main__":
	sys.exit(main())
