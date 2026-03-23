"""
Author: Sonia Zehsaz
Date: 2026-02-02
Project: Bridge Plan Typical Section Extraction Pipeline

Module: pdf_pages_to_images.py

Purpose
-------
This module converts each page of a bridge plan PDF into a high-resolution PNG image.
It organizes outputs into a structured folder hierarchy:

    input/images/<bridge_number>/original/
    input/images/<bridge_number>/cropped/

The 'cropped' folder is created here for downstream steps (diagram selection/cropping),
even though this module only generates the 'original' images.

Notes
-----
- Uses PyMuPDF (fitz) for reliable PDF rendering.
- Designed to be used as a PromptFlow tool.
"""

from __future__ import annotations

from promptflow import tool
from pathlib import Path
from typing import Dict, Any, List
import fitz  # PyMuPDF


# -----------------------------
# Default I/O directories
# -----------------------------
IMAGE_ROOT_DIR = Path("input/images")
PDF_ROOT_DIR = Path("input/pdf")


@tool
def pdf_pages_to_images(pdf_filename: str, bridge_number: str, zoom: float = 2.0) -> Dict[str, Any]:
    """
    Convert all pages in a PDF into PNG images and save them on disk.

    Parameters
    ----------
    pdf_filename : str
        The PDF file name located inside the PDF_ROOT_DIR (e.g., "bridge_123.pdf").
    bridge_number : str
        Bridge identifier used to create a dedicated output folder.
    zoom : float, optional
        Rendering zoom factor. Higher values improve clarity but increase file size.
        Default is 2.0.

    Returns
    -------
    Dict[str, Any]
        A metadata dictionary describing:
        - pdf_filename
        - bridge_number
        - number_of_pages
        - images_metadata (list of per-page results: status, page_number, image_path, etc.)

    Output Structure
    ----------------
    input/images/<bridge_number>/original/<pdf_basename>_page<page_index>.png
    input/images/<bridge_number>/cropped/   (created here for future steps)
    """
    pdf_path = PDF_ROOT_DIR / pdf_filename

    # Open the PDF document
    doc = fitz.open(str(pdf_path))

    # Prepare folders: base, original, cropped
    bridge_dir = IMAGE_ROOT_DIR / bridge_number
    original_dir = bridge_dir / "original"
    cropped_dir = bridge_dir / "cropped"

    original_dir.mkdir(parents=True, exist_ok=True)
    cropped_dir.mkdir(parents=True, exist_ok=True)  # Created for downstream cropping stage

    images_metadata: List[Dict[str, Any]] = []

    # Convert each page
    for page_index in range(len(doc)):
        try:
            page = doc.load_page(page_index)

            # Render the page to a pixel map (PNG)
            matrix = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=matrix)

            # Construct image filename
            pdf_stem = Path(pdf_filename).stem
            image_name = f"{pdf_stem}_page{page_index + 1}.png"
            image_path = original_dir / image_name

            # Save image to disk
            pix.save(str(image_path))

            # Basic metadata
            images_metadata.append(
                {
                    "page_number": page_index,            # 0-based index
                    "page_number_human": page_index + 1,  # 1-based index (for display)
                    "image_path": str(image_path),
                    "width": pix.width,
                    "height": pix.height,
                    "status": True,
                }
            )

        except Exception as exc:
            images_metadata.append(
                {
                    "page_number": page_index,
                    "page_number_human": page_index + 1,
                    "status": False,
                    "error_message": str(exc),
                }
            )

    result: Dict[str, Any] = {
        "pdf_filename": pdf_filename,
        "bridge_number": bridge_number,
        "number_of_pages": len(doc),
        "images_metadata": images_metadata,
        "output_original_dir": str(original_dir),
        "output_cropped_dir": str(cropped_dir),
    }

    return result
