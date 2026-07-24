import os

class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql://postgres:postgres@db:5432/network_monitoring"
    )
    API_KEY: str = os.getenv("API_KEY", "dev-api-key")
    PROJECT_NAME: str = "Internet Connection Monitor"

settings = Settings()
