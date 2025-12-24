"""
Orchestrator Agent.

Coordinates all pipelines and manages the overall workflow.
"""

from enum import Enum
from typing import Any
import uuid

from src.agents.base import BaseAgent
from src.utils.logging import get_logger

logger = get_logger(__name__)


class PipelineStatus(str, Enum):
    """Pipeline execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class OrchestratorAgent(BaseAgent):
    """Agent for orchestrating pipeline execution.
    
    Responsibilities:
    - Trigger pipelines
    - Retry failed agents
    - Persist state
    - Support pause/resume
    """
    
    name = "orchestrator"
    description = "Coordinate pipelines and manage workflow"
    
    OUTPUT_FORMAT = """{
    "execution_id": "uuid",
    "action": "start|pause|resume|retry|status",
    "pipeline": "pipeline name",
    "status": "pending|running|paused|completed|failed",
    "progress": {
        "current_stage": "string",
        "completed_stages": ["list"],
        "failed_stages": ["list"],
        "percentage": 0-100
    },
    "reasoning_summary": "string explaining orchestration decision"
}"""
    
    def __init__(self) -> None:
        """Initialize Orchestrator Agent."""
        super().__init__()
        # In-memory state (in production, this would be in Redis/DB)
        self._executions: dict[str, dict] = {}
    
    @property
    def role_description(self) -> str:
        return """Orchestrator Agent - Coordinate the lead generation workflow.

You manage:
1. Pipeline execution order
2. Failure handling and retries
3. State persistence
4. Pause/resume capabilities

