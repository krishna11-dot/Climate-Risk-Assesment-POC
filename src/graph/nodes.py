"""
LangGraph workflow nodes.
Each node is a function that receives and returns AgentState.
"""

import sys
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
import json

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.graph.state import AgentState
from src.tools.news_retrieval import NewsRetrievalTool
from src.tools.risk_categorizer import RiskCategorizerTool
from src.agents.specialist_agents import create_specialist_agent
from src.context.manager import ContextManager
from src.llm_engine import LLMEngine
from config.prompts import SUPERVISOR_ROUTING_PROMPT, SYNTHESIS_PROMPT
from src.utils.logging_config import get_logger


logger = get_logger(__name__)


def news_retrieval_node(state: AgentState) -> AgentState:
    """
    Fetch news articles related to the query.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with news articles
    """
    logger.info("=== NEWS RETRIEVAL NODE ===")
    query = state['query']
    
    try:
        news_tool = NewsRetrievalTool()
        articles = news_tool.fetch_articles(query, max_articles=20)
        
        logger.info(f"Retrieved {len(articles)} articles")
        
        state['news_articles'] = articles
        state['metadata']['news_retrieval_success'] = True
        state['metadata']['articles_count'] = len(articles)
        
    except Exception as e:
        logger.error(f"News retrieval error: {e}", exc_info=True)
        state['errors'].append(f"News retrieval failed: {str(e)}")
        state['news_articles'] = []
        state['metadata']['news_retrieval_success'] = False
    
    return state


def risk_categorization_node(state: AgentState) -> AgentState:
    """
    Categorize articles into risk categories using rule-based keyword matching.
    NO LLM used here.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with categorized risks
    """
    logger.info("=== RISK CATEGORIZATION NODE ===")
    articles = state['news_articles']
    
    try:
        categorizer = RiskCategorizerTool()
        categorization_result = categorizer.categorize_articles(articles)
        
        state['categorized_risks'] = categorization_result['categorized_risks']
        state['risk_summary'] = categorization_result['risk_summary']
        
        logger.info(f"Categorized {categorization_result['categorized_count']} articles")
        logger.info(f"Risk summary: {categorization_result['risk_summary']['by_severity']}")
        
        state['metadata']['risk_categorization_success'] = True
        
    except Exception as e:
        logger.error(f"Risk categorization error: {e}", exc_info=True)
        state['errors'].append(f"Risk categorization failed: {str(e)}")
        state['categorized_risks'] = {}
        state['risk_summary'] = {}
        state['metadata']['risk_categorization_success'] = False
    
    return state


def supervisor_node(state: AgentState) -> AgentState:
    """
    Supervisor routing node.
    Decides which specialist agents to invoke based on risk severity.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with routing decisions
    """
    logger.info("=== SUPERVISOR NODE ===")
    
    try:
        risk_summary = state.get('risk_summary', {})
        categorized_risks = state.get('categorized_risks', {})
        
        # Simple rule-based routing (could use LLM for more complex logic)
        high_severity = risk_summary.get('by_severity', {}).get('high', 0)
        
        if high_severity >= 3:
            # High severity: use all specialists
            specialists = ['logistics', 'manufacturing', 'compliance', 'cybersecurity']
            route = 'all'
        elif high_severity >= 1:
            # Medium-high: use subset
            specialists = ['logistics', 'manufacturing']
            route = 'subset'
        else:
            # Low severity: minimal
            specialists = ['logistics']
            route = 'minimal'
        
        logger.info(f"Routing decision: {route} -> {specialists}")
        
        state['specialists_to_invoke'] = specialists
        state['next_action'] = 'specialists'
        state['metadata']['routing_decision'] = route
        
    except Exception as e:
        logger.error(f"Supervisor error: {e}", exc_info=True)
        # Default fallback
        state['specialists_to_invoke'] = ['logistics']
        state['next_action'] = 'specialists'
    
    return state


