import asyncio
import httpx
import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import requests
from googlesearch import search
from duckduckgo_search import DDGS

class InternetSearchService:
    """
    Service for performing internet searches and extracting content from web pages.
    Combines multiple search engines and content extraction methods.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(InternetSearchService, cls).__new__(cls)
            cls._instance.initialized = False
            cls._instance.initialize()
        return cls._instance

    def initialize(self):
        """Initialize the internet search service."""
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.initialized = True
        print("✅ Internet Search Service initialized")

    async def search_web(self, query: str, num_results: int = 10, search_engine: str = "duckduckgo") -> List[Dict[str, Any]]:
        """
        Perform web search using specified search engine.
        
        Args:
            query: Search query
            num_results: Number of results to return
            search_engine: Search engine to use ("duckduckgo", "google", "both")
        
        Returns:
            List of search results with metadata
        """
        results = []
        
        try:
            if search_engine in ["duckduckgo", "both"]:
                ddg_results = await self._search_duckduckgo(query, num_results)
                results.extend(ddg_results)
            
            if search_engine in ["google", "both"]:
                google_results = await self._search_google(query, num_results)
                results.extend(google_results)
            
            # Remove duplicates and limit results
            unique_results = self._deduplicate_results(results)
            return unique_results[:num_results]
            
        except Exception as e:
            print(f"❌ Error in web search: {e}")
            return []

    async def _search_duckduckgo(self, query: str, num_results: int) -> List[Dict[str, Any]]:
        """Search using DuckDuckGo."""
        try:
            with DDGS() as ddgs:
                results = []
                for result in ddgs.text(query, max_results=num_results):
                    results.append({
                        "title": result.get("title", ""),
                        "url": result.get("href", ""),
                        "snippet": result.get("body", ""),
                        "source": "DuckDuckGo",
                        "timestamp": datetime.now().isoformat()
                    })
                return results
        except Exception as e:
            print(f"❌ DuckDuckGo search error: {e}")
            return []

    async def _search_google(self, query: str, num_results: int) -> List[Dict[str, Any]]:
        """Search using Google (fallback method)."""
        try:
            results = []
            search_results = search(query, num_results=num_results, lang="en")
            
            for url in search_results:
                try:
                    # Get page title and snippet
                    response = self.session.get(url, timeout=5)
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    title = soup.find('title')
                    title_text = title.get_text().strip() if title else "No title"
                    
                    # Extract meta description or first paragraph
                    meta_desc = soup.find('meta', attrs={'name': 'description'})
                    snippet = meta_desc.get('content', '') if meta_desc else ""
                    
                    if not snippet:
                        # Try to get first paragraph
                        first_p = soup.find('p')
                        snippet = first_p.get_text().strip()[:200] if first_p else ""
                    
                    results.append({
                        "title": title_text,
                        "url": url,
                        "snippet": snippet,
                        "source": "Google",
                        "timestamp": datetime.now().isoformat()
                    })
                    
                except Exception as e:
                    print(f"❌ Error processing Google result {url}: {e}")
                    continue
            
            return results
            
        except Exception as e:
            print(f"❌ Google search error: {e}")
            return []

    def _deduplicate_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate results based on URL."""
        seen_urls = set()
        unique_results = []
        
        for result in results:
            url = result.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(result)
        
        return unique_results

    async def extract_web_content(self, url: str) -> Dict[str, Any]:
        """
        Extract content from a web page.
        
        Args:
            url: URL to extract content from
        
        Returns:
            Dictionary with extracted content and metadata
        """
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Extract title
            title = "No title"
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text().strip()
            elif soup.find('h1'):
                title = soup.find('h1').get_text().strip()
            
            # Extract main content
            content = ""
            
            # Try to find main content areas
            main_content = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile(r'content|main|article', re.I))
            
            if main_content:
                # Get text from main content area
                text = main_content.get_text()
            else:
                # Fallback to body text
                text = soup.get_text()
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            content = ' '.join(chunk for chunk in chunks if chunk)
            
            # Extract meta description
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            summary = meta_desc.get('content', '') if meta_desc else ""
            
            # Extract images
            images = []
            for img in soup.find_all('img'):
                src = img.get('src')
                if src:
                    # Convert relative URLs to absolute
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        src = urljoin(url, src)
                    images.append(src)
            
            # Extract authors (try common patterns)
            authors = []
            author_selectors = [
                'meta[name="author"]',
                '.author',
                '.byline',
                '[rel="author"]'
            ]
            for selector in author_selectors:
                author_elem = soup.select_one(selector)
                if author_elem:
                    if author_elem.name == 'meta':
                        authors.append(author_elem.get('content', ''))
                    else:
                        authors.append(author_elem.get_text().strip())
            
            return {
                "url": url,
                "title": title,
                "content": content,
                "authors": authors,
                "publish_date": None,  # Could be enhanced with date extraction
                "summary": summary,
                "images": images,
                "extraction_method": "beautifulsoup",
                "timestamp": datetime.now().isoformat(),
                "word_count": len(content.split()) if content else 0
            }
            
        except Exception as e:
            print(f"❌ Error extracting content from {url}: {e}")
            return {
                "url": url,
                "title": "Error extracting content",
                "content": "",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def hybrid_search(self, query: str, local_results: List[Dict[str, Any]], 
                           web_results: List[Dict[str, Any]], 
                           local_weight: float = 0.7, web_weight: float = 0.3) -> Dict[str, Any]:
        """
        Combine local document search results with web search results.
        
        Args:
            query: Original search query
            local_results: Results from local document search
            web_results: Results from web search
            local_weight: Weight for local results (0.0 to 1.0)
            web_weight: Weight for web results (0.0 to 1.0)
        
        Returns:
            Combined search results with metadata
        """
        try:
            # Normalize weights
            total_weight = local_weight + web_weight
            local_weight = local_weight / total_weight
            web_weight = web_weight / total_weight
            
            # Add source information to results
            for result in local_results:
                result["source_type"] = "local"
                result["weight"] = local_weight
            
            for result in web_results:
                result["source_type"] = "web"
                result["weight"] = web_weight
            
            # Combine and sort results
            combined_results = local_results + web_results
            
            # Sort by relevance (you could implement more sophisticated ranking here)
            combined_results.sort(key=lambda x: x.get("score", 0), reverse=True)
            
            return {
                "query": query,
                "total_results": len(combined_results),
                "local_results_count": len(local_results),
                "web_results_count": len(web_results),
                "results": combined_results,
                "search_metadata": {
                    "local_weight": local_weight,
                    "web_weight": web_weight,
                    "timestamp": datetime.now().isoformat(),
                    "search_type": "hybrid"
                }
            }
            
        except Exception as e:
            print(f"❌ Error in hybrid search: {e}")
            return {
                "query": query,
                "error": str(e),
                "results": [],
                "total_results": 0
            }

    async def get_search_suggestions(self, query: str) -> List[str]:
        """
        Get search suggestions for a query.
        
        Args:
            query: Partial search query
        
        Returns:
            List of search suggestions
        """
        try:
            # Simple suggestion generation based on common patterns
            suggestions = []
            
            if len(query) < 3:
                return suggestions
            
            # Add common search patterns
            common_patterns = [
                f"{query} tutorial",
                f"{query} guide",
                f"{query} examples",
                f"{query} best practices",
                f"how to {query}",
                f"what is {query}",
                f"{query} vs",
                f"{query} alternatives"
            ]
            
            suggestions.extend(common_patterns[:5])  # Limit to 5 suggestions
            
            return suggestions
            
        except Exception as e:
            print(f"❌ Error generating search suggestions: {e}")
            return []

    def get_service_status(self) -> Dict[str, Any]:
        """Get the status of the internet search service."""
        return {
            "service": "Internet Search",
            "status": "available" if self.initialized else "unavailable",
            "search_engines": ["DuckDuckGo", "Google"],
            "features": [
                "Web search",
                "Content extraction",
                "Hybrid search",
                "Search suggestions"
            ],
            "initialized": self.initialized,
            "timestamp": datetime.now().isoformat()
        }

# Create singleton instance
internet_search_service = InternetSearchService()
