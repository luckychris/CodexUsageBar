"""Render a staged macOS walkthrough using native picker captures and sample data.

Run with the same uv dependencies as render_launch.py and pass --tts with the
captjt launcher path. Kokoro must be reachable through KOKORO_BASE_URL.
"""

import argparse
from functools import lru_cache
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw

from render import HERE, LINK, PICS, font
import render_launch as launch


W, H, FPS = 1920, 1080, 30
CUTS = (0, 8, 12, 17, 21, 25, 29, 34, 39)
STYLES = ("small", "rings", "split", "segments")
SWITCHES = ((17.85, "rings"), (21.85, "split"), (25.85, "segments"))
VO = (
    (0.32, 3.95, "A free Codex allowance is useful until you hit the limit mid-task."),
    (4.10, 7.83, "Know what’s left, and when it resets, before you start the next job."),
    (8.27, 11.84, "Codex Usage Bar puts both limits right up here."),
    (12.52, 16.76, "Open Settings and look for Menu Bar Display."),
    (17.91, 20.86, "Click Rings. Two dials replace the bars."),
    (21.91, 24.86, "Click Split. Now the two limits sit side by side."),
    (25.91, 28.88, "Click Segments for two compact meters."),
    (29.36, 33.65, "Same limits. Same reset times. Pick the layout you like."),
    (34.55, 38.55, "Thanks to Maxime for the original. My fork is free on GitHub."),
)
WHITE, DIM, GREEN = "#eef3f6", "#a9bac5", "#63dfa0"


def text(d, xy, value, size, color=WHITE, bold=False, anchor="lt"):
    d.text(xy, value, fill=color, font=font(size, bold), anchor=anchor)


def ease(t):
    return launch.smooth(t)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


@lru_cache(maxsize=1)
def wallpaper():
    y, x = np.indices((H, W), dtype=np.float32)
    x, y = x / W, y / H
    a = np.exp(-5 * (x - .68) ** 2 - 8 * (y - .43) ** 2)
    b = np.exp(-42 * (y - .77 + .28 * np.sin(x * 2.8)) ** 2)
    image = np.array([6, 12, 23]) + a[..., None] * [20, 42, 63] + b[..., None] * [8, 22, 38]
    return Image.fromarray(image.astype(np.uint8))


@lru_cache(maxsize=12)
def desktop(style, open_state):
    im = wallpaper().copy()
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 66), fill="#212831")
    d.line((0, 65, W, 65), fill="#3a4754", width=2)
    text(d, (31, 25), "Finder", 22, bold=True)
    text(d, (126, 25), "File    Edit    View    Go    Window    Help", 20, DIM)
    text(d, (1878, 33), "Mon 9:41 AM", 19, WHITE, anchor="rm")
    art = PICS[style].crop((12, 0, {"small": 354, "rings": 367, "split": 391, "segments": 285}[style], 56))
    im.paste(art, (1653 - art.width, 5))

    d.rounded_rectangle((183, 197, 1040, 706), 20, fill="#111c29", outline="#304557", width=2)
    d.rounded_rectangle((183, 197, 1040, 248), 20, fill="#263745")
    d.rectangle((183, 227, 1040, 248), fill="#263745")
    for i, tint in enumerate(("#e16f6e", "#d2a760", "#65b783")):
        d.ellipse((206 + 25 * i, 215, 218 + 25 * i, 227), fill=tint)
    text(d, (612, 223), "Workspace", 19, DIM, anchor="mm")
    text(d, (227, 302), "Project notes", 33, bold=True)
    for i, width in enumerate((550, 476, 594, 346, 510)):
        y = 371 + 42 * i
        d.rounded_rectangle((230, y, 230 + width, y + 6), radius=3, fill="#283b4c")

    if open_state:
        x, y, right = 1136, 76, 1665
        bottom = 539 if open_state == 2 else 354
        d.rounded_rectangle((x + 5, y + 10, right + 5, bottom + 12), 21, fill="#111823")
        d.rounded_rectangle((x, y, right, bottom), 20, fill="#1a1d23", outline="#576470", width=2)
        text(d, (1160, 100), "Codex Usage", 25, bold=True)
        for i, (name, value, reset, shade) in enumerate((("Session (5 hour)", .18, "Resets in 4h 59m", "#61cf70"), ("Weekly (7 day)", .56, "Resets in 6d 13h", "#61cf70"))):
            y0 = 151 + i * 69
            text(d, (1160, y0), name, 18)
            text(d, (1640, y0 + 1), reset, 17, DIM, anchor="rt")
            d.rounded_rectangle((1160, y0 + 24, 1640, y0 + 32), 4, fill="#3a4045")
            d.rounded_rectangle((1160, y0 + 24, 1160 + round(480 * value), y0 + 32), 4, fill=shade)
            text(d, (1160, y0 + 38), f"{round(value * 100)}% used", 15, DIM)
        d.line((1160, 291, 1640, 291), fill="#3a414b", width=1)
        d.rounded_rectangle((1160, 303, 1285, 335), 7, fill="#343a45")
        text(d, (1222, 319), "Hide Settings" if open_state == 2 else "Settings", 17, anchor="mm")
        if open_state == 2:
            capture = Image.open(HERE / f"demo-controls-{style}.png").convert("RGBA")
            capture = capture.resize((478, round(capture.height * 478 / capture.width)), Image.Resampling.LANCZOS)
            im.paste(capture, (1158, 363), capture)
    return im


