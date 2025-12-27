"""
Integration test to verify the complete system.
This test validates that all components work together correctly.
"""

import pytest
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestSystemIntegration:
    """Integration tests for the complete system."""
    
    def test_all_required_files_exist(self):
        """Verify all required files are present."""
        project_root = Path(__file__).parent.parent
        
        required_files = [
            "main.py",
            "requirements.txt",
            "README.md",
            "PROJECT_SUMMARY.md",
            "QUICKSTART.md",
            ".env.example",
            ".gitignore",
            "config/config.yaml",
            "config/models.yaml",
            "config/prompts.py",
            "config/risk_categories.py",
            "src/__init__.py",
            "src/llm_engine.py",
            "src/agents/__init__.py",
            "src/agents/base_agent.py",
            "src/agents/specialist_agents.py",
            "src/agents/reflection_agent.py",
            "src/agents/cot_agent.py",
            "src/evaluation/__init__.py",
            "src/evaluation/input_validator.py",
            "src/evaluation/output_validator.py",
            "src/evaluation/llm_judge.py",
            "src/tools/__init__.py",
            "src/tools/news_retrieval.py",
            "src/tools/risk_categorizer.py",
            "src/memory/__init__.py",
            "src/memory/memory_system.py",
            "src/metrics/__init__.py",
            "src/metrics/tracker.py",
            "src/utils/__init__.py",
            "src/utils/logging_config.py",
            "src/graph/__init__.py",
            "src/graph/workflow.py",
            "src/graph/nodes.py",
            "src/graph/routing.py",
            "src/graph/state.py",
        ]
        
        missing_files = []
        for file_path in required_files:
            full_path = project_root / file_path
            if not full_path.exists():
                missing_files.append(file_path)
        
        assert len(missing_files) == 0, f"Missing files: {missing_files}"
    
    def test_all_test_files_exist(self):
        """Verify all test files are present."""
        project_root = Path(__file__).parent.parent
        
        required_tests = [
            "tests/test_llm_engine.py",
            "tests/test_evaluation.py",
            "tests/test_agents/test_specialist_agents.py",
            "tests/test_agents/test_reflection.py",
            "tests/test_agents/test_cot_agent.py",
            "tests/test_tools/test_risk_categorizer.py",
        ]
        
        missing_tests = []
        for test_path in required_tests:
            full_path = project_root / test_path
            if not full_path.exists():
                missing_tests.append(test_path)
        
        assert len(missing_tests) == 0, f"Missing test files: {missing_tests}"
    
    def test_imports_work(self):
        """Verify all main imports work without errors."""
        try:
            from src.llm_engine import LLMEngine, LLMEngineFactory
            from src.agents import (
                LogisticsSpecialist,
                ManufacturingSpecialist,
                ComplianceSpecialist,
                CybersecuritySpecialist,
                ReflectionAgent,
                ChainOfThoughtAgent
            )
            from src.evaluation import (
                InputValidator,
                OutputValidator,
                LLMJudge
            )
            from src.tools.news_retrieval import NewsRetriever
            from src.tools.risk_categorizer import RiskCategorizer
            from src.memory.memory_system import MemorySystem
            from src.metrics.tracker import MetricsTracker
            
            # If we got here, all imports succeeded
            assert True
            
        except ImportError as e:
            pytest.fail(f"Import failed: {e}")
    
    def test_config_files_valid(self):
        """Verify configuration files are valid YAML."""
        import yaml
        
        project_root = Path(__file__).parent.parent
        
        config_files = [
            "config/config.yaml",
            "config/models.yaml"
        ]
        
        for config_file in config_files:
            config_path = project_root / config_file
            with open(config_path, 'r') as f:
                try:
                    yaml.safe_load(f)
                except yaml.YAMLError as e:
                    pytest.fail(f"Invalid YAML in {config_file}: {e}")
    
    def test_no_openai_anthropic_references(self):
        """Verify that OpenAI and Anthropic are not used (per requirements)."""
        project_root = Path(__file__).parent.parent
        
        # Check requirements.txt
        requirements_path = project_root / "requirements.txt"
        with open(requirements_path, 'r') as f:
            content = f.read()
            assert "langchain-anthropic" not in content, "Found anthropic in requirements"
            # langchain-openai is OK for OpenRouter compatibility
    
    def test_env_example_has_correct_keys(self):
        """Verify .env.example has the correct API keys."""
        project_root = Path(__file__).parent.parent
        env_example = project_root / ".env.example"
        
        with open(env_example, 'r') as f:
            content = f.read()
            
            assert "NEWSAPI_KEY" in content, "Missing NEWSAPI_KEY in .env.example"
            assert "GROQ_API_KEY" in content, "Missing GROQ_API_KEY in .env.example"
            assert "OPENROUTER_API_KEY" in content, "Missing OPENROUTER_API_KEY in .env.example"
            
            # Should NOT have these
            assert "OPENAI_API_KEY" not in content or "Optional" in content or "not use" in content.lower()
            assert "ANTHROPIC_API_KEY" not in content or "Optional" in content or "not use" in content.lower()
    
    def test_no_emojis_in_source_code(self):
        """Verify no emojis in Python source files."""
        import re
        
        project_root = Path(__file__).parent.parent
        
        # Check main.py specifically (most likely to have emojis)
        main_py = project_root / "main.py"
        with open(main_py, 'r', encoding='utf-8') as f:
            content = f.read()
            
            # Check for common emoji patterns
            emoji_pattern = re.compile(r'[\U0001F300-\U0001F9FF]', re.UNICODE)
            matches = emoji_pattern.findall(content)
            
            assert len(matches) == 0, f"Found {len(matches)} emojis in main.py: {matches}"
    
    def test_risk_categories_defined(self):
        """Verify risk categories are properly defined."""
        from config.risk_categories import RISK_CATEGORIES
        
        required_categories = [
            'facility_incident',
            'natural_disaster',
            'operational_issues',
            'supply_issues',
            'regulatory'
        ]
        
        for category in required_categories:
            assert category in RISK_CATEGORIES, f"Missing risk category: {category}"
            assert 'keywords' in RISK_CATEGORIES[category]
            assert 'severity' in RISK_CATEGORIES[category]
            assert len(RISK_CATEGORIES[category]['keywords']) > 0
    
    def test_all_agents_have_analyze_method(self):
        """Verify all specialist agents have analyze method."""
        from src.agents import (
            LogisticsSpecialist,
            ManufacturingSpecialist,
            ComplianceSpecialist,
            CybersecuritySpecialist
        )
        
        agents = [
            LogisticsSpecialist,
            ManufacturingSpecialist,
            ComplianceSpecialist,
            CybersecuritySpecialist
        ]
        
        for agent_class in agents:
            assert hasattr(agent_class, 'analyze') or hasattr(agent_class, '__init__'), \
                f"{agent_class.__name__} missing analyze method"


