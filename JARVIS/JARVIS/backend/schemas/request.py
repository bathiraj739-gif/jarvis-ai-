from pydantic import BaseModel
from typing import Optional

class ChatRequest(BaseModel):
    text: str
    user_id: str = "default_android_user"

class CommandRequest(BaseModel):
    command: str
    user_id: str = "default_android_user"