def logistics_specialist_node(state: AgentState) -> AgentState:
    """Logistics specialist analysis node."""
    logger.info("=== LOGISTICS SPECIALIST NODE ===")
    
    query = state['query']
    articles = state['news_articles']
    specialist_reports = state.get('specialist_reports', {})
    
    # Check if logistics specialist should run
    if 'logistics' not in state.get('specialists_to_invoke', []):
        logger.info("Logistics specialist not needed, skipping")
        return {'metadata': {'logistics_skipped': True}}  # Minimal update when skipped

    try:
        llm_engine = LLMEngine('analysis')
        context_manager = ContextManager()
        agent = create_specialist_agent('logistics', llm_engine, context_manager)

        context = {
            'articles': articles,
            'specialist_reports': specialist_reports
        }

        result = agent.execute_with_guardrails(query, context)

        logger.info("Logistics analysis complete")

        # Return only the fields being updated
        return {
            'specialist_reports': {'logistics': result},
            'metadata': {'logistics_validation_passed': result.get('metadata', {}).get('validation_passed', False)}
        }

    except Exception as e:
        logger.error(f"Logistics specialist error: {e}", exc_info=True)
        return {'errors': [f"Logistics specialist failed: {str(e)}"]}


def manufacturing_specialist_node(state: AgentState) -> AgentState:
    """Manufacturing specialist analysis node."""
    logger.info("=== MANUFACTURING SPECIALIST NODE ===")
    
    query = state['query']
    articles = state['news_articles']
    specialist_reports = state.get('specialist_reports', {})
    
    if 'manufacturing' not in state.get('specialists_to_invoke', []):
        logger.info("Manufacturing specialist not needed, skipping")
        return {'metadata': {'manufacturing_skipped': True}}  # Minimal update when skipped

    try:
        llm_engine = LLMEngine('analysis')
        context_manager = ContextManager()
        agent = create_specialist_agent('manufacturing', llm_engine, context_manager)

        context = {
            'articles': articles,
            'specialist_reports': specialist_reports
        }

        result = agent.execute_with_guardrails(query, context)

        logger.info("Manufacturing analysis complete")

        # Return only the fields being updated
        return {
            'specialist_reports': {'manufacturing': result},
            'metadata': {'manufacturing_validation_passed': result.get('metadata', {}).get('validation_passed', False)}
        }

    except Exception as e:
        logger.error(f"Manufacturing specialist error: {e}", exc_info=True)
        return {'errors': [f"Manufacturing specialist failed: {str(e)}"]}


def compliance_specialist_node(state: AgentState) -> AgentState:
    """Compliance specialist analysis node."""
    logger.info("=== COMPLIANCE SPECIALIST NODE ===")
    
    query = state['query']
    articles = state['news_articles']
    specialist_reports = state.get('specialist_reports', {})
    
    if 'compliance' not in state.get('specialists_to_invoke', []):
        logger.info("Compliance specialist not needed, skipping")
        return {'metadata': {'compliance_skipped': True}}  # Minimal update when skipped

    try:
        llm_engine = LLMEngine('analysis')
        context_manager = ContextManager()
        agent = create_specialist_agent('compliance', llm_engine, context_manager)

        context = {
            'articles': articles,
            'specialist_reports': specialist_reports
        }

        result = agent.execute_with_guardrails(query, context)

        logger.info("Compliance analysis complete")

        # Return only the fields being updated
        return {
            'specialist_reports': {'compliance': result},
            'metadata': {'compliance_validation_passed': result.get('metadata', {}).get('validation_passed', False)}
        }

    except Exception as e:
        logger.error(f"Compliance specialist error: {e}", exc_info=True)
        return {'errors': [f"Compliance specialist failed: {str(e)}"]}


def cybersecurity_specialist_node(state: AgentState) -> AgentState:
    """Cybersecurity specialist analysis node."""
    logger.info("=== CYBERSECURITY SPECIALIST NODE ===")
    
    query = state['query']
    articles = state['news_articles']
    specialist_reports = state.get('specialist_reports', {})
    
    if 'cybersecurity' not in state.get('specialists_to_invoke', []):
        logger.info("Cybersecurity specialist not needed, skipping")
        return {'metadata': {'cybersecurity_skipped': True}}  # Minimal update when skipped

    try:
        llm_engine = LLMEngine('analysis')
        context_manager = ContextManager()
        agent = create_specialist_agent('cybersecurity', llm_engine, context_manager)

        context = {
            'articles': articles,
            'specialist_reports': specialist_reports
        }

        result = agent.execute_with_guardrails(query, context)

        logger.info("Cybersecurity analysis complete")

        # Return only the fields being updated
        return {
            'specialist_reports': {'cybersecurity': result},
            'metadata': {'cybersecurity_validation_passed': result.get('metadata', {}).get('validation_passed', False)}
        }

    except Exception as e:
        logger.error(f"Cybersecurity specialist error: {e}", exc_info=True)
        return {'errors': [f"Cybersecurity specialist failed: {str(e)}"]}


