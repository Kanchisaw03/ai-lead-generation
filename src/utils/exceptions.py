"""
Custom Exceptions for AI Lead Generation Platform.

All exceptions inherit from LeadPlatformError for unified handling.
Each exception includes context for logging and debugging.
"""

from typing import Any


class LeadPlatformError(Exception):
    """Base exception for all platform errors."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "PLATFORM_ERROR",
        details: dict[str, Any] | None = None,
        recoverable: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
        self.recoverable = recoverable

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary for logging/API responses."""
        return {
            "error": self.code,
            "message": self.message,
            "details": self.details,
            "recoverable": self.recoverable,
        }


class ComplianceViolationError(LeadPlatformError):
    """Raised when an operation violates compliance rules.
    
    Examples:
    - Attempting to scrape a robots.txt blocked URL
    - Trying to access a login-protected page
    - Sending email without approval
    """

    def __init__(
        self,
        message: str,
        *,
        violation_type: str,
        resource: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            code="COMPLIANCE_VIOLATION",
            details={
                "violation_type": violation_type,
                "resource": resource,
                **(details or {}),
            },
            recoverable=False,  # Compliance violations are never recoverable
        )
        self.violation_type = violation_type
        self.resource = resource


class RateLimitExceededError(LeadPlatformError):
    """Raised when rate limits are exceeded."""

    def __init__(
        self,
        message: str,
        *,
        service: str,
        limit: int,
        window_seconds: int,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(
            message,
            code="RATE_LIMIT_EXCEEDED",
            details={
                "service": service,
                "limit": limit,
                "window_seconds": window_seconds,
                "retry_after": retry_after,
            },
            recoverable=True,  # Can retry after waiting
        )
        self.service = service
        self.retry_after = retry_after


class LLMProviderError(LeadPlatformError):
    """Raised when LLM provider API fails."""

    def __init__(
        self,
        message: str,
        *,
        provider: str,
        model: str | None = None,
        status_code: int | None = None,
        response_body: str | None = None,
    ) -> None:
        super().__init__(
            message,
            code="LLM_PROVIDER_ERROR",
            details={
                "provider": provider,
                "model": model,
                "status_code": status_code,
                "response_body": response_body,
            },
            recoverable=status_code in (429, 500, 502, 503, 504) if status_code else True,
        )
        self.provider = provider
        self.status_code = status_code


class ScrapingBlockedError(LeadPlatformError):
    """Raised when scraping is blocked by robots.txt or other mechanisms."""

    def __init__(
        self,
        message: str,
        *,
        url: str,
        reason: str,
        robots_txt_rule: str | None = None,
    ) -> None:
        super().__init__(
            message,
            code="SCRAPING_BLOCKED",
            details={
                "url": url,
                "reason": reason,
                "robots_txt_rule": robots_txt_rule,
            },
            recoverable=False,
        )
        self.url = url
        self.reason = reason


class ValidationError(LeadPlatformError):
    """Raised when input validation fails."""

    def __init__(
        self,
        message: str,
        *,
        field: str | None = None,
        value: Any = None,
        constraints: list[str] | None = None,
    ) -> None:
        super().__init__(
            message,
            code="VALIDATION_ERROR",
            details={
                "field": field,
                "value": str(value) if value is not None else None,
                "constraints": constraints,
            },
            recoverable=True,  # User can fix input
        )
        self.field = field


class PipelineExecutionError(LeadPlatformError):
    """Raised when a pipeline execution fails."""

    def __init__(
        self,
        message: str,
        *,
        pipeline_name: str,
        stage: str,
        input_data: dict[str, Any] | None = None,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            message,
            code="PIPELINE_EXECUTION_ERROR",
            details={
                "pipeline_name": pipeline_name,
                "stage": stage,
                "input_data": input_data,
                "cause": str(cause) if cause else None,
            },
            recoverable=True,  # Pipelines support retry
        )
        self.pipeline_name = pipeline_name
        self.stage = stage
        self.__cause__ = cause


class AgentExecutionError(LeadPlatformError):
    """Raised when an agent execution fails."""

    def __init__(
        self,
        message: str,
        *,
        agent_name: str,
        tool_name: str | None = None,
        reasoning: str | None = None,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            message,
            code="AGENT_EXECUTION_ERROR",
            details={
                "agent_name": agent_name,
                "tool_name": tool_name,
                "reasoning": reasoning,
                "cause": str(cause) if cause else None,
            },
            recoverable=True,
        )
        self.agent_name = agent_name
        self.__cause__ = cause


class EnrichmentError(LeadPlatformError):
    """Raised when lead enrichment fails."""

    def __init__(
        self,
        message: str,
        *,
        provider: str,
        domain: str | None = None,
        email: str | None = None,
    ) -> None:
        super().__init__(
            message,
            code="ENRICHMENT_ERROR",
            details={
                "provider": provider,
                "domain": domain,
                "email": email,
            },
            recoverable=True,
        )
        self.provider = provider


class CostLimitExceededError(LeadPlatformError):
    """Raised when LLM cost limit is exceeded."""

    def __init__(
        self,
        message: str,
        *,
        current_spend: float,
        budget_limit: float,
        currency: str = "USD",
    ) -> None:
        super().__init__(
            message,
            code="COST_LIMIT_EXCEEDED",
            details={
                "current_spend": current_spend,
                "budget_limit": budget_limit,
                "currency": currency,
            },
            recoverable=False,  # Requires budget increase
        )
        self.current_spend = current_spend
        self.budget_limit = budget_limit
