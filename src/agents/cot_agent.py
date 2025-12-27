"""
Chain-of-Thought Agent - Implements step-by-step reasoning pattern.
Forces structured, transparent reasoning for complex queries.
"""

import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from ..llm_engine import LLMEngine
from ..utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class CoTStep:
    """Individual step in chain-of-thought reasoning."""
    step_number: int
    heading: str
    content: str
    key_insights: List[str]


@dataclass
class CoTResult:
    """Result of chain-of-thought reasoning."""
    steps: List[CoTStep]
    final_conclusion: str
    reasoning_quality: str  # "clear", "needs_improvement", "excellent"
    full_analysis: Dict[str, Any]


class ChainOfThoughtAgent:
    """
    Chain-of-Thought agent for structured step-by-step reasoning.
    Uses 6-step framework for complex supply chain risk analysis.
    """
    
    def __init__(self, llm_engine: Optional[LLMEngine] = None):
        """
        Initialize CoT agent.

        Args:
            llm_engine: LLM engine instance (defaults to cot engine)
        """
        self.llm = llm_engine or LLMEngine(role="cot")
        
        self.cot_framework = [
            {
                "step": 1,
                "heading": "Understanding the Query",
                "goal": "Break down what the user is asking and identify key terms"
            },
            {
                "step": 2,
                "heading": "Identifying Relevant Risk Categories",
                "goal": "Determine which risk categories apply to this situation"
            },
            {
                "step": 3,
                "heading": "Analyzing Available Information",
                "goal": "Examine source data and news articles for relevant facts"
            },
            {
                "step": 4,
                "heading": "Assessing Impact and Severity",
                "goal": "Evaluate the potential impact on supply chains"
            },
            {
                "step": 5,
                "heading": "Identifying Cascading Effects",
                "goal": "Consider secondary and tertiary impacts"
            },
            {
                "step": 6,
                "heading": "Formulating Recommendations",
                "goal": "Develop specific, actionable mitigation strategies"
            }
        ]
    
    def analyze_with_cot(self, query: str, articles: Optional[List[Dict]] = None,
                        risk_categories: Optional[List[str]] = None) -> CoTResult:
        """
        Perform analysis using chain-of-thought reasoning.
        
        Args:
            query: User query
            articles: Optional source articles
            risk_categories: Optional pre-identified risk categories
            
        Returns:
            CoTResult with step-by-step reasoning
        """
        try:
            # Generate reasoning steps
            steps_result = self._generate_reasoning_steps(query, articles, risk_categories)

            # Validate steps_result is a dict
            if not isinstance(steps_result, dict):
                logger.error(f"Expected dict from _generate_reasoning_steps but got {type(steps_result).__name__}")
                raise ValueError("Invalid steps_result type")

            # Generate final analysis
            final_analysis = self._synthesize_analysis(query, steps_result, articles)

            # Parse steps
            cot_steps = self._parse_steps(steps_result)

            return CoTResult(
                steps=cot_steps,
                final_conclusion=steps_result.get("final_conclusion", ""),
                reasoning_quality=self._assess_reasoning_quality(steps_result),
                full_analysis=final_analysis
            )
            
        except Exception as e:
            logger.error(f"CoT reasoning failed: {e}", exc_info=True)
            # Return minimal result on failure
            return CoTResult(
                steps=[],
                final_conclusion="Chain-of-thought reasoning failed",
                reasoning_quality="needs_improvement",
                full_analysis={}
            )
    
    def _generate_reasoning_steps(self, query: str, articles: Optional[List[Dict]],
                                  risk_categories: Optional[List[str]]) -> Dict[str, Any]:
        """Generate step-by-step reasoning."""
        articles_context = ""
        if articles:
            articles_context = "\n\nAVAILABLE SOURCE ARTICLES:\n"
            article_num = 1
            for article in articles[:5]:
                # Skip non-dict items
                if not isinstance(article, dict):
                    logger.warning(f"Skipping non-dict article: {type(article).__name__}")
                    continue
                articles_context += f"\nArticle {article_num}:\n"
                articles_context += f"Title: {article.get('title', 'N/A')}\n"
                articles_context += f"Description: {article.get('description', 'N/A')}\n"

                # Handle source field (could be dict or string)
                source = article.get('source', {})
                if isinstance(source, dict):
                    source_name = source.get('name', 'N/A')
                else:
                    source_name = str(source) if source else 'N/A'
                articles_context += f"Source: {source_name}\n"
                article_num += 1
        
        risk_context = ""
        if risk_categories:
            risk_context = f"\n\nIDENTIFIED RISK CATEGORIES: {', '.join(risk_categories)}\n"
        
        framework_description = "\n".join([
            f"Step {item['step']}: {item['heading']}\nGoal: {item['goal']}"
            for item in self.cot_framework
        ])
        
        prompt = f"""You are performing structured Chain-of-Thought reasoning for supply chain risk analysis.

USER QUERY: {query}
{risk_context}
{articles_context}

Follow this 6-step reasoning framework:

{framework_description}

For each step, think carefully and explicitly state your reasoning.
Show your work - explain HOW you reach each conclusion.

Output MUST be valid JSON in this exact format:
{{
    "steps": [
        {{
            "step": 1,
            "heading": "Understanding the Query",
            "reasoning": "Detailed reasoning for this step...",
            "key_insights": ["insight 1", "insight 2"]
        }},
        {{
            "step": 2,
            "heading": "Identifying Relevant Risk Categories",
            "reasoning": "Detailed reasoning...",
            "key_insights": ["insight 1", "insight 2"]
        }},
        ... (continue for all 6 steps)
    ],
    "final_conclusion": "Overall conclusion based on the step-by-step analysis..."
}}

Be thorough and explicit in your reasoning. Output only the JSON."""
        
        result = self.llm.invoke_with_json(prompt, max_retries=3)
        return result
    
    def _synthesize_analysis(self, query: str, steps_result: Dict[str, Any],
                            articles: Optional[List[Dict]]) -> Dict[str, Any]:
        """Synthesize final analysis from CoT steps."""
        steps_summary = ""
        if "steps" in steps_result and isinstance(steps_result["steps"], list):
            steps_summary = "\n\n".join([
                f"Step {s['step']}: {s['heading']}\n{s.get('reasoning', '')}"
                for s in steps_result["steps"]
                if isinstance(s, dict)
            ])
        
        prompt = f"""Based on this Chain-of-Thought reasoning, generate a comprehensive supply chain risk analysis.

ORIGINAL QUERY: {query}

REASONING STEPS:
{steps_summary}

FINAL CONCLUSION:
{steps_result.get('final_conclusion', '')}

Generate a structured analysis with:
- Overall risk assessment
- Key findings from the reasoning
- Specific recommendations
- Priority actions

Output MUST be valid JSON:
{{
    "summary": "Executive summary...",
    "risk_level": "high|medium|low",
    "key_findings": ["finding1", "finding2", "finding3"],
    "recommendations": ["rec1", "rec2", "rec3"],
    "priority_actions": ["action1", "action2"],
    "reasoning_chain": "Brief summary of how we reached this conclusion..."
}}"""
        
        final = self.llm.invoke_with_json(prompt, max_retries=3)
        return final
    
    def _parse_steps(self, steps_result: Dict[str, Any]) -> List[CoTStep]:
        """Parse steps into CoTStep objects."""
        cot_steps = []

        steps = steps_result.get("steps", [])
        if not isinstance(steps, list):
            logger.warning(f"Expected list for 'steps' but got {type(steps).__name__}")
            return cot_steps

        for step_data in steps:
            if not isinstance(step_data, dict):
                continue
            cot_step = CoTStep(
                step_number=step_data.get("step", 0),
                heading=step_data.get("heading", ""),
                content=step_data.get("reasoning", ""),
                key_insights=step_data.get("key_insights", [])
            )
            cot_steps.append(cot_step)

        return cot_steps
    
    def _assess_reasoning_quality(self, steps_result: Dict[str, Any]) -> str:
        """Assess quality of reasoning."""
        if not steps_result or "steps" not in steps_result:
            return "needs_improvement"
        
        steps = steps_result["steps"]
        
        # Check if all steps present
        if len(steps) < 6:
            return "needs_improvement"
        
        # Check if steps have sufficient content
        avg_length = sum(len(s.get("reasoning", "")) for s in steps) / len(steps)
        
        if avg_length < 50:
            return "needs_improvement"
        elif avg_length > 150:
            return "excellent"
        else:
            return "clear"
