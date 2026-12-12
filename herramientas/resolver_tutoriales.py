r"""Completa todos los tutoriales con un robot que pulsa teclas como una persona, sin ventana ni sonido.

Comprueba que cada paso de cada tutorial se puede cumplir de verdad con sus condiciones reales. Para los pasos que
solo piden llegar a algún sitio (un vehículo, una bandera), el robot acerca al soldado con la simulación local: lo
que se prueba aquí es el tutorial, no la habilidad de orientarse.

	.venv\Scripts\python.exe herramientas\resolver_tutoriales.py [--solo movimiento,aviacion]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from juego.simulacion import datos  # noqa: E402

K = pygame


class Teclas:
	"""Sustituto de pygame.key.get_pressed: las teclas que el robot mantiene pulsadas."""

	def __init__(self):
		self.mantenidas: set[int] = set()

	def __getitem__(self, k):
		return k in self.mantenidas


class Robot:
	def __init__(self):
		from juego.interfaz.app import App
		self.teclas = Teclas()
		pygame.key.get_pressed = lambda: self.teclas
		self.app = App(pruebas=True)
		self.app.abrir_web = lambda u: None

	def tecla(self, k, mod=0):
		self.app.paso(1 / 30, [pygame.event.Event(K.KEYDOWN, key=k, mod=mod, unicode="", scancode=0),
							   pygame.event.Event(K.KEYUP, key=k, mod=mod, unicode="", scancode=0)])

	def frames(self, n=1):
		for _ in range(n):
			self.app.paso(1 / 30, [])

	def mantener(self, *ks):
		self.teclas.mantenidas = set(ks)

	def soltar(self):
		self.teclas.mantenidas = set()


def juego_de(app):
	return next((p for p in app.pila if type(p).__name__ == "PantallaJuego"), None)


def acercar(j, pos, dist=2.0):
	"""Pone al soldado junto a un punto (en la simulación local)."""
	s = j.f.sim.soldados[j.jid]
	if s.vehiculo is not None:
		return
	x, y = pos[0] + dist, pos[1]
	s.pos = [x, y, j.mapa.suelo(x, y, (pos[2] if len(pos) > 2 else 0) + 1)[0]]


def vehiculo(j, tipo, equipo="A"):
	return next(v for v in j.f.sim.vehiculos.values() if datos.tipo_base(v.tipo) == tipo and v.equipo in (equipo, "") and not v.destruido and v.libre() is not None)


def subir(r, j, tipo):
	v = vehiculo(j, tipo)
	acercar(j, v.pos, float(v.datos.get("radio", 2)) + 1.0)
	r.frames(2)
	r.tecla(K.K_e)
	r.frames(3)


def aparecer_en(r, j, contiene=None, clase=None):
	"""Elige en el menú de aparición el punto que contenga el texto, la clase, y aparece."""
	for _ in range(300):
		r.frames(1)
		arriba = r.app.pila[-1]
		if type(arriba).__name__ == "MenuAparicion" and j.yo.get("espera", 1) <= 0:
			break
	m = r.app.pila[-1]
	if type(m).__name__ != "MenuAparicion":
		return
	ops = m.opciones
	if contiene:
		op = ops[0]
		for i, (v, t) in enumerate(op.valores):
			if contiene.lower() in str(t).lower():
				op.indice = i
				m.punto = v
	if clase:
		op = ops[1]
		for i, (v, t) in enumerate(op.valores):
			if v == clase:
				op.indice = i
				m.clase = v
	m.pos = 3
	r.tecla(K.K_RETURN)
	r.frames(10)


def _agl_robot(j):
	v = j.mi_vehiculo()
	return v["pos"][2] - j.mapa.altura(v["pos"][0], v["pos"][1]) if v else 0.0


def elegir(r, j, objetivo, distancia=None):
	"""Coloca al soldado a «distancia» metros de una diana (o la deja donde está), la encara y la elige como blanco."""
	from juego.mundo import geometria as geo
	s = j.f.sim.soldados[j.jid]
	if distancia is not None and s.vehiculo is None:
		bx, by = objetivo.pos[0], objetivo.pos[1]
		dx, dy = s.pos[0] - bx, s.pos[1] - by
		n = math.hypot(dx, dy) or 1.0
		if True:
			x, y = bx + dx / n * distancia, by + dy / n * distancia
			s.pos = [x, y, j.mapa.suelo(x, y, objetivo.pos[2] + 2)[0]]
	rumbo = geo.rumbo_hacia(s.pos[0], s.pos[1], objetivo.pos[0], objetivo.pos[1])
	s.rumbo = rumbo
	j.rumbo_local = rumbo
	r.frames(2)
	j.blanco = f"o{objetivo.id}"
	r.frames(1)


def paso_hasta(r, j, cond, segundos, accion=None):
	t = j.tutorial
	inicio = t.i
	for k in range(int(segundos * 30)):
		if accion is not None:
			accion(k)
		r.frames(1)
		if t.i != inicio or t.terminado:
			return True
		if cond is not None and cond():
			return True
	return False


# ---------------------------------------------------------------------- soluciones de cada tutorial
def resolver(r, tid) -> tuple[bool, str]:
	from juego.interfaz import tutoriales
	from juego.mundo import geometria as geo
	d = next(t for t in tutoriales.TUTORIALES if t["id"] == tid)
	tutoriales.iniciar(r.app, d)
	r.frames(5)
	j = juego_de(r.app)
	t = j.tutorial
	if tid == "naval":
		aparecer_en(r, j, "lancha")
	elif tid == "clases":
		aparecer_en(r, j)
	else:
		aparecer_en(r, j)
	pasos = len(d["pasos"])
	sim = j.f.sim
	for intento in range(pasos * 3):
		if t.terminado:
			break
		i = t.i
		s = sim.soldados[j.jid]
		ok = False
		if tid == "movimiento":
			if i == 0:
				ok = paso_hasta(r, j, None, 10, lambda k: r.mantener(K.K_RIGHT) if abs(geo.dif_angulo(j.rumbo_local, 90)) > 10 else r.soltar())
			elif i == 1:
				ok = paso_hasta(r, j, None, 10, lambda k: r.mantener(K.K_w))
			elif i == 2:
				r.tecla(K.K_l); ok = paso_hasta(r, j, None, 1)
			elif i == 3:
				r.tecla(K.K_q); ok = paso_hasta(r, j, None, 1)
			elif i == 4:
				r.tecla(K.K_b); r.frames(2); r.tecla(K.K_RETURN); r.frames(2)
				b = j.baliza
				if b is not None:
					acercar(j, b.destino, 4.0)
				ok = paso_hasta(r, j, None, 5)
			elif i == 5:
				r.tecla(K.K_x); r.frames(5); r.tecla(K.K_x); ok = paso_hasta(r, j, None, 2)
			elif i == 6:
				r.tecla(K.K_z); r.frames(5); r.tecla(K.K_j); ok = paso_hasta(r, j, None, 2)
			elif i == 7:
				r.frames(10); r.tecla(K.K_j); ok = paso_hasta(r, j, None, 3)
		elif tid == "combate":
			if i == 0:
				r.tecla(K.K_TAB); ok = paso_hasta(r, j, None, 1)
				if not ok:
					r.mantener(K.K_RIGHT); r.frames(10); r.soltar()
			elif i in (1, 5):
				def disparar(k):
					if k % 20 == 0:
						r.tecla(K.K_t)
					if k % 60 == 0:
						r.tecla(K.K_TAB)
					r.mantener(K.K_SPACE)
				ok = paso_hasta(r, j, None, 60, disparar)
				r.soltar()
			elif i == 2:
				r.frames(60); r.tecla(K.K_r); ok = paso_hasta(r, j, None, 4)
			elif i == 3:
				r.tecla(K.K_2); r.frames(5); r.tecla(K.K_1); ok = paso_hasta(r, j, None, 2)
			elif i == 4:
				d15 = next(o for o in j.f.sim.objetivos.values() if o.tipo == "diana" and "15 " in o.nombre)
				elegir(r, j, d15, 14.0); r.tecla(K.K_g); ok = paso_hasta(r, j, None, 3)
		elif tid == "armas":
			if i == 0:
				r.tecla(K.K_1); r.tecla(K.K_2); r.tecla(K.K_3); r.frames(3); r.tecla(K.K_1); ok = paso_hasta(r, j, None, 2)
			elif i == 1:
				r.tecla(K.K_h); ok = paso_hasta(r, j, None, 1)
			elif i == 2:
				def disparar(k):
					if k % 20 == 0:
						r.tecla(K.K_t)
					if k % 60 == 0:
						r.tecla(K.K_TAB)
					r.mantener(K.K_SPACE) if k % 10 < 3 else r.soltar()   # ráfagas cortas
				ok = paso_hasta(r, j, None, 60, disparar)
				r.soltar()
			elif i in (3, 4, 5):
				r.frames(200)                            # que estalle antes la granada anterior (el robot se teletransporta)
				if i == 5:
					r.tecla(K.K_z); r.frames(20)
				metros = {3: "15", 4: "45", 5: "15"}[i]
				dianas = [o for o in j.f.sim.objetivos.values() if o.tipo == "diana" and metros + " " in o.nombre]

				def a_la_vista(distancia):
					"""Se pone a esa distancia de una diana que se vea (como quien elige con Tabulador) y la elige."""
					sim_s = j.f.sim.soldados[j.jid]
					for o in dianas:
						if o.destruido:
							continue
						for ang in range(0, 360, 30):      # dando la vuelta a la diana hasta verla
							x = o.pos[0] + math.cos(math.radians(ang)) * distancia
							y = o.pos[1] + math.sin(math.radians(ang)) * distancia
							if j.mapa.edificio_en(x, y) is not None or j.mapa.es_agua(x, y):
								continue
							sim_s.pos = [x, y, j.mapa.suelo(x, y, o.pos[2] + 2)[0]]
							elegir(r, j, o, None)
							r.frames(3)
							if f"o{o.id}" in [c[1]["id"] for c in j._candidatos()]:
								j.blanco = f"o{o.id}"
								return True
					return False

				if i == 4:
					if a_la_vista(44.0):
						r.tecla(K.K_g); r.frames(5)      # desde 44 metros no llega: se avisa y no se gasta
					if not any("Fuera de tiro" in x for x in r.app.voz.registro):
						return False, "no avisó de que la diana de 45 metros está fuera de tiro: " + repr([(o.id, o.destruido, j.mapa.vision(j.oyente(), o.pos), round(j.rumbo_local), j.f.sim.soldados[j.jid].rumbo, [c[1]["id"] for c in j._candidatos()]) for o in dianas])
				lejos = {3: 12.0, 4: 22.0, 5: 11.0}[i]

				def lanzar(k):
					if k % 150 == 0 and a_la_vista(lejos):
						r.tecla(K.K_g)
				ok = paso_hasta(r, j, None, 40, lanzar)
				if i == 5:
					r.tecla(K.K_z); r.frames(20)
			elif i == 6:
				r.frames(30); r.tecla(K.K_r); ok = paso_hasta(r, j, None, 4)
		elif tid == "clases":
			if i == 0:
				r.tecla(K.K_h); ok = paso_hasta(r, j, None, 1)
			elif i == 1:
				r.tecla(K.K_f); ok = paso_hasta(r, j, None, 1)
			elif i == 2:
				r.tecla(K.K_y); r.frames(2); r.tecla(K.K_RETURN); ok = paso_hasta(r, j, None, 2)
			elif i == 3:
				r.tecla(K.K_u); r.frames(2); r.tecla(K.K_RETURN); ok = paso_hasta(r, j, None, 2)
			elif i == 4:
				r.tecla(K.K_F11); r.frames(2); r.tecla(K.K_F11); r.frames(5)
				aparecer_en(r, j, None, "medico")
				ok = paso_hasta(r, j, None, 3)
			elif i == 5:
				s.vida = 70
				r.tecla(K.K_f); r.frames(3)
				ok = paso_hasta(r, j, None, 10, lambda k: r.mantener(K.K_SPACE))
				r.soltar()
		elif tid == "terrestres":
			if i == 0:
				subir(r, j, "jeep"); ok = paso_hasta(r, j, None, 2)
			elif i == 1:
				ok = paso_hasta(r, j, None, 15, lambda k: r.mantener(K.K_w))
			elif i == 2:
				ok = paso_hasta(r, j, None, 4, lambda k: r.mantener(K.K_w, K.K_a))
				r.soltar()
			elif i == 3:
				r.frames(30); r.tecla(K.K_x); ok = paso_hasta(r, j, None, 2)
			elif i == 4:
				r.tecla(K.K_e); r.frames(5); subir(r, j, "tanque"); ok = paso_hasta(r, j, None, 2)
			elif i == 5:
				r.mantener(K.K_RIGHT); r.frames(20); r.soltar(); r.tecla(K.K_i); ok = paso_hasta(r, j, None, 2)
			elif i == 6:
				ok = paso_hasta(r, j, None, 3, lambda k: r.mantener(K.K_SPACE)); r.soltar()
			elif i == 7:
				r.tecla(K.K_e); r.frames(5); subir(r, j, "artilleria")
				r.mantener(K.K_UP); r.frames(20); r.soltar(); r.tecla(K.K_i)
				ok = paso_hasta(r, j, None, 10, lambda k: r.mantener(K.K_SPACE) if k % 30 < 5 else r.soltar()); r.soltar()
		elif tid == "aviacion":
			v = j.mi_vehiculo()
			if i == 0:
				subir(r, j, "caza"); ok = paso_hasta(r, j, None, 2)
			elif i == 1:
				ok = paso_hasta(r, j, None, 30, lambda k: r.mantener(K.K_w, K.K_UP) if (j.mi_vehiculo() or {}).get("vel", 0) > 45 else r.mantener(K.K_w))
			elif i == 2:
				def subir_avion(k):
					vv = j.mi_vehiculo() or {}
					r.mantener(K.K_w, K.K_UP) if vv.get("cabeceo", 0) < 14 else r.mantener(K.K_w)
				ok = paso_hasta(r, j, None, 60, subir_avion)
				r.soltar()
			elif i == 3:
				r.tecla(K.K_BACKSPACE); ok = paso_hasta(r, j, None, 2)
			elif i == 4:
				for _ in range(6):
					r.tecla(K.K_RIGHT)
					r.frames(2)
				ok = paso_hasta(r, j, None, 60)
			elif i == 5:
				# Baliza a la pista de los Aliados y aproximación automática.
				r.tecla(K.K_b); r.frames(2)
				m = r.app.pila[-1]
				for k, o in enumerate(m.opciones):
					if "Pista de Aliados" in str(o.texto if not callable(o.texto) else o.texto()):
						m.pos = k
						break
				r.tecla(K.K_RETURN); r.frames(2)
				ok = paso_hasta(r, j, None, 240)
			elif i == 6:
				# Despegar otra vez, subir y saltar.
				r.frames(30)
				if j.asistente is not None:
					r.tecla(K.K_BACKSPACE)
				ok = paso_hasta(r, j, lambda: not (j.mi_vehiculo() or {}).get("en_suelo", True), 40,
								lambda k: r.mantener(K.K_w, K.K_UP) if (j.mi_vehiculo() or {}).get("vel", 0) > 45 else r.mantener(K.K_w))
				ok = paso_hasta(r, j, lambda: (j.mi_vehiculo() is not None and j.mi_vehiculo()["pos"][2] - j.mapa.altura(*j.mi_vehiculo()["pos"][:2]) > 200), 90,
								lambda k: r.mantener(K.K_w, K.K_UP) if (j.mi_vehiculo() or {}).get("cabeceo", 0) < 14 else r.mantener(K.K_w))
				r.soltar(); r.tecla(K.K_e); r.frames(2); r.tecla(K.K_p)
				ok = paso_hasta(r, j, None, 5)
		elif tid == "fijos":
			if i == 0:
				subir(r, j, "ametralladora_fija"); ok = paso_hasta(r, j, None, 2)
			elif i == 1:
				r.mantener(K.K_LEFT); r.frames(10); r.soltar(); r.tecla(K.K_i); ok = paso_hasta(r, j, None, 2)
			elif i == 2:
				ok = paso_hasta(r, j, None, 20, lambda k: r.mantener(K.K_SPACE) if k % 45 < 30 else r.soltar())
				r.soltar()
			elif i == 3:
				ok = paso_hasta(r, j, None, 40, lambda k: r.mantener(K.K_SPACE))
				r.soltar()
			elif i == 4:
				r.tecla(K.K_e); r.frames(5); subir(r, j, "antiaereo"); ok = paso_hasta(r, j, None, 2)
			elif i == 5:
				r.mantener(K.K_UP); r.frames(40); r.soltar()
				ok = paso_hasta(r, j, None, 10, lambda k: r.mantener(K.K_SPACE))
				r.soltar()
		elif tid == "bombas":
			if i == 0:
				subir(r, j, "caza"); ok = paso_hasta(r, j, None, 2)
			elif i == 1:
				ok = paso_hasta(r, j, None, 30, lambda k: r.mantener(K.K_w, K.K_UP) if (j.mi_vehiculo() or {}).get("vel", 0) > 45 else r.mantener(K.K_w))
			elif i == 2:
				ok = paso_hasta(r, j, lambda: _agl_robot(j) > 160, 60,
								lambda k: r.mantener(K.K_w, K.K_UP) if (j.mi_vehiculo() or {}).get("cabeceo", 0) < 14 else r.mantener(K.K_w))
				r.soltar(); r.tecla(K.K_BACKSPACE); ok = paso_hasta(r, j, None, 3)
			elif i == 3:
				r.tecla(K.K_2); r.frames(5)
				ok = paso_hasta(r, j, None, 6, lambda k: r.mantener(K.K_SPACE) if k % 20 < 3 else r.soltar())
				r.soltar()
			elif i == 4:
				r.tecla(K.K_1); r.tecla(K.K_b); r.frames(2)
				m = r.app.pila[-1]
				for k, o in enumerate(m.opciones):
					if "Pista de Aliados" in str(o.texto if not callable(o.texto) else o.texto()):
						m.pos = k
						break
				r.tecla(K.K_RETURN); r.frames(2)
				ok = paso_hasta(r, j, None, 240)
		elif tid == "helicopteros":
			if i == 0:
				subir(r, j, "helicoptero"); ok = paso_hasta(r, j, None, 2)
			elif i == 1:
				ok = paso_hasta(r, j, None, 20, lambda k: r.mantener(K.K_UP))
				r.soltar()
			elif i == 2:
				ok = paso_hasta(r, j, None, 20, lambda k: r.mantener(K.K_w))
				r.soltar()
			elif i == 3:
				ok = paso_hasta(r, j, None, 20, lambda k: r.mantener(K.K_d))
				r.soltar()
			elif i == 4:
				paso_hasta(r, j, lambda: abs((j.mi_vehiculo() or {}).get("vel", 0)) < 0.5, 20)
				ok = paso_hasta(r, j, None, 40, lambda k: r.mantener(K.K_DOWN))
				r.soltar()
			elif i == 5:
				r.tecla(K.K_x); r.frames(3)
				ok = paso_hasta(r, j, None, 6, lambda k: r.mantener(K.K_SPACE))
				r.soltar()
			elif i == 6:
				r.tecla(K.K_e); r.frames(5); subir(r, j, "helicoptero_ataque")
				ok = paso_hasta(r, j, lambda: _agl_robot(j) > 15, 10, lambda k: r.mantener(K.K_UP))
				r.soltar()
				ok = paso_hasta(r, j, None, 6, lambda k: r.mantener(K.K_SPACE) if k % 20 < 3 else r.soltar())
				r.soltar()
		elif tid == "destructor":
			if i == 0:
				paso_hasta(r, j, lambda: j.mi_vehiculo() is not None, 5)
				r.tecla(K.K_i); ok = paso_hasta(r, j, None, 2)
			elif i == 1:
				ok = paso_hasta(r, j, None, 60, lambda k: r.mantener(K.K_w))
			elif i == 2:
				ok = paso_hasta(r, j, None, 90, lambda k: r.mantener(K.K_w, K.K_d))
				r.soltar()
			elif i == 3:
				ok = paso_hasta(r, j, None, 8, lambda k: r.mantener(K.K_SPACE))
				r.soltar()
			elif i == 4:
				r.tecla(K.K_x); r.frames(3)
				ok = paso_hasta(r, j, None, 6, lambda k: r.mantener(K.K_SPACE))
				r.soltar()
		elif tid == "naval":
			if i == 0:
				ok = paso_hasta(r, j, None, 2)
			elif i == 1:
				if j.yo.get("asiento") != 0:
					r.tecla(K.K_x); r.frames(3)
				r.tecla(K.K_b); r.frames(2)
				m = r.app.pila[-1]
				for k, o in enumerate(m.opciones):
					if "playa" in str(o.texto if not callable(o.texto) else o.texto()).lower():
						m.pos = k
						break
				r.tecla(K.K_RETURN); ok = paso_hasta(r, j, None, 2)
			elif i == 2:
				def navegar(k):
					v = j.mi_vehiculo()
					if v is None or j.baliza is None:
						return
					sig = j.baliza.siguiente(v["pos"], j.t, "agua")
					rel = geo.dif_angulo(v["rumbo"], geo.rumbo_hacia(v["pos"][0], v["pos"][1], sig[0], sig[1]))
					teclas = [K.K_w]
					if rel > 8:
						teclas.append(K.K_d)
					elif rel < -8:
						teclas.append(K.K_a)
					r.mantener(*teclas)
				ok = paso_hasta(r, j, None, 240, navegar)
				r.soltar()
			elif i == 3:
				r.tecla(K.K_e); r.frames(3)
				ok = paso_hasta(r, j, None, 60, lambda k: r.mantener(K.K_w))
				r.soltar()
		elif tid == "conquista":
			if i == 0:
				r.tecla(K.K_o); ok = paso_hasta(r, j, None, 1)
			elif i == 1:
				r.tecla(K.K_b); r.frames(2); r.tecla(K.K_RETURN); ok = paso_hasta(r, j, None, 2)
			elif i == 2:
				b = next((b for b in sim.banderas if b["dueño"] != "A"), sim.banderas[0])
				def quedarse(k):
					if k % 150 == 0 and sim.soldados[j.jid].vivo:
						acercar(j, b["pos"], 3)
				ok = paso_hasta(r, j, None, 120, quedarse)
			elif i == 3:
				r.tecla(K.K_m); ok = paso_hasta(r, j, None, 1)
		if not ok and t.i == i:
			continue
	resultado = t.terminado
	motivo = "" if resultado else f"atascado en el paso {t.i + 1}: {t.texto_actual()}"
	j.salir_partida()
	r.frames(3)
	return resultado, motivo


def main() -> int:
	from juego.interfaz import tutoriales
	from juego.interfaz.menus import Menu
	a = argparse.ArgumentParser()
	a.add_argument("--solo", default="")
	args = a.parse_args()
	r = Robot()
	r.app.pila.append(Menu(r.app, "base", []))
	fallos = 0
	for t in tutoriales.TUTORIALES:
		if args.solo and t["id"] not in args.solo.split(","):
			continue
		try:
			ok, motivo = resolver(r, t["id"])
		except Exception:
			import traceback
			ok, motivo = False, traceback.format_exc()[-1200:]
		print(f"{t['id']}: {'COMPLETADO' if ok else 'NO'} {motivo}", flush=True)
		fallos += not ok
	return 1 if fallos else 0


if __name__ == "__main__":
	sys.exit(main())
