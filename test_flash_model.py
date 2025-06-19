#!/usr/bin/env python3
import os
import requests
import time

def test_flash_model():
    """Test gemini-2.0-flash specifically for video analysis"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    model = "gemini-2.0-flash"
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": "What is the main topic of this video? Answer in 1-2 sentences."
                }
            ]
        }]
    }
    
    print(f"Testing gemini-2.0-flash with 3-minute timeout")
    print(f"Video: {youtube_url}")
    print(f"Start: {time.strftime('%H:%M:%S')}")
    
    start_time = time.time()
    
    # Progress tracking
    def show_elapsed():
        elapsed = time.time() - start_time
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)
        return f"{minutes}m {seconds}s"
    
    try:
        print("Making API call...")
        
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=180  # 3 minutes
        )
        
        elapsed = time.time() - start_time
        
        print(f"Response received after {elapsed:.1f}s")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"SUCCESS! gemini-2.0-flash works for video analysis")
                print(f"Response: {text}")
                print(f"Processing time: {elapsed:.1f}s ({elapsed/60:.1f}m)")
                return True, elapsed
            else:
                print(f"No candidates: {result}")
                return False, elapsed
        else:
            try:
                error_info = response.json()
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"ERROR {response.status_code}: {error_msg}")
            except:
                print(f"ERROR {response.status_code}: {response.text}")
            return False, elapsed
            
    except requests.Timeout:
        elapsed = time.time() - start_time
        print(f"Timeout after {elapsed:.1f}s (3 minutes)")
        return False, elapsed
        
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"Error after {elapsed:.1f}s: {e}")
        return False, elapsed

if __name__ == "__main__":
    success, processing_time = test_flash_model()
    
    if success:
        print(f"\ngemini-2.0-flash works for video analysis!")
        print(f"Processing time: {processing_time:.1f}s ({processing_time/60:.1f}m)")
    else:
        print(f"\ngemini-2.0-flash failed or timed out after {processing_time:.1f}s")