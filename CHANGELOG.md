# Changelog

## 0.2.0

- Voice-sync timing: give a scene a `voice` audio file and its length
  auto-fits `voice_delay + voice + pad_after`; explicit `duration`
  becomes a minimum hold time
- Scene voices are mixed onto one timeline at their scene offsets
- BGM ducks to `bgm_volume` (default 0.25) when voices are present
- Demo upgraded to a voice-synced script with generated placeholder audio

## 0.1.0

- First release: YAML script -> 9:16 MP4 rendering
- Three-layer subtitles (narration / dialogue / bottom note)
- Foreground band occlusion, GIF looping by native frame timing
- Optional BGM track, `render` / `validate` / `init` CLI commands
- Runnable demo with fully generated assets
