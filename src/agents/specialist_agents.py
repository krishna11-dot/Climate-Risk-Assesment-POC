"""
Specialist agents for domain-specific analysis.
Implements 4 specialist agents: Logistics, Manufacturing, Compliance, Cybersecurity.
"""

import sys
from pathlib import Path
from typing import Dict, Any, List

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.agents.base_agent import BaseAgent
from src.llm_engine import LLMEngine
from src.context.manager import ContextManager
from config.prompts import (
    LOGISTICS_SPECIALIST_PROMPT,
    MANUFACTURING_SPECIALIST_PROMPT,
    COMPLIANCE_SPECIALIST_PROMPT,
    CYBERSECURITY_SPECIALIST_PROMPT
)
from src.utils.logging_config import get_logger


logger = get_logger(__name__)


class LogisticsSpecialistAgent(BaseAgent):
    """
    Logistics and Transportation specialist agent.
    
    Focus: Transportation, shipping, logistics, delivery impacts.
    Success Criteria:
    - Contains 'transportation' OR 'shipping' OR 'logistics' keywords
    - At least 200 characters
    - At least  1 recommendation
    """
    
    def analyze(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform logistics-focused analysis."""
        # Prepare context
        articles = context.get('articles', [])
        other_reports = context.get('specialist_reports', {})
        
        curated_context = self.context_manager.prepare_specialist_context(
            query, articles, other_reports
        )
        
        # Format prompt
        prompt = LOGISTICS_SPECIALIST_PROMPT.format(
            query=query,
            articles=curated_context,
            other_insights=str(other_reports) if other_reports else "None"
        )
        
        # Invoke LLM with JSON parsing
        result = self.llm.invoke_with_json(prompt)
        
        return result
    
    def validate_output(self, output: Dict[str, Any]) -> bool:
        """Validate logistics specialist output."""
        # Check required fields
        required_fields = ['risk_level', 'findings', 'recommendations', 'confidence_score']
        if not self._validate_json_structure(output, required_fields):
            return False
        
        # Check risk_level is valid
        if output['risk_level'] not in ['high', 'medium', 'low']:
            logger.error(f"Invalid risk_level: {output['risk_level']}")
            return False
        
        # Check findings and recommendations are lists
        if not isinstance(output['findings'], list) or not isinstance(output['recommendations'], list):
            logger.error("Findings and recommendations must be lists")
            return False
        
        # Domain-specific criteria
        output_str = str(output).lower()
        logistics_keywords = ['transportation', 'shipping', 'logistics', 'delivery', 'freight', 'port']
        has_logistics_context = any(kw in output_str for kw in logistics_keywords)
        
        if not has_logistics_context:
            logger.error("Output lacks logistics-specific context")
            return False
        
        # Check minimum length (findings should be specific)
        total_length = sum(len(str(f)) for f in output['findings'])
        if total_length < 200:
            logger.error(f"Findings too short: {total_length} < 200 characters")
            return False
        
        # Check has recommendations
        if len(output['recommendations']) < 1:
            logger.error("No recommendations provided")
            return False
        
        return True
    
    def get_fallback_output(self, query: str) -> Dict[str, Any]:
        """Generate fallback output."""
        return {
            'risk_level': 'medium',
            'findings': [
                f"Unable to perform detailed logistics analysis for: {query}",
                "Recommend manual review of transportation and shipping impacts"
            ],
            'recommendations': [
                "Review logistics provider communications",
                "Assess alternative transportation routes",
                "Contact freight forwarders for status updates"
            ],
            'confidence_score': 0.3,
            'key_supply_chain_nodes_affected': ["unknown"],
            'fallback': True
        }


class ManufacturingSpecialistAgent(BaseAgent):
    """
    Manufacturing and Production specialist agent.
    
    Focus: Production capacity, facilities, equipment, raw materials.
    Success Criteria:
    - Contains 'production' OR 'manufacturing' OR 'facility' keywords
    - At least 200 characters
    - At least 1 recommendation
    """
    
    def analyze(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform manufacturing-focused analysis."""
        articles = context.get('articles', [])
        other_reports = context.get('specialist_reports', {})
        
        curated_context = self.context_manager.prepare_specialist_context(
            query, articles, other_reports
        )
        
        prompt = MANUFACTURING_SPECIALIST_PROMPT.format(
            query=query,
            articles=curated_context,
            other_insights=str(other_reports) if other_reports else "None"
        )
        
        result = self.llm.invoke_with_json(prompt)
        return result
    
    def validate_output(self, output: Dict[str, Any]) -> bool:
        """Validate manufacturing specialist output."""
        required_fields = ['risk_level', 'findings', 'recommendations', 'confidence_score']
        if not self._validate_json_structure(output, required_fields):
            return False
        
        if output['risk_level'] not in ['high', 'medium', 'low']:
            return False
        
        if not isinstance(output['findings'], list) or not isinstance(output['recommendations'], list):
            return False
        
        # Domain-specific criteria
        output_str = str(output).lower()
        manufacturing_keywords = ['production', 'manufacturing', 'facility', 'plant', 'equipment', 'capacity']
        has_manufacturing_context = any(kw in output_str for kw in manufacturing_keywords)
        
        if not has_manufacturing_context:
            logger.error("Output lacks manufacturing-specific context")
            return False
        
        total_length = sum(len(str(f)) for f in output['findings'])
        if total_length < 200:
            logger.error(f"Findings too short: {total_length} < 200 characters")
            return False
        
        if len(output['recommendations']) < 1:
            logger.error("No recommendations provided")
            return False
        
        return True
    
    def get_fallback_output(self, query: str) -> Dict[str, Any]:
        """Generate fallback output."""
        return {
            'risk_level': 'medium',
            'findings': [
                f"Unable to perform detailed manufacturing analysis for: {query}",
                "Recommend manual review of production capacity impacts"
            ],
            'recommendations': [
                "Assess production line status",
                "Review raw material inventory levels",
                "Contact facility managers for operational status"
            ],
            'confidence_score': 0.3,
            'affected_production_lines': ["unknown"],
            'estimated_impact_duration': "unknown",
            'fallback': True
        }


class ComplianceSpecialistAgent(BaseAgent):
    """
    Compliance and Regulatory specialist agent.
    
    Focus: Regulations, legal issues, compliance, recalls.
    Success Criteria:
    - Contains 'regulation' OR 'compliance' OR 'legal' keywords
    - At least 150 characters
    - At least 1 recommendation
    """
    
    def analyze(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform compliance-focused analysis."""
        articles = context.get('articles', [])
        other_reports = context.get('specialist_reports', {})
        
        curated_context = self.context_manager.prepare_specialist_context(
            query, articles, other_reports
        )
        
        prompt = COMPLIANCE_SPECIALIST_PROMPT.format(
            query=query,
            articles=curated_context,
            other_insights=str(other_reports) if other_reports else "None"
        )
        
        result = self.llm.invoke_with_json(prompt)
        return result
    
    def validate_output(self, output: Dict[str, Any]) -> bool:
        """Validate compliance specialist output."""
        required_fields = ['risk_level', 'findings', 'recommendations', 'confidence_score']
        if not self._validate_json_structure(output, required_fields):
            return False
        
        if output['risk_level'] not in ['high', 'medium', 'low']:
            return False
        
        if not isinstance(output['findings'], list) or not isinstance(output['recommendations'], list):
            return False
        
        # Domain-specific criteria
        output_str = str(output).lower()
        compliance_keywords = ['regulation', 'compliance', 'legal', 'regulatory', 'violation', 'penalty']
        has_compliance_context = any(kw in output_str for kw in compliance_keywords)
        
        if not has_compliance_context:
            logger.error("Output lacks compliance-specific context")
            return False
        
        total_length = sum(len(str(f)) for f in output['findings'])
        if total_length < 150:
            logger.error(f"Findings too short: {total_length} < 150 characters")
            return False
        
        if len(output['recommendations']) < 1:
            logger.error("No recommendations provided")
            return False
        
        return True
    
    def get_fallback_output(self, query: str) -> Dict[str, Any]:
        """Generate fallback output."""
        return {
            'risk_level': 'medium',
            'findings': [
                f"Unable to perform detailed compliance analysis for: {query}",
                "Recommend manual review of regulatory requirements"
            ],
            'recommendations': [
                "Review applicable regulations and compliance requirements",
                "Consult legal team on regulatory exposure",
                "Monitor regulatory updates and announcements"
            ],
            'confidence_score': 0.3,
            'regulations_affected': ["unknown"],
            'compliance_deadline': "unknown",
            'fallback': True
        }


class CybersecuritySpecialistAgent(BaseAgent):
    """
    Cybersecurity specialist agent.
    
    Focus: Cyber threats, security incidents, data breaches.
    Success Criteria:
    - Contains 'cyber' OR 'security' OR 'breach' keywords
    - At least 150 characters
    - At least 1 recommendation
    """
    
    def analyze(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform cybersecurity-focused analysis."""
        articles = context.get('articles', [])
        other_reports = context.get('specialist_reports', {})
        
        curated_context = self.context_manager.prepare_specialist_context(
            query, articles, other_reports
        )
        
        prompt = CYBERSECURITY_SPECIALIST_PROMPT.format(
            query=query,
            articles=curated_context,
            other_insights=str(other_reports) if other_reports else "None"
        )
        
        result = self.llm.invoke_with_json(prompt)
        return result
    
    def validate_output(self, output: Dict[str, Any]) -> bool:
        """Validate cybersecurity specialist output."""
        required_fields = ['risk_level', 'findings', 'recommendations', 'confidence_score']
        if not self._validate_json_structure(output, required_fields):
            return False
        
        if output['risk_level'] not in ['high', 'medium', 'low']:
            return False
        
        if not isinstance(output['findings'], list) or not isinstance(output['recommendations'], list):
            return False
        
        # Domain-specific criteria
        output_str = str(output).lower()
        cybersecurity_keywords = ['cyber', 'security', 'breach', 'attack', 'ransomware', 'hack']
        has_cybersecurity_context = any(kw in output_str for kw in cybersecurity_keywords)
        
        if not has_cybersecurity_context:
            logger.error("Output lacks cybersecurity-specific context")
            return False
        
        total_length = sum(len(str(f)) for f in output['findings'])
        if total_length < 150:
            logger.error(f"Findings too short: {total_length} < 150 characters")
            return False
        
        if len(output['recommendations']) < 1:
            logger.error("No recommendations provided")
            return False
        
        return True
    
    def get_fallback_output(self, query: str) -> Dict[str, Any]:
        """Generate fallback output."""
        return {
            'risk_level': 'medium',
            'findings': [
                f"Unable to perform detailed cybersecurity analysis for: {query}",
                "Recommend manual security assessment"
            ],
            'recommendations': [
                "Conduct security audit of affected systems",
                "Review incident response procedures",
                "Monitor for indicators of compromise"
            ],
            'confidence_score': 0.3,
            'threat_actors': ["unknown"],
            'attack_vectors': ["unknown"],
            'fallback': True
        }


# Factory function for creating specialists
def create_specialist_agent(specialist_type: str, llm_engine: LLMEngine, 
                           context_manager: ContextManager = None) -> BaseAgent:
    """
    Factory function to create specialist agents.
    
    Args:
        specialist_type: Type of specialist ('logistics', 'manufacturing', 'compliance', 'cybersecurity')
        llm_engine: LLM engine instance
        context_manager: Optional context manager
        
    Returns:
        Specialist agent instance
    """
    specialists = {
        'logistics': LogisticsSpecialistAgent,
        'manufacturing': ManufacturingSpecialistAgent,
        'compliance': ComplianceSpecialistAgent,
        'cybersecurity': CybersecuritySpecialistAgent
    }
    
    if specialist_type not in specialists:
        raise ValueError(f"Unknown specialist type: {specialist_type}")
    
    agent_class = specialists[specialist_type]
    return agent_class(llm_engine, context_manager)
