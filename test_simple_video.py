#!/usr/bin/env python3
import os
import requests
import time

def test_simple_video():
    """Test with a very short video to see if video analysis works at all"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    # Try a very short video (30 seconds)
    short_video = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Roll - 3:32
    
    model = "gemini-2.0-flash-lite"
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": short_video
                    }
                },
                {
                    "text": "What do you see in the first 10 seconds of this video? One sentence only."
                }
            ]
        }]
    }
    
    print(f"Testing {model} with short video...")
    print(f"Video: {short_video}")
    print("Starting request...")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=30  # 30 second timeout
        )
        
        elapsed = time.time() - start_time
        print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"SUCCESS: {text}")
                return True
            else:
                print(f"No candidates: {result}")
        else:
            error_info = response.json() if response.text else {}
            error_msg = error_info.get('error', {}).get('message', 'Unknown error')
            print(f"ERROR {response.status_code}: {error_msg}")
            
    except requests.Timeout:
        print("Timeout after 30 seconds")
        
        # Try with longer timeout
        print("Trying with 60 second timeout...")
        try:
            start_time = time.time()
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=60
            )
            
            elapsed = time.time() - start_time
            print(f"Long timeout response after {elapsed:.1f}s: Status {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"SUCCESS (60s): {text}")
                    return True
                else:
                    print(f"No candidates: {result}")
            else:
                error_info = response.json() if response.text else {}
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"ERROR {response.status_code}: {error_msg}")
                
        except requests.Timeout:
            print("Still timeout after 60 seconds")
        except Exception as e:
            print(f"Error: {e}")
            
    except Exception as e:
        print(f"Error: {e}")
    
    return False

if __name__ == "__main__":
    success = test_simple_video()
    if success:
        print("\nVideo analysis works!")
    else:
        print("\nVideo analysis failed or timed out")