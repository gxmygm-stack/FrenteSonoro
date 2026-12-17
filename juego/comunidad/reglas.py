"""Reglas por servidor (data/datos/reglas.json): se eligen al crear la partida y se anuncian al entrar.

Un conjunto de reglas dice qué vehículos hay, si hay fuego amigo, tickets y reaparición, qué ayudas puede usar cada
jugador (fijación de blanco, giro instantáneo, aviso de te apuntan y de te han visto, mapa visual), si es «todos a
ciegas», si hay chat de voz (y si lo oye el enemigo cercano), si es un servidor para principiantes y si se vota el
siguiente mapa. El servidor aplica lo suyo a la simulación y manda el resto en la bienvenida (``reglas``); el cliente
apaga las ayudas que no se permiten mientras dura la partida (``forzar_en_cliente``).
"""
from __future__ import annotations

import copy

from ..nucleo import i18n, registro
from ..nucleo.i18n import tr

log = registro.log("reglas")
AYUDAS = ("fijacion_blanco", "giro_instantaneo", "aviso_te_apuntan", "aviso_te_han_visto", "mapa_visual")
# Qué opción del cliente apaga cada ayuda prohibida: (clave, valor con la ayuda prohibida).
OPCIONES_AYUDA = {
	"fijacion_blanco": [("juego.asistencia_punteria", 1), ("juego.disparo_automatico", False)],
	"giro_instantaneo": [("orientacion.giro_instantaneo", False)],
	"aviso_te_apuntan": [("combate.te_apuntan", False)],
	"aviso_te_han_visto": [("combate.te_han_visto", False)],
	"mapa_visual": [("pantalla.mapa_visual", False)],
}
VEHICULOS = ("todos", "sin_aviones", "sin_blindados", "solo_infanteria")


def _todo() -> dict:
	try:
		from ..simulacion import datos as _datos          # 1.4.0: los mods pueden añadir conjuntos (datos/reglas.json)
		d = _datos._leer("reglas")
		return d.get("conjuntos", {}) if isinstance(d, dict) else {}
	except Exception:
		log.warning("No se pudo leer reglas.json", exc_info=True)
		return {}


def _texto(v) -> str:
	if isinstance(v, dict):
		return i18n.de_dict(v)
	return str(v or "")


def listar() -> list[tuple[str, str, str]]:
	"""(id, nombre, descripción) de cada conjunto, en orden."""
	t = _todo()
	return [(k, _texto(v.get("nombre", k)), _texto(v.get("descripcion", ""))) for k, v in sorted(t.items(), key=lambda kv: kv[1].get("orden", 99))]


def cargar(ident: str = "estandar") -> dict:
	"""Un conjunto completo (lo que falte sale de «estandar»), con su id."""
	t = _todo()
	base = copy.deepcopy(t.get("estandar", {}))
	base.setdefault("ayudas", {a: True for a in AYUDAS})
	extra = copy.deepcopy(t.get(ident, {})) if ident in t else {}
	ayudas = dict(base.get("ayudas", {}))
	ayudas.update(extra.pop("ayudas", {}) or {})
	base.update(extra)
	base["ayudas"] = {a: bool(ayudas.get(a, True)) for a in AYUDAS}
	if base.get("a_ciegas"):
		base["ayudas"]["mapa_visual"] = False
	if base.get("vehiculos") not in VEHICULOS:
		base["vehiculos"] = "todos"
	base["id"] = ident if ident in t else "estandar"
	base["nombre"] = _texto(base.get("nombre", base["id"]))
	base["descripcion"] = _texto(base.get("descripcion", ""))
	return base


