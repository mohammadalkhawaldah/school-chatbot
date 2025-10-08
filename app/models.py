from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, validator


class ChatRequest(BaseModel):
    message: str = Field(..., description="الرسالة النصية المرسلة من المستخدم.")
    conversation_id: Optional[str] = Field(
        default=None, description="معرف المحادثة للحفاظ على السياق في الواجهة الأمامية."
    )
    top_k: int = Field(
        default=1,
        ge=1,
        le=5,
        description="عدد الإجابات المقترحة التي سيتم إرجاعها.",
    )

    @validator("message")
    def message_not_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("يجب إدخال رسالة نصية صالحة.")
        return value


class AnswerSource(BaseModel):
    entry_id: str
    title: str
    category: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: List[AnswerSource]
    fallback_used: bool = False
