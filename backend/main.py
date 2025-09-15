"""
Enhanced RAG Backend with LangChain Integration - Refactored
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

# Set up logging
logger = logging.getLogger(__name__)

# Import storage module
from storage import uploaded_documents

# Import MongoDB service
from mongodb_service import mongodb_service

# Import config database
from config_database import config_db

# Import WebSocket hub
from websocket_hub import connection_manager, ProgressTracker

# Import LangChain service
try:
    from langchain_service import langchain_service
    LANGCHAIN_AVAILABLE = True
    print("✅ LangChain service imported successfully")
except ImportError as e:
    print(f"⚠️ LangChain service not available: {e}")
    LANGCHAIN_AVAILABLE = False

# Import LangGraph service
try:
    from langgraph_service import LangGraphWorkflowService, WorkflowType
    langgraph_service = LangGraphWorkflowService()
    LANGGRAPH_AVAILABLE = True
    print("✅ LangGraph service imported successfully")
except ImportError as e:
    print(f"⚠️ LangGraph service not available: {e}")
    LANGGRAPH_AVAILABLE = False

# Import Chat service
try:
    from chat_service import chat_service
    CHAT_AVAILABLE = True
    print("✅ Chat service imported successfully")
except ImportError as e:
    print(f"⚠️ Chat service not available: {e}")
    CHAT_AVAILABLE = False

# Import Advanced Processing service
try:
    from advanced_processing import advanced_processor
    ADVANCED_PROCESSING_AVAILABLE = True
    print("✅ Advanced processing service imported successfully")
except ImportError as e:
    print(f"⚠️ Advanced processing service not available: {e}")
    ADVANCED_PROCESSING_AVAILABLE = False

# Import Internet Search service
try:
    from internet_search_service import internet_search_service
    INTERNET_SEARCH_AVAILABLE = True
    print("✅ Internet Search service imported successfully")
except ImportError as e:
    print(f"⚠️ Internet Search service not available: {e}")
    INTERNET_SEARCH_AVAILABLE = False

# Import Dropbox service
try:
    from dropbox_service import dropbox_service
    DROPBOX_AVAILABLE = True
    print("✅ Dropbox service imported successfully")
except ImportError as e:
    print(f"⚠️ Dropbox service not available: {e}")
    DROPBOX_AVAILABLE = False

# Import Configuration database
try:
    from config_database import config_db
    CONFIG_DB_AVAILABLE = True
    print("✅ Configuration database imported successfully")
except ImportError as e:
    print(f"⚠️ Configuration database not available: {e}")
    CONFIG_DB_AVAILABLE = False

# Import Elasticsearch
try:
    from elasticsearch import Elasticsearch
    es = Elasticsearch([{"host": "elasticsearch", "port": 9200, "scheme": "http"}])
    ELASTICSEARCH_AVAILABLE = True
    print("✅ Elasticsearch connection established")
except Exception as e:
    print(f"⚠️ Elasticsearch not available: {e}")
    ELASTICSEARCH_AVAILABLE = False
    es = None

# Create FastAPI app
app = FastAPI(
    title="RAG Backend API",
    version="1.0.0",
    description="Enhanced RAG Backend with LangChain Integration"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include API routers
from api.system import router as system_router
from api.mongodb import router as mongodb_router
from api.documents import router as documents_router
from api.search import router as search_router
from api.dropbox import router as dropbox_router
from api.chat import router as chat_router
from api.processing import router as processing_router
from api.internet import router as internet_router
from api.langgraph import router as langgraph_router

# Include routers
app.include_router(system_router)
app.include_router(mongodb_router)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(dropbox_router)
app.include_router(chat_router)
app.include_router(processing_router)
app.include_router(internet_router)
app.include_router(langgraph_router)

# Add health check endpoint at root level
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "RAG Backend API is running"}

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("🚀 Starting RAG Backend API...")
    
    # Initialize services
    if LANGCHAIN_AVAILABLE and langchain_service:
        try:
            await langchain_service.initialize()
            logger.info("✅ LangChain service initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize LangChain service: {e}")
    
    if LANGGRAPH_AVAILABLE and langgraph_service:
        try:
            await langgraph_service.initialize()
            logger.info("✅ LangGraph service initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize LangGraph service: {e}")
    
    if CHAT_AVAILABLE and chat_service:
        try:
            await chat_service.initialize()
            logger.info("✅ Chat service initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Chat service: {e}")
    
    logger.info("🎉 RAG Backend API startup complete!")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down RAG Backend API...")
    
    # Cleanup services
    if LANGCHAIN_AVAILABLE and langchain_service:
        try:
            await langchain_service.cleanup()
            logger.info("✅ LangChain service cleaned up")
        except Exception as e:
            logger.error(f"❌ Failed to cleanup LangChain service: {e}")
    
    if LANGGRAPH_AVAILABLE and langgraph_service:
        try:
            await langgraph_service.cleanup()
            logger.info("✅ LangGraph service cleaned up")
        except Exception as e:
            logger.error(f"❌ Failed to cleanup LangGraph service: {e}")
    
    logger.info("👋 RAG Backend API shutdown complete!")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8081)
