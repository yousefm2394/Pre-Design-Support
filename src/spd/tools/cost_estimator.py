"""Deterministic cost breakdown from material quantities and unit rates.

The estimator calculates quantity x unit rate. It does not compare the result
with a user budget; no project budget is required for structural costing.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List

from crewai.tools import tool

from spd.tools.common import DATA_DIR, load_intake, read_json, render_md_table, resolve_output, write_json


def _load_unit_rates(csv_path: Path) -> Dict[str, Dict[str, str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Unit rate database not found: {csv_path}")
    with csv_path.open(encoding="utf-8") as f:
        data_lines = [ln for ln in f if not ln.lstrip().startswith("#")]
    return {row["material"]: row for row in csv.DictReader(data_lines)}


@tool("estimate_cost")
def estimate_cost(
    intake_path: str = "",
    quantities_json_path: str = "output/material_quantities.json",
    unit_rates_csv_path: str = "src/spd/data/unit_rates_template.csv",
    output_md_path: str = "output/cost_breakdown.md",
    output_json_path: str = "output/cost_breakdown.json",
) -> str:
    """Multiply material quantities by unit rates and write cost outputs."""
    intake = load_intake(intake_path or None)
    quantities = read_json(resolve_output(quantities_json_path))
    rates_path = Path(unit_rates_csv_path) if unit_rates_csv_path else (DATA_DIR / "unit_rates_template.csv")
    rates = _load_unit_rates(rates_path)

    rows: List[Dict[str, str]] = []
    total_cost = 0.0
    zero_rate_warning = False
    any_quantity_costed = False
    line_items = [
        ("Structural concrete", quantities.get("concrete_volume_m3"), "m3"),
        ("Reinforcement steel", quantities.get("rebar_weight_ton"), "ton"),
        ("Formwork", quantities.get("formwork_area_m2"), "m2"),
    ]

    for material, qty, unit in line_items:
        if qty is None:
            rows.append({"Material": material, "Quantity": "N/A", "Unit": unit, "Unit rate": "N/A", "Cost": "N/A"})
            continue
        any_quantity_costed = True
        rate_row = rates.get(material)
        rate = float(rate_row["rate"]) if rate_row else 0.0
        if rate == 0.0:
            zero_rate_warning = True
        cost = qty * rate
        total_cost += cost
        rows.append({"Material": material, "Quantity": str(qty), "Unit": unit, "Unit rate": f"{rate:,.2f}", "Cost": f"{cost:,.2f}"})

    cost_incomplete = not any_quantity_costed
    currency = intake.get("budget_currency", "EGP")
    rows.append({"Material": "TOTAL", "Quantity": "", "Unit": "", "Unit rate": "", "Cost": "N/A (incomplete)" if cost_incomplete else f"{total_cost:,.2f}"})
    result = {
        "total_cost": None if cost_incomplete else round(total_cost, 2),
        "currency": currency,
        "zero_rate_warning": zero_rate_warning,
        "cost_incomplete": cost_incomplete,
    }
    write_json(resolve_output(output_json_path), result)

    md = render_md_table(["Material", "Quantity", "Unit", "Unit rate", "Cost"], rows)
    if cost_incomplete:
        warning = "\n**Cost estimate incomplete:** none of this system's material quantities are computed yet.\n"
    elif zero_rate_warning:
        warning = "\n**Warning:** one or more unit rates are still 0. Cost figures are not usable until the rate database is populated.\n"
    else:
        warning = ""
    out_md = resolve_output(output_md_path)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md + warning, encoding="utf-8")
    status = "Cost breakdown incomplete for this system (no quantities available)." if cost_incomplete else f"Cost breakdown computed: {total_cost:,.2f} {currency}."
    return f"{status} Wrote: {out_md.as_posix()}, {resolve_output(output_json_path).as_posix()}"


if __name__ == "__main__":
    print(estimate_cost.run())
