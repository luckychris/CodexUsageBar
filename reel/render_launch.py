"""Render the 38-second landscape launch film. See launch_storyboard.md."""

import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw

from render import HERE, LINK, PICS, font

sys.path.insert(0, str(Path(os.getenv("CINETIC_STUDIO", Path.home() / ".agents/skills/cinetic-studio")) / "scripts"))
import fx


W, H, FPS, RATE = 1920, 1080, 60, 48000
CUTS = (0, 5, 10, 16, 21.5, 27, 32, 38)
VO = (
    (0.32, 4.87, "Maxime, thank you for building Codex Usage Bar. You made something genuinely useful."),
    (5.30, 9.91, "The original keeps it simple: one number, right in your menu bar."),
    (10.62, 15.88, "Rings gives each limit its own dial, so you can read both at a glance."),
    (16.52, 21.37, "Split puts the session and week side by side, with a countdown for each."),
    (22.0, 26.85, "Segments fits both into two compact meters. Same numbers, less room."),
    (27.55, 31.9, "Open Menu Bar Display in Settings. Pick whichever works for you."),
    (32.7, 37.3, "My fork is free and open source. Download it from GitHub."),
)
HEADINGS = ("Thank you, Maxime.", "One number.", "Rings", "Split", "Segments", "Pick your layout.", "CodexUsageBar")
DETAILS = ("Artzainnn/CodexUsageBar", "The original", "Two limits at a glance.", "Session and week, side by side.",
           "Two meters. Less space.", "Settings  \u203a  Menu bar display", "Free and open source")
STYLES = ("standard", "standard", "rings", "split", "segments")
WHITE, GRAY = "#edf1ee", "#9ba7ad"
ACCENTS = ((92, 207, 151), (102, 190, 166), (91, 218, 157), (154, 179, 205), (226, 151, 92), (106, 192, 164), (116, 218, 162))


def smooth(u):
    x = max(0, min(1, u))
    return x * x * (3 - 2 * x)


