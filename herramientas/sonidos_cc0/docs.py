"""Escribe data/mods/<mod>/packs/real_cc0/CREDITOS.md a partir de la receta y del registro de build.py.
uso: docs.py MOD"""
import os, sys, json, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
GAME = r"D:\Antigravity\Juego_Battlefield1942"
MOD = sys.argv[1]
META = os.path.join(BASE, "meta")
BASE_PACK = MOD.startswith("_base")
OUT = os.path.join(GAME, "data", "sonidos", "packs", "real_cc0") if BASE_PACK else os.path.join(GAME, "data", "mods", MOD, "packs", "real_cc0")
_catp = os.path.join(GAME, "data", "sonidos", "catalogo.json") if BASE_PACK else os.path.join(GAME, "data", "mods", MOD, "sonidos", "catalogo.json")
CAT = {s["clave"]: s for s in json.load(open(_catp, encoding="utf8"))["sonidos"]}
sys.path.insert(0, os.path.join(BASE, "recetas"))
spec = importlib.util.spec_from_file_location("r", os.path.join(BASE, "recetas", MOD + ".py"))
rec = importlib.util.module_from_spec(spec); spec.loader.exec_module(rec)
RECIPE, NOTE = rec.R, rec.NOTE
log = json.load(open(os.path.join(BASE, "logs", MOD + ".json")))
existen = {os.path.basename(p)[:-4] for p in os.listdir(OUT) if p.endswith(".ogg")} if os.path.isdir(OUT) else set()
log = [r for r in log if r["name"] in existen]
opts, order = {}, []
for it in RECIPE:
    c = it[0].split("__")[0]
    if c not in order:
        order.append(c)
    o = it[4] if len(it) > 4 else {}
    for n in (it[3] if it[2] == "auto" else [it[0]]):
        opts[n] = o


def key(r):
    n = r["name"]; c = n.split("__")[0]
    return (order.index(c) if c in order else 999, int(n.split("__")[1]) if "__" in n else 1)


def num(x):
    return f"{x:.2f}".replace(".", ",")


nombre = "" if BASE_PACK else json.load(open(os.path.join(GAME, "data", "mods", MOD, "mod.json"), encoding="utf-8")).get("nombre", MOD)
lines = [f"# Créditos de las grabaciones reales del mod «{nombre}»", "",
         "Estas grabaciones sustituyen a los sonidos sintéticos del mod cuando se juega con el pack «Grabaciones reales (CC0)», "
         "que es el pack por defecto. Con el pack «Sonidos generados» suenan los sintéticos del mod (carpeta sonidos/).", "",
         "Todas proceden de Freesound (freesound.org) y su página indica la licencia Creative Commons 0 (CC0 1.0, dedicación al "
         "dominio público): se pueden usar, cambiar y repartir sin pedir permiso ni citar al autor. Aun así dejamos constancia de "
         "cada autor como agradecimiento. Se partió de la vista previa en MP3 de alta calidad de cada página y todo se ha pasado "
         "a OGG Vorbis a 44,1 kHz; los tiempos están en segundos. Cuando no existe una grabación libre del arma o del vehículo "
         "exactos, se usa la más parecida y una nota lo explica.", ""]
for r in sorted(log, key=key):
    name = r["name"]
    m = json.load(open(os.path.join(META, r["sid"] + ".json"), encoding="utf8"))
    title = m["title"]
    if title.endswith(" by " + m["user"]):
        title = title[: -len(" by " + m["user"])]
    clave = name.split("__")[0]
    o = opts.get(name, {})
    ch = [f"recortado desde el segundo {num(r['start'])}, {num(r['dur'])} segundos de duración" if r["trimmed"]
          else f"se usa entero ({num(r['dur'])} segundos)"]
    if r["srcch"] > 1 and r["ch"] == 1:
        ch.append("pasado a mono")
    elif r["ch"] == 2:
        ch.append("se mantiene en estéreo")
    ch.append(f"convertido en bucle sin cortes con un fundido cruzado de {num(o['loop'])} segundos" if r["loop"]
              else "silencio inicial quitado y fundido de salida")
    if o.get("tono"):
        ch.append(f"un {round((1 - o['tono']) * 100)} % más lento y más grave")
    if o.get("hp"):
        ch.append(f"graves por debajo de {int(o['hp'])} Hz atenuados")
    ch.append(f"volumen ajustado ({'+' if r['gain'] >= 0 else ''}{num(r['gain'])} dB, pico a {num(r['peak'])} dBFS)")
    lines += [f"## {name}.ogg", "", f"- Clave: {clave} ({CAT[clave]['descripcion']})", f"- Original: {title}",
              f"- Autor: {m['user']}", f"- Página: {m['page']}", f"- Licencia: {m['licence']} ({m['licence_url']})",
              f"- Cambios: {'; '.join(ch)}."]
    if clave in NOTE:
        lines.append(f"- Nota: {NOTE[clave]}")
    lines.append("")
if BASE_PACK:
    # Pack del juego: se sustituyen solo las secciones de las claves rehechas, en el sitio donde estaban.
    import re
    cuerpo = "\n".join(lines)
    nuevas = cuerpo[cuerpo.find("\n## ") + 1:] if "\n## " in cuerpo else ""
    hechas = {r["name"].split("__")[0] for r in log}
    p = os.path.join(OUT, "CREDITOS.md")
    texto = open(p, encoding="utf-8").read()
    partes = re.split(r"(?m)^(?=## )", texto)
    cabeza, secciones = partes[0], partes[1:]
    out, puesto = [], False
    for s in secciones:
        nom = s.split("\n", 1)[0][3:].strip()[:-4]
        if nom.split("__")[0] in hechas:
            if not puesto and nuevas:
                if out and not out[-1].endswith("\n\n"):
                    out[-1] = out[-1].rstrip("\n") + "\n\n"      # cada sección termina con una línea en blanco
                out.append(nuevas.rstrip("\n") + "\n\n")
                puesto = True
            continue
        out.append(s)
    if not puesto and nuevas:
        if out and not out[-1].endswith("\n\n"):
            out[-1] = out[-1].rstrip("\n") + "\n\n"      # cada sección termina con una línea en blanco
        out.append(nuevas.rstrip("\n") + "\n\n")
    open(p, "w", encoding="utf-8").write(cabeza + "".join(out).rstrip("\n") + "\n")
    print("CREDITOS.md del juego: sustituidas", len(hechas), "claves")
    sys.exit()
open(os.path.join(OUT, "CREDITOS.md"), "w", encoding="utf-8").write("\n".join(lines))
print("CREDITOS.md:", len(log), "archivos")
