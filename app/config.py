
"""
Centralized settings loader.
Reads environment variables once and offers typed access across app.
"""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Settings:
    gcp_project: str = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    gcp_location: str = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    embeddings_provider: str = os.getenv("EMBEDDINGS_PROVIDER", "local")  # "vertex" or "local"
    local_embed_model: str = os.getenv("LOCAL_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")

settings = Settings()

# Set Google API key if provided
if settings.google_api_key:
    os.environ["GOOGLE_API_KEY"] = settings.google_api_key
