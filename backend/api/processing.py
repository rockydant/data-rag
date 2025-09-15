"""
Document processing endpoints
"""
import logging
from fastapi import APIRouter
from typing import Dict, Any

from advanced_processing import advanced_processor

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/processing", tags=["processing"])

# Service availability flags
ADVANCED_PROCESSING_AVAILABLE = True

@router.post("/ocr")
async def process_ocr(request: dict):
    """Process OCR on a document"""
    try:
        if not ADVANCED_PROCESSING_AVAILABLE or not advanced_processor:
            return {"error": "Advanced processing service not available"}
        
        document_id = request.get("document_id")
        if not document_id:
            return {"error": "Document ID is required"}
        
        result = await advanced_processor.process_ocr(document_id)
        
        return {
            "success": True,
            "result": result
        }
        
    except Exception as e:
        logger.error(f"Error processing OCR: {e}")
        return {"error": f"OCR processing failed: {str(e)}"}

@router.post("/tables")
async def extract_tables(request: dict):
    """Extract tables from a document"""
    try:
        if not ADVANCED_PROCESSING_AVAILABLE or not advanced_processor:
            return {"error": "Advanced processing service not available"}
        
        document_id = request.get("document_id")
        if not document_id:
            return {"error": "Document ID is required"}
        
        result = await advanced_processor.extract_tables(document_id)
        
        return {
            "success": True,
            "result": result
        }
        
    except Exception as e:
        logger.error(f"Error extracting tables: {e}")
        return {"error": f"Table extraction failed: {str(e)}"}

@router.post("/code")
async def extract_code_blocks(request: dict):
    """Extract code blocks from a document"""
    try:
        if not ADVANCED_PROCESSING_AVAILABLE or not advanced_processor:
            return {"error": "Advanced processing service not available"}
        
        document_id = request.get("document_id")
        if not document_id:
            return {"error": "Document ID is required"}
        
        result = await advanced_processor.extract_code_blocks(document_id)
        
        return {
            "success": True,
            "result": result
        }
        
    except Exception as e:
        logger.error(f"Error extracting code blocks: {e}")
        return {"error": f"Code extraction failed: {str(e)}"}

@router.post("/metadata")
async def extract_metadata(request: dict):
    """Extract metadata from a document"""
    try:
        if not ADVANCED_PROCESSING_AVAILABLE or not advanced_processor:
            return {"error": "Advanced processing service not available"}
        
        document_id = request.get("document_id")
        if not document_id:
            return {"error": "Document ID is required"}
        
        result = await advanced_processor.extract_metadata(document_id)
        
        return {
            "success": True,
            "result": result
        }
        
    except Exception as e:
        logger.error(f"Error extracting metadata: {e}")
        return {"error": f"Metadata extraction failed: {str(e)}"}

@router.post("/advanced")
async def process_document_advanced(request: dict):
    """Perform advanced processing on a document"""
    try:
        if not ADVANCED_PROCESSING_AVAILABLE or not advanced_processor:
            return {"error": "Advanced processing service not available"}
        
        document_id = request.get("document_id")
        if not document_id:
            return {"error": "Document ID is required"}
        
        result = await advanced_processor.process_document_advanced(document_id)
        
        return {
            "success": True,
            "result": result
        }
        
    except Exception as e:
        logger.error(f"Error processing document: {e}")
        return {"error": f"Advanced processing failed: {str(e)}"}

@router.get("/status")
async def get_processing_status():
    """Get processing service status"""
    try:
        if not ADVANCED_PROCESSING_AVAILABLE:
            return {
                "available": False,
                "message": "Advanced processing service not available"
            }
        
        status = await advanced_processor.get_status()
        
        return {
            "available": True,
            "status": status
        }
        
    except Exception as e:
        logger.error(f"Error getting processing status: {e}")
        return {
            "available": False,
            "error": str(e)
        }
