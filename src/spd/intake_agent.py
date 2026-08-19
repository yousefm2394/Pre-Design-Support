"""
Building Intake Agent (Gradio)

Mirrors the RCP road_intake pattern: ask a step-by-step questionnaire, validate
against a Pydantic model, save to inputs/building_requirements.json, then kick
off the CrewAI flow.

Run as: python intake_agent.py
"""

from __future__ import annotations

import subprocess
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import gradio as gr
from pydantic import BaseModel, ValidationError, confloat, conint


# ----------------------------
# Enums
# ----------------------------

class SoilCondition(str, Enum):
    GOOD_BEARING = "Good bearing capacity (rock/dense sand)"
    MEDIUM_BEARING = "Medium bearing capacity (stiff clay/medium sand)"
    WEAK_BEARING = "Weak bearing capacity (soft clay/loose sand)"
    EXPANSIVE = "Expansive/problematic soil"
    UNKNOWN = "Unknown / no geotech report yet"


class SeismicZone(str, Enum):
    LOW = "Low seismicity"
    MODERATE = "Moderate seismicity"
    HIGH = "High seismicity"
    UNKNOWN = "Unknown"


class DesignStandard(str, Enum):
    ECP_203 = "ECP 203 (Egyptian Code)"
    ACI_318 = "ACI 318"
    EUROCODE_2 = "Eurocode 2"
    OTHER = "Other"


class BuildingUse(str, Enum):
    RESIDENTIAL_APARTMENT = "Residential - apartment building"
    RESIDENTIAL_VILLA = "Residential - villa/townhouse"
    MIXED_USE = "Mixed-use (residential + retail/office)"


class QualityPriority(str, Enum):
    COST_FIRST = "Minimize cost"
    SPEED_FIRST = "Minimize construction duration"
    BALANCED = "Balanced cost/speed/durability"
    DURABILITY_FIRST = "Maximize durability / minimize maintenance"


# ----------------------------
# Data model
# ----------------------------

class BuildingIntake(BaseModel):
    project_name: str
    building_use: BuildingUse

    num_stories: conint(ge=1, le=60)
    floor_length_m: confloat(gt=0)
    floor_width_m: confloat(gt=0)
    typical_floor_to_floor_height_m: confloat(gt=0) = 3.0

    location_text: str
    soil_condition: SoilCondition
    seismic_zone: SeismicZone

    design_standards: List[DesignStandard]
    design_standards_other_text: Optional[str] = None

    budget_total: confloat(gt=0)
    budget_currency: str = "EGP"

    priority: QualityPriority

    notes: Optional[str] = None


# ----------------------------
# Questions
# ----------------------------

def enum_options(enum_cls):
    return [e.value for e in enum_cls]


def map_to_enum(enum_cls, value):
    if value is None:
        return None
    for e in enum_cls:
        if value == e.value or str(value) == e.name:
            return e
    return None


Question = Tuple[str, Dict[str, Any], Any]

QUESTIONS: List[Question] = [
    ("project_name", {"prompt": "Project name?", "ui_kind": "text"},
     lambda v, st: str(v).strip() if v else None),

    ("building_use", {"prompt": "Building use?", "ui_kind": "single", "options": enum_options(BuildingUse)},
     lambda v, st: map_to_enum(BuildingUse, v)),

    ("num_stories", {"prompt": "Number of stories?", "ui_kind": "number_int"},
     lambda v, st: int(v) if v not in (None, "") else None),

    ("floor_length_m", {"prompt": "Typical floor length (m)?", "ui_kind": "number"},
     lambda v, st: float(v) if v not in (None, "") else None),

    ("floor_width_m", {"prompt": "Typical floor width (m)?", "ui_kind": "number"},
     lambda v, st: float(v) if v not in (None, "") else None),

    ("typical_floor_to_floor_height_m", {"prompt": "Floor-to-floor height (m)? (default 3.0)", "ui_kind": "number_optional"},
     lambda v, st: 3.0 if v in (None, "") else float(v)),

    ("location_text", {"prompt": "Site location (city/region)?", "ui_kind": "text"},
     lambda v, st: str(v).strip() if v else None),

    ("soil_condition", {"prompt": "Soil condition?", "ui_kind": "single", "options": enum_options(SoilCondition)},
     lambda v, st: map_to_enum(SoilCondition, v)),

    ("seismic_zone", {"prompt": "Seismic zone?", "ui_kind": "single", "options": enum_options(SeismicZone)},
     lambda v, st: map_to_enum(SeismicZone, v)),

    ("design_standards", {"prompt": "Applicable design standards (multi-select)", "ui_kind": "multi", "options": enum_options(DesignStandard)},
     lambda v, st: [map_to_enum(DesignStandard, item) for item in (v or [])]),

    ("design_standards_other_text", {"prompt": "If 'Other' selected, specify (optional)", "ui_kind": "text_optional"},
     lambda v, st: str(v).strip() if v else None),

    ("budget_total", {"prompt": "Total budget (numeric)?", "ui_kind": "number"},
     lambda v, st: float(v) if v not in (None, "") else None),

    ("budget_currency", {"prompt": "Currency? (default EGP)", "ui_kind": "text_optional"},
     lambda v, st: "EGP" if not v else str(v).strip()),

    ("priority", {"prompt": "Decision priority?", "ui_kind": "single", "options": enum_options(QualityPriority)},
     lambda v, st: map_to_enum(QualityPriority, v)),

    ("notes", {"prompt": "Additional notes (optional)", "ui_kind": "text_optional"},
     lambda v, st: str(v).strip() if v else None),
]


