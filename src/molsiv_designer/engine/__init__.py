"""Top-level orchestrator for the MolSivDesigner engineering calculation engine."""

from __future__ import annotations

from molsiv_designer.engine.hydraulics import evaluate_hydraulics
from molsiv_designer.engine.regeneration import evaluate_regeneration
from molsiv_designer.engine.sizing import evaluate_sizing
from molsiv_designer.engine.thermo import evaluate_thermo
from molsiv_designer.engine.validator import validate_design
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import FullEvaluationResult


def evaluate_project(project: ProjectData) -> FullEvaluationResult:
    """Execute the full molecular sieve dehydration unit sizing pipeline."""
    thermo = evaluate_thermo(project)
    sizing = evaluate_sizing(project, thermo)
    hydraulics = evaluate_hydraulics(project, thermo, sizing)
    regen = evaluate_regeneration(project, thermo, sizing)
    issues = validate_design(project, thermo, sizing, hydraulics, regen)

    return FullEvaluationResult(
        thermo=thermo,
        sizing=sizing,
        hydraulics=hydraulics,
        regen=regen,
        issues=issues,
    )
