"""Builds a preliminary parametric structural IFC model from member_sizing.json
using IfcOpenShell: IfcProject/IfcSite/IfcBuilding/IfcBuildingStorey structure,
with IfcColumn/IfcBeam/IfcSlab laid out on the regular grid computed by
member_sizing.py (bays_x x bays_y, one storey per intake's num_stories).

Geometry approach (validated standalone before wiring into the crew):
- Each storey gets its own IfcLocalPlacement translated up by
  s * floor_to_floor_height; every element inside that storey is then placed
  in storey-LOCAL coordinates (0,0 at the storey's own origin), since
  ifcopenshell.api nests placements automatically once spatial.assign_container
  has been called.
- Columns/beams reuse geometry.add_wall_representation (a box extrusion) -
  this is a generic rectangular profile extruded along Z, which is exactly a
  column's shape as-is, and exactly a beam's shape once translated to the top
  of the storey (and rotated 90 deg about Z for beams running the other way).
- Slabs use geometry.add_slab_representation with an explicit rectangular
  polyline footprint sized to the floor dimensions.

This is intentionally a "preliminary" / schematic model (per the abstract's
framing) - no rebar, no foundations, no openings. See docs/literature_todo.md
if foundation elements are wanted later.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
from crewai.tools import tool

from spd.tools.common import load_intake, read_json, resolve_output


def _mat_translate(x: float, y: float, z: float) -> np.ndarray:
    m = np.eye(4)
    m[:3, 3] = [x, y, z]
    return m


def _mat_translate_rot_z90(x: float, y: float, z: float) -> np.ndarray:
    m = np.eye(4)
    m[0, 0], m[0, 1] = 0.0, -1.0
    m[1, 0], m[1, 1] = 1.0, 0.0
    m[:3, 3] = [x, y, z]
    return m


def _build_model(intake: Dict[str, Any], sizing_result: Dict[str, Any]):
    import ifcopenshell
    import ifcopenshell.api

    grid = sizing_result["grid"]
    sizing = sizing_result["sizing"]
    num_stories = sizing_result["num_stories"]
    ftf_height = sizing_result["floor_to_floor_height_m"]

    floor_length_m = intake["floor_length_m"]
    floor_width_m = intake["floor_width_m"]
    bay_x_m = grid["bay_x_m"]
    bay_y_m = grid["bay_y_m"]
    bays_x = grid["bays_x"]
    bays_y = grid["bays_y"]

    column_side = sizing["column_side_m"]
    beam_depth = sizing["beam_depth_m"]
    beam_width = sizing["beam_width_m"]
    slab_thickness = sizing["slab_thickness_m"]

    model = ifcopenshell.api.run("project.create_file")
    ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcProject",
        name=intake.get("project_name", "Pre-Design Structural Model"),
    )
    ifcopenshell.api.run("unit.assign_unit", model)
    context = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body = ifcopenshell.api.run(
        "context.add_context", model, context_type="Model",
        context_identifier="Body", target_view="MODEL_VIEW", parent=context,
    )

    project = model.by_type("IfcProject")[0]
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="Site")
    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name=intake.get("project_name", "Building"))
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=project, products=[site])
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=site, products=[building])

    counts = {"columns": 0, "beams": 0, "slabs": 0, "storeys": 0}

    for s in range(num_stories):
        elevation = s * ftf_height
        storey = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcBuildingStorey", name=f"Storey {s + 1}",
        )
        ifcopenshell.api.run("aggregate.assign_object", model, relating_object=building, products=[storey])
        ifcopenshell.api.run("geometry.edit_object_placement", model, product=storey, matrix=_mat_translate(0, 0, elevation))
        counts["storeys"] += 1

        for i in range(bays_x + 1):
            for j in range(bays_y + 1):
                col = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcColumn", name=f"C-S{s + 1}-{i}-{j}")
                ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, products=[col])
                rep = ifcopenshell.api.run(
                    "geometry.add_wall_representation", model, context=body,
                    length=column_side, height=ftf_height, thickness=column_side,
                )
                ifcopenshell.api.run("geometry.assign_representation", model, product=col, representation=rep)
                x, y = i * bay_x_m - column_side / 2, j * bay_y_m - column_side / 2
                ifcopenshell.api.run("geometry.edit_object_placement", model, product=col, matrix=_mat_translate(x, y, 0))
                counts["columns"] += 1

        beam_z = ftf_height - beam_depth
        for j in range(bays_y + 1):
            for i in range(bays_x):
                beam = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBeam", name=f"BX-S{s + 1}-{i}-{j}")
                ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, products=[beam])
                rep = ifcopenshell.api.run(
                    "geometry.add_wall_representation", model, context=body,
                    length=bay_x_m, height=beam_depth, thickness=beam_width,
                )
                ifcopenshell.api.run("geometry.assign_representation", model, product=beam, representation=rep)
                x, y = i * bay_x_m, j * bay_y_m - beam_width / 2
                ifcopenshell.api.run("geometry.edit_object_placement", model, product=beam, matrix=_mat_translate(x, y, beam_z))
                counts["beams"] += 1

        for i in range(bays_x + 1):
            for j in range(bays_y):
                beam = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBeam", name=f"BY-S{s + 1}-{i}-{j}")
                ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, products=[beam])
                rep = ifcopenshell.api.run(
                    "geometry.add_wall_representation", model, context=body,
                    length=bay_y_m, height=beam_depth, thickness=beam_width,
                )
                ifcopenshell.api.run("geometry.assign_representation", model, product=beam, representation=rep)
                x, y = i * bay_x_m - beam_width / 2, j * bay_y_m
                ifcopenshell.api.run("geometry.edit_object_placement", model, product=beam, matrix=_mat_translate_rot_z90(x, y, beam_z))
                counts["beams"] += 1

        slab = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSlab", name=f"Slab-S{s + 1}")
        ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, products=[slab])
        poly = [(0, 0), (floor_length_m, 0), (floor_length_m, floor_width_m), (0, floor_width_m), (0, 0)]
        rep = ifcopenshell.api.run(
            "geometry.add_slab_representation", model, context=body, depth=slab_thickness, polyline=poly,
        )
        ifcopenshell.api.run("geometry.assign_representation", model, product=slab, representation=rep)
        ifcopenshell.api.run("geometry.edit_object_placement", model, product=slab, matrix=_mat_translate(0, 0, 0))
        counts["slabs"] += 1

    return model, counts


@tool("build_ifc_model")
def build_ifc_model(
    intake_path: str = "",
    sizing_json_path: str = "output/member_sizing.json",
    output_ifc_path: str = "output/model.ifc",
) -> str:
    """
    Builds a preliminary parametric structural BIM model (IfcColumn/IfcBeam/
    IfcSlab grid, one storey per intake num_stories) from member_sizing.json
    and writes it to output/model.ifc using IfcOpenShell. Openable in Revit,
    AutoCAD, or any BIM viewer that supports IFC4.
    """
    intake = load_intake(intake_path or None)
    sizing_result = read_json(resolve_output(sizing_json_path))

    model, counts = _build_model(intake, sizing_result)

    out_path = resolve_output(output_ifc_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    model.write(str(out_path))

    return (
        f"IFC model written: {out_path.as_posix()} "
        f"({counts['storeys']} storeys, {counts['columns']} columns, "
        f"{counts['beams']} beams, {counts['slabs']} slabs)."
    )


if __name__ == "__main__":
    print(build_ifc_model.run())
