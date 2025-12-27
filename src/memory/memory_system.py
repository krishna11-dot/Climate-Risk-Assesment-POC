"""
Memory system for storing and retrieving query history and insights.
Implements short-term and long-term memory patterns.
"""

import json
import os
from typing import List, Dict, Any
from datetime import datetime
from pathlib import Path
from collections import deque

from src.utils.logging_config import get_logger


logger = get_logger(__name__)


class MemorySystem:
    """
    Memory system with short-term and long-term storage.
    
    Short-term: Recent 10 queries in memory
    Long-term: Persistent JSON storage
    """
    
    def __init__(self, storage_path: str = "data/memory_storage"):
        """
        Initialize memory system.
        
        Args:
            storage_path: Path to persistent storage directory
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.short_term_limit = 10
        self.short_term_memory = deque(maxlen=self.short_term_limit)
        
        self.long_term_file = self.storage_path / "long_term_memory.json"
        self.load_long_term_memory()
        
        logger.info(f"Memory system initialized with storage at {self.storage_path}")
    
    def store_analysis(self, query: str, result: Dict[str, Any]):
        """
        Store analysis result in both short-term and long-term memory.
        
        Args:
            query: User query
            result: Analysis result dictionary
        """
        memory_entry = {
            'timestamp': datetime.now().isoformat(),
            'query': query,
            'overall_risk_level': result.get('final_analysis', {}).get('overall_risk_level', 'unknown'),
            'specialists_used': list(result.get('specialist_reports', {}).keys()),
            'articles_count': result.get('metadata', {}).get('articles_count', 0),
            'synthesis_complete': result.get('metadata', {}).get('synthesis_complete', False)
        }
        
        # Short-term memory
        self.short_term_memory.append(memory_entry)
        
        # Long-term memory
        self._append_to_long_term(memory_entry)
        
        logger.info(f"Stored analysis in memory: {query}")
    
    def get_recent_queries(self, n: int = 5) -> List[Dict[str, Any]]:
        """
        Get N most recent queries from short-term memory.
        
        Args:
            n: Number of recent queries to retrieve
            
        Returns:
            List of memory entries
        """
        return list(self.short_term_memory)[-n:]
    
    def search_by_keyword(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Search long-term memory for queries containing keyword.
        
        Args:
            keyword: Keyword to search for
            max_results: Maximum results to return
            
        Returns:
            List of matching memory entries
        """
        if not self.long_term:
            return []
        
        keyword_lower = keyword.lower()
        matches = [
            entry for entry in self.long_term
            if keyword_lower in entry.get('query', '').lower()
        ]
        
        return matches[-max_results:]  # Most recent matches
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about stored analyses.
        
        Returns:
            Statistics dictionary
        """
        if not self.long_term:
            return {
                'total_analyses': 0,
                'risk_level_distribution': {},
                'avg_articles_per_query': 0
            }
        
        risk_levels = {}
        total_articles = 0
        
        for entry in self.long_term:
            risk_level = entry.get('overall_risk_level', 'unknown')
            risk_levels[risk_level] = risk_levels.get(risk_level, 0) + 1
            total_articles += entry.get('articles_count', 0)
        
        return {
            'total_analyses': len(self.long_term),
            'risk_level_distribution': risk_levels,
            'avg_articles_per_query': total_articles / len(self.long_term) if self.long_term else 0
        }
    
    def load_long_term_memory(self):
        """Load long-term memory from disk."""
        if self.long_term_file.exists():
            try:
                with open(self.long_term_file, 'r') as f:
                    self.long_term = json.load(f)
                logger.info(f"Loaded {len(self.long_term)} entries from long-term memory")
            except Exception as e:
                logger.error(f"Error loading long-term memory: {e}")
                self.long_term = []
        else:
            self.long_term = []
    
    def _append_to_long_term(self, entry: Dict[str, Any]):
        """Append entry to long-term memory and save to disk."""
        self.long_term.append(entry)
        
        try:
            with open(self.long_term_file, 'w') as f:
                json.dump(self.long_term, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving to long-term memory: {e}")
    
    def clear_short_term(self):
        """Clear short-term memory."""
        self.short_term_memory.clear()
        logger.info("Short-term memory cleared")
    
    def clear_all(self):
        """Clear all memory (use with caution)."""
        self.short_term_memory.clear()
        self.long_term = []
        if self.long_term_file.exists():
            self.long_term_file.unlink()
        logger.warning("All memory cleared")
