"""bridge_pipeline.build_master_df

Builds a single master pandas DataFrame: ONE ROW PER BRIDGE.

Main jobs
---------
- Find output/*_typical_section_extracted.json
- For each bridge, choose the latest JSON
- From extracted_results, pick the first VALID extraction dict (skip error dicts)
- Expand into columns: <FIELD> and <FIELD>_CONF + Bridge_Number
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any, List

import pandas as pd

from .utils import bridge_id_from, extract_val_conf
from .settings import BASE_FIELDS, ALIASES, FINAL_COLS, DROP_ALWAYS


def _get_field(extracted: Dict[str, Any], field: str):
    if not isinstance(extracted, dict):
        return "", ""
    for alias in ALIASES.get(field, [field]):
        for k in extracted.keys():
            if isinstance(k, str) and k.lower() == alias.lower():
                return extract_val_conf(extracted[k])
    return "", ""


def build_master_df(out_dir: Path) -> pd.DataFrame:
    jsons = sorted(out_dir.rglob("*_typical_section_extracted.json"))
    if not jsons:
        raise FileNotFoundError(f"No *_typical_section_extracted.json found under: {out_dir.resolve()}")

    latest: Dict[str, tuple[float, Path]] = {}
    for jf in jsons:
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except Exception:
            continue

        extracted_list = data.get("extracted_results", data.get("extracted_Results", None))
        if "bridge_number" not in data or extracted_list is None:
            continue

        b = bridge_id_from(data)
        t = jf.stat().st_mtime
        if b not in latest or t > latest[b][0]:
            latest[b] = (t, jf)

    rows: List[Dict[str, Any]] = []
    for b, (_, jf) in latest.items():
        data = json.loads(jf.read_text(encoding="utf-8"))
        extracted_list = data.get("extracted_results", data.get("extracted_Results", []))

        extracted: Dict[str, Any] = {}
        if isinstance(extracted_list, list):
            for item in extracted_list:
                if not isinstance(item, dict):
                    continue
                if item.get("status") is False:
                    continue
                if any(k in item for k in BASE_FIELDS):
                    extracted = item
                    break

        if not extracted:
            continue

        row = {c: "" for c in FINAL_COLS}
        for f in BASE_FIELDS:
            val, conf = _get_field(extracted, f)
            row[f] = val
            row[f"{f}_CONF"] = conf
        row["Bridge_Number"] = b
        rows.append(row)

    df = pd.DataFrame(rows, columns=FINAL_COLS)
    df = df.drop_duplicates(subset=["Bridge_Number"], keep="first").reset_index(drop=True)
    df = df.drop(columns=[c for c in df.columns if c in DROP_ALWAYS], errors="ignore")
    return df