def cursor(im, point, click):
    x, y = point
    d = ImageDraw.Draw(im)
    if 0 <= click < .36:
        r = 9 + round(22 * ease(click / .36))
        d.ellipse((x - r, y - r, x + r, y + r), outline=GREEN, width=3)
    d.polygon([(x, y), (x + 4, y + 33), (x + 11, y + 25), (x + 19, y + 38),
               (x + 25, y + 34), (x + 17, y + 22), (x + 30, y + 21)], fill="#f9fcff", outline="#10151c", width=2)


def scene(t):
    if t < 8 or t >= 34:
        im = wallpaper().copy()
        d = ImageDraw.Draw(im)
        if t < 8:
            text(d, (960, 237), "CHATGPT CODEX", 24, DIM, True, "mm")
            text(d, (960, 360), "Before you hit the limit.", 100, WHITE, False, "mm")
            caption = "Free usage can run out mid-task." if t < 4 else "See what’s left and when it resets."
            text(d, (960, 474), caption, 37, DIM, False, "mm")
            for i, shade in enumerate((GREEN, "#ffab63")):
                y = 610 + 46 * i
                d.rounded_rectangle((666, y, 1253, y + 11), 6, fill="#2c4655")
                amount = round((325 if i == 0 else 178) * ease((t - i * .24) / 1.35))
                if amount:
                    d.rounded_rectangle((666, y, 666 + amount, y + 11), 6, fill=shade)
        else:
            text(d, (960, 353), "CodexUsageBar", 110, WHITE, False, "mm")
            text(d, (960, 454), "Free and open source", 36, DIM, False, "mm")
            d.rounded_rectangle((454, 538, 1466, 622), 18, fill="#16272f", outline="#438979", width=2)
            text(d, (960, 581), "https://" + LINK, 38, WHITE, True, "mm")
            text(d, (960, 720), "Original app by Maxime (Artzainnn)", 25, DIM, False, "mm")
        return im

    zoom = ease((t - 9.0) / 2.5)
    x, y, w, h = mix((0, 0, W, H), (776, 0, 1120, 630), zoom)
    style, previous, switched = "small", "small", -5
    for when, new in SWITCHES:
        if t >= when:
            previous, style, switched = style, new, when
    opened = 0 if t < 12.35 else 1 if t < 14.62 else 2
    im = desktop(style, opened)
    if 0 <= t - switched < .24:
        zone = (1280, 3, 1660, 63)
        a = np.asarray(desktop(previous, opened).crop(zone))
        b = np.asarray(im.crop(zone))
        im = im.copy()
        im.paste(Image.fromarray(launch.fx.bands(a, b, (t - switched) / .24, cuts=[], direction=-1, blur=4)), zone[:2])
    im = im.crop((x, y, x + w, y + h)).resize((W, H), Image.Resampling.LANCZOS) if zoom else im.copy()
    d = ImageDraw.Draw(im)
    if t < 12.35:
        headline = "Both limits, right in your menu bar."
    elif t < 17.85:
        headline = "Settings  >  Menu bar display"
    elif t < 21.85:
        headline = "Rings: two progress dials"
    elif t < 25.85:
        headline = "Split: session and week side by side"
    elif t < 29:
        headline = "Segments: two compact meters"
    else:
        headline = "Same limits. Your layout."
    d.rounded_rectangle((100, 946, 1820, 1031), 18, fill="#101821")
    text(d, (960, 989), headline, 39, WHITE, True, "mm")

    if t >= 11.5:
        stops = ((11.5, (1490, 134)), (12.35, (1490, 37)), (14.62, (1220, 318)),
                 (17.85, (1244, 475)), (21.85, (1393, 475)), (25.85, (1548, 475)))
        loc = stops[0][1]
        click = -1
        for i in range(1, len(stops)):
            when, dest = stops[i]
            if t < when:
                loc = mix(loc, dest, ease((t - when + .64) / .64))
                break
            loc, click = dest, t - when
        p = (round((loc[0] - x) * W / w), round((loc[1] - y) * H / h))
        cursor(im, p, click)
    if 0.10 <= t - switched < .90:
        # A separate result marker points to the menu bar, not to the mouse target.
        d = ImageDraw.Draw(im)
        px = round((1629 - x) * W / w)
        d.line((px, 153, px, 94), fill=GREEN, width=4)
        d.polygon(((px - 10, 106), (px, 92), (px + 10, 106)), fill=GREEN)
    return im


