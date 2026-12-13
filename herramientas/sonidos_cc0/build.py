"""Construye las grabaciones reales (CC0) de un mod a partir de su receta recetas/<mod>.py.
uso: build.py MOD [clave ...] [--plan] [--peaks ID...] [--dl=DLROOT]
Descargas en DLROOT/<id>/<id>.mp3 (fs.py get); sin --dl, DLROOT es descargas/. Salida: data/mods/<mod>/packs/real_cc0/."""
import os, sys, json, importlib.util, numpy as np, soundfile as sf

BASE = os.path.dirname(os.path.abspath(__file__))
GAME = r"D:\Antigravity\Juego_Battlefield1942"
MOD = sys.argv[1]
DL = os.path.join(BASE, "descargas")          # vistas previas de Freesound: se vuelven a bajar con fs.py get
for _x in sys.argv[2:]:
    if _x.startswith("--dl="):                 # --dl=CARPETA: las descargas están en otra carpeta (la que se dio a fs.py)
        DL = _x[5:]
BASE_PACK = MOD.startswith("_base")      # _base_<grupo>: revisión del pack real del juego (data/sonidos/packs/real_cc0)
OUT = os.path.join(GAME, "data", "sonidos", "packs", "real_cc0") if BASE_PACK else os.path.join(GAME, "data", "mods", MOD, "packs", "real_cc0")
os.makedirs(OUT, exist_ok=True)
SR = 44100
_catp = os.path.join(GAME, "data", "sonidos", "catalogo.json") if BASE_PACK else os.path.join(GAME, "data", "mods", MOD, "sonidos", "catalogo.json")
CAT = {s["clave"]: s for s in json.load(open(_catp, encoding="utf8"))["sonidos"]}
sys.path.insert(0, os.path.join(BASE, "recetas"))
_spec = importlib.util.spec_from_file_location("receta_" + MOD, os.path.join(BASE, "recetas", MOD + ".py"))
_rec = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_rec)
RECIPE = _rec.R
_cache = {}
def resample(x, sr):
    if sr == SR:
        return x
    n = x.shape[0]
    m = int(round(n * SR / sr))
    X = np.fft.rfft(x, axis=0)
    k = m // 2 + 1
    if k <= X.shape[0]:
        Y = X[:k]
    else:
        Y = np.zeros((k, x.shape[1]), complex); Y[:X.shape[0]] = X
    return (np.fft.irfft(Y, n=m, axis=0) * (m / n)).astype(np.float32)


def load(sid):
    if sid not in _cache:
        x, sr = sf.read(os.path.join(DL, sid, f"{sid}.mp3"), always_2d=True, dtype="float32")
        _cache[sid] = resample(x, sr)
    return _cache[sid]


