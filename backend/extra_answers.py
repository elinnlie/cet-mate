import json
from pathlib import Path

PATH = Path(__file__).parent / "data" / "exam" / "ref" / "extra_answers.json"


def merge(out: dict[str, dict[int, str]]) -> dict[str, dict[int, str]]:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    for key, vals in data["answers"].items():
        for no, ans in vals.items():
            out.setdefault(key, {})[int(no)] = str(ans).strip().upper()
    for alias, real in data["aliases"].items():
        if real in out:
            out[alias] = out[real]
    return out
