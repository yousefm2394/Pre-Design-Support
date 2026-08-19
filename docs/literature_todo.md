# Literature / data sourcing checklist

Everything the pipeline currently computes with is a labeled placeholder. This
is the exact list of what to replace, and where, before results should be
treated as literature-grounded rather than illustrative.

## 1. `src/spd/data/structural_systems.yaml`

- `criteria_weights`: relative importance of cost / speed / span flexibility /
  seismic performance / soil compatibility for a residential pre-design
  go/no-go decision. Needs a citable source (survey of practitioners, MCDM
  paper on structural system selection, etc.) - do not just guess weights.
- Per system, per criterion `scores` (0-10): should trace to comparative case
  studies or code commentary, not intuition. Six systems are stubbed in:
  RC flat slab, RC beam-slab, RC waffle slab, RC shear wall + frame, steel
  frame, load-bearing masonry. Add/remove systems as your scope requires.
- `applicability` ranges (max_stories, max_span_m, min_soil): should reflect
  documented practical limits per system, ideally per your chosen design code.

## 2. `src/spd/data/sizing_rules.yaml`

- `span_to_depth_ratio` per system: standard pre-design rule of thumb, but
  needs the specific code clause behind it (ECP 203 / ACI 318 / Eurocode 2 -
  whichever your intake's `design_standards` selects).
- `beam_span_to_depth_ratio`: same.
- `minimum_dimensions_m`: code-minimum slab thickness, beam width/depth,
  column dimension.
- `column_sizing.area_coefficient_per_story`: currently a made-up
  tributary-area coefficient. This is the single biggest gap - it should
  either (a) be replaced with a real simplified axial-capacity check
  (P = area x stories x load / (phi x f'c), solve for column area), or
  (b) explicitly documented as a simplification with cited justification for
  a "pre-design" level of accuracy.
- `seismic_zone_multiplier`, `soil_bearing_multiplier`: currently arbitrary
  1.0-1.6 multipliers. Replace with values derived from actual seismic/soil
  design provisions, or drop the multiplier approach in favor of a real check.
- `assumed_bay_spacing_m`: single global assumption (6.0 m). Consider making
  this a per-project intake question instead of a global constant, since it
  materially changes both member sizing and the IFC grid geometry.

## 3. `src/spd/data/unit_rates_template.csv`

- Concrete, reinforcement steel, formwork, structural steel section, masonry
  block wall unit rates. These should come from your project's actual
  region/date market data, not literature - hence "database" rather than
  "rules" file. All rows currently have `rate = 0`.

## 4. Benchmark validation (abstract's validation claim)

The abstract states results are "validated against published benchmark
datasets for mid-rise reinforced concrete residential buildings, including
quantitative material intensity ranges and documented member sizes from
peer-reviewed case studies." No such dataset exists in this repo yet. Once
the pipeline produces outputs, you'll need:

- A small set of reference buildings (stories, floor area, system type) with
  published material intensity (kg rebar/m2, m3 concrete/m2) and member sizes.
- A comparison script/notebook (not yet built) that runs the pipeline against
  each reference building's intake parameters and reports deviation from the
  published values. Flag if you want this scaffolded now vs. after the core
  pipeline is validated manually.

## 5. Schedule estimation

Not covered by the questions asked so far. The current `schedule_manager`
agent estimates a high-level schedule the same way the road-construction
repo's `duration_manager` does - LLM estimate within realistic bounds written
directly into the task prompt, not a literature-sourced rule. Flag if this
should instead be literature/rule-driven like sizing and cost.
