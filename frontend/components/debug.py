import streamlit as st
import json
import re
from utils.helpers import display_source_content
from utils.performance import display_performance_stats, clear_performance_data
from components.knowledge_graph import display_knowledge_graph_tab
from components.knowledge_graph.management import display_kg_management_tab
from components.styles import KG_MANAGEMENT_CSS

def display_source_content_tab(tabs):
    """Display source content tab content"""
    with tabs[2]:
        if st.session_state.source_content:
            st.markdown('<div class="source-content-container">', unsafe_allow_html=True)
            display_source_content(st.session_state.source_content)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            # Display different message for deep_research_agent
            if st.session_state.agent_type == "deep_research_agent":
                st.info("Deep Research Agent does not provide source content viewing functionality. Please check the execution trace tab to understand the detailed reasoning process.")
            else:
                st.info("Click the 'View Source Content' button in the AI answer to view source text")

def display_execution_trace_tab(tabs):
    """Display execution trace tab content"""
    with tabs[0]:
        # Display DeepResearchAgent execution trace
        if st.session_state.agent_type == "deep_research_agent":
            # Create a title, use black color
            st.markdown("""
            <div style="padding:10px 0px; margin:15px 0; border-bottom:1px solid #eee;">
                <h2 style="margin:0; color:#333333;">Deep Research Execution Process</h2>
            </div>
            """, unsafe_allow_html=True)

            # Add display of currently used tool type
            tool_type = "Enhanced (DeeperResearch)" if st.session_state.get("use_deeper_tool", True) else "Standard (DeepResearch)"
            st.markdown(f"""
            <div style="background-color:#f0f7ff; padding:8px 15px; border-radius:5px; margin-bottom:15px; border-left:4px solid #4285F4;">
                <span style="font-weight:500;">Current Tool:</span>{tool_type}
            </div>
            """, unsafe_allow_html=True)
            
            # If enhanced version, display enhanced features area
            if st.session_state.get("use_deeper_tool", True):
                with st.expander("Enhanced Features Details", expanded=False):
                    st.markdown("""
                    #### Community Awareness Enhancement
                    Intelligently identifies related knowledge communities, automatically extracts valuable background knowledge and related information.
                    
                    #### Knowledge Graph Enhancement
                    Real-time construction of query-related knowledge graphs, providing structured reasoning and relationship discovery.
                    
                    #### Evidence Chain Tracking
                    Records complete reasoning paths and evidence sources, providing explainable conclusion processes.
                    """)

            # First try to get execution logs
            execution_logs = []
            
            # First check session_state.execution_logs
            if hasattr(st.session_state, 'execution_logs') and st.session_state.execution_logs:
                execution_logs = st.session_state.execution_logs
            
            # If not, try to get from execution_log
            elif hasattr(st.session_state, 'execution_log') and st.session_state.execution_log:
                for entry in st.session_state.execution_log:
                    if entry.get("node") == "deep_research" and entry.get("output"):
                        output = entry.get("output")
                        if isinstance(output, str):
                            # Split into lines
                            execution_logs = output.strip().split('\n')
            
            # If raw_thinking exists in deep research messages, can also extract execution logs from it
            if not execution_logs and len(st.session_state.messages) > 0:
                for msg in reversed(st.session_state.messages):  # Check from latest message
                    if msg.get("role") == "assistant" and "raw_thinking" in msg:
                        thinking_text = msg["raw_thinking"]
                        # Extract log lines
                        if "[Deep Research]" in thinking_text or "[KB Retrieval]" in thinking_text:
                            execution_logs = thinking_text.strip().split('\n')
                            break
            
            # Ensure we at least checked possible responses in session state
            if not execution_logs and 'raw_thinking' in st.session_state:
                thinking_text = st.session_state.raw_thinking
                if thinking_text and ("[Deep Research]" in thinking_text or "[KB Retrieval]" in thinking_text):
                    execution_logs = thinking_text.strip().split('\n')
            
            # If enhanced version, extract community and graph information (if available)
            if st.session_state.get("use_deeper_tool", True) and "reasoning_chain" in st.session_state:
                reasoning_chain = st.session_state.reasoning_chain
                
                # Display community analysis and knowledge graph statistics
                if reasoning_chain:
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("#### Community Analysis")
                        steps = reasoning_chain.get("steps", [])
                        community_step = next((s for s in steps if "knowledge_community_analysis" in s.get("search_query", "")), None)
                        
                        if community_step:
                            st.success(f"✓ Related community identified")
                            evidence = community_step.get("evidence", [])
                            
                            for ev in evidence:
                                if ev.get("source_type") == "community_knowledge":
                                    with st.expander(f"Community Knowledge {ev.get('evidence_id', '')}"):
                                        st.write(ev.get("content", ""))
                        else:
                            st.info("Community analysis not executed")
                    
                    with col2:
                        st.markdown("#### Knowledge Graph")
                        # Check if knowledge graph data exists
                        if "knowledge_graph" in st.session_state:
                            kg = st.session_state.knowledge_graph
                            st.metric("Entity Count", kg.get("entity_count", 0))
                            st.metric("Relation Count", kg.get("relation_count", 0))
                            
                            # Display core entities
                            central_entities = kg.get("central_entities", [])
                            if central_entities:
                                st.write("**Core Entities:**")
                                for entity in central_entities[:5]:
                                    entity_id = entity.get("id", "")
                                    entity_type = entity.get("type", "Unknown")
                                    st.markdown(f"- **{entity_id}** ({entity_type})")
                        else:
                            st.info("No knowledge graph data available")
            
            # If still not found, display prompt message
            if not execution_logs:
                st.info("Waiting for execution logs. Please send a new query to generate execution trace. If you see this message but have already sent a query, please try again.")
            else:
                # Directly use log line list for formatted display
                display_formatted_logs(execution_logs)
        else:
            # Other execution trace display logic
            if st.session_state.execution_log:
                for entry in st.session_state.execution_log:
                    with st.expander(f"Node: {entry['node']}", expanded=False):
                        st.markdown("**Input:**")
                        st.code(json.dumps(entry["input"], ensure_ascii=False, indent=2), language="json")
                        st.markdown("**Output:**")
                        st.code(json.dumps(entry["output"], ensure_ascii=False, indent=2), language="json")
            else:
                st.info("Execution trace will be displayed here after sending a query.")

