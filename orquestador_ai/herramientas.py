"""Herramientas utilitarias disponibles para los agentes de IA."""

import json
from pathlib import Path
from typing import Any

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent


def guardar_archivo(payload: str) -> str:
    """Guarda contenido de texto en un archivo del proyecto."""
    datos: dict[str, Any] = json.loads(payload)
    ruta = RAIZ_PROYECTO / datos["ruta"]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(datos["contenido"], encoding="utf-8")
    return f"Archivo guardado en {ruta}"


def listar_directorio(payload: str) -> str:
    """Lista archivos y carpetas de una ruta relativa al proyecto."""
    datos: dict[str, Any] = json.loads(payload)
    ruta = RAIZ_PROYECTO / datos.get("ruta", ".")
    items = [str(p.relative_to(RAIZ_PROYECTO)) for p in ruta.rglob("*")]
    return json.dumps(items, indent=2)
