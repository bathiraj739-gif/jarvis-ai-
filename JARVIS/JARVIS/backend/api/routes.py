import logging
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.database.db import engine, get_db
from backend.database.models import Conversation
from backend.schemas.request import ChatRequest, CommandRequest, ExecuteCommandRequest
from backend.schemas.response import ConversationHistory, JarvisResponse, ExecuteCommandResponse
from backend.services.jarvis_service import jarvis_core
from backend.automation import get_execution_service

logger = logging.getLogger("Backend.Routes")

router = APIRouter()


@router.post("/execute", response_model=ExecuteCommandResponse)
def execute_endpoint(req: ExecuteCommandRequest, db: Session = Depends(get_db)):
    """Unified desktop command execution endpoint for real Windows desktop actions."""
    try:
        command_text = req.command.strip()
        if not command_text:
            raise HTTPException(status_code=400, detail="Empty command string.")

        exec_service = get_execution_service()
        user_id = req.user_id or "default_user"
        exec_res = exec_service.execute_command(command_text, user_id=user_id)

        # Record into conversation database
        try:
            conv = Conversation(
                user_id=user_id,
                message=command_text,
                response=exec_res.get("spoken_response") or exec_res.get("message", ""),
                intent=exec_res.get("intent", "UNKNOWN_COMMAND"),
                confidence=1.0 if exec_res.get("success") else 0.5,
            )
            db.add(conv)
            db.commit()
            db.refresh(conv)
        except Exception as db_exc:
            db.rollback()
            logger.warning("[DB] Failed to insert execution conversation: %s", db_exc)

        return exec_res
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("[Execute] Execution failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Execution error: {exc}")


@router.post("/chat", response_model=JarvisResponse)
def chat_endpoint(req: ChatRequest, db: Session = Depends(get_db)):
    try:
        user_text = req.text or req.message or ""
        if not user_text.strip():
            raise HTTPException(status_code=400, detail="Empty text or message field.")
        result = jarvis_core.process_input(user_text, req.user_id or "default_user", db)
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("error"))
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Database or server error: {exc}")


@router.post("/voice", response_model=JarvisResponse)
async def voice_endpoint(
    file: UploadFile = File(...),
    user_id: str = Form("default_user"),
    db: Session = Depends(get_db),
):
    try:
        audio_bytes = await file.read()
        result = jarvis_core.process_voice(audio_bytes, user_id, db)
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("error"))
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice processing error: {exc}")


@router.post("/command", response_model=JarvisResponse)
def command_endpoint(req: CommandRequest, db: Session = Depends(get_db)):
    try:
        result = jarvis_core.process_input(req.command, req.user_id, db)
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("error"))
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"System error: {exc}")


@router.get("/history/{user_id}", response_model=List[ConversationHistory])
def history_endpoint(user_id: str, db: Session = Depends(get_db)):
    try:
        history = (
            db.query(Conversation)
            .filter(Conversation.user_id == user_id)
            .order_by(Conversation.timestamp.desc())
            .limit(20)
            .all()
        )
        return history[::-1]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Database retrieval error: {exc}")


@router.get("/health")
def health_endpoint():
    db_status = "offline"
    try:
        from sqlalchemy import text

        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_status = "online"
    except Exception as exc:
        db_status = f"error: {exc}"

    return {
        "status": "online",
        "database": db_status,
        "greeting": jarvis_core.get_greeting(),
    }


@router.get("/health/llm")
async def health_llm_endpoint():
    """Diagnostic health check testing each LLM provider with latency and status."""
    try:
        return await jarvis_core.brain.get_llm_health()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"LLM health probe failed: {exc}")
