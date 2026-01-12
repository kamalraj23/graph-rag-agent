import asyncio
import json
from graphrag_agent.agents.deep_research_agent import DeepResearchAgent

# DeepResearchAgent comprehensive tests
async def test_deep_research_agent_advanced():
    print("\n======= DeepResearchAgent Advanced Feature Tests =======")
    agent = DeepResearchAgent(use_deeper_tool=True)
    
    # 1. Basic streaming output test (without showing thinking process)
    print("\n--- Basic Streaming Output Test ---")
    async for chunk in agent.ask_stream("How to apply for outstanding student", show_thinking=False):
        if isinstance(chunk, dict) and "answer" in chunk:
            print("\n[Final Answer]")
            print(chunk["answer"])
        else:
            print(chunk, end="", flush=True)
    
    # 2. Streaming output with thinking process visible
    print("\n\n--- Thinking Process Visible Mode ---")
    async for chunk in agent.ask_stream("How to apply for outstanding student", show_thinking=True):
        if isinstance(chunk, dict) and "answer" in chunk:
            print("\n[Final Answer]")
            print(chunk["answer"])
        else:
            print(chunk, end="", flush=True)
            
    # 3. Knowledge graph exploration functionality test
    print("\n\n--- Knowledge Graph Exploration Functionality ---")
    exploration_result = agent.explore_knowledge("ECUST scholarship system")
    print("\nKnowledge Graph Exploration Result Summary:")
    if isinstance(exploration_result, dict):
        if "error" in exploration_result:
            print(f"Error: {exploration_result['error']}")
        else:
            print(f"Exploration path: {len(exploration_result.get('exploration_path', []))} steps")
            print(f"Discovered entities: {exploration_result.get('discovered_entities', [])[:3]}")
            print(f"Summary: {exploration_result.get('summary', '')[:200]}...")
    else:
        print(exploration_result)
    
    # 4. Get reasoning chain analysis after deep thinking
    print("\n\n--- Reasoning Chain Analysis Functionality ---")
    # First execute deep thinking
    thinking_result = agent.ask_with_thinking("Application conditions and review process for various scholarships")
    print(f"Thinking process contains {len(thinking_result.get('execution_logs', []))} execution logs")
    
    # Then analyze reasoning chain
    analysis = agent.analyze_reasoning_chain()
    print("\nReasoning Chain Analysis:")
    if isinstance(analysis, dict):
        if "error" in analysis:
            print(f"Error: {analysis['error']}")
        else:
            print(f"Reasoning steps: {len(analysis.get('reasoning_chain', {}).get('steps', []))} steps")
            contradictions = analysis.get('contradictions', [])
            print(f"Found {len(contradictions)} information contradictions")
            evidence_stats = analysis.get('evidence_stats', {})
            print(f"Evidence statistics: {json.dumps(evidence_stats, indent=2)}")
    else:
        print(analysis)
    
    # 5. Contradiction detection functionality
    print("\n\n--- Contradiction Detection Functionality ---")
    complex_query = "Analysis of conflicts and compatibility between different types of scholarships"
    contradictions = agent.detect_contradictions(complex_query)
    print("\nContradiction Analysis:")
    if isinstance(contradictions, dict):
        if contradictions.get("has_contradictions", False):
            print(f"Found {contradictions.get('count', 0)} contradictions:")
            for i, c in enumerate(contradictions.get('contradictions', [])[:2]):
                print(f"  {i+1}. Type: {c.get('type', 'Unknown')}, Content: {c.get('analysis', '')[:100]}...")
            print(f"\nImpact analysis: {contradictions.get('impact_analysis', '')[:200]}...")
        else:
            print("No obvious contradictions found, information sources are consistent")
    else:
        print(contradictions)
    
    # 6. Community-aware enhancement test
    print("\n\n--- Community-Aware Enhancement Test ---")
    community_result = agent.ask_with_thinking("Common questions about scholarship applications", community_aware=True)
    community_info = community_result.get("community_context", {})
    print(f"Found {len(community_info.get('summaries', []))} related knowledge communities")
    
    # 7. Different configuration parameter tests
    print("\n\n--- Different Configuration Parameter Tests ---")
    # Modify maximum iterations
    agent.research_tool.max_iterations = 2  # Reduce iterations to speed up testing
    print(f"Set maximum iterations to: {agent.research_tool.max_iterations}")
    # Execute streaming query
    async for chunk in agent.ask_stream("Scholarship application process overview", show_thinking=False):
        if isinstance(chunk, dict):
            print("\n[Configuration Parameter Test Final Answer]")
            if "answer" in chunk:
                print(chunk["answer"][:300] + "...")
        else:
            # To save output, only show progress indicators
            if chunk.startswith("**"):
                print(chunk)
    
    # 8. Standard tool vs enhanced tool comparison
    print("\n\n--- Tool Comparison Test ---")
    # Switch to standard mode
    agent.is_deeper_tool(False)
    print("Standard research tool:")
    standard_result = agent.ask("How to improve scholarship application success rate", thread_id="standard_test")
    print(f"Standard tool result: {standard_result[:150]}...")
    
    # Switch back to enhanced mode
    agent.is_deeper_tool(True)
    print("\nEnhanced research tool:")
    enhanced_result = agent.ask("How to improve scholarship application success rate", thread_id="enhanced_test")
    print(f"Enhanced tool result: {enhanced_result[:150]}...")

async def run_advanced_tests():
    await test_deep_research_agent_advanced()

if __name__ == "__main__":
    asyncio.run(run_advanced_tests())