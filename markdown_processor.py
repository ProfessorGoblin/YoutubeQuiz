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
    # Remove any object references or memory addresses
    content = re.sub(r'<.*?object at 0x[0-9a-fA-F]+>', '', content)
    
    # Fix multiple consecutive dashes that might break formatting
    content = re.sub(r'-{4,}', '---', content)
    
    # Ensure proper spacing around headers
    content = re.sub(r'(^|\n)(#{1,6})\s*([^\n]+)', r'\1\2 \3\n', content, flags=re.MULTILINE)
    
    # Fix bullet points formatting
    content = re.sub(r'^(\s*)-\s*(\*\*[^*]+\*\*)', r'\1- \2', content, flags=re.MULTILINE)
    
    # Ensure proper line breaks
    content = content.replace('\n\n\n', '\n\n')
    
    return content.strip()