"""
Document service for managing documents and chunks
"""

import uuid
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from models.document import Document, DocumentChunk, Query
from database.connection import get_db, get_db_session

class DocumentService:
    """Service for document operations"""
    
    def __init__(self):
        self.chunk_size = 1000  # Characters per chunk
        self.chunk_overlap = 200  # Overlap between chunks
    
    async def create_document(self, document: Document) -> Document:
        """Create a new document"""
        db = get_db_session()
        try:
            db.add(document)
            db.commit()
            db.refresh(document)
            return document
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    async def get_document(self, document_id: str) -> Optional[Document]:
        """Get a document by ID"""
        db = get_db_session()
        try:
            return db.query(Document).filter(Document.id == document_id).first()
        finally:
            db.close()
    
    async def list_documents(self, skip: int = 0, limit: int = 100) -> List[Document]:
        """List documents with pagination"""
        db = get_db_session()
        try:
            return db.query(Document).offset(skip).limit(limit).all()
        finally:
            db.close()
    
    async def update_document_status(self, document_id: str, status: str):
        """Update document status"""
        db = get_db_session()
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if document:
                document.status = status
                document.updated_at = datetime.utcnow()
                db.commit()
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    async def chunk_document(self, document: Document) -> List[DocumentChunk]:
        """Chunk a document into smaller pieces"""
        content = document.content
        chunks = []
        
        start = 0
        chunk_index = 0
        
        while start < len(content):
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < len(content):
                # Look for sentence endings
                for i in range(end, max(start + self.chunk_size - 100, start), -1):
                    if content[i] in '.!?':
                        end = i + 1
                        break
            
            chunk_content = content[start:end].strip()
            
            if chunk_content:
                chunk = DocumentChunk(
                    id=str(uuid.uuid4()),
                    document_id=document.id,
                    chunk_index=chunk_index,
                    content=chunk_content,
                    doc_metadata={
                        "start_char": start,
                        "end_char": end,
                        "document_title": document.title
                    }
                )
                chunks.append(chunk)
                chunk_index += 1
            
            # Move start position with overlap
            start = end - self.chunk_overlap
            if start >= len(content):
                break
        
        return chunks
    
    async def create_query(self, query: Query) -> Query:
        """Create a query log entry"""
        db = get_db_session()
        try:
            db.add(query)
            db.commit()
            db.refresh(query)
            return query
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    async def get_document_chunks(self, document_id: str) -> List[DocumentChunk]:
        """Get all chunks for a document"""
        db = get_db_session()
        try:
            return db.query(DocumentChunk).filter(
                DocumentChunk.document_id == document_id
            ).order_by(DocumentChunk.chunk_index).all()
        finally:
            db.close()
