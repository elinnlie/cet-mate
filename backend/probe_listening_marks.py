"""探测听力音频里 8 组的起点（秒），生成前端用的 listeningMarks。

思路：
- 把 mp3 转成 16k 单声道 wav，按 0.25s 算 RMS，找长静音。
- 若静音边界呈现「大间隔 + 小间隔」交替（有答题停顿的制作版），
  用累计间隔超过阈值的位置作为 8 组起点 —— 精确定位。
- 否则（无停顿的连续朗读版），按题目数量比例把时长分成 8 段 —— 近似定位。

输出：data/exam/audio/marks.json，键为 year-month-setNo，值为 8 组起点秒数。
用法：python probe_listening_marks.py
"""
import json
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import imageio_ffmpeg

AUDIO_DIR = Path(__file__).parent / "data" / "exam" / "audio"
# 四级 8 组：新闻 2/2/3 + 长对话 4/4 + 短文 3/3/4
# 六级 7 组：长对话 4/4 + 短文 4/4 + 讲座 3/3/3
GROUP_SIZES = {
    "cet4": [2, 2, 3, 4, 4, 3, 3, 4],
    "cet6": [4, 4, 4, 4, 3, 3, 3],
}
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def load_rms(mp3: Path):
    wav = tempfile.mktemp(suffix=".wav")
    subprocess.run(
        [FFMPEG, "-i", str(mp3), "-ar", "16000", "-ac", "1", "-f", "wav", wav, "-y"],
        capture_output=True,
    )
    with wave.open(wav, "rb") as w:
        sr = w.getframerate()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    os.remove(wav)
    hop = 0.25
    win = int(sr * hop)
    frames = len(pcm) // win
    rms = np.sqrt((pcm[: frames * win].reshape(frames, win) ** 2).mean(axis=1))
    return rms, len(pcm) / sr, hop


def silence_ends(rms: np.ndarray, hop: float, minlen: float = 2.5, thr: float = 0.012):
    sil = rms < thr
    segs = []
    i = 0
    while i < len(sil):
        if sil[i]:
            j = i
            while j < len(sil) and sil[j]:
                j += 1
            if (j - i) * hop >= minlen:
                segs.append((i * hop, j * hop))
            i = j
        else:
            i += 1
    return segs


def precise_marks(ends: list[float], total: float, n_groups: int):
    """间隔大的边界 = 组间大停顿，其结束处即下一组起点。"""
    gaps = [(ends[i] - (ends[i - 1] if i else 0)) for i in range(len(ends))]
    big = [ends[i] for i, g in enumerate(gaps) if g >= 85 and ends[i] < total - 5]
    if len(big) >= n_groups - 1:
        return [0.0] + big[: n_groups - 1], gaps
    return None, gaps


def proportional_marks(total: float, sizes: list[int]):
    """无清晰停顿：按题数权重把时长切成 n 组。"""
    cum = np.cumsum(sizes)
    return [round(total * c / cum[-1]) for c in [0] + list(cum[:-1])]


def main():
    mapping = json.loads((AUDIO_DIR / "mapping.json").read_text())
    cet6_files = {v for k, v in mapping.items() if k.startswith("CET6-")}
    unique_files = sorted(set(mapping.values()))
    by_file = {}
    for name in unique_files:
        path = AUDIO_DIR / name
        if not path.is_file():
            continue
        sizes = GROUP_SIZES["cet6" if name in cet6_files else "cet4"]
        n_groups = len(sizes)
        rms, total, hop = load_rms(path)
        ends = [e for s, e in silence_ends(rms, hop) if e < total - 5]
        marks, gaps = precise_marks(ends, total, n_groups)
        method = "静音精确定位" if marks else "题数比例估算"
        if not marks:
            marks = [float(x) for x in proportional_marks(total, sizes)]
        by_file[name] = marks
        print(f"{name}  {total:.0f}s  {method}  {n_groups}组")
        print("   组起点:", " ".join(f"{int(m)}" for m in marks))

    result = {}
    for key, name in mapping.items():
        if name in by_file:
            result[key] = [int(m) for m in by_file[name]]
    (AUDIO_DIR / "marks.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"\n已写出 {AUDIO_DIR / 'marks.json'}，覆盖 {len(result)} 个 key")


if __name__ == "__main__":
    main()
