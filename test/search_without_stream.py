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
        # "How much is the academic scholarship?",
        # "What are the standards for college English exams?",
        # "Student Xiao Ming skipped 30 class hours, hid a hair dryer, and also assaulted classmates. Can he still be selected for the national scholarship?",
    ]
}

def test_agent(agent, agent_name, query, thread_id, show_thinking=False):
    """Test response for a specific Agent"""
    print(f"\n[Test] {agent_name} - Query: '{query}'")
    
    try:
        start_time = time.time()
        
        if show_thinking and hasattr(agent, 'ask_with_thinking'):
            result = agent.ask_with_thinking(query, thread_id=thread_id)
            if isinstance(result, dict) and 'answer' in result:
                answer = result['answer']
                # Print key information from thinking process
                thinking_keys = [k for k in result.keys() if k != 'answer']
                print(f"Thinking process contains: {', '.join(thinking_keys)}")
            else:
                answer = str(result)
        else:
            answer = agent.ask(query, thread_id=thread_id)
        
        execution_time = time.time() - start_time
        
        # Process answer preview
        if len(answer) > 300:
            answer_preview = answer[:300] + "..."
        else:
            answer_preview = answer
        
        print(f"[Complete] Time: {execution_time:.2f} seconds, Result length: {len(answer)} characters")
        print(f"\nResult:\n{answer}\n")
        
        return {
            "agent": agent_name,
            "query": query,
            "execution_time": execution_time,
            "result_length": len(answer),
            "success": True
        }
    
    except Exception as e:
        print(f"[Error] {agent_name} error processing query: {str(e)}")
        return {
            "agent": agent_name,
            "query": query,
            "error": str(e),
            "success": False
        }

def run_tests():
    """Run all non-streaming tests"""
    print("\n===== Starting Non-Streaming Agent Tests =====\n")
    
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
            thread_id = f"test_{agent_name}_{int(time.time())}"
            
            # Execute test
            result = test_agent(agent, agent_name, query, thread_id)
            results.append(result)
            
            # Only DeepResearchAgent supports thinking process testing
            if agent_name == "DeepResearchAgent":
                print("\n--- Testing thinking process ---")
                thinking_result = test_agent(agent, f"{agent_name}(Thinking Mode)", query, f"{thread_id}_thinking", show_thinking=True)
                results.append(thinking_result)
    
    # Print test summary
    successful_tests = sum(1 for r in results if r.get("success", False))
    total_tests = len(results)
    
    print("\n===== Test Summary =====")
    print(f"Successful tests: {successful_tests}/{total_tests}")
    
    # Calculate average execution time
    execution_times = [r.get("execution_time", 0) for r in results if "execution_time" in r]
    if execution_times:
        avg_time = sum(execution_times) / len(execution_times)
        print(f"Average execution time: {avg_time:.2f} seconds")
    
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
    run_tests()
    print(f"Test completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")