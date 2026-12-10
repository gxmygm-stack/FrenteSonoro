"""Composiciones de Frente Sonoro 1.4.0 en el pack real del juego base (ejecutar DESPUÉS de build.py _base_140 y docs.py _base_140).
Mezcla en cada archivo ya construido una segunda grabación CC0 y añade la explicación a CREDITOS.md."""
import os, sys, json, subprocess, numpy as np, soundfile as sf
sys.stdout.reconfigure(encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
G = r"D:\Antigravity\Juego_Battlefield1942"
DL = os.path.join(BASE, "descargas")
META = os.path.join(BASE, "meta")
PACK = os.path.join(G, "data", "sonidos", "packs", "real_cc0")
SR = 44100
MOD = "_base_140"


def rebuild(clave):
    subprocess.run([sys.executable, os.path.join(BASE, "build.py"), MOD, clave], check=True, capture_output=True)
    x = sf.read(os.path.join(PACK, clave + ".ogg"), dtype="float32")[0]
    return x if x.ndim == 1 else x.mean(1)


def fuente(sid, ini, largo, fi=0.005, fo=0.1):
    """Un tramo mono de una descarga, a 44,1 kHz, normalizado a pico 1, con fundidos."""
    x, sr = sf.read(os.path.join(DL, str(sid), f"{sid}.mp3"), always_2d=True, dtype="float32")
    x = x.mean(1)
    if sr != SR:
        n = int(round(len(x) * SR / sr))
        x = np.interp(np.arange(n) * sr / SR, np.arange(len(x)), x).astype(np.float32)
    a = int(ini * SR)
    x = x[a:a + int(largo * SR)].copy()
    nfi, nfo = max(1, int(fi * SR)), max(1, int(fo * SR))
    x[:nfi] *= np.linspace(0, 1, nfi)
    x[-nfo:] *= np.linspace(1, 0, nfo)
    return x / (np.abs(x).max() + 1e-9)


def poner(base, x, t, g):
    """Mezcla x en base desde el segundo t con ganancia g (relativa al pico de base); alarga base si hace falta."""
    a = int(t * SR)
    if a + len(x) > len(base):
        base = np.concatenate([base, np.zeros(a + len(x) - len(base), np.float32)])
    base[a:a + len(x)] += x * g * np.abs(base).max()
    return base


def save(clave, x, pico=-1.5):
    x = x / (np.abs(x).max() + 1e-9) * 10 ** (pico / 20)
    sf.write(os.path.join(PACK, clave + ".ogg"), x.astype(np.float32), SR, format="OGG", subtype="VORBIS")
    print(f"{clave}: {len(x) / SR:.2f} s")


def cita(sid):
    m = json.load(open(os.path.join(META, f"{sid}.json"), encoding="utf8"))
    t = m["title"]
    if t.endswith(" by " + m["user"]):
        t = t[: -len(" by " + m["user"])]
    return f"«{t}», de {m['user']}, {m['page']}, licencia {m['licence']}"


def nota(clave, texto):
    p = os.path.join(PACK, "CREDITOS.md")
    t = open(p, encoding="utf-8").read()
    marca = f"\n## {clave}.ogg\n"
    i = t.find(marca)
    j = t.find("\n## ", i + 1)
    bloque = t[i:j if j > 0 else len(t)]
    if "- Composición:" not in bloque:
        t = t.replace(bloque, bloque.rstrip("\n") + "\n- Composición: " + texto + "\n")
        open(p, "w", encoding="utf-8").write(t)


# 1) Caja de suministros: el paracaídas se abre y, un segundo después, la caja golpea el suelo.
caja = rebuild("suministros_caida")
para = fuente(438636, 4.75, 0.95, fo=0.3)
out = np.zeros(int(1.0 * SR) + len(caja), np.float32)
out[int(1.0 * SR):] = caja
out = poner(out, para, 0.0, 0.55)
save("suministros_caida", out)
nota("suministros_caida", "la caja empieza en el segundo 1,0; antes suena el chasquido de un paracaídas al abrirse, tomado de "
     f"{cita(438636)} (desde el segundo 4,75, 0,95 segundos).")

# 2) B-52: el retumbo del bombardeo lejano con el rugido de un reactor a gran altura por debajo.
bombas = rebuild("refuerzo_b52")
jet = fuente(451952, 0.0, len(bombas) / SR, fi=1.2, fo=1.5)
out = poner(bombas.copy(), jet, 0.0, 0.35)
save("refuerzo_b52", out, pico=-2.0)
nota("refuerzo_b52", "por debajo del bombardeo suena, más bajo, el rugido de un reactor que pasa a gran altura: "
     f"{cita(451952)} (desde el principio, con fundidos de entrada y salida).")

# 3) Secreto: el mapa que se despliega y, al final, una nota suave de caja de música.
mapa = rebuild("secreto")
caja_musica = fuente(732943, 0.12, 1.6, fo=0.6)
out = poner(mapa.copy(), caja_musica, 0.95, 0.5)
save("secreto", out)
nota("secreto", f"al final suena una nota suave de una caja de música de manivela: {cita(732943)} (en el segundo 0,95 "
     "del archivo, 1,6 segundos).")

# 4) Punto de reunión: la mochila cae y se clava una estaca con dos golpes.
mochila = rebuild("reunion_colocar")
g1 = fuente(443629, 0.0, 0.20, fo=0.05)
g2 = fuente(443630, 0.0, 0.16, fo=0.05)
out = poner(mochila.copy(), g1, 0.60, 0.9)
out = poner(out, g2, 0.92, 1.0)
out = np.concatenate([out, np.zeros(int(0.1 * SR), np.float32)])
save("reunion_colocar", out)
nota("reunion_colocar", f"después de la mochila suenan dos golpes de clavar una estaca de madera: {cita(443629)} (en el "
     f"segundo 0,60) y {cita(443630)} (en el segundo 0,92).")

# 5) Foto de reconocimiento: el obturador y, detrás, el roce de un papel fotográfico.
obt = rebuild("foto_reconocimiento")
papel = fuente(181774, 1.10, 0.55, fi=0.02, fo=0.2)
out = poner(obt.copy(), papel, 0.42, 0.45)
save("foto_reconocimiento", out)
nota("foto_reconocimiento", f"tras el obturador suena el roce de un papel: {cita(181774)} (desde el segundo 1,10, 0,55 "
     "segundos, en el segundo 0,42 del archivo).")
print("ok")
