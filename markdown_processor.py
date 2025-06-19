import markdown
import re

def process_markdown_content(raw_content):
    """Convert markdown content to properly formatted HTML"""
    if not raw_content:
        return ""
    
    # Initialize markdown processor with extensions
    md = markdown.Markdown(extensions=[
        'markdown.extensions.extra',
        'markdown.extensions.codehilite',
        'markdown.extensions.toc',
        'markdown.extensions.nl2br'
    ])
    
    # Clean up the content first
    cleaned_content = clean_markdown_content(raw_content)
    
    # Convert markdown to HTML
    html_content = md.convert(cleaned_content)
    
    return html_content

def clean_markdown_content(content: str) -> str:
    """Clean and format markdown content for better rendering"""
    if not content:
        return ""
    
    # Remove any object references or memory addresses
    content = re.sub(r'<.*?object at 0x[0-9a-fA-F]+>', '', content)
    
    # Fix markdown headers - ensure proper spacing
    content = re.sub(r'###\s*📘\s*Learning Content', '# Learning Content', content)
    content = re.sub(r'###\s*🎯\s*LEARNING OBJECTIVES', '## Learning Objectives', content)
    content = re.sub(r'###\s*📌\s*QUICK SUMMARY', '## Quick Summary', content)
    content = re.sub(r'###\s*🧠\s*CORE CONCEPTS', '## Core Concepts', content)
    content = re.sub(r'###\s*💡\s*KEY INSIGHTS', '## Key Insights', content)
    content = re.sub(r'###\s*🧠\s*CHECK YOUR UNDERSTANDING', '## Check Your Understanding', content)
    content = re.sub(r'###\s*🛠️\s*APPLY & REFLECT', '## Apply & Reflect', content)
    content = re.sub(r'###\s*🔗\s*FURTHER LEARNING', '## Further Learning', content)
    
    # Remove standalone asterisks that appear as bullet points
    content = re.sub(r'^\s*\*\s+', '• ', content, flags=re.MULTILINE)
    content = re.sub(r'(\n\s*)\*\s+', r'\1• ', content)
    
    # Remove asterisks at the beginning of lines that create unwanted emphasis
    content = re.sub(r'^\s*\*\s*([A-Z][^:]*:)', r'**\1**', content, flags=re.MULTILINE)
    content = re.sub(r'^\s*\*\s*([^*\n]+)$', r'• \1', content, flags=re.MULTILINE)
    
    # Clean up bullet points with asterisks
    content = re.sub(r'-\s*\*\s*([^*]+)', r'- \1', content)
    content = re.sub(r'•\s*\*\s*([^*]+)', r'• \1', content)
    
    # Fix bold formatting by removing unnecessary asterisks
    content = re.sub(r'\*\s*\*\*([^*]+)\*\*', r'**\1**', content)
    content = re.sub(r'\*\*\*([^*]+)\*\*\*', r'**\1**', content)
    
    # Remove asterisks that appear before section titles
    content = re.sub(r'^\s*\*\s*([A-Z][^:]*:)\s*$', r'**\1**', content, flags=re.MULTILINE)
    
    # Clean up excessive hashtags and dashes
    content = re.sub(r'#{4,}', '###', content)
    content = re.sub(r'-{4,}', '\n---\n', content)
    
    # Fix bullet points
    content = re.sub(r'-\s*\*\*([^*]+)\*\*', r'- **\1**', content)
    content = re.sub(r'^\s*-\s*\*\*', '- **', content, flags=re.MULTILINE)
    
    # Ensure proper line breaks around headers
    content = re.sub(r'(^|\n)(#{1,6})\s*([^\n]+)', r'\n\n\2 \3\n', content, flags=re.MULTILINE)
    
    # Clean up excessive line breaks but preserve structure
    content = re.sub(r'\n{4,}', '\n\n', content)
    content = re.sub(r'^\n+', '', content)  # Remove leading newlines
    
    # Fix numbered lists
    content = re.sub(r'^\s*(\d+)\.\s*\*\*([^*]+)\*\*', r'\1. **\2**', content, flags=re.MULTILINE)
    
    # Remove trailing whitespace from lines
    content = re.sub(r'[ \t]+$', '', content, flags=re.MULTILINE)
    
    # Final cleanup of empty lines
    content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
    
    # Final asterisk cleanup - remove any remaining standalone asterisks
    content = re.sub(r'^\s*\*\s*$', '', content, flags=re.MULTILINE)
    content = re.sub(r'\n\s*\*\s*\n', '\n\n', content)
    
    return content.strip()