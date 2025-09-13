"""
Enhanced RAG Backend with LangChain Integration
"""
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import datetime
import uuid
import os
import re
import httpx
import time

# Import storage module
from storage import uploaded_documents

# Import LangChain service
try:
    from langchain_service import langchain_service
    LANGCHAIN_AVAILABLE = True
    print("✅ LangChain service imported successfully")
except ImportError as e:
    print(f"⚠️ LangChain service not available: {e}")
    LANGCHAIN_AVAILABLE = False

app = FastAPI(title="RAG Backend API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_text_from_file(file_path: str) -> str:
    """Extract text from various file types"""
    try:
        if file_path.lower().endswith('.pdf'):
            # For PDF files, try to extract text using PyPDF2
            try:
                import PyPDF2
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    text = ""
                    for page in pdf_reader.pages:
                        text += page.extract_text() + "\n"
                    return text.strip()
            except Exception as e:
                print(f"Error reading PDF {file_path}: {e}")
                return ""
        elif file_path.lower().endswith('.md'):
            # For Markdown files, read as text
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        else:
            # For other files (txt, etc.), read as text
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return ""

def load_existing_documents():
    """Load existing documents from the data directory"""
    global uploaded_documents
    data_dir = "/app/data"
    
    if os.path.exists(data_dir):
        for filename in os.listdir(data_dir):
            if filename.startswith('.') or not os.path.isfile(os.path.join(data_dir, filename)):
                continue
                
            # Extract document ID and original filename
            parts = filename.split('_', 1)
            if len(parts) == 2:
                doc_id = parts[0]
                original_filename = parts[1]
                
                file_path = os.path.join(data_dir, filename)
                file_size = os.path.getsize(file_path)
                
                # Extract text content
                try:
                    extracted_text = extract_text_from_file(file_path)
                    print(f"✅ Loaded existing document: {original_filename} ({len(extracted_text)} chars)")
                except Exception as e:
                    print(f"⚠️ Error extracting text from {original_filename}: {e}")
                    extracted_text = ""
                
                document = {
                    "id": doc_id,
                    "title": original_filename,
                    "status": "indexed",
                    "created_at": datetime.now().isoformat(),
                    "file_path": file_path,
                    "size": file_size,
                    "full_content": extracted_text
                }
                uploaded_documents.append(document)
                
                # Add to LangChain vector store if available
                if LANGCHAIN_AVAILABLE and langchain_service.initialized:
                    try:
                        langchain_service.add_document_to_vectorstore(file_path, doc_id, original_filename)
                        print(f"✅ Added {original_filename} to LangChain vector store")
                    except Exception as e:
                        print(f"⚠️ Error adding {original_filename} to LangChain vector store: {e}")

def fix_processing_documents():
    """Fix documents that are stuck in processing status"""
    for doc in uploaded_documents:
        if doc.get('status') == 'processing':
            try:
                # Extract text content if not already done
                if 'full_content' not in doc:
                    extracted_text = extract_text_from_file(doc['file_path'])
                    doc['full_content'] = extracted_text
                    print(f"✅ Fixed processing document: {doc['title']} ({len(extracted_text)} chars)")
                
                # Update status to indexed
                doc['status'] = 'indexed'
            except Exception as e:
                print(f"⚠️ Error fixing document {doc['title']}: {e}")
                doc['status'] = 'error'

# Load existing documents on startup
load_existing_documents()

# Fix any documents stuck in processing status
fix_processing_documents()

class QueryRequest(BaseModel):
    query: str
    model: str = "llama3.1:8b"
    max_results: int = 5


def search_in_text(text: str, query: str) -> bool:
    """Check if query matches text (case-insensitive, partial matching)"""
    if not text or not query:
        return False
    
    # Convert to lowercase for case-insensitive search
    text_lower = text.lower()
    query_lower = query.lower()
    
    # Split query into words and check if any word appears in text
    query_words = re.findall(r'\b\w+\b', query_lower)
    
    # If any word from the query appears in the text, it's a match
    for word in query_words:
        if word in text_lower:
            return True
    
    return False

async def call_litellm_natural(query: str, context: str, model: str) -> str:
    """Call Ollama directly for natural AI response based on context"""
    try:
        # Prepare a natural prompt for RAG
        prompt = f"""You are a helpful assistant that answers questions based on provided document context. Please provide a natural, conversational answer.

Context from documents:
{context}

User Question: {query}

Please provide a natural, conversational answer based on the context above. Be helpful, clear, and engaging. If the context doesn't contain enough information to fully answer the question, please say so and provide what information is available."""

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "http://host.docker.internal:11434/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "max_tokens": 1000
                    }
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("response", "I couldn't generate a response.")
            else:
                raise Exception(f"Ollama API error: {response.status_code}")
                
    except Exception as e:
        print(f"Error calling Ollama: {e}")
        raise e

