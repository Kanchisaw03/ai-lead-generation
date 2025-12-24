"""
Base Tool Class for LangChain Agent Integration.

All agent tools inherit from this base class.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

from langchain_core.tools import BaseTool as LCBaseTool
from pydantic import BaseModel

from src.services.rate_limiter import get_rate_limiter
from src.services.compliance_engine import get_compliance_engine
from src.utils.logging import AgentLogger


InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT")


@dataclass
class ToolResult:
    """Standardized tool result."""
    
    success: bool
    data: Any = None
    error: str | None = None
    source: str | None = None
    confidence: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "source": self.source,
            "confidence": self.confidence,
            "metadata": self.metadata,
        }


class BaseTool(ABC):
    """Base class for all agent tools.
    
    Provides:
    - Rate limiting integration
    - Compliance checking
    - Structured logging
    - Error handling
    """
    
    name: str = "base_tool"
    description: str = "Base tool"
    service_name: str = "default"  # For rate limiting
    
    def __init__(self) -> None:
        """Initialize tool with services."""
        self.rate_limiter = get_rate_limiter()
        self.compliance = get_compliance_engine()
        self.logger = AgentLogger(f"tool.{self.name}")
    
    @abstractmethod
    async def _execute(self, **kwargs: Any) -> ToolResult:
        """Execute the tool logic.
        
        Subclasses must implement this method.
        
        Args:
            **kwargs: Tool-specific arguments
            
        Returns:
            ToolResult with success/failure and data
        """
        pass
    
    async def run(self, **kwargs: Any) -> ToolResult:
        """Run the tool with rate limiting and error handling.
        
        Args:
            **kwargs: Tool-specific arguments
            
        Returns:
            ToolResult
        """
        # Log tool call
        self.logger.tool_call(self.name, kwargs)
        
        try:
            # Acquire rate limit
            await self.rate_limiter.acquire(self.service_name)
            
            # Execute tool
            import time
            start = time.time()
            result = await self._execute(**kwargs)
            duration_ms = (time.time() - start) * 1000
            
            # Log result
            self.logger.tool_result(
                self.name,
                result.data,
                duration_ms=duration_ms,
            )
            
            return result
            
        except Exception as e:
            self.logger.error(
                f"Tool execution failed: {e}",
                error_type=type(e).__name__,
            )
            return ToolResult(
                success=False,
                error=str(e),
                source=self.name,
            )
    
    def to_langchain_tool(self) -> LCBaseTool:
        """Convert to LangChain tool for agent use.
        
        Returns:
            LangChain BaseTool instance
        """
        from langchain_core.tools import StructuredTool
        
        async def _run_wrapper(**kwargs: Any) -> dict:
            result = await self.run(**kwargs)
            return result.to_dict()
        
        return StructuredTool.from_function(
            func=_run_wrapper,
            name=self.name,
            description=self.description,
            coroutine=_run_wrapper,
        )