def display_formatted_logs(log_lines):
    """Format and display log lines"""
    if not log_lines:
        st.warning("No execution logs")
        return
        
    # Check if contains [Deep Research] markers
    has_deep_research_markers = any("[Deep Research]" in line for line in log_lines)
    has_kb_search_markers = any("[KB Retrieval]" in line for line in log_lines)
    
    if has_deep_research_markers or has_kb_search_markers:
        # Directly enhance display of deep research logs
        current_round = None
        in_search_results = False
        
        # Collapsible round container
        current_iteration = None
        current_iteration_content = []
        iterations = []
        current_round = None

        for line in log_lines:
            # Detect new iteration round
            if "[Deep Research] Starting round" in line and "iteration" in line:
                # If there's already content, save previous round
                if current_iteration_content:
                    iterations.append({
                        "round": current_round,
                        "content": current_iteration_content
                    })
                
                # Extract round number
                round_match = re.search(r'Starting round (\d+)', line)
                if round_match:
                    current_round = int(round_match.group(1))
                    current_iteration_content = [line]
            # Even if current round is empty, add this line to current content
            elif current_round is not None:
                if current_iteration_content is not None:
                    current_iteration_content.append(line)
            
            # Detect query execution      
            elif "[Deep Research] Executing query:" in line:
                if current_iteration_content is not None:
                    current_iteration_content.append(line)
            
            # Detect KB retrieval start
            elif "[KB Retrieval] Starting search:" in line:
                in_search_results = True
                if current_iteration_content is not None:
                    current_iteration_content.append(line)
            
            # Detect KB retrieval results
            elif "[KB Retrieval]" in line:
                if current_iteration_content is not None:
                    current_iteration_content.append(line)
            
            # Detect useful information found
            elif "[Deep Research] Found useful information:" in line:
                if current_iteration_content is not None:
                    current_iteration_content.append(line)
            
            # Detect iteration end
            elif "[Deep Research] No new query generated and information exists, ending iteration" in line:
                if current_iteration_content is not None:
                    current_iteration_content.append(line)
            
            # Other lines
            elif current_iteration_content is not None:
                current_iteration_content.append(line)
        
        # Add last round
        if current_iteration_content:
            iterations.append({
                "round": current_round,
                "content": current_iteration_content
            })
        
        # If iteration rounds are identified
        if iterations:
            # Create a selector to choose which iteration round to view
            st.markdown("#### Select Iteration Round")
            
            # Filter out None rounds, and default to round 1
            valid_iterations = [it for it in iterations if it["round"] is not None]
            if not valid_iterations:
                st.warning("No valid iteration rounds found")
                return
                
            # Create selection items, ensure round is integer
            iteration_options = {f"Round {it['round']} Iteration": it for it in valid_iterations}
            
            # If includes round 1, select it by default
            default_key = next((k for k in iteration_options.keys() if "1" in k), list(iteration_options.keys())[0])
            
            selected_round_key = st.selectbox(
                "Select Iteration Round", 
                list(iteration_options.keys()),
                index=list(iteration_options.keys()).index(default_key)
            )
            
            # Get selected iteration
            iteration = iteration_options[selected_round_key]
            
            # Display selected iteration content
            st.markdown("""
            <div style="padding:10px 0; margin:10px 0; border-bottom:1px solid #eee;">
                <h4 style="margin:0;">Iteration Details</h4>
            </div>
            """, unsafe_allow_html=True)
            
            # Categorize and process different types of log lines
            queries = []
            kb_searches = []
            kb_results = []
            useful_info = None
            other_lines = []
            
            for line in iteration.get("content", []):
                if "[Deep Research] Executing query:" in line:
                    query = re.sub(r'\[Deep Research\] Executing query:', '', line).strip()
                    queries.append(query)
                elif "[KB Retrieval] Starting search:" in line:
                    search = re.sub(r'\[KB Retrieval\] Starting search:', '', line).strip()
                    kb_searches.append(search)
                elif "[KB Retrieval] Result:" in line:
                    result = line
                    kb_results.append(result)
                elif "[Deep Research] Found useful information:" in line:
                    useful_info = re.sub(r'\[Deep Research\] Found useful information:', '', line).strip()
                else:
                    other_lines.append(line)
            
            # Display queries
            if queries:
                st.markdown("##### Executed Queries")
                for query in queries:
                    st.markdown(f"""
                    <div style="background-color:#f5f5f5; padding:8px; border-left:4px solid #4CAF50; margin:8px 0; border-radius:3px;">
                        {query}
                    </div>
                    """, unsafe_allow_html=True)
            
            # Display useful information
            if useful_info:
                st.markdown("##### Found Useful Information")
                st.markdown(f"""
                <div style="background-color:#E8F5E9; padding:10px; border-left:4px solid #4CAF50; margin:10px 0; border-radius:4px;">
                    {useful_info}
                </div>
                """, unsafe_allow_html=True)
            
            # Display knowledge base retrieval
            if kb_searches or kb_results:
                st.markdown("##### Knowledge Base Retrieval")
                col1, col2 = st.columns(2)
                
                with col1:
                    if kb_searches:
                        st.markdown("**Search Content**")
                        for search in kb_searches:
                            st.markdown(f"""
                            <div style="background-color:#FFF8E1; padding:8px; border-left:4px solid #FFA000; margin:8px 0; border-radius:3px;">
                                {search}
                            </div>
                            """, unsafe_allow_html=True)
                
                with col2:
                    if kb_results:
                        st.markdown("**Retrieval Results**")
                        st.code("\n".join(kb_results), language="text")
            
            # Display other log lines (using beautified display area)
            if other_lines:
                with st.expander("Detailed Logs", expanded=False):
                    # Create a beautified container
                    st.markdown("""
                    <div style="background-color:#f8f9fa; padding:10px; border-radius:5px; margin:10px 0; font-family:monospace;">
                    """, unsafe_allow_html=True)
                    
                    # Display each line with different colors
                    for line in other_lines:
                        if "[KB Retrieval]" in line:
                            st.markdown(f'<div style="padding:2px 0; color:#f57c00;">{line}</div>', unsafe_allow_html=True)
                        elif "[Deep Research]" in line:
                            st.markdown(f'<div style="padding:2px 0; color:#1976d2;">{line}</div>', unsafe_allow_html=True)
                        elif "[Dual Path Search]" in line:
                            st.markdown(f'<div style="padding:2px 0; color:#7b1fa2;">{line}</div>', unsafe_allow_html=True)
                        else:
                            st.markdown(f'<div style="padding:2px 0; color:#666;">{line}</div>', unsafe_allow_html=True)
                    
                    st.markdown("</div>", unsafe_allow_html=True)
        else:
            # No iteration rounds identified, display directly by type
            deep_research_logs = [line for line in log_lines if "[Deep Research]" in line]
            kb_search_logs = [line for line in log_lines if "[KB Retrieval]" in line]
            other_logs = [line for line in log_lines if "[Deep Research]" not in line and "[KB Retrieval]" not in line]
            
            # Use tabs instead of nested expanders
            log_tabs = st.tabs(["Deep Research Logs", "Knowledge Base Retrieval Logs", "Other Logs"])
            
            with log_tabs[0]:
                for line in deep_research_logs:
                    if "Found useful information" in line:
                        useful_info = re.sub(r'\[Deep Research\] Found useful information:', '', line).strip()
                        st.markdown(f"""
                        <div style="background-color:#E8F5E9; padding:10px; border-left:4px solid #4CAF50; margin:10px 0; border-radius:4px;">
                            <span style="color:#4CAF50; font-weight:bold;">Found useful information:</span><br>{useful_info}
                        </div>
                        """, unsafe_allow_html=True)
                    elif "Executing query" in line:
                        query = re.sub(r'\[Deep Research\] Executing query:', '', line).strip()
                        st.markdown(f"""
                        <div style="background-color:#f5f5f5; padding:8px; border-left:4px solid #4CAF50; margin:8px 0; border-radius:3px;">
                            <span style="color:#4CAF50; font-weight:bold;">Executing query:</span> {query}
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"<span style='color:#1976d2;'>{line}</span>", unsafe_allow_html=True)
            
            with log_tabs[1]:
                for line in kb_search_logs:
                    if "Starting search" in line:
                        search = re.sub(r'\[KB Retrieval\] Starting search:', '', line).strip()
                        st.markdown(f"""
                        <div style="background-color:#FFF8E1; padding:8px; border-left:4px solid #FFA000; margin:8px 0; border-radius:3px;">
                            <span style="color:#FFA000; font-weight:bold;">Starting search:</span> {search}
                        </div>
                        """, unsafe_allow_html=True)
                    elif "Result" in line:
                        st.markdown(f"<span style='color:#f57c00; font-weight:bold;'>{line}</span>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<span style='color:#f57c00;'>{line}</span>", unsafe_allow_html=True)
            
            with log_tabs[2]:
                if other_logs:
                    # Beautify display of other logs
                    st.markdown("""
                    <div style="background-color:#f8f9fa; padding:10px; border-radius:5px; font-family:monospace;">
                    """, unsafe_allow_html=True)
                    
                    for line in other_logs:
                        if "[Dual Path Search]" in line:
                            st.markdown(f'<div style="padding:2px 0; color:#7b1fa2;">{line}</div>', unsafe_allow_html=True)
                        else:
                            st.markdown(f'<div style="padding:2px 0; color:#666;">{line}</div>', unsafe_allow_html=True)
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                else:
                    st.info("No other logs")
    else:
        # No special markers, use simple format display
        st.code("\n".join(log_lines), language="text")

def add_performance_tab(tabs):
    """Add performance monitoring tab"""
    with tabs[4]:  # Fifth tab
        st.markdown('<div class="debug-header">Performance Statistics</div>', unsafe_allow_html=True)
        display_performance_stats()
        
        # Add button to clear performance data
        if st.button("Clear Performance Data"):
            clear_performance_data()
            st.rerun()

def display_debug_panel():
    """Display debug panel"""
    st.subheader("🔍 Debug Information")
    
    # Create tabs for different types of debug information
    tabs = st.tabs(["Execution Trace", "Knowledge Graph", "Source Content", "Knowledge Graph Management", "Performance Monitoring"])
    
    # Execution trace tab
    display_execution_trace_tab(tabs)
    
    # Knowledge graph tab
    display_knowledge_graph_tab(tabs)
    
    # Source content tab
    display_source_content_tab(tabs)
    
    # Knowledge graph management tab - lazy load, don't auto-trigger API requests
    if st.session_state.current_tab == "Knowledge Graph Management":
        display_kg_management_tab(tabs)
    else:
        with tabs[3]:
            if st.button("Load Knowledge Graph Management Panel", key="load_kg_management"):
                st.session_state.current_tab = "Knowledge Graph Management"
                st.rerun()
            else:
                st.info("Click the button above to load the knowledge graph management panel")
    
    # Performance monitoring tab
    add_performance_tab(tabs)
    
    # Control tab switching directly via JS script
    tab_index = 0  # Default display execution trace tab
    
    if st.session_state.current_tab == "Execution Trace":
        tab_index = 0
    elif st.session_state.current_tab == "Knowledge Graph":
        tab_index = 1
    elif st.session_state.current_tab == "Source Content":
        tab_index = 2
    elif st.session_state.current_tab == "Knowledge Graph Management":
        tab_index = 3
    elif st.session_state.current_tab == "Performance Monitoring":
        tab_index = 4
    
    # 知识图谱管理CSS样式
    kg_management_css = KG_MANAGEMENT_CSS
    st.markdown(kg_management_css, unsafe_allow_html=True)

    # 使用自定义JS自动切换到指定标签页
    tab_js = f"""
    <script>
        // 等待DOM加载完成
        document.addEventListener('DOMContentLoaded', function() {{
            setTimeout(function() {{
                // 查找所有标签按钮
                const tabs = document.querySelectorAll('[data-baseweb="tab"]');
                if (tabs.length > {tab_index}) {{
                    // 模拟点击目标标签
                    tabs[{tab_index}].click();
                }}
            }}, 100);
        }});
    </script>
    """
    
    # 只有当需要切换标签时才注入JS
    if "current_tab" in st.session_state:
        st.markdown(tab_js, unsafe_allow_html=True)