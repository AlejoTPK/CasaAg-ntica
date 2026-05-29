"""Utilidades de telemetría para el orquestador de agentes."""

import time

from backend_piloto.db import async_session
from backend_piloto.modelos import MetricaEjecucion


class TelemetryRecorder:
    """Registra métricas de ejecución de etapas del ciclo SDLC."""

    def __init__(self) -> None:
        self._start_times: dict[str, float] = {}

    def iniciar(self, etapa: str, agente: str) -> None:
        """Marca el inicio de una etapa para cálculo de duración."""
        self._start_times[f"{etapa}:{agente}"] = time.perf_counter()

    async def registrar(
        self,
        etapa: str,
        agente: str,
        estado: str,
        entregable_resumen: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> None:
        """Persiste una métrica de ejecución en la base de datos."""
        key = f"{etapa}:{agente}"
        start = self._start_times.pop(key, None)
        duracion_ms = int((time.perf_counter() - start) * 1000) if start is not None else None

        from backend_piloto.modelos import _utc_now

        metrica = MetricaEjecucion(
            tiempo=_utc_now(),
            etapa=etapa,
            agente=agente,
            estado=estado,
            duracion_ms=duracion_ms,
            entregable_resumen=entregable_resumen,
            metadata_json=metadata,
        )

        async with async_session() as session:
            session.add(metrica)
            await session.commit()


recorder = TelemetryRecorder()
