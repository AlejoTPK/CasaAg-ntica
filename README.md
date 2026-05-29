# Casa de Software Agéntica

Piloto de gestión comercial y orquestación de agentes de IA para el ciclo completo de desarrollo de software (SDLC) con validación humana (Human-in-the-Loop).

## Stack

| Capa | Tecnología |
|------|-----------|
| Backend | FastAPI + SQLModel + asyncpg |
| Base de datos | PostgreSQL 15 + TimescaleDB |
| Frontend | Jinja2 + Tailwind CSS (CDN) + JavaScript vanilla |
| Orquestación IA | LangChain + LangGraph (Groq / OpenAI) |
| Diagramas | CSS puro (Gantt, timeline, WBS) |
| Auth | JWT (python-jose + passlib/bcrypt) |
| Rate limiting | slowapi (memory en dev, Redis en prod) |
| Migraciones | Alembic |
| Infraestructura | Docker Compose (TimescaleDB + n8n) |

## Cómo funciona

### 1. Panel de Orquestación (`/`)

Interfaz principal donde un **Gerente General** humano supervisa el ciclo SDLC:

1. **Login** con credenciales JWT (admin / admin123 por defecto)
2. Escribe un **requerimiento** en lenguaje natural
3. Click en **"Iniciar Ciclo SDLC"**
4. Los agentes de IA ejecutan las 10 etapas en secuencia:

| # | Etapa | Agente | Entregable |
|---|-------|--------|-----------|
| 1 | `descubrimiento` | Analista | KPIs, ruta de acción, viabilidad, riesgos |
| 2 | `requerimientos` | Product Owner | Historias de usuario con criterios de aceptación |
| 3 | `arquitectura` | Arquitecto | Stack, componentes, modelo de datos |
| 4 | `diseno_ux` | Diseñador UX/UI | Wireframes, flujos, componentes, guía de estilos |
| 5 | `desarrollo` | Desarrollador | Código Python/FastAPI |
| 6 | `bases_datos` | Especialista Datos | Esquema SQL, migraciones, índices |
| 7 | `pruebas` | QA | Casos de prueba funcionales |
| 8 | `seguridad` | Seguridad | Auditoría OWASP, vulnerabilidades |
| 9 | `devops` | DevOps | Docker, CI/CD, despliegue |
| 10 | `documentacion_auditoria` | Documentador | OpenAPI, manual, auditoría final |

5. Tras cada etapa, el **entregable** aparece en el panel con botones:
   - **Aprobar y Continuar** — avanza a la siguiente etapa
   - **Rechazar y Rehacer** — el agente rehace la etapa
   - **Corregir** — si escribís feedback, el botón muta a "Corregir" y el agente incorpora tus correcciones

6. Al completar las 10 etapas, el ciclo se guarda como **Generación**.

### 2. Visualización de Proyecto (`/generacion/{id}`)

Cada ciclo completado genera una página profesional con:

- **Header** con nombre, fecha, estadísticas
- **KPIs del Proyecto** — indicadores con meta, unidad y frecuencia
- **Ruta Crítica** con dos vistas:
  - **Diagrama Gantt** — barras escalonadas con duraciones reales, escala de tiempo, líneas de cuadrícula
  - **Flujo de Dependencias** — timeline vertical con nodos numerados, colores por fase, hitos y entregables
- **Requisitos** — historias de usuario en formato "Como... quiero... para..." con criterios de aceptación
- **WBS** — Work Breakdown Structure en árbol colapsable (proyecto → fases → entregables)
- **Diccionario** — tabla de términos del proyecto (actores y riesgos)
- **Entregables** — las 10 etapas con contenido completo en secciones colapsables
- **Exportar MD** — descarga el proyecto completo en formato Markdown

Todos los diagramas son **CSS puro** (sin dependencias externas), se renderizan al instante y son únicos por proyecto.

### 3. App Comercial (`/app`)

Dashboard del piloto con métricas en tiempo real:
- Contadores de clientes, productos y ventas
- Lista de ventas enriquecidas (cliente + producto)

### 4. Human-in-the-Loop

El orquestador pausa tras cada etapa y espera validación humana. El estado se transmite vía **WebSocket** con:
- Heartbeat cada 30s
- Reconexión automática con exponential backoff (1s → 30s, máx 10 intentos)
- Consola en vivo con logs de cada acción

## Requisitos

- Python 3.11+
- Docker + Docker Compose

## Configuración

```bash
cp .env.example .env
```

Editar `.env` con tus credenciales. Variables clave:

```env
# LLM (elegir uno)
GROQ_API_KEY=gsk_...          # Gratis en console.groq.com
OPENAI_API_KEY=sk-...         # Pago en platform.openai.com

# Modelo
MODELO_LLM=llama-3.3-70b-versatile   # Groq
# MODELO_LLM=gpt-4o                   # OpenAI

# Auth
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
JWT_SECRET=cambiar_en_produccion
```

