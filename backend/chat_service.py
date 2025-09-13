"""
Chat Service for Conversational RAG
Provides chat history, threading, and conversation management
"""

import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict

@dataclass
class ChatMessage:
    """Individual chat message"""
    id: str
    thread_id: str
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: str
    sources: Optional[List[Dict[str, Any]]] = None
    search_method: Optional[str] = None
    processing_time: Optional[float] = None

@dataclass
class ChatThread:
    """Chat conversation thread"""
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int
    last_message: Optional[str] = None

class ChatService:
    """Service for managing chat conversations and history"""
    
    def __init__(self):
        # In-memory storage for chat data
        self.chat_threads: Dict[str, ChatThread] = {}
        self.chat_messages: Dict[str, List[ChatMessage]] = {}
        self.current_thread_id: Optional[str] = None
    
    def create_thread(self, title: str = None) -> ChatThread:
        """Create a new chat thread"""
        thread_id = str(uuid.uuid4())
        
        if not title:
            title = f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        
        thread = ChatThread(
            id=thread_id,
            title=title,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            message_count=0
        )
        
        self.chat_threads[thread_id] = thread
        self.chat_messages[thread_id] = []
        self.current_thread_id = thread_id
        
        return thread
    
    def get_thread(self, thread_id: str) -> Optional[ChatThread]:
        """Get a chat thread by ID"""
        return self.chat_threads.get(thread_id)
    
    def list_threads(self) -> List[ChatThread]:
        """List all chat threads"""
        return sorted(
            list(self.chat_threads.values()),
            key=lambda x: x.updated_at,
            reverse=True
        )
    
    def add_message(self, thread_id: str, role: str, content: str, 
                   sources: Optional[List[Dict]] = None, 
                   search_method: Optional[str] = None,
                   processing_time: Optional[float] = None) -> ChatMessage:
        """Add a message to a chat thread"""
        if thread_id not in self.chat_threads:
            raise ValueError(f"Thread {thread_id} not found")
        
        message = ChatMessage(
            id=str(uuid.uuid4()),
            thread_id=thread_id,
            role=role,
            content=content,
            timestamp=datetime.now().isoformat(),
            sources=sources,
            search_method=search_method,
            processing_time=processing_time
        )
        
        self.chat_messages[thread_id].append(message)
        
        # Update thread metadata
        thread = self.chat_threads[thread_id]
        thread.message_count += 1
        thread.updated_at = datetime.now().isoformat()
        thread.last_message = content[:100] + "..." if len(content) > 100 else content
        
        # Update thread title if it's the first message
        if thread.message_count == 1 and role == "user":
            thread.title = content[:50] + "..." if len(content) > 50 else content
        
        return message
    
    def get_messages(self, thread_id: str) -> List[ChatMessage]:
        """Get all messages in a thread"""
        return self.chat_messages.get(thread_id, [])
    
    def delete_thread(self, thread_id: str) -> bool:
        """Delete a chat thread and all its messages"""
        if thread_id in self.chat_threads:
            del self.chat_threads[thread_id]
            del self.chat_messages[thread_id]
            
            if self.current_thread_id == thread_id:
                self.current_thread_id = None
            
            return True
        return False
    
    def export_thread(self, thread_id: str) -> Dict[str, Any]:
        """Export a thread for sharing"""
        if thread_id not in self.chat_threads:
            return {"error": "Thread not found"}
        
        thread = self.chat_threads[thread_id]
        messages = self.chat_messages[thread_id]
        
        return {
            "thread": asdict(thread),
            "messages": [asdict(msg) for msg in messages],
            "exported_at": datetime.now().isoformat()
        }
    
    def get_conversation_context(self, thread_id: str, max_messages: int = 10) -> str:
        """Get recent conversation context for RAG"""
        messages = self.get_messages(thread_id)
        if not messages:
            return ""
        
        # Get last N messages
        recent_messages = messages[-max_messages:]
        
        context_parts = []
        for msg in recent_messages:
            role_label = "User" if msg.role == "user" else "Assistant"
            context_parts.append(f"{role_label}: {msg.content}")
        
        return "\n\n".join(context_parts)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get chat service statistics"""
        total_threads = len(self.chat_threads)
        total_messages = sum(len(msgs) for msgs in self.chat_messages.values())
        
        return {
            "total_threads": total_threads,
            "total_messages": total_messages,
            "current_thread_id": self.current_thread_id,
            "active_threads": len([t for t in self.chat_threads.values() 
                                 if t.message_count > 0])
        }


# Global chat service instance
chat_service = ChatService()
