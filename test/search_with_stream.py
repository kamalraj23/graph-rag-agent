import asyncio
import time
from datetime import datetime

from graphrag_agent.agents.deep_research_agent import DeepResearchAgent
from graphrag_agent.agents.naive_rag_agent import NaiveRagAgent
from graphrag_agent.agents.graph_agent import GraphAgent
from graphrag_agent.agents.hybrid_agent import HybridAgent
from graphrag_agent.agents.fusion_agent import FusionGraphRAGAgent


TEST_CONFIG = {
    "queries": [
        "What are the application requirements for outstanding students?",
        "How much is the academic scholarship?",
        "What are the standards for college English exams?",
        "Student Xiao Ming skipped 30 class hours, hid a hair dryer, and also assaulted classmates. Can he still be selected for the national scholarship?",
    ],
    "max_wait_time": 300  # Maximum wait time per test (seconds)
}

async def test_agent_stream(agent, agent_name, query, thread_id, show_thinking=False, max_time=None):
    """Test streaming response for a specific Agent"""
    if max_time is None:
        max_time = TEST_CONFIG["max_wait_time"]
        
    print(f"\n[Test] {agent_name} - Streaming - Query: '{query}'")
    
    try:
        if not hasattr(agent, 'ask_stream'):
            print(f"[Error] {agent_name} does not support streaming output")
            return {
                "agent": agent_name,
                "query": query,
                "error": "Streaming output not supported",
                "success": False
            }
        
        # Record performance metrics
        start_time = time.time()
        chunk_count = 0
        total_chars = 0
        first_token_time = None
        collected_text = []
        
        # Set timeout
        timeout = start_time + max_time
        
        # Print streaming test start prompt
        print(f"Starting to receive streaming output (max wait {max_time} seconds)...")
        
        # Execute streaming query
        async for chunk in agent.ask_stream(query, thread_id=thread_id, **({"show_thinking": show_thinking} if agent_name.startswith("DeepResearchAgent") else {})):
            # Record first token time
            if chunk_count == 0:
                first_token_time = time.time()
            
            chunk_count += 1
            
            # Convert dict-type chunks to strings
            if isinstance(chunk, dict):
                if 'answer' in chunk:
                    chunk_text = chunk['answer']
                    print("\n[Received final answer dict]")
                else:
                    chunk_text = str(chunk)
                    print("\n[Received intermediate result dict]")
            else:
                chunk_text = str(chunk)
            
            # Append to collected text
            collected_text.append(chunk_text)
            total_chars += len(chunk_text)
            
            # Show progress every N chunks
            if chunk_count % 20 == 0:
                elapsed = time.time() - start_time
                print(f"Received {chunk_count} chunks, {total_chars} chars total, elapsed {elapsed:.2f} seconds")
            
            # Break if exceeded max wait time
            if time.time() > timeout:
                print(f"Reached max wait time {max_time} seconds, ending early")
                break
        
        # Calculate performance metrics
        end_time = time.time()
        total_time = end_time - start_time
        time_to_first_token = (first_token_time - start_time) if first_token_time else None
        
        # Merge all collected text
        full_text = "".join(collected_text)
        
        # Display test results
        print(f"\n[Complete] Streaming query completed")
        print(f"- Total time: {total_time:.2f} seconds")
        if time_to_first_token:
            print(f"- First chunk latency: {time_to_first_token:.2f} seconds")
        print(f"- Chunk count: {chunk_count}")
        print(f"- Total characters: {total_chars}")
        
        # Display result preview
        if len(full_text) > 300:
            preview_text = full_text[:300] + "..."
        else:
            preview_text = full_text
        
        print(f"\nResult:\n{full_text}\n")
        
        return {
            "agent": agent_name,
            "query": query,
            "total_time": total_time,
            "time_to_first_token": time_to_first_token,
            "chunk_count": chunk_count,
            "total_chars": total_chars,
            "success": True
        }
    
    except Exception as e:
        print(f"[Error] {agent_name} error processing streaming query: {str(e)}")
        return {
            "agent": agent_name,
            "query": query,
            "error": str(e),
            "success": False
        }

async def run_stream_tests():
    """Run all streaming tests"""
    print("\n===== Starting Streaming Agent Tests =====\n")
    
    # Create all agent instances
    agents = [
        # {"name": "DeepResearchAgent", "instance": DeepResearchAgent(use_deeper_tool=True)},
        # {"name": "NaiveRagAgent", "instance": NaiveRagAgent()},
        # {"name": "GraphAgent", "instance": GraphAgent()},
        # {"name": "HybridAgent", "instance": HybridAgent()},
        {"name": "FusionGraphRAGAgent", "instance": FusionGraphRAGAgent()}
    ]
    
    # Test results
    results = []
    
    # Iterate through all test queries
    for query in TEST_CONFIG["queries"]:
        print(f"\n===== Test Query: {query} =====")
        
        for agent_info in agents:
            agent_name = agent_info["name"]
            agent = agent_info["instance"]
            
            # Create unique thread ID for each test
            thread_id = f"stream_{agent_name}_{int(time.time())}"
            
            # Execute test
            result = await test_agent_stream(agent, agent_name, query, thread_id)
            results.append(result)
            
            # Only DeepResearchAgent supports thinking process testing
            if agent_name == "DeepResearchAgent":
                print("\n--- Testing thinking process streaming output ---")
                thinking_result = await test_agent_stream(
                    agent, f"{agent_name}(Thinking Mode)", query, 
                    f"{thread_id}_thinking", show_thinking=True
                )
                results.append(thinking_result)
    
    # Print test summary
    successful_tests = sum(1 for r in results if r.get("success", False))
    total_tests = len(results)
    
    print("\n===== Test Summary =====")
    print(f"Successful tests: {successful_tests}/{total_tests}")
    
    # Calculate average metrics
    valid_results = [r for r in results if r.get("success", False)]
    if valid_results:
        avg_total_time = sum(r.get("total_time", 0) for r in valid_results) / len(valid_results)
        avg_first_token = sum(r.get("time_to_first_token", 0) for r in valid_results if r.get("time_to_first_token")) / \
                         sum(1 for r in valid_results if r.get("time_to_first_token"))
        avg_chunks = sum(r.get("chunk_count", 0) for r in valid_results) / len(valid_results)
        
        print(f"Average total time: {avg_total_time:.2f} seconds")
        print(f"Average first chunk latency: {avg_first_token:.2f} seconds")
        print(f"Average chunk count: {avg_chunks:.1f}")
    
    # Display failed tests
    failed = [r for r in results if not r.get("success", False)]
    if failed:
        print("Failed tests:")
        for f in failed:
            agent = f.get("agent", "Unknown")
            query = f.get("query", "Unknown")
            error = f.get("error", "Unknown error")
            print(f"- {agent} failed processing '{query}': {error}")

if __name__ == "__main__":
    print(f"Test started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    asyncio.run(run_stream_tests())
    print(f"Test completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")