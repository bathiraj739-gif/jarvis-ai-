from pydantic import BaseModel
from typing import Optional

class ChatRequest(BaseModel):
    text: Optional[str] = None
    message: Optional[str] = None
    user_id: Optional[str] = "default_user"

class CommandRequest(BaseModel):
    command: str
    user_id: str = "default_android_user"

class ExecuteCommandRequest(BaseModel):
    command: str
    source: Optional[str] = "text"
    user_id: Optional[str] = "default_user"