## Setup completo

```bash
# 1. Infraestructura
docker compose up -d

# 2. Entorno virtual
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt

# 3. Servidor
.venv\Scripts\python -m uvicorn backend_piloto.main:app --reload --port 8000

# 4. Abrir
# http://127.0.0.1:8000
```

## Calidad de código

```bash
ruff check .         # Lint
ruff format --check . # Formato
mypy .               # Tipos
pytest tests/ -v     # Tests (16 tests)
pytest tests/ --cov=. --cov-report=term-missing  # Cobertura
```

## API

| Método | Ruta | Auth | Descripción |
|--------|------|------|------------|
| GET | `/` | No | Panel de orquestación |
| GET | `/app` | No | App comercial |
| GET | `/generacion/{id}` | No | Vista detallada de proyecto |
| GET | `/health` | No | Health check |
| POST | `/api/auth/login` | No | Login JWT |
| GET | `/api/auth/me` | Sí | Usuario autenticado |
| POST | `/api/orquestar` | Sí | Iniciar ciclo SDLC |
| POST | `/api/aprobar` | Sí | Aprobar entregable |
| POST | `/api/rechazar` | Sí | Rechazar entregable |
| GET | `/api/orquestacion/estado` | No | Estado actual del ciclo |
| GET | `/api/clientes/` | No | Listar clientes (paginado) |
| POST | `/api/clientes/` | Sí | Crear cliente |
| GET | `/api/productos/` | No | Listar productos (paginado) |
| POST | `/api/productos/` | Sí | Crear producto |
| GET | `/api/ventas/` | No | Listar ventas (paginado) |
| GET | `/api/dashboard/` | No | Métricas del piloto |
| GET | `/api/metricas/` | No | Telemetría de ejecución |
| GET | `/api/generaciones/` | No | Lista de proyectos generados |
| GET | `/api/generaciones/{id}` | No | Detalle de proyecto generado |
| WS | `/ws/orquestacion` | No | Canal WebSocket en tiempo real |

## Estructura

```
CasaAgentica/
├── backend_piloto/           # API FastAPI
│   ├── main.py               # App principal, rutas, WebSocket
│   ├── config.py             # Configuración desde .env
│   ├── db.py                 # Conexión asyncpg + SQLAlchemy
│   ├── modelos.py            # Modelos SQLModel (6 tablas)
│   ├── schemas.py            # Esquemas Pydantic + validación
│   ├── auth.py               # JWT + bcrypt
│   ├── seguridad.py          # Rate limiting (slowapi)
│   ├── middleware.py          # Request ID
│   ├── logging_config.py     # Logging rotativo
│   ├── telemetry.py          # Métricas de ejecución
│   ├── excepciones.py        # Errores del proyecto
│   ├── orquestacion.py       # Orquestador Human-in-the-Loop
│   └── rutas/                # Endpoints REST
│       ├── auth.py           # Login, registro
│       ├── clientes.py       # CRUD clientes
│       ├── productos.py      # CRUD productos
│       ├── ventas.py         # CRUD ventas
│       ├── dashboard.py      # Métricas
│       ├── metricas.py       # Telemetría
│       └── generaciones.py   # Proyectos generados
├── orquestador_ai/           # Agentes de IA
│   ├── main_langgraph.py     # Motor LLM (Groq/OpenAI)
│   ├── prompts.py            # System prompts por rol
│   └── herramientas.py       # Tools (guardar, listar)
├── templates/                # Vistas Jinja2
│   ├── orquestacion.html     # Panel principal (login + consola + control)
│   ├── app_comercial.html    # Dashboard comercial
│   └── generacion.html       # Vista detallada de proyecto
├── tests/                    # Tests (16)
│   ├── test_main.py          # Rutas HTML
│   ├── test_auth.py          # Autenticación JWT
│   ├── test_integracion.py   # Flujo CRUD completo
│   ├── test_orquestacion.py  # Endpoints SDLC
│   └── test_telemetry.py     # Métricas
├── alembic/                  # Migraciones
├── scripts/                  # Seed, init-dbs.sh, utilidades
├── logs/                     # Logs rotativos
├── docker-compose.yml        # TimescaleDB + n8n
├── requirements.txt          # Dependencias
├── .env.example              # Plantilla de configuración
└── AGENTS.md                 # Convenciones del proyecto
```

## Modelo de datos

```
clientes            — id, nombre, correo, teléfono, creado_en
productos           — id, nombre, descripción, precio, stock, creado_en
ventas              — id, código, cliente_id, producto_id, cantidad, total, estado, creado_en
metricas_ejecucion  — tiempo, id, etapa, agente, estado, duración_ms, entregable_resumen, metadata_json, creado_en
usuarios            — id, username, password_hash, rol, creado_en
generaciones        — id, requerimiento, resumen, etapas_completadas, resultado_final, entregables, kpis, ruta_accion, requisitos, wbs, diccionario, creado_en
```
