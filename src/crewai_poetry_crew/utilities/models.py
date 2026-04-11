"""Compatibility export for model classes.

Canonical model organization now lives under `utilities/model_layer`.
This module re-exports those models to preserve existing import paths.
"""

from crewai_poetry_crew.utilities.model_layer import *  # noqa: F401,F403
