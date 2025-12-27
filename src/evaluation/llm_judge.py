"""
LLM Judge - Quality assessment using LLM-as-judge pattern.
Evaluates relevance, accuracy, and actionability of analysis outputs.
"""

import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from ..llm_engine import LLMEngine
from ..utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class JudgeScore:
    """Individual scoring dimension."""
    dimension: str
    score: float  # 0-10
    reasoning: str


@dataclass
class JudgeResult:
    """Complete evaluation result from LLM judge."""
    overall_score: float  # 0-10
    dimension_scores: List[JudgeScore]
    passes_threshold: bool
    feedback: str
    strengths: List[str]
    weaknesses: List[str]


class LLMJudge:
    """
    LLM-as-judge evaluator for quality assessment.
    Evaluates outputs on relevance, accuracy, and actionability.
    """
    
    def __init__(self, llm_engine: Optional[LLMEngine] = None):
        """
        Initialize LLM judge.
        
        Args:
            llm_engine: LLM engine instance (defaults to creating judge engine)
        """
        self.llm = llm_engine or LLMEngine(role="judge")
        self.passing_threshold = 7.0  # Minimum score to pass
        
    def evaluate_analysis(self, query: str, analysis: Dict[str, Any], 
                         articles: Optional[List[Dict]] = None) -> JudgeResult:
        """
        Evaluate supply chain risk analysis quality.
        
        Args:
            query: Original user query
            analysis: Complete analysis output
            articles: Optional list of source articles
            
        Returns:
            JudgeResult with scores and feedback
        """
        prompt = self._build_evaluation_prompt(query, analysis, articles)
        
        try:
            result = self.llm.invoke_with_json(prompt, max_retries=3)
            return self._parse_judge_result(result)
        except Exception as e:
            logger.error(f"LLM judge evaluation failed: {e}")
            return JudgeResult(
                overall_score=5.0,
                dimension_scores=[],
                passes_threshold=False,
                feedback=f"Evaluation failed: {str(e)}",
                strengths=[],
                weaknesses=["Could not complete evaluation"]
            )
    
    def _build_evaluation_prompt(self, query: str, analysis: Dict[str, Any],
                                 articles: Optional[List[Dict]]) -> str:
        """Build evaluation prompt for LLM judge."""
        articles_summary = ""
        if articles:
            articles_summary = "\n\nSource Articles:\n"
            for i, article in enumerate(articles[:3], 1):
                articles_summary += f"{i}. {article.get('title', 'N/A')}\n"
        
        prompt = f"""You are an expert evaluator assessing the quality of supply chain risk analysis.

USER QUERY: {query}

ANALYSIS OUTPUT:
{json.dumps(analysis, indent=2)}
{articles_summary}

Evaluate this analysis on the following dimensions (score each 0-10):

1. RELEVANCE: Does the analysis directly address the user's query?
2. ACCURACY: Are the risk assessments and categorizations appropriate?
3. ACTIONABILITY: Are the recommendations specific and implementable?
4. COMPLETENESS: Does it cover all important aspects?
5. COHERENCE: Is the analysis well-structured and logical?

Output MUST be valid JSON in this exact format:
{{
    "dimension_scores": [
        {{"dimension": "relevance", "score": 8.5, "reasoning": "..."}},
        {{"dimension": "accuracy", "score": 7.0, "reasoning": "..."}},
        {{"dimension": "actionability", "score": 9.0, "reasoning": "..."}},
        {{"dimension": "completeness", "score": 8.0, "reasoning": "..."}},
        {{"dimension": "coherence", "score": 8.5, "reasoning": "..."}}
    ],
    "strengths": ["strength1", "strength2"],
    "weaknesses": ["weakness1", "weakness2"],
    "overall_feedback": "Detailed feedback on the analysis quality..."
}}

Only output the JSON, nothing else."""
        
        return prompt
    
    def _parse_judge_result(self, result: Dict[str, Any]) -> JudgeResult:
        """Parse LLM judge output into JudgeResult."""
        dimension_scores = []
        total_score = 0.0
        
        for dim_data in result.get("dimension_scores", []):
            score_obj = JudgeScore(
                dimension=dim_data["dimension"],
                score=float(dim_data["score"]),
                reasoning=dim_data["reasoning"]
            )
            dimension_scores.append(score_obj)
            total_score += score_obj.score
        
        overall_score = total_score / len(dimension_scores) if dimension_scores else 0.0
        
        return JudgeResult(
            overall_score=overall_score,
            dimension_scores=dimension_scores,
            passes_threshold=overall_score >= self.passing_threshold,
            feedback=result.get("overall_feedback", ""),
            strengths=result.get("strengths", []),
            weaknesses=result.get("weaknesses", [])
        )
    
    def evaluate_specialist_output(self, domain: str, output: Dict[str, Any],
                                   query: str) -> JudgeResult:
        """
        Evaluate individual specialist output.
        
        Args:
            domain: Specialist domain (logistics, manufacturing, etc.)
            output: Specialist output dictionary
            query: Original query
            
        Returns:
            JudgeResult
        """
        prompt = f"""You are evaluating a {domain} specialist's supply chain risk analysis.

QUERY: {query}

SPECIALIST OUTPUT:
{json.dumps(output, indent=2)}

Evaluate this specialist analysis on:
1. DOMAIN_EXPERTISE: Does it show appropriate {domain} knowledge?
2. RISK_IDENTIFICATION: Are risks properly identified and assessed?
3. ACTIONABILITY: Are recommendations specific to {domain}?

Output MUST be valid JSON:
{{
    "dimension_scores": [
        {{"dimension": "domain_expertise", "score": 8.0, "reasoning": "..."}},
        {{"dimension": "risk_identification", "score": 7.5, "reasoning": "..."}},
        {{"dimension": "actionability", "score": 8.5, "reasoning": "..."}}
    ],
    "strengths": ["strength1"],
    "weaknesses": ["weakness1"],
    "overall_feedback": "..."
}}"""
        
        try:
            result = self.llm.invoke_with_json(prompt, max_retries=3)
            return self._parse_judge_result(result)
        except Exception as e:
            logger.error(f"Specialist evaluation failed: {e}")
            return JudgeResult(
                overall_score=5.0,
                dimension_scores=[],
                passes_threshold=False,
                feedback=f"Evaluation failed: {str(e)}",
                strengths=[],
                weaknesses=[]
            )
    
    def check_business_criteria(self, analysis: Dict[str, Any], 
                                response_time: float) -> Dict[str, bool]:
        """
        Check if analysis meets business success criteria.
        
        Args:
            analysis: Complete analysis output
            response_time: Time taken to generate analysis (seconds)
            
        Returns:
            Dict of criterion name -> pass/fail
        """
        criteria = {}
        
        # Response time < 30 seconds
        criteria["response_time"] = response_time < 30.0
        
        # Has actionable recommendations
        recommendations = []
        if isinstance(analysis, dict):
            # Extract recommendations from all specialists
            for key, value in analysis.items():
                if isinstance(value, dict) and "recommendations" in value:
                    recommendations.extend(value["recommendations"])
        
        criteria["actionable_recommendations"] = len(recommendations) > 0
        
        # Has risk identification (at least one risk category)
        has_risks = False
        if isinstance(analysis, dict):
            for key, value in analysis.items():
                if isinstance(value, dict) and "risk_assessment" in value:
                    has_risks = True
                    break
        
        criteria["risk_identification"] = has_risks
        
        return criteria
