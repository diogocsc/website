"""
cv_parser.py
Extracts text from a .docx or .pdf file, sends it to a Cursor SDK agent,
and returns a structured JSON object representing the CV.
"""

import asyncio
import json
import logging
import os
import re

from cursor_sdk import AgentOptions, CursorAgentError, LocalAgentOptions
from cursor_sdk.asyncio import AsyncAgent, AsyncClient

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── JSON schema prompt ────────────────────────────────────────────────────────

PROMPT_TEMPLATE = """You are a CV parser. Do not read, write, or modify any files. Do not use tools.
Given the raw text of a CV/resume below, extract ALL information and return it as a single valid JSON object.

RULES:
- Return ONLY the raw JSON object — no markdown, no code fences, no explanation
- If a field is absent in the CV use null or []

Required schema:
{{
  "name": "string",
  "title": "string",
  "location": "string",
  "email": "string",
  "phone": "string",
  "website": "string",
  "summary": "string",
  "competencies": {{
    "<group label>": ["skill1", "skill2"]
  }},
  "experience": [
    {{
      "company": "string",
      "role": "string",
      "period": "string",
      "bullets": ["string"]
    }}
  ],
  "projects": [
    {{
      "name": "string",
      "url": "string",
      "role": "string",
      "tools": "string",
      "description": "string",
      "bullets": ["string"],
      "stack": ["string"]
    }}
  ],
  "education": [
    {{
      "degree": "string",
      "institution": "string",
      "period": "string"
    }}
  ],
  "certifications": ["string"],
  "languages": ["string"],
  "active_projects": ["string"],
  "volunteer": "string"
}}

CV text:
{cv_text}

JSON:"""


# ── Helpers ───────────────────────────────────────────────────────────────────

def _cursor_credentials():
    api_key = os.environ.get('CURSOR_API_KEY', '').strip()
    model = os.environ.get('CURSOR_MODEL', 'composer-2.5').strip() or 'composer-2.5'
    if not api_key:
        raise RuntimeError(
            'CURSOR_API_KEY is not configured. '
            'Set it in .env (Cursor Dashboard → Integrations / API Keys).'
        )
    return api_key, model


async def _ask_async(prompt: str) -> str:
    """
    Async Cursor SDK path — required on native Windows.
    The sync Agent.prompt() bridge discovery uses selectors.select() on pipes,
    which raises WinError 10038 on Windows.
    """
    api_key, model = _cursor_credentials()
    try:
        async with await AsyncClient.launch_bridge(workspace=BASE_DIR) as client:
            result = await AsyncAgent.prompt(
                prompt,
                AgentOptions(
                    api_key=api_key,
                    model=model,
                    local=LocalAgentOptions(cwd=BASE_DIR),
                ),
                client=client,
            )
    except CursorAgentError as exc:
        raise RuntimeError(
            f'Cursor SDK failed to start: {exc.message} '
            f'(retryable={exc.is_retryable})'
        ) from exc

    if result.status == 'error':
        raise RuntimeError(f'Cursor SDK run failed (id={result.id}).')
    if result.status == 'cancelled':
        raise RuntimeError('Cursor SDK run was cancelled.')

    text = (result.result or '').strip()
    if not text:
        raise RuntimeError('Cursor SDK returned an empty response.')
    return text


def _ask(prompt: str) -> str:
    """Run a one-shot Cursor SDK agent prompt and return the assistant text."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_ask_async(prompt))

    # Flask is sync, but if somehow called from an async context, isolate the loop.
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(lambda: asyncio.run(_ask_async(prompt))).result()


def _parse_json_response(raw: str) -> dict:
    clean = raw.strip()
    # Prefer fenced JSON if present
    fenced = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', clean)
    if fenced:
        clean = fenced.group(1).strip()
    else:
        clean = re.sub(r'^```(?:json)?\s*', '', clean)
        clean = re.sub(r'\s*```$', '', clean.strip())

    # Fallback: first {...} object in the text
    if not clean.startswith('{'):
        start = clean.find('{')
        end = clean.rfind('}')
        if start != -1 and end != -1 and end > start:
            clean = clean[start:end + 1]

    try:
        data = json.loads(clean)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f'Cursor SDK returned invalid JSON: {exc}\n\n'
            f'Raw response (first 500 chars):\n{raw[:500]}'
        ) from exc

    if not isinstance(data, dict):
        raise ValueError('Cursor SDK JSON root must be an object.')
    return data


# ── Public API ────────────────────────────────────────────────────────────────

def extract_text_from_docx(filepath: str) -> str:
    """Extract plain text from a .docx using python-docx."""
    try:
        from docx import Document
    except ImportError:
        raise RuntimeError('python-docx is not installed. Run: pip install python-docx')

    doc = Document(filepath)
    paragraphs = [para.text.strip() for para in doc.paragraphs if para.text.strip()]
    return '\n'.join(paragraphs)


def extract_text_from_pdf(filepath: str) -> str:
    """Extract plain text from a .pdf using pypdf."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError('pypdf is not installed. Run: pip install pypdf')

    reader = PdfReader(filepath)
    pages = []
    for page in reader.pages:
        text = (page.extract_text() or '').strip()
        if text:
            pages.append(text)
    return '\n\n'.join(pages)


def extract_text(filepath: str) -> str:
    """Extract plain text from a supported CV file (.docx or .pdf)."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext == '.docx':
        return extract_text_from_docx(filepath)
    if ext == '.pdf':
        return extract_text_from_pdf(filepath)
    raise ValueError('Unsupported file type. Please upload a .docx or .pdf file.')


def _clean_cv_data(data: dict) -> dict:
    """Normalize null-like string fields from the model response."""
    for key in ('name', 'title', 'location', 'email', 'phone', 'website', 'summary', 'volunteer'):
        value = data.get(key)
        if value is None:
            data[key] = None
            continue
        if isinstance(value, str):
            cleaned = value.strip()
            if cleaned.lower() in ('', 'none', 'null', 'n/a', 'na'):
                data[key] = None
            else:
                data[key] = cleaned
    return data


def parse_cv_with_cursor(filepath: str) -> dict:
    """
    1. Extract plain text from the .docx / .pdf
    2. Send to Cursor SDK via Agent.prompt (one-shot)
    3. Parse the response as JSON and return
    """
    raw_text = extract_text(filepath)
    if not raw_text.strip():
        raise ValueError('Could not extract any text from the uploaded file.')

    prompt = PROMPT_TEMPLATE.format(cv_text=raw_text)
    raw = _ask(prompt)
    return _clean_cv_data(_parse_json_response(raw))


# Backwards-compatible alias used by older call sites
parse_cv_with_ollama = parse_cv_with_cursor
