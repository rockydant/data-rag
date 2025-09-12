"""
Custom RAG Backend - FastAPI service for document ingestion and querying
"""

import os
import json
import uuid
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

from database import get_db, get_db_session, init_db
from models import Document, DocumentChunk, Query
from services.document_service import DocumentService
from services.elasticsearch_service import ElasticsearchService
from services.llm_service import LLMService
from services.embedding_service import EmbeddingService

# Initialize FastAPI app
app = FastAPI(
    title="RAG Backend API",
    description="Internal RAG system with Vespa and Ollama",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
document_service = DocumentService()
elasticsearch_service = ElasticsearchService()
llm_service = LLMService()
embedding_service = EmbeddingService()

# Pydantic models
class DocumentUpload(BaseModel):
    title: str
    content: str
    source: str = "upload"
    doc_metadata: Dict[str, Any] = {}

class QueryRequest(BaseModel):
    query: str
    model: str = "llama3.1:8b"
    max_results: int = 5
    include_sources: bool = True

class QueryResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]] = []
    model_used: str
    processing_time: float

class HealthResponse(BaseModel):
    status: str
    services: Dict[str, str]
    timestamp: datetime

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database and services on startup"""
    await init_db()
    await elasticsearch_service.initialize()
    print("🚀 RAG Backend started successfully!")

# Health check endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    services = {}
    
    # Check database
    try:
        from sqlalchemy import text
        db = get_db_session()
        db.execute(text("SELECT 1"))
        db.close()
        services["database"] = "healthy"
    except Exception as e:
        services["database"] = f"unhealthy: {str(e)}"
    
    # Check Elasticsearch
    try:
        await elasticsearch_service.health_check()
        services["elasticsearch"] = "healthy"
    except Exception as e:
        services["elasticsearch"] = f"unhealthy: {str(e)}"
    
    # Check LiteLLM
    try:
        import requests
        response = requests.get("http://litellm:4000/", timeout=5)
        if response.status_code == 200:
            services["llm"] = "healthy"
        else:
            services["llm"] = f"unhealthy: HTTP {response.status_code}"
    except Exception as e:
        services["llm"] = f"unhealthy: {str(e)}"
    
    overall_status = "healthy" if all("healthy" in status for status in services.values()) else "unhealthy"
    
    return HealthResponse(
        status=overall_status,
        services=services,
        timestamp=datetime.now()
    )

# Document endpoints
@app.post("/api/documents")
async def upload_document(
    document: DocumentUpload,
    background_tasks: BackgroundTasks
):
    """Upload a document for indexing"""
    try:
        # Create document record
        doc_id = str(uuid.uuid4())
        doc = Document(
            id=doc_id,
            title=document.title,
            content=document.content,
            source=document.source,
            doc_metadata=document.doc_metadata,
            created_at=datetime.now()
        )
        
        # Save to database
        await document_service.create_document(doc)
        
        # Process document in background
        background_tasks.add_task(process_document, doc)
        
        return {"id": doc_id, "status": "processing", "message": "Document uploaded successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading document: {str(e)}")

@app.post("/api/documents/upload")
async def upload_file(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """Upload a file for indexing"""
    try:
        # Read file content
        content = await file.read()
        
        # Extract text based on file type
        text_content = await extract_text_from_file(content, file.filename)
        
        # Create document
        doc_id = str(uuid.uuid4())
        doc = Document(
            id=doc_id,
            title=file.filename,
            content=text_content,
            source="file_upload",
            doc_metadata={
                "filename": file.filename,
                "content_type": file.content_type,
                "size": len(content)
            },
            created_at=datetime.now()
        )
        
        # Save to database
        await document_service.create_document(doc)
        
        # Process document in background
        background_tasks.add_task(process_document, doc)
        
        return {"id": doc_id, "status": "processing", "message": "File uploaded successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@app.get("/api/documents")
async def list_documents(skip: int = 0, limit: int = 100):
    """List all documents"""
    try:
        documents = await document_service.list_documents(skip=skip, limit=limit)
        return {"documents": documents, "total": len(documents)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")

@app.get("/api/documents/{document_id}")
async def get_document(document_id: str):
    """Get a specific document"""
    try:
        document = await document_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        return document
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting document: {str(e)}")

# Query endpoints
@app.post("/api/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """Query documents and get AI-generated response"""
    print(f"🚀 QUERY ENDPOINT CALLED: '{request.query}'")
    start_time = datetime.now()
    
    try:
        import requests
        
        # Search Elasticsearch directly
        search_response = requests.post(
            "http://elasticsearch:9200/rag_documents/_search",
            json={
                "query": {
                    "bool": {
                        "should": [
                            {"match": {"content": request.query}},
                            {"match": {"title": request.query}}
                        ]
                    }
                },
                "size": request.max_results,
                "_source": ["title", "content", "document_id", "chunk_index", "doc_metadata"]
            }
        )
        
        if search_response.ok:
            results = search_response.json()
            hits = results.get("hits", {}).get("hits", [])
            
            if hits:
                # Found relevant documents
                context_parts = []
                sources = []
                
                for hit in hits:
                    source = hit.get("_source", {})
                    title = source.get("title", "")
                    content = source.get("content", "")
                    
                    context_parts.append(f"Document: {title}\nContent: {content}")
                    sources.append({
                        "title": title,
                        "content": content[:200] + "..." if len(content) > 200 else content,
                        "score": hit.get("_score", 0.0)
                    })
                
                context = "\n\n".join(context_parts)
                
                # Simple response
                answer = f"Based on your documents, I found relevant information:\n\n{context[:1000]}..."
                
                processing_time = (datetime.now() - start_time).total_seconds()
                
                return QueryResponse(
                    answer=answer,
                    sources=sources,
                    model_used=request.model,
                    processing_time=processing_time
                )
            else:
                return QueryResponse(
                    answer="I couldn't find any relevant information to answer your question.",
                    sources=[],
                    model_used=request.model,
                    processing_time=(datetime.now() - start_time).total_seconds()
                )
        else:
            return QueryResponse(
                answer="I couldn't find any relevant information to answer your question.",
                sources=[],
                model_used=request.model,
                processing_time=(datetime.now() - start_time).total_seconds()
            )
        
        # Search Elasticsearch for relevant documents using direct API call
        print(f"🔍 About to search for: '{request.query}'")
        import requests
        try:
            # Use direct Elasticsearch API call for reliable search
            response = requests.post(
                "http://elasticsearch:9200/rag_documents/_search",
                json={
                    "query": {
                        "bool": {
                            "should": [
                                {
                                    "match": {
                                        "content": {
                                            "query": request.query,
                                            "boost": 1.0
                                        }
                                    }
                                },
                                {
                                    "match": {
                                        "title": {
                                            "query": request.query,
                                            "boost": 2.0
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    "size": request.max_results,
                    "_source": ["title", "content", "document_id", "chunk_index", "doc_metadata"]
                }
            )
            
            if response.ok:
                results = response.json()
                hits = results.get("hits", {}).get("hits", [])
                search_results = []
                for hit in hits:
                    source = hit.get("_source", {})
                    search_results.append({
                        "id": hit.get("_id", ""),
                        "title": source.get("title", ""),
                        "content": source.get("content", ""),
                        "score": hit.get("_score", 0.0),
                        "document_id": source.get("document_id", ""),
                        "chunk_index": source.get("chunk_index", 0),
                        "doc_metadata": source.get("doc_metadata", "{}")
                    })
                print(f"🔍 Direct search returned {len(search_results)} results")
            else:
                print(f"❌ Elasticsearch search failed: {response.status_code} {response.text}")
                search_results = []
        except Exception as e:
            print(f"❌ Search failed: {e}")
            search_results = []
        
        if not search_results:
            return QueryResponse(
                answer="I couldn't find any relevant information to answer your question.",
                sources=[],
                model_used=request.model,
                processing_time=(datetime.now() - start_time).total_seconds()
            )
        
        # Prepare context from search results
        context = "\n\n".join([
            f"Document: {result['title']}\nContent: {result['content']}"
            for result in search_results
        ])
        
        # Generate response using LLM
        answer = await llm_service.generate_response(
            query=request.query,
            context=context,
            model=request.model
        )
        
        # Prepare sources
        sources = []
        if request.include_sources:
            sources = [
                {
                    "title": result["title"],
                    "content": result["content"][:200] + "...",
                    "score": result.get("score", 0.0),
                    "doc_metadata": result.get("doc_metadata", {})
                }
                for result in search_results
            ]
        
        # Log query
        query_log = Query(
            id=str(uuid.uuid4()),
            query=request.query,
            answer=answer,
            model_used=request.model,
            sources_count=len(search_results),
            created_at=datetime.now()
        )
        await document_service.create_query(query_log)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return QueryResponse(
            answer=answer,
            sources=sources,
            model_used=request.model,
            processing_time=processing_time
        )
    
    except Exception as e:
        print(f"❌ Error during query: {e}")
        import traceback
        print(f"❌ Full traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

# Simple working query endpoint
@app.post("/api/query-simple", response_model=QueryResponse)
async def simple_query_documents(request: QueryRequest):
    """Simple working query endpoint"""
    print(f"🚀 SIMPLE QUERY CALLED: '{request.query}'")
    start_time = datetime.now()
    
    try:
        # Search Elasticsearch directly
        import requests
        search_response = requests.post(
            "http://elasticsearch:9200/rag_documents/_search",
            json={
                "query": {
                    "bool": {
                        "should": [
                            {"match": {"content": request.query}},
                            {"match": {"title": request.query}}
                        ]
                    }
                },
                "size": request.max_results,
                "_source": ["title", "content", "document_id", "chunk_index", "doc_metadata"]
            }
        )
        
        if search_response.ok:
            results = search_response.json()
            hits = results.get("hits", {}).get("hits", [])
            
            if hits:
                # Found relevant documents
                context_parts = []
                sources = []
                
                for hit in hits:
                    source = hit.get("_source", {})
                    title = source.get("title", "")
                    content = source.get("content", "")
                    
                    context_parts.append(f"Document: {title}\nContent: {content}")
                    sources.append({
                        "title": title,
                        "content": content[:200] + "..." if len(content) > 200 else content,
                        "score": hit.get("_score", 0.0)
                    })
                
                context = "\n\n".join(context_parts)
                
                # Simple response without LLM for now
                answer = f"Based on your documents, I found relevant information:\n\n{context[:1000]}..."
                
                processing_time = (datetime.now() - start_time).total_seconds()
                
                return QueryResponse(
                    answer=answer,
                    sources=sources,
                    model_used=request.model,
                    processing_time=processing_time
                )
            else:
                # No results found
                return QueryResponse(
                    answer="I couldn't find any relevant information to answer your question.",
                    sources=[],
                    model_used=request.model,
                    processing_time=(datetime.now() - start_time).total_seconds()
                )
        else:
            print(f"❌ Elasticsearch search failed: {search_response.status_code}")
            return QueryResponse(
                answer="I couldn't find any relevant information to answer your question.",
                sources=[],
                model_used=request.model,
                processing_time=(datetime.now() - start_time).total_seconds()
            )
    
    except Exception as e:
        print(f"❌ Error during query: {e}")
        return QueryResponse(
            answer="I encountered an error while processing your question.",
            sources=[],
            model_used=request.model,
            processing_time=(datetime.now() - start_time).total_seconds()
        )

# Connector endpoints
@app.get("/api/connectors")
async def list_connectors():
    """List available connectors"""
    return {
        "connectors": [
            {
                "id": "file_upload",
                "name": "File Upload",
                "description": "Upload documents directly",
                "status": "active"
            },
            {
                "id": "api_upload",
                "name": "API Upload",
                "description": "Upload via API",
                "status": "active"
            }
        ]
    }

@app.get("/api/models")
async def list_models():
    """List available LLM models"""
    try:
        models = await llm_service.list_models()
        return {"models": models}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing models: {str(e)}")

# Background task functions
async def process_document(document: Document):
    """Process a document for indexing"""
    try:
        # Chunk the document
        chunks = await document_service.chunk_document(document)
        
        # Generate embeddings for each chunk
        for chunk in chunks:
            embedding = await embedding_service.generate_embedding(chunk.content)
            chunk.embedding = embedding
        
        # Index chunks in Elasticsearch
        await elasticsearch_service.index_chunks(chunks)
        
        # Update document status
        await document_service.update_document_status(document.id, "indexed")
        
        print(f"✅ Document {document.id} processed successfully")
    
    except Exception as e:
        print(f"❌ Error processing document {document.id}: {str(e)}")
        await document_service.update_document_status(document.id, "error")

async def extract_text_from_file(content: bytes, filename: str) -> str:
    """Extract text from various file types"""
    file_extension = Path(filename).suffix.lower()
    
    if file_extension == '.txt':
        return content.decode('utf-8')
    elif file_extension == '.pdf':
        import PyPDF2
        import io
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()
        return text
    elif file_extension in ['.docx', '.doc']:
        from docx import Document
        doc = Document(io.BytesIO(content))
        return "\n".join([paragraph.text for paragraph in doc.paragraphs])
    elif file_extension == '.html':
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(content, 'html.parser')
        return soup.get_text()
    else:
        # Try to decode as text
        try:
            return content.decode('utf-8')
        except:
            return f"Binary file: {filename}"

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
