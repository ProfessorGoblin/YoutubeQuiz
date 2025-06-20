#!/usr/bin/env python3
"""
Populate demo video cache with quiz content for all difficulty levels
"""

import sys
import os
sys.path.append('.')

from demo_video_cache import DemoVideoCache
from quiz_generator import QuizGenerator

def populate_quiz_cache():
    """Generate and cache quiz content for all difficulty levels"""
    print("Populating Demo Video Quiz Cache")
    print("=" * 40)
    
    cache = DemoVideoCache()
    demo_url = "https://www.youtube.com/watch?v=LP5OCa20Zpg"
    
    # Initialize quiz generator
    try:
        quiz_gen = QuizGenerator()
        print("✓ Quiz generator initialized")
    except Exception as e:
        print(f"✗ Failed to initialize quiz generator: {e}")
        return
    
    difficulties = ['easy', 'medium', 'hard', 'advanced']
    
    for difficulty in difficulties:
        print(f"\nGenerating {difficulty.upper()} quiz...")
        
        # Check if already cached
        existing_quiz = cache.get_cached_quiz(difficulty)
        if existing_quiz:
            print(f"  ✓ Already cached ({len(existing_quiz)} questions)")
            continue
        
        try:
            # Generate quiz questions
            questions = quiz_gen.generate_enhanced_direct(demo_url, difficulty)
            
            if questions:
                # Cache the questions
                cache.cache_quiz(difficulty, questions)
                print(f"  ✓ Generated and cached {len(questions)} questions")
            else:
                print(f"  ✗ Failed to generate questions")
                
        except Exception as e:
            print(f"  ✗ Error generating {difficulty} quiz: {e}")
    
    print("\n" + "=" * 40)
    print("Cache population complete!")
    
    # Show final status
    status = cache.get_cache_status()
    print("\nFinal Cache Status:")
    for content_type, exists in status.items():
        print(f"  {content_type}: {'✓' if exists else '✗'}")

if __name__ == "__main__":
    populate_quiz_cache()