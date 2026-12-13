# AI-Powered Resume Analyzer

A full-stack application that extracts resume text, evaluates it with an LLM, compares it with a target role or job description, and produces feedback with a downloadable PDF report. The generated scores are estimates from the application's prompt and are not official commercial ATS results.

[Live application](https://ai-resume-analyzer-seven-amber-32.vercel.app/) · [Source repository](https://github.com/Niharika212006/ai-resume-analyzer)

## Problem and approach

Tailoring a resume to a role takes repeated manual review. This project accepts pasted text or PDF/DOCX uploads, lets the user specify a target job role and optional job description, and requests structured feedback from a FastAPI service backed by Groq. The response includes scores, a summary, strengths, weaknesses, matching and missing skills, keywords, suggestions and interview questions.

## Features

- Paste resume text or extract text from PDF and DOCX files in the browser.
- Analyze against a selected role and optional job description.
- Display LLM-generated resume feedback and keyword information.
- Export a PDF report using jsPDF.

## Technology

- **Frontend:** React, Vite, PDF.js, Mammoth, jsPDF
- **Backend:** Python, FastAPI, Pydantic, Groq SDK, python-dotenv
- **Optional Gemini integration:** `google-generativeai` is used by the backend's Gemini test/model routes.

## Architecture

```mermaid
flowchart LR
    User --> Browser[React + Vite]
    Browser --> Parse[PDF.js / Mammoth / text input]
    Parse -->|resume text, target role, optional job description| API[FastAPI /analyze]
    API --> LLM[Groq chat completion]
    LLM --> API
    API --> Browser
    Browser --> Report[jsPDF report]
```

The frontend currently sends analysis requests to a configured Render deployment URL in `frontend/src/App.jsx`. A locally started API is not selected by the frontend by default; configure that URL in the source before using a local backend.

## Repository layout

```text
.
├── backend/
│   ├── main.py
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── components/
    │   └── pages/
    ├── package.json
    └── vite.config.js
```

## Prerequisites

- Python 3.10 or later
- Node.js and npm
- A Groq API key for resume analysis
- A Gemini API key only for the Gemini test/model endpoints

## Run locally

Clone the repository and install backend dependencies:

```bash
git clone https://github.com/Niharika212006/ai-resume-analyzer.git
cd ai-resume-analyzer/backend
python -m venv .venv
```

Activate the virtual environment, then install dependencies:

```bash
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Create `backend/.env` and add your own keys (never commit this file):

```dotenv
GROQ_API_KEY=your_groq_api_key
GEMINI_API_KEY=your_gemini_api_key
```

`GEMINI_API_KEY` is optional unless you use the Gemini endpoints. Start the API from the `backend` directory:

```bash
uvicorn main:app --reload
```

The interactive API documentation is available at `http://127.0.0.1:8000/docs`. In another terminal, start the frontend:

```bash
cd ai-resume-analyzer/frontend
npm install
npm run dev
```

Open the local URL printed by Vite. By default, analysis requests still use the Render URL configured in `frontend/src/App.jsx`; change that endpoint in your local working copy if you want the frontend to call the local API.

## API

- `POST /analyze` — accepts JSON containing `resumeText`, `jobRole`, and optional `jobDescription`.
- `GET /` — backend status message.
- `GET /test-gemini`, `GET /models`, `GET /test-groq` — provider test/model routes; corresponding provider keys are required.

See the FastAPI OpenAPI page at `/docs` for the request schema.

## Testing

No automated test suite is present in the repository at the time of writing. No test result is claimed here.

## Screenshots

No application screenshots are currently included in the repository.

## Limitations

- ATS-style and job-match scores are LLM-generated estimates and should not be treated as official ATS results or hiring advice.
- The backend returns model-generated analysis; outputs can vary and should be reviewed by a person.
- The frontend analysis endpoint is currently hard-coded to a hosted backend URL rather than configured through a frontend environment variable.
- No automated tests or license file are present in the repository.

## Maintainer

Repository maintained by [Niharika212006](https://github.com/Niharika212006).
