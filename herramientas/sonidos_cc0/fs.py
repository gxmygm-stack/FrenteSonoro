"""Freesound helper: search CC0 sounds, fetch+verify licence, download HQ preview.
Each download goes into its own new empty folder DLROOT/<id>/<id>.mp3.
Usage:
  fs2.py DLROOT search "query;query" [maxdur] [n]
  fs2.py DLROOT get ID [ID...]
"""
import sys, re, json, time, html, os, urllib.request, urllib.parse

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
BASE = os.path.dirname(os.path.abspath(__file__))
META = os.path.join(BASE, "meta")              # licencia comprobada, título, autor y página de cada grabación
os.makedirs(META, exist_ok=True)


def fetch(url, binary=False):
    import urllib.error
    for k in range(7):
        time.sleep(0.6)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                final = r.geturl()
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 6:
                raise
            time.sleep(15 * (k + 1))            # Freesound pide ir más despacio: esperar y repetir
    return (data if binary else data.decode("utf-8", "replace")), final


def search(q, maxdur=None, n=10, page=1):
    f = 'license:"Creative Commons 0"'
    if "|" in q:
        q, user = q.split("|", 1)
        f += ' username:"%s"' % user
    if maxdur:
        f += " duration:[0 TO %s]" % maxdur
    url = "https://freesound.org/search/?" + urllib.parse.urlencode(
        {"q": q, "f": f, "s": "Downloads (most first)", "page": page})
    t, _ = fetch(url)
    out = []
    for m in re.finditer(r'class="bw-player"(.*?)tabindex', t, re.S):
        b = m.group(1)
        g = lambda k: (re.search(k + r'="([^"]*)"', b) or [None, ""])[1]
        out.append((g("data-sound-id"), html.unescape(g("data-username")), float(g("data-duration") or 0),
                    g("data-num-downloads"), html.unescape(g("data-title"))))
    for sid, u, d, nd, ti in out[:n]:
        print(f"{sid:>7} {d:7.2f}s dl={nd:>6} {u[:18]:18} {ti[:80]}")


def get(dlroot, sid):
    mp = os.path.join(META, sid + ".json")
    if os.path.exists(mp):
        m = json.load(open(mp, encoding="utf8"))
        print("cached", sid, m["licence"], m["title"])
        d = os.path.join(dlroot, sid)
        if m.get("ok") and m.get("hq") and not os.path.exists(os.path.join(d, sid + ".mp3")):
            os.makedirs(d, exist_ok=True)       # licencia ya comprobada: solo falta la vista previa en esta carpeta
            data, _ = fetch(m["hq"], binary=True)
            open(os.path.join(d, sid + ".mp3"), "wb").write(data)
        return
    t, final = fetch("https://freesound.org/s/%s/" % sid)
    lic = re.search(r'title="Go to the full license text" href="([^"]+)"[^>]*>([^<]+)</a>', t)
    title = html.unescape(re.search(r'<meta property="og:title" content="([^"]*)"', t).group(1))
    hq = re.search(r'data-static-file-url="([^"]+-hq\.mp3)"', t)
    desc = re.search(r'<div id="soundDescriptionSection"[^>]*>(.*?)</div>', t, re.S)
    tags = re.findall(r'href="/browse/tags/([^/"]+)/', t)
    licname = lic.group(2).strip() if lic else "?"
    licurl = lic.group(1) if lic else "?"
    ok = licname == "Creative Commons 0" and "publicdomain/zero/1.0" in licurl
    user = re.search(r"/people/([^/]+)/sounds/", final)
    m = {"id": sid, "page": final, "title": title, "user": urllib.parse.unquote(user.group(1)) if user else "?",
         "licence": licname, "licence_url": licurl, "ok": ok, "hq": hq.group(1) if hq else None,
         "desc": re.sub(r"<[^>]+>", " ", html.unescape(desc.group(1))).strip()[:400] if desc else "",
         "tags": tags[:15]}
    print(sid, "OK" if ok else "NOT CC0", licname, "|", title, "|", m["user"], "|", " ".join(tags[:10]))
    print("   ", re.sub(r"\s+", " ", m["desc"])[:300])
    if ok and m["hq"]:
        d = os.path.join(dlroot, sid)
        os.makedirs(d, exist_ok=True)
        if os.path.exists(os.path.join(d, sid + ".mp3")):
            json.dump(m, open(mp, "w", encoding="utf8"), ensure_ascii=False, indent=1); return
        data, _ = fetch(m["hq"], binary=True)
        open(os.path.join(d, sid + ".mp3"), "wb").write(data)
        json.dump(m, open(mp, "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    dlroot = sys.argv[1]
    if sys.argv[2] == "search":
        for q in sys.argv[3].split(";"):
            print("==", q)
            try:
                for pg in range(1, (int(sys.argv[6]) if len(sys.argv) > 6 else 1) + 1):
                    search(q.strip(), sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "0" else None,
                           int(sys.argv[5]) if len(sys.argv) > 5 else 10, pg)
            except Exception as e:
                print("ERROR", e)
    else:
        for s in sys.argv[3:]:
            try:
                get(dlroot, s)
            except Exception as e:
                print(s, "ERROR", e)
