"""WebSocket layer for real-time UI updates between JARVIS and React Native.

Provides bidirectional communication for real-time status updates,
voice command streaming, and interactive responses.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Set, Any, Optional, Callable
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum

from fastapi import WebSocket, WebSocketDisconnect
import websockets

logger = logging.getLogger(__name__)


class MessageType(str, Enum):
    """WebSocket message types."""
    # Client to server
    VOICE_STREAM = "voice_stream"
    COMMAND = "command"
    AUTH_REQUEST = "auth_request"
    PING = "ping"
    
    # Server to client
    VOICE_RESPONSE = "voice_response"
    TEXT_RESPONSE = "text_response"
    STATUS_UPDATE = "status_update"
    AUTH_RESPONSE = "auth_response"
    ERROR = "error"
    PONG = "pong"
    NOTIFICATION = "notification"


@dataclass
class WebSocketMessage:
    """WebSocket message structure."""
    type: MessageType
    data: Dict[str, Any]
    timestamp: str
    message_id: Optional[str] = None
    
    def to_json(self) -> str:
        """Convert message to JSON."""
        return json.dumps({
            "type": self.type.value,
            "data": self.data,
            "timestamp": self.timestamp,
            "message_id": self.message_id
        })


@dataclass
class ClientConnection:
    """Represents a connected WebSocket client."""
    websocket: WebSocket
    client_id: str
    user_id: Optional[str]
    connected_at: datetime
    last_ping: datetime
    is_authenticated: bool
    subscriptions: Set[str]
    
    def __post_init__(self):
        if isinstance(self.connected_at, str):
            self.connected_at = datetime.fromisoformat(self.connected_at)
        if isinstance(self.last_ping, str):
            self.last_ping = datetime.fromisoformat(self.last_ping)


class ConnectionManager:
    """Manages WebSocket connections and message routing."""
    
    def __init__(self):
        self.active_connections: Dict[str, ClientConnection] = {}
        self.user_connections: Dict[str, Set[str]] = {}  # user_id -> client_ids
        self.message_handlers: Dict[MessageType, List[Callable]] = {}
        self.broadcast_subscribers: Dict[str, Set[str]] = {}
        self._lock = asyncio.Lock()
        self._client_counter = 0
        self._initialized = False
        
        # Register default handlers
        self.register_handler(MessageType.PING, self._handle_ping)
        self.register_handler(MessageType.AUTH_REQUEST, self._handle_auth_request)
    
    async def initialize(self):
        """Initialize the connection manager."""
        if self._initialized:
            return
        
        logger.info("Initializing WebSocket connection manager...")
        
        # Start background tasks
        asyncio.create_task(self._ping_monitor())
        asyncio.create_task(self._cleanup_connections())
        
        self._initialized = True
        logger.info("WebSocket connection manager initialized")
    
    async def connect(self, websocket: WebSocket, client_id: str = None) -> str:
        """Accept and register a WebSocket connection."""
        await websocket.accept()
        
        # Generate client ID if not provided
        if client_id is None:
            self._client_counter += 1
            client_id = f"client_{self._client_counter}_{int(time.time())}"
        
        # Create client connection
        connection = ClientConnection(
            websocket=websocket,
            client_id=client_id,
            user_id=None,
            connected_at=datetime.now(),
            last_ping=datetime.now(),
            is_authenticated=False,
            subscriptions=set()
        )
        
        async with self._lock:
            self.active_connections[client_id] = connection
        
        logger.info(f"WebSocket client connected: {client_id}")
        
        # Send welcome message
        await self.send_message(client_id, MessageType.STATUS_UPDATE, {
            "status": "connected",
            "client_id": client_id,
            "timestamp": datetime.now().isoformat()
        })
        
        return client_id
    
    async def disconnect(self, client_id: str):
        """Disconnect and clean up a WebSocket connection."""
        async with self._lock:
            if client_id in self.active_connections:
                connection = self.active_connections[client_id]
                
                # Remove from user connections
                if connection.user_id and connection.user_id in self.user_connections:
                    self.user_connections[connection.user_id].discard(client_id)
                    if not self.user_connections[connection.user_id]:
                        del self.user_connections[connection.user_id]
                
                # Remove from active connections
                del self.active_connections[client_id]
                
                # Remove from broadcast subscribers
                for subscribers in self.broadcast_subscribers.values():
                    subscribers.discard(client_id)
        
        logger.info(f"WebSocket client disconnected: {client_id}")
    
    async def send_message(self, client_id: str, message_type: MessageType, 
                          data: Dict[str, Any], message_id: str = None):
        """Send a message to a specific client."""
        async with self._lock:
            if client_id not in self.active_connections:
                return False
            
            connection = self.active_connections[client_id]
        
        try:
            message = WebSocketMessage(
                type=message_type,
                data=data,
                timestamp=datetime.now().isoformat(),
                message_id=message_id
            )
            
            await connection.websocket.send_text(message.to_json())
            return True
            
        except Exception as e:
            logger.error(f"Error sending message to {client_id}: {e}")
            # Remove disconnected client
            await self.disconnect(client_id)
            return False
    
    async def broadcast(self, message_type: MessageType, data: Dict[str, Any], 
                       subscription: str = None, exclude_client: str = None):
        """Broadcast message to all or subscribed clients."""
        message = WebSocketMessage(
            type=message_type,
            data=data,
            timestamp=datetime.now().isoformat()
        )
        
        message_json = message.to_json()
        disconnected_clients = []
        
        async with self._lock:
            # Determine target clients
            if subscription:
                target_clients = self.broadcast_subscribers.get(subscription, set())
            else:
                target_clients = set(self.active_connections.keys())
            
            if exclude_client:
                target_clients.discard(exclude_client)
        
        # Send to all target clients
        for client_id in target_clients:
            try:
                async with self._lock:
                    if client_id in self.active_connections:
                        connection = self.active_connections[client_id]
                    else:
                        continue
                
                await connection.websocket.send_text(message_json)
                
            except Exception as e:
                logger.error(f"Error broadcasting to {client_id}: {e}")
                disconnected_clients.append(client_id)
        
        # Clean up disconnected clients
        for client_id in disconnected_clients:
            await self.disconnect(client_id)
    
    async def receive_message(self, client_id: str, message: str):
        """Process incoming message from client."""
        try:
            data = json.loads(message)
            message_type = MessageType(data.get("type"))
            message_data = data.get("data", {})
            message_id = data.get("message_id")
            
            # Update last ping
            async with self._lock:
                if client_id in self.active_connections:
                    self.active_connections[client_id].last_ping = datetime.now()
            
            # Handle message
            await self._handle_message(client_id, message_type, message_data, message_id)
            
        except Exception as e:
            logger.error(f"Error processing message from {client_id}: {e}")
            await self.send_message(client_id, MessageType.ERROR, {
                "error": "Invalid message format",
                "details": str(e)
            })
    
    async def _handle_message(self, client_id: str, message_type: MessageType, 
                             data: Dict[str, Any], message_id: str = None):
        """Route message to appropriate handler."""
        handlers = self.message_handlers.get(message_type, [])
        
        if not handlers:
            logger.warning(f"No handlers for message type: {message_type}")
            await self.send_message(client_id, MessageType.ERROR, {
                "error": f"Unknown message type: {message_type.value}"
            }, message_id)
            return
        
        # Call all handlers
        for handler in handlers:
            try:
                await handler(client_id, data, message_id)
            except Exception as e:
                logger.error(f"Error in message handler: {e}")
                await self.send_message(client_id, MessageType.ERROR, {
                    "error": "Handler error",
                    "details": str(e)
                }, message_id)
    
    def register_handler(self, message_type: MessageType, handler: Callable):
        """Register a message handler."""
        if message_type not in self.message_handlers:
            self.message_handlers[message_type] = []
        self.message_handlers[message_type].append(handler)
        logger.info(f"Registered handler for {message_type}")
    
    async def authenticate_client(self, client_id: str, user_id: str, 
                                 session_id: str = None):
        """Authenticate a WebSocket client."""
        async with self._lock:
            if client_id in self.active_connections:
                connection = self.active_connections[client_id]
                connection.user_id = user_id
                connection.is_authenticated = True
                
                # Add to user connections
                if user_id not in self.user_connections:
                    self.user_connections[user_id] = set()
                self.user_connections[user_id].add(client_id)
        
        # Send authentication response
        await self.send_message(client_id, MessageType.AUTH_RESPONSE, {
            "authenticated": True,
            "user_id": user_id,
            "session_id": session_id
        })
        
        logger.info(f"WebSocket client authenticated: {client_id} -> {user_id}")
    
    async def subscribe_to_updates(self, client_id: str, subscription: str):
        """Subscribe client to specific updates."""
        async with self._lock:
            if subscription not in self.broadcast_subscribers:
                self.broadcast_subscribers[subscription] = set()
            self.broadcast_subscribers[subscription].add(client_id)
            
            if client_id in self.active_connections:
                self.active_connections[client_id].subscriptions.add(subscription)
        
        logger.info(f"Client {client_id} subscribed to {subscription}")
    
    async def unsubscribe_from_updates(self, client_id: str, subscription: str):
        """Unsubscribe client from specific updates."""
        async with self._lock:
            if subscription in self.broadcast_subscribers:
                self.broadcast_subscribers[subscription].discard(client_id)
            
            if client_id in self.active_connections:
                self.active_connections[client_id].subscriptions.discard(subscription)
        
        logger.info(f"Client {client_id} unsubscribed from {subscription}")
    
    async def get_connection_info(self, client_id: str) -> Optional[Dict[str, Any]]:
        """Get connection information."""
        async with self._lock:
            if client_id not in self.active_connections:
                return None
            
            connection = self.active_connections[client_id]
            return {
                "client_id": connection.client_id,
                "user_id": connection.user_id,
                "connected_at": connection.connected_at.isoformat(),
                "last_ping": connection.last_ping.isoformat(),
                "is_authenticated": connection.is_authenticated,
                "subscriptions": list(connection.subscriptions)
            }
    
    async def get_user_connections(self, user_id: str) -> List[str]:
        """Get all connection IDs for a user."""
        async with self._lock:
            return list(self.user_connections.get(user_id, set()))
    
    async def get_all_connections(self) -> List[Dict[str, Any]]:
        """Get information about all active connections."""
        async with self._lock:
            connections = []
            for connection in self.active_connections.values():
                connections.append({
                    "client_id": connection.client_id,
                    "user_id": connection.user_id,
                    "connected_at": connection.connected_at.isoformat(),
                    "last_ping": connection.last_ping.isoformat(),
                    "is_authenticated": connection.is_authenticated,
                    "subscriptions": list(connection.subscriptions)
                })
            return connections
    
    # Default message handlers
    async def _handle_ping(self, client_id: str, data: Dict[str, Any], message_id: str = None):
        """Handle ping messages."""
        await self.send_message(client_id, MessageType.PONG, {
            "timestamp": datetime.now().isoformat()
        }, message_id)
    
    async def _handle_auth_request(self, client_id: str, data: Dict[str, Any], 
                                 message_id: str = None):
        """Handle authentication requests."""
        # This would integrate with the security system
        # For now, just acknowledge the request
        await self.send_message(client_id, MessageType.AUTH_RESPONSE, {
            "authenticated": False,
            "message": "Authentication not implemented yet"
        }, message_id)
    
    # Background tasks
    async def _ping_monitor(self):
        """Monitor client connections with periodic pings."""
        while True:
            try:
                await asyncio.sleep(30)  # Ping every 30 seconds
                
                current_time = datetime.now()
                stale_clients = []
                
                async with self._lock:
                    for client_id, connection in self.active_connections.items():
                        # Check if client is stale (no ping for 2 minutes)
                        if (current_time - connection.last_ping).total_seconds() > 120:
                            stale_clients.append(client_id)
                
                # Disconnect stale clients
                for client_id in stale_clients:
                    logger.info(f"Disconnecting stale client: {client_id}")
                    await self.disconnect(client_id)
                
            except Exception as e:
                logger.error(f"Error in ping monitor: {e}")
    
    async def _cleanup_connections(self):
        """Clean up closed WebSocket connections."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                closed_clients = []
                
                async with self._lock:
                    for client_id, connection in self.active_connections.items():
                        try:
                            # Test connection with a lightweight check
                            await connection.websocket.ping()
                        except Exception:
                            closed_clients.append(client_id)
                
                # Clean up closed connections
                for client_id in closed_clients:
                    await self.disconnect(client_id)
                
            except Exception as e:
                logger.error(f"Error in connection cleanup: {e}")
    
    async def cleanup(self):
        """Clean up all connections and resources."""
        logger.info("Cleaning up WebSocket connections...")
        
        async with self._lock:
            client_ids = list(self.active_connections.keys())
        
        for client_id in client_ids:
            await self.disconnect(client_id)
        
        self.active_connections.clear()
        self.user_connections.clear()
        self.broadcast_subscribers.clear()
        self.message_handlers.clear()
        
        logger.info("WebSocket connections cleaned up")


