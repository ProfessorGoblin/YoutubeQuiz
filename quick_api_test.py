#!/usr/bin/env python3
import os
import requests
import time

def test_gemini_api():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": "Transcribe the first 30 seconds of this video."
                }
            ]
        }]
    }
    
    print(f"Testing: {youtube_url}")
    print("Starting API call...")
    start_time = time.time()
    
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=120
        )
        
        elapsed = time.time() - start_time
        print(f"Response received after {elapsed:.1f} seconds")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"SUCCESS! Response length: {len(text)} chars")
                print(f"Preview: {text[:200]}...")
            else:
                print("No candidates in response")
                print(f"Response: {result}")
        else:
            print(f"ERROR: {response.text}")
            
    except requests.Timeout:
        elapsed = time.time() - start_time
        print(f"TIMEOUT after {elapsed:.1f} seconds")
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"ERROR after {elapsed:.1f} seconds: {e}")

if __name__ == "__main__":
    test_gemini_api()