"""Deterministic preliminary member sizing.

Reads the building intake + the top-ranked structural system (from
system_selector's JSON output) + data/sizing_rules.yaml, and derives a simple
regular-grid layout (bays x/y from floor dimensions and an assumed bay
spacing) plus slab thickness, beam depth/width, and column dimension using
span/depth ratios and a crude tributary-area column check.

This is explicitly a PRE-DESIGN approximation, not a full structural design -
see docs/literature_todo.md section 2 for what needs to be replaced with real
code-based checks. Every number this tool produces is traceable to a single
coefficient in sizing_rules.yaml, so replacing the coefficient replaces the
result without touching this code.
"""

from __future__ import annotations

import math
from typing import Any, Dict

from crewai.tools import tool

from spd.tools.common import (
    load_intake,
    load_yaml,
    read_json,
    render_md_table,
    resolve_output,
    write_json,
)


def _grid_layout(floor_length_m: float, floor_width_m: float, bay_spacing_m: float) -> Dict[str, Any]:
    bays_x = max(1, round(floor_length_m / bay_spacing_m))
    bays_y = max(1, round(floor_width_m / bay_spacing_m))
    bay_x_m = floor_length_m / bays_x
    bay_y_m = floor_width_m / bays_y
    return {
        "bays_x": bays_x,
        "bays_y": bays_y,
        "bay_x_m": bay_x_m,
        "bay_y_m": bay_y_m,
        "columns_per_story": (bays_x + 1) * (bays_y + 1),
        "beams_per_story": bays_x * (bays_y + 1) + bays_y * (bays_x + 1),
    }


def _size_members(intake: Dict[str, Any], system: str, rules: Dict[str, Any], grid: Dict[str, Any]) -> Dict[str, Any]:
    num_stories = int(intake["num_stories"])
    seismic_mult = rules["seismic_zone_multiplier"].get(intake["seismic_zone"], 1.0)

    typical_span_m = max(grid["bay_x_m"], grid["bay_y_m"])

    slab_ratio = rules["span_to_depth_ratio"].get(system, rules["span_to_depth_ratio"]["default"] if "default" in rules["span_to_depth_ratio"] else 24)
    slab_thickness_m = max(typical_span_m / slab_ratio, rules["minimum_dimensions_m"]["slab_thickness_min"])

    beam_ratio = rules["beam_span_to_depth_ratio"]["default"]
    beam_depth_m = max(typical_span_m / beam_ratio, rules["minimum_dimensions_m"]["beam_depth_min"])
    beam_width_m = rules["minimum_dimensions_m"]["beam_width_min"]

    tributary_area_m2 = grid["bay_x_m"] * grid["bay_y_m"]
    column_area_m2 = (
        rules["column_sizing"]["area_coefficient_per_story"]
        * tributary_area_m2
        * num_stories
        * seismic_mult
    )
    column_side_m = max(math.sqrt(column_area_m2), rules["minimum_dimensions_m"]["column_dimension_min"])

    return {
        "typical_span_m": round(typical_span_m, 3),
        "slab_thickness_m": round(slab_thickness_m, 3),
        "beam_depth_m": round(beam_depth_m, 3),
        "beam_width_m": round(beam_width_m, 3),
        "column_side_m": round(column_side_m, 3),
        "seismic_multiplier_applied": seismic_mult,
    }


@tool("size_members")
def size_members(
    intake_path: str = "",
    system_json_path: str = "output/system_recommendation.json",
    output_md_path: str = "output/member_sizing.md",
    output_json_path: str = "output/member_sizing.json",
) -> str:
    """
    Computes preliminary slab thickness, beam depth/width, column dimension,
    and the structural grid layout (bays, spacing, columns/beams per story)
    for the top-ranked structural system. Writes a markdown summary table and
    a JSON sidecar consumed by quantity_takeoff and ifc_builder.
    """
    intake = load_intake(intake_path or None)
    rules = load_yaml("sizing_rules.yaml")
    system_result = read_json(resolve_output(system_json_path))
    system = system_result["recommended_system"]

    bay_spacing_m = rules["assumed_bay_spacing_m"]
    grid = _grid_layout(intake["floor_length_m"], intake["floor_width_m"], bay_spacing_m)
    sizing = _size_members(intake, system, rules, grid)

    result = {
        "system": system,
        "num_stories": int(intake["num_stories"]),
        "floor_to_floor_height_m": intake["typical_floor_to_floor_height_m"],
        "grid": grid,
        "sizing": sizing,
    }

    out_json = resolve_output(output_json_path)
    write_json(out_json, result)

    headers = ["Item", "Value", "Basis"]
    rows = [
        {"Item": "Recommended system", "Value": system, "Basis": "system_selector ranking"},
        {"Item": "Grid (bays x / y)", "Value": f"{grid['bays_x']} x {grid['bays_y']}", "Basis": f"assumed bay spacing {bay_spacing_m} m"},
        {"Item": "Bay dimensions", "Value": f"{grid['bay_x_m']:.2f} m x {grid['bay_y_m']:.2f} m", "Basis": "floor dims / bay count"},
        {"Item": "Columns per story", "Value": str(grid["columns_per_story"]), "Basis": "(bays_x+1) x (bays_y+1)"},
        {"Item": "Slab thickness", "Value": f"{sizing['slab_thickness_m']:.3f} m", "Basis": "span/depth ratio - TODO literature"},
        {"Item": "Beam depth x width", "Value": f"{sizing['beam_depth_m']:.3f} m x {sizing['beam_width_m']:.3f} m", "Basis": "span/depth ratio - TODO literature"},
        {"Item": "Column section", "Value": f"{sizing['column_side_m']:.3f} m x {sizing['column_side_m']:.3f} m (square)", "Basis": "tributary-area coefficient - TODO literature/replace with axial capacity check"},
        {"Item": "Seismic multiplier applied", "Value": str(sizing["seismic_multiplier_applied"]), "Basis": "sizing_rules.yaml seismic_zone_multiplier"},
    ]
    md = render_md_table(headers, rows)
    out_md = resolve_output(output_md_path)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md, encoding="utf-8")

    return f"Sized members for {system}. Wrote: {out_md.as_posix()}, {out_json.as_posix()}"


if __name__ == "__main__":
    print(size_members.run())
