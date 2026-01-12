import re
from typing import List
import streamlit as st

def extract_source_ids(answer: str) -> List[str]:
    """Extract referenced source IDs from answer"""
    source_ids = []
    
    # Extract Chunks IDs
    chunks_pattern = r"Chunks':\s*\[([^\]]*)\]"
    matches = re.findall(chunks_pattern, answer)
    
    if matches:
        for match in matches:
            # Handle IDs with quotes
            quoted_ids = re.findall(r"'([^']*)'", match)
            if quoted_ids:
                source_ids.extend(quoted_ids)
            else:
                # Handle IDs without quotes
                ids = [id.strip() for id in match.split(',') if id.strip()]
                source_ids.extend(ids)
    
    # Deduplicate
    return list(set(source_ids))

def display_source_content(content: str):
    """Better display of source content"""
    st.markdown("""
    <style>
    .source-content {
        white-space: pre-wrap;
        overflow-x: auto;
        font-family: monospace;
        line-height: 1.6;
        background-color: #f5f5f5;
        border-radius: 5px;
        padding: 15px;
        max-height: 600px;
        overflow-y: auto;
        border: 1px solid #e1e4e8;
        color: #24292e;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Convert newlines to HTML line breaks to ensure correct formatting
    formatted_content = content.replace("\n", "<br>")
    st.markdown(f'<div class="source-content">{formatted_content}</div>', unsafe_allow_html=True)


def process_thinking_content(content: str, show_thinking: bool = False):
    """
    Process content with thinking process
    
    Args:
        content: Original content
        show_thinking: Whether to display thinking process
        
    Returns:
        dict: Contains processed content information
    """
    if not isinstance(content, str):
        return {"processed": content, "has_thinking": False}
        
    # Check if there's thinking process
    if "<think>" in content and "</think>" in content:
        # Use regex to extract thinking process
        think_match = re.search(r'<think>(.*?)</think>', content, re.DOTALL)
        if think_match:
            thinking_process = think_match.group(1).strip()
            # Remove thinking process part, keep only answer
            answer_only = content.replace(f"<think>{thinking_process}</think>", "").strip()
            
            # Format thinking process as Markdown quote format
            thinking_lines = thinking_process.split('\n')
            quoted_thinking = '\n'.join([f"> {line}" for line in thinking_lines])
            
            return {
                "processed": answer_only,
                "has_thinking": True,
                "thinking": quoted_thinking,
                "original": content
            }
    
    # If no thinking process or extraction failed, return original content
    return {"processed": content, "has_thinking": False}