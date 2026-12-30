# Student AI Assistant Website — Project Report

**Prepared:** December 30, 2026  
**Project status:** Implemented; live Gemini access awaits API-key configuration

## 1. Project summary

The Student AI Assistant is a responsive web application for student study support. It combines a dashboard with subject reference cards, an academic chat assistant, a study-notes generator, and a multiple-choice quiz generator. The frontend is built with HTML, CSS, and vanilla JavaScript. A Python FastAPI backend serves the frontend, sample JSON data, and AI endpoints powered server-side by Google's Gen AI Python SDK.

The application is intended as a learning aid, not a source of verified academic facts. Its interface and generated study material remind users to check important details against course materials.

## 2. Objectives and delivered scope

- Provide a student-friendly dashboard with a sample student profile and study streak.
- Present five sample subjects with brief descriptions and topic suggestions.
- Support contextual academic questions through a Gemini-backed chat.
- Generate structured study notes from a student-provided topic.
- Generate a quiz of up to five multiple-choice questions, each with four options, an answer, and an explanation.
- Keep the Gemini credential on the backend and configure it through environment variables.
- Validate requests, constrain model input and output, limit requests, and return useful error responses.
- Document installation, setup, API endpoints, security considerations, and known limitations.

## 3. Technology and architecture

| Area | Implementation |
| --- | --- |
| Frontend | HTML5, CSS3, vanilla JavaScript |
| Backend | Python and FastAPI |
| AI integration | Google Gen AI Python SDK; default model `gemini-3.1-flash-lite-preview` |
| Validation | Pydantic request and response models |
| Configuration | `python-dotenv` and environment variables |
| Sample data | JSON files for subjects and student profile |
| Tests | pytest, FastAPI TestClient, and a fake AI service |

The browser sends same-origin `fetch()` requests to FastAPI. The backend validates and limits each request, then calls the Gemini service asynchronously. The API key is loaded from `.env` by the backend and is not included in frontend assets or responses. FastAPI also serves the frontend at `/` and static files under `/static`.

## 4. Features

### Dashboard and subjects

The home dashboard displays a welcome panel, student profile, sample study streak, subject cards, and shortcuts to the AI tools. The five included subjects are Python Programming, Operating Systems, Database Management Systems, Java Programming, and Computer Networks. Each subject card includes suggested topics and a shortcut to ask the assistant about that subject.

### AI study assistant

The chat accepts natural-language questions, shows user and assistant messages distinctly, indicates when a response is in progress, and prevents duplicate sends while a request is running. It retains a limited message history in the page and provides a clear-chat action. The backend sends only the configured maximum number of recent messages to Gemini.

### Notes generator

Students enter a topic to request concise study notes, including a simple definition, important points, an example, and an exam-oriented explanation. Generated notes carry a visible accuracy disclaimer.

### Quiz generator

Students enter a topic and select a quiz size of three or five questions. The backend caps the maximum at five. Each returned question is validated for four distinct options and a correct answer that matches one of them. The interface lets the student choose an option and then displays correctness and an explanation.

## 5. API endpoints

| Method and path | Function |
| --- | --- |
| `GET /api/health` | Reports whether the backend is running. |
| `GET /api/subjects` | Returns the subject list from `backend/data/subjects.json`. |
| `GET /api/student` | Returns the sample profile from `backend/data/student.json`. |
| `POST /api/chat` | Accepts a list of user/assistant messages and returns an AI answer. |
| `POST /api/generate-notes` | Accepts a topic and returns generated notes with a disclaimer. |
| `POST /api/generate-quiz` | Accepts a topic and question count (1–5); returns validated MCQs and a disclaimer. |

Invalid request bodies are rejected by Pydantic. Requests exceeding the configured input character limit receive HTTP `413`; requests over the AI rate limit receive HTTP `429`. AI service failures and timeouts are reported as HTTP `502` with a user-facing message.

## 6. Safety, configuration, and limitations

- The Gemini API key is never embedded in HTML or JavaScript. `.env` is ignored by Git.
- Startup requires a configured `GEMINI_API_KEY`; `.env.example` contains placeholders, not a real key.
- The model receives the specified academic-assistant instructions, a temperature of `0.2`, and a configured maximum output-token count.
- Input length, chat history length, request rate, and request timeout are configurable in `.env`.
- The in-memory sliding-window rate limiter defaults to 10 requests per 60 seconds per observed client address. Its counters reset on restart and do not coordinate across processes or servers; use a shared service such as Redis for multi-instance deployment.
- AI output can still contain mistakes. Prompt instructions and low temperature reduce risk but do not guarantee factual correctness.
- A live Gemini response has not been verified because no API key was configured in this environment.
- Production deployment would additionally need deployment-specific HTTPS, trusted-proxy configuration, shared rate limiting, monitoring, and privacy/data-retention decisions.

## 7. Project files

```text
.
├── backend/
│   ├── ai_service.py
│   ├── config.py
│   ├── main.py
│   ├── rate_limiter.py
│   ├── schemas.py
│   └── data/
│       ├── student.json
│       └── subjects.json
├── frontend/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── tests/
│   └── test_api.py
├── .env.example
├── .gitignore
├── README.md
├── requirements-dev.txt
└── requirements.txt
```

`backend/main.py` defines API routes and frontend hosting. `backend/ai_service.py` contains Gemini prompts, asynchronous requests, timeout/error handling, and quiz-result checks. `backend/config.py` loads and validates environment settings. `backend/schemas.py` defines API validation models. `backend/rate_limiter.py` implements the process-local limiter. The `frontend` directory contains the dashboard and client interactions. `tests/test_api.py` exercises the endpoints with a fake AI service to avoid network calls and API charges.

## 8. Verification performed

- `python -m pytest -q`: **5 tests passed**. Tests cover health and sample-data endpoints, static frontend serving, chat/notes/quiz flows using a fake AI service, invalid and oversized inputs, and HTTP 429 behavior.
- `python -m compileall -q backend tests`: passed.
- `node --check frontend\script.js`: passed.
- Google Gen AI SDK configuration object and asynchronous client close method: checked.
- Startup with no key: correctly reports that `GEMINI_API_KEY` must be configured.
- **Not verified:** a live Gemini API request, because the environment had no API key or `.env` file.

## 9. Installation and execution

From the project root in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Add a valid Google AI Studio API key to `GEMINI_API_KEY` in `.env`. Then run:

```powershell
python -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000`. API documentation is available at `http://127.0.0.1:8000/docs`. To run the automated tests, install `requirements-dev.txt` and run `python -m pytest`.

For a live integration check, start the application with a valid key and submit a chat question or generate notes or a quiz in the browser. The same operations can be exercised through the interactive API documentation.

## 10. Conclusion

The project delivers the requested full-stack student study assistant, including server-side Gemini integration, dashboard and study tools, configurable limits, basic request protection, sample data, documentation, and automated endpoint tests. Automated checks passed. The remaining setup step for real model responses is to provide a valid Gemini API key in the local `.env` file.
