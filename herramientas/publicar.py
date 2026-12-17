r"""Publica la versión compilada en el servidor del autor (y deja lista la release de GitHub).

	.venv\Scripts\python.exe herramientas\publicar.py            (o publicar.bat)

1. Comprueba que existen dist\FrenteSonoro-<versión>.zip y dist\version.json, y que la firma y el SHA-256 son buenos.
2. Copia los dos archivos a la carpeta escrita en publicar_destino.txt (la carpeta web\FrenteSonoro del Synology, que se
   publica en https://xebolax.synology.me/FrenteSonoro/). El juego busca allí version.json; el ZIP se descarga de la
   misma carpeta.
3. Copia también los parches que lleve el manifiesto (herramientas\crear_parche.py), comprobando su SHA-256.
4. Quita de esa carpeta los ZIP de versiones anteriores y los parches que ya no vayan a la versión publicada.
Para GitHub: sube a una release el ZIP, version.json y los parches; el juego los busca en releases/latest/download/.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from juego import URL_SERVIDOR, VERSION  # noqa: E402


def main() -> int:
	dist = RAIZ / "dist"
	zipr = dist / f"FrenteSonoro-{VERSION}.zip"
	manifiesto = dist / "version.json"
	if not zipr.exists() or not manifiesto.exists():
		print("No hay versión compilada: ejecuta primero compilar.bat")
		return 1
	datos = json.loads(manifiesto.read_text(encoding="utf-8"))
	if datos.get("version") != VERSION or datos.get("file") != zipr.name:
		print(f"version.json no corresponde a la versión {VERSION}: vuelve a compilar.")
		return 1
	if "firma_ed25519" not in datos:
		print("version.json no está firmado (falta la clave de firma): las instalaciones lo rechazarían.")
		return 1
	from juego.servicios import actualizador as act
	r = subprocess.run([sys.executable, str(RAIZ / "herramientas" / "firmar_version.py"), "verificar", str(manifiesto),
						"--publica", act.CLAVES_PUBLICAS_ED25519[0]], cwd=RAIZ)
	if r.returncode != 0:
		print("La firma o el ZIP no son correctos: no se publica.")
		return 1
	destino_txt = RAIZ / "publicar_destino.txt"
	destino = Path(destino_txt.read_text(encoding="utf-8").strip()) if destino_txt.exists() else None
	if destino is None or not destino.parent.exists():
		print("No hay carpeta de publicación (publicar_destino.txt). Sube a mano los dos archivos de dist.")
		return 1
	destino.mkdir(parents=True, exist_ok=True)
	import hashlib
	parches = [p.get("file") for p in datos.get("parches") or []]
	for p in datos.get("parches") or []:
		ruta = dist / str(p.get("file"))
		if not ruta.exists() or hashlib.sha256(ruta.read_bytes()).hexdigest() != p.get("sha256") or ruta.stat().st_size != p.get("size"):
			print(f"El parche {p.get('file')} falta o no coincide con version.json: no se publica.")
			return 1
	for nombre in parches:
		shutil.copy2(dist / nombre, destino / nombre)
	shutil.copy2(zipr, destino / zipr.name)
	tmp = destino / "version.json.tmp"
	shutil.copy2(manifiesto, tmp)
	tmp.replace(destino / "version.json")            # el manifiesto se cambia el último: nunca apunta a un ZIP que no está
	for viejo in destino.glob("FrenteSonoro-*.zip"):
		if viejo.name != zipr.name and viejo.name not in parches:
			viejo.unlink()
			print(f"Quitado {viejo.name}")
	print(f"Publicada la versión {VERSION} en {destino}")
	print(f"El juego la encontrará en {URL_SERVIDOR} cuando Synology Drive termine de sincronizar.")
	return 0


if __name__ == "__main__":
	sys.exit(main())
