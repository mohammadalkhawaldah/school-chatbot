from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

from rapidfuzz import fuzz


DIACRITICS_RE = re.compile(r"[\u0610-\u061A\u061C\u061E\u064B-\u065F\u0670\u06D6-\u06ED]")
PUNCT_RE = re.compile(r"[^\w\s]")
WHITESPACE_RE = re.compile(r"\s+")
ARABIC_NORMALIZATION_MAP = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ى": "ي",
        "ة": "ه",
        "ؤ": "و",
        "ئ": "ي",
        "ٱ": "ا",
    }
)


def normalize_arabic(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.translate(ARABIC_NORMALIZATION_MAP)
    normalized = DIACRITICS_RE.sub("", normalized)
    normalized = normalized.replace("ـ", " ")
    normalized = PUNCT_RE.sub(" ", normalized)
    normalized = WHITESPACE_RE.sub(" ", normalized)
    return normalized.strip().lower()


@dataclass
class KBEntry:
    entry_id: str
    title: str
    text: str
    category: str
    normalized_text: str


CATEGORY_KEYWORDS = {
    "tuition": ["رسوم", "خصم", "قسط", "سعر", "مصاريف", "دفعة", "دفع"],
    "transport": ["نقل", "مواصلات", "باص", "حافلة", "موصلات"],
}

QUERY_EXPANSIONS = {
    "الثانويه": ["الثانوي"],
    "الثانوي": ["الثانويه"],
    "الابتدائيه": ["الابتدائي"],
    "الابتدائي": ["الابتدائيه"],
    "المتوسطه": ["المتوسط"],
    "المتوسط": ["المتوسطه"],
    "رياض": ["الاطفال", "رياض الاطفال"],
    "اطفال": ["رياض الاطفال"],
    "النقل": ["مواصلات", "حافلة", "باص"],
    "المواصلات": ["النقل", "حافلة"],
    "باصات": ["النقل", "مواصلات", "حافلة", "وسائل نقل"],
    "باص": ["النقل", "مواصلات", "وسائل نقل"],
    "حافله": ["النقل", "مواصلات", "وسائل نقل"],
}


class KnowledgeBase:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: List[KBEntry] = []
        self._normalized_category_keywords = {
            category: [normalize_arabic(term) for term in terms]
            for category, terms in CATEGORY_KEYWORDS.items()
        }
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            raise FileNotFoundError(f"لم يتم العثور على ملف قاعدة المعرفة: {self.path}")

        with self.path.open("r", encoding="utf-8") as fh:
            doc = json.load(fh)

        raw_entries = doc.get("entries", [])
        if not isinstance(raw_entries, list) or not raw_entries:
            raise ValueError("ملف قاعدة المعرفة لا يحتوي على أي مدخلات.")

        self.entries = [
            KBEntry(
                entry_id=str(entry["id"]),
                title=str(entry["title"]),
                text=str(entry["text"]),
                category=str(entry.get("category", "general")),
                normalized_text=normalize_arabic(str(entry["text"])),
            )
            for entry in raw_entries
        ]

    def _detect_categories(self, normalized_query: str) -> List[str]:
        matches: List[str] = []
        for category, terms in self._normalized_category_keywords.items():
            if any(term in normalized_query for term in terms):
                matches.append(category)
        return matches

    def _expand_query(self, normalized_query: str) -> str:
        tokens = normalized_query.split()
        expanded_tokens = tokens[:]
        for token in tokens:
            expansions = QUERY_EXPANSIONS.get(token)
            if expansions:
                expanded_tokens.extend(expansions)
        return " ".join(expanded_tokens)

    def search(self, query: str, limit: int = 3) -> List[Tuple[KBEntry, float]]:
        normalized_query = normalize_arabic(query)
        if not normalized_query:
            return []

        normalized_query = self._expand_query(normalized_query)
        preferred_categories = self._detect_categories(normalized_query)
        candidates: Iterable[KBEntry] = self.entries
        if preferred_categories:
            filtered = [entry for entry in self.entries if entry.category in preferred_categories]
            if filtered:
                candidates = filtered

        scored: List[Tuple[KBEntry, float]] = []
        for entry in candidates:
            token_score = fuzz.token_set_ratio(normalized_query, entry.normalized_text)
            partial_score = fuzz.partial_ratio(normalized_query, entry.normalized_text)
            wratio_score = fuzz.WRatio(normalized_query, entry.normalized_text)
            max_score = max(token_score, partial_score, wratio_score)
            blended_score = max_score + 0.1 * token_score + 0.05 * partial_score
            if blended_score > 0:
                scored.append((entry, float(blended_score)))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:limit]


def ensure_kb(path: Path) -> KnowledgeBase:
    kb = KnowledgeBase(path)
    return kb
