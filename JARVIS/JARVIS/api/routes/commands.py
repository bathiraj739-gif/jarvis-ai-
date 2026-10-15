"""FastAPI routes for issuing commands to JARVIS.

Provides REST endpoints for voice command processing,
text commands, and real-time command execution.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
import sys

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Add JARVIS root to path
jarvis_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(jarvis_root))

from brain import BrainOrchestrator
from security.security_integration import get_security_manager, SecurityManager
from api.websocket import websocket_manager, send_text_response, send_voice_response
from api.server import get_jarvis_instance

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Pydantic models
class CommandRequest(BaseModel):
    """Request model for text commands."""
    command: str = Field(..., description="Command text to execute")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")
    priority: Optional[str] = Field(default="normal", description="Command priority")
    user_id: Optional[str] = Field(default=None, description="User identifier")


class VoiceCommandRequest(BaseModel):
    """Request model for voice commands."""
    transcription: str = Field(..., description="Transcribed voice command")
    confidence: Optional[float] = Field(default=1.0, description="Speech recognition confidence")
    audio_duration: Optional[float] = Field(default=0.0, description="Audio duration in seconds")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")
    user_id: Optional[str] = Field(default=None, description="User identifier")


class CommandResponse(BaseModel):
    """Response model for command execution."""
    success: bool
    response: str
    action_taken: Optional[str] = None
    execution_time: Optional[float] = None
    requires_confirmation: Optional[bool] = None
    confidence: Optional[float] = None
    timestamp: str


class BatchCommandRequest(BaseModel):
    """Request model for batch commands."""
    commands: List[CommandRequest] = Field(..., description="List of commands to execute")
    execute_sequentially: Optional[bool] = Field(default=True, description="Execute in order")
    stop_on_error: Optional[bool] = Field(default=False, description="Stop on first error")


# Security dependency
async def get_security_manager_instance() -> SecurityManager:
    """Get security manager instance."""
    return get_security_manager()


# Command execution helpers
async def execute_command_internal(jarvis: BrainOrchestrator, 
                                 command: str, 
                                 user_id: str = None,
                                 context: Dict[str, Any] = None) -> Dict[str, Any]:
    """Execute command through JARVIS orchestrator."""
    try:
        start_time = datetime.now()
        
        # Execute command
        result = await jarvis.process_command(
            command=command,
            user_id=user_id,
            context=context or {}
        )
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "success": result.get("success", False),
            "response": result.get("response", ""),
            "action_taken": result.get("action_taken"),
            "execution_time": execution_time,
            "requires_confirmation": result.get("requires_confirmation", False),
            "confidence": result.get("confidence"),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error executing command: {e}")
        return {
            "success": False,
            "response": f"Error executing command: {str(e)}",
            "execution_time": 0.0,
            "timestamp": datetime.now().isoformat()
        }


# API Endpoints
@router.post("/execute", response_model=CommandResponse)
async def execute_command(
    request: CommandRequest,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Execute a text command."""
    try:
        # Validate command access
        access_result = security.validate_command_access(request.command)
        
        if access_result['status'] == 'denied':
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "Command access denied",
                    "message": access_result['message'],
                    "suggestion": access_result.get('suggestion')
                }
            )
        
        # Check if confirmation required
        if access_result.get('requires_confirmation'):
            return CommandResponse(
                success=False,
                response=access_result['message'],
                requires_confirmation=True,
                timestamp=datetime.now().isoformat()
            )
        
        # Execute command
        result = await execute_command_internal(
            jarvis, 
            request.command, 
            request.user_id,
            request.context
        )
        
        return CommandResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in execute_command: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/voice", response_model=CommandResponse)
