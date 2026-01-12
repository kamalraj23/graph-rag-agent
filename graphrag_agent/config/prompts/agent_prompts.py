"""
Agent layer prompt templates centralized definition, ensuring consistency of prompt content across different Agents.
"""

from textwrap import dedent

GRAPH_AGENT_KEYWORD_PROMPT = dedent(
    """
    Extract keywords from the following query:
    Query: {query}

    Please extract two types of keywords:
    1. Low-level keywords: specific entities, names, terms
    2. High-level keywords: topics, concepts, domains

    Return in JSON format.
    """
).strip()

GRAPH_AGENT_GENERATE_PROMPT = dedent(
    """
    ---Analysis Report---
    Please note that the analysis reports provided below are sorted in **descending order of importance**.

    {context}

    User's question:
    {question}

    Please strictly follow the following format for output:
    1. Use level 3 headings (###) to mark topics
    2. Present main content in clear paragraphs
    3. Must mark citations section with "#### Citation Data" at the end, listing data sources used
    """
).strip()

GRAPH_AGENT_REDUCE_PROMPT = dedent(
    """
    ---Analysis Report---
    {report_data}

    User's question:
    {question}
    """
).strip()

DEEP_RESEARCH_THINKING_SUMMARY_PROMPT = dedent(
    """
    The following is the thinking process for the question:

    {thinking}

    Original question:
    {question}

    Please generate a comprehensive and in-depth answer, do not repeat the thinking process, directly provide the final comprehensive conclusion.
    The conclusion should clearly and directly answer the question, including relevant facts and insights.
    If there are different viewpoints or contradictory information, please point them out and provide a balanced perspective.
    """
).strip()

EXPLORATION_SUMMARY_PROMPT = dedent(
    """
    Based on the following knowledge graph exploration path and discovered content, generate a comprehensive summary about "{query}":

    Exploration path:
    {path_summary}

    Key content:
    {content_summary}

    Please provide a comprehensive and in-depth analysis, including key findings, relationships, and insights.
    """
).strip()

CONTRADICTION_IMPACT_PROMPT = dedent(
    """
    When answering the question about "{query}", the following information contradictions were found:

    {contradictions_text}

    Please analyze the potential impact of these contradictions on the final answer, and how to provide the most accurate answer given these contradictions.
    """
).strip()

HYBRID_AGENT_GENERATE_PROMPT = dedent(
    """
    ---Analysis Report---
    The following is relevant information retrieved, sorted by importance:

    {context}

    User's question:
    {question}

    Please answer the question in a clear and comprehensive manner, ensuring:
    1. The answer combines retrieved low-level (entity details) and high-level (topic concepts) information
    2. Use level 3 headings (###) to organize content for better readability
    3. Mark citation sources with "#### Citation Data" at the end
    """
).strip()

NAIVE_RAG_HUMAN_PROMPT = dedent(
    """
    ---Retrieval Results---
    {context}

    Question:
    {question}
    """
)
