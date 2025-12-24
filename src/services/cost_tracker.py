"""
Cost Tracker for AI Lead Generation Platform.

Monitors LLM usage costs and enforces budget limits.
"""

import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from src.config import settings
from src.utils.exceptions import CostLimitExceededError
from src.utils.logging import get_logger

logger = get_logger(__name__)


# Approximate cost per 1K tokens (input/output) for various models
MODEL_COSTS = {
    # OpenRouter prices (as of 2024)
    "anthropic/claude-3-haiku": {"input": 0.00025, "output": 0.00125},
    "anthropic/claude-3-sonnet": {"input": 0.003, "output": 0.015},
    "anthropic/claude-3-opus": {"input": 0.015, "output": 0.075},
    "openai/gpt-4-turbo": {"input": 0.01, "output": 0.03},
    "openai/gpt-4": {"input": 0.03, "output": 0.06},
    "openai/gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "meta-llama/llama-3-70b-instruct": {"input": 0.0008, "output": 0.0008},
    "mistralai/mixtral-8x7b-instruct": {"input": 0.0006, "output": 0.0006},
    # Default fallback
    "default": {"input": 0.001, "output": 0.002},
}


@dataclass
class UsageRecord:
    """Record of a single LLM usage."""
    
    timestamp: datetime
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    request_id: str | None = None


@dataclass
class CostTracker:
    """Track and control LLM costs.
    
    Monitors usage, calculates costs, and enforces budget limits.
    """
    
    monthly_budget_usd: float = field(default_factory=lambda: settings.monthly_llm_budget_usd)
    alert_threshold: float = field(default_factory=lambda: settings.alert_threshold_percent / 100.0)
    
    # Internal state
    _records: list[UsageRecord] = field(default_factory=list)
    _current_month_start: datetime = field(default_factory=lambda: datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0))
    _alert_sent: bool = field(default=False)
    
    def record_usage(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        *,
        request_id: str | None = None,
    ) -> float:
        """Record LLM usage and calculate cost.
        
        Args:
            model: Model used
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            request_id: Optional request ID
            
        Returns:
            Cost of this request in USD
        """
        # Reset if new month
        self._check_month_reset()
        
        # Calculate cost
        cost = self._calculate_cost(model, input_tokens, output_tokens)
        
        # Record usage
        record = UsageRecord(
            timestamp=datetime.now(),
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost,
            request_id=request_id,
        )
        self._records.append(record)
        
        # Log usage
        logger.info(
            "llm_usage_recorded",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost,
            monthly_total=self.monthly_spend,
        )
        
        # Check alerts
        self._check_alerts()
        
        return cost
    
    def _calculate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for token usage.
        
        Args:
            model: Model name
            input_tokens: Input token count
            output_tokens: Output token count
            
        Returns:
            Cost in USD
        """
        # Get model pricing
        costs = MODEL_COSTS.get(model, MODEL_COSTS["default"])
        
        input_cost = (input_tokens / 1000) * costs["input"]
        output_cost = (output_tokens / 1000) * costs["output"]
        
        return round(input_cost + output_cost, 6)
    
    def _check_month_reset(self) -> None:
        """Reset tracking if new month."""
        now = datetime.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        if month_start > self._current_month_start:
            logger.info(
                "cost_tracker_reset",
                previous_month_total=self.monthly_spend,
                new_month=month_start.strftime("%Y-%m"),
            )
            self._records = []
            self._current_month_start = month_start
            self._alert_sent = False
    
    def _check_alerts(self) -> None:
        """Check if budget alerts should be sent."""
        spend_ratio = self.monthly_spend / self.monthly_budget_usd
        
        if spend_ratio >= 1.0:
            logger.error(
                "budget_exceeded",
                monthly_spend=self.monthly_spend,
                budget=self.monthly_budget_usd,
            )
        elif spend_ratio >= self.alert_threshold and not self._alert_sent:
            logger.warning(
                "budget_alert",
                monthly_spend=self.monthly_spend,
                budget=self.monthly_budget_usd,
                percentage=int(spend_ratio * 100),
            )
            self._alert_sent = True
    
    @property
    def monthly_spend(self) -> float:
        """Get current month's total spend."""
        self._check_month_reset()
        return sum(r.cost_usd for r in self._records)
    
    @property
    def remaining_budget(self) -> float:
        """Get remaining budget for the month."""
        return max(0, self.monthly_budget_usd - self.monthly_spend)
    
    @property
    def budget_percentage_used(self) -> float:
        """Get percentage of budget used."""
        return (self.monthly_spend / self.monthly_budget_usd) * 100
    
    def check_budget(self, estimated_cost: float = 0.01) -> bool:
        """Check if there's budget for a request.
        
        Args:
            estimated_cost: Estimated cost of upcoming request
            
        Returns:
            True if budget available
            
        Raises:
            CostLimitExceededError: If budget exceeded
        """
        if self.monthly_spend + estimated_cost > self.monthly_budget_usd:
            raise CostLimitExceededError(
                f"Monthly LLM budget exceeded",
                current_spend=self.monthly_spend,
                budget_limit=self.monthly_budget_usd,
            )
        return True
    
    def get_stats(self) -> dict[str, Any]:
        """Get usage statistics.
        
        Returns:
            Statistics dictionary
        """
        self._check_month_reset()
        
        # Aggregate by model
        by_model: dict[str, dict] = {}
        for record in self._records:
            if record.model not in by_model:
                by_model[record.model] = {
                    "requests": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost_usd": 0.0,
                }
            by_model[record.model]["requests"] += 1
            by_model[record.model]["input_tokens"] += record.input_tokens
            by_model[record.model]["output_tokens"] += record.output_tokens
            by_model[record.model]["cost_usd"] += record.cost_usd
        
        return {
            "month": self._current_month_start.strftime("%Y-%m"),
            "budget_usd": self.monthly_budget_usd,
            "spent_usd": round(self.monthly_spend, 4),
            "remaining_usd": round(self.remaining_budget, 4),
            "percentage_used": round(self.budget_percentage_used, 1),
            "total_requests": len(self._records),
            "by_model": by_model,
        }


# Singleton instance
_cost_tracker: CostTracker | None = None


def get_cost_tracker() -> CostTracker:
    """Get the cost tracker singleton."""
    global _cost_tracker
    if _cost_tracker is None:
        _cost_tracker = CostTracker()
    return _cost_tracker
