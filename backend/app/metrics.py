"""Bounded-cardinality Prometheus metrics (zero PII, zero external dependencies)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import threading
import time
from typing import Any

_LOCK = threading.Lock()
_LATENCY_BUCKETS = (0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)

_http_in_flight = 0
_http_requests_total: dict[tuple[str, str, str], int] = {}
_http_duration_sum: dict[tuple[str, str], float] = {}
_http_duration_count: dict[tuple[str, str], int] = {}
_http_duration_buckets: dict[tuple[str, str], list[int]] = {}

_muril_load_failures_total = 0
_muril_inference_total: dict[tuple[str, str], int] = {}
_muril_inference_duration_sum = 0.0
_muril_inference_duration_count = 0
_muril_inference_buckets = [0] * len(_LATENCY_BUCKETS)


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "")


def inc_in_flight() -> None:
    """Increment active HTTP requests gauge."""
    global _http_in_flight
    with _LOCK:
        _http_in_flight += 1


def dec_in_flight() -> None:
    """Decrement active HTTP requests gauge."""
    global _http_in_flight
    with _LOCK:
        _http_in_flight = max(0, _http_in_flight - 1)


def record_http_request(method: str, route: str, status_code: int, duration_s: float) -> None:
    """Record bounded HTTP request count and duration histogram."""
    bounded_method = method.upper() if method.upper() in {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"} else "OTHER"
    status_class = f"{status_code // 100}xx" if 100 <= status_code < 600 else "other"
    req_key = (bounded_method, route, status_class)
    dur_key = (bounded_method, route)
    with _LOCK:
        _http_requests_total[req_key] = _http_requests_total.get(req_key, 0) + 1
        _http_duration_sum[dur_key] = _http_duration_sum.get(dur_key, 0.0) + duration_s
        _http_duration_count[dur_key] = _http_duration_count.get(dur_key, 0) + 1
        buckets = _http_duration_buckets.setdefault(dur_key, [0] * len(_LATENCY_BUCKETS))
        for idx, bound in enumerate(_LATENCY_BUCKETS):
            if duration_s <= bound:
                buckets[idx] += 1


def record_muril_load_failure() -> None:
    """Increment MuRIL model load failure counter."""
    global _muril_load_failures_total
    with _LOCK:
        _muril_load_failures_total += 1


def record_muril_inference(success: bool, duration_s: float, offline: bool) -> None:
    """Record MuRIL inference outcome and duration without any user/prediction text."""
    global _muril_inference_duration_sum, _muril_inference_duration_count
    key = ("success" if success else "error", "true" if offline else "false")
    with _LOCK:
        _muril_inference_total[key] = _muril_inference_total.get(key, 0) + 1
        _muril_inference_duration_sum += duration_s
        _muril_inference_duration_count += 1
        for idx, bound in enumerate(_LATENCY_BUCKETS):
            if duration_s <= bound:
                _muril_inference_buckets[idx] += 1


def render_prometheus_metrics(
    *,
    db_ok: bool,
    mlflow_ok: bool,
    disk_free_pct: float,
    distress_diag: dict[str, Any],
) -> str:
    """Render Prometheus text exposition format (0.0.4)."""
    lines: list[str] = [
        "# HELP sahhay_http_requests_in_flight Active in-flight HTTP requests.",
        "# TYPE sahhay_http_requests_in_flight gauge",
    ]
    with _LOCK:
        lines.append(f"sahhay_http_requests_in_flight {_http_in_flight}")
        lines.extend([
            "# HELP sahhay_http_requests_total Total HTTP requests by method, route template, and status class.",
            "# TYPE sahhay_http_requests_total counter",
        ])
        for (m, r, sc), val in sorted(_http_requests_total.items()):
            lines.append(f'sahhay_http_requests_total{{method="{_escape_label(m)}",route="{_escape_label(r)}",status_class="{sc}"}} {val}')

        lines.extend([
            "# HELP sahhay_http_request_duration_seconds HTTP request latency histogram.",
            "# TYPE sahhay_http_request_duration_seconds histogram",
        ])
        for (m, r), buckets in sorted(_http_duration_buckets.items()):
            lbl = f'method="{_escape_label(m)}",route="{_escape_label(r)}"'
            for idx, bound in enumerate(_LATENCY_BUCKETS):
                lines.append(f'sahhay_http_request_duration_seconds_bucket{{{lbl},le="{bound}"}} {buckets[idx]}')
            cnt = _http_duration_count[(m, r)]
            lines.append(f'sahhay_http_request_duration_seconds_bucket{{{lbl},le="+Inf"}} {cnt}')
            lines.append(f'sahhay_http_request_duration_seconds_sum{{{lbl}}} {_http_duration_sum[(m, r)]:.6f}')
            lines.append(f'sahhay_http_request_duration_seconds_count{{{lbl}}} {cnt}')

        model_ready = 1 if distress_diag.get("ready") else 0
        model_name = _escape_label(str(distress_diag.get("model_name") or "none"))
        mode = _escape_label(str(distress_diag.get("mode") or "unknown"))
        load_ms = distress_diag.get("load_duration_ms") or 0.0
        offline_mode = 1 if os.environ.get("HF_HUB_OFFLINE", "").strip() == "1" else 0

        lines.extend([
            "# HELP sahhay_muril_model_loaded Whether MuRIL distress classifier is loaded (1=ready, 0=not ready).",
            "# TYPE sahhay_muril_model_loaded gauge",
            f'sahhay_muril_model_loaded{{model_name="{model_name}",mode="{mode}"}} {model_ready}',
            "# HELP sahhay_muril_offline_mode Whether HF_HUB_OFFLINE=1 is active.",
            "# TYPE sahhay_muril_offline_mode gauge",
            f"sahhay_muril_offline_mode {offline_mode}",
            "# HELP sahhay_muril_model_load_duration_seconds Last MuRIL model load duration in seconds.",
            "# TYPE sahhay_muril_model_load_duration_seconds gauge",
            f"sahhay_muril_model_load_duration_seconds {float(load_ms) / 1000.0:.6f}",
            "# HELP sahhay_muril_model_load_failures_total Total MuRIL model load failures.",
            "# TYPE sahhay_muril_model_load_failures_total counter",
            f"sahhay_muril_model_load_failures_total {_muril_load_failures_total}",
            "# HELP sahhay_muril_inference_total Total MuRIL model predictions by outcome and offline flag.",
            "# TYPE sahhay_muril_inference_total counter",
        ])
        for (outcome, offline_str), val in sorted(_muril_inference_total.items()):
            lines.append(f'sahhay_muril_inference_total{{outcome="{outcome}",offline="{offline_str}"}} {val}')

        lines.extend([
            "# HELP sahhay_muril_inference_duration_seconds MuRIL inference duration histogram.",
            "# TYPE sahhay_muril_inference_duration_seconds histogram",
        ])
        for idx, bound in enumerate(_LATENCY_BUCKETS):
            lines.append(f'sahhay_muril_inference_duration_seconds_bucket{{le="{bound}"}} {_muril_inference_buckets[idx]}')
        lines.append(f'sahhay_muril_inference_duration_seconds_bucket{{le="+Inf"}} {_muril_inference_duration_count}')
        lines.append(f"sahhay_muril_inference_duration_seconds_sum {_muril_inference_duration_sum:.6f}")
        lines.append(f"sahhay_muril_inference_duration_seconds_count {_muril_inference_duration_count}")

    lines.extend([
        "# HELP sahhay_database_up Application SQLite database connectivity (1=ok, 0=error).",
        "# TYPE sahhay_database_up gauge",
        f"sahhay_database_up {1 if db_ok else 0}",
        "# HELP sahhay_mlflow_up MLflow tracking store connectivity (1=ok, 0=unavailable/error).",
        "# TYPE sahhay_mlflow_up gauge",
        f"sahhay_mlflow_up {1 if mlflow_ok else 0}",
        "# HELP sahhay_disk_free_percent Percentage of free root disk space.",
        "# TYPE sahhay_disk_free_percent gauge",
        f"sahhay_disk_free_percent {disk_free_pct:.2f}",
    ])

    # Non-sensitive backup status gauges (read from optional JSON status file; no paths/keys exposed)
    b_ts = 0.0
    b_ok = 0
    b_dur = 0.0
    b_size = 0
    b_ver = 0
    b_offsite = 0
    b_age = 0.0
    status_path_raw = os.environ.get("SAHHAY_BACKUP_STATUS_FILE", "").strip()
    if status_path_raw:
        try:
            sp = Path(status_path_raw)
            if sp.is_file():
                bdata = json.loads(sp.read_text(encoding="utf-8"))
                b_ts = float(bdata.get("last_success_timestamp", 0.0))
                b_ok = 1 if bdata.get("success") else 0
                b_dur = float(bdata.get("duration_seconds", 0.0))
                b_size = int(bdata.get("size_bytes", 0))
                b_ver = 1 if bdata.get("verified") else 0
                b_offsite = 1 if bdata.get("offsite_sync_status") else 0
                b_age = max(0.0, time.time() - b_ts) if b_ts > 0 else 0.0
        except Exception:
            b_ok = 0

    lines.extend([
        "# HELP sahhay_last_backup_timestamp_seconds Unix timestamp of last successful backup.",
        "# TYPE sahhay_last_backup_timestamp_seconds gauge",
        f"sahhay_last_backup_timestamp_seconds {b_ts:.2f}",
        "# HELP sahhay_backup_success Last backup run status (1=success, 0=failed/unconfigured).",
        "# TYPE sahhay_backup_success gauge",
        f"sahhay_backup_success {b_ok}",
        "# HELP sahhay_backup_duration_seconds Last backup run duration in seconds.",
        "# TYPE sahhay_backup_duration_seconds gauge",
        f"sahhay_backup_duration_seconds {b_dur:.4f}",
        "# HELP sahhay_backup_size_bytes Last encrypted backup archive size in bytes.",
        "# TYPE sahhay_backup_size_bytes gauge",
        f"sahhay_backup_size_bytes {b_size}",
        "# HELP sahhay_backup_verified Whether last backup passed integrity verification (1=yes, 0=no).",
        "# TYPE sahhay_backup_verified gauge",
        f"sahhay_backup_verified {b_ver}",
        "# HELP sahhay_offsite_sync_status Offsite encrypted backup sync status (1=synced, 0=unsynced/local-only).",
        "# TYPE sahhay_offsite_sync_status gauge",
        f"sahhay_offsite_sync_status {b_offsite}",
        "# HELP sahhay_backup_age_seconds Age of last successful backup in seconds.",
        "# TYPE sahhay_backup_age_seconds gauge",
        f"sahhay_backup_age_seconds {b_age:.2f}",
    ])
    return "\n".join(lines) + "\n"
