import os
from dotenv import load_dotenv

load_dotenv()

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL", "<your-supabase-url>")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "<your-supabase-service-key>")

# OpenAI configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "<your-openai-api-key>")

# Database connection string
# For Supabase, you need to get the connection string from your project settings
# It should look like: postgresql://postgres.[project-ref]:[password]@aws-0-[region].pooler.supabase.com:6543/postgres
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    # Try to construct from Supabase URL if DATABASE_URL is not provided
    if SUPABASE_URL != "<your-supabase-url>":
        # This is a fallback - you should set DATABASE_URL directly
        print("Warning: DATABASE_URL not set. Please set it to your Supabase PostgreSQL connection string.")
        print("You can find this in your Supabase project settings under Database > Connection string")
    DATABASE_URL = "<your-supabase-postgres-connection-string>"

# API configuration
API_V1_STR = "/api/v1"
PROJECT_NAME = "AI-Powered Data Quality Assistant"

# Security
BACKEND_CORS_ORIGINS = ["*"]  # For MVP, allow all origins

# Database
DATABASE_ECHO = os.getenv("DATABASE_ECHO", "false").lower() == "true"

# Export settings object for main.py
class Settings:
    def __init__(self):
        self.supabase_url = SUPABASE_URL
        self.supabase_service_key = SUPABASE_SERVICE_KEY
        self.openai_api_key = OPENAI_API_KEY
        self.database_url = DATABASE_URL
        self.api_v1_str = API_V1_STR
        self.project_name = PROJECT_NAME
        self.backend_cors_origins = BACKEND_CORS_ORIGINS
        self.database_echo = DATABASE_ECHO

# Create settings instance
settings = Settings()
