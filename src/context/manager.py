"""
Context management for curating LLM input context.
Implements context pruning to stay within effective token budgets.
"""

from typing import List, Dict, Any
import tiktoken

from src.utils.logging_config import get_logger


logger = get_logger(__name__)


class ContextManager:
    """
    Manages context window for LLMs.
    
    Problem: LLMs only effectively use 20-30% of stated context window.
    Solution: Aggressive context pruning and summarization.
    """
    
    MAX_TOKENS_PER_NODE = 4000
    MAX_ARTICLES_PER_CONTEXT = 3
    
    def __init__(self, max_tokens: int = MAX_TOKENS_PER_NODE):
        """
        Initialize context manager.
        
        Args:
            max_tokens: Maximum tokens per context
        """
        self.max_tokens = max_tokens
        try:
            self.encoding = tiktoken.get_encoding("cl100k_base")
        except:
            self.encoding = None
            logger.warning("tiktoken encoding not available, using approximation")
    
    def prepare_specialist_context(self, query: str, articles: List[Dict[str, Any]],
                                   prior_reports: Dict[str, Any] = None) -> str:
        """
        Curate context for specialist agent to fit token budget.
        
        Args:
            query: User query
            articles: All available articles
            prior_reports: Reports from other specialists (if any)
            
        Returns:
            Curated context string
        """
        context_parts = []
        
        # 1. Query (always include - usually small)
        context_parts.append(f"Query: {query}")
        
        # 2. Top N most relevant articles only
        relevant_articles = self._select_top_articles(query, articles, 
                                                       self.MAX_ARTICLES_PER_CONTEXT)
        if relevant_articles:
            articles_text = self._format_articles(relevant_articles)
            context_parts.append(f"\nRelevant Articles:\n{articles_text}")
        
        # 3. Summarize other specialist reports (if any)
        if prior_reports:
            reports_summary = self._summarize_reports(prior_reports)
            context_parts.append(f"\nOther Specialist Insights:\n{reports_summary}")
        
        # 4. Combine and check length
        full_context = "\n\n".join(context_parts)
        
        # 5. Truncate if still too large
        token_count = self.count_tokens(full_context)
        if token_count > self.max_tokens:
            logger.warning(f"Context exceeds max tokens ({token_count} > {self.max_tokens}), truncating")
            full_context = self.truncate_smart(full_context, self.max_tokens)
        
        logger.debug(f"Prepared context: {token_count} tokens")
        return full_context
    
    def _select_top_articles(self, query: str, articles: List[Dict[str, Any]], 
                            top_n: int) -> List[Dict[str, Any]]:
        """
        Select top N most relevant articles based on keyword matching.
        
        Args:
            query: User query
            articles: All articles
            top_n: Number of articles to select
            
        Returns:
            List of top N articles
        """
        if not articles:
            return []
        
        query_keywords = set(query.lower().split())
        
        # Score articles by keyword overlap
        scored_articles = []
        for article in articles:
            text = article.get('full_text', '').lower()
            if not text:
                text = f"{article.get('title', '')} {article.get('description', '')}".lower()
            
            # Count keyword matches
            text_words = set(text.split())
            overlap = len(query_keywords & text_words)
            
            # Bonus for matched_keywords if present (from categorization)
            if 'matched_keywords' in article:
                overlap += len(article['matched_keywords']) * 2
            
            scored_articles.append((overlap, article))
        
        # Sort by score and take top N
        scored_articles.sort(key=lambda x: x[0], reverse=True)
        return [article for _, article in scored_articles[:top_n]]
    
    def _format_articles(self, articles: List[Dict[str, Any]]) -> str:
        """
        Format articles for context inclusion.
        
        Args:
            articles: List of articles
            
        Returns:
            Formatted articles string
        """
        formatted = []
        for i, article in enumerate(articles, 1):
            article_text = f"""Article {i}:
Title: {article.get('title', 'No title')}
Source: {article.get('source', 'Unknown')}
Published: {article.get('published_at', 'Unknown')}
Content: {article.get('description', '')} {article.get('content', '')[:500]}..."""
            formatted.append(article_text)
        
        return "\n\n".join(formatted)
    
    def _summarize_reports(self, reports: Dict[str, Any], max_length: int = 300) -> str:
        """
        Summarize other specialist reports into key points.
        
        Args:
            reports: Dictionary of specialist reports
            max_length: Max length per report summary
            
        Returns:
            Summarized reports string
        """
        summaries = []
        for specialist, report in reports.items():
            if isinstance(report, dict):
                # Extract key findings
                findings = report.get('findings', [])
                if findings:
                    summary = f"{specialist.title()}: {', '.join(findings[:2])}"
                else:
                    summary = f"{specialist.title()}: {str(report)[:max_length]}"
            else:
                summary = f"{specialist.title()}: {str(report)[:max_length]}"
            
            summaries.append(summary)
        
        return "\n".join(summaries)
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.
        
        Args:
            text: Input text
            
        Returns:
            Token count
        """
        if self.encoding:
            try:
                return len(self.encoding.encode(text))
            except:
                pass
        
        # Fallback: rough approximation (1 token ≈ 4 characters)
        return len(text) // 4
    
    def truncate_smart(self, text: str, max_tokens: int) -> str:
        """
        Truncate text to fit token budget, preserving structure.
        
        Args:
            text: Input text
            max_tokens: Maximum tokens allowed
            
        Returns:
            Truncated text
        """
        if self.count_tokens(text) <= max_tokens:
            return text
        
        # Simple truncation by character count (approximate)
        target_chars = max_tokens * 4
        
        # Truncate but try to keep complete sentences
        truncated = text[:target_chars]
        last_period = truncated.rfind('.')
        
        if last_period > target_chars * 0.8:  # Keep if we don't lose more than 20%
            truncated = truncated[:last_period + 1]
        
        return truncated + "\n\n[...truncated for length]"
    
    def prepare_synthesis_context(self, query: str, specialist_reports: Dict[str, Any],
                                  categorized_risks: Dict[str, Any]) -> str:
        """
        Prepare context for synthesis agent.
        
        Args:
            query: User query
            specialist_reports: All specialist reports
            categorized_risks: Risk categorization results
            
        Returns:
            Curated context for synthesis
        """
        context_parts = []
        
        context_parts.append(f"Query: {query}")
        
        # Summarize risk categories
        if categorized_risks:
            risk_summary = categorized_risks.get('risk_summary', {})
            context_parts.append(f"\nRisk Summary: {risk_summary}")
        
        # Include specialist reports (already curated)
        if specialist_reports:
            reports_text = "\n\n".join([
                f"{specialist.upper()}:\n{report}"
                for specialist, report in specialist_reports.items()
            ])
            context_parts.append(f"\nSpecialist Reports:\n{reports_text}")
        
        full_context = "\n\n".join(context_parts)
        
        # Ensure within token budget
        if self.count_tokens(full_context) > self.max_tokens:
            full_context = self.truncate_smart(full_context, self.max_tokens)
        
        return full_context
