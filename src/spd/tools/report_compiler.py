"""Assemble the final Pre-Design Structural Report from generated sections."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from crewai.tools import tool

from spd.tools.common import load_intake, resolve_output

SECTIONS: List[Tuple[str, str]] = [
    ("Structural System Recommendation", "output/system_recommendation.md"),
    ("Preliminary Member Sizing", "output/member_sizing.md"),
    ("Material Quantity Estimate", "output/material_quantities.md"),
    ("Cost Breakdown", "output/cost_breakdown.md"),
    ("High-Level Construction Schedule", "output/schedule.md"),
    ("Go / No-Go Recommendation", "output/go_no_go_decision.md"),
]


def _read_optional(path: Path) -> str:
    if not path.exists():
        return "_(not yet generated)_\n"
    return path.read_text(encoding="utf-8")


def _intake_summary(intake: Dict) -> str:
    lines = [
        f"- **Project:** {intake.get('project_name', 'N/A')}",
        f"- **Stories:** {intake.get('num_stories', 'N/A')}",
        f"- **Floor plan:** {intake.get('floor_length_m', 'N/A')} m x {intake.get('floor_width_m', 'N/A')} m",
        f"- **Soil condition:** {intake.get('soil_condition', 'N/A')}",
    ]
    return "\n".join(lines) + "\n"


def _assumptions() -> str:
    return """## Assumptions and Disclaimers

- Building use is assumed to be a typical residential/apartment building.
- Low seismicity is assumed for preliminary sizing.
- The Egyptian Code, ECP 203, is assumed as the design standard.
- Project currency is assumed to be Egyptian pounds (EGP).
- No project budget was requested or provided; no budget comparison was performed.
- This is a preliminary pre-design estimate. The assumptions, loads, soil data, quantities, rates, and design must be verified by qualified professionals during later design stages.
"""


@tool("compile_report")
def compile_report(intake_path: str = "", output_md_path: str = "output/predesign_report.md") -> str:
    """Concatenate generated sections, intake summary, and assumptions."""
    intake = load_intake(intake_path or None)
    parts = [
        f"# Pre-Design Structural Report - {intake.get('project_name', 'Untitled Project')}\n",
        "## Project Summary\n",
        _intake_summary(intake),
    ]
    for title, rel_path in SECTIONS:
        parts.append(f"## {title}\n")
        parts.append(_read_optional(resolve_output(rel_path)))
        parts.append("")
    parts.append(_assumptions())
    out_md = resolve_output(output_md_path)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(parts), encoding="utf-8")
    return f"Compiled final report. Wrote: {out_md.as_posix()}"


if __name__ == "__main__":
    print(compile_report.run())
