#!/usr/bin/env python3
import os
import requests
import time

def test_video_analysis():
    """Test video analysis with lighter models"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    
    # Test lighter models first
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
                    "text": "What is the main topic of this video? Answer in 1 sentence."
                }
            ]
        }]
    }
    
    for model in models:
        print(f"\n=== Testing {model} with video ===")
        
        try:
            start_time = time.time()
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=60  # 1 minute timeout
            )
            
            elapsed = time.time() - start_time
            print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"SUCCESS: {text.strip()}")
                    print(f"Model {model} works for video analysis!")
                    return model
                else:
                    print(f"No candidates: {result}")
            else:
                error_info = response.json() if response.text else {}
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"ERROR {response.status_code}: {error_msg}")
                
        except requests.Timeout:
            print(f"Timeout after 60 seconds with {model}")
        except Exception as e:
            print(f"Error with {model}: {e}")
    
    return None

if __name__ == "__main__":
    working_model = test_video_analysis()
    if working_model:
        print(f"\nVideo analysis works with: {working_model}")
    else:
        print("\nNo models support video analysis or all timed out")