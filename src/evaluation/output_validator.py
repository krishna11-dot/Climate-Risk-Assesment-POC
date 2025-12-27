"""
Output Validator - Validates LLM outputs for format compliance and completeness.
Ensures structured outputs meet expected schemas and contain required information.
"""

import json
import re
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass
from enum import Enum


class OutputFormat(Enum):
    """Expected output formats."""
    JSON = "json"
    TEXT = "text"


@dataclass
class OutputValidationResult:
    """Result of output validation."""
    is_valid: bool
    format_compliant: bool
    is_complete: bool
    missing_fields: List[str] = None
    errors: List[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.missing_fields is None:
            self.missing_fields = []
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []


class OutputValidator:
    """
    Validates LLM outputs for format compliance and completeness.
    Implements per-module success criteria checks.
    """
    
    def __init__(self):
        self.specialist_schemas = {
            "logistics": {
                "required_fields": ["domain", "risk_assessment", "findings", "recommendations"],
                "min_findings": 2,
                "min_recommendations": 2,
                "domain_keywords": ["transportation", "shipping", "port", "logistics", "delivery", "route"]
            },
            "manufacturing": {
                "required_fields": ["domain", "risk_assessment", "findings", "recommendations"],
                "min_findings": 2,
                "min_recommendations": 2,
                "domain_keywords": ["production", "manufacturing", "plant", "facility", "assembly", "capacity"]
            },
            "compliance": {
                "required_fields": ["domain", "risk_assessment", "findings", "recommendations"],
                "min_findings": 1,
                "min_recommendations": 1,
                "domain_keywords": ["regulation", "compliance", "legal", "policy", "standard", "certification"]
            },
            "cybersecurity": {
                "required_fields": ["domain", "risk_assessment", "findings", "recommendations"],
                "min_findings": 1,
                "min_recommendations": 1,
                "domain_keywords": ["security", "cyber", "breach", "attack", "vulnerability", "threat"]
            }
        }
        
        self.risk_analysis_schema = {
            "required_fields": ["risk_level", "categories", "summary", "impact_assessment"],
            "valid_risk_levels": ["high", "medium", "low", "critical"]
        }
        
    def validate_specialist_output(self, output: str, domain: str) -> OutputValidationResult:
        """
        Validate specialist agent output.
        
        Args:
            output: Specialist agent output (JSON string or dict)
            domain: Domain name (logistics, manufacturing, compliance, cybersecurity)
            
        Returns:
            OutputValidationResult
        """
        if domain not in self.specialist_schemas:
            return OutputValidationResult(
                is_valid=False,
                format_compliant=False,
                is_complete=False,
                errors=[f"Unknown domain: {domain}"]
            )
        
        schema = self.specialist_schemas[domain]
        
        # Parse JSON if string
        if isinstance(output, str):
            try:
                output_dict = json.loads(output)
            except json.JSONDecodeError:
                return OutputValidationResult(
                    is_valid=False,
                    format_compliant=False,
                    is_complete=False,
                    errors=["Output is not valid JSON"]
                )
        else:
            output_dict = output
        
        # Check required fields
        missing_fields = []
        for field in schema["required_fields"]:
            if field not in output_dict:
                missing_fields.append(field)
        
        if missing_fields:
            return OutputValidationResult(
                is_valid=False,
                format_compliant=False,
                is_complete=False,
                missing_fields=missing_fields,
                errors=[f"Missing required fields: {', '.join(missing_fields)}"]
            )
        
        # Check findings count
        findings = output_dict.get("findings", [])
        if not isinstance(findings, list):
            findings = [findings]
        
        if len(findings) < schema["min_findings"]:
            return OutputValidationResult(
                is_valid=False,
                format_compliant=True,
                is_complete=False,
                errors=[f"Insufficient findings. Expected at least {schema['min_findings']}, got {len(findings)}"]
            )
        
        # Check recommendations count
        recommendations = output_dict.get("recommendations", [])
        if not isinstance(recommendations, list):
            recommendations = [recommendations]
            
        if len(recommendations) < schema["min_recommendations"]:
            return OutputValidationResult(
                is_valid=False,
                format_compliant=True,
                is_complete=False,
                errors=[f"Insufficient recommendations. Expected at least {schema['min_recommendations']}, got {len(recommendations)}"]
            )
        
        # Check domain-specific keywords
        full_text = json.dumps(output_dict).lower()
        keyword_matches = sum(1 for kw in schema["domain_keywords"] if kw in full_text)
        
        warnings = []
        if keyword_matches == 0:
            warnings.append(f"Output does not contain expected {domain} domain keywords")
        
        # Check minimum content length
        risk_assessment = str(output_dict.get("risk_assessment", ""))
        if len(risk_assessment) < 100:
            warnings.append("Risk assessment is very brief (< 100 characters)")
        
        return OutputValidationResult(
            is_valid=True,
            format_compliant=True,
            is_complete=True,
            warnings=warnings
        )
    
    def validate_risk_analysis_output(self, output: Dict[str, Any]) -> OutputValidationResult:
        """
        Validate risk analysis output.
        
        Args:
            output: Risk analysis output dictionary
            
        Returns:
            OutputValidationResult
        """
        schema = self.risk_analysis_schema
        
        # Parse JSON if string
        if isinstance(output, str):
            try:
                output_dict = json.loads(output)
            except json.JSONDecodeError:
                return OutputValidationResult(
                    is_valid=False,
                    format_compliant=False,
                    is_complete=False,
                    errors=["Output is not valid JSON"]
                )
        else:
            output_dict = output
        
        # Check required fields
        missing_fields = []
        for field in schema["required_fields"]:
            if field not in output_dict:
                missing_fields.append(field)
        
        if missing_fields:
            return OutputValidationResult(
                is_valid=False,
                format_compliant=False,
                is_complete=False,
                missing_fields=missing_fields
            )
        
        # Validate risk level
        risk_level = output_dict.get("risk_level", "").lower()
        if risk_level not in schema["valid_risk_levels"]:
            return OutputValidationResult(
                is_valid=False,
                format_compliant=False,
                is_complete=True,
                errors=[f"Invalid risk_level: {risk_level}. Must be one of {schema['valid_risk_levels']}"]
            )
        
        # Check categories is a list
        categories = output_dict.get("categories", [])
        if not isinstance(categories, list) or len(categories) == 0:
            return OutputValidationResult(
                is_valid=False,
                format_compliant=True,
                is_complete=False,
                errors=["Categories must be a non-empty list"]
            )
        
        return OutputValidationResult(
            is_valid=True,
            format_compliant=True,
            is_complete=True
        )
    
    def validate_json_format(self, output: str) -> OutputValidationResult:
        """
        Validate that output is valid JSON.
        
        Args:
            output: String that should be JSON
            
        Returns:
            OutputValidationResult
        """
        try:
            json.loads(output)
            return OutputValidationResult(
                is_valid=True,
                format_compliant=True,
                is_complete=True
            )
        except json.JSONDecodeError as e:
            return OutputValidationResult(
                is_valid=False,
                format_compliant=False,
                is_complete=False,
                errors=[f"JSON parsing error: {str(e)}"]
            )
    
    def check_actionability(self, recommendations: List[str]) -> bool:
        """
        Check if recommendations are actionable (not generic).
        
        Args:
            recommendations: List of recommendation strings
            
        Returns:
            True if recommendations appear actionable
        """
        # Generic phrases that indicate non-actionable recommendations
        generic_phrases = [
            "monitor the situation",
            "stay informed",
            "be aware",
            "keep an eye on",
            "watch for",
            "consider reviewing",
            "may want to"
        ]
        
        actionable_count = 0
        for rec in recommendations:
            rec_lower = rec.lower()
            is_generic = any(phrase in rec_lower for phrase in generic_phrases)
            if not is_generic and len(rec) > 50:  # Substantial recommendation
                actionable_count += 1
        
        # At least 70% should be actionable
        return actionable_count / len(recommendations) >= 0.7 if recommendations else False
