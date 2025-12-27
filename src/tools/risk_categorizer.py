"""
Rule-based risk categorization tool.
Uses keyword matching - NO LLM involved.
"""

from typing import Dict, List, Any
import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.risk_categories import RISK_CATEGORIES, get_severity_level
from src.utils.logging_config import get_logger


logger = get_logger(__name__)


class RiskCategorizerTool:
    """
    Rule-based risk categorization using keyword matching.
    
    CRITICAL: This does NOT use LLM - purely keyword-based logic.
    """
    
    def __init__(self):
        """Initialize risk categorizer with predefined categories."""
        self.categories = RISK_CATEGORIES
        logger.info("RiskCategorizerTool initialized with {} categories".format(len(self.categories)))
    
    def categorize_articles(self, articles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Categorize articles into risk categories using keyword matching.
        
        Args:
            articles: List of article dictionaries
            
        Returns:
            Dictionary with categorization results
        """
        if not articles:
            logger.warning("No articles provided for categorization")
            return {
                'categorized_risks': {},
                'risk_summary': {'by_severity': {'high': 0, 'medium': 0, 'low': 0}},
                'uncategorized_articles': [],
                'total_articles': 0,
                'categorized_count': 0
            }
        
        categorized = {category: [] for category in self.categories.keys()}
        uncategorized = []
        
        for article in articles:
            matched_categories = self._match_article(article)
            
            if matched_categories:
                for category, match_info in matched_categories.items():
                    categorized[category].append({
                        **article,
                        'matched_keywords': match_info['keywords'],
                        'match_count': match_info['count']
                    })
            else:
                uncategorized.append(article)
        
        # Generate summary
        summary = self._generate_summary(categorized)
        
        logger.info(f"Categorized {len(articles)} articles into {len([c for c in categorized.values() if c])} categories")
        
        return {
            'categorized_risks': {k: v for k, v in categorized.items() if v},  # Only non-empty
            'risk_summary': summary,
            'uncategorized_articles': uncategorized,
            'total_articles': len(articles),
            'categorized_count': len(articles) - len(uncategorized)
        }
    
    def _match_article(self, article: Dict[str, Any]) -> Dict[str, Dict]:
        """
        Match an article against all risk categories.
        
        Args:
            article: Article dictionary
            
        Returns:
            Dictionary of matched categories with match details
        """
        # Combine all text fields for matching
        text = article.get('full_text', '').lower()
        if not text:
            text = f"{article.get('title', '')} {article.get('description', '')} {article.get('content', '')}".lower()
        
        matches = {}
        
        for category, category_data in self.categories.items():
            keywords = category_data['keywords']
            matched_keywords = [kw for kw in keywords if kw.lower() in text]
            
            if matched_keywords:
                matches[category] = {
                    'keywords': matched_keywords,
                    'count': len(matched_keywords),
                    'severity': category_data['severity']
                }
        
        return matches
    
    def _generate_summary(self, categorized: Dict[str, List]) -> Dict[str, Any]:
        """
        Generate summary statistics of categorized risks.
        
        Args:
            categorized: Dictionary of categorized articles
            
        Returns:
            Summary dictionary
        """
        severity_counts = {'high': 0, 'medium': 0, 'low': 0}
        category_counts = {}
        
        for category, articles in categorized.items():
            if articles:
                severity = get_severity_level(category)
                severity_counts[severity] += len(articles)
                category_counts[category] = len(articles)
        
        return {
            'by_severity': severity_counts,
            'by_category': category_counts,
            'total_high_severity': severity_counts['high'],
            'total_medium_severity': severity_counts['medium'],
            'total_low_severity': severity_counts['low']
        }
    
    def get_category_description(self, category: str) -> str:
        """Get description for a risk category."""
        return self.categories.get(category, {}).get('description', 'Unknown category')
    
    def get_high_severity_risks(self, categorized_risks: Dict[str, List]) -> Dict[str, List]:
        """
        Filter and return only high severity risks.
        
        Args:
            categorized_risks: Dictionary of categorized articles
            
        Returns:
            Dictionary of only high severity risks
        """
        high_severity = {}
        for category, articles in categorized_risks.items():
            if get_severity_level(category) == 'high':
                high_severity[category] = articles
        
        return high_severity


# Standalone function for LangGraph tool decorator
def categorize_supply_chain_risks(articles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Categorize supply chain risks using keyword matching (for LangGraph @tool).
    
    Args:
        articles: List of article dictionaries
        
    Returns:
        Categorization results dictionary
    """
    tool = RiskCategorizerTool()
    return tool.categorize_articles(articles)
