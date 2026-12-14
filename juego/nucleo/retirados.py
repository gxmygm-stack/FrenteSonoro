"""Archivos de recursos que una versión retiró y que la actualización automática no borra (1.4.9, foro).

El actualizador solo añade o reemplaza archivos en data, nunca borra: así no toca nada del jugador. Pero el banco de
sonidos busca en la carpeta todas las tomas de un sonido («clave__2.ogg», «clave__3.ogg»...), y una toma que se quitó
del juego seguía sonando en quien actualizaba desde la versión anterior. En la 1.4.8 se quitaron tres grabaciones que
eran voces (una toma de la Browning M1919 era el «eh» de un locutor), y en las partidas de quien actualizó desde la
1.4.7 se seguía oyendo el «eh» en vez del disparo (foro, tyrion-lannister y Erlking).

Cada versión que quite un recurso lo apunta aquí, con su ruta dentro de data y la versión que lo retiró. Al arrancar,
antes de cargar los sonidos, se borra lo que siga en disco. Solo se borran estas rutas exactas: nada del jugador.
"""
from __future__ import annotations

from pathlib import Path

from . import registro, rutas

log = registro.log("retirados")

# (ruta dentro de data, versión que la retiró)
RETIRADOS: tuple[tuple[str, str], ...] = (
	("sonidos/packs/real_cc0/disparo_browning__3.ogg", "1.4.8"),          # el «eh» de un locutor
	("sonidos/packs/real_cc0/disparo_ptrd__2.ogg", "1.4.8"),              # su autor diciendo «Lahti L-39» en finlandés
	("mods/resistencia/packs/real_cc0/molotov_estallido_res__2.ogg", "1.4.8"),   # alguien diciendo «molotovin koktaili»
)


def limpiar(data: Path | None = None) -> list[str]:
	"""Borra los recursos retirados que sigan en disco. Devuelve las rutas borradas. Nunca falla: un archivo que no se
	puede borrar (abierto, solo lectura) se deja y se anota en el registro."""
	base = Path(data) if data is not None else rutas.data()
	borrados = []
	for rel, version in RETIRADOS:
		p = base.joinpath(*rel.split("/"))
		try:
			if p.is_file():
				p.unlink()
				borrados.append(rel)
				log.info("Recurso retirado en la %s borrado: %s", version, rel)
		except OSError:
			log.warning("No se pudo borrar el recurso retirado %s", rel, exc_info=True)
	return borrados
