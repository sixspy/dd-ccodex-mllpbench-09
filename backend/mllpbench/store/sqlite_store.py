"""SQLite 访问。

同步 FastAPI 端点跑在线程池里，多个请求会同时碰数据库。这里为**每个线程**
各开一条连接，并启用 WAL + ``synchronous=NORMAL`` + ``busy_timeout``：

* WAL 下读不阻塞写、写不阻塞读，读多写少的接口机能并发；
* 写仍由 SQLite 串行化，但 ``NORMAL`` 同步级别免去每次提交的 fsync，
  从而把高频撕裂压测下单次拒收的耗时压到预算内；
* ``busy_timeout`` 让并发写在短时竞争时自动重试，而不是抛错崩溃。
"""

from __future__ import annotations

import sqlite3
import threading
from collections import deque
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


class LatencyWindow:
    """进程内拒收延迟滑动窗口（运维遥测，不落库、不进拒收热路径的写事务）。"""

    def __init__(self, maxlen: int = 4000) -> None:
        self._samples: deque[float] = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def add(self, duration_ms: float) -> None:
        with self._lock:
            self._samples.append(float(duration_ms))

    def snapshot(self) -> list[float]:
        with self._lock:
            return list(self._samples)


class SqliteStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._all_conns: list[sqlite3.Connection] = []
        self._registry_lock = threading.Lock()
        # 单进程内的写串行锁：WAL 下写本来就串行，但 SQLite 的 busy 退避会
        # 按毫秒级 sleep 重试，高并发时把单次耗时抬到百毫秒。用应用级锁排队
        # 代替退避，让每次写在亚毫秒内完成，median 延迟稳定压在预算内。
        self._write_lock = threading.Lock()
        self.latency = LatencyWindow()

    def _new_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            str(self.db_path),
            check_same_thread=False,
            timeout=30,
            isolation_level=None,  # 自己管事务边界
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 30000")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("PRAGMA wal_autocheckpoint = 1000")
        with self._registry_lock:
            self._all_conns.append(conn)
        return conn

    def connect(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = self._new_conn()
            self._local.conn = conn
        return conn

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        # autocommit 模式：单条写语句自带隐式提交，用写锁排队避免 busy 退避。
        with self._write_lock:
            return self.connect().execute(sql, params)

    def fetchone(self, sql: str, params: tuple[Any, ...] = ()) -> dict | None:
        row = self.connect().execute(sql, params).fetchone()
        return dict(row) if row else None

    def fetchall(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict]:
        rows = self.connect().execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """单次原子事务：落册 / 拒收 / 冻结 / 计数全成或全败。"""
        with self._write_lock:
            conn = self.connect()
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
                conn.execute("COMMIT")
            except BaseException:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise

    def close(self) -> None:
        with self._registry_lock:
            conns = list(self._all_conns)
            self._all_conns.clear()
        for conn in conns:
            try:
                conn.close()
            except sqlite3.Error:
                pass
        self._local = threading.local()
