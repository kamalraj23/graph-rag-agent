import streamlit as st
import uuid
import re
import json
import traceback
from utils.api import send_message, send_feedback, get_source_content, get_knowledge_graph_from_message, get_source_file_info_batch, clear_chat, send_message_stream
from utils.helpers import extract_source_ids

def reset_processing_lock():
    """Reset processing lock state"""
    st.session_state.processing_lock = False

def display_chat_interface():
    """Display main chat interface"""
    st.title("GraphRAG Chat System")
    
    # Ensure lock variable exists and set initial value if it doesn't
    if "processing_lock" not in st.session_state:
        st.session_state.processing_lock = False
    
    # Settings bar
    with st.container():
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            # Add reset lock functionality to selectbox on_change parameter
            previous_agent = st.session_state.agent_type
            agent_type = st.selectbox(
                "Select Agent Type",
                options=["graph_agent", "hybrid_agent", "naive_rag_agent", "deep_research_agent", "fusion_agent"],
                key="header_agent_type",
                help="Select different agents to experience different retrieval strategies",
                index=0 if st.session_state.agent_type == "graph_agent" 
                        else (1 if st.session_state.agent_type == "hybrid_agent" 
                             else (2 if st.session_state.agent_type == "naive_rag_agent"
                                  else (3 if st.session_state.agent_type == "deep_research_agent"
                                       else 4))),
                on_change=reset_processing_lock
            )
            
            # Check if agent type was switched
            if previous_agent != agent_type:
                # Reset lock when switching agent type
                st.session_state.processing_lock = False
                
            st.session_state.agent_type = agent_type
            
            # Add thinking process toggle - only shown when deep_research_agent is selected
            if agent_type == "deep_research_agent":
                show_thinking = st.checkbox("Show Reasoning Process", 
                          value=st.session_state.get("show_thinking", False),
                          key="header_show_thinking",
                          help="Display AI's thinking process",
                          on_change=reset_processing_lock)
                st.session_state.show_thinking = show_thinking

                use_deeper = st.checkbox("Use Enhanced Research Tool", 
                                        value=st.session_state.get("use_deeper_tool", True),
                                        key="header_use_deeper",
                                        help="Enable community awareness and knowledge graph enhancement",
                                        on_change=reset_processing_lock)
                st.session_state.use_deeper_tool = use_deeper
    
        with col2:
            # Add streaming response option - only shown when debug mode is not enabled
            if not st.session_state.debug_mode:
                use_stream = st.checkbox("Use Streaming Response", 
                                        value=st.session_state.get("use_stream", True),
                                        key="header_use_stream",
                                        help="Enable streaming response to display results in real-time",
                                        on_change=reset_processing_lock)
                st.session_state.use_stream = use_stream
            else:
                # Automatically disable streaming response in debug mode
                st.session_state.use_stream = False
                st.info("Streaming response disabled in debug mode")
            
        with col3:
            # Modify clear chat button, add reset lock functionality
            st.button("🗑️ Clear Chat", key="header_clear_chat", on_click=clear_chat_with_lock_reset)
    
    # Separator line
    st.markdown("---")
    
    # If there is a request currently being processed, show warning
    if st.session_state.processing_lock:
        st.warning("Please wait for the current operation to complete...")
        # Add button to force reset lock
        if st.button("Force Reset Processing State", key="force_reset_lock"):
            st.session_state.processing_lock = False
            st.rerun()
    
    # Chat area
    chat_container = st.container()
    with chat_container:
        # Display existing messages
        for i, msg in enumerate(st.session_state.messages):
            with st.chat_message(msg["role"]):
                # Get content to display
                content = msg["content"]
                
                # Handle deep_research_agent thinking process
                if msg["role"] == "assistant":
                    # Determine if thinking process should be displayed
                    show_thinking = (st.session_state.agent_type == "deep_research_agent" and 
                                    st.session_state.get("show_thinking", False))
                    
                    # Prioritize raw_thinking field
                    if "raw_thinking" in msg and show_thinking:
                        # Extract thinking process
                        thinking_process = msg["raw_thinking"]
                        answer_content = msg.get("processed_content", content)
                        
                        # Format thinking process using quote format
                        thinking_lines = thinking_process.split('\n')
                        quoted_thinking = '\n'.join([f"> {line}" for line in thinking_lines])
                        
                        # Display thinking process
                        st.markdown(quoted_thinking)
                        
                        # Add two blank lines for spacing
                        st.markdown("\n\n")
                        
                        # Display answer
                        st.markdown(answer_content)
                    # Check if there are <think> tags
                    elif "<think>" in content and "</think>" in content:
                        # Extract content from <think> tags
                        thinking_match = re.search(r'<think>(.*?)</think>', content, re.DOTALL)
                        
                        if thinking_match:
                            thinking_process = thinking_match.group(1)
                            # Remove thinking process, keep answer
                            answer_content = content.replace(f"<think>{thinking_process}</think>", "").strip()
                            
                            if show_thinking:
                                # Display thinking process (only when show_thinking is True)
                                # Format thinking process using quote format
                                thinking_lines = thinking_process.split('\n')
                                quoted_thinking = '\n'.join([f"> {line}" for line in thinking_lines])
                                
                                # Display thinking process
                                st.markdown(quoted_thinking)
                                
                                # Add two blank lines for spacing
                                st.markdown("\n\n")
                                
                                # Display answer
                                st.markdown(answer_content)
                            else:
                                # Only display answer part (don't show thinking process)
                                st.markdown(answer_content)
                        else:
                            # If extraction fails, display full content but remove possible <think> tags
                            cleaned_content = re.sub(r'<think>|</think>', '', content)
                            st.markdown(cleaned_content)
                    else:
                        # Normal answer, no thinking process
                        st.markdown(content)
                else:
                    # Normal message displayed directly
                    st.markdown(content)
                
                # Add feedback buttons and source content references for AI answers
                if msg["role"] == "assistant":
                    # Generate a unique message ID (if not already present)
                    if "message_id" not in msg:
                        msg["message_id"] = str(uuid.uuid4())
                        
                    # Find corresponding user question
                    user_query = ""
                    if i > 0 and st.session_state.messages[i-1]["role"] == "user":
                        user_query = st.session_state.messages[i-1]["content"]
                        
                    # Check if feedback has already been provided
                    feedback_key = f"{msg['message_id']}"
                    feedback_type_key = f"feedback_type_{feedback_key}"
                    
                    # Create a container for displaying feedback results
                    feedback_container = st.empty()
                    
                    if feedback_key not in st.session_state.feedback_given:
                        # Add feedback buttons
                        col1, col2, col3 = st.columns([0.1, 0.1, 0.8])
                        
                        with col1:
                            thumbs_up_key = f"thumbs_up_{msg['message_id']}_{i}"
                            if st.button("👍", key=thumbs_up_key):
                                # Check if there is a request being processed
                                if "feedback_in_progress" not in st.session_state:
                                    st.session_state.feedback_in_progress = False
                                
                                if st.session_state.feedback_in_progress:
                                    with feedback_container:
                                        st.warning("Please wait for the current operation to complete...")
                                else:
                                    st.session_state.feedback_in_progress = True
                                    try:
                                        with feedback_container:
                                            with st.spinner("Submitting feedback..."):
                                                response = send_feedback(
                                                    msg["message_id"], 
                                                    user_query, 
                                                    True, 
                                                    st.session_state.session_id,
                                                    st.session_state.agent_type
                                                )
                                        
                                        st.session_state.feedback_given.add(feedback_key)
                                        st.session_state[feedback_type_key] = "positive"
                                        
                                        # Display different messages based on response
                                        with feedback_container:
                                            if response and "action" in response:
                                                if "high quality" in response["action"].lower():
                                                    st.success("Thank you for your positive feedback! This answer has been marked as high quality.", icon="🙂")
                                                else:
                                                    st.success("Thank you for your feedback!", icon="👍")
                                            else:
                                                st.info("Your feedback has been received.", icon="ℹ️")
                                    except Exception as e:
                                        st.error(f"Error submitting feedback: {str(e)}")
                                    finally:                                           
                                        st.session_state.feedback_in_progress = False
                                    
                        with col2:
                            thumbs_down_key = f"thumbs_down_{msg['message_id']}_{i}"
                            if st.button("👎", key=thumbs_down_key):
                                # Check if there is a request being processed
                                if "feedback_in_progress" not in st.session_state:
                                    st.session_state.feedback_in_progress = False
                                
                                if st.session_state.feedback_in_progress:
                                    with feedback_container:
                                        st.warning("Please wait for the current operation to complete...")
                                else:
                                    st.session_state.feedback_in_progress = True
                                    try:
                                        with feedback_container:
                                            with st.spinner("Submitting feedback..."):
                                                response = send_feedback(
                                                    msg["message_id"], 
                                                    user_query, 
                                                    False, 
                                                    st.session_state.session_id,
                                                    st.session_state.agent_type
                                                )
                                        
                                        st.session_state.feedback_given.add(feedback_key)
                                        st.session_state[feedback_type_key] = "negative"
                                        
                                        # Display different messages based on response
                                        with feedback_container:
                                            if response and "action" in response:
                                                if "clear" in response["action"].lower():
                                                    st.error("Your feedback has been received. This answer will no longer be used.", icon="🔄")
                                                else:
                                                    st.error("Your feedback has been received. We will improve.", icon="👎")
                                            else:
                                                st.info("Your feedback has been received.", icon="ℹ️")
                                    except Exception as e:
                                        st.error(f"Error submitting feedback: {str(e)}")
                                    finally:
                                        st.session_state.feedback_in_progress = False
                    else:
                        # Display feedback type that has been provided
                        feedback_type = st.session_state.get(feedback_type_key, None)
                        with feedback_container:
                            if feedback_type == "positive":
                                st.success("You have given positive feedback to this answer!", icon="👍")
                            elif feedback_type == "negative":
                                st.error("You have provided improvement suggestions for this answer.", icon="👎")
                            else:
                                st.info("Your feedback has been received.", icon="ℹ️")
                
                    # If it's an AI answer with source content references, show view source content button
                    if st.session_state.debug_mode and st.session_state.agent_type != "deep_research_agent":
                        source_ids = extract_source_ids(msg["content"])
                        if source_ids:
                            with st.expander("View Referenced Source Text", expanded=False):
                                # Get all source file information
                                source_infos = get_source_file_info_batch(source_ids)
                                
                                for s_idx, source_id in enumerate(source_ids):
                                    # Use cached information
                                    display_name = source_infos.get(source_id, {}).get("file_name", f"Source Text {source_id}")
                                    source_btn_key = f"src_{source_id}_{i}_{s_idx}"
                                    
                                    if st.button(f"Load {display_name}", key=source_btn_key):
                                        with st.spinner(f"Loading source text {display_name}..."):
                                            source_data = get_source_content(source_id)
                                            if source_data and "content" in source_data:
                                                st.session_state.source_content = source_data["content"]
                                                st.session_state.current_tab = "Source Content"
                                                st.rerun()
                        
                        # If it's the last AI message, add automatic graph extraction button - deep_research_agent disables this feature
                        if st.session_state.agent_type != "deep_research_agent":
                            extract_kg_key = f"extract_kg_{i}"
                            if st.button("Extract Knowledge Graph", key=extract_kg_key):
                                with st.spinner("Extracting knowledge graph data..."):
                                    # Get corresponding user query
                                    user_query = ""
                                    if i > 0 and st.session_state.messages[i-1]["role"] == "user":
                                        user_query = st.session_state.messages[i-1]["content"]
                                        
                                    # Use user query to filter knowledge graph
                                    kg_data = get_knowledge_graph_from_message(msg["content"], user_query)
                                    if kg_data and len(kg_data.get("nodes", [])) > 0:
                                        # Ensure current message has correct kg_data
                                        st.session_state.messages[i]["kg_data"] = kg_data
                                        # Update current graph message index to current processing message index
                                        st.session_state.current_kg_message = i
                                        st.session_state.current_tab = "Knowledge Graph"  # Automatically switch to knowledge graph tab
                                        st.rerun()
        
        # Process new messages
        if prompt := st.chat_input("Please enter your question...", key="chat_input"):
            # Check if there is a request being processed
            if "processing_lock" not in st.session_state:
                st.session_state.processing_lock = False
                
            if st.session_state.processing_lock:
                st.warning("Please wait for the current operation to complete...")
                return
                
            st.session_state.processing_lock = True
            
            with st.chat_message("user"):
                st.write(prompt)
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            with st.chat_message("assistant"):
                try:
                    # Initialize placeholder for streaming response
                    message_placeholder = st.empty()
                    full_response = ""
                    thinking_content = ""
                    
                    # Check if streaming response is enabled (when debug mode is disabled)
                    use_stream = st.session_state.get("use_stream", True) and not st.session_state.debug_mode
                    
                    if use_stream:
                        # Define token handler
                        def handle_token(token, is_thinking=False):
                            nonlocal full_response, thinking_content
                            try:
                                # Check if token is a JSON string
                                if isinstance(token, str) and token.startswith("{") and token.endswith("}"):
                                    try:
                                        import json
                                        # Try to parse JSON
                                        json_data = json.loads(token)
                                        if "content" in json_data:
                                            token = json_data["content"]
                                        elif "status" in json_data:
                                            # Skip status messages
                                            return
                                    except json.JSONDecodeError as json_error:
                                        # Not valid JSON, keep as is
                                        print(f"JSON parsing error: {str(json_error)}")
                                        pass
                                
                                if is_thinking:
                                    # Add to thinking content
                                    thinking_content += token
                                    # Format thinking content as quoted text
                                    thinking_lines = thinking_content.split('\n')
                                    quoted_thinking = '\n'.join([f"> {line}" for line in thinking_lines])
                                    # Display in placeholder
                                    message_placeholder.markdown(quoted_thinking)
                                else:
                                    # Add to full response
                                    full_response += token
                                    # Display in placeholder, add cursor to simulate typing effect
                                    message_placeholder.markdown(full_response + "▌")
                            except Exception as e:
                                print(f"Error processing token: {str(e)}")
                        
                        # Use streaming API
                        with st.spinner("Thinking..."):
                            try:
                                raw_thinking = send_message_stream(prompt, handle_token)
                                # Check if there is a response
                                if not full_response or full_response.startswith("{") and full_response.endswith("}"):
                                    print("Streaming response format incorrect, using non-streaming API")
                                    response = send_message(prompt)
                                    if response:
                                        full_response = response.get("answer", "")
                                        message_placeholder.markdown(full_response)
                            except Exception as e:
                                print(f"Streaming API failed: {str(e)}")
                                response = send_message(prompt)
                                if response:
                                    full_response = response.get("answer", "")
                                    message_placeholder.markdown(full_response)
                        
                        # Final update, remove cursor
                        message_placeholder.markdown(full_response)
                        
                        # Create message object
                        message_obj = {
                            "role": "assistant",
                            "content": full_response,
                            "message_id": str(uuid.uuid4())
                        }
                        
                        # If there is thinking content, add to message
                        if thinking_content:
                            message_obj["raw_thinking"] = thinking_content
                            message_obj["processed_content"] = full_response
                    else:
                        # Use non-streaming API
                        with st.spinner("Thinking..."):
                            response = send_message(prompt)
                        
                        if response:
                            answer = response.get("answer", "Sorry, I cannot process your request.")
                            
                            # Display content in placeholder
                            message_placeholder.markdown(answer)
                            
                            # Create message object
                            message_obj = {
                                "role": "assistant", 
                                "content": answer,
                                "message_id": str(uuid.uuid4())
                            }
                            
                            # If there is thinking content, add to message
                            if "raw_thinking" in response:
                                message_obj["raw_thinking"] = response["raw_thinking"]
                                message_obj["processed_content"] = answer
                                
                            # Add execution trace to message object
                            if "execution_log" in response and st.session_state.debug_mode:
                                st.session_state.execution_log = response["execution_log"]
                        else:
                            # Handle case where response is empty
                            error_message = "Sorry, the server did not return a valid response."
                            message_placeholder.markdown(error_message)
                            message_obj = {
                                "role": "assistant", 
                                "content": error_message,
                                "message_id": str(uuid.uuid4())
                            }
                    
                    # Add to session state
                    st.session_state.messages.append(message_obj)
                        
                    # Extract knowledge graph data from answer, deep_research_agent disables this feature
                    if st.session_state.debug_mode and st.session_state.agent_type != "deep_research_agent":
                        with st.spinner("Extracting knowledge graph data..."):
                            # Get current new message index, i.e., last message
                            current_msg_index = len(st.session_state.messages) - 1
                            
                            # Prioritize kg_data returned by backend
                            kg_data = response.get("kg_data") if not use_stream else None
                            
                            # If backend didn't return kg_data, try to extract from answer and pass user query
                            if not kg_data or len(kg_data.get("nodes", [])) == 0:
                                answer_content = message_obj["content"]
                                kg_data = get_knowledge_graph_from_message(answer_content, prompt)
                            
                            if kg_data and len(kg_data.get("nodes", [])) > 0:
                                # Update kg_data for this message
                                st.session_state.messages[current_msg_index]["kg_data"] = kg_data
                                
                                # Update current processing graph message index to latest message index
                                st.session_state.current_kg_message = current_msg_index
                                
                                # Automatically switch to knowledge graph tab
                                st.session_state.current_tab = "Knowledge Graph"
                                st.rerun()
                            else:
                                if st.session_state.agent_type != "deep_research_agent":
                                    st.warning("Unable to extract knowledge graph data")
                except Exception as e:
                    st.error(f"Error processing message: {str(e)}")
                    traceback.print_exc()
                finally:
                    # Ensure lock is released after request processing completes
                    st.session_state.processing_lock = False
                    
            st.rerun()

def clear_chat_with_lock_reset():
    """Clear chat and reset processing lock"""
    # Reset processing lock
    st.session_state.processing_lock = False
    # Call original clear function
    clear_chat()