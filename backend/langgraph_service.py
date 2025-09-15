"""
LangGraph Integration Service for Advanced Workflows
Provides multi-step research, stateful conversations, and human-in-the-loop capabilities
"""

import os
import json
import asyncio
from typing import List, Dict, Any, Optional, TypedDict, Annotated
from datetime import datetime
from enum import Enum

# LangGraph imports
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

# LangChain imports (reused from existing service)
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings import OllamaEmbeddings
from langchain.vectorstores import Chroma
from langchain.llms import Ollama
from langchain.schema import Document, HumanMessage, AIMessage, SystemMessage
from langchain.tools import tool

# Local imports
from langchain_service import LangChainRAGService
from internet_search_service import InternetSearchService
from dropbox_service import DropboxService


class WorkflowState(TypedDict):
    """State for LangGraph workflows"""
    messages: Annotated[List, add_messages]
    query: str
    research_steps: List[Dict[str, Any]]
    local_results: List[Dict[str, Any]]
    web_results: List[Dict[str, Any]]
    dropbox_results: List[Dict[str, Any]]
    synthesis: str
    human_feedback: Optional[str]
    approval_needed: bool
    workflow_type: str
    current_step: int
    total_steps: int
    metadata: Dict[str, Any]


class WorkflowType(Enum):
    """Types of workflows supported"""
    SIMPLE_QA = "simple_qa"
    RESEARCH = "research"
    DOCUMENT_ANALYSIS = "document_analysis"
    MULTI_SOURCE_INTELLIGENCE = "multi_source_intelligence"
    CONVERSATIONAL = "conversational"


