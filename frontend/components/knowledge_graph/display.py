import streamlit as st
from utils.api import get_knowledge_graph, get_kg_reasoning
from .visualization import visualize_knowledge_graph
import re

def display_knowledge_graph_tab(tabs):
    """Display knowledge graph tab content - lazy loading"""
    with tabs[1]:
        st.markdown('<div class="kg-controls">', unsafe_allow_html=True)

        # Check current agent type
        if st.session_state.agent_type == "naive_rag_agent":
            st.info("Naive RAG uses traditional vector search and does not have knowledge graph visualization.")
            return
        elif st.session_state.agent_type == "deep_research_agent":
            st.info("Deep Research Agent focuses on deep reasoning processes and does not have knowledge graph visualization. Please check the execution trace tab to understand the detailed reasoning process.")
            return
        elif st.session_state.agent_type == "fusion_agent":
            st.info("Fusion Agent uses multiple knowledge graph technologies for fusion analysis. Viewing the graph can help understand entity relationships and community structures.")
        
        # Add tabs to separate graph display and reasoning Q&A
        kg_tabs = st.tabs(["Graph Display", "Reasoning Q&A"])
        
        with kg_tabs[0]:
            # Original graph display code
            kg_display_mode = st.radio(
                "Display Mode:",
                ["Answer-Related Graph", "Global Knowledge Graph"],
                key="kg_display_mode",
                horizontal=True
            )
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Use session state to track whether graph needs to be loaded
            # Only load if first time accessing tab or display mode changed
            should_load_kg = False
            
            # Check if first time switching to this tab or display mode changed
            if "current_tab" in st.session_state and st.session_state.current_tab == "Knowledge Graph":
                if "last_kg_mode" not in st.session_state or st.session_state.last_kg_mode != kg_display_mode:
                    should_load_kg = True
                    st.session_state.last_kg_mode = kg_display_mode
            
            # Display corresponding graph
            if kg_display_mode == "Answer-Related Graph":
                # Original answer-related graph code
                if "current_kg_message" in st.session_state and st.session_state.current_kg_message is not None:
                    msg_idx = st.session_state.current_kg_message
                    
                    # Safely check if index is valid and kg_data exists
                    if (0 <= msg_idx < len(st.session_state.messages) and 
                        "kg_data" in st.session_state.messages[msg_idx] and 
                        st.session_state.messages[msg_idx]["kg_data"] is not None and
                        len(st.session_state.messages[msg_idx]["kg_data"].get("nodes", [])) > 0):
                        
                        # Get first 20 characters of related answer message content for display
                        msg_preview = st.session_state.messages[msg_idx]["content"][:20] + "..."
                        st.success(f"Displaying knowledge graph related to answer: '{msg_preview}'")
                        
                        # Display graph
                        visualize_knowledge_graph(st.session_state.messages[msg_idx]["kg_data"])
                    else:
                        st.info("No knowledge graph data found related to current answer")
                        # If no related graph data, show prompt
                        st.warning("Attempting to load global knowledge graph...")
                        with st.spinner("Loading global knowledge graph..."):
                            kg_data = get_knowledge_graph(limit=100)
                            if kg_data and len(kg_data.get("nodes", [])) > 0:
                                visualize_knowledge_graph(kg_data)
                else:
                    st.info("Send a query in debug mode to get related knowledge graph")
            else:
                # Global knowledge graph
                with st.spinner("Loading global knowledge graph..."):
                    kg_data = get_knowledge_graph(limit=100)
                    if kg_data and len(kg_data.get("nodes", [])) > 0:
                        visualize_knowledge_graph(kg_data)
                    else:
                        st.warning("Failed to load global knowledge graph data")
            
        with kg_tabs[1]:
            # Add knowledge graph reasoning Q&A interface
            st.markdown("## Knowledge Graph Reasoning Q&A")
            st.markdown("Explore relationships and paths between entities, discover deep associations from the knowledge graph.")
            
            # Select reasoning type
            reasoning_type = st.selectbox(
                "Select Reasoning Type",
                options=[
                    "shortest_path", 
                    "one_two_hop", 
                    "common_neighbors",
                    "all_paths",
                    "entity_cycles",
                    "entity_influence",
                    "entity_community"
                ],
                format_func=lambda x: {
                    "shortest_path": "Shortest Path Query",
                    "one_two_hop": "One-to-Two Hop Relationship Path",
                    "common_neighbors": "Common Neighbors Query",
                    "all_paths": "Relationship Path Query",
                    "entity_cycles": "Entity Cycle Detection",
                    "entity_influence": "Influence Analysis",
                    "entity_community": "Community Detection"
                }.get(x, x),
                key="kg_reasoning_type"
            )
            
            # Display description
            if reasoning_type == "shortest_path":
                st.info("Query the shortest connection path between two entities to understand how they are related.")
            elif reasoning_type == "one_two_hop":
                st.info("Find direct relationships between two entities or indirect relationships through one intermediate node.")
            elif reasoning_type == "common_neighbors":
                st.info("Discover other entities associated with both entities (common neighbors).")
            elif reasoning_type == "all_paths":
                st.info("Explore all possible paths between two entities to understand multiple ways they are associated.")
            elif reasoning_type == "entity_cycles":
                st.info("Detect entity cycles to discover circular dependencies or recursive relationships.")
            elif reasoning_type == "entity_influence":
                st.info("Analyze the influence scope of an entity, find all entities directly and indirectly associated with it.")
            elif reasoning_type == "entity_community":
                st.info("Discover the community or cluster an entity belongs to, analyze the entity's position in the larger knowledge network.")
                # Add community detection algorithm selection
                algorithm = st.selectbox(
                    "Community Detection Algorithm",
                    options=["leiden", "sllpa"],
                    format_func=lambda x: {
                        "leiden": "Leiden Algorithm",
                        "sllpa": "SLLPA Algorithm"
                    }.get(x, x),
                    key="community_algorithm"
                )
                
                # Algorithm description
                if algorithm == "leiden":
                    st.markdown("""
                    **Leiden Algorithm** is an optimized community detection method, similar to the Louvain algorithm, but better at avoiding isolated communities.
                    Suitable for larger-scale graphs, higher quality but more computationally intensive.
                    """)
                else:
                    st.markdown("""
                    **SLLPA** (Speaker-Listener Label Propagation Algorithm) is a label propagation algorithm
                    that can quickly detect overlapping communities, suitable for small to medium-scale graphs with faster speed.
                    """)
            
            # Display different input forms based on reasoning type
            if reasoning_type in ["shortest_path", "one_two_hop", "common_neighbors", "all_paths"]:
                # Reasoning types requiring two entities
                col1, col2 = st.columns(2)
                
                with col1:
                    entity_a = st.text_input("Entity A", key="kg_entity_a", 
                                            help="Enter the name of the first entity")
                
                with col2:
                    entity_b = st.text_input("Entity B", key="kg_entity_b", 
                                            help="Enter the name of the second entity")
                
                # For path-type queries, add max depth option
                if reasoning_type in ["shortest_path", "all_paths"]:
                    max_depth = st.slider("Max Depth/Hops", 1, 5, 3, key="kg_max_depth",
                                        help="Limit the maximum search depth")
                else:
                    max_depth = 1  # Default value
                
                # Reasoning button
                if st.button("Execute Reasoning", key="kg_reasoning_button", 
                            help="Click to execute knowledge graph reasoning"):
                    if not entity_a or not entity_b:
                        st.error("Please enter two entity names")
                    else:
                        with st.spinner("Executing knowledge graph reasoning..."):
                            # Display processing information
                            process_info = st.empty()
                            process_info.info(f"Processing: {reasoning_type} query (may take a few seconds...)")
                            
                            try:
                                # Call API to get reasoning result
                                result = get_kg_reasoning(
                                    reasoning_type=reasoning_type,
                                    entity_a=entity_a,
                                    entity_b=entity_b,
                                    max_depth=max_depth
                                )
                                
                                # Clear processing information
                                process_info.empty()
                                
                                # Check for errors
                                if "error" in result and result["error"]:
                                    st.error(f"Reasoning failed: {result['error']}")
                                    return
                                
                                if len(result.get("nodes", [])) == 0:
                                    st.warning("No related reasoning results found")
                                    return
                                    
                                # Display result information
                                display_reasoning_result(reasoning_type, result, entity_a, entity_b)
                                
                                # Display visualized graph
                                visualize_knowledge_graph(result)
                            except Exception as e:
                                process_info.empty()
                                st.error(f"Error processing request: {str(e)}")
                                import traceback
                                st.error(traceback.format_exc())
            else:
                # Reasoning types requiring only one entity (entity_cycles, entity_influence, entity_community)
                entity_id = st.text_input("Entity Name", key="kg_entity_single", 
                                        help="Enter the entity name")
                
                # Set max depth
                max_depth = st.slider("Max Depth", 1, 4, 2, key="kg_max_depth_single",
                                    help="Limit the maximum search depth")
                
                # Get community detection algorithm
                algorithm = st.session_state.get("community_algorithm", "leiden") if reasoning_type == "entity_community" else None
                
                # Reasoning button
                if st.button("Execute Reasoning", key="kg_reasoning_button_single", 
                           help="Click to execute knowledge graph reasoning"):
                    if not entity_id:
                        st.error("Please enter entity name")
                    else:
                        with st.spinner("Executing knowledge graph reasoning..."):
                            # Display processing information
                            process_info = st.empty()
                            process_info.info(f"Processing: {reasoning_type} query (may take a few seconds...)")
                            
                            try:
                                # Call API to get reasoning result
                                result = get_kg_reasoning(
                                    reasoning_type=reasoning_type,
                                    entity_a=entity_id,
                                    max_depth=max_depth,
                                    algorithm=algorithm
                                )
                                
                                # Clear processing information
                                process_info.empty()
                                
                                # Check for errors
                                if "error" in result and result["error"]:
                                    st.error(f"Reasoning failed: {result['error']}")
                                    return
                                
                                if len(result.get("nodes", [])) == 0:
                                    st.warning("No related reasoning results found")
                                    return
                                
                                # Display result
                                display_reasoning_result(reasoning_type, result, entity_id)
                                
                                # Display visualized graph
                                visualize_knowledge_graph(result)
                            except Exception as e:
                                process_info.empty()
                                st.error(f"Error processing request: {str(e)}")
                                import traceback
                                st.error(traceback.format_exc())
            
            # Add usage instructions
            with st.expander("📖 Reasoning Q&A Usage Guide", expanded=False):
                st.markdown("""
                ### Knowledge Graph Reasoning Function Usage Guide
                
                This function allows you to explore relationships and structures between entities in the knowledge graph. The following are descriptions of various reasoning types:
                
                #### 1. Shortest Path Query
                Find the shortest connection path between two entities to help you understand how they are related.
                - **Input**: Names of Entity A and Entity B
                - **Parameters**: Maximum hops (limit search depth)
                - **Output**: Shortest path visualization and path length
                
                #### 2. One-to-Two Hop Relationship Path
                Find direct relationships between two entities or indirect relationships through one intermediate node.
                - **Input**: Names of Entity A and Entity B
                - **Output**: List and visualization of all one-hop or two-hop paths
                
                #### 3. Common Neighbors Query
                Discover other entities associated with both entities (common neighbors).
                - **Input**: Names of Entity A and Entity B
                - **Output**: Common neighbors list and visualization network
                
                #### 4. Relationship Path Query
                Explore all possible paths between two entities, not limited to shortest paths.
                - **Input**: Names of Entity A and Entity B
                - **Parameters**: Maximum depth (limit search depth)
                - **Output**: All discovered paths and visualization
                
                #### 5. Entity Cycle Detection
                Detect cycles of an entity, i.e., paths that start from the entity, go through a series of relationships, and return to the entity.
                - **Input**: Entity name
                - **Parameters**: Maximum cycle length
                - **Output**: Cycle list and visualization
                
                #### 6. Influence Analysis
                Analyze the influence scope of an entity, find all entities directly and indirectly associated with it.
                - **Input**: Entity name
                - **Parameters**: Maximum depth
                - **Output**: Influence statistics and visualization network
                
                #### 7. Community Detection
                Discover the community or cluster an entity belongs to, analyze the entity's position in the larger knowledge network.
                - **Input**: Entity name
                - **Parameters**: Maximum depth (define community scope) and algorithm selection
                - **Output**: Community statistics and visualization
                - **Algorithms**: 
                  - Leiden Algorithm - Higher accuracy, suitable for complex graphs
                  - SLLPA Algorithm - Faster speed, suitable for small to medium graphs
                
                ### Usage Tips
                
                - For large knowledge graphs, it's recommended to limit smaller search depths first, then increase as needed
                - In the visualized graph, you can double-click nodes to focus, right-click nodes to see more options
                - Click on blank space to reset graph view
                - Use the control panel in the upper right corner for graph navigation
                """)
            
            # Add legend
            with st.expander("🎨 Graph Visualization Legend", expanded=False):
                st.markdown("""
                ### Graph Node Color Description
                
                - **Blue**: Source entity/Query entity
                - **Red**: Target entity
                - **Green**: Intermediate nodes/Common neighbors
                - **Purple**: Community 1 members
                - **Cyan**: Community 2 members
                - **Yellow**: Other community members
                
                ### Graph Interaction Guide
                
                - **Double-click node**: Focus to display the node and its directly connected nodes
                - **Right-click node**: Open context menu with more operations
                - **Click blank space**: Reset view to show all nodes
                - **Drag node**: Manually adjust layout
                - **Scroll wheel zoom**: Zoom in or out
                - **Upper right control panel**: Provides additional functions such as reset and go back
                """)

