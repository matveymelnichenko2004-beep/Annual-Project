from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    dsn: SecretStr | None = Field(default=None, validation_alias="DATABASE_URL")
    db_host: str = "localhost"
    db_port: int = 5432
    postgres_db: str = "key_rate"
    postgres_user: str = "keyrate"
    postgres_password: SecretStr | None = None
    jwt_secret: SecretStr = Field(min_length=32)
    jwt_expire_minutes: int = Field(default=30, gt=0)

    @property
    def database_url(self) -> str:
        if self.dsn:
            return self.dsn.get_secret_value()
        if not self.postgres_password:
            raise ValueError("Set DATABASE_URL or POSTGRES_PASSWORD")
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.postgres_db,
        ).render_as_string(hide_password=False)


settings = Settings()
