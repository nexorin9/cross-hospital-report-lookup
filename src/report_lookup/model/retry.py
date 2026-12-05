"""指数退避重试（任务 39）。

对照参考实现 `resilience.py:59 retry` / `:144 async_retry`：
可重试错误指数退避（base * 2^n）+ 抖动上限，最多 max_attempts 次。
只重试 error.retryable 为 True 的 ModelCallError；不可重试直接抛。
提供同步与异步两个入口，sleep 函数可注入（测试里用假时钟，不真睡）。
"""

from __future__ import annotations

import asyncio
import random
from typing import Awaitable, Callable, Optional, TypeVar

from .errors import ModelCallError

T = TypeVar("T")


def backoff_delay(attempt: int, base: float = 0.01, cap: float = 1.0, jitter: float = 0.0) -> float:
    """第 attempt 次失败后的等待秒数（attempt 从 0 计）。"""
    delay = min(base * (2 ** attempt), cap)
    if jitter:
        delay += random.uniform(0, min(jitter, delay))
    return delay


def retry_sync(
    fn: Callable[[], T],
    max_attempts: int = 3,
    base: float = 0.01,
    cap: float = 1.0,
    sleeper: Optional[Callable[[float], None]] = None,
) -> Tuple[Optional[T], int, Optional[ModelCallError]]:
    """同步重试。返回 (result, attempts_used, last_error)。

    attempts_used 是实际调用次数（含首次），上限 max_attempts。
    """
    sleep = sleeper or (lambda seconds: None)  # 默认不真睡，测试更快；gateway 注入 time.sleep
    last_error: Optional[ModelCallError] = None
    for attempt in range(max_attempts):
        try:
            return fn(), attempt + 1, None
        except ModelCallError as exc:
            last_error = exc
            if not exc.retryable:
                return None, attempt + 1, exc
            if attempt < max_attempts - 1:
                sleep(backoff_delay(attempt, base, cap))
    return None, max_attempts, last_error


async def retry_async(
    fn: Callable[[], Awaitable[T]],
    max_attempts: int = 3,
    base: float = 0.01,
    cap: float = 1.0,
    sleeper: Optional[Callable[[float], Awaitable[None]]] = None,
) -> Tuple[Optional[T], int, Optional[ModelCallError]]:
    """异步重试（与 retry_sync 同语义）。"""
    async def default_sleep(seconds: float) -> None:
        await asyncio.sleep(seconds)

    sleep = sleeper or default_sleep
    last_error: Optional[ModelCallError] = None
    for attempt in range(max_attempts):
        try:
            return await fn(), attempt + 1, None
        except ModelCallError as exc:
            last_error = exc
            if not exc.retryable:
                return None, attempt + 1, exc
            if attempt < max_attempts - 1:
                await sleep(backoff_delay(attempt, base, cap))
    return None, max_attempts, last_error
