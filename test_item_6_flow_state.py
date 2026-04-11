#!/usr/bin/env python3
"""
Test Item 6: Typed Flow State
Tests:
- PoemFlowState instantiation and structure
- State update methods for each model type
- State integration with PoemFlowOrchestrator
- State as source of truth vs logging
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

def test_flow_state_instantiation():
    """Test that PoemFlowState can be instantiated and has correct structure"""
    print("\n✅ Test 1: PoemFlowState Instantiation")
    
    from crewai_poetry_crew.flow_state import PoemFlowState
    
    state = PoemFlowState()
    
    # Check core attributes
    assert state.concepts is None, "Concepts should start as None"
    assert state.seeds is None, "Seeds should start as None"
    assert state.current_poem is None, "Current poem should start as None"
    assert len(state.poem_versions) == 0, "Poem versions should start empty"
    assert len(state.evaluations) == 0, "Evaluations should start empty"
    assert state.execution_stage == "initialized", "Initial stage should be 'initialized'"
    assert len(state.completed_tasks) == 0, "Completed tasks should start empty"
    
    print(f"  ✅ PoemFlowState instantiated with correct initial state")
    print(f"  ✅ All required attributes present and properly initialized")


def test_state_update_methods():
    """Test state update methods for different model types"""
    print("\n✅ Test 2: State Update Methods")
    
    from crewai_poetry_crew.flow_state import PoemFlowState
    from crewai_poetry_crew.utilities.models import (
        Concept, Seed, Poem, MuseModel, GardenerModel, PoetModel
    )
    
    state = PoemFlowState()
    
    # Test Muse update
    concepts = [
        Concept(id=1, text="concept one"),
        Concept(id=2, text="concept two"),
    ]
    muse_model = MuseModel(concepts=concepts)
    state.update_from_muse(muse_model)
    
    assert state.concepts is not None, "Concepts should be updated"
    assert len(state.concepts) == 2, "Should have 2 concepts"
    assert "create_concepts" in state.completed_tasks, "Should track completed task"
    print(f"  ✅ Muse update: {len(state.concepts)} concepts tracked")
    
    # Test Gardener update
    seeds = [
        Seed(id=1, from_concept_id=1, semantic_text="semantic 1", material_text="material 1"),
        Seed(id=2, from_concept_id=1, semantic_text="semantic 2", material_text="material 2"),
    ]
    gardener_model = GardenerModel(seeds=seeds)
    state.update_from_gardener(gardener_model)
    
    assert state.seeds is not None, "Seeds should be updated"
    assert len(state.seeds) == 2, "Should have 2 seeds"
    assert "sow_seeds" in state.completed_tasks, "Should track completed task"
    print(f"  ✅ Gardener update: {len(state.seeds)} seeds tracked")
    
    # Test Poet update
    poem = Poem(title="Test Poem", text="Line 1\nLine 2\nLine 3", version=0)
    poet_model = PoetModel(poem=poem)
    state.update_from_poet(poet_model, iteration="initial")
    
    assert state.current_poem is not None, "Current poem should be updated"
    assert state.current_poem.version == 0, "Poem should be v0"
    assert 0 in state.poem_versions, "Version 0 should be in history"
    assert "write_poem" in state.completed_tasks, "Should track completed task"
    print(f"  ✅ Poet update: Poem v{poem.version} '{poem.title}' tracked")


def test_state_from_model_types():
    """Test state updates from each model type"""
    print("\n✅ Test 3: State Updates from All Model Types")
    
    from crewai_poetry_crew.flow_state import PoemFlowState
    from crewai_poetry_crew.utilities.models import (
        Poem, PsychologistNotes, ArchitectNotes, EditorNotes,
        PsychologistModel, ArchitectModel, EditorModel, SentinelModel
    )
    
    state = PoemFlowState()
    
    # Test Psychologist update
    psych_notes = PsychologistNotes(
        poem_version=0,
        notes="Psychological analysis",
        leverage_for_poet=["point 1"],
        leverage_for_architect=["point 2"],
        leverage_for_editor=["point 3"]
    )
    poem = Poem(title="Test", text="text", version=0)
    psych_model = PsychologistModel(psychologist_notes=psych_notes, poem=poem)
    
    state.update_from_psychologist(psych_model, "not")
    assert state.latest_psychologist_notes is not None, "Psychologist notes should be updated"
    assert "not" in state.psychologist_history, "Should have 'not' iteration in history"
    assert "psychoanalyse_poem_not" in state.completed_tasks, "Should track task"
    print(f"  ✅ Psychologist update: Notes for iteration 'not' tracked")
    
    # Test Architect update
    arch_notes = ArchitectNotes(bullets=["bullet 1", "bullet 2"])
    arch_model = ArchitectModel(architect_notes=arch_notes, psychologist_notes=psych_notes, poem=poem)
    
    state.update_from_architect(arch_model, "not")
    assert state.latest_architect_notes is not None, "Architect notes should be updated"
    assert "not" in state.architect_history, "Should have 'not' iteration in history"
    assert "architect_poem_not" in state.completed_tasks, "Should track task"
    print(f"  ✅ Architect update: Notes for iteration 'not' tracked")
    
    # Test Editor update
    editor_notes = EditorNotes(bullets=["edit 1", "edit 2"])
    editor_model = EditorModel(
        editor_notes=editor_notes,
        architect_notes=arch_notes,
        psychologist_notes=psych_notes,
        poem=poem
    )
    
    state.update_from_editor(editor_model, "not")
    assert state.latest_editor_notes is not None, "Editor notes should be updated"
    assert "not" in state.editor_history, "Should have 'not' iteration in history"
    assert "edit_poem_not" in state.completed_tasks, "Should track task"
    print(f"  ✅ Editor update: Notes for iteration 'not' tracked")
    
    # Test Sentinel update
    sentinel_model = SentinelModel(forbidden_new_words=["word1", "word2"])
    state.update_from_sentinel(sentinel_model, "not")
    
    assert state.latest_forbidden_words is not None, "Forbidden words should be updated"
    assert len(state.latest_forbidden_words) == 2, "Should have 2 forbidden words"
    assert "screen_poem_not" in state.completed_tasks, "Should track task"
    print(f"  ✅ Sentinel update: {len(state.latest_forbidden_words)} forbidden words tracked")


def test_state_as_source_of_truth():
    """Test that state serves as single source of truth"""
    print("\n✅ Test 4: State as Source of Truth")
    
    from crewai_poetry_crew.flow_state import PoemFlowState
    from crewai_poetry_crew.utilities.models import (
        Concept, Seed, Poem, MuseModel, GardenerModel, PoetModel
    )
    
    state = PoemFlowState()
    
    # Build up complete state
    concepts = [Concept(id=i, text=f"concept {i}") for i in range(1, 4)]
    muse_model = MuseModel(concepts=concepts)
    state.update_from_muse(muse_model)
    
    seeds = [
        Seed(id=i, from_concept_id=1, semantic_text=f"sem {i}", material_text=f"mat {i}")
        for i in range(1, 4)
    ]
    gardener_model = GardenerModel(seeds=seeds)
    state.update_from_gardener(gardener_model)
    
    for v in range(3):
        poem = Poem(title=f"v{v}", text=f"text {v}", version=v)
        poet_model = PoetModel(poem=poem)
        state.update_from_poet(poet_model, "test" if v == 0 else f"iter{v}")
    
    # Now verify complete state
    summary = state.summary()
    
    assert summary['has_concepts'], "Should track concepts"
    assert summary['has_seeds'], "Should track seeds"
    assert summary['current_poem_version'] == 2, "Should track latest poem version"
    assert summary['total_poem_versions'] == 3, "Should have 3 versions in history"
    assert len(state.completed_tasks) >= 5, "Should have completed multiple tasks"
    
    print(f"  ✅ State summary: {summary}")
    print(f"  ✅ State serves as complete source of truth")


def test_state_integration_with_orchestrator():
    """Test state integration with PoemFlowOrchestrator"""
    print("\n✅ Test 5: State Integration with Orchestrator")
    
    from crewai_poetry_crew.poem_flow import PoemFlowOrchestrator
    from crewai_poetry_crew.flow_state import PoemFlowState
    
    orchestrator = PoemFlowOrchestrator()
    
    # Check that orchestrator has state
    assert orchestrator.state is not None, "Orchestrator should have state"
    assert isinstance(orchestrator.state, PoemFlowState), "State should be PoemFlowState"
    assert orchestrator.state.execution_stage == "initialized", "Initial stage correct"
    
    # Check extraction method
    assert orchestrator._extract_iteration("psychoanalyse_poem_not") == "not", "Should extract 'not'"
    assert orchestrator._extract_iteration("edit_poem_one") == "one", "Should extract 'one'"
    assert orchestrator._extract_iteration("write_poem") == "initial", "Should extract 'initial'"
    
    print(f"  ✅ Orchestrator has properly initialized PoemFlowState")
    print(f"  ✅ Iteration extraction working correctly")


if __name__ == "__main__":
    print("\n" + "="*70)
    print("TEST SUITE: Item 6 - Typed Flow State")
    print("="*70)
    
    try:
        test_flow_state_instantiation()
        test_state_update_methods()
        test_state_from_model_types()
        test_state_as_source_of_truth()
        test_state_integration_with_orchestrator()
        
        print("\n" + "="*70)
        print("✅ ALL TESTS PASSED - Item 6 Typed Flow State Ready")
        print("="*70)
        print("\nPoemFlowState is now the single source of truth for pipeline state.")
        print("State is automatically updated as each task completes.")
        print("No log reconstruction needed - state is always available.")
        sys.exit(0)
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
