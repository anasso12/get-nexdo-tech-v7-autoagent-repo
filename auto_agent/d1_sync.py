#!/usr/bin/env python3
"""Durable incremental synchronization & verification for Cloudflare D1 (`nexdo-catalog`)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

try:
    from auto_agent import d1_catalog
except ImportError:
    import d1_catalog

ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = ROOT / "auto_agent" / "state"
LOCK_FILE = ROOT / ".nexdo-cache" / "d1-sync.lock"
WRANGLER_CONFIG = ROOT / "wrangler.jsonc"
EXPECTED_DB_NAME = "nexdo-catalog"
EXPECTED_DB_ID = "8161d7f1-96de-4770-a583-40c1081200ff"
DEFAULT_BATCH_SIZE = 80
MAX_SQL_STATEMENT_BYTES = 95_000
MAX_RETRIES = 3
DAILY_WRITE_LIMIT = 100_000
DAILY_READ_LIMIT = 5_000_000

RunnerFn = Callable[[list[str]], tuple[int, str, str]]


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _utc_day() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def row_digest(table: str, row: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 content digest for change detection."""
    payload = json.dumps({"table": table, "row": row}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.stem}-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def _read_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.is_file():
        return dict(default)
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
        return parsed if isinstance(parsed, dict) else dict(default)
    except (OSError, ValueError):
        return dict(default)


def has_d1_binding(wrangler_path: Path = WRANGLER_CONFIG) -> bool:
    """Verify Wrangler config explicitly binds target `nexdo-catalog` D1 database."""
    if not wrangler_path.is_file():
        return False
    try:
        cfg = json.loads(wrangler_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    for db in cfg.get("d1_databases") or []:
        if (
            isinstance(db, dict)
            and db.get("binding") == "DB"
            and db.get("database_name") == EXPECTED_DB_NAME
            and db.get("database_id") == EXPECTED_DB_ID
        ):
            return True
    return False


def _default_runner(cmd: list[str]) -> tuple[int, str, str]:
    env = dict(os.environ)
    env.setdefault("CI", "true")
    env.setdefault("WRANGLER_SEND_METRICS", "false")
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env=env, timeout=180)
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def _is_transient_error(output: str) -> bool:
    low = output.lower()
    return any(
        tok in low
        for tok in ("429", "502", "503", "504", "timeout", "timed out", "econnreset", "network", "busy", "locked", "rate limit")
    )


def _run_with_backoff(cmd: list[str], runner: RunnerFn, sleep_fn: Callable[[float], None] = time.sleep) -> tuple[int, str, str]:
    """Execute command with bounded exponential backoff on transient failures only."""
    for attempt in range(MAX_RETRIES + 1):
        rc, out, err = runner(cmd)
        if rc == 0:
            return rc, out, err
        combined = f"{out}\n{err}"
        if attempt >= MAX_RETRIES or not _is_transient_error(combined):
            return rc, out, err
        sleep_fn(min(16.0, float(2 ** (attempt + 1))))
    return 1, "", "Exhausted retries"


def _parse_wrangler_json(raw: str) -> list[dict[str, Any]]:
    """Parse JSON array from `wrangler d1 execute --json` stdout."""
    text = (raw or "").strip()
    if not text:
        return []
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end <= start:
        start_obj = text.find("{")
        if start_obj != -1:
            parsed = json.loads(text[start_obj:])
            return [parsed] if isinstance(parsed, dict) else []
        return []
    parsed = json.loads(text[start : end + 1])
    return parsed if isinstance(parsed, list) else []


def _extract_meta_totals(entries: list[dict[str, Any]]) -> tuple[int, int, int]:
    """Return (rows_read, rows_written, max_size_after_bytes) from Wrangler JSON responses."""
    reads = 0
    writes = 0
    size_bytes = 0
    for item in entries:
        if not isinstance(item, dict):
            continue
        meta = item.get("meta") if isinstance(item.get("meta"), dict) else {}
        reads += int(meta.get("rows_read") or 0)
        writes += int(meta.get("rows_written") or 0)
        size_bytes = max(size_bytes, int(meta.get("size_after") or 0))
    return reads, writes, size_bytes


