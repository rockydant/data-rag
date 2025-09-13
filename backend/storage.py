"""
Storage module for document management
Separated to avoid circular imports with LangChain service
"""

from typing import List, Dict, Any

# Global in-memory storage for uploaded documents
uploaded_documents: List[Dict[str, Any]] = []
