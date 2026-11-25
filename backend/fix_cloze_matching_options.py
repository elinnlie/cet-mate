"""把已生成的 26-45 JSON 规整为新结构：

cloze / matching 每题的 options 都清空——
词库在 word_bank material、段落全文在 matching_passage material，
题目区只按字母作答，避免每题重复挂一份完整词库/全部段落。

答案、页码、题干都不动。用法: python fix_cloze_matching_options.py
"""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data" / "exam"


def fix(path: Path) -> tuple[int, int]:
    payload = json.loads(path.read_text())
    n_cloze = n_match = 0
    for q in payload["questions"]:
        if q["section"] == "cloze":
            q["options"] = {}
            n_cloze += 1
        elif q["section"] == "matching":
            q["options"] = {}
            n_match += 1
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    return n_cloze, n_match


def main() -> None:
    paths = sorted(DATA.glob("cet4_*_26_45.json"))
    total_c = total_m = 0
    for path in paths:
        c, m = fix(path)
        total_c += c
        total_m += m
        print(f"{path.name}: cloze {c}, matching {m}")
    print(f"\n完成: {len(paths)} 套, cloze {total_c} 题, matching {total_m} 题")


if __name__ == "__main__":
    main()
