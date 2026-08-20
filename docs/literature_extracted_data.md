# Egyptian Conference 2026 — Verifiable Literature Data Extraction

First evidence-extraction pass. Values come from accessible full text or publisher/API metadata; unresolved fields are explicitly marked. Copyrighted papers are represented by factual extracts and provenance, not redistributed full text.

## B2 — Brazil — Cunha et al. (2019)
DOI: https://doi.org/10.1590/S1983-41952019000400013
Full text: https://www.scielo.br/j/riem/a/V3xqyxfv9BW6ydNWPn3SzsM/?lang=en&format=pdf
Data: hypothetical 9-floor RC residential building: 8 typical floors plus ground; 255.62 m²/floor; 4 two-bedroom apartments/floor; solid slabs; rectangular beams with 2–6 m spans; 2.95 m floor height; 12 cm masonry infill; CA-50 main reinforcement and CA-60 stirrups (pp. 958–959, §§2.1–2.2).
Design matrix: service life 50/63/75 years × exposure classes EEC I–IV = 12 cases; variables were cover, concrete strength, imposed loads and wind; standards ABNT NBR 15575, 6118, 12655, 6120, 8681 and 6123 (abstract, pp. 958–960).
Loads: residential rooms 1.50/1.55/1.57 kN/m²; pantry/service/laundry 2.00/2.05/2.09; public stairs 3.00/3.08/3.10; public balconies 3.00/3.08/3.13 for 50/63/75 years. Wind speeds 45.00/46.80/47.70 m/s (Tables 1–2, p. 960).
Durability: slab thickness 13 cm; Table 3 gives cover, strength class, water-cement ratio and cement consumption by EEC/service life; slab strengths include C20/C25/C30 at EEC I and C45/C55/C65 at EEC IV; beam/column values reach C70 (Table 3, p. 960).
Results: EEC IV intermediate/superior levels consumed 12.3%/16.2% more steel/concrete than minimum (abstract). Slab steel: 9,387 kg to 14,066 kg; slab concrete: 279.0 to 337.6 m³ (Table 4, p. 961).

## B5 — Serbia — Cvetković, Blagojević & Brzev (2024)
DOI: https://doi.org/10.3390/buildings14020368
Full text: https://www.mdpi.com/2075-5309/14/2/368
Data: typical 5-story multifamily building in Niš; original confined-masonry design under 1981 Yugoslav PTN-S, compared with RC frame and Eurocode design (abstract, pp. 1–2). CM system: load-bearing masonry walls, RC tie columns/beams, RC floor/roof slabs and foundation (pp. 2–3).
Material/code data: PTN-S brick strength 10–15 MPa, modular clay blocks 15 MPa; EC8-1 masonry minimum 5.0 MPa. PTN-S mortar grades M25–M50 = 2.5–5.0 MPa; EC8-1 minimum mortar 5.0 MPa (§4, pp. 10–11).
Results: Eurocode 8 seismic shear is 1.46× PTN-S for RC frames and about 2.6× for confined masonry; selected RC force ratios are 0.37–0.69 (abstract, p. 1).

## B7 — India — Patra et al. (2023)
DOI: https://doi.org/10.22214/ijraset.2023.54361
Full text: https://www.ijraset.com/research-paper/planning-and-design-of-residential-building
Data: framed G+2 residential building at Mendhasal, Bhubaneswar; 1,500 sq ft; pile foundation; STAAD Pro analysis; AutoCAD planning; IS 456:2000 and national building code (abstract, p. 3890). Site boring/samples provide bearing capacity, subsurface strata and water table; member design follows load estimation, analysis, design and reinforcement schedules (pp. 3891–3893). Complete numerical member/load tables were not available in machine-readable text.

## B9 — Turkey — Meral (2024)
DOI: https://doi.org/10.1007/s10518-024-01885-1
Full text: https://link.springer.com/article/10.1007/s10518-024-01885-1
Data: regular RC frame buildings without shear walls, 4 and 7 stories; 2.8 m floor height; beams 250×500 and 250×600 mm; columns 400×400 and 500×500 mm; slabs 150 mm (§3.1, pp. 2838–2839). Concrete: 25 MPa unconfined, 31.35 MPa confined; reinforcement fy 420 MPa; Es 200,000 MPa; fsu 500 MPa; approximately 1% column longitudinal steel; transverse steel at 100 mm. Loads: infill 4.5 kN/m; dead 3.75 kN/m²; live 2.0 kN/m² (1.5 on upper floor); rigid diaphragms; TBEC 2018 soil class ZD (pp. 2839–2840). Dataset: 20 ground-motion parameters, 44 records, 176 nonlinear time-history analyses; VSI and Arias intensity highest single-parameter correlations (abstract, §§1/5).

## M3 — Text2BIM
DOI: https://doi.org/10.48550/arXiv.2408.08054; full text https://arxiv.org/abs/2408.08054
Natural-language descriptions are converted by multiple agents into BIM API code. Outputs contain early-stage walls, slabs, roofs, doors, windows, stories, spaces and materials; a rule-based checker provides iterative feedback. Three LLMs were compared and a Vectorworks prototype was built. Scope is early BIM, not complete structural/code design (abstract, §§1–2, pp. 1–4). Code: https://github.com/dcy0577/Text2BIM.

## M6 — BIM-Edit
Full text: https://arxiv.org/abs/2606.20146
324 editing tasks across 11 realistic IFC models and 36 synthetic scenes; create/update/delete operations; direct/spatial/topological instructions. Simple scenes average 21.03 elements/98.74 relations; complex scenes 614.88 elements/2,088.88 relations. Metrics: geometry, semantics, topology. Best overall score 49.48/100; no model fully solves over 3.4% at strict threshold (abstract, pp. 1–4, Tables 1–2).

## Other verified open/preprint records
M1 MCP4IFC: https://doi.org/10.48550/arXiv.2511.05533 — IFC interaction with predefined and dynamic code/mesh operations; architecture/prototype, not a structural dataset.
M4 Modular BIM layout: https://doi.org/10.48550/arXiv.2509.23713 — text-to-code layout generation; not member/material evidence.
M5 Sketch2BIM: https://doi.org/10.48550/arXiv.2510.20838 — unscaled hand-drawn plans → schema-conformant JSON → Revit, with human validation (pp. 1–13).
M7 MCP BIM architecture: https://doi.org/10.48550/arXiv.2601.00809 — interoperability architecture; no construction-material benchmark.

## Unresolved
B1 Murta Portugal; B3 Cairo earthquake (publisher blocked; DOI identified as 10.1016/S2307-1877(25)00889-2); B4 Nepal; B6 Salem India; B8 Zenodo 10.5281/zenodo.15813291; B10 DOI 10.3390/su152015167; B11 DOI 10.1016/j.jobe.2023.108234; M2 DOI 10.23919/ccc63176.2024.10661504; M8 DOI 10.21814/uminho.ed.164.12; M9 DOI 10.17868/strath.00093288; M10 no DOI; M11 publisher URL. These require another retrieval/full-text pass and must not be used as numerical evidence yet.

RAG fields: source ID, title, DOI/URL, country/scope, page/section/table, field, value, unit, code/standard, confidence. Keep structural engineering data separate from BIM architecture/benchmark records.