def _exec_sql(
    sql: str | None = None,
    sql_file: Path | None = None,
    wrangler_path: Path = WRANGLER_CONFIG,
    runner: RunnerFn = _default_runner,
) -> tuple[list[dict[str, Any]], int, int, int]:
    """Execute remote D1 SQL statement or file via Wrangler CLI."""
    cmd = [
        "npx",
        "--yes",
        "wrangler@4",
        "d1",
        "execute",
        EXPECTED_DB_NAME,
        "--remote",
        "--json",
        "--config",
        str(wrangler_path),
    ]
    if sql_file is not None:
        cmd.extend(["--file", str(sql_file)])
    elif sql is not None:
        cmd.extend(["--command", sql])
    else:
        raise ValueError("Either sql or sql_file is required")

    rc, out, err = _run_with_backoff(cmd, runner)
    if rc != 0:
        raise RuntimeError(f"Wrangler D1 execute failed (exit {rc}): {(err or out).strip()[:400]}")
    entries = _parse_wrangler_json(out)
    for item in entries:
        if item.get("success") is False:
            raise RuntimeError(f"D1 execution returned success=false: {str(item)[:400]}")
    reads, writes, size_bytes = _extract_meta_totals(entries)
    return entries, reads, writes, size_bytes


class SyncLock:
    """Exclusive PID lock preventing concurrent D1 synchronization writes."""

    def __init__(self, lock_path: Path = LOCK_FILE):
        self.lock_path = lock_path
        self._acquired = False

    def __enter__(self) -> "SyncLock":
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise RuntimeError(f"Concurrent D1 sync already active ({self.lock_path})") from exc
        try:
            os.write(fd, f"{os.getpid()}\n{_utc_now()}\n".encode("ascii"))
        finally:
            os.close(fd)
        self._acquired = True
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._acquired and self.lock_path.exists():
            try:
                self.lock_path.unlink()
            except OSError:
                pass


def reconcile_migrations(
    wrangler_path: Path = WRANGLER_CONFIG,
    runner: RunnerFn = _default_runner,
) -> dict[str, Any]:
    """Initialize Wrangler `d1_migrations` tracking cleanly against existing IF NOT EXISTS schema."""
    cmd = [
        "npx",
        "--yes",
        "wrangler@4",
        "d1",
        "migrations",
        "apply",
        EXPECTED_DB_NAME,
        "--remote",
        "--config",
        str(wrangler_path),
    ]
    rc, out, err = _run_with_backoff(cmd, runner)
    if rc != 0:
        raise RuntimeError(f"wrangler d1 migrations apply failed (exit {rc}): {(err or out).strip()[:500]}")
    entries, _, _, _ = _exec_sql(
        sql="SELECT name, applied_at FROM d1_migrations ORDER BY id;",
        wrangler_path=wrangler_path,
        runner=runner,
    )
    rows = entries[0].get("results", []) if entries else []
    return {
        "applied_migrations": [r.get("name") for r in rows if isinstance(r, dict)],
        "migration_rows": rows,
        "cli_output": (out or err).strip()[:500],
    }


def _build_change_list(
    apps: list[dict[str, str]],
    articles: list[dict[str, str]],
    checkpoint: dict[str, Any],
    force_full: bool = False,
) -> list[tuple[str, str, str, str]]:
    """Return list of (table, canonical_path, digest, sql_stmt) needing upsert."""
    prev_apps = checkpoint.get("apps") if isinstance(checkpoint.get("apps"), dict) else {}
    prev_articles = checkpoint.get("articles") if isinstance(checkpoint.get("articles"), dict) else {}
    pending: list[tuple[str, str, str, str]] = []

    for row in apps:
        digest = row_digest("apps", row)
        canon = row["canonical_path"]
        if force_full or prev_apps.get(canon) != digest:
            stmt = d1_catalog.render_app_upsert(row)
            if len(stmt.encode("utf-8")) > MAX_SQL_STATEMENT_BYTES:
                raise ValueError(f"App statement exceeds D1 100KB limit: {canon}")
            pending.append(("apps", canon, digest, stmt))

    for row in articles:
        digest = row_digest("articles", row)
        canon = row["canonical_path"]
        if force_full or prev_articles.get(canon) != digest:
            stmt = d1_catalog.render_article_upsert(row)
            if len(stmt.encode("utf-8")) > MAX_SQL_STATEMENT_BYTES:
                raise ValueError(f"Article statement exceeds D1 100KB limit: {canon}")
            pending.append(("articles", canon, digest, stmt))
    return pending