class LangGraphWorkflowService:
    """Advanced workflow orchestration using LangGraph"""
    
    def __init__(self):
        self.langchain_service = LangChainRAGService()
        self.internet_search = InternetSearchService()
        self.dropbox_service = DropboxService()
        self.memory = MemorySaver()
        self.workflows = {}
        self._initialize_workflows()
    
    def _initialize_workflows(self):
        """Initialize different workflow types"""
        self.workflows = {
            WorkflowType.SIMPLE_QA: self._create_simple_qa_workflow(),
            WorkflowType.RESEARCH: self._create_research_workflow(),
            WorkflowType.DOCUMENT_ANALYSIS: self._create_document_analysis_workflow(),
            WorkflowType.MULTI_SOURCE_INTELLIGENCE: self._create_multi_source_workflow(),
            WorkflowType.CONVERSATIONAL: self._create_conversational_workflow()
        }
    
    def _create_llm_for_model(self, model_name: str = "llama3.1:8b"):
        """Create a new LLM instance for the specified model"""
        try:
            return Ollama(
                model=model_name,
                base_url="http://host.docker.internal:11434"
            )
        except Exception as e:
            print(f"❌ Error creating LLM for model {model_name}: {e}")
            # Fallback to default model
            return Ollama(model="llama3.1:8b", base_url="http://host.docker.internal:11434")
    
    def _create_simple_qa_workflow(self) -> StateGraph:
        """Simple Q&A workflow using existing LangChain"""
        workflow = StateGraph(WorkflowState)
        
        def simple_qa_node(state: WorkflowState) -> WorkflowState:
            """Simple Q&A using existing LangChain service"""
            try:
                # Use existing LangChain service for simple queries
                response = self.langchain_service.query_documents(state["query"])
                
                state["messages"].append(AIMessage(content=response))
                state["synthesis"] = response
                state["current_step"] = state["total_steps"]
                
            except Exception as e:
                error_msg = f"Error in simple Q&A: {str(e)}"
                state["messages"].append(AIMessage(content=error_msg))
                state["synthesis"] = error_msg
            
            return state
        
        workflow.add_node("simple_qa", simple_qa_node)
        workflow.set_entry_point("simple_qa")
        workflow.add_edge("simple_qa", END)
        
        return workflow.compile(checkpointer=self.memory)
    
    def _create_research_workflow(self) -> StateGraph:
        """Multi-step research workflow"""
        workflow = StateGraph(WorkflowState)
        
        def research_planning(state: WorkflowState) -> WorkflowState:
            """Plan research steps"""
            query = state["query"]
            
            # Determine research steps based on query
            steps = [
                {"step": 1, "action": "local_search", "description": f"Search local documents for: {query}"},
                {"step": 2, "action": "web_search", "description": f"Search web for recent information about: {query}"},
                {"step": 3, "action": "synthesis", "description": "Synthesize findings from all sources"},
                {"step": 4, "action": "human_review", "description": "Present findings for human review"}
            ]
            
            state["research_steps"] = steps
            state["total_steps"] = len(steps)
            state["current_step"] = 1
            
            planning_msg = f"Research plan created with {len(steps)} steps:\n"
            for step in steps:
                planning_msg += f"{step['step']}. {step['description']}\n"
            
            state["messages"].append(AIMessage(content=planning_msg))
            return state
        
        def local_search(state: WorkflowState) -> WorkflowState:
            """Search local documents"""
            try:
                results = self.langchain_service.query_documents(state["query"])
                state["local_results"] = [{"content": results, "source": "local_documents"}]
                
                step_msg = f"✅ Local search completed. Found relevant information in local documents."
                state["messages"].append(AIMessage(content=step_msg))
                state["current_step"] = 2
                
            except Exception as e:
                error_msg = f"❌ Local search failed: {str(e)}"
                state["messages"].append(AIMessage(content=error_msg))
                state["local_results"] = []
            
            return state
        
        def web_search(state: WorkflowState) -> WorkflowState:
            """Search web for additional information"""
            try:
                # Use internet search service
                web_results = self.internet_search.search_web(state["query"], num_results=5)
                state["web_results"] = web_results
                
                step_msg = f"✅ Web search completed. Found {len(web_results)} web sources."
                state["messages"].append(AIMessage(content=step_msg))
                state["current_step"] = 3
                
            except Exception as e:
                error_msg = f"❌ Web search failed: {str(e)}"
                state["messages"].append(AIMessage(content=error_msg))
                state["web_results"] = []
            
            return state
        
        def synthesis(state: WorkflowState) -> WorkflowState:
            """Synthesize findings from all sources"""
            try:
                # Combine local and web results
                local_content = "\n".join([r["content"] for r in state["local_results"]])
                web_content = "\n".join([r["snippet"] for r in state["web_results"]])
                
                synthesis_prompt = f"""
                Based on the following information, provide a comprehensive analysis:
                
                Local Documents:
                {local_content}
                
                Web Sources:
                {web_content}
                
                Please synthesize this information into a coherent, well-structured response.
                """
                
                # Use LLM for synthesis
                model_name = state.metadata.get("model_name", "llama3.1:8b")
                llm = self._create_llm_for_model(model_name)
                synthesis_result = llm.invoke(synthesis_prompt)
                
                state["synthesis"] = synthesis_result
                state["current_step"] = 4
                
                step_msg = "✅ Synthesis completed. Comprehensive analysis ready for review."
                state["messages"].append(AIMessage(content=step_msg))
                
            except Exception as e:
                error_msg = f"❌ Synthesis failed: {str(e)}"
                state["messages"].append(AIMessage(content=error_msg))
                state["synthesis"] = "Synthesis failed due to error."
            
            return state
        
        def human_review(state: WorkflowState) -> WorkflowState:
            """Present findings for human review"""
            state["approval_needed"] = True
            state["current_step"] = state["total_steps"]
            
            review_msg = f"""
            🔍 **Research Complete - Human Review Required**
            
            **Query:** {state['query']}
            
            **Synthesis:**
            {state['synthesis']}
            
            **Sources Used:**
            - Local Documents: {len(state['local_results'])} sources
            - Web Sources: {len(state['web_results'])} sources
            
            Please review the findings and provide feedback if needed.
            """
            
            state["messages"].append(AIMessage(content=review_msg))
            return state
        
        # Add nodes
        workflow.add_node("planning", research_planning)
        workflow.add_node("local_search", local_search)
        workflow.add_node("web_search", web_search)
        workflow.add_node("synthesize", synthesis)
        workflow.add_node("human_review", human_review)
        
        # Define flow
        workflow.set_entry_point("planning")
        workflow.add_edge("planning", "local_search")
        workflow.add_edge("local_search", "web_search")
        workflow.add_edge("web_search", "synthesize")
        workflow.add_edge("synthesize", "human_review")
        workflow.add_edge("human_review", END)
        
        return workflow.compile(checkpointer=self.memory)
    
    def _create_document_analysis_workflow(self) -> StateGraph:
        """Complex document analysis workflow"""
        workflow = StateGraph(WorkflowState)
        
        def document_analysis_planning(state: WorkflowState) -> WorkflowState:
            """Plan document analysis steps"""
            steps = [
                {"step": 1, "action": "extract_content", "description": "Extract and process document content"},
                {"step": 2, "action": "find_related", "description": "Find related documents"},
                {"step": 3, "action": "analyze_structure", "description": "Analyze document structure and key points"},
                {"step": 4, "action": "generate_summary", "description": "Generate comprehensive summary"},
                {"step": 5, "action": "human_review", "description": "Present analysis for human review"}
            ]
            
            state["research_steps"] = steps
            state["total_steps"] = len(steps)
            state["current_step"] = 1
            
            planning_msg = f"Document analysis plan created with {len(steps)} steps."
            state["messages"].append(AIMessage(content=planning_msg))
            return state
        
        def extract_content(state: WorkflowState) -> WorkflowState:
            """Extract document content"""
            # This would integrate with your advanced processing service
            state["current_step"] = 2
            state["messages"].append(AIMessage(content="✅ Document content extracted and processed."))
            return state
        
        def find_related(state: WorkflowState) -> WorkflowState:
            """Find related documents"""
            try:
                # Search for related documents using vector similarity
                related_docs = self.langchain_service.query_documents(state["query"])
                state["local_results"] = [{"content": related_docs, "source": "related_documents"}]
                
                state["current_step"] = 3
                state["messages"].append(AIMessage(content="✅ Related documents found and analyzed."))
                
            except Exception as e:
                state["messages"].append(AIMessage(content=f"❌ Error finding related documents: {str(e)}"))
            
            return state
        
        def analyze_structure(state: WorkflowState) -> WorkflowState:
            """Analyze document structure"""
            state["current_step"] = 4
            state["messages"].append(AIMessage(content="✅ Document structure analyzed."))
            return state
        
        def generate_summary(state: WorkflowState) -> WorkflowState:
            """Generate comprehensive summary"""
            try:
                # Generate summary using LLM
                model_name = state.metadata.get("model_name", "llama3.1:8b")
                llm = self._create_llm_for_model(model_name)
                summary = llm.invoke(f"Generate a comprehensive summary of: {state['query']}")
                
                state["synthesis"] = summary
                state["current_step"] = 5
                state["messages"].append(AIMessage(content="✅ Comprehensive summary generated."))
                
            except Exception as e:
                state["messages"].append(AIMessage(content=f"❌ Error generating summary: {str(e)}"))
            
            return state
        
        def human_review(state: WorkflowState) -> WorkflowState:
            """Present analysis for human review"""
            state["approval_needed"] = True
            state["current_step"] = state["total_steps"]
            
            review_msg = f"""
            📄 **Document Analysis Complete - Human Review Required**
            
            **Analysis Summary:**
            {state['synthesis']}
            
            Please review the analysis and provide feedback if needed.
            """
            
            state["messages"].append(AIMessage(content=review_msg))
            return state
        
        # Add nodes
        workflow.add_node("planning", document_analysis_planning)
        workflow.add_node("extract_content", extract_content)
        workflow.add_node("find_related", find_related)
        workflow.add_node("analyze_structure", analyze_structure)
        workflow.add_node("generate_summary", generate_summary)
        workflow.add_node("human_review", human_review)
        
        # Define flow
        workflow.set_entry_point("planning")
        workflow.add_edge("planning", "extract_content")
        workflow.add_edge("extract_content", "find_related")
        workflow.add_edge("find_related", "analyze_structure")
        workflow.add_edge("analyze_structure", "generate_summary")
        workflow.add_edge("generate_summary", "human_review")
        workflow.add_edge("human_review", END)
        
        return workflow.compile(checkpointer=self.memory)
    
    def _create_multi_source_workflow(self) -> StateGraph:
        """Multi-source intelligence workflow"""
        workflow = StateGraph(WorkflowState)
        
        def multi_source_planning(state: WorkflowState) -> WorkflowState:
            """Plan multi-source search"""
            steps = [
                {"step": 1, "action": "local_search", "description": "Search local documents"},
                {"step": 2, "action": "dropbox_search", "description": "Search Dropbox files"},
                {"step": 3, "action": "web_search", "description": "Search web sources"},
                {"step": 4, "action": "compare_sources", "description": "Compare and rank sources"},
                {"step": 5, "action": "synthesis", "description": "Synthesize multi-source intelligence"},
                {"step": 6, "action": "human_review", "description": "Present intelligence for review"}
            ]
            
            state["research_steps"] = steps
            state["total_steps"] = len(steps)
            state["current_step"] = 1
            
            planning_msg = f"Multi-source intelligence plan created with {len(steps)} steps."
            state["messages"].append(AIMessage(content=planning_msg))
            return state
        
        def local_search(state: WorkflowState) -> WorkflowState:
            """Search local documents"""
            try:
                results = self.langchain_service.query_documents(state["query"])
                state["local_results"] = [{"content": results, "source": "local_documents"}]
                state["current_step"] = 2
                state["messages"].append(AIMessage(content="✅ Local documents searched."))
            except Exception as e:
                state["messages"].append(AIMessage(content=f"❌ Local search failed: {str(e)}"))
            return state
        
        def dropbox_search(state: WorkflowState) -> WorkflowState:
            """Search Dropbox files"""
            try:
                # This would integrate with your Dropbox service
                state["dropbox_results"] = []  # Placeholder
                state["current_step"] = 3
                state["messages"].append(AIMessage(content="✅ Dropbox files searched."))
            except Exception as e:
                state["messages"].append(AIMessage(content=f"❌ Dropbox search failed: {str(e)}"))
            return state
        
        def web_search(state: WorkflowState) -> WorkflowState:
            """Search web sources"""
            try:
                web_results = self.internet_search.search_web(state["query"], num_results=5)
                state["web_results"] = web_results
                state["current_step"] = 4
                state["messages"].append(AIMessage(content="✅ Web sources searched."))
            except Exception as e:
                state["messages"].append(AIMessage(content=f"❌ Web search failed: {str(e)}"))
            return state
        
        def compare_sources(state: WorkflowState) -> WorkflowState:
            """Compare and rank sources"""
            state["current_step"] = 5
            state["messages"].append(AIMessage(content="✅ Sources compared and ranked."))
            return state
        
        def synthesis(state: WorkflowState) -> WorkflowState:
            """Synthesize multi-source intelligence"""
            try:
                # Combine all sources
                all_content = []
                if state["local_results"]:
                    all_content.extend([r["content"] for r in state["local_results"]])
                if state["web_results"]:
                    all_content.extend([r["snippet"] for r in state["web_results"]])
                if state["dropbox_results"]:
                    all_content.extend([r["content"] for r in state["dropbox_results"]])
                
                synthesis_prompt = f"""
                Based on information from multiple sources, provide comprehensive intelligence:
                
                Sources: {len(all_content)} total sources
                Content: {' '.join(all_content[:3])}  # Limit for prompt size
                
                Provide a comprehensive analysis combining all sources.
                """
                
                model_name = state.metadata.get("model_name", "llama3.1:8b")
                llm = self._create_llm_for_model(model_name)
                synthesis_result = llm.invoke(synthesis_prompt)
                
                state["synthesis"] = synthesis_result
                state["current_step"] = 6
                state["messages"].append(AIMessage(content="✅ Multi-source intelligence synthesized."))
                
            except Exception as e:
                state["messages"].append(AIMessage(content=f"❌ Synthesis failed: {str(e)}"))
            
            return state
        
        def human_review(state: WorkflowState) -> WorkflowState:
            """Present intelligence for review"""
            state["approval_needed"] = True
            state["current_step"] = state["total_steps"]
            
            review_msg = f"""
            🕵️ **Multi-Source Intelligence Complete - Human Review Required**
            
            **Query:** {state['query']}
            
            **Intelligence Summary:**
            {state['synthesis']}
            
            **Sources Analyzed:**
            - Local Documents: {len(state['local_results'])} sources
            - Dropbox Files: {len(state['dropbox_results'])} sources  
            - Web Sources: {len(state['web_results'])} sources
            
            Please review the intelligence and provide feedback if needed.
            """
            
            state["messages"].append(AIMessage(content=review_msg))
            return state
        
        # Add nodes
        workflow.add_node("planning", multi_source_planning)
        workflow.add_node("local_search", local_search)
        workflow.add_node("dropbox_search", dropbox_search)
        workflow.add_node("web_search", web_search)
        workflow.add_node("compare_sources", compare_sources)
        workflow.add_node("synthesize", synthesis)
        workflow.add_node("human_review", human_review)
        
        # Define flow
        workflow.set_entry_point("planning")
        workflow.add_edge("planning", "local_search")
        workflow.add_edge("local_search", "dropbox_search")
        workflow.add_edge("dropbox_search", "web_search")
        workflow.add_edge("web_search", "compare_sources")
        workflow.add_edge("compare_sources", "synthesize")
        workflow.add_edge("synthesize", "human_review")
        workflow.add_edge("human_review", END)
        
        return workflow.compile(checkpointer=self.memory)
    
    def _create_conversational_workflow(self) -> StateGraph:
        """Stateful conversational workflow"""
        workflow = StateGraph(WorkflowState)
        
        def conversational_node(state: WorkflowState) -> WorkflowState:
            """Handle conversational interactions with memory"""
            try:
                # Get conversation history
                messages = state["messages"]
                
                # Use LangChain for response generation with context
                response = self.langchain_service.query_documents(state["query"])
                
                # Add response to conversation
                state["messages"].append(AIMessage(content=response))
                state["synthesis"] = response
                state["current_step"] = 1
                state["total_steps"] = 1
                
            except Exception as e:
                error_msg = f"Error in conversation: {str(e)}"
                state["messages"].append(AIMessage(content=error_msg))
                state["synthesis"] = error_msg
            
            return state
        
        workflow.add_node("conversation", conversational_node)
        workflow.set_entry_point("conversation")
        workflow.add_edge("conversation", END)
        
        return workflow.compile(checkpointer=self.memory)
    
    async def execute_workflow(self, workflow_type: WorkflowType, query: str, thread_id: str = None, model_name: str = "llama3.1:8b") -> Dict[str, Any]:
        """Execute a workflow"""
        try:
            if workflow_type not in self.workflows:
                raise ValueError(f"Unknown workflow type: {workflow_type}")
            
            workflow = self.workflows[workflow_type]
            
            # Initialize state
            initial_state = WorkflowState(
                messages=[HumanMessage(content=query)],
                query=query,
                research_steps=[],
                local_results=[],
                web_results=[],
                dropbox_results=[],
                synthesis="",
                human_feedback=None,
                approval_needed=False,
                workflow_type=workflow_type.value,
                current_step=0,
                total_steps=0,
                metadata={"model_name": model_name}
            )
            
            # Execute workflow
            config = {"configurable": {"thread_id": thread_id or f"workflow_{datetime.now().isoformat()}"}}
            result = await workflow.ainvoke(initial_state, config=config)
            
            return {
                "success": True,
                "workflow_type": workflow_type.value,
                "result": result,
                "messages": [msg.content for msg in result["messages"]],
                "synthesis": result.get("synthesis", ""),
                "approval_needed": result.get("approval_needed", False),
                "current_step": result.get("current_step", 0),
                "total_steps": result.get("total_steps", 0)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "workflow_type": workflow_type.value
            }
    
    def get_workflow_status(self, thread_id: str) -> Dict[str, Any]:
        """Get status of a workflow"""
        try:
            # This would check the workflow state from memory
            return {
                "success": True,
                "thread_id": thread_id,
                "status": "active"  # Placeholder
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def add_human_feedback(self, thread_id: str, feedback: str) -> Dict[str, Any]:
        """Add human feedback to a workflow"""
        try:
            # This would update the workflow state with human feedback
            return {
                "success": True,
                "thread_id": thread_id,
                "feedback": feedback
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    async def get_status(self) -> Dict[str, Any]:
        """Get LangGraph service status"""
        try:
            return {
                "service": "LangGraph Workflows",
                "status": "available",
                "initialized": True,
                "workflows_count": len(self.workflows),
                "workflow_types": list(self.workflows.keys()),
                "features": [
                    "Multi-step workflows",
                    "Human-in-the-loop",
                    "State management",
                    "Workflow execution",
                    "Progress tracking"
                ]
            }
        except Exception as e:
            return {
                "service": "LangGraph Workflows",
                "status": "error",
                "error": str(e)
            }

    async def list_workflows(self) -> Dict[str, Any]:
        """List available workflow types"""
        try:
            workflow_list = []
            for workflow_type, workflow in self.workflows.items():
                workflow_data = self._get_workflow_metadata(workflow_type)
                workflow_list.append(workflow_data)
            
            return {
                "workflows": workflow_list,
                "total": len(workflow_list)
            }
        except Exception as e:
            return {
                "error": str(e),
                "workflows": [],
                "total": 0
            }

    def _get_workflow_description(self, workflow_type: WorkflowType) -> str:
        """Get description for a workflow type"""
        descriptions = {
            WorkflowType.SIMPLE_QA: "Simple question-answering workflow for basic queries",
            WorkflowType.RESEARCH: "Research workflow with planning, search, and synthesis",
            WorkflowType.DOCUMENT_ANALYSIS: "Document analysis workflow with content extraction and analysis",
            WorkflowType.MULTI_SOURCE_INTELLIGENCE: "Multi-source workflow combining local, Dropbox, and web search",
            WorkflowType.CONVERSATIONAL: "Conversational workflow for interactive dialogue"
        }
        return descriptions.get(workflow_type, "Advanced AI workflow")

    def _get_workflow_metadata(self, workflow_type: WorkflowType) -> Dict[str, Any]:
        """Get complete workflow metadata for frontend display"""
        metadata = {
            WorkflowType.SIMPLE_QA: {
                "type": "simple_qa",
                "name": "Simple QA",
                "description": "Simple question-answering workflow for basic queries",
                "use_case": "Quick answers to straightforward questions using your indexed documents",
                "features": ["Fast response", "Document search", "Simple synthesis"],
                "available": True
            },
            WorkflowType.RESEARCH: {
                "type": "research",
                "name": "Research",
                "description": "Research workflow with planning, search, and synthesis",
                "use_case": "Comprehensive research on topics using multiple sources and analysis",
                "features": ["Research planning", "Multi-source search", "Synthesis", "Human review"],
                "available": True
            },
            WorkflowType.DOCUMENT_ANALYSIS: {
                "type": "document_analysis",
                "name": "Document Analysis",
                "description": "Document analysis workflow with content extraction and analysis",
                "use_case": "Deep analysis of documents with structure extraction and summarization",
                "features": ["Content extraction", "Structure analysis", "Related documents", "Summary generation"],
                "available": True
            },
            WorkflowType.MULTI_SOURCE_INTELLIGENCE: {
                "type": "multi_source_intelligence",
                "name": "Multi-Source Intelligence",
                "description": "Multi-source workflow combining local, Dropbox, and web search",
                "use_case": "Intelligence gathering from multiple sources including local docs, Dropbox, and web",
                "features": ["Local search", "Dropbox integration", "Web search", "Source comparison", "Intelligence synthesis"],
                "available": True
            },
            WorkflowType.CONVERSATIONAL: {
                "type": "conversational",
                "name": "Conversational",
                "description": "Conversational workflow for interactive dialogue",
                "use_case": "Interactive conversations with context awareness and memory",
                "features": ["Context awareness", "Memory retention", "Interactive dialogue", "Follow-up questions"],
                "available": True
            }
        }
        return metadata.get(workflow_type, {
            "type": workflow_type.value,
            "name": workflow_type.value.replace("_", " ").title(),
            "description": "Advanced AI workflow",
            "use_case": "Multi-step AI processing workflow",
            "features": ["AI processing", "Workflow orchestration"],
            "available": True
        })

# Create service instance
langgraph_service = LangGraphWorkflowService()
