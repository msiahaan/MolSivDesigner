"""Renders the Process Sizing Datasheet to HTML and prints to PDF via PySide6 QPdfWriter."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from jinja2 import Environment, FileSystemLoader

from molsiv_designer.data.custom_components import format_sieve_label, get_sieve_by_id
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import FullEvaluationResult
from molsiv_designer.resources import get_reports_dir
from molsiv_designer.uom.converter import (
    BAR_TO_PSI,
    KG_TO_LB,
    M_TO_FT,
    MM_TO_FT,
    MM_TO_IN,
    c_to_unit,
)

REPORTS_DIR = get_reports_dir()


def render_datasheet_html(project: ProjectData, result: FullEvaluationResult) -> str:
    """Render the complete HTML process datasheet for the given project and evaluation result."""
    env = Environment(loader=FileSystemLoader(str(REPORTS_DIR)), autoescape=True)
    template = env.get_template("template.html.j2")
    sieve = dict(get_sieve_by_id(project.sieve_id))
    sieve["label"] = format_sieve_label(project.sieve_id, project.mix_particle_sizes)

    active_components: List[Dict[str, Any]] = []
    for comp in project.all_components():
        y = result.thermo.mole_fractions.get(comp.id, 0.0)
        if y > 1e-6:
            active_components.append(
                {
                    "name": comp.name,
                    "formula": comp.formula,
                    "family": comp.family,
                    "mw": comp.mw,
                    "is_custom": comp.is_custom,
                    "mol_pct": y * 100.0,
                }
            )

    context = {
        "project": project,
        "res": result,
        "sieve": sieve,
        "unit_label": "Metric Engineering (Default)" if project.unit_system == "METRIC" else "US Field Units",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "feed_p_psig": project.feed_pressure_barg * BAR_TO_PSI,
        "feed_t_f": c_to_unit(project.feed_temperature_c, "°F"),
        "mass_flow_lb_h": result.thermo.mass_flow_kg_h * KG_TO_LB,
        "vessel_id_ft": project.vessel_id_mm * MM_TO_FT,
        "vessel_id_in": project.vessel_id_mm * MM_TO_IN,
        "ez_height_ft": result.sizing.ez_height_m * M_TO_FT,
        "sieve_ez_lb": result.sizing.sieve_mass_ez_kg * KG_TO_LB,
        "mtz_height_ft": result.sizing.mtz_height_m * M_TO_FT,
        "sieve_mtz_lb": result.sizing.sieve_mass_mtz_kg * KG_TO_LB,
        "total_bed_ft": result.sizing.total_bed_height_m * M_TO_FT,
        "total_sieve_bed_lb": result.sizing.total_sieve_per_bed_kg * KG_TO_LB,
        "tt_height_ft": result.sizing.tangent_to_tangent_m * M_TO_FT,
        "regen_p_psig": result.regen.regen_pressure_barg * BAR_TO_PSI,
        "regen_t_f": c_to_unit(result.regen.regen_inlet_temp_c, "°F"),
        "active_components": active_components,
    }
    return template.render(**context)


def export_datasheet_pdf(
    project: ProjectData,
    result: FullEvaluationResult,
    output_path: str | Path,
) -> Path:
    """Export the Process Sizing Datasheet to a PDF (or HTML if .html suffix) file."""
    out = Path(output_path)
    html = render_datasheet_html(project, result)

    if out.suffix.lower() in (".html", ".htm"):
        out.write_text(html, encoding="utf-8")
        return out

    from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument
    from PySide6.QtCore import QMarginsF

    writer = QPdfWriter(str(out))
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageOrientation(QPageLayout.Orientation.Portrait)
    writer.setPageMargins(QMarginsF(10, 10, 10, 10))
    writer.setResolution(300)

    doc = QTextDocument()
    doc.setHtml(html)
    doc.print_(writer)
    return out
