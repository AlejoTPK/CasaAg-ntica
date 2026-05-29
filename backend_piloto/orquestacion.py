"""Gestor de orquestación con Human-in-the-Loop."""

import asyncio
import logging
from typing import Any

from backend_piloto.telemetry import recorder
from backend_piloto.db import async_session
from backend_piloto.modelos import Generacion

logger = logging.getLogger(__name__)

ETAPAS_SDLC = [
    "descubrimiento",
    "requerimientos",
    "arquitectura",
    "diseno_ux",
    "desarrollo",
    "bases_datos",
    "pruebas",
    "seguridad",
    "devops",
    "documentacion_auditoria",
]


class OrquestadorHitL:
    """Orquesta el flujo SDLC con pausas para validación humana."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._evento = asyncio.Event()
        self._feedback_pendiente: str | None = None
        self._entregable_anterior: str | None = None
        self._estado: dict[str, Any] = {
            "activo": False,
            "status": None,
            "etapa_actual": 0,
            "requerimiento": "",
            "entregable_actual": None,
            "decision": None,  # "aprobar" | "rechazar"
            "historial": [],
        }

    @property
    def estado(self) -> dict[str, Any]:
        return dict(self._estado)

    async def iniciar(self, requerimiento: str) -> dict[str, Any]:
        """Inicia un nuevo ciclo SDLC."""
        async with self._lock:
            if self._estado["activo"]:
                raise RuntimeError("Ya hay un flujo activo. Espera a que termine o cancélalo.")
            self._feedback_pendiente = None
            self._entregable_anterior = None
            self._estado = {
                "activo": True,
                "status": None,
                "etapa_actual": 0,
                "requerimiento": requerimiento,
                "entregable_actual": None,
                "decision": None,
                "historial": [],
            }
            self._evento.set()

        asyncio.create_task(self._ejecutar_ciclo())
        return {"status": "iniciado", "etapa": ETAPAS_SDLC[0]}

    async def _ejecutar_ciclo(self) -> None:
        """Ejecuta el ciclo paso a paso."""
        try:
            while True:
                async with self._lock:
                    if not self._estado["activo"]:
                        break
                    idx = self._estado["etapa_actual"]
                    if idx >= len(ETAPAS_SDLC):
                        self._estado["activo"] = False
                        self._estado["status"] = "completado"
                        logger.info("Ciclo SDLC completado.")
                        break
                    etapa = ETAPAS_SDLC[idx]
                    requerimiento = self._estado["requerimiento"]
                    self._evento.clear()
                    self._estado["decision"] = None
                    self._estado["entregable_actual"] = None

                logger.info("Ejecutando etapa: %s", etapa)
                recorder.iniciar(etapa, etapa)
                try:
                    from orquestador_ai.main_langgraph import ejecutar_paso

                    entregable = await asyncio.to_thread(
                        ejecutar_paso,
                        etapa,
                        requerimiento,
                        feedback=self._feedback_pendiente,
                        entregable_anterior=self._entregable_anterior,
                    )
                    self._feedback_pendiente = None
                    self._entregable_anterior = None
                except Exception as exc:
                    logger.exception("Error en etapa %s", etapa)
                    error_msg = str(exc)
                    await recorder.registrar(
                        etapa=etapa,
                        agente=etapa,
                        estado="fallido",
                        entregable_resumen=error_msg[:500],
                    )
                    async with self._lock:
                        self._estado["error"] = error_msg
                        self._estado["activo"] = False
                        self._estado["status"] = "error"
                        self._estado["entregable_actual"] = None
                    break

                async with self._lock:
                    self._estado["entregable_actual"] = {
                        "etapa": etapa,
                        "contenido": entregable,
                    }
                    self._estado["historial"].append({"etapa": etapa, "entregable": entregable})

                await recorder.registrar(
                    etapa=etapa,
                    agente=etapa,
                    estado="esperando_aprobacion",
                    entregable_resumen=str(entregable)[:500],
                )
                logger.info("Etapa %s terminada. Esperando aprobación...", etapa)
                await self._evento.wait()
                logger.info("Evento recibido. Decisión: %s", self._estado.get("decision"))

                async with self._lock:
                    if self._estado["decision"] == "rechazar":
                        logger.info("Etapa %s rechazada. Reintentando...", etapa)
                        fb = (
                            self._estado["entregable_actual"].get("feedback")
                            if self._estado["entregable_actual"]
                            else ""
                        )
                        ea_contenido = (
                            self._estado["entregable_actual"].get("contenido", "")
                            if self._estado["entregable_actual"]
                            else ""
                        )
                        await recorder.registrar(
                            etapa=etapa,
                            agente=etapa,
                            estado="rechazado",
                            metadata={"feedback": fb},
                        )
                        self._feedback_pendiente = fb
                        self._entregable_anterior = ea_contenido
                        continue
                    await recorder.registrar(
                        etapa=etapa,
                        agente=etapa,
                        estado="completado",
                    )
                    self._estado["etapa_actual"] += 1
                    self._estado["entregable_actual"] = None
        finally:
            await self._guardar_generacion()

    async def aprobar(self, feedback: str | None = None) -> dict[str, Any]:
        """Aprueba el entregable actual y avanza."""
        async with self._lock:
            if not self._estado["activo"]:
                raise RuntimeError("No hay un flujo activo.")
            if self._estado["entregable_actual"] is None:
                raise RuntimeError("No hay entregable pendiente.")
            self._estado["decision"] = "aprobar"
            self._estado["entregable_actual"]["feedback"] = feedback
            self._evento.set()
        logger.info("Aprobado por humano. Siguiente: %s", self._siguiente_etapa())
        return {"status": "aprobado", "siguiente_etapa": self._siguiente_etapa()}

    async def rechazar(self, feedback: str) -> dict[str, Any]:
        """Rechaza el entregable actual para que se rehaga."""
        async with self._lock:
            if not self._estado["activo"]:
                raise RuntimeError("No hay un flujo activo.")
            if self._estado["entregable_actual"] is None:
                raise RuntimeError("No hay entregable pendiente.")
            self._estado["decision"] = "rechazar"
            self._estado["entregable_actual"]["feedback"] = feedback
            self._evento.set()
        return {"status": "rechazado", "etapa_actual": self._estado["etapa_actual"]}

    async def _guardar_generacion(self) -> None:
        """Persiste el resultado del ciclo SDLC en la tabla de generaciones."""
        historial = self._estado.get("historial", [])
        if not historial:
            logger.warning("Sin historial para guardar.")
            return
        try:
            ultimo = historial[-1]["entregable"] if historial else ""
            resumen = ultimo[:500] if isinstance(ultimo, str) else str(ultimo)[:500]

            entregables_payload = [
                {"etapa": h["etapa"], "contenido": h["entregable"]} for h in historial
            ]

            kpis, ruta = self._extraer_metricas(historial)
            requisitos = self._extraer_requisitos(historial)
            wbs = self._generar_wbs(historial)
            diccionario = self._generar_diccionario(historial)

            generacion = Generacion(
                requerimiento=self._estado["requerimiento"][:2000],
                resumen=resumen,
                etapas_completadas=len(historial),
                resultado_final=ultimo if isinstance(ultimo, str) else str(ultimo),
                entregables=entregables_payload,
                kpis=kpis,
                ruta_accion=ruta,
                requisitos=requisitos,
                wbs=wbs,
                diccionario=diccionario,
            )
            async with async_session() as session:
                session.add(generacion)
                await session.commit()
            logger.info("Generación guardada. ID: %s", generacion.id)
        except Exception:
            logger.exception("Error al guardar generación")
            self._estado["error"] = "Error al guardar la generación en la base de datos."

    def _extraer_metricas(
        self, historial: list[dict[str, Any]]
    ) -> tuple[list[dict[str, object]] | None, list[dict[str, object]] | None]:
        """Extrae KPIs y ruta de acción del entregable de descubrimiento."""
        for h in historial:
            if h.get("etapa") == "descubrimiento":
                contenido = h.get("entregable", "")
                try:
                    import json

                    if isinstance(contenido, str):
                        limpio = contenido.strip()
                        if limpio.startswith("```"):
                            lineas = limpio.split("\n")
                            limpio = "\n".join(lineas[1:-1])
                        datos = json.loads(limpio)
                        if isinstance(datos, dict):
                            kpis = datos.get("kpis")
                            ruta = datos.get("ruta_accion")
                            return (
                                kpis if isinstance(kpis, list) else None,
                                ruta if isinstance(ruta, list) else None,
                            )
                except (json.JSONDecodeError, ValueError):
                    pass
                break
        return None, None

    def _extraer_requisitos(
        self, historial: list[dict[str, Any]]
    ) -> list[dict[str, object]] | None:
        """Extrae las historias de usuario del entregable de requerimientos."""
        for h in historial:
            if h.get("etapa") == "requerimientos":
                contenido = h.get("entregable", "")
                try:
                    import json

                    if isinstance(contenido, str):
                        limpio = contenido.strip()
                        if limpio.startswith("```"):
                            lineas = limpio.split("\n")
                            limpio = "\n".join(lineas[1:-1])
                        datos = json.loads(limpio)
                        if isinstance(datos, list):
                            return datos
                        if isinstance(datos, dict):
                            for v in datos.values():
                                if isinstance(v, list):
                                    return v
                except (json.JSONDecodeError, ValueError):
                    pass
                break
        return None

    def _generar_wbs(self, historial: list[dict[str, Any]]) -> list[dict[str, object]] | None:
        """Genera una WBS a partir de la ruta de acción y los entregables."""
        # Nivel 1: El proyecto
        proyecto: dict[str, object] = {
            "nivel": 0,
            "nombre": self._estado["requerimiento"][:80],
            "hijos": [],
        }
        for h in historial:
            if h.get("etapa") == "descubrimiento":
                contenido = h.get("entregable", "")
                try:
                    import json

                    limpio = contenido.strip()
                    if limpio.startswith("```"):
                        lineas = limpio.split("\n")
                        limpio = "\n".join(lineas[1:-1])
                    datos = json.loads(limpio) if isinstance(limpio, str) else {}
                    if isinstance(datos, dict):
                        ruta = datos.get("ruta_accion", [])
                        if isinstance(ruta, list):
                            for fase in ruta:
                                if isinstance(fase, dict):
                                    hijos_nodo: list[dict[str, object]] = []
                                    entregables = fase.get("entregables", [])
                                    if isinstance(entregables, list):
                                        for ent in entregables:
                                            hijos_nodo.append(
                                                {
                                                    "nivel": 2,
                                                    "nombre": ent,
                                                    "hijos": [],
                                                }
                                            )
                                    nodo: dict[str, object] = {
                                        "nivel": 1,
                                        "nombre": fase.get("fase", ""),
                                        "duracion": fase.get("duracion_estimada", ""),
                                        "hijos": hijos_nodo,
                                    }
                                    hijos_proyecto = proyecto.get("hijos")
                                    if isinstance(hijos_proyecto, list):
                                        hijos_proyecto.append(nodo)
                except (json.JSONDecodeError, ValueError):
                    pass
                break
        hijos = proyecto.get("hijos")
        return [proyecto] if isinstance(hijos, list) and hijos else None

    def _generar_diccionario(
        self, historial: list[dict[str, Any]]
    ) -> list[dict[str, object]] | None:
        """Genera un diccionario de términos del proyecto."""
        terminos: list[dict[str, object]] = []
        for h in historial:
            if h.get("etapa") == "descubrimiento":
                contenido = h.get("entregable", "")
                try:
                    import json

                    limpio = contenido.strip()
                    if limpio.startswith("```"):
                        lineas = limpio.split("\n")
                        limpio = "\n".join(lineas[1:-1])
                    datos = json.loads(limpio) if isinstance(limpio, str) else {}
                    if isinstance(datos, dict):
                        actores = datos.get("actores", [])
                        if isinstance(actores, list):
                            for a in actores:
                                terminos.append({"termino": str(a), "categoria": "Actor"})
                        riesgos = datos.get("riesgos", [])
                        if isinstance(riesgos, list):
                            for r in riesgos:
                                if isinstance(r, dict):
                                    terminos.append(
                                        {
                                            "termino": r.get("descripcion", ""),
                                            "categoria": "Riesgo",
                                        }
                                    )
                except (json.JSONDecodeError, ValueError):
                    pass
                break
        return terminos if terminos else None

    def _siguiente_etapa(self) -> str | None:
        idx = int(self._estado["etapa_actual"]) + 1
        if idx < len(ETAPAS_SDLC):
            return ETAPAS_SDLC[idx]
        return None


orquestador = OrquestadorHitL()
