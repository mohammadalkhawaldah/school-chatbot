from __future__ import annotations

import os
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .kb_loader import ensure_kb
from .models import AnswerSource, ChatRequest, ChatResponse


ROOT_DIR = Path(__file__).resolve().parent.parent
KB_PATH = ROOT_DIR / "data" / "school_kb.json"
DEFAULT_FALLBACK = "المعلومة غير متوفرة حالياً. يُرجى التواصل مع إدارة المدرسة للحصول على المزيد من التفاصيل."
MIN_SCORE = float(os.getenv("MIN_MATCH_SCORE", "50"))

raw_origins = os.getenv("ALLOWED_ORIGINS", "*")
ALLOWED_ORIGINS = [origin.strip() for origin in raw_origins.split(",") if origin.strip()] or ["*"]

app = FastAPI(title="Arabic School Chatbot", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    KB = ensure_kb(KB_PATH)
except (FileNotFoundError, ValueError) as exc:  # pragma: no cover - startup failure should raise
    raise RuntimeError(f"تعذر تحميل قاعدة المعرفة: {exc}") from exc


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    search_results = KB.search(request.message, limit=request.top_k)
    if not search_results:
        return ChatResponse(answer=DEFAULT_FALLBACK, sources=[], fallback_used=True)

    best_entries: List[AnswerSource] = []
    for entry, score in search_results:
        best_entries.append(
            AnswerSource(
                entry_id=entry.entry_id,
                title=entry.title,
                category=entry.category,
                score=score,
            )
        )

    if best_entries[0].score < MIN_SCORE:
        return ChatResponse(answer=DEFAULT_FALLBACK, sources=best_entries, fallback_used=True)

    answer_text = search_results[0][0].text
    return ChatResponse(answer=answer_text, sources=best_entries, fallback_used=False)


@app.get("/")
def root() -> dict:
    return {
        "message": "واجهة برمجية لدردشة المدرسة. استخدم المسار POST /chat للتفاعل.",
        "kb_entries": len(KB.entries),
    }
