import subprocess
from pathlib import Path

import pytest
from PIL import Image

from stickerstage.cli import main
from stickerstage.render import AnimatedSticker, Renderer
from stickerstage.script import ScriptError, Sticker, load_script


def write_script(tmp_path: Path, body: str) -> Path:
    script = tmp_path / "script.yaml"
    script.write_text(body, encoding="utf-8")
    return script


def make_gif(path: Path) -> None:
    frames = [Image.new("RGBA", (60, 60), (255, 0, 0, 255)),
              Image.new("RGBA", (60, 60), (0, 0, 255, 255))]
    frames[0].save(path, save_all=True, append_images=frames[1:],
                   duration=200, loop=0)


BASIC = """
title: test
canvas: {width: 270, height: 480, fps: 12}
scenes:
  - duration: 0.5
    background: {color: "#223"}
    foreground: {color: "#111", height: 80}
    stickers:
      - {file: hero.gif, width: 120, x: center, y: 200}
    subtitles: {top: "旁白", dialogue: "你好", bottom: "demo"}
"""


def test_load_script(tmp_path):
    make_gif(tmp_path / "hero.gif")
    script = load_script(write_script(tmp_path, BASIC))
    assert script.title == "test"
    assert script.total_duration == 0.5
    assert script.scenes[0].subtitle_dialogue == "你好"


def test_missing_sticker_is_an_error(tmp_path):
    with pytest.raises(ScriptError, match="not found"):
        load_script(write_script(tmp_path, BASIC))


def test_odd_canvas_is_an_error(tmp_path):
    make_gif(tmp_path / "hero.gif")
    bad = BASIC.replace("width: 270", "width: 271")
    with pytest.raises(ScriptError, match="even"):
        load_script(write_script(tmp_path, bad))


def test_empty_scenes_is_an_error(tmp_path):
    with pytest.raises(ScriptError, match="scenes"):
        load_script(write_script(tmp_path, "title: x\nscenes: []\n"))


def test_gif_loops_by_timestamp(tmp_path):
    make_gif(tmp_path / "hero.gif")
    anim = AnimatedSticker(Sticker(file=tmp_path / "hero.gif", width=60))
    assert anim.frame_at(0.0).getpixel((30, 30))[:3] == (255, 0, 0)
    assert anim.frame_at(0.25).getpixel((30, 30))[:3] == (0, 0, 255)
    assert anim.frame_at(0.45).getpixel((30, 30))[:3] == (255, 0, 0)  # looped


def test_render_produces_mp4(tmp_path):
    make_gif(tmp_path / "hero.gif")
    script = load_script(write_script(tmp_path, BASIC))
    out = Renderer(script).render(tmp_path / "out.mp4")
    assert out.exists() and out.stat().st_size > 1000
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(out)],
        capture_output=True, text=True, check=True,
    )
    assert abs(float(probe.stdout.strip()) - 0.5) < 0.2


def test_cli_validate_and_init(tmp_path, capsys):
    make_gif(tmp_path / "hero.gif")
    script = write_script(tmp_path, BASIC)
    assert main(["validate", str(script)]) == 0
    assert "OK" in capsys.readouterr().out
    target = tmp_path / "new"
    assert main(["init", str(target)]) == 0
    assert (target / "script.yaml").exists()
    assert main(["init", str(target)]) == 1  # refuses to overwrite
