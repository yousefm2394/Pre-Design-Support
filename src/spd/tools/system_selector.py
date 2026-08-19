"""Deterministic multi-criteria structural system ranking.

Reads the building intake + data/structural_systems.yaml, filters systems by
applicability (story count, soil condition), scores the rest with a weighted
sum over the criteria weights, and writes both a markdown ranking table and a
JSON sidecar (top system name + full ranking) for downstream tools/agents to
consume without re-parsing markdown.
"""

from __future__ import annotations

from typing import Any, Dict, List

from crewai.tools import tool

from spd.tools.common import (
    load_intake,
    load_yaml,
    render_md_table,
    resolve_output,
    write_json,
)

# order used to compare min_soil applicability against the intake's soil condition
SOIL_ORDER = [
    "Weak bearing capacity (soft clay/loose sand)",
    "Medium bearing capacity (stiff clay/medium sand)",
    "Good bearing capacity (rock/dense sand)",
]


def _soil_meets_minimum(intake_soil: str, min_soil: str) -> bool:
    # "Unknown" / "Expansive" intake soils are treated conservatively as the
    # weakest category so no system is silently over-recommended.
    conservative = {"Unknown / no geotech report yet": 0, "Expansive/problematic soil": 0}
    intake_rank = conservative.get(intake_soil, SOIL_ORDER.index(intake_soil) if intake_soil in SOIL_ORDER else 0)
    min_rank = SOIL_ORDER.index(min_soil) if min_soil in SOIL_ORDER else 0
    return intake_rank >= min_rank


def _rank_systems(intake: Dict[str, Any], catalog: Dict[str, Any]) -> List[Dict[str, Any]]:
    weights = catalog["criteria_weights"]
    num_stories = int(intake["num_stories"])
    soil = intake["soil_condition"]

    ranked = []
    for system in catalog["systems"]:
        applicability = system["applicability"]
        if num_stories > applicability["max_stories"]:
            continue
        if not _soil_meets_minimum(soil, applicability["min_soil"]):
            continue

        score = sum(weights[c] * system["scores"][c] for c in weights)
        ranked.append({
            "name": system["name"],
            "weighted_score": round(score, 3),
            "scores": system["scores"],
            "applicability": applicability,
            "notes": system.get("notes", ""),
        })

    ranked.sort(key=lambda s: s["weighted_score"], reverse=True)
    return ranked


@tool("select_structural_system")
def select_structural_system(
    intake_path: str = "",
    output_md_path: str = "output/system_recommendation.md",
    output_json_path: str = "output/system_recommendation.json",
) -> str:
    """
    Ranks candidate structural systems for the given building intake using a
    deterministic weighted-sum multi-criteria score (data/structural_systems.yaml).
    Filters out systems that don't meet story-count or soil applicability limits.
    Writes a markdown ranking table and a JSON file (top system + full ranking)
    that downstream sizing/quantity/cost/IFC tools read directly.
    """
    intake = load_intake(intake_path or None)
    catalog = load_yaml("structural_systems.yaml")

    ranked = _rank_systems(intake, catalog)
    if not ranked:
        raise ValueError(
            "No structural system in the catalog satisfies this building's story "
            "count and soil condition. Widen data/structural_systems.yaml applicability "
            "ranges or revisit the intake."
        )

    headers = ["Rank", "System", "Weighted score", "Cost", "Speed", "Span flex.", "Seismic", "Soil", "Notes"]
    rows = []
    for i, s in enumerate(ranked, start=1):
        sc = s["scores"]
        rows.append({
            "Rank": str(i),
            "System": s["name"],
            "Weighted score": str(s["weighted_score"]),
            "Cost": str(sc["cost"]),
            "Speed": str(sc["construction_speed"]),
            "Span flex.": str(sc["span_flexibility"]),
            "Seismic": str(sc["seismic_performance"]),
            "Soil": str(sc["soil_compatibility"]),
            "Notes": s["notes"],
        })

    md = render_md_table(headers, rows)
    out_md = resolve_output(output_md_path)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md, encoding="utf-8")

    out_json = resolve_output(output_json_path)
    write_json(out_json, {"ranked_systems": ranked, "recommended_system": ranked[0]["name"]})

    return (
        f"Ranked {len(ranked)} applicable structural systems. "
        f"Top recommendation: {ranked[0]['name']} (score {ranked[0]['weighted_score']}). "
        f"Wrote: {out_md.as_posix()}, {out_json.as_posix()}"
    )


if __name__ == "__main__":
    print(select_structural_system.run())
