"""FastAPI server entrypoint for JARVIS backend.

Provides REST API endpoints and WebSocket connections
for real-time communication with JARVIS AI assistant.
"""

import os
import sys
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# Add JARVIS root to path
jarvis_root = Path(__file__).parent.parent
sys.path.insert(0, str(jarvis_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import JARVIS components
from brain import BrainOrchestrator
from brain.startup_check import run_llm_startup_check
from security.security_integration import get_security_manager

# Global JARVIS instance and accessor (defined before route imports to avoid circular import)
jarvis_instance: Optional[BrainOrchestrator] = None


async def get_jarvis_instance() -> BrainOrchestrator:
    """Get JARVIS orchestrator instance."""
    global jarvis_instance
    if jarvis_instance is None:
        jarvis_instance = BrainOrchestrator()
    return jarvis_instance


from api.websocket import websocket_manager, ConnectionManager
from api.routes import commands, memory, automation
from backend.api.routes import router as v1_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle."""
    global jarvis_instance
    
    logger.info("Starting JARVIS FastAPI server...")
    run_llm_startup_check()
    
    try:
        # Initialize JARVIS components
        jarvis_instance = BrainOrchestrator()
        await jarvis_instance.initialize()
        
        # Initialize WebSocket manager
        await websocket_manager.initialize()
        
        logger.info("JARVIS server initialized successfully")
        
        yield
        
    except Exception as e:
        logger.error(f"Failed to initialize JARVIS: {e}")
        raise
    finally:
        # Cleanup
        logger.info("Shutting down JARVIS server...")
        if jarvis_instance:
            await jarvis_instance.cleanup()
        await websocket_manager.cleanup()
        logger.info("JARVIS server shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="JARVIS API",
    description="AI Assistant API with real-time WebSocket support",
    version="1.0.0",
    lifespan=lifespan
)

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Security dependency
async def get_security():
    """Get security manager instance."""
    return get_security_manager()


# Health check endpoint
@app.get("/health")
async def health_check():
    """Check server health status."""
    global jarvis_instance
    
    status = {
        "status": "healthy",
        "timestamp": "2026-03-15T21:00:00.000000",
        "version": "1.0.0",
        "jarvis_initialized": jarvis_instance is not None,
        "websocket_connections": len(websocket_manager.active_connections)
    }
    
    if jarvis_instance:
        try:
            # Check JARVIS health
            jarvis_health = await jarvis_instance.get_health_status()
            status.update(jarvis_health)
        except Exception as e:
            status["jarvis_status"] = "error"
            status["jarvis_error"] = str(e)
    
    return status


@app.get("/health/llm")
async def health_llm():
    """Check LLM provider health status and latency."""
    global jarvis_instance
    if not jarvis_instance:
        jarvis_instance = BrainOrchestrator()
    return await jarvis_instance.get_llm_health()


# Server info endpoint
@app.get("/info")
async def server_info():
    """Get server information."""
    return {
        "name": "JARVIS API Server",
        "version": "1.0.0",
        "description": "AI Assistant API with real-time communication",
        "endpoints": {
            "health": "/health",
            "info": "/info",
            "websocket": "/ws",
            "commands": "/api/commands/",
            "memory": "/api/memory/",
            "automation": "/api/automation/"
        },
        "features": [
            "REST API",
            "WebSocket real-time updates",
            "Voice command processing",
            "Memory management",
            "Task automation",
            "Security authentication"
        ]
    }


# Include route modules
app.include_router(v1_router, prefix="/api/v1", tags=["v1"])
app.include_router(commands.router, prefix="/api/commands", tags=["commands"])
app.include_router(memory.router, prefix="/api/memory", tags=["memory"])
app.include_router(automation.router, prefix="/api/automation", tags=["automation"])


# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket):
    """Main WebSocket endpoint for real-time communication."""
    await websocket_manager.connect(websocket)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred",
            "timestamp": "2026-03-15T21:00:00.000000"
        }
    )


# Security middleware
@app.middleware("http")
async def security_middleware(request: Request, call_next):
    """Add security headers and logging."""
    # Log request
    logger.info(f"{request.method} {request.url.path}")
    
    # Process request
    response = await call_next(request)
    
    # Add security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    
    return response


# Serve static files (if needed)
static_dir = Path(__file__).parent.parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    return app


# Development server
def run_dev_server(host: str = "127.0.0.1", port: int = 8000, reload: bool = True):
    """Run development server."""
    uvicorn.run(
        "api.server:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
        access_log=True
    )


# Production server
def run_prod_server(host: str = "0.0.0.0", port: int = 8000):
    """Run production server."""
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info",
        access_log=True,
        workers=4
    )


if __name__ == "__main__":
    # Run development server
    run_dev_server()

