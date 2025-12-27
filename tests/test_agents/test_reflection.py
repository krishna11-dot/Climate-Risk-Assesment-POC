"""
Tests for reflection agent.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock

from src.agents.reflection_agent import ReflectionAgent, ReflectionResult


class TestReflectionAgent:
    """Test ReflectionAgent functionality."""
    
    @patch('src.agents.reflection_agent.LLMEngine')
    def test_reflection_improves_analysis(self, mock_engine_class):
        """Test that reflection generates improved analysis."""
        mock_engine = MagicMock()
        
        # Mock critique response
        critique_response = {
            "critique": "The analysis misses potential secondary effects on related industries",
            "blind_spots": [
                "No mention of impact on downstream manufacturers",
                "Missing consideration of alternative supply routes"
            ],
            "improvements": [
                "Add analysis of cascading effects",
                "Include geographic alternatives",
                "Assess timeline for recovery"
            ],
            "confidence": 8.0
        }
        
        # Mock improved analysis response
        improved_response = {
            "summary": "Enhanced analysis with secondary impacts",
            "findings": ["Finding 1", "Finding 2", "Finding 3"],
            "recommendations": ["Rec 1", "Rec 2", "Rec 3"],
            "cascading_effects": "Analysis of downstream impacts"
        }
        
        mock_engine.invoke_with_json.side_effect = [critique_response, improved_response]
        mock_engine_class.return_value = mock_engine
        
        agent = ReflectionAgent(llm_engine=mock_engine)
        
        initial_analysis = {
            "summary": "Basic analysis",
            "findings": ["Finding 1"]
        }
        
        result = agent.reflect("test query", initial_analysis)
        
        assert result.critique != ""
        assert len(result.blind_spots) > 0
        assert len(result.improvements) > 0
        assert result.improved_analysis != initial_analysis
        assert result.confidence_score > 0
    
    @patch('src.agents.reflection_agent.LLMEngine')
    def test_reflection_disabled(self, mock_engine_class):
        """Test that reflection can be disabled."""
        mock_engine = MagicMock()
        mock_engine_class.return_value = mock_engine
        
        agent = ReflectionAgent(llm_engine=mock_engine)
        agent.set_enabled(False)
        
        initial_analysis = {"summary": "Test"}
        result = agent.reflect("query", initial_analysis)
        
        # Should return original analysis unchanged
        assert result.improved_analysis == initial_analysis
        assert result.critique == "Reflection disabled"
    
    @patch('src.agents.reflection_agent.LLMEngine')
    def test_reflection_handles_failure_gracefully(self, mock_engine_class):
        """Test that reflection failures don't break the system."""
        mock_engine = MagicMock()
        mock_engine.invoke_with_json.side_effect = Exception("LLM error")
        mock_engine_class.return_value = mock_engine
        
        agent = ReflectionAgent(llm_engine=mock_engine)
        
        initial_analysis = {"summary": "Test"}
        result = agent.reflect("query", initial_analysis)
        
        # Should return original analysis on failure
        assert result.improved_analysis == initial_analysis
        assert "failed" in result.critique.lower()
    
    @patch('src.agents.reflection_agent.LLMEngine')
    def test_reflection_uses_articles_context(self, mock_engine_class):
        """Test that reflection incorporates article context."""
        mock_engine = MagicMock()
        
        critique_response = {
            "critique": "Good analysis",
            "blind_spots": [],
            "improvements": ["Use more article data"],
            "confidence": 7.0
        }
        
        improved_response = {"summary": "Improved with articles"}
        
        mock_engine.invoke_with_json.side_effect = [critique_response, improved_response]
        mock_engine_class.return_value = mock_engine
        
        agent = ReflectionAgent(llm_engine=mock_engine)
        
        articles = [
            {"title": "Test article", "description": "Test description"}
        ]
        
        result = agent.reflect("query", {}, articles=articles)
        
        # Verify invoke was called with articles context
        calls = mock_engine.invoke_with_json.call_args_list
        assert len(calls) > 0
        first_call_prompt = calls[0][0][0]
        assert "article" in first_call_prompt.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
