"""计算结果缓存（C08 / 任务三增强版）。

以「计算类型 + 入参」的稳定哈希作为键，对纯函数式计算结果做内存缓存，
命中 O(1)，避免重复计算的 CPU 开销。入参必须可 JSON 序列化。

任务三增强要点：
    - **线程安全**：使用 ``RLock`` 保护内部存储，多线程并发访问无竞态
    - **命中率统计**：自动累计 hits / misses / evictions，可定期打印调优
    - **按分类失效**：``put`` 可选 ``category`` 参数（如 ``"material"`` / ``"calculation"``），
      ``invalidate(category)`` 可定向失效一类缓存（材料库更新时仅清材料相关）
    - **TTL 过期**：默认 5 分钟，避免材料库更新后旧缓存持续存在
    - **向后兼容**：保留 ``make_cache_key`` / ``default_cache`` / ``CalcCache`` 旧 API

典型用法::

    from core.calc_cache import make_cache_key, default_cache

    cache_key = make_cache_key(calc_type, params)
    cached = default_cache.get(cache_key)
    if cached is not None:
        return cached
    result = expensive_calc(params)
    default_cache.put(cache_key, result, category="calculation")

    # 材料库更新后定向失效
    default_cache.invalidate(category="material")

    # 打印命中率统计
    print(default_cache.stats())
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from typing import Any, Optional


logger = logging.getLogger(__name__)

# 默认 TTL：5 分钟（300 秒）。材料库更新后最长 5 分钟自动失效。
DEFAULT_TTL_SEC = 300

# 默认最大缓存条目数（按计算类型平均 50 项 × 10 类 ≈ 500）
DEFAULT_MAX_SIZE = 512


def make_cache_key(calc_type: Any, params: dict) -> str:
    """由计算类型与入参生成稳定的 32 位缓存键。

    兼容枚举类型（``CalcType.X``）与字符串。``params`` 必须可 JSON 序列化，
    不可序列化的对象会通过 ``default=str`` 退化为字符串表示。
    """
    ct = calc_type.value if hasattr(calc_type, "value") else str(calc_type)
    payload = json.dumps(params, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(f"{ct}|{payload}".encode("utf-8")).hexdigest()[:32]


class CalcCache:
    """有界 + TTL 计算结果缓存（FIFO 淘汰 + 过期失效 + 线程安全 + 命中率统计）。

    线程安全说明：
        - 所有读写操作在 ``RLock`` 保护下进行，避免并发导致 dict 迭代异常
        - ``RLock`` 允许同一线程内重入（``invalidate`` 内部调用 ``purge_expired``）

    命中率统计：
        - ``get(key)`` 命中 → ``stats["hits"] += 1``
        - ``get(key)`` 未命中 → ``stats["misses"] += 1``
        - ``put`` 触发 FIFO 淘汰 → ``stats["evictions"] += 1``
        - ``stats()`` 返回 ``hit_rate`` 字段（命中数 / (命中+未命中)）

    分类失效：
        - ``put(key, value, category="material")`` 时记录分类
        - ``invalidate(category="material")`` 仅清该分类的所有条目
        - ``invalidate()`` 清空全部
    """

    def __init__(
        self,
        max_size: int = DEFAULT_MAX_SIZE,
        ttl_sec: float = DEFAULT_TTL_SEC,
        enable_stats: bool = True,
    ) -> None:
        self._max_size = max_size
        self._ttl_sec = ttl_sec
        # value 包装为 (value, expire_at_timestamp, category)
        self._store: dict[str, tuple[Any, float, Optional[str]]] = {}
        self._lock = threading.RLock()
        self._enable_stats = enable_stats
        self._stats = {
            "hits": 0,
            "misses": 0,
            "puts": 0,
            "evictions": 0,
            "invalidations": 0,
        }

    # ------------------------------------------------------------------
    # 基础读写
    # ------------------------------------------------------------------

    def get(self, key: str) -> Any:
        """读取缓存。命中返回值，未命中或过期返回 ``None``。

        过期项惰性清理：get 时检测到过期则移除，避免后台线程。
        """
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self._record_miss()
                return None
            value, expire_at, _category = entry
            # TTL 检查：过期则视为未命中并清理
            if self._ttl_sec > 0 and time.monotonic() > expire_at:
                self._store.pop(key, None)
                self._record_miss()
                return None
            self._record_hit()
            return value

    def put(self, key: str, value: Any, category: Optional[str] = None) -> None:
        """写入缓存。

        参数:
            key: 缓存键（建议通过 ``make_cache_key`` 生成）
            value: 缓存值（任意可 pickle 的对象）
            category: 可选分类标签，用于 ``invalidate(category=...)`` 定向失效

        FIFO 淘汰策略：缓存满时淘汰最早写入的条目（非 LRU，但实现简单且足够）。
        """
        with self._lock:
            # 容量检查：满了才淘汰（覆盖更新不触发淘汰）
            if key not in self._store and len(self._store) >= self._max_size:
                try:
                    oldest = next(iter(self._store))
                    del self._store[oldest]
                    if self._enable_stats:
                        self._stats["evictions"] += 1
                except StopIteration:
                    pass

            expire_at = (
                (time.monotonic() + self._ttl_sec)
                if self._ttl_sec > 0
                else float("inf")
            )
            self._store[key] = (value, expire_at, category)
            if self._enable_stats:
                self._stats["puts"] += 1

    # ------------------------------------------------------------------
    # 失效与清理
    # ------------------------------------------------------------------

    def invalidate(self, category: Optional[str] = None) -> int:
        """失效缓存。

        参数:
            category: 指定分类时仅清该分类的条目；``None`` 清空全部

        返回: 实际清理的条目数
        """
        with self._lock:
            if category is None:
                count = len(self._store)
                self._store.clear()
                if self._enable_stats:
                    self._stats["invalidations"] += count
                return count

            # 按分类清理
            keys_to_remove = [
                k for k, (_, _, cat) in self._store.items() if cat == category
            ]
            for k in keys_to_remove:
                self._store.pop(k, None)
            if self._enable_stats:
                self._stats["invalidations"] += len(keys_to_remove)
            return len(keys_to_remove)

    def clear(self) -> None:
        """清空全部缓存（``invalidate(None)`` 的别名，向后兼容）。"""
        self.invalidate(None)

    def purge_expired(self) -> int:
        """主动清理所有过期项，返回清理数量（可选的维护调用）。"""
        with self._lock:
            if self._ttl_sec <= 0:
                return 0
            now = time.monotonic()
            expired_keys = [
                k for k, (_, exp, _cat) in self._store.items() if now > exp
            ]
            for k in expired_keys:
                self._store.pop(k, None)
            return len(expired_keys)

    # ------------------------------------------------------------------
    # 统计
    # ------------------------------------------------------------------

    def stats(self) -> dict:
        """返回缓存命中率统计快照。

        返回::

            {
                "size": 当前缓存条目数,
                "max_size": 最大容量,
                "hits": 命中次数,
                "misses": 未命中次数,
                "puts": 写入次数,
                "evictions": FIFO 淘汰次数,
                "invalidations": 主动失效次数,
                "hit_rate": 命中率（0.0 ~ 1.0）,
            }
        """
        with self._lock:
            hits = self._stats["hits"]
            misses = self._stats["misses"]
            total = hits + misses
            return {
                "size": len(self._store),
                "max_size": self._max_size,
                "hits": hits,
                "misses": misses,
                "puts": self._stats["puts"],
                "evictions": self._stats["evictions"],
                "invalidations": self._stats["invalidations"],
                "hit_rate": (hits / total) if total > 0 else 0.0,
            }

    def reset_stats(self) -> None:
        """重置统计计数器（不影响缓存内容）。"""
        with self._lock:
            self._stats = {
                "hits": 0,
                "misses": 0,
                "puts": 0,
                "evictions": 0,
                "invalidations": 0,
            }

    # ------------------------------------------------------------------
    # 兼容方法
    # ------------------------------------------------------------------

    def __contains__(self, key: str) -> bool:
        """注意：``in`` 检查不会清理过期项，请优先使用 ``get()``"""
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return False
            if self._ttl_sec > 0 and time.monotonic() > entry[1]:
                return False
            return True

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    def _record_hit(self) -> None:
        if self._enable_stats:
            self._stats["hits"] += 1

    def _record_miss(self) -> None:
        if self._enable_stats:
            self._stats["misses"] += 1


# 进程级默认缓存实例（TTL 5 分钟，启用统计）
default_cache = CalcCache()


__all__ = [
    "CalcCache",
    "make_cache_key",
    "default_cache",
    "DEFAULT_TTL_SEC",
    "DEFAULT_MAX_SIZE",
]
