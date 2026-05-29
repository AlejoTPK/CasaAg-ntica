"""Configuración centralizada del piloto vía variables de entorno."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    """Parámetros de ejecución cargados desde .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_port: int = 8000
    log_level: str = "INFO"

    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "casa_user"
    db_password: str = "changeme_strong_password"
    db_name: str = "casa_agentica"

    n8n_port: int = 5678
    n8n_user: str = "admin"
    n8n_password: str = "changeme_n8n_password"
    n8n_db_name: str = "n8n"

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""

    jwt_secret: str = "changeme_jwt_secret_min_32_chars!!"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    admin_username: str = "admin"
    admin_password: str = "admin123"

    modelo_llm: str = "llama-3.3-70b-versatile"
    groq_api_key: str = ""

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def database_url_sync(self) -> str:
        return (
            f"postgresql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


config = Configuracion()
