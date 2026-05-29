"""Punto de entrada de la aplicación FastAPI del piloto comercial."""

import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select

from backend_piloto.auth import get_current_user, hash_password
from backend_piloto.config import config
from backend_piloto.db import async_session, init_db
from backend_piloto.excepciones import ErrorCasaAgentes
from backend_piloto.middleware import RequestIDMiddleware
from backend_piloto.modelos import Usuario
from backend_piloto.rutas import (
    auth,
    clientes,
    dashboard,
    generaciones,
    metricas,
    productos,
    ventas,
)
from backend_piloto.seguridad import limiter

import backend_piloto.modelos  # noqa: F401

templates = Jinja2Templates(directory="templates")
logger = logging.getLogger(__name__)


class WebSocketManager:
    """Gestiona las conexiones WebSocket activas del panel de orquestación."""

    def __init__(self) -> None:
        self._conexiones: list[WebSocket] = []

    async def conectar(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._conexiones.append(websocket)

    def desconectar(self, websocket: WebSocket) -> None:
        self._conexiones.remove(websocket)

    async def broadcast(self, mensaje: dict[str, object]) -> None:
        tareas = [asyncio.create_task(ws.send_json(mensaje)) for ws in self._conexiones]
        if tareas:
            await asyncio.gather(*tareas, return_exceptions=True)


ws_manager = WebSocketManager()


async def _crear_admin_inicial() -> None:
    """Crea el usuario administrador por defecto si no existe."""
    async with async_session() as session:
        result = await session.execute(
            select(Usuario).where(Usuario.username == config.admin_username)  # type: ignore[arg-type]
        )
        if result.scalar_one_or_none() is None:
            admin = Usuario(
                username=config.admin_username,
                password_hash=hash_password(config.admin_password),
                rol="admin",
            )
            session.add(admin)
            await session.commit()
            logger.info("Usuario admin creado.")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Controla el ciclo de vida de la aplicación."""
    from backend_piloto.logging_config import configurar_logging

    configurar_logging(config.log_level)
    logger.info("Iniciando aplicación...")
    await init_db()
    logger.info("Base de datos inicializada.")
    if config.app_env in ("development", "test"):
        from scripts.seed import seed

        await seed()
    await _crear_admin_inicial()
    yield
    logger.info("Apagando aplicación...")


app = FastAPI(
    title="Casa de Software Agéntica",
    description="Piloto de gestión comercial y orquestación de agentes.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if config.app_env == "development" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=500)

app.add_middleware(RequestIDMiddleware)

app.state.limiter = limiter

app.include_router(auth.router)
app.include_router(clientes.router)
app.include_router(productos.router)
app.include_router(ventas.router)
app.include_router(dashboard.router)
app.include_router(metricas.router)
app.include_router(generaciones.router)


@app.get("/generacion/{generacion_id}", response_class=HTMLResponse)
async def ver_generacion(request: Request, generacion_id: int) -> HTMLResponse:
    """Renderiza la vista detallada de un proyecto generado."""
    return templates.TemplateResponse(request, "generacion.html")


@app.exception_handler(ErrorCasaAgentes)
async def manejador_excepciones_casa(
    request: Request,
    exc: ErrorCasaAgentes,
) -> JSONResponse:
    """Maneja excepciones del dominio de Casa de Software Agéntica."""
    logger.error("Error del dominio: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": str(exc), "tipo": exc.__class__.__name__},
    )


@app.get("/", response_class=HTMLResponse)
async def panel_orquestacion(request: Request) -> HTMLResponse:
    """Sirve el panel de orquestación del Gerente General."""
    return templates.TemplateResponse(request, "orquestacion.html")


@app.get("/app", response_class=HTMLResponse)
async def app_comercial(request: Request) -> HTMLResponse:
    """Sirve la aplicación comercial generada por los agentes."""
    return templates.TemplateResponse(request, "app_comercial.html")


@app.get("/api/orquestacion/estado")
async def estado_orquestacion() -> dict[str, object]:
    """Retorna el estado actual del ciclo SDLC en ejecución."""
    from backend_piloto.orquestacion import orquestador

    return orquestador.estado


@app.post("/api/orquestar")
async def disparar_orquestacion(
    payload: dict[str, str],
    _user: Usuario = Depends(get_current_user),
) -> dict[str, object]:
    """Recibe un requerimiento y dispara el ciclo SDLC con pausas humanas."""
    from backend_piloto.orquestacion import orquestador

    requerimiento = payload.get("requerimiento", "")
    if not requerimiento:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El campo 'requerimiento' es obligatorio.",
        )
    try:
        resultado = await orquestador.iniciar(requerimiento)
        return resultado
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except Exception as e:
        logger.exception("Error en orquestación")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Fallo en orquestación: {e!s}",
        )


@app.post("/api/aprobar")
async def aprobar_entregable(
    payload: dict[str, object] | None = None,
    _user: Usuario = Depends(get_current_user),
) -> dict[str, object]:
    """Aprueba el entregable actual y avanza a la siguiente etapa."""
    from backend_piloto.orquestacion import orquestador

    try:
        feedback_raw = payload.get("feedback") if payload else None
        feedback = str(feedback_raw) if feedback_raw else None
        return await orquestador.aprobar(feedback)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )


@app.post("/api/rechazar")
async def rechazar_entregable(
    payload: dict[str, object],
    _user: Usuario = Depends(get_current_user),
) -> dict[str, object]:
    """Rechaza el entregable actual para que el agente lo rehaga."""
    from backend_piloto.orquestacion import orquestador

    feedback_raw = payload.get("feedback", "")
    feedback = str(feedback_raw)
    if not feedback.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El campo 'feedback' es obligatorio para rechazar.",
        )
    try:
        return await orquestador.rechazar(feedback)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )


@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check() -> dict[str, str]:
    """Verifica que la aplicación esté operativa."""
    return {"status": "ok", "servicio": "casa-agentica"}


@app.websocket("/ws/orquestacion")
async def websocket_orquestacion(websocket: WebSocket) -> None:
    """Endpoint WebSocket para la consola de orquestación en tiempo real."""
    await ws_manager.conectar(websocket)
    try:
        while True:
            try:
                datos = await asyncio.wait_for(websocket.receive_json(), timeout=30)
            except asyncio.TimeoutError:
                await websocket.send_json({"tipo": "ping"})
                continue
            tipo = datos.get("tipo")
            if tipo == "estado":
                from backend_piloto.orquestacion import orquestador

                await websocket.send_json({"tipo": "estado", "data": orquestador.estado})
            else:
                await ws_manager.broadcast(
                    {
                        "tipo": "eco",
                        "origen": "servidor",
                        "payload": datos,
                    }
                )
    except WebSocketDisconnect:
        ws_manager.desconectar(websocket)
        logger.info("Cliente WebSocket desconectado")
