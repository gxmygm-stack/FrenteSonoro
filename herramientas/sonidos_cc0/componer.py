"""Composiciones hechas con grabaciones CC0 ya construidas (ejecutar DESPUÉS de build.py y docs.py de esos mods).
Reconstruye la base con build.py, la compone y añade la explicación a CREDITOS.md."""
import os, sys, json, subprocess, numpy as np, soundfile as sf
sys.stdout.reconfigure(encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
G = r"D:\Antigravity\Juego_Battlefield1942"
DL = os.path.join(BASE, "descargas")
SR = 44100


def pack(mod):
    return os.path.join(G, "data", "mods", mod, "packs", "real_cc0")


def rebuild(mod, clave):
    subprocess.run([sys.executable, os.path.join(BASE, "build.py"), mod, clave], check=True, capture_output=True)
    return sf.read(os.path.join(pack(mod), clave + ".ogg"), dtype="float32")[0]


def save(mod, clave, x, pico=-1.5):
    x = x / (np.abs(x).max() + 1e-9) * 10 ** (pico / 20)
    sf.write(os.path.join(pack(mod), clave + ".ogg"), x.astype(np.float32), SR, format="OGG", subtype="VORBIS")


def nota(mod, nombre, texto):
    p = os.path.join(pack(mod), "CREDITOS.md")
    t = open(p, encoding="utf-8").read()
    marca = f"\n## {nombre}.ogg\n"
    i = t.find(marca)
    j = t.find("\n## ", i + 1)
    bloque = t[i:j if j > 0 else len(t)]
    if "- Composición:" not in bloque:
        nuevo = bloque.rstrip("\n") + "\n- Composición: " + texto + "\n"
        t = t.replace(bloque, nuevo)
        open(p, "w", encoding="utf-8").write(t)


# 1) La V en Morse tres veces (la grabación trae una sola V).
v = rebuild("sonido_de_epoca", "se_morse_v")
hueco = np.zeros(int(0.55 * SR), np.float32)
save("sonido_de_epoca", "se_morse_v", np.concatenate([v, hueco, v, hueco, v]), pico=-3)
nota("sonido_de_epoca", "se_morse_v", "la V de la grabación se repite tres veces con 0,55 segundos de pausa, como en la descripción del sonido.")

# 2) La señal de la BBC: cuatro golpes de timbal reales (corta, corta, corta, larga) sobre la estática de onda corta.
fondo = rebuild("resistencia", "mensaje_bbc_res")
fondo = fondo if fondo.ndim == 1 else fondo.mean(1)
t, sr = sf.read(os.path.join(DL, "373935", "373935.mp3"), dtype="float32")
t = t.mean(1) if t.ndim > 1 else t
i0 = int(np.argmax(np.abs(t) > np.abs(t).max() * 0.05))
t = t[i0:]
F = np.fft.rfft(t); f = np.fft.rfftfreq(len(t), 1 / sr)
F *= 1 / (1 + (90 / np.maximum(f, 1)) ** 4) / (1 + (f / 3500) ** 4)       # como oído por una radio: sin graves profundos ni agudos
t = np.fft.irfft(F, n=len(t)).astype(np.float32)
t /= np.abs(t).max()
env = np.interp(np.arange(len(fondo)) / SR, [0, 0.5, 3.0, 3.6], [0.5, 0.25, 0.25, 0.6])
out = fondo.copy() * env
inicio = 0.6
for k, (st, largo) in enumerate([(0.0, 0.3), (0.34, 0.3), (0.68, 0.3), (1.02, 1.6)]):
    n = int(largo * SR)
    g = t[:n].copy()
    g[-int(0.08 * SR):] *= np.linspace(1, 0, int(0.08 * SR))
    a = int((inicio + st) * SR)
    out[a:a + n] += g[:len(out) - a] * (0.9 if k < 3 else 1.0)
save("resistencia", "mensaje_bbc_res", out, pico=-2)
nota("resistencia", "mensaje_bbc_res", "sobre esta estática se ponen cuatro golpes de timbal real (corta, corta, corta, larga: la V de la señal de la BBC), "
     "filtrados como si sonaran por la radio. Timbal: «Timpani - E3», de sgossner (Versilian Studios Chamber Orchestra 2, "
     "dominio público), https://freesound.org/people/sgossner/sounds/373935/, licencia Creative Commons 0.")
print("ok")
