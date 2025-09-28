# Agentic Resume Matcher

Agentic Resume Matcher is a multi-agent workflow built on Google's Agent Developer Kit (ADK). It scores candidate resumes against a job description using TF-IDF cosine similarity and produces plain-language summaries explaining the results.

## Prerequisites
- Python 3.10+
- `google-adk` CLI (`pip install google-adk`) for running the orchestrated agents
- (Optional) A virtual environment such as `venv`
- Google AI Studio API key with access to Gemini models (stored in `.env`)

## Setup
1. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```
   *(You can reuse the existing `myenv` environment if you prefer.)*
2. Install project dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Install the ADK tooling if you have not already:
   ```bash
   pip install google-adk
   ```
4. Configure credentials by copying the template:
   ```bash
   cp config/.env.example src/resume_matcher_agent/.env
   ```
   Update `src/resume_matcher_agent/.env` with your Google AI Studio API key. Leave `GOOGLE_GENAI_USE_VERTEXAI=0` unless you are targeting Vertex AI.

## Running the experience
The quickest way to explore the workflow is through the ADK web UI:
```bash
adk web src
```
The server defaults to `http://127.0.0.1:8000`. Supply `--host` / `--port` to customize the binding. A convenience script is also available:
```bash
./scripts/run_web.sh
```

Once the UI loads:
- Provide the resume directory, job description PDF path, number of matches, and desired outcome.
- The orchestrator agent will take over; no manual tool calls are required.

## How the agents collaborate
1. **Orchestrator** (`resume_matcher_orchestrator` in `src/resume_matcher_agent/agent.py`) steers the dialog. It gathers user intent and the file paths required for scoring, then delegates work.
2. **Scoring worker** (`resume_scoring_worker`) is a deterministic `FunctionTool` wrapper around `score_resumes_against_jd` in `src/resume_matcher_agent/tools.py`. It parses PDFs with PyMuPDF, vectorizes text via TF-IDF (unigrams + bigrams, English stop-words), and computes cosine similarity scores for every resume.
3. **Summary worker** (`resume_summary_worker`) converts the raw scoring JSON into a stakeholder-friendly report with sections for overall findings, key matches, and actionable next steps.
4. Results flow back to the orchestrator, which paraphrases the summary agent output for the end user while preserving structure.

## Scoring logic & explanations
- Each scoring run persists to `data/score_history.json`, including the timestamp, inputs, scores, and explanations.
- Explanations combine three criteria so users understand the score:
  - **Alignment tier** derived from the cosine similarity (very strong → minimal alignment).
  - **Strength keywords** representing the highest overlapping TF-IDF tokens between the resume and job description.
  - **Missing JD priorities** highlighting the most heavily weighted job description terms that did not appear in the resume. When no high-weight terms are missing, the explanation states that the resume covers the JD priorities.
- Failures such as unreadable PDFs are captured under a `failed_files` field and surfaced back through the agents.

## Customizing
- Adjust agent instructions or swap models in `src/resume_matcher_agent/agent.py` to change perspectives or add additional worker agents.
- Enhance `score_resumes_against_jd` in `src/resume_matcher_agent/tools.py` to incorporate alternative similarity metrics or preprocessing steps.
- Populate `data/resumes/` and `data/jd/` with your own PDFs to experiment locally.

## Project layout

```
.
├── config/              # Configuration templates (env, etc.)
├── docs/                # Architecture notes and agent design references
├── scripts/             # Helper scripts (e.g. run_web.sh)
├── data/                # Sample PDFs and persisted score history
├── src/
│   └── resume_matcher_agent/
│       ├── agent.py     # Orchestrator + worker agent definitions
│       └── tools.py     # PDF parsing, TF-IDF scoring, persistence
├── tests/               # Pytest-based unit tests
├── README.md
├── pyproject.toml
├── requirements.txt
└── .gitignore
```

## Next steps
- Run a scoring session through the UI and inspect `data/score_history.json` for the detailed rationale.
- Extend the workflow with additional evaluation criteria (e.g., skills taxonomy, experience weighting) via new tools or agents.
- Add automated tests under `tests/` to lock down changes as you evolve the scoring logic.
