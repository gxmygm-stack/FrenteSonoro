r"""Apellidos de los soldados de cada ejército (1.4.10, foro: miguelo).

Uso: .venv\Scripts\python.exe herramientas\datos_apellidos.py

Hasta la 1.4.9 los bots se llamaban «Soldado Díaz» o «Sargento Lozano» en todos los ejércitos menos los polacos y los
chinos, que ya traían «nombres_bot» (datos_polonia.py y datos_china.py). Esta herramienta pone en data/datos/naciones.json
«nombres_bot» a los demás ejércitos: apellidos frecuentes de cada país en la época. Los rangos («rangos_bot») no se
tocan: siguen siendo los genéricos, dichos en el idioma del juego. Los apellidos van sin tildes ni signos que el
lector de pantalla pueda leer mal (Sato, no Satō; Nguyen, no Nguyễn).

Como las otras herramientas de datos, toca SOLO esa clave de cada ejército y copia el resto del archivo tal cual; es
idempotente. datos_segunda_guerra.py reescribe naciones.json entero: si se vuelve a ejecutar, hay que ejecutar esta
detrás (y también datos_polonia.py y datos_china.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
from datos_china import _empalmar_objeto, _escribir, _leer, _miembros  # noqa: E402

EEUU = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Wilson", "Anderson", "Taylor", "Thomas", "Moore", "Martin",
		"Jackson", "Thompson", "White", "Harris", "Clark", "Lewis", "Robinson", "Walker", "Young", "Allen", "King", "Wright", "Scott", "Hill",
		"Green", "Adams", "Baker", "Nelson", "Carter", "Mitchell", "Roberts", "Turner", "Campbell", "Parker", "Murphy", "Sullivan", "Kowalski",
		"Russo", "Schultz", "Gonzalez", "O'Brien"]
REINO_UNIDO = ["Smith", "Jones", "Williams", "Taylor", "Brown", "Davies", "Evans", "Wilson", "Thomas", "Johnson", "Roberts", "Robinson",
			   "Thompson", "Wright", "Walker", "White", "Edwards", "Hughes", "Green", "Hall", "Wood", "Harris", "Lewis", "Jackson", "Clarke",
			   "Turner", "Hill", "Cooper", "Morris", "Ward", "Moore", "King", "Watson", "Baker", "Harrison", "Morgan", "MacDonald", "Campbell",
			   "Stewart", "Murray", "Kelly", "Price"]
AUSTRALIA = ["Smith", "Jones", "Williams", "Brown", "Wilson", "Taylor", "Johnson", "White", "Martin", "Anderson", "Thompson", "Kelly",
			 "Ryan", "O'Brien", "Murphy", "Walsh", "Campbell", "Stewart", "Robertson", "Mitchell", "King", "Clarke", "Harris", "Walker",
			 "Hall", "Young", "Wright", "Scott", "Green", "Baker", "Hughes", "Cooper", "Evans", "McDonald", "Morrison", "Fraser"]
URSS = ["Ivanov", "Smirnov", "Kuznetsov", "Popov", "Vasiliev", "Petrov", "Sokolov", "Mijailov", "Novikov", "Fiodorov", "Morozov",
		"Volkov", "Alexeiev", "Lebedev", "Semionov", "Yegorov", "Pavlov", "Kozlov", "Stepanov", "Nikolaiev", "Orlov", "Andreiev", "Makarov",
		"Nikitin", "Zajarov", "Zaitsev", "Soloviov", "Borisov", "Yakovlev", "Grigoriev", "Romanov", "Vorobiov", "Sergueiev", "Frolov",
		"Dmitriev", "Koroliov", "Gusev", "Kiseliov", "Shevchenko", "Bondarenko", "Kovalenko", "Abdulayev"]
ALEMANIA = ["Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker", "Schulz", "Hoffmann", "Schäfer", "Koch",
			"Bauer", "Richter", "Klein", "Wolf", "Schröder", "Neumann", "Schwarz", "Zimmermann", "Braun", "Krüger", "Hartmann", "Lange",
			"Schmitt", "Werner", "Krause", "Meier", "Lehmann", "Schmid", "Schulze", "Maier", "Köhler", "Herrmann", "König", "Walter", "Mayer",
			"Huber", "Kaiser", "Fuchs", "Peters", "Lang"]
JAPON = ["Sato", "Suzuki", "Takahashi", "Tanaka", "Watanabe", "Ito", "Yamamoto", "Nakamura", "Kobayashi", "Kato", "Yoshida", "Yamada",
		 "Sasaki", "Yamaguchi", "Matsumoto", "Inoue", "Kimura", "Hayashi", "Shimizu", "Yamazaki", "Mori", "Abe", "Ikeda", "Hashimoto",
		 "Yamashita", "Ishikawa", "Nakajima", "Maeda", "Fujita", "Ogawa", "Goto", "Okada", "Hasegawa", "Murakami", "Kondo", "Ishii", "Saito",
		 "Sakamoto", "Endo", "Aoki"]
ITALIA = ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino", "Greco", "Bruno", "Gallo", "Conti",
		  "De Luca", "Mancini", "Costa", "Giordano", "Rizzo", "Lombardi", "Moretti", "Barbieri", "Fontana", "Santoro", "Mariani", "Rinaldi",
		  "Caruso", "Ferrara", "Galli", "Martini", "Leone", "Longo", "Gentile", "Martinelli", "Vitale", "Lombardo", "Serra", "Coppola",
		  "De Santis", "D'Angelo", "Marchetti"]
VIETNAM = ["Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh", "Phan", "Vu", "Vo", "Dang", "Bui", "Do", "Ho", "Ngo", "Duong", "Ly", "Dinh",
		   "Truong", "Mai", "Lam", "Cao", "Ha", "Trinh", "Luong", "Doan", "Ta", "Thai", "Quach", "Chau", "Tong", "Kieu", "Van", "Lu", "Hua"]
FRANCIA = ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard", "Petit", "Durand", "Leroy", "Moreau", "Simon", "Laurent",
		   "Lefebvre", "Michel", "Garcia", "David", "Bertrand", "Roux", "Vincent", "Fournier", "Morel", "Girard", "Andre", "Mercier", "Dupont",
		   "Lambert", "Bonnet", "Francois", "Legrand", "Garnier", "Faure", "Rousseau", "Blanc", "Guerin", "Muller", "Henry", "Roussel",
		   "Nicolas", "Schmitt", "Kowalczyk"]

NORUEGA = ["Hansen", "Johansen", "Olsen", "Larsen", "Andersen", "Pedersen", "Nilsen", "Kristiansen", "Jensen", "Karlsen", "Johnsen",
		   "Pettersen", "Eriksen", "Berg", "Haugen", "Hagen", "Johannessen", "Andreassen", "Jacobsen", "Dahl", "Jorgensen", "Halvorsen",
		   "Henriksen", "Lund", "Sorensen", "Moen", "Gundersen", "Iversen", "Strand", "Solberg", "Svendsen", "Eide", "Knutsen", "Martinsen",
		   "Paulsen", "Bakken", "Mathisen", "Lie", "Amundsen"]
FILIPINAS = ["Santos", "Reyes", "Cruz", "Bautista", "Ocampo", "Garcia", "Mendoza", "Torres", "Tomas", "Andrada", "Castillo", "Flores",
			 "Villanueva", "Ramos", "Castro", "Rivera", "Aquino", "Navarro", "Salazar", "Mercado", "Dizon", "Manalo", "Gonzales", "Lopez",
			 "Del Rosario", "Soriano", "Pascual", "Domingo", "Aguilar", "Fernandez", "Agustin", "Valdez", "Macaraeg", "Tolentino", "Smith",
			 "Miller", "Davis", "Wilson"]
COREA = ["Kim", "Lee", "Park", "Choi", "Jung", "Kang", "Cho", "Yoon", "Jang", "Lim", "Han", "Oh", "Seo", "Shin", "Kwon", "Hwang", "Ahn",
		 "Song", "Yoo", "Hong", "Jeon", "Ko", "Moon", "Yang", "Son", "Bae", "Baek", "Heo", "Nam", "Shim", "Noh", "Ha", "Kwak", "Sung", "Cha",
		 "Joo", "Woo", "Koo", "Min", "Ryu"]
FINLANDIA = ["Korhonen", "Virtanen", "Mäkinen", "Nieminen", "Mäkelä", "Hämäläinen", "Laine", "Heikkinen", "Koskinen", "Järvinen",
			 "Lehtonen", "Lehtinen", "Saarinen", "Salminen", "Heinonen", "Niemi", "Heikkilä", "Kinnunen", "Salonen", "Turunen", "Salo",
			 "Laitinen", "Tuominen", "Rantanen", "Karjalainen", "Jokinen", "Mattila", "Savolainen", "Lahtinen", "Ahonen", "Hyvönen",
			 "Leinonen", "Hiltunen", "Kettunen", "Miettinen", "Aaltonen", "Lindqvist", "Lindholm"]
BELGICA = ["Peeters", "Janssens", "Maes", "Jacobs", "Mertens", "Willems", "Claes", "Goossens", "Wouters", "De Smet", "Dubois", "Lambert",
		   "Dupont", "Martin", "Simon", "Leclercq", "Laurent", "Lemaire", "Hermans", "Michiels", "Vermeulen", "Van Damme", "Pauwels",
		   "Dumont", "Renard", "Lejeune", "Gilson", "Collard", "Hendrickx", "Verhoeven", "De Backer", "Van den Broeck", "Leroy", "Cools"]
YUGOSLAVIA = ["Popovic", "Markovic", "Jovanovic", "Petrovic", "Nikolic", "Horvat", "Kovacevic", "Babic", "Ilic", "Djordjevic",
			  "Stojanovic", "Pavlovic", "Kovac", "Knezevic", "Maric", "Saric", "Tomic", "Peric", "Hodzic", "Begovic", "Kos", "Novak",
			  "Krajnc", "Vidovic", "Lukic", "Milosevic", "Radovanovic", "Simic", "Bozic", "Jankovic", "Vukovic", "Kralj", "Zupan", "Mesic"]


def _de_herramienta(modulo: str, lista: str) -> list[str]:
	return list(getattr(__import__(modulo), lista))


APELLIDOS = {"eeuu": EEUU, "usmc": EEUU, "eeuu_vietnam": EEUU, "reino_unido": REINO_UNIDO, "australia_vietnam": AUSTRALIA, "urss": URSS,
			 "alemania": ALEMANIA, "alemania_1939": ALEMANIA, "japon": JAPON, "japon_1937": JAPON, "italia": ITALIA, "vietnam_sur": VIETNAM,
			 "vietnam_norte": VIETNAM, "viet_cong": VIETNAM, "francia_indochina": FRANCIA,
			 "usmc_vietnam": EEUU}


def mods() -> dict:
	"""Los ejércitos de los mods de serie (data/mods/<mod>/datos/naciones.json). Los del archipiélago de ceniza son de un
	mundo inventado y se quedan con los apellidos de siempre."""
	chinos, polacos = _de_herramienta("datos_china", "APELLIDOS_CHINOS"), _de_herramienta("datos_polonia", "APELLIDOS_POLACOS")
	return {
		"comandos": {"comandos_britanicos": REINO_UNIDO, "resistencia_noruega": NORUEGA, "guarnicion_alemana": ALEMANIA},
		"filipinas": {"usaffe": FILIPINAS, "guerrilla_filipina": FILIPINAS},
		"gran_guerra": {"gg_francia": FRANCIA, "gg_alemania": ALEMANIA, "gg_imperio_britanico": REINO_UNIDO, "gg_eeuu": EEUU},
		"guerra_de_corea": {"eeuu_corea": EEUU, "corea_sur": COREA, "corea_norte": COREA, "china_corea": chinos},
		"guerra_de_invierno": {"finlandia": FINLANDIA, "urss_1939": URSS},
		"paracaidistas": {"paracaidistas_alemanes": ALEMANIA, "paracaidistas_alemanes_1941": ALEMANIA, "paracaidistas_britanicos": REINO_UNIDO,
						  "paracaidistas_eeuu": EEUU, "belgica_1940": BELGICA},
		"resistencia": {"res_francia": FRANCIA, "res_partisanos": YUGOSLAVIA, "res_armia_krajowa": polacos, "res_noruega": NORUEGA,
						"res_ocupacion": ALEMANIA},
	}


def poner(ruta: Path, apellidos: dict) -> None:
	t, crlf = _leer(ruta)
	raiz = t.index("{")
	miembros, _ = _miembros(t, raiz)
	hechos = 0
	for clave, _k, ini, _fin in sorted(miembros, key=lambda m: -m[2]):
		if clave in apellidos and t[ini] == "{":
			nuevo = _empalmar_objeto(t, ini, {"nombres_bot": apellidos[clave]}, en_linea=True)
			hechos += nuevo != t
			t = nuevo
	falta = sorted(set(apellidos) - {m[0] for m in miembros})
	if falta:
		print(f"{ruta.relative_to(RAIZ)}: no están", ", ".join(falta))
	print(f"{ruta.relative_to(RAIZ)}: {'cambiado' if _escribir(ruta, t, crlf) else 'sin cambios'} ({hechos} ejércitos)")


def main() -> int:
	poner(RAIZ / "data" / "datos" / "naciones.json", APELLIDOS)
	for mod, ap in mods().items():
		poner(RAIZ / "data" / "mods" / mod / "datos" / "naciones.json", ap)
	return 0


if __name__ == "__main__":
	sys.exit(main())
