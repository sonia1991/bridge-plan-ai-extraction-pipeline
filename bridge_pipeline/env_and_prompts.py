"""bridge_pipeline.env_and_prompts

Loads environment variables and prompt templates.

Main jobs
---------
- Load azure_openai.env (Azure credentials and model deployment name)
- Load three prompt files (diagram detection, extraction rules, few-shot examples)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

from .utils import load_prompt


@dataclass(frozen=True)
class Prompts:
    diagram_system_prompt: str
    content_system_prompt: str
    few_shot_prompt: str


def load_env(repo_root: Path, env_filename: str = "azure_openai.env") -> None:
    env_path = repo_root / env_filename
    if not env_path.exists():
        raise FileNotFoundError(f"{env_filename} not found: {env_path.resolve()}")
    load_dotenv(env_path, override=True)


def load_prompts(repo_root: Path) -> Prompts:
    diagram = load_prompt(repo_root, "system_prompt_typical_section_detection.jinja2")
    content = load_prompt(repo_root, "system_prompt_typical_section_extraction.jinja2")
    fewshot = load_prompt(repo_root, "training_typical_section_examples.jinja2")
    return Prompts(diagram_system_prompt=diagram, content_system_prompt=content, few_shot_prompt=fewshot)
