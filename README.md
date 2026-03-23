# 🏗️ Bridge Typical Section Content Extraction Pipeline

**Author:** Sonia Zehsaz  
**Last Updated:** February 2026

---

## 🔍 Overview

This repository contains a **custom-built, end-to-end pipeline** for **automated identification, cropping, and semantic extraction of Typical Section information from bridge plan PDFs**.

The pipeline is designed specifically for **bridge and transportation engineering workflows**, combining **document intelligence**, **vision-language models**, and **prompt-orchestrated extraction logic** to convert unstructured plan sheets into **structured, analysis-ready data**.


## ✨ Key Capabilities

- 📄 Convert multi-page bridge plan PDFs into **high‑resolution page images**  
- 🔍 Automatically **detect the primary Typical Section diagram** per bridge  
- ✂️ **Geometry-aware cropping** that preserves dimensions, callouts, and annotations  
- 🧠 Extract **engineering attributes semantically** using vision-enabled LLMs  
- 📊 Produce **clean, machine-readable JSON and Excel outputs**  
- 📌 Enforce **exactly one Typical Section extraction per bridge**, even if multiple pages exist

Each extracted value is returned with a **confidence level** to support QA/QC and downstream decision-making.

---


## 🧱 Pipeline Architecture
![Pipeline Architecture](pipeline_architecturee.JPG)

---

## 📐 Extracted Typical Section Fields

When present, the following attributes are extracted:

- **DK_W** – Total deck width  
- **DK_THK** – Min Deck thickness  
- **OH_L / OH_R** – Left and right overhang length 
- **BM_SPA** – Beam spacing  
- **N_BM** – Number of beams  
- **BM_TYP** – Beam type  
- **SHLD_W_R / SHLD_W_L** – Right and left shoulder width  
- **SDW_W_R / SDW_W_L** – Right and left sidewalk & curb width  
- **LANE_W_R / LANE_W_L** – Right and left lane width
- **N_LANE** – Number of travel lanes  
- **CLR_RDWY_W** – Clear roadway width  
- **RAIL_TYP** – Railing type  
- **RAIL_W** – Railing width (includes 2-in deck edge projection beyond face of barrier)
- **SC_L / SC_R** – Cross slope (left / right)

Each extracted value includes:

```
Value
ConfidenceLevel ∈ {low, medium, high}
```

If a field cannot be identified reliably:

```
Value = "Not Found"
ConfidenceLevel = "low"
```

---

## 📦 Repository Structure 

```
bridge-typical-section-content-extraction/
│
├── bridge_pipeline/                  # Core pipeline package
│   ├── __init__.py
│   ├── build_master_df.py            # Builds unified per-bridge dataframe
│   ├── env_and_prompts.py            # Loads env vars + prompt templates
│   ├── run_extraction.py             # Orchestrates full extraction flow
│   ├── settings.py                   # Centralized paths & config
│   ├── utils.py                      # Shared helpers
│   └── write_excels.py               # Excel writers (with & without confidence)
│
├── input/
│   ├── bridge plan sets/             # Raw full bridge plan PDFs (original source)
│   ├── pdf/                          # Working subset of bridge plan PDFs 
│   ├── images/
│   │   └── <bridge_number>/
│   │       ├── original/             # Full-page images
│   │       └── cropped/              # Cropped Typical Section image
│   └── train/
│       └── typical_section/          # Few-shot training examples
│
├── output/
│   ├── <bridge_number>_typical_section_extracted.json
│   ├── Excel/
│   │   └── typical_section_extraction_table.xlsx
│   └── Excel_With_Confidence_Level/
│       └── typical_section_extraction_table_with_confidence_level.xlsx
│
├── document_intelligence_parser.py   # Azure DI OCR + table parsing
├── pdf_pages_to_images.py            # PDF → high-res images
├── select_and_crop_typical_section.py# Vision-based detection & cropping
├── extract_typical_section_fields.py # Semantic field extraction
│
├── system_prompt_typical_section_detection.jinja2
├── system_prompt_typical_section_extraction.jinja2
├── training_typical_section_examples.jinja2
│
├── Run_This_Code.ipynb               # Primary execution notebook
├── azure_openai.env                  # Local secrets (DO NOT COMMIT)
├── pipeline_architecture.png
└── README.md
```

---

## ⚙️ Environment Setup

### 1️⃣ Create environment file

Create a file named:

```
azure_openai.env
```

Add the following variables:

```env
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_ENDPOINT=https://your-endpoint.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-xx-xx
AZURE_OPENAI_MODEL=your_deployment_name

DOCUMENT_INTELLIGENCE_ENDPOINT=https://your-di-endpoint.cognitiveservices.azure.com/
DOCUMENT_INTELLIGENCE_KEY=your_di_key_here
```

⚠️ **Do NOT commit this file.**  
Commit only `azure_openai.env.example`.

---

## 🚀 How to Run

1. Place bridge plan PDFs in:
   ```
   input/pdf/
   ```
2. Open `bridge_pipeline/settings.py` and update:
   ```python
   REPO_ROOT = Path("/Users/sonia/Desktop/bridge-typical-section-content-extraction")
   ```
3. Open and run:
   ```
   Run_This_Code.ipynb
   ```
4. Outputs are written to:
   ```
   output/
   ├── *.json
   ├── Excel/
   └── Excel_With_Confidence_Level/
   ```

---

## 🎯 Intended Use

- Transportation agencies (DOTs) and public infrastructure owners
- Automated bridge design and plan review workflows
- AI-assisted infrastructure analytics and academic research
- Quality Assurance / Quality Control (QA/QC) for bridge geometry, layout, and structural details
- Search, filtering, and data mining across large collections of bridge plan sets
- Pre-population of standardized forms to streamline structural engineering review and documentation processes

  
---

## 📜 License & Use

This repository is shared publicly for **research and professional demonstration purposes**.

If you reuse, adapt, or extend ideas from this pipeline in academic, professional, or commercial work, **appropriate attribution is requested**.

