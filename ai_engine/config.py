import os
from pathlib import Path
from dotenv import load_dotenv


# Main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# .env file location
ENV_PATH = BASE_DIR / ".env"

# Load environment variables
load_dotenv(dotenv_path=ENV_PATH)


# Get Groq API key
GROQ_API_KEY = os.getenv("GROQ_API_KEY")


# Groq model
MODEL_NAME = "openai/gpt-oss-20b"


if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY is not set. Please check your .env file."
    )