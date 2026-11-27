from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

    db_user_name: str
    db_password: str
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "ecommmerce"
    # Set DB_SSL=true for hosted Postgres such as AWS RDS
    db_ssl: bool = False

    # for jwt
    secret_key: SecretStr
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30


settings = Settings()
