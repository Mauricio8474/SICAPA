from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://sicapa:sicapa123@localhost:5432/sicapa_db"

    PDF_STORAGE_PATH: str = "./data/pdfs"
    SAMPLE_PATH: str = "./data/samples"
    EXPORT_PATH: str = "./data/exports"

    MAX_WORKERS: int = 4
    PDF_TEXT_MIN_CHARS: int = 50
    BATCH_CHUNK_SIZE: int = 50

    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:8501"

    THRESHOLD_MATHEMATICS: float = 50.0
    THRESHOLD_READING: float = 50.0
    THRESHOLD_ENGLISH: float = 50.0
    RISK_LOW: int = 300
    RISK_MEDIUM: int = 250

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
