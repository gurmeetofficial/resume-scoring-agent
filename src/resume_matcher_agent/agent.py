"""Multi-agent orchestration for resume matching."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from google.adk.agents.llm_agent import Agent
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.function_tool import FunctionTool

from .tools import score_resumes_against_jd


class ResumeScoringRequest(BaseModel):
  """Inputs required to run resume scoring."""

  resume_directory: str
  jd_pdf_path: str
  top_n: int = 5


class ResumeSummaryRequest(BaseModel):
  """Payload for turning scoring output into a user-facing summary."""

  scoring_result: dict[str, Any]
  user_intent: str = ""


resume_scoring_tool = FunctionTool(score_resumes_against_jd)

resume_scoring_agent = Agent(
    model='gemini-2.5-flash',
    name='resume_scoring_worker',
    description=(
        'Runs TF-IDF similarity scoring between resume PDFs and a job description.'
    ),
    instruction=(
        'You receive structured inputs with `resume_directory`, `jd_pdf_path`, '
        'and optional `top_n`. Call `score_resumes_against_jd` with those values. '
        'Return only the JSON result from the tool without any extra commentary.'
    ),
    tools=[resume_scoring_tool],
    input_schema=ResumeScoringRequest,
)

result_summarizer_agent = Agent(
    model='gemini-2.5-flash',
    name='resume_summary_worker',
    description='Summarizes resume matching results for stakeholders.',
    instruction=(
        'You will be given structured JSON results from the resume scoring agent '
        'along with the original user intent. Always respond using this format:\n'
        'Summary:\n- <2-3 bullet overview of the findings>\n\n'
        'Key matches:\n- <resume file> — score <score> — <one sentence rationale per match>\n'
        '(include every top match on its own bullet)\n\n'
        'Next steps:\n- <action item 1>\n- <action item 2>\n'
        'Provide at least two concrete, actionable next steps. If errors occurred, '
        'add a bullet explaining remediation.'
    ),
    input_schema=ResumeSummaryRequest,
)

orchestrator_agent = Agent(
    model='gemini-2.5-flash',
    name='resume_matcher_orchestrator',
    description='Coordinates specialized agents to analyze resumes against a job description.',
    instruction=(
        'Lead the conversation with the user. Collect the resume directory path, '
        'job description PDF path, desired number of matches, and what the user '
        'needs the results for. When the inputs are ready, call '
        '`resume_scoring_worker` with the structured parameters and wait for the '
        'JSON result. Immediately afterward, call `resume_summary_worker` with '
        'the scoring JSON and captured user intent. Do not respond to the user '
        'until the summary worker completes. Present the final answer by '
        'paraphrasing the summary worker output, preserving the Summary/Key '
        'matches/Next steps sections. Always include the Next steps section and '
        'highlight remediation guidance if errors occurred.'
    ),
    tools=[
        AgentTool(resume_scoring_agent),
        AgentTool(result_summarizer_agent),
    ],
)

root_agent = orchestrator_agent
