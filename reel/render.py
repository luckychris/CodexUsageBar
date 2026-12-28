"""Build the 30-second vertical Reel on macOS: python3 reel/render.py.

Requires Pillow, FFmpeg, and the macOS Samantha voice. Product images are the
repo's README previews with sample data, not a live account recording.
Use --replace-voice VOICE to make a narration-only revision of the existing MP4.
"""

import argparse
from functools import lru_cache
from pathlib import Path
import math
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
FPS, LENGTH = 30, 30
W, H = 1080, 1920
LINK = "github.com/luckychris/CodexUsageBar"
WHITE, GRAY, GREEN, ORANGE = "#f2f7f9", "#b3c5cd", "#61e38b", "#ffad60"
PANEL, LINE = "#212831", "#3e5259"
STYLES = ("small", "rings", "split", "segments")
VO = (
    (0.25, 3.48, "First, thanks to Maxime for building such a great app."),
    (3.63, 6.72, "I got a free month of usage from ChatGPT."),
    (6.88, 10.36, "If you got one too, you want to know when you’ll run out."),
    (10.53, 13.25, "The old menu bar showed just one number."),
    (13.48, 21.44, "Now there are four more layouts: Small, Rings, Split, and Segments. See what you’ve used and when it resets."),
    (21.75, 25.56, "Open Settings, then Menu bar display. Pick whichever you like."),
    (26.04, 29.65, "My fork is on GitHub. Here’s the repo link."),
)
CUTS = (0, 3.5, 6.75, 10.4, 13.35, 15.4, 17.45, 19.5, 21.55, 25.8, 30)
PICS = {
    name: Image.open(HERE.parent / "website" / f"menu-bar-{name}.png").convert("RGB")
    for name in ("standard", *STYLES)
}


@lru_cache(maxsize=None)
def font(size, bold=False):
    face = "Supplemental/Arial Bold.ttf" if bold else "Supplemental/Arial.ttf"
    return ImageFont.truetype(f"/System/Library/Fonts/{face}", size)


def label(draw, point, text, size, color=WHITE, bold=False):
    draw.text(point, text, font=font(size, bold), fill=color, anchor="lt")


@lru_cache(maxsize=None)
def preview(name, width):
    src = PICS[name]
    if name == "standard":
        src = src.crop((15, 2, 132, 54))
    else:
        src = src.crop((16, 0, 380, 56))
    return src.resize((width, round(src.height * width / src.width)), Image.Resampling.LANCZOS)


def card(im, name, y, width, dx=0, compact=False):
    x = 96 + dx
    pad = 18 if compact else 25
    art_width = min(width - 2 * pad, 366) if name == "standard" else width - 2 * pad
    art = preview(name, art_width)
    height = art.height + 2 * pad
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((x, y, x + width, y + height), radius=20, fill=PANEL, outline=LINE, width=2)
    im.paste(art, (x + pad, y + pad))
    return height


def caption(draw, lines):
    draw.line((96, 1235, 898, 1235), fill=LINE, width=2)
    for i, line in enumerate(lines):
        label(draw, (96, 1285 + i * 58), line, 42)


BASE = Image.new("RGB", (W, H))
base = ImageDraw.Draw(BASE)
for y in range(H):
    level = max(0, 1 - abs(y - 745) / 1180)
    base.line((0, y, W, y), fill=(round(11 + 10 * level), round(17 + 21 * level), round(24 + 19 * level)))


