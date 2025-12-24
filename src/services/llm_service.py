"""
LLM Service for AI Lead Generation Platform.

Provides unified access to OpenRouter and HuggingFace hosted LLMs.
No local model execution - all inference via API.
"""

import json
from functools import lru_cache
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.config import settings
from src.utils.exceptions import LLMProviderError
from src.utils.logging import get_logger

logger = get_logger(__name__)


class LLMService:
    """Unified LLM service for hosted model inference.
    
    Supports OpenRouter (primary) and HuggingFace (fallback).
    All inference is via API - no local models.
    """
    
    def __init__(self) -> None:
        """Initialize LLM service with configured API clients."""
        self._validate_config()
        
        # HTTP client with timeout
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=10.0),
        )
        
        # Track usage for cost control
        self._request_count = 0
        self._total_tokens = 0
    
    def _validate_config(self) -> None:
        """Validate LLM configuration."""
        if not settings.has_llm_provider:
            raise LLMProviderError(
                "No LLM provider configured. Set OPENROUTER_API_KEY or HUGGINGFACE_API_KEY.",
                provider="none",
            )
    
    @property
    def provider(self) -> str:
        """Get the active provider name."""
        if settings.has_openrouter:
            return "openrouter"
        return "huggingface"
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.TimeoutException)),
        reraise=True,
    )
    async def complete(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        json_mode: bool = False,
    ) -> str:
        """Generate a completion from the LLM.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            model: Model to use (defaults to configured model)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            json_mode: If True, request JSON output
            
        Returns:
            Generated text
            
        Raises:
            LLMProviderError: If API call fails
        """
        # Use configured model: openrouter_model > provided model > default_llm_model
        if model is None:
            if settings.has_openrouter and settings.openrouter_model:
                model = settings.openrouter_model
            else:
                model = settings.default_llm_model
        
        if settings.has_openrouter:
            return await self._openrouter_complete(
                prompt,
                system_prompt=system_prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=json_mode,
            )
        else:
            return await self._huggingface_complete(
                prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
    
    async def _openrouter_complete(
        self,
        prompt: str,
        *,
        system_prompt: str | None,
        model: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> str:
        """Complete via OpenRouter API."""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        
        try:
            response = await self._client.post(
                f"{settings.openrouter_base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.openrouter_api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://ai-lead-platform.local",
                    "X-Title": "AI Lead Platform",
                },
                json=payload,
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Track usage
            if "usage" in data:
                self._total_tokens += data["usage"].get("total_tokens", 0)
            self._request_count += 1
            
            # Log request
            logger.debug(
                "llm_completion",
                provider="openrouter",
                model=model,
                prompt_length=len(prompt),
                response_tokens=data.get("usage", {}).get("completion_tokens"),
            )
            
            return data["choices"][0]["message"]["content"]
            
        except httpx.HTTPStatusError as e:
            logger.error(
                "openrouter_error",
                status_code=e.response.status_code,
                response=e.response.text[:500],
            )
            raise LLMProviderError(
                f"OpenRouter API error: {e.response.status_code}",
                provider="openrouter",
                model=model,
                status_code=e.response.status_code,
                response_body=e.response.text[:500],
            ) from e
    
    async def _huggingface_complete(
        self,
        prompt: str,
        *,
        system_prompt: str | None,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Complete via HuggingFace Inference API."""
        # Combine system prompt and user prompt
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        
        try:
            response = await self._client.post(
                "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2",
                headers={
                    "Authorization": f"Bearer {settings.huggingface_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "inputs": full_prompt,
                    "parameters": {
                        "temperature": temperature,
                        "max_new_tokens": max_tokens,
                        "return_full_text": False,
                    },
                },
            )
            response.raise_for_status()
            
            data = response.json()
            self._request_count += 1
            
            # HuggingFace returns a list
            if isinstance(data, list) and len(data) > 0:
                return data[0].get("generated_text", "")
            
            return str(data)
            
        except httpx.HTTPStatusError as e:
            logger.error(
                "huggingface_error",
                status_code=e.response.status_code,
                response=e.response.text[:500],
            )
            raise LLMProviderError(
                f"HuggingFace API error: {e.response.status_code}",
                provider="huggingface",
                status_code=e.response.status_code,
                response_body=e.response.text[:500],
            ) from e
    
    async def complete_json(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        model: str | None = None,
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        """Generate a JSON completion.
        
        Args:
            prompt: User prompt (should request JSON output)
            system_prompt: Optional system prompt
            model: Model to use
            temperature: Sampling temperature (lower for JSON)
            
        Returns:
            Parsed JSON response
            
        Raises:
            LLMProviderError: If API call fails
            json.JSONDecodeError: If response is not valid JSON
        """
        # Add JSON instruction to system prompt
        json_system = (system_prompt or "") + "\n\nRespond with valid JSON only."
        
        response = await self.complete(
            prompt,
            system_prompt=json_system.strip(),
            model=model,
            temperature=temperature,
            json_mode=True,
        )
        
        # Try to extract JSON from response
        response = response.strip()
        
        # Handle markdown code blocks
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        return json.loads(response.strip())
    
    @property
    def stats(self) -> dict[str, Any]:
        """Get usage statistics."""
        return {
            "provider": self.provider,
            "request_count": self._request_count,
            "total_tokens": self._total_tokens,
        }
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()


# Singleton instance
_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    """Get the LLM service singleton."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