def centered(draw, text, y, size, color=WHITE, bold=False):
    draw.text((W // 2, y), text, font=font(size, bold), fill=color, anchor="mm")


@lru_cache(maxsize=7)
def backdrop(scene):
    x, y = np.meshgrid(np.linspace(-1, 1, W, dtype=np.float32), np.linspace(-1, 1, H, dtype=np.float32))
    light = np.exp(-3.0 * (x + 0.24) ** 2 - 7.5 * (y - 0.02) ** 2)
    haze = np.exp(-1.0 * (x - 0.36) ** 2 - 4.0 * (y + 0.1) ** 2)
    rgb = np.array([5, 8, 11]) + 0.075 * light[..., None] * np.array(ACCENTS[scene]) + 5.5 * haze[..., None]
    im = Image.fromarray(rgb.astype(np.uint8))
    d = ImageDraw.Draw(im)
    if scene:
        centered(d, "CODEXUSAGEBAR" if scene < 6 else "THE OPEN-SOURCE FORK", 72, 22, GRAY, True)
    if scene == 6:
        centered(d, HEADINGS[scene], 388, 95)
        centered(d, DETAILS[scene], 496, 34, GRAY)
        d.rounded_rectangle((459, 591, 1461, 677), radius=16, fill="#14201c", outline="#45735f", width=2)
        centered(d, "https://" + LINK, 634, 35, WHITE, True)
    else:
        centered(d, HEADINGS[scene], 204, 76 if scene == 0 else 86)
        centered(d, DETAILS[scene], 282, 29, GRAY)
        if scene == 0:
            centered(d, "ORIGINAL PROJECT", 753, 22, GRAY, True)
        elif 2 <= scene <= 4:
            for i in range(3):
                left = 875 + i * 60
                d.rounded_rectangle((left, 787, left + 47, 792), radius=2,
                                    fill=ACCENTS[scene] if i == scene - 2 else "#303943")
    return im


@lru_cache(maxsize=8)
def original_art(name):
    right = {"standard": 131, "rings": 359, "split": 383, "segments": 294}[name]
    return PICS[name].crop((12, 0, right, 56))


@lru_cache(maxsize=150)
def slab(name, width):
    art = original_art(name)
    padding = round(width * 0.028)
    w = width - 2 * padding
    ink = art.resize((w, round(w * art.height / art.width)), Image.Resampling.LANCZOS)
    h = ink.height + 2 * padding
    tile = Image.new("RGBA", (width, h), "#212831")
    tile.paste(ink, (padding, padding))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle((1, 1, width - 2, h - 2), 20, outline="#596674", width=2)
    mask = Image.new("L", tile.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, h - 1), 22, fill=255)
    tile.putalpha(mask)
    return tile


BOX = (270, 335, 1650, 735)


def macro(scene, age, base):
    im = base.copy()
    width = (451, 555, 1128, 1184, 1018)[scene]
    travel = smooth(age / 3.8)
    art = slab(STYLES[scene], round(width * (0.94 + 0.06 * travel) / 4) * 4)
    drift = (65, -83, 44, -39, 68)[scene]
    x = (W - art.width) // 2 + round(drift * (1 - travel))
    y = 535 - art.height // 2 + round((1 - travel) * 11)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x + 1, y + 9, x + art.width - 1, y + art.height + 12), 22, fill="#090e14")
    im.paste(art, (x, y), art)
    light = 1 - abs(2 * smooth(age / 1.75) - 1)
    if light > 0:
        length = 124
        start = x + 24 + int((art.width - length - 48) * smooth(age / 1.75))
        tint = tuple(round(v * (0.38 + 0.62 * light)) for v in ACCENTS[scene])
        d.line((start, y + 1, start + length, y + 1), fill=tint, width=2)
    return im


def scene_frame(scene, frame):
    age = frame / FPS
    base = backdrop(scene)
    if scene < 5:
        im = macro(scene, age, base)
        if scene <= 1 and frame < 24:
            a = np.asarray(im.crop(BOX))
            im.paste(Image.fromarray(fx.rack(a, frame / 23, shift=(11, 12), sigma=10, border="extend")), BOX[:2])
        elif 2 <= scene <= 4 and frame < 29:
            a = np.asarray(macro(scene - 1, 4, base).crop(BOX))
            b = np.asarray(im.crop(BOX))
            t = frame / 28
            tween = fx.split(a, b, t, pivot=0.46, bend=0.08, roll=0.20) if scene == 2 else fx.bands(
                a, b, t, cuts=[], direction=-1 if scene == 3 else 1, blur=16)
            im.paste(Image.fromarray(tween), BOX[:2])
        return im
    im = base.copy()
    if scene == 5:
        for i, name in enumerate(STYLES[2:]):
            progress = smooth((age - i * .12) / .64)
            if not progress:
                continue
            x = 151 + i * 546
            y = 507 + round((1 - progress) * 66)
            art = slab(name, 478)
            mask = art.getchannel("A").point(lambda a: round(a * progress))
            im.paste(art, (x, y), mask)
            d = ImageDraw.Draw(im)
            d.text((x + 239, y + 135), name.title(), font=font(31), fill=GRAY, anchor="mm")
    elif frame < 84:
        t = 1 - abs(2 * smooth(age / 1.4) - 1)
        x = 483 + round(802 * smooth(age / 1.4))
        ImageDraw.Draw(im).line((x, 592, x + 100, 592), fill=tuple(round(c * (0.35 + t * 0.65)) for c in ACCENTS[-1]), width=2)
    return im


def make_foley(path):
    rng = np.random.default_rng(42)
    track = np.zeros(RATE * CUTS[-1], dtype=np.float32)
    for when, gain in ((0.28, .12), (5.24, .12), (10.42, .13), (16.46, .14), (21.95, .15), (27.62, .105), (27.74, .10), (27.86, .10)):
        t = np.arange(1440) / RATE
        noise = rng.normal(0, 0.33, t.size)
        pulse = np.diff(noise, prepend=0) * np.exp(-t * 188) * (1 - np.exp(-t * 4200))
        start = round(when * RATE)
        track[start:start + t.size] += pulse * gain
    for when, gain in ((10.12, .15), (16.06, .105), (21.58, .13), (32.04, .11)):
        t = np.arange(RATE // 2) / RATE
        # A single damped pressure hit, not a sustained note or rhythm bed.
        burst = (np.exp(-t * 27) - np.exp(-t * 96)) * np.sin(2 * np.pi * (79 * t - 40 * t * t))
        start = round(when * RATE)
        track[start:start + t.size] += burst * gain
    with wave.open(str(path), "wb") as handle:
        handle.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        handle.writeframes((track * 32767).astype("<i2").tobytes())


def sound(work, tts):
    parts, inputs = [], []
    script = work / "voice.json"
    script.write_text(json.dumps({
        "provider": "kokoro",
        "voice": os.getenv("CODEX_VOICE", "am_michael"),
        "speed": 1.0,
        "segments": [{"id": f"scene-{i:02}", "text": text} for i, (_, _, text) in enumerate(VO, 1)],
    }), encoding="utf-8")
    output = work / "voiceover"
    subprocess.run([tts, "render", script, "-o", output], check=True, stdout=subprocess.DEVNULL)
    for i, (start, end, _) in enumerate(VO):
        take = output / f"scene-{i + 1:02}.wav"
        duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", take]))
        tempo = max(1, duration / (end - start))
        print(f"Voice {i + 1}: {start:.2f}-{start + duration / tempo:.2f}s (tempo {tempo:.2f}x)", flush=True)
        parts.append(f"[{i}:a]atempo={tempo:.6f},aresample={RATE},adelay={round(start * 1000)}[v{i}]")
        inputs.extend(("-i", take))
    foley = work / "foley.wav"
    make_foley(foley)
    i = len(VO)
    voice_inputs = "".join(f"[v{n}]" for n in range(i))
    parts.append(f"{voice_inputs}amix=inputs={i}:normalize=0,highpass=f=75,equalizer=f=2600:t=q:w=1:g=2[v]")
    parts.append(f"[{i}:a][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=6[a]")
    master = work / "master.wav"
    subprocess.run(["ffmpeg", "-v", "error", *inputs, "-i", foley, "-filter_complex", ";".join(parts), "-map", "[a]",
                    "-ar", str(RATE), "-ac", "2", master], check=True)
    return master


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tts", default="tts", help="path to the captjt/skill-tts launcher")
    parser.add_argument("--replace-voice", action="store_true", help="copy the original picture into a new MP4 with Kokoro audio")
    args = parser.parse_args()
    cv2.setNumThreads(2)
    output = HERE / "codex-usage-bar-launch.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        if args.replace_voice and not output.is_file():
            parser.error(f"missing original video: {output}")
        track = sound(Path(tmp), args.tts)
        if args.replace_voice:
            revision = HERE / "codex-usage-bar-launch-tts.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", output, "-i", track,
                            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-movflags", "+faststart", "-t", str(CUTS[-1]), revision], check=True)
            print(revision)
            return
        command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                   "-i", "-", "-i", track, "-map", "0:v:0", "-map", "1:a:0", "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
                   "-c:v", "libx264", "-preset", "fast", "-threads", "4", "-crf", "18", "-color_range", "tv",
                   "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
                   "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(CUTS[-1]), output]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for scene, (start, end) in enumerate(zip(CUTS, CUTS[1:])):
                print(f"Scene {scene + 1}: {start:g}-{end:g} seconds", flush=True)
                last_motion = (228 if scene < 5 else 84)
                hold = scene_frame(scene, last_motion).tobytes()
                for frame in range(round((end - start) * FPS)):
                    encoder.stdin.write(scene_frame(scene, frame).tobytes() if frame < last_motion else hold)
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("FFmpeg export failed")
    print(output)


if __name__ == "__main__":
    main()
