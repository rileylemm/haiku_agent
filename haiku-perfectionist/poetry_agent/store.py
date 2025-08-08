from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _ts(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def save_run(
    out_dir: str | Path,
    theme: str,
    model: str,
    params: dict[str, Any],
    attempts: list[dict[str, Any]],
    final_poem: str | None,
    success: bool,
    started_at: datetime,
    ended_at: datetime,
) -> Path:
    """Persist a JSON log describing the run.

    Returns the path to the created file.
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    payload: dict[str, Any] = {
        "theme": theme,
        "model": model,
        "params": params,
        "attempts": attempts,
        "final_poem": final_poem,
        "success": success,
        "started_at": started_at.isoformat(),
        "ended_at": ended_at.isoformat(),
        "duration_seconds": (ended_at - started_at).total_seconds(),
    }

    fname = f"{_ts(started_at)}.json"
    fpath = out_path / fname

    with fpath.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return fpath 