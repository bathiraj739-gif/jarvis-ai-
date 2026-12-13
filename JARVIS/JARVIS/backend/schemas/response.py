from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class JarvisResponse(BaseModel):
    status: str
    response: str
    message: Optional[str] = None
    intent: Optional[str] = "unknown"
    confidence: Optional[float] = 0.0
    text_transcribed: Optional[str] = None
    error: Optional[str] = None
    action: Optional[str] = None
    target: Optional[str] = None
    success: Optional[bool] = None

class ExecuteCommandResponse(BaseModel):
    success: bool
    intent: str
    message: str
    action: str
    target: str
    spoken_response: Optional[str] = None
    result: Optional[float] = None

class ConversationHistory(BaseModel):
    id: int
    user_id: str
    message: str
    response: str
    intent: Optional[str]
    confidence: Optional[float]
    timestamp: datetime
    
    class Config:
        from_attributes = True
