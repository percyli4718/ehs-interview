"""
EHS AI Service entry point for `python -m ai_service` command.
Starts the FastAPI server using uvicorn.
"""
import uvicorn
from .server import app

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
