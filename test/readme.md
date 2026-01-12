# Test Module

## Directory Structure

```
test/
├── search_with_stream.py    # Streaming output tests for various Agents
└── search_without_stream.py # Standard output tests for various Agents
```

## Module Description

The Test module provides testing interfaces for multiple intelligent agents (Agents), supporting both streaming and non-streaming output modes, making it convenient for developers to compare the performance and effectiveness differences of different agents.

### Supported Agent Types

1. **DeepResearchAgent**: Deep research agent capable of in-depth analysis and displaying thinking process
2. **NaiveRagAgent**: Basic retrieval augmented generation agent
3. **GraphAgent**: Knowledge graph-based agent
4. **HybridAgent**: Hybrid agent combining multiple strategies
5. **FusionGraphRAGAgent**: Agent that fuses graph and retrieval augmentation

### Two Test Modes

1. **Non-Streaming Mode** (`search_without_stream.py`):
   - Returns complete answer at once
   - Supports getting execution traces for debugging and analysis
   - Suitable for batch testing and result comparison

2. **Streaming Mode** (`search_with_stream.py`):
   - Supports character-by-character output, improving real-time user experience
   - Can choose whether to display thinking process
   - Suitable for actual application scenarios

### Core Functions

1. **Thinking Process Display**: Supports visualizing agent's thinking and reasoning process
2. **Execution Trace Tracking**: Records agent decision chain and execution steps
3. **Multiple Output Formats**: Supports three output formats: plain text, dictionary, and streaming
4. **Batch Testing**: Can run all agent tests at once for easy comparison

### Usage Examples

```python
# Non-streaming test example
from graphrag_agent.agents.deep_research_agent import DeepResearchAgent

agent = DeepResearchAgent()
result = agent.ask("How to apply for outstanding student")
print(result)

# Test with thinking process
result_with_thinking = agent.ask_with_thinking("How to apply for outstanding student")
print(result_with_thinking.get('answer'))

# Streaming test example (async)
import asyncio

async def test_stream():
    agent = DeepResearchAgent()
    async for chunk in agent.ask_stream("How to apply for outstanding student", show_thinking=True):
        # Handle dictionary type final answer
        if isinstance(chunk, dict) and "answer" in chunk:
            print("\n[Final Answer]")
            print(chunk["answer"])
        else:
            # Output text chunks
            print(chunk, end="", flush=True)

asyncio.run(test_stream())
```

### Test Configuration

The test module uses the following query by default for comparison testing of all agents:
- Test query: "How to apply for outstanding student"
- You can modify the query content in the test script as needed for different scenario testing
