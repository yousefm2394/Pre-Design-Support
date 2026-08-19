"""Shared path resolution + markdown table + YAML/JSON helpers used by every
tool in this package. Mirrors the conventions used in the road-construction
project's tools (PROJECT_ROOT resolution, markdown table render/parse)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml

# tools/common.py -> tools -> spd -> src -> <project root>
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "src" / "spd" / "data"
INPUTS_DIR = PROJECT_ROOT / "src" / "spd" / "inputs"
OUTPUT_DIR = PROJECT_ROOT / "output"


def resolve_output(path: str) -> Path:
    p = Path(path)
    if p.is_absolute():
        return p
    if p.parent == Path("."):
        return OUTPUT_DIR / p.name
    return PROJECT_ROOT / p


def load_yaml(name: str) -> Dict[str, Any]:
    path = DATA_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_intake(path: str | None = None) -> Dict[str, Any]:
    p = Path(path) if path else (INPUTS_DIR / "building_requirements.json")
    if not p.exists():
        raise FileNotFoundError(f"Intake JSON not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def render_md_table(headers: List[str], rows: List[Dict[str, str]]) -> str:
    def esc(x: Any) -> str:
        return str(x if x is not None else "").replace("\n", " ").strip()

    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(esc(r.get(h, "")) for h in headers) + " |")
    return "\n".join(out) + "\n"


def parse_md_table(text: str) -> Tuple[List[str], List[Dict[str, str]]]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    start = None
    for i in range(len(lines) - 1):
        if lines[i].startswith("|") and lines[i].endswith("|") and lines[i + 1].startswith("|") and "-" in lines[i + 1]:
            start = i
            break
    if start is None:
        raise ValueError("Could not find a markdown table (header + separator).")
    headers = [h.strip() for h in lines[start].strip("|").split("|")]
    rows: List[Dict[str, str]] = []
    for ln in lines[start + 2:]:
        if not (ln.startswith("|") and ln.endswith("|")):
            break
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) < len(headers):
            cells += [""] * (len(headers) - len(cells))
        elif len(cells) > len(headers):
            cells = cells[: len(headers)]
        rows.append({headers[j]: cells[j] for j in range(len(headers))})
    return headers, rows
