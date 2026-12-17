"""Lo que un jugador puede saber en un momento dado: su estado completo, sus compañeros, los enemigos que su equipo ha
detectado (o que oye muy cerca), los vehículos, las banderas y los avisos que le tocan.

Se usa igual en el juego sin conexión y en el servidor: así no hay dos versiones de la verdad. Nunca se manda la
posición de un enemigo oculto.
"""
from __future__ import annotations

import math

from ..simulacion import datos
from ..simulacion.entidades import Soldado, distancia

OIDO_PASOS = 45.0           # a esta distancia se oye a un enemigo moverse aunque no se le vea
ALCANCE_EVENTO = {"disparo": 1500.0, "impacto": 160.0, "explosion": 4000.0, "granada_cae": 60.0, "aterriza": 60.0, "salto": 40.0, "agua": 80.0,
				  "vehiculo_choque": 400.0, "vehiculo_roce": 100.0, "aplastar": 120.0, "vehiculo_entrar": 60.0, "vehiculo_salir": 60.0,
				  "recarga": 25.0, "curar": 30.0, "reparar": 40.0, "municion": 30.0, "bomba_cae": 2500.0, "despegue": 1500.0, "aterrizaje": 1500.0,
				  "paracaidas": 300.0, "vehiculo_llamas": 500.0, "aparicion": 40.0, "varado": 300.0, "cambio_arma": 15.0, "postura": 12.0,
				  "mina_colocada": 15.0, "aturdido": 0.0, "vehiculo_destruido": 4000.0, "objetivo_destruido": 4000.0, "objetivo_daño": 300.0,
				  "diana_vuelve": 300.0, "vehiculo_reaparece": 200.0, "vehiculo_recogido": 200.0, "escalera": 20.0, "cuchillo": 12.0,
				  "alarma": 5000.0, "recoger": 30.0, "prisionero": 60.0,
				  "herido_grave": 80.0, "pide_sanitario": 120.0, "reanimado": 40.0, "arrastre": 30.0,   # 1.4.0, heridas
				  # 1.4.8, física realista (ver el contrato de eventos en simulacion/armas_sim.py)
				  "rebote_blindaje": 300.0, "penetracion_blindaje": 300.0, "granada_rebota": 60.0, "onda_expansiva": 600.0,
				  "vehiculo_bache": 120.0, "vehiculo_derrape": 120.0, "subsistema_dañado": 300.0, "subsistema_reparado": 120.0}
# Eventos de la física que llegan siempre a quien disparó («quien») y a la tripulación o a los afectados, aunque estén
# más lejos que su alcance: el que dispara oye su rebote o su penetración, la tripulación oye el golpe en su blindado.
SIEMPRE_A_LOS_SUYOS = {"rebote_blindaje", "penetracion_blindaje", "subsistema_dañado", "subsistema_reparado", "onda_expansiva"}

PRIVADOS = {"daño", "acierto", "bala_pasa", "granada_cerca", "sin_municion", "aviso", "kit", "bloqueado", "perdida", "asiento", "vehiculo_daño",
			"carga_colocada", "eliminacion_silenciosa"}
DE_EQUIPO = {"radio", "marcado", "chat_equipo"}


def _sub_oculto(sim, v, yo) -> bool:
	"""1.4.11: un submarino enemigo sumergido no se ve, salvo que el sonar de tu equipo lo tenga localizado."""
	from ..simulacion import submarinos
	return (v.id != yo.vehiculo and v.equipo != yo.equipo and submarinos.sumergido(v)
			and not submarinos.detectado_por_sonar(sim, yo.equipo, v))


def visible(sim, yo: Soldado, o: Soldado) -> bool:
	if o.equipo == yo.equipo or o.id == yo.id:
		return True
	if not o.vivo:
		return False
	if sim.detectado(yo.equipo, o.id):
		return True
	d = distancia(o.pos, yo.pos)
	if o.vehiculo is not None:
		v = sim.vehiculos.get(o.vehiculo)
		if v is not None and _sub_oculto(sim, v, yo):
			return False
		return v is not None and d < (2500.0 if v.categoria == "aire" else 700.0)
	return d < OIDO_PASOS and (o.moviendose or o.revelado_hasta > sim.t)


