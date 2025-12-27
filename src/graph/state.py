"""
LangGraph state definition for the multi-agent workflow.
"""

from typing import TypedDict, List, Dict, Any, Annotated
import operator


def merge_dicts(left: Dict, right: Dict) -> Dict:
    """Merge two dictionaries, with right taking precedence."""
    result = left.copy() if left else {}
    if right:
        result.update(right)
    return result


class AgentState(TypedDict):
    """
    Shared state across all nodes in the LangGraph workflow.
    
    This state is passed between all agents and tools, enabling
    information sharing and workflow coordination.
    """
    # Input
    query: str  # Original user query
    
    # News retrieval
    news_articles: List[Dict[str, Any]]  # Raw articles from NewsAPI
    
    # Risk categorization (rule-based)
    categorized_risks: Dict[str, List[Dict]]  # {category: [articles]}
    risk_summary: Dict[str, Any]  # Summary of risks by severity
    
    # Specialist analysis
    specialist_reports: Annotated[Dict[str, Any], merge_dicts]  # {specialist_name: report}
    specialist_metadata: Dict[str, Any]  # Validation results, token usage, etc.
    
    # Synthesis
    final_analysis: Dict[str, Any]  # Combined analysis from all specialists
    
    # Reflection (optional)
    reflection_critique: Dict[str, Any]  # Critique of initial analysis
    improved_analysis: Dict[str, Any]  # Improved version after reflection
    
    # Chain-of-Thought (optional)
    cot_reasoning: Dict[str, Any]  # Step-by-step reasoning
    
    # Routing control
    next_action: str  # Next node to execute
    specialists_to_invoke: List[str]  # Which specialists should run
    
    # Metadata
    metadata: Annotated[Dict[str, Any], merge_dicts]  # Timestamps, token usage, etc.
    errors: List[str]  # Any errors encountered
    
    # Configuration
    enable_reflection: bool  # Whether to use reflection pattern
    enable_cot: bool  # Whether to use chain-of-thought
    development_mode: bool  # Human-in-the-loop enabled


def create_initial_state(query: str, enable_reflection: bool = False,
                         enable_cot: bool = False, development_mode: bool = False) -> AgentState:
    """
    Create initial state for a new query.
    
    Args:
        query: User query
        enable_reflection: Enable reflection pattern
        enable_cot: Enable chain-of-thought pattern
        development_mode: Enable human-in-the-loop
        
    Returns:
        Initial AgentState
    """
    return AgentState(
        query=query,
        news_articles=[],
        categorized_risks={},
        risk_summary={},
        specialist_reports={},
        specialist_metadata={},
        final_analysis={},
        reflection_critique={},
        improved_analysis={},
        cot_reasoning={},
        next_action="news_retrieval",
        specialists_to_invoke=[],
        metadata={"start_time": None, "end_time": None, "total_tokens": 0},
        errors=[],
        enable_reflection=enable_reflection,
        enable_cot=enable_cot,
        development_mode=development_mode
    )
