from typing import Dict, List
import threading
from langchain_core.messages import RemoveMessage, AIMessage, HumanMessage, ToolMessage


# Create Agent management class
class AgentManager:
    """Agent management class"""
    
    def __init__(self):
        """Initialize Agent manager"""
        # Import various agents
        from graphrag_agent.agents.graph_agent import GraphAgent
        from graphrag_agent.agents.hybrid_agent import HybridAgent
        from graphrag_agent.agents.naive_rag_agent import NaiveRagAgent
        from graphrag_agent.agents.deep_research_agent import DeepResearchAgent
        from graphrag_agent.agents.fusion_agent import FusionGraphRAGAgent 
        
        # Initialize agent classes
        self.agent_classes = {
            "graph_agent": GraphAgent,
            "hybrid_agent": HybridAgent,
            "naive_rag_agent": NaiveRagAgent,
            "deep_research_agent": DeepResearchAgent,
            "fusion_agent": FusionGraphRAGAgent,
        }
        
        # Maintain agent instance pool
        self.agent_instances = {}
        
        # Add lock to protect instance access
        self.agent_lock = threading.RLock()
    
    def get_agent(self, agent_type: str, session_id: str = "default"):
        """
        Get agent of specified type, use independent instance for each session
        
        Args:
            agent_type: Agent type name
            session_id: Session ID
            
        Returns:
            Agent instance
        """
        if agent_type not in self.agent_classes:
            raise ValueError(f"Unknown agent type: {agent_type}")
        
        # Use separate agent instance for each session to avoid resource contention
        instance_key = f"{agent_type}:{session_id}"
        
        with self.agent_lock:
            if instance_key not in self.agent_instances:
                # Create new agent instance
                self.agent_instances[instance_key] = self.agent_classes[agent_type]()
            
            return self.agent_instances[instance_key]
    
    def clear_history(self, session_id: str) -> Dict:
        """
        Clear chat history for specific session
        
        Args:
            session_id: Session ID
            
        Returns:
            Dict: Clear result information
        """
        remaining_text = ""
        
        try:
            # Clear history for all agent instances of corresponding session
            with self.agent_lock:
                for agent_type in self.agent_classes.keys():
                    instance_key = f"{agent_type}:{session_id}"
                    if instance_key in self.agent_instances:
                        agent = self.agent_instances[instance_key]
                        config = {"configurable": {"thread_id": session_id}}
                        
                        # Add check to prevent None value errors
                        memory_content = agent.memory.get(config)
                        if memory_content is None or "channel_values" not in memory_content:
                            continue  # Skip this agent
                            
                        messages = memory_content["channel_values"]["messages"]
                        
                        # If messages are less than 2, skip deletion
                        if len(messages) <= 2:
                            continue

                        i = len(messages)
                        for message in reversed(messages):
                            if isinstance(messages[2], ToolMessage) and i == 4:
                                break
                            agent.graph.update_state(config, {"messages": RemoveMessage(id=message.id)})
                            i = i - 1
                            if i == 2:  # Keep first two messages
                                break
            
            # Get remaining messages
            remaining_text = "Session history cleared"
        
        except Exception as e:
            print(f"Error clearing chat history: {str(e)}")
        
        return {
            "status": "success",
            "remaining_messages": remaining_text
        }
    
    def close_all(self):
        """Close all agent resources"""
        with self.agent_lock:
            for instance_key, agent in self.agent_instances.items():
                try:
                    agent.close()
                    print(f"Closed {instance_key} resources")
                except Exception as e:
                    print(f"Error closing {instance_key} resources: {e}")
            
            # Clear instance pool
            self.agent_instances.clear()


# Create global instance
agent_manager = AgentManager()


def format_messages_for_response(messages: List[Dict]) -> str:
    """
    Format messages as string
    
    Args:
        messages: Message list
    
    Returns:
        str: Formatted message string
    """
    formatted = []
    for msg in messages:
        if isinstance(msg, (HumanMessage, AIMessage)):
            prefix = "User: " if isinstance(msg, HumanMessage) else "AI: "
            formatted.append(f"{prefix}{msg.content}")
    return "\n".join(formatted)


def format_execution_log(log: List[Dict]) -> List[Dict]:
    """
    格式化执行日志用于JSON响应
    
    Args:
        log: 原始执行日志
    
    Returns:
        List[Dict]: 格式化后的执行日志
    """
    formatted_log = []
    for entry in log:
        formatted_entry = {"node": entry["node"]}
        
        # 处理输入
        if "input" in entry:
            if isinstance(entry["input"], dict):
                input_str = {}
                for k, v in entry["input"].items():
                    if hasattr(v, "content"):
                        # 处理消息对象
                        input_str[k] = {"content": v.content}
                    elif isinstance(v, str):
                        input_str[k] = v
                    else:
                        # 安全处理其他类型
                        try:
                            import json
                            json.dumps(v)  # 测试是否可序列化
                            input_str[k] = v
                        except:
                            input_str[k] = str(v)
            elif hasattr(entry["input"], "content"):
                # 直接处理消息对象
                input_str = {"content": entry["input"].content}
            else:
                input_str = str(entry["input"])
            formatted_entry["input"] = input_str
            
        # 处理输出
        if "output" in entry:
            if isinstance(entry["output"], dict):
                output_str = {}
                for k, v in entry["output"].items():
                    if hasattr(v, "content"):
                        # 处理消息对象
                        output_str[k] = {"content": v.content}
                    elif isinstance(v, str):
                        output_str[k] = v
                    else:
                        # 安全处理其他类型
                        try:
                            import json
                            json.dumps(v)  # 测试是否可序列化
                            output_str[k] = v
                        except:
                            output_str[k] = str(v)
            elif hasattr(entry["output"], "content"):
                # 直接处理消息对象
                output_str = {"content": entry["output"].content}
            else:
                output_str = str(entry["output"])
            formatted_entry["output"] = output_str
        
        formatted_log.append(formatted_entry)
    return formatted_log