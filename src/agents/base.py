"""
Base Agent Class for LangChain Integration.

All agents inherit from this class and follow the same patterns:
- Stateless execution
- Structured JSON output
- Reasoning summary for traceability
- Graceful failure handling
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar
import uuid

from pydantic import BaseModel

from src.services.llm_service import get_llm_service, LLMService
from src.services.cost_tracker import get_cost_tracker
from src.utils.logging import AgentLogger
from src.utils.exceptions import AgentExecutionError


InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT", bound=BaseModel)


@dataclass
class AgentOutput:
    """Standardized agent output structure."""
    
    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    reasoning_summary: str = ""
    error: str | None = None
    execution_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    confidence: float = 0.0
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "data": self.data,
            "reasoning_summary": self.reasoning_summary,
            "error": self.error,
            "execution_id": self.execution_id,
            "confidence": self.confidence,
        }


class BaseAgent(ABC):
    """Base class for all LangChain agents.
    
    Design principles:
    - Stateless: No state between executions
    - Tool-based: Uses tools, not hallucinations
    - Structured: Returns JSON with reasoning_summary
    - Graceful: Fails gracefully with context
    """
    
    name: str = "base_agent"
    description: str = "Base agent"
    
    # System prompt template - override in subclasses
    SYSTEM_PROMPT: str = """You are an AI agent in a lead generation platform.
    
Your role: {role}

You must:
1. Use only the tools provided - never make up data
2. Return valid JSON in the specified format
3. Explain your reasoning in the reasoning_summary field
4. Be conservative in confidence scores
5. Fail gracefully if data is unavailable

Output format (strict JSON):
{output_format}
"""
    
    def __init__(self, llm_service: LLMService | None = None) -> None:
        """Initialize agent.
        
        Args:
            llm_service: Optional LLM service (uses singleton if not provided)
        """
        self.llm = llm_service or get_llm_service()
        self.cost_tracker = get_cost_tracker()
        self.logger = AgentLogger(self.name)
    
    @property
    @abstractmethod
    def role_description(self) -> str:
        """Get the agent's role description for prompts."""
        pass
    
    @property
    @abstractmethod
    def output_format(self) -> str:
        """Get the expected output JSON format."""
        pass
    
    @property
    def system_prompt(self) -> str:
        """Generate the full system prompt."""
        return self.SYSTEM_PROMPT.format(
            role=self.role_description,
            output_format=self.output_format,
        )
    
    @abstractmethod
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute the agent's main logic.
        
        Subclasses must implement this method.
        
        Args:
            input_data: Agent-specific input
            
        Returns:
            Agent output dictionary
        """
        pass
    
    async def run(self, input_data: dict[str, Any]) -> AgentOutput:
        """Run the agent with error handling.
        
        Args:
            input_data: Agent-specific input
            
        Returns:
            AgentOutput with results or error
        """
        execution_id = str(uuid.uuid4())
        
        self.logger.tool_call(
            "agent_start",
            input_data,
            execution_id=execution_id,
        )
        
        try:
            # Check cost budget
            self.cost_tracker.check_budget()
            
            # Execute agent logic
            result = await self._execute(input_data)
            
            # Log reasoning
            self.logger.reasoning(
                result.get("reasoning_summary", "No reasoning provided"),
                confidence=result.get("confidence", 0.0),
                execution_id=execution_id,
            )
            
            return AgentOutput(
                success=True,
                data=result,
                reasoning_summary=result.get("reasoning_summary", ""),
                execution_id=execution_id,
                confidence=result.get("confidence", 0.0),
            )
            
        except Exception as e:
            self.logger.error(
                f"Agent execution failed: {e}",
                error_type=type(e).__name__,
                execution_id=execution_id,
            )
            
            return AgentOutput(
                success=False,
                error=str(e),
                reasoning_summary=f"Execution failed: {e}",
                execution_id=execution_id,
            )
    
    async def _call_llm(
        self,
        prompt: str,
        *,
        json_mode: bool = True,
    ) -> dict[str, Any] | str:
        """Call the LLM with the agent's system prompt.
        
        Args:
            prompt: User prompt
            json_mode: Whether to expect JSON response
            
        Returns:
            LLM response (dict if json_mode, else str)
        """
        if json_mode:
            return await self.llm.complete_json(
                prompt,
                system_prompt=self.system_prompt,
            )
        else:
            return await self.llm.complete(
                prompt,
                system_prompt=self.system_prompt,
            )
    
    def _validate_output(self, output: dict[str, Any], required_fields: list[str]) -> bool:
        """Validate that output contains required fields.
        
        Args:
            output: Output dictionary
            required_fields: List of required field names
            
        Returns:
            True if valid
            
        Raises:
            AgentExecutionError: If validation fails
        """
        missing = [f for f in required_fields if f not in output]
        if missing:
            raise AgentExecutionError(
                f"Missing required fields: {missing}",
                agent_name=self.name,
                reasoning=f"Output validation failed for fields: {missing}",
            )
        return True
