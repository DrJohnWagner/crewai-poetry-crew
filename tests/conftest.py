"""
Shared pytest configuration and session-level patches.

crew.py initialises a real LLM at module level. Importing it during
test collection without the native Gemini provider installed raises an
ImportError. We replace crewai.LLM with a lightweight mock before any
test module triggers that import.
"""

from unittest.mock import MagicMock


def pytest_configure(config):
    """Runs before test collection — patch LLM before crew.py is imported."""
    import crewai
    crewai.LLM = MagicMock(return_value=MagicMock(name="MockLLM"))
