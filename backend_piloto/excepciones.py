"""Excepciones personalizadas del proyecto."""


class ErrorCasaAgentes(Exception):
    """Base para errores del proyecto."""


class ErrorEjecucionAgente(ErrorCasaAgentes):
    """Un agente falló al ejecutar su tarea."""


class ErrorValidacionEntregable(ErrorCasaAgentes):
    """El entregable de un agente no pasó validación."""
