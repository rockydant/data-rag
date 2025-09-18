"""
Search and query endpoints
"""
import logging
import httpx
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from langchain_service import langchain_service

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/search", tags=["search"])

# Service availability flags
LANGCHAIN_AVAILABLE = True

class QueryRequest(BaseModel):
    query: str
    model: str = "llama3.1:8b"
    max_results: int = 5
    search_method: str = "hybrid"  # semantic, keyword, hybrid
    include_sources: bool = True

@router.get("/langchain/status")
async def langchain_status():
    """Get LangChain service status"""
    try:
        if not LANGCHAIN_AVAILABLE:
            return {
                "available": False,
                "message": "LangChain service not available"
            }
        
        # Get vector store info
        vector_store_info = {}
        if langchain_service and hasattr(langchain_service, 'vector_store'):
            try:
                collection = langchain_service.vector_store._collection
                vector_store_info = {
                    "collection_name": collection.name,
                    "document_count": collection.count(),
                    "embedding_function": str(type(collection._embedding_function).__name__)
                }
            except Exception as e:
                vector_store_info = {"error": str(e)}
        
        return {
            "available": True,
            "message": "LangChain service is running",
            "vector_store": vector_store_info,
            "embedding_model": "llama3.1:8b",
            "chunk_size": 1000,
            "chunk_overlap": 200
        }
        
    except Exception as e:
        logger.error(f"Error getting LangChain status: {e}")
        return {
            "available": False,
            "error": str(e)
        }

@router.post("/langchain/rebuild")
async def rebuild_vectorstore():
    """Rebuild the LangChain vector store from all documents"""
    try:
        if not LANGCHAIN_AVAILABLE or not langchain_service:
            return {"error": "LangChain service not available"}
        
        # Rebuild vector store
        success = langchain_service.rebuild_vectorstore()
        
        if success:
            return {
                "success": True,
                "message": "Vector store rebuilt successfully"
            }
        else:
            return {
                "success": False,
                "error": "Failed to rebuild vector store"
            }
            
    except Exception as e:
        logger.error(f"Error rebuilding vector store: {e}")
        return {"error": f"Failed to rebuild vector store: {str(e)}"}

@router.post("/search/hybrid")
async def hybrid_search(request: QueryRequest):
    """Perform hybrid search combining semantic and keyword search"""
    try:
        if not LANGCHAIN_AVAILABLE or not langchain_service:
            return {"error": "LangChain service not available"}
        
        # Perform hybrid search
        results = await langchain_service.hybrid_search(
            query=request.query,
            semantic_weight=0.7,  # 70% semantic, 30% keyword
            keyword_weight=0.3
        )
        
        return {
            "success": True,
            "results": results,
            "query": request.query,
            "method": "hybrid"
        }
        
    except Exception as e:
        logger.error(f"Error performing hybrid search: {e}")
        return {"error": f"Search failed: {str(e)}"}

@router.get("/search/suggestions")
async def get_search_suggestions(q: str = "", limit: int = 5):
    """Get search suggestions based on document content"""
    try:
        if not LANGCHAIN_AVAILABLE or not langchain_service:
            return {"error": "LangChain service not available"}
        
        suggestions = await langchain_service.get_search_suggestions(q, limit)
        
        return {
            "success": True,
            "suggestions": suggestions,
            "query": q
        }
        
    except Exception as e:
        logger.error(f"Error getting search suggestions: {e}")
        return {"error": f"Failed to get suggestions: {str(e)}"}

@router.post("/search/advanced")
async def advanced_search(request: dict):
    """Perform advanced search with filters and options"""
    try:
        query = request.get("query", "")
        filters = request.get("filters", {})
        search_method = request.get("search_method", "hybrid")
        max_results = request.get("max_results", 5)
        
        if not query:
            return {"error": "Query is required"}
        
        if not LANGCHAIN_AVAILABLE or not langchain_service:
            return {"error": "LangChain service not available"}
        
        # Perform search based on method
        if search_method == "semantic":
            results = await langchain_service.semantic_search(query, k=max_results)
        elif search_method == "keyword":
            results = await langchain_service.keyword_search(query, k=max_results)
        else:  # hybrid
            hybrid_result = await langchain_service.hybrid_search(
                query=query,
                semantic_weight=0.7,
                keyword_weight=0.3
            )
            # Extract sources from hybrid_search result
            if isinstance(hybrid_result, dict) and 'sources' in hybrid_result:
                results = hybrid_result['sources'][:max_results]
            else:
                results = []
        
        # Apply filters if any
        if filters:
            filtered_results = []
            for result in results:
                include = True
                
                # Filter by source
                if "source" in filters and result.get("source") != filters["source"]:
                    include = False
                
                # Filter by file type
                if "file_type" in filters and result.get("file_type") != filters["file_type"]:
                    include = False
                
                # Filter by date range
                if "date_from" in filters or "date_to" in filters:
                    indexed_at = result.get("indexed_at", "")
                    if indexed_at:
                        # Simple date filtering (can be enhanced)
                        pass
                
                if include:
                    filtered_results.append(result)
            
            results = filtered_results
        
        return {
            "success": True,
            "results": results,
            "query": query,
            "method": search_method,
            "filters": filters,
            "total_results": len(results)
        }
        
    except Exception as e:
        logger.error(f"Error performing advanced search: {e}")
        return {"error": f"Advanced search failed: {str(e)}"}

