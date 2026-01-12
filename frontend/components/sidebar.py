import streamlit as st
from utils.api import clear_chat
from frontend_config.settings import examples

def display_sidebar():
    """Display application sidebar"""
    with st.sidebar:
        st.title("📚 GraphRAG")
        st.markdown("---")
        
        # Agent selection section
        st.header("Agent Selection")
        agent_type = st.radio(
            "Select Retrieval Strategy:",
            ["graph_agent", "hybrid_agent", "naive_rag_agent", "deep_research_agent", "fusion_agent"],
            index=0 if st.session_state.agent_type == "graph_agent" 
                    else (1 if st.session_state.agent_type == "hybrid_agent" 
                         else (2 if st.session_state.agent_type == "naive_rag_agent" 
                              else (3 if st.session_state.agent_type == "deep_research_agent"
                                   else 4))),
            help="graph_agent: Uses local and global search of knowledge graph; hybrid_agent: Uses hybrid search; naive_rag_agent: Uses naive RAG; deep_research_agent: Private domain deep research; fusion_agent: Fusion graph agent",
            key="sidebar_agent_type"
        )
        # Update global agent_type
        st.session_state.agent_type = agent_type

        # Thinking process options - only shown when deep_research_agent is selected
        if agent_type == "deep_research_agent":
            # Thinking process options
            show_thinking = st.checkbox("Show Reasoning Process", 
                                    value=st.session_state.get("show_thinking", False), 
                                    key="sidebar_show_thinking",
                                    help="Display AI's thinking process")
            # Update global show_thinking
            st.session_state.show_thinking = show_thinking
            
            # Add enhanced tool selection
            use_deeper = st.checkbox("Use Enhanced Research Tool", 
                                value=st.session_state.get("use_deeper_tool", True), 
                                key="sidebar_use_deeper",
                                help="Enable community awareness and knowledge graph enhancement")
            # Update global use_deeper_tool
            st.session_state.use_deeper_tool = use_deeper
            
            # Add tool description
            if use_deeper:
                st.info("Enhanced Research Tool: Integrates community awareness and knowledge graph enhancement for deeper multi-level reasoning")
            else:
                st.info("Standard Research Tool: Implements basic multi-round reasoning and search")
                
        elif "show_thinking" in st.session_state:
            # If switching to other agent types, reset show_thinking to False
            st.session_state.show_thinking = False
        
        st.markdown("---")
        
        # System settings section - combine debug mode and response settings
        st.header("System Settings")
        
        # Debug option
        debug_mode = st.checkbox("Enable Debug Mode", 
                               value=st.session_state.debug_mode, 
                               key="sidebar_debug_mode",
                               help="Display execution trace, knowledge graph, and source content")
        
        # When debug mode is toggled, handle streaming response state
        previous_debug_mode = st.session_state.debug_mode
        if debug_mode != previous_debug_mode:
            if debug_mode:
                # When enabling debug mode, disable streaming response
                st.session_state.use_stream = False
        
        # Update global debug_mode
        st.session_state.debug_mode = debug_mode
        
        # Add streaming response option (only shown when debug mode is not enabled)
        if not debug_mode:
            use_stream = st.checkbox("Use Streaming Response", 
                                   value=st.session_state.get("use_stream", True), 
                                   key="sidebar_use_stream",
                                   help="Enable streaming response to display results in real-time")
            # Update global use_stream
            st.session_state.use_stream = use_stream
        else:
            # Show hint in debug mode
            st.info("Streaming response disabled in debug mode")
        
        st.markdown("---")
        
        # Example questions section
        st.header("Example Questions")
        example_questions = examples
        
        for question in example_questions:
            st.markdown(f"""
            <div style="background-color: #f7f7f7; padding: 8px; 
                 border-radius: 4px; margin: 5px 0; font-size: 14px; cursor: pointer;">
                {question}
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Project information
        st.markdown("""
        ### About
        This GraphRAG demo is based on a knowledge graph built from local documents and can answer questions using different agent strategies.
        
        **Debug Mode** can view:
        - Execution trace
        - Knowledge graph visualization
        - Original text content
        - Performance monitoring
        """)
        
        # Reset button
        if st.button("🗑️ Clear Chat History", key="clear_chat"):
            clear_chat()