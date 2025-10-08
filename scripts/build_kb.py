#!/usr/bin/env python3
"""Builds a structured knowledge base JSON from `school-data.py`."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
DATA_MODULE_PATH = ROOT / "school-data.py"
OUTPUT_PATH = ROOT / "data" / "school_kb.json"


def load_school_text() -> str:
    spec = importlib.util.spec_from_file_location("school_data", DATA_MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("تعذر تحميل ملف البيانات school-data.py")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[call-arg]
    text = getattr(module, "data2", "")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("لم يتم العثور على النص داخل المتغير data2 في school-data.py")
    return text.replace("\r\n", "\n")


def clean_chunk(chunk: str) -> str:
    normalized = re.sub(r"\t+", " ", chunk)
    normalized = re.sub(r"[ \u00a0]+", " ", normalized)
    return normalized.strip()


def categorize(chunk: str) -> str:
    if "النقل" in chunk or "نقل" in chunk:
        return "transport"
    if "الرسوم الدراسية" in chunk or "خصم" in chunk:
        return "tuition"
    if "الأسئلة الشائعة" in chunk or "؟" in chunk or "•" in chunk:
        return "faq"
    return "general"


def build_entries(raw_text: str) -> List[Dict[str, str]]:
    split_pattern = re.compile(r"\n{2,}")
    raw_chunks = [clean_chunk(c) for c in split_pattern.split(raw_text) if clean_chunk(c)]
    entries: List[Dict[str, str]] = []
    for idx, chunk in enumerate(raw_chunks, start=1):
        lines = [line.strip() for line in chunk.split("\n") if line.strip()]
        title = lines[0] if lines else f"معلومة {idx}"
        entries.append(
            {
                "id": f"kb_{idx:03d}",
                "title": title,
                "text": chunk,
                "category": categorize(chunk),
            }
        )
    return entries


def main() -> None:
    text = load_school_text()
    entries = build_entries(text)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as fh:
        json.dump({"entries": entries}, fh, ensure_ascii=False, indent=2)
    message = f"تم إنشاء قاعدة المعرفة في {OUTPUT_PATH}"
    try:
        print(message)
    except UnicodeEncodeError:
        import sys

        sys.stdout.buffer.write(message.encode("utf-8", "ignore") + b"\n")


if __name__ == "__main__":
    main()
