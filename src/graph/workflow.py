"""
LangGraph workflow construction.
Builds the StateGraph with all nodes and edges.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.graph.state import AgentState
from src.graph.nodes import (
    news_retrieval_node,
    risk_categorization_node,
    supervisor_node,
    logistics_specialist_node,
    manufacturing_specialist_node,
    compliance_specialist_node,
    cybersecurity_specialist_node,
    synthesis_node
)
from src.utils.logging_config import get_logger


logger = get_logger(__name__)


def create_workflow (enable_hitl: bool = False):
    """
    Create the LangGraph workflow for supply chain risk assessment.
    
    Args:
        enable_hitl: Enable human-in-the-loop interrupts
        
    Returns:
        Compiled LangGraph application
    """
    logger.info("Creating LangGraph workflow...")
    
    # Initialize workflow
    workflow = StateGraph(AgentState)
    
    # Add all nodes
    workflow.add_node("news_retrieval", news_retrieval_node)
    workflow.add_node("risk_categorization", risk_categorization_node)
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("logistics_specialist", logistics_specialist_node)
    workflow.add_node("manufacturing_specialist", manufacturing_specialist_node)
    workflow.add_node("compliance_specialist", compliance_specialist_node)
    workflow.add_node("cybersecurity_specialist", cybersecurity_specialist_node)
    workflow.add_node("synthesis", synthesis_node)
    
    # Define workflow edges
    workflow.set_entry_point("news_retrieval")
    workflow.add_edge("news_retrieval", "risk_categorization")
    workflow.add_edge("risk_categorization", "supervisor")
    
    # From supervisor, always go to all specialist nodes (they internally check if they should run)
    workflow.add_edge("supervisor", "logistics_specialist")
    workflow.add_edge("supervisor", "manufacturing_specialist")
    workflow.add_edge("supervisor", "compliance_specialist")
    workflow.add_edge("supervisor", "cybersecurity_specialist")
    
    # All specialists converge to synthesis
    workflow.add_edge("logistics_specialist", "synthesis")
    workflow.add_edge("manufacturing_specialist", "synthesis")
    workflow.add_edge("compliance_specialist", "synthesis")
    workflow.add_edge("cybersecurity_specialist", "synthesis")
    
    # Synthesis is the end
    workflow.add_edge("synthesis", END)

    # Compile with memory and optional HITL interrupts
    memory = MemorySaver()

    # Human-in-the-Loop interrupts (development mode)
    if enable_hitl:
        logger.info("Human-in-the-loop enabled")
        interrupt_nodes = [
            "logistics_specialist",
            "manufacturing_specialist",
            "compliance_specialist",
            "cybersecurity_specialist",
            "synthesis"
        ]
        app = workflow.compile(checkpointer=memory, interrupt_before=interrupt_nodes)
    else:
        app = workflow.compile(checkpointer=memory)

    logger.info("Workflow created successfully")
    return app


def run_workflow(query: str, enable_hitl: bool = False, enable_reflection: bool = False,
                enable_cot: bool = False, use_rl_patterns: bool = False) -> dict:
    """
    Run the complete workflow for a query.
    
    Args:
        query: User query
        enable_hitl: Enable human-in-the-loop
        enable_reflection: Enable reflection pattern (ignored if use_rl_patterns=True)
        enable_cot: Enable chain-of-thought pattern (ignored if use_rl_patterns=True)
        use_rl_patterns: Use RL (Q-learning) to automatically select patterns

    Returns:
        Final state dictionary
    """
    from datetime import datetime
    from src.graph.state import create_initial_state
    
    logger.info(f"Running workflow for query: {query}")
    
    # Create initial state (temporary - may be updated by RL)
    initial_state = create_initial_state(
        query=query,
        enable_reflection=enable_reflection,
        enable_cot=enable_cot,
        development_mode=enable_hitl
    )
    initial_state['metadata']['start_time'] = datetime.now().isoformat()

    # RL decides patterns AFTER risk categorization
    # (Need to run first 2 nodes to get features)
    rl_selector = None
    rl_state_features = None

    if use_rl_patterns:
        # Initialize RL pattern selector
        from src.rl.pattern_selector import PatternSelector
        rl_selector = PatternSelector()
        logger.info("[RL] Q-learning pattern selection ENABLED")

        # Run news retrieval and risk categorization first
        from src.graph.nodes import news_retrieval_node, risk_categorization_node

        temp_state = initial_state.copy()
        temp_state = news_retrieval_node(temp_state)
        temp_state = risk_categorization_node(temp_state)

        # Extract features for RL
        rl_state_features = rl_selector.extract_state_features(
            query=query,
            risk_summary=temp_state.get('risk_summary', {}),
            article_count=len(temp_state.get('news_articles', []))
        )

        # RL selects patterns
        patterns = rl_selector.select_patterns(rl_state_features)
        enable_reflection = patterns['enable_reflection']
        enable_cot = patterns['enable_cot']

        # Update initial state with RL-selected patterns
        initial_state['enable_reflection'] = enable_reflection
        initial_state['enable_cot'] = enable_cot
        initial_state['rl_features'] = rl_state_features  # Store for later update

        logger.info(f"[RL] Selected patterns: reflection={enable_reflection}, cot={enable_cot}")
    else:
        # Use manual flags
        initial_state = create_initial_state(
            query=query,
            enable_reflection=enable_reflection,
            enable_cot=enable_cot,
            development_mode=enable_hitl
        )
        initial_state['metadata']['start_time'] = datetime.now().isoformat()

    # Create workflow
    app = create_workflow(enable_hitl=enable_hitl)
    
    # Run workflow
    config = {"configurable": {"thread_id": "1"}}
    
    if enable_hitl:
        # Human-in-the-loop mode: iterate through events
        final_state = None
        last_state = initial_state

        for event in app.stream(initial_state, config):
            if "__interrupt__" in event:
                # Get the next nodes that will execute after interrupt
                snapshot = app.get_state(config)
                next_nodes = snapshot.next if hasattr(snapshot, 'next') and snapshot.next else ["unknown"]
                node_name = next_nodes[0] if next_nodes else "unknown"

                logger.info(f"\n=== INTERRUPT before {node_name} ===")
                print(f"\n{'='*60}")
                print(f"About to execute: {node_name}")
                print(f"Current state: {len(last_state.get('news_articles', []))} articles, "
                      f"{len(last_state.get('specialist_reports', {}))} specialist reports")
                print(f"{'='*60}")

                user_input = input("\nProceed? (y/n/skip): ").strip().lower()

                if user_input == 'n':
                    logger.info("User aborted workflow")
                    break
                elif user_input == 'skip':
                    logger.info(f"User skipped {node_name}")
                    continue
                # Otherwise continue
            else:
                # Regular event, track state
                for key, value in event.items():
                    if key != '__interrupt__':
                        final_state = value
                        last_state = value

        # Update RL Q-table if enabled
        if use_rl_patterns and rl_selector and final_state:
            _update_rl_qtable(rl_selector, rl_state_features, final_state,
                            enable_reflection, enable_cot)

        return final_state
    else:
        # Production mode: run to completion
        final_state = app.invoke(initial_state, config)

        # Update RL Q-table if enabled
        if use_rl_patterns and rl_selector and final_state:
            _update_rl_qtable(rl_selector, rl_state_features, final_state,
                            enable_reflection, enable_cot)

        return final_state


def _update_rl_qtable(rl_selector, state_features, final_state,
                     enable_reflection, enable_cot):
    """Update RL Q-table based on outcome."""
    try:
        # Calculate reward
        tokens_used = final_state.get('metadata', {}).get('total_tokens', 10000)
        final_analysis = final_state.get('final_analysis', {})

        reward = rl_selector.calculate_reward(
            final_analysis=final_analysis,
            tokens_used=tokens_used,
            patterns_used={
                'enable_reflection': enable_reflection,
                'enable_cot': enable_cot
            }
        )

        # Update Q-table
        action = (enable_reflection, enable_cot)
        rl_selector.update(state_features, action, reward)

        logger.info(f"[RL] Q-table updated with reward: {reward:.3f}")

    except Exception as e:
        logger.error(f"[RL] Error updating Q-table: {e}")
