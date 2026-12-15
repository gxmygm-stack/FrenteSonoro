"""1.4.11 (issue 17, «el piloto automático nunca aterriza»): con el asistente de vuelo y la baliza en una pista, el avión
llega, toma tierra en la pista y se para. Dos casos fijos del banco herramientas/banco_aterrizaje.py (que prueba 80)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "herramientas"))


@pytest.mark.parametrize("mapa,caso", [("valle_del_trigo", 0), ("h_pearl_harbor", 2)])
def test_el_asistente_aterriza_solo(mapa, caso):
	import banco_aterrizaje
	import resolver_tutoriales as rt
	r = rt.Robot()
	d = banco_aterrizaje._caso(r, mapa, caso, False)
	assert d["res"] == "aterriza", d