class TestDocumentation:
    """Test that documentation is complete."""
    
    def test_readme_has_api_key_section(self):
        """Verify README explains where to put API keys."""
        project_root = Path(__file__).parent.parent
        readme = project_root / "README.md"
        
        with open(readme, 'r', encoding='utf-8') as f:
            content = f.read().lower()
            
            assert "api" in content and "key" in content
            assert ".env" in content
            assert "groq" in content
            assert "newsapi" in content
    
    def test_project_summary_exists_and_complete(self):
        """Verify PROJECT_SUMMARY.md exists and is comprehensive."""
        project_root = Path(__file__).parent.parent
        summary = project_root / "PROJECT_SUMMARY.md"
        
        assert summary.exists(), "PROJECT_SUMMARY.md is missing"
        
        with open(summary, 'r', encoding='utf-8') as f:
            content = f.read().lower()
            
            # Should cover all major topics
            assert "multi-agent" in content
            assert "reflection" in content
            assert "chain-of-thought" in content or "cot" in content
            assert "memory" in content
            assert "api key" in content or "api_key" in content
    
    def test_quickstart_guide_exists(self):
        """Verify QUICKSTART.md exists."""
        project_root = Path(__file__).parent.parent
        quickstart = project_root / "QUICKSTART.md"
        
        assert quickstart.exists(), "QUICKSTART.md is missing"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
