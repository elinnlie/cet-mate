import hashlib
import json
from pathlib import Path

SEED_PATH = Path(__file__).resolve().parents[2] / "data" / "exam" / "translations.json"

_items: dict[str, str] | None = None


def content_key(text: str) -> str:
    normalized = " ".join((text or "").split())
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()


def _load() -> dict[str, str]:
    global _items
    if _items is None:
        try:
            data = json.loads(SEED_PATH.read_text(encoding="utf-8"))
            _items = data.get("items", {})
        except (FileNotFoundError, json.JSONDecodeError):
            _items = {}
    return _items


def seed_translation(material) -> str | None:
    if material is None or not material.content:
        return None
    return _load().get(content_key(material.content))
