"""Rebuild the Cinetic cut from the Eddy voiceover export.

Run with the installed Cinetic Studio skill and FFmpeg:
uv run --no-project --with pillow --with opencv-python-headless python reel/render_cinetic.py
Set CINETIC_STUDIO to override the default skill directory.
"""

import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

from render import BASE, CUTS, FPS, H, HERE, W, plate

sys.path.insert(0, os.environ.get("CINETIC_STUDIO", str(Path.home() / ".agents/skills/cinetic-studio")) + "/scripts")
import fx


def animated(scene, frame, stills):
    dest = stills[scene]
    if scene == 0 and frame < 14:
        box = (86, 728, 485, 992)
        region = fx.rack(np.asarray(dest.crop(box)), frame / 13, shift=(0, 27), sigma=6, border="extend")
    elif scene == 4 and frame < 12:
        box = (80, 736, 929, 985)
        old = np.asarray(stills[3].crop(box))
        new = np.asarray(dest.crop(box))
        region = fx.split(old, new, frame / 11, pivot=0.25, bend=0.08, roll=0.23)
    elif 5 <= scene <= 7 and frame < 9:
        box = (80, 751, 928, 967)
        region = fx.bands(np.asarray(stills[scene - 1].crop(box)), np.asarray(dest.crop(box)),
                          frame / 8, cuts=[], direction=-1, blur=10)
    elif scene == 8 and frame < 20:
        box = (80, 623, 939, 1178)
        region = fx.bands(np.asarray(BASE.crop(box)), np.asarray(dest.crop(box)), frame / 19,
                          cuts=[137, 273, 409], order=[0, 0.3, 0.6, 1], lag=0.45, blur=13)
    else:
        return dest
    result = dest.copy()
    result.paste(Image.fromarray(region), box[:2])
    return result


def main():
    voice = HERE / "codex-usage-bar-reel-voice.mp4"
    if not voice.is_file():
        raise SystemExit("Build the alternate voice export first with render.py --replace-voice VOICE")
    output = HERE / "codex-usage-bar-reel-cinetic.mp4"
    cuts = [round(t * FPS) for t in CUTS]
    stills = [plate(i) for i in range(len(cuts) - 1)]
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(voice),
               "-map", "0:v:0", "-map", "1:a:0", "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
               "-c:v", "libx264", "-preset", "fast", "-threads", "4", "-crf", "18", "-color_range", "tv",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
               "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
               "-c:a", "copy", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for scene, (start, end) in enumerate(zip(cuts, cuts[1:])):
            hold = stills[scene].tobytes()
            for frame in range(end - start):
                image = animated(scene, frame, stills) if frame < 20 else stills[scene]
                encoder.stdin.write(hold if image is stills[scene] else image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("Cinetic FFmpeg export failed")
    print(output)


if __name__ == "__main__":
    main()
