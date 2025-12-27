"""
Tests for Chain-of-Thought agent.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock

from src.agents.cot_agent import ChainOfThoughtAgent, CoTResult, CoTStep


class TestChainOfThoughtAgent:
    """Test ChainOfThoughtAgent functionality."""
    
    @patch('src.agents.cot_agent.LLMEngine')
    def test_cot_generates_all_steps(self, mock_engine_class):
        """Test that CoT generates all 6 reasoning steps."""
        mock_engine = MagicMock()
        
        # Mock reasoning steps response
        steps_response = {
            "steps": [
                {
                    "step": 1,
                    "heading": "Understanding the Query",
                    "reasoning": "The query asks about semiconductor supply chain risks in Asia",
                    "key_insights": ["Focus on semiconductors", "Geographic: Asia"]
                },
                {
                    "step": 2,
                    "heading": "Identifying Relevant Risk Categories",
                    "reasoning": "Main categories: supply issues, geopolitical, natural disaster",
                    "key_insights": ["Multiple risk types", "High complexity"]
                },
                {
                    "step": 3,
                    "heading": "Analyzing Available Information",
                    "reasoning": "Articles show factory shutdowns and trade restrictions",
                    "key_insights": ["Factory closures confirmed", "Trade tensions rising"]
                },
                {
                    "step": 4,
                    "heading": "Assessing Impact and Severity",
                    "reasoning": "Critical impact on global electronics supply",
                    "key_insights": ["High severity", "Global impact"]
                },
                {
                    "step": 5,
                    "heading": "Identifying Cascading Effects",
                    "reasoning": "Will affect automotive, consumer electronics, medical devices",
                    "key_insights": ["Wide downstream impact", "Multiple sectors affected"]
                },
                {
                    "step": 6,
                    "heading": "Formulating Recommendations",
                    "reasoning": "Need supplier diversification and inventory buffers",
                    "key_insights": ["Diversification critical", "Increase safety stock"]
                }
            ],
            "final_conclusion": "High-severity supply chain risk requiring immediate action"
        }
        
        # Mock synthesis response
        synthesis_response = {
            "summary": "Critical semiconductor supply chain disruption",
            "risk_level": "high",
            "key_findings": ["Finding 1", "Finding 2"],
            "recommendations": ["Rec 1", "Rec 2"],
            "priority_actions": ["Action 1"],
            "reasoning_chain": "Step-by-step analysis shows critical risk"
        }
        
        mock_engine.invoke_with_json.side_effect = [steps_response, synthesis_response]
        mock_engine_class.return_value = mock_engine
        
        agent = ChainOfThoughtAgent(llm_engine=mock_engine)
        result = agent.analyze_with_cot("semiconductor risks asia")
        
        assert len(result.steps) == 6
        assert result.final_conclusion != ""
        assert result.reasoning_quality in ["clear", "needs_improvement", "excellent"]
        assert result.full_analysis["risk_level"] == "high"
    
    @patch('src.agents.cot_agent.LLMEngine')
    def test_cot_quality_assessment(self, mock_engine_class):
        """Test reasoning quality assessment."""
        mock_engine = MagicMock()
        
        # Good quality steps (long reasoning)
        good_steps = {
            "steps": [
                {
                    "step": i,
                    "heading": f"Step {i}",
                    "reasoning": "x" * 200,  # Long reasoning
                    "key_insights": ["insight"]
                }
                for i in range(1, 7)
            ],
            "final_conclusion": "Conclusion"
        }
        
        mock_engine.invoke_with_json.side_effect = [good_steps, {}]
        mock_engine_class.return_value = mock_engine
        
        agent = ChainOfThoughtAgent(llm_engine=mock_engine)
        result = agent.analyze_with_cot("test")
        
        assert result.reasoning_quality == "excellent"
    
    @patch('src.agents.cot_agent.LLMEngine')
    def test_cot_with_articles(self, mock_engine_class):
        """Test that CoT incorporates article information."""
        mock_engine = MagicMock()
        
        steps_response = {
            "steps": [
                {
                    "step": i,
                    "heading": f"Step {i}",
                    "reasoning": "Reasoning",
                    "key_insights": []
                }
                for i in range(1, 7)
            ],
            "final_conclusion": "Conclusion"
        }
        
        mock_engine.invoke_with_json.side_effect = [steps_response, {}]
        mock_engine_class.return_value = mock_engine
        
        agent = ChainOfThoughtAgent(llm_engine=mock_engine)
        
        articles = [
            {"title": "Test article", "description": "Description", "source": {"name": "Source"}}
        ]
        
        result = agent.analyze_with_cot("query", articles=articles)
        
        # Check that articles were included in prompt
        calls = mock_engine.invoke_with_json.call_args_list
        first_call_prompt = calls[0][0][0]
        assert "article" in first_call_prompt.lower()
    
    @patch('src.agents.cot_agent.LLMEngine')
    def test_cot_handles_failure(self, mock_engine_class):
        """Test that CoT handles LLM failures gracefully."""
        mock_engine = MagicMock()
        mock_engine.invoke_with_json.side_effect = Exception("LLM error")
        mock_engine_class.return_value = mock_engine
        
        agent = ChainOfThoughtAgent(llm_engine=mock_engine)
        result = agent.analyze_with_cot("query")
        
        # Should return minimal result without crashing
        assert len(result.steps) == 0
        assert "failed" in result.final_conclusion.lower()
        assert result.reasoning_quality == "needs_improvement"
    
    @patch('src.agents.cot_agent.LLMEngine')
    def test_cot_with_risk_categories(self, mock_engine_class):
        """Test CoT with pre-identified risk categories."""
        mock_engine = MagicMock()
        
        steps_response = {
            "steps": [{"step": i, "heading": f"Step {i}", "reasoning": "x", "key_insights": []} 
                     for i in range(1, 7)],
            "final_conclusion": "Conclusion"
        }
        
        mock_engine.invoke_with_json.side_effect = [steps_response, {}]
        mock_engine_class.return_value = mock_engine
        
        agent = ChainOfThoughtAgent(llm_engine=mock_engine)
        
        risk_categories = ["facility_incident", "supply_issues"]
        result = agent.analyze_with_cot("query", risk_categories=risk_categories)
        
        # Check that risk categories were included in prompt
        calls = mock_engine.invoke_with_json.call_args_list
        first_call_prompt = calls[0][0][0]
        assert "facility_incident" in first_call_prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
