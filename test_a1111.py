import requests
import sys

def check_a1111():
    url = "http://127.0.0.1:7861" # Try 7861 first as --nowebui might change port or if 7860 is busy
    paths = ["/sdapi/v1/options", "/docs"]
    
    print("Testing Automatic1111 API connection...")
    
    # Check default port 7860 first
    try:
        r = requests.get("http://127.0.0.1:7860/sdapi/v1/options", timeout=2)
        if r.status_code == 200:
            print("[SUCCESS] Connected to API on port 7860")
            return
    except:
        pass

    # Check 7861 just in case
    try:
        r = requests.get("http://127.0.0.1:7861/sdapi/v1/options", timeout=2)
        if r.status_code == 200:
            print("[SUCCESS] Connected to API on port 7861")
            return
    except:
        pass
        
    print("[FAIL] Could not connect to Automatic1111 API on port 7860 or 7861.")
    print("Ensure the server is running and --api flag is enabled.")

if __name__ == "__main__":
    check_a1111()
