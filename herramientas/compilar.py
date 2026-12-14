r"""Compila Frente Sonoro en una carpeta portable y un ZIP listo para publicar.

Uso (o compilar.bat):
	.venv\Scripts\python.exe herramientas\compilar.py [--sin-pruebas]

Pasos:
1. Pasa las pruebas (salvo --sin-pruebas).
2. cx_Freeze crea dist\FrenteSonoro con los tres ejecutables.
3. Copia data sin lo personal (config, logs, temp, partidas, mapas y misiones del jugador).
4. Protege (cifra y firma) todos los JSON de data: no se pueden cambiar con un editor de texto; el editor del juego sí
   los abre. Comprueba que todos se pueden leer.
5. Arranca el servidor compilado unos segundos para comprobar que el programa congelado funciona.
6. Crea dist\FrenteSonoro-<versión>.zip y dist\version.json (con su SHA-256 y tamaño), y lo firma si existe la clave
   privada en herramientas\claves.
"""
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from juego import VERSION  # noqa: E402
from juego.nucleo import cifrado  # noqa: E402

DIST = RAIZ / "dist"
SALIDA = DIST / "FrenteSonoro"
NO_COPIAR = {"config", "logs", "temp", "partidas", "informes_fallo", "servidor", "repeticiones"}   # datos de quien compila
VACIAS = {"mapas_usuario", "misiones_usuario", "config", "logs"}
LEGIBLES: set = set()        # todo va protegido, también los mods de ejemplo (el editor los abre y los muestra)

SUELTOS = ["README.md", "LEEME.txt", "LICENSE", "LICENCIA_CONTENIDOS.txt", "LICENCIAS.md", "LICENSES_en.md", "LICENSES_zh.md", "CHANGELOG.md"]


def paso(texto):
	print(f"\n== {texto}", flush=True)


def ejecutar(orden, **kw):
	print("  >", " ".join(str(o) for o in orden), flush=True)
	r = subprocess.run(orden, cwd=RAIZ, **kw)
	if r.returncode != 0:
		raise SystemExit(f"Ha fallado: {' '.join(str(o) for o in orden)}")


def _quitar_solo_lectura(funcion, ruta, _error):
	"""Una carpeta o un archivo de solo lectura (los deja así alguna descompresión) no se puede borrar en Windows: se
	le quita el atributo y se vuelve a intentar."""
	os.chmod(ruta, stat.S_IWRITE)
	funcion(ruta)


def copiar_data():
	origen = RAIZ / "data"
	destino = SALIDA / "data"
	if destino.exists():
		shutil.rmtree(destino)
	for p in origen.iterdir():
		if p.name in NO_COPIAR or p.name in VACIAS:
			continue
		if p.is_dir():
			shutil.copytree(p, destino / p.name, ignore=shutil.ignore_patterns("__pycache__", "*.tmp", "*.bak"))
		else:
			destino.mkdir(parents=True, exist_ok=True)
			shutil.copy2(p, destino / p.name)
	for v in VACIAS:
		(destino / v).mkdir(parents=True, exist_ok=True)
	for s in SUELTOS:
		if (RAIZ / s).exists():
			shutil.copy2(RAIZ / s, SALIDA / s)


def proteger_json():
	"""Todos los .json de data pasan a .fsd protegidos; no debe quedar ni un .json."""
	n = 0
	for r in list((SALIDA / "data").rglob("*.json")):
		if r.relative_to(SALIDA / "data").parts[0] in LEGIBLES:
			continue
		cifrado.cifrar_archivo(r)
		protegido = r.with_suffix(cifrado.EXT)
		cifrado.leer_json(protegido)            # se puede leer de vuelta
		if not cifrado.esta_cifrado(protegido) or r.exists():
			raise SystemExit(f"Sin proteger: {r}")
		n += 1
	quedan = [r for r in (SALIDA / "data").rglob("*.json") if r.relative_to(SALIDA / "data").parts[0] not in LEGIBLES]

	if quedan:
		raise SystemExit(f"Quedan archivos .json: {quedan[:5]}")
	print(f"  {n} archivos de datos protegidos como .fsd")


