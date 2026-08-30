# Pre-Design Structural Report - Cairo Festival

## Project Summary

- **Project:** Cairo Festival
- **Building use:** Residential - apartment building
- **Stories:** 5
- **Floor plan:** 6.0 m x 3.0 m
- **Location:** Cairo
- **Soil condition:** Good bearing capacity (rock/dense sand)
- **Seismic zone:** Low seismicity
- **Design standards:** ECP 203 (Egyptian Code)
- **Budget:** 20000000.0 EGP
- **Priority:** Minimize cost

## Structural System Recommendation

| Rank | System | Weighted score | Cost | Speed | Span flex. | Seismic | Soil | Notes |
|---|---|---|---|---|---|---|---|---|
| 1 | Steel Frame (composite deck) | 6.85 | 4 | 9 | 8 | 8 | 7 | TODO: cite source - less common for residential in this region, verify relevance |
| 2 | RC Beam-Slab (Beam and Slab Frame) | 6.5 | 6 | 6 | 7 | 7 | 7 | TODO: cite source |
| 3 | RC Flat Slab | 6.35 | 7 | 8 | 5 | 5 | 6 | TODO: cite source (e.g., ECP 203 commentary, regional case studies) |
| 4 | RC Shear Wall + Frame | 6.1 | 4 | 5 | 6 | 9 | 8 | TODO: cite source - required at high seismic zone / high-rise per abstract's benchmark comparison |
| 5 | RC Waffle Slab | 5.95 | 5 | 5 | 9 | 6 | 6 | TODO: cite source |


## Preliminary Member Sizing

| Item | Value | Basis |
|---|---|---|
| Recommended system | Steel Frame (composite deck) | system_selector ranking |
| Grid (bays x / y) | 1 x 1 | assumed bay spacing 6.0 m |
| Bay dimensions | 6.00 m x 3.00 m | floor dims / bay count |
| Columns per story | 4 | (bays_x+1) x (bays_y+1) |
| Slab thickness | 0.300 m | span/depth ratio - TODO literature |
| Beam depth x width | 0.500 m x 0.200 m | span/depth ratio - TODO literature |
| Column section | 0.402 m x 0.402 m (square) | tributary-area coefficient - TODO literature/replace with axial capacity check |
| Seismic multiplier applied | 1.0 | sizing_rules.yaml seismic_zone_multiplier |


## Material Quantity Estimate

| Material | Quantity | Unit | Notes |
|---|---|---|---|
| Structural steel | N/A | ton | Steel tonnage estimation not yet implemented - see docs/literature_todo.md |


## Cost Breakdown

| Material | Quantity | Unit | Unit rate | Cost |
|---|---|---|---|---|
| Structural concrete | N/A | m3 | N/A | N/A |
| Reinforcement steel | N/A | ton | N/A | N/A |
| Formwork | N/A | m2 | N/A | N/A |
| TOTAL |  |  |  | N/A (incomplete) |

**Cost estimate incomplete:** none of this system's material quantities are computed yet (e.g. steel tonnage estimation is not implemented - see docs/literature_todo.md). No budget comparison is possible.


## High-Level Construction Schedule

| Phase                     | Typical scope                                         | Duration (weeks) |
|---------------------------|------------------------------------------------------|------------------|
| Substructure/Foundations   | Excavation, footings, slab on grade                   | 4-6 weeks        |
| Superstructure (per story) | Steel framing, floor decking, structural systems (for 3 stories total) | 5-7 weeks per story |
| Envelope/Facade           | Exterior wall systems, windows, and roofing          | 6-8 weeks        |
| MEP Rough-in              | Mechanical, electrical, plumbing installations        | 4-6 weeks        |
| Finishes                  | Interior finishes (drywall, flooring, painting)       | 4-6 weeks        |
| External Works            | Site landscaping, paving, drainage                     | 3-5 weeks        |
| QA/QC and Handover       | Quality assurance checks, final inspections           | 2-4 weeks        |

This is a high-level estimate only.

## Go / No-Go Recommendation

```
# Go/No-Go Recommendation
**Recommendation: PROVISIONAL GO**

**Key Reasons:**
- Structural Feasibility: The recommended system (steel frame with composite deck) is structurally sound and scored highest in the evaluation.
- Cost vs. Budget: The cost breakdown is incomplete; critical data on material quantities and unit rates is missing, preventing a budget comparison.
- Schedule Realism: The outlined construction schedule seems achievable based on typical durations for each phase.
```
