"""
Document models for the RAG system
"""

from datetime import datetime
from typing import Dict, Any, Optional, List
from sqlalchemy import Column, String, Text, DateTime, JSON, Float, Integer
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel

Base = declarative_base()

class Document(Base):
    """Document model for database storage"""
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    source = Column(String, nullable=False)
    doc_metadata = Column(JSON, default={})
    status = Column(String, default="processing")  # processing, indexed, error
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DocumentChunk(Base):
    """Document chunk model for vector storage"""
    __tablename__ = "document_chunks"
    
    id = Column(String, primary_key=True)
    document_id = Column(String, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(JSON)  # Store as JSON array
    doc_metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)

class Query(Base):
    """Query log model"""
    __tablename__ = "queries"
    
    id = Column(String, primary_key=True)
    query = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    model_used = Column(String, nullable=False)
    sources_count = Column(Integer, default=0)
    processing_time = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

# Pydantic models for API
class DocumentCreate(BaseModel):
    title: str
    content: str
    source: str = "upload"
    doc_metadata: Dict[str, Any] = {}

class DocumentResponse(BaseModel):
    id: str
    title: str
    content: str
    source: str
    doc_metadata: Dict[str, Any]
    status: str
    created_at: datetime
    updated_at: datetime

class DocumentChunkResponse(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    content: str
    doc_metadata: Dict[str, Any]
    created_at: datetime

class QueryResponse(BaseModel):
    id: str
    query: str
    answer: str
    model_used: str
    sources_count: int
    processing_time: float
    created_at: datetime
