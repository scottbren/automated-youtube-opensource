"""
Research Provider - Gathers accurate information from the web
Uses DuckDuckGo (free) or other search APIs to provide context to the AI
"""

import requests
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
try:
    from duckduckgo_search import DDGS
    DDG_AVAILABLE = True
except ImportError:
    DDG_AVAILABLE = False


class ResearchProvider(ABC):
    """Base class for research providers"""
    
    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> str:
        """Search and return authorized context string"""
        pass


class DuckDuckGoProvider(ResearchProvider):
    """Free search using DuckDuckGo"""
    
    def search(self, query: str, max_results: int = 5) -> str:
        try:
            if not DDG_AVAILABLE:
                return "Research unavailable (duckduckgo-search not installed)"
                
            print(f"   🔎 Searching web for: {query}...")
            results = []
            
            with DDGS() as ddgs:
                search_results = list(ddgs.text(query, max_results=max_results))
                
                for r in search_results:
                    results.append(f"Source: {r['title']}\nURL: {r['href']}\nSummary: {r['body']}\n")
            
            if not results:
                return "No search results found."
                
            return "\n---\n".join(results)
            
        except Exception as e:
            print(f"   ⚠ Search error: {e}")
            return f"Search failed: {e}"


class MockResearchProvider(ResearchProvider):
    """Fallback if no search available"""
    def search(self, query: str, max_results: int = 5) -> str:
        return ""


def get_research_provider(config: Dict) -> ResearchProvider:
    """Factory to get research provider"""
    
    # Check if duckduckgo is installed
    if DDG_AVAILABLE:
        print("✓ Research provider initialized (DuckDuckGo)")
        return DuckDuckGoProvider()
    
    print("⚠ Research provider unavailable (pip install duckduckgo-search)")
    return MockResearchProvider()
