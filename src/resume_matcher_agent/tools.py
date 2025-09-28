"""Tools for resume versus job description matching."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import datetime as dt
import json

import fitz  # PyMuPDF
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def _load_pdf_text(pdf_path: Path) -> str:
  """Extracts raw text from a PDF file."""
  with fitz.open(pdf_path) as doc:
    return "\n".join(page.get_text('text') for page in doc).strip()


def score_resumes_against_jd(
    resume_directory: str,
    jd_pdf_path: str,
    top_n: int = 5,
) -> dict[str, Any]:
  """Scores resume PDFs against a job description PDF.

  Args:
    resume_directory: Directory containing candidate resume PDFs.
    jd_pdf_path: Absolute or relative path to the job description PDF.
    top_n: Number of best-matching resumes to surface.

  Returns:
    A dictionary containing the ranked resume scores, explanations,
    and any processing issues.
  """

  resume_dir = Path(resume_directory).expanduser()
  jd_path = Path(jd_pdf_path).expanduser()

  if not resume_dir.is_dir():
    return {
        'error': (
            f'Resume directory "{resume_dir}" was not found or is not a directory.'
        )
    }

  if not jd_path.is_file():
    return {'error': f'Job description PDF "{jd_path}" was not found.'}

  if jd_path.suffix.lower() != '.pdf':
    return {'error': 'Job description file must be a PDF.'}

  resume_paths = sorted(p for p in resume_dir.glob('*.pdf') if p.is_file())
  if not resume_paths:
    return {'error': f'No resume PDFs were found in "{resume_dir}".'}

  try:
    jd_text = _load_pdf_text(jd_path)
  except Exception as exc:  # pylint: disable=broad-except
    return {'error': f'Failed to read job description PDF: {exc}'}

  processed_resumes: list[tuple[Path, str]] = []
  failures: list[dict[str, str]] = []

  for resume_path in resume_paths:
    try:
      resume_text = _load_pdf_text(resume_path)
      if not resume_text:
        failures.append(
            {
                'resume': str(resume_path),
                'reason': 'File contains no extractable text.',
            }
        )
        continue
      processed_resumes.append((resume_path, resume_text))
    except Exception as exc:  # pylint: disable=broad-except
      failures.append(
          {'resume': str(resume_path), 'reason': f'Failed to parse PDF: {exc}'}
      )

  if not processed_resumes:
    return {
        'error': 'None of the resumes contained extractable text.',
        'failed_files': failures,
    }

  documents = [jd_text] + [text for _, text in processed_resumes]

  try:
    vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(documents)
  except ValueError as exc:
    return {'error': f'Unable to vectorize documents: {exc}'}

  jd_vector = matrix[0:1]
  resume_vectors = matrix[1:]
  resume_arrays = resume_vectors.toarray()

  scores = cosine_similarity(resume_vectors, jd_vector).flatten()

  resume_data = list(zip(processed_resumes, resume_arrays, scores))
  ranked = sorted(resume_data, key=lambda item: float(item[2]), reverse=True)

  feature_names = vectorizer.get_feature_names_out()
  jd_array = jd_vector.toarray().reshape(-1)

  def build_explanation(resume_array: np.ndarray, score_value: float) -> str:
    overlap = resume_array * jd_array
    strength_tokens: list[str] = []
    if np.any(overlap):
      top_indices = np.argsort(overlap)[::-1]
      for idx in top_indices:
        if overlap[idx] <= 0:
          break
        token = feature_names[idx].strip()
        if token and token not in strength_tokens:
          strength_tokens.append(token)
        if len(strength_tokens) >= 5:
          break

    jd_priority_indices = np.argsort(jd_array)[::-1]
    missing_tokens: list[str] = []
    for idx in jd_priority_indices:
      if resume_array[idx] > 0:
        continue
      token = feature_names[idx].strip()
      if not token:
        continue
      if token in strength_tokens or token in missing_tokens:
        continue
      missing_tokens.append(token)
      if len(missing_tokens) >= 5:
        break

    if score_value >= 0.7:
      alignment = 'very strong alignment with the job description'
    elif score_value >= 0.45:
      alignment = 'solid alignment with the job description'
    elif score_value >= 0.25:
      alignment = 'partial alignment with the job description'
    elif score_value >= 0.1:
      alignment = 'limited alignment with the job description'
    else:
      alignment = 'minimal alignment with the job description'

    parts = [f'Score {score_value:.3f} indicates {alignment}.']
    if strength_tokens:
      parts.append('Strength keywords: ' + ', '.join(strength_tokens) + '.')
    else:
      parts.append('Strength keywords: none with significant TF-IDF overlap.')
    if missing_tokens:
      parts.append('Missing JD priorities: ' + ', '.join(missing_tokens) + '.')
    else:
      parts.append('Missing JD priorities: resume covers the highest-weight JD terms.')

    return ' '.join(parts)

  top_n = max(1, int(top_n))
  top_entries = []
  for (resume_info, resume_array, score) in ranked[:top_n]:
    resume_path, _ = resume_info
    top_entries.append(
        {
            'resume': str(resume_path),
            'score': round(float(score), 4),
            'explanation': build_explanation(resume_array, float(score)),
        }
    )

  all_entries = []
  for (resume_info, resume_array, score) in ranked:
    resume_path, _ = resume_info
    all_entries.append(
        {
            'resume': str(resume_path),
            'score': round(float(score), 4),
            'explanation': build_explanation(resume_array, float(score)),
        }
    )

  result: dict[str, Any] = {
      'job_description': str(jd_path),
      'top_matches': top_entries,
      'all_scores': all_entries,
  }

  if failures:
    result['failed_files'] = failures

  result['log_path'] = str(RESULTS_LOG_PATH)

  _persist_scores(
      resume_directory=str(resume_dir),
      job_description=str(jd_path),
      scores=all_entries,
      failures=failures,
  )

  return result


RESULTS_LOG_PATH = Path('data') / 'score_history.json'


def _persist_scores(
    *,
    resume_directory: str,
    job_description: str,
    scores: list[dict[str, Any]],
    failures: list[dict[str, str]],
) -> None:
  """Persist the latest scoring run to a JSON log file."""

  entry = {
      'timestamp_utc': dt.datetime.utcnow().isoformat(timespec='seconds') + 'Z',
      'resume_directory': resume_directory,
      'job_description': job_description,
      'scores': scores,
  }
  if failures:
    entry['failures'] = failures

  try:
    RESULTS_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    history: list[dict[str, Any]] = []
    if RESULTS_LOG_PATH.exists():
      with RESULTS_LOG_PATH.open('r', encoding='utf-8') as existing:
        try:
          history = json.load(existing)
        except json.JSONDecodeError:
          history = []
    history.append(entry)
    with RESULTS_LOG_PATH.open('w', encoding='utf-8') as outfile:
      json.dump(history, outfile, indent=2)
  except Exception:  # pylint: disable=broad-except
    # Persistence failures should not break main scoring flow.
    pass
