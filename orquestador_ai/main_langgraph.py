"""Motor de orquestación con LangChain LLM (Groq) para el ciclo SDLC."""

import os
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from orquestador_ai.prompts import PROMPTS

load_dotenv()

MODELO_LLM: str = os.getenv("MODELO_LLM", "llama-3.3-70b-versatile")
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

_descripciones: dict[str, str] = {
    "descubrimiento": "Analiza el problema de negocio y genera un documento estructurado con KPIs, ruta de acción, viabilidad y riesgos.",
    "requerimientos": "Transforma el documento de problema en historias de usuario claras con criterios de aceptación.",
    "arquitectura": "Diseña la solución técnica que satisfaga las historias de usuario.",
    "diseno_ux": "Diseña la experiencia de usuario: wireframes, flujos de pantalla, componentes UI y guía de estilos.",
    "desarrollo": "Genera el código fuente completo (Python/FastAPI) según la arquitectura y diseño UX aprobados.",
    "bases_datos": "Diseña el esquema de base de datos, migraciones SQL, índices y constraints.",
    "pruebas": "Genera casos de prueba funcionales, unitarios y de integración según los criterios de aceptación.",
    "seguridad": "Audita el código y la arquitectura en busca de vulnerabilidades y propone mitigaciones.",
    "devops": "Genera la configuración de despliegue: Dockerfile, docker-compose, CI/CD y variables de entorno.",
    "documentacion_auditoria": "Documenta la API en OpenAPI, redacta manual de usuario y genera informe de auditoría final.",
}

_resultados: dict[str, str] = {
    "descubrimiento": "Documento JSON con: resumen, objetivos, alcance, actores, viabilidad, kpis (lista), ruta_accion (fases), riesgos, recomendaciones.",
    "requerimientos": "Lista de historias de usuario en formato JSON con criterios de aceptación.",
    "arquitectura": "Diseño técnico en JSON: stack, componentes, modelo de datos, seguridad.",
    "diseno_ux": "Documento JSON con: wireframes (descripción textual), flujos de pantalla, componentes UI, guía de estilos.",
    "desarrollo": "Código fuente en bloques markdown listo para copiar y pegar.",
    "bases_datos": "Esquema SQL con tablas, índices, constraints y migraciones.",
    "pruebas": "Lista de casos de prueba en JSON: precondición, pasos, resultado_esperado, tipo.",
    "seguridad": "Informe de auditoría de seguridad en JSON: vulnerabilidades, severidad, mitigación.",
    "devops": "Archivos de configuración: Dockerfile, docker-compose.yml, .env.example, GitHub Actions.",
    "documentacion_auditoria": "Documento en markdown con: documentación OpenAPI, manual de usuario, y auditoría final (puntuación 1-10 por área).",
}


def ejecutar_paso(
    etapa: str,
    requerimiento: str,
    feedback: str | None = None,
    entregable_anterior: str | None = None,
) -> str:
    """Ejecuta una única etapa del SDLC vía Groq y retorna el entregable."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY no configurada. "
            "Obtén una key gratuita en https://console.groq.com y "
            "configura la variable de entorno antes de ejecutar el flujo SDLC."
        )

    llm = ChatOpenAI(
        model=MODELO_LLM,
        api_key=api_key,  # type: ignore[arg-type]
        base_url=GROQ_BASE_URL,
        temperature=0.3,
        max_tokens=4096,  # type: ignore[call-arg]
    )

    descripcion = _descripciones.get(etapa, requerimiento)
    resultado_esperado = _resultados.get(etapa, "Entregable de texto plano.")
    prompt_sistema = PROMPTS.get(etapa, PROMPTS["analista"])

    tarea = (
        f"Tarea: {descripcion}\n\n"
        f"Formato esperado del entregable: {resultado_esperado}\n\n"
        f"Contexto del proyecto:\n{requerimiento}"
    )

    if feedback:
        tarea += f"\n\nCORRECCIONES DEL REVISOR (incorpora todas estas mejoras):\n{feedback}"
        if entregable_anterior:
            tarea += (
                f"\n\nENTREGABLE ANTERIOR (debes mejorarlo según las correcciones):\n"
                f"{entregable_anterior[:3000]}"
            )

    messages = [
        SystemMessage(content=prompt_sistema),
        HumanMessage(content=tarea),
    ]

    response = llm.invoke(messages)
    return str(response.content)


async def orquestar_flujo(requerimiento: str) -> dict[str, Any]:
    """Wrapper asíncrono para ejecutar el flujo completo sin pausas."""
    import asyncio

    resultado = await asyncio.to_thread(ejecutar_paso, "descubrimiento", requerimiento)
    return {"resultado": resultado, "status": "completado"}
