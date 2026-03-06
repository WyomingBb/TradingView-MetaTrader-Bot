from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    webhook_secret: str

    telegram_bot_token: str
    telegram_chat_id: str

    mt5_mode: str = "dry_run"  # native | linux_bridge | dry_run

    mt5_login: int = 0
    mt5_password: str = ""
    mt5_server: str = ""
    mt5_path: str = ""

    mt5_bridge_host: str = "127.0.0.1"
    mt5_bridge_port: int = 18812

    default_deviation: int = 20
    default_magic: int = 555123


settings = Settings()
