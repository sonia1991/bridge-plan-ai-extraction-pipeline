"""
Author: Sonia Zehsaz
Date: 2026-02-02
Project: Bridge Plan Typical Section Extraction Pipeline

Module: select_and_crop_typical_section.py

Purpose
-------
This module identifies and crops the PRIMARY Typical Section diagram
from rendered bridge plan images using a vision-enabled Azure OpenAI model.

Key enforced rules (by design):
- Exactly ONE cropped image is produced per bridge plan.
- If two pages exist, ONLY page 2 is analyzed.
- If one page exists, page 1 is analyzed.
- Any previous cropped outputs are removed.

This module is intended to be used after PDF-to-image conversion and
before semantic content extraction.
"""

from __future__ import annotations

from promptflow.core import tool  # ✅ no deprecation warning
from pathlib import Path
from typing import Dict, Any
import os
import glob
import base64

import cv2
from pydantic import BaseModel
from dotenv import load_dotenv
from openai import AzureOpenAI


# --------------------------------------------------
# Environment configuration
# --------------------------------------------------
load_dotenv("azure_openai.env")


# --------------------------------------------------
# Model response schema (vision bounding box)
# --------------------------------------------------
class TypicalSectionBoundingBox(BaseModel):
    Selected_Page_Index: int
    Image_Width: int
    Image_Height: int
    x1: int
    y1: int
    x2: int
    y2: int


# --------------------------------------------------
# Utility: encode image as data URL
# --------------------------------------------------
def image_to_data_url(image_bytes: bytes, mime_type: str = "image/png") -> str:
    encoded = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


# --------------------------------------------------
# Utility: crop image with padding safeguards
# --------------------------------------------------
def crop_typical_section(
    input_image_path: str,
    output_image_path: str,
    bbox: Dict[str, Any],
) -> Dict[str, Any]:
    try:
        image = cv2.imread(input_image_path)
        if image is None:
            return {"status": False, "error_message": f"Unable to read input image: {input_image_path}"}

        img_h, img_w = image.shape[:2]

        # Scale model-space coordinates to pixel-space
        scale_x = img_w / max(1, bbox["Image_Width"])
        scale_y = img_h / max(1, bbox["Image_Height"])

        x1 = int(round(scale_x * bbox["x1"]))
        x2 = int(round(scale_x * bbox["x2"]))
        y1 = int(round(scale_y * bbox["y1"]))
        y2 = int(round(scale_y * bbox["y2"]))

        x1, x2 = sorted([x1, x2])
        y1, y2 = sorted([y1, y2])

        box_w = max(1, x2 - x1)
        box_h = max(1, y2 - y1)

        # Padding tuned for bridge typical sections
        pad_left = max(40, int(0.03 * box_w))
        pad_right = max(40, int(0.03 * box_w))
        pad_top = max(220, int(0.35 * box_h))
        pad_bottom = max(150, int(0.18 * box_h))

        # Extra top padding for long horizontal sections
        if box_h > 0 and (box_w / box_h) > 4.5:
            pad_top = max(pad_top, int(0.12 * img_h))

        # Clamp padded box
        x1 = max(0, x1 - pad_left)
        y1 = max(0, y1 - pad_top)
        x2 = min(img_w - 1, x2 + pad_right)
        y2 = min(img_h - 1, y2 + pad_bottom)

        if x2 <= x1 or y2 <= y1:
            return {"status": False, "error_message": "Invalid crop bounds after padding."}

        cropped = image[y1:y2, x1:x2]

        Path(output_image_path).parent.mkdir(parents=True, exist_ok=True)
        ok = cv2.imwrite(output_image_path, cropped)
        if not ok:
            return {"status": False, "error_message": f"Failed to write cropped image: {output_image_path}"}

        return {
            "status": True,
            "cropped_image_path": output_image_path,
            "final_box_px": [x1, y1, x2, y2],
            "original_image_size_px": [img_w, img_h],
        }

    except Exception as exc:
        return {"status": False, "error_message": str(exc)}


# --------------------------------------------------
# MAIN TOOL
# --------------------------------------------------
@tool
def select_and_crop_typical_section(
    images_meta: Dict[str, Any],
    system_prompt: str,
) -> Dict[str, Any]:
    """
    Identify and crop the primary Typical Section diagram.

    Behavior:
    - If 2+ valid pages exist → analyze ONLY page 2.
    - If 1 valid page exists → analyze page 1.
    - Output contains EXACTLY one cropped image per plan (cleanup enforced).
    """

    client = AzureOpenAI(
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    )
    deployment_name = os.getenv("AZURE_OPENAI_MODEL")

    # ✅ robust key reading (your PDF->images tool uses pdf_filename)
    file_name = images_meta.get("pdf_filename") or images_meta.get("fileName") or ""
    bridge_number = images_meta.get("bridge_number", "")
    images = images_meta.get("images_metadata", [])

    result = {
        "fileName": file_name,
        "bridge_number": bridge_number,
        "images_metadata_original": images,
        "images_metadata_cropped": [],
    }

    if not images:
        return result

    valid_pages = sorted(
        [p for p in images if p.get("status") and p.get("image_path")],
        key=lambda x: x["page_number"],
    )
    if not valid_pages:
        return result

    # ✅ enforced rule: if >=2 pages, pick page 2 (index 1)
    selected_page = valid_pages[1] if len(valid_pages) >= 2 else valid_pages[0]
    selected_page_index = 2 if len(valid_pages) >= 2 else 1

    input_image = selected_page["image_path"]

    cropped_dir = Path(f"input/images/{bridge_number}/cropped")
    cropped_dir.mkdir(parents=True, exist_ok=True)

    # ✅ hard cleanup: keep cropped folder with ONLY ONE final PNG
    for old_file in glob.glob(str(cropped_dir / "*.png")):
        try:
            os.remove(old_file)
        except Exception:
            pass

    # ✅ correct output name: always bridge_number
    output_image = cropped_dir / f"{bridge_number}_typical_section.png"

    task_prompt = "Identify the PRIMARY typical section and return its bounding box."

    try:
        with open(input_image, "rb") as f:
            image_url = image_to_data_url(f.read())

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": [
                {"type": "text", "text": task_prompt},
                {"type": "image_url", "image_url": {"url": image_url}},
            ]},
        ]

        completion = client.beta.chat.completions.parse(
            model=deployment_name,
            messages=messages,
            response_format=TypicalSectionBoundingBox,
        )

        parsed = completion.choices[0].message.parsed
        bbox = parsed.model_dump() if hasattr(parsed, "model_dump") else parsed.dict()
        bbox["Selected_Page_Index"] = selected_page_index

        crop_result = crop_typical_section(
            input_image_path=input_image,
            output_image_path=str(output_image),
            bbox=bbox,
        )

        result["images_metadata_cropped"] = [{
            "page_number": selected_page["page_number"],
            "Selected_Page_Index": selected_page_index,
            "image_path": str(output_image) if crop_result["status"] else None,
            "status": crop_result["status"],
            "error_message": crop_result.get("error_message"),
            "final_box_px": crop_result.get("final_box_px"),
        }]

        return result

    except Exception as exc:
        result["images_metadata_cropped"] = [{
            "page_number": selected_page["page_number"],
            "Selected_Page_Index": selected_page_index,
            "status": False,
            "error_message": str(exc),
        }]
        return result
