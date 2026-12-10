"""Comprueba las grabaciones reales de un mod: formato, mono/estéreo, duraciones, bucles, fondo y cobertura.
uso: verify.py MOD"""
import os, sys, glob, json, numpy as np, soundfile as sf
sys.stdout.reconfigure(encoding="utf-8")
G = r"D:\Antigravity\Juego_Battlefield1942"
MOD = sys.argv[1]
BASE_PACK = MOD.startswith("_base")
D = os.path.join(G, "data", "sonidos", "packs", "real_cc0") if BASE_PACK else os.path.join(G, "data", "mods", MOD, "packs", "real_cc0")
_catp = os.path.join(G, "data", "sonidos", "catalogo.json") if BASE_PACK else os.path.join(G, "data", "mods", MOD, "sonidos", "catalogo.json")
cat = {s["clave"]: s for s in json.load(open(_catp, encoding="utf8"))["sonidos"] if not s.get("sintetico")}
if BASE_PACK and len(sys.argv) > 2:          # verify.py _base_x clave clave... : solo esas
    cat = {k: v for k, v in cat.items() if k in sys.argv[2:]}
problems, cov = [], {}
for p in sorted(glob.glob(os.path.join(D, "*.ogg"))):
    n = os.path.basename(p)[:-4]; c = n.split("__")[0]
    s = cat.get(c)
    if s is None:
        if not BASE_PACK: problems.append((n, "clave desconocida"))
        continue
    info = sf.info(p); x, sr = sf.read(p, always_2d=True)
    cov[c] = cov.get(c, 0) + 1
    if sr != 44100 or info.format != "OGG" or info.subtype != "VORBIS": problems.append((n, f"formato {info.format}/{info.subtype}/{sr}"))
    if x.shape[1] != 1 and s["categoria"] != "ambiente": problems.append((n, "no mono"))
    d = len(x) / sr
    if not np.isfinite(x).all() or np.abs(x).max() > 1.0: problems.append((n, "muestras fuera de rango"))
    if "disparo" in c and d >= 2.5: problems.append((n, f"disparo {d:.2f}s"))
    if ("paso" in c or "crujido" in c) and d >= 0.9: problems.append((n, f"paso {d:.2f}s"))
    if s.get("bucle"):
        if s["categoria"] == "ambiente" and not (15 <= d <= 45): problems.append((n, f"ambiente {d:.1f}s"))
        if s["categoria"] != "ambiente" and not (3 <= d <= 15): problems.append((n, f"bucle {d:.1f}s"))
        j = np.abs(x[0] - x[-1]).max()
        if j > 0.2: problems.append((n, f"salto en el bucle {j:.2f}"))
    m = x.mean(1); h = int(0.02 * sr); k = len(m) // h
    if k >= 3:
        e = 20 * np.log10(np.sqrt((m[:k * h].reshape(k, h) ** 2).mean(1)) + 1e-9)
        if not s.get("bucle") and np.percentile(e, 10) - e.max() > -24 and d > 0.4:
            problems.append((n, f"fondo alto {np.percentile(e, 10) - e.max():.0f} dB"))
print(MOD, "claves:", len(cat), "cubiertas:", len(cov), "archivos:", sum(cov.values()))
print("sin cubrir:", " ".join(k for k in cat if k not in cov) or "ninguna")
print("menos tomas que el catálogo:", " ".join(f"{k}({cov[k]}/{cat[k].get('variantes', 1)})" for k in cat if k in cov and cov[k] < cat[k].get("variantes", 1)) or "ninguna")
print("problemas:", problems or "ninguno")
