from typing import List, Dict
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langgraph.graph import END
from langgraph.prebuilt import tools_condition
import asyncio

import json
import re

from graphrag_agent.config.prompts import (
    LC_SYSTEM_PROMPT,
    REDUCE_SYSTEM_PROMPT,
    GRAPH_AGENT_KEYWORD_PROMPT,
    GRAPH_AGENT_GENERATE_PROMPT,
    GRAPH_AGENT_REDUCE_PROMPT,
)
from graphrag_agent.config.settings import response_type
from graphrag_agent.search.tool.local_search_tool import LocalSearchTool
from graphrag_agent.search.tool.global_search_tool import GlobalSearchTool

from graphrag_agent.agents.base import BaseAgent


class GraphAgent(BaseAgent):
    """Agent implementation using graph structure"""
    
    def __init__(self):
        # Initialize local and global search tools
        self.local_tool = LocalSearchTool()
        self.global_tool = GlobalSearchTool()
        
        # Set cache directory
        self.cache_dir = "./cache/graph_agent"
        
        # Call parent class constructor
        super().__init__(cache_dir=self.cache_dir)

    def _setup_tools(self) -> List:
        """Setup tools"""
        return [
            self.local_tool.get_tool(),
            self.global_tool.search,
        ]
    
    def _add_retrieval_edges(self, workflow):
        """Add edges from retrieval to generation"""
        # Add reduce node
        workflow.add_node("reduce", self._reduce_node)
        
        # Add conditional edges, route based on document scoring
        workflow.add_conditional_edges(
            "retrieve",
            self._grade_documents,
            {
                "generate": "generate", 
                "reduce": "reduce"
            }
        )
        
        # Add edge from reduce to end
        workflow.add_edge("reduce", END)

    def _extract_keywords(self, query: str) -> Dict[str, List[str]]:
        """Extract query keywords"""
        # Check if query is empty
        if not query or not isinstance(query, str):
            return {"low_level": [], "high_level": []}
        
        # Check cache
        cached_keywords = self.cache_manager.get(f"keywords:{query}")
        if cached_keywords:
            return cached_keywords
            
        # Use LLM to extract keywords
        try:
            # Use simple prompt template to avoid complex formatting
            prompt = GRAPH_AGENT_KEYWORD_PROMPT.format(query=query)
            
            result = self.llm.invoke(prompt)
            
            # Parse LLM returned content
            content = result.content if hasattr(result, 'content') else result
            
            # Try to extract JSON part
            json_match = re.search(r'({.*})', content, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
                try:
                    keywords = json.loads(json_str)
                    # Ensure result has correct format
                    if not isinstance(keywords, dict):
                        keywords = {}
                    if "low_level" not in keywords:
                        keywords["low_level"] = []
                    if "high_level" not in keywords:
                        keywords["high_level"] = []
                        
                    # Cache result
                    self.cache_manager.set(f"keywords:{query}", keywords)
                    return keywords
                except:
                    pass
        except Exception as e:
            print(f"Keyword extraction failed: {e}")
            
        # If extraction fails, return default value
        default_keywords = {"low_level": [], "high_level": []}
        return default_keywords

    def _grade_documents(self, state) -> str:
        """Evaluate document relevance - returns 'generate' or 'reduce'"""
        messages = state["messages"]
        retrieve_message = messages[-2]
        
        # Check if it's a global retrieval tool call
        tool_calls = retrieve_message.additional_kwargs.get("tool_calls", [])
        if tool_calls and tool_calls[0].get("function", {}).get("name") == "global_retriever":
            self._log_execution("grade_documents", messages, "reduce")
            return "reduce"

        # Get question and document content
        try:
            question = messages[-3].content
            docs = messages[-1].content
        except Exception as e:
            # If error, default to generate mode
            print(f"Document scoring error: {e}")
            return "generate"
        
        # Check if document content is sufficient
        if not docs or len(docs) < 100:
            print("Document content insufficient, trying local search")
            # Try using local_tool for more precise search
            try:
                local_result = self.local_tool.search(question)
                if local_result and len(local_result) > 100:
                    # Replace original result
                    messages[-1].content = local_result
            except Exception as e:
                print(f"Local search failed: {e}")
        
        # Extract keywords from question
        keywords = []
        if hasattr(messages[-3], 'additional_kwargs') and messages[-3].additional_kwargs:
            kw_data = messages[-3].additional_kwargs.get("keywords", {})
            if isinstance(kw_data, dict):
                keywords = kw_data.get("low_level", []) + kw_data.get("high_level", [])
        
        if not keywords:
            # If no keywords extracted, use simple keyword extraction
            keywords = [word for word in question.lower().split() if len(word) > 2]
        
        # Calculate keyword match rate
        docs_text = docs.lower() if docs else ""
        matches = sum(1 for keyword in keywords if keyword.lower() in docs_text)
        match_rate = matches / len(keywords) if keywords else 0
        
        # Log match situation
        self._log_execution("grade_documents", {
            "question": question,
            "keywords": keywords,
            "match_rate": match_rate,
            "docs_length": len(docs_text)
        }, f"Match rate: {match_rate}")
        
        # Always return "generate" instead of "rewrite" to avoid routing errors
        return "generate"

    def _generate_node(self, state):
        """Generate answer node logic"""
        messages = state["messages"]
        question = messages[-3].content
        docs = messages[-1].content

        # First try global cache
        global_result = self.global_cache_manager.get(question)
        if global_result:
            self._log_execution("generate", 
                            {"question": question, "docs_length": len(docs)}, 
                            "Global cache hit")
            return {"messages": [AIMessage(content=global_result)]}

        # Then check session cache
        thread_id = state.get("configurable", {}).get("thread_id", "default")
        cached_result = self.cache_manager.get(question, thread_id=thread_id)
        if cached_result:
            self._log_execution("generate", 
                            {"question": question, "docs_length": len(docs)}, 
                            "Session cache hit")
            # Sync hit content to global cache
            self.global_cache_manager.set(question, cached_result)
            return {"messages": [AIMessage(content=cached_result)]}

        prompt = ChatPromptTemplate.from_messages([
            ("system", LC_SYSTEM_PROMPT),
            ("human", GRAPH_AGENT_GENERATE_PROMPT),
        ])

        rag_chain = prompt | self.llm | StrOutputParser()
        response = rag_chain.invoke({
            "context": docs, 
            "question": question, 
            "response_type": response_type
        })
        
        # Cache result - update both session cache and global cache
        if response and len(response) > 10:
            # Update session cache
            self.cache_manager.set(question, response, thread_id=thread_id)
            # Update global cache
            self.global_cache_manager.set(question, response)
        
        self._log_execution("generate", 
                        {"question": question, "docs_length": len(docs)}, 
                        response)
        
        return {"messages": [AIMessage(content=response)]}

    def _reduce_node(self, state):
        """Reduce node logic for global search"""
        messages = state["messages"]
        question = messages[-3].content
        docs = messages[-1].content

        # Check cache
        cached_result = self.cache_manager.get(f"reduce:{question}")
        if cached_result:
            self._log_execution("reduce", 
                               {"question": question, "docs_length": len(docs)}, 
                               cached_result)
            return {"messages": [AIMessage(content=cached_result)]}

        reduce_prompt = ChatPromptTemplate.from_messages([
            ("system", REDUCE_SYSTEM_PROMPT),
            ("human", GRAPH_AGENT_REDUCE_PROMPT),
        ])
        
        reduce_chain = reduce_prompt | self.llm | StrOutputParser()
        response = reduce_chain.invoke({
            "report_data": docs,
            "question": question,
            "response_type": response_type,
        })
        
        # Cache result
        self.cache_manager.set(f"reduce:{question}", response)
        
        self._log_execution("reduce", 
                           {"question": question, "docs_length": len(docs)}, 
                           response)
        
        return {"messages": [AIMessage(content=response)]}
    
    async def _generate_node_stream(self, state):
        """Streaming version of generate answer node logic"""        
        messages = state["messages"]
        
        # Safely get question and document content
        try:
            question = messages[-3].content if len(messages) >= 3 else "Question not found"
            docs = messages[-1].content if messages[-1] else "Relevant information not found"
        except Exception as e:
            yield f"**Error getting question or document**: {str(e)}"
            return

        # Get thread ID
        thread_id = state.get("configurable", {}).get("thread_id", "default")
        
        # Check cache
        cached_result = self.cache_manager.get(f"generate:{question}", thread_id=thread_id)
        if cached_result:
            # Output cached content in chunks
            sentences = re.split(r'([.!?。！？]\s*)', cached_result)
            buffer = ""
            
            for i in range(0, len(sentences)):
                buffer += sentences[i]
                
                # Output when buffer contains complete sentence or reaches reasonable size
                if (i % 2 == 1) or len(buffer) >= self.stream_flush_threshold:
                    yield buffer
                    buffer = ""
                    await asyncio.sleep(0.01)
            
            # Output any remaining content
            if buffer:
                yield buffer
            return

        # Build prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", LC_SYSTEM_PROMPT),
            ("human", GRAPH_AGENT_GENERATE_PROMPT),
        ])

        # Use streaming model
        # Use synchronous model to directly generate complete result
        rag_chain = prompt | self.llm | StrOutputParser()
        response = rag_chain.invoke({
            "context": docs, 
            "question": question, 
            "response_type": response_type
        })

        # Output result in chunks
        sentences = re.split(r'([.!?。！？]\s*)', response)
        buffer = ""

        for i in range(len(sentences)):
            buffer += sentences[i]
        if i % 2 == 1 or len(buffer) >= self.stream_flush_threshold:
                yield buffer
                buffer = ""
                await asyncio.sleep(0.01)

        if buffer:
            yield buffer
    
    async def _stream_process(self, inputs, config):
        """Implement streaming process"""        
        # Get session information
        thread_id = config.get("configurable", {}).get("thread_id", "default")
        query = inputs["messages"][-1].content
        
        # First check cache
        cached_response = self.cache_manager.get(query.strip(), thread_id=thread_id)
        if cached_response:
            # Return cached result in chunks
            sentences = re.split(r'([.!?。！？]\s*)', cached_response)
            buffer = ""
            
            for i in range(0, len(sentences)):
                buffer += sentences[i]
                
                # Output when buffer contains complete sentence or reaches reasonable size
                if (i % 2 == 1) or len(buffer) >= self.stream_flush_threshold:
                    yield buffer
                    buffer = ""
                    await asyncio.sleep(0.01)
            
            # Output any remaining content
            if buffer:
                yield buffer
            return
        
        # Process workflow
        workflow_state = {"messages": [HumanMessage(content=query)]}
        
        # Execute agent node - provide status updates
        yield "**Analyzing question**...\n\n"
        agent_output = self._agent_node(workflow_state)
        workflow_state = {"messages": workflow_state["messages"] + agent_output["messages"]}
        
        # Check if tools need to be used
        tool_decision = tools_condition(workflow_state)
        if tool_decision == "tools":
            # Execute retrieval node
            yield "**Retrieving relevant information**...\n\n"
            retrieve_output = await self._retrieve_node_async(workflow_state)
            workflow_state = {"messages": workflow_state["messages"] + retrieve_output["messages"]}
            
            # Ensure content is retrieved
            last_message = workflow_state["messages"][-1]
            content = last_message.content if hasattr(last_message, 'content') else ""
            
            if not content or len(content) < 100:
                # If retrieval results are insufficient, try using local search
                try:
                    yield "**Retrieval content insufficient, trying deeper search**...\n\n"
                    local_result = self.local_tool.search(query)
                    if local_result and len(local_result) > 100:
                        # Replace with local search result
                        workflow_state["messages"][-1] = ToolMessage(
                            content=local_result,
                            tool_call_id="local_search",
                            name="local_search_tool"
                        )
                        yield "**Found more relevant information, continuing to generate answer**...\n\n"
                except Exception as e:
                    yield f"**Error trying deeper search**: {str(e)}"
            
            # Stream generate node output
            yield "**Generating answer**...\n\n"
            async for token in self._generate_node_stream(workflow_state):
                yield token
        else:
            # No tools needed, directly return Agent response
            final_msg = workflow_state["messages"][-1]
            content = final_msg.content if hasattr(final_msg, "content") else str(final_msg)
            
            # Return in chunks
            sentences = re.split(r'([.!?。！？]\s*)', content)
            buffer = ""
            
            for i in range(0, len(sentences)):
                buffer += sentences[i]
                
                # Output when buffer contains complete sentence or reaches reasonable size
                if (i % 2 == 1) or len(buffer) >= self.stream_flush_threshold:
                    yield buffer
                    buffer = ""
                    await asyncio.sleep(0.01)
            
            # Output any remaining content
            if buffer:
                yield buffer
    
    # Async retrieval node helper method
    async def _retrieve_node_async(self, state):
        """Async version of retrieval node for streaming processing"""
        try:
            # Get tool call information
            last_message = state["messages"][-1]
            
            # Safely get tool call information
            tool_calls = []
            
            # Check tool_calls in additional_kwargs
            if hasattr(last_message, 'additional_kwargs') and last_message.additional_kwargs:
                tool_calls = last_message.additional_kwargs.get('tool_calls', [])
            
            # Check direct tool_calls attribute
            if not tool_calls and hasattr(last_message, 'tool_calls') and last_message.tool_calls:
                tool_calls = last_message.tool_calls
                
            # If no tool calls found
            if not tool_calls:
                print("Unable to get tool call information")
                return {
                    "messages": [
                        AIMessage(content="Unable to get query information, please retry.")
                    ]
                }
            
            # Get first tool call
            tool_call = tool_calls[0]
            
            # Safely get query
            query = ""
            tool_id = "tool_call_0"
            tool_name = "search_tool"
            
            # Extract parameters based on tool call format
            if isinstance(tool_call, dict):
                # Extract ID
                tool_id = tool_call.get("id", tool_id)
                
                # Extract function name
                if "function" in tool_call and isinstance(tool_call["function"], dict):
                    tool_name = tool_call["function"].get("name", tool_name)
                    
                    # Extract arguments
                    args = tool_call["function"].get("arguments", {})
                    if isinstance(args, str):
                        # Try to parse JSON
                        try:
                            import json
                            args_dict = json.loads(args)
                            query = args_dict.get("query", "")
                        except:
                            query = args  # If parsing fails, use entire string as query
                    elif isinstance(args, dict):
                        query = args.get("query", "")
                # Check directly at root level
                elif "name" in tool_call:
                    tool_name = tool_call.get("name", tool_name)
                
                # Check args field
                if not query and "args" in tool_call:
                    args = tool_call["args"]
                    if isinstance(args, dict):
                        query = args.get("query", "")
                    elif isinstance(args, str):
                        query = args
            
            # If still no query, try simplest extraction
            if not query and hasattr(last_message, 'content'):
                query = last_message.content
                
            # Execute search
            if tool_name == "global_retriever":
                # Use global search
                tool_result = self.global_tool.search(query)
            else:
                # Use local search
                tool_result = self.local_tool.search(query)
            
            # Check search results
            if not tool_result or (isinstance(tool_result, str) and len(tool_result.strip()) < 50):
                print("Search result content insufficient, using backup method")
                # Try another search method
                backup_result = self.local_tool.search(query)
                if backup_result and len(backup_result.strip()) > 50:
                    tool_result = backup_result
            
            # Return correctly formatted tool message
            return {
                "messages": [
                    ToolMessage(
                        content=tool_result,
                        tool_call_id=tool_id,
                        name=tool_name
                    )
                ]
            }
        except Exception as e:
            # Handle error
            import traceback
            error_msg = f"Error processing tool call: {str(e)}"
            print(error_msg)
            print(traceback.format_exc())
            return {
                "messages": [
                    AIMessage(content=f"Error occurred during search: {str(e)}")
                ]
            }
    
    async def _agent_node_async(self, state):
        """Async version of Agent node"""
        def sync_agent():
            return self._agent_node(state)
            
        # Run synchronous code in thread pool to avoid blocking event loop
        return await asyncio.get_event_loop().run_in_executor(None, sync_agent)
        
