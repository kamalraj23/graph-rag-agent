import streamlit as st

from utils.state import init_session_state
from components.styles import custom_css
from components.chat import display_chat_interface
from components.sidebar import display_sidebar
from components.debug import display_debug_panel
from utils.performance import init_performance_monitoring

def main():
    """Main application entry function"""
    # Page configuration
    st.set_page_config(
        page_title="GraphRAG Chat Interface",
        page_icon="🤖",
        layout="wide"
    )
    
    # Initialize session state
    init_session_state()
    
    # Initialize performance monitoring
    init_performance_monitoring()
    
    # Add custom CSS
    custom_css()
    
    # Display sidebar
    display_sidebar()
    
    # Main area layout
    if st.session_state.debug_mode:
        # Layout in debug mode (chat on left, debug info on right)
        col1, col2 = st.columns([5, 4])
        
        with col1:
            display_chat_interface()
            
        with col2:
            display_debug_panel()
    else:
        # Layout in non-debug mode (chat interface only)
        display_chat_interface()

if __name__ == "__main__":
    import shutup
    shutup.please()
    main()