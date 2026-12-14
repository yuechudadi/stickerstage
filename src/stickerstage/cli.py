"""Command line interface: render / validate / init."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .render import Renderer
from .script import ScriptError, load_script

_TEMPLATE = """\
title: my-first-sticker-story
canvas:
  width: 1080
  height: 1920
  fps: 24
# bgm: assets/bgm.mp3        # optional background music
scenes:
  - duration: 2.5
    background:
      color: "#2b3245"        # or: image: assets/room.png
    foreground:
      color: "#171a21"        # band that occludes the sticker's lower edge
      height: 300
    stickers:
      - file: assets/hero.gif # your own GIF/PNG sticker
        width: 560
        x: center
        y: 760
    subtitles:
      top: "旁白写在这里"
      dialogue: "台词写在这里"
      bottom: "底部小字（可选）"
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stickerstage",
        description="Turn GIF stickers + a YAML script into a vertical story video.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_render = sub.add_parser("render", help="render a script to MP4")
    p_render.add_argument("script", help="path to script.yaml")
    p_render.add_argument("-o", "--output", default="output.mp4")

    p_validate = sub.add_parser("validate", help="check a script without rendering")
    p_validate.add_argument("script")

    p_init = sub.add_parser("init", help="write a starter script.yaml")
    p_init.add_argument("directory", nargs="?", default=".")

    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            target = Path(args.directory) / "script.yaml"
            if target.exists():
                print(f"refusing to overwrite {target}", file=sys.stderr)
                return 1
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(_TEMPLATE, encoding="utf-8")
            print(f"wrote {target}")
            return 0

        script = load_script(args.script)
        if args.command == "validate":
            print(
                f"OK: {script.title} | {len(script.scenes)} scenes | "
                f"{script.total_duration:.1f}s | {script.width}x{script.height}@{script.fps}fps"
            )
            return 0

        out = Renderer(script).render(args.output)
        print(f"rendered {out} ({script.total_duration:.1f}s, {len(script.scenes)} scenes)")
        return 0
    except (ScriptError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
