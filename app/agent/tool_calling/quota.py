"""Durable fixed-window quotas. Reserve turns atomically, charge actual requests."""
import hashlib
import logging
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import delete, select

from app.persistence import ModelQuotaLeaseRow as Lease
from app.persistence import ModelQuotaRow as Counter

quota_context = ContextVar("native_quota_controller", default=None)
client_network = ContextVar("native_client_network", default="unknown")
_LOCK = threading.RLock()
logger = logging.getLogger(__name__)


class SqlQuotaStore:
    def __init__(self, sessions, clock=time.time):
        self.sessions, self.clock = sessions, clock

    @contextmanager
    def transaction(self):
        with _LOCK, self.sessions() as db:
            try:
                if db.get_bind().dialect.name == "sqlite":
                    db.connection().exec_driver_sql("BEGIN IMMEDIATE")
                yield db
                db.commit()
            except Exception:
                db.rollback()
                raise

    def keys(self, subject, cfg):
        bucket = int(self.clock() // cfg.native_quota_window_seconds)
        suffix = f"{cfg.native_quota_window_seconds}:{bucket}"
        keys = {"account": hashlib.sha256(f"account:{subject}:{suffix}".encode()).hexdigest(),
                "global": hashlib.sha256(f"global:{suffix}".encode()).hexdigest()}
        return keys, (bucket + 1) * cfg.native_quota_window_seconds

    def locked_rows(self, db, keys):
        dialect = db.get_bind().dialect.name
        if dialect == "postgresql":
            from sqlalchemy.dialects.postgresql import insert
        elif dialect == "sqlite":
            from sqlalchemy.dialects.sqlite import insert
        else:
            raise ValueError("unsupported_quota_database")
        rows = {}
        for key in sorted(keys):
            db.execute(insert(Counter).values(id=key, used=0, known_cost=0, unknown_cost_requests=0)
                       .on_conflict_do_nothing(index_elements=["id"]))
            rows[key] = db.scalar(select(Counter).where(Counter.id == key).with_for_update())
        return rows

    def reserve(self, subject, cfg):
        keys, resets = self.keys(subject, cfg)
        now = self.clock()
        with self.transaction() as db:
            rows = self.locked_rows(db, keys.values())
            db.execute(delete(Lease).where(Lease.expires_at <= now))
            available, unreserved = [], []
            for kind, limit in (("account", cfg.native_account_calls_per_window), ("global", cfg.native_global_calls_per_window)):
                row = rows[keys[kind]]
                held = sum(db.scalars(select(Lease.remaining).where(Lease.counter_id == row.id, Lease.expires_at > now)))
                available.append(limit - row.used - held)
                unreserved.append(limit - row.used)
            cap = cfg.native_global_cost_per_window_usd
            if cap is not None and rows[keys["global"]].known_cost >= cap:
                available.append(0)
            count = min(*available, cfg.agent_max_rounds + cfg.llm_max_retries + 1)
            if count < 2:
                if all(value >= 2 for value in unreserved) and not (cap is not None and rows[keys["global"]].known_cost >= cap):
                    return None, {"limited": True, "reason": "concurrent_requests", "retry_after_seconds": 5}
                logger.warning("native_quota_limit account_available=%s global_available=%s", available[0], available[1])
                return None, {"limited": True, "resets_at": datetime.fromtimestamp(resets, UTC).isoformat(),
                              "reason": "global_cost" if cap is not None and rows[keys["global"]].known_cost >= cap else
                              "account_requests" if available[0] < 2 else "global_requests",
                              "retry_after_seconds": max(1, int(resets - now) + 1)}
            lease_ids = []
            for key in sorted(keys.values()):
                lease_id = uuid4().hex
                lease_ids.append(lease_id)
                db.add(Lease(id=lease_id, counter_id=key, remaining=count,
                             expires_at=now + cfg.agent_turn_timeout + 60))
        return Reservation(self, count, lease_ids, list(keys.values())), {"limited": False}


class Reservation:
    def __init__(self, store, remaining, lease_ids, counter_ids):
        self.store, self.remaining = store, remaining
        self.lease_ids, self.counter_ids = lease_ids, counter_ids

    def consume(self):
        if self.remaining <= 0:
            return False
        with self.store.transaction() as db:
            rows = self.store.locked_rows(db, self.counter_ids)
            leases = list(db.scalars(select(Lease).where(Lease.id.in_(self.lease_ids)).with_for_update()))
            if len(leases) != 2 or any(lease.remaining <= 0 or lease.expires_at <= self.store.clock() for lease in leases):
                return False
            for lease in leases:
                lease.remaining -= 1
                rows[lease.counter_id].used += 1
        self.remaining -= 1
        return True

    def record_cost(self, cost):
        with self.store.transaction() as db:
            rows = self.store.locked_rows(db, self.counter_ids)
            for row in rows.values():
                if cost is None:
                    row.unknown_cost_requests += 1
                else:
                    row.known_cost += cost

    def close(self):
        with self.store.transaction() as db:
            self.store.locked_rows(db, self.counter_ids)
            db.execute(delete(Lease).where(Lease.id.in_(self.lease_ids)))


class QuotaController:
    def __init__(self, store, subject):
        self.store, self.subject = store, subject

    def reserve(self, cfg):
        return self.store.reserve(self.subject, cfg)


def cli_controller():
    """Stable local identity/database; /reset or restarting CLI does not replenish usage."""
    import getpass
    import socket
    from pathlib import Path

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    directory = Path(__file__).resolve().parents[3] / "data"
    directory.mkdir(exist_ok=True)
    engine = create_engine("sqlite:///" + (directory / "cli_model_usage.sqlite3").as_posix(),
                           connect_args={"check_same_thread": False})
    Counter.__table__.create(engine, checkfirst=True)
    Lease.__table__.create(engine, checkfirst=True)
    identity = "cli:" + getpass.getuser() + ":" + socket.gethostname()
    return QuotaController(SqlQuotaStore(sessionmaker(engine, expire_on_commit=False)), identity), engine
