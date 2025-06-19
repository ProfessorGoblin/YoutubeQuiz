#!/usr/bin/env python3
import os
import requests
import time
import json

def test_video_with_logging():
    """Test video analysis with detailed logging"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    
    # Test gemini-2.0-flash-lite first
    model = "gemini-2.0-flash-lite"
    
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
    
    log_file = "video_test.log"
    
    def log_message(msg):
        timestamp = time.strftime('%H:%M:%S')
        log_line = f"[{timestamp}] {msg}"
        print(log_line)
        with open(log_file, 'a') as f:
            f.write(log_line + '\n')
    
    # Clear previous log
    with open(log_file, 'w') as f:
        f.write(f"Video Analysis Test Started at {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    log_message(f"Testing {model} with YouTube URL: {youtube_url}")
    log_message("Making API request...")
    
    start_time = time.time()
    
    try:
        # Show progress every 10 seconds
        import threading
        import sys
        
        def progress_tracker():
            while True:
                elapsed = time.time() - start_time
                log_message(f"Still waiting... {elapsed:.0f}s elapsed")
                if elapsed > 180:  # Stop after 3 minutes
                    break
                time.sleep(10)
        
        # Start progress tracker in background
        progress_thread = threading.Thread(target=progress_tracker, daemon=True)
        progress_thread.start()
        
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=180  # 3 minutes
        )
        
        elapsed = time.time() - start_time
        log_message(f"API Response received after {elapsed:.1f} seconds!")
        log_message(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            log_message("SUCCESS! Video analysis completed")
            
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                log_message(f"Response: {text}")
                log_message(f"Model {model} works for video analysis!")
                log_message(f"Processing time: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
                
                # Save full response
                with open('successful_response.json', 'w') as f:
                    json.dump(result, f, indent=2)
                
                return True
            else:
                log_message(f"No candidates in response: {result}")
        else:
            try:
                error_info = response.json()
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                log_message(f"ERROR {response.status_code}: {error_msg}")
            except:
                log_message(f"ERROR {response.status_code}: {response.text}")
                
    except requests.Timeout:
        elapsed = time.time() - start_time
        log_message(f"Request timed out after {elapsed:.1f} seconds")
        
    except Exception as e:
        elapsed = time.time() - start_time
        log_message(f"Error after {elapsed:.1f} seconds: {e}")
    
    return False

if __name__ == "__main__":
    success = test_video_with_logging()
    
    if success:
        print("\n✅ Video analysis test completed successfully!")
        print("Check 'successful_response.json' for the full API response")
    else:
        print("\n❌ Video analysis test failed or timed out")
        
    print("Check 'video_test.log' for detailed progress log")