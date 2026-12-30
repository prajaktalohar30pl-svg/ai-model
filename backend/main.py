import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.ai_service import AI_DISCLAIMER, AIServiceError, GeminiAIService
from backend.config import PROJECT_ROOT, settings
from backend.rate_limiter import InMemoryRateLimiter
from backend.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    NotesResponse,
    QuizRequest,
    QuizResponse,
    StudentResponse,
    SubjectResponse,
    TopicRequest,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
DATA_DIR = Path(__file__).resolve().parent / "data"


def _load_json(filename: str):
    with (DATA_DIR / filename).open(encoding="utf-8") as file:
        return json.load(file)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings.validate_startup()
    app.state.ai_service = GeminiAIService(settings)
    app.state.rate_limiter = InMemoryRateLimiter(
        settings.max_requests_per_minute,
        settings.rate_limit_window_seconds,
    )
    try:
        yield
    finally:
        await app.state.ai_service.close()


app = FastAPI(
    title="Student AI Assistant API",
    description="Academic study tools powered by Google Gemini.",
    version="1.0.0",
    lifespan=lifespan,
)


async def enforce_rate_limit(request: Request) -> None:
    client_id = request.client.host if request.client else "unknown"
    if not await request.app.state.rate_limiter.allow_request(client_id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="You have reached the AI request limit. Please wait a minute and try again.",
        )


def _validate_input_length(text: str) -> None:
    if len(text) > settings.max_input_chars:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=(
                f"Your request is too long. Keep the topic and conversation "
                f"within {settings.max_input_chars} characters."
            ),
        )


def _ai_service(request: Request) -> GeminiAIService:
    return request.app.state.ai_service


@app.get("/api/health", response_model=HealthResponse)
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/subjects", response_model=list[SubjectResponse])
async def subjects() -> list[dict]:
    return _load_json("subjects.json")


@app.get("/api/student", response_model=StudentResponse)
async def student() -> dict:
    return _load_json("student.json")


@app.post(
    "/api/chat",
    response_model=ChatResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def chat(
    payload: ChatRequest,
    ai_service: GeminiAIService = Depends(_ai_service),
) -> ChatResponse:
    _validate_input_length("\n".join(message.content for message in payload.messages))
    try:
        answer = await ai_service.chat(payload.messages)
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return ChatResponse(answer=answer)


@app.post(
    "/api/generate-notes",
    response_model=NotesResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def generate_notes(
    payload: TopicRequest,
    ai_service: GeminiAIService = Depends(_ai_service),
) -> NotesResponse:
    _validate_input_length(payload.topic)
    try:
        notes = await ai_service.generate_notes(payload.topic)
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return NotesResponse(topic=payload.topic, notes=notes, disclaimer=AI_DISCLAIMER)


@app.post(
    "/api/generate-quiz",
    response_model=QuizResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def generate_quiz(
    payload: QuizRequest,
    ai_service: GeminiAIService = Depends(_ai_service),
) -> QuizResponse:
    _validate_input_length(payload.topic)
    try:
        questions = await ai_service.generate_quiz(
            payload.topic, payload.question_count
        )
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return QuizResponse(
        topic=payload.topic,
        questions=questions,
        disclaimer=AI_DISCLAIMER,
    )


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(PROJECT_ROOT / "frontend" / "index.html")


@app.get("/style.css", include_in_schema=False)
async def stylesheet() -> FileResponse:
    return FileResponse(PROJECT_ROOT / "frontend" / "style.css", media_type="text/css")


@app.get("/script.js", include_in_schema=False)
async def frontend_script() -> FileResponse:
    return FileResponse(
        PROJECT_ROOT / "frontend" / "script.js",
        media_type="application/javascript",
    )


app.mount(
    "/static",
    StaticFiles(directory=PROJECT_ROOT / "frontend"),
    name="static",
)