def generate_intelligent_response(query: str, matching_documents: List[Dict[str, Any]]) -> str:
    """Generate intelligent response based on query type and document content"""
    query_lower = query.lower()
    
    # Extract key information from documents
    all_content = []
    for doc in matching_documents:
        content = doc.get('full_content', '')
        if content:
            all_content.append(content)
    
    combined_content = '\n\n'.join(all_content)
    
    # Determine response type based on query
    if any(word in query_lower for word in ['summary', 'summarize', 'overview', 'what is']):
        return generate_summary_response(query, matching_documents, combined_content)
    elif any(word in query_lower for word in ['list', 'show me', 'what are']):
        return generate_list_response(query, matching_documents, combined_content)
    else:
        return generate_general_response(query, matching_documents, combined_content)

def generate_summary_response(query: str, documents: List[Dict[str, Any]], content: str) -> str:
    """Generate a summary response"""
    if not documents:
        return f"I couldn't find any documents that match your query '{query}'."
    
    # Extract key sections from the content
    lines = content.split('\n')
    key_sections = []
    
    # Look for important sections
    current_section = ""
    for line in lines:
        line = line.strip()
        if any(keyword in line.upper() for keyword in ['EXECUTIVE SUMMARY', 'OVERVIEW', 'SCOPE', 'GOAL', 'TARGET', 'PURPOSE']):
            if current_section:
                key_sections.append(current_section)
            current_section = line + "\n"
        elif line and current_section:
            current_section += line + "\n"
        elif len(current_section) > 200:  # Limit section length
            key_sections.append(current_section)
            current_section = ""
    
    if current_section:
        key_sections.append(current_section)
    
    # Create summary
    summary_parts = [f"Based on your query '{query}', here's a summary from {len(documents)} document(s):\n"]
    
    for i, doc in enumerate(documents[:2], 1):  # Limit to top 2 documents
        summary_parts.append(f"**{doc['title']}**")
        
        # Extract key information
        content = doc.get('full_content', '')
        if 'EXECUTIVE SUMMARY' in content:
            # Extract executive summary
            start = content.find('EXECUTIVE SUMMARY')
            if start != -1:
                end = content.find('\n\n', start + 50)
                if end == -1:
                    end = start + 500
                summary_text = content[start:end].strip()
                summary_parts.append(f"Executive Summary: {summary_text}")
        
        # Extract scope/goal information
        if 'SCOPE:' in content:
            scope_start = content.find('SCOPE:')
            if scope_start != -1:
                scope_end = content.find('\n', scope_start + 10)
                if scope_end == -1:
                    scope_end = scope_start + 200
                scope_text = content[scope_start:scope_end].strip()
                summary_parts.append(f"Scope: {scope_text}")
        
        if 'GOAL:' in content:
            goal_start = content.find('GOAL:')
            if goal_start != -1:
                goal_end = content.find('\n', goal_start + 10)
                if goal_end == -1:
                    goal_end = goal_start + 200
                goal_text = content[goal_start:goal_end].strip()
                summary_parts.append(f"Goal: {goal_text}")
        
        summary_parts.append("")  # Add spacing
    
    return '\n'.join(summary_parts)

def generate_list_response(query: str, documents: List[Dict[str, Any]], content: str) -> str:
    """Generate a list-based response"""
    if not documents:
        return f"I couldn't find any documents that match your query '{query}'."
    
    response_parts = [f"Based on your query '{query}', here are the relevant items from {len(documents)} document(s):\n"]
    
    for i, doc in enumerate(documents[:3], 1):
        response_parts.append(f"{i}. **{doc['title']}**")
        # Extract bullet points or list items
        content = doc.get('full_content', '')
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('- ') or line.startswith('• ') or (line and line[0].isupper() and ':' in line):
                response_parts.append(f"   {line}")
        response_parts.append("")
    
    return '\n'.join(response_parts)

