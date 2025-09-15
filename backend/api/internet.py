"""
Internet search endpoints
"""
import logging
from fastapi import APIRouter
from typing import Dict, Any

from internet_search_service import internet_search_service

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/internet", tags=["internet"])

# Service availability flags
INTERNET_SEARCH_AVAILABLE = True

@router.post("/search")
async def search_internet(request: dict):
    """Search the internet for information"""
    try:
        if not INTERNET_SEARCH_AVAILABLE or not internet_search_service:
            return {"error": "Internet search service not available"}
        
        query = request.get("query", "")
        search_engines = request.get("search_engines", ["duckduckgo", "google"])
        max_results = request.get("max_results", 10)
        
        if not query:
            return {"error": "Query is required"}
        
        results = await internet_search_service.search(
            query=query,
            search_engines=search_engines,
            max_results=max_results
        )
        
        return {
            "success": True,
            "results": results,
            "query": query,
            "search_engines": search_engines
        }
        
    except Exception as e:
        logger.error(f"Error searching internet: {e}")
        return {"error": f"Internet search failed: {str(e)}"}

@router.post("/extract")
async def extract_web_content(request: dict):
    """Extract content from web pages"""
    try:
        if not INTERNET_SEARCH_AVAILABLE or not internet_search_service:
            return {"error": "Internet search service not available"}
        
        urls = request.get("urls", [])
        
        if not urls:
            return {"error": "URLs are required"}
        
        extracted_content = await internet_search_service.extract_content(urls)
        
        return {
            "success": True,
            "extracted_content": extracted_content,
            "urls": urls
        }
        
    except Exception as e:
        logger.error(f"Error extracting web content: {e}")
        return {"error": f"Content extraction failed: {str(e)}"}

@router.post("/hybrid")
async def hybrid_internet_search(request: dict):
    """Perform hybrid search combining local documents with internet results"""
    try:
        if not INTERNET_SEARCH_AVAILABLE or not internet_search_service:
            return {"error": "Internet search service not available"}
        
        query = request.get("query", "")
        search_engines = request.get("search_engines", ["duckduckgo", "google"])
        max_results = request.get("max_results", 10)
        
        if not query:
            return {"error": "Query is required"}
        
        # Perform hybrid search
        results = await internet_search_service.hybrid_search(
            query=query,
            search_engines=search_engines,
            max_results=max_results
        )
        
        return {
            "success": True,
            "results": results,
            "query": query,
            "search_engines": search_engines
        }
        
    except Exception as e:
        logger.error(f"Error performing hybrid internet search: {e}")
        return {"error": f"Hybrid search failed: {str(e)}"}

@router.get("/suggestions")
async def get_search_suggestions(query: str = ""):
    """Get search suggestions for internet search"""
    try:
        if not INTERNET_SEARCH_AVAILABLE or not internet_search_service:
            return {"error": "Internet search service not available"}
        
        suggestions = await internet_search_service.get_suggestions(query)
        
        return {
            "success": True,
            "suggestions": suggestions,
            "query": query
        }
        
    except Exception as e:
        logger.error(f"Error getting search suggestions: {e}")
        return {"error": f"Failed to get suggestions: {str(e)}"}

@router.get("/status")
async def get_internet_search_status():
    """Get internet search service status"""
    try:
        if not INTERNET_SEARCH_AVAILABLE:
            return {
                "available": False,
                "message": "Internet search service not available"
            }
        
        status = await internet_search_service.get_status()
        
        return {
            "available": True,
            "status": status
        }
        
    except Exception as e:
        logger.error(f"Error getting internet search status: {e}")
        return {
            "available": False,
            "error": str(e)
        }