def display_reasoning_result(reasoning_type, result, entity_a=None, entity_b=None):
    """Display different result information based on reasoning type, using entity names instead of IDs"""
    if reasoning_type == "shortest_path":
        if "path_info" in result:
            # Use entity names to replace IDs in original path info
            path_info = result["path_info"]
            if entity_a and entity_b:
                path_info = path_info.replace(entity_a, f"'{entity_a}'")
                path_info = path_info.replace(entity_b, f"'{entity_b}'")
            st.success(f"{path_info} (Length: {result['path_length']})")
    
    elif reasoning_type == "one_two_hop":
        if "paths_info" in result:
            st.success(f"Found {result['path_count']} paths")
            if result["path_count"] > 0:
                with st.expander("View Detailed Paths", expanded=True):
                    for i, path in enumerate(result["paths_info"]):
                        # Replace IDs in path with more friendly display
                        formatted_path = format_path_with_names(path)
                        st.markdown(f"**Path {i+1}**: {formatted_path}")
    
    elif reasoning_type == "common_neighbors":
        if "common_neighbors" in result:
            st.success(f"Found {result['neighbor_count']} common neighbors")
            if result["neighbor_count"] > 0:
                # Format display of common neighbors, use more friendly name format
                neighbors = [format_entity_name(neighbor) for neighbor in result["common_neighbors"]]
                neighbors_str = ", ".join(neighbors)
                if len(neighbors_str) > 200:  # Truncate if too long
                    neighbors_str = neighbors_str[:200] + "..."
                st.write(f"Common Neighbors: {neighbors_str}")
                
                # Display full list in collapsible area
                if len(result["common_neighbors"]) > 5:
                    with st.expander("View All Common Neighbors", expanded=False):
                        for i, neighbor in enumerate(result["common_neighbors"]):
                            st.markdown(f"- {format_entity_name(neighbor)}")
    
    elif reasoning_type == "all_paths":
        if "paths_info" in result:
            st.success(f"Found {result['path_count']} paths")
            if result["path_count"] > 0:
                with st.expander("View Detailed Paths", expanded=True):
                    for i, path in enumerate(result["paths_info"]):
                        # Format path
                        formatted_path = format_path_with_names(path)
                        st.markdown(f"**Path {i+1}**: {formatted_path}")
    
    elif reasoning_type == "entity_cycles":
        if "cycles_info" in result:
            st.success(f"Found {result['cycle_count']} cycles")
            if result["cycle_count"] > 0:
                with st.expander("View Cycle Details", expanded=True):
                    for i, cycle in enumerate(result["cycles_info"]):
                        # Format cycle description
                        formatted_desc = format_path_with_names(cycle["description"])
                        st.markdown(f"**Cycle {i+1}** (Length: {cycle['length']}): {formatted_desc}")
    
    elif reasoning_type == "entity_influence":
        if "influence_stats" in result:
            stats = result["influence_stats"]
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Directly Connected Entities", stats["direct_connections"])
            with col2:
                st.metric("Total Connected Entities", stats["total_connections"])
            with col3:
                st.metric("Relationship Types", len(stats["connection_types"]))
            
            # Display relationship type distribution
            if stats["connection_types"]:
                st.subheader("Relationship Type Distribution")
                for rel_type in stats["connection_types"]:
                    st.markdown(f"- **{rel_type['type']}**: {rel_type['count']} times")
    
    elif reasoning_type == "entity_community":
        if "communities" in result:
            st.success(f"Detected {result['community_count']} communities")
            
            # Display entity's community, using entity name
            if "entity_community" in result:
                entity_name = entity_a if entity_a else "Current Entity"
                st.info(f"Entity '{entity_name}' belongs to community: {result['entity_community']}")
            
            # Display community details
            if result["communities"]:
                with st.expander("View Community Details", expanded=True):
                    for comm in result["communities"]:
                        contains = "✓" if comm["contains_center"] else "✗" 
                        st.markdown(f"**Community {comm['id']}** (Contains Center Entity: {contains})")
                        st.markdown(f"- Member Count: {comm['size']}")
                        st.markdown(f"- Connection Density: {comm['density']:.2f}")
                        
                        # Format sample members
                        if "sample_members" in comm and comm["sample_members"]:
                            sample_members = [format_entity_name(member) for member in comm["sample_members"]]
                            sample_str = ", ".join(sample_members)
                            if len(sample_str) > 100:  # Truncate if too long
                                sample_str = sample_str[:100] + "..."
                            st.markdown(f"- Sample Members: {sample_str}")
                        
                        st.markdown("---")
                        
        # If there's community summary info, display it
        if "community_info" in result and isinstance(result["community_info"], dict):
            info = result["community_info"]
            if "summary" in info and info["summary"]:
                with st.expander("Community Summary", expanded=True):
                    st.markdown(f"""
                    **Community ID**: {info.get('id', 'N/A')}
                    
                    **Entity Count**: {info.get('entity_count', 0)}
                    
                    **Relation Count**: {info.get('relation_count', 0)}
                    
                    **Summary**:
                    {info.get('summary', 'No summary')}
                    """)

