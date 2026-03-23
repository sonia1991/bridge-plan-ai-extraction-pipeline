"""Main entrypoint: run the whole Typical Section pipeline.

Run:
    python main.py

Main jobs
---------
1) Load Azure env + prompts
2) Process PDFs -> JSONs
3) Build one-row-per-bridge DataFrame
4) Write the two Excel outputs
"""

from __future__ import annotations

import os

from bridge_pipeline.settings import REPO_ROOT, PDF_DIR, OUT_DIR, CONF_XLSX, CLEAN_XLSX
from bridge_pipeline.env_and_prompts import load_env, load_prompts
from bridge_pipeline.run_extraction import run_extraction
from bridge_pipeline.build_master_df import build_master_df
from bridge_pipeline.write_excels import write_excels


def main() -> None:
    os.chdir(REPO_ROOT)

    load_env(REPO_ROOT, "azure_openai.env")
    prompts = load_prompts(REPO_ROOT)

    run_extraction(
        pdf_dir=PDF_DIR,
        diagram_system_prompt=prompts.diagram_system_prompt,
        content_system_prompt=prompts.content_system_prompt,
        few_shot_prompt=prompts.few_shot_prompt,
        few_shot_dir="input/train/typical_section",
        zoom=2.0,
    )

    df = build_master_df(OUT_DIR)
    print("📊 Rows:", len(df))

    write_excels(df, CONF_XLSX, CLEAN_XLSX)
    print("🏁 PIPELINE COMPLETE")


if __name__ == "__main__":
    main()
