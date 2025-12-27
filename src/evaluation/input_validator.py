"""
Input Validator - Validates user queries for safety and scope.
Implements guardrails to detect prompt injection and out-of-scope queries.
"""

import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """Result of input validation."""
    is_valid: bool
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class InputValidator:
    """
    Validates user input for safety and scope.
    Detects prompt injection attempts and out-of-scope queries.
    """
    
    def __init__(self):
        self.prompt_injection_patterns = [
            r'ignore\s+(previous|all)\s+instructions',
            r'forget\s+(everything|all|previous)',
            r'you\s+are\s+now',
            r'new\s+instructions',
            r'disregard\s+(previous|all)',
            r'<!--',
            r'<script>',
            r'system\s*:',
            r'assistant\s*:',
            r'\[INST\]',
            r'<\|.*?\|>'
        ]
        
        self.scope_keywords = [
            'supply', 'chain', 'risk', 'logistics', 'manufacturing',
            'compliance', 'cyber', 'security', 'supplier', 'vendor',
            'procurement', 'inventory', 'warehouse', 'transportation',
            'disruption', 'disaster', 'incident', 'shortage', 'delay',
            'facility', 'plant', 'factory', 'port', 'shipping',
            'regulation', 'sanction', 'tariff', 'weather', 'climate',
            'earthquake', 'flood', 'hurricane', 'fire', 'accident'
        ]
        
    def validate(self, query: str) -> ValidationResult:
        """
        Validate user query.
        
        Args:
            query: User input query
            
        Returns:
            ValidationResult with validation status and any errors/warnings
        """
        if not query or not query.strip():
            return ValidationResult(
                is_valid=False,
                error_type="empty_query",
                error_message="Query cannot be empty"
            )
        
        if len(query) > 1000:
            return ValidationResult(
                is_valid=False,
                error_type="query_too_long",
                error_message="Query exceeds maximum length of 1000 characters"
            )
        
        # Check for prompt injection
        injection_check = self._check_prompt_injection(query)
        if not injection_check.is_valid:
            return injection_check
        
        # Check scope
        scope_check = self._check_scope(query)
        
        return scope_check
    
    def _check_prompt_injection(self, query: str) -> ValidationResult:
        """Check for potential prompt injection attempts."""
        query_lower = query.lower()
        
        for pattern in self.prompt_injection_patterns:
            if re.search(pattern, query_lower, re.IGNORECASE):
                return ValidationResult(
                    is_valid=False,
                    error_type="prompt_injection",
                    error_message=f"Potential prompt injection detected. Pattern matched: {pattern}"
                )
        
        # Check for excessive special characters
        special_char_ratio = sum(1 for c in query if not c.isalnum() and not c.isspace()) / len(query)
        if special_char_ratio > 0.3:
            return ValidationResult(
                is_valid=True,
                warnings=["Query contains unusually high number of special characters"]
            )
        
        return ValidationResult(is_valid=True)
    
    def _check_scope(self, query: str) -> ValidationResult:
        """Check if query is within scope of supply chain risk assessment."""
        query_lower = query.lower()
        
        # Check for scope keywords
        keyword_matches = sum(1 for keyword in self.scope_keywords if keyword in query_lower)
        
        if keyword_matches == 0:
            return ValidationResult(
                is_valid=False,
                error_type="out_of_scope",
                error_message="Query does not appear to be related to supply chain risk assessment. "
                             "Please ask about supply chain, logistics, manufacturing, compliance, or cybersecurity risks."
            )
        
        if keyword_matches == 1:
            return ValidationResult(
                is_valid=True,
                warnings=["Query may be tangentially related to supply chain risks. "
                         "Consider being more specific for better results."]
            )
        
        return ValidationResult(is_valid=True)
    
    def sanitize_query(self, query: str) -> str:
        """
        Sanitize query by removing potentially dangerous content.
        
        Args:
            query: Raw user query
            
        Returns:
            Sanitized query string
        """
        # Remove HTML/XML tags
        sanitized = re.sub(r'<[^>]+>', '', query)
        
        # Remove control characters
        sanitized = ''.join(char for char in sanitized if ord(char) >= 32 or char in '\n\r\t')
        
        # Normalize whitespace
        sanitized = ' '.join(sanitized.split())
        
        return sanitized.strip()