class IntakeState:
    def __init__(self, questions: List[Question], model_cls: type[BaseModel]):
        self.Q = questions
        self.Model = model_cls
        self.i = 0
        self.state: Dict[str, Any] = {}

    def reset(self):
        self.i = 0
        self.state = {}

    def current_meta(self) -> Dict[str, Any]:
        return self.Q[self.i][1] if self.i < len(self.Q) else {}

    def prompt(self) -> str:
        if self.i < len(self.Q):
            return self.current_meta().get("prompt", "...")
        return "All questions answered. Click **Validate**."

    def handle(self, value: Any) -> str:
        if self.i >= len(self.Q):
            return "All questions answered. Click **Validate**."
        key, meta, parser = self.Q[self.i]
        ui_kind = (meta.get("ui_kind") or "").lower()
        parsed = parser(value, self.state)
        is_optional = "optional" in ui_kind
        if parsed is None and not is_optional:
            return f"Please provide a valid value.\n\n{self.prompt()}"
        self.state[key] = parsed
        self.i += 1
        return self.prompt()

    def check(self):
        try:
            return True, self.Model(**self.state)
        except ValidationError as e:
            return False, e


agent = IntakeState(QUESTIONS, BuildingIntake)


def _active_value(ui_kind, radio_v, chk_v, num_v, numi_v, numopt_v, text_v, textopt_v):
    return {
        "single": radio_v, "multi": chk_v, "number": num_v, "number_int": numi_v,
        "number_optional": None if (numopt_v is None or str(numopt_v).strip() == "") else numopt_v,
        "text": text_v, "text_optional": textopt_v,
    }.get(ui_kind)


def render_current():
    meta = agent.current_meta()
    if agent.i >= len(agent.Q):
        return (gr.update(value="All questions answered. Click **Validate**.", visible=True),
                gr.update(visible=False), gr.update(visible=False), gr.update(visible=False),
                gr.update(visible=False), gr.update(visible=False), gr.update(visible=False), gr.update(visible=False))

    prompt = meta.get("prompt", "")
    ui_kind = meta.get("ui_kind", "text")
    options = meta.get("options", [])

    return (
        gr.update(value=f"### {prompt}", visible=True),
        gr.update(choices=options, visible=(ui_kind == "single"), value=None),
        gr.update(choices=options, visible=(ui_kind == "multi"), value=[]),
        gr.update(visible=(ui_kind == "number"), value=None),
        gr.update(visible=(ui_kind == "number_int"), value=None),
        gr.update(visible=(ui_kind == "number_optional"), value=None),
        gr.update(visible=(ui_kind == "text"), value=""),
        gr.update(visible=(ui_kind == "text_optional"), value=""),
    )


def on_reset():
    agent.reset()
    outs = render_current()
    return (*outs, gr.update(value="Reset. Let's start again.", visible=True))


def on_next(ui_kind, radio, checkbox, number, number_int, number_optional, text, text_optional):
    value = _active_value(ui_kind, radio, checkbox, number, number_int, number_optional, text, text_optional)
    msg = agent.handle(value)
    outs = render_current()
    next_kind = agent.current_meta().get("ui_kind", "text") if agent.i < len(agent.Q) else "done"
    return (next_kind, *outs, gr.update(value=msg, visible=True))


def on_validate():
    ok, payload = agent.check()
    if not ok:
        return gr.update(value="Validation failed.\n\n" + str(payload), visible=True)

    model: BuildingIntake = payload
    project_root = Path(__file__).resolve().parents[2]
    out_path = project_root / "src" / "spd" / "inputs" / "building_requirements.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(model.model_dump_json(indent=2, exclude_none=True), encoding="utf-8")

    try:
        subprocess.run(["crewai", "flow", "kickoff"], cwd=project_root, check=True)
        status = "Valid intake saved, and flow kicked off."
    except Exception as e:
        status = f"Valid intake saved, but flow kickoff failed.\n\nError:\n{e}"

    return gr.update(
        value=f"{status}\n\nSaved to:\n`{out_path}`\n\n```json\n{model.model_dump_json(indent=2, exclude_none=True)}\n```",
        visible=True,
    )


def build_demo() -> gr.Blocks:
    with gr.Blocks(title="Building Intake Agent") as demo:
        gr.Markdown("## Pre-Design Structural Intake\nAnswer step-by-step. Click **Validate** when done.")
        q_label = gr.Markdown()
        ui_kind = gr.State(value=agent.current_meta().get("ui_kind", "text"))

        radio = gr.Radio(choices=[], visible=False, label=None)
        checkbox = gr.CheckboxGroup(choices=[], visible=False, label=None)
        number = gr.Number(visible=False, label=None)
        number_int = gr.Number(visible=False, label=None, precision=0)
        number_optional = gr.Number(visible=False, label=None)
        text = gr.Textbox(visible=False, label=None)
        text_optional = gr.Textbox(visible=False, label=None)

        with gr.Row():
            next_btn = gr.Button("Next", variant="primary")
            validate_btn = gr.Button("Validate")
            reset_btn = gr.Button("Reset")

        out = gr.Markdown()

        reset_btn.click(on_reset, outputs=[q_label, radio, checkbox, number, number_int, number_optional, text, text_optional, out])
        next_btn.click(on_next,
                        inputs=[ui_kind, radio, checkbox, number, number_int, number_optional, text, text_optional],
                        outputs=[ui_kind, q_label, radio, checkbox, number, number_int, number_optional, text, text_optional, out])
        validate_btn.click(on_validate, outputs=[out])

        demo.load(fn=lambda: (agent.current_meta().get("ui_kind", "text"),) + render_current(),
                  outputs=[ui_kind, q_label, radio, checkbox, number, number_int, number_optional, text, text_optional])

    return demo


def launch():
    build_demo().launch()


if __name__ == "__main__":
    launch()
