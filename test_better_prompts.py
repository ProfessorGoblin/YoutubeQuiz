#!/usr/bin/env python3
import os
import requests
import time

def test_video_prompts():
    """Test different prompts optimized for video analysis rather than transcription"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    model = "gemini-2.0-flash-lite"
    
    # Test different prompts that focus on analysis rather than transcription
    test_prompts = [
        {
            "name": "Video Analysis Prompt",
            "text": "Analyze this video and provide: 1) Main topic, 2) Key points discussed, 3) Target audience. Be concise."
        },
        {
            "name": "Educational Content Prompt", 
            "text": "What educational concepts are taught in this video? List 3-5 main learning points."
        },
        {
            "name": "Summary Prompt",
            "text": "Summarize the key information from this video in 2-3 sentences."
        },
        {
            "name": "Quiz Generation Prompt",
            "text": "Based on this video content, what are 2 important questions someone should be able to answer after watching?"
        }
    ]
    
    for prompt_test in test_prompts:
        print(f"\n{'='*50}")
        print(f"Testing: {prompt_test['name']}")
        print(f"Prompt: {prompt_test['text']}")
        print(f"{'='*50}")
        
        request_body = {
            "contents": [{
                "parts": [
                    {
                        "file_data": {
                            "file_uri": youtube_url
                        }
                    },
                    {
                        "text": prompt_test['text']
                    }
                ]
            }]
        }
        
        start_time = time.time()
        
        try:
            print(f"Starting request at {time.strftime('%H:%M:%S')}")
            
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=60  # 1 minute timeout
            )
            
            elapsed = time.time() - start_time
            print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"✅ SUCCESS!")
                    print(f"Response: {text}")
                    print(f"Processing time: {elapsed:.1f}s")
                    return prompt_test['name'], elapsed, text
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
        
        print(f"Finished at {time.strftime('%H:%M:%S')}")
    
    return None, 0, ""

def test_very_simple_prompt():
    """Test with the simplest possible prompt"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    model = "gemini-2.0-flash-lite"
    
    print(f"\n{'='*50}")
    print("Testing VERY SIMPLE prompt")
    print(f"{'='*50}")
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": "What is this about?"
                }
            ]
        }]
    }
    
    start_time = time.time()
    
    try:
        print("Making simple request...")
        
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=30  # Very short timeout
        )
        
        elapsed = time.time() - start_time
        print(f"Simple prompt response after {elapsed:.1f}s: Status {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"✅ SIMPLE PROMPT WORKS!")
                print(f"Response: {text}")
                print(f"Processing time: {elapsed:.1f}s")
                return True
                
    except requests.Timeout:
        print("Even simple prompt times out")
    except Exception as e:
        print(f"Simple prompt error: {e}")
    
    return False

if __name__ == "__main__":
    print("Testing different prompts to see if transcript request is the issue")
    
    # Test various analysis prompts
    working_prompt, time_taken, response = test_video_prompts()
    
    if working_prompt:
        print(f"\n🎉 SUCCESS! Working prompt: {working_prompt}")
        print(f"Processing time: {time_taken:.1f}s")
        print(f"Response: {response[:200]}...")
    else:
        print("\n❌ No analysis prompts worked within 60 seconds")
        
        # Try very simple prompt
        print("\nTrying very simple prompt...")
        simple_works = test_very_simple_prompt()
        
        if simple_works:
            print("Simple prompt works - issue is prompt complexity")
        else:
            print("Even simple prompts timeout - issue is video processing time")