#!/usr/bin/env python
"""Flow orchestrator for the Pre-Design Structural Decision Support pipeline.

Mirrors the road-construction repo's RoadScheduleFlow: load intake -> run a
"core" crew sequentially (system selection depends on nothing, sizing depends
on the chosen system) -> fan out three independent crews in parallel
(quantities->cost, schedule, IFC build - each depends only on sizing) -> run
the decision crew last (depends on quantities, cost, schedule).
"""

import asyncio
import json
import os
import shutil
from pathlib import Path

from pydantic import BaseModel

from crewai.flow.flow import Flow, listen, start

from spd.crews.predesign_crew.predesign_crew import PredesignCrew

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "output"


def clear_output_dir(output_dir: Path = OUTPUT_DIR) -> None:
    if not output_dir.exists():
        return
    for item in output_dir.iterdir():
        if item.is_file():
            item.unlink()
        elif item.is_dir():
            shutil.rmtree(item)


def _read(rel_path: str) -> str:
    p = OUTPUT_DIR / rel_path
    if not p.exists():
        return f"_(missing: {rel_path})_"
    return p.read_text(encoding="utf-8")


class PredesignFlowState(BaseModel):
    intake_path: str = ""
    intake: dict = {}


class PredesignFlow(Flow[PredesignFlowState]):

    @start()
    def load_intake(self):
        clear_output_dir()
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        default_path = Path(__file__).resolve().parent / "inputs" / "building_requirements.json"
        intake_path = os.getenv("INTAKE_JSON_PATH", str(default_path))

        self.state.intake_path = intake_path
        self.state.intake = json.loads(Path(intake_path).read_text(encoding="utf-8"))

        print(f"Loaded intake JSON from: {self.state.intake_path}")
        return self.state

    @listen(load_intake)
    async def run_crew(self, state: PredesignFlowState):
        inputs = {**state.intake}

        # 1) core: system selection -> member sizing (sequential, sizing needs the chosen system)
        core_result = PredesignCrew().core_crew().kickoff(inputs=inputs)
        print("Core crew finished (system selection + member sizing).")

        member_sizing_md = _read("member_sizing.md")

        # 2) three independent branches, all depend only on sizing -> run in parallel
        schedule_task = asyncio.to_thread(
            PredesignCrew().schedule_crew().kickoff,
            inputs={**inputs, "member_sizing_md": member_sizing_md},
        )
        ifc_task = asyncio.to_thread(PredesignCrew().ifc_crew().kickoff, inputs=inputs)
        quantities_cost_task = asyncio.to_thread(PredesignCrew().quantities_cost_crew().kickoff, inputs=inputs)

        schedule_result, ifc_result, quantities_cost_result = await asyncio.gather(
            schedule_task, ifc_task, quantities_cost_task
        )
        print("Schedule, IFC build, and quantities/cost crews finished.")

        # 3) decision + report compile, needs everything produced above
        decision_inputs = {
            **inputs,
            "system_recommendation_md": _read("system_recommendation.md"),
            "member_sizing_md": member_sizing_md,
            "material_quantities_md": _read("material_quantities.md"),
            "cost_breakdown_md": _read("cost_breakdown.md"),
            "schedule_md": _read("schedule.md"),
        }
        decision_result = PredesignCrew().decision_crew().kickoff(inputs=decision_inputs)
        print("Decision crew finished. Check output/ for predesign_report.md and model.ifc.")

        return {
            "core_raw": core_result.raw,
            "schedule_raw": schedule_result.raw,
            "ifc_raw": ifc_result.raw,
            "quantities_cost_raw": quantities_cost_result.raw,
            "decision_raw": decision_result.raw,
        }


def kickoff():
    """Run the pre-design structural decision support flow."""
    flow = PredesignFlow()
    flow.kickoff()
    flow.plot()
    print("Flow finished. Check output/predesign_report.md and output/model.ifc.")


if __name__ == "__main__":
    kickoff()
