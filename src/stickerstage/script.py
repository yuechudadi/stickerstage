"""Script loading and validation for StickerStage.

A script is a YAML file describing scenes. Each scene has a background,
one or more stickers (GIF/PNG), an optional foreground band that occludes
the stickers' lower edge, and up to three subtitle layers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


class ScriptError(ValueError):
    """Raised when a script file is invalid."""


@dataclass
class Sticker:
    file: Path
    width: int = 480
    x: int | str = "center"
    y: int = 600


@dataclass
class Scene:
    duration: float
    background_color: str = "#20242e"
    background_image: Path | None = None
    foreground_color: str | None = None
    foreground_height: int = 0
    stickers: list[Sticker] = field(default_factory=list)
    subtitle_top: str = ""
    subtitle_dialogue: str = ""
    subtitle_bottom: str = ""


@dataclass
class Script:
    title: str
    width: int
    height: int
    fps: int
    scenes: list[Scene]
    base_dir: Path
    bgm: Path | None = None
    font: Path | None = None

    @property
    def total_duration(self) -> float:
        return sum(s.duration for s in self.scenes)


def _resolve(base: Path, value: str, what: str) -> Path:
    path = (base / value).resolve()
    if not path.exists():
        raise ScriptError(f"{what} not found: {value} (looked in {base})")
    return path


def load_script(path: str | Path) -> Script:
    path = Path(path)
    if not path.exists():
        raise ScriptError(f"script not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ScriptError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ScriptError("script must be a YAML mapping")

    base = path.resolve().parent
    canvas = data.get("canvas") or {}
    width = int(canvas.get("width", 1080))
    height = int(canvas.get("height", 1920))
    fps = int(canvas.get("fps", 24))
    if width <= 0 or height <= 0 or fps <= 0:
        raise ScriptError("canvas width/height/fps must be positive")
    if width % 2 or height % 2:
        raise ScriptError("canvas width/height must be even (H.264 requirement)")

    raw_scenes = data.get("scenes")
    if not raw_scenes or not isinstance(raw_scenes, list):
        raise ScriptError("script needs a non-empty 'scenes' list")

    scenes: list[Scene] = []
    for i, raw in enumerate(raw_scenes, 1):
        if not isinstance(raw, dict):
            raise ScriptError(f"scene {i} must be a mapping")
        duration = float(raw.get("duration", 0))
        if duration <= 0:
            raise ScriptError(f"scene {i}: duration must be > 0")

        bg = raw.get("background") or {}
        scene = Scene(duration=duration)
        if isinstance(bg, str):
            scene.background_color = bg
        elif isinstance(bg, dict):
            if bg.get("image"):
                scene.background_image = _resolve(base, bg["image"], f"scene {i} background")
            if bg.get("color"):
                scene.background_color = str(bg["color"])

        fg = raw.get("foreground") or {}
        if isinstance(fg, dict) and fg:
            scene.foreground_color = str(fg.get("color", "#14161c"))
            scene.foreground_height = int(fg.get("height", 0))
            if scene.foreground_height < 0 or scene.foreground_height > height:
                raise ScriptError(f"scene {i}: foreground height out of range")

        for j, raw_sticker in enumerate(raw.get("stickers") or [], 1):
            if not isinstance(raw_sticker, dict) or not raw_sticker.get("file"):
                raise ScriptError(f"scene {i} sticker {j}: needs a 'file'")
            sticker = Sticker(
                file=_resolve(base, raw_sticker["file"], f"scene {i} sticker {j}"),
                width=int(raw_sticker.get("width", 480)),
                x=raw_sticker.get("x", "center"),
                y=int(raw_sticker.get("y", 600)),
            )
            if sticker.width <= 0:
                raise ScriptError(f"scene {i} sticker {j}: width must be > 0")
            scene.stickers.append(sticker)

        subs = raw.get("subtitles") or {}
        if isinstance(subs, dict):
            scene.subtitle_top = str(subs.get("top", "") or "")
            scene.subtitle_dialogue = str(subs.get("dialogue", "") or "")
            scene.subtitle_bottom = str(subs.get("bottom", "") or "")
        scenes.append(scene)

    bgm = _resolve(base, data["bgm"], "bgm") if data.get("bgm") else None
    font = _resolve(base, data["font"], "font") if data.get("font") else None
    return Script(
        title=str(data.get("title", "untitled")),
        width=width,
        height=height,
        fps=fps,
        scenes=scenes,
        base_dir=base,
        bgm=bgm,
        font=font,
    )
