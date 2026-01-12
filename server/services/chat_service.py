import time
import re
import traceback
from typing import Dict, List, AsyncGenerator
from fastapi import HTTPException
import json
import asyncio

from services.agent_service import agent_manager
from services.kg_service import extract_kg_from_message
from utils.concurrent import chat_manager, feedback_manager


async def process_chat(message: str, session_id: str, debug: bool = False, agent_type: str = "hybrid_agent", 
                       use_deeper_tool: bool = True, show_thinking: bool = False) -> Dict:
    """
    Process chat request
    
    Args:
        message: User message
        session_id: Session ID
        debug: Whether in debug mode
        agent_type: Agent type
        use_deeper_tool: Whether to use enhanced research tool (for deep_research_agent)
        show_thinking: Whether to show thinking process (for deep_research_agent)
        
    Returns:
        Dict: Chat response result
    """
    # Generate lock key
    lock_key = f"{session_id}_chat"
    
    # Try to acquire lock in non-blocking way
    lock_acquired = chat_manager.try_acquire_lock(lock_key)
    if not lock_acquired:
        # If lock cannot be acquired, another request is being processed
        raise HTTPException(
            status_code=429, 
            detail="Another request is currently being processed, please try again later"
        )
    
    try:
        # Update operation timestamp
        chat_manager.update_timestamp(lock_key)
        
        # Get specified agent
        try:
            selected_agent = agent_manager.get_agent(agent_type)
            if agent_type == "deep_research_agent":
                selected_agent.is_deeper_tool(use_deeper_tool)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        
        # First try fast path - skip full processing
        try:
            start_fast = time.time()
            fast_result = selected_agent.check_fast_cache(message, session_id)
            
            if fast_result:
                print(f"API fast path hit: {time.time() - start_fast:.4f}s")
                
                # In debug mode, need to provide additional information
                if debug:
                    # Provide mock execution log
                    mock_log = [{
                        "node": "fast_cache_hit", 
                        "timestamp": time.time(), 
                        "input": message, 
                        "output": "High quality cache hit, skipping full processing"
                    }]
                    
                    # Try to extract graph data, disabled for deep_research_agent
                    kg_data = {"nodes": [], "links": []}
                    if agent_type != "deep_research_agent":
                        try:
                            kg_data = extract_kg_from_message(fast_result)
                        except:
                            kg_data = {"nodes": [], "links": []}
                        
                    return {
                        "answer": fast_result,
                        "execution_log": mock_log,
                        "kg_data": kg_data
                    }
                else:
                    # Standard mode directly return answer
                    return {"answer": fast_result}
        except Exception as e:
            # Fast path failed, continue normal flow
            print(f"Fast path check failed: {e}")
        
        # Check if it's deep_research_agent and whether to show thinking process
        show_thinking = agent_type == "deep_research_agent"
        
        if debug:
            # In Debug mode use ask_with_trace or ask_with_thinking, and return knowledge graph data
            if agent_type == "deep_research_agent":
                # Use ask_with_thinking method to get result with thinking process
                result = selected_agent.ask_with_thinking(message, thread_id=session_id)
                
                # Get each component from result dictionary
                thinking_process = result.get("thinking_process", "")
                answer_content = result.get("answer", "")
                retrieved_info = result.get("retrieved_info", [])
                reference = result.get("reference", {})
                execution_logs = result.get("execution_logs", [])  # Get execution logs
                
                # Disable knowledge graph data for deep_research_agent
                kg_data = {"nodes": [], "links": []}
                
                # Extract iteration round information for frontend display
                iterations = extract_iterations(retrieved_info)
                
                # If failed to extract valid iterations from retrieved_info, try extracting from thinking_process
                if not iterations or len(iterations) == 0:
                    print("No iteration information extracted from retrieved_info, trying to extract from thinking_process")
                    thinking_iterations = extract_iterations_from_thinking(thinking_process)
                    if thinking_iterations and len(thinking_iterations) > 0:
                        print(f"Extracted {len(thinking_iterations)} rounds of iterations from thinking_process")
                        iterations = thinking_iterations
                
                # Build execution log
                execution_log = [{
                    "node": "deep_research", 
                    "input": message, 
                    "output": "\n".join(execution_logs) if execution_logs else "No execution logs"
                }]
                
                # Print log length information
                logs_count = len(execution_logs)
                print(f"Execution log count: {logs_count} entries")
                
                # Build complete response, including execution logs
                return {
                    "answer": answer_content,
                    "execution_log": execution_log,
                    "kg_data": kg_data,
                    "reference": reference,
                    "iterations": iterations,
                    "raw_thinking": thinking_process,
                    "execution_logs": execution_logs,
                }
            else:
                # Other agents use standard ask_with_trace
                result = selected_agent.ask_with_trace(
                    message, 
                    thread_id=session_id,
                )
                
                # Extract knowledge graph data from result
                kg_data = extract_kg_from_message(result["answer"])
                
                return {
                    "answer": result["answer"],
                    "execution_log": result["execution_log"],
                    "kg_data": kg_data,
                }
        else:
            # Standard mode
            if agent_type == "deep_research_agent" and show_thinking:
                # Use ask_with_thinking method to get result with thinking process
                result = selected_agent.ask_with_thinking(message, thread_id=session_id)
                
                # Get each component from result dictionary
                thinking_process = result.get("thinking_process", "")
                answer_content = result.get("answer", "")
                execution_logs = result.get("execution_logs", [])
                
                # Return thinking process, answer, and execution logs
                return {
                    "answer": answer_content,
                    "raw_thinking": thinking_process,
                    "execution_logs": execution_logs
                }
            else:
                # Normal mode, use standard ask method
                # Check if it's DeepResearchAgent type, only DeepResearchAgent supports show_thinking parameter
                if agent_type == "deep_research_agent":
                    answer = selected_agent.ask(
                        message, 
                        thread_id=session_id,
                        show_thinking=show_thinking # deep_research_agent supports this parameter
                    )
                else:
                    # Other agent types do not support show_thinking parameter
                    answer = selected_agent.ask(
                        message, 
                        thread_id=session_id
                    )
                return {"answer": answer}
    except Exception as e:
        print(f"Error processing chat request: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Release lock
        chat_manager.release_lock(lock_key)
        
        # Clean up expired locks
        chat_manager.cleanup_expired_locks()

async def process_chat_stream(
    message: str, 
    session_id: str, 
    debug: bool = False, 
    agent_type: str = "hybrid_agent",
    use_deeper_tool: bool = True, 
    show_thinking: bool = False
) -> AsyncGenerator[str, None]:
    """
    Process chat request, return streaming output
    
    Args:
        message: User message
        session_id: Session ID
        debug: Whether in debug mode
        agent_type: Agent type
        use_deeper_tool: Whether to use enhanced research tool
        show_thinking: Whether to show thinking process
        
    Yields:
        Streaming text chunks or status updates
    """
    # Generate lock key
    lock_key = f"{session_id}_chat"
    
    # Try to acquire lock in non-blocking way
    lock_acquired = chat_manager.try_acquire_lock(lock_key)
    if not lock_acquired:
        # Return error stream
        yield json.dumps({"status": "error", "message": "Another request is currently being processed, please try again later"})
        return
    
    try:
        # Update operation timestamp
        chat_manager.update_timestamp(lock_key)
        
        # Get specified agent
        try:
            selected_agent = agent_manager.get_agent(agent_type)
            if agent_type == "deep_research_agent":
                selected_agent.is_deeper_tool(use_deeper_tool)
        except ValueError as e:
            yield json.dumps({"status": "error", "message": str(e)})
            return
        
        # First try fast path cache
        try:
            start_fast = time.time()
            fast_result = selected_agent.check_fast_cache(message, session_id)
            
            if fast_result:
                print(f"API fast path hit: {time.time() - start_fast:.4f}s")
                # If in debug mode, generate mock execution log
                if debug:
                    mock_log = {
                        "node": "fast_cache_hit", 
                        "timestamp": time.time(), 
                        "input": message, 
                        "output": "High quality cache hit, skipping full processing"
                    }
                    yield {"execution_log": mock_log}
                
                yield json.dumps({"status": "token", "content": fast_result})
                yield json.dumps({"status": "done"})
                return
        except Exception as e:
            print(f"Fast path check failed: {e}")
        
        # Save execution trace (for debug mode)
        execution_log = []
        
        # For deep research agent use thinking stream
        if agent_type == "deep_research_agent" and show_thinking:
            # Get thinking process stream handling
            thinking_step = False
            thinking_content = ""
            
            async for chunk in selected_agent.ask_stream(message, thread_id=session_id):
                if isinstance(chunk, dict):
                    # Dictionary form contains status information
                    if "execution_log" in chunk and debug:
                        execution_log.append(chunk["execution_log"])
                        yield {"execution_log": chunk["execution_log"]}
                    else:
                        yield chunk
                elif "[Deep Research]" in chunk or "[KB Retrieval]" in chunk:
                    # This is a thinking step
                    thinking_step = True
                    thinking_content += chunk
                    yield json.dumps({"status": "thinking", "content": chunk})
                else:
                    # Normal content
                    if thinking_step:
                        thinking_step = False
                        yield json.dumps({"status": "answer_start"})
                    
                    yield json.dumps({"status": "token", "content": chunk})
            
            # Send completion message
            yield json.dumps({"status": "done", "thinking_content": thinking_content})
            
            return
        
        # For other agent types, use standard streaming processing
        if agent_type in ["hybrid_agent", "graph_agent", "naive_rag_agent"]:
            # Collect execution trace for debug mode
            if debug:
                # First get execution trace
                trace_result = await asyncio.to_thread(
                    selected_agent.ask_with_trace,
                    message,
                    thread_id=session_id
                )
                
                # Send execution trace
                if "execution_log" in trace_result:
                    for log_entry in trace_result["execution_log"]:
                        yield {"execution_log": log_entry}
                        execution_log.append(log_entry)
                
                # Send answer, simulate streaming output
                answer = trace_result["answer"]
                chunk_size = 10  # Characters per chunk
                for i in range(0, len(answer), chunk_size):
                    chunk = answer[i:i+chunk_size]
                    yield json.dumps({"status": "token", "content": chunk})
                    await asyncio.sleep(0.01)  # Small delay to simulate streaming output
            else:
                # Use agent's streaming interface
                async for chunk in selected_agent.ask_stream(message, thread_id=session_id):
                    yield json.dumps({"status": "token", "content": chunk})
            
            # Send completion message
            yield json.dumps({"status": "done"})
        else:
            # For agents that don't support streaming, fall back to non-streaming and simulate stream
            if debug:
                # First get execution trace
                trace_result = await asyncio.to_thread(
                    selected_agent.ask_with_trace,
                    message,
                    thread_id=session_id
                )
                
                # Send execution trace
                if "execution_log" in trace_result:
                    for log_entry in trace_result["execution_log"]:
                        yield {"execution_log": log_entry}
                        execution_log.append(log_entry)
                
                # Send answer, simulate streaming output
                answer = trace_result["answer"]
                chunk_size = 10  # Characters per chunk
                for i in range(0, len(answer), chunk_size):
                    chunk = answer[i:i+chunk_size]
                    yield json.dumps({"status": "token", "content": chunk})
                    await asyncio.sleep(0.01)  # Small delay to simulate streaming output
            else:
                # Non-debug mode, simply get answer
                answer = selected_agent.ask(message, thread_id=session_id)
                
                # Send response in chunks to simulate streaming output
                chunk_size = 10  # Characters per chunk
                for i in range(0, len(answer), chunk_size):
                    chunk = answer[i:i+chunk_size]
                    yield json.dumps({"status": "token", "content": chunk})
                    await asyncio.sleep(0.01)  # Small delay to simulate streaming output
            
            # Send completion message
            yield json.dumps({"status": "done"})
            
    except Exception as e:
        print(f"Error processing chat request: {str(e)}")
        print(traceback.format_exc())
        yield json.dumps({"status": "error", "message": str(e)})
    finally:
        # Release lock
        chat_manager.release_lock(lock_key)
        
        # Clean up expired locks
        chat_manager.cleanup_expired_locks()


def extract_iterations(retrieved_info):
    """
    Extract iteration rounds from retrieved information
    
    Args:
        retrieved_info: List of retrieved information
        
    Returns:
        List: Iteration round information
    """
    if not retrieved_info:
        return []
    
    # According to DeepResearchTool output, retrieved_info may be a list
    if isinstance(retrieved_info, list):
        # Merge all retrieved information into one string
        text_items = []
        for item in retrieved_info:
            if isinstance(item, str):
                text_items.append(item)
            else:
                try:
                    text_items.append(str(item))
                except:
                    pass
        
        full_text = "\n".join(text_items)
    else:
        # If it's a string or other type, convert to string
        full_text = str(retrieved_info)
    
    # Split text by iteration rounds
    iterations = []
    current_iteration = {"round": 1, "content": [], "queries": []}
    
    lines = full_text.split('\n')
    for line in lines:
        # Detect iteration round start
        round_match = re.search(r'\[Deep Research\]\s*Starting round (\d+)', line)
        if round_match:
            # If there's already content, save previous round
            if current_iteration["content"]:
                iterations.append(current_iteration)
            
            # Start new round
            round_num = int(round_match.group(1))
            current_iteration = {"round": round_num, "content": [line], "queries": []}
        # Detect query
        elif re.search(r'\[Deep Research\]\s*Executing query:', line):
            query = re.sub(r'\[Deep Research\]\s*Executing query:\s*', '', line).strip()
            current_iteration["queries"].append(query)
            current_iteration["content"].append(line)
        # Detect if useful information was found
        elif re.search(r'\[Deep Research\]\s*Found useful information:', line):
            current_iteration["content"].append(line)
            info = re.sub(r'\[Deep Research\]\s*Found useful information:\s*', '', line).strip()
            current_iteration["useful_info"] = info
        # Other lines
        else:
            current_iteration["content"].append(line)
    
    # Add last round
    if current_iteration["content"]:
        iterations.append(current_iteration)
    
    # If no valid iterations were generated, create a basic iteration
    if not iterations:
        # Extract useful information from original text
        useful_info = None
        queries = []
        
        # Find final information
        for i, line in enumerate(lines):
            if "Final Information" in line and i + 1 < len(lines):
                useful_info = lines[i + 1]
                break
            # Find possible queries
            if ">" in line and "?" in line:
                query = line.strip("> ").strip()
                if query and query not in queries:
                    queries.append(query)
        
        return [{
            "round": 1,
            "content": lines,
            "queries": queries if queries else ["Original query"],
            "useful_info": useful_info or "Deep research completed, but unable to extract detailed iteration information"
        }]
    
    return iterations

def extract_iterations_from_thinking(thinking_process: str) -> List[Dict]:
    """
    Extract iteration information from thinking process
    
    Args:
        thinking_process: Thinking process text
        
    Returns:
        List[Dict]: Iteration round information
    """
    if not thinking_process or not isinstance(thinking_process, str):
        return []
    
    # Remove <think> and </think> tags
    if thinking_process.startswith("<think>"):
        thinking_process = thinking_process[7:]
    if thinking_process.endswith("</think>"):
        thinking_process = thinking_process[:-8]
    
    # Analyze thinking process structure
    lines = thinking_process.split('\n')
    
    # Check if there are iteration markers
    has_iteration_marker = False
    for line in lines:
        if re.search(r'Starting round \d+', line) or re.search(r'> \d+\.', line):
            has_iteration_marker = True
            break
    
    if not has_iteration_marker:
        # Find Final Information section
        final_info_idx = -1
        for i, line in enumerate(lines):
            if "Final Information" in line:
                final_info_idx = i
                break
        
        # Extract useful_info
        useful_info = None
        if final_info_idx >= 0 and final_info_idx + 1 < len(lines):
            useful_info_lines = []
            for i in range(final_info_idx + 1, min(final_info_idx + 5, len(lines))):
                if lines[i].strip():
                    useful_info_lines.append(lines[i])
            
            if useful_info_lines:
                useful_info = "\n".join(useful_info_lines)
        
        # Extract queries
        queries = []
        for line in lines:
            if line.strip().startswith(">") and "?" in line:
                query = line.strip()[1:].strip()
                if query and query not in queries:
                    queries.append(query)
        
        # Create a basic iteration
        return [{
            "round": 1,
            "content": lines,
            "queries": queries if queries else ["Original query"],
            "useful_info": useful_info or "Information extracted from thinking process"
        }]
    
    # Try to identify iteration rounds
    iterations = []
    current_iteration = {"round": 1, "content": [], "queries": []}
    current_query = None
    
    for line in lines:
        # Detect new iteration round
        round_match = re.search(r'Starting round (\d+)', line)
        if round_match:
            # Save previous round
            if current_iteration["content"]:
                iterations.append(current_iteration)
            
            # Start new round
            round_num = int(round_match.group(1))
            current_iteration = {"round": round_num, "content": [line], "queries": []}
            continue
        
        # Detect query lines (lines starting with "> 1. " etc.)
        query_match = re.search(r'> (\d+)\. (.+)', line)
        if query_match:
            query_text = query_match.group(2).strip()
            if query_text:
                current_iteration["queries"].append(query_text)
                current_query = query_text
            current_iteration["content"].append(line)
            continue
        
        # Detect lines with useful information found
        if "Found useful information" in line:
            info_match = re.search(r'Found useful information:\s*(.+)', line)
            if info_match:
                info = info_match.group(1).strip()
                current_iteration["useful_info"] = info
            current_iteration["content"].append(line)
            continue
        
        # Detect Final Information section
        if "Final Information" in line and current_iteration and "useful_info" not in current_iteration:
            info_idx = lines.index(line)
            if info_idx + 1 < len(lines):
                current_iteration["useful_info"] = lines[info_idx + 1]
        
        # Other lines
        current_iteration["content"].append(line)
    
    # Add last round
    if current_iteration["content"]:
        iterations.append(current_iteration)
    
    # If no valid iterations were found, create a basic iteration
    if not iterations:
        return [{
            "round": 1,
            "content": lines,
            "queries": ["Original query"],
            "useful_info": "Information extracted from thinking process"
        }]
    
    return iterations

async def process_feedback(message_id: str, query: str, is_positive: bool, thread_id: str, agent_type: str = "graph_agent") -> Dict:
    """
    Process user feedback on answers
    
    Args:
        message_id: Message ID
        query: Query content
        is_positive: Whether it's positive feedback
        thread_id: Thread ID
        agent_type: Agent type
        
    Returns:
        Dict: Feedback processing result
    """
    try:
        # Generate lock key
        lock_key = f"{thread_id}_{query}"
        
        # Get lock to prevent concurrent processing of same query
        with feedback_manager.get_lock(lock_key):
            # Ensure agent_type exists
            try:
                selected_agent = agent_manager.get_agent(agent_type)
            except ValueError:
                agent_type = "graph_agent"  # Fall back to default agent
                print(f"Unknown agent type, using default: {agent_type}")
                selected_agent = agent_manager.get_agent(agent_type)
            
            # Process based on feedback
            if is_positive:
                # Mark as high quality answer
                selected_agent.mark_answer_quality(query, True, thread_id)
                action = "Cache has been marked as high quality"
            else:
                # Negative feedback - remove answer from cache
                selected_agent.clear_cache_for_query(query, thread_id)
                
                # Also clear global cache
                if hasattr(selected_agent, 'global_cache_manager'):
                    # Directly use original query as key
                    selected_agent.global_cache_manager.delete(query)
                    action = "Session cache and global cache have been cleared"
                else:
                    action = "Session cache has been cleared, but unable to access global cache"
                
            # Update operation timestamp
            feedback_manager.update_timestamp(lock_key)
            
            # Clean up expired locks
            feedback_manager.cleanup_expired_locks()
            
            return {
                "status": "success",
                "action": action
            }
    except Exception as e:
        print(f"Error processing feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))