@router.post("/query")
async def query_documents(request: QueryRequest):
    """Query documents using AI with context from search results"""
    import time
    start_time = time.time()
    
    try:
        if not request.query:
            return {"error": "Query is required"}
        
        # Get search results for context
        search_results = []
        if LANGCHAIN_AVAILABLE and langchain_service:
            try:
                if request.search_method == "semantic":
                    search_results = await langchain_service.semantic_search(
                        request.query, k=request.max_results
                    )
                elif request.search_method == "keyword":
                    search_results = await langchain_service.keyword_search(
                        request.query, k=request.max_results
                    )
                else:  # hybrid
                    hybrid_result = await langchain_service.hybrid_search(
                        query=request.query,
                        semantic_weight=0.7,
                        keyword_weight=0.3
                    )
                    # Extract sources from hybrid_search result
                    if isinstance(hybrid_result, dict) and 'sources' in hybrid_result:
                        search_results = hybrid_result['sources'][:request.max_results]
                    else:
                        search_results = []
            except Exception as e:
                logger.warning(f"Search failed, proceeding without context: {e}")
        
        # Prepare context from search results
        context = ""
        sources = []
        
        if search_results:
            for i, result in enumerate(search_results[:request.max_results]):
                content = result.get("content", "")
                title = result.get("title", result.get("filename", f"Document {i+1}"))
                
                context += f"Document {i+1}: {title}\n{content}\n\n"
                
                if request.include_sources:
                    sources.append({
                        "title": title,
                        "content": content[:200] + "..." if len(content) > 200 else content,
                        "score": result.get("score", 0.0),
                        "source": result.get("source", "unknown"),
                        "file_type": result.get("file_type", "unknown")
                    })
        
        # Prepare prompt for AI
        if context:
            prompt = f"""Based on the following documents, please answer the question: {request.query}

Documents:
{context}

Please provide a comprehensive answer based on the information in these documents. If the documents don't contain enough information to answer the question, please say so."""
        else:
            prompt = f"""Please answer the following question: {request.query}

Note: No relevant documents were found in the knowledge base, so please provide a general answer based on your training data."""
        
        # Query AI model
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"http://host.docker.internal:11434/api/generate",
                    json={
                        "model": request.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.7,
                            "top_p": 0.9,
                            "max_tokens": 2000
                        }
                    },
                    timeout=60.0
                )
                
                if response.status_code == 200:
                    ai_response = response.json()
                    answer = ai_response.get("response", "No response generated")
                    
                    # Calculate processing time
                    processing_time = round(time.time() - start_time, 2)
                    
                    return {
                        "success": True,
                        "answer": answer,
                        "sources": sources if request.include_sources else [],
                        "model_used": request.model,
                        "search_method": request.search_method,
                        "context_documents": len(search_results),
                        "processing_time": processing_time,
                        "query": request.query
                    }
                else:
                    processing_time = round(time.time() - start_time, 2)
                    return {"error": f"AI model request failed: {response.status_code}", "processing_time": processing_time}
                    
        except Exception as e:
            logger.error(f"Error querying AI model: {e}")
            processing_time = round(time.time() - start_time, 2)
            return {"error": f"AI query failed: {str(e)}", "processing_time": processing_time}
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        processing_time = round(time.time() - start_time, 2)
        return {"error": f"Query processing failed: {str(e)}", "processing_time": processing_time}

@router.get("/models")
async def list_models():
    """List available AI models"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://host.docker.internal:11434/api/tags",
                timeout=10.0
            )
            
            if response.status_code == 200:
                models_data = response.json()
                models = []
                
                for model in models_data.get("models", []):
                    models.append({
                        "name": model.get("name", ""),
                        "size": model.get("size", 0),
                        "modified_at": model.get("modified_at", ""),
                        "digest": model.get("digest", "")
                    })
                
                return {
                    "success": True,
                    "models": models,
                    "default": "llama3.1:8b"
                }
            else:
                return {"error": f"Failed to get models: {response.status_code}"}
                
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        return {"error": f"Failed to list models: {str(e)}"}