def synthesis_node(state: AgentState) -> AgentState:
    """
    Synthesis node - combines all specialist reports into final analysis.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with final analysis
    """
    logger.info("=== SYNTHESIS NODE ===")
    
    query = state['query']
    specialist_reports = state.get('specialist_reports', {})
    categorized_risks = state.get('categorized_risks', {})
    
    try:
        llm_engine = LLMEngine('synthesis')
        context_manager = ContextManager()

        # Apply Chain-of-Thought if enabled (BEFORE synthesis)
        cot_reasoning = None
        if state.get('enable_cot', False):
            logger.info("Applying chain-of-thought pattern for structured reasoning")
            try:
                from src.agents.cot_agent import ChainOfThoughtAgent
                cot_agent = ChainOfThoughtAgent()

                articles = state.get('news_articles', [])
                cot_result = cot_agent.analyze_with_cot(query, articles)

                cot_reasoning = {
                    'steps': [
                        {'step_number': s.step_number, 'heading': s.heading,
                         'content': s.content, 'key_insights': s.key_insights}
                        for s in cot_result.steps
                    ],
                    'final_conclusion': cot_result.final_conclusion,
                    'reasoning_quality': cot_result.reasoning_quality
                }
                state['cot_reasoning'] = cot_reasoning
                logger.info(f"Chain-of-thought complete - {len(cot_result.steps)} steps")

            except Exception as e:
                logger.error(f"Chain-of-thought error: {e}", exc_info=True)
                logger.warning("Continuing without CoT reasoning")

        # Prepare context
        context = context_manager.prepare_synthesis_context(
            query, specialist_reports, categorized_risks
        )

        # Format synthesis prompt (add CoT if available)
        cot_context = f"\n\nCoT Reasoning:\n{json.dumps(cot_reasoning, indent=2)}\n" if cot_reasoning else ""
        prompt = SYNTHESIS_PROMPT.format(
            query=query,
            specialist_reports=json.dumps(specialist_reports, indent=2),
            categorized_risks=json.dumps(categorized_risks, indent=2)
        ) + cot_context

        # Invoke LLM with retry logic
        result = llm_engine.invoke_with_json(prompt)

        # Apply reflection if enabled
        if state.get('enable_reflection', False):
            logger.info("Applying reflection pattern to improve analysis")
            try:
                from src.agents.reflection_agent import ReflectionAgent
                reflection_agent = ReflectionAgent()

                articles = state.get('news_articles', [])
                reflection_result = reflection_agent.reflect(query, result, articles)

                # Store reflection results
                state['reflection_critique'] = {
                    'critique': reflection_result.critique,
                    'blind_spots': reflection_result.blind_spots,
                    'improvements': reflection_result.improvements,
                    'confidence_score': reflection_result.confidence_score
                }

                # Use improved analysis
                result = reflection_result.improved_analysis
                logger.info("Reflection complete - analysis improved")

            except Exception as e:
                logger.error(f"Reflection error: {e}", exc_info=True)
                logger.warning("Continuing with original analysis")

        state['final_analysis'] = result
        state['metadata']['synthesis_complete'] = True
        state['metadata']['reflection_applied'] = state.get('enable_reflection', False)
        state['metadata']['end_time'] = datetime.now().isoformat()

        logger.info("Synthesis complete")
        
    except Exception as e:
        logger.error(f"Synthesis error: {e}", exc_info=True)
        state['errors'].append(f"Synthesis failed: {str(e)}")
        
        # Fallback synthesis
        state['final_analysis'] = {
            'overall_risk_level': 'medium',
            'executive_summary': f"Analysis completed for: {query}. Review specialist reports for details.",
            'critical_findings': [f"Error in synthesis: {str(e)}"],
            'prioritized_recommendations': [],
            'fallback': True
        }
    
    return state
