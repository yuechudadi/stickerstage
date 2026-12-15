"""Audio helpers: duration probing for voice-sync timing."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


class AudioError(ValueError):
    """Raised when an audio file cannot be probed."""


def probe_duration(path: str | Path) -> float:
    """Return the duration of an audio file in seconds (via ffprobe)."""
    if shutil.which("ffprobe") is None:
        raise AudioError("ffprobe not found in PATH; please install ffmpeg")
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "json", str(path),
        ],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise AudioError(f"cannot probe audio file {path}: {proc.stderr.strip()}")
    try:
        return float(json.loads(proc.stdout)["format"]["duration"])
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        raise AudioError(f"cannot read duration of {path}") from exc