def construir(sim, jugador_id: int) -> dict:
	yo = sim.soldados.get(jugador_id)
	if yo is None:
		return {"t": sim.t, "yo": None}
	d = yo.a_dict(completo=True)
	d["espera"] = max(0.0, sim.espera_reaparicion() - (sim.t - yo.t_muerte)) if not yo.vivo else 0.0
	from ..simulacion import avisos_jugador          # 1.4.0: te han visto, te apuntan
	d.update(avisos_jugador.calcular(sim, yo))

	if not yo.vivo:
		d["puntos_aparicion"] = sim.puntos_aparicion(yo.equipo)
	soldados = []
	for o in sim.soldados.values():
		if o.id == yo.id:
			continue
		if visible(sim, yo, o):
			od = o.a_dict()
			od["detectado"] = o.equipo != yo.equipo and sim.detectado(yo.equipo, o.id)
			od["marcado"] = o.marcado_hasta > sim.t
			if o.equipo == yo.equipo:
				od["vida"] = round(o.vida)
			soldados.append(od)
	vehiculos = [v.a_dict() for v in sim.vehiculos.values() if (distancia(v.pos, yo.pos) < 2500 or v.id == yo.vehiculo)
				 and not _sub_oculto(sim, v, yo)]
	banderas = [{"nombre": b["nombre"], "pos": b["pos"], "dueño": b["dueño"], "progreso": round(b["progreso"], 3), "disputa": b.get("disputa", False),
				 "radio": b.get("radio", 14), "presentes": b.get("presentes", {})} for b in sim.banderas]
	if getattr(sim.modo, "id", "") == "mision" and not getattr(sim.modo, "usa_banderas", True):
		banderas = []                    # misión sin banderas que tomar: no se presentan como banderas
	proy = []
	for p in sim.proyectiles.values():
		fam = datos.generico(p.arma)
		if fam in ("granada", "explosivo"):
			if distancia(p.pos, yo.pos) < 80:
				proy.append(p.a_dict())
			continue
		# Lo que cae del cielo (bombas, obuses, morteros) lo oye todo el que está debajo, sea del bando que sea; lo demás,
		# solo el del enemigo. Lo tuyo no: el piloto no oye el silbido de su bomba, se aleja hacia el suelo.
		cae = fam in ("bombas", "bomba_caza", "mortero", "obus_artilleria", "napalm")
		if p.dueño != yo.id and (p.equipo != yo.equipo or cae) and distancia(p.pos, yo.pos) < (700 if cae else 400):
			proy.append(p.a_dict())
	# 1.4.11 (issue 19): hasta 60 m, para que la baliza pueda llevar al equipo de un caído (suena a menos de 25 m).
	kits = [{"id": k.id, "clase": k.clase, "pos": k.pos} for k in sim.kits.values() if distancia(k.pos, yo.pos) < 60]
	minas = [{"id": m.id, "pos": m.pos} for m in sim.minas.values() if m.equipo == yo.equipo and distancia(m.pos, yo.pos) < 60]
	out = {
		"t": round(sim.t, 3), "yo": d, "soldados": soldados, "vehiculos": vehiculos, "banderas": banderas, "tickets": dict(sim.tickets),
		"objetivos": [o.a_dict() for o in sim.objetivos.values()], "proyectiles": proy, "kits": kits, "minas": minas,
		"terminada": sim.terminada, "ganador": sim.ganador, "motivo": sim.motivo_fin,
		"modo": getattr(sim.modo, "id", ""),
		"hora": sim.opciones.get("hora", "dia"), "clima": sim.opciones.get("clima", "despejado"),
		# 1.4.8: viento [rumbo de donde viene en grados (0 = del norte), m/s], para sonarlo y anunciarlo.
		"viento": [round(float((getattr(sim, "viento", None) or [0, 0])[0])), round(float((getattr(sim, "viento", None) or [0, 0])[1]), 1)],
		"alarma": bool(getattr(sim.modo, "alarma", False)), "sospecha": round(float(getattr(sim.modo, "sospecha", 0.0)), 2), "sigilo": bool(getattr(sim.modo, "sigilo", False)),
		"personajes": [{"id": o.id, "papel": o.papel, "nombre": o.nombre, "vivo": o.vivo, "pos": [round(v, 1) for v in o.pos], "equipo": o.equipo}
					   for o in sim.soldados.values() if o.papel and (o.equipo == yo.equipo or o.papel == "oficial")],
	}
	m = sim.modo
	if m is not None and getattr(m, "id", "") == "mision":
		from ..simulacion.modos import describir_objetivo
		o = m.objetivo_actual()
		out["mision"] = {"indice": m.actual, "total": len(m.objetivos), "nombre": m.nombre,
						 "objetivo": describir_objetivo(sim, o) if o else "", "pos": m._punto(sim, o) if o and o["tipo"] not in ("eliminar", "sobrevivir", "destruir_vehiculos") else None}
		if getattr(m, "raso", None) is not None and m.jefe_id is not None:
			jefe = sim.soldados.get(m.jefe_id)
			# 1.4.11: misión de soldado raso: quién manda y si ahora hay que seguirle (la baliza va a él).
			out["mision"].update(jefe=m.jefe_id, jefe_nombre=jefe.nombre if jefe else "", seguir=m.jefe_sigue())
	return out


def filtrar_eventos(sim, eventos: list[dict], jugador_id: int) -> list[dict]:
	yo = sim.soldados.get(jugador_id)
	if yo is None:
		return []
	out = []
	for e in eventos:
		t = e["tipo"]
		para = e.get("para")
		if t in PRIVADOS or para is not None:
			if para != jugador_id:
				continue
		elif t in DE_EQUIPO and e.get("equipo") != yo.equipo:
			continue
		elif t in SIEMPRE_A_LOS_SUYOS and (e.get("quien") == jugador_id or jugador_id in (e.get("tripulacion") or ())
										   or jugador_id in (e.get("afectados") or ())):
			pass
		elif "pos" in e and e.get("pos") is not None and t in ALCANCE_EVENTO:
			alcance = ALCANCE_EVENTO[t]
			if t == "disparo" and e.get("arma", "").startswith(("canon", "obus")):
				alcance = 4000.0
			if t == "disparo" and e.get("silenciada"):
				alcance = 60.0
			if t == "impacto" and e.get("quien") == jugador_id:
				alcance = 600.0                   # tu propia bala, aunque pegue lejos (1.4.7)
			p = e["pos"]
			if alcance <= 0 or math.dist((p[0], p[1]), (yo.pos[0], yo.pos[1])) > alcance:
				continue
		e = dict(e)
		if t == "muerte":
			v = sim.soldados.get(e.get("victima"))
			a = sim.soldados.get(e.get("asesino")) if e.get("asesino") is not None else None
			e["victima_nombre"] = v.nombre if v else ""
			e["asesino_nombre"] = a.nombre if a else ""
			e["asesino_equipo"] = a.equipo if a else ""
		elif t in ("radio", "chat", "chat_equipo", "vehiculo_entrar", "marcado", "prisionero"):
			q = sim.soldados.get(e.get("quien"))
			e["quien_nombre"] = q.nombre if q else ""
			e["quien_equipo"] = q.equipo if q else ""
		out.append(e)
	return out
