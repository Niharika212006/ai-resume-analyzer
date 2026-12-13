from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from groq import Groq
import google.generativeai as genai
import os
import json

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://ai-resume-analyzer-seven-amber-32.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

gemini_api_key = os.getenv("GEMINI_API_KEY")
if gemini_api_key:
    genai.configure(api_key=gemini_api_key)

DEFAULT_GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
]


def _get_groq_models() -> list[str]:
    """Return ordered list of Groq models to try, honoring GROQ_MODEL env override."""
    env_model = os.getenv("GROQ_MODEL", "").strip()
    models = [env_model] if env_model else []
    for model_name in DEFAULT_GROQ_MODELS:
        if model_name not in models:
            models.append(model_name)
    return models


def _call_llm(prompt: str) -> str:
    """Call Groq with active production models, falling back across models and Gemini if configured."""
    groq_api_key = os.getenv("GROQ_API_KEY")
    last_error = None

    if groq_api_key:
        client = Groq(api_key=groq_api_key)
        for model_name in _get_groq_models():
            try:
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "user", "content": prompt}],
                )
                content = response.choices[0].message.content
                if content:
                    return content
            except Exception as exc:
                last_error = exc
                err_text = str(exc).lower()
                # Try next model when a model is retired/unavailable or not found
                if "model_not_found" in err_text or "404" in err_text or "decommissioned" in err_text or "not exist" in err_text:
                    continue
                raise

    if gemini_api_key:
        for gemini_model_name in ("gemini-2.5-flash", "gemini-2.0-flash"):
            try:
                model = genai.GenerativeModel(gemini_model_name)
                response = model.generate_content(prompt)
                if getattr(response, "text", None):
                    return response.text
            except Exception as exc:
                last_error = exc
                continue

    if last_error:
        raise last_error
    raise RuntimeError("No AI provider API key configured (GROQ_API_KEY or GEMINI_API_KEY).")


def _parse_analysis_json(raw_text: str) -> dict:
    """Extract and parse the JSON object returned by the LLM."""
    cleaned = raw_text.replace("```json", "").replace("```", "").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}") + 1
    if start == -1 or end <= start:
        raise ValueError("AI response did not contain a valid JSON object.")
    json_text = cleaned[start:end]
    analysis = json.loads(json_text)
    if "interviewQuestions" not in analysis:
        analysis["interviewQuestions"] = []
    return analysis


class ResumeRequest(BaseModel):
    resumeText: str
    jobRole: str
    jobDescription: str = ""

@app.get("/")
def home():
    return {"message": "AI Resume Analyzer Backend Running"}


@app.post("/analyze")
def analyze_resume(data: ResumeRequest):
    try:
        prompt = f"""
You are an expert ATS (Applicant Tracking System) resume reviewer used by top tech companies.
Target Job Role: {data.jobRole}
Analyze the resume carefully and realistically.

Scoring Rules:
- ATS Score must be between 0 and 100.
- Do NOT give extremely low scores unless the resume is truly poor.
- Consider:
  * Education
  * Skills
  * Projects
  * Internships / Experience
  * Certifications
  * Achievements
  * Resume Structure
  * Technical Keywords
  * Impact and Quantified Results
For the selected job role:

- Evaluate how well the resume matches the role.
- Mention role-specific strengths.
- Mention role-specific weaknesses.
- Mention missing skills important for this role.
- Give suggestions specifically for this role.

If a Job Description is provided:

- Compare the resume against the job description.
- Calculate a matchScore between 0 and 100.
- Identify matchingSkills from the resume.
- Identify missingSkills that appear important in the job description but are absent from the resume.
- Give suggestions to improve the match score.

Score Guidelines:
- 90-100 = Outstanding resume, interview-ready.
- 80-89 = Strong resume with minor improvements needed.
- 70-79 = Good resume but missing some important elements.
- 60-69 = Average resume requiring improvements.
- Below 60 = Weak resume with major gaps.

Generate 5 interview questions relevant to:
- Resume skills
- Target job role
- Job description

For each question provide:
- question
- answer
- whyAsked


IMPORTANT:
Do not write any explanation.
Do not write any text before or after the JSON.
Return ONLY a JSON object.

{{
    "atsScore": 0,
    "potentialScore": 0,
    "matchScore": 0,
    "summary": "",
    "strengths": [],
    "weaknesses": [],
    "matchingSkills": [],
    "missingSkills": [],
    "missingKeywords": [],
    "suggestions": [],
    "interviewQuestions": [
    {{
        "question": "",
        "answer": "",
        "whyAsked": ""
    }}
    ]

}}

Rules:
- summary is REQUIRED.
- summary must contain 2-3 professional sentences.
- Do not leave summary empty.
-Every field shown in the JSON schema is mandatory.
If any field is missing, the response is invalid.

Requirements:
- Provide 4-6 strengths.
- Provide 3-5 weaknesses.
- Provide 5-10 missing keywords important for the selected role.
- Provide 5 actionable suggestions.
- potentialScore must be greater than atsScore.
- ATS score should be realistic and consistent with the resume quality.
- Every field in the JSON must be present.
- interviewQuestions is REQUIRED.
- Generate exactly 5 interview questions.
- Each interview question must contain:
  - question
  - answer
  - whyAsked
- Do not leave interviewQuestions empty.

Resume:

{data.resumeText}

Job Description:

{data.jobDescription}
"""

        result = _call_llm(prompt)
        analysis = _parse_analysis_json(result)
        return analysis

    except Exception as e:
        return JSONResponse(
            status_code=502,
            content={"error": str(e)}
        )


@app.get("/test-gemini")
def test_gemini():
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")

        response = model.generate_content(
            "Say hello to Niharika in one sentence."
        )

        return {
            "response": response.text
        }

    except Exception as e:
        return JSONResponse(
            status_code=502,
            content={"error": str(e)}
        )


@app.get("/models")
def list_models():
    try:
        models = [model.name for model in genai.list_models()]
        return {
            "groq_models": _get_groq_models(),
            "gemini_models": models,
        }

    except Exception as e:
        return JSONResponse(
            status_code=502,
            content={"error": str(e)}
        )


@app.get("/test-groq")
def test_groq():
    try:
        reply = _call_llm("Say hello to Niharika in one sentence.")
        return {
            "response": reply
        }

    except Exception as e:
        return JSONResponse(
            status_code=502,
            content={"error": str(e)}
        )