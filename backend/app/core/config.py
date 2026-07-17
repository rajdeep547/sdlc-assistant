from pydantic_settings import BaseSettings
from typing import Optional, List

class Settings(BaseSettings):
    # Server
    APP_NAME: str = "AI SDLC Assistant"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = "postgresql://sdlc_user:sdlc_pass@localhost:5433/sdlc_db"
    
    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Groq AI Configuration - Updated model
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.3-70b-versatile"  # ← Make sure this line is indented properly
    GROQ_TEMPERATURE: float = 0.7
    GROQ_MAX_TOKENS: int = 3000
    
    # CORS
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173"
    ]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

settings = Settings()