# Global connection manager instance
websocket_manager = ConnectionManager()


# Utility functions for common operations
async def send_voice_response(client_id: str, audio_data: bytes, 
                             transcription: str = None):
    """Send voice response to client."""
    # In a real implementation, you'd send actual audio data
    # For now, send transcription as text
    await websocket_manager.send_message(client_id, MessageType.VOICE_RESPONSE, {
        "audio_base64": "",  # Would contain base64 encoded audio
        "transcription": transcription or "Voice response",
        "duration": 0.0
    })


async def send_text_response(client_id: str, text: str, 
                           response_type: str = "assistant"):
    """Send text response to client."""
    await websocket_manager.send_message(client_id, MessageType.TEXT_RESPONSE, {
        "text": text,
        "type": response_type,
        "timestamp": datetime.now().isoformat()
    })


async def send_status_update(client_id: str, status: str, details: Dict[str, Any] = None):
    """Send status update to client."""
    await websocket_manager.send_message(client_id, MessageType.STATUS_UPDATE, {
        "status": status,
        "details": details or {},
        "timestamp": datetime.now().isoformat()
    })


async def send_notification(client_id: str, title: str, message: str, 
                          notification_type: str = "info"):
    """Send notification to client."""
    await websocket_manager.send_message(client_id, MessageType.NOTIFICATION, {
        "title": title,
        "message": message,
        "type": notification_type,
        "timestamp": datetime.now().isoformat()
    })


async def broadcast_status_update(status: str, details: Dict[str, Any] = None,
                               subscription: str = None):
    """Broadcast status update to all or subscribed clients."""
    await websocket_manager.broadcast(MessageType.STATUS_UPDATE, {
        "status": status,
        "details": details or {},
        "timestamp": datetime.now().isoformat()
    }, subscription)


async def broadcast_notification(title: str, message: str, 
                               notification_type: str = "info",
                               subscription: str = None):
    """Broadcast notification to all or subscribed clients."""
    await websocket_manager.broadcast(MessageType.NOTIFICATION, {
        "title": title,
        "message": message,
        "type": notification_type,
        "timestamp": datetime.now().isoformat()
    }, subscription)

