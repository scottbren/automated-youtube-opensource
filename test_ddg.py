try:
    from duckduckgo_search import DDGS
    print("DuckDuckGo Search is installed and working")
    
    with DDGS() as ddgs:
        results = list(ddgs.text("python", max_results=1))
        print(f"Test search result: {results[0]['title']}")
except ImportError:
    print("DuckDuckGo Search is NOT installed")
except Exception as e:
    print(f"DuckDuckGo Search error: {e}")
