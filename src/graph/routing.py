"""
Routing logic for conditional edges in the LangGraph workflow.
"""

from typing import List
from src.graph.state import AgentState
from src.utils.logging_config import get_logger


logger = get_logger(__name__)


def route_to_specialists(state: AgentState) -> List[str]:
    """
    Determine which specialists should be invoked.
    
    This is used as a conditional edge function.
    
    Args:
        state: Current agent state
        
    Returns:
        List of specialist node names to execute
    """
    specialists_to_invoke = state.get('specialists_to_invoke', [])
    
    # Map specialist names to node names
    specialist_nodes = []
    for specialist in specialists_to_invoke:
        if specialist == 'logistics':
            specialist_nodes.append('logistics_specialist')
        elif specialist == 'manufacturing':
            specialist_nodes.append('manufacturing_specialist')
        elif specialist == 'compliance':
            specialist_nodes.append('compliance_specialist')
        elif specialist == 'cybersecurity':
            specialist_nodes.append('cybersecurity_specialist')
    
    logger.info(f"Routing to specialists: {specialist_nodes}")
    
    return specialist_nodes if specialist_nodes else ['logistics_specialist']  # Default fallback


def should_continue_to_synthesis(state: AgentState) -> str:
    """
    Determine if workflow should proceed to synthesis.
    
    Args:
        state: Current agent state
        
    Returns:
        Next node name
    """
    specialist_reports = state.get('specialist_reports', {})
    
    if specialist_reports:
        return 'synthesis'
    else:
        logger.warning("No specialist reports available, proceeding to synthesis anyway")
        return 'synthesis'
