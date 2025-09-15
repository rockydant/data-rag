"""
Chat functionality endpoints
"""
import logging
from fastapi import APIRouter
from typing import Dict, Any

from chat_service import chat_service

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/chat", tags=["chat"])

# Service availability flags
CHAT_AVAILABLE = True

@router.post("/threads")
async def create_chat_thread(request: dict = None):
    """Create a new chat thread"""
    try:
        if not CHAT_AVAILABLE or not chat_service:
            return {"error": "Chat service not available"}
        
        thread_name = request.get("name", "New Chat") if request else "New Chat"
        thread = await chat_service.create_thread(thread_name)
        
        return {
            "success": True,
            "thread": thread,
            "message": "Chat thread created successfully"
        }
        
    except Exception as e:
        logger.error(f"Error creating chat thread: {e}")
        return {"error": f"Failed to create chat thread: {str(e)}"}

@router.get("/threads")
async def list_chat_threads():
    """List all chat threads"""
    try:
        if not CHAT_AVAILABLE or not chat_service:
            return {"error": "Chat service not available"}
        
        threads = await chat_service.list_threads()
        
        return {
            "success": True,
            "threads": threads,
            "count": len(threads)
        }
        
    except Exception as e:
        logger.error(f"Error listing chat threads: {e}")
        return {"error": f"Failed to list chat threads: {str(e)}"}

@router.get("/threads/{thread_id}")
async def get_chat_thread(thread_id: str):
    """Get a specific chat thread with messages"""
    try:
        if not CHAT_AVAILABLE or not chat_service:
            return {"error": "Chat service not available"}
        
        thread = await chat_service.get_thread(thread_id)
        
        if not thread:
            return {"error": "Thread not found"}
        
        return {
            "success": True,
            "thread": thread
        }
        
    except Exception as e:
        logger.error(f"Error getting chat thread: {e}")
        return {"error": f"Failed to get chat thread: {str(e)}"}

@router.post("/threads/{thread_id}/messages")
async def send_chat_message(thread_id: str, request: dict):
    """Send a message in a chat thread"""
    try:
        if not CHAT_AVAILABLE or not chat_service:
            return {"error": "Chat service not available"}
        
        message = request.get("message", "")
        search_method = request.get("search_method", "hybrid")
        model = request.get("model", "llama3.1:8b")
        
        if not message:
            return {"error": "Message is required"}
        
        # Send message and get response
        response = await chat_service.send_message(
            thread_id=thread_id,
            message=message,
            search_method=search_method,
            model=model
        )
        
        return {
            "success": True,
            "response": response,
            "thread_id": thread_id
        }
        
    except Exception as e:
        logger.error(f"Error sending chat message: {e}")
        return {"error": f"Failed to send message: {str(e)}"}

@router.delete("/threads/{thread_id}")
async def delete_chat_thread(thread_id: str):
    """Delete a chat thread"""
    try:
        if not CHAT_AVAILABLE or not chat_service:
            return {"error": "Chat service not available"}
        
        success = await chat_service.delete_thread(thread_id)
        
        if success:
            return {
                "success": True,
                "message": "Chat thread deleted successfully"
            }
        else:
            return {"error": "Failed to delete chat thread"}
            
    except Exception as e:
        logger.error(f"Error deleting chat thread: {e}")
        return {"error": f"Failed to delete chat thread: {str(e)}"}

@router.get("/threads/{thread_id}/export")
async def export_chat_thread(thread_id: str):
    """Export a chat thread for sharing"""
    try:
        if not CHAT_AVAILABLE or not chat_service:
            return {"error": "Chat service not available"}
        
        export_data = await chat_service.export_thread(thread_id)
        
        if export_data:
            return {
                "success": True,
                "export_data": export_data
            }
        else:
            return {"error": "Failed to export chat thread"}
            
    except Exception as e:
        logger.error(f"Error exporting chat thread: {e}")
        return {"error": f"Failed to export chat thread: {str(e)}"}

@router.get("/stats")
async def get_chat_stats():
    """Get chat service statistics"""
    try:
        if not CHAT_AVAILABLE or not chat_service:
            return {"error": "Chat service not available"}
        
        stats = await chat_service.get_stats()
        
        return {
            "success": True,
            "stats": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting chat stats: {e}")
        return {"error": f"Failed to get chat stats: {str(e)}"}
