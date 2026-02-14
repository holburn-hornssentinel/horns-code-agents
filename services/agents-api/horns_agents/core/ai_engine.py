"""AI engine integration with Gemini 2.5 Flash."""

import hashlib
from typing import Any, Dict, List, Optional
import google.genai as genai
from horns_agents.core.config import AIConfig


class GeminiEngine:
    """Gemini AI engine with caching and cost tracking."""

    # Approximate costs (as of Feb 2025)
    COST_PER_1K_INPUT_TOKENS = 0.0001
    COST_PER_1K_OUTPUT_TOKENS = 0.0003

    def __init__(self, config: AIConfig):
        """Initialize Gemini engine.

        Args:
            config: AI configuration
        """
        self.config = config
        self.cache: Dict[str, str] = {}
        self.total_cost = 0.0
        self.total_input_tokens = 0
        self.total_output_tokens = 0

        if config.is_configured:
            self.client = genai.Client(api_key=config.api_key)
            self.model = config.model
        else:
            self.client = None
            self.model = None

    @property
    def is_available(self) -> bool:
        """Check if AI engine is available."""
        return self.client is not None

    async def analyze(
        self, prompt: str, context: Optional[str] = None, use_cache: bool = True
    ) -> Optional[str]:
        """Analyze content with AI.

        Args:
            prompt: Analysis prompt
            context: Optional context to include
            use_cache: Whether to use content-hash caching

        Returns:
            AI response or None if AI not available or error
        """
        if not self.is_available:
            return None

        # Build full prompt
        full_prompt = prompt
        if context:
            full_prompt = f"{context}\n\n{prompt}"

        # Check cache
        if use_cache and self.config.cache_enabled:
            cache_key = self._compute_cache_key(full_prompt)
            if cache_key in self.cache:
                return self.cache[cache_key]

        # Call Gemini with new API
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config={
                    "temperature": self.config.temperature,
                },
            )

            result = response.text if response.text else None

            # Track usage and cost
            if hasattr(response, "usage_metadata"):
                usage = response.usage_metadata
                self.total_input_tokens += getattr(usage, "prompt_token_count", 0)
                self.total_output_tokens += getattr(usage, "candidates_token_count", 0)

            self._update_cost()

            # Cache result
            if use_cache and self.config.cache_enabled and result:
                cache_key = self._compute_cache_key(full_prompt)
                self.cache[cache_key] = result

            return result

        except Exception:
            # Gracefully handle AI errors - tests should not fail due to AI
            return None

    async def analyze_batch(
        self, prompts: List[str], context: Optional[str] = None
    ) -> List[Optional[str]]:
        """Analyze multiple prompts in batch.

        Args:
            prompts: List of prompts to analyze
            context: Optional shared context

        Returns:
            List of AI responses (None for failures)
        """
        results = []

        # Process in batches of max_batch_size
        for i in range(0, len(prompts), self.config.max_batch_size):
            batch = prompts[i : i + self.config.max_batch_size]
            for prompt in batch:
                result = await self.analyze(prompt, context)
                results.append(result)

        return results

    def get_cost_summary(self) -> Dict[str, Any]:
        """Get cost and usage summary.

        Returns:
            Dictionary with cost and token usage statistics
        """
        return {
            "total_cost": round(self.total_cost, 4),
            "input_tokens": self.total_input_tokens,
            "output_tokens": self.total_output_tokens,
            "cache_size": len(self.cache),
        }

    def _compute_cache_key(self, content: str) -> str:
        """Compute cache key from content hash.

        Args:
            content: Content to hash

        Returns:
            SHA256 hash of content
        """
        return hashlib.sha256(content.encode()).hexdigest()

    def _update_cost(self) -> None:
        """Update total cost based on token usage."""
        input_cost = (self.total_input_tokens / 1000) * self.COST_PER_1K_INPUT_TOKENS
        output_cost = (
            self.total_output_tokens / 1000
        ) * self.COST_PER_1K_OUTPUT_TOKENS
        self.total_cost = input_cost + output_cost
