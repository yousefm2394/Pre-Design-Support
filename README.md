# SI Fifty - Pre-Design Structural Decision Support

Multi-agent LLM workflow (CrewAI) that automates pre-design structural assessment
of residential buildings, modeled on the sequential-crew / deterministic-tool
architecture of the Road Construction Project repo.

## Two outputs

1. **Pre-Design Structural Report** (`output/predesign_report.md`) - ranked structural
   system recommendation, preliminary member sizing, material quantities, cost
   breakdown, high-level schedule, go/no-go recommendation.
2. **Preliminary structural BIM model** (`output/model.ifc`) - IfcColumn/IfcBeam/IfcSlab
   grid per storey, generated with IfcOpenShell, openable in Revit/AutoCAD/any BIM viewer.

## IMPORTANT - data that still needs to come from you

This scaffold runs end-to-end, but the engineering/cost numbers are **placeholders**.
See `docs/literature_todo.md` for the exact list of values to source from literature
and market data before results are publishable. The three files to fill in:

- `src/spd/data/structural_systems.yaml` - system catalog + multi-criteria weights
- `src/spd/data/sizing_rules.yaml` - span/depth ratios, minimum member dimensions
- `src/spd/data/unit_rates_template.csv` - material/labor unit costs (your region)

Nothing else in the code needs to change when you update these - tools read them
at runtime.

## Architecture

```
intake_agent.py (Gradio)          -> src/spd/inputs/building_requirements.json
main.py (Flow)                    -> orchestrates crews in sequence/parallel
crews/predesign_crew/             -> agents.yaml + tasks.yaml + predesign_crew.py
tools/                            -> deterministic calc (system_selector, member_sizing,
                                      quantity_takeoff, cost_estimator, ifc_builder,
                                      report_compiler)
output/                           -> markdown tables + report + model.ifc
```

Pipeline: intake -> system selection -> member sizing -> (quantities -> cost) and
schedule in parallel -> decision/report compile -> IFC model build.

## Running

```bash
pip install uv
uv sync   # or: pip install -e .
```

Add your `OPENAI_API_KEY` to a `.env` file, edit
`src/spd/inputs/building_requirements.json` (or run `intake` to fill it via Gradio),
then:

```bash
crewai run
```