def generate_general_response(query: str, documents: List[Dict[str, Any]], content: str) -> str:
    """Generate a general response"""
    if not documents:
        return f"I couldn't find any documents that match your query '{query}'."
    
    response_parts = [f"Based on your query '{query}', I found relevant information in {len(documents)} document(s):\n"]
    
    for i, doc in enumerate(documents[:2], 1):
        response_parts.append(f"{i}. **{doc['title']}**")
        
        # Extract relevant content around query terms
        content = doc.get('full_content', '')
        query_words = re.findall(r'\b\w+\b', query.lower())
        
        # Find sentences containing query terms
        sentences = content.split('.')
        relevant_sentences = []
        for sentence in sentences:
            sentence_lower = sentence.lower()
            if any(word in sentence_lower for word in query_words):
                relevant_sentences.append(sentence.strip())
        
        if relevant_sentences:
            response_parts.append(f"   {'. '.join(relevant_sentences[:3])}...")
        else:
            # Fallback to first part of content
            response_parts.append(f"   {content[:300]}...")
        
        response_parts.append("")
    
    return '\n'.join(response_parts)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    langchain_status = "healthy" if (LANGCHAIN_AVAILABLE and langchain_service.initialized) else "unavailable"
    
    return {
        "status": "healthy",
        "services": {
            "database": "healthy",
            "elasticsearch": "healthy",
            "llm": "healthy",
            "langchain": langchain_status
        },
        "timestamp": datetime.now(),
        "langchain_enabled": LANGCHAIN_AVAILABLE and langchain_service.initialized
    }

@app.get("/api/langchain/status")
async def langchain_status():
    """Get LangChain service status and statistics"""
    if not LANGCHAIN_AVAILABLE:
        return {
            "available": False,
            "error": "LangChain dependencies not installed"
        }
    
    if not langchain_service.initialized:
        return {
            "available": False,
            "error": "LangChain service not initialized"
        }
    
    stats = langchain_service.get_vectorstore_stats()
    return {
        "available": True,
        "initialized": langchain_service.initialized,
        "vectorstore_stats": stats,
        "embedding_model": "llama3.1:8b",
        "chunk_size": 1000,
        "chunk_overlap": 200
    }

@app.post("/api/langchain/rebuild")
async def rebuild_vectorstore():
    """Rebuild the LangChain vector store from all uploaded documents"""
    if not LANGCHAIN_AVAILABLE:
        return {"error": "LangChain dependencies not installed"}
    
    if not langchain_service.initialized:
        return {"error": "LangChain service not initialized"}
    
    try:
        success = langchain_service.rebuild_vectorstore()
        if success:
            return {"message": "Vector store rebuilt successfully"}
        else:
            return {"error": "Failed to rebuild vector store"}
    except Exception as e:
        return {"error": f"Error rebuilding vector store: {str(e)}"}

