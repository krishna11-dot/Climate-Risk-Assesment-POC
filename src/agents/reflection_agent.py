"""
Reflection Agent - Implements reflection pattern for self-improvement.
Analyzes initial outputs for blind spots and generates improved versions.
"""

import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from ..llm_engine import LLMEngine
from ..utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class ReflectionResult:
    """Result of reflection process."""
    critique: str
    blind_spots: List[str]
    improvements: List[str]
    improved_analysis: Dict[str, Any]
    confidence_score: float  # 0-10


class ReflectionAgent:
    """
    Reflection agent that critiques and improves analysis outputs.
    Implements the reflection pattern for iterative improvement.
    """
    
    def __init__(self, llm_engine: Optional[LLMEngine] = None):
        """
        Initialize reflection agent.
        
        Args:
            llm_engine: LLM engine instance (defaults to reflection engine)
        """
        self.llm = llm_engine or LLMEngine(role="reflection")
        self.enabled = True
        
    def reflect(self, query: str, initial_analysis: Dict[str, Any],
                articles: Optional[List[Dict]] = None) -> ReflectionResult:
        """
        Perform reflection on initial analysis.
        
        Args:
            query: Original user query
            initial_analysis: Initial analysis to reflect on
            articles: Optional source articles
            
        Returns:
            ReflectionResult with critique and improved analysis
        """
        if not self.enabled:
            logger.info("Reflection disabled, returning original analysis")
            return ReflectionResult(
                critique="Reflection disabled",
                blind_spots=[],
                improvements=[],
                improved_analysis=initial_analysis,
                confidence_score=7.0
            )
        
        try:
            # Step 1: Generate critique
            critique_result = self._generate_critique(query, initial_analysis, articles)
            
            # Step 2: Generate improved analysis
            improved = self._generate_improvement(
                query, 
                initial_analysis,
                critique_result,
                articles
            )
            
            return ReflectionResult(
                critique=critique_result["critique"],
                blind_spots=critique_result["blind_spots"],
                improvements=critique_result["improvements"],
                improved_analysis=improved,
                confidence_score=critique_result.get("confidence", 8.0)
            )
            
        except Exception as e:
            logger.error(f"Reflection failed: {e}")
            return ReflectionResult(
                critique="Reflection process failed",
                blind_spots=[],
                improvements=[],
                improved_analysis=initial_analysis,
                confidence_score=5.0
            )
    
    def _generate_critique(self, query: str, analysis: Dict[str, Any],
                          articles: Optional[List[Dict]]) -> Dict[str, Any]:
        """Generate critique of initial analysis."""
        articles_context = ""
        if articles:
            articles_context = "\n\nAvailable Source Articles:\n"
            for i, article in enumerate(articles[:5], 1):
                articles_context += f"{i}. {article.get('title', 'N/A')}\n"
                articles_context += f"   Summary: {article.get('description', 'N/A')[:150]}...\n"
        
        prompt = f"""You are a critical evaluator performing reflection on a supply chain risk analysis.

USER QUERY: {query}

INITIAL ANALYSIS:
{json.dumps(analysis, indent=2)}
{articles_context}

Your task is to critique this analysis by identifying:
1. BLIND SPOTS: What important aspects were missed or overlooked?
2. LOGICAL ERRORS: Are there any inconsistencies or faulty reasoning?
3. GAPS: What additional information would strengthen the analysis?
4. IMPROVEMENTS: Specific ways to enhance the analysis quality

Be constructive but critical. Focus on substantive issues, not formatting.

Output MUST be valid JSON in this exact format:
{{
    "critique": "Overall assessment of the analysis quality and main issues...",
    "blind_spots": [
        "Specific blind spot 1",
        "Specific blind spot 2"
    ],
    "improvements": [
        "Specific improvement suggestion 1",
        "Specific improvement suggestion 2",
        "Specific improvement suggestion 3"
    ],
    "confidence": 8.5
}}

Only output the JSON, nothing else."""
        
        result = self.llm.invoke_with_json(prompt, max_retries=3)
        return result
    
    def _generate_improvement(self, query: str, original: Dict[str, Any],
                             critique: Dict[str, Any],
                             articles: Optional[List[Dict]]) -> Dict[str, Any]:
        """Generate improved analysis based on critique."""
        articles_context = ""
        if articles:
            articles_context = "\n\nSource Articles:\n"
            for i, article in enumerate(articles[:5], 1):
                articles_context += f"{i}. {article.get('title', 'N/A')}\n"
        
        prompt = f"""You are improving a supply chain risk analysis based on reflection critique.

ORIGINAL QUERY: {query}

ORIGINAL ANALYSIS:
{json.dumps(original, indent=2)}

CRITIQUE AND IDENTIFIED ISSUES:
{json.dumps(critique, indent=2)}
{articles_context}

Your task: Generate an IMPROVED analysis that:
1. Addresses all blind spots identified in the critique
2. Fixes logical errors and inconsistencies
3. Incorporates the improvement suggestions
4. Maintains all good aspects of the original
5. Uses information from source articles where relevant

The improved analysis should have the same structure as the original but with enhanced quality.

Output MUST be valid JSON matching the original structure with improvements incorporated.
Output only the JSON, nothing else."""
        
        improved = self.llm.invoke_with_json(prompt, max_retries=3)
        
        # Ensure improved analysis has same top-level structure
        if not improved:
            logger.warning("Improvement generation failed, returning original")
            return original
        
        return improved
    
    def set_enabled(self, enabled: bool):
        """Enable or disable reflection."""
        self.enabled = enabled
        logger.info(f"Reflection {'enabled' if enabled else 'disabled'}")
