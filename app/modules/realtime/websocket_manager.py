from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List
import uuid
import json
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        # Store WebSocket connections
        # Format: {session_id: [list of websockets]}
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Format: {test_id: [list of websockets]} for test monitors
        self.test_monitors: Dict[str, List[WebSocket]] = {}
    
    async def connect_to_session(self, websocket: WebSocket, session_id: str):
        """Connect a user to their exam session"""
        await websocket.accept()
        
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []
        
        self.active_connections[session_id].append(websocket)
        logger.info(f"User connected to session {session_id}")
    
    async def connect_to_test_monitor(self, websocket: WebSocket, test_id: str):
        """Connect test creator to monitor test sessions"""
        await websocket.accept()
        
        if test_id not in self.test_monitors:
            self.test_monitors[test_id] = []
        
        self.test_monitors[test_id].append(websocket)
        logger.info(f"Monitor connected to test {test_id}")
    
    def disconnect_from_session(self, websocket: WebSocket, session_id: str):
        """Disconnect user from session"""
        if session_id in self.active_connections:
            if websocket in self.active_connections[session_id]:
                self.active_connections[session_id].remove(websocket)
                
                # Clean up empty lists
                if not self.active_connections[session_id]:
                    del self.active_connections[session_id]
        
        logger.info(f"User disconnected from session {session_id}")
    
    def disconnect_from_test_monitor(self, websocket: WebSocket, test_id: str):
        """Disconnect monitor from test"""
        if test_id in self.test_monitors:
            if websocket in self.test_monitors[test_id]:
                self.test_monitors[test_id].remove(websocket)
                
                if not self.test_monitors[test_id]:
                    del self.test_monitors[test_id]
        
        logger.info(f"Monitor disconnected from test {test_id}")
    
    async def send_to_session(self, session_id: str, message: dict):
        """Send message to all connections in a session"""
        if session_id in self.active_connections:
            disconnected = []
            
            for websocket in self.active_connections[session_id]:
                try:
                    await websocket.send_json(message)
                except Exception:
                    disconnected.append(websocket)
            
            # Remove disconnected websockets
            for websocket in disconnected:
                self.active_connections[session_id].remove(websocket)
    
    async def send_to_test_monitors(self, test_id: str, message: dict):
        """Send message to all test monitors"""
        if test_id in self.test_monitors:
            disconnected = []
            
            for websocket in self.test_monitors[test_id]:
                try:
                    await websocket.send_json(message)
                except Exception:
                    disconnected.append(websocket)
            
            # Remove disconnected websockets
            for websocket in disconnected:
                self.test_monitors[test_id].remove(websocket)
    
    async def broadcast_session_control(self, session_id: str, action: str, data: dict = None):
        """Broadcast session control messages"""
        message = {
            "type": "session_control",
            "action": action,
            "session_id": session_id,
            "data": data or {},
            "timestamp": "2024-11-09T00:00:00Z"
        }
        
        await self.send_to_session(session_id, message)
    
    async def broadcast_time_update(self, session_id: str, remaining_seconds: int):
        """Broadcast time remaining updates"""
        message = {
            "type": "time_update",
            "session_id": session_id,
            "remaining_seconds": remaining_seconds,
            "timestamp": "2024-11-09T00:00:00Z"
        }
        
        await self.send_to_session(session_id, message)
    
    async def broadcast_session_status(self, test_id: str, session_data: dict):
        """Broadcast session status to test monitors"""
        message = {
            "type": "session_update",
            "test_id": test_id,
            "session_data": session_data,
            "timestamp": "2024-11-09T00:00:00Z"
        }
        
        await self.send_to_test_monitors(test_id, message)
    
    def get_active_session_count(self, test_id: str = None) -> int:
        """Get count of active sessions"""
        if test_id:
            # Count sessions for specific test
            # TODO: Filter by test_id
            return sum(len(connections) for connections in self.active_connections.values())
        else:
            return sum(len(connections) for connections in self.active_connections.values())


# Global connection manager instance
connection_manager = ConnectionManager()