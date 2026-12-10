"""Lo que acompaña a la persona durante la partida para aprender (1.4.0):

- **Repetir la última orden o instrucción** (acción ``repetir_instruccion``, Mayúsculas K): el paso del tutorial, el
  objetivo de la misión o de la campaña con su briefing, o la última orden recibida por radio.
- **Pedir una pista** (acción ``pista``, Mayúsculas O) y **pistas proactivas**: si lleva un rato sin avanzar
  (Opciones, Avisos, «Dar una pista si llevas un rato sin avanzar»), se dice una pista según lo que pasa: el tutorial,
  un objetivo lejano, algo que corta el paso, la bandera que falta... Los textos están en data/datos/aprendizaje.json.
- **Dificultad adaptativa** (juego/ia/adaptativa.py): dice cada cambio y guarda el nivel en el perfil para la próxima.
- **Ayudas que se retiran** al mejorar (juego/simulacion/aprendizaje.py): al acabar la partida.
- **Registro para probadores** (juego/nucleo/registro_pruebas.py): inicio y fin de la partida, tiempo hasta cada
  objetivo, muertes y su causa, uso de las ayudas y pistas dadas.

PantallaJuego solo llama a ``al_accion``, ``al_evento`` y ``actualizar``; nada de aquí rompe la partida si falla.
"""
from __future__ import annotations

import math

from ..nucleo import registro, registro_pruebas
from ..nucleo.i18n import tr
from ..simulacion import aprendizaje

log = registro.log("guia")
ORDENES_RADIO = ("ataque", "defended", "retirada", "cubridme", "subid", "bandera_peligro", "apoyo_aereo", "artilleria")
AYUDAS = ("contactos", "escaner", "baliza", "donde", "tramo", "directo", "encarar_tramo", "objetivo", "brujula", "estado", "banderas", "marcador",
		  "vehiculos_cerca", "explorar_mapa", "blanco_sig", "encarar", "girar_atacante", "historial_sonidos", "ayuda", "acciones", "repetir",
		  "repetir_instruccion", "pista")


