"""Convierte adjuntos/musica/PROMPTS_MUSICA.md en adjuntos/musica/PROMPTS_MUSICA.html.

La página está pensada para usarla con lector de pantalla: índice, un encabezado por pista y, para cada prompt (en inglés,
en español y el negativo), un bloque con su botón «Copiar» que pone en el portapapeles exactamente el texto del prompt y
lo anuncia en una región viva («Copiado: ...»). Si el navegador no deja usar navigator.clipboard, copia con un área de
texto oculta y, si tampoco puede, deja el texto seleccionado para copiarlo con Control+C.

Uso (desde la carpeta del proyecto):

	.venv\\Scripts\\python.exe herramientas\\prompts_musica_html.py [--md RUTA] [--html RUTA]

Solo usa la biblioteca estándar. Vuelva a ejecutarlo cada vez que cambie PROMPTS_MUSICA.md.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MD = RAIZ / "adjuntos" / "musica" / "PROMPTS_MUSICA.md"
HTML = RAIZ / "adjuntos" / "musica" / "PROMPTS_MUSICA.html"

NOMBRES = {
	"menu": "Menú", "carga": "Carga", "briefing": "Briefing", "entrenamiento": "Entrenamiento",
	"combate_calma": "Combate en calma", "combate_tension": "Combate con tensión", "combate_intenso": "Combate intenso",
	"sigilo": "Sigilo", "aire": "Aire", "mar": "Mar", "victoria": "Victoria", "derrota": "Derrota",
	"creditos": "Créditos", "generador": "Generador",
}
EPOCAS = {	# sufijo de carpeta: (nombre de la época, título del grupo en el índice)
	"vietnam": ("guerra de Vietnam", "Guerra de Vietnam (viene con el juego)"),
	"corea": ("guerra de Corea", "Guerra de Corea (mod de ejemplo)"),
	"primera_guerra": ("Primera Guerra Mundial", "Primera Guerra Mundial (mod de ejemplo)"),
	"ceniza": ("Archipiélago de Ceniza", "Archipiélago de Ceniza (mod de ejemplo, mundo de ficción)"),
}
GRUPO_SERIE = "Pistas de serie (todas las épocas)"
GRUPO_MODS = "Piezas de los mods de la Segunda Guerra Mundial (se suman a las de serie)"
MODS_SGM = {"comandos": "Operaciones especiales", "filipinas": "Las islas de la promesa", "guerra_de_invierno": "Guerra de Invierno",
			"paracaidistas": "Alas y seda", "resistencia": "Resistencia", "sonido_de_epoca": "Sonido de época",
			"ultima_trinchera": "La última trinchera"}

# subtítulo del Markdown: (idioma del texto, cómo se nombra el prompt en el botón y en el aviso)
TIPOS_PROMPT = {
	"Prompt completo en inglés": ("en", "el prompt en inglés"),
	"Prompt completo en español": ("es", "el prompt en español"),
	"Prompt negativo (para el campo «qué evitar»)": ("en", "el prompt negativo"),
}

CSS = """\
:root { color-scheme: light dark; --fondo: #fbfaf6; --texto: #1c1c1c; --caja: #eef0ea; --borde: #5f6b52; --boton: #2f4a1f;
  --boton-texto: #ffffff; --enlace: #1f4f7a; }
@media (prefers-color-scheme: dark) { :root { --fondo: #141613; --texto: #ececec; --caja: #22261f; --borde: #9aab88;
  --boton: #b9d59c; --boton-texto: #10140c; --enlace: #9cc8f0; } }
body { background: var(--fondo); color: var(--texto); font: 1.1rem/1.6 system-ui, "Segoe UI", sans-serif; max-width: 60rem;
  margin: 0 auto; padding: 1rem 1.25rem 4rem; }
h1 { font-size: 1.8rem; } h2 { margin-top: 2.5rem; border-bottom: 2px solid var(--borde); } h3 { margin: 1.4rem 0 .4rem; }
a { color: var(--enlace); }
.prompt { background: var(--caja); border: 1px solid var(--borde); border-radius: .5rem; padding: .9rem 1rem; }
.prompt p.texto { margin: 0 0 .8rem; white-space: pre-wrap; }
button { font: inherit; font-weight: 600; background: var(--boton); color: var(--boton-texto); border: 0; border-radius: .4rem;
  padding: .45rem 1.1rem; cursor: pointer; }
button:focus-visible, a:focus-visible { outline: 3px solid var(--borde); outline-offset: 3px; }
button:hover { filter: brightness(1.1); }
code { font-family: Consolas, monospace; }
nav ul ul { columns: 2; }
.carpeta { font-size: .95rem; }
.volver { font-size: .95rem; }
.salto { position: absolute; left: -999px; } .salto:focus { left: 1rem; top: 1rem; background: var(--caja); padding: .5rem; }
.oculto { position: absolute; left: -9999px; width: 1px; height: 1px; overflow: hidden; }
"""

SCRIPT = """\
const aviso = document.getElementById('aviso');
function anunciar(texto) {
  aviso.textContent = '';
  setTimeout(function () { aviso.textContent = texto; }, 60);
}
function copiarConArea(texto, boton) {
  const area = document.createElement('textarea');
  area.value = texto;
  area.setAttribute('readonly', '');
  area.className = 'oculto';
  document.body.appendChild(area);
  area.select();
  let ok = false;
  try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
  area.remove();
  boton.focus();
  return ok;
}
function seleccionar(elemento) {
  const rango = document.createRange();
  rango.selectNodeContents(elemento);
  const sel = window.getSelection();
  sel.removeAllRanges();
  sel.addRange(rango);
}
document.querySelectorAll('button[data-prompt]').forEach(function (boton) {
  boton.addEventListener('click', async function () {
    const elemento = document.getElementById(boton.dataset.prompt);
    const texto = elemento.textContent;
    let ok = false;
    if (navigator.clipboard && window.isSecureContext !== false) {
      try { await navigator.clipboard.writeText(texto); ok = true; } catch (e) { ok = false; }
    }
    if (!ok) { ok = copiarConArea(texto, boton); }
    if (ok) {
      anunciar('Copiado: ' + boton.dataset.nombre);
    } else {
      seleccionar(elemento);
      anunciar('No se pudo copiar ' + boton.dataset.nombre + '. El texto ha quedado seleccionado: pulse Control+C para copiarlo.');
    }
    const antes = boton.textContent;
    boton.textContent = ok ? 'Copiado' : 'No se pudo copiar';
    setTimeout(function () { boton.textContent = antes; }, 2000);
  });
});
"""


def nombre_legible(clave: str) -> tuple[str, str]:
	"""(«Combate intenso (guerra de Vietnam)», grupo del índice) a partir del nombre de carpeta, o de
	«<mod>/<situación>/<partitura>» para las piezas de los mods de la Segunda Guerra Mundial."""
	if "/" in clave:
		mod, circ, pieza = (clave.split("/") + ["", ""])[:3]
		circ = circ.removesuffix("_segunda_guerra")
		return f"{MODS_SGM.get(mod, mod)}: {NOMBRES.get(circ, pieza)} ({pieza})", GRUPO_MODS
	for sufijo, (epoca, grupo) in EPOCAS.items():
		if clave.endswith("_" + sufijo):
			base = clave[: -len(sufijo) - 1]
			return f"{NOMBRES.get(base, base)} ({epoca})", grupo
	return NOMBRES.get(clave, clave), GRUPO_SERIE


def en_linea(texto: str) -> str:
	"""Markdown en línea mínimo: `código` y **negrita**, con todo lo demás escapado."""
	partes = re.split(r"(`[^`]*`)", texto)
	salida = []
	for p in partes:
		if len(p) >= 2 and p.startswith("`") and p.endswith("`"):
			salida.append("<code>" + html.escape(p[1:-1]) + "</code>")
		else:
			e = html.escape(p, quote=False)
			salida.append(re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e))
	return "".join(salida)


def bloques(lineas: list[str]) -> list[tuple[str, object]]:
	"""Divide unas líneas de Markdown en bloques: ("p", texto), ("ul", [elementos]), ("code", texto), ("h3", título)."""
	out: list[tuple[str, object]] = []
	i = 0
	while i < len(lineas):
		l = lineas[i]
		if not l.strip():
			i += 1
		elif l.startswith("```"):
			j = i + 1
			cuerpo = []
			while j < len(lineas) and not lineas[j].startswith("```"):
				cuerpo.append(lineas[j])
				j += 1
			out.append(("code", "\n".join(cuerpo).strip()))
			i = j + 1
		elif l.startswith("### "):
			out.append(("h3", l[4:].strip()))
			i += 1
		elif re.match(r"^\s*[-*] ", l):
			elementos = []
			while i < len(lineas) and re.match(r"^\s*[-*] ", lineas[i]):
				elementos.append(re.sub(r"^\s*[-*] ", "", lineas[i]).strip())
				i += 1
			out.append(("ul", elementos))
		else:
			parrafo = []
			while i < len(lineas) and lineas[i].strip() and not lineas[i].startswith(("```", "#")) \
					and not re.match(r"^\s*[-*] ", lineas[i]):
				parrafo.append(lineas[i].strip())
				i += 1
			out.append(("p", " ".join(parrafo)))
	return out


def leer_md(texto: str):
	"""(título, bloques de la introducción, [(clave, bloques)])."""
	lineas = texto.splitlines()
	titulo = "Prompts de música"
	intro: list[str] = []
	secciones: list[tuple[str, list[str]]] = []
	for l in lineas:
		if l.startswith("# ") and not secciones and not intro:
			titulo = l[2:].strip()
		elif l.startswith("## "):
			secciones.append((l[3:].strip(), []))
		elif secciones:
			secciones[-1][1].append(l)
		else:
			intro.append(l)
	return titulo, bloques(intro), [(c, bloques(ls)) for c, ls in secciones]


def html_bloque(tipo: str, valor) -> str:
	if tipo == "p":
		return f"<p>{en_linea(valor)}</p>"
	if tipo == "ul":
		return "<ul>\n" + "\n".join(f"<li>{en_linea(e)}</li>" for e in valor) + "\n</ul>"
	if tipo == "code":
		return f"<pre><code>{html.escape(valor)}</code></pre>"
	raise ValueError(tipo)


def construir(texto_md: str) -> tuple[str, dict]:
	titulo, intro, secciones = leer_md(texto_md)
	ids: list[str] = []
	n_prompts = Counter()

	def nuevo_id(base: str) -> str:
		ids.append(base)
		return base

	# índice agrupado por época, en el orden en que aparecen
	grupos: dict[str, list[tuple[str, str]]] = {}
	for clave, _ in secciones:
		legible, grupo = nombre_legible(clave)
		grupos.setdefault(grupo, []).append((clave, legible))

	cuerpo: list[str] = []
	for clave, bls in secciones:
		legible, _ = nombre_legible(clave)
		id_sec = nuevo_id(f"s-{clave}")
		cuerpo.append(f'<section aria-labelledby="{id_sec}">')
		cuerpo.append(f'<h2 id="{id_sec}">{html.escape(legible)}</h2>')
		cuerpo.append(f'<p class="carpeta">Carpeta: <code>{html.escape(clave)}</code></p>')
		sub = ""
		for tipo, valor in bls:
			if tipo == "h3":
				sub = valor
				if valor in TIPOS_PROMPT:
					continue	# el título va dentro del bloque del prompt
				id_h3 = nuevo_id(f"{clave}-{re.sub(r'[^a-z0-9]+', '-', valor.lower()).strip('-')}")
				cuerpo.append(f'<h3 id="{id_h3}">{html.escape(valor)}</h3>')
			elif tipo == "code" and sub in TIPOS_PROMPT:
				idioma, como = TIPOS_PROMPT[sub]
				sufijo = {"Prompt completo en inglés": "en", "Prompt completo en español": "es"}.get(sub, "neg")
				n_prompts[sufijo] += 1
				id_t = nuevo_id(f"t-{clave}-{sufijo}")
				id_p = nuevo_id(f"p-{clave}-{sufijo}")
				nombre = f"{como} de {legible}"
				cuerpo.append(f'<h3 id="{id_t}">{html.escape(sub)}</h3>')
				cuerpo.append(f'<div class="prompt" role="group" aria-labelledby="{id_t}">')
				cuerpo.append(f'<p class="texto" id="{id_p}" lang="{idioma}">{html.escape(valor)}</p>')
				cuerpo.append(f'<button type="button" data-prompt="{id_p}" data-nombre="{html.escape(nombre)}">'
					f'Copiar {html.escape(nombre)}</button>')
				cuerpo.append("</div>")
			else:
				cuerpo.append(html_bloque(tipo, valor))
		cuerpo.append('<p class="volver"><a href="#indice">Volver al índice</a></p>')
		cuerpo.append("</section>")

	indice = ['<nav aria-labelledby="indice">', '<h2 id="indice">Índice</h2>', "<ul>"]
	nuevo_id("indice")
	for grupo, lista in grupos.items():
		indice.append(f"<li>{html.escape(grupo)}<ul>")
		indice += [f'<li><a href="#s-{c}">{html.escape(l)}</a></li>' for c, l in lista]
		indice.append("</ul></li>")
	indice += ["</ul>", "</nav>"]

	total = sum(n_prompts.values())
	cabecera = [
		"<header>",
		f"<h1>{html.escape(titulo)}</h1>",
		f"<p>{len(secciones)} pistas y {total} prompts: {n_prompts['en']} completos en inglés, {n_prompts['es']} completos en "
		f"español y {n_prompts['neg']} negativos. Cada prompt tiene su botón «Copiar», que lo pone en el portapapeles tal cual, "
		"listo para pegar en el generador de música. Con el lector de pantalla, la tecla H salta de encabezado en encabezado "
		"(cada pista es un encabezado de nivel 2 y cada prompt, uno de nivel 3) y la B, al siguiente botón.</p>",
		"</header>",
	]
	pagina = "\n".join([
		"<!DOCTYPE html>",
		'<html lang="es">',
		"<head>",
		'<meta charset="utf-8">',
		'<meta name="viewport" content="width=device-width, initial-scale=1">',
		f"<title>{html.escape(titulo)}</title>",
		"<style>", CSS.rstrip(), "</style>",
		"</head>",
		"<body>",
		'<a class="salto" href="#contenido">Saltar al contenido</a>',
		*cabecera,
		*indice,
		'<main id="contenido">',
		*[html_bloque(t, v) for t, v in intro if t != "h3"],
		*cuerpo,
		"</main>",
		'<div id="aviso" class="oculto" role="status" aria-live="polite" aria-atomic="true"></div>',
		"<script>", SCRIPT.rstrip(), "</script>",
		"</body>",
		"</html>",
		"",
	])
	ids.append("contenido")
	ids.append("aviso")
	return pagina, {"secciones": len(secciones), "prompts": dict(n_prompts), "ids": ids}


def comprobar(pagina: str) -> list[str]:
	"""Problemas de la página generada: ids repetidos, botones sin su prompt o prompts sin botón."""
	problemas = []
	ids = re.findall(r'\sid="([^"]+)"', pagina)
	for i, n in Counter(ids).items():
		if n > 1:
			problemas.append(f"id repetido: {i} ({n} veces)")
	textos = re.findall(r'<p class="texto" id="([^"]+)"', pagina)
	botones = re.findall(r'<button type="button" data-prompt="([^"]+)"', pagina)
	if Counter(textos) != Counter(botones):
		problemas.append(f"{len(textos)} prompts y {len(botones)} botones: no coinciden")
	for b in botones:
		if b not in ids:
			problemas.append(f"el botón apunta a un id que no existe: {b}")
	for destino in re.findall(r'href="#([^"]+)"', pagina):
		if destino not in ids:
			problemas.append(f"enlace a un id que no existe: #{destino}")
	return problemas


def main(argv=None) -> int:
	ap = argparse.ArgumentParser(description="Convierte PROMPTS_MUSICA.md en una página HTML accesible con botones de copiar.")
	ap.add_argument("--md", type=Path, default=MD, help="archivo Markdown de entrada")
	ap.add_argument("--html", type=Path, default=HTML, help="archivo HTML de salida")
	args = ap.parse_args(argv)
	pagina, info = construir(args.md.read_text(encoding="utf-8"))
	problemas = comprobar(pagina)
	args.html.write_text(pagina, encoding="utf-8", newline="\n")
	p = info["prompts"]
	print(f"{args.html}: {info['secciones']} pistas, {sum(p.values())} prompts con su botón "
		f"({p.get('en', 0)} en inglés, {p.get('es', 0)} en español, {p.get('neg', 0)} negativos).")
	for x in problemas:
		print("Problema: " + x)
	return 1 if problemas else 0


if __name__ == "__main__":
	sys.exit(main())
