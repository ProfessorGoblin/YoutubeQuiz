#!/usr/bin/env python3
import os
import requests
import time

def test_file_data_variations():
    """Test different file_data formats to see what's causing timeouts"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    model = "gemini-2.0-flash-lite"
    
    # Test different formats
    test_cases = [
        {
            "name": "Standard file_data with file_uri",
            "request": {
                "contents": [{
                    "parts": [
                        {
                            "file_data": {
                                "file_uri": youtube_url
                            }
                        },
                        {
                            "text": "What is this?"
                        }
                    ]
                }]
            }
        },
        {
            "name": "file_data with mime_type specified",
            "request": {
                "contents": [{
                    "parts": [
                        {
                            "file_data": {
                                "file_uri": youtube_url,
                                "mime_type": "video/mp4"
                            }
                        },
                        {
                            "text": "What is this?"
                        }
                    ]
                }]
            }
        },
        {
            "name": "Direct text with YouTube URL",
            "request": {
                "contents": [{
                    "parts": [{
                        "text": f"Analyze this YouTube video: {youtube_url}. What is the main topic?"
                    }]
                }]
            }
        }
    ]
    
    for test_case in test_cases:
        print(f"\n=== {test_case['name']} ===")
        
        try:
            start_time = time.time()
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=test_case['request'],
                headers={"Content-Type": "application/json"},
                timeout=10  # Short timeout to see immediate response
            )
            
            elapsed = time.time() - start_time
            print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"SUCCESS: {text[:100]}...")
                    return test_case['name']
                else:
                    print(f"No candidates: {result}")
            else:
                error_info = response.json() if response.text else {}
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"ERROR {response.status_code}: {error_msg}")
                
        except requests.Timeout:
            print("Timeout after 10 seconds - likely processing video")
        except Exception as e:
            print(f"Error: {e}")
    
    return None

if __name__ == "__main__":
    working_format = test_file_data_variations()
    if working_format:
        print(f"\nWorking format: {working_format}")
    else:
        print("\nAll formats either timeout or fail")