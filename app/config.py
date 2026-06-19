from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    amap_web_key: str = ""
    amap_js_key: str = ""
    amap_js_security: str = ""
    default_city: str = "上海"
    database_url: str = "sqlite:///./housesearch.db"
    crawl_delay: float = 3.0


settings = Settings()