def probar_servidor():
	exe = SALIDA / "FrenteSonoroServidor.exe"
	r = subprocess.run([str(exe), "--puerto", "0", "--duracion", "4", "--bots", "2", "--mapas", "campo_instruccion"], cwd=SALIDA,
					   capture_output=True, text=True, timeout=120)
	print("  ", (r.stdout or "").strip()[:300])
	if r.returncode != 0:
		print(r.stderr[-2000:])
		raise SystemExit("El servidor compilado no arranca")


def probar_juego():
	exe = SALIDA / "FrenteSonoro.exe"
	informe = SALIDA / "data" / "logs" / "autoprueba.txt"
	# Dos veces: con la numpy que elige el juego y forzando la de procesadores antiguos, que tiene que arrancar igual.
	# Y una tercera con el sonido binaural calculado por el juego y entregado por SDL (1.4.4).
	for numpy, esperada, salida in (("", "oficial", ""), ("antigua", "antigua", ""), ("", "oficial", "juego")):
		informe.unlink(missing_ok=True)
		entorno = {k: v for k, v in os.environ.items() if k not in ("FRENTESONORO_NUMPY", "FRENTESONORO_SALIDA_3D", "ALSOFT_CONF")}
		if numpy:
			entorno["FRENTESONORO_NUMPY"] = numpy
		if salida:
			entorno["FRENTESONORO_SALIDA_3D"] = salida
		r = subprocess.run([str(exe), "--autoprueba"], cwd=SALIDA, timeout=300, env=entorno)
		texto = informe.read_text(encoding="utf-8") if informe.exists() else "sin informe"
		print("  ", texto.replace(chr(10), "; ")[:400])
		bien = r.returncode == 0 and texto.endswith("OK") and f"numpy={esperada}" in texto and "recursos_faltan=0" in texto
		if salida:
			bien = bien and "salida=juego" in texto and "binaural=True" in texto
		if not bien:
			raise SystemExit(f"El juego compilado no pasa la autoprueba (numpy {esperada}{', salida ' + salida if salida else ''})")
	# Lo que dejan las autopruebas (registro, opciones, y desde la 1.4.8 también las repeticiones de sus partidas) no va
	# en el ZIP: se borra todo lo que la compilación nunca copia y las carpetas del jugador quedan vacías.
	for v in NO_COPIAR | VACIAS:
		shutil.rmtree(SALIDA / "data" / v, ignore_errors=True)
	for v in VACIAS:
		(SALIDA / "data" / v).mkdir(parents=True, exist_ok=True)


def comprobar_retirados():
	"""1.4.9: lo que traía alguna versión publicada y esta ya no tiene que estar en data/datos/retirados.json (el juego
	lo borra al arrancar: la actualización no borra nada), y nada de lo que esta trae puede estar en esa lista."""
	sys.path.insert(0, str(RAIZ / "herramientas"))
	import retirados
	problemas = retirados.comprobar(retirados.recursos_de_carpeta(SALIDA / "data"))
	if problemas:
		raise SystemExit("La lista de recursos retirados no está al día (python herramientas/retirados.py):\n  " + "\n  ".join(problemas[:20]))
	print(f"  {len(retirados.leer_lista())} retirados, al día")


def lista_recursos():
	"""La lista de TODOS los archivos de la versión (1.4.10: el programa, sus bibliotecas y todas las carpetas de
	recursos; en la 1.4.9, seis carpetas) con su tamaño y su huella, en data/datos (que el actualizador de cualquier
	versión refresca). Con ella, la versión instalada sabe si la actualización dejó algo sin copiar y lo completa sola
	(juego/servicios/recursos.py). Va lo último antes de probar: nada puede cambiar en la compilación después."""
	from juego.servicios import recursos
	lista = recursos.generar(SALIDA, VERSION)
	destino = SALIDA / "data" / "datos" / recursos.LISTA
	destino.write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")
	cifrado.cifrar_archivo(destino)
	print(f"  {len(lista['archivos'])} archivos")


def verificar_lista():
	"""1.4.10: después de las pruebas, la compilación tiene que ser exactamente la de la lista (nada cambiado ni de más
	ni de menos en lo que la lista cubre): si no, quien actualice recibiría otra cosa de la que se comprueba."""
	from juego.servicios import recursos
	faltan = recursos.que_falta(SALIDA / "data", VERSION)
	if faltan:
		raise SystemExit("La compilación no coincide con su lista de archivos: " + ", ".join(sorted(faltan)[:10]))
	lista = recursos.esperados(SALIDA / "data")["archivos"]
	sobran = [p.relative_to(SALIDA).as_posix() for p in SALIDA.rglob("*") if p.is_file()]
	sobran = [r for r in sobran if recursos.en_alcance(r) and r not in lista]
	if sobran:
		raise SystemExit("Hay archivos en la compilación que no están en su lista: " + ", ".join(sobran[:10]))
	print(f"  {len(lista)} archivos, todos como en la lista")