def _select_sample(apps: list[dict[str, str]], articles: list[dict[str, str]], sample_n: int) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Pick diverse sample rows spanning EN/FR/AR apps, games, and articles."""
    picked_apps: list[dict[str, str]] = []
    seen: set[str] = set()
    for vertical in ("pc", "mobile", "games", "ai-tools"):
        for loc in ("en", "fr", "ar"):
            match = next((r for r in apps if r["vertical"] == vertical and r["locale"] == loc and r["canonical_path"] not in seen), None)
            if match:
                picked_apps.append(match)
                seen.add(match["canonical_path"])
            if len(picked_apps) >= max(3, sample_n - 3):
                break
        if len(picked_apps) >= max(3, sample_n - 3):
            break
    picked_articles: list[dict[str, str]] = []
    for loc in ("en", "fr", "ar"):
        match = next((r for r in articles if r["locale"] == loc), None)
        if match and len(picked_apps) + len(picked_articles) < sample_n:
            picked_articles.append(match)
    return picked_apps, picked_articles


def _chunk_batches(items: list[tuple[str, str, str, str]], max_rows: int = DEFAULT_BATCH_SIZE) -> list[list[tuple[str, str, str, str]]]:
    """Split pending upserts into controlled batches bounded by row count & SQL byte size."""
    batches: list[list[tuple[str, str, str, str]]] = []
    cur: list[tuple[str, str, str, str]] = []
    cur_bytes = 0
    for item in items:
        stmt_bytes = len(item[3].encode("utf-8")) + 1
        if cur and (len(cur) >= max_rows or cur_bytes + stmt_bytes > 400_000):
            batches.append(cur)
            cur = []
            cur_bytes = 0
        cur.append(item)
        cur_bytes += stmt_bytes
    if cur:
        batches.append(cur)
    return batches


def verify_remote_state(
    expected_apps: list[dict[str, str]],
    expected_articles: list[dict[str, str]],
    wrangler_path: Path = WRANGLER_CONFIG,
    runner: RunnerFn = _default_runner,
) -> dict[str, Any]:
    """Query live remote D1 database for counts, uniqueness, storage, migrations, and missing paths."""
    sql = (
        "SELECT 'apps_count' AS k, COUNT(*) AS v, COUNT(DISTINCT canonical_path) AS u FROM apps "
        "UNION ALL SELECT 'articles_count', COUNT(*), COUNT(DISTINCT canonical_path) FROM articles;"
        "SELECT locale, vertical, COUNT(*) AS cnt FROM apps GROUP BY locale, vertical ORDER BY locale, vertical;"
        "SELECT locale, COUNT(*) AS cnt FROM articles GROUP BY locale ORDER BY locale;"
        "PRAGMA page_count; PRAGMA page_size;"
        "SELECT name FROM sqlite_master WHERE type='table' AND name='d1_migrations';"
        "SELECT canonical_path FROM apps;"
        "SELECT canonical_path FROM articles;"
    )
    entries, reads, writes, size_after = _exec_sql(sql=sql, wrangler_path=wrangler_path, runner=runner)

    summary_rows = entries[0].get("results", []) if len(entries) > 0 else []
    app_locale_vertical = entries[1].get("results", []) if len(entries) > 1 else []
    article_locale = entries[2].get("results", []) if len(entries) > 2 else []
    page_count_res = entries[3].get("results", [{}]) if len(entries) > 3 else [{}]
    page_size_res = entries[4].get("results", [{}]) if len(entries) > 4 else [{}]
    has_mig_table = bool(entries[5].get("results", []) if len(entries) > 5 else [])
    remote_app_paths = {r.get("canonical_path") for r in (entries[6].get("results", []) if len(entries) > 6 else []) if isinstance(r, dict)}
    remote_art_paths = {r.get("canonical_path") for r in (entries[7].get("results", []) if len(entries) > 7 else []) if isinstance(r, dict)}

    mig_rows: list[dict[str, Any]] = []
    if has_mig_table:
        mig_entries, m_reads, m_writes, _ = _exec_sql(
            sql="SELECT name FROM d1_migrations ORDER BY id;",
            wrangler_path=wrangler_path,
            runner=runner,
        )
        reads += m_reads
        writes += m_writes
        mig_rows = mig_entries[0].get("results", []) if mig_entries else []

    counts_map = {r["k"]: (int(r["v"]), int(r["u"])) for r in summary_rows if isinstance(r, dict) and "k" in r}
    apps_total, apps_unique = counts_map.get("apps_count", (0, 0))
    articles_total, articles_unique = counts_map.get("articles_count", (0, 0))
    page_count = int((page_count_res[0] if page_count_res else {}).get("page_count") or 0)
    page_size = int((page_size_res[0] if page_size_res else {}).get("page_size") or 4096)
    db_size_bytes = size_after or (page_count * page_size)

    expected_app_set = {r["canonical_path"] for r in expected_apps}
    expected_art_set = {r["canonical_path"] for r in expected_articles}
    missing_apps = sorted(expected_app_set - remote_app_paths)
    missing_articles = sorted(expected_art_set - remote_art_paths)

    return {
        "database_name": EXPECTED_DB_NAME,
        "database_id": EXPECTED_DB_ID,
        "apps_count": apps_total,
        "apps_unique_paths": apps_unique,
        "articles_count": articles_total,
        "articles_unique_paths": articles_unique,
        "apps_by_locale_vertical": app_locale_vertical,
        "articles_by_locale": article_locale,
        "database_size_bytes": db_size_bytes,
        "migrations_applied": [r.get("name") for r in mig_rows if isinstance(r, dict)],
        "missing_app_count": len(missing_apps),
        "missing_article_count": len(missing_articles),
        "missing_sample": (missing_apps + missing_articles)[:20],
        "reconciled": (len(missing_apps) == 0 and len(missing_articles) == 0 and apps_total == apps_unique and articles_total == articles_unique),
        "verify_rows_read": reads,
        "verify_rows_written": writes,
    }


def _update_status_usage(prev_status: dict[str, Any], reads: int, writes: int) -> dict[str, int | str]:
    today = _utc_day()
    usage = prev_status.get("daily_usage") if isinstance(prev_status.get("daily_usage"), dict) else {}
    if usage.get("date") != today:
        return {"date": today, "rows_read": reads, "rows_written": writes}
    return {
        "date": today,
        "rows_read": int(usage.get("rows_read") or 0) + reads,
        "rows_written": int(usage.get("rows_written") or 0) + writes,
    }


def sync_catalog(
    mode: str = "incremental",
    sample_n: int = 12,
    batch_size: int = DEFAULT_BATCH_SIZE,
    reconcile_mig: bool = False,
    verify: bool = True,
    state_dir: Path = STATE_DIR,
    site_dir: Path = d1_catalog.SITE,
    wrangler_path: Path = WRANGLER_CONFIG,
    lock_path: Path = LOCK_FILE,
    runner: RunnerFn = _default_runner,
) -> dict[str, Any]:
    """Run controlled D1 migration reconciliation, sample/incremental/full UPSERTs, and verification."""
    checkpoint_path = state_dir / "d1-sync-checkpoint.json"
    status_path = state_dir / "d1-sync-status.json"
    prev_status = _read_json(status_path, {})

    apps, articles = d1_catalog.collect_records(state_dir=state_dir, site_dir=site_dir)
    audit = d1_catalog.audit_export(apps, articles, site_dir=site_dir)
    if audit["problems"]:
        raise RuntimeError(f"Catalog audit failed with {len(audit['problems'])} errors: {audit['problems'][:5]}")

    if not has_d1_binding(wrangler_path):
        status_payload = {
            **prev_status,
            "status": "pre_merge_pending",
            "binding_configured": False,
            "pending_app_records": len(apps),
            "pending_article_records": len(articles),
            "updated_at": _utc_now(),
        }
        _atomic_write_json(status_path, status_payload)
        return status_payload

    total_reads = 0
    total_writes = 0
    migration_info: dict[str, Any] | None = None
    sample_verified: dict[str, Any] | None = None
    synced_rows = 0

    try:
        with SyncLock(lock_path):
            checkpoint = _read_json(checkpoint_path, {"version": 1, "apps": {}, "articles": {}})
            checkpoint.setdefault("apps", {})
            checkpoint.setdefault("articles", {})

            if reconcile_mig:
                migration_info = reconcile_migrations(wrangler_path=wrangler_path, runner=runner)

            if mode == "sample":
                s_apps, s_articles = _select_sample(apps, articles, sample_n)
                sample_stmts = [d1_catalog.render_app_upsert(r) for r in s_apps] + [d1_catalog.render_article_upsert(r) for r in s_articles]
                with tempfile.NamedTemporaryFile("w", suffix=".sql", encoding="utf-8", delete=False) as tf:
                    tf.write("\n".join(sample_stmts) + "\n")
                    tmp_sql = Path(tf.name)
                try:
                    _, r_cnt, w_cnt, _ = _exec_sql(sql_file=tmp_sql, wrangler_path=wrangler_path, runner=runner)
                    total_reads += r_cnt
                    total_writes += w_cnt
                finally:
                    tmp_sql.unlink(missing_ok=True)
                app_in = ",".join(d1_catalog.sql_quote(r["canonical_path"]) for r in s_apps)
                art_in = ",".join(d1_catalog.sql_quote(r["canonical_path"]) for r in s_articles)
                q_parts = []
                if app_in:
                    q_parts.append(f"SELECT canonical_path,locale,vertical,title,published_date FROM apps WHERE canonical_path IN ({app_in});")
                if art_in:
                    q_parts.append(f"SELECT canonical_path,locale,title,published_date FROM articles WHERE canonical_path IN ({art_in});")
                entries, q_reads, q_writes, _ = _exec_sql(sql="\n".join(q_parts), wrangler_path=wrangler_path, runner=runner)
                total_reads += q_reads
                total_writes += q_writes
                synced_rows = len(s_apps) + len(s_articles)
                sample_verified = {
                    "apps_sampled": len(s_apps),
                    "articles_sampled": len(s_articles),
                    "apps_returned": len(entries[0].get("results", [])) if s_apps and entries else 0,
                    "articles_returned": len(entries[1 if s_apps else 0].get("results", [])) if s_articles and entries else 0,
                }
            elif mode in ("full", "incremental"):
                pending = _build_change_list(apps, articles, checkpoint, force_full=(mode == "full"))
                usage_now = _update_status_usage(prev_status, 0, 0)
                if int(usage_now["rows_written"]) + len(pending) > DAILY_WRITE_LIMIT:
                    raise RuntimeError(
                        f"D1 Free daily write budget guard triggered: used={usage_now['rows_written']} + pending={len(pending)} > {DAILY_WRITE_LIMIT}"
                    )
                for batch in _chunk_batches(pending, max_rows=batch_size):
                    with tempfile.NamedTemporaryFile("w", suffix=".sql", encoding="utf-8", delete=False) as tf:
                        tf.write("\n".join(item[3] for item in batch) + "\n")
                        tmp_sql = Path(tf.name)
                    try:
                        _, b_reads, b_writes, _ = _exec_sql(sql_file=tmp_sql, wrangler_path=wrangler_path, runner=runner)
                        total_reads += b_reads
                        total_writes += b_writes
                    finally:
                        tmp_sql.unlink(missing_ok=True)
                    # Persist checkpoint only after confirmed Wrangler execution
                    for tbl, canon, digest, _ in batch:
                        checkpoint[tbl][canon] = digest
                    checkpoint["updated_at"] = _utc_now()
                    _atomic_write_json(checkpoint_path, checkpoint)
                    synced_rows += len(batch)

            remote_state = (
                verify_remote_state(apps, articles, wrangler_path=wrangler_path, runner=runner)
                if verify
                else {}
            )
            total_reads += int(remote_state.get("verify_rows_read") or 0)
            total_writes += int(remote_state.get("verify_rows_written") or 0)
            daily_usage = _update_status_usage(prev_status, total_reads, total_writes)

            status_payload = {
                "status": "synced" if remote_state.get("reconciled", True) else "incomplete",
                "binding_configured": True,
                "mode": mode,
                "synced_rows_this_run": synced_rows,
                "last_successful_sync": _utc_now() if not remote_state or remote_state.get("reconciled") else prev_status.get("last_successful_sync"),
                "last_error": None,
                "record_counts": {
                    "local_apps": len(apps),
                    "local_articles": len(articles),
                    "remote_apps": remote_state.get("apps_count", len(checkpoint.get("apps", {}))),
                    "remote_articles": remote_state.get("articles_count", len(checkpoint.get("articles", {}))),
                    "missing_apps": remote_state.get("missing_app_count", 0),
                    "missing_articles": remote_state.get("missing_article_count", 0),
                },
                "database_size_bytes": remote_state.get("database_size_bytes", prev_status.get("database_size_bytes", 0)),
                "migrations_applied": (migration_info or {}).get("applied_migrations") or remote_state.get("migrations_applied") or prev_status.get("migrations_applied", []),
                "daily_usage": daily_usage,
                "free_limits": {
                    "daily_writes_limit": DAILY_WRITE_LIMIT,
                    "daily_reads_limit": DAILY_READ_LIMIT,
                    "database_size_limit_bytes": 500 * 1024 * 1024,
                },
                "remote_details": remote_state,
                "sample_verified": sample_verified,
                "updated_at": _utc_now(),
            }
            _atomic_write_json(status_path, status_payload)
            return status_payload
    except Exception as exc:
        err_payload = {
            **prev_status,
            "status": "error",
            "binding_configured": True,
            "mode": mode,
            "last_error": str(exc),
            "updated_at": _utc_now(),
        }
        _atomic_write_json(status_path, err_payload)
        raise


def verify_live_deployment(base_url: str = "https://nexdo.tech", state_dir: Path = STATE_DIR) -> dict[str, Any]:
    """Verify real live production DB binding, routes, 301 redirect, and 404 before marking verified."""
    base = base_url.rstrip("/")
    status_path = state_dir / "d1-sync-status.json"
    prev_status = _read_json(status_path, {})

    def _fetch(url: str, follow: bool = True) -> tuple[int, dict[str, str], str]:
        class _NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None

        opener = urllib.request.build_opener() if follow else urllib.request.build_opener(_NoRedirect)
        req = urllib.request.Request(url, headers={"User-Agent": "NEXDO-D1-Verifier/1.0"})
        try:
            with opener.open(req, timeout=20) as resp:
                hdrs = {k.lower(): v for k, v in resp.headers.items()}
                return resp.status, hdrs, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as err:
            hdrs = {k.lower(): v for k, v in (err.headers.items() if err.headers else [])}
            return err.code, hdrs, err.read().decode("utf-8", "replace")

    h_code, h_hdrs, h_body = _fetch(f"{base}/_nexdo/d1-health", follow=False)
    if h_code != 200 or h_hdrs.get("x-nexdo-db") != "bound":
        raise RuntimeError(f"Live D1 health probe failed: status={h_code}, headers={h_hdrs}, body={h_body[:300]}")
    health = json.loads(h_body)
    if not health.get("ok") or not health.get("db_bound") or int(health.get("apps") or 0) <= 0:
        raise RuntimeError(f"Live D1 health returned invalid payload: {health}")

    redir_code, redir_hdrs, _ = _fetch(f"{base}/security-tools.html?verify=d1", follow=False)
    if redir_code != 301 or not str(redir_hdrs.get("location", "")).endswith("/security-tools?verify=d1"):
        raise RuntimeError(f"Live legacy 301 check failed: {redir_code} -> {redir_hdrs.get('location')}")

    miss_code, _, _ = _fetch(f"{base}/non-existent-d1-live-probe/", follow=False)
    if miss_code != 404:
        raise RuntimeError(f"Live genuine 404 check failed: status={miss_code}")

    for p in ("/apps/7-zip/", "/fr/apps/7-zip/", "/ar/apps/7-zip/"):
        c, _, body = _fetch(f"{base}{p}", follow=True)
        if c != 200 or "NEXDO" not in body:
            raise RuntimeError(f"Live catalog check failed for {p}: status={c}")

    updated = {
        **prev_status,
        "live_deployment_verified": True,
        "live_verified_at": _utc_now(),
        "live_health": health,
    }
    _atomic_write_json(status_path, updated)
    return updated


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXDO Cloudflare D1 synchronization engine")
    ap.add_argument("--reconcile-migrations", action="store_true", help="Run wrangler d1 migrations apply --remote")
    ap.add_argument("--mode", choices=("incremental", "full", "sample", "verify-only", "verify-live"), default="incremental")
    ap.add_argument("--live-url", default="https://nexdo.tech")
    ap.add_argument("--sample", type=int, default=12, help="Sample rows when --mode sample")
    ap.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--wrangler-config", default=str(WRANGLER_CONFIG))
    args = ap.parse_args()

    if args.mode == "verify-live":
        result = verify_live_deployment(base_url=args.live_url)
    else:
        result = sync_catalog(
            mode=args.mode,
            sample_n=args.sample,
            batch_size=args.batch_size,
            reconcile_mig=args.reconcile_migrations,
            verify=not args.no_verify,
            wrangler_path=Path(args.wrangler_config),
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
