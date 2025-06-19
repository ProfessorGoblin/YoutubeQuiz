#!/usr/bin/env python3
import os
import requests
import time

def test_with_full_timeout():
    """Test with actual 120 second timeout and wait for completion"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    
    # Test both lite models with full timeout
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
                    "text": "Analyze this video and tell me the main topic in 1-2 sentences."
                }
            ]
        }]
    }
    
    for model in models:
        print(f"\n{'='*50}")
        print(f"Testing {model}")
        print(f"Starting at: {time.strftime('%H:%M:%S')}")
        print(f"Will wait up to 120 seconds...")
        print(f"{'='*50}")
        
        try:
            start_time = time.time()
            
            # Show progress while waiting
            print("Making API call... (this may take 2+ minutes)")
            
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=120
            )
            
            elapsed = time.time() - start_time
            print(f"\nAPI Response received!")
            print(f"Total time: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"SUCCESS with {model}!")
                    print(f"Response: {text}")
                    print(f"Processing time: {elapsed:.1f} seconds")
                    return model, elapsed
                else:
                    print(f"No candidates in response: {result}")
            else:
                try:
                    error_info = response.json()
                    error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                    print(f"ERROR {response.status_code}: {error_msg}")
                except:
                    print(f"ERROR {response.status_code}: {response.text}")
                
        except requests.Timeout:
            elapsed = time.time() - start_time
            print(f"\nTimeout after {elapsed:.1f} seconds")
            print(f"Model {model} took longer than 120 seconds")
            
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"\nError after {elapsed:.1f} seconds: {e}")
        
        print(f"Finished testing {model} at: {time.strftime('%H:%M:%S')}")
    
    return None, 0

if __name__ == "__main__":
    print("Starting comprehensive video analysis test...")
    print("This will test both lite models with full 120-second timeouts")
    
    working_model, processing_time = test_with_full_timeout()
    
    if working_model:
        print(f"\n🎉 SUCCESS!")
        print(f"Working model: {working_model}")
        print(f"Processing time: {processing_time:.1f} seconds ({processing_time/60:.1f} minutes)")
    else:
        print(f"\n❌ No models completed within 120 seconds")
        print("Video analysis may require longer processing time or have other issues")