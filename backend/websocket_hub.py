import asyncio
import json
import logging
from typing import Dict, List, Any
from fastapi import WebSocket, WebSocketDisconnect
from datetime import datetime

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Manages WebSocket connections for real-time progress updates"""
    
    def __init__(self):
        # Store active connections by session ID
        self.active_connections: Dict[str, WebSocket] = {}
        # Store connection metadata
        self.connection_metadata: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, session_id: str, client_info: Dict[str, Any] = None):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        self.connection_metadata[session_id] = {
            "connected_at": datetime.now().isoformat(),
            "client_info": client_info or {},
            "last_activity": datetime.now().isoformat()
        }
        logger.info(f"WebSocket connected: {session_id}")
        
        # Send welcome message
        await self.send_personal_message({
            "type": "connection_established",
            "message": "Connected to progress updates",
            "session_id": session_id,
            "timestamp": datetime.now().isoformat()
        }, session_id)
    
    def disconnect(self, session_id: str):
        """Remove a WebSocket connection"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
        if session_id in self.connection_metadata:
            del self.connection_metadata[session_id]
        logger.info(f"WebSocket disconnected: {session_id}")
    
    async def send_personal_message(self, message: Dict[str, Any], session_id: str):
        """Send a message to a specific connection"""
        if session_id in self.active_connections:
            try:
                await self.active_connections[session_id].send_text(json.dumps(message))
                self.connection_metadata[session_id]["last_activity"] = datetime.now().isoformat()
            except Exception as e:
                logger.error(f"Error sending message to {session_id}: {e}")
                self.disconnect(session_id)
    
    async def broadcast_message(self, message: Dict[str, Any]):
        """Send a message to all active connections"""
        disconnected_sessions = []
        for session_id, connection in self.active_connections.items():
            try:
                await connection.send_text(json.dumps(message))
                self.connection_metadata[session_id]["last_activity"] = datetime.now().isoformat()
            except Exception as e:
                logger.error(f"Error broadcasting to {session_id}: {e}")
                disconnected_sessions.append(session_id)
        
        # Clean up disconnected sessions
        for session_id in disconnected_sessions:
            self.disconnect(session_id)
    
    async def send_progress_update(self, session_id: str, progress_data: Dict[str, Any]):
        """Send progress update to a specific session"""
        message = {
            "type": "progress_update",
            "timestamp": datetime.now().isoformat(),
            **progress_data
        }
        await self.send_personal_message(message, session_id)
    
    async def send_batch_progress(self, session_id: str, batch_data: Dict[str, Any]):
        """Send batch processing progress update"""
        message = {
            "type": "batch_progress",
            "timestamp": datetime.now().isoformat(),
            **batch_data
        }
        await self.send_personal_message(message, session_id)
    
    async def send_file_progress(self, session_id: str, file_data: Dict[str, Any]):
        """Send individual file processing progress"""
        message = {
            "type": "file_progress",
            "timestamp": datetime.now().isoformat(),
            **file_data
        }
        await self.send_personal_message(message, session_id)
    
    async def send_completion_message(self, session_id: str, completion_data: Dict[str, Any]):
        """Send completion message"""
        message = {
            "type": "completion",
            "timestamp": datetime.now().isoformat(),
            **completion_data
        }
        await self.send_personal_message(message, session_id)
    
    async def send_error_message(self, session_id: str, error_data: Dict[str, Any]):
        """Send error message"""
        message = {
            "type": "error",
            "timestamp": datetime.now().isoformat(),
            **error_data
        }
        await self.send_personal_message(message, session_id)
    
    def get_connection_count(self) -> int:
        """Get the number of active connections"""
        return len(self.active_connections)
    
    def get_connection_info(self) -> Dict[str, Any]:
        """Get information about all connections"""
        return {
            "active_connections": len(self.active_connections),
            "sessions": list(self.active_connections.keys()),
            "metadata": self.connection_metadata
        }

