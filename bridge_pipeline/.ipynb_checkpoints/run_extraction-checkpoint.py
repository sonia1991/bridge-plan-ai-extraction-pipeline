"""bridge_pipeline.run_extraction

Runs the per-PDF pipeline and writes one JSON per bridge.

Main jobs
---------
For each PDF in input/pdf:
  1) Render pages -> input/images/<bridge>/original/*.png
  2) Select & crop ONE typical section -> input/images/<bridge>/cropped/<bridge>_typical_section.png
  3) Document Intelligence OCR -> page_text list
  4) Azure OpenAI extraction -> output/<bridge>_typical_section_extracted.json
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .utils import normalize_page_text

# Your module functions (already in your repo)
from pdf_pages_to_images import pdf_pages_to_images
from select_and_crop_typical_section import select_and_crop_typical_section
from document_intelligence_parser import parse_pdf_with_document_intelligence
from extract_typical_section_fields import extract_typical_section_fields


def run_extraction(
    pdf_dir: Path,
    diagram_system_prompt: str,
    content_system_prompt: str,
    few_shot_prompt: str,
    few_shot_dir: str,
    zoom: float = 2.0,
    limit: Optional[int] = None,
) -> None:
    pdfs = sorted(pdf_dir.glob("*.pdf"))
    if not pdfs:
        raise RuntimeError(f"No PDFs found in: {pdf_dir.resolve()}")

    if limit is not None:
        pdfs = pdfs[: int(limit)]

    for pdf_path in pdfs:
        name = pdf_path.name
        bridge = pdf_path.stem
        print(f"🚧 Processing: {name}")

        imgs = pdf_pages_to_images(pdf_filename=name, bridge_number=bridge, zoom=zoom)

        cropped = select_and_crop_typical_section(
            images_meta=imgs,
            system_prompt=diagram_system_prompt,
        )

        di_out = parse_pdf_with_document_intelligence(pdf_filename=name, table_format="md")
        page_text = normalize_page_text(di_out)

        extract_typical_section_fields(
            images_meta=cropped,
            system_prompt=content_system_prompt,
            few_shot_prompt=few_shot_prompt,
            page_text=page_text,
            few_shot_dir=few_shot_dir,
        )

    print("🎉 All PDFs processed.")
