"""Frame compositing and MP4 encoding.

Frames are composed with Pillow and piped to ffmpeg as rawvideo, so the
only runtime dependencies are Pillow, PyYAML and an ffmpeg binary.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageSequence

from .script import Scene, Script, Sticker

_FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyh.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def find_font(custom: Path | None, size: int) -> ImageFont.FreeTypeFont:
    candidates = ([str(custom)] if custom else []) + _FONT_CANDIDATES
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    return ImageFont.load_default()


class AnimatedSticker:
    """A GIF (looped by timestamp) or a static image, pre-scaled."""

    def __init__(self, sticker: Sticker):
        self.sticker = sticker
        img = Image.open(sticker.file)
        frames: list[tuple[Image.Image, float]] = []  # (frame, end_time_s)
        elapsed = 0.0
        for frame in ImageSequence.Iterator(img):
            duration_ms = frame.info.get("duration", 100) or 100
            rgba = frame.convert("RGBA")
            scale = sticker.width / rgba.width
            rgba = rgba.resize(
                (sticker.width, max(1, round(rgba.height * scale))),
                Image.LANCZOS,
            )
            elapsed += duration_ms / 1000.0
            frames.append((rgba, elapsed))
        if not frames:
            raise ValueError(f"no frames in {sticker.file}")
        self.frames = frames
        self.loop_duration = elapsed
        self.height = frames[0][0].height

    def frame_at(self, t: float) -> Image.Image:
        if len(self.frames) == 1:
            return self.frames[0][0]
        pos = t % self.loop_duration
        for frame, end in self.frames:
            if pos < end:
                return frame
        return self.frames[-1][0]


def _cover(image: Image.Image, width: int, height: int) -> Image.Image:
    scale = max(width / image.width, height / image.height)
    resized = image.resize(
        (round(image.width * scale), round(image.height * scale)), Image.LANCZOS
    )
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        for char in paragraph:
            if draw.textlength(line + char, font=font) > max_width and line:
                lines.append(line)
                line = char
            else:
                line += char
        if line:
            lines.append(line)
    return lines


def _draw_subtitle(draw, text, font, canvas_w, y, fill, stroke="#000000"):
    if not text:
        return y
    lines = _wrap(draw, text, font, int(canvas_w * 0.88))
    line_h = int(font.size * 1.35)
    for line in lines:
        w = draw.textlength(line, font=font)
        draw.text(
            ((canvas_w - w) / 2, y),
            line,
            font=font,
            fill=fill,
            stroke_width=max(2, font.size // 14),
            stroke_fill=stroke,
        )
        y += line_h
    return y


class Renderer:
    def __init__(self, script: Script):
        self.script = script
        scale = script.width / 1080
        self.font_top = find_font(script.font, max(20, int(54 * scale)))
        self.font_dialogue = find_font(script.font, max(24, int(68 * scale)))
        self.font_bottom = find_font(script.font, max(18, int(46 * scale)))

    def _background(self, scene: Scene) -> Image.Image:
        s = self.script
        if scene.background_image:
            return _cover(
                Image.open(scene.background_image).convert("RGB"), s.width, s.height
            )
        return Image.new("RGB", (s.width, s.height), scene.background_color)

    def render_scene_frames(self, scene: Scene):
        """Yield RGB frames for one scene."""
        s = self.script
        background = self._background(scene)
        stickers = [AnimatedSticker(st) for st in scene.stickers]
        frame_count = max(1, round(scene.duration * s.fps))
        for i in range(frame_count):
            t = i / s.fps
            frame = background.copy()
            for anim in stickers:
                img = anim.frame_at(t)
                x = anim.sticker.x
                px = (s.width - img.width) // 2 if x == "center" else int(x)
                frame.paste(img, (px, anim.sticker.y), img)
            draw = ImageDraw.Draw(frame)
            # Foreground band occludes the stickers' lower edge.
            if scene.foreground_height > 0 and scene.foreground_color:
                top = s.height - scene.foreground_height
                draw.rectangle([0, top, s.width, s.height], fill=scene.foreground_color)
            scale = s.width / 1080
            _draw_subtitle(
                draw, scene.subtitle_top, self.font_top, s.width,
                int(90 * scale), "#ffffff",
            )
            dialogue_y = s.height - scene.foreground_height - int(200 * scale)
            _draw_subtitle(
                draw, scene.subtitle_dialogue, self.font_dialogue, s.width,
                dialogue_y, "#ffe9a8",
            )
            if scene.subtitle_bottom:
                bottom_y = s.height - scene.foreground_height + int(36 * scale)
                if scene.foreground_height == 0:
                    bottom_y = s.height - int(130 * scale)
                _draw_subtitle(
                    draw, scene.subtitle_bottom, self.font_bottom, s.width,
                    bottom_y, "#ffffff",
                )
            yield frame

    def render(self, output: str | Path) -> Path:
        if shutil.which("ffmpeg") is None:
            raise RuntimeError("ffmpeg not found in PATH; please install ffmpeg")
        s = self.script
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{s.width}x{s.height}", "-r", str(s.fps),
            "-i", "-",
        ]
        if s.bgm:
            cmd += ["-stream_loop", "-1", "-i", str(s.bgm)]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                "-preset", "medium", "-movflags", "+faststart"]
        if s.bgm:
            cmd += ["-map", "0:v", "-map", "1:a", "-c:a", "aac",
                    "-b:a", "160k", "-shortest"]
        cmd.append(str(output))
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        try:
            for scene in s.scenes:
                for frame in self.render_scene_frames(scene):
                    proc.stdin.write(frame.tobytes())
            proc.stdin.close()
        except BrokenPipeError:
            pass
        stderr = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed:\n{stderr[-2000:]}")
        return output
