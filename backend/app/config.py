from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = (
        "postgresql+asyncpg://colsubsidio:colsubsidio@localhost:5434/colsubsidio"
    )
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "changeme"
    SELENIUM_HUB_URL: str = "http://localhost:4444/wd/hub"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
