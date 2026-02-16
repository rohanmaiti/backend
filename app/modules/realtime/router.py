from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from app.modules.realtime.websocket_manager import connection_manager
from app.core.auth_middleware import get_current_user
from app.db.dependency import get_database_session
from sqlalchemy.ext.asyncio import AsyncSession
import json
import uuid
import logging

router = APIRouter(prefix="/ws", tags=["WebSocket"])
logger = logging.getLogger(__name__)


@router.websocket("/session/{session_id}")
async def websocket_session_endpoint(
    websocket: WebSocket,
    session_id: str
):
    """WebSocket endpoint for exam session real-time communication"""
    
    try:
        session_uuid = uuid.UUID(session_id)
        await connection_manager.connect_to_session(websocket, session_id)
        
        # Send welcome message
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to exam session",
            "session_id": session_id
        })
        
        while True:
            # Listen for client messages
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                await _handle_session_message(websocket, session_id, message)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format"
                })
            
    except ValueError:
        await websocket.send_json({
            "type": "error",
            "message": "Invalid session ID"
        })
        await websocket.close()
    except WebSocketDisconnect:
        connection_manager.disconnect_from_session(websocket, session_id)
        logger.info(f"Client disconnected from session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error in session {session_id}: {e}")
        await websocket.close()


@router.websocket("/monitor/{test_id}")
async def websocket_monitor_endpoint(
    websocket: WebSocket,
    test_id: str
):
    """WebSocket endpoint for test creators to monitor sessions"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        await connection_manager.connect_to_test_monitor(websocket, test_id)
        
        # Send welcome message
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to test monitor",
            "test_id": test_id
        })
        
        while True:
            # Listen for monitor commands
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                await _handle_monitor_message(websocket, test_id, message)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format"
                })
            
    except ValueError:
        await websocket.send_json({
            "type": "error",
            "message": "Invalid test ID"
        })
        await websocket.close()
    except WebSocketDisconnect:
        connection_manager.disconnect_from_test_monitor(websocket, test_id)
        logger.info(f"Monitor disconnected from test {test_id}")
    except Exception as e:
        logger.error(f"WebSocket error in monitor {test_id}: {e}")
        await websocket.close()


async def _handle_session_message(websocket: WebSocket, session_id: str, message: dict):
    """Handle incoming messages from session participants"""
    
    message_type = message.get("type")
    
    if message_type == "ping":
        # Heartbeat
        await websocket.send_json({
            "type": "pong",
            "timestamp": "2024-11-09T00:00:00Z"
        })
    
    elif message_type == "status_request":
        # Request current session status
        await websocket.send_json({
            "type": "status_response",
            "message": "Status requested",
            "session_id": session_id
        })
    
    elif message_type == "cheat_alert":
        # Handle potential cheating detection from frontend
        alert_data = message.get("data", {})
        
        # Log the alert
        logger.warning(f"Cheat alert in session {session_id}: {alert_data}")
        
        # Notify monitors
        await connection_manager.send_to_test_monitors(
            message.get("test_id", "unknown"),
            {
                "type": "cheat_alert",
                "session_id": session_id,
                "alert_type": alert_data.get("type", "unknown"),
                "details": alert_data
            }
        )
    
    else:
        await websocket.send_json({
            "type": "error",
            "message": f"Unknown message type: {message_type}"
        })


async def _handle_monitor_message(websocket: WebSocket, test_id: str, message: dict):
    """Handle incoming messages from test monitors"""
    
    message_type = message.get("type")
    
    if message_type == "session_control":
        # Session control commands
        session_id = message.get("session_id")
        action = message.get("action")
        
        if session_id and action:
            await connection_manager.broadcast_session_control(
                session_id,
                action,
                message.get("data")
            )
            
            await websocket.send_json({
                "type": "command_sent",
                "message": f"Command {action} sent to session {session_id}"
            })
    
    elif message_type == "broadcast":
        # Broadcast message to all sessions
        broadcast_data = message.get("data", {})
        
        # TODO: Implement broadcast to all sessions of the test
        await websocket.send_json({
            "type": "broadcast_sent",
            "message": "Broadcast sent to all sessions"
        })
    
    else:
        await websocket.send_json({
            "type": "error",
            "message": f"Unknown monitor command: {message_type}"
        })