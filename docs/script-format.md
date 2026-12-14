# Script format

A StickerStage script is one YAML file. All file paths are relative to
the script file itself.

## Top level

| Field | Required | Description |
|---|---|---|
| `title` | no | Project title, shown by `validate` |
| `canvas.width` / `canvas.height` | no | Output size, default 1080×1920. Must be even numbers |
| `canvas.fps` | no | Frames per second, default 24 |
| `bgm` | no | Background music file; looped/trimmed to video length |
| `bgm_volume` | no | BGM volume 0–1 when voices exist (default 0.25) |
| `font` | no | Custom font file for subtitles (default: system CJK font) |
| `scenes` | yes | Non-empty list of scenes, played back to back with hard cuts |

## Scene

| Field | Required | Description |
|---|---|---|
| `duration` | yes* | Scene length in seconds. *Optional when `voice` is set; then it acts as a minimum hold time |
| `voice` | no | Voice audio file; scene length syncs to it |
| `voice_delay` | no | Silence before the voice starts (default 0.15s) |
| `pad_after` | no | Hold after the voice ends (default 0.35s) |
| `background.color` | no | Solid color, e.g. `"#2b3245"` |
| `background.image` | no | Background image, cover-cropped to the canvas |
| `foreground.color` / `foreground.height` | no | Band at the bottom that occludes stickers' lower edge |
| `stickers` | no | List of stickers (below) |
| `subtitles.top` | no | Narration line near the top |
| `subtitles.dialogue` | no | Main dialogue line above the foreground band |
| `subtitles.bottom` | no | Small note inside the foreground band |

## Sticker

| Field | Required | Description |
|---|---|---|
| `file` | yes | GIF (animated, looped by its own frame timing) or PNG |
| `width` | no | Rendered width in px, height scales proportionally (default 480) |
| `x` | no | Left edge in px, or `center` (default) |
| `y` | no | Top edge in px (default 600) |

Transparent GIF/PNG stickers composite over the background; the
foreground band is drawn last among scene elements, so a sticker whose
bottom extends into the band looks like it is standing behind it.

## Tips

- To make two characters read as a pair, scale the larger one about
  1.1× the smaller one's width.
- Change the background every scene; a single background for a whole
  video reads as a slideshow.
- Keep dialogue short — one line per scene cuts best against music.

## Voice-sync timing

Give each scene a `voice` clip (your TTS or recorded line) and omit
`duration`: the scene lasts `voice_delay + voice length + pad_after`,
so cuts land exactly on dialogue beats. If you also set `duration`,
the scene is held at least that long. Voices from all scenes are mixed
onto one timeline; BGM plays underneath at `bgm_volume`.
