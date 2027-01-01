import os
from pathlib import Path
from dotenv import load_dotenv

# Find the project folder: config.py is inside the app folder.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from the project's .env file.
load_dotenv(BASE_DIR / ".env")

# Read the API key and the secret used to sign JWTs.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
JWT_SECRET = os.getenv("JWT_SECRET")

# Use a local SQLite database by default.
default_db = f"sqlite:///{(BASE_DIR / 'data' / 'cueask.db').as_posix()}"

# Use DATABASE_URL from .env if set. Otherwise, use SQLite.
# For a PostgreSQL URL, specify the psycopg driver.
DATABASE_URL = os.getenv("DATABASE_URL") or default_db.replace(
    "postgresql://", "postgresql+psycopg://", 1
)

# Folder where Chroma stores the video chunks and their embeddings.
CHROMA_DIR = str(BASE_DIR / "data" / "chroma")

# Model that converts transcript chunks into embeddings.
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Model name to use when generating answers.
CHAT_MODEL = "gemini-3.5-flash-lite"

# Maximum distance allowed when matching chunks to a question.
# Lower distance means a closer match.
MAX_DISTANCE = 0.75 

# Run these checks only when you execute this file directly.
if __name__ == "__main__":
    print("Gemini key loaded:", bool(GEMINI_API_KEY))
    print("JWT secret loaded:", bool(JWT_SECRET))
    print("Database type:", DATABASE_URL.split(":")[0])