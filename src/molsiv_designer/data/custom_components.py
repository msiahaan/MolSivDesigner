"""Component and Molecular Sieve database loader."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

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
