from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


class GenerationCache:
    def __init__(self, root: Path) -> None:
        self._path = root / ".prompter_cache.json"
        self._data = self._load()

    def get(self, kind: str, key: str) -> str | None:
        items = self._data.get(kind, [])
        for item in items:
            if item.get("key") == key:
                return item.get("value", "")
        return None

    def get_similar(self, kind: str, normalized_input: str, threshold: float = 0.88) -> str | None:
        items = self._data.get(kind, [])
        best_score = 0.0
        best_value = None
        for item in items:
            cached_norm = item.get("normalized_input", "")
            score = self._jaccard(cached_norm, normalized_input)
            if score > best_score:
                best_score = score
                best_value = item.get("value", "")
        if best_score >= threshold and best_value:
            return best_value
        return None

    def put(self, kind: str, key: str, normalized_input: str, value: str) -> None:
        items = self._data.setdefault(kind, [])
        items.insert(
            0,
            {
                "key": key,
                "normalized_input": normalized_input[:5000],
                "value": value,
            },
        )
        self._data[kind] = items[:80]
        self._save()

    def make_key(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def normalize(self, text: str) -> str:
        low = text.lower()
        low = re.sub(r"\s+", " ", low).strip()
        low = re.sub(r"[^\w\u4e00-\u9fff ]+", " ", low)
        low = re.sub(r"\s+", " ", low).strip()
        return low

    def _tokens(self, text: str) -> set[str]:
        return {tok for tok in text.split(" ") if tok}

    def _jaccard(self, a: str, b: str) -> float:
        ta = self._tokens(a)
        tb = self._tokens(b)
        if not ta or not tb:
            return 0.0
        inter = len(ta & tb)
        union = len(ta | tb)
        if union == 0:
            return 0.0
        return inter / union

    def _load(self) -> dict[str, list[dict[str, Any]]]:
        if not self._path.exists():
            return {"questions": [], "final_prompt": []}
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return {"questions": [], "final_prompt": []}

    def _save(self) -> None:
        self._path.write_text(json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8")

