# Ayudas para las recetas: from _comun import *  (ver recetas/LEEME.txt)
R = []
NOTE = {}


def a(name, sid, start, length, **o):
    """Un archivo: name (clave o clave__N), id de Freesound, inicio en s, duración en s (None = hasta el final)."""
    R.append((name, sid, start, length, o))


def auto(clave, sid, idx, **o):
    """Elige solos los golpes más aislados (disparos sueltos): idx = [1, 2, 3] da clave, clave__2, clave__3."""
    names = [clave if i == 1 else f"{clave}__{i}" for i in idx]
    R.append((clave, sid, "auto", names, o))


def multi(clave, sid, cuts, first=1, **o):
    """Varios cortes de la misma grabación: cuts = [(inicio, duración), ...]."""
    for k, (st, ln) in enumerate(cuts):
        i = first + k
        a(clave if i == 1 else f"{clave}__{i}", sid, st, ln, **o)
