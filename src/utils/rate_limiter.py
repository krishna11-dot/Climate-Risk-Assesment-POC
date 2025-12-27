"""
Smart Rate Limiter for Groq and OpenRouter APIs

Handles:
- Request spacing to avoid bursts
- Token tracking per minute
- Exponential backoff on 429 errors
- Automatic provider failover
- Daily usage tracking
"""

import time
import logging
from collections import deque
from typing import Dict, Optional, Literal
from datetime import datetime, timedelta
import yaml
from pathlib import Path


class SmartRateLimiter:
    """
    Intelligent rate limiter that manages API calls across Groq and OpenRouter.

    Features:
    - Prevents rate limit errors by proactive spacing
    - Tracks tokens per minute (TPM) and requests per day (RPD)
    - Exponential backoff on 429 errors
    - Automatic failover from Groq to OpenRouter
    - Daily budget tracking
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize rate limiter with configuration.

        Args:
            config_path: Path to models.yaml config file
        """
        self.logger = logging.getLogger(__name__)

        # Load rate limits from config
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / "config" / "models.yaml"

        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
            self.rate_limits = config.get('rate_limits', {})

        # Request tracking queues (timestamps)
        self.groq_requests = deque()
        self.openrouter_requests = deque()

        # Token tracking (resets every minute)
        self.groq_tokens_this_minute = 0
        self.token_minute_start = time.time()

        # Daily tracking (resets at midnight)
        self.daily_usage = {
            'groq_8b': {'requests': 0, 'limit': 14400, 'model': 'llama-3.1-8b-instant'},
            'groq_70b': {'requests': 0, 'limit': 1000, 'model': 'llama-3.3-70b-versatile'},
            'openrouter': {'requests': 0, 'limit': float('inf')}
        }
        self.usage_date = datetime.now().date()

        # Current provider state
        self.current_provider = 'groq'
        self.failover_active = False

        # Retry tracking
        self.retry_counts = {}  # key: request_id, value: retry_count

    def _reset_if_new_day(self):
        """Reset daily counters if it's a new day."""
        today = datetime.now().date()
        if today != self.usage_date:
            self.logger.info(f"New day detected. Resetting daily usage counters.")
            for key in self.daily_usage:
                self.daily_usage[key]['requests'] = 0
            self.usage_date = today
            self.failover_active = False

    def _reset_token_minute(self):
        """Reset token counter if minute has passed."""
        now = time.time()
        if now - self.token_minute_start >= 60:
            self.groq_tokens_this_minute = 0
            self.token_minute_start = now

    def _get_request_queue(self, provider: str) -> deque:
        """Get the appropriate request queue for a provider."""
        return self.groq_requests if provider == 'groq' else self.openrouter_requests

    def _get_rpm_limit(self, provider: str) -> int:
        """Get requests per minute limit for provider."""
        if provider == 'groq':
            return 30  # Conservative limit for all Groq models
        else:  # openrouter
            return 20

    def _get_spacing_seconds(self, provider: str) -> float:
        """Get recommended spacing between requests."""
        rpm = self._get_rpm_limit(provider)
        return 60.0 / rpm  # Distribute requests evenly across minute

    def check_daily_budget(self, model: str) -> bool:
        """
        Check if we have daily budget remaining for this model.

        Args:
            model: Model name (e.g., 'llama-3.1-8b-instant')

        Returns:
            True if budget available, False if exhausted
        """
        self._reset_if_new_day()

        # Determine which budget to check
        if '8b' in model.lower():
            budget_key = 'groq_8b'
        elif '70b' in model.lower() or '33' in model.lower():
            budget_key = 'groq_70b'
        else:
            budget_key = 'openrouter'

        usage = self.daily_usage[budget_key]

        # Check if approaching limit (90% threshold)
        if usage['requests'] >= usage['limit'] * 0.9:
            self.logger.warning(
                f"Daily budget for {budget_key} at {usage['requests']}/{usage['limit']} "
                f"({usage['requests']/usage['limit']*100:.1f}%)"
            )

            if usage['requests'] >= usage['limit']:
                self.logger.error(f"Daily limit exhausted for {budget_key}")
                return False

        return True

    def wait_if_needed(
        self,
        provider: str,
        model: str,
        estimated_tokens: int = 500
    ):
        """
        Smart waiting before making API request.

        Implements:
        - Request spacing (avoid bursts)
        - Token per minute limits
        - Request per minute limits
        - Daily budget checks

        Args:
            provider: 'groq' or 'openrouter'
            model: Model name
            estimated_tokens: Expected token usage
        """
        self._reset_if_new_day()
        self._reset_token_minute()

        # Check daily budget first
        if not self.check_daily_budget(model):
            if provider == 'groq' and not self.failover_active:
                self.logger.warning("Groq daily limit reached. Switching to OpenRouter.")
                self.failover_active = True
                raise RateLimitExceeded("Groq daily limit exceeded", should_failover=True)
            else:
                raise RateLimitExceeded("All providers exhausted")

        requests_queue = self._get_request_queue(provider)
        rpm_limit = self._get_rpm_limit(provider)
        spacing = self._get_spacing_seconds(provider)

        now = time.time()

        # Clean old requests (older than 60 seconds)
        while requests_queue and now - requests_queue[0] > 60:
            requests_queue.popleft()

        # Check RPM limit
        if len(requests_queue) >= rpm_limit:
            wait_time = 60 - (now - requests_queue[0]) + 1
            self.logger.warning(
                f"{provider} RPM limit ({rpm_limit}) reached. "
                f"Waiting {wait_time:.1f}s"
            )
            time.sleep(wait_time)
            requests_queue.clear()
            now = time.time()

        # Check TPM limit (Groq only)
        if provider == 'groq':
            if self.groq_tokens_this_minute + estimated_tokens > 6000:
                wait_time = 60 - (now - self.token_minute_start)
                self.logger.warning(
                    f"Groq TPM limit approaching "
                    f"({self.groq_tokens_this_minute + estimated_tokens}/6000). "
                    f"Waiting {wait_time:.1f}s"
                )
                time.sleep(wait_time)
                self.groq_tokens_this_minute = 0
                self.token_minute_start = time.time()
                now = time.time()

        # Enforce spacing between requests (smooth distribution)
        if requests_queue:
            time_since_last = now - requests_queue[-1]
            if time_since_last < spacing:
                wait = spacing - time_since_last
                self.logger.debug(
                    f"Spacing requests: waiting {wait:.2f}s "
                    f"(1 request per {spacing:.2f}s)"
                )
                time.sleep(wait)

        # Record this request
        requests_queue.append(time.time())

        if provider == 'groq':
            self.groq_tokens_this_minute += estimated_tokens

        # Update daily usage
        if '8b' in model.lower():
            self.daily_usage['groq_8b']['requests'] += 1
        elif '70b' in model.lower() or '33' in model.lower():
            self.daily_usage['groq_70b']['requests'] += 1
        else:
            self.daily_usage['openrouter']['requests'] += 1

    def handle_429_error(
        self,
        provider: str,
        request_id: str,
        retry_after: Optional[int] = None
    ) -> bool:
        """
        Handle 429 rate limit error with exponential backoff.

        Args:
            provider: 'groq' or 'openrouter'
            request_id: Unique identifier for this request
            retry_after: Seconds to wait from retry-after header

        Returns:
            True if should retry, False if max retries exceeded
        """
        # Track retry count for this request
        if request_id not in self.retry_counts:
            self.retry_counts[request_id] = 0

        self.retry_counts[request_id] += 1
        retry_num = self.retry_counts[request_id]

        # Max 3 retries
        if retry_num > 3:
            self.logger.error(
                f"{provider} max retries (3) exceeded for request {request_id}"
            )
            # Clean up
            del self.retry_counts[request_id]
            return False

        # Calculate wait time
        if retry_after:
            wait_time = retry_after
            self.logger.info(f"Using retry-after header: {wait_time}s")
        else:
            # Exponential backoff: 2s, 4s, 8s
            wait_time = min(2 ** retry_num, 60)

        self.logger.warning(
            f"{provider} returned 429 error. "
            f"Retry {retry_num}/3 after {wait_time}s"
        )

        time.sleep(wait_time)

        # Clear request history to reset
        requests_queue = self._get_request_queue(provider)
        requests_queue.clear()

        if provider == 'groq':
            self.groq_tokens_this_minute = 0
            self.token_minute_start = time.time()

        return True

    def clear_retry_count(self, request_id: str):
        """Clear retry count after successful request."""
        if request_id in self.retry_counts:
            del self.retry_counts[request_id]

    def get_usage_stats(self) -> Dict:
        """
        Get current usage statistics.

        Returns:
            Dictionary with usage stats per provider/model
        """
        self._reset_if_new_day()

        return {
            'date': self.usage_date.isoformat(),
            'groq_8b': {
                'requests': self.daily_usage['groq_8b']['requests'],
                'limit': self.daily_usage['groq_8b']['limit'],
                'remaining': self.daily_usage['groq_8b']['limit'] - self.daily_usage['groq_8b']['requests'],
                'percentage': (self.daily_usage['groq_8b']['requests'] / self.daily_usage['groq_8b']['limit']) * 100
            },
            'groq_70b': {
                'requests': self.daily_usage['groq_70b']['requests'],
                'limit': self.daily_usage['groq_70b']['limit'],
                'remaining': self.daily_usage['groq_70b']['limit'] - self.daily_usage['groq_70b']['requests'],
                'percentage': (self.daily_usage['groq_70b']['requests'] / self.daily_usage['groq_70b']['limit']) * 100
            },
            'groq_tokens_this_minute': self.groq_tokens_this_minute,
            'failover_active': self.failover_active,
            'current_provider': self.current_provider
        }

    def should_failover(self) -> bool:
        """
        Check if we should failover to OpenRouter.

        Returns:
            True if failover recommended
        """
        self._reset_if_new_day()

        # Failover if Groq 70B model is exhausted
        if self.daily_usage['groq_70b']['requests'] >= self.daily_usage['groq_70b']['limit'] * 0.95:
            return True

        # Failover if already marked active
        return self.failover_active


class RateLimitExceeded(Exception):
    """Custom exception for rate limit errors."""
    def __init__(self, message: str, should_failover: bool = False):
        super().__init__(message)
        self.should_failover = should_failover


# Singleton instance
_rate_limiter_instance = None

def get_rate_limiter() -> SmartRateLimiter:
    """Get singleton rate limiter instance."""
    global _rate_limiter_instance
    if _rate_limiter_instance is None:
        _rate_limiter_instance = SmartRateLimiter()
    return _rate_limiter_instance
