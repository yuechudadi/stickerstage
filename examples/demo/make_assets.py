"""Generate the demo assets from scratch (no third-party artwork).

Run:  python make_assets.py
Creates assets/room.png, assets/night.png, assets/hero.gif, assets/buddy.gif
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).parent / "assets"
OUT.mkdir(exist_ok=True)
W, H = 1080, 1920


def gradient(top, bottom):
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        draw.line(
            [(0, y), (W, y)],
            fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)),
        )
    return img


def room():
    img = gradient((255, 238, 214), (255, 214, 178))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1420, W, H], fill=(214, 164, 120))          # floor
    d.rounded_rectangle([120, 300, 560, 860], 36, fill=(173, 216, 240),
                        outline=(150, 105, 70), width=18)        # window
    d.line([(340, 300), (340, 860)], fill=(150, 105, 70), width=12)
    d.ellipse([760, 240, 920, 400], fill=(255, 205, 80))         # lamp glow
    d.rectangle([830, 400, 850, 760], fill=(120, 85, 60))
    d.rounded_rectangle([90, 1240, 990, 1480], 60, fill=(240, 150, 140))  # sofa
    img.save(OUT / "room.png")


def night():
    img = gradient((24, 30, 58), (52, 62, 102))
    d = ImageDraw.Draw(img)
    d.ellipse([740, 220, 930, 410], fill=(245, 240, 210))        # moon
    for x, y in [(140, 300), (300, 520), (520, 260), (660, 640), (200, 820), (880, 900)]:
        d.ellipse([x, y, x + 14, y + 14], fill=(255, 255, 230))
    d.rectangle([0, 1500, W, H], fill=(30, 36, 64))
    img.save(OUT / "night.png")


def blob_frames(body, cheek, wave=False):
    frames = []
    for i in range(8):
        bounce = [0, -18, -30, -18, 0, -10, -16, -10][i]
        blink = i in (3, 7)
        img = Image.new("RGBA", (480, 480), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # ears
        d.ellipse([70, 60 + bounce, 170, 180 + bounce], fill=body)
        d.ellipse([310, 60 + bounce, 410, 180 + bounce], fill=body)
        # body
        d.ellipse([60, 110 + bounce, 420, 450 + bounce], fill=body)
        # cheeks
        d.ellipse([105, 300 + bounce, 185, 345 + bounce], fill=cheek)
        d.ellipse([295, 300 + bounce, 375, 345 + bounce], fill=cheek)
        # eyes
        for cx in (175, 305):
            if blink:
                d.arc([cx - 26, 250 + bounce, cx + 26, 290 + bounce], 15, 165,
                      fill=(60, 40, 35), width=9)
            else:
                d.ellipse([cx - 15, 248 + bounce, cx + 15, 288 + bounce],
                          fill=(60, 40, 35))
        # mouth: small "w"
        d.arc([205, 300 + bounce, 240, 335 + bounce], 0, 180, fill=(60, 40, 35), width=8)
        d.arc([240, 300 + bounce, 275, 335 + bounce], 0, 180, fill=(60, 40, 35), width=8)
        # arms
        d.ellipse([18, 300 + bounce, 105, 375 + bounce], fill=body)
        lift = -70 if (wave and i % 2 == 0) else 0
        d.ellipse([375, 300 + bounce + lift, 462, 375 + bounce + lift], fill=body)
        frames.append(img)
    return frames


def save_gif(frames, name):
    frames[0].save(
        OUT / name, save_all=True, append_images=frames[1:],
        duration=140, loop=0, transparency=0, disposal=2,
    )


def tone_wav(name, notes, rate=16000):
    """Placeholder voice/BGM: a little melody, replace with real TTS audio."""
    import math
    import struct
    import wave

    frames = b""
    for freq, seconds in notes:
        for i in range(int(rate * seconds)):
            env = min(1.0, i / (rate * 0.03), (rate * seconds - i) / (rate * 0.05))
            frames += struct.pack(
                "<h", int(9000 * env * math.sin(2 * math.pi * freq * i / rate))
            )
    with wave.open(str(OUT / name), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(frames)


if __name__ == "__main__":
    room()
    night()
    save_gif(blob_frames((255, 255, 255, 255), (245, 180, 180, 255)), "hero.gif")
    save_gif(blob_frames((198, 150, 110, 255), (230, 190, 150, 255), wave=True),
             "buddy.gif")
    tone_wav("line1.wav", [(660, 0.5), (880, 0.5), (660, 0.5), (990, 0.5)])
    tone_wav("line2.wav", [(520, 0.6), (440, 0.6), (392, 0.6)])
    tone_wav("bgm.wav", [(262, 1.0), (330, 1.0), (392, 1.0), (330, 1.0)])
    print("assets written to", OUT)
