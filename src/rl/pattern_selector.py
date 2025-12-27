"""
Q-Learning Pattern Selector for Reflection and Chain-of-Thought.

Purpose:
- Learn when to enable expensive patterns (Reflection, CoT)
- Optimize token usage by skipping patterns when not needed
- Balance analysis quality with token efficiency

Algorithm: Q-Learning (value-based reinforcement learning)
Strategy: Epsilon-greedy exploration

Limitations:
- Requires 50-200 queries to learn effectively
- Initial queries use random exploration (may be suboptimal)
- Q-table size grows with unique state combinations
- Assumes stationary environment (patterns don't change effectiveness)
"""

import random
import json
from typing import Dict, Tuple, List
from pathlib import Path
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class PatternSelector:
    """
    Q-learning based pattern selector for Reflection and CoT.

    State Features:
    - (query_word_count, high_risk_count, article_count, risk_type_count)

    Actions:
    - (enable_reflection: bool, enable_cot: bool)

    Reward:
    - Based on analysis quality and token efficiency

    Limitations:
    - Needs 50+ queries for meaningful learning
    - May overfit to query distribution
    - Assumes patterns are independent (not always true)
    """

    def __init__(self, epsilon: float = 0.2, learning_rate: float = 0.1):
        """
        Initialize Q-learning pattern selector.

        Args:
            epsilon: Exploration rate (0-1). Higher = more random exploration
            learning_rate: How fast to learn (0-1). Lower = more conservative

        Limitations:
        - Epsilon too high: Too much random exploration, slow learning
        - Epsilon too low: May miss better pattern combinations
        - Learning rate too high: Unstable, forgets old learnings
        - Learning rate too low: Slow adaptation
        """
        self.epsilon = epsilon
        self.learning_rate = learning_rate
        self.discount_factor = 0.9

        # Q-table: {state -> {action -> Q-value}}
        self.q_table: Dict[Tuple, Dict[Tuple, float]] = {}

        # Storage path
        self.q_table_path = Path("data/rl/q_table.json")
        self.q_table_path.parent.mkdir(parents=True, exist_ok=True)

        # Load existing Q-table if available
        self.load_q_table()

        # Track statistics
        self.total_queries = 0
        self.exploration_count = 0
        self.exploitation_count = 0

    def extract_state_features(self, query: str, risk_summary: Dict,
                               article_count: int) -> Tuple:
        """
        Extract state features from query context.

        Args:
            query: User query string
            risk_summary: Risk categorization summary
            article_count: Number of articles retrieved

        Returns:
            State tuple: (query_words, high_risks, articles, risk_types)

        Limitations:
        - Discretizes continuous features (loses information)
        - May create too many unique states (sparse Q-table)
        - Assumes these 4 features capture pattern usefulness
        """
        # Query complexity
        query_words = len(query.split())

        # Risk severity
        high_risks = risk_summary.get('by_severity', {}).get('high', 0)

        # Risk diversity
        risk_types = len(risk_summary.get('categorized_risks', {}))

        # Discretize to reduce state space
        # Limitation: Loses precision (e.g., 3 words vs 5 words same bucket)
        query_bucket = min(query_words // 3, 5)  # 0-2, 3-5, 6-8, 9-11, 12-14, 15+
        article_bucket = min(article_count // 5, 4)  # 0-4, 5-9, 10-14, 15-19, 20+
        high_risk_bucket = min(high_risks, 4)  # 0, 1, 2, 3, 4+
        risk_type_bucket = min(risk_types, 4)  # 0, 1, 2, 3, 4+

        state = (query_bucket, high_risk_bucket, article_bucket, risk_type_bucket)

        logger.debug(f"State features: query={query_bucket}, high_risks={high_risk_bucket}, "
                    f"articles={article_bucket}, risk_types={risk_type_bucket}")

        return state

    def select_patterns(self, state: Tuple) -> Dict[str, bool]:
        """
        Select patterns using epsilon-greedy strategy.

        Args:
            state: State features tuple

        Returns:
            {'enable_reflection': bool, 'enable_cot': bool}

        Limitations:
        - Early queries mostly random (epsilon-greedy exploration)
        - May not find global optimum (local optimum trap)
        - Assumes binary decision (can't partially enable patterns)
        """
        self.total_queries += 1

        # Epsilon-greedy: explore vs exploit
        if random.random() < self.epsilon:
            # EXPLORE: Random pattern combination
            enable_reflection = random.choice([True, False])
            enable_cot = random.choice([True, False])

            self.exploration_count += 1
            logger.info(f"[RL] EXPLORING (query #{self.total_queries}): "
                       f"reflection={enable_reflection}, cot={enable_cot}")
        else:
            # EXPLOIT: Use Q-table
            enable_reflection, enable_cot = self._exploit_best(state)

            self.exploitation_count += 1
            logger.info(f"[RL] EXPLOITING (query #{self.total_queries}): "
                       f"reflection={enable_reflection}, cot={enable_cot}")

        return {
            'enable_reflection': enable_reflection,
            'enable_cot': enable_cot
        }

    def _exploit_best(self, state: Tuple) -> Tuple[bool, bool]:
        """
        Select patterns with highest Q-value.

        Limitations:
        - If state never seen: defaults to both enabled (safe but expensive)
        - Greedy selection (no lookahead to future states)
        """
        # Get Q-values for this state
        state_q = self.q_table.get(state, {})

        if not state_q:
            # No experience: default to both enabled (safe)
            logger.debug("[RL] Unknown state, defaulting to both patterns")
            return (True, True)

        # Find action with highest Q-value
        best_action = max(state_q.items(), key=lambda x: x[1])
        reflection, cot = best_action[0]
        q_value = best_action[1]

        logger.debug(f"[RL] Best action Q-value: {q_value:.3f}")

        return (reflection, cot)

    def update(self, state: Tuple, action: Tuple[bool, bool], reward: float):
        """
        Update Q-value using Q-learning formula.

        Q(s,a) = Q(s,a) + α * (r - Q(s,a))

        Args:
            state: State features
            action: (enable_reflection, enable_cot)
            reward: Outcome reward (0-1)

        Limitations:
        - Assumes immediate reward (no future state consideration)
        - Fixed learning rate (doesn't decay over time)
        - May oscillate if rewards are noisy
        """
        # Initialize state if new
        if state not in self.q_table:
            self.q_table[state] = {}

        # Get current Q-value (default 0.5 if new action)
        current_q = self.q_table[state].get(action, 0.5)

        # Q-learning update
        new_q = current_q + self.learning_rate * (reward - current_q)

        self.q_table[state][action] = new_q

        logger.info(f"[RL] Updated Q-value: {current_q:.3f} -> {new_q:.3f} "
                   f"(reward: {reward:.3f})")

        # Save updated Q-table
        self.save_q_table()

    def calculate_reward(self, final_analysis: Dict, tokens_used: int,
                        patterns_used: Dict[str, bool]) -> float:
        """
        Calculate reward based on analysis quality and token efficiency.

        Args:
            final_analysis: Final analysis output
            tokens_used: Total tokens consumed
            patterns_used: Which patterns were enabled

        Returns:
            Reward 0-1 (higher = better)

        Reward Formula:
        - 60% Quality (confidence, findings, recommendations)
        - 40% Token efficiency (lower = better)

        Limitations:
        - Assumes quality metrics are accurate
        - Token baseline estimates may be wrong
        - Weights (60/40) are arbitrary
        - Doesn't account for response time
        """
        # 1. Quality component (0-1)
        confidence = final_analysis.get('confidence_assessment', {}).get(
            'overall_confidence', 0.5)

        findings = final_analysis.get('critical_findings', [])
        findings_score = min(len(findings) / 5.0, 1.0)

        recommendations = final_analysis.get('prioritized_recommendations', [])
        rec_score = min(len(recommendations) / 5.0, 1.0)

        quality = (
            0.4 * confidence +
            0.3 * findings_score +
            0.3 * rec_score
        )

        # 2. Token efficiency component (0-1)
        # Baseline: ~10k tokens without patterns
        # With both patterns: ~15k tokens
        baseline_tokens = 10000

        # Estimate expected tokens based on patterns used
        if patterns_used['enable_reflection'] and patterns_used['enable_cot']:
            expected_tokens = 15000
        elif patterns_used['enable_reflection'] or patterns_used['enable_cot']:
            expected_tokens = 12500
        else:
            expected_tokens = 10000

        # Efficiency: How much under expected?
        token_efficiency = 1.0 - ((tokens_used - baseline_tokens) /
                                 (expected_tokens - baseline_tokens + 1))
        token_efficiency = max(0, min(1, token_efficiency))

        # 3. Combined reward (60% quality, 40% efficiency)
        reward = 0.6 * quality + 0.4 * token_efficiency

        logger.info(f"[RL] Reward breakdown: quality={quality:.3f}, "
                   f"efficiency={token_efficiency:.3f}, total={reward:.3f}")

        return reward

    def save_q_table(self):
        """Save Q-table to disk."""
        # Convert tuple keys to strings for JSON serialization
        serializable = {}
        for state, actions in self.q_table.items():
            state_key = str(state)
            serializable[state_key] = {
                str(action): q_value for action, q_value in actions.items()
            }

        with open(self.q_table_path, 'w') as f:
            json.dump({
                'q_table': serializable,
                'stats': {
                    'total_queries': self.total_queries,
                    'exploration_count': self.exploration_count,
                    'exploitation_count': self.exploitation_count,
                    'epsilon': self.epsilon,
                    'learning_rate': self.learning_rate
                }
            }, f, indent=2)

        logger.debug(f"[RL] Saved Q-table: {len(self.q_table)} states")

    def load_q_table(self):
        """Load Q-table from disk if exists."""
        if not self.q_table_path.exists():
            logger.info("[RL] No existing Q-table, starting fresh")
            return

        try:
            with open(self.q_table_path, 'r') as f:
                data = json.load(f)

            # Convert string keys back to tuples
            q_table_data = data.get('q_table', {})
            self.q_table = {}

            for state_str, actions in q_table_data.items():
                state = eval(state_str)  # Safe: we control the format
                self.q_table[state] = {}
                for action_str, q_value in actions.items():
                    action = eval(action_str)
                    self.q_table[state][action] = q_value

            # Load stats
            stats = data.get('stats', {})
            self.total_queries = stats.get('total_queries', 0)
            self.exploration_count = stats.get('exploration_count', 0)
            self.exploitation_count = stats.get('exploitation_count', 0)

            logger.info(f"[RL] Loaded Q-table: {len(self.q_table)} states, "
                       f"{self.total_queries} total queries")

        except Exception as e:
            logger.error(f"[RL] Error loading Q-table: {e}")
            logger.info("[RL] Starting with fresh Q-table")

    def get_stats(self) -> Dict:
        """Get RL learning statistics."""
        return {
            'total_queries': self.total_queries,
            'exploration_count': self.exploration_count,
            'exploitation_count': self.exploitation_count,
            'exploration_rate': self.exploration_count / max(self.total_queries, 1),
            'unique_states': len(self.q_table),
            'epsilon': self.epsilon,
            'learning_rate': self.learning_rate
        }