class GuiaPartida:
	def __init__(self, juego):
		self.j = juego
		self.instruccion = ""                 # el texto de la última instrucción u orden
		if juego.info.get("briefing"):
			self.instruccion = str(juego.info["briefing"])
		self.t_activo = 0.0                   # segundos con la partida delante y sin pausa
		self.t_progreso = 0.0
		self.mejor_dist = None
		self.paso_tutorial = None
		self.pos_previa = None
		self.bloqueos: list[float] = []
		self.usos: dict[str, int] = {}
		self.pistas = 0
		self.caidas = 0
		self.t_objetivo = 0.0
		self.iniciada = False
		self.terminada = False

	# ------------------------------------------------------------------ utilidades
	def _decir(self, texto: str, interrumpir: bool = True, prioridad: int = 3) -> None:
		if texto:
			self.j.app.voz.decir(texto, interrumpir, prioridad, 20)

	def _local(self) -> bool:
		return not getattr(self.j.f, "en_red", False)

	def _sim(self):
		return getattr(self.j.f, "sim", None)

	# ------------------------------------------------------------------ teclas
	def al_accion(self, aid: str) -> None:
		try:
			if aid in AYUDAS:
				self.usos[aid] = self.usos.get(aid, 0) + 1
			if aid == "repetir_instruccion":
				self.repetir_instruccion()
			elif aid == "pista":
				self.dar_pista(pedida=True)
		except Exception:
			log.exception("Fallo en la guía de la partida")

	def texto_instruccion(self) -> str:
		j = self.j
		if j.tutorial is not None:
			return j.tutorial.texto_actual()
		m = j.estado.get("mision")
		if m and m.get("objetivo") and not self.instruccion:
			return tr("Objetivo {i} de {t}: {o}").format(i=m.get("indice", 0) + 1, t=m.get("total", 1), o=m["objetivo"])
		return self.instruccion

	def repetir_instruccion(self) -> None:
		txt = self.texto_instruccion()
		if txt:
			self._decir(tr("Última instrucción: {t}").format(t=txt))
		else:
			self._decir(tr("No hay ninguna instrucción todavía. {o}").format(o=self.j._texto_objetivo()))

	# ------------------------------------------------------------------ eventos
	def al_evento(self, e: dict) -> None:
		try:
			self._evento(e)
		except Exception:
			log.exception("Fallo en la guía al tratar un evento")

	def _evento(self, e: dict) -> None:
		j = self.j
		t = e.get("tipo")
		yo = j.yo or {}
		if t == "mision_objetivo":
			self.instruccion = tr("Objetivo {i} de {n}: {d}").format(i=e.get("indice", 0) + 1, n=e.get("total", 1), d=e.get("descripcion", ""))
			self._progreso()
		elif t == "mision_hecho":
			registro_pruebas.evento("objetivo", segundos=round(self.t_activo - self.t_objetivo, 1), indice=e.get("indice"))
			self.t_objetivo = self.t_activo
			self._progreso()
		elif t == "radio" and e.get("quien") != j.jid and e.get("quien_equipo", yo.get("equipo")) == yo.get("equipo"):
			clave = str(e.get("mensaje", ""))
			if clave.startswith("orden_") or clave in ORDENES_RADIO:
				from .juego import texto_radio
				self.instruccion = tr("Orden por radio de {q}: {m}").format(q=e.get("quien_nombre", ""), m=texto_radio(clave))
		elif t == "bandera" and e.get("estado") == "capturada" and e.get("equipo") == yo.get("equipo"):
			self._progreso()
		elif t == "muerte":
			if e.get("victima") == j.jid:
				causa = e.get("arma") or ""
				if causa == "caida":
					self.caidas += 1
				registro_pruebas.evento("muerte", causa=causa, segundos=round(self.t_activo, 1))
			elif e.get("asesino") == j.jid:
				self._progreso()
		elif t == "bloqueado" and e.get("quien", j.jid) == j.jid:
			self.bloqueos.append(self.t_activo)
		elif t == "aparicion" and e.get("quien") == j.jid:
			self._progreso()

	def _progreso(self) -> None:
		self.t_progreso = self.t_activo
		self.mejor_dist = None

	# ------------------------------------------------------------------ cada fotograma
	def actualizar(self, dt: float) -> None:
		try:
			self._actualizar(dt)
		except Exception:
			log.exception("Fallo en la guía de la partida")

	def _actualizar(self, dt: float) -> None:
		j = self.j
		if not self.iniciada:
			self.iniciada = True
			self._al_empezar()
		arriba = bool(j.app.pila) and j.app.pila[-1] is j
		if j.estado.get("terminada"):
			if not self.terminada:
				self.terminada = True
				self._al_terminar()
			return
		if not arriba or getattr(j.f, "pausada", False) or getattr(j, "_pausa_evento", False):
			return
		self.t_activo += dt
		self._adaptativa()
		if j.tutorial is not None and j.tutorial.i != self.paso_tutorial:
			if self.paso_tutorial is not None:
				registro_pruebas.evento("objetivo", tutorial=j.tutorial.d.get("id"), paso=self.paso_tutorial + 1,
										segundos=round(self.t_activo - self.t_objetivo, 1))
				self.t_objetivo = self.t_activo
			self.paso_tutorial = j.tutorial.i
			self.instruccion = j.tutorial.texto_actual()
			self._progreso()
		yo = j.yo or {}
		if not yo.get("vivo"):
			self.t_progreso = self.t_activo
			return
		m = j.estado.get("mision")
		if m and m.get("pos") and yo.get("pos"):
			d = math.dist(yo["pos"][:2], m["pos"][:2])
			if self.mejor_dist is None or d < self.mejor_dist - 15:
				if self.mejor_dist is not None:
					self.t_progreso = self.t_activo
				self.mejor_dist = d
		minutos = float(j.cfg.obtener("avisos.pistas_contextuales", 3) or 0)
		if minutos > 0 and self.t_activo - self.t_progreso > minutos * 60:
			self.t_progreso = self.t_activo
			self.dar_pista()

	# ------------------------------------------------------------------ pistas
	def elegir_pista(self) -> tuple[str, str]:
		"""(clave, texto) de la pista que viene al caso ahora."""
		j = self.j
		yo = j.yo or {}
		if j.tutorial is not None and not j.tutorial.terminado:
			return "tutorial", aprendizaje.pista("tutorial", paso=j.tutorial.texto_actual())
		self.bloqueos = [t for t in self.bloqueos if self.t_activo - t < 20]
		if len(self.bloqueos) >= 3:
			return "bloqueado", aprendizaje.pista("bloqueado")
		if j.contexto() in ("vehiculo", "avion"):
			return "vehiculo", aprendizaje.pista("vehiculo")
		m = j.estado.get("mision")
		if m and m.get("pos") and yo.get("pos"):
			from . import ayudas
			donde = ayudas.relativa(j.oyente(), j.rumbo_oyente(), m["pos"])
			clave = "objetivo_con_baliza" if j.baliza is not None else "objetivo_sin_baliza"
			return clave, aprendizaje.pista(clave, donde=donde)
		pos = yo.get("pos")
		if pos and self.pos_previa and math.dist(pos[:2], self.pos_previa[:2]) < 5:
			self.pos_previa = list(pos)
			return "quieto", aprendizaje.pista("quieto")
		self.pos_previa = list(pos) if pos else None
		modo = j.estado.get("modo")
		if modo in ("conquista", "equipos", "entrenamiento"):
			return modo, aprendizaje.pista(modo)
		return "ninguna", aprendizaje.pista("ninguna")

	def dar_pista(self, pedida: bool = False) -> None:
		clave, txt = self.elegir_pista()
		if not txt:
			return
		self.pistas += 1
		registro_pruebas.evento("pista", clave=clave, pedida=pedida, segundos=round(self.t_activo, 1))
		if pedida:
			self._decir(txt)
		else:
			self.j.app.voz.aviso(txt, 2, 15)

	# ------------------------------------------------------------------ dificultad adaptativa
	def _adaptativa(self) -> None:
		ia = getattr(self._sim(), "ia", None)
		ad = getattr(ia, "adaptativa", None)
		if ad is None:
			return
		if not getattr(self, "_nivel_puesto", False):
			self._nivel_puesto = True
			nivel = float((self.j.cfg.obtener("perfil", {}) or {}).get("ajuste_ia", 0.0) or 0.0)
			if nivel:
				ad.nivel = max(-ad.margen, min(ad.margen, nivel))
				ia._perfiles.clear()
		while ad.avisos:
			tipo, nivel = ad.avisos.pop(0)
			registro_pruebas.evento("dificultad_adaptativa", cambio=tipo, nivel=nivel)
			self.j.app.voz.aviso(aprendizaje.aviso_adaptativa(tipo), 1, 10)

	# ------------------------------------------------------------------ inicio y fin
	def _al_empezar(self) -> None:
		j = self.j
		sim = self._sim()
		opciones = getattr(sim, "opciones", {}) or {}
		registro_pruebas.evento("partida_inicio", mapa=getattr(j.mapa, "id", "") or getattr(j.mapa, "nombre", ""), modo=j.estado.get("modo", ""),
								dificultad=opciones.get("dificultad", ""), en_red=not self._local(),
								tutorial=(j.tutorial.d.get("id") if j.tutorial is not None else None), mision=j.info.get("mision_id"),
								campana=(j.info.get("campana") or {}).get("id"))

	def _al_terminar(self) -> None:
		j = self.j
		yo = j.yo or {}
		victoria = bool(j.estado.get("ganador")) and j.estado.get("ganador") == yo.get("equipo")
		ad = getattr(getattr(self._sim(), "ia", None), "adaptativa", None)
		registro_pruebas.evento("partida_fin", victoria=victoria, motivo=j.estado.get("motivo", ""), segundos=round(self.t_activo, 1),
								bajas=yo.get("bajas", 0), muertes=yo.get("muertes", 0), caidas=self.caidas, ayudas=dict(self.usos), pistas=self.pistas,
								nivel_adaptativo=(ad.nivel if ad is not None else None))
		if ad is not None:
			p = j.cfg.obtener("perfil", {}) or {}
			p["ajuste_ia"] = ad.nivel
			j.cfg.poner("perfil", p)
		if self._local() and j.tutorial is None:
			avisos = aprendizaje.tras_partida(j.cfg, {"victoria": victoria, "bajas": yo.get("bajas", 0), "caidas": self.caidas})
			for a in avisos:
				registro_pruebas.evento("ayuda_retirada", aviso=a)
				j.app.voz.decir(a, False, 2, 40)
