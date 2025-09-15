"""
LangGraph workflow endpoints
"""
import logging
from fastapi import APIRouter
from typing import Dict, Any

from langgraph_service import langgraph_service

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/langgraph", tags=["langgraph"])

# Service availability flags
LANGGRAPH_AVAILABLE = True

@router.get("/status")
async def langgraph_status():
    """Get LangGraph service status"""
    try:
        if not LANGGRAPH_AVAILABLE or not langgraph_service:
            return {
                "available": False,
                "message": "LangGraph service not available"
            }
        
        status = await langgraph_service.get_status()
        
        return {
            "available": True,
            "status": status
        }
        
    except Exception as e:
        logger.error(f"Error getting LangGraph status: {e}")
        return {
            "available": False,
            "error": str(e)
        }

@router.post("/workflow/execute")
async def execute_workflow(request: dict):
    """Execute a LangGraph workflow"""
    try:
        if not LANGGRAPH_AVAILABLE or not langgraph_service:
            return {"error": "LangGraph service not available"}
        
        workflow_type = request.get("workflow_type")
        query = request.get("query", "")
        parameters = request.get("parameters", {})
        
        if not workflow_type:
            return {"error": "Workflow type is required"}
        
        if not query:
            return {"error": "Query is required"}
        
        # Execute workflow
        model_name = request.get("model", "llama3.1:8b")
        result = await langgraph_service.execute_workflow(
            workflow_type=workflow_type,
            query=query,
            thread_id=parameters.get("thread_id"),
            model_name=model_name
        )
        
        return {
            "success": True,
            "result": result,
            "workflow_type": workflow_type,
            "query": query
        }
        
    except Exception as e:
        logger.error(f"Error executing workflow: {e}")
        return {"error": f"Workflow execution failed: {str(e)}"}

@router.get("/workflow/status/{thread_id}")
async def get_workflow_status(thread_id: str):
    """Get workflow execution status"""
    try:
        if not LANGGRAPH_AVAILABLE or not langgraph_service:
            return {"error": "LangGraph service not available"}
        
        status = await langgraph_service.get_workflow_status(thread_id)
        
        return {
            "success": True,
            "status": status,
            "thread_id": thread_id
        }
        
    except Exception as e:
        logger.error(f"Error getting workflow status: {e}")
        return {"error": f"Failed to get workflow status: {str(e)}"}

@router.post("/workflow/feedback/{thread_id}")
async def add_workflow_feedback(thread_id: str, request: dict):
    """Add human feedback to a workflow"""
    try:
        if not LANGGRAPH_AVAILABLE or not langgraph_service:
            return {"error": "LangGraph service not available"}
        
        feedback = request.get("feedback", "")
        feedback_type = request.get("type", "general")
        
        if not feedback:
            return {"error": "Feedback is required"}
        
        result = await langgraph_service.add_feedback(
            thread_id=thread_id,
            feedback=feedback,
            feedback_type=feedback_type
        )
        
        return {
            "success": True,
            "result": result,
            "thread_id": thread_id
        }
        
    except Exception as e:
        logger.error(f"Error adding workflow feedback: {e}")
        return {"error": f"Failed to add feedback: {str(e)}"}

@router.get("/workflows")
async def list_workflows():
    """List available workflow types"""
    try:
        if not LANGGRAPH_AVAILABLE or not langgraph_service:
            return {"error": "LangGraph service not available"}
        
        workflows = await langgraph_service.list_workflows()
        
        return {
            "success": True,
            "workflows": workflows
        }
        
    except Exception as e:
        logger.error(f"Error listing workflows: {e}")
        return {"error": f"Failed to list workflows: {str(e)}"}