def onsets(m, hop=0.005, thr_db=10, floor_db=-30, mingap=0.05):
    h = int(SR * hop)
    n = len(m) // h
    e = np.sqrt(np.mean(m[:n * h].reshape(n, h) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(e)
    top = db.max()
    out = []
    last = -1e9
    look = int(0.04 / hop)
    for i in range(look, n):
        if db[i] > top + floor_db and db[i] - db[i - look:i].min() > thr_db and (i - last) * hop > mingap:
            out.append((i * hop, db[i:i + 6].max() - top))
            last = i
    return out


def peaks(m, prom=3.0, hop=0.005, win=8, back=15, floor_db=-30):
    """Local maxima of the 5 ms envelope: shots inside a burst, where the level does not drop to silence."""
    h = int(SR * hop)
    n = len(m) // h
    e = np.sqrt(np.mean(m[:n * h].reshape(n, h) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(e)
    top = db.max()
    out = []
    for i in range(back, n - win):
        if db[i] < top + floor_db or db[i] < db[i - win:i + win + 1].max():
            continue
        if db[i] - db[i - back:i].min() < prom:
            continue
        # onset = first frame before the peak within 3 dB of it
        j = i
        while j > i - win and db[j - 1] > db[i] - 6:
            j -= 1
        if out and (j * hop) - out[-1][0] < 0.03:
            continue
        out.append((j * hop, db[i] - top))
    return out


def auto(sid, names, o):
    """Pick the best isolated hits (loud, long gap after them) -> list of (name, start, length)."""
    x = load(sid)
    m = x.mean(axis=1)
    t0, t1 = o.get("region", (0, len(m) / SR))
    if o.get("peaks"):
        on = [(t, l) for t, l in peaks(m, prom=o.get("prom", 3.0)) if t0 <= t < t1]
    else:
        on = [(t, l) for t, l in onsets(m, thr_db=o.get("thr", 10), mingap=o.get("mingap", 0.05)) if t0 <= t < t1]
    end = min(t1, len(m) / SR)
    cands = []
    for i, (t, l) in enumerate(on):
        later = [t2 for t2, l2 in on[i + 1:] if l2 >= l - o.get("echo", 6)]
        nxt = later[0] if later else end
        gap = nxt - t
        if l < o.get("floor", -6) or gap < o.get("mingap2", 0.08):
            continue
        if any(abs(t - s) < 0.02 for s in o.get("skip", [])):
            continue
        if o.get("inburst"):
            prev = [t2 for t2, l2 in on[:i] if l2 >= l - 6 and t - t2 <= o["inburst"]]
            if not prev:
                continue
        ln = min(gap - 0.012, o.get("maxlen", 0.6))
        cands.append((min(gap, o.get("maxlen", 0.6)) + 0.02 * l, t, ln))
    cands.sort(reverse=True)
    pick = sorted(cands[:len(names)], key=lambda c: -c[0])
    return [(nm, max(0.0, t - o.get("pre", 0.01)), ln + o.get("pre", 0.01)) for nm, (_, t, ln) in zip(names, pick)]


def kweight_loudness(x):
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    shelf = 1 + (10 ** (4 / 20) - 1) / (1 + (1500 / np.maximum(f, 1)) ** 2)
    hp = (f / 38.0) ** 2 / np.sqrt(1 + (f / 38.0) ** 4)
    X = np.fft.rfft(x, axis=0) * (shelf * hp)[:, None]
    y = np.fft.irfft(X, n=n, axis=0)
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    ms = np.sum(y ** 2, axis=1)
    if n < blk:
        z = [ms.mean()]
    else:
        z = [ms[i:i + blk].mean() for i in range(0, n - blk + 1, hop)]
    z = np.array(z) + 1e-12
    L = -0.691 + 10 * np.log10(z)
    z = z[L > -70]
    if len(z) == 0:
        return -70.0
    rel = -0.691 + 10 * np.log10(z.mean()) - 10
    z2 = z[(-0.691 + 10 * np.log10(z)) > rel]
    return -0.691 + 10 * np.log10(z2.mean())


def process(name, sid, start, length, o):
    clave = name.split("__")[0]
    cat = CAT[clave]
    stereo_ok = cat["categoria"] == "ambiente"
    x = load(sid)
    loop = o.get("loop") if cat.get("bucle") else None
    xf = loop or 0
    a = int(start * SR)
    b = len(x) if length is None else min(len(x), int((start + length + xf) * SR))
    seg = x[a:b].copy()
    if o.get("tono"):                          # tono=0.95: se reproduce un 5 % más lento, y por eso más grave
        f = float(o["tono"])
        n = len(seg)
        idx = np.arange(int(round(n / f))) * f
        seg = np.stack([np.interp(idx, np.arange(n), seg[:, c]) for c in range(seg.shape[1])], axis=1).astype(np.float32)
    if not (stereo_ok and o.get("stereo", True)) or seg.shape[1] == 1:
        seg = seg.mean(axis=1, keepdims=True)
    seg -= seg.mean(axis=0)
    if o.get("hp"):
        F = np.fft.rfft(seg, axis=0); f = np.fft.rfftfreq(len(seg), 1 / SR)
        F *= ((f / o["hp"]) ** 4 / (1 + (f / o["hp"]) ** 4))[:, None]
        seg = np.fft.irfft(F, n=len(seg), axis=0).astype(np.float32)
    if loop:
        X = int(xf * SR)
        L = len(seg) - X
        t = np.linspace(0, np.pi / 2, X)[:, None]
        body = seg[:L].copy()
        body[:X] = seg[:X] * np.sin(t) + seg[L:L + X] * np.cos(t)
        seg = body
    else:
        if o.get("trim", True):
            mono = np.abs(seg).max(axis=1)
            thr = mono.max() * 10 ** (-36 / 20)
            i = int(np.argmax(mono > thr))
            seg = seg[max(0, i - int(0.004 * SR)):]
        fi = int(o.get("fi", 0.002) * SR); fi = min(fi, len(seg) // 2)
        if fi:
            seg[:fi] *= np.linspace(0, 1, fi)[:, None]
        fo = int(o.get("fo", min(0.25, 0.15 * len(seg) / SR)) * SR); fo = min(fo, len(seg) // 2)
        if fo:
            seg[-fo:] *= (np.linspace(1, 0, fo) ** 2)[:, None]
    target = o.get("lufs", cat.get("params", {}).get("lufs", -18.0))
    lu = kweight_loudness(seg)
    g = 10 ** ((target - lu) / 20)
    pk = np.abs(seg).max() * g
    dpk = -6.0 if clave.startswith(("paso_",)) else (-3.0 if cat["categoria"] == "ambiente" else -1.5)
    cap = 10 ** (o.get("peak", dpk) / 20)
    if pk > cap:
        g *= cap / pk
    seg = (seg * g).astype(np.float32)
    path = os.path.join(OUT, name + ".ogg")
    for _ in range(6):
        with sf.SoundFile(path, "w", SR, seg.shape[1], format="OGG", subtype="VORBIS") as f:
            for i in range(0, len(seg), SR):
                f.write(seg[i:i + SR])
        back, _sr = sf.read(path, always_2d=True, dtype="float32")
        if np.abs(back).max() <= 0.95:
            break
        seg = (seg * 0.9).astype(np.float32); g *= 0.9
    return dict(name=name, sid=sid, start=float(start), dur=float(len(seg) / SR), ch=int(seg.shape[1]), loop=bool(loop),
                lufs_in=float(lu), gain=float(20 * np.log10(g)), peak=float(20 * np.log10(np.abs(seg).max() + 1e-9)),
                srcch=int(load(sid).shape[1]), trimmed=bool(length is not None or start > 0))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pass
    plan = "--plan" in sys.argv
    only = [x for x in sys.argv[2:] if not x.startswith("--")]
    if "--peaks" in sys.argv:
        for sid in only:
            m = load(sid).mean(axis=1)
            pk = peaks(m)
            print(sid, f"{len(m)/SR:.2f}s", "peaks:", " ".join(f"{t:.2f}({l:.0f})" for t, l in pk))
        sys.exit()
    os.makedirs(os.path.join(BASE, "logs"), exist_ok=True); logp = os.path.join(BASE, "logs", MOD + ".json")
    log = {r["name"]: r for r in json.load(open(logp))} if os.path.exists(logp) else {}
    names = set()
    items = []
    for item in RECIPE:
        name, sid, start, length = item[:4]
        o = item[4] if len(item) > 4 else {}
        if start == "auto":
            try:
                for nm, st, ln in auto(str(sid), length, o):
                    items.append((nm, sid, st, ln, o))
            except Exception as e:
                print(name, "AUTO ERROR", repr(e))
        else:
            items.append((name, sid, start, length, o))
    import glob as _g
    limpias = set()
    for name, sid, start, length, o in items:
        names.add(name)
        c0 = name.split("__")[0]
        if not plan and (not only or c0 in only) and c0 not in limpias:
            limpias.add(c0)
            for viejo in _g.glob(os.path.join(OUT, c0 + ".ogg")) + _g.glob(os.path.join(OUT, c0 + "__*.ogg")):
                os.remove(viejo)          # la clave se rehace entera: no quedan tomas viejas mezcladas
        if only and name.split("__")[0] not in only:
            continue
        if plan:
            print(f"{name:32} {sid:>7} start={start:.2f} len={length if length is None else round(length, 2)}")
            continue
        try:
            r = process(name, str(sid), start, length, o)
            log[name] = r
            print(f"{name:32} {sid:>7} {r['dur']:6.2f}s ch={r['ch']} in={r['lufs_in']:6.1f} gain={r['gain']:+6.1f} pk={r['peak']:5.1f}")
        except Exception as e:
            print(name, "ERROR", repr(e))
    if not plan:
        log = {k: v for k, v in log.items() if k in names}
        json.dump(list(log.values()), open(logp, "w"), indent=1)
