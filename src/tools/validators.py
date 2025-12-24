"""
Validator Tool for Domain and Email Validation.

Provides validation utilities for agent use.
"""

from typing import Any

from src.tools.base import BaseTool, ToolResult
from src.utils.validators import (
    validate_domain,
    validate_email,
    validate_url,
    validate_company_name,
)
from src.utils.exceptions import ValidationError


class ValidatorTool(BaseTool):
    """Tool for validating domains, emails, and other inputs.
    
    Used by agents to validate data before processing.
    """
    
    name = "validator"
    description = "Validate domains, emails, URLs, and company names"
    service_name = "default"  # No rate limit needed
    
    async def _execute(
        self,
        validation_type: str,
        value: str,
        **options: Any,
    ) -> ToolResult:
        """Execute validation.
        
        Args:
            validation_type: Type of validation (domain, email, url, company_name)
            value: Value to validate
            **options: Additional validation options
            
        Returns:
            ToolResult with validation result
        """
        try:
            if validation_type == "domain":
                validated = validate_domain(value)
                return ToolResult(
                    success=True,
                    data={"valid": True, "normalized": validated},
                    source="validator",
                    confidence=1.0,
                )
            
            elif validation_type == "email":
                allow_personal = options.get("allow_personal", False)
                validated = validate_email(value, allow_personal=allow_personal)
                return ToolResult(
                    success=True,
                    data={"valid": True, "normalized": validated},
                    source="validator",
                    confidence=1.0,
                )
            
            elif validation_type == "url":
                require_https = options.get("require_https", False)
                validated = validate_url(value, require_https=require_https)
                return ToolResult(
                    success=True,
                    data={"valid": True, "normalized": validated},
                    source="validator",
                    confidence=1.0,
                )
            
            elif validation_type == "company_name":
                validated = validate_company_name(value)
                return ToolResult(
                    success=True,
                    data={"valid": True, "normalized": validated},
                    source="validator",
                    confidence=1.0,
                )
            
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown validation type: {validation_type}",
                    source="validator",
                )
                
        except ValidationError as e:
            return ToolResult(
                success=True,
                data={
                    "valid": False,
                    "error": e.message,
                    "field": e.field,
                    "constraints": e.details.get("constraints"),
                },
                source="validator",
                confidence=1.0,
            )
    
    async def validate_batch(
        self,
        items: list[dict[str, Any]],
    ) -> ToolResult:
        """Validate multiple items.
        
        Args:
            items: List of {type, value, options} dicts
            
        Returns:
            ToolResult with all validation results
        """
        results = []
        for item in items:
            result = await self._execute(
                validation_type=item.get("type", ""),
                value=item.get("value", ""),
                **item.get("options", {}),
            )
            results.append({
                "input": item,
                "result": result.data,
            })
        
        valid_count = sum(1 for r in results if r["result"].get("valid", False))
        
        return ToolResult(
            success=True,
            data={
                "results": results,
                "total": len(results),
                "valid_count": valid_count,
                "invalid_count": len(results) - valid_count,
            },
            source="validator",
            confidence=1.0,
        )
