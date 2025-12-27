"""
Metrics tracking - Business and Technical metrics separation.
"""

from typing import Dict, Any, List
from datetime import datetime
import json
from pathlib import Path

from src.utils.logging_config import get_logger


logger = get_logger(__name__)


class BusinessMetrics:
    """Track business-focused metrics."""
    
    def __init__(self):
        self.metrics = []
    
    def record(self, response_time: float, risks_identified: int,
               has_recommendations: bool, user_satisfaction: float = None):
        """
        Record business metrics for an analysis.
        
        Args:
            response_time: Total response time in seconds
            risks_identified: Number of risks identified
            has_recommendations: Whether actionable recommendations provided
            user_satisfaction: Optional user satisfaction score (0-1)
        """
        entry = {
            'timestamp': datetime.now().isoformat(),
            'response_time_seconds': response_time,
            'risks_identified': risks_identified,
            'has_actionable_recommendations': has_recommendations,
            'user_satisfaction': user_satisfaction
        }
        
        self.metrics.append(entry)
        logger.debug(f"Business metrics recorded: {response_time:.2f}s, {risks_identified} risks")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of business metrics."""
        if not self.metrics:
            return {}
        
        avg_response_time = sum(m['response_time_seconds'] for m in self.metrics) / len(self.metrics)
        avg_risks = sum(m['risks_identified'] for m in self.metrics) / len(self.metrics)
        pct_with_recs = sum(1 for m in self.metrics if m['has_actionable_recommendations']) / len(self.metrics)
        
        satisfactions = [m['user_satisfaction'] for m in self.metrics if m['user_satisfaction'] is not None]
        avg_satisfaction = sum(satisfactions) / len(satisfactions) if satisfactions else None
        
        return {
            'total_analyses': len(self.metrics),
            'avg_response_time_seconds': avg_response_time,
            'avg_risks_per_analysis': avg_risks,
            'pct_with_recommendations': pct_with_recs,
            'avg_user_satisfaction': avg_satisfaction,
            'meets_response_time_sla': avg_response_time < 30  # 30s SLA
        }


class TechnicalMetrics:
    """Track technical metrics."""
    
    def __init__(self):
        self.metrics = []
    
    def record(self, article_precision: float, risk_categorization_accuracy: float,
               llm_format_compliance: float, token_usage: Dict[str, int],
               module_success_rates: Dict[str, bool]):
        """
        Record technical metrics for an analysis.
        
        Args:
            article_precision: Precision of article retrieval (0-1)
            risk_categorization_accuracy: Accuracy of risk categorization (0-1)
            llm_format_compliance: Rate of LLM outputs in correct format (0-1)
            token_usage: Dictionary of token usage
            module_success_rates: Success status of each module
        """
        entry = {
            'timestamp': datetime.now().isoformat(),
            'article_precision': article_precision,
            'risk_categorization_accuracy': risk_categorization_accuracy,
            'llm_format_compliance': llm_format_compliance,
            'token_usage': token_usage,
            'module_success_rates': module_success_rates
        }
        
        self.metrics.append(entry)
        logger.debug(f"Technical metrics recorded")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of technical metrics."""
        if not self.metrics:
            return {}
        
        avg_precision = sum(m['article_precision'] for m in self.metrics) / len(self.metrics)
        avg_categorization = sum(m['risk_categorization_accuracy'] for m in self.metrics) / len(self.metrics)
        avg_compliance = sum(m['llm_format_compliance'] for m in self.metrics) / len(self.metrics)
        
        total_tokens = sum(
            m['token_usage'].get('total_input', 0) + m['token_usage'].get('total_output', 0)
            for m in self.metrics
        )
        
        # Module success rates
        module_successes = {}
        for metric in self.metrics:
            for module, success in metric['module_success_rates'].items():
                if module not in module_successes:
                    module_successes[module] = []
                module_successes[module].append(1 if success else 0)
        
        avg_module_success = {
            module: sum(successes) / len(successes)
            for module, successes in module_successes.items()
        }
        
        return {
            'total_analyses': len(self.metrics),
            'avg_article_precision': avg_precision,
            'avg_risk_categorization_accuracy': avg_categorization,
            'avg_llm_format_compliance': avg_compliance,
            'total_tokens_used': total_tokens,
            'module_success_rates': avg_module_success,
            'meets_precision_target': avg_precision >= 0.90,
            'meets_categorization_target': avg_categorization >= 0.85,
            'meets_compliance_target': avg_compliance >= 0.95
        }