def foley(path):
    import wave

    rate = launch.RATE
    rng = np.random.default_rng(42)
    n = rate * CUTS[-1]
    noise = rng.normal(0, 1, n)
    air = np.convolve(noise, np.ones(72) / 72, mode="same") * .019
    env = np.minimum(np.minimum(np.arange(n) / (rate * .7), np.arange(n)[::-1] / (rate * 1.3)), 1)
    track = air * env
    for when in (12.35, 14.62, *(s[0] for s in SWITCHES)):
        t = np.arange(1800) / rate
        click = rng.normal(0, .13, t.size) * (1 - np.exp(-t * 1800)) * np.exp(-t * 155)
        i = round(when * rate)
        track[i:i + t.size] += click
    for when in (8, 10.1, 17.87, 21.87, 25.87, 34.0):
        t = np.arange(rate // 2) / rate
        burst = (np.exp(-t * 24) - np.exp(-t * 83)) * np.sin(2 * np.pi * (79 * t - 35 * t * t))
        i = round(when * rate)
        track[i:i + t.size] += burst * .11
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        out.writeframes((track.clip(-1, 1) * 32767).astype("<i2").tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tts", default="tts")
    parser.add_argument("--replace-voice", type=launch.Path, metavar="OUTPUT", help="remix the existing walkthrough without re-encoding its video")
    args = parser.parse_args()
    cv2.setNumThreads(2)
    launch.VO, launch.CUTS, launch.make_foley = VO, CUTS, foley
    output = HERE / "codex-usage-bar-walkthrough.mp4"
    if args.replace_voice and not output.is_file():
        parser.error(f"missing original video: {output}")
    with tempfile.TemporaryDirectory() as work:
        audio = launch.sound(launch.Path(work), args.tts)
        if args.replace_voice:
            revision = args.replace_voice
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", output, "-i", audio,
                            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-movflags", "+faststart", "-t", str(CUTS[-1]), revision], check=True)
            print(revision)
            return
        command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                   "-r", str(FPS), "-i", "-", "-i", audio, "-map", "0:v:0", "-map", "1:a:0", "-vf",
                   "scale=out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-threads", "4", "-crf", "18",
                   "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
                   "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(output)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for frame in range(FPS * CUTS[-1]):
                encoder.stdin.write(scene(frame / FPS).tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("FFmpeg export failed")
    print(output)


if __name__ == "__main__":
    main()
