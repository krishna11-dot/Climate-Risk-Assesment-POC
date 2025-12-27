"""
Modular LLM Engine - Abstraction layer for swapping LLM providers.
Supports Groq and OpenRouter only.
"""

import yaml
import os
from typing import Dict, Any, Optional
from pathlib import Path
import json
import tiktoken
import uuid
import logging

from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from dotenv import load_dotenv

from src.utils.rate_limiter import get_rate_limiter, RateLimitExceeded


class LLMEngine:
    """
    Modular LLM abstraction layer.
    All agents receive an LLM engine instance instead of creating their own.
    """
    
    def __init__(self, role: str, config_path: str = "config/models.yaml"):
        """
        Initialize LLM engine for a specific role.

        Args:
            role: Agent role (e.g., "supervisor", "specialists", "synthesis", "judge")
            config_path: Path to model configuration file
        """
        self.role = role
        self.config = self._load_config(config_path)
        self.llm = self._initialize_llm()
        self.token_usage = {"total_input": 0, "total_output": 0}
        self.rate_limiter = get_rate_limiter()
        self.logger = logging.getLogger(f"{__name__}.{role}")

        # Get provider and model from config
        model_config = self.config['models'].get(self.role, {})
        self.provider = model_config.get('provider', 'groq')
        self.model_name = model_config.get('model', 'llama-3.1-8b-instant')
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load model configuration from YAML file."""
        load_dotenv()  # Load environment variables
        
        full_path = Path(config_path)
        if not full_path.exists():
            # Try from project root
            full_path = Path(__file__).parent.parent / config_path
            
        with open(full_path, 'r') as f:
            return yaml.safe_load(f)
    
    def _initialize_llm(self):
        """Initialize the appropriate LLM based on config."""
        model_config = self.config['models'].get(self.role)
        if not model_config:
            raise ValueError(f"No configuration found for role: {self.role}")
        
        provider = model_config['provider']
        model_name = model_config['model']
        temperature = model_config['temperature']
        max_tokens = model_config.get('max_tokens', 4000)
        
        if provider == "groq":
            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                raise ValueError("GROQ_API_KEY not found in environment variables")
            return ChatGroq(
                api_key=api_key,
                model=model_name,
                temperature=temperature,
                max_tokens=max_tokens
            )
        elif provider == "openrouter":
            api_key = os.getenv("OPENROUTER_API_KEY")
            if not api_key:
                raise ValueError("OPENROUTER_API_KEY not found in environment variables")
            return ChatOpenAI(
                api_key=api_key,
                base_url="https://openrouter.ai/api/v1",
                model=model_name,
                temperature=temperature,
                max_tokens=max_tokens
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}. Only 'groq' and 'openrouter' are supported.")
    
    def invoke(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        Invoke LLM with a prompt, with smart rate limiting and failover.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt

        Returns:
            LLM response as string
        """
        request_id = str(uuid.uuid4())
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        # Estimate token usage
        estimated_tokens = self._count_tokens(prompt)
        if system_prompt:
            estimated_tokens += self._count_tokens(system_prompt)

        # Try with rate limiting and retry logic
        max_retries = 3
        current_provider = self.provider
        current_model = self.model_name

        for attempt in range(max_retries):
            try:
                # Wait if needed (rate limiter handles spacing and limits)
                self.rate_limiter.wait_if_needed(
                    current_provider,
                    current_model,
                    estimated_tokens
                )

                # Make API call
                response = self.llm.invoke(messages)

                # Success - clear retry count and track usage
                self.rate_limiter.clear_retry_count(request_id)

                input_tokens = self._count_tokens(prompt)
                if system_prompt:
                    input_tokens += self._count_tokens(system_prompt)
                output_tokens = self._count_tokens(response.content)
                self.token_usage["total_input"] += input_tokens
                self.token_usage["total_output"] += output_tokens

                return response.content

            except RateLimitExceeded as e:
                if e.should_failover:
                    # Switch to OpenRouter
                    self.logger.warning(f"Failing over to OpenRouter for {self.role}")
                    self._switch_to_openrouter()
                    current_provider = 'openrouter'
                    current_model = self.model_name
                    continue
                else:
                    raise

            except Exception as e:
                error_msg = str(e)

                # Check if it's a 429 rate limit error
                if '429' in error_msg or 'rate_limit' in error_msg.lower():
                    # Parse retry-after if available
                    retry_after = self._parse_retry_after_from_error(error_msg)

                    # Let rate limiter handle backoff
                    should_retry = self.rate_limiter.handle_429_error(
                        current_provider,
                        request_id,
                        retry_after
                    )

                    if should_retry:
                        self.logger.info(f"Retrying after 429 error (attempt {attempt + 1}/{max_retries})")
                        continue
                    else:
                        # Max retries exceeded - try failover
                        if self.rate_limiter.should_failover() and current_provider == 'groq':
                            self.logger.warning("Max retries exceeded. Failing over to OpenRouter")
                            self._switch_to_openrouter()
                            current_provider = 'openrouter'
                            current_model = self.model_name
                            continue
                        else:
                            raise

                # Other errors - re-raise
                self.logger.error(f"LLM invocation error: {error_msg}")
                raise

        # Should not reach here
        raise Exception(f"Failed to invoke LLM after {max_retries} attempts")
    
    def invoke_with_json(self, prompt: str, system_prompt: Optional[str] = None, 
                         max_retries: int = 3) -> Dict[str, Any]:
        """
        Invoke LLM and parse JSON output with retry logic.
        
        Args:
            prompt: User prompt (should specify JSON output format)
            system_prompt: Optional system prompt
            max_retries: Maximum number of retry attempts
            
        Returns:
            Parsed JSON dict
        """
        for attempt in range(max_retries):
            try:
                response = self.invoke(prompt, system_prompt)
                
                # Try to extract JSON from response
                json_str = self._extract_json(response)
                parsed = json.loads(json_str)
                
                return parsed
            except json.JSONDecodeError as e:
                if attempt < max_retries - 1:
                    # Make prompt stricter for retry
                    prompt = self._make_stricter_prompt(prompt, attempt, str(e))
                    continue
                else:
                    raise ValueError(f"Failed to parse JSON after {max_retries} attempts: {e}")
        
        return {}
    
    def _extract_json(self, response: str) -> str:
        """Extract JSON from LLM response (handles markdown code blocks)."""
        response = response.strip()
        
        # Remove markdown code blocks if present
        if response.startswith("```json"):
            response = response[7:]
        elif response.startswith("```"):
            response = response[3:]
        
        if response.endswith("```"):
            response = response[:-3]
        
        response = response.strip()
        
        # Find first { and last }
        start = response.find('{')
        end = response.rfind('}')
        
        if start != -1 and end != -1:
            return response[start:end+1]
        
        return response
    
    def _make_stricter_prompt(self, original_prompt: str, attempt: int, error: str) -> str:
        """Make prompt stricter after failed JSON parsing."""
        stricter = f"""{original_prompt}

CRITICAL ERROR on attempt {attempt + 1}: {error}

Your previous output was NOT valid JSON. You MUST output ONLY valid JSON with no additional text.
Do NOT include markdown code blocks, explanations, or any text before or after the JSON.
Start your response with {{ and end with }}.

JSON Output:"""
        return stricter
    
    def _count_tokens(self, text: str) -> int:
        """Approximate token count."""
        try:
            encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))
        except:
            # Fallback: rough approximation
            return len(text) // 4
    
    def get_token_usage(self) -> Dict[str, int]:
        """Get total token usage for this engine instance."""
        return self.token_usage.copy()

    def reset_token_usage(self):
        """Reset token usage counters."""
        self.token_usage = {"total_input": 0, "total_output": 0}

    def _switch_to_openrouter(self):
        """Switch from Groq to OpenRouter as fallback provider."""
        # Map role names (supervisor, specialists, synthesis, judge) to model types
        role_to_type = {
            'supervisor': 'routing',
            'specialists': 'analysis',
            'synthesis': 'synthesis',
            'judge': 'judge',
            'reflection': 'analysis'
        }

        model_type = role_to_type.get(self.role, 'routing')
        openrouter_config = self.config['models']['openrouter'].get(model_type)

        if not openrouter_config:
            # Fallback to routing if not found
            openrouter_config = self.config['models']['openrouter']['routing']

        self.provider = 'openrouter'
        self.model_name = openrouter_config['model']

        # Reinitialize LLM with OpenRouter
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY not found - cannot failover")

        self.llm = ChatOpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            model=self.model_name,
            temperature=openrouter_config['temperature'],
            max_tokens=4000
        )

        self.logger.info(f"Switched to OpenRouter model: {self.model_name}")

    def _parse_retry_after_from_error(self, error_msg: str) -> Optional[int]:
        """Extract retry-after value from error message if present."""
        import re
        match = re.search(r'retry[_\s-]?after[:\s]+(\d+)', error_msg, re.IGNORECASE)
        if match:
            return int(match.group(1))
        return None

    def get_rate_limit_stats(self) -> Dict:
        """Get current rate limit usage statistics."""
        return self.rate_limiter.get_usage_stats()


class LLMEngineFactory:
    """Factory for creating LLM engines."""
    
    @staticmethod
    def create(role: str, config_path: str = "config/models.yaml") -> LLMEngine:
        """Create an LLM engine for the specified role."""
        return LLMEngine(role, config_path)
    
    @staticmethod
    def create_all() -> Dict[str, LLMEngine]:
        """Create LLM engines for all roles."""
        roles = ["supervisor", "specialists", "synthesis", "judge", "reflection"]
        return {role: LLMEngine(role) for role in roles}
