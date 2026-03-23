"""
bridge_pipeline.settings

Central configuration for paths and field/alias definitions.

Responsibilities
----------------
- Define repository paths
- Define canonical extraction fields
- Define alias mappings for normalization
- Define columns excluded from final Excel outputs
"""

from __future__ import annotations
from pathlib import Path

# =========================================================
# Repository Paths
# =========================================================

REPO_ROOT = Path("/Users/sonia/Desktop/bridge-typical-section-content-extraction")

PDF_DIR = REPO_ROOT / "input/pdf"
OUT_DIR = REPO_ROOT / "output"

CONF_XLSX = (
    OUT_DIR
    / "Excel_With_Confidence_Level"
    / "typical_section_extraction_table_with_confidence_level.xlsx"
)

CLEAN_XLSX = (
    OUT_DIR
    / "Excel"
    / "typical_section_extraction_table.xlsx"
)

# =========================================================
# Canonical Extraction Fields (DO NOT RENAME)
# =========================================================

BASE_FIELDS = [
    "DK_W",
    "CLR_RDWY_W",
    "DK_THK",
    "OH_L",
    "OH_R",
    "BM_SPA",
    "N_BM",
    "BM_TYP",
    "SHLD_W_L",
    "SHLD_W_R",
    "SWD_W_L",
    "SWD_W_R",
    "LANE_W_L",
    "LANE_W_R",
    "N_LANE",
    "RAIL_TYP",
    "RAIL_W",
    "SC_L",
    "SC_R",
]

# =========================================================
# Alias Mapping (Normalization Layer)
# =========================================================

ALIASES = {
    "DK_W": ["DK_W", "Deck_Width", "DeckWidth", "OUT_TO_OUT"],
    "CLR_RDWY_W": ["CLR_RDWY_W", "Clear_Roadway", "CLEAR_ROADWAY"],
    "DK_THK": ["DK_THK", "Deck_Thickness", "SLAB_THICKNESS", "DECK_THK"],
    "OH_L": ["OH_L", "Overhang_Left", "Left_Overhang"],
    "OH_R": ["OH_R", "Overhang_Right", "Right_Overhang"],
    "BM_SPA": ["BM_SPA", "Beam_Spacing", "Girder_Spacing", "GIRD_SPACE"],
    "N_BM": ["N_BM", "Number_of_Beams", "Beam_Count", "NUM_BEAMS"],
    "BM_TYP": ["BM_TYP", "Beam_Type", "Girder_Type", "BEAM_TYPE"],

    "SHLD_W_L": ["SHLD_W_L", "Shoulder_Width_Left", "Left_ShoulderWidth"],
    "SHLD_W_R": ["SHLD_W_R", "Shoulder_Width_Right", "Right_ShoulderWidth"],

    "SWD_W_L": ["SWD_W_L", "Sidewalk_Width_Left", "Left_SidewalkWidth"],
    "SWD_W_R": ["SWD_W_R", "Sidewalk_Width_Right", "Right_SidewalkWidth"],

    "LANE_W_L": ["LANE_W_L", "Lane_Width_Left", "Left_LaneWidth"],
    "LANE_W_R": ["LANE_W_R", "Lane_Width_Right", "Right_LaneWidth"],
    "N_LANE": ["N_LANE", "Number_of_Lanes", "Lane_Count", "NUM_LANES"],

    "RAIL_TYP": ["RAIL_TYP", "Railing_Type", "Barrier_Type"],
    "RAIL_W": ["RAIL_W", "Railing_Width", "Barrier_Width"],

    "SC_L": ["SC_L", "Cross_Slope_Left", "Left_Cross_Slope"],
    "SC_R": ["SC_R", "Cross_Slope_Right", "Right_Cross_Slope"],
}

# =========================================================
# Columns Always Removed
# =========================================================

DROP_ALWAYS = {
    "Page_Number",
    "page_number",
    "source_json",
    "Source_PDF",
    "Status",
}

# =========================================================
# Final Excel Column Order
# =========================================================

FINAL_COLS = (
    sum(([f, f"{f}_CONF"] for f in BASE_FIELDS), [])
    + ["Bridge_Number"]
)
