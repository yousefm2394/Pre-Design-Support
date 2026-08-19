"""Deterministic material quantity takeoff from member_sizing.json.

Concrete volumes are computed geometrically from the grid layout + member
sizes (slab area x thickness, total beam line-length x cross-section, columns
x floor-to-floor height, summed over all stories). Rebar weight and formwork
area are then derived via simple ratio coefficients in sizing_rules.yaml.

Known limitation: the "Steel Frame (composite deck)" system is concrete-ratio
N/A here - steel tonnage estimation is not yet implemented (flagged in
docs/literature_todo.md rather than silently guessed).
"""

from __future__ import annotations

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

STEEL_FRAME_SYSTEM = "Steel Frame (composite deck)"


def _compute_quantities(intake: Dict[str, Any], sizing_result: Dict[str, Any], rules: Dict[str, Any]) -> Dict[str, Any]:
    system = sizing_result["system"]
    num_stories = sizing_result["num_stories"]
    ftf_height = sizing_result["floor_to_floor_height_m"]
    grid = sizing_result["grid"]
    sizing = sizing_result["sizing"]

    floor_length_m = intake["floor_length_m"]
    floor_width_m = intake["floor_width_m"]

    slab_volume_per_story = floor_length_m * floor_width_m * sizing["slab_thickness_m"]

    total_beam_length_per_story = (
        (grid["bays_y"] + 1) * floor_length_m + (grid["bays_x"] + 1) * floor_width_m
    )
    beam_volume_per_story = total_beam_length_per_story * sizing["beam_width_m"] * sizing["beam_depth_m"]

    column_volume_per_story = grid["columns_per_story"] * (sizing["column_side_m"] ** 2) * ftf_height

    concrete_volume_per_story = slab_volume_per_story + beam_volume_per_story + column_volume_per_story
    total_concrete_volume_m3 = concrete_volume_per_story * num_stories

    is_steel = system == STEEL_FRAME_SYSTEM

    rebar_ratio = rules["rebar_ratio_kg_per_m3"].get(system, 0)
    rebar_weight_ton = None if is_steel else round(total_concrete_volume_m3 * rebar_ratio / 1000.0, 2)

    formwork_factor = rules["formwork_factor_m2_per_m3"]["default"]
    formwork_area_m2 = None if is_steel else round(total_concrete_volume_m3 * formwork_factor, 1)

    return {
        "system": system,
        "concrete_volume_m3": None if is_steel else round(total_concrete_volume_m3, 1),
        "rebar_weight_ton": rebar_weight_ton,
        "formwork_area_m2": formwork_area_m2,
        "steel_tonnage_ton": None,  # TODO: not yet implemented, see docs/literature_todo.md
        "breakdown_per_story_m3": {
            "slab": round(slab_volume_per_story, 2),
            "beams": round(beam_volume_per_story, 2),
            "columns": round(column_volume_per_story, 2),
        },
        "is_steel_system": is_steel,
    }


@tool("estimate_material_quantities")
def estimate_material_quantities(
    intake_path: str = "",
    sizing_json_path: str = "output/member_sizing.json",
    output_md_path: str = "output/material_quantities.md",
    output_json_path: str = "output/material_quantities.json",
) -> str:
    """
    Computes total structural concrete volume, reinforcement weight, and
    formwork area geometrically from member_sizing.json, across all stories.
    Writes a markdown summary and a JSON sidecar for cost_estimator.
    """
    intake = load_intake(intake_path or None)
    rules = load_yaml("sizing_rules.yaml")
    sizing_result = read_json(resolve_output(sizing_json_path))

    quantities = _compute_quantities(intake, sizing_result, rules)

    out_json = resolve_output(output_json_path)
    write_json(out_json, quantities)

    if quantities["is_steel_system"]:
        rows = [
            {"Material": "Structural steel", "Quantity": "N/A", "Unit": "ton",
             "Notes": "Steel tonnage estimation not yet implemented - see docs/literature_todo.md"},
        ]
    else:
        rows = [
            {"Material": "Structural concrete", "Quantity": str(quantities["concrete_volume_m3"]), "Unit": "m3",
             "Notes": f"slab {quantities['breakdown_per_story_m3']['slab']} + beams {quantities['breakdown_per_story_m3']['beams']} + columns {quantities['breakdown_per_story_m3']['columns']} (m3/story) x stories"},
            {"Material": "Reinforcement steel", "Quantity": str(quantities["rebar_weight_ton"]), "Unit": "ton",
             "Notes": "concrete volume x rebar ratio - TODO literature (sizing_rules.yaml)"},
            {"Material": "Formwork", "Quantity": str(quantities["formwork_area_m2"]), "Unit": "m2",
             "Notes": "concrete volume x formwork factor - TODO literature (sizing_rules.yaml)"},
        ]

    md = render_md_table(["Material", "Quantity", "Unit", "Notes"], rows)
    out_md = resolve_output(output_md_path)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md, encoding="utf-8")

    return f"Computed material quantities for {quantities['system']}. Wrote: {out_md.as_posix()}, {out_json.as_posix()}"


if __name__ == "__main__":
    print(estimate_material_quantities.run())
