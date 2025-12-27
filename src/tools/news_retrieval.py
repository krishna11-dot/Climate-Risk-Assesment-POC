"""
News retrieval tool using NewsAPI.
Fetches relevant news articles about supply chain risks.
With 10-minute caching to save API rate limits.
"""

import os
import hashlib
import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from newsapi import NewsApiClient
from dotenv import load_dotenv

from src.utils.logging_config import get_logger


logger = get_logger(__name__)


# In-memory cache for NewsAPI responses
# Structure: {cache_key: {'data': articles, 'timestamp': datetime, 'query': str}}
_NEWS_CACHE: Dict[str, Dict[str, Any]] = {}
CACHE_DURATION_MINUTES = 10


class NewsRetrievalTool:
    """
    Tool for retrieving news articles from NewsAPI.
    This is a TOOL pattern implementation - returns structured data.
    Implements 10-minute caching to reduce API calls.
    """
    
    def __init__(self, api_key: Optional[str] = None, use_cache: bool = True):
        """
        Initialize News Retrieval tool.
        
        Args:
            api_key: NewsAPI key (if not provided, loads from environment)
            use_cache: Whether to use caching (default: True)
        """
        load_dotenv()
        self.api_key = api_key or os.getenv("NEWSAPI_KEY")
        
        if not self.api_key:
            raise ValueError("NewsAPI key not found. Set NEWSAPI_KEY environment variable.")
        
        self.client = NewsApiClient(api_key=self.api_key)
        self.use_cache = use_cache
        logger.info(f"NewsRetrievalTool initialized (caching: {'enabled' if use_cache else 'disabled'})")
    
    def fetch_articles(self, query: str, max_articles: int = 20,
                      days_back: int = 7, language: str = "en") -> List[Dict[str, Any]]:
        """
        Fetch news articles related to supply chain risks.
        Uses 10-minute caching to reduce API calls.
        
        Args:
            query: Search query
            max_articles: Maximum number of articles to retrieve
            days_back: How many days back to search
            language: Article language
            
        Returns:
            List of article dictionaries with structured data
        """
        try:
            # Calculate date range
            to_date = datetime.now()
            from_date = to_date - timedelta(days=days_back)
            
            # Build search query with supply chain context
            enhanced_query = self._enhance_query(query)
            
            # Generate cache key
            cache_key = self._generate_cache_key(
                enhanced_query, max_articles, days_back, language
            )
            
            # Check cache if enabled
            if self.use_cache:
                cached_result = self._get_from_cache(cache_key)
                if cached_result is not None:
                    logger.info(f"Cache HIT for query: {enhanced_query} (saved API call)")
                    return cached_result
                else:
                    logger.info(f"Cache MISS for query: {enhanced_query}")
            
            logger.info(f"Fetching articles from NewsAPI for query: {enhanced_query}")
            
            # Call NewsAPI
            response = self.client.get_everything(
                q=enhanced_query,
                from_param=from_date.strftime('%Y-%m-%d'),
                to=to_date.strftime('%Y-%m-%d'),
                language=language,
                sort_by='publishedAt',
                page_size=min(max_articles, 100)  # API limit is 100
            )
            
            if response['status'] != 'ok':
                logger.error(f"NewsAPI error: {response}")
                return []
            
            articles = response.get('articles', [])
            logger.info(f"Retrieved {len(articles)} articles from NewsAPI")
            
            # Format articles into structured data
            formatted_articles = [
                self._format_article(article) for article in articles[:max_articles]
            ]
            
            # Store in cache if enabled
            if self.use_cache:
                self._store_in_cache(cache_key, formatted_articles, enhanced_query)
            
            return formatted_articles
            
        except Exception as e:
            logger.error(f"Error fetching news: {e}", exc_info=True)
            return []
    
    def _enhance_query(self, query: str) -> str:
        """
        Enhance user query with supply chain context.
        
        Args:
            query: Original user query
            
        Returns:
            Enhanced query string
        """
        # Add supply chain context if not already present
        supply_chain_keywords = [
            'supply chain', 'logistics', 'manufacturing', 
            'supplier', 'inventory', 'distribution'
        ]
        
        query_lower = query.lower()
        has_sc_context = any(keyword in query_lower for keyword in supply_chain_keywords)
        
        if not has_sc_context:
            # Add general supply chain context
            return f"{query} AND (supply chain OR logistics OR manufacturing)"
        
        return query
    
    def _format_article(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format raw NewsAPI article into structured format.
        
        Args:
            article: Raw article from NewsAPI
            
        Returns:
            Formatted article dictionary
        """
        return {
            'title': article.get('title', ''),
            'description': article.get('description', ''),
            'content': article.get('content', ''),
            'url': article.get('url', ''),
            'source': article.get('source', {}).get('name', 'Unknown'),
            'published_at': article.get('publishedAt', ''),
            'author': article.get('author', 'Unknown'),
            'full_text': f"{article.get('title', '')} {article.get('description', '')} {article.get('content', '')}"
        }
    
    def search_by_keywords(self, keywords: List[str], max_articles: int = 20) -> List[Dict[str, Any]]:
        """
        Search articles by specific keywords.
        
        Args:
            keywords: List of keywords to search
            max_articles: Maximum articles to retrieve
            
        Returns:
            List of formatted articles
        """
        query = " OR ".join(keywords)
        return self.fetch_articles(query, max_articles)
    
    def _generate_cache_key(self, query: str, max_articles: int, 
                          days_back: int, language: str) -> str:
        """
        Generate a unique cache key from query parameters.
        
        Args:
            query: Enhanced search query
            max_articles: Max articles
            days_back: Days back
            language: Language code
            
        Returns:
            MD5 hash as cache key
        """
        # Create deterministic string from parameters
        cache_str = f"{query}|{max_articles}|{days_back}|{language}"
        # Generate hash
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[List[Dict[str, Any]]]:
        """
        Retrieve articles from cache if not expired.
        
        Args:
            cache_key: Cache key
            
        Returns:
            Cached articles or None if expired/not found
        """
        global _NEWS_CACHE
        
        if cache_key not in _NEWS_CACHE:
            return None
        
        cached_entry = _NEWS_CACHE[cache_key]
        cached_time = cached_entry['timestamp']
        
        # Check if cache has expired (10 minutes)
        time_diff = datetime.now() - cached_time
        if time_diff > timedelta(minutes=CACHE_DURATION_MINUTES):
            logger.info(f"Cache expired for key {cache_key[:8]}... (age: {time_diff})")
            # Clean up expired entry
            del _NEWS_CACHE[cache_key]
            return None
        
        logger.info(f"Returning cached result (age: {time_diff}) for query: {cached_entry.get('query', 'unknown')}")
        return cached_entry['data']
    
    def _store_in_cache(self, cache_key: str, articles: List[Dict[str, Any]], 
                       query: str) -> None:
        """
        Store articles in cache with timestamp.
        
        Args:
            cache_key: Cache key
            articles: Articles to cache
            query: Original query (for logging)
        """
        global _NEWS_CACHE
        
        _NEWS_CACHE[cache_key] = {
            'data': articles,
            'timestamp': datetime.now(),
            'query': query,
            'article_count': len(articles)
        }
        
        logger.info(f"Stored {len(articles)} articles in cache for query: {query}")
        logger.info(f"Total cache entries: {len(_NEWS_CACHE)}")
    
    @staticmethod
    def get_cache_stats() -> Dict[str, Any]:
        """
        Get statistics about the current cache state.
        
        Returns:
            Dictionary with cache statistics
        """
        global _NEWS_CACHE
        
        total_entries = len(_NEWS_CACHE)
        total_articles = sum(entry['article_count'] for entry in _NEWS_CACHE.values())
        
        if total_entries > 0:
            oldest_entry = min(_NEWS_CACHE.values(), key=lambda x: x['timestamp'])
            newest_entry = max(_NEWS_CACHE.values(), key=lambda x: x['timestamp'])
            age_oldest = datetime.now() - oldest_entry['timestamp']
            age_newest = datetime.now() - newest_entry['timestamp']
        else:
            age_oldest = age_newest = None
        
        return {
            'total_cache_entries': total_entries,
            'total_cached_articles': total_articles,
            'cache_duration_minutes': CACHE_DURATION_MINUTES,
            'oldest_entry_age_seconds': age_oldest.total_seconds() if age_oldest else 0,
            'newest_entry_age_seconds': age_newest.total_seconds() if age_newest else 0,
            'queries_cached': [entry['query'] for entry in _NEWS_CACHE.values()]
        }



# Standalone function for LangGraph tool decorator
def fetch_supply_chain_news(query: str, max_articles: int = 20) -> List[Dict[str, Any]]:
    """
    Fetch supply chain news articles (for use with LangGraph @tool decorator).
    
    Args:
        query: Search query
        max_articles: Maximum number of articles
        
    Returns:
        List of article dictionaries
    """
    tool = NewsRetrievalTool()
    return tool.fetch_articles(query, max_articles)
