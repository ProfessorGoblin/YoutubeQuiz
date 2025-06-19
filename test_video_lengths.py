#!/usr/bin/env python3
import os
import requests
import time

def test_different_video_lengths():
    """Test videos of different lengths to find processing time patterns"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    # Test videos of increasing length
    test_videos = [
        {"url": "https://www.youtube.com/watch?v=ZZ5LpwO-An4", "length": "30s", "desc": "He-Man clip"},
        {"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "length": "3m32s", "desc": "Rick Roll"},
        {"url": "https://www.youtube.com/watch?v=kJQP7kiw5Fk", "length": "3m42s", "desc": "Luis Fonsi - Despacito"},
        {"url": "https://www.youtube.com/watch?v=x-8pBqWiTzk", "length": "7m", "desc": "Original test video"},
    ]
    
    model = "gemini-2.0-flash-lite"
    results = []
    
    for video in test_videos:
        print(f"\n{'='*60}")
        print(f"Testing: {video['desc']} ({video['length']})")
        print(f"URL: {video['url']}")
        print(f"{'='*60}")
        
        request_body = {
            "contents": [{
                "parts": [
                    {
                        "file_data": {
                            "file_uri": video['url']
                        }
                    },
                    {
                        "text": "Analyze this video: What is the main topic and key points? Be concise."
                    }
                ]
            }]
        }
        
        start_time = time.time()
        
        try:
            print(f"Starting analysis at {time.strftime('%H:%M:%S')}")
            
            # Timeout increases with expected video length
            timeout_map = {"30s": 30, "3m32s": 90, "3m42s": 90, "7m": 180}
            timeout = timeout_map.get(video['length'], 60)
            
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=timeout
            )
            
            elapsed = time.time() - start_time
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"SUCCESS after {elapsed:.1f}s")
                    print(f"Response: {text[:150]}...")
                    
                    results.append({
                        "video": video['desc'],
                        "length": video['length'], 
                        "processing_time": elapsed,
                        "status": "SUCCESS"
                    })
                else:
                    print(f"No candidates after {elapsed:.1f}s")
                    results.append({
                        "video": video['desc'],
                        "length": video['length'],
                        "processing_time": elapsed,
                        "status": "NO_CANDIDATES"
                    })
            else:
                try:
                    error_info = response.json()
                    error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                    print(f"ERROR {response.status_code} after {elapsed:.1f}s: {error_msg}")
                    results.append({
                        "video": video['desc'],
                        "length": video['length'],
                        "processing_time": elapsed,
                        "status": f"ERROR_{response.status_code}"
                    })
                except:
                    print(f"ERROR {response.status_code} after {elapsed:.1f}s")
                    results.append({
                        "video": video['desc'],
                        "length": video['length'],
                        "processing_time": elapsed,
                        "status": f"ERROR_{response.status_code}"
                    })
                    
        except requests.Timeout:
            elapsed = time.time() - start_time
            print(f"TIMEOUT after {elapsed:.1f}s")
            results.append({
                "video": video['desc'],
                "length": video['length'],
                "processing_time": elapsed,
                "status": "TIMEOUT"
            })
            
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"ERROR after {elapsed:.1f}s: {e}")
            results.append({
                "video": video['desc'],
                "length": video['length'],
                "processing_time": elapsed,
                "status": "ERROR"
            })
    
    return results

if __name__ == "__main__":
    print("Testing video analysis with different video lengths")
    print("Goal: Find the relationship between video length and processing time")
    
    results = test_different_video_lengths()
    
    print(f"\n{'='*60}")
    print("PROCESSING TIME ANALYSIS")
    print(f"{'='*60}")
    
    for result in results:
        status_icon = "✅" if result['status'] == "SUCCESS" else "❌"
        print(f"{status_icon} {result['video']} ({result['length']}): {result['processing_time']:.1f}s - {result['status']}")
    
    # Analyze patterns
    successful = [r for r in results if r['status'] == "SUCCESS"]
    if successful:
        print(f"\nSuccessful videos:")
        for r in successful:
            print(f"  - {r['length']} video: {r['processing_time']:.1f}s processing")
        
        # Find threshold
        max_successful_time = max([float(r['processing_time']) for r in successful])
        print(f"\nRecommended timeout: {max_successful_time + 30:.0f}s (successful max + 30s buffer)")
    else:
        print("\nNo videos completed successfully within timeout periods")