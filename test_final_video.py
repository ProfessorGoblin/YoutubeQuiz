#!/usr/bin/env python3
import os
import requests
import time
import signal
import sys

def test_video_analysis_final():
    """Final test with very long timeout to determine if video analysis works"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return False
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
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
                    "text": "What is this video about? Answer in one sentence."
                }
            ]
        }]
    }
    
    print(f"FINAL TEST: {model} with 5-minute timeout")
    print(f"Video: {youtube_url}")
    print("This test will wait up to 5 minutes for a response...")
    
    start_time = time.time()
    
    # Progress tracking
    def show_progress():
        elapsed = time.time() - start_time
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)
        print(f"Elapsed: {minutes}m {seconds}s", end='\r')
        sys.stdout.flush()
    
    try:
        # Set up progress display
        import threading
        stop_progress = threading.Event()
        
        def progress_loop():
            while not stop_progress.is_set():
                show_progress()
                time.sleep(1)
        
        progress_thread = threading.Thread(target=progress_loop, daemon=True)
        progress_thread.start()
        
        # Make the API call with 5-minute timeout
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=300  # 5 minutes
        )
        
        stop_progress.set()
        elapsed = time.time() - start_time
        
        print(f"\nAPI Response received after {elapsed:.1f} seconds!")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"SUCCESS! Video analysis works!")
                print(f"Response: {text}")
                print(f"Processing time: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
                
                # Test the other model too
                print(f"\nTesting gemini-2.5-flash-lite-preview-06-17...")
                return test_second_model(api_key, youtube_url, elapsed)
            else:
                print(f"No candidates in response: {result}")
                return False
        else:
            try:
                error_info = response.json()
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"ERROR {response.status_code}: {error_msg}")
            except:
                print(f"ERROR {response.status_code}: {response.text}")
            return False
            
    except requests.Timeout:
        elapsed = time.time() - start_time
        print(f"\nTimeout after {elapsed:.1f} seconds (5 minutes)")
        print("Video analysis takes longer than 5 minutes")
        return False
        
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"\nError after {elapsed:.1f} seconds: {e}")
        return False

def test_second_model(api_key, youtube_url, first_model_time):
    """Test the second model"""
    model = "gemini-2.5-flash-lite-preview-06-17"
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": "What is this video about? Answer in one sentence."
                }
            ]
        }]
    }
    
    print(f"Testing {model}...")
    start_time = time.time()
    
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=300  # 5 minutes
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"Second model also works!")
                print(f"Response: {text}")
                print(f"Processing time: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
                
                # Compare performance
                print(f"\nPerformance comparison:")
                print(f"gemini-2.0-flash-lite: {first_model_time:.1f}s ({first_model_time/60:.1f}m)")
                print(f"gemini-2.5-flash-lite-preview-06-17: {elapsed:.1f}s ({elapsed/60:.1f}m)")
                
                faster_model = "gemini-2.0-flash-lite" if first_model_time < elapsed else "gemini-2.5-flash-lite-preview-06-17"
                print(f"Faster model: {faster_model}")
                
                return True
        
        return False
        
    except requests.Timeout:
        print(f"Second model also timed out after 5 minutes")
        return False
    except Exception as e:
        print(f"Second model error: {e}")
        return False

if __name__ == "__main__":
    print("Starting final video analysis test...")
    print("This will determine if video analysis works at all with long timeouts")
    
    success = test_video_analysis_final()
    
    if success:
        print("\n✅ CONCLUSION: Video analysis works but requires long processing time")
    else:
        print("\n❌ CONCLUSION: Video analysis doesn't work or requires >5 minutes")