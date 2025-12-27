"""
Tests for LLM Engine module.
"""

import pytest
import os
from unittest.mock import Mock, patch, MagicMock

from src.llm_engine import LLMEngine, LLMEngineFactory


class TestLLMEngine:
    """Test LLM Engine functionality."""
    
    def test_engine_initialization_groq(self):
        """Test LLM engine initializes correctly with Groq provider."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "test_key"}):
            with patch("src.llm_engine.ChatGroq") as mock_groq:
                engine = LLMEngine(role="specialists")
                assert engine.role == "specialists"
                assert engine.token_usage["total_input"] == 0
                assert engine.token_usage["total_output"] == 0
    
    def test_engine_initialization_openrouter(self):
        """Test LLM engine initializes correctly with OpenRouter provider."""
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test_key"}):
            # Create a mock config with openrouter provider
            mock_config = {
                "models": {
                    "test_role": {
                        "provider": "openrouter",
                        "model": "google/gemini-pro",
                        "temperature": 0.7,
                        "max_tokens": 4000
                    }
                }
            }
            
            with patch.object(LLMEngine, "_load_config", return_value=mock_config):
                with patch("src.llm_engine.ChatOpenAI") as mock_openai:
                    engine = LLMEngine(role="test_role")
                    assert engine.role == "test_role"
    
    def test_missing_api_key_raises_error(self):
        """Test that missing API key raises appropriate error."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="API_KEY not found"):
                engine = LLMEngine(role="specialists")
    
    def test_unsupported_provider_raises_error(self):
        """Test that unsupported provider raises error."""
        mock_config = {
            "models": {
                "test_role": {
                    "provider": "unsupported_provider",
                    "model": "test-model",
                    "temperature": 0.7
                }
            }
        }
        
        with patch.object(LLMEngine, "_load_config", return_value=mock_config):
            with pytest.raises(ValueError, match="Unsupported provider"):
                engine = LLMEngine(role="test_role")
    
    def test_invoke_tracks_token_usage(self):
        """Test that invoke method tracks token usage."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "test_key"}):
            mock_llm = MagicMock()
            mock_response = MagicMock()
            mock_response.content = "Test response"
            mock_llm.invoke.return_value = mock_response
            
            with patch("src.llm_engine.ChatGroq", return_value=mock_llm):
                engine = LLMEngine(role="specialists")
                response = engine.invoke("Test prompt")
                
                assert response == "Test response"
                assert engine.token_usage["total_input"] > 0
                assert engine.token_usage["total_output"] > 0
    
    def test_invoke_with_json_success(self):
        """Test JSON parsing with valid JSON response."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "test_key"}):
            mock_llm = MagicMock()
            mock_response = MagicMock()
            mock_response.content = '{"result": "success", "score": 8.5}'
            mock_llm.invoke.return_value = mock_response
            
            with patch("src.llm_engine.ChatGroq", return_value=mock_llm):
                engine = LLMEngine(role="specialists")
                result = engine.invoke_with_json("Test prompt")
                
                assert result["result"] == "success"
                assert result["score"] == 8.5
    
    def test_invoke_with_json_retry_on_invalid(self):
        """Test retry logic when JSON parsing fails."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "test_key"}):
            mock_llm = MagicMock()
            
            # First call returns invalid JSON, second returns valid
            response1 = MagicMock()
            response1.content = "Not valid JSON"
            response2 = MagicMock()
            response2.content = '{"result": "success"}'
            
            mock_llm.invoke.side_effect = [response1, response2]
            
            with patch("src.llm_engine.ChatGroq", return_value=mock_llm):
                engine = LLMEngine(role="specialists")
                result = engine.invoke_with_json("Test prompt")
                
                assert result["result"] == "success"
                assert mock_llm.invoke.call_count == 2
    
    def test_extract_json_from_markdown(self):
        """Test extracting JSON from markdown code blocks."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "test_key"}):
            with patch("src.llm_engine.ChatGroq"):
                engine = LLMEngine(role="specialists")
                
                # Test with markdown code block
                markdown_json = '```json\n{"key": "value"}\n```'
                extracted = engine._extract_json(markdown_json)
                assert extracted == '{"key": "value"}'
                
                # Test with plain code block
                plain_json = '```\n{"key": "value"}\n```'
                extracted = engine._extract_json(plain_json)
                assert extracted == '{"key": "value"}'
    
    def test_token_usage_reset(self):
        """Test resetting token usage counters."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "test_key"}):
            with patch("src.llm_engine.ChatGroq"):
                engine = LLMEngine(role="specialists")
                
                # Manually set usage
                engine.token_usage["total_input"] = 100
                engine.token_usage["total_output"] = 50
                
                # Reset
                engine.reset_token_usage()
                
                assert engine.token_usage["total_input"] == 0
                assert engine.token_usage["total_output"] == 0


class TestLLMEngineFactory:
    """Test LLM Engine Factory."""
    
    def test_factory_create(self):
        """Test factory creates engine for role."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "test_key"}):
            with patch("src.llm_engine.ChatGroq"):
                engine = LLMEngineFactory.create("specialists")
                assert engine.role == "specialists"
    
    def test_factory_create_all(self):
        """Test factory creates all engines."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "test_key"}):
            with patch("src.llm_engine.ChatGroq"):
                engines = LLMEngineFactory.create_all()
                
                assert "supervisor" in engines
                assert "specialists" in engines
                assert "synthesis" in engines
                assert "judge" in engines
                assert "reflection" in engines


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
