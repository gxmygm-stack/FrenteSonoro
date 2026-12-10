"""Analyze downloaded mp3s: duration, channels, onsets, coarse envelope.
usage: an2.py DLROOT ID [ID...] [--env] [--fine]"""
import sys, os, numpy as np, soundfile as sf


def load(root, sid):
    return sf.read(os.path.join(root, sid, f"{sid}.mp3"), always_2d=True, dtype="float32")


def onsets(m, sr, hop=0.005, thr_db=10, floor_db=-30, mingap=0.05):
    h = int(sr * hop)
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
    return out, db, top


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    root = sys.argv[1]
    env = "--env" in sys.argv
    fine = "--fine" in sys.argv
    for sid in [a for a in sys.argv[2:] if not a.startswith("--")]:
        try:
            x, sr = load(root, sid)
        except Exception as ex:
            print(sid, "ERR", ex); continue
        m = x.mean(axis=1)
        pk = 20 * np.log10(np.abs(m).max() + 1e-9)
        on, db, top = onsets(m, sr)
        # spectral centroid overall
        X = np.abs(np.fft.rfft(m[: sr * 20]))
        f = np.fft.rfftfreq(min(len(m), sr * 20), 1 / sr)
        cen = (X * f).sum() / (X.sum() + 1e-9)
        print(f"{sid}: {len(m)/sr:.2f}s sr={sr} ch={x.shape[1]} peak={pk:.1f}dB rms={20*np.log10(np.sqrt(np.mean(m**2))+1e-9):.1f}dB centroid={cen:.0f}Hz")
        print("  onsets(%d):" % len(on), " ".join(f"{t:.2f}({d:.0f})" for t, d in on[:50]))
        if env:
            dur = len(m) / sr
            stepsec = 0.05 if fine else (0.25 if dur < 30 else 1.0)
            step = max(1, int(stepsec / 0.005))
            print(f"  env/{stepsec}s:", " ".join(f"{db[i:i+step].max()-top:.0f}" for i in range(0, len(db), step))[:1500])
