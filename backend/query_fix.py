"""
Simple working query endpoint
"""
import requests
from datetime import datetime
from fastapi import HTTPException
from models.document import QueryRequest, QueryResponse

async def simple_query_documents(request: QueryRequest):
    """Simple working query endpoint"""
    print(f"🚀 SIMPLE QUERY CALLED: '{request.query}'")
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
