"""
Structured Logging for AI Lead Generation Platform.

Uses structlog for JSON-formatted, contextualized logging.
All agent decisions, pipeline events, and errors are traceable.
"""

import logging
import sys
from typing import Any

import structlog
from structlog.types import Processor

from src.config import settings


def setup_logging() -> None:
    """Configure structured logging for the application."""
    
    # Determine log level from settings
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    
    # Shared processors for all log entries
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]
    
    if settings.debug:
        # Development: colored console output
        structlog.configure(
            processors=[
                *shared_processors,
                structlog.dev.ConsoleRenderer(colors=True),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(log_level),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        # Production: JSON output for log aggregation
        structlog.configure(
            processors=[
                *shared_processors,
                structlog.processors.format_exc_info,
                structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(log_level),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    
    # Configure standard library logging to use structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a logger instance with context binding.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Bound logger instance
        
    Example:
        logger = get_logger(__name__)
        logger.info("Processing lead", lead_id="123", domain="example.com")
    """
    return structlog.get_logger(name)


class AgentLogger:
    """Structured logger for agent operations.
    
    Provides specialized logging methods for agent lifecycle events.
    """
    
    def __init__(self, agent_name: str) -> None:
        self.logger = get_logger(f"agent.{agent_name}")
        self.agent_name = agent_name
    
    def tool_call(
        self,
        tool_name: str,
        input_data: dict[str, Any],
        *,
        execution_id: str | None = None,
    ) -> None:
        """Log a tool invocation."""
        self.logger.info(
            "tool_call",
            agent=self.agent_name,
            tool=tool_name,
            input=input_data,
            execution_id=execution_id,
        )
    
    def tool_result(
        self,
        tool_name: str,
        result: Any,
        *,
        duration_ms: float | None = None,
        execution_id: str | None = None,
    ) -> None:
        """Log a tool result."""
        self.logger.info(
            "tool_result",
            agent=self.agent_name,
            tool=tool_name,
            result_type=type(result).__name__,
            duration_ms=duration_ms,
            execution_id=execution_id,
        )
    
    def reasoning(
        self,
        reasoning_summary: str,
        *,
        decision: str | None = None,
        confidence: float | None = None,
        execution_id: str | None = None,
    ) -> None:
        """Log agent reasoning/decision."""
        self.logger.info(
            "agent_reasoning",
            agent=self.agent_name,
            reasoning=reasoning_summary,
            decision=decision,
            confidence=confidence,
            execution_id=execution_id,
        )
    
    def error(
        self,
        message: str,
        *,
        error_type: str,
        recoverable: bool = False,
        execution_id: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Log an agent error."""
        self.logger.error(
            message,
            agent=self.agent_name,
            error_type=error_type,
            recoverable=recoverable,
            execution_id=execution_id,
            **kwargs,
        )


class PipelineLogger:
    """Structured logger for pipeline operations."""
    
    def __init__(self, pipeline_name: str) -> None:
        self.logger = get_logger(f"pipeline.{pipeline_name}")
        self.pipeline_name = pipeline_name
    
    def stage_start(
        self,
        stage: str,
        *,
        input_summary: dict[str, Any] | None = None,
        execution_id: str | None = None,
    ) -> None:
        """Log pipeline stage start."""
        self.logger.info(
            "stage_start",
            pipeline=self.pipeline_name,
            stage=stage,
            input_summary=input_summary,
            execution_id=execution_id,
        )
    
    def stage_complete(
        self,
        stage: str,
        *,
        output_summary: dict[str, Any] | None = None,
        duration_ms: float | None = None,
        execution_id: str | None = None,
    ) -> None:
        """Log pipeline stage completion."""
        self.logger.info(
            "stage_complete",
            pipeline=self.pipeline_name,
            stage=stage,
            output_summary=output_summary,
            duration_ms=duration_ms,
            execution_id=execution_id,
        )
    
    def stage_error(
        self,
        stage: str,
        error: Exception,
        *,
        will_retry: bool = False,
        retry_count: int = 0,
        execution_id: str | None = None,
    ) -> None:
        """Log pipeline stage error."""
        self.logger.error(
            "stage_error",
            pipeline=self.pipeline_name,
            stage=stage,
            error=str(error),
            error_type=type(error).__name__,
            will_retry=will_retry,
            retry_count=retry_count,
            execution_id=execution_id,
            exc_info=True,
        )
    
    def event(
        self,
        event_type: str,
        *,
        data: dict[str, Any] | None = None,
        execution_id: str | None = None,
    ) -> None:
        """Log a pipeline event."""
        self.logger.info(
            event_type,
            pipeline=self.pipeline_name,
            data=data,
            execution_id=execution_id,
        )


class ComplianceLogger:
    """Specialized logger for compliance-related events."""
    
    def __init__(self) -> None:
        self.logger = get_logger("compliance")
    
    def violation(
        self,
        violation_type: str,
        *,
        resource: str,
        reason: str,
        action_taken: str = "blocked",
    ) -> None:
        """Log a compliance violation."""
        self.logger.warning(
            "compliance_violation",
            violation_type=violation_type,
            resource=resource,
            reason=reason,
            action_taken=action_taken,
        )
    
    def check_passed(
        self,
        check_type: str,
        *,
        resource: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log a passed compliance check."""
        self.logger.debug(
            "compliance_check_passed",
            check_type=check_type,
            resource=resource,
            details=details,
        )
    
    def audit(
        self,
        action: str,
        *,
        entity_type: str,
        entity_id: str,
        actor: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log an audit event."""
        self.logger.info(
            "audit_event",
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            actor=actor,
            details=details,
        )


# Initialize logging on module import
setup_logging()
