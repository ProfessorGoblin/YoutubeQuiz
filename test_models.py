#!/usr/bin/env python3
import os
import requests
import time

def test_gemini_models():
    """Test different Gemini models with video analysis"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    
    # Models to test
    models = [
        "gemini-2.0-flash-lite",
        "gemini-2.5-flash-lite-preview-06-17"
    ]
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": "Analyze this video and provide a brief summary of the main topic in 2-3 sentences."
                }
            ]
        }]
    }
    
    for model in models:
        print(f"\n=== Testing {model} ===")
        
        try:
            start_time = time.time()
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=30  # Quick test first
            )
            
            elapsed = time.time() - start_time
            print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"SUCCESS: {text[:200]}...")
                    return model  # Return first working model
                else:
                    print(f"No candidates in response: {result}")
            else:
                error_info = response.json() if response.text else {}
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"ERROR {response.status_code}: {error_msg}")
                
        except requests.Timeout:
            print("Timeout after 30 seconds - still processing")
            # Try with longer timeout for this model
            print(f"Trying {model} with 120 second timeout...")
            try:
                start_time = time.time()
                response = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                    json=request_body,
                    headers={"Content-Type": "application/json"},
                    timeout=120
                )
                
                elapsed = time.time() - start_time
                print(f"Long timeout response after {elapsed:.1f}s: Status {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    if 'candidates' in result:
                        text = result['candidates'][0]['content']['parts'][0]['text']
                        print(f"SUCCESS (slow): {text[:200]}...")
                        return model
                else:
                    error_info = response.json() if response.text else {}
                    error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                    print(f"ERROR {response.status_code}: {error_msg}")
                    
            except requests.Timeout:
                print("Still timeout after 120 seconds")
            except Exception as e:
                print(f"Long timeout error: {e}")
                
        except Exception as e:
            print(f"Error: {e}")
    
    return None

if __name__ == "__main__":
    working_model = test_gemini_models()
    if working_model:
        print(f"\nBest model for video analysis: {working_model}")
    else:
        print("\nNo models worked for video analysis")