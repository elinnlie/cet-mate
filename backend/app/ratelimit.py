"""极简内存限流：单进程滑动窗口，够用且不引依赖。

注意：多 worker 部署时每个进程各算各的，想跨进程精确限流要换 Redis。
本项目固定 1 个 worker，所以够用。
"""
import time
from collections import defaultdict, deque
from threading import Lock

_hits: dict[str, deque] = defaultdict(deque)
_lock = Lock()
_MAX_KEYS = 20000


def _sweep(now: float, window: int) -> None:
    if len(_hits) <= _MAX_KEYS:
        return
    for key in [k for k, q in _hits.items() if not q or now - q[-1] > window]:
        _hits.pop(key, None)


def _trim(queue: deque, now: float, window: int) -> None:
    while queue and now - queue[0] > window:
        queue.popleft()


def count(key: str, window: int) -> int:
    now = time.time()
    with _lock:
        queue = _hits.get(key)
        if not queue:
            return 0
        _trim(queue, now, window)
        return len(queue)


def record(key: str) -> None:
    with _lock:
        _hits[key].append(time.time())


def too_many(key: str, limit: int, window: int) -> bool:
    """记录一次访问。返回 True 表示已超限（本次不计数）。"""
    now = time.time()
    with _lock:
        _sweep(now, window)
        queue = _hits[key]
        _trim(queue, now, window)
        if len(queue) >= limit:
            return True
        queue.append(now)
        return False


def reset(key: str) -> None:
    with _lock:
        _hits.pop(key, None)
