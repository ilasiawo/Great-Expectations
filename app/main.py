from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.errors import add_exception_handlers
from app.core.config import settings
from app.api.endpoints import tables, rules, ai, results
from app.services.db_service import init_db

app = FastAPI(title="AI-Powered Data Quality Assistant API", version="1.0.0")

# CORS (allow all for MVP)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register versioned API routers
app.include_router(tables.router, prefix="/api/v1/tables", tags=["tables"])
app.include_router(rules.router, prefix="/api/v1/rules", tags=["rules"])
app.include_router(ai.router, prefix="/api/v1/ai", tags=["ai"])
app.include_router(results.router, prefix="/api/v1/results", tags=["results"])

# Add centralized error handling
add_exception_handlers(app)

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup - only create tables if they don't exist"""
    try:
        print("Initializing database...")
        init_db()  # This only creates tables if they don't exist
        print("Backend startup complete!")
    except Exception as e:
        print(f"Error during startup: {e}")
        # Continue startup even if database initialization fails

@app.get("/api/v1/health", tags=["health"])
def health_check():
    return {"status": "ok", "message": "AI Data Quality Assistant Backend is running"}
