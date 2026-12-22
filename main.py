from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import data
from ai import answer

app = FastAPI(title="Disponibilidad de tiendas")
STATIC = Path(__file__).parent / "static"
DATE = r"^\d{4}-\d{2}-\d{2}$"


class Chat(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    history: list[str] = Field(default_factory=list, max_length=6)


@app.get("/")
def home() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/dates")
def dates() -> list[str]:
    return data.dates()


@app.get("/api/dashboard")
def dashboard(
    date_from: str = Query(pattern=DATE), date_to: str = Query(pattern=DATE),
    hour_from: int = Query(0, ge=0, le=23), hour_to: int = Query(23, ge=0, le=23),
) -> dict:
    return data.dashboard(date_from, date_to, hour_from, hour_to)


@app.post("/api/chat")
def chat(body: Chat) -> dict:
    return answer(body.question, [h[:500] for h in body.history])
