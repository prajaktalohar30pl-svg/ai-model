# StudySpace — Student AI Assistant

StudySpace is a responsive student dashboard with a FastAPI backend and a vanilla HTML/CSS/JavaScript frontend. Its chat assistant, study-notes generator, and quiz generator use Google's Gemini API through the official Google Gen AI Python SDK. The API key remains on the server.

AI output is a study aid, not verified course material. Models can make mistakes even with careful instructions and low temperature; verify important details against your class materials.

## Features

- Student dashboard with sample profile, study streak, and five sample subjects.
- Context-aware academic chat, with a limited conversation history.
- Topic-based notes with definitions, key points, examples, and exam-oriented explanations.
- Multiple-choice quizzes with four choices per question, answers, and explanations (maximum five questions).
- Responsive sidebar navigation, loading states, request feedback, and accessible chat controls.
- Server-side request validation, per-client in-memory rate limiting, timeouts, and output/input limits.

## Technology

- Frontend: HTML5, CSS3, and vanilla JavaScript
- Backend: Python and FastAPI
- AI: Google Gen AI Python SDK (`google-genai`)
- Configuration: `python-dotenv` and environment variables
- Sample data: JSON files in `backend/data/`

## Project structure

```text
.
├── backend/
│   ├── ai_service.py       # Gemini client, prompts, and output checks
│   ├── config.py           # Environment loading and validated settings
│   ├── main.py             # FastAPI routes and static frontend hosting
│   ├── rate_limiter.py     # Process-local sliding-window limiter
│   ├── schemas.py          # Pydantic request/response models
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
├── requirements.txt
└── requirements-dev.txt
```

## Setup

Python 3.10 or later is recommended.

### 1. Create and activate a virtual environment

PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

For running tests, install the development dependencies instead:

```powershell
python -m pip install -r requirements-dev.txt
```

### 3. Configure Gemini

Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/app/apikey). Copy the example environment file and add the key locally:

```powershell
Copy-Item .env.example .env
notepad .env
```

Set `GEMINI_API_KEY` in `.env`; do not commit or share this file. The application checks for a key at startup and exits with a setup message if it is missing. The API key is never sent to the browser or written to application logs.

The default model is `gemini-3.1-flash-lite-preview`. Override it only with a model available to your API key.

### 4. Run the application

From the project root:

```powershell
python -m uvicorn backend.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). FastAPI serves the frontend and API from the same origin. Interactive API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Configuration

Settings are read from `.env` or the process environment:

| Variable | Default | Description |
| --- | --- | --- |
| `GEMINI_API_KEY` | (required) | Secret Google AI Studio API key |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite-preview` | Gemini model identifier |
| `MAX_OUTPUT_TOKENS` | `800` | Maximum generated output tokens |
| `MAX_INPUT_CHARS` | `4000` | Combined chat history or topic input character limit |
| `MAX_REQUESTS_PER_MINUTE` | `10` | Maximum AI requests per client in the configured window |
| `MAX_HISTORY_MESSAGES` | `12` | Maximum messages retained in a chat request |
| `GEMINI_TIMEOUT_SECONDS` | `30` | Per-request Gemini timeout |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate-limit sliding-window duration |

All numeric settings must be positive integers. The backend uses temperature `0.2`, limits generated tokens, and asks the model not to invent facts or citations and to state uncertainty. These measures reduce risk but cannot eliminate hallucinations.

## API

All endpoints are served by the FastAPI backend:

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Backend liveness |
| `GET` | `/api/subjects` | Dummy subject list |
| `GET` | `/api/student` | Dummy student profile |
| `POST` | `/api/chat` | Generate an academic chat response |
| `POST` | `/api/generate-notes` | Generate study notes for a topic |
| `POST` | `/api/generate-quiz` | Generate one to five multiple-choice questions |

Example chat request:

```json
{
  "messages": [
    {"role": "user", "content": "Explain recursion with a simple example."}
  ]
}
```

Example notes request:

```json
{"topic": "Python dictionaries"}
```

Example quiz request:

```json
{"topic": "Operating system processes", "question_count": 3}
```

Invalid input returns `422`, an oversized prompt returns `413`, rate limiting returns `429`, and Gemini service failures/timeouts return a friendly `502` response. AI-generated notes and quizzes include an accuracy disclaimer.

## Security and operational notes

- Gemini calls are made only by `backend/ai_service.py`; browser code never receives the API key.
- Startup requires a configured key; `.env` is excluded by `.gitignore`.
- The in-memory sliding-window rate limiter is per process and per observed client IP. It does not coordinate across multiple workers or servers and its counters reset on restart. Replace it with a shared store such as Redis before deploying multiple instances.
- Do not trust `X-Forwarded-For` unless the application is behind a correctly configured trusted proxy. The limiter uses the direct peer address by default.
- Request limits and Gemini timeouts are configurable. The backend limits chat history and output tokens.
- Sample student and subject JSON is demonstration data, not academic evidence or a real student record.

## Tests

The test suite exercises the HTTP endpoints using a fake AI service; it does not make billable Gemini requests:

```powershell
python -m pytest
```

To test the actual Gemini integration, configure a valid key, start the server, open the site, and submit a chat question or generate notes/quiz. You can also send a request to `/api/chat` using `/docs`. Successful requests are forwarded to the configured Gemini model; unavailable/invalid keys and quota or network errors are reported without exposing credentials.

## Known limitations

- Generated content may be inaccurate and should be checked against instructor-provided materials.
- The rate limiter and chat context are in-memory and local to the current process/session.
- This project is a development starter. Production deployments should add HTTPS, a shared rate limiter, deployment-specific trusted proxy settings, monitoring, and a privacy/data-retention policy.
