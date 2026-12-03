# Repository Guidelines

## Project Overview

ACE is a Python framework for evolving agent playbooks through generation, reflection, and curation. The project requires Python 3.10 or newer and uses `uv` for dependency management.

## Repository Structure

- `ace/ace.py` orchestrates the framework; agent implementations live in `ace/core/` and their prompt templates in `ace/prompts/`.
- `eval/finance/`, `eval/mind2web/`, and `eval/mind2web2/` contain task-specific data processing and evaluation entry points.
- `ace-appworld/` contains the AppWorld integration. Check its local guidance and repository state before changing it.
- `utils.py`, `llm.py`, `logger.py`, and `playbook_utils.py` provide shared support code.
- `EXTENDING_ACE.md` is the guide for adding datasets and task integrations; consult it before extending evaluation tasks.

## Development

- Install or synchronize dependencies with `uv sync`; run Python commands in the project environment with `uv run`.
- Keep changes focused and follow the existing module boundaries and coding style. Preserve public APIs and evaluation data formats unless the task requires a change.
- Keep credentials in local environment configuration. Never add API keys, `.env` contents, generated evaluation outputs, or private datasets to source control.
- Evaluation scripts may call external model APIs, require credentials and local data, incur usage costs, and write result files. Do not launch a full evaluation unless it is needed for the task; prefer a small, targeted check.

## Validation

- The project does not currently declare a test or lint command in `pyproject.toml`. Do not assume one is configured.
- For a syntax check of the main source and evaluation code, run `uv run python -m compileall ace eval`.
- When changing evaluation behavior, validate with the smallest relevant fixture or sample available; report clearly if a full run was not performed.