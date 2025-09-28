# Agent Workflow

1. **User interaction (orchestrator)**
   - Collects `resume_directory`, `jd_pdf_path`, and optional `top_n`.
   - Validates inputs (paths present, numbers valid) and prompts for missing values.
2. **Scoring phase (resume_scoring_worker)**
   - Invokes `score_resumes_against_jd` with the structured payload.
   - Receives JSON that includes ranked matches, per-resume explanations, and any processing failures.
3. **Summary phase (resume_summary_worker)**
   - Consumes the scoring JSON and the user's stated goal.
   - Produces a short narrative summarizing the best matches, relative scores, and next steps.
4. **Response (orchestrator)**
   - Sends the summary to the user.
   - Surfaces errors when tool execution fails and suggests remediation.

This worker pattern keeps tool usage deterministic while the language model agents focus on orchestration and narration.