# Global connection manager instance
connection_manager = ConnectionManager()

class ProgressTracker:
    """Tracks and broadcasts progress updates for long-running operations"""
    
    def __init__(self, session_id: str, operation_type: str = "indexing"):
        self.session_id = session_id
        self.operation_type = operation_type
        self.start_time = datetime.now()
        self.current_progress = 0
        self.total_items = 0
        self.processed_items = 0
        self.current_batch = 0
        self.total_batches = 0
        self.batch_progress = 0
        self.status_message = "Starting operation..."
        self.errors = []
        self.is_completed = False
    
    async def update_overall_progress(self, processed: int, total: int, status: str = None):
        """Update overall progress"""
        self.processed_items = processed
        self.total_items = total
        self.current_progress = (processed / total * 100) if total > 0 else 0
        if status:
            self.status_message = status
        
        await connection_manager.send_progress_update(self.session_id, {
            "operation_type": self.operation_type,
            "overall_progress": self.current_progress,
            "processed_items": self.processed_items,
            "total_items": self.total_items,
            "status_message": self.status_message,
            "elapsed_time": (datetime.now() - self.start_time).total_seconds()
        })
    
    async def update_batch_progress(self, batch_num: int, total_batches: int, batch_progress: float, status: str = None):
        """Update batch progress"""
        self.current_batch = batch_num
        self.total_batches = total_batches
        self.batch_progress = batch_progress
        if status:
            self.status_message = status
        
        await connection_manager.send_batch_progress(self.session_id, {
            "operation_type": self.operation_type,
            "current_batch": self.current_batch,
            "total_batches": self.total_batches,
            "batch_progress": self.batch_progress,
            "overall_progress": self.current_progress,
            "status_message": self.status_message,
            "elapsed_time": (datetime.now() - self.start_time).total_seconds()
        })
    
    async def update_file_progress(self, file_name: str, file_status: str, file_progress: float = None):
        """Update individual file progress"""
        await connection_manager.send_file_progress(self.session_id, {
            "operation_type": self.operation_type,
            "file_name": file_name,
            "file_status": file_status,
            "file_progress": file_progress,
            "overall_progress": self.current_progress,
            "batch_progress": self.batch_progress,
            "status_message": self.status_message,
            "elapsed_time": (datetime.now() - self.start_time).total_seconds()
        })
    
    async def add_error(self, error_message: str, file_name: str = None):
        """Add an error to the tracking"""
        error_data = {
            "message": error_message,
            "file_name": file_name,
            "timestamp": datetime.now().isoformat()
        }
        self.errors.append(error_data)
        
        await connection_manager.send_error_message(self.session_id, {
            "operation_type": self.operation_type,
            "error": error_data,
            "total_errors": len(self.errors),
            "overall_progress": self.current_progress
        })
    
    async def complete(self, success: bool = True, final_message: str = None):
        """Mark operation as completed"""
        self.is_completed = True
        completion_time = datetime.now()
        total_time = (completion_time - self.start_time).total_seconds()
        
        await connection_manager.send_completion_message(self.session_id, {
            "operation_type": self.operation_type,
            "success": success,
            "final_message": final_message or ("Operation completed successfully" if success else "Operation completed with errors"),
            "total_items": self.total_items,
            "processed_items": self.processed_items,
            "total_errors": len(self.errors),
            "total_time": total_time,
            "errors": self.errors if not success else []
        })
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the progress"""
        return {
            "operation_type": self.operation_type,
            "is_completed": self.is_completed,
            "overall_progress": self.current_progress,
            "processed_items": self.processed_items,
            "total_items": self.total_items,
            "current_batch": self.current_batch,
            "total_batches": self.total_batches,
            "batch_progress": self.batch_progress,
            "status_message": self.status_message,
            "total_errors": len(self.errors),
            "elapsed_time": (datetime.now() - self.start_time).total_seconds()
        }
