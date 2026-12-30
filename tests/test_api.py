import os

os.environ.setdefault("GEMINI_API_KEY", "unit-test-key")

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.rate_limiter import InMemoryRateLimiter
from backend.schemas import QuizQuestion


class FakeAIService:
    async def chat(self, messages):
        return "A process is a program in execution."

    async def generate_notes(self, topic):
        return f"Study notes about {topic}."

    async def generate_quiz(self, topic, question_count):
        return [
            QuizQuestion(
                question=f"What is a process? ({topic})",
                options=["A running program", "A database", "A network", "A file"],
                correct_answer="A running program",
                explanation="A process is a program currently being executed.",
            )
        ]

    async def close(self):
        return None


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        app.state.ai_service = FakeAIService()
        yield test_client


def test_health_and_sample_data(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    subjects = client.get("/api/subjects").json()
    assert len(subjects) == 5
    assert subjects[0]["name"] == "Python Programming"
    assert client.get("/api/student").json()["name"] == "Alex Morgan"


def test_frontend_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "StudySpace" in response.text
    assert './style.css' in response.text
    stylesheet = client.get("/style.css")
    assert stylesheet.status_code == 200
    assert "app-shell" in stylesheet.text
    assert client.get("/script.js").status_code == 200
    assert client.get("/static/script.js").status_code == 200


def test_chat_notes_and_quiz(client):
    chat_response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Explain processes"}]},
    )
    assert chat_response.status_code == 200
    assert "program in execution" in chat_response.json()["answer"]

    notes_response = client.post(
        "/api/generate-notes", json={"topic": "Operating system processes"}
    )
    assert notes_response.status_code == 200
    assert notes_response.json()["topic"] == "Operating system processes"
    assert "mistakes" in notes_response.json()["disclaimer"]

    quiz_response = client.post(
        "/api/generate-quiz",
        json={"topic": "Processes", "question_count": 5},
    )
    assert quiz_response.status_code == 200
    quiz = quiz_response.json()
    assert len(quiz["questions"]) <= 5
    assert len(quiz["questions"][0]["options"]) == 4
    assert quiz["questions"][0]["correct_answer"] in quiz["questions"][0]["options"]


def test_rejects_empty_and_oversized_inputs(client):
    empty = client.post(
        "/api/chat", json={"messages": [{"role": "user", "content": "  "}]}
    )
    assert empty.status_code == 422

    oversized = client.post(
        "/api/generate-notes", json={"topic": "x" * 4001}
    )
    assert oversized.status_code == 413


def test_rate_limit_returns_429(client):
    app.state.rate_limiter = InMemoryRateLimiter(limit=1, window_seconds=60)
    payload = {"messages": [{"role": "user", "content": "First question"}]}
    assert client.post("/api/chat", json=payload).status_code == 200
    limited = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Second question"}]},
    )
    assert limited.status_code == 429
    assert "wait" in limited.json()["detail"]
