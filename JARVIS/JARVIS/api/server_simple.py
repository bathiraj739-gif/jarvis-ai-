"""Minimal FastAPI server for JARVIS - simplified to avoid circular imports."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="JARVIS API",
    description="Simple API for JARVIS voice assistant",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class AskRequest(BaseModel):
    text: str
    mood: str = "neutral"

class AskResponse(BaseModel):
    reply: str
    status: str = "success"

# Health endpoint
@app.get("/health")
async def health_check():
    """Check if API is running."""
    return {"status": "healthy", "service": "JARVIS API"}

# Ask endpoint - simple text interaction
@app.post("/ask", response_model=AskResponse)
async def ask_jarvis(request: AskRequest):
    """Send text to JARVIS and get response."""
    try:
        # Import brain here to avoid circular imports
        from brain import BrainOrchestrator
        
        # Initialize brain if needed
        brain = BrainOrchestrator()
        
        # Process the request
        result = brain.run_turn(
            user_text=request.text,
            mood=request.mood
        )
        
        return AskResponse(
            reply=result.reply,
            status="success"
        )
        
    except Exception as e:
        logger.error(f"Error processing ask request: {e}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

# WebSocket Connection Manager
from fastapi import WebSocket, WebSocketDisconnect
from typing import List
import json

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("WebSocket connected")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info("WebSocket disconnected")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error broadcasting message: {e}")

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        from brain import BrainOrchestrator
        brain = BrainOrchestrator()
        
        while True:
            # Receive message from UI
            data = await websocket.receive_text()
            logger.info(f"Received WebSocket message: {data}")
            
            try:
                # Parse the incoming JSON message
                msg = json.loads(data)
                
                if msg.get("type") == "ping":
                    # Keep-alive
                    pass
                elif msg.get("type") == "command" or msg.get("type") == "text":
                    # Process text command
                    user_text = msg.get("data", {}).get("text", "") if msg.get("type") == "command" else msg.get("text", "")
                    if user_text:
                        result = brain.run_turn(user_text)
                        
                        # Send the response back through the WebSocket
                        response_msg = {
                            "type": "text_response",
                            "data": {
                                "text": result.reply,
                                "type": "assistant"
                            }
                        }
                        await manager.send_personal_message(json.dumps(response_msg), websocket)
                        
            except json.JSONDecodeError:
                logger.error(f"Failed to decode WebSocket message: {data}")
            except Exception as e:
                logger.error(f"Error processing WebSocket message: {e}")
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

# Root endpoint
@app.get("/")
async def root():
    """API information."""
    return {
        "name": "JARVIS API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "ask": "/ask"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
