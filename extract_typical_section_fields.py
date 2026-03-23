"""
Author: Sonia Zehsaz
Date: 2026-02-02
Project: Bridge Plan Typical Section Extraction Pipeline

Module: extract_typical_section_fields.py
"""

from __future__ import annotations

from promptflow.core import tool
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from pathlib import Path
import os
import base64
import json

from openai import AzureOpenAI

# --------------------------------------------------
# ENV
# --------------------------------------------------
load_dotenv("azure_openai.env")
OUTPUT_DIR = Path("output")


# --------------------------------------------------
# SCHEMAS
# --------------------------------------------------
class FieldValue(BaseModel):
    Value: str
    ConfidenceLevel: str


class TypicalSectionExtraction(BaseModel):
    DK_W: List[FieldValue]
    DK_THK: List[FieldValue]
    OH_L: List[FieldValue]
    OH_R: List[FieldValue]
    BM_SPA: List[FieldValue]
    N_BM: List[FieldValue]
    BM_TYP: List[FieldValue]
    SHLD_W_L: List[FieldValue]
    SHLD_W_R: List[FieldValue]
    LANE_W_L: List[FieldValue]
    LANE_W_R: List[FieldValue]
    N_LANE: List[FieldValue]
    SWD_W_L: List[FieldValue]
    SWD_W_R: List[FieldValue]
    CLR_RDWY_W: List[FieldValue]
    RAIL_TYP: List[FieldValue]
    RAIL_W: List[FieldValue]
    SC_L: List[FieldValue]
    SC_R: List[FieldValue]


# --------------------------------------------------
# HELPERS
# --------------------------------------------------
def image_to_data_url(b: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(b).decode("utf-8")


def _require_env(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return v


def get_client() -> AzureOpenAI:
    return AzureOpenAI(
        api_key=_require_env("AZURE_OPENAI_API_KEY"),
        api_version=_require_env("AZURE_OPENAI_API_VERSION"),
        azure_endpoint=_require_env("AZURE_OPENAI_ENDPOINT"),
    )


def task_prompt() -> str:
    return """
Extract Typical Section values ONLY from the cropped diagram.

Return Value + ConfidenceLevel for ALL fields.
If a field is not found:
  Value="Not Found"
  ConfidenceLevel="low"
""".strip()


def _safe_read_bytes(p: Path) -> Optional[bytes]:
    try:
        return p.read_bytes()
    except Exception:
        return None


# --------------------------------------------------
@tool
def extract_typical_section_fields(
    images_meta: Dict[str, Any],
    system_prompt: str,
    few_shot_prompt: str,
    page_text: List[str],
    few_shot_dir: str = "input/train/typical_section",
) -> Dict[str, Any]:
    """
    Extracts structured Typical Section fields from cropped images using Azure OpenAI (vision + structured parsing).

    Inputs
    ------
    images_meta: dict containing bridge_number, images_metadata_cropped, images_metadata_original, etc.
    system_prompt: system instruction for the model
    few_shot_prompt: text prompt describing few-shot examples (images auto-loaded)
    page_text: list of OCR text strings indexed by page number
    few_shot_dir: directory with few-shot example images

    Returns
    -------
    images_meta with "extracted_results" list appended, and saves a JSON file under output/.
    """
    client = get_client()
    model = _require_env("AZURE_OPENAI_MODEL")

    bridge = images_meta.get("bridge_number", "") or images_meta.get("Bridge_Number", "")
    cropped = images_meta.get("images_metadata_cropped", []) or []
    originals = images_meta.get("images_metadata_original", []) or []

    if not cropped:
        images_meta["extracted_results"] = []
        return images_meta

    # Map page_number -> original image_path (be permissive: keep if path exists)
    page_to_original: Dict[int, str] = {}
    for i in originals:
        try:
            p = int(i.get("page_number"))
        except Exception:
            continue
        ipath = i.get("image_path")
        if ipath:
            page_to_original[p] = ipath

    # FEW SHOTS (AUTO-DISCOVER)
    fs_dir = Path(few_shot_dir)
    few_shots = sorted(
        list(fs_dir.glob("*.png")) +
        list(fs_dir.glob("*.jpg")) +
        list(fs_dir.glob("*.jpeg"))
    )[:3]

    results: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for c in cropped:
        try:
            pnum = int(c.get("page_number"))
            crop_path = Path(c.get("image_path", ""))

            orig_path_str = page_to_original.get(pnum)
            orig_path = Path(orig_path_str) if orig_path_str else None

            crop_bytes = _safe_read_bytes(crop_path)
            if not crop_bytes:
                raise FileNotFoundError(f"Cannot read cropped image: {crop_path}")

            crop_url = image_to_data_url(crop_bytes)

            orig_url = None
            if orig_path:
                orig_bytes = _safe_read_bytes(orig_path)
                if orig_bytes:
                    orig_url = image_to_data_url(orig_bytes)

            messages = [{"role": "system", "content": system_prompt}]

            # Few-shot examples (images)
            if few_shots:
                fs_urls = []
                for p in few_shots:
                    b = _safe_read_bytes(p)
                    if b:
                        fs_urls.append(image_to_data_url(b))
                if fs_urls:
                    messages.append({
                        "role": "user",
                        "content": [{"type": "text", "text": few_shot_prompt}] +
                                   [{"type": "image_url", "image_url": {"url": u}} for u in fs_urls]
                    })

            # Task content: cropped image (required), original image (optional), OCR text (optional)
            user_content = [
                {"type": "text", "text": task_prompt()},
                {"type": "image_url", "image_url": {"url": crop_url}},
            ]

            if orig_url:
                user_content.append({"type": "image_url", "image_url": {"url": orig_url}})

            user_content.append({
                "type": "text",
                "text": page_text[pnum] if (isinstance(page_text, list) and pnum < len(page_text)) else ""
            })

            messages.append({"role": "user", "content": user_content})

            completion = client.beta.chat.completions.parse(
                model=model,
                messages=messages,
                response_format=TypicalSectionExtraction,
            )

            parsed = completion.choices[0].message.parsed
            results.append(parsed.model_dump())

        except Exception as e:
            errors.append({
                "page_number": c.get("page_number"),
                "crop_image_path": c.get("image_path"),
                "error": str(e),
            })

    images_meta["extracted_results"] = results
    if errors:
        images_meta["extraction_errors"] = errors

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_name = f"{bridge}_typical_section_extracted.json" if bridge else "typical_section_extracted.json"
    with open(OUTPUT_DIR / out_name, "w", encoding="utf-8") as f:
        json.dump(images_meta, f, indent=2, ensure_ascii=False)

    return images_meta
