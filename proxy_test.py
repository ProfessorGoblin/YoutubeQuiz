#!/usr/bin/env python3
"""
Standalone proxy test script to isolate the authentication issue
"""
import os
import sys
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.proxies import WebshareProxyConfig

def test_proxy_authentication():
    """Test proxy authentication with detailed error reporting"""
    
    # Get credentials from environment
    proxy_username = os.environ.get('WEBSHARE_PROXY_USERNAME')
    proxy_password = os.environ.get('WEBSHARE_PROXY_PASSWORD')
    
    print(f"Username: {proxy_username}")
    print(f"Password: {'***set***' if proxy_password else 'NOT_SET'}")
    print(f"Password length: {len(proxy_password) if proxy_password else 0}")
    
    if not proxy_username or not proxy_password:
        print("❌ Missing proxy credentials")
        return False
    
    # Test 1: Create proxy config (dictionary format)
    try:
        # Try different WebShare proxy endpoints
        proxy_endpoints = [
            f"http://{proxy_username}:{proxy_password}@proxy.webshare.io:80",
            f"http://{proxy_username}:{proxy_password}@p.webshare.io:80", 
            f"http://{proxy_username}:{proxy_password}@proxy.webshare.io:8080"
        ]
        
        for i, proxy_url in enumerate(proxy_endpoints):
            print(f"Testing endpoint {i+1}: {proxy_url.split('@')[0]}@***")
            proxy_config = {
                'http': proxy_url,
                'https': proxy_url
            }
            
            try:
                transcript = YouTubeTranscriptApi.get_transcript(
                    "dQw4w9WgXcQ",
                    proxies=proxy_config
                )
                print(f"✅ SUCCESS with endpoint {i+1}")
                print(f"Transcript length: {len(transcript)} entries")
                return True
            except Exception as endpoint_error:
                print(f"❌ Failed with endpoint {i+1}: {type(endpoint_error).__name__}")
                if "resolve" in str(endpoint_error).lower():
                    print(f"   DNS resolution failed for this endpoint")
                elif "403" in str(endpoint_error) or "auth" in str(endpoint_error).lower():
                    print(f"   Authentication failed - check credentials")
                else:
                    print(f"   Other error: {str(endpoint_error)[:100]}...")
        
        print("❌ All proxy endpoints failed")
        return False
        
    except Exception as e:
        print(f"❌ Proxy config creation failed: {e}")
        print(f"Error type: {type(e).__name__}")
        return False

if __name__ == "__main__":
    print("=== Proxy Authentication Test ===")
    success = test_proxy_authentication()
    sys.exit(0 if success else 1)