def plate(scene, age=2):
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    label(d, (96, 250), "CodexUsageBar", 32, GRAY, True)
    tween = 1 - (1 - min(1, age / 0.39)) ** 3
    dx = round((1 - tween) * 90)
    if scene == 0:
        label(d, (96, 422), "Thanks, Maxime.", 86, bold=True)
        label(d, (96, 545), "For building CodexUsageBar.", 44, GRAY)
        card(im, "standard", 760, 316 + round(tween * 42), dx)
        d.rounded_rectangle((96, 988, 96 + 222 * tween, 995), 4, fill=GREEN)
        caption(d, ("First, thanks to Maxime for", "building such a great app."))
    elif scene == 1:
        label(d, (96, 429), "I got a free month", 74, bold=True)
        label(d, (96, 524), "from ChatGPT.", 74, GREEN, True)
        for i in range(4):
            x = 96 + i * 207
            y = 832 + round((1 - tween) * (i + 1) * 22)
            d.rounded_rectangle((x, y, x + 172, y + 23), 12, fill=GREEN if i == 0 else "#37564f")
        caption(d, ("I got a free month of usage", "from ChatGPT."))
    elif scene == 2:
        label(d, (96, 429), "When will I", 84, bold=True)
        label(d, (96, 527), "run out?", 84, ORANGE, True)
        for i, (part, color) in enumerate(((0.18, GREEN), (0.56, ORANGE))):
            y = 786 + i * 88
            d.rounded_rectangle((96, y, 890, y + 14), 7, fill=LINE)
            d.rounded_rectangle((96, y, 96 + 794 * part * tween, y + 14), 7, fill=color)
        caption(d, ("If you got one too, you want to", "know when you’ll run out."))
    elif scene == 3:
        label(d, (96, 437), "Before", 44, GRAY, True)
        label(d, (96, 517), "Just one number.", 77, bold=True)
        card(im, "standard", 767, 416, dx)
        caption(d, ("The old menu bar showed", "just one number."))
    elif scene <= 7:
        name = STYLES[scene - 4]
        label(d, (96, 433), f"New layout   {scene - 3} / 4", 34, GRAY, True)
        label(d, (96, 500), name.title(), 105, bold=True)
        if scene == 4 and age < 0.19:
            card(im, "standard", 767, 416 + round(tween * 390), 0)
        else:
            card(im, name, 767, 808, round(dx * 0.55))
        for i in range(4):
            x = 96 + i * 56
            d.rounded_rectangle((x, 993, x + 42, 1000), 4, fill=GREEN if i == scene - 4 else LINE)
        caption(d, ("Now there are four more layouts:", "Small, Rings, Split, and Segments.") if scene <= 5
                else ("See what you’ve used", "and when it resets."))
    elif scene == 8:
        label(d, (96, 405), "Pick your favorite.", 79, bold=True)
        label(d, (96, 531), "Settings  ›  Menu bar display", 42, GREEN)
        for i, name in enumerate(STYLES):
            y = 636 + 136 * i
            offset = round(80 * (1 - min(1, tween * 1.5 - i * 0.12)))
            card(im, name, y, 548, max(0, offset), compact=True)
            label(d, (676, y + 35), name.title(), 36, GRAY, True)
        caption(d, ("Open Settings, then Menu bar display.", "Pick whichever you like."))
    else:
        label(d, (96, 480), "Get the fork", 87, bold=True)
        label(d, (96, 586), "on GitHub.", 87, GREEN, True)
        d.rounded_rectangle((96, 805, 905, 901), 18, fill=PANEL, outline=LINE, width=2)
        label(d, (123, 837), LINK, 37, WHITE, True)
        caption(d, ("My fork is on GitHub.", "Here’s the repo link."))
    return im


def audio(work, speaker="Samantha", voice_revision=False):
    inputs, aparts = [], []
    for i, (start, end, line) in enumerate(VO):
        clip = work / f"voice-{i}.aiff"
        rate = 180
        while True:
            subprocess.run(["say", "-v", speaker, "-r", str(rate), "-o", str(clip), line], check=True)
            dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip]))
            if dur <= end - start:
                break
            rate = max(rate + 4, math.ceil(rate * dur / (end - start)))
        print(f"Voice {i + 1}: {start:.2f}–{start + dur:.2f}s at {rate} wpm", flush=True)
        inputs += ["-i", str(clip)]
        aparts.append(f"[{i}:a]aresample=48000,adelay={round(start * 1000)}[v{i}]")
    mix = "".join(f"[v{i}]" for i in range(len(VO)))
    polish = "highpass=f=75,equalizer=f=2700:t=q:w=1:g=2,acompressor=threshold=0.1:ratio=2," if voice_revision else ""
    aparts.append(mix + f"amix=inputs={len(VO)}:normalize=0,{polish}apad,atrim=duration={LENGTH},loudnorm=I=-15:TP=-1.5:LRA=7[a]")
    voice = work / "voice.wav"
    subprocess.run(["ffmpeg", "-v", "error", *inputs, "-filter_complex", ";".join(aparts), "-map", "[a]", "-ar", "48000", "-ac", "2", str(voice)], check=True)
    return voice


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replace-voice", metavar="VOICE", help="installed macOS voice for a separate, picture-identical MP4")
    args = parser.parse_args()
    output = HERE / "codex-usage-bar-reel.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        if args.replace_voice:
            if not output.is_file():
                parser.error(f"render the original first: {output}")
            voice = audio(Path(tmp), args.replace_voice, voice_revision=True)
            revision = HERE / "codex-usage-bar-reel-voice.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(output), "-i", str(voice),
                            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "160k", "-movflags", "+faststart", str(revision)], check=True)
            print(revision)
            return
        voice = audio(Path(tmp))
        cuts = [round(t * FPS) for t in CUTS]
        command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(voice), "-vf",
                   "scale=out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-threads", "4",
                   "-crf", "19", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                   "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(output)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for scene, (start, end) in enumerate(zip(cuts, cuts[1:])):
                still = plate(scene).tobytes()
                for frame in range(end - start):
                    encoder.stdin.write(plate(scene, frame / FPS).tobytes() if frame < 12 and scene < 9 else still)
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("FFmpeg export failed")
    print(output)


if __name__ == "__main__":
    main()
