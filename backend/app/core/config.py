from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    app_name: str = "PredictiveOps API"
    database_url: str = "sqlite:///./predictiveops.db"
    secret_key: str = "CHANGE_THIS_SECRET_KEY_BEFORE_DEPLOYMENT"
    access_token_minutes: int = 720
    cors_origins: str = "http://localhost:5173"
    model_dir: str = "./artifacts"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
settings = Settings()