Pipeline order:
1. Market Discovery → finds companies
2. Lead Qualification → filters leads
3. Website Intelligence → analyzes websites
4. Lead Enrichment → adds contact data
5. Opportunity Intelligence → identifies opportunities
6. Personalization → creates offers
7. Compliance → validates everything
8. Outreach → sends emails (gated)"""
    
    @property
    def output_format(self) -> str:
        return self.OUTPUT_FORMAT
    
    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute orchestration action.
        
        Args:
            input_data: {
                "action": "start|pause|resume|retry|status",
                "pipeline": "pipeline name",
                "execution_id": "optional for resume/retry"
            }
            
        Returns:
            Orchestration result
        """
        action = input_data.get("action", "status")
        pipeline = input_data.get("pipeline", "")
        execution_id = input_data.get("execution_id", "")
        
        if action == "start":
            return await self._start_pipeline(pipeline, input_data)
        elif action == "pause":
            return self._pause_pipeline(execution_id)
        elif action == "resume":
            return await self._resume_pipeline(execution_id)
        elif action == "retry":
            return await self._retry_pipeline(execution_id)
        elif action == "status":
            return self._get_status(execution_id)
        else:
            return {
                "error": f"Unknown action: {action}",
                "reasoning_summary": f"Action '{action}' not recognized",
                "confidence": 0.0,
            }
    
    async def _start_pipeline(
        self,
        pipeline: str,
        input_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Start a new pipeline execution."""
        execution_id = str(uuid.uuid4())
        
        # Define pipeline stages
        pipeline_stages = self._get_pipeline_stages(pipeline)
        
        if not pipeline_stages:
            return {
                "error": f"Unknown pipeline: {pipeline}",
                "reasoning_summary": f"Pipeline '{pipeline}' not found",
                "confidence": 0.0,
            }
        
        # Create execution state
        self._executions[execution_id] = {
            "execution_id": execution_id,
            "pipeline": pipeline,
            "status": PipelineStatus.RUNNING.value,
            "stages": pipeline_stages,
            "current_stage_index": 0,
            "completed_stages": [],
            "failed_stages": [],
            "input_data": input_data,
            "results": {},
        }
        
        logger.info(
            "pipeline_started",
            execution_id=execution_id,
            pipeline=pipeline,
            stages=pipeline_stages,
        )
        
        return {
            "execution_id": execution_id,
            "action": "start",
            "pipeline": pipeline,
            "status": PipelineStatus.RUNNING.value,
            "progress": {
                "current_stage": pipeline_stages[0],
                "completed_stages": [],
                "failed_stages": [],
                "percentage": 0,
            },
            "reasoning_summary": f"Started pipeline '{pipeline}' with {len(pipeline_stages)} stages",
            "confidence": 1.0,
        }
    
    def _pause_pipeline(self, execution_id: str) -> dict[str, Any]:
        """Pause a running pipeline."""
        if execution_id not in self._executions:
            return {
                "error": f"Execution not found: {execution_id}",
                "reasoning_summary": "Cannot pause - execution not found",
                "confidence": 0.0,
            }
        
        execution = self._executions[execution_id]
        
        if execution["status"] != PipelineStatus.RUNNING.value:
            return {
                "error": f"Cannot pause pipeline in state: {execution['status']}",
                "reasoning_summary": f"Pipeline must be running to pause",
                "confidence": 0.0,
            }
        
        execution["status"] = PipelineStatus.PAUSED.value
        
        return {
            "execution_id": execution_id,
            "action": "pause",
            "pipeline": execution["pipeline"],
            "status": PipelineStatus.PAUSED.value,
            "progress": self._get_progress(execution),
            "reasoning_summary": "Pipeline paused successfully",
            "confidence": 1.0,
        }
    
    async def _resume_pipeline(self, execution_id: str) -> dict[str, Any]:
        """Resume a paused pipeline."""
        if execution_id not in self._executions:
            return {
                "error": f"Execution not found: {execution_id}",
                "reasoning_summary": "Cannot resume - execution not found",
                "confidence": 0.0,
            }
        
        execution = self._executions[execution_id]
        
        if execution["status"] != PipelineStatus.PAUSED.value:
            return {
                "error": f"Cannot resume pipeline in state: {execution['status']}",
                "reasoning_summary": "Pipeline must be paused to resume",
                "confidence": 0.0,
            }
        
        execution["status"] = PipelineStatus.RUNNING.value
        
        return {
            "execution_id": execution_id,
            "action": "resume",
            "pipeline": execution["pipeline"],
            "status": PipelineStatus.RUNNING.value,
            "progress": self._get_progress(execution),
            "reasoning_summary": "Pipeline resumed successfully",
            "confidence": 1.0,
        }
    
    async def _retry_pipeline(self, execution_id: str) -> dict[str, Any]:
        """Retry failed stages of a pipeline."""
        if execution_id not in self._executions:
            return {
                "error": f"Execution not found: {execution_id}",
                "reasoning_summary": "Cannot retry - execution not found",
                "confidence": 0.0,
            }
        
        execution = self._executions[execution_id]
        failed_stages = execution.get("failed_stages", [])
        
        if not failed_stages:
            return {
                "error": "No failed stages to retry",
                "reasoning_summary": "Nothing to retry - no failures",
                "confidence": 0.0,
            }
        
        # Reset failed stages for retry
        execution["status"] = PipelineStatus.RUNNING.value
        execution["failed_stages"] = []
        
        # Find first failed stage index
        for i, stage in enumerate(execution["stages"]):
            if stage in failed_stages:
                execution["current_stage_index"] = i
                break
        
        return {
            "execution_id": execution_id,
            "action": "retry",
            "pipeline": execution["pipeline"],
            "status": PipelineStatus.RUNNING.value,
            "progress": self._get_progress(execution),
            "reasoning_summary": f"Retrying {len(failed_stages)} failed stage(s)",
            "confidence": 1.0,
        }
    
    def _get_status(self, execution_id: str) -> dict[str, Any]:
        """Get pipeline execution status."""
        if not execution_id:
            # Return all executions summary
            return {
                "action": "status",
                "executions": [
                    {
                        "execution_id": eid,
                        "pipeline": e["pipeline"],
                        "status": e["status"],
                    }
                    for eid, e in self._executions.items()
                ],
                "reasoning_summary": f"Found {len(self._executions)} executions",
                "confidence": 1.0,
            }
        
        if execution_id not in self._executions:
            return {
                "error": f"Execution not found: {execution_id}",
                "reasoning_summary": "Execution not found",
                "confidence": 0.0,
            }
        
        execution = self._executions[execution_id]
        
        return {
            "execution_id": execution_id,
            "action": "status",
            "pipeline": execution["pipeline"],
            "status": execution["status"],
            "progress": self._get_progress(execution),
            "results_summary": {
                stage: "completed" if stage in execution["completed_stages"]
                else "failed" if stage in execution["failed_stages"]
                else "pending"
                for stage in execution["stages"]
            },
            "reasoning_summary": f"Pipeline is {execution['status']}",
            "confidence": 1.0,
        }
    
    def _get_pipeline_stages(self, pipeline: str) -> list[str]:
        """Get stages for a pipeline."""
        pipelines = {
            "full": [
                "market_discovery",
                "lead_qualification",
                "website_intelligence",
                "lead_enrichment",
                "opportunity_intelligence",
                "personalization",
                "compliance",
                "outreach",
            ],
            "discovery": [
                "market_discovery",
                "lead_qualification",
            ],
            "analysis": [
                "website_intelligence",
                "opportunity_intelligence",
            ],
            "enrichment": [
                "lead_enrichment",
            ],
            "outreach_prep": [
                "personalization",
                "compliance",
            ],
        }
        
        return pipelines.get(pipeline, [])
    
    def _get_progress(self, execution: dict) -> dict:
        """Calculate execution progress."""
        stages = execution["stages"]
        completed = execution["completed_stages"]
        failed = execution["failed_stages"]
        current_idx = execution["current_stage_index"]
        
        percentage = int((len(completed) / len(stages)) * 100) if stages else 0
        
        return {
            "current_stage": stages[current_idx] if current_idx < len(stages) else "completed",
            "completed_stages": completed,
            "failed_stages": failed,
            "percentage": percentage,
        }
