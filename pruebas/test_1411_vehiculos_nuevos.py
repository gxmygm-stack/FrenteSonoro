"""1.4.11 (foro, Def-Leppard): la moto BMW R75 con sidecar y las antiaéreas ligeras M45 y MG 42, cada una en su ejército
y solo desde su fecha; y el mapa de la batalla de Inglaterra, más grande."""
import pytest

from juego.mundo import catalogo
from juego.simulacion import datos
from juego.simulacion.simulacion import Simulacion


def _nuevos(mapa_id):
	sim = Simulacion(catalogo.construir(catalogo.ficha(mapa_id)), None, {"tickets": 100}, semilla=3)
	return sorted(v.tipo for v in sim.vehiculos.values() if v.tipo in ("bmw_r75", "m45_quadmount", "flak_mg42"))


def test_los_papeles_nuevos_solo_en_su_ejercito():
	assert datos.vehiculo_nacional("moto", "alemania") == "bmw_r75"
	assert datos.vehiculo_nacional("antiaereo_ligero", "eeuu") == "m45_quadmount"
	assert datos.vehiculo_nacional("antiaereo_ligero", "alemania") == "flak_mg42"
	for n in ("urss", "japon", "alemania_1939", "reino_unido"):
		assert datos.vehiculo_nacional("moto", n) == ""
		assert datos.vehiculo_nacional("antiaereo_ligero", n) == ""


@pytest.mark.parametrize("mapa,esperado", [
	("h_bastogne", ["bmw_r75", "flak_mg42", "m45_quadmount"]),     # diciembre de 1944: los tres
	("h_westerplatte", []),                                          # 1939: nada
])
def test_salen_en_las_bases_y_solo_desde_su_fecha(mapa, esperado):
	assert _nuevos(mapa) == esperado


def test_el_cielo_de_inglaterra_es_mas_grande():
	assert catalogo.ficha("h_inglaterra_1940")["tamano"] >= 2600
