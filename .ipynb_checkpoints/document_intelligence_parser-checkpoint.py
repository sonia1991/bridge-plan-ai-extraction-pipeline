"""
Author: Sonia Zehsaz
Date: 2026-02-02
Project: Bridge Plan Typical Section Extraction Pipeline

Module: document_intelligence_parser.py

Purpose
-------
This module parses PDF plan sets using Azure Document Intelligence (prebuilt-layout)
and returns per-page text with tables converted into either HTML or Markdown.

Why this matters:
- Typical section extraction benefits from both vision inputs AND the OCR text.
- Tables often contain structured information; we preserve them as HTML/MD blocks
  instead of losing structure as plain text.

Output
------
Returns a list of tuples:
    (page_index, global_offset, page_text_with_tables)

where:
- page_index is 0-based
- global_offset is the running character offset across all returned pages
- page_text_with_tables is the reconstructed page text with table placeholders replaced
"""

from __future__ import annotations

import html
import os
from typing import List, Tuple, Any

import markdownify
from dotenv import load_dotenv
from promptflow.core import tool

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import DocumentAnalysisFeature
from azure.core.credentials import AzureKeyCredential


# --------------------------------------------------
# Environment configuration
# --------------------------------------------------
# Recommended env name for public GitHub repositories:
# - keep the real file gitignored
# - provide an azure_services.env.example file for users
load_dotenv("azure_services.env")


# --------------------------------------------------
# I/O paths
# --------------------------------------------------
PDF_DIR = "input/pdf"


# --------------------------------------------------
# Table conversion helper
# --------------------------------------------------
def convert_di_table_to_markup(table: Any, output_format: str = "html") -> str:
    """
    Convert a Document Intelligence table object into HTML or Markdown.

    Parameters
    ----------
    table : Any
        Azure Document Intelligence table object.
    output_format : str
        "html" or "md"

    Returns
    -------
    str
        Table converted to HTML or markdown text.
    """
    table_html = ["<table>"]

    # Build a row-major representation of cells
    rows = [
        sorted(
            [cell for cell in table.cells if cell.row_index == r],
            key=lambda c: c.column_index,
        )
        for r in range(table.row_count)
    ]

    for row_cells in rows:
        table_html.append("<tr>")
        for cell in row_cells:
            tag = "th" if cell.kind in ("columnHeader", "rowHeader") else "td"

            col_span = cell.column_span if cell.column_span and cell.column_span > 1 else None
            row_span = cell.row_span if cell.row_span and cell.row_span > 1 else None

            span_attrs = ""
            if col_span:
                span_attrs += f' colspan="{col_span}"'
            if row_span:
                span_attrs += f' rowspan="{row_span}"'

            safe_text = html.escape(cell.content or "")
            table_html.append(f"<{tag}{span_attrs}>{safe_text}</{tag}>")
        table_html.append("</tr>")

    table_html.append("</table>")
    table_html_str = "".join(table_html)

    # Optional markdown conversion
    if output_format.lower() == "md":
        return markdownify.markdownify(table_html_str, heading_style="ATX")

    return table_html_str


# --------------------------------------------------
# MAIN TOOL: parse PDF text + tables
# --------------------------------------------------
@tool
def parse_pdf_with_document_intelligence(pdf_filename: str, table_format: str = "html") -> List[Tuple[int, int, str]]:
    """
    Parse a PDF using Azure Document Intelligence (prebuilt-layout) and return page-level text.

    Parameters
    ----------
    pdf_filename : str
        File name located in input/pdf (example: "bridge_123.pdf").
    table_format : str
        "html" or "md" (default: "html").

    Returns
    -------
    List[Tuple[int, int, str]]
        A list of tuples: (page_index, global_offset, page_text)
        where table spans are replaced by table markup.
    """
    endpoint = os.getenv("DOCUMENT_INTELLIGENCE_ENDPOINT")
    key = os.getenv("DOCUMENT_INTELLIGENCE_KEY")

    if not endpoint or not key:
        raise RuntimeError(
            "Missing DOCUMENT_INTELLIGENCE_ENDPOINT or DOCUMENT_INTELLIGENCE_KEY in environment."
        )

    credential = AzureKeyCredential(key)
    client = DocumentIntelligenceClient(endpoint=endpoint, credential=credential)

    pdf_path = os.path.join(PDF_DIR, pdf_filename)
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    # Run analysis (high-resolution OCR is important for plan sheets)
    with open(pdf_path, "rb") as f:
        poller = client.begin_analyze_document(
            "prebuilt-layout",
            body=f,
            features=[DocumentAnalysisFeature.OCR_HIGH_RESOLUTION],
        )

    analysis = poller.result()

    page_map: List[Tuple[int, int, str]] = []
    global_offset = 0

    # Iterate page by page and rebuild content, inserting table markup
    for page_index, page in enumerate(analysis.pages):
        # Find tables belonging to this page (1-based page_number in DI)
        tables_on_page = [
            t for t in (analysis.tables or [])
            if t.bounding_regions
            and t.bounding_regions[0].page_number == page_index + 1
        ]

        # Build a map of character positions that belong to table spans
        page_offset = page.spans[0].offset
        page_length = page.spans[0].length
        table_chars = [-1] * page_length

        for table_id, table in enumerate(tables_on_page):
            for span in table.spans:
                for i in range(span.length):
                    idx = span.offset - page_offset + i
                    if 0 <= idx < page_length:
                        table_chars[idx] = table_id

        # Reconstruct page text: normal characters + table inserts
        page_text_parts: List[str] = []
        inserted_tables = set()

        for idx, table_id in enumerate(table_chars):
            if table_id == -1:
                page_text_parts.append(analysis.content[page_offset + idx])
            else:
                # Insert the table markup only once per table
                if table_id not in inserted_tables:
                    page_text_parts.append(
                        convert_di_table_to_markup(tables_on_page[table_id], table_format)
                    )
                    inserted_tables.add(table_id)

        page_text = "".join(page_text_parts) + " "

        page_map.append((page_index, global_offset, page_text))
        global_offset += len(page_text)

    return page_map