async def execute_voice_command(
    request: VoiceCommandRequest,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Execute a voice command from transcription."""
    try:
        # Validate command access
        access_result = security.validate_command_access(request.transcription)
        
        if access_result['status'] == 'denied':
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "Voice command access denied",
                    "message": access_result['message'],
                    "suggestion": access_result.get('suggestion')
                }
            )
        
        # Check if confirmation required
        if access_result.get('requires_confirmation'):
            return CommandResponse(
                success=False,
                response=access_result['message'],
                requires_confirmation=True,
                confidence=request.confidence,
                timestamp=datetime.now().isoformat()
            )
        
        # Execute voice command
        result = await execute_command_internal(
            jarvis, 
            request.transcription, 
            request.user_id,
            request.context
        )
        result['confidence'] = request.confidence
        
        return CommandResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in execute_voice_command: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/voice/upload")
async def upload_voice_command(
    audio_file: UploadFile = File(...),
    user_id: Optional[str] = Form(default=None),
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Upload and process voice audio file."""
    try:
        # Validate audio file
        if not audio_file.content_type.startswith('audio/'):
            raise HTTPException(
                status_code=400,
                detail="Invalid file type. Expected audio file."
            )
        
        # Read audio data
        audio_data = await audio_file.read()
        
        # Process audio through JARVIS
        result = await jarvis.process_voice_audio(
            audio_data=audio_data,
            user_id=user_id,
            audio_format=audio_file.content_type
        )
        
        if not result.get('success', False):
            raise HTTPException(
                status_code=400,
                detail=result.get('error', 'Voice processing failed')
            )
        
        # Execute transcribed command if available
        command_result = None
        if result.get('transcription'):
            access_result = security.validate_command_access(result['transcription'])
            
            if access_result['status'] != 'denied':
                command_result = await execute_command_internal(
                    jarvis,
                    result['transcription'],
                    user_id
                )
        
        return {
            "voice_processing": result,
            "command_execution": command_result,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in upload_voice_command: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch")
async def execute_batch_commands(
    request: BatchCommandRequest,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Execute multiple commands."""
    try:
        results = []
        
        if request.execute_sequentially:
            # Execute commands sequentially
            for cmd_request in request.commands:
                try:
                    # Validate access
                    access_result = security.validate_command_access(cmd_request.command)
                    if access_result['status'] == 'denied':
                        results.append({
                            "command": cmd_request.command,
                            "success": False,
                            "error": access_result['message']
                        })
                        if request.stop_on_error:
                            break
                        continue
                    
                    # Execute command
                    result = await execute_command_internal(
                        jarvis,
                        cmd_request.command,
                        cmd_request.user_id,
                        cmd_request.context
                    )
                    result["command"] = cmd_request.command
                    results.append(result)
                    
                    if request.stop_on_error and not result["success"]:
                        break
                        
                except Exception as e:
                    results.append({
                        "command": cmd_request.command,
                        "success": False,
                        "error": str(e)
                    })
                    if request.stop_on_error:
                        break
        else:
            # Execute commands concurrently
            tasks = []
            for cmd_request in request.commands:
                try:
                    # Validate access first
                    access_result = security.validate_command_access(cmd_request.command)
                    if access_result['status'] == 'denied':
                        tasks.append(asyncio.create_task(
                            asyncio.sleep(0)  # Dummy task
                        ))
                        continue
                    
                    # Create execution task
                    task = asyncio.create_task(
                        execute_command_internal(
                            jarvis,
                            cmd_request.command,
                            cmd_request.user_id,
                            cmd_request.context
                        )
                    )
                    tasks.append((task, cmd_request.command))
                    
                except Exception as e:
                    results.append({
                        "command": cmd_request.command,
                        "success": False,
                        "error": str(e)
                    })
            
            # Wait for all tasks
            for task, command in tasks:
                try:
                    result = await task
                    result["command"] = command
                    results.append(result)
                except Exception as e:
                    results.append({
                        "command": command,
                        "success": False,
                        "error": str(e)
                    })
        
        return {
            "results": results,
            "total_commands": len(request.commands),
            "successful_commands": sum(1 for r in results if r.get("success", False)),
            "failed_commands": sum(1 for r in results if not r.get("success", False)),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in execute_batch_commands: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/confirm")
async def confirm_sensitive_action(
    action: str,
    confirmation: str,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Confirm and execute a sensitive action."""
    try:
        # Request voice confirmation
        confirm_result = security.request_voice_confirmation(action)
        
        if not confirm_result.get('confirmed', False):
            return {
                "success": False,
                "message": confirm_result.get('message', 'Confirmation failed'),
                "action": action
            }
        
        # Execute the confirmed action
        result = await execute_command_internal(jarvis, action, user_id)
        
        return {
            "success": result["success"],
            "message": f"Action '{action}' confirmed and executed",
            "action": action,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in confirm_sensitive_action: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
async def get_command_history(
    limit: int = 50,
    user_id: Optional[str] = None,
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get command execution history."""
    try:
        history = await jarvis.get_command_history(limit=limit, user_id=user_id)
        
        return {
            "history": history,
            "total_count": len(history),
            "limit": limit,
            "user_id": user_id,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting command history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/suggestions")
async def get_command_suggestions(
    query: Optional[str] = None,
    context: Optional[str] = None,
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get command suggestions based on query and context."""
    try:
        suggestions = await jarvis.get_command_suggestions(query, context)
        
        return {
            "suggestions": suggestions,
            "query": query,
            "context": context,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting command suggestions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_command_status(
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get command processing status."""
    try:
        status = await jarvis.get_command_status()
        
        return {
            "status": status,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting command status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/interrupt")
async def interrupt_command(
    user_id: Optional[str] = None,
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Interrupt currently executing command."""
    try:
        result = await jarvis.interrupt_command(user_id)
        
        return {
            "success": result.get("success", False),
            "message": result.get("message", "Command interrupted"),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error interrupting command: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket command handlers
async def handle_websocket_command(client_id: str, data: Dict[str, Any], message_id: str = None):
    """Handle WebSocket command messages."""
    try:
        command = data.get("command")
        if not command:
            await websocket_manager.send_message(client_id, websocket_manager.MessageType.ERROR, {
                "error": "Missing command field"
            }, message_id)
            return
        
        jarvis = await get_jarvis_instance()
        security = get_security_manager()
        
        # Validate access
        access_result = security.validate_command_access(command)
        if access_result['status'] == 'denied':
            await send_text_response(client_id, access_result['message'], "error")
            return
        
        # Execute command
        result = await execute_command_internal(jarvis, command)
        
        # Send response
        if result['success']:
            await send_text_response(client_id, result['response'], "assistant")
        else:
            await send_text_response(client_id, result['response'], "error")
        
    except Exception as e:
        logger.error(f"Error handling WebSocket command: {e}")
        await websocket_manager.send_message(client_id, websocket_manager.MessageType.ERROR, {
            "error": str(e)
        }, message_id)


async def handle_websocket_voice_stream(client_id: str, data: Dict[str, Any], message_id: str = None):
    """Handle WebSocket voice streaming."""
    try:
        audio_data = data.get("audio_data")
        if not audio_data:
            await websocket_manager.send_message(client_id, websocket_manager.MessageType.ERROR, {
                "error": "Missing audio_data field"
            }, message_id)
            return
        
        jarvis = await get_jarvis_instance()
        
        # Process voice stream
        result = await jarvis.process_voice_stream(audio_data)
        
        # Send response
        if result.get('transcription'):
            await send_text_response(client_id, f"Transcribed: {result['transcription']}", "info")
            
            # Execute if it's a command
            security = get_security_manager()
            access_result = security.validate_command_access(result['transcription'])
            
            if access_result['status'] != 'denied':
                command_result = await execute_command_internal(jarvis, result['transcription'])
                await send_text_response(client_id, command_result['response'], "assistant")
        
    except Exception as e:
        logger.error(f"Error handling WebSocket voice stream: {e}")
        await websocket_manager.send_message(client_id, websocket_manager.MessageType.ERROR, {
            "error": str(e)
        }, message_id)


# Register WebSocket handlers
def register_websocket_handlers():
    """Register WebSocket command handlers."""
    from api.websocket import websocket_manager, MessageType
    
    websocket_manager.register_handler(MessageType.COMMAND, handle_websocket_command)
    websocket_manager.register_handler(MessageType.VOICE_STREAM, handle_websocket_voice_stream)

