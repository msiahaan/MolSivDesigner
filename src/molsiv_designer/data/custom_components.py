"""Component and Molecular Sieve database loader."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from molsiv_designer.models.component import GasComponent
from molsiv_designer.resources import get_data_dir

DATA_DIR = get_data_dir()


def load_default_components() -> List[GasComponent]:
    """Load the 16 built-in standard gas components."""
    path = DATA_DIR / "components.json"
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return [GasComponent.from_dict(item) for item in raw.get("default_components", [])]


def load_catalog_components() -> List[GasComponent]:
    """Load additional pre-populated catalog chemical components."""
    path = DATA_DIR / "components.json"
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    res = []
    for item in raw.get("catalog_components", []):
        item_copy = dict(item)
        item_copy["is_custom"] = True
        res.append(GasComponent.from_dict(item_copy))
    return res


def load_sieves_catalog() -> List[Dict[str, Any]]:
    """Load molecular sieve adsorbent database."""
    path = DATA_DIR / "sieves.json"
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return list(raw.get("sieves", []))


def get_sieve_by_id(sieve_id: str) -> Dict[str, Any]:
    """Return sieve dictionary matching sieve_id (fallback to 4A_1_8_bead)."""
    sieves = load_sieves_catalog()
    for s in sieves:
        if s["id"] == sieve_id:
            return s
    return sieves[0]


def find_sieve(grade: str, nominal_size: str, shape: str) -> Dict[str, Any]:
    """Find sieve entry matching (grade, nominal_size, shape), falling back to 4A_1_8_bead."""
    sieves = load_sieves_catalog()
    g = grade.strip().upper()
    sz = nominal_size.strip()
    sh = shape.strip().lower()
    for s in sieves:
        if (
            str(s["sieve_type"]).upper() == g
            and str(s["nominal_size"]) == sz
            and str(s["shape"]).lower() == sh
        ):
            return s
    return sieves[0]


def get_layered_sieves(sieve_id: str, mix_particle_sizes: bool) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Return (ez_sieve, mtz_sieve) for single-size or mixed-size (1/8\" EZ + 1/16\" MTZ) beds."""
    base = get_sieve_by_id(sieve_id)
    if not mix_particle_sizes:
        return base, base
    grade = str(base["sieve_type"])
    shape = str(base["shape"])
    ez_sieve = find_sieve(grade, '1/8"', shape)
    mtz_sieve = find_sieve(grade, '1/16"', shape)
    return ez_sieve, mtz_sieve


def format_sieve_label(sieve_id: str, mix_particle_sizes: bool) -> str:
    """Return human-readable adsorbent label for UI, diagrams, and reports."""
    base = get_sieve_by_id(sieve_id)
    if not mix_particle_sizes:
        return str(base["label"])
    shape_plural = "Beads" if str(base["shape"]).lower() == "bead" else "Pellets / Extrudates"
    return f"{base['sieve_type']} — Mixed (1/8\" EZ + 1/16\" MTZ) {shape_plural}"
