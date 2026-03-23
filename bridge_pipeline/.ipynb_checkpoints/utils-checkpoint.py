"""bridge_pipeline.utils

Small helpers used across the Typical Section pipeline.

Main jobs
---------
- Extract Bridge_Number from metadata
- Normalize Document Intelligence output into per-page text list
- Read prompts (jinja2 templates)
- Map extracted field objects into (value, confidence)
- Minor Excel utilities (delete a column by header)
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from jinja2 import Template
from openpyxl import load_workbook


def load_prompt(repo_root: Path, rel_path: str) -> str:
    """Load and render a Jinja2 prompt file located under repo_root."""
    return Template((repo_root / rel_path).read_text(encoding="utf-8")).render()


def delete_col_by_header(xlsx_path: Path, header: str) -> None:
    """Delete a column by its header name (row 1), if it exists."""
    wb = load_workbook(xlsx_path)
    ws = wb.active
    headers = [c.value for c in ws[1]]
    if header in headers:
        ws.delete_cols(headers.index(header) + 1, 1)
    wb.save(xlsx_path)


def bridge_id_from(data: Dict[str, Any]) -> str:
    """Extract numeric bridge id if possible; else return bridge_number as-is."""
    raw = str(data.get("bridge_number", "")).strip()
    m = re.search(r"\b\d{6,}\b", raw)
    return m.group(0) if m else raw


def normalize_page_text(di_output: Any) -> List[str]:
    """Convert DI output into list[str] where index == page_number (0-based)."""
    if isinstance(di_output, list):
        out: List[str] = []
        for item in di_output:
            # expected tuple/list: (page_num, offset, page_text)
            if isinstance(item, (list, tuple)) and len(item) >= 3 and isinstance(item[-1], str):
                out.append(item[-1])
            else:
                out.append(str(item))
        return out
    return [str(di_output)]


def extract_val_conf(v: Any) -> Tuple[str, str]:
    """Handle values like [{'Value':..., 'ConfidenceLevel':...}] or {'Value':..., ...}."""
    if v is None:
        return "", ""
    if isinstance(v, list) and v and isinstance(v[0], dict):
        return str(v[0].get("Value", "")).strip(), str(v[0].get("ConfidenceLevel", "")).strip()
    if isinstance(v, dict):
        return str(v.get("Value", "")).strip(), str(v.get("ConfidenceLevel", "")).strip()
    return str(v).strip(), ""