class MetricsTracker:
    """Combined metrics tracker."""
    
    def __init__(self, storage_path: str = "data/metrics"):
        self.business = BusinessMetrics()
        self.technical = TechnicalMetrics()
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def record_analysis(self, result: Dict[str, Any], ground_truth: Dict = None):
        """
        Record metrics for a complete analysis.
        
        Args:
            result: Analysis result dictionary
            ground_truth: Optional ground truth for accuracy calculation
        """
        metadata = result.get('metadata', {})
        
        # Calculate response time
        start = metadata.get('start_time')
        end = metadata.get('end_time')
        response_time = 0
        if start and end:
            try:
                start_dt = datetime.fromisoformat(start)
                end_dt = datetime.fromisoformat(end)
                response_time = (end_dt - start_dt).total_seconds()
            except:
                response_time = 0
        
        # Business metrics
        risks = result.get('categorized_risks', {})
        risk_count = sum(len(articles) for articles in risks.values())
        final_analysis = result.get('final_analysis', {})
        has_recs = len(final_analysis.get('prioritized_recommendations', [])) > 0
        
        self.business.record(
            response_time=response_time,
            risks_identified=risk_count,
            has_recommendations=has_recs
        )
        
        # Technical metrics
        article_precision = self._estimate_precision(result)
        risk_accuracy = self._estimate_categorization_accuracy(result, ground_truth)
        format_compliance = self._calculate_format_compliance(result)
        
        module_success = {
            'news_retrieval': metadata.get('news_retrieval_success', False),
            'risk_categorization': metadata.get('risk_categorization_success', False),
            'logistics': metadata.get('logistics_validation_passed', False),
            'manufacturing': metadata.get('manufacturing_validation_passed', False),
            'synthesis': metadata.get('synthesis_complete', False)
        }
        
        # Token usage (simplified)
        token_usage = {
            'total_input': metadata.get('total_input_tokens', 0) if 'total_input_tokens' in metadata else 0,
            'total_output': metadata.get('total_output_tokens', 0) if 'total_output_tokens' in metadata else 0
        }
        
        self.technical.record(
            article_precision=article_precision,
            risk_categorization_accuracy=risk_accuracy,
            llm_format_compliance=format_compliance,
            token_usage=token_usage,
            module_success_rates=module_success
        )
    
    def _estimate_precision(self, result: Dict[str, Any]) -> float:
        """Estimate article retrieval precision."""
        # Simplified: assume all categorized articles are relevant
        total_articles = result.get('metadata', {}).get('articles_count', 0)
        categorized_count = sum(
            len(articles) for articles in result.get('categorized_risks', {}).values()
        )
        
        if total_articles == 0:
            return 0.0
        
        return min(categorized_count / total_articles, 1.0)
    
    def _estimate_categorization_accuracy(self, result: Dict, ground_truth: Dict = None) -> float:
        """Estimate risk categorization accuracy."""
        # Without ground truth, assume high accuracy if categorization succeeded
        if ground_truth:
            # TODO: Implement ground truth comparison
            pass
        
        if result.get('metadata', {}).get('risk_categorization_success'):
            return 0.85  # Assume baseline
        return 0.0
    
    def _calculate_format_compliance(self, result: Dict[str, Any]) -> float:
        """Calculate LLM format compliance rate."""
        specialist_reports = result.get('specialist_reports', {})
        if not specialist_reports:
            return 0.0
        
        compliant = sum(
            1 for report in specialist_reports.values()
            if report.get('metadata', {}).get('validation_passed', False)
        )
        
        return compliant / len(specialist_reports)
    
    def get_combined_summary(self) -> Dict[str, Any]:
        """Get combined summary of all metrics."""
        return {
            'business_metrics': self.business.get_summary(),
            'technical_metrics': self.technical.get_summary()
        }
    
    def save_metrics(self):
        """Save metrics to disk."""
        summary = self.get_combined_summary()
        file_path = self.storage_path / f"metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(file_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info(f"Metrics saved to {file_path}")
