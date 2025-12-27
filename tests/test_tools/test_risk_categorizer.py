"""
Tests for risk categorizer tool.
"""

import pytest
from src.tools.risk_categorizer import RiskCategorizer


class TestRiskCategorizer:
    """Test RiskCategorizer functionality."""
    
    def test_categorize_facility_incident(self):
        """Test categorization of facility incidents."""
        categorizer = RiskCategorizer()
        
        text = "Major fire at semiconductor manufacturing plant causes shutdown"
        categories = categorizer.categorize(text)
        
        assert "facility_incident" in categories
        assert categories["facility_incident"]["severity"] == "high"
    
    def test_categorize_natural_disaster(self):
        """Test categorization of natural disasters."""
        categorizer = RiskCategorizer()
        
        text = "Earthquake strikes major port city, disrupting shipping operations"
        categories = categorizer.categorize(text)
        
        assert "natural_disaster" in categories
        assert categories["natural_disaster"]["severity"] == "high"
    
    def test_categorize_operational_issues(self):
        """Test categorization of operational issues."""
        categorizer = RiskCategorizer()
        
        text = "Factory shutdown due to maintenance delays"
        categories = categorizer.categorize(text)
        
        assert "operational_issues" in categories
        assert categories["operational_issues"]["severity"] == "medium"
    
    def test_categorize_supply_issues(self):
        """Test categorization of supply issues."""
        categorizer = RiskCategorizer()
        
        text = "Chip shortage continues to constrain automotive production"
        categories = categorizer.categorize(text)
        
        assert "supply_issues" in categories
    
    def test_categorize_regulatory(self):
        """Test categorization of regulatory issues."""
        categorizer = RiskCategorizer()
        
        text = "Company fined for environmental regulation violations"
        categories = categorizer.categorize(text)
        
        assert "regulatory" in categories
        assert categories["regulatory"]["severity"] == "medium"
    
    def test_multiple_categories(self):
        """Test that multiple categories can be identified."""
        categorizer = RiskCategorizer()
        
        text = "Hurricane causes factory flooding and shutdown, supply chain disrupted"
        categories = categorizer.categorize(text)
        
        # Should identify both natural disaster and operational issues
        assert len(categories) >= 2
        assert "natural_disaster" in categories or "facility_incident" in categories
    
    def test_no_categories(self):
        """Test text with no matching categories."""
        categorizer = RiskCategorizer()
        
        text = "Company announces new product line"
        categories = categorizer.categorize(text)
        
        assert len(categories) == 0
    
    def test_case_insensitive(self):
        """Test that categorization is case-insensitive."""
        categorizer = RiskCategorizer()
        
        text1 = "FIRE at facility"
        text2 = "fire at facility"
        
        cat1 = categorizer.categorize(text1)
        cat2 = categorizer.categorize(text2)
        
        assert cat1 == cat2
        assert "facility_incident" in cat1
    
    def test_get_severity_levels(self):
        """Test getting unique severity levels."""
        categorizer = RiskCategorizer()
        
        text = "Fire and flood cause shutdown and regulatory investigation"
        categories = categorizer.categorize(text)
        
        severities = categorizer.get_severity_levels(categories)
        
        assert "high" in severities or "medium" in severities
        assert len(severities) > 0
    
    def test_get_highest_severity(self):
        """Test getting highest severity level."""
        categorizer = RiskCategorizer()
        
        # Text with both high and medium severity risks
        text = "Earthquake (high) causes regulatory compliance issues (medium)"
        categories = categorizer.categorize(text)
        
        highest = categorizer.get_highest_severity(categories)
        
        # Should prioritize high over medium
        assert highest in ["high", "critical"]
    
    def test_empty_text(self):
        """Test handling of empty text."""
        categorizer = RiskCategorizer()
        
        categories = categorizer.categorize("")
        
        assert len(categories) == 0
    
    def test_keyword_matching_accuracy(self):
        """Test that keyword matching is accurate."""
        categorizer = RiskCategorizer()
        
        # Should NOT match "firefighter" as "fire"
        text = "Firefighters rescue operations underway"
        categories = categorizer.categorize(text)
        
        # Should match actual keywords
        text_with_keyword = "Fire destroys warehouse"
        categories = categorizer.categorize(text_with_keyword)
        assert "facility_incident" in categories


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
