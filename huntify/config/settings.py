# huntify/config/settings.py
from dotenv import load_dotenv
import os

load_dotenv()

class Settings:
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY")

settings = Settings()
