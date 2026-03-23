"""bridge_pipeline.write_excels

Writes the two Excel outputs and styles the confidence workbook.

Main jobs
---------
- Write: output/Excel_With_Confidence_Level/...with_confidence_level.xlsx
- Write: output/Excel/...results_only.xlsx  (drops *_CONF columns)
- Enforce removing Page_Number/page_number columns (if present)
- Apply simple formatting:
    * Gray header
    * Blue fill for *_CONF columns
    * Freeze header row
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment

from .utils import delete_col_by_header
from .settings import DROP_ALWAYS


def write_excels(df: pd.DataFrame, conf_xlsx: Path, clean_xlsx: Path) -> None:
    conf_xlsx.parent.mkdir(parents=True, exist_ok=True)
    clean_xlsx.parent.mkdir(parents=True, exist_ok=True)

    for fp in (conf_xlsx, clean_xlsx):
        if fp.exists():
            try:
                fp.unlink()
            except Exception:
                pass

    df.to_excel(conf_xlsx, index=False)

    df_clean = df[[c for c in df.columns if not (isinstance(c, str) and c.endswith("_CONF"))]].copy()
    df_clean = df_clean.drop(columns=[c for c in df_clean.columns if c in DROP_ALWAYS], errors="ignore")
    df_clean.to_excel(clean_xlsx, index=False)

    for p in (conf_xlsx, clean_xlsx):
        delete_col_by_header(p, "Page_Number")
        delete_col_by_header(p, "page_number")

    wb = load_workbook(conf_xlsx)
    ws = wb.active

    HEADER_FILL = PatternFill("solid", fgColor="F5F5F5")
    CONF_FILL   = PatternFill("solid", fgColor="EAF1FB")
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    bold = Font(bold=True)

    headers = [c.value for c in ws[1]]
    conf_cols = [i + 1 for i, h in enumerate(headers) if isinstance(h, str) and h.endswith("_CONF")]

    for col in range(1, ws.max_column + 1):
        c = ws.cell(1, col)
        c.fill = HEADER_FILL
        c.font = bold
        c.alignment = center

    for col in conf_cols:
        ws.cell(1, col).fill = CONF_FILL
        for r in range(2, ws.max_row + 1):
            ws.cell(r, col).fill = CONF_FILL
            ws.cell(r, col).alignment = center

    for i, h in enumerate(headers, start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = 14 if (isinstance(h, str) and h.endswith("_CONF")) else 20

    ws.freeze_panes = "A2"
    wb.save(conf_xlsx)

    print("✅ With confidence:", conf_xlsx.resolve())
    print("✅ Results only:", clean_xlsx.resolve())
