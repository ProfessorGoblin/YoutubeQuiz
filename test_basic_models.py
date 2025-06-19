#!/usr/bin/env python3
import os
import requests
import time

def test_basic_model_availability():
    """Test if the models exist and work with basic text"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    models = [
        "gemini-2.0-flash-lite",
        "gemini-2.5-flash-lite-preview-06-17",
        "gemini-1.5-flash",
        "gemini-1.5-pro"
    ]
    
    basic_request = {
        "contents": [{
            "parts": [{
                "text": "Say hello"
            }]
        }]
    }
    
    working_models = []
    
    for model in models:
        print(f"\n=== Testing {model} (basic text) ===")
        
        try:
            start_time = time.time()
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=basic_request,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            elapsed = time.time() - start_time
            print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"SUCCESS: {text.strip()}")
                    working_models.append(model)
                else:
                    print(f"No candidates: {result}")
            else:
                error_info = response.json() if response.text else {}
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"ERROR {response.status_code}: {error_msg}")
                
        except Exception as e:
            print(f"Error: {e}")
    
    return working_models

if __name__ == "__main__":
    working = test_basic_model_availability()
    print(f"\nWorking models: {working}")