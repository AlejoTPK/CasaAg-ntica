"""Configuración de rate limiting con slowapi."""

try:
    from slowapi import Limiter
    from slowapi.util import get_remote_address

    _slowapi_ok = True
except ImportError:
    _slowapi_ok = False

    def get_remote_address() -> str:  # type: ignore[misc]
        return "127.0.0.1"

    class Limiter:  # type: ignore[no-redef]
        def __init__(self, **_kwargs: object) -> None:
            pass

        def limit(self, _key: str):  # type: ignore[no-untyped-def]
            return lambda f: f


_storage_uri = "memory://"

limiter = Limiter(key_func=get_remote_address, storage_uri=_storage_uri)

__all__ = ["limiter"]
