from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
import json
from models.schemas import ChatRequest, ChatResponse, ClearRequest, ClearResponse
from services.chat_service import process_chat, process_chat_stream
from services.agent_service import agent_manager, format_execution_log
from utils.performance import measure_performance

# Create router
router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
@measure_performance("chat")
async def chat(request: ChatRequest):
    """
    Process chat request
    
    Args:
        request: Chat request
        
    Returns:
        ChatResponse: Chat response
    """
    result = await process_chat(
        message=request.message,
        session_id=request.session_id,
        debug=request.debug,
        agent_type=request.agent_type,
        use_deeper_tool=request.use_deeper_tool,
        show_thinking=request.show_thinking
    )
    
    if request.debug and "execution_log" in result:
        # Format execution log
        result["execution_log"] = format_execution_log(result["execution_log"])
    
    return ChatResponse(**result)

def serialize_log_entry(log_entry):
    """Convert log entry to serializable format"""
    if isinstance(log_entry, dict):
        result = {}
        for key, value in log_entry.items():
            # Handle input field
            if key == "input":
                if hasattr(value, "content"):
                    # Handle Message object
                    result[key] = {"content": value.content}
                elif isinstance(value, dict):
                    # Handle dictionary, but ensure no non-serializable objects inside
                    result[key] = {}
                    for k, v in value.items():
                        if hasattr(v, "content"):
                            result[key][k] = {"content": v.content}
                        else:
                            try:
                                # Verify serializability - use imported json module
                                json.dumps(v)
                                result[key][k] = v
                            except:
                                result[key][k] = str(v)
                else:
                    # Other cases, use string representation
                    result[key] = str(value)
            # Handle output field
            elif key == "output":
                if hasattr(value, "content"):
                    # Handle Message object
                    result[key] = {"content": value.content}
                else:
                    # Use string representation
                    result[key] = str(value)
            # Handle other fields
            else:
                result[key] = value
        return result
    return str(log_entry)

@router.post("/chat/stream")
async def chat_stream(request: Request):
    """Streaming response for chat request"""
    # Parse request data
    data = await request.json()
    message = data.get("message")
    session_id = data.get("session_id")
    debug = data.get("debug", False)
    agent_type = data.get("agent_type", "hybrid_agent")
    use_deeper_tool = data.get("use_deeper_tool", True)
    show_thinking = data.get("show_thinking", False)
    
    # Set up streaming response
    async def event_generator():
        try:
            # Ensure format is explicitly set to SSE, and use imported json module
            yield "data: " + json.dumps({"status": "start"}) + "\n\n"
            
            # Process message stream
            execution_log = []
            
            async for chunk in process_chat_stream(
                message=message,
                session_id=session_id,
                debug=debug,
                agent_type=agent_type,
                use_deeper_tool=use_deeper_tool,
                show_thinking=show_thinking
            ):
                # Check if it's dictionary format
                if isinstance(chunk, dict):
                    # Extract execution trace (if present)
                    if "execution_log" in chunk and debug:
                        log_entry = chunk["execution_log"]
                        execution_log.append(log_entry)
                        # Serialize log entry to avoid non-JSON serializable objects
                        serialized_log = serialize_log_entry(log_entry)
                        try:
                            yield "data: " + json.dumps({
                                "status": "execution_log",
                                "content": serialized_log
                            }) + "\n\n"
                        except Exception as json_error:
                            print(f"Execution log serialization error: {json_error}")
                            # Try a simpler approach
                            yield "data: " + json.dumps({
                                "status": "execution_log",
                                "content": {"simplified": str(log_entry)}
                            }) + "\n\n"
                    # Continue normal flow
                    elif "status" in chunk:
                        try:
                            yield "data: " + json.dumps(chunk) + "\n\n"
                        except Exception as json_error:
                            print(f"Status serialization error: {json_error}")
                            yield "data: " + json.dumps({
                                "status": "error", 
                                "message": "Status serialization error"
                            }) + "\n\n"
                    else:
                        # Convert to text chunk
                        try:
                            yield "data: " + json.dumps({
                                "status": "token", 
                                "content": str(chunk)
                            }) + "\n\n"
                        except Exception as json_error:
                            print(f"Token serialization error: {json_error}")
                else:
                    # Normal text chunk
                    try:
                        yield "data: " + json.dumps({
                            "status": "token", 
                            "content": chunk
                        }) + "\n\n"
                    except Exception as json_error:
                        print(f"Plain text serialization error: {json_error}")
                
            # Finally send complete execution log
            if debug and execution_log:
                try:
                    # Serialize execution logs
                    serialized_logs = [serialize_log_entry(log) for log in execution_log]
                    yield "data: " + json.dumps({
                        "status": "execution_logs",
                        "content": serialized_logs
                    }) + "\n\n"
                except Exception as json_error:
                    print(f"Execution log group serialization error: {json_error}")
                    yield "data: " + json.dumps({
                        "status": "execution_logs",
                        "content": [{"simplified": "Log serialization failed"}]
                    }) + "\n\n"
                
            # Send completion event
            yield "data: " + json.dumps({"status": "done"}) + "\n\n"
        except Exception as e:
            # Send error event
            print(f"Event generator error: {e}")
            yield "data: " + json.dumps({"status": "error", "message": str(e)}) + "\n\n"
    
    # Return streaming response
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Prevent Nginx buffering
        }
    )

@router.post("/clear", response_model=ClearResponse)
async def clear_chat(request: ClearRequest):
    """
    Clear chat history
    
    Args:
        request: Clear request
        
    Returns:
        ClearResponse: Clear response
    """
    result = agent_manager.clear_history(request.session_id)
    return ClearResponse(**result)