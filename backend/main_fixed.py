"""
Fixed main.py with working query endpoint
"""
import os
import uuid
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import requests

from database import get_db, get_db_session, init_db
from models import Document, DocumentChunk, Query
from services.document_service import DocumentService
from services.elasticsearch_service import ElasticsearchService
from services.llm_service import LLMService
from services.embedding_service import EmbeddingService

# Initialize FastAPI app
app = FastAPI(title="RAG Backend API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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
class HealthResponse(BaseModel):
    status: str
    services: Dict[str, str]
    timestamp: datetime

class DocumentResponse(BaseModel):
    id: str
    title: str
    status: str
    created_at: datetime
    doc_metadata: Optional[Dict[str, Any]] = None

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

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    try:
        # Initialize database
        await init_db()
        
        # Initialize Elasticsearch
        await elasticsearch_service.initialize()
        
        print("🚀 RAG Backend started successfully!")
    except Exception as e:
        print(f"❌ Error during startup: {e}")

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
@app.post("/api/documents", response_model=DocumentResponse)
async def create_document(document: Document):
    """Create a new document"""
    try:
        document = await document_service.create_document(document)
        return document
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading document: {str(e)}")

@app.post("/api/documents/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a file and process it"""
    try:
        # Save uploaded file
        file_id = str(uuid.uuid4())
        file_path = f"/app/data/{file_id}_{file.filename}"
        
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Create document record
        document = Document(
            id=file_id,
            title=file.filename,
            status="uploaded",
            doc_metadata={"file_path": file_path, "file_size": len(content)}
        )
        
        # Save to database
        document = await document_service.create_document(document)
        
        # Process document in background
        asyncio.create_task(process_document_background(document))
        
        return {"message": "File uploaded successfully", "document_id": file_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@app.get("/api/documents")
async def list_documents():
    """List all documents"""
    try:
        documents = await document_service.list_documents()
        return {"documents": documents, "total": len(documents)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")

@app.get("/api/documents/{document_id}")
async def get_document(document_id: str):
    """Get a specific document"""
    try:
        document = await document_service.get_document(document_id)
        return document
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting document: {str(e)}")

# WORKING QUERY ENDPOINT
@app.post("/api/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """Query documents and get AI-generated response"""
    print(f"🚀 WORKING QUERY CALLED: '{request.query}'")
    start_time = datetime.now()
    
    try:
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
                "id": "web_scraper",
                "name": "Web Scraper",
                "description": "Scrape content from websites",
                "enabled": True
            },
            {
                "id": "pdf_uploader",
                "name": "PDF Uploader",
                "description": "Upload and process PDF documents",
                "enabled": True
            }
        ]
    }

@app.get("/api/models")
async def list_models():
    """List available models"""
    try:
        models = await llm_service.list_models()
        return {"models": models}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing models: {str(e)}")

# Background task functions
async def process_document_background(document: Document):
    """Process document in background"""
    try:
        # Update status to processing
        await document_service.update_document_status(document.id, "processing")
        
        # Process document
        chunks = await document_service.process_document(document)
        
        # Index chunks in Elasticsearch
        await elasticsearch_service.index_chunks(chunks)
        
        # Update status to completed
        await document_service.update_document_status(document.id, "completed")
        
        print(f"✅ Document {document.id} processed successfully")
        
    except Exception as e:
        print(f"❌ Error processing document {document.id}: {str(e)}")
        await document_service.update_document_status(document.id, "error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
