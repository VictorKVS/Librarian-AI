# core/config.py
from pydantic import BaseSettings

class Settings(BaseSettings):
    VERSION: str = "1.0.0"
    # другие параметры...

settings = Settings()