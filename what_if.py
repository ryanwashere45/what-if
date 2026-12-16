#!/usr/bin/env python3
import argparse, math, random, subprocess, textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
TOP, BOTTOM, ACCENT = (8, 8, 26), (48, 10, 78), (255, 72, 152)


def load_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    try:
        import os
        import matplotlib
        mpl = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
        candidates.append(os.path.join(mpl, "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))
    except ImportError:
        pass
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def gradient(w, h):
    t = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(TOP) * (1 - t) + np.array(BOTTOM) * t).astype(np.uint8)
    return np.repeat(arr, w, axis=1)


def render(question, output, seconds):
    frames = int(seconds * FPS)
    base = gradient(W, H)
    rng = random.Random(7)
    stars = [(rng.randint(0, W), rng.randint(0, H),
              rng.uniform(0.7, 2.4), rng.uniform(0, math.tau)) for _ in range(150)]

    title_font = load_font(148)
    question_font = load_font(74)
    tag_font = load_font(38, bold=False)
    lines = textwrap.wrap(question, width=22)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", output,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for i in range(frames):
        t = i / FPS
        img = Image.fromarray(base).convert("RGBA")
        draw = ImageDraw.Draw(img)

        for x, y, r, phase in stars:
            yy = int((y - t * 45) % H)
            twinkle = 0.45 + 0.35 * math.sin(t * 2.2 + phase)
            color = tuple(int(c * twinkle) for c in (255, 255, 255)) + (255,)
            draw.ellipse((x - r, yy - r, x + r, yy + r), fill=color)

        draw.rounded_rectangle([90, 300, 990, 318], radius=9, fill=ACCENT + (255,))

        ease = min(1.0, t / 0.7)
        draw.text((88, 355 + int((1 - ease) * 50)), "WHAT IF",
                  font=title_font, fill=(255, 255, 255, int(255 * ease)))

        q_alpha = int(255 * min(1.0, max(0.0, (t - 0.5) / 0.8)))
        y = 610
        for line in lines:
            draw.text((90, y), line, font=question_font,
                      fill=(255, 255, 255, q_alpha))
            y += 96

        draw.text((90, H - 150), "a thought experiment",
                  font=tag_font, fill=(200, 200, 220, 170))

        proc.stdin.write(img.convert("RGB").tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("question")
    p.add_argument("-o", "--output", default="what_if.mp4")
    p.add_argument("-s", "--seconds", type=float, default=6)
    args = p.parse_args()
    render(args.question, args.output, args.seconds)
    print(f"Saved {args.output}")
