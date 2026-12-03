import json
from openai import OpenAI
from fastapi import HTTPException
from .config import settings

SYSTEM = """You are an expert technical recruiter and resume coach. Compare the resume to the job description.
Return ONLY JSON: {"match_score": int 0-100, "summary": str,
"matched_keywords": [str], "missing_keywords": [str],
"suggestions": [{"section": str, "change": str, "keyword": str}]}.
Only suggest keywords the candidate can truthfully claim based on the resume. Never invent experience."""

def analyze(resume: str, job_description: str) -> dict:
    if not settings.openai_api_key:
        raise HTTPException(503, "OPENAI_API_KEY is not configured on the server.")
    client = OpenAI(api_key=settings.openai_api_key)
    r = client.chat.completions.create(
        model=settings.openai_model,
        response_format={"type": "json_object"},
        temperature=0.2,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"RESUME:\n{resume[:12000]}\n\nJOB DESCRIPTION:\n{job_description[:8000]}"},
        ],
    )
    data = json.loads(r.choices[0].message.content)
    data["match_score"] = max(0, min(100, int(data.get("match_score", 0))))
    for k in ("matched_keywords", "missing_keywords", "suggestions"):
        data.setdefault(k, [])
    data.setdefault("summary", "")
    return data
