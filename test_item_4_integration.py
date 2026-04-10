#!/usr/bin/env python3
"""
Test Item 4: Validation Guardrails Integration
Tests:
- Guardrail initialization in CrewAIPoetryCrew
- Valid model validation and logging
- Guardrail failure handling
"""

import sys
import logging
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(name)s - %(message)s'
)

def test_guardrail_instantiation():
    """Test that guardrails are instantiated correctly"""
    print("\n✅ Test 1: Guardrail Instantiation")
    
    from crewai_poetry_crew.utilities.validation_guardrails import (
        create_validation_guardrail_for_model
    )
    from crewai_poetry_crew.utilities.models import (
        MuseModel, GardenerModel, PoetModel, PsychologistModel,
        ArchitectModel, EditorModel, SentinelModel, EvaluatorModel,
        CriticModel, PublisherModel
    )
    
    model_types = [
        ('muse', MuseModel),
        ('gardener', GardenerModel),
        ('poet', PoetModel),
        ('psychologist', PsychologistModel),
        ('architect', ArchitectModel),
        ('editor', EditorModel),
        ('sentinel', SentinelModel),
        ('evaluator', EvaluatorModel),
        ('critic', CriticModel),
        ('publisher', PublisherModel),
    ]
    
    guardrails = {}
    for name, model_class in model_types:
        guardrail = create_validation_guardrail_for_model(model_class, max_retries=3)
        guardrails[name] = guardrail
        print(f"  ✅ Created guardrail for {name}: {model_class.__name__}")
    
    assert len(guardrails) == 10, "Should have 10 guardrails"
    print(f"\n✅ All 10 guardrails instantiated successfully")


def test_valid_model_validation():
    """Test that valid models pass validation"""
    print("\n✅ Test 2: Valid Model Validation")
    
    from crewai_poetry_crew.utilities.validation_guardrails import (
        create_validation_guardrail_for_model
    )
    from crewai_poetry_crew.utilities.models import MuseModel, Concept
    
    # Create a guardrail for MuseModel
    guardrail = create_validation_guardrail_for_model(MuseModel, max_retries=3)
    
    # Create a valid MuseModel instance
    concepts = [
        Concept(id=1, text="concept one"),
        Concept(id=2, text="concept two"),
    ]
    muse_model = MuseModel(concepts=concepts)
    
    # Simulate TaskOutput object
    class MockTaskOutput:
        def __init__(self, model):
            self.pydantic = model
            self.raw = str(model)
    
    output = MockTaskOutput(muse_model)
    
    # Validate
    validated = guardrail.validate(output)
    assert validated is not None, "Valid model should pass validation"
    assert isinstance(validated, MuseModel), "Should return MuseModel instance"
    assert len(validated.concepts) == 2, "Should preserve concepts"
    print(f"  ✅ Valid MuseModel passed validation")
    print(f"  ✅ Validated model has {len(validated.concepts)} concepts")


def test_invalid_model_validation():
    """Test that invalid models are caught"""
    print("\n✅ Test 3: Invalid Model Validation")
    
    from crewai_poetry_crew.utilities.validation_guardrails import (
        create_validation_guardrail_for_model
    )
    from crewai_poetry_crew.utilities.models import MuseModel
    
    # Create a guardrail for MuseModel
    guardrail = create_validation_guardrail_for_model(MuseModel, max_retries=1)
    
    # Create an invalid object (missing required field)
    class InvalidModel:
        def __init__(self):
            self.type = "invalid"
    
    # Simulate TaskOutput object
    class MockTaskOutput:
        def __init__(self, model):
            self.pydantic = model
            self.raw = str(model)
    
    output = MockTaskOutput(InvalidModel())
    
    # Validate - should fail
    try:
        validated = guardrail.validate(output)
        # Should raise RuntimeError on max retries
        assert False, "Should have raised RuntimeError"
    except RuntimeError as e:
        print(f"  ✅ Invalid model correctly raised RuntimeError: {str(e)[:80]}...")


def test_crew_initialization():
    """Test that CrewAIPoetryCrew initializes with guardrails"""
    print("\n✅ Test 4: CrewAIPoetryCrew Initialization")
    
    from crewai_poetry_crew.crew import CrewAIPoetryCrew
    
    crew = CrewAIPoetryCrew()
    
    # Check that guardrails dict exists
    assert hasattr(crew, 'guardrails'), "Crew should have guardrails attribute"
    assert isinstance(crew.guardrails, dict), "guardrails should be a dict"
    
    print(f"  ✅ CrewAIPoetryCrew instantiated with guardrails")
    print(f"  ✅ Guardrails dict initialized (will be populated in init_logging_and_state)")


if __name__ == "__main__":
    print("\n" + "="*70)
    print("TEST SUITE: Item 4 - Validation Guardrails Integration")
    print("="*70)
    
    try:
        test_guardrail_instantiation()
        test_valid_model_validation()
        test_invalid_model_validation()
        test_crew_initialization()
        
        print("\n" + "="*70)
        print("✅ ALL TESTS PASSED - Item 4 Integration Complete")
        print("="*70)
        sys.exit(0)
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
