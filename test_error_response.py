#!/usr/bin/env python3
import os
import requests
import time

def test_immediate_response():
    """Test if we get an immediate error response from the API"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    
    # Test 1: Try with a very short timeout to see immediate errors
    print("=== Test 1: Quick timeout (5 seconds) ===")
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": "Transcribe the first 10 seconds."
                }
            ]
        }]
    }
    
    try:
        start_time = time.time()
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=5
        )
        
        elapsed = time.time() - start_time
        print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
        print(f"Response body: {response.text[:500]}...")
        
    except requests.Timeout:
        print("Timeout after 5 seconds - API is processing, not erroring immediately")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 2: Try without file_data to see if basic API works
    print("\n=== Test 2: Basic text-only API call ===")
    basic_request = {
        "contents": [{
            "parts": [{
                "text": "What is 2+2?"
            }]
        }]
    }
    
    try:
        start_time = time.time()
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={api_key}",
            json=basic_request,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        elapsed = time.time() - start_time
        print(f"Basic API works! Response after {elapsed:.1f}s: Status {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"Response: {text}")
        else:
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"Basic API error: {e}")

if __name__ == "__main__":
    test_immediate_response()