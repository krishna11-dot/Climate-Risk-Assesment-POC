"""
Base agent class for all specialist agents.
Provides common functionality and interface.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import json

from src.llm_engine import LLMEngine
from src.context.manager import ContextManager
from src.utils.logging_config import get_logger


logger = get_logger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all specialist agents.
    
    All agents:
    - Receive an LLM engine instance (don't create their own)
    - Implement validate_output method
    - Have domain-specific success criteria
    - Return structured JSON output
    """
    
    def __init__(self, llm_engine: LLMEngine, context_manager: Optional[ContextManager] = None):
        """
        Initialize base agent.
        
        Args:
            llm_engine: LLM engine instance
            context_manager: Optional context manager for token management
        """
        self.llm = llm_engine
        self.context_manager = context_manager or ContextManager()
        self.max_retries = 3
        
    @abstractmethod
    def analyze(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform domain-specific analysis.
        
        Args:
            query: User query
            context: Context dictionary with articles, previous reports, etc.
            
        Returns:
            Analysis results as structured dictionary
        """
        pass
    
    @abstractmethod
    def validate_output(self, output: Dict[str, Any]) -> bool:
        """
        Validate agent output meets domain-specific criteria.
        
        Args:
            output: Agent output dictionary
            
        Returns:
            True if output is valid, False otherwise
        """
        pass
    
    @abstractmethod
    def get_fallback_output(self, query: str) -> Dict[str, Any]:
        """
        Generate safe fallback output on failure.
        
        Args:
            query: User query
            
        Returns:
            Fallback output dictionary
        """
        pass
    
    def execute_with_guardrails(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute analysis with retry logic and guardrails.
        
        Args:
            query: User query
            context: Context dictionary
            
        Returns:
            Analysis results with metadata
        """
        for attempt in range(self.max_retries):
            try:
                # Pre-execution validation
                if not self._pre_execution_check(query, context):
                    logger.warning(f"Pre-execution check failed for {self.__class__.__name__}")
                    return self.get_fallback_output(query)
                
                # Execute analysis
                output = self.analyze(query, context)
                
                # Post-execution validation
                if self.validate_output(output):
                    logger.info(f"{self.__class__.__name__} analysis successful")
                    return {
                        **output,
                        'metadata': {
                            'agent': self.__class__.__name__,
                            'attempt': attempt + 1,
                            'validation_passed': True
                        }
                    }
                else:
                    logger.warning(f"{self.__class__.__name__} validation failed on attempt {attempt + 1}")
                    if attempt < self.max_retries - 1:
                        # Modify context for retry
                        context = self._make_stricter_context(context, attempt)
                    
            except Exception as e:
                logger.error(f"{self.__class__.__name__} error on attempt {attempt + 1}: {e}", exc_info=True)
                if attempt == self.max_retries - 1:
                    break
        
        # All retries failed, return fallback
        logger.error(f"{self.__class__.__name__} failed after {self.max_retries} attempts, using fallback")
        return {
            **self.get_fallback_output(query),
            'metadata': {
                'agent': self.__class__.__name__,
                'attempts': self.max_retries,
                'validation_passed': False,
                'fallback_used': True
            }
        }
    
    def _pre_execution_check(self, query: str, context: Dict[str, Any]) -> bool:
        """
        Perform pre-execution checks.
        
        Args:
            query: User query
            context: Context dictionary
            
        Returns:
            True if checks pass
        """
        if not query or not query.strip():
            logger.error("Empty query provided")
            return False
        
        if not context:
            logger.warning("Empty context provided")
            # Allow execution but warn
        
        return True
    
    def _make_stricter_context(self, context: Dict[str, Any], attempt: int) -> Dict[str, Any]:
        """
        Make context stricter for retry attempts.
        
        Args:
            context: Original context
            attempt: Attempt number
            
        Returns:
            Modified context
        """
        # Add emphasis on output format
        context['retry_attempt'] = attempt + 1
        context['strict_mode'] = True
        return context
    
    def _validate_json_structure(self, output: Dict[str, Any], required_fields: list) -> bool:
        """
        Validate JSON output has required fields.
        
        Args:
            output: Output dictionary
            required_fields: List of required field names
            
        Returns:
            True if all required fields present
        """
        for field in required_fields:
            if field not in output:
                logger.error(f"Missing required field: {field}")
                return False
        
        return True
