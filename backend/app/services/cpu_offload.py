"""把耗时 CPU 放到子进程，避免占住 API 进程的 GIL，拖死其它页面。

线程池不够：纯 Python / 持 GIL 的解析仍会让事件循环轮不上。
子进程有自己的解释器。接口、列表、轮询留在本进程。

``GF_CPU_OFFLOAD=thread`` 可退回线程（测试或子进程起不来时）。
"""

from __future__ import annotations

import asyncio
import functools
import logging
import multiprocessing
import os
import pickle
from concurrent.futures import BrokenExecutor, ProcessPoolExecutor
from typing import Any, Callable

logger = logging.getLogger("gf.cpu")

_POOL: ProcessPoolExecutor | None = None
_WORKERS = max(1, min(2, int(os.environ.get("GF_CPU_WORKERS") or "2")))


def _use_process() -> bool:
    return os.environ.get("GF_CPU_OFFLOAD", "process").strip().lower() != "thread"


def _pool() -> ProcessPoolExecutor:
    global _POOL
    if _POOL is None:
        ctx = multiprocessing.get_context("spawn")
        _POOL = ProcessPoolExecutor(max_workers=_WORKERS, mp_context=ctx)
    return _POOL


def shutdown_cpu_offload() -> None:
    """进程退出时停子进程。不等待正在跑的活，避免关服务卡住。"""
    global _POOL
    pool = _POOL
    _POOL = None
    if pool is None:
        return
    pool.shutdown(wait=False, cancel_futures=True)


def _probe_add(a: int, b: int) -> int:
    """供测试确认子进程调用能往返。"""
    return a + b


async def _in_thread(fn: Callable[..., Any], args: tuple, kwargs: dict) -> Any:
    return await asyncio.to_thread(functools.partial(fn, *args, **kwargs))


async def run_cpu(fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Any:
    """执行可 pickle 的顶层函数。失败则退回线程，不让生成因此中断。

    调用方若持有数据库会话，应先 commit，避免长计算占着写锁。
    """
    if not _use_process():
        return await _in_thread(fn, args, kwargs)

    loop = asyncio.get_running_loop()
    bound = functools.partial(fn, *args, **kwargs)
    try:
        pickle.dumps(bound)
    except (pickle.PicklingError, TypeError, AttributeError) as exc:
        logger.warning("cpu offload 参数无法进子进程，改走线程: %s", exc)
        return await _in_thread(fn, args, kwargs)
    try:
        return await loop.run_in_executor(_pool(), bound)
    except BrokenExecutor:
        logger.exception("cpu offload 子进程中断，重建后再试一次")
        shutdown_cpu_offload()
        try:
            return await loop.run_in_executor(_pool(), bound)
        except Exception:  # noqa: BLE001
            logger.exception("cpu offload 重建后仍失败，改走线程")
            return await _in_thread(fn, args, kwargs)