def opciones_simulacion(r: dict, opciones: dict) -> dict:
	"""Pone en las opciones de la simulación lo que deciden las reglas."""
	o = dict(opciones)
	o["fuego_amigo"] = bool(r.get("fuego_amigo", False))
	o["permitidos"] = r.get("vehiculos", "todos")
	if r.get("tickets"):
		o["tickets"] = int(r["tickets"])
	if r.get("reaparicion"):
		o["reaparicion"] = float(r["reaparicion"])
	if r.get("heridas") is not None:
		o["heridas"] = bool(r["heridas"])
	if r.get("reparacion_realista") is not None:
		o["reparacion_realista"] = bool(r["reparacion_realista"])      # 1.4.11 (foro, tyrion-lannister)
	if r.get("buscan_mandos") is not None:
		o["buscan_mandos"] = bool(r["buscan_mandos"])                  # 1.4.11 (foro, tyrion-lannister)
	if r.get("prisioneros") is not None:
		o["prisioneros"] = bool(r["prisioneros"])                      # 1.4.11 (foro, tyrion-lannister)
	return o


def para_cliente(r: dict) -> dict:
	"""Lo que se manda en la bienvenida: las ayudas como claves sueltas (las lee la partida) y el resto."""
	out = {a: bool(r.get("ayudas", {}).get(a, True)) for a in AYUDAS}
	out.update({"id": r.get("id", "estandar"), "nombre": r.get("nombre", ""), "a_ciegas": bool(r.get("a_ciegas")), "chat_voz": bool(r.get("chat_voz", True)),
				"voz_enemigos": bool(r.get("voz_enemigos", True)), "principiantes": bool(r.get("principiantes")), "vehiculos": r.get("vehiculos", "todos"),
				"fuego_amigo": bool(r.get("fuego_amigo")), "tickets": r.get("tickets"), "voto_mapa": bool(r.get("voto_mapa", True))})
	return out


def resumen(r: dict, tickets: int | None = None) -> str:
	"""«Reglas: Asistido, sin aviones, 300 tickets, fuego amigo...» para decir al entrar y en el navegador."""
	partes = [r.get("nombre") or r.get("id", "")]
	veh = r.get("vehiculos", "todos")
	if veh != "todos":
		partes.append({"sin_aviones": tr("sin aviones"), "sin_blindados": tr("sin tanques ni blindados"), "solo_infanteria": tr("solo infantería")}.get(veh, veh))
	t = r.get("tickets") or tickets
	if t:
		partes.append(tr("{n} tickets").format(n=t))
	if r.get("fuego_amigo"):
		partes.append(tr("fuego amigo"))
	ay = r.get("ayudas") or {a: r.get(a, True) for a in AYUDAS}
	nombres = {"fijacion_blanco": tr("sin fijación de blanco"), "giro_instantaneo": tr("sin giro instantáneo"), "aviso_te_apuntan": tr("sin aviso de que te apuntan"),
			   "aviso_te_han_visto": tr("sin aviso de que te han visto"), "mapa_visual": tr("sin mapa visual")}
	for a in AYUDAS:
		if not ay.get(a, True) and not (a == "mapa_visual" and r.get("a_ciegas")):
			partes.append(nombres[a])
	if r.get("a_ciegas"):
		partes.append(tr("todos a ciegas"))
	if not r.get("chat_voz", True):
		partes.append(tr("sin chat de voz"))
	if r.get("principiantes"):
		partes.append(tr("para principiantes"))
	return tr("Reglas: {r}.").format(r=", ".join(p for p in partes if p))


def forzar_en_cliente(cfg, reglas_cliente: dict) -> list[str]:
	"""Apaga en el cliente las ayudas que el servidor no permite (sin tocar lo que el jugador tiene guardado).
	Devuelve las claves forzadas. Requiere Config.forzar (opciones temporales)."""
	if not hasattr(cfg, "forzar") or not reglas_cliente:
		return []
	forzadas = []
	for ayuda, opciones in OPCIONES_AYUDA.items():
		if reglas_cliente.get(ayuda, True) and not (ayuda == "mapa_visual" and reglas_cliente.get("a_ciegas")):
			continue
		for clave, valor in opciones:
			actual = cfg.obtener(clave)
			if actual is None:
				continue
			if isinstance(valor, bool):
				cfg.forzar(clave, valor)
			else:
				cfg.forzar(clave, min(int(actual), int(valor)))
			forzadas.append(clave)
	return forzadas
