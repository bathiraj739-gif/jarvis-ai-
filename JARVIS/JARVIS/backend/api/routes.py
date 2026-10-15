from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.database.db import engine, get_db
from backend.database.models import Conversation
from backend.schemas.request import ChatRequest, CommandRequest
from backend.schemas.response import ConversationHistory, JarvisResponse
from backend.services.jarvis_service import jarvis_core


router = APIRouter()


@router.post("/chat", response_model=JarvisResponse)
def chat_endpoint(req: ChatRequest, db: Session = Depends(get_db)):
    try:
        result = jarvis_core.process_input(req.text, req.user_id, db)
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
