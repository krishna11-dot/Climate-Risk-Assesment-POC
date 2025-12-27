"""
Tests for specialist agents.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock

from src.agents.specialist_agents import (
    LogisticsSpecialist,
    ManufacturingSpecialist,
    ComplianceSpecialist,
    CybersecuritySpecialist
)


class TestLogisticsSpecialist:
    """Test LogisticsSpecialist agent."""
   
    @patch('src.agents.specialist_agents.LLMEngine')
    def test_analyze_logistics_risks(self, mock_engine_class):
        """Test logistics risk analysis."""
        mock_engine = MagicMock()
        mock_engine.invoke_with_json.return_value = {
            "domain": "logistics",
            "risk_assessment": "Port congestion causing significant delays in container shipping from Asia to North America",
            "findings": [
                "Average port wait times increased to 14 days",
                "Container shortage affecting return logistics"
            ],
            "recommendations": [
                "Diversify shipping routes to include alternative ports",
                "Increase buffer stock for critical components"
            ],
            "severity": "high"
        }
        mock_engine_class.return_value = mock_engine
        
        specialist = LogisticsSpecialist(llm_engine=mock_engine)
        
        query = "shipping delays china port"
        articles = [
            {"title": "Port congestion worsens", "description": "Major delays at Shanghai port"}
        ]
        
        result = specialist.analyze(query, articles)
        
        assert result["domain"] == "logistics"
        assert len(result["findings"]) >= 2
        assert len(result["recommendations"]) >= 2
        assert "transportation" in result["risk_assessment"].lower() or "port" in result["risk_assessment"].lower()


class TestManufacturingSpecialist:
    """Test ManufacturingSpecialist agent."""
    
    @patch('src.agents.specialist_agents.LLMEngine')
    def test_analyze_manufacturing_risks(self, mock_engine_class):
        """Test manufacturing risk analysis."""
        mock_engine = MagicMock()
        mock_engine.invoke_with_json.return_value = {
            "domain": "manufacturing",
            "risk_assessment": "Production capacity severely impacted by facility fire at key semiconductor plant",
            "findings": [
                "Plant produces 30% of global chip supply for automotive sector",
                "Recovery timeline estimated at 6-12 months"
            ],
            "recommendations": [
                "Identify alternative chip suppliers immediately",
                "Adjust production schedules to prioritize critical products"
            ],
            "severity": "critical"
        }
        mock_engine_class.return_value = mock_engine
        
        specialist = ManufacturingSpecialist(llm_engine=mock_engine)
        
        query = "semiconductor plant fire"
        articles = [
            {"title": "Fire at chip plant", "description": "Major semiconductor facility damaged"}
        ]
        
        result = specialist.analyze(query, articles)
        
        assert result["domain"] == "manufacturing"
        assert len(result["findings"]) >= 2
        assert "production" in result["risk_assessment"].lower() or "manufacturing" in result["risk_assessment"].lower()


class TestComplianceSpecialist:
    """Test ComplianceSpecialist agent."""
    
    @patch('src.agents.specialist_agents.LLMEngine')
    def test_analyze_compliance_risks(self, mock_engine_class):
        """Test compliance risk analysis."""
        mock_engine = MagicMock()
        mock_engine.invoke_with_json.return_value = {
            "domain": "compliance",
            "risk_assessment": "New environmental regulations in EU require certification updates for all suppliers",
            "findings": [
                "Regulation effective in 90 days",
                "15% of current suppliers not yet compliant"
            ],
            "recommendations": [
                "Audit all EU suppliers for compliance status",
                "Develop contingency plans for non-compliant suppliers"
            ],
            "severity": "medium"
        }
        mock_engine_class.return_value = mock_engine
        
        specialist = ComplianceSpecialist(llm_engine=mock_engine)
        
        query = "EU environmental regulation suppliers"
        articles = [
            {"title": "New EU rules", "description": "Stricter environmental standards"}
        ]
        
        result = specialist.analyze(query, articles)
        
        assert result["domain"] == "compliance"
        assert len(result["recommendations"]) >= 1
        assert "regulation" in result["risk_assessment"].lower() or "compliance" in result["risk_assessment"].lower()


class TestCybersecuritySpecialist:
    """Test CybersecuritySpecialist agent."""
    
    @patch('src.agents.specialist_agents.LLMEngine')
    def test_analyze_cybersecurity_risks(self, mock_engine_class):
        """Test cybersecurity risk analysis."""
        mock_engine = MagicMock()
        mock_engine.invoke_with_json.return_value = {
            "domain": "cybersecurity",
            "risk_assessment": "Ransomware attack on major logistics provider disrupts tracking and shipment systems",
            "findings": [
                "Systems expected to be offline for 72 hours minimum",
                "Potential data exposure for customer shipment information"
            ],
            "recommendations": [
                "Activate backup logistics providers immediately",
                "Implement enhanced security screening for all supply chain partners"
            ],
            "severity": "high"
        }
        mock_engine_class.return_value = mock_engine
        
        specialist = CybersecuritySpecialist(llm_engine=mock_engine)
        
        query = "ransomware attack logistics company"
        articles = [
            {"title": "Cyber attack hits shipper", "description": "Major logistics firm offline"}
        ]
        
        result = specialist.analyze(query, articles)
        
        assert result["domain"] == "cybersecurity"
        assert len(result["findings"]) >= 1
        assert "security" in result["risk_assessment"].lower() or "cyber" in result["risk_assessment"].lower()


class TestSpecialistValidation:
    """Test specialist output validation."""
    
    @patch('src.agents.specialist_agents.LLMEngine')
    def test_specialist_output_meets_success_criteria(self, mock_engine_class):
        """Test that specialist outputs meet defined success criteria."""
        mock_engine = MagicMock()
        
        # Mock a good response
        good_response = {
            "domain": "logistics",
            "risk_assessment": "Transportation networks are experiencing significant disruptions due to port congestion and container shortages. This is causing delays of 10-14 days on average for shipments from Asia to North America.",
            "findings": [
                "Port wait times have increased 300% compared to last year",
                "Container shortage affecting 40% of return shipments",
                "Alternative air freight costs up 250%"
            ],
            "recommendations": [
                "Establish relationships with alternative ports in Southeast Asia",
                "Increase safety stock levels by 30% for critical SKUs",
                "Negotiate long-term container contracts with multiple carriers"
            ],
            "severity": "high"
        }
        
        mock_engine.invoke_with_json.return_value = good_response
        mock_engine_class.return_value = mock_engine
        
        specialist = LogisticsSpecialist(llm_engine=mock_engine)
        result = specialist.analyze("test query", [])
        
        # Success criteria checks
        assert len(result["risk_assessment"]) > 200  # Substantial analysis
        assert len(result["findings"]) >= 2  # Multiple findings
        assert len(result["recommendations"]) >= 2  # Multiple recommendations
        assert any(kw in result["risk_assessment"].lower() 
                  for kw in ["transportation", "shipping", "logistics", "port"])  # Domain keywords


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
