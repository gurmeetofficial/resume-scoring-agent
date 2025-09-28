# Project Overview

This repository hosts a multi-agent resume matching prototype built with Google's Agent Developer Kit (ADK). The high-level goal is to evaluate a directory of resume PDFs against a single job description PDF and provide ranked matches with concise rationales.

Key components:
- **Orchestrator agent** – conducts the user conversation, gathers inputs, delegates work, and delivers summaries.
- **Resume scoring worker** – calls a TF-IDF based tool to score resumes versus the job description.
- **Summary worker** – transforms structured scoring output into stakeholder-friendly prose.
- **Tools module** – houses deterministic utilities (PDF parsing, scoring, explanation generation) that the workers can invoke.
- **data folder** – contains sample PDFs for a local smoke test without touching production assets.

The repo follows a conventional Python layout using a `src/` directory for importable packages and separates documentation, configuration templates, and tests into dedicated folders.
