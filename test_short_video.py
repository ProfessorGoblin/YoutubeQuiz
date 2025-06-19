#!/usr/bin/env python3
import os
import requests
import time

def test_very_short_videos():
    """Test with very short videos to see if length is the issue"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    # Test with very short videos (under 1 minute)
    short_videos = [
        "https://www.youtube.com/watch?v=ZZ5LpwO-An4",  # 30 seconds
        "https://www.youtube.com/watch?v=jNQXAC9IVRw",  # 10 seconds
        "https://www.youtube.com/watch?v=y6120QOlsfU",  # 20 seconds
    ]
    
    model = "gemini-2.0-flash-lite"
    
    for i, video_url in enumerate(short_videos):
        print(f"\n{'='*50}")
        print(f"Test {i+1}: Very short video")
        print(f"URL: {video_url}")
        print(f"{'='*50}")
        
        request_body = {
            "contents": [{
                "parts": [
                    {
                        "file_data": {
                            "file_uri": video_url
                        }
                    },
                    {
                        "text": "What happens in this video?"
                    }
                ]
            }]
        }
        
        start_time = time.time()
        
        try:
            print(f"Starting at {time.strftime('%H:%M:%S')}")
            
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=45  # 45 second timeout
            )
            
            elapsed = time.time() - start_time
            print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"✅ SUCCESS with short video!")
                    print(f"Response: {text}")
                    print(f"Processing time: {elapsed:.1f}s")
                    return video_url, elapsed
                else:
                    print(f"❌ No candidates: {result}")
            else:
                try:
                    error_info = response.json()
                    error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                    print(f"❌ ERROR {response.status_code}: {error_msg}")
                except:
                    print(f"❌ ERROR {response.status_code}: {response.text}")
                    
        except requests.Timeout:
            elapsed = time.time() - start_time
            print(f"⏰ Timeout after {elapsed:.1f}s")
            
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"❌ Error after {elapsed:.1f}s: {e}")
    
    return None, 0

if __name__ == "__main__":
    print("Testing very short videos to isolate the issue")
    
    working_video, processing_time = test_very_short_videos()
    
    if working_video:
        print(f"\n🎉 Video analysis works with short videos!")
        print(f"Working video: {working_video}")
        print(f"Processing time: {processing_time:.1f}s")
        print("Issue: Video length affects processing time")
    else:
        print("\n❌ Even short videos timeout")
        print("Issue: Fundamental video processing limitation")