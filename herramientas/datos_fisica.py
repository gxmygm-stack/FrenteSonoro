r"""Pone los datos de física realista (1.4.8) en data/datos/armas.json y data/datos/vehiculos.json.

	.venv\Scripts\python.exe herramientas\datos_fisica.py            (escribe)
	.venv\Scripts\python.exe herramientas\datos_fisica.py --comprobar (solo dice si falta algo; sale con 1 si falta)

Reglas:
- Idempotente: se puede pasar las veces que se quiera; solo añade o cambia los campos de esta tabla y deja el resto del
  archivo tal cual, byte a byte (no reescribe el JSON entero: inserta o sustituye una línea por campo).
- Hay que pasarlo otra vez después de herramientas\datos_segunda_guerra.py, datos_vietnam.py, datos_polonia.py o
  datos_china.py, que
  reconstruyen las armas y los vehículos nacionales copiando los genéricos.
- Campos de las armas de bala: «velocidad_salida» (m/s), «coef_balistico» (G1, lb/in²) y «penetracion_mm» (acero de
  blindaje a quemarropa). De los proyectiles (cañones, cohetes, bombas): «penetracion_mm».
- Campos de los vehículos de tierra: «masa» (kg) y, en los blindados, «blindaje_zonas» (mm por cara: frontal, lateral,
  trasero y techo; techo 0 = abierto por arriba) e «inclinacion_frontal» (grados de la plancha frontal respecto a la
  vertical: 60 en el T-34 hace que sus 45 mm cuenten como 90 de frente).
Fuentes: velocidades de salida y coeficientes de los cartuchos de servicio (manuales y tablas de los fabricantes);
blindajes de Chamberlain y Doyle, Zaloga y Hunnicutt, redondeados.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "datos"

# arma: (velocidad de salida m/s, coeficiente balístico G1, penetración mm)
BALAS = {
	"fusil": (800, 0.42, 10), "subfusil": (380, 0.14, 3), "ametralladora": (760, 0.42, 10), "precision": (820, 0.50, 11),
	"pistola": (330, 0.13, 2), "ametralladora_vehiculo": (880, 0.62, 22), "canon_caza": (870, 0.62, 20),
	"pistola_silenciada": (290, 0.11, 1), "carabina": (600, 0.17, 4), "escopeta": (400, 0.04, 1), "ametralladora_apoyo": (770, 0.45, 10),
	# Estados Unidos (.30-06 M2, .30 Carbine, .45 ACP, .50 BMG)
	"m1_garand": (853, 0.41, 10), "m1_carbine": (600, 0.17, 4), "thompson": (285, 0.16, 3), "m3_grease_gun": (280, 0.16, 3),
	"bar_m1918": (860, 0.41, 10), "springfield_m1903a4": (853, 0.41, 10), "colt_m1911": (253, 0.16, 2),
	"winchester_m1897": (400, 0.04, 1), "hdm_silenciada": (280, 0.08, 1), "browning_m1919": (853, 0.41, 10),
	"m2_browning_50": (887, 0.67, 25),
	# Reino Unido (.303 Mk VII, 9 mm, .45)
	"lee_enfield_no4": (744, 0.47, 9), "sten_mk2": (365, 0.15, 3), "thompson_uk": (285, 0.16, 3), "bren": (744, 0.47, 9),
	"lee_enfield_t": (744, 0.47, 9), "webley_mk4": (190, 0.12, 1), "de_lisle": (260, 0.16, 2), "welrod": (210, 0.10, 1),
	"vickers": (744, 0.47, 9), "vickers_montada": (820, 0.55, 10), "bren_montada": (744, 0.47, 9),
	# URSS (7,62×54R, 7,62×25 Tokarev, 14,5×114)
	"mosin_nagant": (865, 0.37, 10), "svt_40": (830, 0.37, 10), "ppsh_41": (488, 0.13, 4), "pps_43": (500, 0.13, 4),
	"dp_28": (840, 0.37, 10), "mosin_pu": (865, 0.37, 10), "tokarev_tt33": (420, 0.13, 3), "nagant_bramit": (272, 0.12, 1),
	"ptrd_41": (1012, 0.80, 40), "maxim_1910": (865, 0.37, 10), "dt_montada": (840, 0.37, 10),
	# Alemania (7,92×57 sS, 7,92×33 Kurz, 9×19)
	"kar98k": (760, 0.55, 10), "gewehr_43": (745, 0.55, 10), "mp40": (400, 0.15, 3), "stg44": (685, 0.30, 6),
	"mg42_ligera": (755, 0.55, 10), "kar98k_zf": (760, 0.55, 10), "walther_p38": (365, 0.15, 3), "luger_p08": (350, 0.15, 3),
	"walther_ppk_s": (270, 0.10, 1), "mg42_apoyo": (755, 0.55, 10), "mg34_montada": (755, 0.55, 10),
	"mp38": (400, 0.15, 3), "mg34_ligera": (755, 0.55, 10), "mg34_apoyo": (755, 0.55, 10), "pzb39": (1210, 0.65, 30),
	# Japón (7,7×58, 6,5×50, 8 mm Nambu, 20 mm)
	"arisaka_99": (730, 0.48, 9), "arisaka_44": (710, 0.40, 8), "type_100": (335, 0.12, 2), "type_99_lmg": (715, 0.48, 9),
	"arisaka_97": (760, 0.40, 8), "nambu_14": (290, 0.12, 2), "nambu_silenciada": (270, 0.11, 1), "type_97_at": (790, 1.00, 30),
	"type_92_hmg": (730, 0.48, 9), "type_97_montada": (760, 0.48, 9),
	# Italia (6,5×52, 8×59 Breda, 9 mm Glisenti, 20 mm)
	"carcano_91_38": (755, 0.37, 8), "beretta_mab38": (420, 0.15, 3), "breda_30": (620, 0.35, 7), "carcano_tirador": (715, 0.37, 8),
	"beretta_m1934": (270, 0.10, 1), "solothurn_s18": (900, 1.00, 35), "breda_37": (790, 0.50, 10), "breda_38_montada": (790, 0.50, 10),
	# Vietnam (5,56×45 M193, 7,62×51, 7,62×39, 12,7×108)
	"minigun": (853, 0.40, 10), "ametralladora_puerta": (853, 0.40, 10), "m16a1": (990, 0.24, 7), "xm177": (900, 0.24, 6),
	"m14": (853, 0.40, 10), "m60": (853, 0.40, 10), "m21": (853, 0.45, 10), "m40": (777, 0.50, 10), "m1911a1": (253, 0.16, 2),
	"ithaca_37": (400, 0.04, 1), "m1911_silenciada": (270, 0.12, 1), "m60_puerta": (853, 0.40, 10), "m2_50_vietnam": (887, 0.67, 25),
	"m16a1_arvn": (990, 0.24, 7), "m2_carbine": (600, 0.17, 4), "garand_arvn": (853, 0.41, 10), "bar_arvn": (860, 0.41, 10),
	"thompson_arvn": (285, 0.16, 3), "m1911_arvn": (253, 0.16, 2), "springfield_arvn": (853, 0.41, 10), "m60_arvn_puerta": (853, 0.40, 10),
	"ak47": (715, 0.30, 7), "sks": (735, 0.30, 7), "k50m": (500, 0.13, 4), "rpd": (735, 0.30, 7), "mosin_pu_vn": (865, 0.37, 10),
	"tt33_vn": (420, 0.13, 3), "dshk": (850, 0.70, 22), "makarov_silenciada": (290, 0.11, 1), "tipo56": (715, 0.30, 7),
	"sks_vc": (735, 0.30, 7), "mosin_m44": (820, 0.37, 10), "mat49": (390, 0.15, 3), "rpd_vc": (735, 0.30, 7),
	"mosin_pu_vc": (865, 0.37, 10), "tt33_vc": (420, 0.13, 3), "dshk_vc": (850, 0.70, 22),
	"mas36": (823, 0.46, 10), "mat49_fr": (390, 0.15, 3), "fm_24_29": (820, 0.46, 10), "mas36_lg": (600, 0.17, 4),
	"mas36_tirador": (823, 0.46, 10), "mac50": (350, 0.15, 3), "browning_fr": (853, 0.41, 10), "browning_50_fr": (887, 0.67, 25),
	"l1a1_slr": (823, 0.40, 10), "owen": (380, 0.15, 3), "m16_aus": (990, 0.24, 7), "m60_aus": (853, 0.40, 10),
	"l42_aus": (838, 0.45, 10), "browning_hp": (350, 0.15, 3), "m60_aus_puerta": (853, 0.40, 10),
	# Polonia 1939 (7,92×57, 9×19, 7,92×107 DS del Ur)
	"kb_wz29": (845, 0.55, 10), "kbk_wz98": (820, 0.55, 10), "mors_wz39": (400, 0.15, 3), "rkm_wz28": (853, 0.55, 10),
	"kb_wz29_tirador": (845, 0.55, 10), "vis_wz35": (350, 0.15, 3), "ur_wz35": (1275, 0.55, 33), "ckm_wz30": (845, 0.55, 10),
	"ckm_wz30_montada": (845, 0.55, 10), "hotchkiss_wz25": (750, 0.50, 9), "fusil_boys": (990, 0.55, 23), "mosin_m44_pl": (820, 0.37, 10),
	# China (7,92×57 de punta redonda del Hanyang, 7,63×25 Mauser, 7,92 y .30-06 de la ayuda)
	"hanyang_88": (620, 0.35, 8), "tipo24_zhongzheng": (760, 0.55, 10), "tipo24_tirador": (760, 0.55, 10), "c96_rafaga": (425, 0.14, 3),
	"c96_pistola": (425, 0.14, 3), "thompson_shanxi": (285, 0.16, 3), "zb26": (762, 0.55, 10), "maxim_tipo24": (760, 0.55, 10),
	"m1917_enfield_cn": (853, 0.41, 10), "m1917_tirador_cn": (853, 0.41, 10),
}

# Penetración (mm de acero vertical a 100 m) de cañones, cohetes y explosivos que dan de lleno en un vehículo.
PROYECTILES = {
	"antitanque": 100, "bazooka": 90, "piat": 100, "panzerschreck": 200, "panzerfaust": 200, "m72_law": 280, "m72_arvn": 280,
	"m72_aus": 280, "rpg7": 260, "rpg2": 150, "rpg2_vc": 150, "bazooka_fr": 270,
	"canon_tanque": 100, "canon_naval": 150, "canon_37": 65, "canon_47": 70, "canon_57": 35, "canon_6_libras": 110,
	"canon_75": 100, "canon_76": 125, "canon_75_largo": 135, "canon_85": 130, "canon_88": 160, "canon_90": 160,
	"canon_122": 175, "canon_100": 185, "canon_20mm": 25, "canon_antiaereo": 55, "canon_antiaereo_doble": 55, "canon_flak_88": 160,
	"cohetes_aire": 80, "lanzagranadas": 50, "lanzagranadas_torreta": 15, "m79": 15, "m75_torreta": 15, "m79_arvn": 15, "m79_aus": 15,
	"obus_artilleria": 60, "cohetes_salva": 60, "bombas": 200, "bomba_caza": 150, "bombas_picado": 200, "napalm": 10,
}

# vehículo: (masa kg, (frontal, lateral, trasero, techo) mm o None si no lleva blindaje, inclinación frontal en grados)
VEHICULOS = {
	"camion_suministro": (5000, None, 0), "jeep": (1100, None, 0), "blindado": (9000, (13, 8, 8, 0), 25),
	"tanque": (30000, (76, 45, 40, 20), 45), "tanque_pesado": (55000, (110, 80, 60, 25), 30), "lanzacohetes_movil": (6000, None, 0),
	"willys_mb": (1100, None, 0), "m3_semioruga": (9100, (13, 6, 6, 0), 20), "m4_sherman": (30300, (51, 38, 38, 19), 56),
	"m4_sherman_76": (33600, (64, 38, 38, 19), 47), "m26_pershing": (41900, (102, 76, 51, 22), 46),
	"m10_wolverine": (29600, (38, 19, 19, 0), 55), "universal_carrier": (3800, (10, 7, 7, 0), 10),
	"cromwell": (27900, (64, 32, 32, 14), 0), "sherman_firefly": (34750, (51, 38, 38, 19), 56), "crusader": (19700, (40, 28, 28, 10), 30),
	"matilda_ii": (26900, (78, 65, 55, 20), 25), "churchill": (39600, (102, 76, 50, 16), 0),
	"gaz_67": (1320, None, 0), "zis_5": (4500, None, 0), "t34_76": (26500, (45, 45, 40, 20), 60), "t34_85": (32000, (45, 45, 45, 20), 60),
	"kv1": (45000, (75, 75, 60, 30), 25), "is2": (46000, (120, 90, 60, 30), 60), "su76": (10600, (30, 15, 15, 0), 30),
	"katiusha": (7000, None, 0), "kubelwagen": (725, None, 0), "sdkfz_251": (7800, (14, 8, 8, 0), 30),
	"panzer_iii": (23000, (50, 30, 50, 12), 10), "panzer_iv": (25000, (80, 30, 20, 10), 10), "panther": (44800, (80, 40, 40, 16), 55),
	"stug_iii": (23900, (80, 30, 30, 10), 10), "tiger_i": (57000, (100, 80, 80, 25), 10), "king_tiger": (69800, (150, 80, 80, 40), 50),
	"kurogane": (1100, None, 0), "type1_hoha": (7000, (8, 6, 6, 0), 20), "type97_chiha": (15000, (25, 25, 20, 10), 10),
	"type97_shinhoto": (15800, (25, 25, 20, 10), 10), "type95_hago": (7400, (12, 12, 10, 9), 10),
	"fiat_508": (1000, None, 0), "ab41": (7400, (9, 9, 9, 6), 20), "m13_40": (14000, (30, 25, 25, 15), 10),
	"m151": (1100, None, 0), "m113": (12300, (14, 12, 10, 10), 45), "m48_patton": (47200, (110, 76, 25, 25), 60),
	"m551_sheridan": (15800, (25, 16, 16, 10), 50), "m151_arvn": (1100, None, 0), "m113_arvn": (12300, (14, 12, 10, 10), 45),
	"m41_walker": (23500, (32, 25, 19, 13), 60), "m48_arvn": (47200, (110, 76, 25, 25), 60), "gaz69": (1525, None, 0),
	"btr152": (8950, (13, 9, 9, 0), 35), "t55": (36000, (100, 80, 45, 30), 60), "pt76": (14600, (14, 13, 7, 7), 55),
	"jeep_fr": (1100, None, 0), "m3_fr": (9100, (13, 6, 6, 0), 20), "m24_chaffee": (18400, (25, 19, 19, 13), 60),
	"land_rover": (1300, None, 0), "m113_aus": (12300, (14, 12, 10, 10), 45), "centurion": (51800, (76, 51, 38, 30), 57),
	"7tp": (9900, (17, 13, 10, 8), 20), "tks": (2600, (10, 8, 8, 3), 20), "polski_fiat_508": (1000, None, 0),
	"sherman_v_pl": (30300, (51, 38, 38, 19), 56), "panzer_ii": (8900, (15, 15, 15, 10), 20), "panzer_38t": (9700, (25, 15, 15, 10), 15),
	"sdkfz_231": (8300, (15, 8, 8, 5), 35), "kfz1_stoewer": (1800, None, 0),
	"cv35_cn": (3200, (14, 9, 9, 6), 20), "vickers_6t": (7300, (13, 13, 13, 5), 10), "t26_cn": (9400, (15, 15, 15, 6), 10),
	"m3a3_stuart_cn": (14700, (38, 25, 25, 13), 48), "m4a4_sherman_cn": (31600, (51, 38, 38, 19), 56),
}


def _poner(texto: str, clave: str, campo: str, valor) -> tuple[str, bool]:
	"""Pone «campo»: valor dentro de la entrada de primer nivel «clave» (una línea, justo tras la apertura). Si ya está,
	cambia solo su valor si es distinto. Devuelve (texto, cambiado)."""
	m = re.search(r'\n "' + re.escape(clave) + r'": \{\n', texto)
	if m is None:
		return texto, False
	ini = m.end()
	fin_m = re.search(r'\n \}', texto[ini:])
	fin = ini + (fin_m.start() if fin_m else len(texto) - ini)
	bloque = texto[ini:fin]
	linea = f'  "{campo}": {json.dumps(valor, ensure_ascii=False)},'
	ya = re.search(r'(^|\n)  "' + re.escape(campo) + r'": ', bloque)
	if ya is not None:
		# El valor puede ocupar varias líneas (otras herramientas escriben los diccionarios sangrados): se lee como JSON.
		v_ini = ya.end()
		valor_viejo, v_fin = json.JSONDecoder().raw_decode(bloque, v_ini)
		if valor_viejo == valor:
			return texto, False
		bloque = bloque[:v_ini] + json.dumps(valor, ensure_ascii=False) + bloque[v_fin:]
		return texto[:ini] + bloque + texto[fin:], True
	return texto[:ini] + linea + "\n" + texto[ini:], True


def _aplicar(ruta: Path, cambios: dict[str, dict]) -> tuple[str, int, list]:
	texto = ruta.read_bytes().decode("utf-8").replace("\r\n", "\n")
	datos = json.loads(texto)
	n = 0
	faltan = []
	for clave, campos in cambios.items():
		if clave not in datos:
			faltan.append(clave)
			continue
		for campo, valor in campos.items():
			texto, c = _poner(texto, clave, campo, valor)
			n += int(c)
	nuevo = json.loads(texto)                                  # sigue siendo JSON válido...
	for clave, campos in cambios.items():
		if clave in nuevo:
			for campo, valor in campos.items():
				assert nuevo[clave].get(campo) == valor, (ruta.name, clave, campo)
	for clave in datos:                                        # ...y no se ha perdido nada
		assert clave in nuevo
		for campo in datos[clave] if isinstance(datos[clave], dict) else ():
			if campo not in cambios.get(clave, {}):
				assert nuevo[clave][campo] == datos[clave][campo], (ruta.name, clave, campo)
	return texto, n, faltan


def cambios_armas() -> dict:
	out = {k: {"velocidad_salida": v, "coef_balistico": cb, "penetracion_mm": p} for k, (v, cb, p) in BALAS.items()}
	for k, p in PROYECTILES.items():
		out.setdefault(k, {})["penetracion_mm"] = p
	return out


def cambios_vehiculos() -> dict:
	out = {}
	for k, (masa, zonas, incl) in VEHICULOS.items():
		c = {"masa": masa}
		if zonas is not None:
			c["blindaje_zonas"] = {"frontal": zonas[0], "lateral": zonas[1], "trasero": zonas[2], "techo": zonas[3]}
			c["inclinacion_frontal"] = incl
		out[k] = c
	return out


def main() -> int:
	comprobar = "--comprobar" in sys.argv
	total = 0
	for nombre, cambios in (("armas.json", cambios_armas()), ("vehiculos.json", cambios_vehiculos())):
		ruta = DATOS / nombre
		texto, n, faltan = _aplicar(ruta, cambios)
		total += n
		if faltan:
			print(f"{nombre}: no existen {', '.join(faltan)}")
		if n and not comprobar:
			ruta.write_bytes(texto.encode("utf-8"))          # con fin de línea LF, como en el repositorio
		print(f"{nombre}: {n} campos {'por poner' if comprobar else 'puestos o cambiados'}")
	return 1 if comprobar and total else 0


if __name__ == "__main__":
	sys.exit(main())
