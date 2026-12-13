import os
import uvicorn
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)

from backend.database.db import engine, Base
from backend.api.routes import router
from brain.startup_check import run_llm_startup_check

# Execute startup diagnostics and models list verification safely
run_llm_startup_check()

# Dynamically construct missing SQL tables. Runs cleanly if they already exist
try:
    Base.metadata.create_all(bind=engine)
    logging.info("[Backend] MySQL schema bindings established cleanly.")
except Exception as e:
    logging.error(f"[Backend] SQL Configuration Interrupted: {e}")

app = FastAPI(
    title="JARVIS Backend (MySQL Powered)",
    description="Scalable FastApi orchestration serving the central JARVIS intelligence engine mapping App-layer interactions back to production MySQL tables.",
    version="2.0.0"
)

# Open all connections mapping Android / PHP app calls
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Map dynamic router endpoint architecture
app.include_router(router, prefix="/api/v1")

@app.get("/")
def endpoint_home():
    return {"message": "JARVIS Cloud Backend is strictly online.", "docs": "/docs"}

@app.get("/health/llm")
async def root_health_llm_endpoint():
    from backend.services.jarvis_service import jarvis_core
    return await jarvis_core.brain.get_llm_health()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    # Thread-aware worker pool running automatically
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=True)
