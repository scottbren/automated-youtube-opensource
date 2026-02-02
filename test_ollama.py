
import requests
import time
import json

def test_ollama():
    url = "http://localhost:11434/api/generate"
    model = "qwen2.5:latest"
    prompt = "Write a one sentence story about a robot."
    
    print(f"Testing Ollama connection to {url}...")
    print(f"Model: {model}")
    print("Sending request...")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            url,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )
        
        duration = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json().get("response", "").strip()
            print(f"\n[SUCCESS] Response received in {duration:.2f} seconds!")
            print(f"Output: {result}")
        else:
            print(f"\n[FAIL] Status Code: {response.status_code}")
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"\n[ERROR] Request failed: {e}")

if __name__ == "__main__":
    test_ollama()
