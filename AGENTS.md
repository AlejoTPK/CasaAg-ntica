# AGENTS.md — Casa de Software Agéntica

## Restricciones absolutas

- **Package manager: `pnpm` exclusivamente.** Nunca usar npm, yarn ni bun. Todo script del
  `package.json` se ejecuta con `pnpm`. No agregar `package-lock.json` ni `yarn.lock` al repo.
- **Ningún elemento de TanStack.** Está prohibido usar TanStack Router, TanStack Query
  (React Query), TanStack Table, TanStack Form ni cualquier otro paquete del ecosistema
  `@tanstack/*`. El frontend se sirve desde FastAPI con Jinja2 + Tailwind CSS (CDN) y
  Alpine.js o htmx si se requiere interactividad cliente.

## Comandos del proyecto

```bash
# Entorno virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/macOS
pip install -r requirements.txt

# Levantar infraestructura
docker compose up -d             # Postgres+TimescaleDB, n8n, Redis
docker compose down              # Detener servicios
docker compose logs -f           # Ver logs en vivo

# Servidor de desarrollo
uvicorn backend_piloto.main:app --reload --port 8000

# Calidad de código
ruff check .                     # Lint rápido (todo el proyecto)
ruff check orquestador_ai/       # Lint de un módulo
ruff format --check .            # Verificar formato sin modificar
ruff format .                    # Formatear automáticamente
mypy .                           # Chequeo de tipos

# Tests
pytest                                              # Todos los tests
pytest tests/ -v                                    # Verboso, todos
pytest tests/test_orquestador.py                    # Archivo individual
pytest tests/test_orquestador.py::test_flujo_sdlc   # Test específico
pytest tests/ -k "test_flujo"                       # Por nombre
pytest tests/ --cov=. --cov-report=term-missing     # Con cobertura
```

## Requisitos del proyecto

Ubicación: `requirements.txt`
- fastapi, uvicorn[standard]
- langgraph, langchain-core, langchain-openai
- asyncpg, sqlmodel
- jinja2
- python-dotenv
- ruff, mypy, pytest, pytest-cov, pytest-asyncio (dev)

## Estilo de código — Python 3.11+

### Formato
- Largo de línea: 100 caracteres.
- Indentación: 4 espacios, no tabs.
- Strings: comillas dobles `"`. Strings multilínea: triple-double `"""`.
- f-strings siempre que sea posible (no `.format()` ni `%`).
- El formateador es **ruff** (`ruff format`). Configurar `pyproject.toml` con `line-length = 100`.
- Coma al final de listas/dicts multilínea (trailing comma).
- Archivos terminan con un salto de línea (`\n`).
- Sin espacios al final de las líneas (trailing whitespace).

### Imports
- Orden: stdlib → terceros → módulos del proyecto, cada bloque separado por línea en blanco.
- Imports absolutos, no relativos.
- Sin wildcards (`from modulo import *`).
- Preferir `import modulo` sobre `from modulo import clase` cuando haya ambigüedad.

```python
import asyncio
from pathlib import Path

from fastapi import FastAPI, WebSocket
from langgraph.graph import StateGraph, START, END

from orquestador_ai.prompts import PROMPTS
from backend_piloto.db import get_db
```

### Tipado
- **Siempre** anotar parámetros y retornos de funciones públicas.
- Usar `str | None` en vez de `Optional[str]`.
- Usar `list[dict]` en vez de `List[Dict]` (builtins genéricos, Python 3.11+).
- Agentes de IA: tipar los IO como `dict[str, Any]` para los entregables.

```python
def ejecutar_agente(nombre: str, contexto: dict[str, object]) -> dict[str, object] | None:
    ...

async def conectar_websocket(ws: WebSocket, session_id: str) -> None:
    ...
```

### Nomenclatura
- Archivos: `snake_case.py`
- Clases: `PascalCase` (ej. `AgenteAnalista`, `GestorCrew`)
- Funciones y variables: `snake_case` (ej. `generar_requerimientos`, `cliente_id`)
- Constantes: `UPPER_SNAKE_CASE` (ej. `MAX_REINTENTOS`, `MODELO_LLM`)
- Variables privadas: prefijo `_` (ej. `_cache_interno`, `_validar_token`)
- Rutas de API: `kebab-case` en los endpoints (ej. `/api/ventas-diarias`)
- Tablas de BD: `snake_case` plural (ej. `clientes`, `productos`, `ventas`)

### Estructura de módulos
- Cada paquete tiene `__init__.py` que exporta su interfaz pública.
- `__init__.py` contiene imports planos para que el consumidor no sepa la estructura interna.
- Modelos de BD en `modelos.py`, rutas en `rutas/`, lógica de negocio en archivos descriptivos.

### Manejo de errores
- Excepciones propias heredando de una clase base del proyecto (`ErrorCasaAgentes`).
- FastAPI: usar `HTTPException` con status code y detail descriptivo.
- Agentes LangChain/LangGraph: capturar fallos de API y retornar dict con `{"error": str(e), "status": "fallido"}`.
- WebSockets: capturar `WebSocketDisconnect` y limpiar sesión.
- Logs con `logging` del stdlib, nivel `INFO` en producción, `DEBUG` en desarrollo.
- Nunca `except:` sin especificar el tipo. Al mínimo, `except Exception:`.

```python
class ErrorCasaAgentes(Exception):
    """Base para errores del proyecto."""

class ErrorEjecucionAgente(ErrorCasaAgentes):
    """Un agente falló al ejecutar su tarea."""

class ErrorValidacionEntregable(ErrorCasaAgentes):
    """El entregable de un agente no pasó validación."""
```

### Docstrings y comentarios
- **No se agregan comentarios redundantes.** El código debe ser autoexplicativo.
- Solo comentar el "por qué", nunca el "qué".
- Docstrings solo para funciones públicas y clases, en español, estilo Google.
- No documentar parámetros obvios. Solo los no triviales o restrictivos.

```python
def orquestar_flujo_sdlc(requerimiento: str) -> dict[str, object]:
    """Ejecuta el ciclo completo de desarrollo con agentes de IA.

    Args:
        requerimiento: Descripción en lenguaje natural del feature a construir.
    """
```

### Async / Await
- FastAPI y WebSockets son asíncronos. Usar `async def` para endpoints y handlers.
- Operaciones de BD: usar `asyncpg` con pool de conexiones, no bloqueante.
- Llamadas LLM (LangChain) son síncronas; envolver en `asyncio.to_thread()` o usar `run_in_executor` para no bloquear el event loop.
- Nunca mezclar `asyncio` con `time.sleep()` — usar `asyncio.sleep()`.

### Configuración
- Variables de entorno en `.env`, cargadas con `python-dotenv`.
- Sin valores hardcodeados en el código; todo parametrizable por entorno.
- `.env` está en `.gitignore`; se provee `.env.example` como plantilla.

### Git
- Commits atómicos, en español imperativo: `"Agrega endpoint de ventas"`, `"Corrige validación de WebSocket"`.
- Ramas: `feature/descripcion-breve`, `fix/descripcion-breve`.
- `main` siempre deployable.
- No commitear `.venv/`, `__pycache__/`, `*.pyc`, `node_modules/`, `.env`.