def format_entity_name(entity_id):
    """Format entity ID as friendly display name"""
    if not entity_id:
        return "Unknown Entity"
    
    # If entity ID looks like a number, keep as is
    if isinstance(entity_id, (int, float)) or (isinstance(entity_id, str) and entity_id.isdigit()):
        return str(entity_id)
    
    # Otherwise, wrap entity name in quotes
    return f"'{entity_id}'"

def format_path_with_names(path):
    """Format entity IDs in path as friendly display names"""
    if not path:
        return ""
    
    # Replace entity IDs in path
    formatted = path
    
    # Identify and replace entity IDs in path
    entity_pattern = r'\b([a-zA-Z0-9_\u4e00-\u9fa5]+)\b'
    
    def replace_entity(match):
        entity = match.group(1)
        
        # Skip relationship names (usually in square brackets)
        if "-[" in match.string[max(0, match.start()-2):match.start()]:
            return entity
        
        # Skip relationship types
        if match.start() > 0 and match.string[match.start()-1:match.start()+len(entity)+1] == f"[{entity}]":
            return entity
        
        return format_entity_name(entity)
    
    # Apply replacement
    formatted = re.sub(entity_pattern, replace_entity, formatted)
    
    return formatted

def get_node_color(node_type, is_center=False):
    """Return color based on node type and whether it's a center node"""
    from frontend_config.settings import NODE_TYPE_COLORS, KG_COLOR_PALETTE
    
    # If it's a center node, directly return center node color
    if is_center:
        return NODE_TYPE_COLORS["Center"]
    
    # Check if there's a predefined color mapping
    if node_type in NODE_TYPE_COLORS:
        return NODE_TYPE_COLORS[node_type]
    
    # Handle community nodes
    if isinstance(node_type, str) and "Community" in node_type:
        try:
            # Extract community ID numeric part
            comm_id_str = node_type.replace("Community", "")
            # Ensure handling of empty string case
            if not comm_id_str:
                comm_id = 0
            else:
                comm_id = int(comm_id_str)
                
            # Use community ID modulo to get color index
            color_index = (comm_id - 1) % len(KG_COLOR_PALETTE) if comm_id > 0 else 0
            return KG_COLOR_PALETTE[color_index]
        except (ValueError, TypeError):
            # Conversion failed, use default color
            return "#757575"  # Gray
    
    # Other node types use default color
    return "#757575"  # Gray