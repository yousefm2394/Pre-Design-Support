"""Deterministic cost breakdown from material_quantities.json + a user-supplied
unit-rate database (data/unit_rates_template.csv - rename/replace with real
rates before results are meaningful, see docs/literature_todo.md section 3).

Also compares the total against the intake's budget_total and flags
over/under budget, which the decision_manager agent uses for its go/no-go
recommendation.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List

from crewai.tools import tool

from spd.tools.common import (
    DATA_DIR,
    load_intake,
    read_json,
    render_md_table,
    resolve_output,
    write_json,
)

QUANTITY_TO_RATE_MATERIAL = {
    "Structural concrete": ("concrete_volume_m3", "Structural concrete"),
    "Reinforcement steel_ton": ("rebar_weight_ton", "Reinforcement steel"),
    "Formwork": ("formwork_area_m2", "Formwork"),
}


def _load_unit_rates(csv_path: Path) -> Dict[str, Dict[str, str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Unit rate database not found: {csv_path}")
    rates: Dict[str, Dict[str, str]] = {}
    with csv_path.open(encoding="utf-8") as f:
        data_lines = [ln for ln in f if not ln.lstrip().startswith("#")]
    reader = csv.DictReader(data_lines)
    for row in reader:
        rates[row["material"]] = row
    return rates


@tool("estimate_cost")
def estimate_cost(
    intake_path: str = "",
    quantities_json_path: str = "output/material_quantities.json",
    unit_rates_csv_path: str = "src/spd/data/unit_rates_template.csv",
    output_md_path: str = "output/cost_breakdown.md",
    output_json_path: str = "output/cost_breakdown.json",
) -> str:
    """
    Multiplies material quantities (from quantity_takeoff) by unit rates from
    the user-supplied rate database, sums a total cost, and compares against
    the intake's budget_total. Writes a markdown cost breakdown table and a
    JSON sidecar with the over/under-budget flag for the decision agent.
    """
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
        rows.append({
            "Material": material,
            "Quantity": str(qty),
            "Unit": unit,
            "Unit rate": f"{rate:,.2f}",
            "Cost": f"{cost:,.2f}",
        })

    # A system whose quantities are entirely N/A (currently: steel frame, since
    # steel tonnage estimation isn't implemented yet) has nothing costed at all -
    # do not report a false "0.00 / within budget" in that case.
    cost_incomplete = not any_quantity_costed

    budget_total = intake["budget_total"]
    currency = intake.get("budget_currency", "EGP")
    over_budget = (not cost_incomplete) and (total_cost > budget_total)
    variance_pct = round(((total_cost - budget_total) / budget_total) * 100, 1) if (budget_total and not cost_incomplete) else None

    rows.append({"Material": "TOTAL", "Quantity": "", "Unit": "", "Unit rate": "", "Cost": "N/A (incomplete)" if cost_incomplete else f"{total_cost:,.2f}"})

    result = {
        "total_cost": None if cost_incomplete else round(total_cost, 2),
        "currency": currency,
        "budget_total": budget_total,
        "over_budget": None if cost_incomplete else over_budget,
        "variance_pct": variance_pct,
        "zero_rate_warning": zero_rate_warning,
        "cost_incomplete": cost_incomplete,
    }
    write_json(resolve_output(output_json_path), result)

    md = render_md_table(["Material", "Quantity", "Unit", "Unit rate", "Cost"], rows)
    warning = ""
    if cost_incomplete:
        warning = (
            "\n**Cost estimate incomplete:** none of this system's material quantities "
            "are computed yet (e.g. steel tonnage estimation is not implemented - see "
            "docs/literature_todo.md). No budget comparison is possible.\n"
        )
    elif zero_rate_warning:
        warning = (
            "\n**Warning:** one or more unit rates are still 0 (unit_rates_template.csv "
            "has not been filled in). Cost figures below are not usable - see "
            "docs/literature_todo.md section 3.\n"
        )
    budget_line = ""
    if not cost_incomplete:
        budget_line = (
            f"\n**Budget check:** total {total_cost:,.2f} {currency} vs budget "
            f"{budget_total:,.2f} {currency} -> "
            f"{'OVER budget by ' + str(abs(variance_pct)) + '%' if over_budget else 'within budget (' + str(abs(variance_pct)) + '% under)'}\n"
        )
    out_md = resolve_output(output_md_path)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md + warning + budget_line, encoding="utf-8")

    if cost_incomplete:
        status = f"Cost breakdown incomplete for this system (no quantities available)."
    else:
        status = f"Cost breakdown computed: {total_cost:,.2f} {currency} (budget {budget_total:,.2f})."
    return f"{status} Wrote: {out_md.as_posix()}, {resolve_output(output_json_path).as_posix()}"


if __name__ == "__main__":
    print(estimate_cost.run())