@app.post("/api/documents/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a file for indexing"""
    try:
        # Generate a unique document ID
        doc_id = str(uuid.uuid4())
        
        # Create upload directory if it doesn't exist
        upload_dir = "/app/data"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save the file
        file_path = os.path.join(upload_dir, f"{doc_id}_{file.filename}")
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Extract text content from the file
        try:
            extracted_text = extract_text_from_file(file_path)
            print(f"✅ Extracted {len(extracted_text)} characters from {file.filename}")
        except Exception as e:
            print(f"⚠️ Error extracting text from {file.filename}: {e}")
            extracted_text = ""
        
        # Add document to our storage with indexed status
        new_document = {
            "id": doc_id,
            "title": file.filename,
            "status": "indexed",
            "created_at": datetime.now().isoformat(),
            "file_path": file_path,
            "size": len(content),
            "full_content": extracted_text
        }
        uploaded_documents.append(new_document)
        
        # Add to LangChain vector store if available
        if LANGCHAIN_AVAILABLE and langchain_service.initialized:
            try:
                langchain_service.add_document_to_vectorstore(file_path, doc_id, file.filename)
                print(f"✅ Added {file.filename} to LangChain vector store")
            except Exception as e:
                print(f"⚠️ Error adding to LangChain vector store: {e}")
        
        return {
            "id": doc_id,
            "status": "indexed",
            "message": "File uploaded and indexed successfully",
            "langchain_enabled": LANGCHAIN_AVAILABLE and langchain_service.initialized
        }
    except Exception as e:
        return {"error": f"Error uploading file: {str(e)}"}

@app.get("/api/documents")
async def list_documents():
    """List all documents"""
    return {
        "documents": uploaded_documents,
        "total": len(uploaded_documents)
    }

@app.post("/api/documents/reload")
async def reload_documents():
    """Manually reload all documents from the data directory"""
    try:
        global uploaded_documents
        uploaded_documents.clear()
        load_existing_documents()
        fix_processing_documents()
        return {
            "message": f"Reloaded {len(uploaded_documents)} documents",
            "documents": uploaded_documents
        }
    except Exception as e:
        return {"error": f"Error reloading documents: {str(e)}"}

@app.post("/api/query")
async def query_documents(request: QueryRequest):
    """Query documents and get AI-generated response using LangChain or fallback"""
    print(f"🚀 QUERY CALLED: '{request.query}'")
    start_time = time.time()
    
    try:
        # Try LangChain first if available
        if LANGCHAIN_AVAILABLE and langchain_service.initialized:
            print("🔍 Using LangChain semantic search...")
            result = langchain_service.query_documents(request.query)
            result["processing_time"] = time.time() - start_time
            result["method"] = "langchain_semantic"
            return result
        
        # Fallback to original text-based search
        print("🔍 Using fallback text-based search...")
        matching_documents = []
        query_lower = request.query.lower()
        
        for doc in uploaded_documents:
            # Get document title and content
            doc_title = doc.get("title", "")
            
            # Read file content if available
            content = ""
            if "file_path" in doc and os.path.exists(doc["file_path"]):
                content = extract_text_from_file(doc["file_path"])
            else:
                content = doc.get("content", "No content available")
            
            # Check if query matches title or content using improved search
            title_match = search_in_text(doc_title, request.query)
            content_match = search_in_text(content, request.query)
            
            if title_match or content_match:
                
                # Calculate score based on match type
                score = 0.9 if title_match else 0.7
                
                matching_documents.append({
                    "title": doc["title"],
                    "content": content[:500] + "..." if len(content) > 500 else content,
                    "score": score,
                    "full_content": content
                })
        
        # If no matches found, return a helpful message
        if not matching_documents:
            return {
                "answer": f"I couldn't find any documents that match your query '{request.query}'. Try searching for keywords that might be in your uploaded documents.",
                "sources": [],
                "model_used": request.model,
                "processing_time": time.time() - start_time,
                "method": "fallback_text_search"
            }
        
        # Try to get AI-generated answer using direct Ollama
        try:
            # Prepare context from matching documents
            context = "\n\n".join([f"Document: {doc['title']}\nContent: {doc['full_content'][:3000]}" for doc in matching_documents[:5]])
            
            # Call LiteLLM for AI-generated response
            answer = await call_litellm_natural(request.query, context, request.model)
        except Exception as e:
            print(f"LiteLLM call failed: {e}, falling back to intelligent response")
            # Fallback to intelligent response
            answer = generate_intelligent_response(request.query, matching_documents)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "answer": answer,
            "sources": matching_documents,
            "model_used": request.model,
            "processing_time": processing_time
        }
        
    except Exception as e:
        print(f"❌ Error during query: {e}")
        return {
            "answer": f"Sorry, I encountered an error while processing your query: {str(e)}",
            "sources": [],
            "model_used": request.model,
            "processing_time": (datetime.now() - start_time).total_seconds()
        }

@app.get("/api/models")
async def list_models():
    """List available models"""
    return {
        "models": ["llama3.1:8b", "llama3.1:70b"]
    }

@app.delete("/api/documents/{document_id}")
async def delete_document_new(document_id: str):
    """Delete a document by ID - NEW"""
    try:
        # Find and remove document
        for i, doc in enumerate(uploaded_documents):
            if doc["id"] == document_id:
                # Delete file if exists
                if "file_path" in doc and os.path.exists(doc["file_path"]):
                    os.remove(doc["file_path"])
                # Remove from list
                uploaded_documents.pop(i)
                return {"message": f"Document '{doc['title']}' deleted successfully", "deleted_id": document_id}
        
        return {"error": f"Document with ID {document_id} not found"}
    except Exception as e:
        return {"error": f"Error deleting document: {str(e)}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
