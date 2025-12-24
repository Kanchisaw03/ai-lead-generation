"""
Base Pipeline Class.

All pipelines inherit from this and follow consistent patterns.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Generic, TypeVar
import uuid

from tenacity import retry, stop_after_attempt, wait_exponential

from src.utils.logging import PipelineLogger
from src.utils.exceptions import PipelineExecutionError

InputT = TypeVar("InputT")
OutputT = TypeVar("OutputT")


class PipelineStatus(str, Enum):
    """Pipeline execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class PipelineEvent:
    """Structured event emitted by pipelines."""
    
    event_type: str
    pipeline_name: str
    execution_id: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    data: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type,
            "pipeline_name": self.pipeline_name,
            "execution_id": self.execution_id,
            "timestamp": self.timestamp.isoformat(),
            "data": self.data,
        }


@dataclass
class PipelineResult:
    """Result of a pipeline execution."""
    
    success: bool
    execution_id: str
    pipeline_name: str
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    duration_ms: float = 0.0
    events: list[PipelineEvent] = field(default_factory=list)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "execution_id": self.execution_id,
            "pipeline_name": self.pipeline_name,
            "data": self.data,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


class BasePipeline(ABC, Generic[InputT, OutputT]):
    """Base class for all async pipelines.
    
    Features:
    - Independent execution
    - Retry support with exponential backoff
    - Intermediate state storage
    - Structured event emission
    """
    
    name: str = "base_pipeline"
    max_retries: int = 3
    
    def __init__(self) -> None:
        """Initialize pipeline."""
        self.logger = PipelineLogger(self.name)
        self._state: dict[str, Any] = {}
    
    @abstractmethod
    async def _execute(
        self,
        input_data: InputT,
        execution_id: str,
    ) -> OutputT:
        """Execute the pipeline logic.
        
        Subclasses must implement this method.
        """
        pass
    
    async def execute(self, input_data: InputT) -> PipelineResult:
        """Execute the pipeline with error handling and retries.
        
        Args:
            input_data: Pipeline-specific input
            
        Returns:
            PipelineResult with success/failure and data
        """
        import time
        
        execution_id = str(uuid.uuid4())
        start_time = time.time()
        events: list[PipelineEvent] = []
        
        # Emit start event
        start_event = PipelineEvent(
            event_type="pipeline_started",
            pipeline_name=self.name,
            execution_id=execution_id,
            data={"input_summary": self._summarize_input(input_data)},
        )
        events.append(start_event)
        self.logger.stage_start("execute", execution_id=execution_id)
        
        try:
            # Execute with retries
            result = await self._execute_with_retry(input_data, execution_id)
            
            duration_ms = (time.time() - start_time) * 1000
            
            # Emit completion event
            complete_event = PipelineEvent(
                event_type="pipeline_completed",
                pipeline_name=self.name,
                execution_id=execution_id,
                data={"output_summary": self._summarize_output(result)},
            )
            events.append(complete_event)
            
            self.logger.stage_complete(
                "execute",
                duration_ms=duration_ms,
                execution_id=execution_id,
            )
            
            return PipelineResult(
                success=True,
                execution_id=execution_id,
                pipeline_name=self.name,
                data=result if isinstance(result, dict) else {"result": result},
                duration_ms=duration_ms,
                events=events,
            )
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            # Emit failure event
            fail_event = PipelineEvent(
                event_type="pipeline_failed",
                pipeline_name=self.name,
                execution_id=execution_id,
                data={"error": str(e), "error_type": type(e).__name__},
            )
            events.append(fail_event)
            
            self.logger.stage_error(
                "execute",
                e,
                execution_id=execution_id,
            )
            
            return PipelineResult(
                success=False,
                execution_id=execution_id,
                pipeline_name=self.name,
                error=str(e),
                duration_ms=duration_ms,
                events=events,
            )
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        reraise=True,
    )
    async def _execute_with_retry(
        self,
        input_data: InputT,
        execution_id: str,
    ) -> OutputT:
        """Execute with automatic retries."""
        return await self._execute(input_data, execution_id)
    
    def save_state(self, execution_id: str, state: dict[str, Any]) -> None:
        """Save intermediate state (for recovery)."""
        self._state[execution_id] = {
            "state": state,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self.logger.event(
            "state_saved",
            data={"keys": list(state.keys())},
            execution_id=execution_id,
        )
    
    def get_state(self, execution_id: str) -> dict[str, Any] | None:
        """Get saved state for resume."""
        return self._state.get(execution_id, {}).get("state")
    
    def emit_event(self, event: PipelineEvent) -> None:
        """Emit a structured event."""
        self.logger.event(
            event.event_type,
            data=event.data,
            execution_id=event.execution_id,
        )
    
    def _summarize_input(self, input_data: Any) -> dict[str, Any]:
        """Summarize input for logging (override for custom)."""
        if isinstance(input_data, dict):
            return {k: type(v).__name__ for k, v in input_data.items()}
        return {"type": type(input_data).__name__}
    
    def _summarize_output(self, output_data: Any) -> dict[str, Any]:
        """Summarize output for logging (override for custom)."""
        if isinstance(output_data, dict):
            return {
                k: len(v) if isinstance(v, (list, dict)) else type(v).__name__
                for k, v in output_data.items()
            }
        return {"type": type(output_data).__name__}
