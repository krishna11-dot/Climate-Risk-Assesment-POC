"""
Risk category definitions for rule-based keyword matching.
Focused on CLIMATE-RELATED supply chain risks.

This is NOT using LLM - purely keyword-based categorization.
Categories are defined with keywords, severity levels, and descriptions.

Purpose:
- Categorize news articles into risk types before LLM analysis
- Filter and route articles to appropriate specialist agents
- Prioritize high-severity climate risks for immediate attention
"""

from typing import Dict, List

# Climate-Related Supply Chain Risk Categories
RISK_CATEGORIES = {
    'climate_natural_disaster': {
        'keywords': [
            # Extreme weather events
            'flood', 'flooding', 'flash flood', 'deluge',
            'hurricane', 'typhoon', 'cyclone', 'tropical storm',
            'tornado', 'twister',
            'drought', 'water scarcity', 'dry spell',
            'heatwave', 'extreme heat', 'record temperature',
            'wildfire', 'forest fire', 'bushfire',
            'blizzard', 'snowstorm', 'ice storm',
            'landslide', 'mudslide',
            'tsunami', 'tidal wave',
            'earthquake', 'seismic activity',
            # Climate impacts
            'extreme weather', 'climate event', 'weather disaster',
            'climate-related', 'climate impact', 'climate disruption'
        ],
        'severity': 'high',
        'description': 'Climate-related natural disasters and extreme weather events affecting supply chain operations'
    },
    'facility_incident': {
        'keywords': [
            'fire', 'explosion', 'accident', 'incident', 'damage', 'destroyed',
            'burned', 'collapse', 'emergency', 'evacuation', 'shutdown', 'closure',
            'blast', 'injured', 'fatality', 'casualties'
        ],
        'severity': 'high',
        'description': 'Physical damage to facilities or infrastructure'
    },
    'operational_issues': {
        'keywords': [
            'shutdown', 'closure', 'suspended', 'halted', 'stopped', 'interruption',
            'disruption', 'delay', 'maintenance', 'malfunction', 'breakdown',
            'outage', 'offline', 'downtime'
        ],
        'severity': 'medium',
        'description': 'Operational disruptions and shutdowns'
    },
    'supply_issues': {
        'keywords': [
            'shortage', 'constraint', 'bottleneck', 'scarcity', 'limited supply',
            'inventory problem', 'stock out', 'supply chain disruption',
            'backorder', 'unavailable', 'procurement issue'
        ],
        'severity': 'medium',
        'description': 'Supply constraints and inventory problems'
    },
    'regulatory_compliance': {
        'keywords': [
            'violation', 'fine', 'penalty', 'regulation', 'compliance', 'lawsuit',
            'legal action', 'investigation', 'banned', 'recalled', 'sanctions',
            'non-compliant', 'audit', 'inspection failure',
            # Climate/environmental regulations
            'environmental regulation', 'carbon emissions', 'sustainability requirement',
            'climate policy', 'emission standards'
        ],
        'severity': 'medium',
        'description': 'Regulatory, compliance, and environmental policy issues'
    },
    'cybersecurity': {
        'keywords': [
            'cyberattack', 'hack', 'breach', 'ransomware', 'malware', 'data leak',
            'security incident', 'compromised', 'phishing', 'ddos', 'cyber threat'
        ],
        'severity': 'high',
        'description': 'Cybersecurity threats and incidents'
    },
    'labor_issues': {
        'keywords': [
            'strike', 'walkout', 'labor dispute', 'shortage of workers',
            'union', 'protest', 'workforce reduction', 'layoffs'
        ],
        'severity': 'medium',
        'description': 'Labor-related disruptions'
    },
    'logistics_disruption': {
        'keywords': [
            'port congestion', 'shipping delay', 'transportation', 'delivery delay',
            'customs', 'freight', 'logistics', 'blocked route', 'border closure'
        ],
        'severity': 'medium',
        'description': 'Transportation and logistics issues'
    }
}


def get_severity_level(category: str) -> str:
    """
    Get severity level for a risk category.

    Args:
        category: Risk category name

    Returns:
        Severity level ('high', 'medium', 'low', or 'unknown')
    """
    return RISK_CATEGORIES.get(category, {}).get('severity', 'unknown')


def get_all_keywords() -> List[str]:
    """
    Get all keywords across all categories.

    Returns:
        List of unique keywords used for risk categorization
    """
    keywords = []
    for category_data in RISK_CATEGORIES.values():
        keywords.extend(category_data['keywords'])
    return list(set(keywords))


def get_categories_by_severity(severity: str) -> List[str]:
    """
    Get all risk categories with specified severity level.

    Args:
        severity: Severity level to filter by ('high', 'medium', or 'low')

    Returns:
        List of category names matching the severity level
    """
    return [
        category for category, data in RISK_CATEGORIES.items()
        if data['severity'] == severity
    ]


def get_climate_categories() -> List[str]:
    """
    Get categories specifically related to climate risks.

    Returns:
        List of climate-related category names
    """
    climate_keywords = ['climate', 'natural', 'environmental']
    return [
        category for category in RISK_CATEGORIES.keys()
        if any(keyword in category.lower() for keyword in climate_keywords)
    ]
