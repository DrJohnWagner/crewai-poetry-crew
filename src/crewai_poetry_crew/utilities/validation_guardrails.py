"""
Validation guardrails for CrewAI structured outputs.

This module provides schema validation and guardrail mechanisms to ensure
task outputs conform to expected Pydantic models, with automatic retry
logic and explicit failure modes.
"""
import logging
from typing import Any, Type, Optional
from pydantic import BaseModel, ValidationError

logger = logging.getLogger("crewai")


class ValidationGuardrail:
    """
    Validates task outputs against Pydantic models with retry support.
    
    Ensures outputs conform to the expected schema and fails loudly if
    validation repeatedly fails after retries.
    """
    
    def __init__(
        self,
        model_class: Type[BaseModel],
        model_name: str,
        max_retries: int = 3,
    ):
        self.model_class = model_class
        self.model_name = model_name
        self.max_retries = max_retries
        self.validation_failures = 0
        
    def validate(self, output: Any) -> Optional[BaseModel]:
        """
        Validate task output against the expected Pydantic model.
        
        Returns the validated model instance if valid, None if invalid
        and retries are still available, raises if retries exhausted.
        
        Args:
            output: The task output to validate
            
        Returns:
            The validated Pydantic model instance
            
        Raises:
            RuntimeError: If output repeatedly fails validation
        """
        try:
            # Extract pydantic model from output if available
            model = getattr(output, "pydantic", None)
            
            if model is None:
                raw = getattr(output, "raw", "")[:200]
                self.validation_failures += 1
                msg = (
                    f"[VALIDATION FAILED] {self.model_name} - Attempt {self.validation_failures}/{self.max_retries}: "
                    f"No Pydantic model found in output. Raw[:200]={raw}"
                )
                logger.warning(msg)
                
                if self.validation_failures >= self.max_retries:
                    raise RuntimeError(
                        f"[MAX RETRIES EXHAUSTED] {self.model_name}: No pydantic model found after {self.max_retries} attempts"
                    )
                return None
            
            # Verify the model is the expected type
            if not isinstance(model, self.model_class):
                self.validation_failures += 1
                msg = (
                    f"[VALIDATION FAILED] {self.model_name} - Attempt {self.validation_failures}/{self.max_retries}: "
                    f"Expected {self.model_class.__name__}, got {type(model).__name__}"
                )
                logger.warning(msg)
                
                if self.validation_failures >= self.max_retries:
                    raise RuntimeError(
                        f"[MAX RETRIES EXHAUSTED] {self.model_name}: Type mismatch after {self.max_retries} attempts"
                    )
                return None
            
            # Attempt re-validation to catch any edge cases
            try:
                self.model_class.model_validate(model.model_dump())
            except ValidationError as ve:
                self.validation_failures += 1
                msg = (
                    f"[VALIDATION FAILED] {self.model_name} - Attempt {self.validation_failures}/{self.max_retries}: "
                    f"Field validation error: {str(ve)[:300]}"
                )
                logger.warning(msg)
                
                if self.validation_failures >= self.max_retries:
                    raise RuntimeError(
                        f"[MAX RETRIES EXHAUSTED] {self.model_name}: Field validation failed after {self.max_retries} attempts. Error: {str(ve)[:500]}"
                    ) from ve
                return None
            
            # Success: reset failure counter and return model
            self.validation_failures = 0
            logger.info(f"[VALIDATION OK] {self.model_name} passed schema validation")
            return model
            
        except RuntimeError:
            # Re-raise RuntimeError (max retries exhausted)
            raise
        except Exception as e:
            self.validation_failures += 1
            msg = (
                f"[VALIDATION FAILED] {self.model_name} - Attempt {self.validation_failures}/{self.max_retries}: "
                f"Unexpected error: {str(e)[:300]}"
            )
            logger.warning(msg)
            
            if self.validation_failures >= self.max_retries:
                raise RuntimeError(
                    f"[MAX RETRIES EXHAUSTED] {self.model_name}: Unexpected error after {self.max_retries} attempts. Error: {str(e)[:500]}"
                ) from e
            return None
            
            return None


def create_validation_guardrail_for_model(
    model_class: Type[BaseModel],
    max_retries: int = 3,
) -> ValidationGuardrail:
    """
    Factory function to create a validation guardrail for a Pydantic model.
    
    Args:
        model_class: The Pydantic model class to validate against
        max_retries: Maximum number of retry attempts before failing
        
    Returns:
        A ValidationGuardrail instance configured for the model
    """
    return ValidationGuardrail(
        model_class=model_class,
        model_name=model_class.__name__,
        max_retries=max_retries,
    )


def validate_and_log_output(
    output: Any,
    guardrail: ValidationGuardrail,
) -> Optional[BaseModel]:
    """
    Validate a task output using the provided guardrail.
    
    Args:
        output: The task output to validate
        guardrail: The validation guardrail to use
        
    Returns:
        The validated model instance, or None if validation failed
        but retries are still available
        
    Raises:
        RuntimeError: If validation repeatedly fails
    """
    return guardrail.validate(output)
