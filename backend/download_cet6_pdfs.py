"""下载六级真题 PDF 到 data/exam/papers/raw_*.pdf。

主源 jsDelivr CDN（快），失败自动切 GitHub 分块下载（稳）。
GitHub API 仅用于列文件名。已下载文件自动跳过，可重复运行。
用法:
  python download_cet6_pdfs.py <github_token>
"""
import json
import os
import sys
import time
import urllib.request

REPO_API = "https://api.github.com/repos/ShepiTT/CET_practice_questions/contents/data?per_page=100"
CDN = "https://cdn.jsdelivr.net/gh/ShepiTT/CET_practice_questions/data/"
PAPERS_DIR = os.path.join(os.path.dirname(__file__), "data", "exam", "papers")
CHUNK = 512 * 1024


def fetch_cdn(name, dest):
    data = urllib.request.urlopen(CDN + name, timeout=30).read()
    if len(data) < 1024:
        raise RuntimeError(f"文件过小 {len(data)}")
    with open(dest, "wb") as fp:
        fp.write(data)


def fetch_github(url, token, dest):
    req = urllib.request.Request(
        url, headers={"Authorization": "Bearer " + token, "Range": "bytes=0-0"}
    )
    resp = urllib.request.urlopen(req, timeout=20)
    total = int(resp.headers["Content-Range"].split("/")[-1])
    resp.close()

    tmp = dest + ".part"
    with open(tmp, "wb") as fp:
        pos = 0
        while pos < total:
            end = min(pos + CHUNK - 1, total - 1)
            chunk = None
            for attempt in range(4):
                try:
                    r = urllib.request.Request(
                        url,
                        headers={
                            "Authorization": "Bearer " + token,
                            "Range": f"bytes={pos}-{end}",
                        },
                    )
                    chunk = urllib.request.urlopen(r, timeout=30).read()
                    break
                except Exception:
                    time.sleep(1 + attempt)
            if not chunk:
                raise RuntimeError(f"分块失败 {pos}-{end}")
            fp.write(chunk)
            pos += len(chunk)
    if os.path.getsize(tmp) != total:
        raise RuntimeError(f"大小不符 {os.path.getsize(tmp)} != {total}")
    os.replace(tmp, dest)


def main(token):
    req = urllib.request.Request(REPO_API, headers={"Authorization": "Bearer " + token})
    d = json.load(urllib.request.urlopen(req, timeout=20))
    c6 = [f for f in d if "CET6" in f["name"] and f["name"].endswith(".pdf")]
    print("找到 CET6 PDF:", len(c6), flush=True)
    os.makedirs(PAPERS_DIR, exist_ok=True)
    ok = fail = 0
    for f in c6:
        name = f["name"]
        dest = os.path.join(PAPERS_DIR, "raw_" + name)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            ok += 1
            continue
        try:
            try:
                fetch_cdn(name, dest)
                print("OK-CDN", name, flush=True)
            except Exception:
                fetch_github(f["download_url"], token, dest)
                print("OK-GH", name, flush=True)
            ok += 1
        except Exception as e:
            print("FAIL", name, str(e)[:80], flush=True)
            fail += 1
    print("下载完成: 成功", ok, "失败", fail, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