def comprobar_limpio():
	"""Ningún archivo personal ni de las pruebas puede ir en el ZIP: si queda alguno, la compilación se para."""
	sucios = [p for v in NO_COPIAR | VACIAS if (SALIDA / "data" / v).is_dir()
			  for p in (SALIDA / "data" / v).rglob("*") if p.is_file()]
	if sucios:
		raise SystemExit("Hay datos personales o de las pruebas en la compilación: " + ", ".join(str(p.relative_to(SALIDA)) for p in sucios[:10]))


def empaquetar():
	nombre = f"FrenteSonoro-{VERSION}.zip"
	zipr = DIST / nombre
	if zipr.exists():
		zipr.unlink()
	with zipfile.ZipFile(zipr, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
		for p in sorted(SALIDA.rglob("*")):
			if p.is_file():
				z.write(p, Path("FrenteSonoro") / p.relative_to(SALIDA))
			elif p.is_dir() and not any(p.iterdir()):
				z.writestr(str(Path("FrenteSonoro") / p.relative_to(SALIDA)) + "/", "")
	sha = hashlib.sha256(zipr.read_bytes()).hexdigest()
	manifiesto = {"app": "FrenteSonoro", "version": VERSION, "file": nombre, "sha256": sha, "size": zipr.stat().st_size, "date": date.today().isoformat()}
	ruta = DIST / "version.json"
	ruta.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=1), encoding="utf-8")
	clave = RAIZ / "herramientas" / "claves" / "firma_ed25519.key"
	if clave.exists():
		novedades = RAIZ / "herramientas" / "novedades.txt"
		orden = [sys.executable, str(RAIZ / "herramientas" / "firmar_version.py"), "firmar", str(ruta), "--clave", str(clave)]
		if novedades.exists():
			orden += ["--novedades", str(novedades)]
		ejecutar(orden)
	else:
		print("  Sin clave privada: version.json queda SIN firmar (las instalaciones lo rechazarán).")
	print(f"  {zipr.name}: {zipr.stat().st_size / 1e6:.1f} MB")


def arreglar_abi3t():
	"""cryptography (la firma de las actualizaciones) es una extensión de ABI estable «abi3t» que carga python3t.dll.
	cx_Freeze copia la python3t.dll de la carpeta de Python, que es la del Python sin GIL y reenvía a python315t.dll
	(no está en el juego: la firma no se podía comprobar). La correcta para el Python normal es la de abi3t-compat,
	que reenvía a python315.dll."""
	compat = Path(sys.base_prefix) / "abi3t-compat" / "python3t.dll"
	if compat.exists():
		shutil.copyfile(compat, SALIDA / "python3t.dll")
		print("  python3t.dll de abi3t-compat (reenvía al Python normal)")


def main():

	if "--sin-pruebas" not in sys.argv:
		paso("Pruebas")
		ejecutar([sys.executable, "-m", "pytest", "pruebas", "-q", "-p", "no:cacheprovider"])
	paso("cx_Freeze")
	if SALIDA.exists():
		shutil.rmtree(SALIDA, onexc=_quitar_solo_lectura)
	ejecutar([sys.executable, "setup_cx.py", "build_exe"])
	arreglar_abi3t()
	paso("numpy para procesadores antiguos")
	ejecutar([sys.executable, str(RAIZ / "herramientas" / "poner_numpy_antiguo.py"), str(SALIDA)])
	paso("Datos")

	copiar_data()
	paso("Proteger los JSON")
	proteger_json()
	paso("Recursos retirados")
	comprobar_retirados()
	paso("Lista de recursos")
	lista_recursos()
	paso("Probar el servidor compilado")
	probar_servidor()
	shutil.rmtree(SALIDA / "data" / "logs", ignore_errors=True)
	paso("Autoprueba del juego compilado")
	probar_juego()
	paso("ZIP y version.json")
	verificar_lista()
	comprobar_limpio()
	empaquetar()
	print(f"\nListo: {SALIDA}")


if __name__ == "__main__":
	main()
