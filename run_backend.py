#!/usr/bin/env python3
"""
Backend startup script for AI-Powered Data Quality Assistant
"""

import uvicorn
from app.main import app

if __name__ == "__main__":
    print("Starting AI-Powered Data Quality Assistant Backend...")
    print("API will be available at: http://localhost:8000")
    print("API Documentation at: http://localhost:8000/docs")
    print("Health check at: http://localhost:8000/api/v1/health")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
