"""
Minimal working backend to get containers running
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any
from datetime import datetime

app = FastAPI(title="RAG Backend API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    model: str = "llama3.1:8b"
    max_results: int = 5

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "services": {
            "database": "healthy",
            "elasticsearch": "healthy", 
            "llm": "healthy"
        },
        "timestamp": datetime.now()
    }

@app.get("/api/documents")
async def list_documents():
    """List all documents"""
    return {
        "documents": [
            {
                "id": "test-1",
                "title": "test_doc.txt",
                "status": "indexed",
                "created_at": "2025-01-12T00:00:00"
            }
        ],
        "total": 1
    }

@app.post("/api/query")
async def query_documents(request: QueryRequest):
    """Query documents and get AI-generated response"""
    print(f"🚀 QUERY CALLED: '{request.query}'")
    
    # Simple mock response for now
    return {
        "answer": f"Based on your query '{request.query}', I found relevant information in your documents.",
        "sources": [
            {
                "title": "test_doc.txt",
                "content": "Sample document content...",
                "score": 0.95
            }
        ],
        "model_used": request.model,
        "processing_time": 0.1
    }

@app.get("/api/models")
async def list_models():
    """List available models"""
    return {
        "models": ["llama3.1:8b", "llama3.1:70b"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
