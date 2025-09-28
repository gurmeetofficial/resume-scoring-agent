from pathlib import Path

from src.resume_matcher_agent.tools import score_resumes_against_jd


def test_missing_resume_directory(tmp_path):
  jd_file = tmp_path / 'jd.pdf'
  jd_file.write_bytes(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF')
  result = score_resumes_against_jd('non-existent-dir', str(jd_file))
  assert 'error' in result
  assert 'Resume directory' in result['error']


def test_missing_job_description(tmp_path):
  resumes_dir = tmp_path / 'resumes'
  resumes_dir.mkdir()
  result = score_resumes_against_jd(str(resumes_dir), str(tmp_path / 'jd.pdf'))
  assert 'error' in result
  assert 'Job description' in result['error']
